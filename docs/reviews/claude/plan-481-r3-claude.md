Reviewed head: 6feb5e261c7eedac5b514d48e1e9bc1910a4b236

# Plan review — backlog #481 mutation early stop — round 3, Claude half

Subject: `docs/superpowers/plans/2026-12-03-mutation-early-stop.md` at 85928fdc (round 2's fold).
Topology: round 3, Claude half only (alternation). REVIEW GAP: codex — alternation.

Scratch work: a `git archive HEAD scripts` copy in the session scratchpad (`r3-481/`), with a stub
`suite_stop.py` (a `run(body, summary, tail)` that calls `body(State())`). No repository file other
than this review was edited.

## Findings

### F-A — High — the adopted entry shape is REFUSED by check-main-drivable (adoption, fix_induced: no)

- **Where:** Task 3, first step (the adopted entry `with fixture_git.isolated(): return suite_stop.run(_self_test_body, …)`),
  and the same shape repeated in Tasks 4–8. Checker: `scripts/check-main-drivable.py:576` (`suite_reachable`)
  follows only `ast.Call` nodes whose `func` is an `ast.Name`, starting from `suite_entries` (`:544`).
- **Evidence (MEASURED):** on the scratch copy, `check-usage-pace.py` and `check-shipping-sets.py` adopted with
  that exact shape: `check-main-drivable --report` went from "1 drive main()" to "0 drive main()", rc=1,
  `[D2_main_not_drivable] … no suite call reaches main()`. Passing the body as an ARGUMENT is not a call, so
  the body and every `main()` call inside it become unreachable. This holds for every adopted `check-*.py`
  guard (5 of the 6; `explainer-serve.py` is outside that checker's population). Adoption as written turns
  the required `check-main-drivable` gate red on the first adoption PR.
- **Fix (MEASURED):** the entry calls the body by Name: `suite_stop.run(lambda st: _self_test_body(st), …)`.
  On the scratch copy that shape gave `check-main-drivable` rc=0 for both guards and
  `check-fixture-git-isolation` rc=0. Write that shape into Task 3 and every inventory row, and add a Task 3
  step that runs BOTH checkers on the adopted file before commit (the plan's own test list does not run them).
  Alternative: teach both checkers that a Name passed as an argument of the block's single call is reached —
  a checker change, more surface; the lambda is cheaper.

### F-B — Medium — with the adopted shape, isolation rule 3 silently stops protecting the body (adoption, fix_induced: no)

- **Where:** same shape; `scripts/check-fixture-git-isolation.py` rule 3 (the `called` set, ~535–543) only
  collects `m.func.id` for Name calls inside the block.
- **Evidence (MEASURED):** adopted shape + an appended `def sneaky(): return _self_test_body()` → rc 0
  (accepted). Control on today's shape with the same second path → rc 1, `REFUSED scripts/check-usage-pace.py:…
  _self_test_body is the isolated suite, but it is also reached here, OUTSIDE fixture_git.isolated()`.
  With the lambda shape + the second path → rc 1, the same REFUSED line (MEASURED). So the gate stays green
  while losing its guarantee — the property's "never a silent pass", at the checker level.
- **Fix:** the F-A lambda shape restores it (measured above). Add a Task 3 case: adopted shape + a second
  unisolated caller ⇒ isolation checker rc 1.

### F-C — High — suite_stop's environment read is unspecified in time, and inside `isolated()` it sees nothing (stop_probe, fix_induced: partly — the nonce variable was added in r2)

- **Where:** plan text near line ~267 ("`suite_stop` reads … once and pops all three") — no statement of WHEN;
  D2 item 9 (hook + nonce token); Task 1 case 26 uses a generic directory-removing context manager, not
  `fixture_git.isolated()`. `scripts/fixture_git.py:86–121` (`isolated()` replaces `os.environ` with an
  allow-list; `PROCESS_PASSED` at :67 does not list any `PLAN_CODE_STOP_*`).
- **Evidence (MEASURED):** `PLAN_CODE_STOP_AT='["c2"]' PLAN_CODE_STOP_NONCE=n1` →
  `import: ["c2"] | inside isolated(): None | after: ["c2"]`. `run` executes INSIDE `isolated()` in the
  adopted shape, so a read at `run` time sees no stop list, no probe, no nonce: every mutant runs FULL
  (loud via F1/F2, so not a silent pass — but the feature is dead on all six guards, and the probe cases in
  Task 1 would not catch it because they never use `isolated()`). Also measured: a pop done before the block
  is not undone by the block's restore (`after pop then block: None`), so the pop is meaningful only if it
  happens at import time.
- **Fix:** specify that `suite_stop` reads and pops all three at IMPORT time, and that every adopted guard
  imports `suite_stop` at MODULE level (required anyway: `check-fixture-git-isolation` rule 2 allows only
  `import fixture_git` before the `with` — measured, my first scratch adoption with `import suite_stop` inside
  the entry was refused). Add a Task 1 case that runs a stopped child whose entry is the real
  `fixture_git.isolated()` and asserts the stop happened. (Adding the three names to `PROCESS_PASSED` also
  works but widens the isolation allow-list; import-time read is narrower.)

### F-D — Low — the "fourth row" of the stop/full equivalence is not covered for abnormal termination after the named case (routing, fix_induced: no)

- **Where:** D7 / the kill-rule equivalence table (only "hung" is covered as a non-exit outcome).
- **Evidence:** a mutant whose named case fails AND that makes a LATER case end the process by a signal, an
  `os._exit(n≠0,1)` or `abort` would give, in a full run, rc≠1 → NOT CHECKED; a stopped run never reaches the
  later case → KILLED. MEASURED scan: no current manifest entry of the six guards introduces `sys.exit`,
  `SystemExit`, `os.kill`/`signal`, `atexit`, threads, or a raw `[FAIL]`; the only `_exit` hits
  (explainer-serve 3017/3023, check-merge-ready) are routed FULL by name. So zero today.
- **Fix:** one sentence in D7: an entry whose replacement text introduces process-ending calls is routed FULL
  (extend `STOP_NAMES` with `os.kill`, `signal`, `abort`, `SystemExit`, `sys.exit`) — a reviewed-manifest rule,
  mechanical, costs nothing today.

### F-E — Low — inventory ordering and declared_tail parsing (adoption, fix_induced: no)

- **Where:** D2 items 7–8 and the inventory table (~563–570).
- **Evidence (READ, not run):** today the drift/declaration line prints AFTER the summary in
  `check-plan-code.py` (`_drift_rc` after `print(f"\n{ok}/{ok+fail} passed")`) and in check-main-drivable
  (~5455–5466). Item 7 says the summary is the last line except the token; item 8 lets the tail print its own
  line. These disagree for those two guards. `declared_tail`'s pattern must also accept explainer-serve's
  `--self-test   # 416 cases, binds only …` and check-merge-ready's `--self-test # 463 cases` forms.
  The rest of the inventory checks out against the code: check-main-drivable returns 2 on a missing
  declaration even when cases failed; check-plan-code's `_drift_rc` checks drift even with failures (rc 1
  either way); the pins refusal (`check-plan-code.py` ~3409–3414, rc 2) is first in the body and must stay
  `fatal=2`; the `[FAIL]` formats (`check-plan-code.py:3407`, `check-usage-pace.py:1212`,
  `check-shipping-sets.py:1539`, `check-main-drivable.py:2591` multi-line) all parse under
  `parse_fail_names` (measured on `: got …` and bare forms).
- **Fix:** state "the tail line, if any, prints after the summary and before the token" in item 7, and list the
  two docstring forms as declared_tail cases in Task 1.

### F-F — Low — explainer-serve's `except BaseException` and forked children are not addressed (adoption, fix_induced: no)

- **Where:** Task for explainer-serve; `scripts/explainer-serve.py:258, 1584, 1946` (`except BaseException`),
  `os.fork` at the serve child (3017/3023 `os._exit`).
- **Evidence (READ, not run):** `Stopped` is a `BaseException`; the three handlers lie outside
  `_self_test_body` (4713+), and I did not trace whether any case's call path crosses them. A forked child
  inherits the atexit hook; it exits via `os._exit`, which skips atexit, so no stray token — by reading only.
- **Fix:** one line in the explainer-serve task: confirm no case calls through those handlers (or re-raise
  `Stopped`), and a case that a forked child prints no token.

## Point-by-point

1. **D7 mechanical and complete?** Mechanical: yes, computable from AST + names. Complete: no entry found that
   escapes it and changes the verdict today (scan: by-name routes only the `_exit` sites; in-body edits:
   explainer-serve 4, check-plan-code 2, usage-pace 2, main-drivable 4; `count_drift` entries are behind the
   tail and harmless because the tail is not consulted after a failure). Gap only as F-D.
2. **atexit hook:** nonce/flush/order fine by reading; the real interaction defect is the environment (F-C).
   Token printable only by the hook given the nonce is popped at import (after the F-C fix); daemon-thread
   writes between token and `os._exit` remain a theoretical Low (no guard uses threads in self-test paths
   — grep for multiprocessing/Pool: 0 in all six).
3. **Checkers:** no — F-A (main-drivable refuses) and F-B (isolation accepts but loses rule 3). The lambda
   shape passes both and keeps rule 3 (measured).
4. **Inventory:** correct on exit/count checks; ordering + docstring forms (F-E).
5. **Test-first / mutations:** tasks are written test-first; the r2 X4 mutation now asserts flag set + rc 0.
   NOT verified by running: the Task 2 row "drop the `__main__` block from the exit path → case 20".

## Commands run (rc)

| Command | rc / result |
|---|---|
| `check-main-drivable --report` on today's five check-* guards (scratch) | each "1 drive main()" |
| same, usage-pace + shipping-sets adopted with `run(_self_test_body, …)` | rc 1, `D2_main_not_drivable` |
| same, adopted with `run(lambda st: _self_test_body(st), …)` | rc 0, rc 0 |
| `check-fixture-git-isolation`, adopted `run(_self_test_body, …)` | rc 0 |
| …plus an unisolated second caller | rc 0 (silent) |
| control: today's shape + unisolated second caller | rc 1 REFUSED |
| lambda shape + unisolated second caller | rc 1 REFUSED |
| `import suite_stop` inside the entry before the `with` | REFUSED (rule 2) |
| envprobe.py (env inside `fixture_git.isolated()`) | rc 0; stop vars None inside |
| `parse_fail_names` on four `[FAIL]` forms | as expected |
| scan.py / route.py / body.py (manifest routing scans) | ran, counts above |

## NOT RUN

- Any `suite_stop` implementation (none exists; a stub only).
- Any mutation sweep; whether each named Task 1/2 mutation goes red (read only).
- Exact D7 by-place counts after adoption (computed against today's shapes).
- The explainer-serve fork / `except BaseException` interaction (F-F, read only).
- The lambda shape against the other three guards (measured on two of five check-* guards).

VERDICT: NOT CONVERGED
