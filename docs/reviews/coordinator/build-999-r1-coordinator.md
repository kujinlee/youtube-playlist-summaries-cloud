# Backlog #999, a plan's tasks named by merged subjects: round 1 ruling (coordinator)

Both halves ran on head `ec3b7e8d6`: Codex NOT CONVERGED (3 MAJOR, 1 MINOR), Claude NOT CONVERGED (1 MEDIUM, 5 LOW).
CX-1 and CL-1(a) are one defect, found by both. Every finding is accepted; the fold is a fresh agent's.

```yaml
round: 1
fixes_nontrivial: true
subject: build-999
halves:
  codex: ran
  claude: ran
findings:
  - {id: CX-1, severity: Major, aim: deliverable, fix_induced: false, component: plan-landed, disposition: filed, summary: "a shallow clone hides the merged subjects and the count reads 0 of N"}
  - {id: CX-2, severity: Major, aim: deliverable, fix_induced: false, component: plan-landed, disposition: filed, summary: "a phrase that begins a longer phrase is credited with the other plan's task"}
  - {id: CX-3, severity: Major, aim: deliverable, fix_induced: false, component: plan-landed, disposition: filed, summary: "a lands-as marker inside a code fence is read as a declaration"}
  - {id: CX-4, severity: Minor, aim: deliverable, fix_induced: false, component: plan-landed, disposition: filed, summary: "repeated declarations silently use the first"}
  - {id: CL-1, severity: Medium, aim: deliverable, fix_induced: false, component: plan-landed, disposition: filed, summary: "a shallow clone, and a phrase nothing carries, both print 0 of N with exit 0"}
  - {id: CL-2, severity: Low, aim: deliverable, fix_induced: false, component: plan-landed, disposition: filed, summary: "a list written with a comma and and, or a plus, loses its tail"}
  - {id: CL-3, severity: Low, aim: deliverable, fix_induced: false, component: plan-landed, disposition: filed, summary: "a tasks-from file with no phrase reads NOT DECLARED"}
  - {id: CL-4, severity: Low, aim: deliverable, fix_induced: false, component: plan-landed, disposition: filed, summary: "a one-word phrase is refused by the tool and accepted from the file"}
  - {id: CL-5, severity: Low, aim: instrument, fix_induced: false, component: plan-landed, disposition: filed, summary: "two refusals can be deleted with every case green"}
  - {id: CL-6, severity: Low, aim: deliverable, fix_induced: false, component: plan-landed, disposition: filed, summary: "a revert counts as naming the task and the bounds do not say so"}
```

`filed` here means OPEN until the fold answers it; the fold rewrites each disposition with its evidence.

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
