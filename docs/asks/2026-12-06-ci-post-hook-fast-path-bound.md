# Merge the CI capacity post hook (PR #714) as built, with one harmless `dirname` call accepted?
The redesign of the post hook (backlog #811 S1b Task 11) passed its review with only three LOW findings, but one
of them, a `dirname` call in the wrapper that is older than the redesign and only finds the script's own folder,
matches the letter of a stop condition the architecture review wrote, which hands this choice to you.

**Decide:** what to do with PR #714
- Accept the bound and merge as built; the `dirname` call is filed as backlog #857 and replaced later by a shell builtin [recommended]
- Remove the fast path altogether (the review's candidate B): no shell decision at all, but about 0.38 s on every Bash call

## Answer
The owner chose the recommended option: accept the bound and merge as built; the `dirname` call stays filed as backlog #857 (selection card, 2026-12-07 07:13).
