# Round 3 — `plan-471-status` (backlog #471 plan) — coordinator

```yaml
round: 3
fixes_nontrivial: true
subject: plan-471-status
halves:
  claude: gap
  codex: ran
findings:
  - {id: R3-CX-1, severity: High, aim: deliverable, fix_induced: true, component: status-plan-migration-window, disposition: filed}
  - {id: R3-CX-2, severity: High, aim: deliverable, fix_induced: true, component: status-plan-owner-answer, disposition: filed}
  - {id: R3-CX-3, severity: High, aim: deliverable, fix_induced: true, component: status-plan-owner-answer, disposition: filed}
  - {id: R3-CX-4, severity: Medium, aim: deliverable, fix_induced: true, component: status-plan-owner-answer, disposition: filed}
  - {id: R3-CX-5, severity: High, aim: deliverable, fix_induced: true, component: status-plan-count-pin, disposition: filed}
  - {id: R3-CX-6, severity: High, aim: deliverable, fix_induced: true, component: status-plan-migration-window, disposition: filed}
  - {id: R3-CX-7, severity: Medium, aim: deliverable, fix_induced: true, component: status-plan-readers-agree, disposition: filed}
  - {id: R3-CX-8, severity: Medium, aim: deliverable, fix_induced: true, component: status-plan-readers-agree, disposition: filed}
  - {id: R3-CX-9, severity: Low, aim: deliverable, fix_induced: true, component: status-plan-migration-window, disposition: filed}
```

## REVIEW GAP: claude — alternation (and the coordinator-fold exception: the round after a coordinator fold goes to Codex)

Codex: NOT CONVERGED (5 High, 3 Medium, 1 Low; all 9 fix_induced).
R2-CX-1, R2-CX-3 and R2-CX-6 are recorded closed by Codex; R2-CX-2, 4, 5, 7 and 8 are recorded only partly closed.
The round-3 bet (decision-log row written before this round) FAILED: Highs caused by the r2 fold.

## THRASHING — Phase 6 is ARMED

Round 2's eight findings: seven fix_induced, caused by the round-1 fold. Round 3's nine: all fix_induced, caused by
the round-2 fold. Two consecutive rounds whose findings came from the previous round's own fix, in one component —
the dev-process arming condition, met. Round 3 is also the round cap (review-method §0 Q4c).

**The component, by total appearances** (r2 + r3): `status-plan-owner-answer` 6, `status-plan-legacy-reader` /
`status-plan-migration-window` 2 + 3 = 5 (the same concern under two names — how the migration reads a backlog that
moves between the ask and the landing), `status-plan-readers-agree` 4, `status-plan-count-pin` 2. Every one of the
owner-answer, migration-window and count-pin findings is the SAME problem: **keeping a one-time owner ask valid while
`docs/backlog.md` keeps changing under it.** Round 1 answered it with an archived reader and a blob; round 2 with
per-row pins, revision chains and a hand-written addendum; each answer grew new machinery that the next round broke.

**Can a redesign remove it?** Plausibly yes, and that is the question the architecture review is convened on — not
a fourth patch. Candidate shapes the review should weigh, not a decision: (a) shrink the window to nothing — build
and review all of S2 on fixtures first, then produce the ask, take the answer and run the migration at ONE commit,
landing it before anything else touches the file (a frozen-file precondition, refused otherwise, a fresh full ask
being the only recovery, never a revision chain); (b) make the facet word a per-row edit by the FILER going forward
and migrate in bulk only the clean rows, leaving the owner's rows open-with-a-flag until answered; (c) something
the review finds. The readers-agree findings (R3-CX-7, R3-CX-8) are test-construction defects in Task 5/7 cases and
are NOT part of the thrash; they go to whoever rewrites those cases.

**Disposition:** all nine are `filed` — into the Phase 6 architecture review of this plan (its document lists each and rules on it); none is folded by patch. The plan is
NOT converged and is NOT opened as a PR. The Post-Plan Gate stays armed.

REDESIGNED → plan-471-status-redesign. Phase 6 (`docs/reviews/coordinator/architecture-review-2026-12-13-backlog-status-migration.md`) replaced the one-commit owner ask with a pending set that only shrinks (design c); fold `3c1d40532`, reviewed as `plan-471-status-redesign-r1`.
