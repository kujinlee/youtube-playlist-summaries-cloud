<!-- codex-review: model=gpt-6.1-terra -->

**Findings**

- **High — the interrupt handler can wait indefinitely for a worker-held lock.** [check-selftest-counts.py:607](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/selftest-stream-802/scripts/check-selftest-counts.py:607) takes `_STREAM_LOCK` before naming or killing suites. A timer worker holds that lock while writing and flushing stderr; if its write blocks, the main-thread handler waits on the worker and the runner can kill the collector before it logs the interrupted suites. `RLock` only helps when the *same* thread owns it. Also, if a signal interrupts the main thread inside a buffered stream operation, reentering that stream can raise a reentrant-I/O error. Use a signal path that does not wait on worker-held locks or reenter buffered I/O. **fix_induced: yes**

- **High — process creation and registration have a signal race.** [check-selftest-counts.py:485](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/selftest-stream-802/scripts/check-selftest-counts.py:485) starts a new session before adding its process to `_LIVE`. A signal in that gap names the suite from `_RUNNING`, but the handler exits without killing its group. Coordinate launch and interrupt handling so every launched group is accounted for before the handler can exit. **fix_induced: yes**

- **High — the handler can kill a reused process group.** [check-selftest-counts.py:491](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/selftest-stream-802/scripts/check-selftest-counts.py:491) can reap the leader in `communicate()` before [removing it from `_LIVE`](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/selftest-stream-802/scripts/check-selftest-counts.py:495). If the PID/group ID is reused in that interval, [the handler’s `killpg`](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/selftest-stream-802/scripts/check-selftest-counts.py:616) can kill an unrelated group. `start_new_session=True` prevents targeting the collector’s own group at launch, but does not protect a reaped ID from reuse. Keep the leader unreaped until it is no longer eligible for handler cleanup, with synchronization covering that transition. **fix_induced: yes**

- **Low — the tests still depend on timing.** [check-selftest-counts.py:1240](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/selftest-stream-802/scripts/check-selftest-counts.py:1240) retains the real 0.5-second timeout; the CM1 case waits one second, and the signal test polls for startup and reaping. Bounds can produce failures under extreme scheduling delay. The signal test does use a real SIGTERM, but sends it to its isolated collector only after its fixture writes a PID; an unrelated ambient signal could still affect the result. **fix_induced: no**

**Other review results.** CPython dispatches Python signal handlers on the main thread, including while it waits for pool results. `--jobs 1` still uses a one-worker pool, so it follows that same path; neither signal is handled correctly in all interleavings because of the findings above. Within one normal run, XM1’s membership check and write share the finish lock: a callback cannot write after `run_suites` returns, and a callback that acquires the lock while its suite remains registered writes its notice. CM1’s timer is created and started in the worker. The final `report()` and uninterrupted exit-code logic are unchanged. The direct CI invocation treats nonzero as failure; the search of `scripts/` and `.github/` found no consumer interpreting this command’s rc 2 as a different result.

The XM1 and “handler names no suite” mutations were applied separately in a temporary copy. Each returned rc 1 with **only its named case failing** (73/74); the scratch copy was removed.

| Requested check | rc |
|---|---:|
| `check-selftest-counts.py --self-test` | 0 — 74/74 |
| `check-selftest-counts.py --only scripts/check-selftest-counts.py` | 0 |
| `check-plan-code.py --self-test` | 0 — 508/508 |
| `check-fixture-variation.py` | 0 |
| `check-sweep-growth.py` | 0 |

**NOT RUN:** A real CI step-cap kill, Linux-specific verification, and the other four new mutations. The lock and process-lifecycle races are conclusions from the code interleavings, not reproduced signal-race tests. The worktree remains unchanged.

## Loosening answers
LOOSENING-CHECK 1b0ee63dc27e: not a loosening
VERDICT: NOT CONVERGED
