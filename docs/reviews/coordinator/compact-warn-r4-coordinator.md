# The early compaction warning and the one snapshot place: round 4 ruling (coordinator)

```yaml
round: 4
fixes_nontrivial: false
subject: compact-warn
halves:
  codex: ran
  claude: alternation
findings:
  - id: CX4-1
    severity: Minor
    aim: deliverable
    fix_induced: true
    component: leave_mark
    disposition: declined
    summary: "Dead marks stay while only unrelated sessions call; with 2,000 of them a call takes seconds."
  - id: CX4-2
    severity: Minor
    aim: deliverable
    fix_induced: true
    component: put_snapshot
    disposition: filed
    summary: "When an automatic capture gives way to a later manual one, its note that the mark could not be left is lost with it."
```

REVIEW GAP: claude — alternation

Codex alone read `7dbe58e1a` (the fold of round 3 and the merge of `waves-speed`): CONVERGED, two Minors. This is the 4th bug hunt,
so nothing is folded.

**CX4-1: declined.** The architecture review weighed this and accepted it. A mark is left once for each automatic compaction and is
removed by its owner's next call, so one stays only when its agent ends first. The next agent that takes a mark of its own removes
every dead one: run again on this head, a mark of 1970 of a session that is gone went with another session's own. 2,000 dead marks
need 2,000 agents that ended that way with no warned agent between them.

**CX4-2: filed as backlog #1114**, with the redesign that ends the class: a file of its own for each capture, as for each mark.
`put_snapshot` had a finding caused by a fix in round 3 (CL3-2) and has one again. No third repair is made to it here; the row says
that the next change to it is that redesign. The review of the marks
(`architecture-review-2026-12-28-compaction-mark.md`) did not read this function; the one convened after this ruling did
(`architecture-review-2026-12-28-compaction-capture.md`): KEEP.

**Loosening answers given as a finding, each read by hand:**
- `748fc131db87`: false. The line builds the world of the self-test's own cases; it does not precompile. The launcher that does is used
  by self-test fixtures only, and an acceptance run takes the server from the tree it is given. Round 6 of `waves-speed` answered the
  same line "not a loosening".
- `5d21e41be14b`: ruled in round 1: accepted, it is what backlog #1105 asks for. The earlier capture is shown under a heading that
  gives its time, below the reason why the newest is not shown.
- `6327afb197dc` and `07ae49352b79`: not a loosening. Run with a folder in the place of `whole.md`: the hook says NOT CAPTURED, CANNOT
  RUN; the restore says NOT CAPTURED twice, with both reasons, and shows no old text as the newest. Nothing wrong is let through; a
  capture is refused, aloud, in a state no code here makes.
