# Backlog #1026 (readers of the split verify job): round 3 ruling (coordinator)

```yaml
round: 3
fixes_nontrivial: true
subject: fix-1026
halves:
  claude: ran
  codex: "GAP: alternation"
findings:
  - id: CL-1
    severity: High
    aim: deliverable
    fix_induced: true
    component: self-tests
    disposition: fixed
    summary: "the round 2 refusal of a missing if-always unbinds an older mutation, whose case looks only at whether the answer is None, so it survives"
  - id: CL-2
    severity: High
    aim: deliverable
    fix_induced: true
    component: self-tests
    disposition: fixed
    summary: "the round 1 fold hands one job's lines to the step reader, so the mutation that searches past the job's end no longer reaches its case and survives"
  - id: CL-3
    severity: Low
    aim: deliverable
    fix_induced: true
    component: growth-ledger
    disposition: fixed
    summary: "the round 2 fold added a mutation and no growth row, so the head is 6 s past its allowance"
  - id: CL-4
    severity: Low
    aim: deliverable
    fix_induced: false
    component: yaml-reader
    disposition: fixed
    summary: "a quoted or spaced masking key on a job or step is not seen, and the docstring's bound does not say so"
  - id: CL-5
    severity: Low
    aim: deliverable
    fix_induced: false
    component: yaml-reader
    disposition: fixed
    summary: "a trailing comment on some step lines is refused, once with a sentence that is untrue"
```

REVIEW GAP: codex — alternation (rounds 2 and later run one half; this round is Claude's)

Claude: NOT CONVERGED at `0b6cd1b91`; both suites green, 100 of 100 and 145 of 145. It found no workflow that `gates-for-pr.py` accepts
wrongly outside the stated bounds, over 31,086 random edits read beside a real YAML parser.

Rulings:

- CL-1 and CL-2: fixed in the suite. Neither is a hole in the readers: each is a mutation that a fold left without a case.
- CL-3: fixed, one row, computed after the others.
- CL-4: fixed as one sentence in the docstring's bound. The limit set before round 2 stands: text only a hostile author would
  write is stated, not patched.
- CL-5: fixed. A trailing comment is ordinary text, so it is dropped before a step line is compared, by the function that
  already does it for job keys.

Thrashing or prose floor? Thrashing, in the self-tests: round 2's CX-3 and this round's CL-1 and CL-2 are each a case that an
earlier fold weakened. An architecture review of that component is owed before the fold is built.
