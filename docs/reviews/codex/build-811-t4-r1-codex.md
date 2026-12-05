<!-- codex-review: model=gpt-6.1-terra -->

- **BLOCKER — exceptions escape instead of CANNOT RUN:** [scripts/ci-capacity.py:1900](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/review-811-t4-cx/scripts/ci-capacity.py:1900). In a temporary Git repository, I created a regular file at `.git/concurrency` and ran `--ask pr-create --branch a`. The command raised `FileExistsError`, printed a traceback, and returned **rc 1**, with no CANNOT RUN message. Other filesystem operations, including opening the lock and saving the reservation, also lack a general exception boundary. Convert filesystem failures to `CannotRun` and add a final exception handler for command modes that reports CANNOT RUN and returns rc 2; preserve the specified override behavior.

- **Medium — repair can destroy an earlier archive:** [scripts/ci-capacity.py:2121](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/review-811-t4-cx/scripts/ci-capacity.py:2121). Two repairs with the same integer timestamp both returned rc 0 and named `ci-reservations.json.corrupt-12345`. The second replaced the first archive: after repairing files containing `first` and `second`, the archive contained only `second`. Choose a unique archive name without replacing an existing file.

- **Medium — the process coverage does not establish atomicity for the hook path:** [scripts/ci-capacity.py:2045](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/review-811-t4-cx/scripts/ci-capacity.py:2045). The real-process race exercises `--ask`; row 14 exercises `reserve_command` with an injected runner in one process. A race introduced specifically between the hook path’s preliminary classification and its locked decision could therefore pass the real-process race. Add a two-process hook-path race with a shared lock and controlled fake GitHub responses. The chained-push row does test sibling accounting, but does not cover the planned single command with two push refspecs.

The three scratch-copy mutations were all **red**: removing `flock` failed rows 3 and 17; excluding live reservations failed row 2 and others; excluding provisional reservations failed row 22. With `flock` removed, row 17 returned rc 0 instead of rc 2, so its `LOCK_DEADLINE_S + 20` bound detects that mutation. The new manifest edits target production code; I did not establish equivalence or non-equivalence for every mutation.

| Command | rc |
|---|---:|
| `python3 scripts/ci-capacity.py --self-test` | 0 |
| `python3 scripts/check-plan-code.py --self-test` | 0 |

**NOT RUN:** Exhaustive mutation testing and independent reproductions for every listed lock, clock, and filesystem scenario.

## Loosening answers
LOOSENING-CHECK 810275758ee2: not a loosening
VERDICT: NOT CONVERGED
