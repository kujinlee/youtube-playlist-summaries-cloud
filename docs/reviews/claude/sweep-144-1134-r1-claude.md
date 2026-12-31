Reviewed head: 7088860afdea4f084a602f01a0229208007e45b8

Subject: backlog #1134, `git diff aabce22ca..7088860af` (eight files). Claude half, round 1. The Codex half was not read.

## Findings

### CL-1 (MINOR) The re-priced row keeps the old count of timed mutations

- **Place:** `scripts/sweep-costs.json`, row `scripts/compaction-state.py`.
- **Claim:** the row now describes PR #830's shard 81 (`samples` 1, 25 s).
- **What is true:** `mutations` still says 273. `sweep-costs.py` line 278 writes that field as `len(b["mutation"])`, the number of mutations timed. The 273 came from the three nightlies whose prices were replaced; the log has 155 timed mutations (lines 32 to 186 of 223). So `samples` was changed and its neighbour was not.
- **Effect:** none found on the cut or the gates; the partition reads only control, re-control and mutation. Other hand-timed rows also keep a count that may not be of their own timing, so this is not new here.
- **Smallest fix:** `"mutations": 155`.

No Blocker and no Major.

## Held

**A. The price and the budget.** From the log's own time stamps: 155 gaps for mutations 32 to 186, sum 3796.18 s, mean 24.49 s, median 24.04 s, longest 55.8 s. The control ran from 00:21:57.3 to 00:22:22.6, 25.3 s. The 30 `codex-review.py` gaps before them have a mean of 5.99 s against the row's 4.65 s, 1.29x, as the note says.

Shards holding `compaction-state.py` at 144 parts, computed with the repository's own `sweep_partition` and `shard_estimate`:

| Shard | Its mutations | All mutations | Predicted, one seed |
|---|---|---|---|
| 94 | 16 | 202 | 1823 s |
| 95 | 71 | 71 | 1825 s |
| 96 | 71 | 71 | 1825 s |
| 97 | 35 | 50 | 1838 s (the worst shard of the sweep) |

This branch's pull request plan gives the same cut: `.github/workflows/ci.yml` is the sweep harness, so the whole manifest is selected and the plan answers 144. One seed has 4080 s, two seeds 8280 s. On a runner as slow as that one (25 s for this target, 1.29x for the others) shard 97 takes about 2100 s for one seed and 4200 s for two. A pull request that selects only `compaction-state.py` gets 9 shards of at most 600 s.

The increase is needed: at 132 with the new price the worst shard is 1976 s, which is 4105 s by the `--fit` formula against 4080 s. 133 is the first count that fits, with 5 s to spare.

**B. Places that depend on the ceiling.** Readers of `SHARD_CEILING`: `check-plan-code.py` (the plan and its cases), `sweep-costs.py --fit`, and `ci-capacity.py`'s self-test. All read the symbol. The table and the literals in `ci-capacity.py` say 146, 145 and 147 where they should. The 132, 133 and 134 left in `ci.yml`, `docs/goal-threads.md` line 237, backlog #1094 and the wave 4 plan are dated history. The other hits are unrelated numbers. 144 is under GitHub's 256. No place was found that would refuse, mislead or start too few parts.

**C. The cases can go red.** Run on copies outside the repository:
- The mutation's edit applied by hand: 1124 of 1126, rc 1. The red cases are "a table still saying 145" and "a ceiling raised by one is drift on the 146", which is the renamed `expect`. "Exactly that case" is not so, because two cases catch it; the named one is among them, and both did so before this change by construction.
- `SHARD_CEILING` set to 145 with the table left at 146: 1120 of 1126, rc 1, with "rows 9-10: the table agrees" and "SHARD_CEILING is 146" red.

**D. The tools.** All exit 0:
- `sweep-costs.py --fit`: 11442 mutations in 144 shards, worst 1838 s; 7754 of 8280 s (6%) and 3907 of 4080 s (4%), as `ci.yml` quotes.
- `check-sweep-growth.py`: growth 3953.5 s, allowance 3954 s from three rows (66 + 287 + 3601). The new row: 193 x 18.457 + 18.887 + 19.371 = 3600.5, rounded up to 3601.
- `check-plan-code.py --anchors .`: 126 manifests, 11442 entries.
- `ci-capacity.py --self-test`: 1126 of 1126.
- Also run: the self-tests of `check-plan-code.py` (788), `sweep-costs.py` (68), `check-sweep-growth.py` (51), `gen-backlog-page.py` (354) and `start-full-sweep.py` (22), and `check-docs.py`.

**E. The texts.** The 37 not reached, 3796 s, 155, 25 s and 1.29x are in the log. The three nightlies behind the old price are of 11-26 to 11-28, before the commits of backlog #1105, #1106 (12-29) and #1120 (12-30). The cause holds: with `PLAN_CODE_MUTATION_RUN=1` on this Mac the suite of 4678379ac, the commit before those two, took 9.4 s (146 cases) and today's took 51.6 s (222 cases). Outside a mutation run today's took 52.7 s, against the row's 53 s. The case that waits out a real limit uses `CAPTURE_TIMEOUT`, 11 s. CL-1 is the one exception.

**F. Not a loosening.** `SHARD_CEILING` changes how the same mutations are divided; the parts at 144 add up to all 11442. No timeout, headroom, slowdown factor, limit on heavy runs or `expect` rule changed. The 3601 s in `sweep-growth.jsonl` raises an allowance, by the route that gate prescribes for a price rise, and it covers the measured rise with 0.5 s over.

## Not checked

- A. No sweep was run at 144 shards; the times are computed from the prices. Other targets' prices were not checked against CI.
- B. The search was by pattern over `scripts/`, `.github/`, `.claude/`, `.agents/` and `docs/`; a number written in words would be missed.
- C. The mutation was applied by hand; the mutation harness was not run, as the brief requires.
- E. "The others up to 3 s each" in backlog row 1134 was not timed case by case.

VERDICT: CONVERGED
