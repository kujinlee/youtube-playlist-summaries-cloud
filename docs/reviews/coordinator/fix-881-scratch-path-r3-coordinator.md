# Round 3 — `fix-881-scratch-path` — coordinator — Claude; NOT CONVERGED, THRASHING (redesign: an override the hook cannot verify is NOT CHECKED)

```yaml
round: 3
fixes_nontrivial: true
subject: fix-881-scratch-path
component: check-stalled-work
fix_induced: true
halves:
  claude: ran
  codex: "GAP: alternation — Claude took round 3"
findings:
  - id: R3-CL-M1
    severity: MEDIUM
    disposition: fix
  - id: R3-CL-L1
    severity: LOW
    disposition: fix
  - id: R3-CL-L2
    severity: LOW
    disposition: fix
```

REVIEW GAP: codex — alternation

The subject is `14897bce`. The review is `docs/reviews/claude/fix-881-scratch-path-r3-claude.md`. All gates are green, and the r2 mutation goes red
on its own case.

**THRASHING.** Round 2's finding was caused by round 1's fold, and all three of round 3's findings were caused by round 2's fold, all in the scratchpad
resolution of `check-stalled-work.py`. Two consecutive rounds have fix-induced findings, so this is the arming condition. The answer, as for
`fix-866-874-watchdog-lows`, is a REDESIGN that removes the guessing, not another rewording:

- **R3-CL-M1:** the harness (2.1.336) honours `CLAUDE_CODE_SCRATCHPAD_DIR` only under conditions the hook cannot fully see. "Read it as given"
  therefore guesses again. Redesign: when the variable is set and non-empty and `--scratch` is absent, the hook does NOT read the scratchpad. It
  emits the existing NOT CHECKED note, naming the variable and saying that `--scratch` names the real path. Nothing is guessed, and the failure is loud.
- **R3-CL-L1:** add cases that pin `--scratch` winning over the variable and the variable mattering only under `--hook`.
- **R3-CL-L2:** the `pick_scratch` bound and the backlog #881 row describe a miss the code cannot produce. Restate it as the real divergence: with
  short mode off, a stale short-layout folder can be read and report reviews the harness no longer uses.

Per the round cap, round 4 (Codex) FILES anything below a BLOCKER.
