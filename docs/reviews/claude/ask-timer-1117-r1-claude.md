Reviewed head: c75e5c322aa86d7d8bcde4a934e8ff31da2ffa9e

# Claude half, round 1: ask-timer-1117 (backlog #1117)

**CL-1 — MINOR — The new comment says more than is true.** `scripts/ask_answerer.py:2630`

- **Evidence:** the comment says "a stall of 1 s would end any other". With the old loop and a wait of 1.2 s before `git cat-file`, four of the nine other rows went red, not all nine. The rows "no git", "no commit", "git gone after the commit was named", "git slow to list the files" and "a commit git cannot list" end before that timer starts, and stayed green. The commit message and the row in `docs/backlog.md` say four, which is right.
- **Fix:** `# only a row that runs out the 60 s: a stall of 1 s would end four of the others`

## Held

- **The stall before `git cat-file`.** Scratch copies outside the repository; the wait of 1.2 s was in the child process, in the K10 loop only. Old loop: 190/194, red are "a git that ends with an error after the last file", "a git that stops in the middle of a file", "a file git no longer holds" and "a disk with no room", each with "it took more than 60 s". New loop: 194/194.
- **A stall of 1.2 s before each file is written.** Old loop: 192/194 (the first and the last of those four rows). New loop: 194/194.
- **A stall of 1.2 s before `git ls-tree`.** Old and new: the same one red row, "git gone after the commit was named". That is my probe: it starts git through `sh`, so a missing git gives code 127 and not "No such file". No row went red for time.
- **No defect found that is newly unseen.** One edit of the product code each, in scratch copies of the new version:
  - `limit.start()` to `limit.cancel()`: "git slow to hand over the files" is red.
  - `raise ValueError("late")` to `pass`: "a disk slow to take the files" is red.
  - the "it took more than" message replaced: both rows are red, and "git slow to list the files" too.
  - `timeout=left()` removed from `ls-tree`: "git slow to list the files" is red.
  - git's exit code ignored, a short file accepted, a wrong reply accepted, any disk error accepted: the row that the manifest names is red each time.
- **The manifest.** Those edits, the message one apart, are seven entries of `scripts/mutations/ask_answerer.json`; each still turns red the K10 row it names. They cover both 60 s rows and the four rows that lost the fast timer.
- **Real load.** The self-test six at a time in parallel: 194/194 six times, 44 s in all, no K10 row red.
- **Required runs, unmodified head.** `ask_answerer.py --self-test` 194/194; `check-plan-code.py --anchors .` rc 0 (126 manifests); `gen-backlog-page.py --self-test` 354/354.
- **No product code changed.** The diff of the script is inside the self-test loop only.
- **Row 1117.** One line, and its status form `done — PR #N` is that of its neighbour 1116. "Which is those two" is true: "git slow to list the files" expects "more than 0.3 s".

## Not checked

- Pull request 824 did not exist when I looked (the newest was 823), so the number in the row is a forecast. Check it when the pull request is opened.
- The other manifest entries that name K10 rows (the listing's exit code, HEAD in place of the commit, no commit id, the removal of copies) were read, not run.
- Nothing was run on Linux. Each row still has its own bound of 5 s, so a stall of about 5 s can turn one red; that is as before, and the change does not claim otherwise.

VERDICT: CONVERGED
