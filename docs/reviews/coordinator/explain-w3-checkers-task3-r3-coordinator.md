# Explain wave 3 checkers, Task 3: round 3 ruling (coordinator)

```yaml
round: 3
fixes_nontrivial: false
subject: explain-w3-checkers-task3
halves:
  codex: alternation
  claude: ran
findings:
  - id: CL3-1
    severity: Minor
    aim: deliverable
    fix_induced: false
    component: anchors suite rules
    disposition: declined
    summary: "Five mutations of the wave 3 rules turn more cases red than the one they name."
```

REVIEW GAP: codex — alternation

The Claude half alone read head `1f0071abc`: converged, one Minor. It made 21 real edits of the suite and judged each by both targets; every edit turned the right one red, and the unedited control was met on both.

**CL3-1, declined.** The harness asks that the case an entry names goes red exactly once, and it does in all five. Other cases go red too because one reader serves several rules. Listing those cases in `expect` would tie each entry to cases it is not about.

**Thrashing or prose floor?** Neither: the finding is not caused by a fold, and nothing is folded. Rounds 2 and 3 both folded nothing, so the loop is closed.
