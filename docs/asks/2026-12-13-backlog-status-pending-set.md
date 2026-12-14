# May the backlog status change leave the rows you have not answered on today's reading until you answer them?
Backlog #471 gives every backlog row one of four status words. A rule settles about 820 of 910 rows; the other ~90 are
yours to decide. Three review rounds failed because the plan needed ALL your answers valid at one commit while the
backlog keeps changing (73 of the last 79 master commits touched it). The architecture review
(`docs/reviews/coordinator/architecture-review-2026-12-13-backlog-status-migration.md`) proposes: the rule words the
rows it settles; your ~90 go on a committed "pending" list, read the way they are read today until you answer them —
any subset, any time, after the code lands. Every other row, and every new row, must carry one of the four words. The
spec says you decide "at row 2's build" and that "after migration the parser refuses any first word outside the four";
this reading applies that refusal to every row outside the pending list, and the list only shrinks. Not urgent: the
plan rewrite and its review go ahead now; this is needed before that code merges.

**Decide:** how your answers are taken
- A pending list you answer at your own pace, after the code lands (the review's design) [recommended]
- One full list answered at a single commit, asked again in full whenever the list changes (about 0.8 changes a day, measured over 14 days)

## Answer
A — the pending list: the rule words the rows it settles, and the rows it cannot settle stay on a committed pending list, read as today until the owner answers them, any subset at any time, after the code lands. The list only shrinks; every other row and every new row carries one of the four words. (Owner in chat, 2026-12-14 09:10: "go A".)
