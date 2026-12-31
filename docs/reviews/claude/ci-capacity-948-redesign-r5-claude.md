Reviewed head: 3348117931349a84ce2b7286b9db6e3522490ac2

Subject: `git diff 8eda2def1..HEAD -- scripts`. Every trial ran on scratch clones of this head, outside the repository.

## Findings

### CL5-1 (Minor): the last handler of `hook()` has no mutation and no case; the same gap is at origin/master

- **Place:** `scripts/ci-capacity.py`, `hook()`, the outer `except Exception` of `answered()` ("the last net: still one mapping").
- **Claim refuted:** E, that every handler of `hook()` that can let a start through silently has a mutation or a case.
- **Evidence:** on a scratch clone, `answer = _answer_of("unknown", "CANNOT", override, [], _crash(exc))` was replaced by `answer = None`, then `python3 -B scripts/ci-capacity.py --self-test` was run: rc 0, `1170/1170 self-test cases passed`. No entry of `scripts/mutations/ci-capacity.json` edits that line. The same edit at origin/master (e3186da90): rc 0, `1126/1126 self-test cases passed`.
- **Effect:** none today: the line denies as written. If it broke, an exception outside the inner handlers (for example one from `Home.of` that is not a CannotRun, or one from `place.holds`) would let a start through with no output, and no case would show it.
- **Smallest fix:** one case that makes `Home.of` raise a RuntimeError and asks for the NOT RUN deny, and one mutation of this line bound to it. It can be filed; this change did not cause it.

## Held

- **A.** The syntax trees of `scripts/ci-capacity.py` at 8eda2def1 and at the head were compared by top-level node: only `_task5_cases` differs (the module docstring's case count aside).
- **B.** Block t5a up to and including row 15e, run on four changed copies; row 15e is red in each:
  - handler round `Home.of(home)` returns "": `('none', False, 0, 'none', 0, True, 1)`; the only red case of the 20.
  - nothing done for a readable home: `('deny', True, 0, 'admit', 0, True, 0)`; the reservation count is what catches it.
  - the reason lost: `('deny', False, 0, 'admit', 0, True, 1)`; the only red case.
  - the override not honoured for an unreadable home: `('deny', True, 0, 'deny', 0, True, 1)`.
- **C.** The same 20 cases, 0 red: temporary folder inside a repository, inside a bare repository, and under python3.12. A `.git` file with a missing gitdir, placed inside a real repository: `worktree list` and `rev-parse --git-common-dir` both end with rc 128, `fatal: not a git repository: <the missing folder>`, under git 2.49.0 and Apple git 2.50.1. Versions 2.39 to 2.48 were not run (below).
- **D.** `mutrun.py` with the two names: `selected 2, measured 2, not ok 0`. Each anchor is found once: the first at the handler round `reserve_command`, the second at the handler round `Home.of(home)`. The first turns rows 8 and 15 red and not 15e.
- **E, all but CL5-1.** What covers each other handler and early return of `hook()`. "Trial" means I made it silent and saw the case go red; "entry" means a mutation in the manifest:
  - tool that is not Bash: row 12 (trial: the guard loosened to a missing tool name).
  - no trigger word: row 32 (entry).
  - input that is not the hook's JSON: row 12 (trial).
  - `Home.of` CannotRun: row 15e (entry and trial).
  - a parser crash: row 27 and row 27 (override reader) (trial, full suite); it has no entry, but the cases hold it.
  - nothing counts: rows 1, 21 and 30 (entries).
  - no working directory: row 15b (trial).
  - outcome starting as ADMIT instead of CANNOT: rows 8, 15, 15b, 15c, 15e (trial).
  - `reserve_command` CannotRun: rows 8 and 15 (entry and trial).
  - `reserve_command`, any other exception: row 15c (entry).
  - the time limit: rows 17b (entries).
- **F.** 520 entries, no name twice, and the pin says 520; origin/master has 494, so 26 more. The clean head: `1170/1170 self-test cases passed`. 26 x 115 = 2990: `check-sweep-growth.py` gives growth 2,990.0 s, allowance 2990 s, OK. `check-plan-code.py --anchors .`: every anchor resolves once and every count equals its pin, rc 0.

## Not checked

- Git 2.39 to 2.48: not installed here. That they refuse in the same way is NOT VERIFIED.
- The full suite under python3.12 or with the temporary folder inside a repository: only the 20 cases up to row 15e were run so.
- The other 518 mutations, and CI.
- The entries marked only "entry" above were read, not run.

VERDICT: CONVERGED
