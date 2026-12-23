Reviewed head: 3ec8a88a846c7e7f2392463da567bfc68dd2ec53

# goal-tree true status S2, Task 8, round 3 (last before the cap): the Claude half

Scope: Task 8 as a whole (`git diff 43c7a8e88 HEAD -- scripts/goal-tree.py scripts/mutations/goal-tree.json
.claude/commands/goal-tree.md`), with the round-2 fold (`git diff eb54cb137 7928afef8`) read line by line. Mandate:
refute it.

## What was run (evidence)

| Check | Result |
|---|---|
| `python3 scripts/goal-tree.py --self-test` (worktree, head 3ec8a88a8) | `986/986 self-test cases passed`, 47 s |
| same, in a `git archive HEAD` copy with no `.git` (the control) | `986/986 self-test cases passed`, rc 0 |
| The 4 round-2 mutations, each on its own archive copy, run beside the control | All 4 killed, each by its named `expect` case. Shallow guard dropped: 984/986, both r2 CX-1 cases red (fake case `got ([False], [True], True)`). Failed shallow probe read as full history: 985/986, fake case `got ([True], [False], True)`. Remedy chosen from the label: 984/986, the real diverged-main case and the fake ancestry case red. Failed ancestry probe claims ff: 985/986, the fake ancestry case red. |
| Real-git probe of `behind_master` / `behind_ff` / `behind_line` (scratch repos, git 2.49, file:// remote, no real origin) | A: depth-1 clone LEVEL with master → `NOT READ (shallow history …)`. B: depth-1 clone, master +1 (plain ancestor) → NOT READ. C: a full clone with an empty `.git/shallow` → git itself answers `true`. D: a linked worktree of a shallow clone → NOT READ (the probe reads the common dir). E: the same clone after `git fetch --unshallow` → `1 merge behind … git merge --ff-only origin/master`. F: detached HEAD 2 behind → `2 merges`, `--ff-only` (ff works detached). G: on master 1 behind with a dirty tracked file → `--ff-only` advised, which git refuses (`Your local changes … would be overwritten`). |

## Refutations tried

- **A full clone mis-read as shallow.** Failed to refute. `_SS._run` returns stdout alone on success (stderr only on
  failure, `session-state.py` `_run`), so a git warning cannot turn `false` into a NOT READ. The only full clone read
  as shallow is one with a stray empty `.git/shallow` file (C). Git itself calls that repository shallow, so the line
  agrees with git.
- **A probe run where it should not be, changing a line.** `behind_ff` makes no call unless the count is a positive
  int, so it never runs when the count is 0 or the fetch failed. The shallow probe runs after the fetch check, so it
  never runs when the fetch failed. It does run when the count would be 0 → **CL-1**.
- **ff-only advised where git refuses it, or withheld where it works.** The ancestry rule matches git in A–F,
  including a detached HEAD. The refusal in G is a dirty-tree refusal. Any merge, `git merge origin/master` included,
  is refused there too, so no other remedy wording avoids it. Not a finding.
- **The fake worlds hiding a real-run difference.** Failed to refute. Both fake worlds put `tuple(BEHIND_SHALLOW)`
  ahead of the generic `("git","rev-parse")` prefix, so prefix matching resolves the probe and does not answer it
  with a git-dir path. `_mark_worlds` has no `merge-base` answer, but no world there has a positive count: the
  control is `0`, and the behind world exits 1. So the ancestry probe is never asked there. Every behaviour the fakes
  stand in for is also driven through real git: an ancestor main checkout (rows 1 and 6), a diverged main checkout
  (r2 CX-2), a diverged worktree (row 5 / r1 CL-2), a regeneration `clone --shared`, and a shallow clone.
- **A case that passes for an ambient reason.** Failed to refute. The real shallow case asserts the prefix
  `NOT READ (shallow history`, so a fetch failure in that clone would turn it red, not green. The diverged-main case
  checks that git refuses `--ff-only` there before it judges the advice. The r1 CL-2 worktree now carries its own
  commit, so it stays diverged. All 4 r2 mutations die on the cases their names claim.
- **The new probes and the fetch's other readers.** Both probes are read-only (`rev-parse`, `merge-base`). Neither
  writes `errors`. `behind_ff` does not end in `_error`, so `observed_marks` and the seal ignore it, and `derive`
  does not copy it (P12, row 7 green). The regeneration clone is a `clone --shared` of the main checkout
  (`regen-pages.py` docstring), so it is shallow only if the main checkout is.

## Findings

- **CL-1 LOW: a shallow checkout that is LEVEL with origin/master now prints a NOT READ line, where plan row 2 says
  level is silent.** Location: `scripts/goal-tree.py:1002-1008` (`behind_master`, the shallow probe before the count).
  - Evidence: probe A above. A depth-1 clone at origin/master prints
    `⚠ main checkout: distance from origin/master NOT READ (shallow history: the count cannot be trusted …)`.
    Before the fold the same checkout printed nothing.
  - This is a false NOT READ, never a false green. It is the safe direction, which is why it is LOW. A shallow
    count of 0 can be trusted: shallow grafts only remove parent edges, so "origin/master reachable from HEAD" in the
    grafted graph implies it in the real graph. Only a positive count can be inflated.
  - The owner's checkouts are full clones, so the practical reach is CI-style shallow checkouts.
  - Fix (local, optional): take the count before the shallow verdict, and in a shallow repository return `(0, None)`
    when the count is 0 and NOT READ otherwise. Or file it.
  - Cause: round-2 fold — yes.
- **CL-2 LOW (plan drift): plan row 6 still says the line names `git merge --ff-only origin/master`, but since r2
  CX-2 that remedy appears only when HEAD is an ancestor of origin/master. The shallow NOT READ is not in the row
  table at all.** Location: `docs/superpowers/plans/2026-12-18-goal-tree-true-status.md:791` (row 6) and the row table
  around it.
  - Evidence: `grep -n "ancestor\|shallow" docs/superpowers/plans/2026-12-18-goal-tree-true-status.md` finds nothing.
    The code (`goal-tree.py:1044-1047`) and the r2 coordinator document carry the rule. The plan, which is the task's
    spec, does not.
  - Fix: one line each in the plan: row 6 becomes "ff-only when HEAD is an ancestor, else `git merge origin/master`",
    plus a shallow-history NOT READ row. Doc only.
  - Cause: round-2 fold — yes, for the shallow row. Partly: the conditional remedy began with r1 CL-2.
- **CL-3 INFO, no change needed.** When collect's deadline is already spent, the first call to time out is now the
  shallow probe. The reason then reads `the shallow-history check failed … exited 124: timed out after 0.01s`. Before
  the fold it read `git rev-list --count exited 124`. It is still NOT READ and still names the timeout. Only the
  attribution moved. Cause: round-2 fold — yes.

## Verdict

Task 8 does what the plan requires, and the round-2 fold closes CX-1 and CX-2. The suite passes 986/986 in the
worktree and in a copy with no `.git`. All 4 new mutations die on their named cases beside a green control. Real-git
probes confirm the shallow guard and the ancestry rule. No refutation produced a false green. The findings are
two LOWs (one false NOT READ in the safe direction, and plan wording that lags the code) and one INFO. None is a
BLOCKER under `docs/review-method.md`'s three tests. At this round they should be filed, or CL-2 fixed as a doc line.

VERDICT: CONVERGED
