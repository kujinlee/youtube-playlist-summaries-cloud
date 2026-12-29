# Backlog #1088 and #1103, two loose wave 3 targets and a stalled-work case: round 3 ruling (coordinator)

```yaml
round: 3
fixes_nontrivial: false
subject: w3-small-1088
halves:
  codex: alternation
  claude: ran
findings:
  - id: CL-1
    severity: Minor
    aim: deliverable
    fix_induced: false
    component: coordinator rulings r1 and r2
    disposition: declined
    summary: "Round 1 counts twelve keys where the code makes eleven; round 2 says every reason ends in text that varies, and only the one after exit 3 does."
```

REVIEW GAP: codex — alternation

Claude read `94abbb593`: CONVERGED, one Minor, about the wording of the two earlier rulings and not the code.

**CL-1, right; corrected here and the filed rulings stay as written.** The matching has eleven keys on the real tree, since the
tray pair counts as one: the recursion stays as shallow as round 1 said. Of the three reasons only the one after exit 3 ends in
text that varies; the two after exit 0 are fixed. The refusal of round 2's CX-1 then rests on its other reason: the target
refuses a wrong reason, and no code writes a right diagnosis followed by a contradicting one.

`w3-mutations-grew`, not run in rounds 1 and 2, was run on the real tree in this round and is MET.

Nothing is folded, so the loop closes here.

**NOT RUN:** anything on Linux; this pull request's CI is the first run there.
