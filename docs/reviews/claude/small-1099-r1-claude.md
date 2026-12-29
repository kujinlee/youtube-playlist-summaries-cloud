Reviewed head: 637c480e776fd088cc94fa2e6dcb8600d9d93d09

Round 1, Claude half, of backlog #1099 and backlog #1092: `git diff fc265cafb..HEAD`. Run on macOS, Python 3.14, in staged copies with their own HOME. The Codex half was not read.

## Findings

None: no Blocker, no Major, no Minor.

## Held

- **A, nothing left behind.** The case was run through `_task2_cases` and stopped at random moments from 0 to 1.3 s after `Popen` was entered, two thirds by SIGKILL and one third by Ctrl-C, each child tagged in its argv. 294 runs with the gate as it is and 209 with `os.killpg` made to do nothing: 0 tagged processes 0.3 s later. A positive control showed that the search does see both processes. An earlier run without tags (two Ctrl-C and SIGTERM included, 23 stops with the right gate and 23 without the kill) counted one process after one SIGKILL at 0.06 s. That count covered the whole machine, and a later run saw other processes of this case nine times, so I read it as not mine; it did not come back in the 503 tagged runs. By reading: `Popen` closes every descriptor not in `pass_fds` before the exec, so `life_w` and `up_r` do not reach the child. The real suite starts each part as its own process, and no other thread is alive in this block, so the replaced `subprocess.Popen` and the pipe ends reach no other child.
- **B, red for its own reason.** Each of the two mutations turned exactly one of the 311 cases of part `t12` red, "the sleeping grandchild is dead afterwards", got `([True], False)`, in 63 s. By reading: a child that never starts leaves `began` empty, so the case is red; one byte only, or a start slower than 60 s, gives `began[0]` False, also red. `dead` is read before `life` closes, so the cleanup cannot make it green. Neither process can end before that by itself, short of its 300 s. Every wait is bounded (at most three of 60 s, then the gate's own).
- **C, the timing cases.** `took` still runs from the moment both processes are up to the return of the call, and is taken before the wait for `dead`. Both cases still read the same values as before.
- **D, one copy.** `home_path` is the only copy; no `_home_path` is left in `scripts/`. `--out` of the four generators and `--fragment-only` of the two that have it use it. All four imported `page_chrome` before this change, so no shipped set needs a new file; the suites of all four pass in a staged tree.
- **E, only the tilde changes.** Empty, relative, absolute, `./~/b`, `a/~/b` and an unknown `~user` give the same path as before. Defaults are `Path` objects, which argparse does not convert. In the worktree with a HOME of my own, `goal-tree.py --page` refused `--out=~/explainers/goal-tree.html`, the same with `..` in it, and the absolute spelling; the file there was untouched. The old code took the first as `./~/...` and did not see the served page.
- **F, the new cases.** HOME, the folder, `sys.argv`, the four globals, `page_markup.REPO` and `ROWS` are put back in a `finally`. With the fix taken out, no folder named `~` was left in a staged tree and the HOME of each run stayed empty. The goals case is the last of its suite; the 1127 cases of goal-tree pass with the new one in the middle.
- **G, the manifests.** All nine new or re-anchored entries die by the exact name in `expect`, beside a green control: page_chrome 1, gen-goals-page 2, gen-features-page 2, gen-backlog-page 1, goal-tree 1, ci-capacity 2 (these two in part `t12`). `check-plan-code.py --anchors .` is OK, so each anchor occurs once. The six pinned counts equal the manifests. The case counts 118, 1127, 244 and 1126 are what the suites print. The growth row adds up (230 + 12.9 + 12 + 0.7 + 0.3 = 256) and `check-sweep-growth.py` is OK. The closing sentences of both rows match what I ran; `PR #NNN` in them is still to be filled in.
- **H, choices the rows did not settle.** (1) The helper lives in `page_chrome.py`: right, all four already import it. (2) `goal-tree.py --record-agenda` still takes a tilde as it is: outside the row, and by reading it fails loudly (`CANNOT RUN`, exit 2) and writes nothing. (3) The backlog and features generators moved to the shared helper too: that is the "one module they all import" of the row. (4) One entry for two options became one for each: better, since either option can now regress alone and be caught.

## Not checked

- Linux: nothing ran there. By reading, `pass_fds`, `os.fork` and end-of-file on a pipe under `select` behave the same.
- The real mutation harness (`--mutate`); the two ci-capacity mutations against the whole suite rather than part `t12`.
- A SIGKILL of the whole `--self-test`, whose parts are processes of their own: only the process that runs the case was killed.
- The explain plugin as built and installed; the PR-only checks other than the growth check; `check-explain-waves.py`.

VERDICT: CONVERGED
