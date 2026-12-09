# Round 1 — `fix-881-scratch-path` — coordinator — both halves; NOT CONVERGED (the sweep-growth gate refuses; a starred case cannot see the regression it guards)

```yaml
round: 1
fixes_nontrivial: true
subject: fix-881-scratch-path
halves:
  claude: ran
  codex: ran
findings:
  - id: R1-CL-B1
    severity: BLOCKER
    disposition: fix
  - id: R1-CL-M1
    severity: MEDIUM
    disposition: fix
  - id: R1-CX-L1
    severity: LOW
    disposition: fix
  - id: R1-CL-L1
    severity: LOW
    disposition: fix
  - id: R1-CL-L3
    severity: LOW
    disposition: fix
  - id: R1-CL-L2
    severity: LOW
    disposition: accept
```

The subject is `cf78c59e`. The reviews are `docs/reviews/claude/fix-881-scratch-path-r1-claude.md` and
`docs/reviews/codex/fix-881-scratch-path-r1-codex.md`. Both halves verified the scratchpad derivation itself. The Claude half
checked it against the installed harness binary, which gives `001930516083` for this session.

- **R1-CL-B1 / R1-CX-H1** (found by both halves): `check-sweep-growth.py --base 21cc64a0` REFUSES the branch (+81.8 s, allowance 0). The fix adds about
  13 s per mutation, which is large. Before adding a ledger row, the fold looks for cheaper cases: make the short-scratchpad worlds share their setup.
- **R1-CL-M1:** the starred short-layout case builds only the short directory. A real session also has the legacy session
  folder, so a regression that checks that folder instead of its `scratchpad` passes all 333 cases. Build the folder in the case and add the mutation.
- **R1-CX-L1:** the summary (`check-stalled-work.py:1072`) attributes an unknown note to the wrong check when the unknown code contains a known note's text.
- **R1-CL-L1:** `pick_scratch`, its docstring and the backlog row state the default branch as the whole rule (the harness's off-mode and
  `CLAUDE_CODE_SCRATCHPAD_DIR` override are left out). Reword.
- **R1-CL-L3:** removing `shape()` on an unknown note code survives. Add an unsafe or over-long code case.
- **R1-CL-L2** (ACCEPTED): `lexists` → `isdir` survives, and the two are close to equivalent for this use. No change.
