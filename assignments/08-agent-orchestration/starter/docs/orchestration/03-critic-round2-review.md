VERDICT: APPROVE

I re-ran every reproduction against 89e82d4. All 32 tests pass. `git diff cf613ee..HEAD` is additions only: numstat shows 0 deletions in all three files. `git status` is clean.

Re-verification of round 1:
1. Hyphenated mixed numbers are fixed. `1-1/2 cups` -> `3 cups`, `2-3/4 cup` -> `5.5 cup`, and `4-2 eggs` is left unchanged. All three are tested.
2. Unicode fractions are fixed. `1½ cups` -> `3 cups` and `½ cup sugar` -> `1 cup sugar`. Both are tested and documented.
3. Ambiguous starts are left unchanged: `1 2 eggs`, `2 to 3to`, `2-3to` and `1 to 2eggs`.
4. Rounding is now half-up to 3 places. `1/8 tsp` -> `0.125 tsp`. This is documented and tested.
5. Non-ASCII digits are left unchanged, and there is a test.
6. The factor boundaries 0.01 and 1000 are tested, as are 0.009 and 1000.01 returning 422.
7. The diff no longer touches existing code.

New behaviour checked:
- The 0.01 minimum is sensible. It also removes the `0 pinch` case from round 1: `1 pinch` at 0.01 -> `0.01 pinch`, and `0.5 g` -> `0.005 g`.
- Checking the recipe before the factor is consistent. 404 for `/recipes/99999/scaled?factor=-1`, 422 for a bad factor on an existing recipe, and 422 for a missing factor.

On the `1 to taste` question, the generator's choice is acceptable. It cannot be told apart from a plain quantity of 1 followed by prose without a unit vocabulary. It is a rare input. The behaviour is pinned by a test.

Optional minor issues:
1. [minor, rubric 3] `1 to taste` is not mentioned in the README or the docstring. It is only visible in a test. Add one clause to the README, e.g. "a leading number is always scaled, so `1 to taste` becomes `2 to taste`".
2. [minor, rubric 1] Chained or odd separators are only partly scaled: `2-3-4 x` -> `4-6-4 x`; `2-½ cup` -> `4-½ cup`; `1 to 2 to 3` -> `2-4 to 3`. Fix if cheap: add a negative lookahead for a trailing `-number` or `to number` after the range. Otherwise leave it.
3. [minor, rubric 1] `5 - 3/4 cup` is read as the mixed number 5¾, so it scales to `11.5 cup`. A spaced hyphen is ambiguous and this is a defensible reading. Mention it in the docs, or restrict mixed numbers to an unspaced `-`.

None of these is a blocker or major issue.
