# Round 1 of the redesign — `fix-836-batch-ci-lows` — coordinator — no BLOCKER or HIGH; two MEDIUMs declined, seven LOWs folded

**Q0:** the deliverable is `scripts/batch-ci.py` (backlog #836, #837 and #839): `plan` with no local batch branch, and `land`'s reservation.

```yaml
round: 1
fixes_nontrivial: true
subject: fix-836-batch-ci-lows-redesign
halves:
  claude: ran
  codex: ran
findings:
  - {id: X1-M1, severity: Medium, aim: deliverable, fix_induced: true, component: batch-commit, disposition: declined}
  - {id: X1-M2, severity: Medium, aim: deliverable, fix_induced: false, component: batch-send, disposition: declined}
  - {id: X1-L1, severity: Low, aim: deliverable, fix_induced: false, component: temp-worktree, disposition: fixed}
  - {id: CL-L1, severity: Low, aim: deliverable, fix_induced: true, component: temp-worktree, disposition: fixed}
  - {id: CL-L2, severity: Low, aim: deliverable, fix_induced: true, component: batch-send, disposition: fixed}
  - {id: CL-L3, severity: Low, aim: deliverable, fix_induced: true, component: batch-commit, disposition: fixed}
  - {id: CL-L4, severity: Low, aim: deliverable, fix_induced: true, component: batch-commit, disposition: fixed}
  - {id: CL-L5, severity: Low, aim: deliverable, fix_induced: false, component: land-release, disposition: fixed}
  - {id: CL-L6, severity: Low, aim: deliverable, fix_induced: false, component: batch-commit, disposition: fixed}
```

**Subject:** code `3480e298`, head `9a640c76`. Reviews: `docs/reviews/claude/fix-836-batch-ci-lows-redesign-r1-claude.md` (CONVERGED)
and `docs/reviews/codex/fix-836-batch-ci-lows-redesign-r1-codex.md` (NOT CONVERGED).

**`disposition: fixed` records what the fold is briefed to do; it is true once that commit lands.**

- **X1-M1, declined, with a stated bound (CL-L4 is the same cause).** `commit-tree` does not sign and runs no commit hook. This
  repository sets no `commit.gpgsign` and its hooks folder holds only `pre-push`, which still runs. `_refresh` already made its commits
  this way on master. The fold writes the limit beside the code.
- **X1-M2, declined.** If GitHub already holds the identical commit under the batch's name, an earlier send put it there, and that
  send started CI, so "CI runs" is true. The reservation left over ends at its expiry. Master does the same.
- **X1-L1.** A failed `git worktree add` leaves its temporary folder.
- **CL-L1, CL-L2.** The code is right, but no case notices a kept temporary worktree, or a lease that lost its empty value.
- **CL-L3.** A local branch named `MERGE_HEAD` passes the "something was merged" check.
- **CL-L5.** In `land`, an error raised by the release hides the failed refresh. `plan` already has the guard.
- **CL-L6.** A comment claims more than the code does when only HEAD is re-pointed between members.

**Loosening answers.** Both halves answered `328fbcdfe207` and `d0908b3439d1` "finding": a local branch of the batch's name no longer
stops a plan. That is the redesign's purpose; both found the other branch untouched. Claude answered `46902801b486` "finding" because
of CL-L1, which the fold closes.

**Thrashing or not?** No BLOCKER or HIGH, and the component of round 2's findings, the local branch's clean-up, no longer exists.

**Next:** the fold, then round 2 with Codex.
