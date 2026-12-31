# Small defects 1131, 1132, 1135: round 4 ruling (coordinator)

```yaml
round: 4
fixes_nontrivial: false
subject: small-defects-1131
halves:
  claude: alternation
  codex: ran
findings:
  - id: CX4-1
    severity: Major
    aim: deliverable
    fix_induced: true
    component: which path is the home folder's page
    disposition: declined
    summary: "A preview that is a hard link to the served page is refused, though the build would replace only the preview."
  - id: CX4-2
    severity: Major
    aim: deliverable
    fix_induced: true
    component: which path is the home folder's page
    disposition: declined
    summary: "A page that vanishes between the two looks at it ends the command in a traceback."
  - id: CX4-3
    severity: Minor
    aim: deliverable
    fix_induced: false
    component: the merges of the compaction capture
    disposition: declined
    summary: "A malformed merge log is read where master refused it, if the fault stands after the first 1,000 characters."
  - id: CX4-4
    severity: Minor
    aim: deliverable
    fix_induced: false
    component: the sweep line of the state report
    disposition: declined
    summary: "The state report does not ask for red sweeps in a project without the workflow, so a failed question is not reported."
```

REVIEW GAP: claude — alternation

Codex on 737f25ae4: NOT CONVERGED. From the fourth bug hunt only a Blocker holds a change back (docs/review-method.md, section 0 Q4c); none of these is one, and each is declined for its own reason.

**CX4-1.** True, and the safe side: the run is refused, nothing is written, and the message names another way. Nobody makes a preview as a hard link of the page it is a preview of.

**CX4-2.** The page would have to vanish in the instant between `exists` and `samefile`. Nothing is written then, and the next run answers. Codex made the call raise; it did not see it happen.

**CX4-3.** The first half, a prefix before the first record, is CX2-2 of round 2 of w4-t13-and-defects, declined there. The timestamp is the same case: the log is the output of the hook's own git command, no way is known for git to write either, and the cut keeps a long log from being read whole.

**CX4-4.** The wanted behaviour of explain wave 4 Task 11: a project without the nightly workflow is not asked about its runs. The marker is looked for in this checkout and in the main one.
