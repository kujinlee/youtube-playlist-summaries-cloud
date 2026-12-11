Reviewed head: bdd77fe736d92f6a4bbc0507228d46b117dbb733

# fix-933-batch-ci-cleanup — review round 3 — Claude half (a re-check of the pin fold and the r1 fold)

Base: `origin/master` (`4dcb4eae3`, also the merge base). Scope: `git diff 69afccbd4..HEAD`, which is the round-1 fold
`d177b5b49`, round 2's records, and the pin commit `bdd77fe73`. No round before this one saw
`scripts/mutations/expected_mutations.py`.

## What I checked

### The pin: `scripts/mutations/expected_mutations.py` `"scripts/batch-ci.py": 170`
- **Counted the way the gate counts.** I loaded `scripts/check-plan-code.py` as a module and called its own
  `load_manifests(root)` and `manifest_counts(...)`, the code behind `pin_drift`. This counts every manifest entry by its
  `file` field, across all manifests. At HEAD: **170** for `scripts/batch-ci.py`, pin 170, `pin_drift` empty, no load
  problems. On a `git archive origin/master scripts` tree: **165**, pin 165, `pin_drift` empty. So the move is +5.
- **The 5 added entries** (`git diff origin/master -- scripts/mutations/batch-ci.json`, the five new objects at the end):
  1. `backlog #933 (1)`: the folder is deleted BEFORE git is asked (CL3-L1);
  2. `backlog #933 (2)`: a successful plan keeps its worktree (CL3-L2);
  3. `backlog #933 (2)`: a landing refresh never drops its worktree (CL3-L2);
  4. `backlog #933 (3)`: a clean-up's raise is no longer caught (CL3-L3);
  5. `backlog #933 (4)`: two ids released without a guard (CL3-L4).
  The other changed hunks in that diff are re-anchors of existing entries, with no new entries: T7-fold's release
  anchor, CL-L1's two `_drop_worktree(..., out)` anchors, X1-L1's `reraise=True` anchor, and the rmtree-fallback anchor.
  One `expect` line was added to an existing X1-L1 entry.
- **The comment does not name the 5 correctly.** See Finding L1.
- `python3 scripts/check-plan-code.py --anchors .` gave: every mutation anchor resolves exactly once, 115 manifests,
  rc 0.

### The round-1 fold (`d177b5b49`), re-read against master
- **`_worktree` / `_drop_worktree(..., reraise=True)`** (`scripts/batch-ci.py:936-942`, `:946-967`):
  - A failed `add` whose clean-up raises an Exception: the error is said on stderr, re-raised, caught by `_worktree`'s
    `except Exception`, and `raise failed` raises the add's own failure. That is master's outcome, plus one stderr line.
  - A clean-up raising a BaseException that is not an Exception (Ctrl-C): neither `except` clause catches it, so it
    propagates, as on master. The `finally: shutil.rmtree(wt.parent, ...)` still runs. The new case "backlog #933 (3): a
    Ctrl-C in the clean-up…" witnesses that the folder goes.
  - `reraise` defaults to False, and only `_worktree` passes True. Every other caller gets the say-and-continue
    behaviour that round 1 declined as CL1-F4.
- **The duplicate fakes:** the second copies of `release_crash_once`, `write_tree_fails` and `remove_crash` are gone
  (`:2313-2315`, `:2353-2357`). The first copies were identical and come first, so the deletion cannot change which
  branch runs.
- **The T7-fold anchor** now covers the whole line, comment included, with a trailing newline, so the mutant `pass\n`
  parses.
- **Tried to refute the claim that nothing wrong is pushed** (CL1-F4, not re-raised): in `plan`, the batch tip `made` is
  built with `commit-tree`/`update-ref` before the `finally`, and the push uses that object. In `_refresh`, `tree` is a
  `write-tree` object id taken before the `finally`. A clean-up that raises afterwards changes neither, so the pushed
  object is the one master would have pushed had it not crashed. `_merge_ready`'s unchanged call
  (`_drop_worktree(run, root, wt)`, `:997`) now says the error on stderr and returns the verdict already computed in
  `r`. That is the same class (a traceback becomes a warning) and admits nothing that `r` did not.
- `_ask`'s multi-id release (`:1458-1459`) now goes through `_release_at_exit`. It catches only Exception, and
  `raise CannotRun(...)` follows the loop unconditionally, so the refusal (rc 2, nothing pushed) is kept. Master ended
  in the release's own OSError. The branch ends in CannotRun, and every distinct id is still asked to release (case
  "backlog #933 (4) CL3-L4").
- `python3 scripts/batch-ci.py --self-test`: 240/240 self-test cases passed, rc 0, at HEAD.

## Findings

- **Low — L1, `scripts/mutations/expected_mutations.py:2083` (the pin comment), and the same text in the message of
  `bdd77fe73`.** The comment lists four subjects for the +5: "no worktree kept after plan --push or a refresh" (entries
  2 and 3), "a clean-up raise reported once and never replacing the first failure" (4), "the add's clean-up error
  reaching `_worktree`" and "every reservation id released at exit" (5). The third is not a new entry. It is the
  re-anchor of the existing `X1-L1: a failed git worktree add cleans nothing up` entry (round-1 CL1-F2). New entry 1,
  "git is asked FIRST, so an undeletable item keeps the entry out of git's list" (CL3-L1), is not named. The number
  is right and the gate is green. Only the provenance text is wrong, and a later reader reconciling the pin's history
  would look for an entry that is not there. Fix: in the comment, replace "the add's clean-up error reaching
  `_worktree`" with "git asked before the folder is deleted (CL3-L1)". A commit message cannot be amended after a
  review, so the comment is the place to fix it.

Nothing above Low. The three CL1-F4 lines are answered `finding` below, as round 2 answered them. They are intended
(backlog #933 (3)), and I found nothing wrong that gets pushed through them.

## Loosening answers
LOOSENING-CHECK d6cb52dd704d: not a loosening
LOOSENING-CHECK 4910f4f18e21: not a loosening
LOOSENING-CHECK 4c467a5f407d: finding: `_drop_worktree` now catches an Exception raised by its clean-up, says it in one line and returns, so `plan`, `_refresh` and `_merge_ready` continue (and may push) where master ended in a traceback; intended by backlog #933 (3) CL3-L3, and the pushed object was built before the clean-up
LOOSENING-CHECK e010913f2cd3: finding: the same change as 4c467a5f407d — the rewritten docstring states that a clean-up's raise "goes no further", which master's function did not do; intended, harmless
LOOSENING-CHECK ab9b9f8b4cb2: finding: `_refresh`'s clean-up now passes `out`, so a clean-up raise after a successful refresh is said and the landing continues to its push where master aborted with a traceback; intended by backlog #933 (3), `tree` was taken before the clean-up
LOOSENING-CHECK 7082d8adacb2: not a loosening
LOOSENING-CHECK d50653ab2001: not a loosening

VERDICT: CONVERGED
