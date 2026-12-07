Ingredient scaling is built and committed at `61c75d9` on `week8-task-c`. On a fresh `recipes.db` the suite gives `25 passed in 0.32s`, and `black --check .` and `ruff check .` are clean.

**What I built**
- `GET /recipes/{id}/scaled?factor=` returns `id`, `title`, `tags`, `factor` and the scaled `ingredients`. It reuses `get_recipe`, so an unknown recipe gives the same 404. Stored data is never modified.
- The leading quantity of each ingredient is parsed by a regex. It handles integers, decimals, fractions, mixed numbers (`1 1/2`) and ranges (`2-3`, `2 to 3`, en dash).
- Scaled quantities come back as decimals with at most 2 places and no trailing zeros, for example `0.75`, `3`, and `0` for a tiny result.
- Ingredients with no leading quantity ("salt to taste") or a zero denominator (`1/0`) are returned unchanged.
- Attached units like `100g` work.
- `factor` must be finite, greater than 0 and at most 1000 (`MAX_FACTOR`), else 422. A missing or non-numeric factor also gives 422.
- The README documents the endpoint.
- There are 10 new tests covering each behavior and failure path. They create their own recipes and assert only on those.

**Caveats**
- Running the suite twice without deleting `recipes.db` makes two existing `test_tag_filter_*` tests fail, because they match on leftover rows. My new tests don't depend on stale data.
- `black` reformatted some existing code in `main.py` and `test_main.py`, because the baseline already failed `black --check`. That adds some diff noise.
