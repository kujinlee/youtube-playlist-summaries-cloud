Reviewed head: 3a541545264b0f2018f9e7bdba7021df801e91c3

# land-1209b — review round 3, Claude half

Scope: `17e89a3f..3a541545 -- scripts` (the edge pin 409 -> 410 in `check-shipping-sets.py`), and the round-1 fold it repairs
(`ee110f85..17e89a3f -- scripts`). Inputs were run on exports and a clone in a scratch directory; no tracked file was changed.

Result: no HIGH, no MEDIUM, no LOW. Claims (a) and (b) held. For claim (c), no other stale pin was found. One full run of the count
check went red on an unrelated suite that is green alone; it is described under claim (c) and its cause was not determined.

## Findings

None.

## Claims

**(a) The new pin is the right value — held.** The edge set was derived from `git archive` exports of three commits, each file list
taken from `git ls-tree`, all read by the reader at `3a541545`, hashed separately:

| Commit | `.py` files | Edges | Digest |
|---|---|---|---|
| `ee110f85` | 128 | 409 | `038eb2c1714dc909` (the old pin) |
| `17e89a3f` | 128 | 410 | `0be96dd6b063a1b7` |
| `3a541545` | 128 | 410 | `0be96dd6b063a1b7` (the new pin) |

Gained since `ee110f85`: `scripts/check-selftest-counts.py -> scripts/page_markup.py`, only. Lost: none. The comment is accurate. The
edge arrived with the fold, so `17e89a3f` was red and the pin commit moved no edge itself.
Bound: the extraction rule is the repository's own `exec_edges`; no second reader was written.

**(b) Nothing new enters the explain-wave-1 package — held.**
- The CI closure command for the subset: rc 0, `0 gaps`. Its whole output is identical at `ee110f85` and `3a541545`.
- The subset's eight components are the same at `origin/master` and `3a541545`, and the fold changed no file in `docs/marketplace`.
- `--map` and the whole-package `--closure`: rc 0, `0 gaps` each.
- `check-explain-wave1.py --run` with CI's full `--require` list: rc 0, 18 met, 0 not met, 0 not run.

**(c) No other stale pin — none found.** Rather than rely on a name search alone, the check steps in ci.yml's script list were run on a
clone of this head (exceptions under "Not checked").
- Direct readers of the changed values: `check-selftest-counts.py --self-test` (holds the NODE_BINARY_ONLY partition),
  `check-explain-wave1.py --self-test` (reads POPULATION), `check-fixture-variation.py` and its self-test, `check-publishability.py`
  and its self-test (reads page_markup.py's live text), `check-sweep-growth.py`, `sweep-costs.py --fit`: all rc 0.
- The new NODE_BINARY_ONLY entry is true: every quoted `node` in page_markup.py is the goal-tree node key kind, and its suite passes
  272/272 with no `node` on PATH and no `node_modules`.
- All 8,371 mutation entries still resolve each anchor exactly once. `check-plan-code.py --mutate . --only`: page_markup 122 of 122
  killed, check-selftest-counts 49 of 49 killed, all through the case each names.
- The full `check-selftest-counts.py --jobs 4` (104 suites) exited 1 and named ONE suite: `check-usage-pace.py: --self-test exited 1`.
  No count drift was reported for any suite. That suite then passed alone, 446/446, in the clone and in the worktree, and
  `check-selftest-counts.py --only check-usage-pace.py page_markup.py check-goal-status.py` is rc 0. The script is the same at
  `origin/master`, `ee110f85` and here, so this diff did not change it. The red happened while I was also running mutation suites on
  the same machine, and the suite has timed cases; load is a possible cause, not a proven one, because the count check does not keep
  the failing case's name. It is not a finding on this diff. The full run is therefore NOT a green one here: CI's is still owed.

## Commands run

| Command | Result |
|---|---|
| `check-shipping-sets.py --self-test` (worktree) | rc 0, 241/241 |
| `check-shipping-sets.py --closure ... --subset explain-wave-1` | rc 0, 0 gaps |
| `check-shipping-sets.py --map`, `--closure` | rc 0, 0 gaps |
| 42 other check commands from ci.yml (check-page-links on its second run) | rc 0 |
| `check-inventory.py` | rc 3, the owner's checkpoint, which ci.yml accepts |
| The 8 CI self-tests whose suites are not in POPULATION | rc 0 |
| `check-selftest-counts.py --jobs 4` | rc 1, see claim (c) |

Three reds were my own setup and do not count: `check-page-links.py --build --ci` failed while the clone's origin was a local path (rc 0
with the real URL), `check-explain-wave1.py --run` was first given a wrong target name, and `check-review-recorded.py` was called
with a stray argument.

The self-test of check-shipping-sets ran in the background with its exit code logged: a repository hook refuses an agent's foreground
call over 270 s.

## Not checked

- A fully green run of `check-selftest-counts.py`, and which check-usage-pace case went red.
- `check-review-recorded.py`: it reads committed verdicts, and this round's is not committed yet.
- The full mutation sweep, the jest suite with `check-test-counts.py`, and the schema-gates workflow.
- Anything before `ee110f85`, which rounds 1 and 2 covered.

VERDICT: CONVERGED
