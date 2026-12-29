Reviewed head: 5b9f72d717f89e77529a3285b893fa77959bc5c0

Subject: `git diff 5f385124b..HEAD`, the self-test of `scripts/check-explain-waves.py` in four parts at once (backlog #1107). macOS, 12 CPUs. Runs were made in the worktree or in staged copies outside it.

## Findings

### CL-1 — MINOR — `scripts/check-explain-waves.py`, `_harness_cases.blocks`
- **Claim:** the case "two processes of the suite hand out different ports, ..., and one that is taken is passed over" depends only on what it sets up.
- **What is true:** it always asks for block 7 (22800 to 23199) and binds `max(mine) + 1` with no check that this port is free. If that port is in use, or in TIME_WAIT from an earlier process, `bind` raises and the case is red.
- **Evidence:** with port 22841 put in TIME_WAIT the case gave `OSError(48, 'Address already in use')`; on a clean block it passed.
- **Why not MAJOR:** I found no natural way there. I recorded the offsets each real part leaves in TIME_WAIT (rules up to 31, tray 33, wave3 19 to 33, accept 138 to 144) and replayed all 5,460 sequences of 1 to 6 parts in one block: none made that port busy. That replay is a model from offsets measured on macOS, not a run on Linux. A foreign program on the port would also do it.
- **Fix:** take the port from the block: hold a socket on a port that `one_()` has just returned, then check that a full round of `one_()` does not return it.

### CL-2 — MINOR — `scripts/check-explain-waves.py`, docstring of `PortBlock`
- **Claim:** "30 processes of the suite at once, seven whole runs".
- **What is true (from reading):** the tray part holds its own block and, during `blocks()`, two more. A whole run can hold 6 of the 30 blocks for a moment, so five runs are sure to fit, not seven. When no block is free the run fails closed: with the range cut to one block, exit 2 and `CANNOT RUN` naming the part.
- **Fix:** say five, or say that a run holds up to six blocks.

### CL-3 — MINOR — `scripts/check-explain-waves.py`, `_harness_cases`, case "parts whose cases do not add up to the total they give are CANNOT RUN, exit 2"
- **Claim:** the case covers two parts that give different totals.
- **What is true (from reading):** it runs `[... for n in (2, 3)][0]`, so the run with `n = 3`, where the two totals differ, is made and its result thrown away. Only equal totals are compared. `suite_parts.py` has its own case for differing totals, so the rule itself is tested; this case pays for a run it does not judge.
- **Fix:** compare both results, or drop `n = 3`.

### CL-4 — MINOR — `scripts/check-explain-waves.py`, `_self_test_part`
- **Claim:** a part's exit status says what happened in it.
- **What is true (from reading):** it returns 0 when no case is red, also when it reports cases NOT RUN through `not_run_names()`. `run_parts` expects 4 there. A whole run would say exit 2 with a wrong reason, and `--part` by hand would say 0. Not reachable today: nothing in this script calls `fixture_git.not_run`.
- **Fix:** return `_fixture_git().suite_rc(ok, ok + fail, <the not-run count>)`.

### CL-5 — MINOR — `scripts/check-explain-waves.py`, `_self_test_whole`
- **Claim (B):** a case printed twice never ends in a green total.
- **What is true:** a duplicate alone changes the count, so it is caught. A duplicate name beside one missing name is not: only the count is compared.
- **Evidence:** in a copy, the case "--part with a name that is no part ..." was given the name of the case "the four parts hold every group ...": `428/428 self-test cases passed`, exit 0. The undivided suite compared only a count too, so this is not a loss made by the change.
- **Fix:** in `record`, keep the names seen, and treat a repeated name as a problem.

## Held

- **A.** An AST comparison with 5f385124b: no `case(...)` name is lost, and no kept `case(...)` call changed its text (fixtures around them did change). The whole run gives 428/428. `--part all`, every group in one process, also gives 428/428 (91 s), and the tray part alone gave 97/97 eight times plus four times at once beside 24 busy processes.
- **B.** Broken in a copy, on the real parts:
  - accept leaves with status 0 halfway: exit 2, both parts it hit named CANNOT RUN;
  - a part kills itself with SIGKILL: exit 2, named;
  - a raise outside a case: exit 1; `sys.exit(0)` inside a part: exit 1;
  - wave3 runs nothing: exit 1, "it ran no case";
  - no block of ports free: exit 2.
  - The one green result is CL-5.
- **C.** With only the shipped server FILE unable to start (the launcher still working), the suite is red: 418/428, exit 1. The comment in `_w3_accept_cases` says what those cases no longer run.
- **D.** `ports()` is local to `_self_test_accept`, and the sockets it holds are bound and not listening. No production path uses it (from reading).
- **E.** The range is below the ephemeral ranges of Linux and macOS and leaves out 7391. A search for fixed ports in the range found none. Three whole suites at once stayed green apart from the planted mutations. Bound: CL-2.
- **F.** `_naming` matches the full path of a random `mkdtemp` folder, so a foreign process is hit only if it names that folder itself, for example an editor opened on it. A newline in an environment value is printed by `ps` as `\012`, so it cannot forge a line with another pid. No run folder was left after a normal run.
- **G.** 34 s real and about 149 s of CPU here. A whole run killed with SIGKILL after 14 s left no process of its own, only its temp folder, as `_end_run` says. The 600 s limit of a part is above the harness's 120 s, so the harness cuts first.
- **H.** All 21 entries (19 new, 2 re-anchored) were run in copies: exit 1, and the named case red exactly once under the harness's own cut of the name. `--anchors .` passes for every manifest. 373 and 428 are right. `check-sweep-growth.py` covers the growth against 5f385124b (1,159 s) and origin/master.
  - "a block of ports is not held" also turned one tray case red. Two other suites ran beside it and the block was not locked, so a shared port is the likely cause; not proven.
- **I.** `check-fixture-variation.py`, `check-fixture-git-isolation.py` and `check-ratchet-contract.py` pass. The pin case (489) is not among the red cases of `check-shipping-sets.py --self-test`. The changed reason is true: both importers are governance scripts that do not ship.

## Not checked

- **A.** Whether a case that kept its text passes for another reason because of a changed fixture: read, not proven case by case.
- **B.** Nothing left out that I know of.
- **C.** Whether a mutation of `explainer-serve.py` now survives: its manifest was not run.
- **D.** Read only, no run.
- **E.** Eight suites at the same time: not run (three were).
- **F, G.** Linux: `/proc` reading, TIME_WAIT of 60 s and a 4-CPU runner were read or reasoned about, never run. The new time on CI is unknown.
- **H.** `check-plan-code.py --mutate` was not run, as ordered.
- **I.** `check-shipping-sets.py --self-test` gives 201/241 in this worktree. The worktree has no `node_modules`, and 27 of the 40 red lines say CANNOT RUN or name the missing renderer; I did not trace the other 13 or compare with the base. `check-selftest-counts.py` was not run. An unexplained red: two tray runs gave 96/97 while I was testing CL-1, probably from the port I had put in TIME_WAIT; the name was not captured, and it did not come back in the runs under A.

VERDICT: CONVERGED
