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
  - {id: CX2-1, severity: Major, aim: deliverable, fix_induced: false, component: plan-landed, disposition: fixed, summary: "the overlap check does not read plans in a subdirectory, so an archived plan's longer phrase is credited to the shorter one"}
  - {id: CX2-2, severity: Major, aim: deliverable, fix_induced: false, component: plan-landed, disposition: fixed, summary: "a count or a date after a task number is credited as a task"}
```

The fold rewrote each disposition from `filed` (open) to `fixed`; the evidence is the table at the end.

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

## What the fold changed

Each row was run on the reviewed code and on the fold's, in a throwaway repository, through `goal-tree.py --landed <plan>`;
both columns are the printed clause and the exit code. The plan there has three tasks and declares `alpha one`. The control
(one merge, `Alpha one Task 1`) printed `1 of 3`, exit 0, before and after.

| Finding | Before | After |
|---|---|---|
| CX2-1, a committed plan in `archive/` declares `alpha one beta` | that plan's Task 2 credited: `2 of 3`, exit 0 | NOT READ, naming both phrases and `archive/q.md`, exit 2 |
| CX2-1, the same in a subdirectory of `.claude/plans/` | `1 of 3`, exit 0, for a merge of the other plan | NOT READ, naming `old/q.md`, exit 2 |
| CX2-1 control, the nested plan declares `gamma two` | `1 of 3`, exit 0 | the same |
| CX2-2, `Task 1 and 2 tests` | `2 of 3` | `1 of 3` |
| CX2-2, `Task 1 and 2026-12-23`, and the same after `Tasks` | `1 of 3`, also named 23 | `1 of 3`, nothing else named |
| CX2-2, `Task 2026-12-23` | `0 of 3`, also named 23 | `0 of 3`, nothing else named |
| CX2-2 control, `Tasks 1 and 2` | `2 of 3`, exit 0 | the same |

**No rightful match is lost.** Every one of the 1,992 subjects on `origin/master` was run through `tasks_named`'s list
reading before and after: 112 name a task and no subject's ids differ. The wave-2 plan still reads 14 of 18.

**One existing case was written to the old rule.** The round 1 CL-2 case expected `Task 5, 3 fixes` to name 5 and 3, and
`Task 5 + 2 tests` to name 5 and 2. Both subjects moved to a new case that expects 5 (the second as `Task 7 + 2 tests`,
7), and the CL-2 case pins the bound with `Tasks 1, 2 and 3 fixes` instead.

**Bounds the fold states.** A date without its year (`Tasks 12-23`) is still read as a range. A plan under a directory that
cannot be listed, or that a symlink stands for, is not asked.
