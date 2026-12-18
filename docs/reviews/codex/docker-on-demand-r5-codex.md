<!-- codex-review: model=gpt-6.1-terra -->

## Findings

- **R5-1 — BLOCKER** — [scripts/with-db.py:242](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/docker-on-demand/scripts/with-db.py:242). **Caused by this fold: no**; the fold leaves part of R4-1 unresolved. A TERM or HUP delivered after the hold handler is installed but before `Popen` returns is deferred while `starting` is empty. It is never forwarded after the child becomes available, so a stalled start can still hold the lock indefinitely. I ran an isolated reproduction that raised SIGTERM inside a patched `Popen` before it returned a fake two-second sleeping child; `ensure_up` waited the full 2.05 seconds. **Fix:** after `Popen` returns, forward any pending TERM/HUP to the child before waiting, handling a child that has already exited.

- **R5-2 — MAJOR** — [scripts/with-db.py:240](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/docker-on-demand/scripts/with-db.py:240). **Caused by this fold: no**; the hold already replaced ignored handlers, but the fold now forwards the captured HUP to start. Under nohup, a HUP can therefore kill start even though it was inherited as ignored. I ran an isolated reproduction with SIGHUP set to `SIG_IGN`, a fake three-second start, and HUP delivered during the wait: start ended in 0.31 seconds and `ensure_up` returned 2. **Fix:** preserve inherited `SIG_IGN` when installing the hold, as `_trap` does.

The required fake-backed self-test passed **30/30**. Case 28 exercises a signal after start is running; it does not cover the `Popen` window. After a killed start, the wrapper inspects and marks an observable running database instance before reraising the held signal; an unobservable partial start remains subject to the documented cleanup bound.

VERDICT: NOT CONVERGED
