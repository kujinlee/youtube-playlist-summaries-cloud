Reviewed head: 2ca380762716d210d039ff47c685a0c24b996e3f

# fix-929-explain-suite-cost — round 1, Claude half (adversarial)

Scope: `git diff 72e12553aff2fbaef892c2f3d010154110ed3050..HEAD`, which changes `scripts/check-explain-wave1.py` and
`scripts/sweep-costs.json`. I tried to refute the builder's claims: 73 s → 34 s on the Mac, 176/176, all 108 mutations
still killed, and a price of 30 s a mutation. I did not refute any of them. I found one Low.

## Findings

### CL1-L1 — Low — a flaky red under heavy load in a case this branch did not change (`scripts/check-explain-wave1.py:2297`, `_listening` at :872)
- **BLOCKER: no.** It is a false RED (CANNOT RUN), never a false green.
- **Caused by the branch: no, by reading.** The case, its node listener (`listener(..., node=True)` keeps the base's
  node argv), `teardown` and the production `_stop_ours`/`_listening` are the same as at 72e12553. The case runs on
  its own, outside `together`. I did not run the base enough times under the same load to show the base flakes too.
  The base passed 3 of 3 runs under that load and the head passed 5 of 6, so the numbers cannot tell the two apart.
- **Input and result:** container at 2 CPUs with 4 busy loops running in it. The head suite (unmutated) gave rc 1,
  175/176, 193.4 s, on its second run. The one FAIL was `backlog #789 r1 CL1-L4: a server in the world that writes no
  audit event (node) is stopped`, which got `CANNOT RUN: the teardown could not ask the OS which process on port N is
  this run's (lsof names no listener on port N, yet the port answers)` where it wanted `stopped`. `SERVER` was dead
  afterwards and no process was left. The other five head runs under the same load passed, and so did the three base
  runs.
- **Reading:** `_listening` sees lsof print nothing while `socket_answers` connects. Under load this can happen while
  the node process is mid-exit after its SIGTERM, between the two probes. The production code reports this as CANNOT
  RUN, which is the safe direction. Only the self-test case is flaky.
- **Fix:** none run. If it shows up in CI, either let the case accept that CANNOT RUN when `SERVER` is dead, or
  re-ask lsof once before raising `Unasked`. Neither is needed for this branch.

No High or Medium.

## Claims checked

1. **Nothing outside the self-test changed.** I compared old and new as syntax trees, top-level node by node. Only
   `STANDIN_SERVER`, `_self_test_body`, `fetch_stop_under_bad` and a new `import threading` differ.
   `fetch_stop_under_bad(ctx, wait=5.0)` keeps the old 5 s as its default. Its production registration (`Target(...)`,
   :607) passes no `wait`; only the self-test passes `wait=0.2`. Time limits and `--acceptance` verdicts are untouched.
   `sweep-costs.py --fit` gives rc 0, and both plans FIT.
2. **Each case still tests what its name says.**
   - `fetch_stop_under_bad(wait=0.2)`: I took away the bad registration, and the case went red.
   - Behaviour 9's driver: setting its deadline to 0 removes only the wait, because the driver reports `gone=True`
     whatever the wait finds.
   - The rewritten `launched()`: old and new return the same set for all 126 `scripts/*.py`.
   - The Python listener that replaced node: it still LISTENS from the world. The one case that needs "no audit hook
     sees it" keeps node.
   - The stand-in servers: the 108 mutations, below.
3. **`together`/`ports` isolation.**
   - `ports(n)` holds every socket until the last port is found.
   - Each run builds its own world directory. `cwd_gone`/`cwd_replaced` work inside their own stub world.
   - `stub_run` names its world under a lock.
   - `together` re-raises through `list(pool.map(...))`, and the pool waits for its other runs to end.
   - I made `unreported` raise after its server started: that case FAILs, rc 1, nothing left running. One `unaskable`
     run raising: that case FAILs, rc 1. A small world raising TypeError, or NotRun: traceback, rc 1. None of them
     counts as a pass.
   - Two hazards I found by reading and did not reproduce:
     - A port can be taken between `ports()` closing it and the server binding it. The case would fail with "never
       bound": red, not green.
     - The six small worlds now run in shared setup outside `case()`, so a raise there ends the suite before any
       small-world case prints. The base also built them outside `case()`. No mutation lost an expected case to this.
