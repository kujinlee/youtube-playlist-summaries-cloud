Reviewed head: c059efdb182424fd50fa57adec425412cc5a60d1

Method: every plant was applied to a scratch copy of the tree, one at a time unless a line says otherwise. "Old" is 298c5f2a4, "new" is this head. "Whole suite" is `explainer-serve.py --self-test`.

## Findings

### CL3-1 (Major): the drip case no longer sees that the total wait is longer than its deadline

- **Place:** `scripts/explainer-serve.py`, `_drip` (from line 9881) and `_within` (line 4562); the Result sentence of backlog #906 in `docs/backlog.md`.
- **Claim:** claim A of this round, and the row: "a case about a time limit compares the limit each wait was given, so a longer one is still seen". The case is named "a drip-feeding listener is NO answer within the deadline".
- **What is true:** `_within` asks only that no single limit is longer than the timeout. The bound of `_http_exchange` is on the sum of its waits: a listener that drips keeps each single wait short. The connections are recorded and thrown away (`_told_socket(allowed, [])`).

| Plant in production code | old, the case | new, the case | new, whole suite |
|---|---|---|---|
| `_http_exchange`: `deadline = time.monotonic() + timeout * 8`, and each `settimeout` capped at `timeout` | red | green | rc 0, 65.5 s |
| `_http_json`: up to four asks in a row where there is no answer | red | green | no `[FAIL]` line (run together with the `_stop_git` and `after_fork` plants of CL3-2) |

