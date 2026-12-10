# Round 1 — `comp-suite-s4-gate` — coordinator — both halves; one BLOCKER: the section rule matches text, not tags

```yaml
round: 1
fixes_nontrivial: true
subject: comp-suite-s4-gate
halves:
  claude: ran
  codex: ran
findings:
  - {id: X1-H1, severity: High, aim: deliverable, fix_induced: false, component: page-type-gate, disposition: fixed}
  - {id: CL1-M1, severity: Medium, aim: deliverable, fix_induced: false, component: page-type-gate, disposition: fixed}
  - {id: CL1-M2, severity: Medium, aim: deliverable, fix_induced: false, component: page-type-gate, disposition: fixed}
  - {id: CL1-L1, severity: Low, aim: deliverable, fix_induced: false, component: page-markup, disposition: declined}
  - {id: CL1-L2, severity: Low, aim: deliverable, fix_induced: false, component: page-type-gate, disposition: fixed}
  - {id: CL1-L3, severity: Low, aim: deliverable, fix_induced: false, component: page-type-gate, disposition: fixed}
```

**Q0:** a new gate: every explainer page declares a type and obeys that type's rules (comprehensibility suite, Tasks 11-13).
Instrument: the gate's self-test and mutations, and pages built to get past it.

**Subject:** `bbf165cf`. Reviews: `docs/reviews/claude/comp-suite-s4-gate-r1-claude.md` (NOT CONVERGED) and
`docs/reviews/codex/comp-suite-s4-gate-r1-codex.md` (NOT CONVERGED).

**`disposition: fixed` records what the fold is briefed to do; it is true once that fold lands.**

- **X1-H1 (BLOCKER) and CL1-M1** are one defect, graded differently; the higher grade stands. The rule against a NEEDS YOU or
  agenda section looks for literal text, so a page whose `class` is not the first attribute passes, and a harmless class that
  starts with `needs` fails. The fold reads section tags with an HTML parser and compares whole class names.
- **CL1-M2.** The rule skips pages on the legacy list, which are 79 of the 86 tracked, and the closures of backlog #473 and
  backlog #479 do not say so. The fold applies this one rule to every page; by the review, no tracked page turns red.
- **CL1-L2.** The check on `-brief-` names ignores capitals. **CL1-L3.** A page behind a linked directory is not seen.
- **CL1-L1** (declined). A type declared only inside `<template>`, `<noscript>` or `<svg>`, or on a tag with two `name`
  attributes, is accepted. The parser is shared and behaves the same on master, and no page builder here writes that. Stated
  as a bound.

**Next:** round 2, one half (Codex), on the fold.
