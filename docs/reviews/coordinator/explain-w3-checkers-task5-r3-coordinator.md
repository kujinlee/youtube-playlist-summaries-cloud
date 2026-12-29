# Explain wave 3 checkers, Task 5: round 3 ruling (coordinator)

```yaml
round: 3
fixes_nontrivial: true
subject: explain-w3-checkers-task5
halves:
  codex: ran
  claude: alternation
findings:
  - id: CX3-1
    severity: Blocker
    aim: deliverable
    fix_induced: false
    component: real-tree cases
    disposition: fixed
    summary: "A backlog row placed by an epic link under a node that claims no area turns two real-tree cases red though the page is right."
```

REVIEW GAP: claude — alternation

Codex alone read head `428a5eec5`: not converged, one Blocker.

**CX3-1, fixed.** Such a node shows its count, as the page's own rule says, but the case still wanted the sentence, and the literal list of nodes without an area wanted it too. Both cases are older than this branch (master holds the same two expectations), so any pull request that placed such a row would have gone red. Now `counts` wants the count when the node has a row, and `no_area` keeps a listed node that shows a count for that reason. Measured in a staged copy with the reviewer's edit (row 75 moved to `cloud-sync`): 132/132, as on the unchanged backlog. The rule is written out in the case, not asked of the page's predicate: with the band clause taken out of `claims_no_area` and the row moved, the case is red. With today's backlog no row sits under such a node, so that fault is not seen by this suite. That was so before.

**Loosening answers f147366b062d and d1afff47f247, declined** as in round 2: Task 2's change, which spec C1 asks for.

**The bet failed:** no Blocker was expected. It is not about the round 2 fold.

**Thrashing or prose floor?** Neither. The finding is older than the branch.

FOLD: coordinator — CX3-1 names both cases and the fix; the two expectations and their comment change and nothing else is touched. Round 4 goes to Codex.