- The first plant is near the defect the case was written for (#631 r1 X8: a limit per read in the place of one deadline): the caller can wait 8 times its limit.
- **Severity:** the same class as CL1-1 of round 1, which was a Major: a stated behaviour the case no longer checks. No production code is wrong.
- **Smallest fix, tried:** keep the list of connections, and return `_within(allowed, timeout) and len(conns) == 1 and all(b < a for a, b in zip(allowed[1:], allowed[2:]))`: one connection, and limits that fall. The case is green with it on the real code, and red for each of the two plants.

### CL3-2 (Minor): a fixed wait written as a loop of short sleeps passes in three converted places

- **Place:** `_stop_git`, `run_in_group`, `after_fork` in `scripts/explainer-serve.py`; the R3-F3 kill cases there and in `scripts/regen-pages.py`; the `#861` dead child cases; `review r1 X3 ... process group is gone`.
- **Claim:** A.
- **What is true:** `for _ in range(60): time.sleep(0.05)` (3 s) before the drain of `_stop_git`, or before the SIGTERM of `run_in_group`, and 6 s of it in `after_fork` once the child is seen dead, are red at the old commit through those cases and green in the whole suite at this head. The `_stop_git` plant is also red in the old suite of `regen-pages.py` and green in the new one. The converted cases record limits and turns, not a wait without a limit; the guard leaves every sleep in a loop alone.
- One plain `time.sleep(6)` in `after_fork` at the same place is green in the converted cases too; it stands inside `while True`, so the guard leaves it alone (by reading).
- One plain `time.sleep(3)` in `_stop_git` or `run_in_group` is red at this head: the guard reads production code too.
- **Smallest fix:** one more sentence in the row and in the guard's docstring: a delay in a loop is not seen, in production code either.

### CL3-3 (Minor): the guard misses common spellings that its docstring does not list

- **Place:** `_clock_races`, lines 11770 to 11778, and the row's statement that the docstring lists what it misses.
- **What is true:** the docstring says "Every place in `src` that sleeps a fixed time outside a loop" and names exceptions. Not seen and not named: `ev = threading.Event(); ev.wait(2)`; `sleep = time.sleep; sleep(2)`; `time.monotonic_ns() - t0`; `mock.patch.dict('os.environ', {})`; `unittest.mock.patch('os.kill', f)`. The first is the nearest neighbour of the spelling added in round 2. In the other direction, `threading.Event().wait(timeout=None)`, which has no fixed length, is called a sleep.
- **Smallest fix:** "it does not see, among others, ..." in the docstring, and the named event in the list.

### CL3-4 (Minor): a `docs` link into a folder that cannot be entered ends in a traceback on Python 3.12

- **Place:** `_no_copy`, `scripts/gen-features-page.py:3401`, which goal-tree.py uses too.
- **Claim:** D ("is there another such call on a path these refusals reach?"). Yes: `wanted.parent.is_dir()`.
- **What is true:** with `docs` a symbolic link to `shut/docs` and `shut` at mode 000, python3.12 ends in `PermissionError: ... '.../docs'`, exit 1. Python 3.14 says "docs is there and is not a folder (a file, or a link that leads nowhere)", which is not true: the link leads to a folder that cannot be reached.
- Few people will meet it. **Smallest fix:** `os.path.isdir` in `_no_copy`, and "or a link that cannot be followed" in the sentence.

## Held

- **A, the rest.** Red at the old commit through the converted case and red in the whole suite at this head: a 3 s sleep in `_stop_git` and one before the SIGTERM in `run_in_group` (both by the guard), and 9 s of waiting before the watchdog's interrupt (by another #822 case). A watchdog that fires after 1.2 s although its suite lives leaves the whole suite CANNOT RUN, so not green.
- **B.** No case went red for a slow machine. 3 s at the start of the fake git, the runner child, the answering children and stand-in servers, and the hung case (together); then one at a time: the fake git's trap, the runner child's SIGTERM handler, the echo children in Python and in shell, the runner's `.new` write; and delays in the cases' own servers and watchdog child. The converted cases that use each child were run.
- **C.** `threading.Event().wait(2)` and `wait(timeout=2)` are seen; `wait()` is left alone. The guard's own case compares the exemptions with exact counts and is green, so no exemption covers more than what stands there.
- **D.** On python3.12 and 3.14, for `gen-features-page.py` and for `goal-tree.py` with `--agenda`, `--snapshot` and `--out`: `docs` at 000, 444 and 555, and the project folder at 555 without `docs`: each refusal is true, exits 2 and prints no command that fails. `docs` at 311 prints the copy command, which can work.
- **D, outside this change:** `docs/features.md` itself at mode 000 gives a traceback in `gen-features-page.py` on both Pythons. It is older than this branch and outside `_no_copy`.
- **E.** `report()` with a snapshot line inside the kept tail, cut by its edge, and far before it: printed once in each. The two shapes that print twice (a double space; the line twice in one output) are not ones goal-tree.py emits. The line comes from this build's own output, so it is never an old one.
- **F.** The 15 mutations that are new or re-bound in this branch (explainer-serve 6, gen-features-page 3, goal-tree 2, regen-pages 2, check-canonical-source 2) were each applied by hand with the whole suite: 15 of 15 exit 1 through the case they name. `gen-features-page.py --self-test` prints 137/137, and both backlog #1136 names in `W3_SUITE_LISTS` are printed letter for letter. The Result of row 1136 is true but for the link of CL3-4. Row 906 is true but for CL3-1 and CL3-3.
- **G: not a loosening of any gate or stop.** By place, from `check-merge-ready.py --flagged-block`:
  - `HARNESS_TREE` in `check-plan-code.py` and `STAGEABLE_FILES` in `check-canonical-source.py`: one exact file added, `.claude/commands/goal-tree.md`; the identity case holds the two equal. Not a loosening.
  - `W3_SUITE_LISTS` in `check-explain-waves.py`: 133 became 137 and names were added; more is asked. Not a loosening.
  - `gen-features-page.py:3396` and `goal-tree.py:6812`: `Path.is_file` became `os.path.isfile`; it still refuses. Not a loosening.
  - `explainer-serve.py` `after_fork` (4229, 4234): a `sleep` parameter with the real one as default. Not a loosening.
  - The remaining flagged lines of this branch in `explainer-serve.py` (4637-4666, 5255-5265, 6199-6238, 9263-9265, 10036-10039, 10193-10239, 11382, 11646-11647) and `regen-pages.py` (1974-2001) are lines of the suites. They loosen no gate; what the cases see less of is CL3-1 and CL3-2.

## Not checked

- **A:** not every converted case got a plant. None of my own for: the two overlapping Refresh clicks, `patient_identity`'s whole patience, `request_stop`'s deadline, and the Refresh timeout with a descendant outside its group (F4).
- **A:** a plain 3 s sleep in `_http_json` is green in the converted case; the whole suite was not run for it. By reading, the guard sees it.
- **B:** the waits were run with the cases that use each child, not with the whole suite. A 3 s delay in the stand-in's HTTP answer was planted only in a run of several waits at once that passed my time limit and shows nothing.
- **F:** the seconds in `sweep-growth.jsonl` were not measured again.
- **G:** the flagged lines that came in with the merge from master.

VERDICT: NOT CONVERGED
