# Explain wave 4, Tasks 3 to 11 joined: round 5 ruling (coordinator)

```yaml
round: 5
fixes_nontrivial: false
subject: explain-w4-joined
halves:
  claude: ran
  codex: alternation
findings:
  - id: CL5-1
    severity: Minor
    aim: deliverable
    fix_induced: true
    component: the message about a branch that origin lacks
    disposition: filed
    summary: "A default branch whose name begins with a dash is read as an option by the printed command."
  - id: CL5-2
    severity: Major
    aim: deliverable
    fix_induced: true
    component: a mutation of that message
    disposition: fixed
    summary: "The mutation that takes the quoting away ends the suite with a ValueError and never names its case."
```

REVIEW GAP: codex — alternation

Claude on baac5cabe: NOT CONVERGED, no Blocker, one Major.

**CL5-2, fixed.** It was seen by the coordinator's own mutation run too. The branch name of the case is now one that still splits when it is not quoted (two quotes in place of one), so the case is reached and goes red. The fix is trivial: two strings of the self-test, no production line.

**CL5-1, filed: backlog #1137.** The command that a reader is told to run can delete other branches of a remote, but only for a remote whose default branch is named like a git option and is then gone. A fix was written and committed (51dd94b7e), and taken out again: this was the fifth bug hunt, the cap gives a changed production line no further reader, and this sentence was wrong four times when it was changed.

**Thrashing?** Round 4's finding was in the lookup of the default branch, and the architecture review answered that one. Both of these are in the message that review rewrote, a different sentence, found once. Neither says that the lookup or its repair is wrong, and the reviewer held every other claim: the line-by-line reading of the scripts, this repository's shape, the documents, and 58 flagged lines, none a loosening.

**The reviewer gave no verdict on eight mutations** (too slow on the loaded Mac). CI's sweep runs all of them.
