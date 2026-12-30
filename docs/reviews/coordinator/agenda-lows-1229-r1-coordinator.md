# The goal tree says when a newer agenda was recorded: round 1 ruling (coordinator)

```yaml
round: 1
fixes_nontrivial: true
subject: agenda-lows-1229
halves:
  codex: ran
  claude: ran
findings:
  - id: CL-1
    severity: Major
    aim: deliverable
    fix_induced: false
    component: goal-tree agenda
    disposition: fixed
    summary: "Under the note that a newer agenda was recorded, a replay still says to record the next one."
  - id: CL-2
    severity: Major
    aim: deliverable
    fix_induced: false
    component: goal-tree agenda
    disposition: fixed
    summary: "NEEDS YOU names the newer agenda only when the snapshot's own one has expired; row 1044 claims it without that condition."
  - id: CX-1
    severity: Major
    aim: deliverable
    fix_induced: false
    component: goal-tree agenda
    disposition: fixed
    summary: "The same as CL-2, found by the other half."
  - id: CL-3
    severity: Minor
    aim: deliverable
    fix_induced: false
    component: goal-tree agenda
    disposition: fixed
    summary: "A snapshot with no agenda calls the log's agenda newer although nothing shows that it came later."
  - id: CX-2
    severity: Minor
    aim: deliverable
    fix_induced: false
    component: goal-tree agenda
    disposition: fixed
    summary: "The same as CL-3; Codex called it Major."
  - id: CX-3
    severity: Minor
    aim: deliverable
    fix_induced: false
    component: goal-tree agenda
    disposition: fixed
    summary: "A missing or empty log is not said over a snapshot that holds no agenda; the row's sentence claims that it is."
```

Both halves read `fac778adb` and both say NOT CONVERGED. I checked each finding by reading `agenda_gap`, `agenda_context`, `agenda_note` and `_agenda_body_lines`.
Both ran matrices of snapshot and log states and found no other false statement.

**CL-1 holds, and it is the one that matters.** A finished or stale plan is the usual reason to record the next agenda. `agenda_context` does not look at `agenda_gap`,
so it prints a remedy that has been carried out. Ruling: over any `agenda_gap`, neither the stale line nor the done line gives a remedy; the facts in both lines stay.
This includes a gap that says the log was not read or is missing: that line already tells the reader what to run.

**CL-2 and CX-1: the row is narrowed, the code stays.** NEEDS YOU lists what waits on the owner. A snapshot whose agenda is still current takes nothing from that list,
and the agenda section names the newer agenda in every state. Both halves agree that what NEEDS YOU prints is not false. Codex asks for the note in every state; that would put
a line about the assistant's work under a heading for the owner's.

**CL-3 and CX-2 hold.** `newer` is said only where the held agenda is in the log. A snapshot with no agenda says "the newest agenda". Minor: it needs a log that was put back.

**CX-3: the row is narrowed, the code stays.** A snapshot with no agenda over a log with none has nothing that could be missing, and a new project is in that state on each run;
the docstring says so. The row's sentence gets the same condition.

The fold goes to a fresh subagent: it adds a case and mutations. The sweep's price has 5 s to spare, so the fold must not raise the number of mutations for `scripts/goal-tree.py` above
what fits; it may replace one of this branch's own.

The next round is one half. The round cap: from the 4th bug hunt findings are filed unless a Blocker.
