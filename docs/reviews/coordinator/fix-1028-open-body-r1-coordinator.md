# Backlog #1028 open-body redesign: round 1 ruling (coordinator)

```yaml
round: 1
fixes_nontrivial: true
subject: fix-1028-open-body
halves:
  codex: ran
  claude: ran
findings:
  - id: CX-1
    severity: High
    aim: deliverable
    fix_induced: false
    component: open-body-rule
    disposition: fixed
    summary: "an interpreter's unquoted body that holds a dollar sign and the trigger text is read as data (also CL-3)"
  - id: CL-1
    severity: High
    aim: deliverable
    fix_induced: false
    component: loop-names
    disposition: fixed
    summary: "a for loop over OPTIND or HISTCMD evaluates its value as arithmetic and runs a command the reader calls data"
  - id: CL-2
    severity: High
    aim: deliverable
    fix_induced: false
    component: open-body-rule
    disposition: fixed
    summary: "a resolved push that does not count hides its own unquoted body, which bash expands and runs first"
  - id: CX-2
    severity: Low
    aim: deliverable
    fix_induced: true
    component: suite-coverage
    disposition: fixed
    summary: "the case for bodies bash only prints lost the spelling with three backslashes, and a mutant ignoring it stays green"
  - id: CL-4
    severity: Low
    aim: deliverable
    fix_induced: false
    component: suite-coverage
    disposition: fixed
    summary: "three clauses of the new rules can be broken with every case green: the first body only, and each quote alone after an operator"
  - id: CL-5
    severity: Low
    aim: deliverable
    fix_induced: false
    component: parameter-list
    disposition: fixed
    summary: "positional parameters such as 1:-x, 1%/ and 10 in braces are newly refused and the BOUND does not name them"
```

Both halves: NOT CONVERGED, and both ran the whole suite (1105 of 1105). Neither stop condition of the design review was met,
so the redesign stands. The Claude half shows that CL-1 and CL-2 give the same answer at `d45095a5d`: this branch did not
bring them in. They are fixed here because #1022 and #1028 land as one change to this reader.

Rulings:

- CX-1, CL-2 and CL-3 are one gap: rule A is asked only on some paths. ONE unconditional test in `classify`, before any
  exemption: the command spells a trigger and any segment, at any depth, has an open body holding a dollar sign or a
  backtick, so the answer includes a counting `unread` start. The same test then leaves `_rule_holds`; it is not kept in two
  places. The cost is a push that would not have counted being counted when such a body is in the same command. That is the
  cheap error, and the BOUND says so.
- CL-1: a closed rule on the NAME a loop assigns, not a list of two bad names: a `for` is inert only when its name has no
  upper-case letter. Every variable that bash itself reads during a command is upper case (`histchars` and `auto_resume` act
  only in an interactive shell); the fold checks this against the names in `/bin/bash`. `for PATH in <dir>` is then refused
  too, and its BOUND goes. If a lower-case name is found that runs something, the fold stops and says so.
- CX-2, CL-4: one row for each command the findings give, and a mutation for each clause that had none.
- CL-5: the default, trim and plain forms of the positional parameters are read as the named ones are. `${@:2}` stays refused,
  as a substring form.
