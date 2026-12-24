Reviewed head: fef99e7842020585442b271c8b8e1f39eaa87d4e

# Backlog #1023 (stand-in servers that outlive the suite), round 3, Claude half

Subject: `git diff 122b38170 HEAD -- scripts/`, weighing `git show fef99e784` most. The suite ran twice, on macOS, Python 3.14.4:

- `HOME` temporary, default `TMPDIR`: `313/313 self-test cases passed`, rc 0.
- `TMPDIR` inside my own long scratch path: 312/313. The red is `closure_fetch: a CANNOT RUN closure ...`: its message holds
  a temporary path and is cut at a fixed length. My path length caused it. It has nothing to do with lifelines.

## Findings

### CL-1 — Medium — a suite killed while its `node` listener runs leaves that listener alive with no limit

- **Where:** `scripts/check-explain-waves.py`, `listener(..., node=True)` in `_self_test_body`, used by the case that calls
  `teardown(functools.partial(silent, node=True))`. Its argv is
  `node -e 'require("net").createServer().listen(<port>, "127.0.0.1")'`.
- **Input:** start `--self-test`, wait until that `node` process exists (about 20 s in), send the suite SIGKILL or SIGTERM.
- **What happens:** `node` gets parent pid 1 and keeps its port. It holds no lifeline and has no deadline.

| Signal | Evidence |
|---|---|
| SIGKILL | `36847 1 01:10 node -e require("net").createServer().listen(58807, "127.0.0.1")`, still up 70 s later |
| SIGTERM | `51464 1 00:05 node -e require("net").createServer().listen(59310, "127.0.0.1")`, still up 5 s later |

  I ended both by pid. Nothing in the program would have ended them.
- **What should happen:** it ends with the suite, or at least by a deadline as its Python sibling in the same function does
  (`end = time.monotonic() + 60`). The `Lifeline` docstring says "every stand-in server also holds the suite's own one", and
  its BOUND names only the SHIPPED server as left alive.
- **Fix to consider (not run):** have the `node` text connect to `suite_lifeline()` and exit when that connection closes, or
  give it the 60 s limit. Otherwise name it in the BOUND.
- **Severity:** the symptom is the row's own, but it needs a kill in the short time of one case. I did not measure that time.
- **Cause: round-2 fold line — no** (`git show fef99e784` does not touch `listener`).

### CL-2 — Low — the Python `listener` and the claimer's daemon do not hold the suite's lifeline, though the docstring says every stand-in does

- **Where:** the `Lifeline` docstring, against `listener` (`node=False`) and `claimer` in `_tray_accept_cases`.
- **Input:** SIGKILL at 40 s and 52 s, SIGTERM at 60 s.
- **What happens:** one to three Python listeners per kill stayed up, LISTENING, and were gone 55 to 60 s after the kill,
  by their own deadline. By reading, the claimer's daemon holds only its case's lifeline, which a kill also closes, so it
  does not leak.
- **What should happen:** the docstring says which servers hold the suite's lifeline, and that these listeners end within 60 s.
- **Cause: round-2 fold line — no** (the sentence came with the round 1 fold, `2d57fd0c9`).

## Held

1. **The thread in `Lifeline.keep`.** One kept lifeline and one early holder went through 2,700 connections from nine threads
   (closed, reset, or written to and then closed), 400 holders at once, and a real EMFILE in the process. The early holder
   stayed, a new one was taken after each stage, and the thread raised nothing. By reading, a taken descriptor is always
   unregistered before it is closed, so a reused number cannot collide.
   If `DefaultSelector()` cannot be created, `standin()` raises the OSError in the case that asked. The failure is not cached,
   and the next call works.
2. **The stand-in side.** Eighty signals (SIGUSR1, SIGSTOP, SIGCONT) did not make `life.select()` return early. Order of fork
   and call: `STANDIN_SERVER` calls `end_with_the_suite` in the `--serve` process, after the exec. The small-world server
   calls it after `os.fork` and `os.setsid`. No selector exists before a fork.
3. **Inheritance.** The listener, a taken connection and the selector all read as not inheritable. A child started with
   `close_fds=False` held none of them.
4. **Kills.** Ten kills (five SIGKILL, five SIGTERM), each timed on a running `explainer-serve.py`, left no server alive
   beyond 20 s. Six more at fixed times from 24 s to 60 s left only the listeners of CL-2. What stays for about 6 s after
   some kills is the start process: in the run where I looked closer it had no listener, its daemon was already dead, and it
   stopped polling by itself. Four earlier samples used a broken detector and are not counted; the later detector passed a
   positive control. It read only Python processes; CL-1 comes from a separate look at `node`.
5. **The two new cases go red when their behaviour breaks.** Besides the listed mutations I tried: a failed accept that drops
   all holders, an accept that drops the older holders, and departed holders never dropped. Each turned at least one of the
   two red.
6. **Timing.** Eight runs of all seven lifeline cases, four at a time beside 48 busy loops (load average up to 371), gave
   56 of 56 green. `tries < 50` would need the main thread to take about 5 s for its 0.5 s sleep.
7. **A low hard limit is loud.** Under `ulimit -n 1024` the case is red with
   `CANNOT RUN: 2048 descriptors are not allowed here (hard limit 1024)`.
8. **The EMFILE docstring, macOS half.** With the process really out of descriptors, a new peer read end of file at once: the
   connection is dropped, as the docstring says.
9. **Mutations.** On a copy with a green control, all ten #1023 mutations turned their named case red, the seven new or
   re-bound ones included, and no other lifeline case. I ran only the seven lifeline cases, not the whole suite per mutant.
10. **Pins and count.** 66, 120 and 313 agree with the green run. The file has no `multiprocessing`, and its one `os.fork` is
    in the fixture text, so the BOUND in `suite_lifeline` is true.

## Not checked

- Linux: nothing ran there. That epoll behaves the same, and that Linux keeps the connection queued on EMFILE, I hold from
  knowledge of the kernel, not from a run.
- Kills later than 60 s into the suite, and a kill during `real_server` or `real_claim` (the stated BOUND).
- The full mutation manifest, and the parts of the diff that are not about lifelines.

## Verdict

The round 2 fold holds: I could not break it. CL-1 is an older leak of the kind this work claims to have closed, shown by
running it.

VERDICT: NOT CONVERGED
