# Explain wave 4, Task 12 (the conventions page): round 3 ruling (coordinator)

```yaml
round: 3
fixes_nontrivial: false
subject: explain-w4-task12
halves:
  claude: ran
  codex: alternation
findings:
  - id: CL3-1
    severity: Minor
    aim: deliverable
    fix_induced: true
    component: the conventions page
    disposition: fixed
    summary: "The row on a question with too few choices gives the words of one of its three states, and the page does not say that the choices follow with no blank line."
  - id: CL3-2
    severity: Minor
    aim: deliverable
    fix_induced: false
    component: the rule of the conventions page
    disposition: fixed
    summary: "The words of w4_paste promise a reader's shell; it is a bash that is not interactive, and zsh is not tried."
```

REVIEW GAP: codex — alternation

Claude on d0175080e: CONVERGED, no Blocker, no Major. Both findings fixed by words alone: one table row and one sentence of the page, one docstring. No code changed, so no further round is owed.

**Thrashing or prose floor?** Asked because rounds 2 and 3 both have a finding from the fold before them, in the page. Answer: the prose floor. The evidence, per finding: CX2-1 and CX2-2 (round 2, Major) were sentences that sent the reader to a file that is not there and named a wrong exit code; CL3-1 (round 3, Minor) is a row with the right exit code and the right result, exact for one of three messages. The findings went from "this is wrong" to "this could say more", and the reader of round 3 ran every row and reached a built page from an empty folder. The rule for an architecture review goes by the count, not by this answer, and `check-review-decision.py` asked for one, so it ran: docs/reviews/architecture-review-2026-12-31-conventions-page.md.

**Its answer: leave the page and its check as they are.** It built the one candidate, a check that holds each row's exit code to the runs, and refuted it by running it: that check passes round 2's wrong page and fails a right page worded another way. The two rows where the errors were have no state in the thirteen; two new states would cost about 17 s a run and catch one finding of three. It ran those two rows in six states: right as they stand. Taken as recommended, nothing changed.

**The bet of round 2 is won in its first two parts** (no Blocker; no example that passes the rule and fails when pasted, for the page as it is) **and lost in the third:** one sentence added by the fold was not exact.
