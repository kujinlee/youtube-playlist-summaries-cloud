Reviewed head: 461784613384712767363d2261af8a3f0be095a6

# Round 3 — fix-862-asks-on-branches — Claude half
Verdict: CONVERGED

Subject `5a58e77b..46178461` (the round-2 fold), read in the detached tree `review-862-r3`. Nothing above LOW was
found. Every R2 construction is fixed when re-run independently. All 10 new mutations go red on the case each one
names. The self-test passes 729/729, and the 694 manifest rows equal the pin.

Four LOW findings. Three were caused by the fold (fix_induced: true), all in `asks-reader`, and all at the new HEAD
source or the fetch's new timeout. None is a silent miss: in each, the contract (an open ask is shown, or its source is
named NOT READ) still holds. Thrashing check, stated for the coordinator rather than decided here: round 2's R2-3 and
round 3's R3-1/R3-2/R3-3 are fix-induced findings in one component in consecutive rounds. Under the literal arming
condition that is THRASHING, but every round-3 one is LOW. I found no case where the fold made the page wrong rather than
merely less complete or noisier.

## Findings

### R3-1 — LOW — fix_induced: true — one unborn or missing worktree HEAD turns EVERY worktree HEAD source into NOT READ

`scripts/goal-tree.py:1982-1990`. The HEAD list keeps any `r["head"]`, including git's null OID `0000…` for a worktree
on an unborn branch (`git worktree add --orphan`). That OID goes into ONE `git rev-list <heads> --not <master>`, which
exits 128 (`fatal: bad object 0000…`). Then `heads = {}`, so the detached worktree's real ask is dropped as well.

Evidence (probe `orphan`): before the orphan worktree, `{'2026-12-09-det.md': [('in worktree det', False)]} []`. After
`git worktree add --orphan -b newroot …`, the result was `{}` plus `["the worktrees' HEAD commits NOT READ (git rev-list
exited 128: fatal: bad object 0000000000000000000000000000000000000000)"]`. The failure is named, not silent. However,
one unrelated worktree blinds the whole source. A worktree whose HEAD commit is missing would behave the same way.

Fix: pass `--ignore-missing` to that rev-list. Verified: `git rev-list --ignore-missing 0000…0 <m> --not <m>` gives rc 0,
and the same command without the flag gives rc 128. Alternatively, drop a null OID when building `heads`.

### R3-2 — LOW — fix_induced: true — this checkout's own HEAD is read a second time as a tree source

`scripts/goal-tree.py:1993-1997`. When this checkout is detached at an unmerged commit, its HEAD becomes a source with
`here=False` and `report=True`. The plan's `here` entry (`listdir`, at `scripts/goal-tree.py:1890-1894`) and
`needs_from_asks` already read every file in it, so this source adds nothing. It also causes three side effects:
- a malformed committed ask is reported TWICE: probe `here` gave `errors["asks"]` =
  `…bad.md: the first line must be '# <question>'; …bad.md: the first line must be '# <question>' (in this checkout) — NOT READ`;
- the HEAD copy ties with the file copy at order `(ASK_HERE, root)`, and `min` picks the HEAD copy because it is judged
  first. `asks_with_copies` (`scripts/goal-tree.py:2078-2081`) then builds the item from the COMMITTED blob, not this
  checkout's own item, so an uncommitted edit's text and its "uncommitted," label are lost;
- `p == str(root)` compares paths without `realpath`. Reached through a symlink, the copy is labelled
  `in worktree here`, not `in this checkout`. Probe `symlink`:
  `[('in worktree here', False), ('in this checkout', False)]`.

Fix: leave out the HEAD of the worktree whose `realpath` equals `realpath(root)` when building `heads`. Its files are
already read in full.

### R3-3 — LOW — fix_induced: true — the page's master fetch now has at most 30 s, not 60 s, and that also feeds the merged section

`scripts/goal-tree.py:2280-2284`. R2-3's fix gives the ONE fetch `min(60, time left)`, which starts at most
`ASKS_BUDGET_S` = 30. The same `rc` sets `errors["merged"] = fetch_why`. A fetch that takes 30–60 s used to succeed. Now
it is killed (SIGKILL of the process group, `session-state.py:180-185`), and the merged section goes NOT READ as well as
the asks. The failure is named, not silent. The fix was asked for. I report this only because it reaches a section
outside #862's scope.

Evidence: probe2 at budget 0.2 s, fetch 0.6 s: the fetch was given `0.2` and returned 124, and
`origin branches not refreshed: git fetch origin exited 124`.

Fix (if wanted): accept it as the cost of the bound and note it at the call site. Or give the fetch its own 60 s and
start the ask deadline AFTER the fetch, which makes the ask bound "30 s after the fetch" rather than end-to-end.

### R3-4 — LOW — fix_induced: false — an exception in this checkout's own read discards every other copy that WAS read

`scripts/goal-tree.py:2383-2385`. When `own_asks` holds `exc`, `errors["asks"]` names only `docs/asks/`.
`copies`/`more` from `ask_copies` were computed, but they are dropped. Branch asks are then hidden, and the reason does
not name their sources.

