# Redesign round 1 — `plan-471-status-redesign` (backlog #471 plan, design c) — coordinator

```yaml
round: 1
fixes_nontrivial: true
subject: plan-471-status-redesign
halves:
  claude: ran
  codex: ran
findings:
  - {id: R1-CX-1, severity: BLOCKER, aim: deliverable, fix_induced: false, component: status-redesign-gate, disposition: fixed}
  - {id: R1-CX-2, severity: High, aim: deliverable, fix_induced: false, component: status-redesign-gate, disposition: fixed}
  - {id: R1-CX-3, severity: High, aim: deliverable, fix_induced: false, component: status-redesign-apply, disposition: fixed}
  - {id: R1-CX-4, severity: High, aim: deliverable, fix_induced: false, component: status-redesign-row-key, disposition: fixed}
  - {id: R1-CX-5, severity: High, aim: deliverable, fix_induced: false, component: status-redesign-apply, disposition: fixed}
  - {id: R1-CX-6, severity: High, aim: deliverable, fix_induced: false, component: status-redesign-ask, disposition: fixed}
  - {id: R1-CX-7, severity: High, aim: deliverable, fix_induced: false, component: status-redesign-readers-agree, disposition: fixed}
  - {id: R1-CX-8, severity: Medium, aim: deliverable, fix_induced: false, component: status-redesign-verify, disposition: fixed}
  - {id: R1-CX-9, severity: Medium, aim: deliverable, fix_induced: false, component: status-redesign-gate, disposition: fixed}
  - {id: R1-CL-H1, severity: High, aim: deliverable, fix_induced: false, component: status-redesign-binding, disposition: fixed}
  - {id: R1-CL-H2, severity: High, aim: deliverable, fix_induced: false, component: status-redesign-task-order, disposition: fixed}
  - {id: R1-CL-H3, severity: High, aim: deliverable, fix_induced: false, component: status-redesign-binding, disposition: fixed}
  - {id: R1-CL-M1, severity: Medium, aim: deliverable, fix_induced: false, component: status-redesign-gate, disposition: fixed}
  - {id: R1-CL-M2, severity: Medium, aim: deliverable, fix_induced: false, component: status-redesign-gate, disposition: fixed}
  - {id: R1-CL-M3, severity: Medium, aim: deliverable, fix_induced: false, component: status-redesign-apply, disposition: fixed}
  - {id: R1-CL-M4, severity: Medium, aim: deliverable, fix_induced: false, component: status-redesign-tests, disposition: fixed}
  - {id: R1-CL-M5, severity: Medium, aim: deliverable, fix_induced: false, component: status-redesign-readers-agree, disposition: fixed}
  - {id: R1-CL-M6, severity: Medium, aim: deliverable, fix_induced: false, component: status-redesign-open-questions, disposition: fixed}
  - {id: R1-CL-M7, severity: Medium, aim: deliverable, fix_induced: false, component: status-redesign-open-questions, disposition: fixed}
  - {id: R1-CL-L1, severity: Low, aim: deliverable, fix_induced: false, component: status-redesign-page, disposition: fixed}
  - {id: R1-CL-L2, severity: Low, aim: deliverable, fix_induced: false, component: status-redesign-record, disposition: fixed}
  - {id: R1-CL-L3, severity: Low, aim: deliverable, fix_induced: false, component: status-redesign-open-questions, disposition: fixed}
  - {id: R1-CL-L4, severity: Low, aim: deliverable, fix_induced: false, component: status-redesign-tests, disposition: fixed}
  - {id: R1-CL-L5, severity: Low, aim: deliverable, fix_induced: false, component: status-redesign-apply, disposition: fixed}
  - {id: R1-CL-L6, severity: Low, aim: deliverable, fix_induced: false, component: status-redesign-tests, disposition: fixed}
  - {id: R1-CL-L7, severity: Low, aim: deliverable, fix_induced: false, component: status-redesign-record, disposition: fixed}
```

Both halves ran concurrently on the Phase 6 fold `3c1d40532` (new material: a redesign restarts the count).
Codex: NOT CONVERGED — 1 BLOCKER, 6 High, 2 Medium (`docs/reviews/codex/plan-471-status-redesign-r1-codex.md`).
Claude: NOT CONVERGED — 3 High, 7 Medium, 7 Low (`docs/reviews/claude/plan-471-status-redesign-r1-claude.md`);
it re-ran the case 5.2 and 7.1 harnesses (each named mutation red) and checked every sum (77 cases, 55 mutations,
pins 8→14→26→6). Codex R1-CX-7 disputes the 7.1 ADD coverage for binary readers; the fold resolves it by testing
wrong-value and outside-universe separately, so neither reading is relied on.

**The two halves agree on the central gap** (R1-CX-1/CX-2 with R1-CL-M1/M2): the gate proves an answer is ON FILE,
not that the row's word IS that answer, and a pending row can change meaning while it waits. The fold makes the
gate verify each departing key: ask lists the row, base row matches the ask's recorded pin, head row is exactly the
answer applied to that base row; and any edit to a pending row's bytes is refused unless it is that application
(or a deletion).

**Disposition:** all 26 `fixed`, by one fresh fold agent working from both review documents. Not a BLOCKER-only
filing: round 1 of new material is below the cap. Round 2 is ONE half (alternation) and needs the decision-log row
first.
