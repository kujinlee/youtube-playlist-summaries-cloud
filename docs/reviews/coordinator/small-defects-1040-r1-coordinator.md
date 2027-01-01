# Small tooling defects: round 1 ruling (coordinator)

```yaml
round: 1
fixes_nontrivial: true
subject: small-defects-1040
halves:
  claude: ran
  codex: ran
findings:
  - id: CX1-1
    severity: Major
    aim: deliverable
    fix_induced: false
    component: the reader of workflow jobs
    disposition: fixed
    summary: "The last job's block runs on into a top-level key that follows `jobs:`, so a pin there counts for the job."
  - id: CX1-2
    severity: Minor
    aim: deliverable
    fix_induced: false
    component: the base of the count guard
    disposition: fixed
    summary: "An empty base gives an empty scope and exit 0."
  - id: CX1-3
    severity: Minor
    aim: deliverable
    fix_induced: false
    component: the start of Codex
    disposition: fixed
    summary: "A prompt too long for the command line ends in a traceback and exit 1, which says that Codex is unavailable."
  - id: CX1-4
    severity: Minor
    aim: deliverable
    fix_induced: true
    component: the title cache's cases
    disposition: declined
    summary: "Case 4.35 is NOT RUN as root."
  - id: CL1-1
    severity: Minor
    aim: deliverable
    fix_induced: true
    component: the start of Codex
    disposition: fixed
    summary: "A `codex` for another processor, or a link to itself, still ends in a traceback and no verdict."
  - id: CL1-2
    severity: Minor
    aim: deliverable
    fix_induced: false
    component: the start of Codex
    disposition: fixed
    summary: "As CX1-3, and a NUL in the prompt does the same."
  - id: CL1-3
    severity: Minor
    aim: deliverable
    fix_induced: false
    component: the base of the count guard
    disposition: fixed
    summary: "As CX1-2; a base that reads as an option does the same, or writes a file."
  - id: CL1-4
    severity: Minor
    aim: deliverable
    fix_induced: true
    component: the reader of workflow jobs
    disposition: fixed
    summary: "The docstring of `job_lines` in gates-for-pr.py states a bound that is gone."
  - id: CL1-5
    severity: Minor
    aim: deliverable
    fix_induced: false
    component: the reader of workflow jobs
    disposition: fixed
    summary: "A line that holds only a tab ends the `jobs:` block, and the jobs after it are missed without a word."
  - id: CL1-6
    severity: Minor
    aim: deliverable
    fix_induced: true
    component: the title cache
    disposition: fixed
    summary: "The docstring says that a damaged file holds no title to keep; one bad entry makes the whole file damaged."
  - id: CL1-7
    severity: Minor
    aim: deliverable
    fix_induced: true
    component: git started by batch-ci
    disposition: fixed
    summary: "The bound names one of the three things `ssh` can ask for at the terminal."
```

Both halves on 24c3df326: Codex NOT CONVERGED (two Blockers, two Majors by its own severities), Claude CONVERGED with seven Minors. Ten are fixed, one is declined.

**CX1-1, a Blocker by Codex, a Major here.** Its first half does not hold: a quoted job key is refused (exit 2), as Codex's own trial shows, so no pin goes unchecked. Its second half does: it is the other end of backlog #1043. A pin under a top-level key after `jobs:` counts for the last job, as one before it did. Fixed with CL1-5 in the same function.

**CX1-2 and CL1-3.** Older than the branch, but the same defect as backlog #1040: a base that names nothing gives an empty scope and passes. The base is resolved first, and one that is no commit is CANNOT RUN.

**CX1-3, CL1-1 and CL1-2.** What cannot be started because of the prompt is a fault on this side: exit 2. Every other start error is a `codex` that cannot be used: exit 1 and a verdict.

**CX1-4, declined.** Case 4.34 raises the same error inside the child and so holds for root; 4.35 adds the real file mode, which does not stop root. CI does not run as root. A suite that says NOT RUN there says what is so.

**CL1-4, CL1-6, CL1-7.** Three sentences that say what is no longer so, or too much.
