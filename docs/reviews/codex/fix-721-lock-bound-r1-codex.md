<!-- codex-review: model=gpt-6.1-terra -->

**LOW — SIGALRM can interrupt the new T11 bound’s cleanup** at [scripts/ci-capacity.py:3403](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/fix-721-lock-bound/scripts/ci-capacity.py:3403). If the alarm arrives after `fn()` returns but before the timer is disabled, `_Unbounded` escapes from `finally`, leaving the helper’s handler installed and failing the part instead of recording row 34. An existing outer timer would also fail to be restored. This race existed in row 26’s prior local helper; the commit extends it to T11.

A Python trace that pauses at line 3403 until the real timer rings produced:

```text
finally alarm: _Unbounded handler restored: False
```

Ordinary exception cleanup restored the handler and cleared the timer: `exception cleanup: True (0.0, 0.0)`.

The requested mutant outcome held in this run:

- `python3 scripts/ci-capacity.py --self-test`, bounded by a Python subprocess timeout: exit 0 in 69.8 s. Last line: `775/775 self-test cases passed`.
- On a `git archive HEAD` copy outside the worktree, applying the manifest’s single `LOCK_NB` edit and running the same command with a 220 s bound: exit 1 in 94.8 s; last line `771/775 self-test cases passed`. The harness’s `parse_fail_names` included the manifest’s exact T4 row 17 expected name, plus T11 row 34, T5 row 26, and its control.
- A recursive JSON manifest audit counted **371** `scripts/ci-capacity.py` edit anchors; all occurred exactly once.
- The clean suite passed row 26’s outer-timer case and control. A worker-thread probe returned `(True, 42)`, consistent with the prior unbounded off-main-thread behavior. Normal self-test parts run in child processes on their main threads; the parent’s threads pump output.
- Inspection found the other same-process held-lock case at row 26 now uses the helper. Row 17’s child acquisition has a subprocess timeout.

## Loosening answers
LOOSENING-CHECK 25f6a3b99e17: not a loosening
LOOSENING-CHECK f71a9a650ea9: not a loosening
LOOSENING-CHECK d7a26cc0d536: not a loosening
LOOSENING-CHECK 524231e18b07: not a loosening
LOOSENING-CHECK 515a1d2d3996: not a loosening
LOOSENING-CHECK a1eed2de18e0: not a loosening
LOOSENING-CHECK 20bca5527f13: not a loosening
LOOSENING-CHECK b1cfd10161e2: not a loosening
LOOSENING-CHECK 1502670b3b3b: not a loosening
LOOSENING-CHECK 25ea218f7e90: not a loosening
VERDICT: CONVERGED
