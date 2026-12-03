Reviewed head: b5f49f162e9259fe6948b18b6124af12e83cdaa4

# Round 5 — `selftest-stream-802` — Claude half (delta past the cap): `e577e3e4`, the bounded handler write

Scope: `git show e577e3e4` only (`_write_fd(fd, text, limit)`, the `run_self_test` per-pipe close, the rewritten r3
CM1 case, the new r4 full-pipe case, the mutations). Read first: `docs/reviews/codex/selftest-stream-802-r4-codex.md`,
`docs/reviews/coordinator/selftest-stream-802-r4-coordinator.md`. The r2 lock bound is accepted as stated.

## Findings

### CB1 — BLOCKER — a second signal during the bounded write leaves stderr's file description NON-BLOCKING
`scripts/check-selftest-counts.py:706` (`os.set_blocking(fd, False)`) with `:722` (the restore in `finally`) and
`:731` (the handler is installed for both signals and never masked). **fix_induced: yes** (before `e577e3e4` nothing
changed the fd's mode, so there was nothing to leak).

The property says the fd's blocking mode is restored. It is not when a second SIGINT/SIGTERM arrives while
`_write_fd` waits in `select` (the full-pipe case — the one this commit exists for). Python runs the second handler on
the main thread inside the first one's `select`; the nested `_on_interrupt` waits `HANDLER_WAIT` for `_LIFE_LOCK`
(held by the outer handler, which never releases it), times out, writes, and calls `_exit(2)`. The outer `finally`
never runs, so `O_NONBLOCK` stays set on the open file description, which is SHARED with the parent and every other
holder of that pipe end.

**Reproduced** (a child process with the real module and `install_interrupt_handlers(sys.stderr)`, stderr = a pipe the
parent filled; scratch script, not committed):

| signals | rc | elapsed | parent's `os.get_blocking(w)` after |
|---|---:|---:|---|
| SIGINT once (control) | 2 | 2.1 s | `True` (restored) |
| SIGINT, then SIGINT 0.3 s later | 2 | 4.3 s | **`False`** (leaked) |

Plausible run: a human presses Ctrl-C twice while stderr goes to a pager that is not reading. Not reachable from
GitHub Actions' own sequence (SIGINT, 7.5 s, SIGTERM) because one handler finishes in ~2 s. Side effect, pre-existing
(fix_induced no): the nested handler also prints "NO suite's process group was killed", which is false — the outer
one killed them. Exit 2 still happens on both paths, so the blast radius is the leaked flag and a false line; it is
recorded BLOCKER only because the brief's property names the restore clause and it is false on a plausible run — the
coordinator may downgrade with that reason. **Fix (one line, closes both):** first thing in `_on_interrupt`, set
SIGINT and SIGTERM to `SIG_IGN` (the handler always ends in `_exit`, so nothing needs them back). Case: call the
handler on a thread with `signal.signal` recorded, or re-run the two-signal repro above as a subprocess case.

### CM1 — Medium — no case checks the blocking-mode restore; removing it survives
`scripts/check-selftest-counts.py:722`. **fix_induced: yes.** Hand mutation `os.set_blocking(fd, was_blocking)` ->
`pass`: self-test **80/80 passed** (mutation survives). The r4 case sets `full.w` blocking before the call and never
reads its mode after. Fix: assert `os.get_blocking(full.w) is True` after the join in the r4 case, plus a manifest
entry for the removal.

### CL1 — Low — "within its bound" is not measured: a write deadline that ignores `limit` survives
`scripts/check-selftest-counts.py:703` / `:1683`. **fix_induced: yes.** Hand mutation `deadline = time.monotonic() +
limit` -> `+ 8`: **80/80 passed**. The case joins 10 s against a 0.2 s bound, so anything under 10 s is green; its name
claims the bound. An 8 s write plus a 2 s lock wait would exceed Actions' 7.5 s SIGINT->SIGTERM window. Fix: time the
join and require e.g. `< 0.2 + 2` s, or rename the case. File.

### CL2 — Low — the two cases leave `_LIVE` holding the fake if the first block raises
`scripts/check-selftest-counts.py:1656` (`_LIVE.add(fake)` before the first `try`; only the SECOND block's `finally`
discards it; `full = FdStream()` at `:1670` is also outside that `try`). **fix_induced: yes.** Only on an exception
inside the first case (not on a red `check`, which does not raise), so test hygiene only; the outer `finally` restores
`os.killpg` and `_LIFE_LOCK` but not `_LIVE`. File.

## What held (refutation attempts that failed)

- `_write_fd` cannot spin unbounded: every iteration recomputes `left` and returns at `left <= 0`; `BlockingIOError`
  after a writable `select` only loops back to that check. Cannot raise out of the handler: `get_blocking`/
  `set_blocking` on a bad/closed fd raise `OSError` (caught, return); `select` on a bad fd raises `OSError`
  (caught); EPIPE is `BrokenPipeError` (an `OSError`, caught; SIGPIPE is ignored by CPython). `select`'s
  `ValueError` for an fd >= FD_SETSIZE is uncaught, but the only caller passes `sys.stderr` (`:1007`), fd 2.
- No byte is written twice: `data` is sliced by the count `os.write` returns. The deadline is not overrun beyond one
  non-blocking `os.write`. The restore runs on every path through the second `try` (normal, timeout `return`,
  `OSError`); on the early `return` the mode was never changed. (CB1 is the one path that skips it.)
- The rewritten CM1 case is deterministic (no join race: the order is recorded inside the write) and restores
  `globals()["_write_fd"]` and `_LIFE_LOCK` in its `finally`. The r4 case closes both fds in a `finally`, restores
  `os.killpg`, discards the fake, frees the lock. Neither leaves a thread blocked on the green side; on the red side the
  drain loop frees the handler.
- Each case fails on the defect it names, applied by hand in a scratch copy of `scripts/`:
  - r4 manifest (select/deadline removed): **79/80**, `[FAIL] backlog #802 r4 ... got (False, [2], [424242])`.
  - r3 CM1 manifest (write before kill): **78/80**, `[FAIL] backlog #802 r3 CM1 ... got (True, [2], [[], [424242]])`
    (plus r1 XH1).
- `run_self_test`'s per-pipe `try` closes stderr even if stdout's close raises, and a close error no longer replaces
  the exception in flight.
- Every anchor in `scripts/mutations/check-selftest-counts.json` matches exactly once (52 entries, 0 mismatches).

## Commands

| Command | rc | Result |
|---|---:|---|
| `python3 scripts/check-selftest-counts.py --self-test` | 0 | 80/80 passed (7.7 s) |
| `python3 scripts/check-plan-code.py --mutate . --only scripts/check-selftest-counts.py` | 0 | 52/52 killed, 52 attributed, 0 survivors |
| `python3 scripts/check-sweep-growth.py` | 0 | growth 74.9 s, allowance 75 s, OK |
| anchor count (inline Python over the manifest) | 0 | 52 entries, every anchor once |
| hand mutations M1 (no restore) / M4 (deadline +8) | — | both SURVIVE, 80/80 (CM1, CL1) |
| two-signal repro (scratch) | — | flag leaked `False` (CB1) |

## NOT RUN

- Linux (all runs on macOS/Darwin 25.5); the two-signal repro only on macOS.
- The CB1 fix itself (not written: edits to the script are out of scope for this half).
- A real SIGTERM-then-SIGINT under GitHub Actions.

VERDICT: NOT CONVERGED
