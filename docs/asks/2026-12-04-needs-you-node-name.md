# Keep `needs-you` as the new name of the old dashboard node, now that review found the word already means two other things?
You answered Q5 of the comprehensibility-suite spec (backlog #384) with A: rename the node `dashboard-decisions` to `needs-you`. The spec's first review (round 1, finding M5, `docs/reviews/claude/comp-suite-spec-r1-claude.md`) found something you were not shown: `needs-you` is already one of the four values of the status facet, part of the document state "current/needs-you", and the name of the skill that writes asks. A phrase like "the needs-you rows" would then read two ways, and no check catches the clash. The work continues on A in the meantime; the answer changes only a name.

**Decide:** what the node formerly called `dashboard-decisions` is named
- Keep `needs-you`, and write every status use as `status: needs-you` so the two cannot be confused [recommended]
- Rename it `owner-decisions`
- Keep the old name `dashboard-decisions`

## Answer
The owner chose the recommended option: keep `needs-you`, and write every status use as `status: needs-you` so the two cannot be confused (in chat, 2026-12-06 10:42, read from the goal-tree page's NEEDS YOU list).
