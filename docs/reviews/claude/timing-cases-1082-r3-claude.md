Reviewed head: 482d29dca1d87e2a8b432fb5ba3e1e114d87714b

Claude half, round 3. Everything ran in a throwaway clone, on macOS with Python 3.14. Nothing ran on Linux.

## Findings

### CL3-1 — Minor — after an interrupt, the new `finally` waits 60 s before it kills the grandchild, and a second interrupt leaves it running

- **Where:** `scripts/ci-capacity.py`, `_task2_cases`, the `finally` round the `deadline_run(1)` call. Refutes part of claim A.
- **Why:** `deadline_run` kills its group only on `TimeoutExpired`. After any other exception nothing has killed the group, so the loop waits its full 60 s for a process that cannot end by itself.
- **Ran:** a driver that calls `_task2_cases` and raises `KeyboardInterrupt` 0.3 s after the pid is written.
- **Saw:** one interrupt ends after 60.6 s, with the grandchild gone. With a second interrupt 2 s later, it ends at 2.3 s with the grandchild ALIVE. A person who presses Ctrl-C and sees nothing happen presses it again.
- **Smallest fix:** set `got = None` before the `try`, and keep the started child (`Started.__init__` can append `self` to a list). First in the `finally`: if `got is None` and there is a child, `os.killpg(child.pid, signal.SIGKILL)`, with `OSError` suppressed. Tried: the same interrupt ends in 0.7 s with the grandchild gone, and part t12 passes 311 of 311.
- **Caused by the newest fold:** the wait after an interrupt, yes. Before it, an interrupt cleaned up nothing at all, so the fold is still an improvement.

### CL3-2 — Minor — an interrupt before the pid file is written leaves the shell and the grandchild running

- **Where:** the same `finally`. With no pid file `pid` is None, so there is nothing to wait for or kill. Refutes claim A for a missing or empty pid file.
- **Ran:** the same driver with a `sh` on `PATH` that starts 3 s late, interrupted after 1 s.
- **Saw:** the call ends at 1.0 s; 4 s later `/bin/sh -c sleep 300 & …` and its `sleep 300` were both running, and they were still there over a minute later. They end by themselves after 300 s.
- **Smallest fix:** the one of CL3-1. It kills by the child's group, so it needs no pid file. Tried: nothing was left.
- **Caused by the newest fold:** no, it is older.

### CL3-3 — Minor — the kill in the `finally` can raise, and then no case reports

- **Where:** `os.kill(pid, signal.SIGKILL)` in the same `finally`. Refutes claim A, "nothing in the `finally` can itself raise and hide the first error".
- **When:** the group kill is broken and the grandchild ends between `alive(pid)` and the kill, or the kill is refused. `alive` calls a refused probe alive, so a pid reused by another user's process always takes this path.
- **Ran:** the group kill disabled, and the grandchild's SIGKILL made to answer `ProcessLookupError`, then `PermissionError`.
- **Saw:** the block ends with that exception. "the sleeping grandchild is dead afterwards" never reports, though it is the case that should go red. The run is still red, by a crash and not by name.
- **Smallest fix:** suppress `OSError` round that one call. Tried: the named case goes red in both.
- **Caused by the newest fold:** the call is older. That it now runs before the cases report, and inside a `finally`, is new.

One change of about six lines closes all three. None lets the limit gate pass anything it must refuse, and none can occur in a run that is not interrupted and whose gate is correct.

## Held

- **A, the rest.** On a correct gate the block takes about 1 s and the grandchild is gone. With the group kill disabled and a run that stops at its first red case, the grandchild is gone when the case reports, so CX2-2 is closed. `took` is read before the wait: with the group kill removed, the wait lasts 60 s and the "within a few seconds" case stays green. `echo $!` writes the pid in one go, so I do not count a partly written pid as a case that occurs.
- **B.** In part t12, group kill removed: only "the sleeping grandchild is dead afterwards" goes red. Deadline 7 s too long: "within a few seconds" and the shared-deadline case go red. Deadline ignored (sleep shortened to 12 s for the run): "is CannotRun", "within a few seconds" and the shared-deadline case go red.
- **C.** The new name matches the fixture, which is running when its limit begins, and it no longer names a signal. The old name is in no manifest, script or plan; it remains in the review records, as it should.
- **D.** With 24 busy loops: part t12 passed 6 of 6, `check-selftest-counts.py` 3 of 3 (130 of 130 each), part t11 2 of 2. I read every sleep and time limit in the two self-tests. The two tightest that are left have room:
  - "a TIMED-OUT suite's descendants" waits 2 s for a killed helper to be reaped. At a load of about 90 the slowest of 150 such processes took 0.004 s.
  - "T11 row 24" allows 8 s. The hook took 2.4 s normally and at most 3.54 s at a load of about 90.
  - The raced-lock cases (`T4 row 3`, `T4 fold CX-M2`) use 120 s limits, and no mutation names `CX-M2` any more.
- **E.** The diff of the two scripts touches self-test code and one docstring count only. No product line changed, so the gate is neither looser nor stricter.
- **F.** `check-plan-code.py --anchors .` passes. I ran eight entries, the four new ones and the four re-pointed or renamed ones: each has one anchor and goes red by the case it names. The manifests hold 492 and 117 entries, as pinned. `check-sweep-growth.py` predicts 254.4 s against the 255 s recorded.
- **G.** The two backlog rows and the changed comments are true of the code. The one comment that says too much is "whatever the call raised" in the `finally`; CL3-1 and CL3-2 are its exceptions, and the fix makes it true.

## Not checked

- Linux.
- The other entries of both manifests. The real mutation harness was not run; `mutrun.py` applied the edits.
- The parts of `ci-capacity.py --self-test` other than t11 and t12 under the busy loops. The whole suite ran only inside the mutation runs.
- A pid that is really reused: the refusal was injected.
- `PR #NNN` in both rows is still a placeholder.

VERDICT: CONVERGED
