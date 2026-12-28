Reviewed head: c223865a2c33294e3c2740f45c82504327d91cb5

Claude half, round 1. All prototypes ran in a throwaway copy outside the repository, on macOS (Python 3.14). Nothing ran on Linux.

## Findings

### CL-1 — BLOCKER — a call can be given more time than is left of the shared deadline, and no case sees it

- **Where:** `scripts/ci-capacity.py`, `_task2_cases`, the case "T2 row 4: ONE deadline for every call"; the code under test is `deadline_run`.
- **Claim refuted:** B. The case says each call "is given the seconds left of it".
- **What is true:** the smallest time left that the case tries is 2 s. A runner that gives every call at least one second passes. I changed `p.communicate(timeout=left)` to `p.communicate(timeout=max(left, 1))`:
  - `origin/master`: the old case goes red, `got (0, False, True), want (0, True, True)`, because its second call had about 0.3 s left.
  - this head: the whole suite passes, `1126/1126`.
  - The same result with `left = max(left, 1.0)` placed after the check (part t12 only).
- **Why this severity:** the brief defines a gate fault that was caught before and is now caught by no case as a BLOCKER. The practical harm is small: each call can overrun the shared deadline by up to 1 s. The fix is one number.
- **Fix:** add a call with less than a second left: times `(103.0, 108.0, 109.5, 110.0)`, expecting `(0, "0.5 s left", "")` as the third answer. Tried: the correct gate passes 311 of 311 in part t12, and the changed runner goes red by this case.

### CL-2 — MINOR — the case name says no call starts after the deadline, but a started call is not seen

- **Where:** the same case; its `Child.__init__` records nothing.
- **Claim refuted:** B ("a call started after the deadline"), and the name's "none starts once it has passed".
- **What is true:** with the `left <= 0` check moved to after `subprocess.Popen`, a child is started past the deadline and only then is `CannotRun` raised. Part t12 passes, 311 of 311. The old case missed this too, so it is no loss of cover, but the new name claims it.
- **Fix:** have `Child.__init__` count its starts, and compare that count with the number of calls that were answered.

### CL-3 — MINOR — the case the builder left alone can go red on a very slow machine

- **Where:** `scripts/ci-capacity.py`, "T2 row 4: the sleeping grandchild is dead afterwards".
- **Claim:** H.
- **What is true:** if `sh` needs over 1 s to write its pid file, `pid` is None and the case is red with a correct gate. With an `sh` delayed by 1.2 s on `PATH`, exactly this case failed (310 of 311). The margin is wide: over 200 starts the pid was written in at most 0.033 s one at a time, and 0.103 s with 40 at once. No manifest entry names this case, so it cannot hide a mutation; it could only turn the unmutated run red. It predates this change.
- **Fix:** file it, or take the time limit from the moment the pid file has text, as `once_ready` now does in the other script.

## Held

- **A.** The three mutations (`flock` removed, lock shared, reservation saved after release) each went red 3 of 3 times in part t4d, by `T4 fold M1` and by no other case there, with `[False, False]`. The probe opens its own descriptor, so a lock held in the same process still refuses it. Only `BlockingIOError` counts as refused; any other error raises and cannot read as True. No process or clock is involved.
- **B, the rest.** The per-call deadline mutation went red 2 of 2. Also red by this case: the deadline taken at the first call, time left rounded to a whole second, `< 0` in place of `<= 0`, the full deadline handed to each child, no timeout handed over, and the check removed. A real expiry is still covered by "a real child past a 1-second deadline is CannotRun".
- **C.** Both patches are undone in a `finally`, and nothing that can raise sits between the patch and its `try`. `subprocess` and `threading` bind their own reference to the clock at import, so the hand-moved clock does not reach them. In `check-selftest-counts.py` the worker thread of `run_suites` does see the patched `Popen`, as intended, and the heartbeat thread does not use it.
- **D.** With 3 s added to the start of every suite, 129 of 129 pass. Control: `origin/master` under the same delay fails 3 cases, the two in the row and "a TIMED-OUT suite's descendants". Later calls of `communicate` skip the wait. A suite that dies before it is ready gives False after 60 s, so the case is red. Each ready file is new, in a fresh temporary folder. The suites print under 50 bytes before they are ready, so no pipe fills.
- **E.** With no limit at all, "a TIMED-OUT suite's descendants are killed with it" goes red after 64 s. A limit applied five times too long passes every case; by reading, the old suite could not see that either (its 3 s limit would become 15 s, against a 60 s sleep), so no cover was lost.
- **F.** The two names in the brief hold: the helper ignores SIGTERM before the suite is ready, and `escapes.py` is ready only once its suite has exited. The name that claims too much is CL-2.
- **G.** Seven entries of `check-selftest-counts.json` were run, the new one included (positions 27, 28, 29, 77, 79, 81, 115 from 0), and four of `ci-capacity.json` (53, 195, 223, 234). Each went red by the case it names. The new one fails only its named case: the suite prints 0.8 s after it starts and the limit is 0.3 s. The manifest holds 116 entries, as pinned. `check-sweep-growth.py` predicts 12.2 s against an allowance of 13 s. `--anchors .` passes.
- **H, the rest.** Among the entries of the two manifests whose named case speaks of a time, a race or a deadline, I found none left that needs two processes to overlap. `T4 row 17` times the wait inside the child, with 8 s of room.
- **I.** The word diff shows that only the status cell of each backlog row changed, and only one cell of the plan row. The texts match what I ran.

## Not checked

- Linux: no run there. Claim A for Linux rests on reading the code.
- The real mutation harness was not run; I applied the manifest edits with my own script and ran the suites directly.
- The other entries of both manifests were searched by the wording of their case, not run.
- The no-limit and five-times-limit runners were not run against `origin/master`.
- Behaviour under a real heavy load; slowness was simulated by fixed delays.

VERDICT: NOT CONVERGED
