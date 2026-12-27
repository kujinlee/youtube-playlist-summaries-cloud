# Explain wave 3 Task 5: round 4 ruling (coordinator)

```yaml
round: 4
fixes_nontrivial: false
subject: explain-w3-task5
halves:
  codex: ran
  claude: REVIEW GAP: claude — alternation, round 4 is Codex's
findings:
  - id: CX-1
    severity: MINOR
    aim: deliverable
    fix_induced: false
    component: check-explain-waves.py
    disposition: filed
    summary: "a Ctrl-C between the built world and the try that removes its HOME leaves the HOME behind"
```

REVIEW GAP: claude — alternation

**CX-1, filed as backlog #1086, ruled MINOR (Codex said MAJOR).** Read in the code: `accept_world` removes the HOME for whatever stops it, and `accept_wave3` removes it
from its `try` on. Between the two are an assignment and a few function definitions, and only a Ctrl-C in that moment is not covered. What stays is one folder inside the
folder the caller named, never the reader's own HOME, and no verdict is wrong. Codex says it predates the round 3 guard, so it is not fix-induced. The coordinator did not
repeat Codex's trace.

This is the fourth bug hunt, so a finding below BLOCKER is filed (review-method, section 0, Q4c).

**The bet of round 3 is won:** Codex held the guard, its case and its mutation, and found nothing they broke.

**Thrashing or prose floor?** Neither any more: one finding, old, in a different place from rounds 2 and 3. The loop is closed. The loosening answers name no new loosening
that the earlier rulings do not answer.
