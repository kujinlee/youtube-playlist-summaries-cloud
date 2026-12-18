# May the status ask's apply write the good rows while it holds back a bad one?
On master, one unreadable answer in an ask made the apply step write nothing at all. Pull request PR #769 changes that: a row whose latest answer cannot be read is held back and named, every other answered row is written, and the step still exits with an error. The merge gate counts this as loosening a check, so it is your call.

Why the change: asks can only be added to, never edited, so a whole-ask refusal could never be cleared — one typo would block that ask forever. Held back per row, one more valid line for that row clears it. The same pull request also accepts a row's status and its Item on separate lines, answers given over several visits, and a later answer replacing an earlier one; master refused all of these. Codex round 7 confirmed the behaviour (`docs/reviews/codex/status-s2a-ask-r7-codex.md`).

**Decide:** whether PR #769 may merge with apply holding back only the bad rows
- Merge it: hold back only the bad rows, write the rest, exit with an error [recommended]
- Do not merge: send it back so apply refuses the whole ask again, which also means redesigning the ask page so a mistake can be cleared

## Answer
The owner chose "Merge it: hold back only the bad rows, write the rest, exit with an error" (the recommended option), in the goal-tree page Ask tray, 2026-12-18 06:34 PST.
