Reviewed head: c2476f6a8bf0a809732a7a8e2dd2c1419cbb38f3

# fix-802-hung-suite-name — round 3, Claude half

Code at `f66488d6`, compared with base `3a1aac50`. No High, no Medium, no BLOCKER. One Low finding, which the base shares.
I found no input where the branch passes a hung or failed suite, hangs itself, names a wrong suite, or leaves a
process that the base would have stopped.

## Finding

### CL3-L1 — Low, BLOCKER no — on macOS most timed-out suites are reported as a crash of the check, not as a timeout
`scripts/check-selftest-counts.py`, `kill_group` (line 519). Input: a suite whose whole body is `time.sleep(60)`, with the
limit cut to 6 s. The report says
`hang_silent.py: the check itself crashed (PermissionError: [Errno 1] Operation not permitted). NOT CHECKED.`
It should say `--self-test did not finish`. The likely cause, from reading: the suite dies on SIGTERM and is not yet
reaped, so the second `os.killpg` reaches a group holding only a zombie. macOS answers EPERM, and only
`ProcessLookupError` is caught.

- The suite is still named, the exit code is still 2, and no live member of the group was left.
- A suite that ignored SIGTERM, or had a child that did, got the right message.
- Base: the same, run side by side. Caused by this branch: no. Caused by the previous fold: no.
- Linux (CI) was not run.
- Suggested fix, not run: catch `(ProcessLookupError, PermissionError)`, so the timeout propagates. File it; it does not
  hold this branch.

## What I tried to refute and could not

**Hostile suites.** 13 at once through the real `main`, 12 workers, 6 s limit, 2 s heartbeat, on base and branch. Both
exited 2 with the same verdict for every suite:

| Suite | Result on the branch |
|---|---|
| silent; partial output; no newline; 30 MB then hang; invalid UTF-8 then hang | CANNOT RUN, named (CL3-L1 wording) |
| prints `1/1 passed`, then hangs | CANNOT RUN, never a pass |
| exits 0 printing `1/1 passed` only when SIGTERM arrives | CANNOT RUN, never a pass |
| ignores SIGTERM | CANNOT RUN, "did not finish", process gone |
| exits, leaving a child in its group that ignores SIGTERM and holds the pipe | CANNOT RUN, child gone |
| exits, leaving a child in a NEW session that holds the pipe | CANNOT RUN; the child survives, on the base too (the bound stated in `run_self_test`) |
| invalid UTF-8, exits 0 | CANNOT RUN, named |
| 30 MB of output, exits 0; a plain green suite | pass |
| exits 1 | red, named |

Every heartbeat line named only suites in flight, and no line followed the report.

**Finishing at the limit.** 40 suites sleeping 1.80 to 2.11 s against a 2 s limit: 25 CANNOT RUN and 15 agreeing. That
accounts for all 40, and the exit code was 2.

**Interrupting the parent**, with two suites hanging and a third queued, on Python 3.14.4 and 3.12.9:
- SIGINT: base and branch both waited for the pool, ended with KeyboardInterrupt after about 10 s, and left nothing.
- SIGTERM and SIGKILL: the branch's last line named exactly the two hung suites; the base log was empty. The two suites
  survive the parent on both, because each has its own session.

**`--changed` against a valid base**, run to completion in a small real git repository on base and branch. Exit codes were
equal: nothing changed 0; a committed change 0, also selecting the suite that imports it; an uncommitted hang 2, named; a
drifted count beside the hang 2, with both printed. In this repository it selects 63 suites from `3a1aac50`, and it did
NOT finish: see "Not run".

**Mutations.** All 62 entries' anchors match exactly once. 17 of the 49 older ones (manifest positions from zero: 0, 16,
21-32 and 37, 38, 46) and 5 of the 13 new (49, 55, 57, 58, 59) each went red through every case they name. The unmutated
control was green. These cover the pool, the timeout, the group kill, the verdict mapping and the agreement count.

## What I ran

- `python3 scripts/check-selftest-counts.py --self-test`: 87/87, exit 0.
- `python3 scripts/check-sweep-growth.py --base 3a1aac50`: growth 57.3 s, allowance 58 s, exit 0.
- Scratch drivers that load the real script, shorten its limit, grace and heartbeat, and call `main` over fixture
  suites. The base runs used the base copy of this one script with the branch's copies of the modules it imports.
- The mutation sample, on one scratch copy of `scripts/`, since deleted. Its first run is discarded: my driver did not
  read the indented `[FAIL]` lines and reported kills as survivors. The results above are from the corrected driver.
- `--changed --base 3a1aac50` in this worktree, twice, each stopped by my own limit: 250 s with 8 workers, then 255 s
  with 12 (load average 96 at the start, 308 at the end). Both logs held heartbeats naming the suites in flight.
- My stop of the first of those left two `explainer-serve.py` fixture servers. I traced them to that run by working
  directory, start time and temp directory, and stopped them.

## Not run

- `--changed` in this repository to a verdict. Neither attempt printed a report, so neither is a pass or a fail.
- 32 of the 49 older mutations, and 8 of the 13 new ones (rounds 1 and 2 record those killed).
- The full 104-suite run, Linux, and a real GitHub Actions timeout.
- A suite reaching the real 600 s limit, and the real 30 s heartbeat against a hung suite (round 1 ran the latter).
- The suites that need `node_modules`, which this worktree does not have.

VERDICT: CONVERGED
