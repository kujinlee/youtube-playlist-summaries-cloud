# Three small defects (backlog #1152, backlog #1151, backlog #1053): round 7 ruling (coordinator)

REVIEW GAP: claude — alternation: round 7 is the Codex half alone.

```yaml
round: 7
fixes_nontrivial: true
subject: small-defects-1152
halves:
  claude: gap
  codex: ran
findings:
  - id: CX7-1
    severity: Blocker
    aim: instrument
    fix_induced: true
    component: the self-test of transcript_browser.py
    disposition: fixed
    summary: "The new function between the isolated block and the suite's body hides the body from check-fixture-git-isolation.py, so a second way to the body that is not isolated is no longer refused."
  - id: CX7-2
    severity: Major
    aim: instrument
    fix_induced: true
    component: the self-test of transcript_browser.py
    disposition: fixed
    summary: "child_span is tested with 2 s on both sides, so a literal 2 in it survives."
  - id: CX7-3
    severity: Major
    aim: instrument
    fix_induced: true
    component: the self-test of transcript_browser.py
    disposition: declined
    summary: "Case P12 gives a killed group 2 s and not 5 to read empty; shown with an imitated group that lives 3 s."
  - id: CX7-4
    severity: Major
    aim: instrument
    fix_induced: true
    component: the self-test of transcript_browser.py
    disposition: fixed
    summary: "The text says the suite runs with 2 s, and case P18 uses 0.6 s."
```

Codex on f9388de69: NOT CONVERGED, one Blocker and three Majors. **Ruled: CX7-1, CX7-2 and CX7-4 fixed, by another design; CX7-3 declined.**

**CX7-1 is right, and it is the coordinator's own fix of the same hour.** Shown again here: with a function that returns `_self_test_body()` added to the file, the check answers 0 at f9388de69, and refuses it at ae44dd2ee and now.

**The other design.** `end_pass` reads a constant of its own, PASS_DRAIN, which is KILL_DRAIN in the program. The suite sets it to 2 s in the block that already saves and restores its other values. No function stands between the isolated block and the body (CX7-1). `child_span`, the one call to the model and all that is made from KILL_DRAIN keep 5 s, so the span cases test the real value again (CX7-2), and the comment of CL6-1 is right again: its part of backlog #1153 is taken out. The new comment names `end_pass` and no longer the whole suite (CX7-4).

**CX7-3, declined.** Round 6 measured the longest kill phase over all about 120 ended passes, the 40 forking groups of P12 among them: 0.022 s on macOS under load and 0.031 s in Linux on half a processor. 2 s is about 65 times that.

**The bet is lost:** a gate had become weaker.

**Flagged lines.** All 41 "not a loosening"; CX7-1, which is one, was found by reading and not by that list.

**Thrashing or prose floor?** All four come from round 6's change, and CL6-1 of round 6 came from it too, so this is the sign to watch. The answer is the redesign above, which removes the cause and adds nothing to test. If round 8 finds a fault that this change made, the work stops for an architecture review.
