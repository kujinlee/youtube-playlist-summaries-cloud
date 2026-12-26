<!-- codex-review: model=gpt-6.1-terra effort=high -->

## Findings

**CX-1 — Low, pre-existing:** [ci-capacity.py:9932](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/suite-parts-823/scripts/ci-capacity.py:9932). A trailing `--part` is treated as a request for the whole suite. In the disposable copy, `SUITE_PARTS_CHILD=rubbish python3 scripts/ci-capacity.py --self-test --part` ran all 1122 cases and exited 0. The same argument parsing was present at `d486e17bf`. The smallest fix is to reject `--part` without a following value.

**CX-2 — Low, pre-existing:** [ci-capacity.py:9933](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/suite-parts-823/scripts/ci-capacity.py:9933). With a named part, a malformed `SUITE_PARTS_CHILD` produced a `ValueError` traceback before any case or suite summary; a stale descriptor produced `OSError: Bad file descriptor`. Both also occurred at `d486e17bf`. Catch and report failure to obtain the child handle as a named failure or cannot-run result.

The complete suite passed **1122/1122** in a tracked-tree copy; `suite_parts` passed **54/54**. All four individually applied mutations made their named cases fail. The fixture-isolation and mutation-anchor checks passed. With SIGCHLD ignored, `_cannot_run()` gave the same refusal inside and outside isolation. A whole run with `SUITE_PARTS_CHILD=rubbish` also passed 1122/1122.

The broader flagged-line review is **incomplete**: I compared the two hook lines below, but did not establish answers for the remaining IDs. They must remain on HOLD. No tracked files were changed.

## Loosening answers
LOOSENING-CHECK c648ae32c940: finding: the hook now permits implementation dispatch while the pending marker exists when the marker check reports FINISHED; master refused it while the marker existed
LOOSENING-CHECK 87d62672d29a: finding: the hook now permits implementation dispatch while the pending marker exists when the marker check reports FINISHED; master refused it while the marker existed
VERDICT: NOT CONVERGED
