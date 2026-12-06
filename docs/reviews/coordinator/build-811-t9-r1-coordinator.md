# Round 1 — `build-811-t9` — coordinator

```yaml
round: 1
fixes_nontrivial: true
subject: build-811-t9
halves:
  claude: ran
  codex: ran
findings:
  - {id: R1-B1, severity: BLOCKER, aim: deliverable, fix_induced: false, component: capacity-price, disposition: fix}
  - {id: R1-B2, severity: BLOCKER, aim: deliverable, fix_induced: false, component: capacity-docs, disposition: fix}
  - {id: R1-CL-M2, severity: MEDIUM, aim: deliverable, fix_induced: false, component: capacity-docs, disposition: fix}
  - {id: R1-CL-L1, severity: LOW, aim: deliverable, fix_induced: false, component: capacity-docs, disposition: fix}
  - {id: R1-CL-L2, severity: LOW, aim: deliverable, fix_induced: false, component: capacity-docs, disposition: fix}
```

Subject `45243546..71bcb363` (Task 9 Steps 1–5). Both halves NOT CONVERGED. Held, by both: the override name, the
refused commands, the CI step (in `verify`, beside `check-agent-long-call self-test`, same Python, nothing swallows
its rc), the pins 315/132/170, the restored Task 6 r1 source entry (price became 114 at `a0b86601`).

- **R1-B1 (BLOCKER; Codex BLOCKER, Claude F3 MEDIUM — the higher label holds)**: `scripts/sweep-costs.json`'s
  ci-capacity price stays 114 while Step 2's own rule gives ceil(79.28 × 1.44) = 115. The builder applied "re-price
  if grew > 1 s", which Step 2 states for the OTHER two scripts only. **Fix:** price 115 (control, recontrol,
  mutation), with the hand-timed line saying so; append the `scripts/sweep-growth.jsonl` row the gate then owes; run
  `sweep-costs.py --fit` — if it no longer fits 63 shards, add the 64th the same way Task 8 added the 63rd (matrix,
  `heavy_jobs_per_heavy_run`, row-9 pins, mutation name, wave comment). Codex also notes two OLD source entries whose
  text rounds down (28.5 × 1.44 → 41, 27.7 × 1.44 → 39): correct the text to what rounding up gives only if the
  price they set was later superseded; never change history silently — say "(rounded down in error; superseded)".
- **R1-B2 (BLOCKER; Codex BLOCKER, Claude F1 MEDIUM)**: the full row in `docs/process-checklists.md` says
  `gh workflow run` and `gh pr merge` are "printed"; the hook returns `"ADMIT", [], []` for both
  (`scripts/ci-capacity.py:2363`; self-test T5 row 7, row 27's control). An instruction that misleads. **Fix:** say
  they pass silently (the spec §5.1 table's word "printed" is wrong for the hook; keep the doc true to the code).
- **R1-CL-M2 (MEDIUM)**: the row quotes layer 4's line as "more heavy runs than the limit"; the real line starts
  `OVER-CAPACITY ci … heavy CI runs in flight, limit N:` (`scripts/check-stalled-work.py:2293`). **Fix:** quote the
  real prefix.
- **R1-CL-L1 (LOW)**: the reworded draft-PR rule trusts `--status`, which counts GitHub's runs and not reservations,
  so for up to 600 s it can show none in flight while the gate refuses. **Fix:** add "(a reservation can still refuse
  it for up to 600 s; `--status` counts GitHub's runs only)" in the checklists row; the dev-process pointer stays one
  line.
- **R1-CL-L2 (LOW)**: the row says a hook killed at its 60 s timeout shows NOT RUN; nothing of ours prints then (the
  wrapper dies with it). **Fix:** say the harness's timeout message is all that shows.

NOT RUN in round 1: Step 3's registries by the Claude half (the load was 15; the builder ran them, rc 0 each).
Phase 6 not armed (round 1). Next: one fresh fold agent; round 2 = ONE half (alternation).
