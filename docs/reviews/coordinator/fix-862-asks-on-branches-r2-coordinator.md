# Round 2 — `fix-862-asks-on-branches` — coordinator — Codex NOT CONVERGED: three source gaps to close, one rejected

REVIEW GAP: claude — alternation; one reviewer per round in rounds 2+, the owner's 2026-10-28 answer to backlog #339.

```yaml
round: 2
fixes_nontrivial: true
subject: fix-862-asks-on-branches
halves:
  claude: skipped
  codex: ran
findings:
  - {id: R2-1, severity: HIGH, aim: deliverable, fix_induced: false, component: asks-reader, disposition: fixed}
  - {id: R2-2, severity: HIGH, aim: deliverable, fix_induced: false, component: asks-reader, disposition: fixed}
  - {id: R2-3, severity: HIGH, aim: deliverable, fix_induced: true, component: asks-reader, disposition: fixed}
  - {id: R2-4, severity: MEDIUM, aim: deliverable, fix_induced: false, component: asks-reader, disposition: rejected}
```

Subject `59a4a59d..7dafeeea` (the round-1 fold). Half: `docs/reviews/codex/fix-862-asks-on-branches-r2-codex.md`.
Codex re-ran every round-1 construction against this tree and confirmed each fixed; self-test 722/722; 685 mutation
rows = pin; six new or re-bound mutations each red on their named case.

## Fixed in the round-2 fold

- **R2-1** — review worktrees (`.claude/worktrees/review-*`) are skipped with no NOT READ. Read their changed files like
  any other worktree's; the skip was an optimisation, never a rule.
- **R2-2** — a detached worktree's HEAD is not a tree source, so an ask committed only there vanishes once its branch is
  deleted. Add each worktree's HEAD commit as a tree source, deduplicated by commit id against the refs already read.
- **R2-3 (fix-induced: round 1's brief said "same timeout, inside the deadline", which contradicts itself)** — the fetch
  still gets 60 s and this checkout's own asks are read before the bounded pass. Give the fetch only the time left, and
  move this checkout's read into the same bounded pass; late → the named NOT READ.

## Rejected

- **R2-4** (the parser accepts trailing whitespace and ignores a fenced `## Answer`) — the page reads asks through the
  ask store's own `answered()` (`scripts/check-ask-store.py`), whose docstring states this exact rule and cites the
  spec: a line outside every fence, trailing whitespace and a CR allowed (spec §3, r6 Claude m2). The round-2 prompt's
  "exactly `## Answer`" was shorthand for that rule. A second, stricter rule in the page would be the drift this
  repository's one-rule-one-place principle exists to prevent.

## Stated bounds (not defects, recorded so round 3 does not re-raise them)

- An answer appended on an abandoned, unmerged branch hides an open copy elsewhere. Codex: "the stated design" — the ask
  store's rule is that an ask only grows and a change of mind is appended below the answer.
- A branch already merged into origin/master is not read; master's tip is the authority for what it merged.

## Thrashing check

One fix-induced finding (R2-3) in `asks-reader`. Phase 6 arms on two CONSECUTIVE rounds with fix-induced findings in one
component; round 3 decides. Round 3 is the last round before the cap (from round 4, BLOCKERs only).
