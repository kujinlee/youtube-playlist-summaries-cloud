# Backlogs #1127, #1126, #1133, #1137 and #1122: round 1 ruling (coordinator)

```yaml
round: 1
fixes_nontrivial: true
subject: small-defects-1127
halves:
  claude: ran
  codex: ran
findings:
  - id: CX1-1
    severity: Major
    aim: deliverable
    fix_induced: false
    component: the start-up line on the handoff's age
    disposition: fixed
    summary: "One commit subject of 120 MB takes the line past its bound of four seconds."
  - id: CX1-2
    severity: Major
    aim: deliverable
    fix_induced: false
    component: a printed command read back by the program it is for
    disposition: fixed
    summary: "A worktree path with a colon is read back by the watchdog as a path and a transcript."
  - id: CL1-1
    severity: Major
    aim: deliverable
    fix_induced: false
    component: a printed command read back by the program it is for
    disposition: fixed
    summary: "The printed push names no destination, so a setting of the clone can send it to another branch."
  - id: CL1-2
    severity: Minor
    aim: deliverable
    fix_induced: false
    component: a printed command read back by the program it is for
    disposition: fixed
    summary: "A builder that was read and cannot be observed is left out of the printed command without a word."
  - id: CL1-3
    severity: Minor
    aim: deliverable
    fix_induced: false
    component: a printed command read back by the program it is for
    disposition: fixed
    summary: "The same as CX1-2, with an id that holds an equals sign as well."
  - id: CL1-4
    severity: Minor
    aim: deliverable
    fix_induced: false
    component: the start-up line on the handoff's age
    disposition: declined
    summary: "A grafts file that skips commits makes the count too small without a word."
```

Claude and Codex on 444e974c0: both NOT CONVERGED.

**CL1-1, fixed.** The command names both sides, refs/heads/x:refs/heads/x. The fold obeyed the old text in three clones (push.default=upstream, and a mapping in remote.origin.push) and saw another branch change; with the new text only the named branch changes. The case of backlog #1137 now sets both.

**CX1-2, CL1-2 and CL1-3, fixed as one rule:** the printed command holds only the pairs that the watchdog's own parser reads back unchanged. Every other builder is listed below it as NOT WATCHED with its path and the reason.

**CX1-1, fixed.** At most 1,000 characters of a commit's record are kept, and git's failure text is cut the same way. The case checks the length that reaches the cleaning, not the clock.

**CL1-4, declined.** Git deprecated the grafts file, the gap was there before this branch, and the reader called declining enough.

**Open:** Codex left several flagged places of a gate without an answer. Claude's half answered not a loosening at each. Round 2 asks for every one of them.
