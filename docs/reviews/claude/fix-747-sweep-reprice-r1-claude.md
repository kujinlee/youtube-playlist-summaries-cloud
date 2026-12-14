Reviewed head: 1ad4aa67ee355110ead2fd4e0aa96dd4cff907a2

# PR #751 (fix-747-sweep-reprice), review round 1, Claude half

The brief was written for 40e7dfe85. While this half was running, the coordinator committed the Codex
half's BLOCKER fix (982fabf90, ci-capacity 81 -> 97) and that review (1ad4aa67e). This half had found the
same BLOCKER on 40e7dfe85 on its own, then checked the fold. So it reviews the current head: the original
commit plus the fold.

## Findings

### BLOCKER (found on 40e7dfe85, FIXED in 982fabf90, verified)

**B1. The 96-shard matrix turned `ci-capacity.py --self-test` red. Its capacity table pinned verify + 80 shards.**
`scripts/ci-capacity.json:4` said `heavy_jobs_per_heavy_run: 81`, and `table_drift`
(`scripts/ci-capacity.py`, `table_drift`) compares that value with `ci_heavy_jobs(ci.yml)` = 1 + len(shard list).
On 40e7dfe85 the self-test gave **893/899**, with six FAILs: "the table agrees with the repository's ci.yml" got
`table 81, workflow 97`, "verify + ci.yml's shard list is 81" got 97, and four drift cases that pinned 81/82.
The control was a copy of origin/master's `scripts` + `.github`, where none of the row 9/10 cases failed.
Failure scenario: `verify` runs `python3 scripts/ci-capacity.py --self-test` (`ci.yml:493`), so the PR goes red.
If it merged anyway, the capacity table would report 81 jobs per heavy run while a run actually starts 97.
**After the fold:** the table says 97, the row 9 cases say 97/98, and the one mutation whose `expect` named the
renamed case now names "…drift on the 97" (`scripts/mutations/ci-capacity.json:77`). Self-test **899/899**.
`check-plan-code.py --anchors`: every anchor resolves (116 manifests, 8969 entries).

### Low

**L1. "9 of 452 mutants unfinished" undercounts by one, and so does "14 of 324".** The shard 1 log's own verdict
reads `Did not finish (1): T7: a land with no refresh push releases nothing. Not reached (9)`, so 10 mutants
lack a verdict. Shard 76 reads `Did not finish (1) … Not reached (14)`, so 15 do. Sites:
`docs/backlog.md:939` ("9 of 452 mutants unfinished … 14 of 324") and `scripts/sweep-costs.json:22` (the
batch-ci note, "9 of 452 mutants not finished"). The goal-tree note at `:23` says "14 of 324 not reached",
which is correct. Failure scenario: someone reconciling the row with the log finds the counts disagree. Fix:
"9 not reached and 1 stopped", or "10 unfinished".

**L2. The suite-growth CAUSES are stated as fact, and they are not measured.** "its suite grew with backlog
#933, PR #738" (`docs/backlog.md:939`, `scripts/sweep-costs.json:22`) and "the suite slowed again with PR
#735's goal-tree Running-now work" (`scripts/sweep-costs.json:23`) are plausible, since both PRs landed between
the pricing runs and b8a594ea. But nothing in the branch times the suite before and after either PR. The prices
do not depend on these causes. Failure scenario: a later reader takes the attribution as measured and looks for
the slowdown in the wrong commit. Fix: word them as "probably" or "landed since".

**L3. A stale wave note sits beside the new one.** `ci.yml:1397` still says "at 80 shards (the matrix note) it is
80 / 12 = 7 waves". The matrix note it points to (`ci.yml:1626-1629`) now says 96 = 8 waves. Comment only, and
nothing reads it.

**L4 (informational, older than this PR, nothing reads it here).** The `mutations` field of the three re-priced
rows (goal-tree 1660, batch-ci 306, agent-watchdog 219) does not match the manifests (756 / 175 / 156). Nothing
that was checked here reads it: `--fit` and `check-sweep-growth.py` count from the manifests (8969). Noted
because the re-price left it as it was.

## The brief's questions, answered

