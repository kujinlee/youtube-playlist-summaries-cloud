# reprice-gen-backlog-page — round 1, Claude half

Head reviewed: `17bcd8b67` (`git diff origin/master...HEAD`, fork point `4905ff9ae`). Adversarial, read-only.

## Checked

**(1) Measurements, re-derived from the shard logs** (`ALLOW_CI_OVER_CAPACITY=1 gh api .../actions/jobs/<id>/logs`,
gaps between consecutive `[i/N]` progress lines, each gap being the duration of the item on the earlier line):

| Source | Observed | Branch's figure |
|---|---|---|
| nightly 50864683578 shard 80 (job 156995481925) | control 121.9 s; 66 mutant gaps, median 123.59 s | 121.9; 66 gaps, 123.6 |
| nightly shard 79 (job 156995481943) | gen-backlog-page control 125.46 s, re-control 124.31 s (to the verdict line); mutants 74..102 = 29 gaps, median 124.58 | 125.5 / 124.3 / 29 / 124.6 |
| pooled 95 gaps | median 124.09, mean 123.49 → per seed 62.05 / 61.75 | 62.05 / 61.75, priced 62.1 |
| seeds | shard log `SEEDS="0,$(( 1 + RUN_ID % 4294967295 ))"`, verdict `under PYTHONHASHSEED …` two seeds → halved | halved ✓ |
| PR #787 run 50921593325 shard 78 (job 157191434324), ONE seed | 76 mutants, median 47.31 s | 47.3 ✓ |
| PR #787 shard 79 (job 157191434231) | gen-backlog-page 41 + 11 mutants at median 66.6 / 66.9; gen-features 101 at 2.05; gen-goals 48 at 0.35; gen-work-lines 27 at 0.17; gen-status-ask-page 20 at 8.23 (priced 13, over); ran out at goal-tree (253 of 264) | ✓ |
| fixture_git (nightly shard 79) | 50 mutants at 1.07-1.14 s → 0.54 per seed; control 1.08 → 0.54 | 0.54 / 0.55 ✓ |
| **corroboration, nightly shard 81** (job 156995482070, not cited by the branch) | gen-backlog-page 125.3/2 = 62.7; gen-features 4.14/2 = 2.07; gen-goals 0.73/2 = 0.37; gen-work-lines 0.33/2 = 0.17; goal-tree 31.2/2 = 15.6 (priced 12.9, 1.21x); gen-status-ask 16.6/2 = 8.3 | the four PR-priced rows agree with the nightly per seed |

Other targets in the cited shards: explainer-serve 69.9/2 = 35 per seed against 83 (over-priced); gates-for-pr 21.8/2 = 10.9
against 9.89 (1.10x). No target in the cited shards is over 1.3x and left un-repriced.

