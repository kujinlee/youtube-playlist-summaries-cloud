# Round 6 — `prune-batch-landed` (backlog #982) — coordinator — CONVERGED (Codex re-check past the round cap); one finding FILED

```yaml
round: 6
fixes_nontrivial: false
subject: prune-batch-landed
halves:
  codex: ran
  claude: gap
findings:
  - {id: R6-CX-L1, severity: Low, aim: deliverable, fix_induced: true, component: mutation-attribution, disposition: filed}
```

REVIEW GAP: claude — alternation

The Codex half ran on `07812cab7`, which covers the three commits CI drove after round 5:
- `07bcbd89e`: the plan-leak fixture worlds.
- `ac5250234`: the archive-log reader moved into `gen-work-lines.py`.
- `09b2d4abd`: twelve exact mutation expects.

The review is filed at `docs/reviews/codex/prune-batch-landed-r6-codex.md`, VERDICT CONVERGED. It confirmed four things:
- **The move preserves behaviour, clause by clause:** DONE moves only, a later FAILED line, an `archiving` line alone, the recorded HEAD, and a missing or unreadable log.
- **There is one implementation**, and every consumer keeps its own unimportable-reader handling.
- **The mutations moved with the code**, and all 9,369 anchors resolve.
- **The shipping sets hold:** 241/241.

Self-tests: gen-work-lines 49/49, prune-merged-worktrees 181/181, goal-tree 856/856, check-stalled-work 349/349, check-plan-leak 120/120.

## Round cap (`review-method.md` §0 Q4c): FILED, not a BLOCKER

**R6-CX-L1** is filed as **backlog #987**. The retargeted `R2-CX-B2` expect names a broad `collect` case, so an unrelated collect error could claim the kill.

**Why not a BLOCKER:** the NUL split is still pinned, because the mutant goes red and the named case is among the red ones. Only the uniqueness of the credit is weaker. No code that ships changes.

## Q5: thrashing

**NO.** Round 5 had no findings, so this is not two consecutive rounds of fix-induced findings. Phase 6 does not arm.

## The round-6 bet

**LOST.** The failure observation was "any r6 finding whose cause is ac5250234, 07bcbd89e or 09b2d4abd". R6-CX-L1 comes from `09b2d4abd`.

**Next:** push, re-run CI and merge on READY. The only commits after `07812cab7` are this document, the review, its verdict and backlog row 987.
