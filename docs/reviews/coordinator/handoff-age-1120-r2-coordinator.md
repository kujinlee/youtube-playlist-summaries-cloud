# The handoff's age and the summary's text (backlog #1120, #1119): round 2 ruling (coordinator)

```yaml
round: 2
fixes_nontrivial: true
subject: handoff-age-1120
halves:
  codex: ran
  claude: alternation
findings:
  - id: CX2-1
    severity: Blocker
    aim: deliverable
    fix_induced: false
    component: handoff line
    disposition: fixed
    summary: "A replace ref can end the history at its tip, and git does not call that shallow, so the line reads a part as the whole."
  - id: CX2-2
    severity: High
    aim: deliverable
    fix_induced: false
    component: handoff line
    disposition: fixed
    summary: "A history of exactly the limit is said to be read in part."
  - id: CX2-3
    severity: High
    aim: deliverable
    fix_induced: false
    component: handoff line
    disposition: fixed
    summary: "The words for a partial reading say that the unread commits may be older, when one may be newer."
```

REVIEW GAP: claude — alternation

Codex read `52459b4e8`: NOT CONVERGED, one Blocker and two Majors. All three are accepted.

**The limit goes.** Round 1's Blocker and all three of these are about a history read in part, and the limit on the number of commits is what made a part ordinary. It buys nothing: the whole history (1040 commits, 110 KB) is read in 0.11 s, and the 4 s bound already turns a slow git into NOT READ. So the log is read whole, and only a shallow repository is still a part. CX2-2 has nothing left to be wrong about.

**CX2-1.** The log is read with `--no-replace-objects`, held by a case. The old `info/grafts` file is not handled: git has deprecated it and nothing here writes one.

**CX2-3.** The words are now "there may be more, not read; one may be newer".

The coordinator first patched the three findings one by one (the commit before this one), which kept the limit and read one commit more than it. The decision log refused a second patch of the same unit, rightly. Removing the limit is a design choice the review did not make, so a fresh agent writes it.

The bet in the decision log (no finding above Minor) is lost. Round 3 goes to the Claude half.
