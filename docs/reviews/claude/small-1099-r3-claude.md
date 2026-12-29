Reviewed head: d2578421c4e09fc0cfb7c8e5568744117f58243c

Round 3, Claude alone, of backlog #1099 and backlog #1092: the fold `6c9949181`, the two rulings, and a short look at `git diff fc265cafb..HEAD -- scripts`. Run on macOS, Python 3.14.4, in a staged copy with its own HOME and TMPDIR.

## Findings

**CL-1, MINOR, `scripts/gen-goals-page.py`, `_at_home`, the `finally`.** `os.chdir(cwd)` is its first line, and it is the only line there that depends on the outside world. If it raises, nothing after it runs. I made the start folder disappear, and in a second run lose its permissions, while the case ran. Both times the case went red by its name, but HOME, `sys.argv`, `ROOT`, `DOCS`, `DATA`, `EXPLAINERS` and `page_markup.ROWS` kept the fixture's values. The process was left in a deleted folder. No case is affected today, because this is the last case of the suite. A case added after it would be.
Fix: move `os.chdir(cwd)` to the last line of the `finally`. It still runs before the temporary folder is removed.

**CL-2, MINOR, `scripts/gen-goals-page.py`, `_at_home`, `os.getcwd()`.** Started from a folder that has been deleted, or that has mode 000, the suite is now red: 117/118, exit 1, `FileNotFoundError` or `PermissionError` as the `got` of this case. The suite before the fold gave 118/118 and exit 0 in both. So the fold is a little worse there, though loud, and nothing had been changed when it raises. The harness and CI start suites in a folder that exists. `goal-tree.py --self-test` was already red from a deleted folder at `fc265cafb` (7 cases); its new case now also ends that suite early there (532/540, "suite body ended early").
Fix: none needed. If wanted, catch the `OSError` and return to `ROOT` instead.

## Held

- **A, everything is put back in the ordinary case.** I ran the suite body in-process and compared the state before and after: working folder, HOME, `sys.argv`, the four globals, `page_markup.REPO` and `ROWS`. Nothing changed, with the code as it is, with each mutation, and with HOME unset at the start. No temporary folder was left behind.
- **B, the mutations.** Both "backlog #1092" entries are attributed by exact name, beside a green control (118/118). In each, this case is the only red one. Started in a folder that holds a real folder named `~`, neither mutation wrote a file there or in HOME. All 53 entries of the manifest are still attributed.
- **B, the other cases.** The output of the suite started in the project and in `/` is identical, line for line. The folder is changed only inside this last case, so no other case runs with it changed.
- **C, the rulings.** I printed the live threads at the moment the launcher is replaced, in part `t12`: only `MainThread`; the part passes 311/311. `SELF_TEST_PARTS` starts one process per part, and `run_all` joins its pool before it returns. The grandchild can end in three ways only: a kill, the end of `life`, or 300 s. `dead` is read before `shut` closes `life`. The waits from the grandchild's start to that read add up to about 183 s at most (60, 1, 1 + 1, 60, and up to 60 for the first byte), below 300. The replaced launcher was there before this change too. The reason for declining the end-of-file point is accurate: the check shows that the process ended, and the ruling says openly that reaping is not checked.
- **D, the shipped commands.** `page_chrome.home_path` is the one copy, and all six options of the four generators that name an output file use it. The goals page prints and checks the expanded path. `Path` defaults are not passed through the converter. I found no wrong answer.

## Not checked

- Linux: nothing ran there.
- The real mutation harness, and the two long ci-capacity mutations, which round 1 ran.
- An interrupt between two lines of the case's set-up or of its `finally`.
- The staged copy had no `node_modules`; the suites I ran were green without it.

VERDICT: CONVERGED
