# Backlog #1088 and #1103, two loose wave 3 targets and a stalled-work case: round 2 ruling (coordinator)

```yaml
round: 2
fixes_nontrivial: false
subject: w3-small-1088
halves:
  codex: ran
  claude: alternation
findings:
  - id: CX-1
    severity: Minor
    aim: deliverable
    fix_induced: false
    component: check-explain-waves kept_line
    disposition: declined
    summary: "The reason is compared by how it begins, so a second diagnosis added after it is accepted."
```

REVIEW GAP: claude — alternation

Codex read `4f3086368`: CONVERGED, one Minor. The fold of round 1 holds: the three `expect` lines are the whole case names,
and all six entries of backlog #1088 were proven credited by exact name before the commit.

**CX-1, declined.** True as measured, on a line made by hand. The target exists to refuse the WRONG reason for a failure, and
it does: each reason must begin the line. To pass wrongly the generator would have to print the right diagnosis and then a
contradicting one in the same line. Its reasons end in text that varies (the composer's own output after exit 3), so an exact
match would need a second rule per way to guard a line no code writes.

Nothing is folded. Round 1 folded, so round 3 is owed, by Claude alone.

**NOT RUN:** `check-explain-waves.py --wave 3 --run --only w3-mutations-grew`; anything on Linux.
