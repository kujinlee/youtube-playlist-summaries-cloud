# The written case list of `check-features.py` after backlog #1145: round 2 ruling (coordinator)

REVIEW GAP: claude — alternation

```yaml
round: 2
fixes_nontrivial: false
subject: small-defects-1154
halves:
  claude: gap
  codex: ran
findings:
  - id: CX2-1
    severity: Minor
    aim: instrument
    fix_induced: false
    component: the written case list of check-features.py in W3_SUITE_LISTS
    disposition: declined
    summary: "The list gate accepts the suite of 167 cases that the list of 157 refused."
```

Codex alone, on 8532a594a: NOT CONVERGED, one finding it calls a Blocker. **Ruled: no defect, declined; no code changes, and the loop ends here.**

**CX2-1.** The observation is right, and Codex itself calls it the intended effect of the commit. It is not a loosening. The rule asks that the suite prints exactly the names on the list, so a list that gains ten names requires ten more. I ran `w3_suite_here_rule` on the suite's real output, with the list of 157 and with the list of 167:

| Suite's output | List of 157 | List of 167 |
|---|---|---|
| 157 cases (the ten of backlog #1145 taken out) | accepts | refuses |
| 167 cases | refuses | accepts |
| 166 cases (one of the ten taken out) | refuses | refuses |

The suite grew in backlog #1145, and the list was not written with it: that was the red of `verify-2` on PR #837. Codex's own fix, the old list, brings that red back.

**Flagged lines.** Of 41, Codex answers 40 "not a loosening"; 3df5dc3bd59d is the line `"written": 167`, answered by the table above.

**The bet is held** after the ruling: nothing above Minor.

**Not checked by this round:** the mutation sweep (CI runs it).

**Thrashing or prose floor?** Neither: round 1 and round 2 read different changes, and no finding came from a fold.
