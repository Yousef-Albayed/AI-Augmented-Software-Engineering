"""Recipe Box — starter app for Week 8.

A tiny FastAPI service for recipes and tags, with a static frontend. Use it as the
playground for concurrent multi-agent work and a generator-critic loop.

Run:
    pip install -r requirements.txt
    uvicorn main:app --reload
    # open http://localhost:8000/
Test:
    pytest
"""

import json
import math
import re
import sqlite3
from contextlib import closing
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from pydantic import BaseModel

BASE = Path(__file__).parent
DB_PATH = BASE / "recipes.db"

app = FastAPI(title="Recipe Box")


def get_db() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db() -> None:
    with closing(get_db()) as conn:
        conn.execute("""CREATE TABLE IF NOT EXISTS recipes (
                id          INTEGER PRIMARY KEY AUTOINCREMENT,
                title       TEXT NOT NULL,
                ingredients TEXT NOT NULL,  -- JSON list of strings
                tags        TEXT NOT NULL   -- JSON list of strings
            )""")
        conn.commit()


init_db()


class RecipeIn(BaseModel):
    title: str
    ingredients: list[str] = []
    tags: list[str] = []


def _row_to_recipe(row: sqlite3.Row) -> dict:
    return {
        "id": row["id"],
        "title": row["title"],
        "ingredients": json.loads(row["ingredients"]),
        "tags": json.loads(row["tags"]),
    }


@app.get("/")
def index():
    return FileResponse(BASE / "static" / "index.html")


@app.post("/recipes")
def create_recipe(recipe: RecipeIn):
    with closing(get_db()) as conn:
        cur = conn.execute(
            "INSERT INTO recipes (title, ingredients, tags) VALUES (?, ?, ?)",
            (recipe.title, json.dumps(recipe.ingredients), json.dumps(recipe.tags)),
        )
        conn.commit()
        rid = cur.lastrowid
    return {"id": rid, **recipe.model_dump()}


@app.get("/recipes")
def list_recipes(tag: str | None = None):
    # Optional ?tag= filter: whitespace-trimmed, case-insensitive, whole-tag match.
    # Blank/missing tag means no filter; an unknown tag yields an empty list.
    with closing(get_db()) as conn:
        rows = conn.execute("SELECT * FROM recipes ORDER BY id").fetchall()
    recipes = [_row_to_recipe(r) for r in rows]
    wanted = tag.strip().casefold() if tag else ""
    if wanted:
        recipes = [
            rec
            for rec in recipes
            if any(t.strip().casefold() == wanted for t in rec["tags"])
        ]
    return recipes


@app.get("/recipes/{recipe_id}")
def get_recipe(recipe_id: int):
    with closing(get_db()) as conn:
        row = conn.execute(
            "SELECT * FROM recipes WHERE id = ?", (recipe_id,)
        ).fetchone()
    if row is None:
        raise HTTPException(status_code=404, detail="unknown recipe")
    return _row_to_recipe(row)


MAX_SHOPPING_IDS = 50


@app.get("/shopping-list")
def shopping_list(ids: str = ""):
    """Merge ingredients of the given recipe ids (comma-separated) into one list.

    De-duplicates case-insensitively, ignoring surrounding whitespace; keeps
    first-seen order and first-seen spelling (stripped).
    """
    parts = [p.strip() for p in ids.split(",")]
    if not ids.strip() or any(p == "" for p in parts):
        raise HTTPException(
            status_code=422,
            detail="ids must be a comma-separated list of integers, e.g. ids=1,2,3",
        )
    try:
        id_list = [int(p) for p in parts]
    except ValueError:
        raise HTTPException(
            status_code=422, detail="ids must be integers, e.g. ids=1,2,3"
        )
    if len(id_list) > MAX_SHOPPING_IDS:
        raise HTTPException(
            status_code=422, detail=f"too many ids (max {MAX_SHOPPING_IDS})"
        )

    unique_ids = list(dict.fromkeys(id_list))
    with closing(get_db()) as conn:
        placeholders = ",".join("?" * len(unique_ids))
        rows = conn.execute(
            f"SELECT * FROM recipes WHERE id IN ({placeholders})", unique_ids
        ).fetchall()
    by_id = {r["id"]: r for r in rows}
    missing = [i for i in unique_ids if i not in by_id]
    if missing:
        raise HTTPException(
            status_code=404,
            detail=f"unknown recipe id(s): {', '.join(map(str, missing))}",
        )

    seen: set[str] = set()
    merged: list[str] = []
    for rid in id_list:
        for ing in json.loads(by_id[rid]["ingredients"]):
            name = ing.strip()
            key = name.lower()
            if name and key not in seen:
                seen.add(key)
                merged.append(name)
    return {"ids": id_list, "ingredients": merged}


MAX_FACTOR = 1000
_NUM = r"\d+\s+\d+/\d+|\d+/\d+|\d+(?:\.\d+)?|\.\d+"  # mixed, fraction, decimal
_QUANTITY_RE = re.compile(
    rf"^(?P<lo>{_NUM})(?:\s*(?:-|\u2013|to)\s*(?P<hi>{_NUM}))?(?![\d/.])"
)


def parse_number(text: str) -> float | None:
    """Parse '2', '1.5', '1/2' or '1 1/2'; None if the denominator is zero."""
    total = 0.0
    for part in text.split():
        if "/" in part:
            num, den = part.split("/")
            if int(den) == 0:
                return None
            total += int(num) / int(den)
        else:
            total += float(part)
    return total


def format_number(value: float) -> str:
    """Render with at most 2 decimals and no trailing zeros: 3.0 -> '3', 0.75 -> '0.75'."""
    return f"{value:.2f}".rstrip("0").rstrip(".") or "0"


def scale_ingredient(text: str, factor: float) -> str:
    """Scale the leading quantity (number, fraction, mixed number or range).

    Text without a leading quantity, such as 'salt to taste', or with a zero
    denominator is returned unchanged. Scaled quantities are written as decimals.
    """
    stripped = text.strip()
    match = _QUANTITY_RE.match(stripped)
    if not match:
        return text
    quantities = [parse_number(g) for g in match.group("lo", "hi") if g]
    if None in quantities:
        return text
    scaled = "-".join(format_number(q * factor) for q in quantities)
    return scaled + stripped[match.end() :]


@app.get("/recipes/{recipe_id}/scaled")
def get_scaled_recipe(recipe_id: int, factor: float):
    """Return the recipe with ingredient quantities multiplied by factor.

    factor must be finite, greater than 0 and at most MAX_FACTOR, else 422.
    The stored recipe is never changed.
    """
    if not math.isfinite(factor) or not 0 < factor <= MAX_FACTOR:
        raise HTTPException(
            status_code=422,
            detail=f"factor must be greater than 0 and at most {MAX_FACTOR}",
        )
    recipe = get_recipe(recipe_id)
    return {
        "id": recipe["id"],
        "title": recipe["title"],
        "tags": recipe["tags"],
        "factor": factor,
        "ingredients": [scale_ingredient(i, factor) for i in recipe["ingredients"]],
    }
