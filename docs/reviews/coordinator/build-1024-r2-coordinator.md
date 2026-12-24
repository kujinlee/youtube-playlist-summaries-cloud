# Backlog #1024 (pre-CI gates in one command): round 2 ruling (coordinator)

```yaml
round: 2
fixes_nontrivial: true
subject: build-1024
halves:
  codex: ran
  claude: "GAP: alternation"
findings:
  - id: CX2-1
    severity: High
    aim: deliverable
    fix_induced: false
    component: plan
    disposition: fixed
    summary: "a second step under a setup step's name was dropped silently, whatever command it ran"
  - id: CX2-2
    severity: Low
    aim: deliverable
    fix_induced: false
    component: ci-capacity
    disposition: declined
    summary: "an empty verify needs list counts zero verify runners where master counted one"
```

REVIEW GAP: claude — alternation

Codex: NOT CONVERGED.

- CX2-1: true. `plan` skipped a repeat by name alone, while `gates-for-pr.py`'s `split_problems` exempts a setup step only
  by name AND command. The fold makes `plan` compare the command too; a different command under that name is an error or a
  line of its own, never silence.
- CX2-2 (from the loosening answers): the line is backlog #1021's, on master since PR #797, not this branch's change.
  `split_problems` refuses a `verify` that joins fewer than two halves, so CI cannot be green over an empty list. Declined.

Codex did not check every round 1 finding red-green, the `gh` exceptions, process cleanup, or the docstring claims. Round 3
(Claude half) is asked to.
