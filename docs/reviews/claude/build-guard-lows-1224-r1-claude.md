Reviewed head: a50af5a6e4e69b956df11ce87da824945b63b7bc

# Review round 1 (Claude half): guard lows, backlog #909, backlog #911, backlog #991

Range: `git diff 153bf780c HEAD`. Every run below used a temporary HOME, and every changed program was a scratch copy.

Suites, run in the worktree on Python 3.14.4, all rc 0 with no `[FAIL]` line:

| Suite | Result |
|---|---|
| `check-spend-log.py` | 43/43 |
| `fixture_git.py` | 84/84 |
| `check-ask-store.py` | rc 0; its last block 26/26 |
| `check-publishability.py` | 190/190 |
| `check-review-recorded.py` | 365/365 |

## Findings

### CL-1 — MAJOR — a new mutation entry is not killed by the case it names, as the harness reads names
FIX-INDUCED: no

- **Where:** `scripts/mutations/fixture_git.json`, entry "backlog #991: a raise in the block's own statement has no location"; cause in `scripts/fixture_git.py`, `_self_test_body`, helper `_located`.
- **Input:** the entry's own edit (`in below or seen[:1])` becomes `in below)`), then `fixture_git.py --self-test`.
- **What happens:** the right case goes red (83/84). But with no location in the child's line, `_located` returns the child's whole line (`l.rsplit(" at ", 1)[-1]`). `case` prints it in its `got`, so the red line holds a second `: got `, and `check-plan-code.parse_fail_names` cuts at the LAST one. That function, called on the output, gives one name:
  `backlog #991: a raise in the isolated() block's own statement, or in a library it called, stays located at that statement: got [(False, 'double quotes: line 1 column 2 (char 1)'), (False, '  [FAIL] the suite ended early: a raise outside any case`
  The entry's `expect` is not equal to it. The harness's kill rule needs `fails.count(want) == 1`; otherwise it says the run "went red, but NOT via the case(s) it names", "which is not a kill".
- **What should happen:** the parsed name equals `expect`. The sweep-growth row's "killed by exactly its named case" is false for this entry, and a sweep that selects this manifest should go red on it.
- **Fix to consider:** `_located` never returns the child's raw line, for example `"no location"` when ` at ` is absent. Then check the entry through `parse_fail_names`, not by eye.
- **Evidence:** all 102 entries of the two manifests applied one at a time on copies. 101 die by their named case; this is the only one that does not. The unedited controls pass. `--mutate` is forbidden by the brief, so the harness's verdict is read from its code plus a run of the real `parse_fail_names`.

### CL-2 — MINOR — the bound in the hook is false when the git directory records its work tree
FIX-INDUCED: no

