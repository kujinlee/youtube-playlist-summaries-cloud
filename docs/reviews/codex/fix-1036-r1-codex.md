<!-- codex-review: model=gpt-6.1-terra -->

## Findings

**CX-1 — MINOR — [scripts/goal-tree.py:2892](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/fix-1036-one-pass-reader/scripts/goal-tree.py:2892)**  
Input: `alpha Task 5e\u0301`, with phrase `alpha`. The reader returns `["5e"]`, cutting the combining accent off the decomposed `é`. The equivalent precomposed input `alpha Task 5é` returns `[]`. The reader should treat the combining mark as part of the word and return `[]` for both forms. The property oracle also accepts the partial result because its `isalnum()` boundary excludes combining marks, and the generated subjects contain no combining marks. Handle Unicode combining marks at the boundary and add both forms to the property cases. No subject on `origin/master` showed this shape.

**CX-2 — MINOR — [scripts/goal-tree.py:11235](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/fix-1036-one-pass-reader/scripts/goal-tree.py:11235)**  
Input: `alpha Tasks 1—3`, with phrase `alpha`. The current reader correctly returns `["1"]`. In an in-memory mutation that adds an em dash to `TASK_JOIN`, it returns `["1", "3"]`, yet every `_plan_landed_cases` case still passes. The generated property case does not catch the extra ID because `3` is a whole word; the generated separators also omit the em dash. Add an explicit unsupported-separator case that expects the reader to stop. No subject on `origin/master` showed this shape.

## Held

- The self-test passed **1071/1071**; all mutation anchors resolved.
- The old and new readers agreed across all **1,992** current `origin/master` subjects. The tested 100,000-character inputs completed in under 0.03 seconds.
- The unreadable-high-end and overlong-high-end results matched the stated choices. The distinction remains a deliberate grammar boundary.
- I tested the em-dash mutation against `_plan_landed_cases`; I did not independently run all 17 added and eight rebound mutations or establish whether the two retired mutations lose coverage.

## Loosening answers
LOOSENING-CHECK e7afe24ee241: not a loosening
LOOSENING-CHECK 48bac9ada42e: not a loosening
LOOSENING-CHECK 45cea1cdaaf2: not a loosening
VERDICT: NOT CONVERGED
