Round 2 is committed as `474f89c`. On a fresh `recipes.db` pytest gives `33 passed in 0.36s`, `ruff check .` is clean, and the diff against cf613ee is still additions only.

1. **"1 to taste":** the README and the `scale_ingredient` docstring now say a leading number is always scaled, so `1 to taste` becomes `2 to taste`.
2. **Chained separators:** the regex now rejects a range or single number that is followed by another `-number` or `to number`, including a Unicode fraction after the separator. So "2-3-4 x", "2-½ cup" and "1 to 2 to 3" come back unchanged. A new test covers these three cases, and the README lists chained starts as unchanged.
3. **Spaced hyphen:** mixed numbers now need an unspaced hyphen (`1-1/2`). "5 - 3/4 cup" is read as a descending range and left unchanged. I documented this in the README and docstring and tested it. I also added a test that "1 1/2 - 2 cups" is a real range and scales to "3-4 cups".
