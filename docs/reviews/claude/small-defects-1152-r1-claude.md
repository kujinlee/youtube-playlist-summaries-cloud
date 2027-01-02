Reviewed head: 73ab560ca673c252c71904f17bc0e7cb01be2dfe

Scope: `da02ddab6..73ab560ca` (backlog #1152, #1151, #1053). Trials of `--add` and `--set-after` ran in a scratch project with a scratch HOME.

## Findings

**CL1-1 · MINOR · `scripts/session-state.py`, `main`: the last `except TreeUnreadable` and its comment; the `--set-after` branch (claims B and F).**
Claim: an exit in a function of check-features.py that the tool calls is never a silent success. The comment says "only --add reads check-features.py".
True instead: `--set-after` reads it too. `_after_list` calls `parse_thread_line` of goal-tree.py, and that name is check-features.py's own function (`parse_thread_line = _CHECK_FEATURES.parse_thread_line`), taken without the guard. With `def parse_thread_line(*a): raise SystemExit(0)` appended to check-features.py, `--set-after zz 'PR #11'` on an entry with a thread ended with exit 0, printed nothing and left `after` as `[]`. No function there ends the program today, and the hole is older than this branch.
Smallest fix: take `parse_thread_line` in `_after_list` from `_check_features()` (or through the guard), and let the message of that handler fit both commands ("nothing was written").

**CL1-2 · MINOR · `scripts/session-state.py`, `_after_list` and `parse_after` (claim B, "no other way").**
An exit in a function of goal-tree.py itself has no guard. With its `parse_thread_line` replaced by one that raises `SystemExit(0)`, `--add ... --after 'PR #11'` ended with exit 0, no output, nothing stored. Needs an edit of goal-tree.py, as #1151 needed one of check-features.py. Older than this branch.
Smallest fix: hand goal-tree.py out through the same guard, with the script's name as a parameter.

**CL1-3 · MINOR · `scripts/session-state.py`, `main`, order of the modes (claim B, "no other way").**
`--add zz w d ... --migrate-kinds` prints "PROPOSAL (nothing written; add --apply)", ends with exit 0 and does not store the entry. `--migrate-kinds` is taken first and nothing refuses the two together. Needs no edit of any script. It is not silent, but it never says that the entry was not added. Older than this branch.
Smallest fix: refuse `--migrate-kinds` with `--add`, as the stray-flag check above it does for its flags.

**CL1-4 · MINOR · `scripts/session-state.py`, `_NoExit.__getattr__` (claim B).**
Only a `types.FunctionType` is guarded. With `@functools.cache` put on `requests_by_goal` and `raise SystemExit(0)` in it, `--add` ended with exit 0, no output, nothing stored. None of the six functions is decorated today, so this is about a later edit.
Smallest fix: guard every callable that is not a class.

**CL1-5 · MINOR · three stand-ins that this branch did not change (claim C).**
Their interpreter is in double quotes: a space works, a `$`, a backtick or a `"` in the path does not.
- `scripts/check-plan-gate-marker.py:871`: `real = f'exec "{sys.executable}" "$@"'`. Run by a venv under a folder named ``od'd $x`y``: 128/129, red is "the stand-in tools are enough for the hook when its python3 works: got 2 want 0". Under a folder named `sp ace`, and with the plain interpreter: 129/129.
- `scripts/check-explain-waves.py:10889` and `scripts/mkt_isolate.py:1005`: the same form, read and not run.
Backlog #1053 asks only for a space, so its own FAILS IF is met.
Smallest fix: `shlex.quote(...)` at the three places.

**CL1-6 · MINOR · two entries in `scripts/mutations/` (claim E, "exactly").**
Every new mutation turns each case it names red, but two turn others red as well:
- "backlog #1151: an interrupt in a function of check-features.py is swallowed as a failure" also reddens "backlog #1145: a threads file that cannot be read does not stop --add, which says that the check was not made". `except BaseException` catches `ThreadsUnreadable` too, so the edit is wider than its name.
- "backlog #1152: a branch with nothing unpushed gets a line all the same" also reddens "tip_fact: no commits on no remote is no fact" and "collect: young commits and no PRs report nothing stalled from git, and a missing --scratch is a NOTE".
The named cases are red, so the entries hold by the repository's rule ("goes red via the case it names").
Smallest fix: for the first, `except (SystemExit, KeyboardInterrupt) as exc`; nothing for the second.

## Held

- **A.** I listed every case that searches text for a word made only of small letters, digits and `_`, from the syntax tree. With TMPDIR at a folder whose name holds `inwt`, `loose`, `stranger`, `subj`, `popen`, `withheld`, `builder`, `gh`, `push`, `gone`, `ripe`, `hist`, `b849`, `bad849`, `cr849` and `s849`, the suite gives 394/394. With TMPDIR a symbolic link to a folder whose name holds three of them, on Python 3.12: 394/394. The repaired cases still go red: the mutations for a cross-repository PR kept, `wt-*` folders read, a prunable path printed, STRANDED in no hook tier, an unreadable worktree skipped, the builder pass dropped at CANNOT RUN, and a line for a branch with nothing unpushed each redden the case they name.
- **B.** `SystemExit(0)`, `()`, `(None)`, `(3)` and a text of two lines in `requests_by_goal`: each is CANNOT RUN on one line, exit 2, nothing stored, and "nothing was added" is true. By reading, all six functions are called before the write. An exit while check-features.py or goal-tree.py is loaded is loud (`--set-after`: a traceback and exit 1).
- **C.** Under the interpreter in ``od'd $x`y``: fixture_git 86/86, check-handoff-path 24/24, check-selection-card 59/59, build-shipped-corpus 74/74, codex-review 255/255, compaction-state 257/257, ask_answerer 194/194, transcript_browser 160/160, ci-capacity 1182/1182. A stand-in got eight arguments (empty, `*`, a space, a newline, `$` and backticks, quotes, `-c`, a letter with an accent), six bytes of input with `\x00` and `\xff`, and gave exit code 37, all unchanged, under four interpreters. No file is now written with `#!` plus `sys.executable`.
- **D.** The one case and the one mutation that left codex-review.py are in fixture_git.py with the same three folders and the same edit. `check-shipping-sets.py --map` and `--closure`: 0 gaps, exit 0; fixture_git.py is in the shipped set beside ask_answerer.py and transcript_browser.py. The branch adds imports of it only inside self-tests. Importing it changed neither the environment, the temp folder setting, the working folder nor the files there.
- **E.** All 8 new mutations redden what they name (see CL1-6 for the extra reds). `check-plan-code.py --anchors .` and `check-sweep-growth.py`: exit 0. session-state 242/242 on Python 3.14 and 3.12; on 3.12 also fixture_git, check-handoff-path, check-selection-card and build-shipped-corpus. I saw no gate made looser in the diff.
- **F.** Apart from the comment in CL1-1, I found no false sentence in the added docstrings, comments, the three backlog rows and the three commit messages. "Six functions" and "called before the write" agree with the code.
- **Last claim (changed lines of `scripts/` near a failure path), by place.** `session-state.py` `_NoExit.__getattr__` and the handler in `main`: CL1-1 and CL1-4. `check-stalled-work.py` `_without_folder`: it replaces only the suite's own resolved folder, so a word in a real line is still found. `fixture_git.py` `python_stub`: `exec` passes the exit code on. `transcript_browser.py`, the program outside the folder that must not run: it still writes its mark if it is started.

## Not checked

- **A.** A word that a case builds at run time is not in the list from the syntax tree.
- **C.** `check-explain-waves.py` and `mkt_isolate.py` were not run under an odd path; nor was a TMPDIR that holds a space.
- **D.** No project with only the shipped scripts was built; the two closure checks stand in for it.
- **E.** Nothing was run on Linux. On Python 3.12 I did not run ci-capacity, codex-review, compaction-state, ask_answerer or transcript_browser.
- **B.** Only `requests_by_goal` and `parse_thread_line` were made to exit by hand; the other four rest on the suite's case and on reading.

VERDICT: CONVERGED
