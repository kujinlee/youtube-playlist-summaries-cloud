# Round 2 — `sweep-headroom-754` — coordinator — the seed count checked at runtime, a step-level timeout refused

Subject: backlog #754 (stated headroom in the mutation sweep's shard cut), PR #672, branch `sweep-headroom-754`.
Reviewed head bcc74f18.

- Codex: `docs/reviews/codex/sweep-headroom-754-r2-codex.md`. 1 High, 1 Medium. NOT CONVERGED.
- REVIEW GAP: claude — alternation (round 2 runs one half; Codex this round).

```yaml
round: 2
fixes_nontrivial: true
subject: sweep-headroom-754
halves:
  codex: ran
  claude: alternation
findings:
  - {id: C1, severity: High, aim: deliverable, fix_induced: true, component: ci-sweep-shape, disposition: fixed}
  - {id: C2, severity: Medium, aim: deliverable, fix_induced: false, component: ci-sweep-shape, disposition: fixed}
```

**C1 (High): shell indirection writes the seeds without spelling `SEEDS`.** `var=SEE; var+=DS; printf -v "$var"
"0,1,2"` on the schedule gives the sweep three seeds while `--fit` counts two and exits 0 (its own model: ~10,617 s
against 7,380). **fix_induced: true** — the reader it walks past is the one round 1's fold added (the "no other line
names `SEEDS` or `--seeds`" rule, answering r1 C1/F2); a text reader of shell cannot close indirection (`printf -v`,
`declare`, `eval`, `read`), so another such rule would be the next round's finding.
Fix — the check moves to where the seeds are REAL. `scripts/sweep-costs.py` gains `fits()` (the ONE inequality:
`need_s(worst, seeds, ceiling) <= limit*60 - headroom`) and `fit_refusal()` (its CANNOT RUN text: seeds, predicted
seconds, budget, minutes, headroom); `fit_verdicts` now calls `fits`. `scripts/check-plan-code.py` `main()`, on CI with
a shard and a cost table, loads `fit_refusal` from its sibling and asks it with the seeds `--seeds` actually received,
the worst shard of this run's cut (seconds), `SWEEP_TIMEOUT_MINUTES`, `SWEEP_HEADROOM` and `SUITE_TIMEOUT_CEILING`;
a refusal prints and returns rc 2 before any suite runs, and a sibling that cannot be loaded is CANNOT RUN, never a
pass. `--fit` stays as the static early warning; its docstring now states the BOUND (indirection is caught only at
runtime; round-robin shards are unpriced).
Replay: Codex's three lines in a `git archive` copy of the fold — `--fit` still rc 0 (the static bound, stated);
`check-plan-code --mutate . --shard0 0/38 --seeds 0,1,2` with `CI=true`, `GITHUB_EVENT_NAME=schedule`,
`SWEEP_TIMEOUT_MINUTES=125`: REPLAY_THREE; with `--seeds 0,1`: REPLAY_TWO.

**C2 (Medium): a step-level `timeout-minutes` is not seen.** `ci_sweep_shape` now refuses (rc 2) any `timeout-minutes:`
in the sweep job other than the job's own limit line, so a step limit cannot stop the sweep before the budget `--fit`
priced. fix_induced: false (the limit reader predates round 1).

**Red → green.** New cases: sweep-costs 62 → 66 (a step-level timeout refused, as a step key and under a named step;
`fit_refusal` passes 2 seeds and refuses 3 with the predicted seconds and budget; no `--seeds` priced as one run, fits at
65 and refused at 60; `fits` at its boundary). check-plan-code 506 → 509 (`main()` on CI refuses 3 seeds at 60 min, rc 2,
no suite started; runs the same sweep under 2 seeds, rc 0; `sweep_fit_refusal` prices the worst shard in seconds and an
unloadable rule is CANNOT RUN).
**Mutations:** sweep-costs 74 → 80 (2 re-bound to `fits`, 6 new); check-plan-code 370 → 375 (5 new). Results below.

**Phase 6:** NOT armed. It arms on two CONSECUTIVE rounds with fix-induced findings in one component; round 1 had none,
so this round's C1 (ci-sweep-shape) is the first. ⚠ A fix-induced finding in ci-sweep-shape in round 3 WOULD arm it.

MUTATION_RESULTS

Next: round 3, one half by alternation (Claude), the other `REVIEW GAP: codex — alternation`.
