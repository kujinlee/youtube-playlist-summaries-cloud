# Land the new pre-push check (backlog #790) with one known gap, or fix the gap first?
The new check stops a push when a mutation test no longer points at real code. The last review found one unusual command that gets past it: pushing from a nested copy of the repository with a relative `--work-tree=..`. CI runs the same check on every pull request and would still catch it. Review rounds are used up, so the rule holds the pull request for your answer.

**Decide:** whether backlog #790 lands with this gap
- Land it as it is, with the gap filed in the backlog [recommended]
- Fix the gap first (two lines, plus a test), and allow one more review round past the cap

## Answer
The owner chose to land it as it is, with the gap filed in the backlog (selection card, 2026-12-10).
