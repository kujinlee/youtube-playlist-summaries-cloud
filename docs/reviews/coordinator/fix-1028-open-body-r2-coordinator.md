# Backlog #1028 open-body redesign: round 2 ruling (coordinator)

```yaml
round: 2
fixes_nontrivial: true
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
    disposition: fixed
    summary: "the case for positional parameters does not hold the length form, so a reader that refuses it there stays green"
```

REVIEW GAP: claude — alternation (rounds 2 and later run one half; this round is Codex's)

Codex: NOT CONVERGED at `e5e6ff371` on one MINOR; it ran the suite whole, 1116 of 1116, and found nothing wrong in the reader.

- CX-1: fixed. The length form joins the case's list, with a mutation that refuses `#` before a positional parameter.

Thrashing or prose floor? By the rule, thrashing in the suite's coverage: round 1's CX-2 and this finding are each a gap in a
case that the change before it wrote. The reader itself had no finding this round.
