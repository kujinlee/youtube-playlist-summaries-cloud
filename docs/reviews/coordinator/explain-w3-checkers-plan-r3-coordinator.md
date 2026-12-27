# Explain wave 3 checkers plan: round 3 ruling (coordinator)

```yaml
round: 3
fixes_nontrivial: true
subject: explain-w3-checkers-plan
halves:
  codex: ran
  claude: alternation
findings:
  - id: CX-1
    severity: Major
    aim: deliverable
    fix_induced: true
    component: parallel tasks' shared values
    disposition: fixed
    summary: "the general merge instruction gives every task two ids and cut N, while Task 2 has three ids and cut L"
  - id: CX-2
    severity: Major
    aim: deliverable
    fix_induced: false
    component: cut L
    disposition: fixed
    summary: "a run that finds faults with no goal tree does not say the goal-tree names were not checked"
```

REVIEW GAP: claude — alternation

**Thrashing? Yes, in one passage.** Round 2's CX-1 was caused by round 1's correction and round 3's CX-1 by round 2's,
both in the plan's paragraph on tasks built side by side. So the design review ran:
`docs/reviews/architecture-review-2026-12-27-wave-3-checkers-parallel-merge.md`. A new agent wrote it and the
restructure: the paragraph names no id, count or cut, and each task's own Register step says what it moves. It also found
two steps that were untrue when another task had merged first, and one wrong merge that no check would have caught; Task
6's case A8 now catches that one.

**CX-2** was in the plan from the start. The faulting run now says so too (cases L9 and L10). The spec is unchanged.

**Checked by the coordinator:** the passage, the four Register steps and the rule of cut L, read against the scripts.
**Run after the corrections:** the document checks and the anchors check, with the edits staged. Not run: a merge of two
branches; nothing of the plan is built.
