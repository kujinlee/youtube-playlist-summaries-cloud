# Explain wave 3 Task 1: round 1 ruling (coordinator)

```yaml
round: 1
fixes_nontrivial: true
subject: explain-w3-task1
halves:
  codex: ran
  claude: ran
findings:
  - id: CL-1
    severity: BLOCKER
    aim: deliverable
    fix_induced: false
    component: check-explain-waves.py
    disposition: fixed
    summary: "w3-mutations-grew never counts entries: a list cut to a few entries still reads MET"
  - id: CL-2
    severity: BLOCKER
    aim: deliverable
    fix_induced: false
    component: check-explain-waves.py
    disposition: fixed
    summary: "w3-links-present-only checks one copy of a row that is shown twice"
  - id: CL-3
    severity: BLOCKER
    aim: deliverable
    fix_induced: false
    component: check-explain-waves.py
    disposition: fixed
    summary: "w3-keeps-tray-page accepts a failure line with no reason"
  - id: CL-4
    severity: MAJOR
    aim: deliverable
    fix_induced: false
    component: check-explain-waves.py
    disposition: fixed
    summary: "the replacement for printed as passed accepts a case that never ran; the replacement is withdrawn"
  - id: CL-5
    severity: MAJOR
    aim: deliverable
    fix_induced: false
    component: check-explain-waves.py
    disposition: fixed
    summary: "continue-on-error or if on a wave 3 CI step goes unnoticed by its pin"
  - id: CL-6
    severity: MINOR
    aim: deliverable
    fix_induced: false
    component: check-explain-waves.py
    disposition: fixed
    summary: "a target that is not required and could not run leaves exit 0"
  - id: CL-7
    severity: MINOR
    aim: deliverable
    fix_induced: false
    component: check-explain-waves.py
    disposition: fixed
    summary: "a child killed by a signal reads NOT MET, and a timeout leaves a grandchild"
  - id: CL-8
    severity: MINOR
    aim: deliverable
    fix_induced: false
    component: check-explain-waves.py
    disposition: fixed
    summary: "a rule that raises ends the whole run"
  - id: CL-9
    severity: MINOR
    aim: deliverable
    fix_induced: false
    component: check-explain-waves.py
    disposition: fixed
    summary: "the home-page comparison drops everything after the self-test sentence"
  - id: CX-1
    severity: BLOCKER
    aim: deliverable
    fix_induced: false
    component: check-explain-waves.py
    disposition: fixed
    summary: "w3-mutations-grew cannot be met: three suites print no passing case; same subject as CL-4"
  - id: CX-2
    severity: BLOCKER
    aim: deliverable
    fix_induced: false
    component: check-explain-waves.py
    disposition: fixed
    summary: "the home-page comparison collapses whitespace on every line"
  - id: CX-3
    severity: BLOCKER
    aim: deliverable
    fix_induced: false
    component: check-explain-waves.py
    disposition: fixed
    summary: "w3-links-present-only reads a row's title and not the rest of its text"
  - id: CX-4
    severity: MAJOR
    aim: deliverable
    fix_induced: false
    component: check-explain-waves.py
    disposition: fixed
    summary: "a child that dies or prints nothing is not NOT RUN; same subject as CL-7"
  - id: CX-5
    severity: MAJOR
    aim: deliverable
    fix_induced: false
    component: check-explain-waves.py
    disposition: declined
    summary: "w3-held-words leaves format words and unlisted input prose in the held set"
  - id: CX-6
    severity: MAJOR
    aim: deliverable
    fix_induced: false
    component: check-explain-waves.py
    disposition: fixed
    summary: "a timeout ends only the direct child; same subject as CL-7"
```

**Passing case names.** The rule stays as the plan has it: the case is one the tree's suite printed as passed. The looser replacement in the
reviewers' brief was mine; both halves refuted it, one with a case in a function nobody calls. `explainer-serve.py`, `regen-pages.py` and
`page_markup.py` print failures only, so they learn to print `  ok     <name>` for each passed case, as the other suites do. Tasks 2 and 4
edit those scripts and carry it; the plan says so from this fold on.

**CX-5 is declined.** The held list is compared both ways and then read by a person. Input text that is not subtracted stays IN the list the
person reads, or makes the target red: that errs toward showing more. The two worlds also differ, so a word of one world's input
that is not subtracted is held in plain sight. The docstring states the exception. Subtracting the words of the format would hide the page's own
use of them.

**CL-6** changes `run` for every wave: a target that could not run is a failed check whether or not it is required yet.
