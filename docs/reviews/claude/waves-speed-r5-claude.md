Reviewed head: 550376f710ae64a47ce891e893f3f055506a3faf

Review of `244ee915a..550376f71` (`let_go_late`) and `65bf3f934` (`_still_answers`), backlog #1107. Everything was run in a copy of this head outside the repository, on macOS (Python 3.14.4) and, where said, in the image `yps-py312-ci` (Linux, Python 3.12.14). The driver loads the real script and calls the real `let_go_late` through `_claim_cases`.

## Findings

### CL5-1: Minor. fix-induced: yes. `let_go_late`

**Claim.** The case no longer says anything about how long the teardown waits. The old case held the port 0.4 s, so it was red for a teardown that gave up early. The new one lets go at the first look, so any second look passes it. A `wait_s` default cut from 5 s to 1 ms stays green, and no other case or manifest entry fixes that default (`never_accepts` passes its own 1.5). The architecture review's section 4 compares the two cases on the one-look and the never-looks teardown only, so it does not mention this loss.

**Evidence.** The default of `wait_s` replaced in the text, then the case run:

| `wait_s` | Old case, macOS | New case, macOS | New case, Linux |
|---|---|---|---|
| 0.3 | red 9/10 | green 10/10 | not run |
| 0.05 | red 10/10 | green 20/20 and 10/10 | green 20/20 |
| 0.001 | red 10/10 | green 20/20 and 10/10 | green 19/20 |

It is Minor because the shipped wait is 5 s and right today, the one mutation that names this case is still killed, and no manifest entry shortens the wait, so the sweep rejects nothing.

**Exact fix, run here.** Let the port go at the fifth look, not the first. It still has no clock of its own.

```python
            def let_go():
                for _ in range(5):          # the fifth look closes it: a teardown that gives up early says it is held
                    s.accept()[0].close()
                looked.set()
                s.close()
...
            finally:
                while closer.is_alive():    # a teardown that stopped looking: let the closer go
                    socket_answers(port)
                    closer.join(0.05)
```

With it, on macOS, 10 runs each: real teardown green 10/10 (0.58 s at most); one look, never looks, `wait_s=0.05` and `wait_s=0.001` all red 10/10; real with a 1 s stall before the first look green 3/3. The docstring's "the first look is what closes it" must change with it. Not run on Linux. Filing it is enough.

### CL5-2: Minor. fix-induced: no (the text came with `c8e4c1627`). `_still_answers`, docstring

**Claim.** "On Linux a dying process can lose its argv, which reads as "gone", before its sockets close" reads as a Linux fact. It happens on macOS too, as section 1 of the architecture review says ("It is not a Linux-only fact").

**Evidence.** A listener holding 300 MB, killed, then `ps` and a connection in a loop: on macOS `ps` had lost the argv while the port still answered in 6 of 6 tries, as late as 27 ms after the kill.

**Exact fix.** Replace "On Linux a dying process" with "A dying process".

## Held

**A. `let_go_late`: no false green for the teardowns it is there to catch, no red by ordinary timing, no reachable hang found.**

| Teardown | macOS | Linux |
|---|---|---|
| real | green 30/30 | green 30/30 |
| one look | red 30/30 | red 30/30 |
| never looks | red 30/30 | red 30/30 |
| real, 1 s stall before the look | green 4/4 | green 4/4 |
| one look, the same stall | red 4/4 | red 4/4 |
| real, thread stalled 1 s before `accept()`, or 1 s or 4 s after it | green 6/6 | green 6/6 |
| one look, and never looks, the same three stalls | red 12/12 | red 12/12 |
| real, thread stalled 5.6 s after `accept()` | red 2/2 | red 2/2 |

- *Order.* `looked.set()` comes before `s.close()`, and only a refusal ends the real teardown quietly, so `looked` is always set by then. For the one-look teardown `looked` may read False or True (macOS: 21 and 9 of 30); its words are not empty, so it is red both ways.
- *The last row* is the teardown's own 5 s: red, never green. It takes a thread that cannot run for 5 s.
- *`accept()` on a client that has already left* returned normally after a 1 s stall on both systems.
- *An exception in the thread* (`accept()` made to raise): the case is red after 5.4 s and does not hang. `end_claimed` made to raise: red 5/5, and no thread is left.
- *The final `socket_answers(port)`* on a closed port is refused at once and its answer is not used. If another process has the port by then it gets one empty connection. It sends no signal.
- *The port taken by another listener the moment it is let go:* red after 5.3 s, a false red. The old case could meet the same. `bind` to port 0 gave back a just-released port in 0 of 9,000 tries on macOS, so I do not count it as a timing failure.
- *`closer.join()` without a limit* does hang if two things happen together: the teardown never looked, and the releasing connection itself fails. I made both happen and it was still waiting after 8 s. A live local listener with an empty queue does not refuse, so I found no real way there. The part would be cut at `SELF_TEST_PART_TIMEOUT_S` (600 s) and said, not reported green. The loop in CL5-1's fix removes it as well.
- The whole self-test on the unchanged copy: `435/435 self-test cases passed`, exit 0.

**B. Both mutations are still red through the cases they name.** Each manifest edit was applied by hand to the copy.
- "looks once at the port of a claimed server" (`--part accept`): 95/96, and the one red case is the one it names.
- "the teardown's port report is dropped" (whole self-test): 429/435. Both named cases are red. `let_go_late` is now red beside them, as are three older cases. The harness asks that each `expect` entry match exactly one red case; other red cases are allowed, and each entry matched one.
- The manifest holds 386 entries, as pinned.

**C. Text.** The case name, the manifest reasons, the new docstring and comments, and the count of 435 are true, apart from CL5-2. "no clock decides" is true of the port's release; the teardown's own 5 s remains, as the architecture review says.

**D. The architecture review's claims.** Two that carry its decision hold, and so does the patch.
- *Section 1, the start is real:* `ps` lost the server's argv while the port still answered in 6 of 6 tries on macOS (21 to 27 ms) and 6 of 6 on Linux (23 to 37 ms, 600 MB).
- *Section 3 (c), the bind table:* the rows I ran match. A plain bind calls a free port held after the holder closed a connection first, on both systems. With SO_REUSEADDR, macOS calls a port held on `0.0.0.0` free, and Linux still calls the port held when the holder did not set the option.
- The commit's lines are the lines of section 5's diff, apart from one unchanged `try:` that the review's diff shows as moved.
- Its stop condition (a fault in the thread or the `accept()`) is not met: CL5-1 is about what the case covers.

## Not checked

- The mutation harness (`--mutate`), by instruction. The third mutation of this port code (any failed connection reads as free) was not run.
- The whole self-test on Linux; only `let_go_late` ran there. A real CI runner under load.
- The bind table's rows for a full queue and for `::`.
- The filed finding CX4-2 (a try that spans the 5 s deadline). Nothing here makes it a BLOCKER: it is a false report, never a silent one.

VERDICT: CONVERGED
