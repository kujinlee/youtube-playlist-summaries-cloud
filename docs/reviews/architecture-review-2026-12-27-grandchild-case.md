# Architecture review: the grandchild case of `scripts/ci-capacity.py` (subject `timing-cases-1082`, backlog #1082)

Reviewed head: `2902e6a2e`. Armed by thrashing: rounds 2 and 3 each have a finding caused by the fix before, in this case. Ran on macOS, Python 3.14, 2026-12-27.

## Conclusion

Merge this head as it is, and replace the case with shape (c) below in its own small change; nothing here blocks the merge. The coordinator is right to stop the loop and right that all three round 3 findings are Minor. Two parts of the ruling do not hold. (1) Its redesign, "kill by the child's process group, so that no pid file and no wait are needed", is option (b), and (b) keeps both: the pid file is how the case SEES that the grandchild died, and a kill by the test cannot show that. (2) "Declined" should be "filed": the cause is still there, and it is not only a person's Ctrl-C (see the control).

**Why each fix causes a finding.** The case starts a process whose life does not depend on the test (`sleep 300` in its own session) and knows it only by a pid in a file. So the case must find it, poll it and kill it by hand, and each fix adds one more hand-written path for one more way the test can end: the slow start (CL-3, CX-4), the stop at a red case (CX2-2), the longer wait (CX2-3), the interrupt (CL3-1), the missing pid (CL3-2), the kill that raises (CL3-3). (b) is a seventh path of the same kind. (c) hands both jobs to the kernel: a pipe end closes when its holders die, however they die.

| Option | Findings with nothing left to be about | Still needs | Wrong gates caught | Cost |
|---|---|---|---|---|
| (a) stop | none | nothing | all three (round 3 ran them at `482d29dca`; not re-run here) | 0 |
| (b) group kill in the `finally` | CL3-1, CL3-2 | a `suppress` for CL3-3; the pid file, `alive`, both 60 s loops; a review round. INFERRED: a SIGKILL of the test still leaves both, no `finally` runs | as (a), inferred | about 6 lines |
| (c) two pipes, below | CL-3 and CX-4 (no race, no file), CX2-2 (nothing to clean before a report), CL3-1, CL3-2, CL3-3 | the `Started` wait, now on the pipe; the 60 s bound, so CX2-3 stays declined as it is | all three, RAN, below | 38 lines for 34, one import, 0 mutations, 0 anchors moved |
| (d) drop the real grandchild | all | not possible: no other case sees the group kill. `killpg` occurs once in the file; the fake `Child` of the shared-deadline case never expires | the group kill would have no case at all | — |

## Exact edits for (c)

In `_task2_cases`: add `import select` above `import threading`. Replace the block from `with tempfile.TemporaryDirectory() as d:` to the last line of its `finally` with the code below. The first two `case` lines stay. The third becomes
`case("T2 row 4: the sleeping grandchild is dead afterwards", (began[:1], dead), ([True], True))`. No case is added or renamed, so the count of 1126 and both manifests stay.

```python
    with tempfile.TemporaryDirectory() as d:
        # The child and the grandchild it forks each write one byte to `up`, keep it open, and wait for end-of-file on
        # `life`. This process holds the only other end of each: end-of-file on `up` says both are dead, and when
        # `life` closes, here or because this process died, both end. So there is no pid to find, poll or kill.
        two = ("import os, select, sys\nos.fork()\nos.write(int(sys.argv[2]), b'u')\n"
               "select.select([int(sys.argv[1])], [], [], 300)\n")
        real, began, (life_r, life_w), (up_r, up_w) = subprocess.Popen, [], os.pipe(), os.pipe()
        mine = [life_r, up_w, life_w, up_r]

        def shut(*fds):
            for fd in [f for f in fds if f in mine]:
                mine.remove(fd)
                os.close(fd)

        def up(secs):
            """The next byte of `up`, b"" at its end-of-file, None when `secs` pass first."""
            return os.read(up_r, 1) if select.select([up_r], [], [], secs)[0] else None

        class Started(real):
            """The real child, given its seconds once it and its grandchild have written, however slowly they start."""
            def __init__(self, *args, **kw):
                try:
                    super().__init__(*args, pass_fds=(life_r, up_w), **kw)
                finally:
                    shut(life_r, up_w)                          # or this process would keep `up` open itself

            def communicate(self, input=None, timeout=None):
                if not began:
                    began.extend([up(60) == b"u" and up(60) == b"u", time.monotonic()])
                return super().communicate(input, timeout)
        subprocess.Popen = Started
        try:
            got = attempt(lambda: deadline_run(1)([sys.executable, "-c", two, str(life_r), str(up_w)]))
            took = time.monotonic() - began[1] if began else None
            dead = up(60) == b""                                # BEFORE `life` closes; far less than their 300 s
        finally:
            subprocess.Popen = real
            shut(*list(mine))                                   # `life` closes: whatever the gate left ends now
```

## What I ran (a scratch copy of this head, part `t12` only, 311 cases, each wrong gate alone)

- **(c), correct gate:** 311 of 311 in 14 runs over three wordings of the block (the pasted one: 3), 8 of them beside 16 busy loops; about 2.4 s, as before. Every `edits` text of every manifest for this file occurs as often in the new file as in the old: 505 compared, 0 differ.
- **The group kill removed (only `p.kill` left); both kills removed; `start_new_session` removed:** each time only "the sleeping grandchild is dead afterwards" is red, after 64 to 65 s. **The deadline ignored** (`communicate()` with no timeout; the child's 300 s cut to 70 for the run): "is CannotRun", "within a few seconds" and the shared-deadline case are red.
- **(c) interrupted:** SIGINT at 0, 0.02, 0.05, 0.2, 0.5 and 1.2 s, two SIGINTs, SIGKILL at 0.05 and 0.5 s; and with the group kill removed, two SIGINTs and a SIGKILL inside the 60 s wait. 0 processes left one second later, every time.
- **CONTROL, this head:** two SIGINTs (0.3 s, 2.3 s), and a SIGKILL at 0.5 s: 2 left each time, `sh -c sleep 300 …` and `sleep 300`. I ended them by pid.

INFERRED, not run: `--self-test` ends the other parts by process group when a mutant's named case goes red (the comment above `MUTATION_EARLY_STOP`), and the grandchild is in its own session, so a sweep can leave this pair behind with nobody at the keyboard. The control's SIGKILL is that event.
Found beside the question, to be filed with (c): no mutation in `scripts/mutations/ci-capacity.json` edits `killpg` or `start_new_session`, and none names any of the three cases of this block, so no sweep proves the case that holds the group kill. Such a mutation costs about 64 s a run, since a red verdict waits out the 60 s bound.

## What would show this wrong
- (c) red or slow on Linux: `pass_fds`, `os.fork` in the child, or `select` on a pipe at end-of-file behaving otherwise there.
- A finding in the review of (c) that comes from the pipes themselves (a descriptor that reaches another child, a close that happens twice): then the cause moved and was not removed.
- Evidence that a sweep never ends part `t12` inside this one second and that nobody interrupts the suite: then (a) is enough and (c) is tidiness.

## Not checked
Linux and CI. The real mutation harness and `check-plan-code.py --anchors .`. The whole `--self-test`. Option (b) was not built: its row rests on round 3's own trial. Whether `suite_stop` really kills a part in mid-case. A gate that kills the group between 5 s and 60 s late: neither this head nor (c) sees it (CX2-3). (`check-docs.py` ran with this file present: OK.)
