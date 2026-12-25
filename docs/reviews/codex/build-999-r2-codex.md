<!-- codex-review: model=gpt-6.1-terra -->

## Findings

**CX2-1 — MAJOR — [goal-tree.py:2935](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/build-999-plan-progress/scripts/goal-tree.py:2935)**

With `docs/superpowers/plans/p.md` declaring `<!-- lands-as: alpha one -->`, and `docs/superpowers/plans/archive/q.md` declaring `<!-- lands-as: alpha one beta -->`, the subject `Alpha one beta Task 2 (#10)` credits Task 2 to `p.md`. The overlap scan uses `glob("*.md")` and never reads the archived plan. The shorter phrase should be NOT READ because the subject cannot distinguish the two declarations. The round 1 fold introduced the overlap check but left this case uncovered. Search the applicable plan directories recursively, including archived plans, and add an end-to-end case.

**CX2-2 — MAJOR — [goal-tree.py:2883](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/build-999-plan-progress/scripts/goal-tree.py:2883)**

For `Alpha one Task 1 and 2 tests (#10)`, `tasks_named(..., "alpha one")` returns `["1", "2"]`, crediting Task 2 even though the subject names two tests. For `Alpha one Task 1 and 2026-12-23 (#10)`, it returns `["1", "23"]`, crediting the day of the date as a task. The round 1 fold caused these examples by adding or widening separators. The new tests explicitly pin the first kind of false credit as a bound, but it conflicts with reporting tasks the subject names. Parse ambiguous trailing numbers conservatively and add cases for counts and dates.

## Held

The moved task-heading regex is textually identical to the prior regex; the checkout contains 112 top-level committed plan files. Unclosed tilde, long-backtick and indented-backtick fences in focused probes did not declare their enclosed marker.

In a temporary copy, the `gen-work-lines`, `begin-plan`, `check-plan-task-order`, `check-plan-progress`, and `backfill-work-lines` self-tests passed, as did `check-plan-code.py --anchors .`. The goal-tree suite stopped early with `FileNotFoundError` in the reduced copy. **This review did NOT run the complete suites.** It also did not establish the claimed 14-of-18 result, verify all surfaces against the same real plan, or independently validate the shipping and backlog-holder pin reasons.

## Loosening answers
LOOSENING-CHECK e7afe24ee241: not a loosening
LOOSENING-CHECK 48bac9ada42e: not a loosening
LOOSENING-CHECK 45cea1cdaaf2: not a loosening

VERDICT: NOT CONVERGED
