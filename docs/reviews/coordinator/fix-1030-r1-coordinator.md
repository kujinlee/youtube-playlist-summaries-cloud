# Backlog #1030 and #1032 (one snapshot for NEEDS YOU and the agenda): round 1 ruling (coordinator)

```yaml
round: 1
fixes_nontrivial: true
subject: fix-1030
halves:
  codex: ran
  claude: ran
findings:
  - id: CX-1
    severity: High
    aim: deliverable
    fix_induced: false
    component: agenda-mode
    disposition: fixed
    summary: "--agenda with --self-test ran the suite and exited 0 instead of refusing the second mode"
  - id: CX-2
    severity: Low
    aim: deliverable
    fix_induced: false
    component: agenda-mode
    disposition: fixed
    summary: "the --agenda help does not say what exit codes 0, 1 and 2 mean (also CL-2)"
  - id: CX-3
    severity: Medium
    aim: deliverable
    fix_induced: false
    component: agenda-mode
    disposition: fixed
    summary: "a snapshot with no agenda key gives no agenda line in the text output, where the page says it was not captured"
  - id: CL-1
    severity: Low
    aim: deliverable
    fix_induced: false
    component: page
    disposition: fixed
    summary: "on an incomplete run the agenda and the tree below it can give one goal two numbers"
  - id: CL-3
    severity: Low
    aim: deliverable
    fix_induced: false
    component: agenda-mode
    disposition: fixed
    summary: "with a hole and a torn agenda log together the hole is named second, and no case fixes which exit code wins"
  - id: CL-4
    severity: Low
    aim: deliverable
    fix_induced: false
    component: page
    disposition: fixed
    summary: "two docstrings no longer name every use of their function"
  - id: CL-5
    severity: Low
    aim: deliverable
    fix_induced: false
    component: agenda-mode
    disposition: fixed
    summary: "three --agenda behaviours have no case that fails without them"
```

Both halves: NOT CONVERGED. The Codex half ran twice. Its first run did not run the suite, because my safety line read as
forbidding it, so that run does not count as the round; the second ran it (1088 of 1088). CX-3 comes from the first run's
output. I accept it because the page and the text must say the same thing about a missing reading, which is what
backlog #1030 is for.

Rulings:

- CX-1: refuse before any mode is dispatched, and add `--self-test` to the exclusivity case.
- CX-2 and CL-2: the help states the three codes and their causes. A malformed threads file exits 1 and prints no agenda
  line; the help says so.
- CX-3: the text output says that the snapshot holds no agenda, in the page's words. It never says nothing.
- CL-1: one page numbers a goal once. The numbers come from the reading the tree is drawn from; a goal the tree does not
  hold is shown by name without a number.
- CL-3: the hole is named first and exit 2 wins over 1, with one case that has both faults.
- CL-4: both docstrings name the new use.
- CL-5: a case for 1 and for 2. For 3: if no agenda line can depend on the PRIORITY order, stop reading it in this mode;
  otherwise add the case.
