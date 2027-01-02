# Three small defects (backlog #1152, backlog #1151, backlog #1053): round 8 ruling (coordinator)

REVIEW GAP: codex — alternation: round 8 is the Claude half alone.

```yaml
round: 8
fixes_nontrivial: false
subject: small-defects-1152
halves:
  claude: ran
  codex: gap
findings:
  - id: CL8-1
    severity: Minor
    aim: instrument
    fix_induced: true
    component: the self-test of transcript_browser.py
    disposition: filed
    summary: "No case reads the value that PASS_DRAIN has in the program, because the suite sets it before its first case."
  - id: CL8-2
    severity: Minor
    aim: instrument
    fix_induced: true
    component: the self-test of transcript_browser.py
    disposition: filed
    summary: "The name of case P18 and the docstring of end_pass say KILL_DRAIN where the code now reads PASS_DRAIN."
```

Claude on e8f69a55c: CONVERGED, two Minors. **Ruled: both agreed and filed** under the round cap, as the third part of backlog #1153. No code changes after the review.

**Measured with this design, in Linux, with the mutation "`end_pass` does not ask /proc":** 327 s of 600, on a loaded Mac. Five mutations of `end_pass` were run by the reviewer: each is red through the case it names.

**The bet is held:** no finding above Minor, and only `end_pass` sees 2 s.

**A row of the decision log is corrected.** The bet before round 7 named the unit of round 6 and the route `accrete` a second time, which the log does not allow for one unit. What round 7 was about is the function that was put around the suite's body, so the row now names that.

**Thrashing or prose floor?** Thrashing, by the letter of the rule: rounds 7 and 8 both hold findings that the fix before them made, in one component. That the two of round 8 are Minors does not take it away. So an architecture review of this one component is held before the request is pushed: `docs/reviews/coordinator/architecture-review-2027-01-01-transcript-suite-drain.md`.
