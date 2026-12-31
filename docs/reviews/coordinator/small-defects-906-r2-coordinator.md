# Backlogs #906 and #1136: round 2 ruling (coordinator)

```yaml
round: 2
fixes_nontrivial: true
subject: small-defects-906
halves:
  codex: ran
  claude: alternation
findings:
  - id: CX2-1
    severity: Major
    aim: deliverable
    fix_induced: true
    component: what a case that no longer races the clock still sees
    disposition: declined
    summary: "The fetcher case fails when the machine pauses for more than a second in each of its three tries."
  - id: CX2-2
    severity: Major
    aim: deliverable
    fix_induced: false
    component: the guard against a clock in the suite
    disposition: fixed
    summary: "A fixed wait of an event given by keyword is not seen."
  - id: CX2-3
    severity: Major
    aim: deliverable
    fix_induced: true
    component: the guard against a clock in the suite
    disposition: declined
    summary: "A value saved in one function excuses the same name in another."
```

REVIEW GAP: claude — alternation

Codex on 5c0a5e425: NOT CONVERGED, three Major. Nothing was found wrong in production code.

**CX2-1, declined.** The ceiling of 1 s is the repair of CX1-1: without it a planted wait of 2 s of a kind nobody records passes. The case fails only when one short stretch takes over a second three times in a row; the plant put 1.1 s into each of them. That bound is written at the case.

**CX2-2, fixed** in 33ceaab8e: the guard reads the keyword too, and the spelling is one of its planted examples.

**CX2-3, declined as a repair, written down as a bound** in the same commit. The guard is a net for common mistakes and its docstring lists what it misses. Two functions that share the name of a saved module, one of them with a foreign value, is not a common mistake.

**Not checked by Codex:** most of claims A to F and the flagged places it left unanswered. Round 3 goes to a Claude reader with those first.
