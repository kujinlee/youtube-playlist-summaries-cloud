# Wave checker and compaction capture: round 2 ruling (coordinator)

```yaml
round: 2
fixes_nontrivial: false
subject: small-defects-1112
halves:
  claude: alternation
  codex: ran
findings:
  - id: CX2-1
    severity: Minor
    aim: deliverable
    fix_induced: true
    component: the case with a port let go late
    disposition: fixed
    summary: "A pause of more than 10 s between the start of the helper and the teardown's first look makes the healthy case red."
  - id: CX2-2
    severity: Minor
    aim: deliverable
    fix_induced: false
    component: the damaged files of the compaction capture
    disposition: declined
    summary: "A record that spells its type with a JSON escape is skipped by the byte filter and not mentioned."
  - id: CX2-3
    severity: Minor
    aim: deliverable
    fix_induced: true
    component: the damaged files of the compaction capture
    disposition: declined
    summary: "A line that is torn and also nested too deeply is counted as passed over."
  - id: CX2-4
    severity: Minor
    aim: deliverable
    fix_induced: true
    component: the damaged files of the compaction capture
    disposition: declined
    summary: "At the smallest budget, 400 characters, the new sentence makes the owner's section 505 long."
```

REVIEW GAP: claude — alternation

Codex on c05cc25f9: NOT CONVERGED. Both flagged ids, 7e2a18af52ac and c103a75293a5: not a loosening.

**CX2-1, a Blocker by Codex, a Minor here:** it fails a healthy suite, never passes a broken one, and needs a pause of over 10 s at one place. The limit is now 60 s, one number. The helper still always ends. The case's own waits are not longer: the limit is only reached when nothing connects.

**CX2-2 declined.** The filter is origin/master's. Claude Code writes the type in plain letters; the one transcript of this project that holds the escaped spelling is this session's, which quotes the review.

**CX2-3 declined.** The line would have to be nested past the decoder's limit and torn at once. Too much is said then, not too little.

**CX2-4 declined.** The section gets less than its text only when the rest of the capture has used the room, and `snapshot` then cuts the whole to its limit with `fit`, which says what it cut. The same holds on origin/master for the sentence about turns that were not extracted.

No further round for this branch: one number changed. The review of the joined tree reads it again.

**Thrashing or prose floor?** Neither. CX2-1, CX2-3 and CX2-4 come from the fold of round 1, but round 1's findings did not come from a fold, so it is not the second round in a row.
