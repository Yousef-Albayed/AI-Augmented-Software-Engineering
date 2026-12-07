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
- `GET /recipes/{id}/scaled?factor=2` — recipe (`id`, `title`, `tags`) with `factor` and `ingredients` whose leading quantity is multiplied by `factor`. Understands integers, decimals, fractions (`1/2`), mixed numbers (`1 1/2`) and ranges (`2-3`, `2 to 3`); results are decimals with at most 2 places (`0.75`, `3`). Ingredients without a leading quantity (`salt to taste`) or with a zero denominator are returned unchanged. `factor` must be finite, > 0 and <= 1000, else 422 (also if missing or non-numeric); 404 for an unknown recipe. Stored data is never modified.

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
