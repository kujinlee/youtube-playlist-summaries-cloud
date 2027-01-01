# Backlogs #1127, #1126, #1133, #1137 and #1122: round 3 ruling (coordinator)

```yaml
round: 3
fixes_nontrivial: false
subject: small-defects-1127
halves:
  claude: ran
  codex: alternation
findings:
  - id: CL3-1
    severity: Major
    aim: deliverable
    fix_induced: true
    component: the growth row
    disposition: fixed
    summary: "The row grants 235 s; the gate prices the added mutations 30 s higher and refuses the branch."
  - id: CL3-2
    severity: Minor
    aim: deliverable
    fix_induced: false
    component: a printed command read back by the program it is for
    disposition: declined
    summary: "A window of 4.500000000000001 minutes is printed as 4.5."
  - id: CL3-3
    severity: Minor
    aim: deliverable
    fix_induced: false
    component: a printed command read back by the program it is for
    disposition: declined
    summary: "A builder first read at the poll that meets the fault is not named in the report."
```

REVIEW GAP: codex — alternation

Claude on de8c88aeb: NOT CONVERGED, one Major. The code itself held on every claim.

**CL3-1, fixed** in b8bec4187: the row grants 265 s, and check-sweep-growth.py answers 0 on the committed tree. It is a number in a data row, read by the gate that judges it, so no further round reads it. For that reason fixes_nontrivial is false.

**CL3-2, declined.** Fifteen digits are printed; no person types a window that differs from its neighbour in the sixteenth.

**CL3-3, declined.** It is older than this change, and the report already warns that its list may be short.
