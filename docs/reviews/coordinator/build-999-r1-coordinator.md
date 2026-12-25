# Backlog #999, a plan's tasks named by merged subjects: round 1 ruling (coordinator)

Both halves ran on head `ec3b7e8d6`: Codex NOT CONVERGED (3 MAJOR, 1 MINOR), Claude NOT CONVERGED (1 MEDIUM, 5 LOW).
CX-1 and CL-1(a) are one defect, found by both. Every finding is accepted and fixed in the fold (table below).

```yaml
round: 1
fixes_nontrivial: true
subject: build-999
halves:
  codex: ran
  claude: ran
findings:
  - {id: CX-1, severity: Major, aim: deliverable, fix_induced: false, component: plan-landed, disposition: fixed, summary: "a shallow clone hides the merged subjects and the count reads 0 of N"}
  - {id: CX-2, severity: Major, aim: deliverable, fix_induced: false, component: plan-landed, disposition: fixed, summary: "a phrase that begins a longer phrase is credited with the other plan's task"}
  - {id: CX-3, severity: Major, aim: deliverable, fix_induced: false, component: plan-landed, disposition: fixed, summary: "a lands-as marker inside a code fence is read as a declaration"}
  - {id: CX-4, severity: Minor, aim: deliverable, fix_induced: false, component: plan-landed, disposition: fixed, summary: "repeated declarations silently use the first"}
  - {id: CL-1, severity: Medium, aim: deliverable, fix_induced: false, component: plan-landed, disposition: fixed, summary: "a shallow clone, and a phrase nothing carries, both print 0 of N with exit 0"}
  - {id: CL-2, severity: Low, aim: deliverable, fix_induced: false, component: plan-landed, disposition: fixed, summary: "a list written with a comma and and, or a plus, loses its tail"}
  - {id: CL-3, severity: Low, aim: deliverable, fix_induced: false, component: plan-landed, disposition: fixed, summary: "a tasks-from file with no phrase reads NOT DECLARED"}
  - {id: CL-4, severity: Low, aim: deliverable, fix_induced: false, component: plan-landed, disposition: fixed, summary: "a one-word phrase is refused by the tool and accepted from the file"}
  - {id: CL-5, severity: Low, aim: instrument, fix_induced: false, component: plan-landed, disposition: fixed, summary: "two refusals can be deleted with every case green"}
  - {id: CL-6, severity: Low, aim: deliverable, fix_induced: false, component: plan-landed, disposition: fixed, summary: "a revert counts as naming the task and the bounds do not say so"}
```

The fold rewrote each disposition from `filed` (open) to `fixed`; the evidence is the table at the end.

Rulings the fold follows:

- **CX-1, CL-1(a):** a shallow clone holding fewer than `MERGED_DEPTH` commits is NOT READ. When the log reaches that
  depth the clause names it, so a count never reads as a search of the whole history.
- **CL-1(b):** a phrase no subject carries says so beside the zero.
- **CX-2:** nothing but punctuation and spaces may stand between the phrase and `Task`, provided every subject on master
  that is rightly matched today still is. If one is not, keep the match and refuse overlapping declared phrases instead.
- **CX-3, CX-4:** a marker inside a code fence is not a declaration; two of the same marker are a reason, never a choice.
- **CL-2:** accept `, and`, `&` and `+`; state `to` as a bound.
- **CL-3, CL-4:** both become a reason (NOT READ); one test of the phrase, shared with `begin-plan.py`.
- **CL-5:** one case and one mutation each.
- **CL-6:** a subject starting `Revert "` names no task. State that the original merge still counts as naming it.

## What the fold changed

Each finding was reproduced first on the reviewed code in a throwaway repository, through
`python3 scripts/goal-tree.py --landed <plan>`; both columns are the printed clause and the exit code. The plan there has
three tasks. The control (two of three tasks named, one phrase, full clone) printed `2 of 3`, exit 0, before and after.

| Finding | Before | After |
|---|---|---|
| CX-1, CL-1(a) | a depth-1 clone: `0 of 3`, exit 0 | NOT READ (shallow history, with the commit count), exit 2; at 500 commits the clause says `the newest 500 merged subjects` |
| CL-1(b) | a mistyped phrase: `0 of 3`, nothing else | `0 of 3 … no merged subject read carries "alhpa one"`, exit 0 |
| CX-2 | the longer phrase's merge credited: `1 of 3`, exit 0 | NOT READ, naming both phrases and the other plan's file, exit 2 |
| CX-3 | a marker in a code fence counted: `1 of 3` | NOT DECLARED, exit 0; a task heading in a fence is not a task either |
| CX-4 | the first of two markers chosen: `0 of 3`, exit 0 | NOT READ (declares `lands-as:` 2 times), exit 2; a `begin-plan.py` re-arm refuses with exit 1 and writes nothing until the flag is passed |
| CL-2 | `Tasks 1, and 2` with `Tasks 1 + 3`: `1 of 3` | `3 of 3`; `to` is a stated bound |
| CL-3 | NOT DECLARED, exit 0 | NOT READ (the named file declares no phrase), exit 2 |
| CL-4 | a one-word phrase in the file counted: `1 of 3` | NOT READ, exit 2, by the test `begin-plan.py` uses (`gen-work-lines.phrase_error`) |
| CL-5 | already NOT READ, exit 2, with no case holding it | the same; a case and a mutation for the empty log and for the undecodable file |
| CL-6 | a revert alone: `1 of 3` | `0 of 3`; the original merge still counts, stated as a bound |

**CX-2, which of the two rulings.** Of 1992 subjects on `origin/master`, 13 carry `explain wave 2` and a task. Twelve have
only a space between them; PR #776 has ` S1 (` and is rightly matched (Task 5). The punctuation rule would lose it, so the
match is kept and overlapping declared phrases are refused. The wave-2 plan still reads 14 of 18, not named 1, 2, 15, 16.
**CL-2 on the same subjects:** the new separators change one, `Tasks 6+7`, from 6 to 6 and 7.

The shallow test covers the plans only. A first version refused the whole merged log, which stopped the page from being
written in a shallow clone at all; the merges a short log does show are still merges.

**Found by the fold, reported by neither half.** `check-shipping-sets.py --map` (a `ci.yml` step) printed 2 gaps on the
reviewed head and 0 on `origin/master`: `goal-tree.py` ships in a package and loaded `check-plan-task-order.py`, which
does not. The task-heading pattern moved to `gen-work-lines.py` (`TASK_HEAD`), which ships already and which
`check-plan-task-order.py` now loads, so there is still one copy. `backfill-work-lines.py`, loaded only by an excluded
script's self-test, is an exclusion with that reason. After: 0 gaps.
The pinned edge set in `check-shipping-sets.py --self-test` moved with the slice, 461 to 465 (4 gained, 0 lost, each named
beside the pin); it was red on the reviewed head too, at 464.

The pin of targets holding `docs/backlog.md` in `check-plan-code.py` (`DATA_PATHS`) was stale on the reviewed head as well:
`check-plan-progress.py` loads `backfill-work-lines.py`, which quotes the path. It moved 61 to 64 (+ `begin-plan.py`,
`check-compaction-boundary.py`, `check-plan-progress.py`, 0 lost). An audit of file opens saw none of the three suites open
any `backlog.md` (control: `check-features.py`, 37 opens), so the declared readers are unchanged.
