# Backlog #1024 (pre-CI gates in one command): round 3 ruling (coordinator)

```yaml
round: 3
fixes_nontrivial: true
subject: build-1024
halves:
  codex: "GAP: alternation"
  claude: ran
findings:
  - id: CL3-1
    severity: High
    aim: deliverable
    fix_induced: false
    component: plan
    disposition: fixed
    summary: "a step whose dash stands alone on its line joined the step above and was neither run nor listed"
  - id: CL3-2
    severity: High
    aim: deliverable
    fix_induced: false
    component: command-reader
    disposition: fixed
    summary: "a script name that goes on after .py was cut there, so another command ran and was reported PASS"
  - id: CL3-3
    severity: Low
    aim: deliverable
    fix_induced: false
    component: report
    disposition: fixed
    summary: "the Python pin step passes here where CI refuses, and its advisory line is lost"
  - id: CL3-4
    severity: Low
    aim: deliverable
    fix_induced: false
    component: plan
    disposition: fixed
    summary: "a job with a quoted id was run as part of the half above it"
  - id: CL3-5
    severity: Low
    aim: deliverable
    fix_induced: false
    component: report
    disposition: fixed
    summary: "a changed tracked file that is not UTF-8 ends in a traceback with exit 1"
  - id: CL3-6
    severity: Low
    aim: deliverable
    fix_induced: false
    component: cleanup
    disposition: fixed
    summary: "SIGHUP and SIGQUIT leave every running step alive"
  - id: CL3-7
    severity: Low
    aim: deliverable
    fix_induced: false
    component: report
    disposition: fixed
    summary: "the bound on writes does not name a new file inside an untracked folder"
```

REVIEW GAP: codex — alternation

Claude: NOT CONVERGED. Two MAJOR findings, both true. Neither comes from the round 2 fix, so this is not thrashing: CL3-1
came with the splitter of the round 1 fold, CL3-2 was there from the start.

Rulings:

- CL3-1 and CL3-4 are one class: a line the splitter does not know lands in the step or job above it. The fix is a rule for
  the class, not for the bare dash. Every line of the `jobs:` section at job depth or at step depth or shallower must be a
  shape the splitter knows; any other line refuses the plan with exit 2 and quotes the line. No list of odd shapes.
- CL3-2: the words the shell would run and the words this script runs must be the same words. Compare them; if they differ,
  the step is NOT RUN.
- CL3-3: the row carries a note that this machine's Python is not CI's.
- CL3-5: read git's output as bytes or with replacement.
- CL3-6: the same cleanup for SIGHUP and SIGQUIT as for SIGTERM.
- CL3-7: the bound names it.

The next hunt is the 4th, so the round cap holds: its findings are filed unless one is a BLOCKER.
