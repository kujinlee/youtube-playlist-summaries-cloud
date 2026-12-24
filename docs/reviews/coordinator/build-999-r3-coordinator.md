# Backlog #999, a plan's tasks named by merged subjects: round 3 ruling (coordinator)

Round 3 alternates, so only the Claude half ran, on head `36da72921`: CONVERGED, with two wording Nits. Both are fixed;
no code, case or mutation changed after the reviewed head, only two comments, one docstring and one plan sentence.

REVIEW GAP: codex — alternation

```yaml
round: 3
fixes_nontrivial: false
subject: build-999
halves:
  codex: gap
  claude: ran
findings:
  - {id: CL3-1, severity: Low, aim: deliverable, fix_induced: true, component: plan-landed, disposition: fixed, summary: "the stated date bound is true only of a date written year first"}
  - {id: CL3-2, severity: Low, aim: deliverable, fix_induced: false, component: plan-landed, disposition: fixed, summary: "the backlog holder pin's reason names the wrong file as the one quoting the path"}
```

The reviewer's NIT reads `Low`, the word the round header takes.

| Finding | Ruling |
|---|---|
| CL3-1 | Accepted, wording only. The comment, the docstring and the plan now say "written year first" and that any other date is read as numbers. No subject on master holds such a date in a task list, so the grammar stays as it is. |
| CL3-2 | Accepted, wording only. The reason now names `check-docs.py`, reached through the import closure. |

This half also covered what round 2 could not check: every surface says the same thing for the same plan, the pin counts
are right, and `check-plan-task-order.py` answers as before on 251 plans.

**Thrashing or prose floor?** Prose floor: both findings are sentences.

**The bet written before this round** held in its headline (no Major or High), but one of its failure observations
occurred: "a date written with its year credits any id" is true of `12/23/2026`. The observation was worded wider than
the code, the same overstatement as CL3-1.
