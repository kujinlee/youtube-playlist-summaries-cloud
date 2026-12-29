# Backlog #1041 and #1049, wrong pinned counts and a plan gate that cannot read its input: round 3 ruling (coordinator)

```yaml
round: 3
fixes_nontrivial: false
subject: plan-code-1041
halves:
  codex: alternation
  claude: ran
findings:
  - id: CL-1
    severity: Minor
    aim: deliverable
    fix_induced: false
    component: .claude/hooks/block-implementation-before-plan-gate.sh
    disposition: fixed
    summary: "python3 --version can pass while the python3 the hook runs fails, seen with a bad PYTHONHOME and with a broken json.py in the folder of the session."
```

REVIEW GAP: codex — alternation

Claude alone read `f6f27c8cd`: CONVERGED, one Minor.

**CL-1, right, and it corrects round 2.** That ruling declined CX-1 because the case needed a wrapper written for the probe. The
advice has the same fault with a real interpreter: a bad `PYTHONHOME`, or a `json.py` that does not load in the folder of the
session, passes `python3 --version` and fails the hook. The block itself is right in both. The message now names
`python3 -c 'import json'`, run in the same folder, in place of the version check.

FOLD: coordinator — the finding names the exact fix: one phrase of one message, no condition changed.

The loop closes here; the joined tree of the small branches gets a review round of its own, and that round reads this line.

**NOT RUN:** Linux and CI; this pull request's CI is the first run there.
