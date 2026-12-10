<!-- codex-review: model=gpt-6.1-terra -->

X1-M1 — **MEDIUM; BLOCKER no; caused by this branch yes.** [scripts/check-selftest-counts.py:627](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/fix-802-hung-suite-name/scripts/check-selftest-counts.py:627)

A job that raises `SystemExit` escapes the `except Exception` handler and skips `done.set()`. I ran `run_suites(['x'], job, 1)` with a job raising `SystemExit` and a 0.05-second heartbeat: after the exception was caught by the caller, the thread count remained at 2 instead of 1 and the orphan printed repeated `still running:` lines. With a deliberately blocked stderr writer, I also observed `run_suites` return while its heartbeat was still writing, so even normal cleanup does not ensure the thread has ended before a later case begins.

Put shutdown in a `finally` and join the heartbeat thread before returning or propagating an exception. Commit `3a1aac50` has no heartbeat thread and does not exhibit either leak.

X1-L1 — **LOW; BLOCKER no; caused by this branch yes.** [scripts/check-selftest-counts.py:607](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/fix-802-hung-suite-name/scripts/check-selftest-counts.py:607)

I ran `run_suites(['x', 'x'], lambda _: time.sleep(.08), 2)`. Both jobs completed normally, but the second deletion of `started['x']` raised `KeyError`; the returned results were two `cannot` verdicts. The public CLI selects unique suite names, so this reproduces an internal API regression rather than a demonstrated CI failure. Commit `3a1aac50` returns two successful results for this input. Key in-flight entries by unique submission identity, or reject duplicate names explicitly before starting work.

**Commands run**

- `git diff --stat`, the script diff, targeted `rg` and `sed` reads, and `git diff` for the flagged files: inspected the change, backlog row, CI step, consumers and mutation entries. The flagged files have no changes in this diff.
- `python3 scripts/check-selftest-counts.py --self-test`: passed, 82/82.
- Inline Python calling `run_suites` with a `SystemExit` job and shortened heartbeat: reproduced the surviving thread and repeated empty heartbeats.
- Inline Python calling `run_suites` with duplicate names: reproduced two `cannot` results from `KeyError`.
- Inline Python with a blocked stderr writer: observed the heartbeat writer still blocked after `run_suites` returned.
- `python3 scripts/check-selftest-counts.py --only check-selftest-counts.py --jobs 1`: passed, one pinned suite verified.
- `git status --short`: no tracked changes reported.

The self-test exercises a combined log and SIGKILL with one worker. I did not independently exercise SIGTERM or a killed multi-worker run, so those cases are not established by this review.

## Loosening answers
LOOSENING-CHECK cc3623cd6002: not a loosening
LOOSENING-CHECK afcccd35f3e6: not a loosening
LOOSENING-CHECK 8a4cbddad280: not a loosening
LOOSENING-CHECK 91913fc74d7f: not a loosening
LOOSENING-CHECK 152e34d9cb4c: not a loosening
LOOSENING-CHECK 7d578f65c6d6: not a loosening
LOOSENING-CHECK 1ed337ceb1c7: not a loosening
LOOSENING-CHECK ef4daaad40a7: not a loosening
LOOSENING-CHECK d4e0ae461ea4: not a loosening
LOOSENING-CHECK b1f809157b33: not a loosening
LOOSENING-CHECK 2ec1bbb14bee: not a loosening
LOOSENING-CHECK 2f311d3fb2a0: not a loosening
LOOSENING-CHECK cb8bb9964f53: not a loosening
LOOSENING-CHECK e2f0f7d1def4: not a loosening
LOOSENING-CHECK 0ff156a500b8: not a loosening
LOOSENING-CHECK 899d06733e93: not a loosening
LOOSENING-CHECK 81f8151941a8: not a loosening
LOOSENING-CHECK a23bc952b45b: not a loosening
LOOSENING-CHECK a14a3544f184: not a loosening
LOOSENING-CHECK 0b68adfd823a: not a loosening
LOOSENING-CHECK dda7b5238d9f: not a loosening
LOOSENING-CHECK c8963d93078b: not a loosening
VERDICT: NOT CONVERGED
