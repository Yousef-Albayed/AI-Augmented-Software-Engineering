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
import unicodedata
from contextlib import closing
from decimal import ROUND_HALF_UP, Decimal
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
        conn.execute(
            """CREATE TABLE IF NOT EXISTS recipes (
                id          INTEGER PRIMARY KEY AUTOINCREMENT,
                title       TEXT NOT NULL,
                ingredients TEXT NOT NULL,  -- JSON list of strings
                tags        TEXT NOT NULL   -- JSON list of strings
            )"""
        )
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
            rec for rec in recipes
            if any(t.strip().casefold() == wanted for t in rec["tags"])
        ]
    return recipes


@app.get("/recipes/{recipe_id}")
def get_recipe(recipe_id: int):
    with closing(get_db()) as conn:
        row = conn.execute("SELECT * FROM recipes WHERE id = ?", (recipe_id,)).fetchone()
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
        raise HTTPException(status_code=422, detail="ids must be a comma-separated list of integers, e.g. ids=1,2,3")
    try:
        id_list = [int(p) for p in parts]
    except ValueError:
        raise HTTPException(status_code=422, detail="ids must be integers, e.g. ids=1,2,3")
    if len(id_list) > MAX_SHOPPING_IDS:
        raise HTTPException(status_code=422, detail=f"too many ids (max {MAX_SHOPPING_IDS})")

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
            status_code=404, detail=f"unknown recipe id(s): {', '.join(map(str, missing))}"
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


MIN_FACTOR = 0.01
MAX_FACTOR = 1000
_VULGAR = "\u00bc-\u00be\u2150-\u215e"  # the fractions 1/4, 1/2, 3/4, 1/3, ... 7/8
_START = rf"[0-9{_VULGAR}]"  # first character of a number
_NUM = (
    rf"[0-9]+(?:-[0-9]+/[0-9]+|\s+[0-9]+/[0-9]+|\s*[{_VULGAR}])"  # 1-1/2, 1 1/2, 1\u00bd
    rf"|[0-9]+/[0-9]+|[0-9]+(?:\.[0-9]+)?|\.[0-9]+|[{_VULGAR}]"
)
_QUANTITY_RE = re.compile(
    rf"(?:(?P<single>{_NUM})(?![0-9/.]|\s*[-\u2013]\s*{_START}|\s+(?:to\s+)?{_START})"
    rf"|(?P<lo>{_NUM})(?:\s*[-\u2013]\s*|\s+to\s+)(?P<hi>{_NUM})(?![\w/.]|\s*[-\u2013]\s*{_START}|\s+to\s+{_START}))",
    re.ASCII,
)


def parse_number(text: str) -> float | None:
    """Parse '2', '1.5', '1/2', '1 1/2', '1-1/2' or '1\u00bd'; None if a denominator is 0."""
    spaced = re.sub(rf"([{_VULGAR}])", r" \1", text)
    total = 0.0
    for part in re.split(r"[-\s]+", spaced.strip()):
        if re.fullmatch(rf"[{_VULGAR}]", part):
            total += unicodedata.numeric(part)
        elif "/" in part:
            num, den = part.split("/")
            if int(den) == 0:
                return None
            total += int(num) / int(den)
        else:
            total += float(part)
    return total


def format_number(value: float) -> str:
    """Round half up to 3 decimals, no trailing zeros: 3.0 -> '3', 0.125 -> '0.125'."""
    rounded = Decimal(repr(value)).quantize(Decimal("0.001"), ROUND_HALF_UP)
    return f"{rounded:f}".rstrip("0").rstrip(".")


def scale_ingredient(text: str, factor: float) -> str:
    """Scale the leading quantity (number, fraction, mixed number or range).

    Text without a usable leading quantity is returned unchanged: no number
    ('salt to taste'), a zero denominator, a descending range ('4-2'), an
    ambiguous start ('1 2 eggs', '2-3to', '2-3-4', '5 - 3/4') or an overflowing
    number. A leading number is always scaled, so '1 to taste' becomes
    '2 to taste'. Mixed numbers use an unspaced hyphen ('1-1/2'). Scaled
    quantities are written as ASCII decimals and ranges as 'lo-hi' whatever
    separator ('-', en dash, 'to') the input used.
    """
    stripped = text.strip()
    match = _QUANTITY_RE.match(stripped)
    if not match:
        return text
    quantities = [parse_number(g) for g in match.group("single", "lo", "hi") if g]
    if None in quantities or not all(math.isfinite(q * factor) for q in quantities):
        return text
    if quantities != sorted(quantities):
        return text
    scaled = "-".join(format_number(q * factor) for q in quantities)
    return scaled + stripped[match.end() :]


@app.get("/recipes/{recipe_id}/scaled")
def get_scaled_recipe(recipe_id: int, factor: float):
    """Return the recipe with ingredient quantities multiplied by factor.

    factor must be finite and between MIN_FACTOR and MAX_FACTOR inclusive, else
    422. An unknown recipe is a 404. The stored recipe is never changed.
    """
    recipe = get_recipe(recipe_id)
    if not math.isfinite(factor) or not MIN_FACTOR <= factor <= MAX_FACTOR:
        raise HTTPException(
            status_code=422,
            detail=f"factor must be between {MIN_FACTOR} and {MAX_FACTOR}",
        )
    return {
        "id": recipe["id"],
        "title": recipe["title"],
        "tags": recipe["tags"],
        "factor": factor,
        "ingredients": [scale_ingredient(i, factor) for i in recipe["ingredients"]],
    }