Schema (sweep-costs.py docstring: "median control seconds, the median re-control seconds and the mean seconds per
mutation"): `control` 62.8 is "the larger of 61.0 and 62.8" — the shard-79 control is 125.46 / 2 = 62.73, and the
median of two samples is 61.9; `mutation` 62.1 is the pooled MEDIAN, the schema's quantity is the mean (61.75). Both
deviations are upward (conservative), see L1.

**Outside the cited shards (same nightly), `jobs?per_page=100` durations:** shard 80 8286 s (failure), shard 29 7129 s,
9 and 10 ~6408 s, 27 6233 s, 81 5997 s, 28 5917 s; median 2030 s. Logs of 9, 29 read: see M1.

**(2) Every place the shard count lives.** `grep -rnE "\b(80|81|96|97)\b"` over scripts/*.py, scripts/*.json,
.github/workflows/*.yml, docs spine/checklists/roadmap, filtered for shard/heavy/matrix: the only live occurrences are
ci.yml's history comments. Readers of the matrix (`grep -rln "shard: \["`): `sweep-costs.py` (`ci_sweep_shape`, reads
the length), `ci-capacity.py` (`ci_heavy_jobs`, reads the length; table value 109 and every row-9 case updated, the
mutation's `expect` renamed in lockstep), `strace-measure.yml` (its own matrix, untouched). `heavy_jobs_per_heavy_run`
is read only by `table_drift` (ci-capacity.py:881). No hard-coded 96/97 remains in a reader. ci.yml's wave comment:
ceil(97/12) = ceil(108/12) = 9 ✓.

**(3) `--fit`.** `python3 scripts/sweep-costs.py --fit` → `9669 mutations in 108 shards: worst shard 1784 s, best
1656 s`; schedule 7599 s against 8280 s (8%); other 3830 s against 4080 s (6%); RC=0. The ci.yml comment's
counterfactuals re-computed with `sweep_partition` + `fit_verdicts` at other N on this tree: 96 → 8154 / 4107 (2%, -1%
✓), 97 → 8090 / 4075, 106 → 7719 / 3889 (5%/5% ✓, first such), 108 → 7599 / 3830 ✓. ci-capacity: 109 is used only for
drift; `heavy_runs_in_flight` limit 1 and the 20 slots are unchanged, so concurrency is unchanged; nightly
max-parallel 12 gives 9 waves (the 12-21 nightly's wall time was 6.8 h at 96).

**(4) Pricing master, not PR #789.** Master's tree is `4905ff9ae` (PR #787). PR #787's own CI measured gen-backlog-page
at 47.3 / 66.7 s one seed, and the nightly (one commit earlier, 26308e607) at 62 per seed; 62.1 x 1.44 = 89.4 covers
every master-tree timing. PR #789's 95 s exceeds 89.4, so it needs its own re-price before it lands; the backlog
row says so. Pricing master is right. What makes #789 do it is only that sentence (L3).

**(5) Gates (all on this head, local):**

| Command | Result |
|---|---|
| `sweep-costs.py --self-test` | 66/66 passed |
| `ci-capacity.py --self-test` | 899/899 passed |
| `check-sweep-growth.py --base origin/master` | growth 5,603.8 s, allowance 5604 s — OK |
| `check-plan-code.py --anchors .` | every anchor resolves once, 121 manifests, 9669 entries |
| `check-docs.py` | Documentation integrity OK |
| `gen-backlog-page.py --self-test` | 325/325 passed |
| `check-backlog-closure.py` | WARN 13 rows (hygiene), none is #961; RC 0 |
| `check-doc-citations.py --base origin/master` | OK |
| `check-claim-propagation.py`, `check-canonical-source.py`, `check-anchors.py` | OK |
| `check-sweep-growth.py --self-test` | 50/50 passed |
| `check-selftest-counts.py --jobs 4` | 108 scripts declare a count, every one verified; RC 0 |

## Findings

### M1 — MEDIUM: four more suites drifted 1.77x-2.2x in the SAME nightly, one past the 1.44 slowdown `--fit` relies on, and stay at their old prices

`scripts/sweep-costs.json` rows `scripts/check-fixture-variation.py`, `scripts/check-fixture-git-isolation.py`,
`scripts/check-features.py`, `scripts/check-shipping-sets.py` (unchanged by the diff).

Verified from nightly 50864683578's own progress lines (two seeds, gaps halved), shards not in the branch's sample:

| target | per-seed mutation, measured | table | ratio | mutations | shard (job) |
|---|---|---|---|---|---|
| check-fixture-variation.py | 127.1 / 2 = 63.6 (control 128.7/2) | 28.745 | **2.21x** | 126 | 9 (156995461417) |
| check-features.py | 10.23 / 2 = 5.1 | 2.623 | 1.95x | 218 | 9 |
| check-shipping-sets.py | 60.65 / 2 = 30.3 (control 65.1/2) | 16.331 | 1.86x | **650** | 29 (156995464739), 7129 s of the 8280 s budget |
| check-fixture-git-isolation.py | 53.13 / 2 = 26.6 | 14.977 | 1.77x | 165 | 9 |

The branch's rule is the 1.3x rule of backlog #961 and its own evidence note ("each over 1.3x in the same shards"), but
it was applied only to the shards that failed. Shard 29 — check-shipping-sets alone — ran 7129 s, 86% of its budget,
in the same run that this branch cites, and check-fixture-variation is past the 1.44 SLOWDOWN that `--fit`'s
guarantee assumes (priced x 1.44 >= real). Modelled on this tree with `sweep_partition` at 108 and those four rates
substituted (2 seeds + 60 s setup): worst real shard about 7281 s (shard 10: fixture-git-isolation +
fixture-variation), then 6669 s (check-shipping-sets) — it fits today, so this is not a BLOCKER, but the real margin
on those shards is not what `--fit` reports, and their prices also mis-balance the partition (under-priced targets
are packed into the shards that actually run longest). **Failure scenario:** the next uncharged growth in
check-fixture-variation (backlog #755's bound: slowing a suite is charged nothing) pushes shard 10 past 8280 s while
`--fit` still prints 8% to spare — the incident of issue #747 and #788 a third time, on a row the evidence in hand
already showed stale. **Fix:** re-price these four from shards 9 and 29 with `hand-timed:` notes, re-run `--fit`
(it will need more shards or confirm 108), and add their seconds to the `sweep-growth.jsonl` row; or, if left
deliberately, say so in the backlog #961 note with the measured ratios. (The model is mine, not a CI timing:
UNVERIFIED as a prediction; the four ratios are VERIFIED from the logs.)

### L1 — LOW: `control` and `mutation` for gen-backlog-page are not the schema's quantities

`scripts/sweep-costs.json` gen-backlog-page row and its `hand-timed:` note. The docstring's schema is median control,
median re-control, mean mutation. The note says control 62.8 "the larger of 61.0 and 62.8": shard 79's control is
125.46 s / 2 = 62.73, and the median of the two samples is 61.9; `mutation` 62.1 is the pooled median, the mean is
61.75. Both err upward by under 1.5%, so no shard is put at risk; but the note claims a 62.8 that no log shows. Fix:
write 62.7 (or 61.9) and 61.75, or state that the larger and the median were chosen on purpose.

### L2 — LOW: backlog #961's files cell still names only the earlier fix

`docs/backlog.md` row 961, the files column: "`scripts/ci-capacity.json` (heavy jobs per run 81 -> 97, …)" and the
status cell "FIXED 2026-12-13 on branch `fix-747-sweep-reprice`". The appended ⟳ 2026-12-21 note says 97 -> 109, but
the cell that a reader scans does not. Fix: add "97 -> 109 (2026-12-21)" to the cell and the second fix to the status.

### L3 — LOW (note): the PR #789 re-price obligation lives only in prose

Correct for master (hunt 4), but nothing makes PR #789 re-price before it merges; `check-sweep-growth.py` will not
charge it (backlog #755). Suggest the coordinator tell #789's owner directly, or that #789's merge note cite this
row.

VERDICT: NOT CONVERGED (0 BLOCKER, 0 HIGH, 1 MEDIUM, 3 LOW)
