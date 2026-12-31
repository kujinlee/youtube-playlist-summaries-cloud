# Backlog #1129 and #1130, the capture before a compaction: round 4 ruling (coordinator)

```yaml
round: 4
fixes_nontrivial: false
subject: compaction-capture-1129
halves:
  claude: alternation
  codex: ran
findings:
  - id: CX4-1
    severity: Major
    aim: deliverable
    fix_induced: false
    component: the owner's words
    disposition: filed
    summary: "Command tags typed by hand, nested or without a slash name, are rewritten and can lose a name."
  - id: CX4-2
    severity: Major
    aim: deliverable
    fix_induced: false
    component: the owner's words
    disposition: filed
    summary: "A paste notice inside a command-message element is dropped with that element."
```

REVIEW GAP: claude — alternation

Codex alone, on the design that the architecture review gave. No Blocker. From the 4th hunt a finding is filed unless it is a Blocker, so the loop ends here and no code changes after this round.

**CX4-1, filed.** True, by the review's own trial: a tag pair around ordinary words loses the tags, and a name nested in the message element is taken in place of the real one. The parser did the same before the last repair. The harness writes the three elements side by side with a slash name; no transcript with another shape was shown. The docstring's sentence (any other text is handed back as it is) is too wide for these two shapes, and the backlog row says so.

**CX4-2, filed.** True, and also older than the last repair. The pasted content stays hidden; what is lost is the notice that something was pasted. It needs a paste inside the element that the harness writes itself.

Both go into one backlog row, backlog #1132, in the pull request of this branch, after master is merged in: the numbers up to 1131 are taken on another branch.

**Thrashing: NO.** Neither finding was caused by the last repair.

**Loosening.** The first line: as ruled in round 2, it is what backlog #1130 asks for. The other two: not a loosening, agreed.
