# Explain wave 3 checkers, Task 5: round 2 ruling (coordinator)

```yaml
round: 2
fixes_nontrivial: true
subject: explain-w3-checkers-task5
halves:
  codex: ran
  claude: alternation
findings:
  - id: CX2-1
    severity: Major
    aim: deliverable
    fix_induced: false
    component: real-tree cases
    disposition: fixed
    summary: "Rows lost alike from the card's band and from the count agree with each other, so the real-tree case stays green."
  - id: CX2-2
    severity: Minor
    aim: deliverable
    fix_induced: true
    component: real-tree cases
    disposition: fixed
    summary: "The new render call takes no fixed build time, so the case reads the clock."
  - id: CX2-3
    severity: Minor
    aim: deliverable
    fix_induced: false
    component: page suite mutations
    disposition: declined
    summary: "The renamed ADR mutation turns a second case red besides the one it names."
  - id: CX2-4
    severity: Minor
    aim: deliverable
    fix_induced: false
    component: check-features plain run
    disposition: declined
    summary: "A plain run passes where a project keeps neither goal-tree file."
```

REVIEW GAP: claude — alternation

Codex alone read head `25f4f639f`: not converged, one Major and three Minors.

**CX2-1, fixed.** The fault needs the same omission in two functions and is older than the round 1 fold, but the check that sees it exists already: `g7_refusal`, which the page builder runs on every real build, adds up the card headings and compares the sum with the distinct open rows read from the backlog. The case now runs it on the real page. Measured in a staged copy, with labels over 150 characters dropped: from the band only, from the count only, and from both, the case is red each time (383 counted against 594 open rows in the last); the unchanged suite is 132/132. A swap of one row for another within one severity is still not seen by this case; the case before it compares the collected rows by identity.

**CX2-2, fixed.** The call passes a fixed build time.

**CX2-3, declined.** The harness asks that the case a mutation names goes red, not that no other does. This one's edit writes the ADR files where nothing reads them, so the case on ADRs per node must go red too.

**CX2-4, declined, with loosening answers f147366b062d and d1afff47f247.** This is Task 2's change, which this branch is stacked on, and spec C1 asks for it.

**The bet failed:** at most one Minor was expected.

**Thrashing or prose floor?** Neither. One finding came from the round 1 fold (the clock); the Major is older than the branch.

FOLD: coordinator — CX2-2 names its exact fix, and CX2-1's fix is one call of a check the script already has; one case changes and nothing else is touched. Round 3 goes to Codex.
