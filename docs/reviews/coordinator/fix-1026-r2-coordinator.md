# Backlog #1026 (readers of the split verify job): round 2 ruling (coordinator)

```yaml
round: 2
fixes_nontrivial: true
subject: fix-1026
halves:
  codex: ran
  claude: "GAP: alternation"
findings:
  - id: CX-1
    severity: Low
    aim: deliverable
    fix_induced: true
    component: yaml-reader
    disposition: declined
    summary: "a plain value continued on the next line by a quote or a bracket is refused as unreadable though it is valid YAML"
  - id: CX-2
    severity: Low
    aim: deliverable
    fix_induced: false
    component: yaml-reader
    disposition: declined
    summary: "job_blocks takes the first line at indent 2 with a job's name, even one under a top-level key before jobs"
  - id: CX-3
    severity: Low
    aim: deliverable
    fix_induced: true
    component: self-tests
    disposition: fixed
    summary: "two inputs of the CL-1 case stay red without the key they are named for, because their base already holds the open quote"
```

REVIEW GAP: claude — alternation (rounds 2 and later run one half; this round is Codex's)

Codex: NOT CONVERGED on 3 MINOR; it ran both suites green: 100 of 100 and 145 of 145.

The coordinator read the code for all three. The limit was decided before the round: an input that only a hostile author would
write is stated as a bound, not patched, because a line reader is not a YAML parser and each patch adds a reader of its own.

Rulings:

- CX-1: declined, stated as a bound in `open_value_problems`' docstring. The refusal is loud, the fix is to put the text on
  one line, and no workflow here has such a value.
- CX-2: declined in this change, and filed as backlog #1043. `check-python-pin.py`'s `job_blocks` is older than this change and
  this change does not touch it. What this change got wrong is one sentence: `job_lines`' docstring says it reads every line
  `job_blocks` could take for a job's, which is untrue for a key placed before `jobs:`. That sentence is corrected.
- CX-3: fixed. Each named input must show that its own key is in the text and that the text without the open quote is refused
  for that key, or be renamed for what it does show.

The one loosening answer that is a finding (a self-test step with `continue-on-error: false # safe` passes where master
refused it) is the change's own purpose: the comment is not part of the value, and `false` is the harmless value.
