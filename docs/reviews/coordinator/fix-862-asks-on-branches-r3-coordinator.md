# Round 3 — `fix-862-asks-on-branches` — coordinator — Claude CONVERGED, four LOW; thrashing arms Phase 6

REVIEW GAP: codex — alternation; one reviewer per round in rounds 2+, the owner's 2026-10-28 answer to backlog #339.

```yaml
round: 3
fixes_nontrivial: false
subject: fix-862-asks-on-branches
halves:
  claude: ran
  codex: skipped
findings:
  - {id: R3-1, severity: LOW, aim: deliverable, fix_induced: true, component: asks-reader, disposition: fixed}
  - {id: R3-2, severity: LOW, aim: deliverable, fix_induced: true, component: asks-reader, disposition: fixed}
  - {id: R3-3, severity: LOW, aim: deliverable, fix_induced: true, component: asks-reader, disposition: fixed}
  - {id: R3-4, severity: LOW, aim: deliverable, fix_induced: false, component: asks-reader, disposition: fixed}
```

Subject `5a58e77b..46178461` (the round-2 fold). Half: `docs/reviews/claude/fix-862-asks-on-branches-r3-claude.md`.
The reviewer re-ran each round-2 construction and found each fixed; a 0.2 s budget with a 0.6 s fetch returned in 0.49 s;
all ten new mutations went red on their named cases; self-test 729/729; 694 manifest rows = the pin.

The coordinator added two lines to the half's file, both facts the half states or the tree shows, so the verdict
recorder could read it: a first line `Reviewed head: <sha>` (the review worktree was detached at 46178461) and a last
line `VERDICT: CONVERGED` (the half's own second line says `Verdict: CONVERGED`).

## Findings (all LOW; none makes the page show something wrong, each makes it less complete or noisier)

- **R3-1 (fix-induced)** — one orphan or unborn worktree puts the null OID into the single `rev-list <heads> --not
  origin/master` call; it exits 128 and EVERY worktree HEAD source becomes a named NOT READ. Proposed: `--ignore-missing`.
- **R3-2 (fix-induced)** — this checkout's own HEAD is also a tree source, redundant with its full file read: a malformed
  ask reported twice, an uncommitted label lost, a symlinked root labelled "in worktree X". Proposed: leave the root's
  realpath out of `heads`.
- **R3-3 (fix-induced)** — the fetch's cap is now the 30 s pass budget, and its result also sets `errors["merged"]`, so a
  30-60 s fetch marks the merged section NOT READ too. The intended cost of R2-3, reaching outside backlog #862's scope.
- **R3-4 (pre-existing)** — when this checkout's own read raises, the copies already read are discarded and the message
  names only `docs/asks/`.

## Thrashing check — it ARMS

Round 2 carried R2-3, fix-induced in `asks-reader`; round 3 carries R3-1, R3-2 and R3-3, fix-induced in `asks-reader`.
That is two consecutive rounds with findings caused by the previous round's fix in one component — the arming condition
in `docs/dev-process.md` (*Phases*) as written. Their severity is LOW; the condition names no severity, so it fires.
All four findings are FILED to that Phase 6 review of `asks-reader`, which decides each one's fix (or a redesign that
removes it) and runs on this branch before the pull request.
