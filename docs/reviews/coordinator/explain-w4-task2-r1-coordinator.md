# Explain wave 4, Task 2: round 1 ruling (coordinator)

```yaml
round: 1
fixes_nontrivial: true
subject: explain-w4-task2
halves:
  claude: ran
  codex: ran
findings:
  - id: CX-1
    severity: Blocker
    aim: deliverable
    fix_induced: false
    component: page guard
    disposition: fixed
    summary: "A worktree without the registration overwrites the served page although its main checkout has a runner."
  - id: CX-2
    severity: High
    aim: deliverable
    fix_induced: false
    component: cases of cut 1
    disposition: fixed
    summary: "The runner's case reads a printed path; no page or fragment is written in it."
  - id: CX-3
    severity: Minor
    aim: deliverable
    fix_induced: false
    component: spend log
    disposition: declined
    summary: "The spend-log rows of the task are not there."
  - id: CL-1
    severity: Minor
    aim: deliverable
    fix_induced: false
    component: cases of cut 1
    disposition: fixed
    summary: "No case holds that the project's own page root is made only when the page is ready."
  - id: CL-2
    severity: Minor
    aim: deliverable
    fix_induced: false
    component: page guard
    disposition: fixed
    summary: "In a project with no runner and no page root set, the page in the home folder is replaced, whoever built it."
  - id: CL-3
    severity: Minor
    aim: deliverable
    fix_induced: false
    component: options
    disposition: declined
    summary: "The short forms --prin, --pri and --pr of --print are ambiguous now."
```

Both halves read `bd3e7595e`. Claude: CONVERGED, three Minors. Codex: NOT CONVERGED, one Blocker, one Major, one Minor.

**CX-1, fixed.** The two halves differ, and Codex is right. The Claude half held that a worktree of this repository always has the registration, since the file is tracked. It is tracked, but a branch that removes or renames it, or a half-finished merge, has none, and backlog #610 exists because a run came from an unusual tree. The old guard asked nothing of the tree that runs. A runner registered in the running tree OR in the main checkout now refuses, and a registration in either that cannot be read refuses in words. The main checkout is already known at that place, since the log lives there.

**CX-2, fixed.** The case is to show the page, its fragment and the failure marker where the server reads them, written through the runner's own launch.

**CX-3, declined.** The coordinator writes those rows from the harness's records, and the section they go in arrives with PR #828.

**CL-1, fixed** by one more run in the case that makes the page root.

**CL-2, fixed in words only.** The home is the features page's rule and the approved spec chose it. The comment above the guard claims more than that, and is corrected.

**CL-3, declined.** No caller uses a short form, and argparse refuses an ambiguous one in words.

`check-selftest-counts.py` ended with exit 2 for the Claude half in a full local run and it did not note which suite; the fold runs it for each changed script, and CI runs it whole.

The guard is more than a line and its cases need a second tree, so a fresh agent writes the fixes. Round 2 goes to Codex.
