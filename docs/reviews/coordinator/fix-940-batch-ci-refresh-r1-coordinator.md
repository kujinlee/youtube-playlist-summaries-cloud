# Round 1 — `fix-940-batch-ci-refresh` — coordinator — both halves NOT CONVERGED; a MIDDLE member is now refreshed

```yaml
round: 1
fixes_nontrivial: true
subject: fix-940-batch-ci-refresh
halves:
  claude: ran
  codex: ran
findings:
  - {id: CX1-M1, severity: Medium, aim: deliverable, fix_induced: false, component: refresh-e2e-cases, disposition: fixed}
  - {id: CL1-M1, severity: Medium, aim: deliverable, fix_induced: false, component: refresh-e2e-cases, disposition: fixed}
  - {id: CL1-L1, severity: Low, aim: deliverable, fix_induced: false, component: refresh-e2e-cases, disposition: fixed}
```

**Subject:** `0aed3408e`. Reviews: `docs/reviews/codex/fix-940-batch-ci-refresh-r1-codex.md`,
`docs/reviews/claude/fix-940-batch-ci-refresh-r1-claude.md`.
**Fold:** `a90200948` (+ sweep-growth row, 18 s). Tests only: no defect in `scripts/batch-ci.py` itself turned up.

Both halves found the same gap. Each member the e2e refreshed (PR 2 in the main batch, PR 15 in the `[14, 15]` batch)
is the LAST member of a two-member batch, so it is also `members[-1]` and its tree `trees[-1]`. A `_land_steps` that
passed the last member and the final tree to `_refresh` in place of the current one stayed 244/244. In a batch of three
whose middle member turned DIRTY, that code would push a commit built on the last member's head to the middle member's
branch.

- **CX1-M1 (Medium) = CL1-M1 (Medium) → FIXED.** A batch of PRs 16, 17 and 18, each adding a backlog row, so PR 17 (the
  MIDDLE member) turns DIRTY once PR 16 lands. Three cases: the fixture ("a batch of PRs 16, 17 and 18 is
  assembled"); a renewal refused while PR 17 is checked, whose STOP line must name PR 17 and which pushes nothing;
  and the re-run, "the MIDDLE member PR 17's refresh is bound to `pr17` and pushed there, its parents are PR 17's head
  then origin/master, and its tree is the batch's after PR 17" (the bind carries `pr17` and the pushed sha, the push
  goes to `refs/heads/pr17`, `rev-list --parents` gives `[h17, origin/master]`, and the tree equals the batch's
  member-17 merge commit's tree, `members_of(...)[1]["tree"]`). New mutation: `_refresh(..., members[-1], v,
  trees[-1], ...)` at the call site, killed by the last case. The two EXEMPT reasons (`renew.n`,
  `bind.head_branch`) now say position is varied too.
- **CL1-L1 (Low, pre-existing) → FIXED.** The refresh commit's parents are asserted as a list, first AND second, in
  the new middle-member case and in the PR 15 case (`[h15, origin/master]`, master read just before that land run).
  New mutation: `commit-tree` without `-p master`, killed by the middle-member case.

Mutations (2 new, each run by hand against a scratch copy of `scripts/`): 2 of 2 KILLED by the middle-member case. The last-member `_refresh` call survives the pre-fold suite (244/244, rc 0, on `git archive` of `77f49849c`) and dies on the fold (245 passed, 2 FAILED: the middle-member refusal and the middle-member refresh case). The second-parent drop dies on the fold with 4 FAILED, the middle-member case and the PR 15 case among them. The unmutated fold: 247/247. Manifest
`batch-ci.json` 172 -> 174. Self-test 244 -> 247 cases.
Round 2 alternates: Codex half; Claude half is the gap.
