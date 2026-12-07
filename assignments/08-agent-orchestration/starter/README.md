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
