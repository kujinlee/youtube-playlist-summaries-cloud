Reviewed head: 0e0584f6d837974e4260c26ccd510d168697df2b

# fix-952-953 round 3, Claude half (adversarial)

Subject: `scripts/prune-merged-worktrees.py`, the r2 fold `b8daf7796..d43811fde` (reflog rule: `made_here`,
`own_commit`, which replaced r1 CL-M1's equality guard). The worktree HEAD at review time is `0e0584f6d`, which
adds ONE line to `scripts/sweep-growth.jsonl` on top of `d43811fde`; the script under review is byte-identical
between the two (`git diff --stat d43811fde..0e0584f6d` touches only the ledger).

## What was run

- `python3 scripts/prune-merged-worktrees.py --self-test`: **143/143 passed** (41 s).
- `python3 scripts/prune-merged-worktrees.py --dry-run`: rc 0, **KEPT 19, WOULD-ARCHIVE 0**. No KEPT reason is
  the new "no commit of its own"; every KEPT row is held by a live cwd, detached HEAD, open PR, unpushed commits or
  "no merged PR". So on today's set of worktrees the new clause holds nothing.
- **A whole-population simulation** (scratch script outside the repo, which imports the module and calls its own
  `load_prs`, `pr_index`, `landed_in` and `own_commit`, read-only git): over all **468 local branches**, 293 have
  their own merged PR, 57 are outside the batch clause, **47 are batch-admitted** and **71 are batch-KEPT by
  `own_commit`**. **All 71 KEPT are backup branches** (`backup-*`, `backup/*`, `bak-*`, plus
  `stalled-work-cache`, whose only reflog entry is `branch: Created from 7d0aebf7`): branches created at a commit,
  with nothing made on them. That is the r2 rule's intended KEEP. **No real work branch is held**, so the zombie
  rows (backlog #952's goal) do not come back through this clause on the real repository.
- The reflog producers in this repository, counted over all 468 branches' reflogs: 3051 `commit`, 318
  `commit (merge)`, 134 `commit (amend)`, 460 `branch: Created`, 81 `pull X: Fast-forward`, 70 `merge X:
  Fast-forward`, 35 `merge X: Merge made by ...` ('ort' 33, 'ours' 2), 16 `reset`, 5 `Branch: renamed`, 3
  `rebase (finish)`, 2 `cherry-pick`, 1 `commit (cherry-pick)`. `made_here` classifies each of these as its
  docstring says. There are **0** `revert:` and **0** `am:` entries.
- Four mutants on a copy of `scripts/` under the scratchpad (never the repo), each against the full self-test:

  | Mutant | Result |
  |---|---|
  | `own_commit` asked only when HEAD EQUALS a batch head (the r1 shape) | killed, 7 cases red (incl. `nothing else is WOULD-ARCHIVE`: freshint, freshreset, bnolog leak) |
  | skip the "is it in HEAD" intersection (`if True:`) | killed, 1 case red (the unit case) |
  | `made_here` counts any entry containing `Merge` or starting `merge` (fast-forwards) | killed, 1 case red |
  | drop `--not refs/remotes/origin/master` from the rev-list | killed, 5 red, **but for a fixture reason**, see L1 |

## Hunt, by the brief's list

1. **Can the reflog rule archive unlanded work?** No path found, and the reason is structural: the rule only
   NARROWS r1's admission. A row reaches `own_commit` only when `landed_in` already put HEAD at or under a merged
   same-repo PR head beyond `origin/master` (`contained_by`), so every committed change in HEAD is in a merged
   PR's history whatever the reflog says; rule 4 still keeps tracked changes and commits missing from
   `origin/<branch>`. Each sub-case, constructed or traced:
   - *A previous branch of the same name:* constructed in a scratch repo. `git branch -D` and the
     `git worktree remove` + `git branch -D` path both delete the reflog; the recreated branch's reflog holds only
     `branch: Created from HEAD`. Old entries do not carry over.
   - *A commit later reset away, HEAD holding a different one:* it admits only if ANOTHER commit made here is in
     HEAD, and HEAD is still inside a merged PR. Nothing unlanded is in HEAD.
   - *A commit made in another worktree on the same branch:* the branch reflog lives in the common dir and is
     shared, so it counts. Correct. Work made detached and then fast-forwarded onto the branch is NOT counted:
     KEPT, the safe direction.
   - *Merge commits:* a merge made here counts, but it admits only if a merged PR contains it, which means it
     was pushed and landed.
   - *A stale or advanced `origin/master`:* a stale one widens "beyond" for `contained_by` and `own_commit`
     alike; the containment requirement is unchanged. See L1 for the one shape where the `--not` matters.
   - *Spoofed subjects:* the `commit`/`cherry-pick` prefix in `%gs` is written by git, not by the message. The
     `": Merge made by"` substring can only appear in a non-merge entry through a user-typed revision containing
     `:` (refnames cannot contain one): for example `git checkout -b x ':/foo: Merge made by'`. That is contrived,
     and it still admits only a HEAD inside a merged PR. `git update-ref -m 'commit: ...'` can forge anything, but
     it is a deliberate act. Not a finding.
2. **Can it keep landed work for ever?** Measured above: 0 of the 47+71 batch rows on the real repository are a
   work branch wrongly held. The known holes are the stated BOUND (`rebase (finish)`), plus `revert:` and `am:`
   (0 occurrences each, all fail closed). See L3.
3. **Defects caused by retiring the r1 equality guard:** `bsame` (HEAD equals another branch's merged head, and
   this branch made that commit) now archives. That is intended and correct, because the commit is landed. A
   sibling `Y` created at `X`'s commit stays KEPT (it made nothing). No other regression found. The extra cost is
   at most two git calls, and only for rows the clause admits.
4. **Can the new cases pass with the defect present?** Three of the four mutants are killed by the case each
   targets. The fourth is L1.

## Findings

- **LOW: `prune-merged-worktrees.py:394`, the `--not refs/remotes/origin/master` clause has no real
  witness.** Caused by the r2 fold. *Scenario:* branch X makes commit C; C reaches `origin/master` through a
  direct push or a non-squash landing; X is later reset to an interior commit A of a merged PR P that descends
  from C. Without `--not`, `rev-list A` lists C, and X, a fresh branch with nothing beyond master, is admitted.
  That is exactly the case r2 meant to keep. *Evidence:* the mutant that drops `--not` goes red only because
  `_MadeHere.call` (line 1491) intercepts the rev-list `if what == "git rev-list" and "--not" in argv`. With
  `--not` gone, the call falls through to real git in the fixture's `/` path, which fails, so the row is KEPT and
  the admit cases go red. The kill is a fixture artifact; no case builds a commit made here that sits in
  `origin/master`. Low, because this repository lands by squash, so a branch's own commits do not enter master
  outside a direct push. *Fix:* add a `_batch_world` row (a branch that made a commit, pushed it straight to
  master, then was reset into a merged PR's interior: KEPT), or make `_MadeHere` intercept the rev-list without
  keying on `--not`, and add the mutation to the manifest.
- **LOW: `prune-merged-worktrees.py:1040`, a self-test label misdescribes its row.** Caused by the r2 fold. The
  `made == ""` row is named "a commit the reflog records made here, NOT in HEAD (no readable reflog) -> KEPT", but
  it has no reflog and so no commit made here. The label is also an `expect` name in
  `scripts/mutations/prune-merged-worktrees.json`, so renaming it is a two-file edit. Cosmetic.
- **LOW: the docstrings of `made_here` (line 372) and of the module (rule 2's BOUND) do not list every producer
  that lands work without a `commit` entry.** Not caused by the fold's logic, only by its wording. `revert:` (a
  `git revert` on the branch) and `am:` are KEPT though landed, which fails closed; only `rebase (finish)` is named
  in the BOUND. Measured at 0 occurrences each today. *Fix:* either name them in the BOUND, or count `revert` and
  `am` as made here (each makes a commit on the branch).

No BLOCKER, HIGH or MEDIUM. The fold closes r2 CX-M1. A fresh branch at an interior commit, at a head, or reset
there is KEPT; each case is witnessed by real git and killed by its mutant. The rule cannot admit unlanded
committed work, and on the real repository it holds only branches that never made a commit.

VERDICT: CONVERGED
