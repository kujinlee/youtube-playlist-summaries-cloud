# The small-tools branch (backlog #1143, #1144, #1145, #1058): round 2 ruling (coordinator)

REVIEW GAP: claude — alternation: round 2 is the Codex half alone, round 3 is the Claude half.

```yaml
round: 2
fixes_nontrivial: true
subject: small-tools-joint
halves:
  claude: gap
  codex: ran
findings:
  - id: CX2-1
    severity: Major
    aim: deliverable
    fix_induced: true
    component: what --add stores
    disposition: fixed
    summary: "The note on a missing heading loads check-features.py after the entry is written, so a failure there is reported although the entry is stored."
```

Codex on cfb8cb59a: NOT CONVERGED, and by its own words incomplete: of the nine claims it tested a part of one.

**CX2-1, fixed.** It takes a script that loads four times and fails the fifth, so nobody is likely to meet it. But the order was wrong and round 1's fix brought it: the note is now worked out before the write, and a failure in it stores nothing. A failure at a later load before the write ends in a traceback with nothing stored; that is loud and stays.

**Seen in the review, not a finding:** `--done` removes the entry and then returns 2 when `goal-tree.py` is not there. Both lines are printed. The master branch does the same.

**What this round did not settle.** Claims A, B, C, E, F, G, H and I have no answer, above all the new rule for built case names (backlog #1143). Round 3 is the Claude half and starts there. This round counts toward the cap all the same.

**Thrashing or prose floor?** Neither: one finding in a round that hardly looked.
