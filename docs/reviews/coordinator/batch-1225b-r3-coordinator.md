# Batch of 12-25, the joined tree: round 3 ruling (coordinator)

```yaml
round: 3
fixes_nontrivial: false
subject: batch-1225b
halves:
  codex: ran
  claude: gap
findings:
  - id: CX-1
    severity: MINOR
    aim: deliverable
    fix_induced: false
    component: check-merge-ready.py
    disposition: declined
    summary: "two messages still send a hold verified false to the owner; same as round 2 CL-2"
  - id: CX-2
    severity: MINOR
    aim: deliverable
    fix_induced: false
    component: process-checklists.md
    disposition: declined
    summary: "the checklist still names the old place for a plan; same as round 2 CL-3"
```

REVIEW GAP: claude — alternation

**No code changes. Converged: both findings are the two that round 2 declined, and backlog #1081 holds the work.**

Round 3 planted a red case in four parts of the split `ci-capacity.py` suite and each full run failed, and it measured the pins that a join could
move: the script edges, the mutation manifests, the two holder inventories and the cost entries.

**The flagged lines it answers with "finding"** are of two kinds, both intended: the numbered scratch layout is exempt (approved by the owner on
2026-12-25, backlog #1051), and a `workflow_dispatch` condition is accepted where only `schedule` was (backlog #1070).

**Not shown by any round:** the dispatch and the fallback's token working on GitHub. The first night shows it.
