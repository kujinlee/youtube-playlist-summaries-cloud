# Plan task order check: round 1 ruling (coordinator)

```yaml
round: 1
fixes_nontrivial: true
subject: small-defects-1006
halves:
  claude: ran
  codex: ran
findings:
  - id: CX1-1
    severity: Minor
    aim: deliverable
    fix_induced: false
    component: the order of the two refusals
    disposition: fixed
    summary: "A plan with two headings of one key and no interfaces is refused with the general sentence, which names no heading."
  - id: CL1-1
    severity: Minor
    aim: deliverable
    fix_induced: false
    component: the order of the two refusals
    disposition: fixed
    summary: "The same for a plan in which no task heading can be read, 27 of the 115 on disk."
  - id: CX1-4
    severity: Major
    aim: deliverable
    fix_induced: false
    component: code fences in the search for interfaces
    disposition: fixed
    summary: "A task heading inside a fence, between an unreadable heading and its interfaces, hides the fault and the plan passes."
  - id: CL1-4
    severity: Minor
    aim: deliverable
    fix_induced: false
    component: code fences in the search for interfaces
    disposition: fixed
    summary: "The same as CX1-4; a fence that is never closed hides it too."
  - id: CX1-3
    severity: Minor
    aim: deliverable
    fix_induced: false
    component: code fences in the search for interfaces
    disposition: fixed
    summary: "A part of a task whose only interfaces are a sample inside a fence is refused."
  - id: CL1-3
    severity: Minor
    aim: deliverable
    fix_induced: false
    component: code fences in the search for interfaces
    disposition: fixed
    summary: "The same as CX1-3, and two honest shapes outside a fence that are refused and not stated."
  - id: CX1-2
    severity: Minor
    aim: deliverable
    fix_induced: false
    component: the bound on spellings
    disposition: fixed
    summary: "A heading such as Task No. 2 is not seen as a task's, and the docstring does not say so."
  - id: CL1-2
    severity: Minor
    aim: deliverable
    fix_induced: false
    component: the bound on spellings
    disposition: fixed
    summary: "The same for a heading with a word before Task, such as DONE Task 5b."
```

Both halves on 11f4645b5: Codex NOT CONVERGED, Claude CONVERGED. Both compared all 115 plans with origin/master's script: no difference.

**CX1-4 is the one that matters:** a fault passes, though origin/master passes it as well. It and CX1-3 have one cause: the search for interfaces under a heading reads text inside fences. It is fixed there only. `parse_plan` goes on reading fenced text as it does on origin/master: to change that could turn a refusal into a pass.

**CX1-2, a Major by Codex, and CL1-2: the bound is stated, the pattern is not made wider.** The spellings of a heading have no end, each new one can refuse an honest heading, and no plan on disk has one of these with interfaces under it. origin/master passes them too.

**CX1-1, a Major by Codex, a Minor here:** the plan is refused either way.

The three flagged ids: not a loosening.

**Thrashing or prose floor?** Neither: this is the first round.
