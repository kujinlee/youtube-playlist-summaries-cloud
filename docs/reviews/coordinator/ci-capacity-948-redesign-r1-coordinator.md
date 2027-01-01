# CI capacity hook, the redesign of its time limit: round 1 ruling (coordinator)

```yaml
round: 1
fixes_nontrivial: true
subject: ci-capacity-948-redesign
halves:
  claude: ran
  codex: ran
findings:
  - id: CX1-1
    severity: Major
    aim: deliverable
    fix_induced: false
    component: the cases of the time limit
    disposition: fixed
    summary: "A case races the clock: on a slow machine its two seconds can run out before the step it slows is reached."
  - id: CX1-2
    severity: Minor
    aim: deliverable
    fix_induced: false
    component: what the refusal at the limit says
    disposition: fixed
    summary: "The docstring says no failure loses the override, and a command that has it is told to add it."
  - id: CL1-1
    severity: Minor
    aim: deliverable
    fix_induced: false
    component: what the refusal at the limit says
    disposition: fixed
    summary: "The refusal names a script file as a way out, which skips the gate."
  - id: CL1-2
    severity: Minor
    aim: deliverable
    fix_induced: false
    component: what the refusal at the limit says
    disposition: fixed
    summary: "Running the command again meets the reservation that the refused one left."
  - id: CL1-3
    severity: Minor
    aim: deliverable
    fix_induced: false
    component: what the refusal at the limit says
    disposition: fixed
    summary: "The advice is printed on an admit too, and says that a command which was read could not be read."
  - id: CL1-4
    severity: Minor
    aim: deliverable
    fix_induced: false
    component: what the refusal at the limit says
    disposition: fixed
    summary: "The docstring contradicts itself about the override, and its bound is too narrow."
  - id: CL1-5
    severity: Minor
    aim: deliverable
    fix_induced: false
    component: the cases of the time limit
    disposition: fixed
    summary: "No case rings after the starts of a command of which only one has the override were read."
```

Both halves on 4bc4233f7. Claude: CONVERGED, about 16,800 sampled rings and no wrong admit. Codex: NOT CONVERGED, for the case that races the clock. No finding changes which commands the hook lets through.

**CX1-1, fixed** (1ee30aae0). The case sets the alarm off itself as the step begins, and says that the step was reached. The one case that must use the clock can only be refused, whichever step is slow.

**The words of the refusal, CX1-2 and CL1-1 to CL1-3, fixed** (1ee30aae0). It says: run the command again or split it, an override counts only once every start was read with its own, and a reservation that was left is named by the next refusal. No script file. An admit gives no advice. Nothing is said to be unread.

**CL1-4, fixed** (1ee30aae0): the older sentence points at the bound; the bound says that an override before any command counts when the starts cannot be listed.

**CL1-5, fixed** (1ee30aae0): the case has a second command, of which one start has no override, with a mutation of its own.

**Two sentences stay, declined.** On an admit after a ring that follows the save, "no reservation was written" is wrong: the words are older than this branch, the command goes on, and its reservation ends by itself. A refusal at the limit still ends "prefix ALLOW_CI_OVER_CAPACITY=1 to proceed", also for a command that has it: that ending is shared by every refusal, and the advice before it says when the prefix counts.

**Corrected after round 2 was ruled:** five findings of this round stood here as `fix_induced: true`; they are `false` now. The field means "caused by the previous round's own fix" (docs/dev-process.md, *The arming condition is thrashing*), and a redesign is new material whose first round has no round before it (docs/review-method.md, *A REDESIGN RESTARTS THE COUNT*). What they came from is the redesign as built. With the old labels the decision script asked for an architecture review of the words of one refusal. In round 2 the two findings on those words are caused by this round's repair and stay `true`: should a round 3 find a third fault of that kind there, the review is due.
