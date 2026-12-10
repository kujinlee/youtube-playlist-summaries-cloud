# Round 1 — `fix-840-stalled-lows` — coordinator — both halves; no BLOCKER, the cancel advice can name the only live run

```yaml
round: 1
fixes_nontrivial: true
subject: fix-840-stalled-lows
halves:
  claude: ran
  codex: ran
findings:
  - {id: X1-M1, severity: Medium, aim: deliverable, fix_induced: false, component: capacity-advice, disposition: fixed}
  - {id: CL1-L1, severity: Low, aim: deliverable, fix_induced: false, component: capacity-advice, disposition: fixed}
  - {id: X1-L1, severity: Low, aim: deliverable, fix_induced: false, component: self-test, disposition: fixed}
  - {id: CL1-L2, severity: Low, aim: deliverable, fix_induced: false, component: self-test, disposition: fixed}
  - {id: CL1-L3, severity: Low, aim: deliverable, fix_induced: false, component: docstring, disposition: fixed}
  - {id: CL1-L4, severity: Low, aim: deliverable, fix_induced: false, component: docstring, disposition: fixed}
```

**Q0:** three local changes to the stalled-work report: the heavy-run count (backlog #840), the wait on a killed child's pipes
(backlog #841) and the age's stated bound (backlog #842). Instrument: the self-test, its mutations, and a fake `gh`.

**Subject:** the code at `3d26db44`. Reviews: `docs/reviews/codex/fix-840-stalled-lows-r1-codex.md` (NOT CONVERGED) and
`docs/reviews/claude/fix-840-stalled-lows-r1-claude.md` (CONVERGED).

**`disposition: fixed` records what the fold is briefed to do; it is true once that fold lands.**

- **X1-M1 and CL1-L1** are one defect seen from two sides: the two reads are taken at different moments, and the line can keep
  a finished run and name the only live one for cancelling. The higher grade stands. **Decided:** the count stays equal to the
  gate's; when the reads disagree about a counted run, the line gives no cancel command and names the run to check.
  The reads disagree when the status read holds a run the recent read calls `completed`, or when only the recent read holds a
  run and its status is one the status read asks for.
- **X1-L1, CL1-L2.** Three cases pass with the behaviour they name broken. Each gets the fixture its reviewer names.
- **CL1-L3, CL1-L4.** Two docstring bounds are false: the hook's 8-line cap can cut the count line, and a child that floods its
  output overruns by more than 1 s. The text is corrected; the code is not changed for them.

**Not covered by either half:** Linux, real GitHub answers, and most of the manifest's mutations.

**Next:** round 2, one half (Codex), on the fold.
