<!-- codex-review: model=gpt-6.1-terra effort=high -->

**CX4-1 — MINOR — conflicting instructions for long jobs.** Claim F says the revised dispatched-work rules contradict no other repository text. The active agent-brief instruction in [a-waiting-line-must-measure-age.md](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/w4-t13-and-defects/docs/memory/a-waiting-line-must-measure-age.md:14) still says to run a long job in the foreground, while [process-checklists.md](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/w4-t13-and-defects/docs/process-checklists.md:213) now says a job longer than about 270 seconds writes to a log and is polled.

In the scratch copy, after adding a scratch marker, I ran:

```text
$ rg -n 'run it in the FOREGROUND|longer one writes to a log file' docs/memory/a-waiting-line-must-measure-age.md docs/process-checklists.md
docs/memory/a-waiting-line-must-measure-age.md:14: … run it in the FOREGROUND with a bounded timeout …
docs/process-checklists.md:213: … a longer one writes to a log file, and foreground calls under 270 s each poll it …
```

Smallest fix: update the memory instruction and its description to specify background execution with bounded foreground polling for long jobs. `docs/memory/concurrent-agents-go-wrong.md:21` also says “long jobs foreground” and needs the same correction.

## Held

- **C, partial:** In the scratch clone, the three `_self_test_composed_here` checks returned `[True, True, True]`. Changing the in-process return status in memory produced `[False, True, True]`. That establishes detection of the status fault tried.
- **D, partial:** In scratch, `python3 scripts/sweep-costs.py --fit` printed `FITS` for both schedules. In the scratch clone, `python3 scripts/check-sweep-growth.py` printed `OK — covered by the allowance.`
- **E, partial:** The suites printed `56/56` for `suite_parts.py`, `112/112` for `mkt_isolate.py`, and `114/114` for `pre-ci-gates.py`, matching their docstrings.
- The scratch directory was deleted. The repository was not changed.

## Not checked

- **A:** The complete comparison of every merge against both parents was not completed.
- **B:** The cross-parent interactions were not exercised comprehensively.
- **C:** Output, stderr, refusal-name and git-cache mutations, and independence from platform, temporary directory and load, remain unverified.
- **D:** The source figures behind both estimates were not independently verified.
- **E:** The `goal-tree.py`, `session-state.py` and `ci-capacity.py` suite counts were not run.
- **F:** The repository-wide search was not completed.
- **G:** The flagged paths were not each compared and exercised against master. No `not a loosening` answers are asserted without that evidence. The merge remains on hold.

## Loosening answers

VERDICT: NOT CONVERGED
