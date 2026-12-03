Reviewed head: 02ba5574360e6537ed1b3f4f0bf38e2f4e8eceba

# Round 3 — `selftest-stream-802` — Claude half — adversarial review of the r2 fold

Scope: `git diff ee0aac15..HEAD` (fold 5680f8f7, landing 02ba5574) in `scripts/check-selftest-counts.py` and
`scripts/mutations/check-selftest-counts.json`. The known bounds in the brief are not re-reported.

## Findings

### CM1 — Medium — the handler writes to stderr BEFORE it kills, so a full stderr pipe stops the kill — fix_induced: no

`scripts/check-selftest-counts.py:671` (`_write_fd(fd, text)`) runs before `_LIFE_LOCK.acquire` and `os.killpg`
(:673-678). `_write_fd` calls `os.write` on stderr's fd, which is BLOCKING. If the stderr pipe is full because its
reader has stopped draining, the handler blocks there for good. It never reaches the kill, and every suite's group
outlives the collector. A worker blocked mid-write on the same full pipe (r2 XH1's own scenario, "if its write
blocks") blocks the handler just as before: the fold removed the LOCK wait but not the STREAM wait.

Reproduced (`scratchpad/r3-802/probe.py`): a pipe filled to 65536 bytes, fd set back to blocking, `_on_interrupt` in a
thread with `_LIFE_LOCK` replaced by a recorder. After 3 s the handler was still blocked and the kill step had not
been reached (`reached == []`).

This is not fix-induced. The order (name, then kill) dates from r1, and the r1 code's buffered write blocked the same
way. It is an incomplete fix of XH1's "write blocks" clause, not a new defect. It is Medium rather than High because
it needs a stalled stderr reader: GitHub's runner keeps reading during its SIGINT/SIGTERM window, and a terminal
drains. **Fix (cheap):** snapshot `_RUNNING`, acquire the lock and kill, then write; or write first with the fd set
`O_NONBLOCK` and drop what does not fit. Killing first changes no output, because the names come from the snapshot.

### CL1 — Low — the success path no longer closes the suite's pipes — fix_induced: yes

`scripts/check-selftest-counts.py:496-503`: `communicate()` used to close `proc.stdout`/`proc.stderr`. `_drain` reads
them to EOF but leaves them open, and only `kill_group` (:568-570) closes them. Under CPython refcounting they are
closed when `proc` is freed after the return, so nothing accumulates. With warnings enabled it is visible, though:
`scratchpad/r3-802/leak.py` prints `ResourceWarning: unclosed file <_io.BufferedReader name=3>`. Fix: close both
pipes after `_drain` (a `finally` covering both paths).

## Refutation attempts that held

1. **XH1, a lock or buffered stream (apart from CM1's fd).** The handler takes no `_STREAM_LOCK`. `_RUNNING.copy()`
   is one C call. Output goes through `os.write`. **HANDLER_WAIT's claim:** `_LIFE_LOCK` is held (a) across
   `Popen(...)` (:492-495), whose fork/exec includes ONE blocking call, the parent's read of the exec-status pipe
   until the child execs, and (b) across `proc.poll()` in `_reap` (:534-537), which is `waitpid(WNOHANG)` behind a
   non-blocking `_waitpid_lock.acquire(False)`. It is never held across a pipe read (`_drain` runs outside it), a
   `wait()`, a `communicate()`, or `kill_group`'s signals and sleep. So the worst-case hold is one exec of the
   Python binary: milliseconds normally, unbounded only if exec itself stalls (a hung filesystem). HANDLER_WAIT
   covers that, so "free in microseconds" is a slight overstatement for the launch leg (it is ms) but the bound is
   honest. Under the pool the main thread never holds the lock: `run_self_test` and `kill_group` run only in workers.
2. **XH2/XH3, a running group that is invisible, or a reaped one that is visible.** Launch and registration are one
   critical section. So are reap and unregistration. Nothing else reaps the leader: `kill_group` uses
   `os.killpg`/`os.kill` and never `send_signal`/`wait`, and `subprocess._cleanup` only touches `_active`, which a
   referenced Popen never joins. A failed exec raises inside the critical section and never registers. I found no
   interleaving that breaks either invariant. **The `_drain` replacement:** a selector over both pipes reading 64 KiB
   chunks cannot deadlock on a full stderr pipe while stdout is read. Each readable fd is read as it becomes ready,
   EOF unregisters it, and EINTR is retried (PEP 475). Output is joined per pipe and decoded as text-mode
   `communicate()` decodes it (locale encoding, strict, universal newlines), then concatenated `out + err` as
   before. The uninterrupted report is unchanged: `--only` rc 0, self-test 78/78. A descendant holding the pipes
   open after the leader exits drains until the deadline, then times out, the same as `communicate(timeout=)` did.
3. **The bounded-wait line.** It is printed only when `acquire(timeout=wait)` fails, and then the handler calls no
   `killpg`, so the HANDLER killed nothing. The line is literally true of the handler. The only kill that can
   coincide is a worker's own timeout `kill_group`, which has nothing to do with the handler, and "may still be
   running" stays true for the rest.
4. **Tests.** The XH2 and XH3 cases force their interleaving with `AnnouncedLock` plus a paused Popen subclass, and
   the BOUND case with a held lock. Their waits (10-30 s) matter only on the red side, and none is a sleep race. The
   XH1 case uses a held `_STREAM_LOCK` and an fd stream. **Two mutations, applied by hand to a scratch copy** (ROOT
   pointed at the worktree, `PYTHONPATH=scripts`, worktree untouched):
   - XH2 (launch outside the lock): rc 1, 77/78, the only `[FAIL]` is "⭐ backlog #802 r2 XH2: a group started but not
     yet registered is still killed by the handler".
   - XH3 (poll outside the lock): rc 1, 77/78, the only `[FAIL]` is "⭐ backlog #802 r2 XH3: a leader already reaped is
     never signalled — its group id may be reused" (`kills == [67933]`).

## Thrashing check

No High this round. CM1 (Medium) was not caused by the r2 fold: the name-then-kill order dates from r1. CL1 (Low) was
caused by the fold (communicate's close was lost). No fix-induced High in `interrupt_handler`, so Phase 6 does not arm
on this round.

## rc

| Command | rc |
|---|---:|
| `python3 scripts/check-selftest-counts.py --self-test` | 0 (78/78) |
| `python3 scripts/check-selftest-counts.py --only scripts/check-selftest-counts.py` | 0 |
| `python3 scripts/check-plan-code.py --self-test` | 0 (508/508) |
| `python3 scripts/check-fixture-variation.py` | 0 |
| `python3 scripts/check-sweep-growth.py` | 0 (66.1 s growth within a 67 s allowance) |
| mutation XH2, scratch copy | 1 (named case only) |
| mutation XH3, scratch copy | 1 (named case only) |

## NOT RUN

- The other three new mutations (XH1 x2, BOUND).
- A real signal delivered during a real fork/exec, and any verification on Linux (macOS only here).
- The CM1 repro used an injected recorder lock and a thread, not a real SIGTERM to a collector process.

VERDICT: CONVERGED
