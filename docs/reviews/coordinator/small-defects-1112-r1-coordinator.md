# Wave checker and compaction capture: round 1 ruling (coordinator)

```yaml
round: 1
fixes_nontrivial: true
subject: small-defects-1112
halves:
  claude: ran
  codex: ran
findings:
  - id: CX1-1
    severity: Minor
    aim: deliverable
    fix_induced: false
    component: the port check of the wave checker
    disposition: declined
    summary: "A port that was still held just before the 5 s limit and is let go before the last try is said to be free."
  - id: CX1-2
    severity: Major
    aim: deliverable
    fix_induced: false
    component: the case with a port let go late
    disposition: fixed
    summary: "If the teardown raises and no more connection can be made, the helper thread of the case waits for ever and the suite hangs."
  - id: CX1-3
    severity: Minor
    aim: deliverable
    fix_induced: false
    component: the damaged files of the compaction capture
    disposition: fixed
    summary: "A transcript line passed over for its nesting is not mentioned in the capture."
  - id: CL1-3
    severity: Minor
    aim: deliverable
    fix_induced: false
    component: the damaged files of the compaction capture
    disposition: fixed
    summary: "The same as CX1-3; origin/master said that the words were not captured."
  - id: CX1-4
    severity: Minor
    aim: deliverable
    fix_induced: false
    component: the damaged files of the compaction capture
    disposition: fixed
    summary: "A receipt with a time that cannot be shown is said to have none."
  - id: CL1-4
    severity: Minor
    aim: deliverable
    fix_induced: false
    component: the damaged files of the compaction capture
    disposition: fixed
    summary: "The same as CX1-4, and the same wrong reason for an earlier whole capture."
  - id: CL1-1
    severity: Minor
    aim: deliverable
    fix_induced: false
    component: the damaged files of the compaction capture
    disposition: fixed
    summary: "One prompt that ends in half a character (a lone surrogate) loses the whole capture."
  - id: CL1-2
    severity: Minor
    aim: deliverable
    fix_induced: false
    component: the damaged files of the compaction capture
    disposition: fixed
    summary: "A receipt's session, or a snapshot's nonce, that is a deeply nested list stops the restore."
  - id: CL1-5
    severity: Minor
    aim: deliverable
    fix_induced: false
    component: the wave checker under an unusual temp folder
    disposition: filed
    summary: "Eight of the 518 cases fail when TMPDIR holds a space, on the base too."
```

Both halves on 1346fc196: Codex NOT CONVERGED, Claude CONVERGED. Claude ran all 12 new or changed mutations, and each dies through the case it names.

**CX1-1, a Blocker by Codex, declined.** This is what row 1112 asks for. The question is whether the port is free for the next step, and a port let go by the last look is free. A port that is still held at the last look is still reported. Both flagged ids, 7e2a18af52ac and c103a75293a5, are this finding: no gate passes with a port that is held.

**CX1-2, a Blocker by Codex, a Major here:** a suite that hangs is red in CI, and nothing wrong passes. It needs a teardown that raises and a machine that cannot open a connection.

**CL1-1 is older than this branch and is fixed here** because its effect is the largest: one broken prompt costs the capture of everything else.

**CL1-5 is filed** as a row of its own with the joint pull request of the small slices. Codex found it too.

**Thrashing or prose floor?** Neither: this is the first round.
