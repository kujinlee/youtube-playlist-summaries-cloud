# Round 1 — `fix-836-batch-ci-lows` — coordinator — both halves; one BLOCKER: the clean-up can delete another session's commits

```yaml
round: 1
fixes_nontrivial: true
subject: fix-836-batch-ci-lows
halves:
  claude: ran
  codex: ran
findings:
  - {id: X1-H1, severity: High, aim: deliverable, fix_induced: false, component: batch-branch-cleanup, disposition: fixed}
  - {id: CL1-L3, severity: Low, aim: deliverable, fix_induced: false, component: batch-branch-cleanup, disposition: fixed}
  - {id: X1-L1, severity: Low, aim: deliverable, fix_induced: false, component: batch-branch-cleanup, disposition: declined}
  - {id: CL1-L1, severity: Low, aim: deliverable, fix_induced: false, component: landing-renewal, disposition: declined}
  - {id: CL1-L2, severity: Low, aim: deliverable, fix_induced: false, component: landing-renewal, disposition: declined}
  - {id: CL1-L4, severity: Low, aim: deliverable, fix_induced: false, component: landing-renewal, disposition: fixed}
```

**Q0:** a local change to one landing script: `land` renews its CI reservation just before its refresh push (backlog #836), and
a batch push that never left deletes its local branch (backlog #837). Instrument: the self-test, its mutations, and fixtures
over a temporary bare remote.

**Subject:** `aee1f50a`. Reviews: `docs/reviews/claude/fix-836-batch-ci-lows-r1-claude.md` (CONVERGED) and
`docs/reviews/codex/fix-836-batch-ci-lows-r1-codex.md` (NOT CONVERGED).

**`disposition: fixed` records what the fold is briefed to do; it is true once that fold lands.**

- **X1-H1 (BLOCKER) and CL1-L3** are one defect, graded differently; the higher grade stands. After a failed push, the branch
  is deleted by name. If another session moved it during the push, no branch holds that session's commit any more. The fold
  deletes it only while it still points at the commit this run made, as one atomic operation, and keeps a checked-out branch.
- **CL1-L4.** The code is right on two renewal paths that no case covers: the ask cannot run, and the renewal starts with no id.
- **X1-L1** (declined). A push that reached GitHub but was reported as failed also deletes the local branch. GitHub holds the
  same commit, and `status` and `land` read it from there. Stated as a bound.
- **CL1-L1** (declined). The override does not get past a release that cannot run. Nothing is pushed, and a re-run with the
  override gets through. Stated as a bound.
- **CL1-L2** (declined). Another session can take the slot between the release and the new ask. `land` then stops before
  pushing and can be re-run. Releasing first is needed, or the gate would count `land` against itself. Stated as a bound.

**Next:** round 2, one half (Codex), on the fold.
