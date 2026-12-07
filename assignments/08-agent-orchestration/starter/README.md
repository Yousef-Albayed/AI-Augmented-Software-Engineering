# Starter — Recipe Box

A tiny FastAPI + SQLite service with a static frontend. Your playground for concurrent
agents and a generator–critic loop.

## Setup
```bash
pip install -r requirements.txt
pytest                      # 3 tests should pass
uvicorn main:app --reload   # http://localhost:8000  (UI at /, docs at /docs)
```

## Endpoints
- `POST /recipes` `{ "title": ..., "ingredients": [...], "tags": [...] }`
- `GET /recipes`, `GET /recipes/{id}`
- `GET /recipes?tag=breakfast` — only recipes having that tag (case-insensitive, whole-tag match, trimmed; unknown tag -> `[]`; blank tag = no filter)
- `GET /shopping-list?ids=1,2,3` — merged, de-duplicated ingredients (case/whitespace-insensitive, first-seen order and spelling; 422 on bad ids, 404 on unknown ids, max 50 ids)
- `GET /recipes/{id}/scaled?factor=2` — recipe (`id`, `title`, `tags`) plus `factor` and `ingredients` with the leading quantity multiplied by `factor`. Understands integers, decimals, fractions (`1/2`, `½`), mixed numbers (`1 1/2`, `1-1/2`, `1½`) and ranges (`2-3`, `2 to 3`, en dash; always written back as `lo-hi`). Results are ASCII decimals rounded half up to 3 places without trailing zeros (`0.125`, `3`). Ingredients with no usable leading quantity are returned unchanged: `salt to taste`, zero denominator (`1/0`), descending range (`4-2`), ambiguous starts (`1 2 eggs`, `2-3to`, chained `2-3-4`, spaced `5 - 3/4`). Mixed numbers use an unspaced hyphen (`1-1/2`). A leading number is always scaled, so `1 to taste` becomes `2 to taste`. `factor` must be finite and between 0.01 and 1000 inclusive, else 422 (also if missing or non-numeric); unknown recipe -> 404 (checked first). Stored data is never modified.

## Parallel work with git worktrees
```bash
git worktree add ../recipe-task-a -b task-a
git worktree add ../recipe-task-b -b task-b
```

## Files
- `main.py` — the app
- `static/index.html` — minimal UI
- `test_main.py` — pytest suite
- `docs/TASKS.md` — independent tasks (safe to run in parallel)
