# Explain plugin wave 3, checkers spec: round 3 ruling (coordinator)

```yaml
round: 3
fixes_nontrivial: true
subject: spec-explain-wave-3-checkers
halves:
  codex: ran
  claude: "GAP: alternation"
findings:
  - id: CX-1
    severity: High
    aim: deliverable
    fix_induced: false
    component: done-items
    disposition: fixed
    summary: "no situation of C2 gives a duplicate slug, so a cut that skips that rule with no goal tree would pass"
  - id: CX-2
    severity: High
    aim: deliverable
    fix_induced: false
    component: done-items
    disposition: fixed
    summary: "C2 fails a run whose output lacks the words column A gives, and situation 10 gives words that must be absent"
```

REVIEW GAP: claude — alternation (rounds 2 and later run one half; this round is Codex's)

All 39 fact rows ran and reproduced. Both findings are accepted.

**Fix-caused or not.** The field asks whether the previous round's fix caused the finding, and the round 2 fold wrote
neither text. For the record: the sentence of CX-2 was written by the round 1 fold. The duplicate slug of CX-1 was
missing from the text the split carried over as well, and the round 1 fold listed 26 situations without it. So the DEFER
written in the round 2 ruling does not fire. This is close to the line, and it is said here so that round 4 can weigh it.

What the fold must do:

- **CX-1.** List every rule and every refusal that `main` of `scripts/check-features.py` reaches, by the function that
  makes it, as a facts row. C2 then has a situation with neither goal-tree file for each of them, and one with both files,
  or says why a rule cannot be reached there. A duplicate slug is the missing one that was found; the list says whether
  it is the only one.
- **CX-2.** The failure rule names words that must be there and words that must not, and the column keeps them apart.
