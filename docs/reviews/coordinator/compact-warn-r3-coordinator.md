# The early compaction warning and the one snapshot place: round 3 ruling (coordinator)

```yaml
round: 3
fixes_nontrivial: true
subject: compact-warn
halves:
  claude: ran
  codex: alternation
findings:
  - id: CL3-1
    severity: Minor
    aim: deliverable
    fix_induced: true
    component: take_mark
    disposition: fixed
    summary: "Two calls of one agent at once can both tell one mark: on APFS two overlapping unlinks of one name can both succeed."
  - id: CL3-2
    severity: Minor
    aim: deliverable
    fix_induced: true
    component: put_snapshot
    disposition: fixed
    summary: "Of two overlapping captures of one agent the older can replace the newer whole one, and the stated bound does not cover it."
  - id: CL3-3
    severity: Minor
    aim: deliverable
    fix_induced: false
    component: live_since
    disposition: fixed
    summary: "A mark with a huge number or deeply nested JSON stops every warning and every automatic capture, and is never removed."
```

REVIEW GAP: codex — alternation

Claude alone read `20b53950f`: CONVERGED, three Minors, all accepted.

**CL3-1 is ruled under `take_mark`**, although the line now stands in `remove_marks`: it is the same mechanism, which call takes a
mark, that rounds 1 and 2 were about. Two rounds in a row, 2 and 3, have a finding there that the fix before it caused. That is the
arming condition, so an ARCHITECTURE REVIEW of this one component comes before the fold. Its first question: must exactly one call
tell? The warning told twice costs a few lines of context, and the warning lost costs what the feature is for.

**CL3-2 and CL3-3** have an exact fix in the review, tried there. They are folded with what the architecture review decides.

The bet of round 2 was that no race between cleanup and owner would be found. It held; the race found is between two calls of the
owner.

**Changed by the coordinator in the review file:** its title and its line `Reviewed head:` changed places, because the recorder
reads the head from the first line only. No word is different.
