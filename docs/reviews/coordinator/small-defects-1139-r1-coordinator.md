# Three small guard defects: round 1 ruling (coordinator)

```yaml
round: 1
fixes_nontrivial: true
subject: small-defects-1139
halves:
  claude: ran
  codex: ran
findings:
  - id: CX1-1
    severity: Blocker
    aim: deliverable
    fix_induced: true
    component: the override in text that cannot be read
    disposition: fixed
    summary: "In unread hook JSON the space added after an escaped newline or tab makes an override out of the inside of an assignment's value, and a bare start is admitted."
  - id: CL1-1
    severity: Blocker
    aim: deliverable
    fix_induced: true
    component: the override in text that cannot be read
    disposition: fixed
    summary: "The same fault as CX1-1, with two more shapes."
  - id: CX1-2
    severity: Blocker
    aim: deliverable
    fix_induced: true
    component: the deadline case of the stalled-work hook
    disposition: fixed
    summary: "The case that counts calls no longer goes red for a hook that returns long after its deadline."
  - id: CL1-3
    severity: Minor
    aim: deliverable
    fix_induced: true
    component: the deadline case of the stalled-work hook
    disposition: fixed
    summary: "A shared deadline twice as long as asked, and a late return, are not caught, and the text does not say so."
  - id: CL1-2
    severity: Major
    aim: deliverable
    fix_induced: false
    component: the deadline case of the stalled-work hook
    disposition: fixed
    summary: "The case's branches are dated 2027-01-14: from that day its mutation survives and the nightly sweep is red."
  - id: CX1-3
    severity: Major
    aim: deliverable
    fix_induced: false
    component: the override in text that cannot be read
    disposition: fixed
    summary: "An override set to 1 and then to 0 before one start counts, though the shell ends with 0."
  - id: CX1-4
    severity: Minor
    aim: deliverable
    fix_induced: true
    component: the cases of the override
    disposition: fixed
    summary: "The case named for two starts holds one start and one read."
  - id: CL1-4
    severity: Minor
    aim: deliverable
    fix_induced: false
    component: the override in text that cannot be read
    disposition: declined
    summary: "The pattern takes quadratic time on one repeated input of 100,000 characters."
  - id: CL1-5
    severity: Minor
    aim: deliverable
    fix_induced: true
    component: the refusal's words
    disposition: fixed
    summary: "The refusal asks for the override on every start where a read lacks it too."
  - id: CL1-6
    severity: Minor
    aim: deliverable
    fix_induced: true
    component: the stated bound of the hook
    disposition: fixed
    summary: "The bound names two separators of the eight that count."
```

Both halves on dfe007e98: NOT CONVERGED.

**CX1-1 and CL1-1, one fault, fixed.** The harness sends whole JSON, so no person is known to meet it, but the change made the gate looser than master and that is not accepted. The rule after the fold: an assignment before the override is skipped only when its value is plain, so no text inside a value can be read as the override.

**CX1-3, fixed.** The last assignment of the variable before a start decides, as in the shell. The fault is older than this branch; the function is the one the branch rewrites.

**CX1-2, CL1-2 and CL1-3, fixed together.** The case keeps the count of calls, gets branches whose age does not depend on the calendar, and what the count cannot see (a longer shared deadline, a late return) gets its own check. CL1-2 is older than this branch: on master the same case stops working on the same day.

**CL1-4, declined.** It was so before, no person writes such an input, and the hook's time limit refuses it.

**CX1-4, CL1-5 and CL1-6, fixed:** one more input in two cases, and two sentences.
