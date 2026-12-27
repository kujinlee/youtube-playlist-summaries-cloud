# Explain wave 3 Task 2: round 1 ruling (coordinator)

```yaml
round: 1
fixes_nontrivial: true
subject: explain-w3-task2
halves:
  codex: ran
  claude: ran
findings:
  - id: CX-1
    severity: BLOCKER
    aim: deliverable
    fix_induced: false
    component: gen-features-page.py
    disposition: fixed
    summary: "with a relative root the composer writes into the generator's own project; over an older page the run reports success"
  - id: CX-2
    severity: MINOR
    aim: deliverable
    fix_induced: false
    component: explainer-serve.py
    disposition: declined
    summary: "a case name holding a line break could print a line that reads as a failure or a tally"
  - id: CX-3
    severity: MINOR
    aim: deliverable
    fix_induced: false
    component: gen-features-page.py
    disposition: declined
    summary: "the root-unset case compares two builds of the new generator, not a build from before the change"
  - id: CX-4
    severity: MINOR
    aim: deliverable
    fix_induced: false
    component: sweep-costs.json
    disposition: fixed
    summary: "the 4.8 s price has no recorded source"
  - id: CL-1
    severity: MINOR
    aim: deliverable
    fix_induced: false
    component: gen-features-page.py
    disposition: fixed
    summary: "the wiring check runs after the folder is made, so a page it refuses leaves an empty folder"
  - id: CL-2
    severity: MINOR
    aim: deliverable
    fix_induced: false
    component: sweep-costs.json
    disposition: fixed
    summary: "same subject as CX-4"
  - id: CL-3
    severity: MINOR
    aim: deliverable
    fix_induced: false
    component: bootstrap-explainers.sh
    disposition: fixed
    summary: "the header says the server's root is fixed under home"
```

FOLD: coordinator — every fix is named by its finding and touches one or two lines; the rest is their cases, mutations, counts and notes

**CX-1, and the two halves' disagreement.** Both halves ran the same input and saw the same result. Claude's half did not count it, because
backlog #1077 rule 3 gives relative roots to Task 3. It is ruled a finding of this task: before this task the variable was not read, so the
false success is new here, and the fix removes one argument (`cwd=ROOT`). The composer now runs from the caller's folder, as
`gen-backlog-page.py` runs it. Rule 3's other parts, and case K13's relative root from a subfolder, stay with Task 3.

**CX-2 is declined, and lowered from BLOCKER.** Codex did not establish that such a name exists. Run at 9f64d4db2, `explainer-serve.py`
prints 574 passing lines for 574 cases and `regen-pages.py` 172 for 172, with no other output line that a reader would take for a result: no
name holds a line break. Names are written by hand in the scripts, and the failure lines have always printed them the same way.

**CX-3 is declined.** A build by the code of before the task cannot be a standing case. The comparison the plan asks for was made once by each of
the builder and Codex's half on this repository, equal apart from the build stamp. The case's name claims only what it compares.
