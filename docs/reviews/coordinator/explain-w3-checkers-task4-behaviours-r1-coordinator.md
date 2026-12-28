# Explain wave 3 checkers, Task 4: ruling on the behaviours review (coordinator)

```yaml
round: 1
fixes_nontrivial: false
subject: explain-w3-checkers-task4-behaviours
halves:
  codex: ran
  claude: gap
findings:
  - id: CX-1
    severity: High
    aim: deliverable
    fix_induced: false
    component: task 4 cases
    disposition: fixed
    summary: "Five cases hold a rule and a fact of the real tree in one, and converting or flagging one whole loses half of it."
  - id: CX-2
    severity: High
    aim: deliverable
    fix_induced: false
    component: task 4 cases
    disposition: fixed
    summary: "N-F3 leaves ADR_DIR on the real folder, so a converted case could still read it."
  - id: CX-3
    severity: High
    aim: deliverable
    fix_induced: false
    component: task 4 cases
    disposition: fixed
    summary: "No case has a failure beside a case that did not run, so a suite that answers 4 for both passes."
  - id: CX-4
    severity: High
    aim: deliverable
    fix_induced: false
    component: task 4 cases
    disposition: fixed
    summary: "N-F2 tries one listed case, so another could pass in silence when its real file is gone."
```

REVIEW GAP: claude — the plan's footer asks one Codex review of the behaviour list; the code itself gets both halves in round 1

All four stand. The five mixed cases are split: the part on fixtures keeps the name, so the mutation entries that name it keep their case, and the real part is a new case on the NOT-RUN list. That list then holds six names, against a cap of 14 for about 150 cases. `ADR_DIR` joins N-F3, N-F2 goes over every listed case and file, and N-F4 is new.

The review also measured what the plan had only read: the 15 cases that touch a real file are the 15 the plan names.

The reviewed list is the plan's, before any code. The plan is corrected in the commit that carries this ruling, and the task is built from the corrected list.
