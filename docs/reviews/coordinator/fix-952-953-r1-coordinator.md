# Round 1 — `fix-952-953` — coordinator

```yaml
round: 1
fixes_nontrivial: true
subject: fix-952-953
halves:
  claude: ran
  codex: ran
findings:
  - {id: CX-H1, severity: High, aim: deliverable, fix_induced: false, component: archiver-hold, disposition: fixed}
  - {id: CX-H2, severity: High, aim: deliverable, fix_induced: false, component: archiver-hold, disposition: fixed}
  - {id: CL-M1, severity: Medium, aim: deliverable, fix_induced: false, component: archiver-landed-in, disposition: fixed}
  - {id: CL-L1, severity: Low, aim: instrument, fix_induced: false, component: archiver-fixture, disposition: fixed}
  - {id: CL-L2, severity: Low, aim: deliverable, fix_induced: false, component: archiver-recheck, disposition: fixed}
```

Both halves ran concurrently on `13333a876` (self-tests 121/121 and 784/784 in both; real-repo `--dry-run`
only). All five findings are in `scripts/prune-merged-worktrees.py`'s batch-landed path; neither half found
a defect in the `goal-tree.py` change (backlog #953).

- **CX-H1** — merged PRs keyed by head OID; a shared head lets an older `mergedAt` overwrite a newer one, so
  the 2 h hold reads the wrong time. Fold: keep the NEWEST merge time per head.
- **CX-H2** — a merged batch head absent locally is skipped, so an older fetched head admits a checkout whose
  recent batch never reaches the hold. Fold: an unreadable merged head that may contain HEAD keeps the row
  (fail closed).
- **CL-M1** — proved on a scratch repo (`rv952/probe1.py`): a fresh branch at a merged PR's tip, no commits
  of its own, reads "landed in" because squash merges never put PR commits in `origin/master`. Fold: a
  HEAD equal to a merged head of a DIFFERENT branch name is kept.
- **CL-L1** — the fixture world never squash-merges; it cannot reach CL-M1. Fold: a squashed master and the
  fresh-branch negative case.
- **CL-L2** — pre-existing; HEAD re-checked only when the remote branch is gone, and batch-landed rows now
  take that path. Fold if small (re-check HEAD on every archive), else FILE.

Dispositions above are the plan for the r1 fold; the fold commit's message records the outcome, and a
disposition that changes is corrected here in that commit.
