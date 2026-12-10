<!-- codex-review: model=gpt-6.1-terra -->

**X1-M1 — Medium; BLOCKER: no; caused by branch: yes.** [check-stalled-work.py:1439](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/fix-840-stalled-lows/scripts/check-stalled-work.py:1439)

With a fake `gh`, the status read returned run 1 as `in_progress`; the later recent read returned run 1 as `completed` and run 2 as `new_status`. At limit 1, the branch printed advice to keep run 1 and `gh run cancel 2`, although the later answer had already reported run 1 finished. `_union` keeps the status read’s copy, even when the recent read supplies a contradictory state. Commit `f80fc68e` produced no capacity fact for this exact input; it could nevertheless give stale advice when its status read itself was stale.

**Fix:** Reconcile contradictory duplicate states before giving cancellation advice, or withhold the cancellation command when the reads disagree. If matching the gate’s count is required, distinguish that count from the confidence needed to recommend which run to cancel.

**X1-L1 — Low; BLOCKER: no; caused by branch: yes.** [check-stalled-work.py:2405](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/fix-840-stalled-lows/scripts/check-stalled-work.py:2405)

The new #841 case checks only that the child wait has a non-`None` timeout. Changing `p.wait(timeout=1)` to `p.wait(timeout=999)` in the scratch copy still passed all 338 cases. Thus the case does not protect the claimed one-second bound. `f80fc68e` had no equivalent new case.

**Fix:** Assert the recorded child-wait timeout is at most one second, and add a controlled slow-wait probe if the elapsed-time guarantee also needs coverage.

### Commands run

- `git diff f80fc68e..3d26db44` and backlog/context reads: inspected the branch, rows 840–842, callers, union, and manifest.
- `python3 scripts/check-stalled-work.py --self-test`: **338/338 passed** on Python 3.14.4.
- `python3 scripts/prune-merged-worktrees.py --self-test`: **108/108 passed** on Python 3.14.4.
- Both commands with `python3.12`: **338/338 and 108/108 passed**, respectively.
- Direct `Budget.call` probes with one byte and 10 MB stdin against a sleeping child: both returned `CannotRun` at approximately 0.11 seconds for a 0.1-second budget. These probes did not establish the absence of every possible descriptor or zombie leak.
- Fake-`gh` status/recent probe in a throwaway repository: reproduced X1-M1. Other workflow filtering follows `ci-capacity`’s heavy-run predicate; duplicate IDs use its status-first union.
- Slow-recent `_collect` comparison: both revisions completed; the single measurements were too noisy to support a timing conclusion.
- Applied each of the four new manifest mutations in the scratch copy: **all four failed their named cases**. The additional `timeout=999` mutation passed, as described in X1-L1.
- Removed the single scratch copy. No tracked files were modified.

## Loosening answers
LOOSENING-CHECK c3facdd688b1: not a loosening
LOOSENING-CHECK 30f34806ee7f: not a loosening
LOOSENING-CHECK 5a3131553b32: not a loosening
LOOSENING-CHECK 6c547e42750f: not a loosening
VERDICT: NOT CONVERGED
