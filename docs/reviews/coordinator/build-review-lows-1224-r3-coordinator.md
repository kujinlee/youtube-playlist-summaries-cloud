# Review tools (backlog #884, #885, #908, #930, #932, #934, #1052): round 3 ruling (coordinator)

```yaml
round: 3
fixes_nontrivial: false
subject: build-review-lows-1224
halves:
  claude: ran
  codex: "GAP: alternation"
findings:
  - id: CL-1
    severity: Medium
    aim: deliverable
    fix_induced: false
    component: git-words
    disposition: declined
    summary: "a features line is cut to 40 characters by its parser before the user part of an address is removed, so batch-ci plan can show part of a secret; filed as backlog #1062"
  - id: CL-2
    severity: Low
    aim: deliverable
    fix_induced: false
    component: git-words
    disposition: declined
    summary: "on a terminal a child git asks for a password and names the token in its prompt, outside the captured words; filed as backlog #1062"
  - id: CL-3
    severity: Low
    aim: deliverable
    fix_induced: false
    component: codex-wrapper
    disposition: declined
    summary: "a codex on the PATH that is not executable ends the wrapper in a traceback with no verdict file; filed as backlog #1062"
```

REVIEW GAP: codex — alternation

The Claude half ran seven suites green, and 32 changed mutations and 32 breaks of its own each went red.

**All three are declined on this branch and filed as backlog #1062; nothing is folded.** The reviewer found the same behaviour on the base for each, so the branch
makes none of them worse and closes the other places it names. Each needs an unusual input: an address with a password in
`docs/features.md`, a git that asks for a password on a terminal, or a `codex` file without its execute bit. Fixing them
here would open a further round on a component that has already had two folds.

**CL-1 is Medium, not MAJOR:** the words come from a tracked file of this repository, so whoever sees the message can
already read the secret in the file. Round 2's CX-2 was ruled the same way.

**One sentence of f7b92b308 is too strong.** Its message names one bound, a traceback. CL-1 and CL-2 are two more; this
ruling and backlog #1062 correct it.

**No Phase 6.** Nothing in this round was caused by round 2's fold.

**Not checked by this half:** no real `codex` was called, `check-review-recorded.py` was compared with the base by its two
deciding functions only, and some claims were read and not run (the review lists them).
