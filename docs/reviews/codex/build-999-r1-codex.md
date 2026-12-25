<!-- codex-review: model=gpt-6.1-terra -->

## Findings

**CX-1 — MAJOR — [scripts/goal-tree.py:2997](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/build-999-plan-progress/scripts/goal-tree.py:2997)**

Exact input: a depth-1 clone whose history has `alpha Task 1 (#1)` followed by `unrelated (#2)`, and a plan containing `<!-- lands-as: alpha -->` and `### Task 1: x`.

`--landed` prints `tasks named in merged subjects 0 of 1 (not named: 1)`, although the hidden parent names Task 1. The reader should report that the merged history is incomplete, not give a count as if it searched the history. Probe for shallow history and return `NOT READ` when it can hide relevant subjects. The separate 500-commit limit also needs an explicit incomplete-history treatment.

**CX-2 — MAJOR — [scripts/goal-tree.py:2897](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/build-999-plan-progress/scripts/goal-tree.py:2897)**

Exact input: a plan declares `<!-- lands-as: alpha -->` and `### Task 1: x`; the merged subject is `alpha beta Task 1 (#3)`, where `alpha beta` is another plan’s phrase.

`--landed` credits Task 1 to the `alpha` plan. Word boundaries prevent `alpha` matching inside a word, but do not distinguish a phrase from a longer phrase beginning with it. The result should not attribute another plan’s subject to this plan. Define an unambiguous subject delimiter or detect overlapping declared phrases and report the ambiguity rather than counting it.

**CX-3 — MAJOR — [scripts/gen-work-lines.py:98](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/build-999-plan-progress/scripts/gen-work-lines.py:98)**

Exact input:

````markdown
```html
<!-- lands-as: alpha -->
```
### Task 1: x
````

With a matching merged subject, `--landed` reports `1 of 1`. The marker is an example inside a code fence, not a declaration. A plan with no active declaration should say `NOT DECLARED`. Parse declarations outside fenced code and enclosing comments, and test that behavior through `--landed`.

**CX-4 — MINOR — [scripts/gen-work-lines.py:113](/Users/kujinlee/code/agentic-ai-docs/youtube-playlist-summaries-cloud/.claude/worktrees/build-999-plan-progress/scripts/gen-work-lines.py:113)**

Exact input:

```markdown
<!-- lands-as: absent -->
<!-- lands-as: alpha -->
### Task 1: x
```

Even with a matching `alpha Task 1 (#3)` subject, `--landed` silently chooses the first declaration and reports `0 of 1`. Repeated declarations should be rejected or reported as ambiguous, rather than producing a count from an arbitrary declaration. Apply the same validation to repeated `tasks-from:` markers.

## Held

The five script self-test suites passed in a temporary copy: 54, 151, 269, 73, and 1047 cases respectively. The anchor check passed for 122 manifests and 9,913 entries. A missing `tasks-from:` target reported `NOT READ` and exited 2. A revert subject was reported as *named*, consistent with the stated evidence-only contract.

The findings above mean the review did not establish the claimed reliability of the derived counts across all requested cases.

## Loosening answers
LOOSENING-CHECK e7afe24ee241: not a loosening
LOOSENING-CHECK 48bac9ada42e: not a loosening
LOOSENING-CHECK 45cea1cdaaf2: not a loosening
VERDICT: NOT CONVERGED
