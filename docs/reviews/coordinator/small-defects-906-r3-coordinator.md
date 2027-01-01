# Backlogs #906 and #1136: round 3 ruling (coordinator)

```yaml
round: 3
fixes_nontrivial: true
subject: small-defects-906
halves:
  claude: ran
  codex: alternation
findings:
  - id: CL3-1
    severity: Major
    aim: deliverable
    fix_induced: false
    component: what a case that no longer races the clock still sees
    disposition: fixed
    summary: "The drip case no longer sees that the total wait is longer than its deadline."
  - id: CL3-2
    severity: Minor
    aim: deliverable
    fix_induced: false
    component: what a case that no longer races the clock still sees
    disposition: fixed
    summary: "A delay written as a loop of short sleeps passes in three converted places."
  - id: CL3-3
    severity: Minor
    aim: deliverable
    fix_induced: false
    component: the guard against a clock in the suite
    disposition: fixed
    summary: "The guard misses common spellings that its docstring does not list."
  - id: CL3-4
    severity: Minor
    aim: deliverable
    fix_induced: false
    component: the refusals about the docs folder
    disposition: fixed
    summary: "A docs link into a folder that cannot be entered ends in a traceback on Python 3.12."
```

REVIEW GAP: codex — alternation

Claude on c059efdb1: NOT CONVERGED, one Major and three Minor. The bet of round 3 is lost: a defect that was red before passed a converted case. Fixed in 07ac564a1.

**CL3-1, fixed** as the reviewer tried it: the case asks for one connection and for limits that fall. In scratch clones a deadline eight times longer and a second ask each turn it red.

**CL3-2 and CL3-3, fixed in words**, in the guard's docstring and in the Result of backlog #906: a delay in a loop is not seen, and the list of spellings is no longer called complete.

**CL3-4, fixed.** `os.path.isdir` in place of `Path.is_dir`, a sentence that is true of such a link, and a fourth world in the case, which the old line turns red under Python 3.12.

A docs/features.md that cannot be read ends in a traceback too. The reviewer notes that it is older than this branch; it is left as it is.

This branch is now joined into small-defects-1127, whose joined review reads these repairs. No separate round 4 here.
