# Backlog #1129 and #1130, the capture before a compaction: round 3 ruling (coordinator)

```yaml
round: 3
fixes_nontrivial: true
subject: compaction-capture-1129
halves:
  claude: alternation
  codex: ran
findings:
  - id: CX3-1
    severity: Major
    aim: deliverable
    fix_induced: true
    component: the owner's words
    disposition: fixed
    summary: "A human turn with an empty command name and words after it loses the words, and since the last repair nothing says so."
  - id: CX3-2
    severity: Major
    aim: deliverable
    fix_induced: true
    component: the shared wait
    disposition: declined
    summary: "An exception whose own text cannot be made stops the snapshot while its reason is written."
```

REVIEW GAP: claude — alternation

Codex alone, on the fold of round 2. No Blocker.

**CX3-1.** True. The parser drops the words after an empty command name; that is on master too. Master's warning then said something untrue of the turn but did say that a prompt was missing; since the last repair nothing does. The repair is not chosen here, see below.

**CX3-2, declined.** The sources are four functions of this repository over the standard library, and no exception that they can raise has a `__str__` that raises. The trial needed a class written for it. The same text is made of every exception elsewhere in the file and in `session-state.py`; a guard in one place would claim a safety that the others do not have. The parent still says CANNOT RUN if the child ends without a snapshot.

**Thrashing: YES, for the component `the owner's words`.** CX2-1 of round 2 was caused by the fold of round 1 (the warning for each form), and CX3-1 by the fold of round 2 (the count behind that warning). Two rounds in a row, one component, the same question both times: when does a turn count as one whose prompt was read? An architecture review answers it before anything is changed: docs/reviews/architecture-review-2026-12-30-capture-lost-prompts.md.

**Loosening.** The first line: as ruled in round 2, it is what backlog #1130 asks for. The second is CX3-1. The third: not a loosening, agreed.
