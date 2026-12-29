# Backlog #1041 and #1049, pins read from the root that is checked, and a plan gate that blocks what it cannot read: round 1 ruling (coordinator)

```yaml
round: 1
fixes_nontrivial: true
subject: plan-code-1041
halves:
  codex: ran
  claude: ran
findings:
  - id: CX-1
    severity: Minor
    aim: deliverable
    fix_induced: false
    component: pin_drift
    disposition: fixed
    summary: "Codex says BLOCKER: a pin of 0 for a script with no manifest is not reported. CL-2 of the Claude half is the same. Present before this change, and no pin in the real file is 0."
  - id: CL-1
    severity: Minor
    aim: deliverable
    fix_induced: false
    component: check-plan-code cases
    disposition: fixed
    summary: "The new pin case indexes an empty list when pin_drift returns nothing, so the suite ends early."
  - id: CL-3
    severity: Minor
    aim: deliverable
    fix_induced: false
    component: plan gate hook message
    disposition: fixed
    summary: "The hook says a plan still waits for its review; it knows only that the marker is there."
  - id: CL-4
    severity: Minor
    aim: deliverable
    fix_induced: false
    component: plan gate hook message
    disposition: fixed
    summary: "The advice for unreadable input fits only one of its causes."
```

Both halves read `abd5c8aff`. Codex: NOT CONVERGED on one finding. Claude: CONVERGED, four Minor, one of them the same.

**CX-1 (CL-2), fixed, and ruled Minor.** Codex rates it BLOCKER, Claude Minor. The fact is right: `counts.get(target, 0)`
makes a missing manifest equal to an empty one. But a pin of 0 declares no coverage, so nothing is lost behind it; the base
version answers the same; and no pin is 0. It is folded because the row promises that a pin without a manifest is refused.
Membership is now asked apart from the count, in the one shared rule, so the sweep refuses it too.

**CL-1, fixed.** Slices in place of indexes.

**CL-3 and CL-4, fixed.** The message says what is known: the gate's marker is there, and this call could not be read. The
advice names each cause.

The fold goes to a new agent, since it adds a condition, its case and its mutation.

**NOT RUN:** a clean whole run of `check-plan-code.py --self-test` by either half (the fold runs it); anything on Linux.
