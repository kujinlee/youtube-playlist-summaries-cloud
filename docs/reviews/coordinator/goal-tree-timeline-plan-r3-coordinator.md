# Round 3 — `goal-tree-timeline-plan` (backlog #969) — coordinator — NOT CONVERGED (Claude half); THRASHING → Phase 6

```yaml
round: 3
fixes_nontrivial: true
subject: goal-tree-timeline-plan
halves:
  codex: gap
  claude: ran
findings:
  - {id: R3-CL-M1, severity: Medium, aim: deliverable, fix_induced: true, component: clock-zone, disposition: deferred}
  - {id: R3-CL-M2, severity: Medium, aim: deliverable, fix_induced: true, component: clock-zone, disposition: deferred}
  - {id: R3-CL-M3, severity: Medium, aim: deliverable, fix_induced: true, component: cases, disposition: deferred}
  - {id: R3-CL-L1, severity: Low, aim: deliverable, fix_induced: false, component: cases, disposition: deferred}
```

REVIEW GAP: codex — alternation (round 3 is the Claude half; owner 2026-10-28).

The Claude half was reviewed on `7f92f1af4`, which is the r2 fold `48c7b102c` plus the round-3 decision-log row. The review is `docs/reviews/claude/goal-tree-timeline-plan-r3-claude.md`. It found 3 Medium and 1 Low. The verdict was recorded at the reviewed head.

**The Q5 thrashing call, answered per finding** (`docs/review-method.md` Q5 and the shapes table):
- **M1 — fix-induced.** The r2 fold's Task 8 Step 4 passes `now` where it should pass the aware instant `clk`. This re-opens r2 Codex H1, in the same component, clock-zone.
- **M2 — fix-induced.** The r2 fold made the build instant aware, but left stored stamps process-local. Under TZ=UTC, a plan 30 h old shows no warning. Same component, clock-zone.
- **M3 — fix-induced.** The r2 fold's T1h branch masks mutation T1e. Component: cases.
- **L1 — not fix-induced.** It predates r2.

That is 3 of 4 findings fix-induced. r2 was 10 of 10. Severity held at Medium, and M1 re-opens a fixed High. **Thrashing: two consecutive rounds whose findings came from the previous round's fix, in clock-zone (r2 H1 → r3 M1, M2).** The r3 decision-log bet named "any r3 finding whose cause is the r2 fold" as its failure observation. **The bet LOST.**

**Next step: the Phase 6 architecture review, not round 4.** It is briefed to test one time representation at every seam: parse once into aware UTC, convert to America/Los_Angeles only to label a day, and refuse naive datetimes at every boundary, against at least one alternative. It will also state a pre-agreed retreat. All four r3 findings are **deferred to the fold that applies the Phase 6 redesign.** Patching M1 and M2 in place would be the fourth patch to the same component.

The review was started at 02:05 and stopped at 02:07 under the 5-hour block cap ("at most 2 agents, no new Fable agent"). It restarts after the block resets at 04:10. Output: `docs/reviews/architecture-review-2026-12-17-goal-tree-timeline.md`.
