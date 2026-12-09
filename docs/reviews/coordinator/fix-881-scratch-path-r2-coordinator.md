# Round 2 — `fix-881-scratch-path` — coordinator — Codex; NOT CONVERGED (a scratchpad override is read as the wrong directory, silently)

```yaml
round: 2
fixes_nontrivial: true
subject: fix-881-scratch-path
component: check-stalled-work
fix_induced: true
halves:
  codex: ran
  claude: "GAP: alternation — Codex took round 2"
findings:
  - id: R2-CX-M1
    severity: MEDIUM
    disposition: fix
```

REVIEW GAP: claude — alternation

The subject is `bbe32a6e`. The review is `docs/reviews/codex/fix-881-scratch-path-r2-codex.md`. Every round-1 fold held: both mutants go red on their
named cases, no note producer falls through, and all gates are green.

- **R2-CX-M1** (fix-induced, from the R1-CL-L1 rewording): `pick_scratch`'s docstring and the backlog #881 row claim that an unsupported
  setting (`CLAUDE_CODE_SCRATCHPAD_DIR`, or short mode off) still yields NOT CHECKED. That holds only if the wrongly chosen directory is absent. Codex's
  probe sets the override, creates the short directory, and gets no warning while an unfolded review sits in the override. Fix: HONOUR
  `CLAUDE_CODE_SCRATCHPAD_DIR` (it is an explicit path, so there is nothing to guess), and add a case for it. For the short-mode-off setting, state the
  bound truthfully (which directory is read and when that is wrong), with no promise that the hook reports it.

The decision-log bet (r2 finds no BLOCKER/HIGH/MEDIUM) LOST, so the next fold is a fix and a stated bound, not a further rewording.
