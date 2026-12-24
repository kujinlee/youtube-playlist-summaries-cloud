# Backlog #999, a plan's tasks named by merged subjects: round 2 ruling (coordinator)

Round 2 alternates, so only the Codex half ran, on head `5f51d982c`, scoped to the round 1 fold: NOT CONVERGED, two Majors.
Both were reproduced by the coordinator and both are accepted.

REVIEW GAP: claude — alternation

```yaml
round: 2
fixes_nontrivial: true
subject: build-999
halves:
  codex: ran
  claude: gap
findings:
  - {id: CX2-1, severity: Major, aim: deliverable, fix_induced: false, component: plan-landed, disposition: filed, summary: "the overlap check does not read plans in a subdirectory, so an archived plan's longer phrase is credited to the shorter one"}
  - {id: CX2-2, severity: Major, aim: deliverable, fix_induced: false, component: plan-landed, disposition: filed, summary: "a count or a date after a task number is credited as a task"}
```

`filed` here means open: the fold rewrites each to `fixed` with its evidence.

**Neither is fold-caused, though the review says so.** `tasks_named` at the round 1 head `ec3b7e8d6` was run beside the
current one on the review's own subjects: the answers are identical, `['1', '2']`, `['1', '23']` and `['2']`. The round 1
fold failed to cover them; it did not create them.

**What this half did not check.** It ran in a reduced copy, because the disk is nearly full, and the `goal-tree.py` suite
stopped there with `FileNotFoundError`. The coordinator ran that suite in the worktree on the same head: 1063/1063. The
review also did not check the 14 of 18, that every surface agrees on one plan, or the reasons for the shipping and backlog
pins. The coordinator reran the 14 of 18. The other two are round 3's to check.

Rulings the fold follows:

- **CX2-1:** read both plan directories recursively. No committed plan sits in a subdirectory today.
- **CX2-2:** a singular `Task` names ONE id; only the plural `Tasks` opens a list or a range. Measured over the 1,992
  subjects on master: 112 name a task, 19 of the lists hold more than one id, and all 19 say `Tasks`. No rightful match is
  lost. A date (`2026-12-23`) names nothing under either word. What stays a stated bound: `Tasks 1, 2 and 3 fixes`.

**Thrashing or prose floor?** Neither: no finding of round 1 or 2 was caused by a fold, and both need code.
