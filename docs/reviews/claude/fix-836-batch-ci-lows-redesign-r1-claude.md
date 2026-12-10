Reviewed head: 9a640c7696fc847cadab9237a6e9db7cf2b00bda

# batch-ci redesign (no local batch branch), round 1, Claude half

The code under review is `scripts/batch-ci.py` and `scripts/mutations/batch-ci.json` at `3480e298a`; the later commit adds review records only. "Base" is `f80fc68e`. The Codex half of this round was not read.

**Result: no High, no Medium, six Low, no BLOCKER.** The redesign's main claims held under every input I ran, except one sentence in a comment (CL-L6). Two of the Lows are rules the code keeps and the suite no longer (or does not) protect.

## Findings

### CL-L1 (Low): nothing in the suite notices a `plan` that leaves its temporary worktree behind

- **Where:** `scripts/batch-ci.py:1025-1026`, the `finally: _drop_worktree(run, root, wt)` in `plan`.
- **Input:** in a scratch copy, that `finally` was changed so the worktree is dropped only when the loop succeeds.
- **What happens:** all 118 end-to-end cases stay green. The change is a real one: for a plan that stops part-way, the branch leaves `worktrees: 0, tmpdirs: 0`, and the changed copy leaves `worktrees: 1, tmpdirs: 1`.
- **What should happen:** a case goes red.
- **Base:** the same change to base goes red at once, in "R2-F5: a plan that stops part-way (CANNOT RUN, rc 2) deletes its local batch branch…", because git will not delete a branch checked out in a worktree that still exists. The old case protected the removal indirectly.
- **Caused by the redesign:** yes. This is the one surviving rule I found that lost its protection. The code itself is correct.
- **Fix:** in the part-way-stop case, also assert that `git worktree list` has no extra entry, and add the mutation.

### CL-L2 (Low): the EMPTY value of the lease is not protected by a case

- **Where:** `scripts/batch-ci.py:1050`, `--force-with-lease=refs/heads/{branch}:`.
- **Input:** the trailing colon removed. git then compares with the remote-tracking ref instead of requiring that the branch does not exist.
- **What happens:** all 118 end-to-end cases stay green. With two `plan --push` runs in one minute from one clone, the second with `--exclude 1`, the branch ends rc 0 then rc 2 and GitHub's branch does not move. The changed copy ends rc 0 and rc 0, and the second run OVERWRITES the first batch.
- **Base:** no lease existed, so the rule is new. The manifest covers removing the whole flag (entry 145, which is killed), not this one-character form.
- **Caused by the redesign:** yes. The code itself is correct.
- **Fix:** add the two-plans-in-one-minute case from one clone, and the mutation.

### CL-L3 (Low): the "nothing merged" check accepts a local branch called `MERGE_HEAD`

- **Where:** `scripts/batch-ci.py:1016`, `git rev-parse --verify MERGE_HEAD`.
- **Input:** two PRs with the same head, and a local branch named `MERGE_HEAD`.
- **What happens:** rc 0, and the batch is sent with PR #2 as an EMPTY member. With no merge in progress, git resolves the name to `refs/heads/MERGE_HEAD`.
- **What should happen:** CANNOT RUN, as without that branch.
- **Base:** rc 2, "nothing to commit, working tree clean". Nothing is sent.
- **Caused by the redesign:** yes. It is Low because nobody has a reason to make such a branch, and the content sent is still right.
- **Fix:** compare the printed id with `head`, and make a difference CANNOT RUN. A same-named branch at exactly `head` would still pass; reading the file at `git rev-parse --git-path MERGE_HEAD` closes that too. The message could also name the PR: today it is only "fatal: Needed a single revision".

### CL-L4 (Low): commit hooks and commit signing no longer apply to the batch's merge commits

- **Where:** `scripts/batch-ci.py:1018`, `git commit-tree` in place of `git commit`.
- **Input and result:** a failing `pre-commit`, `commit-msg` or `prepare-commit-msg` hook: base is rc 2 with nothing sent, the branch is rc 0 and sends. `commit.gpgsign=true` with a signing program that fails: base is CANNOT RUN, the branch sends unsigned commits. A failing `pre-merge-commit` stops neither.
- **Caused by the redesign:** yes.
- **Effect here:** none today. This repository's hooks folder holds only `pre-push`, which still runs (see below), and `commit.gpgsign` is unset. `_refresh` already used `commit-tree` on base.
- **Fix:** one BOUND line in the comment is enough.