Evidence (probe `exc`): control `({'2026-12-09-w': 'on branch w'}, '')`. With `needs_from_asks` raising:
`({}, 'docs/asks/ NOT READ (RuntimeError: fixture)')`. This was already the case before the fold, which never called
`ask_copies` after such an exception. The fold now computes the copies and throws them away.

Fix: on `exc`, still run `asks_with_copies([], copies)` and append `more` to the problem.

### Checked and not a defect

- **(a) R2-1**: an untracked ask in a `.claude/worktrees/review-zz` detached worktree was shown as
  `uncommitted, in worktree review-zz`, with no problem, through both `ask_copies` and `collect`.
- **(a) R2-2**: an ask committed on a branch, with a detached worktree at that commit and the branch then deleted, was
  shown as `in worktree det`. Two detached worktrees at the same commit gave one copy (`dup`). A pruned detached
  worktree whose directory is gone still has its committed ask read from git, and the directory is named NOT READ
  (`pruned`).
- **(a) R2-3**: on a budget of 0.2 s with a 0.6 s fetch, `collect` returned in 0.49 s. The fetch was given 0.2 s, and
  the late sources were named. On a budget of 0.5 s with a 0.1 s fetch, everything was read with no problem. The
  self-test case (a 2 s fetch and a 2 s stuck read on a 0.3 s budget) passes.
- **(b) Answered shown as open**: a detached worktree was left at the open-ask commit, then the answer was
  squash-merged and the branch deleted. Result: `[('on master', True), ('in worktree old', False), ('in this checkout',
  True)]`, so it is ANSWERED by the any-copy rule.
- **(b) One ask twice**: `asks_with_copies` keys by name, so it is impossible. The only duplication is R3-2's problem
  text.
- **(b) The `--not origin/master` filter**: by `rev-list` semantics, a head appears in the output iff it is not an
  ancestor of master. A head that is an ancestor of another unmerged head is still listed. Hiding an ask that is not on
  master's tip needs master to have dropped it (revert, `-s ours`, deletion), which is the stated merged-branch bound.
  With `master` unread, heads are read unfiltered, but master is already named NOT READ.
- **(b) Background threads**: `own_reader` and `ask-worktrees` are daemons. They write only their local dicts, and the
  caller snapshots those under a join or lock. `git status` uses `--no-optional-locks`, so nothing writes to the
  repository. In probe2, no thread was still alive 0.5 s after `collect` returned (the 0.6 s fetch ran on the main
  thread).
- **(b) Deadline arithmetic**: `ask_copies` with a deadline −5 s, 0 s and +0.1 ms in the past or future did not crash.
  It named the branches' asks and each worktree NOT READ. Every call gets `max(left, 0.01)`. Cosmetic, and present
  before the fold: the late message lists the main checkout twice (once as `root` and once as `cwd`). When time runs
  out mid-pass, the same source can be named twice (`rev-list exited 124` and then the `late` line).
- **(b) A failed `git worktree list` or `rev-list`**: each is named, and both are pinned by self-test cases whose
  mutations go red (below).

## Commands run

- `git log --oneline -3; git diff --stat 5a58e77b..46178461; cat` the r2 coordinator doc: rc 0
- `cat` the r2 Codex half and the r1 coordinator doc: rc 0
- `git diff 5a58e77b..46178461 -- scripts/goal-tree.py`: rc 0
- `sed`/Read of `scripts/goal-tree.py` 1700-2130, 6500-6515, and the mutation diff: rc 0
- `git --version` (2.49.0); `python3 scripts/goal-tree.py --self-test`: rc 0, 729/729, 24 s
- the manifest row count (694) and its pin in `scripts/mutations/expected_mutations.py:502` (694): rc 0
- `python3 $TMPDIR/r862r3/mut.py <tree> $TMPDIR/r862r3`: rc 0. `git archive HEAD` was copied once to
  `$TMPDIR/r862r3/src`, and each of the 10 `backlog #862: R2-*` mutations was applied to its own copy, each anchor
  matching exactly once. All 10 self-tests ended rc 1 with the case named in `expect` among the `[FAIL]` lines:
  R2-1 review skip (726/729), HEAD never a source, not deduplicated, merged HEAD read, failed listing silent, failed
  merged-test silent, failed merged-test unfiltered, fetch given 60 s, own read joined unbounded, late own read not
  named (each 728/729).
- `python3 scratchpad/r862r3-probe.py <tree> a|orphan|zero`: rc 0 each (temporary repositories under `$TMPDIR`)
- `python3 scratchpad/r862r3-probe.py <tree> exc|here|ans|dup|symlink|pruned`: rc 0 each
- `python3 scratchpad/r862r3-probe2.py <tree>`: rc 0 (the end-to-end deadline with a fake slow fetch)
- `git rev-list [--ignore-missing] 0000… <m> --not <m>` in a scratch repository with an orphan worktree: rc 0 with
  the flag, rc 128 without it
- Two calls were refused by hooks and re-issued: a 280 s timeout, and a heredoc the CI-capacity hook misread. A
  `$d` `rm` was also refused, so the scratch repository is left at `scratchpad/orph1`.

No tracked file in the review tree was edited. No network, no GitHub, no push.

VERDICT: CONVERGED
