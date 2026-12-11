<!-- codex-review: model=gpt-6.1-terra -->

**X1-M1 — MEDIUM · BLOCKER: yes · Caused by this branch: yes**  
[scripts/goal-tree.py:3232](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/fix-816-902-goal-tree/scripts/goal-tree.py:3232)

A single thread declared under two goals is treated as two independent threads when deciding whether its PR runs. I parsed and derived a fixture with `PR #21` under goal `ga` without a wait and the **same thread** under goal `gb` waiting on `owner`. HEAD puts PR #21 under Running now and says nothing is owed; the wait declared on that thread is shown as though it belonged to a different thread. At `5ff9c7ac`, the same input puts PR #21 under Owed.

This is a false running status. Consolidate declarations of the same thread across goals, including their waits, before deciding whether a *different* thread runs the shared PR. Add a regression case for both declaration orders.

Commands run:

- `git diff --stat` and `git diff` against `5ff9c7ac..HEAD` — inspected the commit and changed tests.
- `python3 scripts/goal-tree.py --self-test` — **781/781 passed**.
- In-memory fixtures loaded from HEAD and `5ff9c7ac` — reproduced X1-M1; also exercised split PRs, identical wait reasons, unread NEEDS YOU groups, and HTML escaping.
- In-memory mutation runs for the 11 new manifest entries — each made its named case fail. An initial wrapper attempt failed at Python’s future-import check and was discarded; the corrected runs compiled the mutated source separately.
- `git diff --check 5ff9c7ac..HEAD` — passed.
- `git status --short` — clean.

## Loosening answers
LOOSENING-CHECK 899175edf2d9: not a loosening
VERDICT: NOT CONVERGED
