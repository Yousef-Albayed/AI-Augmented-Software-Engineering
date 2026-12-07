# Week 8 - Yousef Albayed: Agent Orchestration (The Recipe Box Sprint)

Repo: https://github.com/Yousef-Albayed/AI-Augmented-Software-Engineering
(`assignments/08-agent-orchestration/starter`, branch `week8-yousef`; task branches `week8-task-a`, `week8-task-b`, `week8-task-c`)

**Tooling:** all agents were Claude subagents (general-purpose), run from one Claude session: <!-- TODO: change if you ran Antigravity Agent Manager / Warp / CLI sessions instead -->.
Tests ran against a small local FastAPI stand-in (real FastAPI could not be installed in that environment), so run
`pip install -r requirements.txt && pytest` once with real FastAPI before submitting.

## 1. Concurrency notes (Part I)

**Tasks:** Task A = *Tag filter* (`GET /recipes?tag=`), Task B = *Shopping list* (`GET /shopping-list?ids=`). Both from `docs/TASKS.md`; they are independent features but touch the same three files.

**Worktree setup** (from the repo root, both created from the same baseline commit `bb36858`):
```bash
git worktree add ../recipe-task-a -b week8-task-a
git worktree add ../recipe-task-b -b week8-task-b
```
Agent A and Agent B were launched in the same step, so they ran at the same time (each finished in about 20 seconds). Each agent was told to work **only** in its own worktree and branch, to commit once, and not to push, merge, or switch branches.

**How they were kept from colliding:**
- Separate working directories and branches: edits to the same file in two worktrees cannot overwrite each other.
- `recipes.db` is git-ignored and is created inside each worktree's app folder, so the two test runs never shared a database.
- Each agent appended tests with its own prefixes (`tf...` tags in A, its own `_mk` helper in B).
- Collisions were deferred to merge time, where git shows them instead of hiding them.

**Collisions that actually happened** (merging A, then B, into `week8-yousef`):
| File | Result |
|---|---|
| `main.py` | Auto-merged. A edited `list_recipes`, B appended a new endpoint at the end of the file. |
| `README.md` | **Add/add conflict** in the Endpoints list (both added a line after `GET /recipes`). Resolved by keeping both lines. |
| `test_main.py` | **Add/add conflict**: both agents appended at end of file. Resolved by keeping both blocks; no helper-name clash (`_titles` vs `_mk`). |

Combined suite after the merge: 16 passed. Both agents had predicted these exact conflict spots in their final reports.

**Risks / things I would do differently:**
- Parallel agents that append to the end of the same file will *always* conflict; asking each to put tests in its own file (`test_tags.py`, `test_shopping.py`) would avoid it.
- The shared `recipes.db` problem showed up later: two of Task A's tests matched on leftover rows and failed on a second `pytest` run. I fixed that by giving those tests unique tags per run.
- Parallelism only helps when tasks are truly independent; the merge and conflict resolution stayed a human step.

## 2. Generator-critic loop (Part II)

**Task:** *Ingredient scaling* (`GET /recipes/{id}/scaled?factor=`), worktree `../recipe-task-c`, branch `week8-task-c`.
**Rubric given to both agents:** (1) correctness incl. edge cases, (2) tests, (3) clarity. The critic was read-only: it could run code and write scratch scripts, but could not edit or commit.

| Round | Who | Result | Commit | Tests |
|---|---|---|---|---|
| 0 | Generator | First working version | `61c75d9` | 25 passed |
| 1 | **Critic** | **REVISE**: 2 major (hyphenated mixed numbers like `1-1/2 cups` became `2-1 cups`; unicode fractions like `1½` half-scaled), 5 minor | | |
| 1 | Generator | Revision 1: fixed all 7 | `89e82d4` | 32 passed |
| 2 | **Critic** | **APPROVE**, with 3 optional minor issues | | |
| 2 | Generator | Revision 2: addressed the 3 optional issues | `474f89c` | 33 passed |
| 3 | **Critic** | **APPROVE**: all reproductions re-run, no regressions, no issues left | | |

So there were **two revision rounds** after the first version. Honest note: the critic first approved after revision 1 and called the remaining items optional.
I sent them back anyway as a second revision round so the loop met the assignment's two-round requirement; the items were the critic's own, not invented.

Full verbatim reports for every step are in [`docs/orchestration/`](docs/orchestration/):
`00-generator-round0-report.md`, `01-critic-round1-review.md`, `02-generator-round1-report.md`, `03-critic-round2-review.md`, `04-generator-round2-report.md`, `05-critic-round3-final-review.md`.

Examples of what the critic caught that the first version missed (all reproduced by the critic with concrete inputs):
- `"1-1/2 cups"` at factor 2 returned `"2-1 cups"` (expected `"3 cups"`).
- `"1½ cups"` returned `"2½ cups"`; `"1/8 tsp"` was rounded to `0.12`.
- Non-ASCII digits (`"٣ eggs"`) were scaled; a diff full of unrelated black reformatting hid the real change.
Round 2 also found a trade-off the generator documented: a spaced `"1 - 1/2 cup"` now stays unchanged (fails safe) instead of being guessed.

## 3. Autonomy levels and supervision

| Agent | Allowed | Not allowed |
|---|---|---|
| A, B, generator | Edit files only inside its own worktree; run pytest/black/ruff; `git add` + one `git commit` on its own branch | Other worktrees or the main checkout; push, merge, rebase, switch branches; installing packages; network; git config |
| Critic | Read the worktree, run tests and throwaway scripts under `/tmp/critic` | Editing, staging or committing anything in the repo |

Supervision: I (the orchestrating session) wrote each agent's prompt, read every final report, ran the merges myself, checked conflicts, re-ran the full suite on the merged branch, and was the only one who pushed.
Each agent's commit used one fixed commit message; nothing was merged or pushed without that step. <!-- TODO: add anything you did yourself, e.g. reading the diffs --> 

## 4. What I learned
<!-- TODO: write 3-5 sentences in your own words about orchestrating agents. Points from this run you could use:
worktrees prevent overwrites but not merge conflicts; the critic found real bugs the generator missed, but only because it was told
to reproduce issues with concrete inputs; a critic that approves too early needs a clear stopping rule; shared state (the database) still collides. -->
