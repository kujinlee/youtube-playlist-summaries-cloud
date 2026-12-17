# Round 4 — `nightly-dispatch` (backlog #981) — coordinator — CONVERGED (Codex re-check past the round cap); findings FILED

```yaml
round: 4
fixes_nontrivial: false
subject: nightly-dispatch
halves:
  codex: ran
  claude: gap
findings:
  - {id: R4-CX-L1, severity: Low, aim: deliverable, fix_induced: true, component: sweep-gate-night, disposition: filed}
  - {id: R4-CX-L2, severity: Low, aim: deliverable, fix_induced: true, component: sweep-gate-night, disposition: filed}
```

REVIEW GAP: claude — alternation

The Codex half ran on `92336ae66` (the r3 fold `78bfb0ac1`, the two-id case `3a5e5ce5a` and the round-4 bet row) and is filed at
`docs/reviews/codex/nightly-dispatch-r4-codex.md`, VERDICT CONVERGED. It confirmed four things:
- r3's L1 is closed in the normal case: a re-run of a sweep night runs even when today's clock would stand it down.
- A bad timestamp, a missing zone or a hanging `gh` call each lead to RUN.
- A non-master ref stands down before the GET.
- The 78 h bound matches the documented estimates.

Its self-tests passed: sweep-gate 77/77 and session-state 188/188. The anchors resolve.

## Round cap (`review-method.md` §0 Q4c): both findings FILED, neither a BLOCKER

Both are filed as **backlog #986**:
- **R4-CX-L1:** `fetch_run` accepts a record for a different run id, event or branch. `decide` then falls back to the clock.
- **R4-CX-L2:** an empty or missing `GITHUB_RUN_ATTEMPT` makes no GET.

**Why neither is a BLOCKER:** neither input arises in GitHub's normal environment, because GitHub always sets the attempt and the GET names one run id. The worst outcome is one nightly sweep moved by a night. The `session-state.py` STALE line reports that case, and a forced dispatch repairs it. Neither is a loosening of a gate.

## Q5: thrashing

**NO.** Both findings are fix-induced, in `sweep-gate-night`. The previous fix-induced finding, R3-CL-L2, was in `session-state-limit`. So this is not two consecutive rounds of fix-induced findings in ONE component, and Phase 6 does not arm.

## The round-4 bet

**LOST.** The failure observation was "any r4 finding whose cause is 78bfb0ac1 or 3a5e5ce5a". Both Lows are caused by `78bfb0ac1`.

**Next:** run the PR-only gates, push, open the PR and merge on READY, after PR #767 (backlog #980) lands.