### CL-L5 (Low): in `land`, an error raised by the release still hides the failed refresh push

- **Where:** `scripts/batch-ci.py:1254`, `finally: if rid and not pushed: _settle(… "--release" …)`.
- **Input:** `land --land` where the refresh push fails with CANNOT RUN and the release then raises `OSError`.
- **What happens:** the run ends with `OSError: release vanished`; "THE SEND FAILED" is never printed. With a release that does not raise, the push failure is reported, rc 2.
- **Base:** the same. NOT caused by this branch. `plan` got the guard (X2-M2); this is the other site of the same class. From reading only: the real `_run` turns a timeout into a return code, so this needs an error in starting the process.
- **Fix:** share one release helper between the two sites, or file it.

### CL-L6 (Low): a HEAD moved between members can end in ejections, not CANNOT RUN

- **Where:** the comment at `scripts/batch-ci.py:1019-1020`: "a HEAD that someone else moved is CANNOT RUN".
- **Input:** three PRs; after member 1, another session runs `git symbolic-ref HEAD refs/heads/victim` in the temporary worktree.
- **What happens:** rc 0. PRs #2 and #3 are EJECTED with "Your local changes to the following files would be overwritten by merge", and a correct batch holding only PR #1 is sent. The output names the members and the ejections truthfully, and `victim` is not moved.
- **Base:** the same. Not caused by the redesign, except for the sentence.
- **Better than base:** with `git checkout victim` or `git reset --hard origin/master` at the same point, base sends a batch that claims three members and LACKS files of some of them; the branch is CANNOT RUN and sends nothing.
- **Fix:** narrow the sentence, or check HEAD against `made` before each merge.

## Claims I tried to refute and could not

- **Local refs.** No `plan` I ran made, moved or deleted a local `batch/…` branch.
- **Same content as base.** With fixed dates and identity, the commit id, history and ledger text equal base's for: an ejected member between two good ones, a merge that changes nothing, a stacked pair with the inner PR first, passing hooks, and 13 git settings (among them `commit.cleanup`, `core.commentChar`, `i18n.commitEncoding`, `merge.ff=only`, `core.autocrlf`).
- **What is sent.** Whenever a batch was sent, its id was the id the gate was asked about.
- **States on GitHub.** Same commit already there: rc 0, not moved, reservation kept (as on base). An ancestor, an unrelated commit, a descendant, or a branch `batch` that blocks the name: rc 2, not moved, reservation released. A tag of the same name and a stale remote-tracking ref: sent correctly.
- **The plan-leak hook.** With the repository's real `.githooks/pre-push` and checker in a throwaway clone with a synthetic plan, git passes the commit id in the local-ref field and the checker reads the push normally. A clean batch is sent ("hits 0"). A batch whose merge adds plan text is blocked ("hits 1"), rc 2, reservation released. Base gives the same two results.
- **Interruption.** A Ctrl-C and an `OSError` before and after every command of a two-member `plan --push` (76 commands). The original error was the one reported every time. What is left behind: a temporary folder or worktree if the stop lands on `git worktree add` or `git worktree remove` itself, and the reservation if it lands after the gate reserved and before its answer was read. Base has the same windows, plus leftover local branches: 36 ends with something left on base, 26 here.
- **A failed worktree creation.** A `post-checkout` hook that fails: rc 2, and the worktree stays behind, on base and here.
- **`land`.** A normal landing with a refresh, its re-run, and the final landing work, and nothing is left held.

## The manifest

- **Removed entries.** 21 names are gone against round 2. All but one concern the removed local branch or its clean-up. The remaining one, the push's "did it leave" guard, is replaced by entry 125. The rule that lost its protection is CL-L1, which had no entry of its own.
- **Anchors.** Every anchor in the manifest occurs exactly once in the source.
- **All 14 new entries, 137 to 150,** were applied in a scratch copy. Every case each one names went red. An unchanged control ran 118 cases with none red.
- **My own:** dropping `merge --quit` is killed by many cases; swapping the parents stops the suite with an error; the two that survive are CL-L1 and CL-L2.

