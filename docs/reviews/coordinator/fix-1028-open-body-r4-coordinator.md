# Backlog #1028 (open-body reader of the capacity hook): round 4 ruling (coordinator)

```yaml
round: 4
fixes_nontrivial: false
subject: fix-1028-open-body
halves:
  codex: ran
  claude: "GAP: alternation"
findings:
  - id: CX-1
    severity: Low
    aim: deliverable
    fix_induced: true
    component: suite-coverage
    disposition: declined
    summary: "a case name says every form of the parameter expansion while its table is a sample"
```

REVIEW GAP: claude — alternation (rounds 2 and later run one half; this round is Codex's)

Codex: NOT CONVERGED (1 MINOR, no BLOCKER). This is the fourth bug hunt, so the round cap applies.

- CX-1: declined. The case name does claim more than its table holds, as Codex says. The comment directly above it states
  that both tables are samples and names what is left out, a subscript of two or more digits among them. The name is also
  the text the mutation manifest matches on, so changing it is an edit to the suite after its last review round, for no
  change in what is tested. The name dates from the round 1 fold (fef9f55e1), not from round 3's.

What Codex ran: the whole suite, 1116 of 1116. On bash 3.2, 1,593 accepted expansions ran no marker-writing stand-in.
Against a281863b7, the 20 changed verdicts of 1,038 sampled commands all had a colon after a caret or a comma, which is
round 3's fix. What it could not establish: that each new mutation turns only its named case red (its scratch copies lacked
fixture files), and that no accepted expansion can hide a brace under every parameter value. Both stay unproven here; CI's
mutation run answers whether each entry is killed by its named case.

Thrashing or prose floor? Prose floor for this round: its one finding is about a name, not about what the reader accepts.
The earlier thrashing on suite-coverage is answered in
docs/reviews/architecture-review-2026-12-24-fix-1028-suite-coverage.md.
