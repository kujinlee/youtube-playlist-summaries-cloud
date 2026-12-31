# Explain wave 4, Task 4: ruling on the behaviours review (coordinator)

```yaml
round: 1
fixes_nontrivial: true
subject: explain-w4-task4-behaviours
halves:
  codex: ran
  claude: gap
findings:
  - id: CX-1
    severity: Major
    aim: deliverable
    fix_induced: false
    component: task 4 page time
    disposition: fixed
    summary: "A page dated in the future counts as written by the run."
  - id: CX-2
    severity: Major
    aim: deliverable
    fix_induced: false
    component: task 4 row setup
    disposition: fixed
    summary: "No case shows that the row's own input was damaged or that the earlier snapshot is of the first thread."
  - id: CX-3
    severity: Major
    aim: deliverable
    fix_induced: false
    component: task 4 targets
    disposition: fixed
    summary: "The target of the main page does not ask for the exit code."
  - id: CX-4
    severity: Major
    aim: deliverable
    fix_induced: false
    component: task 4 targets
    disposition: declined
    summary: "A search for the word master refuses a project whose own data holds the word."
  - id: CX-5
    severity: Major
    aim: deliverable
    fix_induced: false
    component: task 4 follower
    disposition: fixed
    summary: "The follower's block, comments, shell signs, several named commands and repeated refusals are not specified."
  - id: CX-6
    severity: Major
    aim: deliverable
    fix_induced: false
    component: task 4 targets
    disposition: fixed
    summary: "A port number and a row number have no pattern, so the numbered rules could be refused or another port missed."
  - id: CX-7
    severity: Major
    aim: deliverable
    fix_induced: false
    component: task 4 targets
    disposition: fixed
    summary: "The conventions target accepts an input that is named and not explained."
  - id: CX-8
    severity: Major
    aim: deliverable
    fix_induced: false
    component: task 4 cases
    disposition: fixed
    summary: "No case goes through the thirteen rows field by field, and the five entries name no case."
  - id: CX-9
    severity: Major
    aim: deliverable
    fix_induced: false
    component: task 4 job time
    disposition: fixed
    summary: "The time of the new rows is not set against the cap of the job they run in."
```

REVIEW GAP: claude — the plan's footer asks one Codex review of the list of behaviours; the code itself gets both halves in round 1

**CX-1, fixed without a change to the spec.** The spec's "newer than the start" stays the demand. The instrument asks one thing more, that the time differs from the one read before the run, so an old page dated in the future is refused. Times are read in nanoseconds, and a run takes longer than the clock's step, so a page written in the same second is seen.

**CX-2, fixed** by the read-back of the damage, the check of the first page, and a control the review did not propose: a word that the undamaged world prints too cannot show the damage.

**CX-3, fixed** in the row.

**CX-4, declined.** The spec was approved with the plain search, and the search runs only in the world the instrument writes itself. A real project's data is never searched. What is needed is that the world holds no such word of its own, and a case now holds that. The line that begins with a warning sign is the spec's own test in the same world.

**CX-5, fixed** by refusing instead of supporting: the shipped file needs no shell sign, so the follower has none, and it stops when a refusal names a command it has already run.

**CX-6, fixed** by three patterns, with the texts that must pass.

**CX-7, fixed in part.** Each input needs a line of its own. Whether a sentence is true is a reader's work in Task 12's review, and the plan now says so instead of implying that the target holds it.

**CX-8, fixed** by one case over the records and by naming the five entries' cases.

**CX-9, fixed.** Measured on `PR #828` (run 52738340240): `verify-2` ran from 11:14:45 to 11:32:33 UTC, 17 min 48 s of 30 minutes.

**Not answered by the review:** its trial of the thirteen rows failed at the import (an older python3 in its scratch environment), so no cell was compared with the code. The plan already has the builder run each row by hand and report a cell that differs.

The loosening the answers name is Task 2's own change, ruled there; this review changes no code. The reviewed list is the plan's, before any code; it is corrected in the commit that carries this ruling.
