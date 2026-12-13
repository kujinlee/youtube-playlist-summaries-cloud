# Round 2 — `subject-s2-backlinks` (backlog #475 slice S2) — coordinator

```yaml
round: 2
fixes_nontrivial: true
subject: subject-s2-backlinks
halves:
  codex: ran
  claude: gap
findings:
  - {id: R2-CX-L1, severity: Low, aim: deliverable, fix_induced: true, component: page-markup-title, disposition: fixed}
  - {id: R2-CX-L2, severity: Low, aim: deliverable, fix_induced: true, component: page-markup-subject-pages, disposition: fixed}
```

REVIEW GAP: claude — alternation (round 1 ran both halves; round 2 is Codex's turn).

Codex: NOT CONVERGED, two Lows, both caused by the r1 fold. No Medium or higher. Self-tests 314/264/104 passed;
shipping `--map` reported 0 gaps (its self-test and `--closure` were NOT run by Codex: no node_modules; the fold ran
all four green with node_modules linked).

**Thrashing check (dev-process Phase 6):** round 1's findings were not fix-induced, so this is the FIRST round with
fix-induced findings, not the second consecutive one. Phase 6 does not arm.

**Plan for the r2 fold (one agent):**
- **R2-CX-L1** — `page_title`'s head scan stops at a `<div>` inside a head `<template>`, so the title after it is
  lost (pre-fold returned it). Skip a `<template>`'s content while scanning the head; add a case with the adjacent
  negative (a body `<div>` still ends the scan).
- **R2-CX-L2** — no case observes that `subject_pages` reads at most the cap: an unbounded read followed by the same
  size check passes all 314. Add a case that observes the bytes requested at the call site (an injected reader or
  a counting fd), plus the mutation that removes the bound at the caller.
