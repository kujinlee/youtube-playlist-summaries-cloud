<!-- codex-review: model=gpt-6.1-terra -->

**HIGH — A heartbeat can falsely prove coverage.** `scripts/agent-watchdog.py:fresh_watches` accepts a recent file when its numeric PID belongs to *any* live process; it does not establish that the process is the watchdog that wrote the file or is still polling. PID reuse after a crash can therefore excuse a stop with no watchdog. The same check accepts timestamps up to 180 seconds in the future, extending the apparent life of a beat after clock skew. An adversarial temporary heartbeat naming the review process and a timestamp 120 seconds ahead returned `{'/tmp/builder'}`. Command: `python3 -` invoking `fresh_watches` against a JSON file in a temporary directory under `/tmp`. fix_induced: yes.

**HIGH — Heartbeat reads can hang past the Stop timeout.** `scripts/agent-watchdog.py:fresh_watches` opens each matching filename without nonblocking or regular-file checks, outside the ledger deadline. A FIFO named for a PID left the reader blocked after one second with no writer; it can remain blocked beyond the hook’s 10-second timeout. `os.listdir` and sorting the entire directory also precede the 256-file limit. The H4 deadline additionally checks a worktree walk only between directories, leaving a large single-directory scan outside the bound. Command: `python3 -` invoking `fresh_watches` in a thread against a FIFO in a temporary directory under `/tmp`. fix_induced: yes.

**MEDIUM — Builders without a worktree path bypass the watch rule.** `scripts/agent-watchdog.py:inflight_builders` silently skips a ledger entry without a nonempty `worktree`, even when a builder is live. The temporary-input probe `python3 -` returned `[]` for `[{'id': 'builder'}]`, so the hook has no builder for which to demand coverage. fix_induced: no.

**MEDIUM — A ledger builder whose worktree changes under the same ID is not updated.** `scripts/agent-watchdog.py:main` adds later ledger entries only when their ID is absent from `names`; a changed path for an existing ID leaves the old watch and heartbeat in place. The Stop hook will block for the new path, but the prescribed `--from-ledger` watcher does not acquire it on subsequent polls. Command: `git diff 0b1039d2..248ee926 -- scripts/agent-watchdog.py`; inspection of `main`’s ledger re-read. fix_induced: yes.

**LOW — A heartbeat self-test passes for an unrelated live process.** The `check-idle-stop.py` main-path fixture writes a heartbeat with `os.getpid()`, the test runner’s PID, and expects it to cover a builder. It therefore proves the PID is alive, not that a watchdog is polling; it cannot catch the first finding. Command: `python3 scripts/check-idle-stop.py --self-test` returned rc 0, 108/108; `python3 scripts/agent-watchdog.py --self-test` returned rc 0, 118/118. fix_induced: yes.

## Loosening answers
LOOSENING-CHECK 540afa546674: not a loosening
LOOSENING-CHECK 2a06f5d3c03b: not a loosening
LOOSENING-CHECK 2d325f3f4f96: not a loosening
LOOSENING-CHECK 1e6fd9f06153: not a loosening
LOOSENING-CHECK 6a682e036bcd: not a loosening
LOOSENING-CHECK e1d6ec11dde1: not a loosening
LOOSENING-CHECK 38a22dde3182: not a loosening
LOOSENING-CHECK 22d6f0831a62: not a loosening
LOOSENING-CHECK b651d2c08850: not a loosening
LOOSENING-CHECK f3c576806515: not a loosening
LOOSENING-CHECK 81681da0809d: not a loosening
LOOSENING-CHECK a0c4dde9d0e6: not a loosening
LOOSENING-CHECK 88b758c7c40e: not a loosening
LOOSENING-CHECK 339435921dd4: not a loosening
LOOSENING-CHECK 7e02dee3e933: not a loosening
LOOSENING-CHECK dc4d27d12e9a: not a loosening
LOOSENING-CHECK 4992a7fba521: not a loosening
LOOSENING-CHECK 19522d4657c5: not a loosening
LOOSENING-CHECK 0be543aac653: not a loosening
LOOSENING-CHECK af9eb7981ad8: not a loosening
VERDICT: NOT CONVERGED
