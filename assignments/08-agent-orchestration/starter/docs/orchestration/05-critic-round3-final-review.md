VERDICT: APPROVE

I re-ran everything against 474f89c. The full suite passes on a fresh DB (33 passed). `git diff cf613ee..HEAD` is still additions only: numstat shows 0 deletions in `README.md`, `main.py` and `test_main.py`. `git status` is clean after I removed the `recipes.db` and `__pycache__` my runs created.

Round-2 items:
- `2-3-4 x` is now left unchanged. Before it gave `4-6-4 x`.
- `2-½ cup` is left unchanged. Before it gave `4-½ cup`.
- `1 to 2 to 3` is left unchanged. Before it gave `2-4 to 3`.
- `5 - 3/4 cup` is left unchanged. Before it gave `11.5 cup`. The README now says mixed numbers need an unspaced hyphen.
- `1 to taste` still gives `2 to taste`. The README now says a leading number is always scaled, so this is documented and tested.

Regressions: none. These all behave as in round 2: `1-1/2 cups` -> `3 cups`; `2-3/4 cup` -> `5.5 cup`; `1½ cups` -> `3 cups`; `½ cup` -> `1 cup`; `1/8 tsp` -> `0.125 tsp`; `4-2 eggs` unchanged; `٣ eggs` unchanged; `1 2 eggs` and `2 to 3to` unchanged; `2-3 cloves` -> `4-6 cloves`; `1/2 to 3/4 cup` -> `1-1.5 cup`; `1 pinch` at factor 0.01 -> `0.01 pinch`; empty and no-quantity strings unchanged.

Factor handling is unchanged: 0.01 and 1000 return 200; 0.009, 1000.1 and `nan` return 422; an unknown recipe with a negative factor returns 404.

One side effect of tightening the spaced hyphen: `1 - 1/2 cup` is now left unchanged. Before it scaled to `3 cup`. It is documented as an ambiguous spaced form and fails safe.

No blocker, major or minor issues remain.
