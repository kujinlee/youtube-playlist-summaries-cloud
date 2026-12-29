# Explain wave 3 checkers, Task 5: round 4 ruling (coordinator)

```yaml
round: 4
fixes_nontrivial: true
subject: explain-w3-checkers-task5
halves:
  codex: ran
  claude: alternation
findings:
  - id: CX4-1
    severity: Blocker
    aim: deliverable
    fix_induced: true
    component: real-tree cases
    disposition: fixed
    summary: "A backlog row placed under a node hides a tree edit that the case on nodes without an area is meant to catch."
```

REVIEW GAP: claude — alternation

Codex alone read head `dbbe44ceb`: not converged, one Major.

**CX4-1, fixed, and recorded as a Blocker.** From the 4th bug hunt a finding is filed unless it passes the round cap's three tests. This one passes them: a concrete input gives a false green (give `cloud-sync` an area and place row 75 under it), the reviewer ran it on this head, and the fix is local. The round 3 fold opened the gap: `no_area` took the rendered page and the backlog together, so a row could answer for a tree edit. Now each case asks one question. `no_area` compares the tree alone with its literal list, and no backlog row can change its answer. `counts` alone checks what the page shows. The `unclaimed` name the last fold added is gone.

Measured in a staged copy. Green, 132/132: the unchanged tree, and row 75 moved to `cloud-sync`. Red in `no_area`, each with and without a row placed there: `cloud-sync` given an area, and a new node without one. Red in `counts`: the sentence on every node, the sentence on none, and the band clause taken out of the page's predicate with the row moved. Red in `no_area`: the walk to an ancestor's area broken.

**Loosening answers f147366b062d and d1afff47f247, declined** as in round 2: Task 2's change, which spec C1 asks for.

**The bet failed:** a finding of Major was not expected.

**Thrashing or prose floor?** Neither by the rule: rounds 2 and 4 each hold a finding the fold before caused, round 3 does not. It is close, so the fix takes the mixed question out and adds no exception.

FOLD: coordinator — CX4-1 names its exact fix (compare the literal list with the tree's own areas, and keep the check of the rendered sentence apart); one case and its comment change and nothing else is touched. Round 5 goes to Codex and is the last.