1. **Halving is right, for mutants and for controls.** `seed_runs` (`scripts/check-plan-code.py:428-441`) is a
   list comprehension over EVERY seed. It never stops after a kill, and `seed_outcome` classifies the runs only
   after all of them have finished. Early stop is turned off when seeds are given (`early = not seeds and …`,
   `:3639`, plan D6). `control_parts` (`:456`) also runs every seed and returns early only on a RED control.
   The seed-tree copy happens before the first progress line (`sweep-costs.py`'s PER SEED docstring), so it is
   in no gap. One small skew: a survivor's `rerun_fresh` (`:3040`) runs the seeds again, so a survivor's gap is
   about 4 suite runs. Survivors are rare and the price is a median, so the median is unaffected.
2. **Recomputed from both logs.** Mutants were mapped to targets through `scripts/mutations/*.json`; four names
   that appear in several manifests were placed by their position in the shard. Every figure matches:

   | target | mutants with a gap | median gap | per seed | price | ratio |
   |---|---|---|---|---|---|
   | agent-watchdog.py | 156 | 2.77 s (mean 3.05) | 1.39 | 0.29 | 4.8x |
   | ask_answerer.py | 66 (+4 shared names) | 20.64 s | 10.32 | 9.71 | 1.06x |
   | backfill-work-lines.py | 108 | 1.22 s | 0.61 | 0.519 | 1.18x |
   | batch-ci.py | 109 | 53.41 s (mean 52.79) | 26.71 | 9.186 | 2.9x |
   | goal-tree.py (shard 76) | 309 | 25.82 s (mean 25.59) | 12.91 | 5.81 | 2.2x |

   Controls per seed: agent-watchdog 2.84/2 = 1.42, batch-ci 54.89/2 = 27.4, goal-tree 29.61/2 = 14.8. All three
   match the new rows. ask_answerer's control, 21.15/2 = 10.58 against 9.466 (1.12x), and backfill's, 0.60 against
   0.591, are under 1.3x. No other target in either shard is above 1.3x and missed.
3. **What reads the matrix.** `ci-capacity.py` was the one that broke (B1, now fixed). `sweep-costs.py --fit` on
   the current head: worst shard 1725 s, schedule 7428 s against 7980 s (7% to spare), other events 3744 s
   against 4080 s (8%). `check-sweep-growth.py --base origin/master`: growth 8,638.6 s, allowance 8639 s,
   "OK — covered" (rc 0). Re-derived by hand from the manifest counts: 756 x 7.09 + 175 x 17.514 + 156 x 1.1 +
   the control deltas = 8,639. `mutation-sweep-complete` collects `sweep-record-*` by pattern, and each shard
   takes N from `strategy.job-total`. Nothing else under `scripts/` or `.github/` hard-codes 80 or 81 (searched).
   `check-merge-ready.py`'s `"80"` and `"96"` are PR numbers in fixtures, not shard counts.
4. **sweep-costs.json.** It is valid JSON. Compared as parsed data with origin/master: identical apart from the
   three target rows and the sources (`schema` and `defaults` unchanged). In the sources, the old
   `hand-timed:scripts/goal-tree.py@PR #725…` note is removed, three `hand-timed:<target>@nightly run
   49181875353 …` notes are added, and check-merge-ready's note gains only a trailing comma. Each target now has
   exactly ONE `hand-timed:<target>@` note, which is what `keep_rows` requires (`len(note) != 1` is refused).
   `sweep-costs.py --self-test` 66/66, `check-sweep-growth.py --self-test` 50/50.
5. **Backlog row 961.** It has the table's six columns; the area is `(tooling/speed)`; `⟦kind: defect⟧` is there.
   The ✅ prefix with a ✅ FIXED status matches existing closed rows (for example backlog #333). The fold added
   `scripts/ci-capacity.json` to Touches. Its numbers are true (8,639 s, the -4%/7% figures, the per-seed
   prices), apart from L1's count and L2's unmeasured causes. `gen-backlog-page.py --self-test` 265/265.

No BLOCKER, High or Medium is open at this head. The Lows are wording and comments.

VERDICT: CONVERGED
