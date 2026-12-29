# The early compaction warning and the one snapshot place: round 5 ruling (coordinator)

```yaml
round: 5
fixes_nontrivial: false
subject: compact-warn
halves:
  codex: alternation
  claude: ran
findings:
  - id: CL5-1
    severity: Minor
    aim: deliverable
    fix_induced: false
    component: backlog row 1114
    disposition: filed
    summary: "The clean-up the row proposed would delete the file that the restore tells the agent to read."
  - id: CL5-2
    severity: Minor
    aim: deliverable
    fix_induced: false
    component: backlog row 1113
    disposition: filed
    summary: "The fix the row proposed does not stop a receipt with a huge or NaN epoch."
  - id: CL5-3
    severity: Minor
    aim: deliverable
    fix_induced: false
    component: round 4 ruling
    disposition: filed
    summary: "The round 4 ruling said that no architecture review had read put_snapshot; one has since."
```

REVIEW GAP: codex — alternation

Claude alone read `7dbe58e1a..f89c24a97`: a moved pin in `scripts/check-shipping-sets.py` and documents. CONVERGED, three Minors, all
about sentences. The pin holds: one edge gained, real, none lost, and no shipping set needs a change.

No code is changed by this round. The words the reviewer gave are in the two open backlog rows, 1113 and 1114, where the work they
describe is filed, and in the round 4 ruling. "filed" stands for all three; for CL5-3 the corrected sentence is the whole of it.
