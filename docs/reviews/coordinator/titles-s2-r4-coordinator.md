# Round 4 — `titles-s2` (backlog #967 slice S2) — coordinator — CONVERGED; past the round cap, findings FILED

REVIEW GAP: claude — alternation (round 4 runs ONE half; Claude ran round 3).

```yaml
round: 4
fixes_nontrivial: false
subject: titles-s2
halves:
  claude: gap
  codex: ran
findings:
  - {id: R4-CX-M1, severity: Medium, aim: deliverable, fix_induced: false, component: refresh-route, disposition: filed}
  - {id: R4-CX-L1, severity: Low, aim: deliverable, fix_induced: false, component: self-test, disposition: filed}
  - {id: R4-CX-L2, severity: Low, aim: deliverable, fix_induced: false, component: title-pass-deadline, disposition: filed}
  - {id: R4-CX-I1, severity: Info, aim: deliverable, fix_induced: false, component: title-pass-token, disposition: declined}
```

Codex reviewed the slice and the round-2 and round-3 folds. Its verdict is **CONVERGED**: one Medium, two Lows and one
Info, with no BLOCKER or High. This is round 4, past the round cap (review-method §0 Q4c), so only a BLOCKER would
change code. Everything else is filed.

- **M1 — filed as backlog #974.** A Refresh made while another build holds `LOCK` runs its pass, paying for the
  model calls, and then answers 409. This comes from Task 4's ordering, not from a fold.
- **L1 and L2 — filed together as backlog #975.**
  - L1: case 4.23 passes no `--title-end`, so mutations 125 and 126 can die for the wrong reason.
  - L2: a wall clock stepping backward can stretch the child's cutoff. The parent's limit still kills the group.
- **I1 — declined.** This is the round-2 H2 bound, which Codex restates. It is already written in `pass_main`,
  `_claim_token` and the plan.

## Was any of this caused by round 3's fix?

No. review-method.md asks of each finding: *did the previous round's fix cause this?* Round 3's fix changed two
docstrings and one plan sentence; it touched no code. Both Lows are in code from the round-1 fold:
`git log -S'4.23'` and `git log -S'def child_end'` both name `afeccb190`. They were present, unreported, through
rounds 2 and 3. So `fix_induced` is false for all four, and this round does not extend a thrashing run.
