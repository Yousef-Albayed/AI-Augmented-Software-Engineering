# Starter — Habit Tracker

A tiny FastAPI + SQLite service for habits and daily check-ins. You'll add two features
on branches, open PRs, and run an AI reviewer.

## Setup
```bash
pip install -r requirements.txt
pytest                      # 3 tests should pass
uvicorn main:app --reload   # http://localhost:8000  (docs at /docs)
```

## Endpoints
- `POST /habits` `{ "name": ... }`
- `GET /habits`
- `POST /habits/{id}/checkin` `{ "day": "2026-09-22" }`
- `GET /habits/{id}/checkins`

## Files
- `main.py` — the app
- `test_main.py` — pytest suite
- `docs/TASKS.md` — the two features to implement

## Guardrails (lint, format, tests)
Run these before every commit; CI (`.github/workflows/habit-tracker-ci.yml`) runs the same
three commands and fails the build if any of them fails.

```bash
black --check .   # formatting: fails if any file would be reformatted (run `black .` to fix)
ruff check .      # lint: unused imports, undefined names, import order, likely bugs (E, F, I, B)
pytest            # tests: any failing test gives a non-zero exit code, which fails the build
```

Configuration lives in `pyproject.toml`.
