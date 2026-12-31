# CI capacity hook, the redesign of its time limit: round 2 ruling (coordinator)

```yaml
round: 2
fixes_nontrivial: false
subject: ci-capacity-948-redesign
halves:
  claude: alternation
  codex: ran
findings:
  - id: CX2-1
    severity: Major
    aim: deliverable
    fix_induced: false
    component: the cases of the time limit
    disposition: declined
    summary: "A case can still fail if the steps before the one it names take over 40 seconds."
  - id: CX2-2
    severity: Minor
    aim: deliverable
    fix_induced: false
    component: the alarm that bounds a call
    disposition: declined
    summary: "A repeating timer that a caller had set comes back without its interval."
  - id: CX2-3
    severity: Minor
    aim: deliverable
    fix_induced: true
    component: what the refusal at the limit says
    disposition: filed
    summary: "The next refusal does not name a left reservation when it refuses for another reason; backlog 1139."
  - id: CX2-4
    severity: Minor
    aim: deliverable
    fix_induced: true
    component: what the refusal at the limit says
    disposition: filed
    summary: "The bound says that an override before any command counts, which is so only for a text that cannot be parsed; backlog 1139."
  - id: CX2-5
    severity: Minor
    aim: deliverable
    fix_induced: false
    component: the alarm that bounds a call
    disposition: declined
    summary: "The docstring of the hook does not say that the limit needs the main thread."
  - id: CX2-6
    severity: Minor
    aim: deliverable
    fix_induced: false
    component: the docstring of the hook
    disposition: declined
    summary: "Every path ends in the one mapping, but for a command with nothing to judge."
```

REVIEW GAP: claude — alternation

Codex on 34a85743e: NOT CONVERGED, one Major and five Minors. It found no answer that differs from 4bc4233f7, and none of the 23 flagged places lets a command through that 0049b1342 refused. All nine mutations of the time limit die through the case they name (run here, scratch clones). No code changes in this round.

**CX2-1, declined, and a Minor in this reading.** The steps before the named one read a short JSON text and look for the project's folder: milliseconds. The limits of these cases are 40 to 45 seconds, where round 1 had two. A machine on which that takes 40 seconds fails every other case of the suite too. The case then fails loudly, on the part that says whether the step was reached; it cannot pass for a wrong reason.

**CX2-2, declined.** Older than this branch, and nobody sets a repeating timer around this call: the harnesses that bound it use a single one.

**CX2-3 and CX2-4** are two sentences to put right, now part of backlog #1139, which changes that very place.

**CX2-5, declined:** the docstring of `_alarm_bounded` says it, and the hook runs as a process of its own.

**CX2-6, declined:** a command with no trigger gets no answer at all, as the first lines of the function show.