4. **Linux** (`yps-py312-git:latest` plus `procps`, Python 3.12, Node v20.19.2).
   - **Why 11 unrelated cases failed in the example container:** it lacks `procps` (`ps`, `pgrep`). Without it the
     suite gives rc 1 with exactly 11 FAILs, then `KeyError: 'steps 3-4 drive.py'`. With `procps` it gives 176/176 in
     40.9 s.
   - **All 108 mutations,** in three containers of 3 CPUs each, with an unmutated control at the start and end of
     each container's run. All six controls passed 176/176, in 49-61 s. All 108 mutations are killed, every expected
     case is red, and no process was left running. The mutations whose cases changed ran first.
   - **What the kills were:** the mutations with a "RAISED" got (81, 82, 87, 88), or with a traceback that ends the
     suite (31, 36, 53), raise in the mutated code itself. None of them is a load or environment failure, because the
     same system's controls are green.
5. **Load.**
   - **2 CPUs, old and new alternately:** new 51.0 / 60.5 / 73.7 s, old 112.2 / 142.2 / 157.5 s, all 176/176.
   - **2 CPUs with other work running:** 5 more runs of the head, 80-89 s, all green.
   - **2 CPUs with 4 busy loops inside the container:** head 182.1 / 193.4 (the CL1-L1 red) / 175.8 / 164.0 / 152.4 /
     110.1 s; base 363.1 / 337.4 / 225.7 s, all green.
   - **No flaky green found:** every mutation was killed at 3 CPUs.
6. **Leftover processes:** none, from the process lists before and after on macOS, from `left` in every Linux run,
   and in every probe that raised.
7. **Price 30 s.** 72.58 → 34.31 s is x0.473, and 62 x 0.473 = 29.3, rounded up to 30, so the figure follows from
   the note.
   - 30 holds only while new/old ≤ 30/62 = 0.484. My ratios: 0.455 / 0.425 / 0.468 at 2 CPUs, 0.416 at 4 CPUs, and
     0.45 / 0.49 / 0.49 under busy loops.
   - Under the heaviest load the margin is nil. That load is harsher than a GitHub runner's, and the runner was not
     measured (the note says so too). The first CI `--fit` re-fit is the check.
   - Backlog #929's gate is ≤ 36 s, so 30 leaves 20% headroom against that gate even if the true figure is a little
     over 30.

## What I ran
- Read the full diff twice. Compared old and new as syntax trees, and compared the loosening lines with the
  merge-base copy.
- macOS: head self-test 176/176 in 44.0 s with other work running; the process list before and after.
- Linux in Docker: the head self-test (40.9 s, no CPU limit); the missing-`procps` probe; all 108 mutations plus 6
  controls; 3 old/new pairs at 2 CPUs; 5 more head runs at 2 CPUs; 6 head and 3 base runs at 2 CPUs with 4 busy loops.
- Raise probes: `unreported`, `unaskable`, a small world (TypeError and NotRun), and the registration never made bad.
- `launched()`: old against new over 126 files. `sweep-costs.py --fit`.

## Not run
- A GitHub runner, and Node 22 (the container had Node 20).
- The full sweep, which the task forbids. A real `--acceptance` run against a live world.
- Enough base runs under busy-loop load to say whether CL1-L1 flakes on the base too.
- Mutations under the busy-loop load: they ran at 3 CPUs without it.

## Loosening answers
LOOSENING-CHECK 2c6140bd11ed: not a loosening
LOOSENING-CHECK 710153e6d071: not a loosening
LOOSENING-CHECK d2f3d794ba83: not a loosening
LOOSENING-CHECK 4edff20cde59: not a loosening
LOOSENING-CHECK 8b9a269aec8f: not a loosening
LOOSENING-CHECK c05abe7c5fd1: not a loosening
LOOSENING-CHECK 4530c4de920a: not a loosening
LOOSENING-CHECK aab544d46eff: not a loosening
LOOSENING-CHECK b25ac3356b45: not a loosening
LOOSENING-CHECK 6aceefee1ffc: not a loosening
LOOSENING-CHECK e3a500d3caf8: not a loosening
LOOSENING-CHECK 42a54197537c: not a loosening
LOOSENING-CHECK 30e7ce5e23bf: not a loosening
LOOSENING-CHECK e08221a77eb7: not a loosening
LOOSENING-CHECK e83c2f21b281: not a loosening

VERDICT: CONVERGED
