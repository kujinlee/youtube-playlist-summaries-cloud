# Round 2 — `build-811-s1b-t10s0` — coordinator

```yaml
round: 2
fixes_nontrivial: true
subject: build-811-s1b-t10s0
halves:
  claude: gap
  codex: ran
findings:
  - {id: R2-H1, severity: HIGH, aim: deliverable, fix_induced: false, component: overlap-verdict, disposition: fix}
  - {id: R2-M1, severity: MEDIUM, aim: deliverable, fix_induced: true, component: overlap-verdict, disposition: fix}
  - {id: R2-M2, severity: MEDIUM, aim: deliverable, fix_induced: true, component: overlap-verdict, disposition: fix}
  - {id: R2-L1, severity: LOW, aim: deliverable, fix_induced: true, component: overlap-verdict, disposition: fix}
```

REVIEW GAP: claude — alternation

Subject `46a00053..10fbc35d` (the round-1 fold). Half: `docs/reviews/codex/build-811-s1b-t10s0-r2-codex.md`.

- **R2-H1** (pre-existing, a false PASS): `_in_window` discards a sample unless EARLY has a job `in_progress`. EARLY between
  jobs while LATE runs, then LATE requeued (its final `startedAt` rewritten), reads HELD. Fix (plan amended): the window is
  both RUNS' status not `completed`.
- **R2-M1** (fix-induced): `_sample_shape` reads a `completed`/`skipped` job as RUNNING; a skipped-only LATE sample reads
  OVERLAPPED. Fix (plan amended): skipped jobs are left out of a sample's jobs too.
- **R2-M2** (fix-induced in part): a job `{}` or an unknown status string is accepted (falls to QUEUED). Fix (plan amended): a
  job that is not an object or whose status is not one of the six known values is CANNOT RUN naming the line.
- **R2-L1** (fix-induced, tests): two round-1 cases ("an in-window EARLY sample is read by status", "a zero completedAt in a
  NON-final sample") pass on the pre-fold code; they guard behaviour, they do not demonstrate the change. Fix: rename each to
  say it is a guard, not a regression case.

Thrashing check: round 1 had no fix-induced finding, so two fix-induced MEDIUMs here are one round, not two consecutive —
Phase 6 is not armed. Round 3 is the Claude half (alternation); from round 4 only BLOCKERs are fixed.