## The loosening answers that are not "not a loosening"

The question asks whether the branch still refuses EVERYTHING master refused on that path. For three ids the literal answer is no.

- **328fbcdfe207 and d0908b3439d1:** master refused a plan when a local branch of the batch's name existed. The branch does not. This is intended and I found no harm: that refusal protected a local branch that is no longer made, the other session's branch is untouched, and the lease now refuses an existing different branch on GitHub.
- **46902801b486:** the old case also failed for a plan that kept its worktree; the new suite does not (CL-L1).

For the push ids, the branch is stricter than master: an ancestor on GitHub was fast-forwarded and is now refused.

## What I ran

- `python3 scripts/batch-ci.py --self-test`: 226/226 on Python 3.14.4 and 226/226 on Python 3.12.
- Probe scripts over throwaway repositories with a local bare remote, an in-process fake `gh` and a fake capacity gate, on base and on the branch. They run real `git push`, only to that local bare remote. No real `gh` ran, and neither `plan --push` nor `land --land` ran in the real repository.
- The mutation runs call the manifest's edits on a copy and run the end-to-end cases, not the repository's mutation harness. Each stops once all its named cases are red.
- Three commands passed the tool's 180-second limit and were moved to the background, where they finished: the interruption sweep, one wait for it, and one mutation batch. This departs from the rule to keep every command in the foreground.

## Not run

- The full mutation sweep, and any manifest entry other than 137 to 150.
- Anything against real GitHub, the real capacity gate's live state, or real CI.
- An interruption sweep of `land`; only the exits named above were run.
- A signal delivered to a running git child process; interruptions were raised between commands.
- Other git versions than 2.49.0, and Linux.

## Loosening answers
LOOSENING-CHECK 328fbcdfe207: finding: a plan now proceeds when a local branch of the batch's name exists, which master refused; intended and harmless, since no local branch is made or touched
LOOSENING-CHECK d0908b3439d1: finding: the same removed refusal as 328fbcdfe207: a local branch of the batch's name no longer stops a plan; intended and harmless
LOOSENING-CHECK 9155d4ec6b6e: not a loosening
LOOSENING-CHECK b7ea075aea34: not a loosening
LOOSENING-CHECK 0ecf35f59ef1: not a loosening
LOOSENING-CHECK c41cbc175ad6: not a loosening
LOOSENING-CHECK 56a542430130: not a loosening
LOOSENING-CHECK 56c695ee186d: not a loosening
LOOSENING-CHECK 8b621981b7fa: not a loosening
LOOSENING-CHECK fb9296ae66c0: not a loosening
LOOSENING-CHECK 936169d7aac2: not a loosening
LOOSENING-CHECK 9d18f2b397a7: not a loosening
LOOSENING-CHECK d69642d2c12d: not a loosening
LOOSENING-CHECK d6d23b4dd873: not a loosening
LOOSENING-CHECK 22d947f6da22: not a loosening
LOOSENING-CHECK 8ee005f28c22: not a loosening
LOOSENING-CHECK 0d8806ba0e02: not a loosening
LOOSENING-CHECK a3d1e5e238db: not a loosening
LOOSENING-CHECK 92150e7dadfc: not a loosening
LOOSENING-CHECK a64bfd2e4b38: not a loosening
LOOSENING-CHECK 71fbcf613ca8: not a loosening
LOOSENING-CHECK 31c024d03e1f: not a loosening
LOOSENING-CHECK a90b4693f2cb: not a loosening
LOOSENING-CHECK 46902801b486: finding: the suite no longer fails for a plan that stops part-way and keeps its temporary worktree, which master's case caught (CL-L1); the code itself still removes it
LOOSENING-CHECK 3d88b8ee4f84: not a loosening
LOOSENING-CHECK 0948cebf4c08: not a loosening

VERDICT: CONVERGED
