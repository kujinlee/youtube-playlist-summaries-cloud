# Round 3 — `build-811-s1b-t11` — coordinator — THRASHING: Phase 6 convened

REVIEW GAP: claude — alternation; one reviewer per round in rounds 2+, the owner's 2026-10-28 answer to backlog #339.

```yaml
round: 3
fixes_nontrivial: true
subject: build-811-s1b-t11
halves:
  claude: "GAP: alternation, one reviewer per round in rounds 2+ (backlog #339)"
  codex: ran
findings:
  - {id: R3-H1, severity: HIGH, aim: deliverable, fix_induced: true, component: post-hook, disposition: fixed}
  - {id: R3-M1, severity: MEDIUM, aim: deliverable, fix_induced: true, component: post-hook, disposition: fixed}
  - {id: R3-M2, severity: MEDIUM, aim: deliverable, fix_induced: true, component: post-hook, disposition: fixed}
  - {id: R3-L1, severity: LOW, aim: instrument, fix_induced: true, component: post-hook, disposition: fixed}
```

Subject `04329eb6..47e1a69e` (the round-2 fold). Half: `docs/reviews/codex/build-811-s1b-t11-r3-codex.md`.
No BLOCKER; the self-test passes (772/772).

**THRASHING is armed** (`docs/dev-process.md`, Phase 6): round 2's findings came mostly from round 1's fold, and
round 3's all come from round 2's fold, in one component (the post hook: `.claude/hooks/ci-capacity-post.sh` and
`scripts/ci-capacity.py --post-hook`). No round-3 fold is dispatched; an architecture review of that component is
convened and these findings are its input. Its decision (REDESIGN, candidate C) was built in 432098c1, which removes the cause of all four; each is `fixed`.

- **R3-H1**: the shell fast path resolves the pending-cancels file with the ambient `GIT_*` environment, which the
  Python side strips (`child_env`); with `GIT_DIR` pointing elsewhere a real pending cancel is skipped in silence.
- **R3-M1**: the fast path's `git rev-parse` has no timeout, so the 46 s worst case is not a bound (R2-L1 not fully fixed).
- **R3-M2**: the sha filter keeps only runs on the PR's current head, so an older head's run still in flight is left
  running; the run's PR and head repository are never identified (the latter pre-existing).
- **R3-L1**: mutation `t11-record-matched-by-command-text-and-cwd` was re-bound to a branch-and-remote selection and no
  longer tests what its name says.

**The pattern the review is asked about:** each fold added a second place that decides something the first already
decided — a shell copy of the pending-file path, a second git timeout budget, a second run-identity rule — and each
copy disagrees with the original at an edge.
