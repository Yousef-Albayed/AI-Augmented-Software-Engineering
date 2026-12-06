# Week 6 — AI Code Review & Testing: Habit Tracker

- **Repo:** https://github.com/Yousef-Albayed/AI-Augmented-Software-Engineering (`assignments/06-agentic-code-review-and-testing/starter`)
- **Implementation agent:** <!-- TODO: name the agent you used, e.g. Antigravity / Claude -->
- **AI reviewer:** CodeRabbit <!-- TODO: change if you used Graphite or Copilot review -->
- **PRs:** <!-- TODO: paste links -->
  - Streak: <!-- TODO -->
  - Validation: <!-- TODO -->

## Part I — Guardrails

Commands (documented in `starter/README.md`, configured in `pyproject.toml`, run in CI by
`.github/workflows/habit-tracker-ci.yml`):

| Command | What it catches |
|---|---|
| `black --check .` | Formatting drift. It fails if any file would be reformatted; `black .` fixes it. |
| `ruff check .` | Unused imports/variables, undefined names, unsorted imports, and likely bugs (rules E, F, I, B). |
| `pytest` | Behavioural regressions. A failing test makes pytest exit non-zero, which fails the CI job. |

Confirmed that a failing test fails the build: a test with `assert 1 == 2` makes `pytest` exit
with code 1, and CI runs `pytest` as its own step, so the job goes red.
Black's first run reformatted `main.py` (long lines in the starter), so the formatter already caught something.

What the guardrails do **not** catch: wrong product semantics (e.g. what a "streak" means),
time-zone assumptions, missing tests for cases nobody thought of, and API-shape choices.
That is the gap the human and AI reviews are for.

## Task 1 — Streak (`GET /habits/{id}/streak`)

**Approach:** pure function `compute_streak(days, as_of)` plus a thin endpoint; `today()` is a
separate function so tests can pin the date. Counts consecutive days ending on today.

### My manual review (issues found)
1. **Duplicate check-ins:** the starter allows the same day twice. Without de-duplication a
   streak could be miscounted. *Fixed:* `SELECT DISTINCT` and a `set` of dates.
2. **Untestable "today":** calling `date.today()` inline makes tests flaky. *Fixed:* `today()` helper, monkeypatched in tests.
3. **Unparseable stored days:** the starter does not validate `day`, so the DB can hold junk.
   *Fixed:* ignored rather than crashing with a 500 (covered by a test).
4. **Spec ambiguity — not fixed, documented:** the spec says the run must include today, so a user who
   has not checked in yet today sees 0 even if yesterday continued a long run. Kept the literal spec.
5. **Time zone — not fixed:** `date.today()` is the server's local date, not the user's.
6. **Duplication:** the "unknown habit → 404" lookup is copy-pasted across endpoints; a helper would be cleaner.

### AI review (CodeRabbit)
<!-- TODO: paste/link the actual CodeRabbit comments on the Streak PR -->

### Comparison
<!-- TODO: after CodeRabbit reviews, compare: which of my 6 points did it also raise? what did it
catch that I missed? what did it get wrong or over-flag? Give 1–2 concrete examples each way. -->

## Task 2 — Validation (`POST /habits`, `POST /habits/{id}/checkin`)

**Approach:** Pydantic `field_validator`s on `HabitIn` and `CheckinIn`; invalid input returns
FastAPI's standard 422 with a message naming the field.

### My manual review (issues found)
1. **`date.fromisoformat` is too lenient:** on Python 3.11+ it accepts `20260922` and week dates.
   *Fixed:* a strict `YYYY-MM-DD` regex first, then `fromisoformat` to reject impossible dates like `2026-02-30`.
2. **Whitespace-only names** pass a simple `min_length=1`. *Fixed:* strip, then reject empty; names are stored trimmed.
3. **Unbounded name length:** added a 100-character cap. This number is my choice, not from the spec.
4. **Test gaps:** added parametrized cases for blank names, wrong types, missing fields, malformed days, a valid leap day,
   and an assertion that a rejected check-in is *not* stored.
5. **Not done, on purpose:** future-dated check-ins and duplicate check-ins for the same day are still accepted
   (out of scope; worth a follow-up).
6. **422 vs 400:** I kept FastAPI's default 422, which the spec permits.

### AI review (CodeRabbit)
<!-- TODO: paste/link the actual CodeRabbit comments on the Validation PR -->

### Comparison
<!-- TODO: same as above for this PR -->

## What I learned
<!-- TODO: write 3–5 sentences in your own words: how guardrails and LLM review complement each
other, and how much you trust AI reviews now. -->
