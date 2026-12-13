# Round 3 — `subject-s2-backlinks` (backlog #475 slice S2) — coordinator

```yaml
round: 3
fixes_nontrivial: false
subject: subject-s2-backlinks
halves:
  claude: ran
  codex: gap
findings:
  - {id: R3-CL-L1, severity: Low, aim: deliverable, fix_induced: true, component: page-markup-title, disposition: filed}
  - {id: R3-CL-L2, severity: Low, aim: deliverable, fix_induced: false, component: page-markup-title, disposition: filed}
  - {id: R3-CL-L3, severity: Low, aim: deliverable, fix_induced: false, component: page-markup-title, disposition: filed}
```

REVIEW GAP: codex — alternation (round 2 was Codex; round 3 is Claude's turn).

Claude: CONVERGED, three Lows, all filed as backlog #957 (the round cap: this was the third bug hunt). The
self-tests passed (page_markup 316, gen-backlog-page 264, gen-goals-page 104, brief-compose 339,
check-shipping-sets 241); the page_markup sweep killed 152 of 152.

**⛔ THRASHING — Phase 6 ARMS.** R2-CX-L1 (caused by the r1 fold) and R3-CL-L1 (caused by the r2 fold) are both in
`page-markup-title`: two consecutive rounds with fix-induced findings in one component. `check-review-decision.py`
answers ARCHITECTURE_REVIEW, which outranks convergence. The pattern is plain in the findings: `page_title` hand-emulates
HTML5 head parsing (the r1 head bound, then `<template>`, then a stray `</template>`, `<template/>`, `<noscript>`), and
each fix exposes the next edge case. The next step is an architecture review of `page_title`
(`docs/reviews/architecture-review-2026-12-12-page-title.md`), not a fourth patch; then a bug-hunt round 4 over
whatever it changes. S2 does not open its PR until that round is silent on this component.
