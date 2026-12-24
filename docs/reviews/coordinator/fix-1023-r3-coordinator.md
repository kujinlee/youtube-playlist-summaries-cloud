# Backlog #1023 and #1027 (stand-in servers that outlive the suite): round 3 ruling (coordinator)

```yaml
round: 3
fixes_nontrivial: true
subject: fix-1023
halves:
  codex: "GAP: alternation"
  claude: ran
findings:
  - id: CL-1
    severity: Medium
    aim: deliverable
    fix_induced: false
    component: server-lifeline
    disposition: fixed
    summary: "a suite killed while its node listener runs leaves that listener alive with no limit"
  - id: CL-2
    severity: Low
    aim: deliverable
    fix_induced: false
    component: suite-lifeline
    disposition: fixed
    summary: "the Lifeline docstring says every stand-in server holds the suite's lifeline, and the Python listener and the claimer's daemon do not"
```

REVIEW GAP: codex — alternation (rounds 2 and later run one half; this round is Claude's)

Claude: NOT CONVERGED on 1 MEDIUM, 1 LOW; it ran the suite, 313 of 313, and killed it ten times without finding a server alive.

Rulings:

- CL-1: fixed. The `node` listener gets the 60 s limit its Python sibling in the same function already has. It cannot
  hold the lifeline without a second implementation of it in another language.
- CL-2: fixed. The docstring says which servers hold the suite's lifeline and that a `listener` ends by its own 60 s limit.

`fix_induced` is false for both. CL-1 is older than this work. CL-2's sentence came with the round 1 fold and not with
round 2's, and the rule asks about the previous round's own fix. The reviewer says the same in both findings.
