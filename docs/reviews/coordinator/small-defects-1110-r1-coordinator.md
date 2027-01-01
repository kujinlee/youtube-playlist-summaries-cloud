# Small tooling defects (backlog #1110, #1111, #1061): round 1 ruling (coordinator)

```yaml
round: 1
fixes_nontrivial: false
subject: small-defects-1110
halves:
  claude: ran
  codex: ran
findings:
  - id: CX1-1
    severity: Minor
    aim: deliverable
    fix_induced: false
    component: what a split self-test shows of a green part
    disposition: declined
    summary: "Names of skipped cases past the last 20,000 characters are not shown."
  - id: CX1-2
    severity: Minor
    aim: deliverable
    fix_induced: false
    component: the cases of suite_parts.py
    disposition: fixed
    summary: "The name of case 2 states the rule from before backlog #1111."
```

Claude on 2761d135b: CONVERGED, no finding. Codex: NOT CONVERGED, on CX1-1.

- CX1-1: given as a Major, ruled a Minor and declined. The docstring of `scripts/suite_parts.py` states the limit for all that is shown, a line says how many characters were cut, and the count of skipped cases and the exit code stay right. It took 400 skipped cases with long names; the suites here skip a handful. The Claude half drove the same input and judged it a stated bound.
- CX1-2: fixed: the case and the mutation that names it now say "of a green part that ran every case".

The Claude half also saw that `check-sweep-growth.py` is 54 s short at this head. That comes from the joined earlier work, and the row is owed by the branch `w4-t13-and-defects`.
