Reviewed head: c5e1e46b8a55e0c442a1d5c27c811d5d61ad9f80

# Small defects, backlog #1154 — round 1, Claude half

Subject: commit `376e73d75` alone, on branch `small-defects-1152` (HEAD `c5e1e46b8`). Trials ran in a scratch folder and a private clone outside the repository, with a scratch HOME.

## Findings

None. No trial refuted a claim. Two limits that are not defects today are written under C and E.

## Held

- **A. No maintenance is started in a built tree (git 2.49.0).** With `GIT_TRACE` in a repository that holds the two settings, `add`, `commit`, `branch -M`, `clone --bare`, `fetch`, `merge` and `gc --auto` start no background program. Control: without the settings a commit and a fetch each start `git maintenance run --auto --quiet --detach`; a plain clone does not. Of the two, `maintenance.auto=false` is the one that stops it here: with `gc.auto=0` alone the program is still started.
- **B. The listed trees are quiet.** `suite_seen` lists trees that come from `wave3_world`, `new_project`, `wave_tree` and `_copy`, which all end in `_commit`, and two fake folders with no git. Three other places commit without the settings: lines 7835 (`shipped_fixture`), 8869 (`src_tree`) and the `plain` repository of the new case. None is listed by `suite_seen`. The folder that holds the trees of 8869 is removed with `ignore_errors=True` (9240). `plain` is removed by `TemporaryDirectory`: 150 commits, each followed at once by the removal, with git 2.49.0 and 150 with 2.50.1 gave no error and left no folder. `history_tree` and the clones at 11893 and 12014 make no commit.
- **C. Writing to `.git/config` between `init` and `add` suits every caller.** Callers give a fresh folder or commit again in the same repository. With the section there twice `git config --get-all gc.auto` prints `0` twice, and git works without a complaint. Limit: in a worktree, where `.git` is a file, the write raises `NotADirectoryError` and not `NotRun`; I found no caller that gives `_commit` such a tree.
- **D. No comparison sees the change.** `_files_now`, `_paths` and the listings near 8878 leave `.git` out; the read of `.git/config` at 11491 looks for the word `master`, which the settings do not hold; `git status --porcelain` is empty after the commit.
- **E. The new case can fail, and passes for its stated reason.** Each part also asks that the trace holds `git commit`, so a missing trace is not a pass. Settings of the machine do not reach it: the fixture's environment turns the system and global files off. The trace line is written before the program starts, so there is no race in reading it. Limit: its third part would be red, not falsely green, on a git that starts `gc --auto` in place of `maintenance run` (from memory, older than about 2.29).
- **F. `wave4_clone` is as before.** The constant holds the same text, written to the same two files at the same two moments.
- **G. Mutations, counts and the row.** In the private clone, with the part `wave3` of the suite: the settings not written gives 177 of 178, and the settings written after the commit gives 177 of 178; the one red is the named case both times. `check-plan-code.py --anchors .` passes, so each anchor is there once and the pin 437 equals the manifest. The whole suite says `522/522 self-test cases passed`. `check-sweep-growth.py --base origin/master`: growth 5,182.3 s, allowance 5,244 s, OK. Row 1154 agrees with the log of job 164644658475 (git 2.56.1, `a file gone: tree/.git/objects/maintenance.lock`); every file of PR #836 is under `docs/`.

## Not checked

- **A:** git 2.56 was not run here. That the same two settings stop it there is inferred. fsmonitor was not tried; no setting in the built trees turns it on.
- **B:** the removal race with git 2.56 and on Linux. That the lock made this job red is inferred from the file's name, as row 1154 says itself.
- **C, D, F:** read, and covered by the green suite; no trial of their own beyond those named.
- **E:** no git older than 2.49 was run.
- **G:** the two mutations were run against the part `wave3` only, not the other three parts. CI's sweep was not run.

## Loosening answers
LOOSENING-CHECK 9b94b56218ba: not a loosening
LOOSENING-CHECK dca0a54f2ef5: not a loosening
LOOSENING-CHECK 4cfcb83265e5: not a loosening
LOOSENING-CHECK 803d567fca3c: not a loosening
LOOSENING-CHECK b36a1f0a1355: not a loosening
LOOSENING-CHECK e5ecf4e76db5: not a loosening
LOOSENING-CHECK eede1648282d: not a loosening
LOOSENING-CHECK 398b0b471546: not a loosening
LOOSENING-CHECK 42bf7238ec44: not a loosening
LOOSENING-CHECK ac8f2fd732db: not a loosening
LOOSENING-CHECK 38f18a1ca658: not a loosening
LOOSENING-CHECK a8c57e4037ec: not a loosening
LOOSENING-CHECK 5d0b8067a3b0: not a loosening
LOOSENING-CHECK e8ded4f0afe2: not a loosening
LOOSENING-CHECK aa174ebfd141: not a loosening
LOOSENING-CHECK f147366b062d: not a loosening
LOOSENING-CHECK 9fa50bc4c0f4: not a loosening
LOOSENING-CHECK 5a626b4f26a2: not a loosening
LOOSENING-CHECK d319fb1371c8: not a loosening
LOOSENING-CHECK 97e88d3aecb0: not a loosening
LOOSENING-CHECK 90dff0d38df7: not a loosening
LOOSENING-CHECK e4b4084cbf17: not a loosening
LOOSENING-CHECK ce250dbea0a4: not a loosening
LOOSENING-CHECK 76be1df6416f: not a loosening
LOOSENING-CHECK 2576240752c7: not a loosening
LOOSENING-CHECK 5af7fe68d334: not a loosening
LOOSENING-CHECK 4ed918f278c8: not a loosening
LOOSENING-CHECK 72971964cc68: not a loosening
LOOSENING-CHECK a526bae962be: not a loosening
LOOSENING-CHECK 130a81534a83: not a loosening
LOOSENING-CHECK 172e61c2d356: not a loosening
LOOSENING-CHECK d09c57408835: not a loosening
LOOSENING-CHECK 85ea836f693e: not a loosening
LOOSENING-CHECK 02e2b0e25f77: not a loosening
LOOSENING-CHECK b23c130806ca: not a loosening
LOOSENING-CHECK a948ddf68e3f: not a loosening
LOOSENING-CHECK 87a9bdbf8201: not a loosening
LOOSENING-CHECK e1de25cc33d8: not a loosening
LOOSENING-CHECK df718fc310c1: not a loosening
LOOSENING-CHECK 81c5ecd32323: not a loosening

VERDICT: CONVERGED
