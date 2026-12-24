# Backlog #1023 and #1027 (test servers that outlive a killed suite): round 4 ruling (coordinator)

```yaml
round: 4
fixes_nontrivial: false
subject: fix-1023
halves:
  codex: ran
  claude: "GAP: alternation"
findings:
  - id: CX-1
    severity: High
    aim: deliverable
    fix_induced: true
    component: listener-limit-case
    disposition: declined
    summary: "the listener lifetime case times from before the start, so a slow start can hide a listener that ended before its limit"
```

REVIEW GAP: claude — alternation (rounds 2 and later run one half; this round is Codex's)

Codex: NOT CONVERGED (1 MAJOR). It ran the suite whole, 315 of 315, and killed it at 5, 25 and 50 s: nothing was left
130 s later. This is the fourth bug hunt, so the round cap applies, and nothing here is a BLOCKER.

- CX-1: declined. The weakness is real and is in the lower half of the case only: `lived at least the limit`. The case is
  there for the upper half, that a listener nobody ends does end, and that half is measured from the exit itself. A
  listener that ended early leaks nothing. One that ended before a case was done with it turns that case red: `listener`
  waits for its port to answer, and the teardown cases then need it alive to stop it. The probe reached the wrong
  answer only with a listener set to 0.01 s and a delay of 0.6 s added to the parent.

Not checked by this round, in Codex's own words: a kill aimed at `real_server` or `real_claim`, the shipped server's
stated BOUND.

Thrashing or prose floor? Neither: CX-1 is in the case the round 3 fold added, and round 3's own findings came from no
fold, so there are not two such rounds in a row.
