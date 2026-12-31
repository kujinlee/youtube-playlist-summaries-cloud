# Backlogs #1123, #1124, #1076: round 1 ruling (coordinator)

```yaml
round: 1
fixes_nontrivial: true
subject: small-defects-1123
halves:
  claude: ran
  codex: ran
findings:
  - id: CX1-1
    severity: Blocker
    aim: deliverable
    fix_induced: false
    component: the compaction check
    disposition: declined
    summary: "A notice naming the placeholder model no longer holds the compaction of a 200k model at a setting of 300,000."
  - id: CX1-2
    severity: Major
    aim: deliverable
    fix_induced: false
    component: the plan the stalled-work check judges
    disposition: fixed
    summary: "A pipe at the agenda log's path hangs the hook."
  - id: CX1-3
    severity: Major
    aim: deliverable
    fix_induced: false
    component: the plan the stalled-work check judges
    disposition: fixed
    summary: "Merges that the snapshot lists from after the new plan are dropped when the clock moved back."
  - id: CX1-4
    severity: Major
    aim: deliverable
    fix_induced: false
    component: the plan the stalled-work check judges
    disposition: fixed
    summary: "A plan over 24 h old whose steps are all done is called stale, and the bound does not say so."
  - id: CL1-1
    severity: Major
    aim: deliverable
    fix_induced: false
    component: the plan the stalled-work check judges
    disposition: fixed
    summary: "A new plan with a step that names a pull request is never judged: KeyError."
  - id: CL1-2
    severity: Major
    aim: deliverable
    fix_induced: false
    component: the plan the stalled-work check judges
    disposition: fixed
    summary: "The same as CX1-2, found by the other reader."
  - id: CL1-3
    severity: Minor
    aim: deliverable
    fix_induced: false
    component: the plan the stalled-work check judges
    disposition: fixed
    summary: "A repaired log's older plan is judged clear although nobody listed the merges after it."
  - id: CL1-4
    severity: Minor
    aim: deliverable
    fix_induced: false
    component: the plan the stalled-work check judges
    disposition: fixed
    summary: "The same as CX1-4, found by the other reader."
```

Both halves on cb201ea15: NOT CONVERGED. Seven of the eight findings folded in one commit; one declined.

**CX1-1, declined: not a loosening.** The hold that master gave in this case was the defect of backlog #1124. After a reply of a 200k model, a notice naming `<synthetic>` (no model at all) made the check guess a limit of 1M and hold the compaction of a session that has no room above 200k. The row's own words are "Fails if: either row changes the size, the model or the decision". A real model in the notice is still read: the second half of the same case. No transcript held such a notice when the row was filed (0 of 3,045), and the Claude half found no different answer over 1,423 transcripts. It ruled the same question "not a loosening".

**CL1-1 was the one that mattered.** 35 of the 64 plans in this repository's agenda log raised; after the fold 0 of 64 do. Every plan in the first cases named a backlog row only.

**The merges (CX1-3, CL1-3)** have one rule now: those the snapshot lists from after the new plan count for it; when the plan is older than the snapshot and its list starts later, or there is none, the missing ones are a NOTE.

**CX1-4, CL1-4:** the words, not the behaviour. A plan over 24 h old that is all done needs a new plan as well, which is what the line advises; the bound in the docstring now says it.

Eight mutations added, two re-bound; every plan of the real log judged once by hand.
