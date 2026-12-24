# Backlog #1033, #1034 and #1035: round 2 ruling (coordinator)

```yaml
round: 2
fixes_nontrivial: true
subject: fix-1033
halves:
  codex: ran
  claude: "GAP: alternation"
findings:
  - id: CX-1
    severity: High
    aim: deliverable
    fix_induced: false
    component: suite-evidence
    disposition: fixed
    summary: "the line that says there is nothing to check prints the --base value raw, so a value that spells a runner command reaches the CI log"
  - id: CX-2
    severity: Low
    aim: deliverable
    fix_induced: true
    component: self-tests
    disposition: fixed
    summary: "a self-test comment says only a timed-out suite's output still holds a carriage return, which the round 1 fix made untrue"
```

REVIEW GAP: claude — alternation (rounds 2 and later run one half; this round is Codex's)

Codex: NOT CONVERGED (1 MAJOR, 1 MINOR); it ran all three suites green: 126 of 126, 376 of 376, 391 of 391.

The coordinator read the code for both. CX-1 is true: of the three lines `main` prints when all is well, one quotes `--base`
without `neutral`. It was there before the round 1 fix, whose search for such values missed it. In practice the value
comes from this repository's own workflow, so nobody hostile writes it; the severity is left as the reviewer gave it.
CX-2 was caused by the round 1 fix: a suite's output is now read as bytes, so a suite that ended keeps its carriage
returns too. It is the first fix-caused finding in that component, so this is not thrashing.

Rulings:

- CX-1: the line goes through `neutral`, as the two beside it do, with one case that drives `main` with such a base and one
  mutation. The fold lists every print in the file outside the self-test, with the reason each is safe.
- CX-2: the comment is corrected. The fold greps for any other sentence that says so.
