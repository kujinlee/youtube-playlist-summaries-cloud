# The early compaction warning and the one snapshot place: round 2 ruling (coordinator)

```yaml
round: 2
fixes_nontrivial: true
subject: compact-warn
halves:
  codex: ran
  claude: alternation
findings:
  - id: CX2-1
    severity: Major
    aim: deliverable
    fix_induced: true
    component: take_mark
    disposition: fixed
    summary: "Cleanup claims a name, and while it holds a fresh mark the owner's call finds none."
  - id: CX2-2
    severity: Minor
    aim: deliverable
    fix_induced: true
    component: .claude/hooks/compaction-warn.sh
    disposition: fixed
    summary: "The shell reads up to a NUL, so Python can get a changed payload and use up the mark."
```

REVIEW GAP: claude — alternation

Codex alone read `9ac9c0103`: NOT CONVERGED. Both findings are accepted, and both come from the round 1 fold.

**CX2-1: redesign, by removing the claim.** Round 1 offered two ways: a claim by rename, or a name of its own for each mark. The fold
took the claim. A claim needs a give-back, and a give-back has a time in which the mark cannot be seen. A second repair of it would
add a recovery for a claim whose process died. So the other way is taken instead: every mark is a new file with a name of its own,
nothing ever replaces a mark, and whoever removes one removes exactly the file it read. The owner takes all of its own marks and
tells once; of two calls at once, the one whose unlink succeeds tells. The claim, the give-back and their cases go.

**CX2-2.** No valid payload holds a NUL. A payload with one is not acted on: one line on stderr, exit 0, the mark stays.

**Loosening answer `5d21e41be14b`:** ruled in round 1: accepted, it is what backlog #1105 asks for.
