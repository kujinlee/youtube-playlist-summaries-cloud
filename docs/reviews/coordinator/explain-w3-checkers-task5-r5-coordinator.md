# Explain wave 3 checkers, Task 5: round 5 ruling (coordinator)

```yaml
round: 5
fixes_nontrivial: false
subject: explain-w3-checkers-task5
halves:
  codex: ran
  claude: alternation
findings:
  - id: CX5-1
    severity: Major
    aim: deliverable
    fix_induced: true
    component: real-tree cases
    disposition: filed
    summary: "A page that shows a count and the no-area sentence for one node passes the real-tree cases."
```

REVIEW GAP: claude — alternation

Codex alone read head `d5861e1e6`, the last round the cap allows: not converged, one Major.

**CX5-1, filed as backlog #1100.** It is a gap in a test, not a fault in the page: the reviewer had to change `gaps_html` to show both texts, and no input makes the code on this branch do so. So it is not a Blocker, and round 5 files what it finds. It is caused by the round 4 fold: before it, `no_area` read the sentence off the rendered index, and an added sentence on a node with an area made its literal comparison fail. The round 4 ruling did not notice that loss.

**Loosening answers f147366b062d and d1afff47f247, declined** as in rounds 2 and 4: Task 2's change, which spec C1 asks for.

**The bet held:** no Blocker.

**Thrashing or prose floor?** Thrashing. Rounds 4 and 5 each hold a finding the fold before caused, in one component, real-tree cases. Each fold moved one question between the two cases and lost another. A Phase 6 architecture review is convened on that component, and this task does not merge before it has answered.
