# Architecture review: how `scripts/check-explain-waves.py` says a port is still held after a teardown (subject `waves-speed`, backlog #1107, backlog #1064)

Reviewed head: 244ee915a107c8fccc29a554a52876abf09ed4cd

Armed by thrashing: review rounds 3 and 4 of `waves-speed` each found a fault that the fix before it had caused. Ran on macOS (Python 3.14) and in the `yps-py312-ci` image (Linux 6.12, Python 3.12.14), 2026-12-28. Every number below is from a run made for this review, in a copy of this head outside the repository.

**Conclusion.** Keep the design: the wait stays in `end_claimed`, and the port is asked by connecting. None of the three redesigns removes more than it opens. Change one self-test case, `let_go_late`: the first look at the port is what closes it, so no clock is left in the case. That removes round 4's first finding (CX4-1) for good. Round 4's second finding (CX4-2) stays FILED: its fix cannot be given a case without a new timing window.

## 1. What it must tell, to whom, and what a wrong answer costs

**The one thing:** after the teardown ended the server a claim names, is anything still listening on the port the run started it on. **To whom:** `served()`, which turns any words into `raise CannotRun(f"the teardown: {left}")`, so a self-test case is red and an `--acceptance` run ends with exit 2. The port is a reporter only: `end_claimed`'s docstring says "`port` looked at as a REPORTER, never a way to find what to end", from the architecture review of 2026-12-22 (section 3.1). Nothing is ever signalled on it.

| Wrong answer | Cost |
|---|---|
| Says held when free | A red run with nothing wrong: a CI failure to read by hand, or exit 2 for an adopter's acceptance run. This is the one that happened (backlog #1064, PR #802's CI). |
| Says free when held | A listener on a throwaway port is left unsaid. The claimed server is not at stake: it is reported from `end_server`'s own word two lines earlier. Only a listener that no claim names can be missed. |

So the costly direction is "held when free". A design may be slow to say "held", and may not say "held" on thin evidence.

**The start is real, and now reproduced.** Backlog #1064 says "inferred and not reproduced". With a server holding 300 MB (macOS) or 600 MB (Linux), killed, then `ps -o lstart=,args=` and one connection in a loop: `ps` no longer gave the server's own stamp while the port still answered in 10 of 10 tries on macOS and 15 of 15 on Linux, as late as 35 ms after the kill. `ps` printed `(Python)` or `[python3]` with the same start time. `observe` in `scripts/explainer-serve.py` ends with `return "alive" if stamp == server.stamp else "gone"`, so "gone" means "`ps` does not show that process", not "its sockets are closed". The memory was made large to widen the moment; a small server has a shorter one. It is not a Linux-only fact.

## 2. Thrashing in one design, or two edges?

One real chain of two links, and one finding that is not part of it.

- **The chain: CL3-1 (round 3) then CX4-2 (round 4), both Minor, both in `_still_answers`.** A connection has three outcomes: it answers, it is refused, or it times out. Only the third is unclear, and it takes half a second. Commit `c8e4c1627` read a time-out as "free" (CL3-1: a hung listener goes unsaid). The fix read it as "held, ask again" (CX4-2: a try that spans the deadline is never asked again). Same cause, opposite sides. This is thrashing by the letter of the rule and it is small: one ten-line function, and both need a second listener that hangs, which no path of the shipped flow makes.
- **Not part of it: CX4-1.** A case that races a 0.4 s timer against the code under test. It came in with the same commit, but it is the plain fault of a clock in a test, and would be the same over any design of the probe.

So the arming is formal for the function and real for the case. The function does not need a new design. The case does.

## 3. Can a redesign remove the class?

| Option | Past findings it makes impossible | New edge it opens | Lines, mutations |
|---|---|---|---|
| (a) today: wait up to 5 s for a refusal | none; CX4-1 and CX4-2 stay | none | 0 |
| (b) the wait in `end_server`, so "gone" means the sockets are closed | CL3-1, CX4-2 and backlog #1064 at the root, if "gone" could be made to mean it | see below; not built | about 15 lines in the shipped server; 8 mutation entries in 3 manifests edit that text, and `end_server`, `await_gone` and `observe` appear on 15 lines of the server |
| (c) ask whether the port can be bound | CL3-1 and CX4-2: a bind answers at once, with no time-out | says "held" for a free port, or "free" for a held one, by system: table below | about the same lines; 1 mutation rewritten, 1 case |
| (d) one look in the teardown, a tolerant case | CL3-1, CX4-1, CX4-2: the function, 2 cases and 2 mutations go | backlog #1064 is back in `served()`, in the costly direction: section 1 shows the moment is real, `served()` is the path every adopter's acceptance run ends on, and a tolerant case does not make the shipped teardown tolerant | minus about 45 lines |

**(b), read and not built.** The start time did not change while the process died, so the owner could tell "dying" from "a reused pid" by comparing the start time alone. But a process that is dead and not yet collected by its parent keeps its start time for as long as nobody collects it. Under a parent that never collects (a container whose first process is the suite), it would read "alive" for ever, where today it reads "gone". That is a new wrong answer in the shipped server's own teardown, to save ten lines in a test instrument. The other form, `end_server` waiting on the port, makes the port a way to decide what is ended, which the review of 2026-12-22 ruled out.

**(c), measured.** `True` means the asker reads the port as FREE. The holder is on `127.0.0.1` unless said.

