VERDICT: REVISE

The 25 tests pass, and `git status` is clean. I deleted the ignored `recipes.db` and `__pycache__` that my runs created. I probed `scale_ingredient` directly and the endpoint through `TestClient`.

1. [major] Rubric 1: hyphenated mixed numbers are silently corrupted.
   - `"1-1/2 cups"`, factor 2 -> `"2-1 cups"`. Expected `"3 cups"`. The regex reads it as the range 1 to 1/2.
   - `"2-3/4 cup"`, factor 2 -> `"4-1.5 cup"`. Expected `"5.5 cup"`.
   - Fix: reject or reinterpret a range whose upper bound is below its lower bound. Treat `N-a/b` as a mixed number. Add tests for both.
   - The same check would also stop `"4-2 eggs"` -> `"8-4 eggs"`.

2. [major] Rubric 1: Unicode vulgar fractions give wrong or silently ignored results. Recipe data commonly uses them.
   - `"1½ cups"`, factor 2 -> `"2½ cups"`. Expected `"3 cups"`.
   - `"½ cup sugar"`, factor 2 -> unchanged. Expected `"1 cup sugar"`.
   - Fix: map `½ ⅓ ¼ ¾` and the like to values and support them, including after an integer. If you don't support them, document that and make `"1½"` return unchanged rather than half-scaled.

3. [minor] Rubric 1: bare quantity followed by a bare number or a prose word is scaled.
   - `"1 2 eggs"` -> `"2 2 eggs"`.
   - `"1 to taste"` -> `"2 to taste"`. It is not a range, and no test covers it.
   - `"2 to 3to"` -> `"4-6to"`.
   - Fix: require a non-word boundary after the range, and give `to` a number on both sides.

4. [minor] Rubric 1: the 2-decimal rounding loses precision, and the README does not mention it.
   - `"1/8 tsp"`, factor 1 -> `"0.12 tsp"`. Expected `0.125`.
   - `"1/2"` at factor 1e-9 -> `"0"`. A quantity that rounds to `0` is nonsensical.
   - `-` and `to` are normalised to `-`, and `–` is replaced with `-`. This is not documented.
   - Fix: round with `Decimal` ROUND_HALF_UP, or keep 3 places, and document the rounding and normalisation. Add a test.

5. [minor] Rubric 1: `\d` also matches non-ASCII digits (`"٣ eggs"` -> `"6 eggs"`). Use `[0-9]` or `re.ASCII`.

6. [minor] Rubric 2: the `factor` boundary of exactly 1000 is untested (returns 200; 1000.0001 returns 422). No test covers a 404 combined with a bad factor, or the `"1-1/2"` case from issue 1.

7. [minor] Rubric 3: the diff contains unrelated reformatting of existing code in `main.py` and `test_main.py` (`init_db` SQL, `list_recipes` comprehension, shopping-list `HTTPException`s, `_mk` helper). Revert the unrelated hunks so the diff only adds the feature.

Fixing issues 1 and 2 with tests, and making a reasonable call on 3 and 4, would get my approval.
