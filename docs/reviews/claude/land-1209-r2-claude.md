Reviewed head: a077471e3f5d055c328e89b6a7b0795200ac75d5

# Round 2 — `land-1209` — Claude half (composition review)

Subject: `git diff cb37d4c7...a077471e`, three branches each reviewed to convergence on their own (`sweep-shards-72`
tip `56dd452d`, `fix-886-ask-mark` tip `9681ef3b`, `fix-888-serve-teardown` tip `f68e51ec`), merged onto master
`cb37d4c7`, plus the landing commit `a077471e`. All three branches fork from `28bf3eed`, so master's
`28bf3eed..cb37d4c7` (the comprehensibility suite S1+S2 merge, PR #729) is the side none of them saw. That is where a
lost row or pin would come from. Mandate: try to REFUTE that the merge is correct.

## What was checked, and what it showed

**Union files: each one diffed against BOTH parents.** For each file I compared each branch's own diff (against
`28bf3eed`) with the final diff (against `cb37d4c7`). The final diff should be exactly the union of the branch diffs,
with no `-` line touching master's rows.

| File | Branch additions | Final vs `cb37d4c7` | Master rows lost |
|---|---|---|---|
| `docs/reviews/decision-scheme/decision-log.jsonl` | +1 fix-886, +1 fix-888 | +2, the same two | 0 (comp-suite-s1/s2/land rows intact) |
| `scripts/sweep-growth.jsonl` | +1 fix-886 (43 s), +1 fix-888 (747 s) | +2, the same two | 0 (the three comp-suite rows intact) |
| `docs/backlog.md` | fix-886 flips #886 to ✅; fix-888 adds #900 | the same flip; the row is added as **#906** | 0 (#900–#905 are master's comp-suite rows, unchanged) |
| `scripts/mutations/expected_mutations.py` | fix-886: gen-goals 42, gen-features 99, gen-backlog 86, ask_answerer 68; fix-888: explainer-serve 266 | the same five, and nothing else | 0 (master's goal-tree 714, check-ask-store 56, check-goal-status 19, regen-pages 70 intact) |

Nothing is doubled: every row number in `docs/backlog.md` is unique, and each jsonl subject appears once.
I also checked each pin against its manifest's real length on the final tree. All ten match: explainer-serve 266,
ask_answerer 68, gen-backlog-page 86, gen-features-page 99, gen-goals-page 42, ci-capacity 414, goal-tree 714,
check-goal-status 19, check-ask-store 56, regen-pages 70.

**Shipping-sets pin (404 / `539c5bc07049a98c`).** Master moved the pin 400 → 401 (comp-suite S2: `goal-tree.py` →
`check-goal-status.py`). fix-886 moved it 400 → 403 (three generators → `ask_answerer.py`). The landed pin is 404, which
is 400 + 1 + 3; its comment says so, and it records Lost: 0. **`python3 scripts/check-shipping-sets.py --self-test`
passed 241/241, rc 0**, run on this tree, so the hash is the one the composed graph produces.

**The #900 → #906 renumbering.** `grep` across fix-888's whole diff for `\b900\b` finds three lines: the backlog row
and two coordinator docs (r3 and r4). On the final tree, the backlog row is `| 906 |`, and both coordinator docs read
"#906 (filed on its branch as #900; renumbered at the land-1209 merge…)". No other file the branch touched (including the
architecture review, its decision-log row and its sweep-growth reason) names 900. The remaining `#900` in the tree is
master's own comp-suite row and its decision-log unit `backlog #900-#904`, which are correct. No dangling reference.

**The `no_change` → `declined` relabel.** `check-review-decision.py` accepts exactly
`fixed | declined | refuted | filed` (`ANSWERED` + `filed`). `declined` is defined as "the defect is real, and we are
not fixing it — the reason goes in prose". The findings' own prose:
- sweep-shards-72 CL-L2 ("a note on the choice, no change")
- sweep-shards-72 CL-L3 ("a label only, no change")
- sweep-shards-72 CL-L4 ("worded as reported — no change")
- sweep-shards-72 X-L1 ("Accepted, no change", with a reason)
- fix-886 X-M2 ("NO CHANGE: this is backlog #851's design")

Each one accepts the observation as true and gives a reason for not acting, so `declined` fits, not `refuted`. Only the
header values changed; the prose and the verdicts were not touched. No `disposition: no_change` remains under
`docs/reviews/`.

**Sweep shard arithmetic.**
- `ci.yml` now lists 80 shards.
- `ci-capacity.json` `heavy_jobs_per_heavy_run` is 81 (verify + 80).
- `ci-capacity.py`'s self-test cases read 81 from the workflow, and their drift cases use 82. Its mutation manifest's
  `expect` string follows the renamed case.
- The ci.yml note says 80 / 12 = 6.67 → 7 waves and that 73 is the first count past 6 × 12 = 72. Both are correct.
- `sweep-costs.py` derives the shard count from ci.yml (`len(nums)`), so no stale copy can exist there. A grep for
  `69/70 shards` in `scripts/`, `.github/` and the process docs found none.
- **`sweep-costs.py --fit` on the composed tree** (8,259 mutations in 80 shards, worst shard 1,701 s):

| Event | Fit | Budget | Spare |
|---|---|---|---|
| schedule | 7,359 s | 7,980 s | 8% |
| other | 3,710 s | 4,080 s | 9% |

  Both FIT, and the schedule figure matches Codex's r1 measurement.

**`python3 scripts/check-selftest-counts.py --changed`.** It went red twice, each time on a DIFFERENT suite that this
diff does not touch, and each suite passes when run alone. See L2-CL-L2.

## Findings

### L2-CL-L1 — Low — `docs/reviews/decision-scheme/decision-log.jsonl` (no `land-1209` row)

**Observation.** The log has rows for `land-1208` and `land-1208b-shards`, but none for `land-1209`. This round makes
`land-1209` a two-round subject. `check-decision-scheme.py` trigger 1 fails CI's `verify` for any subject with two or
more rounds and no row. It is quiet today (rc 0) only because round 1 is the only round on disk. This is outside the
reviewed diff (the coordinator owns that file), so it does not hold this round. But the PR will go red once the r2
documents land.

**Fix.** Before pushing the r2 documents, the coordinator appends a `land-1209` row (unit PR #730 + backlog
#886/#888/#906, route accrete, retroactive false, a bet on round 2, `rounds_so_far`) in the r2 coordinator commit.

### L2-CL-L2 — Low — `scripts/check-selftest-counts.py --changed` (the environment, not this diff)

**Observation.**
- Run 1 (concurrent with the shipping-sets self-test) reported `check-main-drivable.py: --self-test exited 1`.
- Run 2 (alone) reported `check-stalled-work.py: --self-test exited 1`.
- Run individually right after, both pass: `check-main-drivable` 462/462 rc 0, `check-stalled-work` 336/336 rc 0.
- Neither script, nor anything it is pinned to, is in `git diff cb37d4c7...a077471e`.

So the red is load- or environment-dependent: other agents' live worktrees and scratch files on this machine. It does
not come from the composition. The counts gate therefore did not produce a clean green here. I record this as NOT a
clean pass, never as a pass.

**Fix.** Rerun `check-selftest-counts.py --changed` on a quiet machine, or rely on CI's run, before merging. If either
suite reds again alone, file it as a flaky self-test (it reads ambient machine state).

## Verdict

There are no composition defects and no wrong conflict resolutions:
- every union file is the exact union of its parents;
- the 404 pin is exact and its self-test is green;
- the renumbering is complete;
- the relabel matches the findings' own prose;
- the shard arithmetic agrees across ci.yml, ci-capacity.json, ci-capacity.py and `--fit`.

The two Lows are process items outside the reviewed diff.

VERDICT: CONVERGED
