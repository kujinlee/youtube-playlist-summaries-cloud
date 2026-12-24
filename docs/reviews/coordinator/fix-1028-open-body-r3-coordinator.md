# Backlog #1028 open-body redesign: round 3 ruling (coordinator)

```yaml
round: 3
fixes_nontrivial: true
subject: fix-1028-open-body
halves:
  codex: "GAP: alternation"
  claude: ran
findings:
  - id: CL-1
    severity: High
    aim: deliverable
    fix_induced: false
    component: parameter-list
    disposition: fixed
    summary: "on bash 3.2 a colon after the ^ or , operator is a substring offset, and the parameter list reads it"
  - id: CL-2
    severity: High
    aim: deliverable
    fix_induced: false
    component: test-flags
    disposition: declined
    summary: "test and [ accept a -v held in an expansion, a decoded escape or a brace list, which newer bash evaluates"
  - id: CL-3
    severity: Low
    aim: deliverable
    fix_induced: true
    component: suite-coverage
    disposition: fixed
    summary: "the tables do not hold every text the parameter list reads, and six unsafe one-step changes stay green"
```

REVIEW GAP: codex — alternation (rounds 2 and later run one half; this round is Claude's)

Claude: NOT CONVERGED at `a281863b7` on two MAJORs; it ran the suite whole, 1116 of 1116. Both give the same answer at
`d45095a5d`, so this branch brought in neither.

- CL-1: fixed. It breaks the sentence this branch wrote above the parameter list, and it runs on the shell this machine
  uses. The case-changing operators are read only without a `:` after them.
- CL-2: declined in this change, and filed as backlog #1046. This diff does not touch the clause, `/bin/bash` here does not
  evaluate it, and nobody types it by accident. The fix has a cost to measure first (`[ "$x" = y ]` beside a trigger).
- CL-3: fixed. The six inputs become rows, and the comment says the tables are samples and names what they leave out. No
  claim of completeness is made again.

Thrashing or prose floor? By the rule, thrashing in the suite's coverage, for a second time: the tables that answered round
2 carry a comment that claims more than they hold. The design review of 12-24 (`fix-1028-suite-coverage`) already looked at
this component and kept the reader. What was wrong here is the claim, so the claim goes. A pattern reads an unbounded set of
texts, and a finite table cannot hold it.
