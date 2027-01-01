# A wrong case name is refused before the push (backlog #1143): round 1 ruling (coordinator)

```yaml
round: 1
fixes_nontrivial: true
subject: expect-names-1143
halves:
  claude: ran
  codex: ran
findings:
  - id: CX1-1
    severity: Major
    aim: deliverable
    fix_induced: false
    component: which names are refused
    disposition: declined
    summary: "A case name made by join is refused, though it is right."
  - id: CX1-2
    severity: Major
    aim: deliverable
    fix_induced: false
    component: which names pass
    disposition: declined
    summary: "A built name that lost its last word can pass in silence when what is left is a text of the script."
  - id: CL1-1
    severity: Major
    aim: deliverable
    fix_induced: false
    component: which names are refused
    disposition: fixed
    summary: "A middle part is taken at its first place only, so 9 real names built in a loop are refused when a mutation names them."
  - id: CL1-2
    severity: Minor
    aim: deliverable
    fix_induced: false
    component: the figures of the row
    disposition: fixed
    summary: "Two totals are one too high, and the damage figures count distinct names without saying so."
  - id: CL1-3
    severity: Minor
    aim: deliverable
    fix_induced: false
    component: which names are refused
    disposition: fixed
    summary: "A script that starts with a byte order mark is refused as not parseable."
  - id: CL1-4
    severity: Minor
    aim: deliverable
    fix_induced: false
    component: the words
    disposition: fixed
    summary: "The header of the pre-push hook still lists three rules for the anchors step."
```

Both halves on 772ad1a2a, both NOT CONVERGED.

**CL1-1** is a wrong refusal of names that a suite of this repository prints today, and the row's own test ("one built in a loop is refused") says it must not happen. It is fixed in the code.

**CX1-1, declined.** The docstring states it: a name built by other means than `+`, `%`, `format` and an f-string is refused unless a text spells it. The Claude half recorded over 12,000 names that the suites give to their case functions and found none made by `.join`. The refusal names the entry and the nearest text, so the author of a first such name sees at once what to change. Reading more ways of building a string would be code for a case that does not exist.

**CX1-2, declined.** Also stated in the docstring. To list every built name as NOT CHECKED would turn 766 names that are read whole today into noise, and hide the 82 that are not. The measured loss is 18 of 719 built names and 1 of 8,993 spelled ones; the sweep still finds those.

**Thrashing or prose floor?** Neither: this is the first round.
