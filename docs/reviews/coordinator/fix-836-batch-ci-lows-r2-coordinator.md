# Round 2 — `fix-836-batch-ci-lows` — coordinator — two BLOCKERs in the round-1 fold; the local batch branch is removed, not guarded

```yaml
round: 2
fixes_nontrivial: true
subject: fix-836-batch-ci-lows
halves:
  claude: gap
  codex: ran
findings:
  - {id: X2-H1, severity: High, aim: deliverable, fix_induced: true, component: batch-branch-cleanup, disposition: fixed}
  - {id: X2-H2, severity: High, aim: deliverable, fix_induced: true, component: batch-branch-cleanup, disposition: fixed}
  - {id: X2-M1, severity: Medium, aim: deliverable, fix_induced: false, component: batch-branch-cleanup, disposition: fixed}
  - {id: X2-M2, severity: Medium, aim: deliverable, fix_induced: false, component: batch-branch-cleanup, disposition: fixed}
  - {id: X2-L1, severity: Low, aim: deliverable, fix_induced: true, component: batch-branch-cleanup, disposition: fixed}
  - {id: X2-L2, severity: Low, aim: deliverable, fix_induced: true, component: batch-branch-cleanup, disposition: fixed}
```

REVIEW GAP: claude — alternation

REDESIGNED → fix-836-batch-ci-lows-redesign-r1

**Subject:** `2319f331`, the round-1 fold. Review: `docs/reviews/codex/fix-836-batch-ci-lows-r2-codex.md` (NOT CONVERGED).

**`disposition: fixed` records what the redesign is briefed to do; it is true once that commit lands.**

- **X2-H1 (BLOCKER).** The run reads its own commit back through `HEAD`, which follows the batch branch. A commit another
  session adds in between is taken for this run's own, and the clean-up deletes it.
- **X2-H2 (BLOCKER).** If the batch branch is a symbolic ref, the clean-up deletes the branch it points to.
- **X2-M1.** The commit sent to GitHub is looked up by branch name after the gate answered, so it can be a different commit.
- **X2-M2.** An error while releasing the reservation hides the original error and skips the clean-up.
- **X2-L1, X2-L2.** The "kept" line can break over two lines, and can claim a branch was kept that never existed.

**Why a redesign after one fold-caused round, when the rule asks for two.** The stop condition's test is "can a redesign
remove it?", and here it can. Five of the six findings exist only because `plan` creates a local branch that any session in
this clone can move, then has to delete it safely. `status` and `land` never read that branch: they fetch the batch from
GitHub. So `plan` should build on a detached worktree and send the commit id, with no local branch at all. X2-M2 keeps its own
small fix.

**What changes for a person:** a dry run and a sent batch no longer leave a local `batch/…` branch. The dry run prints the
commit id instead.

**Next:** round 1 of the redesign, with both halves.
