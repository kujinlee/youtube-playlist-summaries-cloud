# goal-tree-true-status-s2-t7 — round 4 coordinator (the round cap, after the Phase 6 redesign)

Reviewed head: d7f772ef5555820acfe862e5376e04c8617676d5 (redesign build 45e8246d4 + the plan fold f2ce476bc + the round-4 decision-log row).
Half run: Codex, `docs/reviews/codex/goal-tree-true-status-s2-t7-r4-codex.md`: **CONVERGED** (2 MEDIUM, 1 LOW, no BLOCKER).

REVIEW GAP: claude — alternation (round 3 was the Claude half).

## Disposition

Round 4 is the round cap (`docs/review-method.md` §0 Q4c): a finding is FILED unless it passes all three BLOCKER tests.
The reviewer states that none is a false green in the code as merged.

| Finding | Disposition |
|---|---|
| CX-1 MEDIUM: the seal depends on `collect` keeping a single return, and nothing enforces it | **FILED** backlog #1020 (1). The plan's row 3 now states the bound. |
| CX-2 MEDIUM: the `bucket()` differential derives 4 leaf states, not all 10 | **FILED** backlog #1020 (2) |
| CX-3 LOW: the plan's row 3 did not say `SEAL_KEY` is excluded from 3a and covered by its own case | **Folded** into the plan text in this commit. It is editorial and touches no code. |

## Against the redesign's stop condition

Codex exercised the write forms the round-3 AST walk missed: `setdefault`, a helper, `update`, with-as and comprehension
targets, and a tuple alias. Each was detected. A live-only mark that reached the seal was reported. `observed_marks` has no
recognised-form special case, and the seal is the only production hook added. The self-test passes 969/969 in the checkout
and in a copy with no `.git`. Seven new mutations went red on their named cases.

**The redesign holds, and Task 7's review loop ends here.** Next: Task 8, the behind-master line. Per the plan fold, it
adds an `UNREAD_AUDIT` row and a `MARK_WORLDS` world for `behind_error`.
