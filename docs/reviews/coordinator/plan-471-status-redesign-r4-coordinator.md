# Redesign round 4 — `plan-471-status-redesign` (backlog #471 plan, design c) — coordinator

```yaml
round: 4
fixes_nontrivial: false
subject: plan-471-status-redesign
halves:
  claude: gap
  codex: ran
findings:
  - {id: R4-CX-1, severity: Low, aim: deliverable, fix_induced: true, component: status-redesign-gate, disposition: filed}
  - {id: R4-CX-2, severity: Low, aim: deliverable, fix_induced: true, component: status-redesign-tests, disposition: filed}
```

REVIEW GAP: claude — alternation (round 4 is one half; the Claude half reviewed round 3).

Codex reviewed the round-3 fold `e045e7f54` and returned **CONVERGED**: no BLOCKER, two Lows
(`docs/reviews/codex/plan-471-status-redesign-r4-codex.md`). It judged F1–F7 closed and named the plan line for each.
It extracted and ran both fenced harnesses: every named mutation in 5.2 and 7.1/7.2 went red. It reconciled every total:
96 cases, 82 mutations, pins 8 → 15 → 46 → 48 → 46 → 7, and 2 + 62 deleted.

**The bet of 23:18 held**: round 4 found no BLOCKER.

**Round cap** (`review-method.md` §0 Q4c): this is the 4th bug hunt, so both Lows are FILED as backlog #962, to be applied
when Task 3 and Task 5 are built, and the plan does not change. They are:
- R4-CX-1: `git_show_record` reads a git read failure as an absent record.
- R4-CX-2: case 5.18 does not assert that the copy's row 8 is refused, so a union of pins would pass.

**Thrashing:** both Lows are fix-induced, but neither passes the redesign test. Each is a one-clause case or adapter
detail that a different design would not remove: branch coverage, not mechanism. The plan leaves review here.
