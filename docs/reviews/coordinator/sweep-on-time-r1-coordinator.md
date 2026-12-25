# Full sweep started at night (backlog #1070): round 1 ruling (coordinator)

```yaml
round: 1
fixes_nontrivial: true
subject: sweep-on-time
halves:
  codex: ran
  claude: ran
findings:
  - id: CX-1
    severity: BLOCKER
    aim: deliverable
    fix_induced: false
    component: start-full-sweep.py due()
    disposition: fixed
    summary: "a run with no status, or one GitHub does not use, read as a sweep in flight, so none was started"
  - id: CX-2
    severity: MAJOR
    aim: deliverable
    fix_induced: false
    component: start-full-sweep.py due()
    disposition: fixed
    summary: "the list was capped at 20 with no sign that it was cut off"
  - id: CX-3
    severity: MAJOR
    aim: deliverable
    fix_induced: false
    component: ci-capacity.py light runs
    disposition: fixed
    summary: "a CI run dispatched on any branch was labeled the nightly sweep"
  - id: CX-4
    severity: MINOR
    aim: deliverable
    fix_induced: false
    component: gates-for-pr.py
    disposition: declined
    summary: "the self-test now accepts the dispatch expression: that is the intended change"
  - id: CL-1
    severity: MINOR
    aim: deliverable
    fix_induced: false
    component: prose
    disposition: fixed
    summary: "ci.yml said the dispatch is never in the heavy group; one sent on a batch branch would be"
  - id: CL-2
    severity: MINOR
    aim: deliverable
    fix_induced: false
    component: ci-capacity.py light runs
    disposition: fixed
    summary: "the same as CX-3"
  - id: CL-3
    severity: MINOR
    aim: deliverable
    fix_induced: false
    component: start-full-sweep.py due()
    disposition: fixed
    summary: "the same as CX-1, and a start time in the future read as none is due"
  - id: CL-4
    severity: MINOR
    aim: deliverable
    fix_induced: false
    component: start-full-sweep.py due()
    disposition: fixed
    summary: "a red sweep re-run to green counts for the starter and not for the stale alarm: now stated"
  - id: CL-5
    severity: MINOR
    aim: deliverable
    fix_induced: false
    component: prose
    disposition: fixed
    summary: "prose that still described the schedule"
```

FOLD: coordinator — each finding names its fix, the edits stay inside what they name, the anchors were resolved again after them, and
round 2 is an independent half.

**One real hole, found by both halves: "cannot read" could look like "nothing to do".** `due()` now knows GitHub's own status and conclusion
words; anything else, a contradiction between the two, a start time in the future, or a full page of runs with none past the window is
CANNOT RUN (exit 2). Five new cases, ten new mutations.

**CL-1 is answered in the comments, not in the expression.** Guarding the batch arm with an event test means teaching the strict group parser a new
form. Nothing in the repository dispatches ci.yml on a batch branch, and such a run turns both required checks red. The comments in ci.yml and beside
the drift grid now say that it would join the group and is not counted.

**CL-4 is stated, not changed.** Counting only first attempts would start another six-hour sweep after a re-run had already gone green.

**CL-5, what stays:** `sweep-costs.py --fit` still prints the label `schedule` for the nightly's limit; the comment on that constant says what it means.
The "~38 h" bound still holds and its derivation is rewritten: a merge just after one night's start, then a night when the machine slept and the
fallback cron ran late.

**Claude's 20 flagged lines answered `finding:`** are not in this change. The review places them in the branch's base (`0ed6500e8`); they are answered where that work is merged.
