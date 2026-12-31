# Explain wave 4, Tasks 3 to 11 joined: round 5 ruling (coordinator)

```yaml
round: 5
fixes_nontrivial: true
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
    disposition: fixed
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

Claude on baac5cabe: NOT CONVERGED, no Blocker, one Major. Both fixed in one commit.

**CL5-2** was seen by the coordinator's own mutation run too. The branch name of the case is now one that still splits when it is not quoted, so the case is reached and goes red.

**CL5-1, fixed although the cap would let it stand.** The command that a reader is told to run could delete the other branches of a remote. The cost is a prefix: the command gives the full name of the branch, `refs/heads/<name>`. The three obeyed commands of the case hold it, and one mutation takes it away.

**Thrashing?** Round 4's finding was in the lookup of the default branch, and the architecture review answered that one. Both of these are in the message that review rewrote, a different sentence, found once. Neither says that the lookup or its repair is wrong, and the reviewer held every other claim: the line-by-line reading of the scripts, this repository's shape, the documents, and 58 flagged lines, none a loosening.

**The reviewer gave no verdict on eight mutations** (too slow on the loaded Mac). CI's sweep runs all of them.
