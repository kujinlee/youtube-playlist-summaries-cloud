# Explain wave 3 checkers, Task 3: round 2 ruling (coordinator)

```yaml
round: 2
fixes_nontrivial: false
subject: explain-w3-checkers-task3
halves:
  codex: ran
  claude: alternation
findings:
  - id: CX2-1
    severity: Minor
    aim: deliverable
    fix_induced: false
    component: anchors suite rules
    disposition: declined
    summary: "A list that is missing or names a case twice is refused without saying where the lists are."
  - id: CX2-2
    severity: Minor
    aim: deliverable
    fix_induced: true
    component: anchors suite rules
    disposition: declined
    summary: "The changed cases do not hold the pointer for a name that is off the list."
```

REVIEW GAP: claude — alternation

Codex alone read head `837b09786` and converged with two Minors. It compared both rules before and after the fold on 4,000 generated inputs: they pass and fail alike on each, so only words changed. Eleven of the C3 mutations still die by the case they name, and the merge of Task 2 lost no line.

**CX2-1, declined.** Both refusals are right and say what is wrong. The pointer is a help for the common case, a case added or renamed in the suite, where the reader edits another file and does not know the lists. The two shapes named here arise only in an edit of the lists themselves.

**CX2-2, declined.** One helper adds the pointer for every trouble it joins, and three cases hold its words. A fault that drops it for one kind only would cost a reader a search, and no refusal would be lost.

**Loosening answers f147366b062d, d1afff47f247 and 644986bc2d5a, declined.** A plain run that passes where a project keeps neither goal-tree file is Task 2's change, which came in with the merge; spec C1 asks for it, and Task 2's own rounds ruled on it.

**Thrashing or prose floor?** Prose floor: both findings are about the words of a refusal. Nothing is folded. `check-review-decision.py` still asks for a third round, because the fixes of round 1 were not trivial; Claude alone runs it, first on what this round left unchecked.
