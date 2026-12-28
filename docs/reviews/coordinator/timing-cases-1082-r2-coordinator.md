# Self-test cases that depend on timing (backlog #1082, #1095): round 2 ruling (coordinator)

```yaml
round: 2
fixes_nontrivial: true
subject: timing-cases-1082
halves:
  codex: ran
  claude: alternation
findings:
  - id: CX2-1
    severity: Minor
    aim: deliverable
    fix_induced: false
    component: time limit of a suite
    disposition: fixed
    summary: "The real-signals case is named for a death on SIGTERM, but it passes as well when the suite ignores SIGTERM and dies on SIGKILL."
  - id: CX2-2
    severity: Minor
    aim: deliverable
    fix_induced: false
    component: grandchild case
    disposition: fixed
    summary: "The grandchild is killed only after two cases have reported, so a stop at the first failing case leaves it running for up to 300 s."
  - id: CX2-3
    severity: Minor
    aim: deliverable
    fix_induced: true
    component: grandchild case
    disposition: declined
    summary: "The wait for the grandchild grew from 3 s to 60 s, so one that runs on for a few seconds is accepted."
```

REVIEW GAP: claude — alternation

Codex read the fold of round 1 (`1f3cb4b30..5078191b2`) and answered all seven claims. The Blocker of round 1 is closed: floors of one second, a deadline per call, a late start and a dropped timeout each turn the case red. The severities below are mine, from reading the code; Codex calls the first two Major.

**CX2-1: Minor, to be fixed in the name.** What Codex changed is the fixture, not the check. Which signals the check sends, and in which order, is stated by the cases with injected answers, whose expected value is the list `SIGTERM`, then the `SIGKILL`s. The real-signals case is about the verdict, which is meant to be the same for either signal. So nothing is missed, but the name says more than the case shows. The name changes; no mutation uses it.

**CX2-2: Minor, to be fixed.** It needs a gate that no longer kills the group and a run that stops at its first failing case, so it is a mutation run, and the process ends by itself. The missing cleanup is older than this change, but the longer sleep makes it last longer. The pid is read and the process ended before any case reports.

**CX2-3, declined.** The grandchild sleeps for 300 s. If the gate does not kill it, nothing else does, and it is still there after 60 s. A gate that killed it a few seconds after the call had returned would need a mechanism that does not exist. A short bound on a loaded machine is the fault these rows are about.

A floor under 0.5 s on the time left is not seen by the case. Codex says so under Held, and it does not matter: the call would run at most that much longer.

**The bet.** No Blocker: held. At most two findings: missed, there are three. None is a fault that the old cases caught in a gate that could exist: held.

**Thrashing or prose floor?** Neither: one of the three findings comes from the last fix, and it is declined.
