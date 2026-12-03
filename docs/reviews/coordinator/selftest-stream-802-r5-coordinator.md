# Round 5 — `selftest-stream-802` — coordinator — a second signal nested in the bounded write; the handler now ignores both

REVIEW GAP: codex — alternation (round 4 ran Codex; round 5 runs Claude only).

```yaml
round: 5
fixes_nontrivial: false
subject: selftest-stream-802
halves:
  codex: gap
  claude: ran
findings:
  - {id: CB1, severity: High, aim: deliverable, fix_induced: true, component: interrupt_handler, disposition: fixed}
  - {id: CM1, severity: Medium, aim: instrument, fix_induced: true, component: self-test, disposition: filed}
  - {id: CL1, severity: Low, aim: instrument, fix_induced: true, component: self-test, disposition: filed}
  - {id: CL2, severity: Low, aim: instrument, fix_induced: true, component: self-test, disposition: filed}
```

Claude reviewed `e577e3e4` (round 4's fold). Review: `docs/reviews/claude/selftest-stream-802-r5-claude.md`. VERDICT:
NOT CONVERGED. Past the cap (§0 Q4c), so only the BLOCKER is fixed; the rest is filed as backlog #806.

- **CB1** (reviewer: BLOCKER; recorded High, **fixed**, fix-induced): a second SIGINT/SIGTERM during the bounded write
  ran a nested `_on_interrupt`, which timed out on the lock the outer one held and `_exit`ed, so the outer `finally`
  never restored stderr's blocking mode — a flag on a file description SHARED with the parent. The reviewer reproduced
  it (two SIGINTs 0.3 s apart: parent's `get_blocking` False after). Recorded High rather than BLOCKER: exit 2 still
  happens on both paths; the damage is a leaked flag and one false line. **Fixed:** the installed handler is now
  `_on_signal`, which sets both signals to `SIG_IGN` before calling `_on_interrupt` (which always ends in `_exit`, so
  nothing needs them back). This also removes the nested handler's false "NO suite's process group was killed" line.
  Case `backlog #802 r5 CB1` records both dispositions at the moment `_on_interrupt` is entered; one mutation (the
  ignore removed), pin 52 -> 53.
- **CM1, CL1, CL2** (test-side gaps, each measured by a surviving hand mutation): **filed** as backlog #806.

`fixes_nontrivial: false`: two `signal.signal` calls ahead of an existing call, proven by a case and a mutation.
**Thrashing:** CB1 is a fix-induced High, caused by round 4's fix. Round 4's High (XB2) was NOT fix-induced, so this
is the first round with a fix-induced High, not the second consecutive one. Phase 6 does not arm. A round 6 (Codex,
alternation) runs only on this delta.
