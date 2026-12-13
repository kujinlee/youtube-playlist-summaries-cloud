# Round 2 — `fix-952-953` — coordinator

```yaml
round: 2
fixes_nontrivial: true
subject: fix-952-953
halves:
  claude: gap
  codex: ran
findings:
  - {id: R2-CX-M1, severity: Medium, aim: deliverable, fix_induced: false, component: archiver-landed-in, disposition: fixed}
  - {id: R2-CX-L1, severity: Low, aim: deliverable, fix_induced: false, component: archiver-recheck, disposition: declined}
```

## REVIEW GAP: claude — alternation (rounds 2+ run ONE half, owner 2026-10-28)

Codex reviewed the r1 fold (`1f887da7d..571003eaa`): self-test 133/133, dry-run 32 WOULD-ARCHIVE / 20 KEPT.
It confirmed CX-H1 (newest merge per head) and CX-H2 (an old unfetched head cannot defeat the 2 h hold;
an unfetched object cannot equal a checked-out HEAD) closed. Neither finding was caused by the fold: not
thrashing.

- **R2-CX-M1 — fixed in the r2 fold.** CL-M1's guard keeps a fresh branch only when HEAD EQUALS a merged
  head; a clean branch created at an INTERIOR commit of a squash-merged PR is still admitted by the batch
  clause. The criterion the guard approximates is "the branch has no commits of its own since it was
  created" — the fold tests that directly (the branch's reflog creation point; no readable reflog = KEEP),
  and the equality rule is subsumed if the new rule covers it. A hypothesis, reproduced first.
- **R2-CX-L1 — declined.** A commit landing between `archive_one`'s HEAD re-read and `git worktree move`
  is moved with the worktree. The archiver moves, never deletes: the worktree and the commit are intact in
  the archive, recoverable by `git worktree move` back. Closing the window needs a lock spanning the move,
  out of proportion to a millisecond window with no loss.

The LOOSENING-CHECK lines name two admissions this branch adds by design (backlog #952's whole point:
a batch-landed branch now passes rule 2); they are the intended change, recorded for the merge gate.
