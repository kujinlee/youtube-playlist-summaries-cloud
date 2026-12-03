<!-- codex-review: model=gpt-6.1-terra -->

**Finding — BLOCKER: a second signal can still nest before both dispositions change.** At [check-selftest-counts.py:734](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/selftest-stream-802/scripts/check-selftest-counts.py:734), Python can run another pending handler between bytecodes before the first `SIG_IGN` call, or between the two calls for the signal still handled. Closely timed signals make this reachable in practice, so the stated no-nesting property is false. **fix_induced: no**: nesting existed before `138f2be2`; this commit narrows the window. In this window the outer handler has not entered `_on_interrupt` or changed stderr’s mode, so the inner handler performs the cleanup and exits 2; the earlier non-blocking-fd leak is not reproduced by this particular interleaving.

A worker can start a suite after the handler begins, before the handler acquires `_LIFE_LOCK`. Such a child can inherit an ignored disposition. Under the stated lock bound, launch and registration complete before the handler takes the lock, and the handler kills that group with SIGKILL, whose behavior is unaffected by the inherited dispositions. Once the handler holds the lock, no further suite can launch. The existing lock-timeout exception remains.

The new case is deterministic for the dispositions it checks. Its `finally` restores `_on_interrupt` and both saved handlers when the call returns or raises, and restoration occurs before the assertion. It does not exercise the earlier nesting window. Applying the new mutation in memory produced the expected failure, 80/81.

| Command or check | rc | Result |
|---|---:|---|
| `python3 scripts/check-selftest-counts.py --self-test` | 0 | 81/81 passed |
| `python3 -c 'import json;json.load(open("scripts/mutations/check-selftest-counts.json"))'` | 0 | Valid JSON |
| Manifest anchor count | 0 | 53 entries; every anchor matched once |
| In-memory application of the new mutation and self-test | 1 | Expected case failed; 80/81 passed |
| Initial in-memory mutation attempt | 1 | Harness setup failed to import `fixture_git`; corrected in the run above |

**NOT RUN:** A timed real-signal reproduction of the narrow nesting window; Linux-specific execution; the full mutation runner.

## Loosening answers
LOOSENING-CHECK f5c4e4458301: not a loosening
LOOSENING-CHECK 3208318b8357: not a loosening
LOOSENING-CHECK b4150cf4ea2d: not a loosening
LOOSENING-CHECK 6414dce13074: not a loosening
LOOSENING-CHECK 1b0ee63dc27e: not a loosening
VERDICT: NOT CONVERGED
