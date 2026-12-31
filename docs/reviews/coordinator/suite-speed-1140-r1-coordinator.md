# Faster self-tests of goal-tree.py and session-state.py (backlog #1140): round 1 ruling (coordinator)

```yaml
round: 1
fixes_nontrivial: true
subject: suite-speed-1140
halves:
  claude: ran
  codex: ran
findings:
  - id: CX1-1
    severity: Major
    aim: deliverable
    fix_induced: false
    component: the composer in the suite's own process
    disposition: fixed
    summary: "The added case compares the in-process composer with fixed values, never with a real child."
  - id: CL1-1
    severity: Minor
    aim: deliverable
    fix_induced: false
    component: the composer in the suite's own process
    disposition: fixed
    summary: "The same finding; an argparse refusal carries the calling script's name."
  - id: CL1-2
    severity: Minor
    aim: deliverable
    fix_induced: false
    component: the composer in the suite's own process
    disposition: fixed
    summary: "No case of its own covers the answers of git that are given again."
```

Claude on 3f877c7a2: CONVERGED, two Minors. Codex: NOT CONVERGED, one Major.

- CX1-1 and CL1-1: one small script now ends in eight ways, in process and as a real child, and exit code, output and the last line on stderr are compared. The in-process run also gets the composer's own `sys.argv`, so a refusal has the right name. The script stands for the composer: a composer that itself asks whether it is a module would still differ, and nothing here looks for that.
- CL1-2: a case of its own: which questions git answers once, and which are asked each time.
- Six defects planted in `_composed_here` were each red through these cases. The suite: 1235/1235; the three cases also on Python 3.12.

What reads this fold: the join review of `w4-t13-and-defects`.
