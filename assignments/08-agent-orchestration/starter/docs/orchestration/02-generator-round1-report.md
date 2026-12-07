Round 1 is committed as `89e82d4`. On a fresh `recipes.db` pytest gives `32 passed in 0.30s`, and `ruff check .` is clean. `black --check .` still fails, but only on the original code from cf613ee that I reverted under item 7. `black --diff` shows nothing to change in the new code.

1. **Hyphenated mixed numbers:** fixed. `1-1/2` and `2-3/4` are now mixed numbers, so factor 2 gives "3 cups" and "5.5 cup". A range whose upper bound is below its lower bound ("4-2 eggs") is returned unchanged. Tests added.
2. **Unicode fractions:** fixed. ½ through ⅞ are supported, alone and after an integer, so "1½ cups" gives "3 cups" and "½ cup sugar" gives "1 cup sugar". Tests added.
3. **Ambiguous starts:** "1 2 eggs", "2-3to" and "2 to 3to" are now unchanged. "1 to taste" still gives "2 to taste", because it is a plain quantity of 1 and not a range. I added a test and a README note for that.
4. **Rounding:** now half-up to 3 decimals, so 1/8 gives 0.125. I added a minimum factor of 0.01 instead of special-casing tiny values; a factor below that is rejected with 422. Range output is always written as `lo-hi`. Both are documented in the README and tested.
5. **Non-ASCII digits:** the regex is ASCII-only, so "٣ eggs" stays unchanged. A 400-digit number also stays unchanged. Tests added.
6. **Tests:** factor boundaries 0.01 and 1000 are accepted, 0.009 and 1000.01 are rejected, and 404 is checked together with a bad factor. The 404 check now runs before the factor check, so an unknown recipe with a bad factor gives 404.
7. **Black noise:** reverted. The diff against cf613ee is additions only (229 insertions, no deletions).
