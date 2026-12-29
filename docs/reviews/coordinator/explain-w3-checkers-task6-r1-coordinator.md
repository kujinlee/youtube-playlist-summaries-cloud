# Explain wave 3 checkers Task 6, the acceptance's four more steps: round 1 ruling (coordinator)

```yaml
round: 1
fixes_nontrivial: true
subject: explain-w3-checkers-task6
halves:
  claude: ran
  codex: ran
findings:
  - id: CL-1
    severity: Minor
    aim: deliverable
    fix_induced: false
    component: accept_wave3
    disposition: fixed
    summary: "A suite that overwrites a page the earlier steps left is MET in the acceptance, and nothing says so."
  - id: CL-2
    severity: Minor
    aim: deliverable
    fix_induced: false
    component: acceptance cases
    disposition: fixed
    summary: "The case on the four steps' output repeats the three suites' sizes, so a correct new case in a suite turns it red."
  - id: CX-1
    severity: Minor
    aim: deliverable
    fix_induced: false
    component: sweep growth row
    disposition: fixed
    summary: "Nine mutations at 30.0 s are 270 s, and the row allows 269."
```

Both halves read `a47a03201`. Both converged. Three Minor findings, none found twice.

**CL-1, fixed by stating the bound.** `suite_seen` compares file names. In a target's fresh world a suite that writes the
features page adds a name and is NOT MET; the acceptance's world already has that page. The three suite targets run in
fresh worlds in CI's step W3-2, so such a suite is named there. The limit goes into the docstring of `accept_wave3`; the
rule stays the one both share.

**CL-2, fixed.** The case works the numbers out from `W3_SUITE_LISTS`. It still shows that each step reads its own
command, because the three texts differ.

**CX-1, fixed.** Run again: against `origin/master` the row passes, because the rows of Tasks 2 to 5 round up to spare
seconds; against `d162ae0bd` the growth is 270.0 s and the check refuses. The second is what this branch meets once those
tasks have merged.

**Loosening answers.** Two name the approved spec's C1 (a project that keeps neither goal-tree file passes the plain
run, and the run says so). Six name the decorated-row probe, which Task 4 moved from row 381 to the first row of the
Items table; its rounds 1 to 3 settled that. None is in this change.

FOLD: coordinator — every finding names its fix, the scope is what they name, the anchors are resolved again, and round 2
is Codex's.
