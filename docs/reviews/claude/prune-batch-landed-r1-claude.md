Reviewed head: af9e651835abd856e02e39efbba3c37490ef2a54
# prune-batch-landed (backlog #982) — round 1 — Claude half

Reviewed range: `origin/master...af9e65183` (one commit). I ran everything below against copies under the session
scratchpad (`.../scratchpad/pbl-review/`). The synthetic worlds use the script's own `_repo`/`_bins` fixtures, a local
bare origin, a fake `gh` that returns `[]`, a fake `lsof`, and `run([... "--dry-run"], now=now+25h)`. I never used
the archiver's real mode and never moved a worktree.

Suites at this head: `prune-merged-worktrees.py --self-test` 155/155 passed. `goal-tree.py --self-test`
gave 853/854 on its first run, failing `⭐ backlog #862 R1-CX-5` (a deadline case, unrelated to this diff, run while
another self-test was loading the machine). It passed 854/854 when re-run alone, so treat it as a timing flake. I did not
chase it further.

Every mutation anchor in both changed manifests occurs exactly once in its file (checked by script: 0 ambiguous, 0 absent).

## Findings

### CL-H1 (HIGH): D2 misses unique commits made by `revert`, `am` and `rebase`, so a checkout that holds unpublished work is archived

`scripts/prune-merged-worktrees.py:539` (D2), which uses `made_here` at `:391` through `head_reflog` at `:498`.

`made_here` lists the subjects that count as "made here": `commit*`, `cherry-pick`, and `: Merge made by`. That list
was written for a BRANCH reflog under the batch clause, where a missed entry only fails to ADMIT. For a detached HEAD,
D2 is a KEEP guard, so a missed subject fails open. I measured this on a synthetic repo. Each checkout was detached at
`origin/master`, made a commit that exists nowhere else, then ran `git checkout --detach origin/master`:

| checkout | how the unique commit was made | reflog subject | result |
|---|---|---|---|
| `drevert` | `git revert --no-edit HEAD` | `revert: Revert "base"` | **WOULD-ARCHIVE** |
| `dam` | `git am` of a patch whose source clone was then discarded | `am: am-work` | **WOULD-ARCHIVE** |
| `drebase` | its own commit published, then rebased onto a conflicting master, conflict resolved by hand (`branch -r --contains` the resolution = empty) | `rebase (continue): mine` | **WOULD-ARCHIVE** |
| `dcommit` (control) | plain `git commit`, unpublished | `commit: c` | KEPT, "1 commit(s) made here on no origin branch" |

The control shows D2 works for the subjects it knows. The three rows above it show the rule is an allow-list of
subjects, and git has more commit-making subjects than the list names: `rebase (pick)`, `(reword)`, `(squash)`,
`(fixup)`, `revert`, `am`, `pull --rebase`, and `checkout`/`reset` to a commit built with `commit-tree`.

The archive is a move, so the commits still exist. But three changes in this same diff hide them:
- goal-tree now excludes the archive (`goal-tree.py:920`), so the checkout drops out of `/goal-tree`.
- The docstring tells the owner that `git worktree remove <archive path>` is their cleanup. That command deletes the
  worktree's HEAD reflog, and with it the only reference to those commits.
- The backlog row's falsifier says the change FAILS IF "a commit it made is on no origin branch", and these runs
  show exactly that.

**Fix: invert D2 so it fails closed.** Take every oid the HEAD reflog records (`git log -g --format=%H HEAD`, not
only the "made" ones). Require each to be reachable from `--remotes=origin` or contained in a merged same-repo PR's
head (`landed_in` already computes that containment). Anything else keeps the checkout. An oid whose object is
missing makes `rev-list` fail, which also keeps it. Merged review checkouts still qualify: their HEAD is a merged PR
head. Add `drevert`/`dam`/`drebase` as adjacent negatives in `_detached_world`, with `dcommit` as the control.

### CL-M1 (MEDIUM): two of the detached guards have no case, and a mutant that deletes either one passes 155/155

`scripts/prune-merged-worktrees.py:536-538` (the unfetched-merged-PR 2 h hold) and `:548` (the refused-move memory).