| The port | macOS, plain bind | macOS, bind with SO_REUSEADDR | Linux, plain | Linux, with SO_REUSEADDR |
|---|---|---|---|---|
| live listener | False | False | False | False |
| live listener that never accepts, queue full | False | False | False | False |
| live listener on `0.0.0.0` or `::` | False | **True** | False | False |
| closed; one connection the holder closed first (TIME_WAIT); holder set SO_REUSEADDR | **False** | True | **False** | True |
| the same; holder did not set it | **False** | True | **False** | **False** |

A plain bind says "held" for a free port after any server that closed a connection first, which `http.server` does on every reply: the costly direction, on both systems, for longer than the 5 s wait. With SO_REUSEADDR it misses a wildcard listener on macOS and still says "held" on Linux when the holder did not set the option. A connection asks the question the next user of the port will ask. A bind asks a different one, and the answer depends on the system. Rejected.

## 4. The case with the 0.4 s timer: the shape with no timing window

Today the case closes the port by a clock and hopes the look comes first. The shape with no window: **the look itself closes the port.** A thread waits in `accept()`. `accept()` returns only when a connection has been made, and that connection is the teardown's first look, which has by then been answered. The thread then closes the listener. So the real teardown has its first look answered, the port closes because of it, a later look is refused, and it says nothing. The one-look mutation has its only look answered, so it says "still answers", whatever stalls and for however long. A teardown that never looks makes the case red too (`looked` is false); the old case stays green there.

Measured, with a stall put between reading the claim and the first look, `(True, "")` wanted:

| Teardown | Stall | Old case (timer) | New case (the look closes it) |
|---|---|---|---|
| real | none | green 20/20, 0.50 s each | green 20/20, 0.11 s each |
| one-look mutation | none | red 20/20 | red 20/20 |
| real | 0.6 s | green 5/5 | green 5/5 |
| one-look mutation | 0.6 s | **green 5/5: the mutation lives** | red 5/5 |

The same four rows for the function alone, 10 tries each, gave the same result on macOS and on Linux; "never looks" was green 10/10 for the old case and red 10/10 for the new one on both. The one clock left is the teardown's own 5 s: if the thread cannot close a socket within 5 s the case is red, never green.

## 5. Decision

CHANGE, the case only. 14 lines added, 9 removed, in one function of the self-test. No shipped line, no manifest entry, no case name and no count changes.

```diff
--- a/scripts/check-explain-waves.py
+++ b/scripts/check-explain-waves.py
@@ -10588,4 +10588,4 @@
         def let_go_late():
-            """A claim whose server is gone, and its port held 0.4 s longer: what the teardown says, and whether the
-            port did answer when it began."""
+            """A claim whose server is gone, and its port let go only once it has been looked at: the first look is
+            what closes it, so no clock decides. (It was looked at while held, what the teardown says.)"""
             claim = d / "gone.claim"
@@ -10597,10 +10597,16 @@
             s.listen()
-            port = s.getsockname()[1]
-            held = socket_answers(port)
-            timer = threading.Timer(0.4, s.close)
-            timer.start()
-            try:
-                return held, end_claimed(claim, port)
+            port, looked = s.getsockname()[1], threading.Event()
+
+            def let_go():
+                s.accept()[0].close()       # returns once a look has connected: the port answered it
+                looked.set()
+                s.close()
+            closer = threading.Thread(target=let_go)
+            closer.start()
+            try:
+                said = end_claimed(claim, port)
+                return looked.is_set(), said
             finally:
-                timer.join()
+                socket_answers(port)        # a teardown that never looked: let the closer go
+                closer.join()
         case("step 6 / backlog #1064: a port that a claimed server lets go of a moment "
```

**Tried.** In a copy of this head with the patch applied, on macOS: the whole `--self-test` twice, `435/435 self-test cases passed`, exit 0, 42 s and 38 s; `check-plan-code.py --anchors .` says every anchor resolves once (126 manifests, 11211 entries); `git apply --check` of this diff against this worktree passes. On Linux the function and both shapes of the case ran alone, as in section 4.

**CX4-2 stays FILED, with a reason.** The fix is two lines: note whether the deadline has passed before each try, and say "held" only after a try that began past it. A case for it must let the port go while a try is timing out, and nothing but a clock can do that, so it would bring back what this patch removes. An unguarded line is worth less than the edge: a second listener that hangs and lets go in the last half second of five, and then one false report. **Stop condition:** if a review of this patch finds a fault in the thread or the `accept()`, the cause has moved and was not removed: take the case out and let the two older callers of `_still_answers` (steps 2 and 3) be its only witnesses, with the one-look mutation deleted.

## Not checked

- The mutation harness itself: no `--mutate` run. The one-look mutation was applied by hand to a copy. The mutation "the teardown's port report is dropped" will now turn this case red beside the two it names; the round 2 ruling (CX-5) says the harness allows that, and I did not run it. Why commit `c8e4c1627` moved the wait into the teardown: no record of a red run on `served()` was found in the round documents. Section 1 shows the moment exists; it does not show it was ever hit there.
- Option (b) was not built. Its row rests on reading `observe`, `await_gone` and `end_group`, and on the unchanged start time seen in section 1. A real CI runner, and four parts at once on Linux. The Linux runs were single files in the image.
- CX4-2's two-line fix was not tried. IPv6: the probe connects to `127.0.0.1` only, as the server binds only there (`HOST = "127.0.0.1"`).

DECISION: CHANGE
