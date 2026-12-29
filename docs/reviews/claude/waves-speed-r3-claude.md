Reviewed head: c8e4c1627b8bfb1bd444ddfe33b628118ca40340

# waves-speed, round 3, Claude half (backlog #1107)

Base for comparison: `5f385124b`. Everything was run in scratch clones; the worktree was not changed apart from this file.

## Findings

### CL3-1 — MINOR — fix-induced: yes (the coordinator's commit `c8e4c1627`)

**Symbol:** `scripts/check-explain-waves.py`, `_still_answers`, now called by `end_claimed`.

**Claim:** a live listener that never accepts and has a short queue is no longer reported. The 5 s poll fills the
holder's queue with its own connections; the next connect times out after 0.5 s, `socket_answers` turns every `OSError`
into False, and `_still_answers` reads that as "the port was let go".

**Evidence** (claimed server gone, the port held by another live process):

| holder of the port | base `5f385124b` | HEAD |
|---|---|---|
| none | not said | not said, 0.001 s |
| accepts | said at once | said, after about 5 s |
| never accepts, backlog 128 | said | said |
| never accepts, backlog 5 (socketserver's default) | said at once | **not said**, `''` after 0.77 s, holder alive |

**Why only MINOR:** it needs a holder other than the claimed server, which `ps` has already judged gone, and that holder
must hang. I found no route to it in the shipped flow. The port line is only a report; no process is ended on it.

**Exact fix** (run: all three holders are then said, in 5.05 to 5.69 s, and a silent port still costs 0.001 s). In
`_still_answers`, only a refusal is silence:

```python
    while True:
        try:
            socket.create_connection(("127.0.0.1", port), timeout=0.5).close()
        except ConnectionRefusedError:
            return False
        except OSError:
            pass
        if time.monotonic() >= deadline:
            return True
        time.sleep(0.05)
```

### CL3-2 — MINOR — fix-induced: no (from the split into parts; the round 2 fold counts these cases but does not name them)

**Symbol:** `scripts/suite_parts.py`, `run_parts`, as used by `_self_test_whole`.

**Claim:** a whole run with a case NOT RUN prints how many, not which or why. The part prints `NOT RUN: <name> — <why>`,
but a part with no problem has its output dropped.

**Evidence:** a stand-in part calling `fixture_git.not_run('a skipped case', 'no node')`: the whole run exits 4 and says
`1 cases NOT RUN`; the name and reason appear nowhere. No effect today: no case of this suite calls
`fixture_git.not_run`.

**Exact fix:** in `run_parts`, when `part.summary[3]` is above 0, print the `NOT RUN:` lines of that part's output.

## Held

**A. The search is gone.** `git grep` finds nothing outside `docs/reviews` that calls it or describes it as present; the
pin's comment names it only as history. "Master never had one" is true: the base's `ps` calls read the stamp or state of
a pid it already knows, and its `killpg` is only for its own child. A server can outlive a killed suite on both. One
difference: a part cut at its 600 s deadline is SIGKILLed, which could leave a shipped server; the BOUND in
`_self_test_whole` states it.

**B. A run that skipped cases never looks whole.** Stand-in parts, driven through the real `_self_test_whole` and part
runner, read by `check-selftest-counts.verdict` and by the rule in `check-plan-code.py`:

| stand-in | exit | last line | looks green |
|---|---|---|---|
| all green | 0 | full | yes, rightly |
| one case NOT RUN | 4 | 2/3 | no |
| NOT RUN and a red case | 1 | 1/3 | no |
| one part only NOT RUN | 4 | 1/2 | no |
| every part only NOT RUN | 2 | 0/2 | no |
| NOT RUN beside a raise | 2 | 2/4 | no |
| raise after a green case | 2 | 2/3 | no |
| `SystemExit(0)` outside a case | 2 | 2/3 | no |
| a case silently lost | 2 | 2/3 | no |

`ci.yml` uses the plain exit code. `pre-ci-gates.py` leaves this suite out as slow and lists it NOT RUN.

**C. The 5 s wait, apart from CL3-1.** The normal case (port already silent) costs 0.001 s, so `--run` is not slower. A
port taken by another process in that time is said, 5 s later than before; that process is not touched. The new case is
free of timing trouble: in 40 tries at load 150 the first look at the port came at 1 ms median, 8 ms at most, against
its 0.4 s timer, and the port was never already silent.

**D. Mutations.** 385 entries, pin 385, names unique, every anchor found once, every mutated file compiles, every
`expect` is the name of a case that ran. Four were run, each in its own part; `expect` was red exactly once each time:

| entry | part | exit | red cases |
|---|---|---|---|
| a part that a raise outside any case ended still gives its summary | tray | 1 | 2, `expect` among them |
| a raise outside any case is swallowed by its part | tray | 1 | 2, `expect` among them |
| a part's temp folders are outside the folder of the run | tray | 1 | 1 |
| w2 Task 15 step 5: the claim env is not passed | accept | 1 | 3, `expect` among them |

The first three were run twice: my first staged copy lacked `.github/workflows/ci.yml`, so those runs were not valid.

**E. Same cases.** HEAD records 434 names, none twice; the base 413. No base case is lost. The 21 added are 20 named
`backlog #1107: ...` and `step 6 / backlog #1064: ...`. (My log of the base also holds `a: b` twice: the deliberately red
inner probe of the r6 C6-1 case, which HEAD runs through `probe`; neither suite counts it.)

**F. Under load.** Two whole runs of HEAD: 434/434, exit 0, in 109 s (load about 100) and 56 s. The base: 413/413 in
129 s. The tightest limits are the SIGINT cases of step 5, whose child must set its handler within 0.3 or 0.5 s; both
are unchanged from the base. With 36 busy processes on 12 CPUs that took 0.081 s median, 0.209 s at most, in 100 tries.
On a less loaded machine one start of 144 took 0.324 s, over the 0.3 s limit, so a rare false red there is possible, as
on master. The other short waits I read err towards passing; the waits for something to happen are 10 to 30 s.

## Not checked

- Linux, and a real CI runner: every measurement is from macOS. The dying-process window of backlog #1064 was not
  reproduced.
- The other 381 mutations were checked only statically; the coordinator's two on `end_claimed` were not repeated.
- A part actually cut at its 600 s deadline with a shipped server up.

VERDICT: CONVERGED
