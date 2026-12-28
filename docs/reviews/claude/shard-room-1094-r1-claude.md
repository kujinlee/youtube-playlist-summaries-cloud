Reviewed head: 8cab979c39fe52e5123282cfe6164a017c40ede7

# Backlog #1094 and backlog #1093, round 1, Claude half

Everything ran in clones outside the repository, `HOME` an empty stand-in folder, with the parent commit (5107b2ea6) as
"before". No sweep was run.

## Findings

### Minor 1: "an ordinary pull request's plan is not changed except where it already asked for the ceiling" is false

`scripts/check-plan-code.py:2573` (`planned_shards`). When no count brings a selection within 600 s, its target is its own
slowest shard AT THE CEILING, so a higher ceiling moves plans that were below the old one. Seen, with the committed manifests
and prices, `select_pool("pull_request", …)` and the two ceilings:

| Changed file | Shards at 120 | Shards at 132 | Slowest shard at 132 |
|---|---|---|---|
| `scripts/ci-capacity.json` | 117 | 129 | 1380 s |
| `scripts/ci-capacity.py` | 119 | 132 | 1584 s |
| `scripts/batch-ci.py` | 120 | 131 | 1411 s |
| `scripts/goal-tree.py`, `scripts/explainer-serve.py` | 120 | 132 | 1560 s, 1553 s |
| `docs/backlog.md` | 30 | 30 | 558 s |
| `docs/dev-process.md`, `scripts/fixture_git.py` | 56 | 56 | 588 s |
| `lib/gemini.ts` | 1 | 1 | nothing selected |

The manifest of `scripts/ci-capacity.py` selected alone goes from 98 to 123. Of the 126 manifests selected one at a time, it is
the only one that changes. The sentence is in neither the commit message nor the diff, only in the review brief.
**Fix:** do not put it in the pull request body. The true statement: a selection that fits 600 s a shard within 120 shards is
unchanged; one that does not may start up to 25 more, each shorter (25 is the largest rise I saw).

### Minor 2: the cost is stated as about 1% machine time; the wall time of a full sweep outside the nightly can rise more

`docs/backlog.md`, row 1094. The 1% is right (below), but 132 is a multiple of the nightly's 12 slots, not of the up to 20 that
a batch or pull request run gets. MODELLED, not measured: shards started in order, 35 s of overhead each, prices x 1.44.

| Slots | 120 shards | 132 shards |
|---|---|---|
| 12 (nightly, two seeds) | 939 min | 946 min |
| 18 (20 less `verify`'s two halves) | 331 min | 343 min |
| 19 | 330 min | 303 min |
| 20 | 285 min | 302 min |

So a full sweep on a batch branch moves by -8% to +6%, depending on the free slots. This does not argue against 132, which buys
the headroom. **Fix (optional):** say in the row that the 1% is machine time and that wall time was not measured.

## What was tried and did not refute the change

1. **Other places that hold 120 or 122.** Searched the whole repository, less `docs/reviews`, `.git` and `node_modules`, for
   120 or 122 beside shard, job, heavy or leg; `SHARD_CEILING`; `ci-capacity.json`; `heavy_jobs_per_heavy_run`; and, in the code,
   workflow, hook and process-document folders, 119 to 124 beside shard, job, matrix, ceiling, wave or slot. What remains is
   dated history (`ci.yml:1531`, `ci.yml:1773`, `check-plan-code.py:2559`, `sweep-growth.jsonl`), a fixture of 122 jobs whose
   number is arbitrary (`check-stalled-work.py:3490`), and the closed row of backlog #1071, which says `SHARD_CEILING` (120, …)
   and was true when written. The required check is `mutation-sweep-complete`, with no count in its name; artifacts are named by
   index and kept by days. `JOBS_MAX` in `check-stalled-work.py` is 300, above a full run.
   Older than this commit: `ci-durations.py:619` reads one page of 100 jobs and refuses a longer list, so it already
   could not read a run of 120 shards.
2. **Arithmetic.** `sweep-costs.py --fit` before: 1955 s worst shard, 8090 s of 8280 s, 4075 s of 4080 s. After: 1810 s,
   7672 s (7%), 3866 s (5%). Total priced work 231,326 s to 233,575 s, +0.97%. 132 / 12 = 11, and 121 to 132 are all 11 waves.
   The 214 s of the commit subject is right.
3. **Worse elsewhere.** 132 is under the matrix limit of 256. `max-parallel` is still 12. `decide` never reads the job count:
   with either table it admits with nothing in flight, and refuses with one heavy run in flight or one reservation held.
4. **Tests that cannot fail.** Three edits, each run against the whole `ci-capacity.py` self-test (clean: 1126 of 1126):
   ceiling 131 turns 6 cases red, all three renamed or refilled count cases among them; the table left at 122 turns 4 red; the
   manifest's own mutation ("the 64 check reads the table's own value on both sides") turns 2 red, the case it names included.
   `--anchors .` resolves all 10,960 entries.
5. **The comment beside `_DS`.** Ran the fixture's own sources through `select_manifests` with no declaration.
   `scripts/NOTES.md` selects the whole manifest; with the SHARED limit off it selects exactly the six `check-n*.py`.
   `docs/features.md` then selects those six and `check-q`, `check-r1`, `check-r2`. The new comment is true.

Self-tests green at this head: `check-plan-code` 739 of 739 (with `node_modules` linked in), `sweep-costs` 68, `sweep-red-alert`
61, `check-stalled-work` 376, `gen-backlog-page` 354. Also rc 0: `check-docs`, `check-guard-coverage`,
`check-fixture-variation`, `check-sweep-growth`.

## NOT RUN

- A mutation sweep, whole or by shard, and anything on GitHub: no real run at 132 shards was seen.
- The plans of the last 40 merged pull requests under both ceilings: started, stopped by its 200 s limit with no result.
- The backlog row's statement that the explain wave 3 checkers plan does not name the limit: not checked.

VERDICT: CONVERGED