- **Where:** `.githooks/pre-push`, the BOUND (backlog #911) comment.
- **Input:** the hook started inside a git directory whose config sets `core.worktree`: `CW/.git`, `CW/.git/refs`, and the submodule layout `Sup/.git/modules/sm` with `core.worktree = ../../../sm`.
- **What happens:** `git rev-parse --show-toplevel` names the work tree there, both checks pass, the right tree's anchors are read, and rc is 0. The comment says such a push is REFUSED, that "git names no top there", and that "the git dir does not say which it is".
- **What should happen:** the comment limits itself to a git directory without `core.worktree`. The behaviour is correct; only the sentence is wrong. This repository does not set `core.worktree`.
- **Evidence:** run both as `sh pre-push` and as `git hook run` (git's own hook environment, nothing sent), git 2.49.0.

### CL-3 — MINOR — "which puts the Start within the past year" is printed for a Start in the future
FIX-INDUCED: no

- **Where:** `scripts/check-spend-log.py`, `typed_span`, the new `back` refusal.
- **Input:** Start `01-01 07:13`, End `2026-01-31 10:00`, now 2027-12-31 23:30.
- **What happens:** `End '2026-01-31 10:00' precedes Start '01-01 07:13' read in 2027 or 2028, which puts the Start within the past year`. Read in 2028, the Start is about eight hours in the FUTURE. The new case's second row pins the same sentence (2032 or 2033, read at 2032-12-31 23:00).
- **What should happen:** the reason is true of each year named, for example "within the past year or the day after now".
- **Evidence:** 142 such readings in 400,000 generated lines, every one with now on December 31. "Precedes" itself was true for every year named.

### CL-4 — MINOR — with now on 9999-12-31, a line that was refused raises OverflowError
FIX-INDUCED: no

- **Where:** `scripts/check-spend-log.py`, `typed_span`, `if b < a <= now + END_SLACK`.
- **Input:** Start `08-24 21:21`, End `9999-08-12 06:59`, now 9999-12-31 23:30.
- **What happens:** the old code raised the "no year places" ValueError. The new code raises `OverflowError: date value out of range`, and the handlers around `typed_span` catch ValueError only.
- **What should happen:** the same refusal as before.
- **Severity:** strictly this is a changed verdict, and the brief lists year 9999 for now. I give MINOR because `now` is the machine's clock, and on that day the old code already raised the same error for other lines (Start `9999-08-24 21:21`, End `9999-08-24 23:00`). It cannot happen on a real run. The lead may grade it higher.
- **Evidence:** 129 of 400,000 generated lines, every one with now on 9999-12-31. They were the only differences in verdict or span.

### CL-5 — MINOR — a suite with its cases inline in the block is now located in the helper, not in the body
FIX-INDUCED: no

- **Where:** `scripts/fixture_git.py`, `ended_early`, the `seen[1:2]` fallback and its docstring.
- **Input:** a `self_test` whose `isolated()` block holds the cases itself and runs `table = _load()`, where `_load` in the same file raises.
- **What happens:** old: `:17 in self_test`, the body's own statement. New: `:13 in _load`, the helper. The docstring opens with "the statement the suite's BODY was running", and its one BOUND does not list this shape, although the general rule ("the function that block called") does describe it.
- **What should happen:** the shape is stated as a bound, since the traceback alone cannot tell a body from a helper. A decorated body is the same kind: it is located at the wrapper's `return f(*a)` line.
- **Evidence:** run on old and new. No live suite has the shape: the only multi-statement block that dispatches a suite, in `check-publishability.py`, calls only libraries before its body.

## Held

- **A.** 400,000 generated lines: typed with and without a year, 02-29, New Year, years 1, 2, 3 and 9997 to 9999, Ends read in 10000, UTC, two named zones, UTC+14, UTC-12 and the machine's own zone. Same accepted lines, same spans, same refusals, except CL-4.
- **B.** Every year named after "precedes" does place the End before the Start. "Read in 10000" appeared only for a December 9999 Start with a January End typed without a year. No line whose End precedes a Start at or before now plus a day kept the "no year places" text. The comment "only a typed End year reaches here with a backwards reading", and "this year's or the next's", held on every generated line.
- **C.** Refused with rc 1, git naming no top: `.git`, `.git/refs`, `.git/worktrees/<name>`, a bare repository, and a `--separate-git-dir` directory named `.git`. The three reasons are true: the bare repository has no tree, the linked worktree's `gitdir` file is a recorded path, and the directory holding the separate `.git` passes both checks while the checkout is elsewhere. The work tree, a subdirectory, a linked worktree and the separate checkout still pass. Exception: CL-2.
- **D.** A raise put at the first statement of the body, for 129 pairs of entry and dispatched function, over every `scripts/*.py` suite that uses `isolated()` (`fixture_git.py`'s own suite aside). 122 were right before and after. 2 are newly right: `check-ask-store.py`'s `_impure_self_test_body`, which had no location, and `explainer-serve.py`'s `_run_shards`. None went from right to wrong. Of the other five, four (`check-explainer-inventory.py`, `check-review-recorded.py`, `ci-capacity.py`, `goal-tree.py`) catch the raise themselves and print their own `[FAIL]` with rc 1, unchanged. The fifth, `explainer-serve.py`'s body, is located correctly but printed six times, by its shards, so my one-line test did not match it.
- **E.** The shapes listed here, and CL-5's, on Python 3.10, 3.12 and 3.14, with the same output on all three. Every reported raise is one line, a forged `[FAIL]` in a message stays inside it, and `ended_early` never raised. Nested blocks, lambda, method, nested function, generator, recursion, RecursionError, chained exception, SyntaxError, SystemExit, a message that cannot be formatted, a body in another file and `__traceback__` None follow the docstring's rule. Unchanged from the old version: KeyboardInterrupt is not reported (stated); a raise in a thread is not seen (rc 0); a raise in `isolated()`'s own set-up prints no `[FAIL]` line but exits 1.
- **F.** Both `__wrapped__.__code__` objects exist and name the right generators on 3.10.6, 3.12.9, 3.12.12 and 3.14.4.
- **G.** The pins equal the entries (48 and 54). Every anchor resolves once (`--anchors`: 122 manifests, 10072 entries). The re-bound SHALLOWEST entry, seven of the eight new ones, and all the older entries of both manifests die by their named case. Eight more breaks of my own, four for each script, each turned a new case red. Exception: CL-1.
- **H.** The other changed comments and docstrings agree with the code, including the stated bound for `_self_test_guarded` calling `_run_body`, which I ran.

## Not checked

- `check-plan-code.py --mutate`, forbidden by the brief. CL-1 rests on the harness's own parser and its code.
- Python 3.11 and 3.13 (not run), and Linux.
- A real push, even to a local bare remote. This machine's CI-capacity hook refused the command that held one, and the brief asks for the hook itself, so I used `sh` and `git hook run`.
- A raise in `isolated()`'s tear-down was read, not run: `_environment` is the outer context manager, so its tear-down is outside the reporter, before and after this change.
- The three backlog rows still read `open` in this branch. I did not check whether their closing is planned for the same pull request.

VERDICT: NOT CONVERGED