I built two mutants in a full scratch copy of `scripts/`:
- **mutA** replaces the `late` append with `pass`. Self-test: **155/155 passed**.
- **mutB** turns `if refused_now(...)` into `if False:`. Self-test: **155/155 passed**.

The two matter differently:
- **mutA is on the dangerous side.** A detached HEAD inside a just-merged batch PR whose head this clone has not
  fetched yet gets archived inside rule 3's 2 h window.
- **mutB only repeats a FAILED report.**

`_detached_world` has no unfetched head and no refused entry, so neither guard can be killed.

**Fix:**
- Add a detached case built like `_batch_world`'s CX-H2 case: an unfetched merged head merged 1 h ago keeps it, and
  the same head merged 3 h ago does not.
- Add a refused-at-this-HEAD case.
- Give each its own mutation in `prune-merged-worktrees.json`.

### CL-L1 (LOW): D2 has a reflog-expiry bound that is not written down

`scripts/prune-merged-worktrees.py:498-544`. After `git reflog expire --expire-unreachable=now HEAD` (what `gc` does
after `gc.reflogExpireUnreachable`, 30 days by default), the checkout `dexpired` was archived. Its reflog kept only
the current entry, though the unique commit's object was still present (`cat-file -e` succeeded).

`own_commit` states this bound for branches: expired, so fail closed. `evaluate_detached` reaches the opposite
outcome (an empty `made` admits), and its docstring says only "A reflog that does not read is KEPT."

**Fix:** state the bound in the docstring. The CL-H1 inversion does not close it either: the expired entry is gone
from every list. A stronger fix needs an object-level walk (`git fsck --unreachable` restricted to the worktree),
which costs too much here.

### CL-L2 (LOW): a failed import of the archiver crashes goal-tree's checkout listing instead of reporting CANNOT RUN

`scripts/goal-tree.py:892`. `_sibling("prune-merged-worktrees").archive_dir(main)` runs outside the guarded
`identify()` thread, and the caller at `:2594` has no `try` around it.

Two things can make that import raise: a syntax error in `prune-merged-worktrees.py`, or one of the siblings it
imports at load time going missing (`check-stalled-work.py`, `check-review-rounds.py`, which I hit while building the
mutants). Either way the exception escapes `list_checkouts`. That breaks its documented contract: "(None, why) —
CANNOT RUN, never an empty list".

**Fix:** wrap the default `archive` lookup so a failure returns `None, "the archive directory could not be named
(...)"`. Alternatively, keep listing and name the archive skip as not applied.

### CL-L3 (LOW): a custom `--archive-dir` is not covered by the goal-tree skip, and the bound does not say so

`scripts/goal-tree.py:892`. goal-tree only ever skips the DEFAULT archive. The archiver's `--archive-dir` puts moved
checkouts somewhere goal-tree still measures. This is a false negative only (it costs time and hides nothing). The
docstring's BOUND names "one moved elsewhere by hand" and should also name `--archive-dir`.

### Checked and clean

- **Prefix test.** `startswith(arc + os.sep)`, where both sides are `realpath`ed and `arc` is `rstrip(os.sep)`ed. A
  sibling such as `arcx/` stays listed (the new case covers this, and the bare-prefix mutant is killed). Symlinks
  resolve on both sides. A trailing slash is stripped. Case: git records the path exactly as the archiver spelled it
  (`Path.home()`), so the two spellings match.
- **The 24 h clock.** It compares `%gd` under `--date=unix` (integer seconds, confirmed in the probe output as
  `HEAD@{1797488245}`) with `now.timestamp()` on an aware UTC datetime. No timezone path exists.
- **Live work under the archive.** goal-tree can hide a live checkout only if one is under the archive. The only way
  one gets there is the archiver's move, which rule 5 refuses while a process's cwd is inside.
- **Untracked files and stash.** A move carries untracked files along. The stash is shared across worktrees, so a
  move does not touch it.
- **An empty or absent reflog.** `when is None`, so the checkout is KEPT (the pure case covers this).

Verdict: NOT CONVERGED (1 HIGH: CL-H1).
