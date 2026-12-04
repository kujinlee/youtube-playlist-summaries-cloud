# Round 9 — `plan-811` — coordinator — ANSI-C quoted start words slipped past the trigger; `$'…'` now decoded

```yaml
round: 9
fixes_nontrivial: true
subject: plan-811
halves:
  codex: skipped
  claude: ran
findings:
  - {id: R9-1, severity: Blocking, aim: deliverable, fix_induced: true, component: classifier, disposition: fixed}
  - {id: R9-2, severity: Medium, aim: deliverable, fix_induced: false, component: classifier, disposition: filed}
  - {id: R9-3, severity: Low, aim: deliverable, fix_induced: false, component: classifier, disposition: filed}
```

REVIEW GAP: codex — alternation (round 9 is the Claude half).

Claude reviewed `7902edb3`: `docs/reviews/claude/plan-811-r9-claude.md`, 1 BLOCKER, 1 Medium, 1 Low, NOT CONVERGED.
R9-1: `$'\x67h' pr create` and `$'\x67it' pu$'\x73'h origin feat` ran gh / git push under real bash and were trigger-free; P20 had listed
`$'…'` under expansions, but bash's manual lists it under QUOTING, so it is a literal spelling (fix-induced by P20). Fold `4634d531` decodes every
`$'…'` body as bash does before the splice; an undecodable escape counts as a trigger. Measured (prototype corpus, counts only): 3,078 / 1,287
`unread` (3.21%) before and after.

Under the round cap R9-2 (git's exec-path `.../git-core/git-push` pushes, trigger-free) and R9-3 (`git send-pack`, not in Bounds) are FILED as
backlog rows with the plan PR.
