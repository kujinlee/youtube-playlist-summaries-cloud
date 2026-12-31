# Explain wave 4 Task 13: round 1 ruling (coordinator)

```yaml
round: 1
fixes_nontrivial: true
subject: explain-w4-task13
halves:
  claude: ran
  codex: ran
findings:
  - id: CX1-1
    severity: Major
    aim: deliverable
    fix_induced: false
    component: what the clone targets read of the page
    disposition: fixed
    summary: "A page without its goal tree passes both clone targets."
  - id: CX1-2
    severity: Major
    aim: deliverable
    fix_induced: false
    component: what the clone targets read of the page
    disposition: fixed
    summary: "A page written by the command that refused is credited to the command it names."
  - id: CX1-3
    severity: Major
    aim: deliverable
    fix_induced: false
    component: the claim that the clone is isolated
    disposition: fixed
    summary: "A child of the clone can open a socket, while the text says it shares nothing."
  - id: CX1-4
    severity: Major
    aim: deliverable
    fix_induced: false
    component: what the suites target reads of a suite
    disposition: fixed
    summary: "A tally at the end of an unrelated line is read as the suite's own."
  - id: CX1-5
    severity: Major
    aim: deliverable
    fix_induced: false
    component: the time caps of the CI step and its job
    disposition: declined
    summary: "The step may not fit in the 30 minutes of its job."
  - id: CX1-6
    severity: Minor
    aim: deliverable
    fix_induced: false
    component: what the clone targets read of the page
    disposition: fixed
    summary: "A page whose time equals the start is read as newer."
  - id: CL1-1
    severity: Major
    aim: deliverable
    fix_induced: false
    component: the list of scripts the cuts edited
    disposition: fixed
    summary: "Three scripts that the cuts edited are missing from the list, two without a mutation of their cut."
  - id: CL1-2
    severity: Minor
    aim: deliverable
    fix_induced: false
    component: what the clone targets read of the page
    disposition: fixed
    summary: "The same as CX1-1, and the part on what waits on the owner."
  - id: CL1-3
    severity: Minor
    aim: deliverable
    fix_induced: false
    component: what the clone targets read of the page
    disposition: fixed
    summary: "The commit compared is the origin's, not the one the page was built from."
  - id: CL1-4
    severity: Minor
    aim: deliverable
    fix_induced: false
    component: the time caps of the CI step and its job
    disposition: declined
    summary: "The same as CX1-5, and the step's time comes from a Mac under load."
  - id: CL1-5
    severity: Minor
    aim: deliverable
    fix_induced: false
    component: what the suites target reads of a suite
    disposition: fixed
    summary: "A suite that prints NOT RUN or a failed case beside its tally passes."
  - id: CL1-6
    severity: Minor
    aim: deliverable
    fix_induced: false
    component: a shallow checkout
    disposition: fixed
    summary: "In a shallow checkout the clone targets blame the product."
```

Codex and Claude on 99e838209: both NOT CONVERGED.

**CX1-1, CX1-2, CX1-6, CL1-2, fixed.** The clone's page must have a place for every node of the clone's own features tree and the part on what waits on the owner, and the page is compared just before and just after the command that the refusal named.

**CX1-3 and CL1-3, fixed in words.** The docstrings and the MET line now say what is not tested: a child that opens a socket itself, and the commit the page was built from. An operating-system sandbox for a check that runs this repository's own code would guard against nobody.

**CX1-4, CL1-5, CL1-1, CL1-6, fixed**, with cases and mutations.

**CX1-5 and CL1-4, declined for the job, on measured CI times.** Codex expected 28.7 to 35.7 minutes by adding a time from a loaded Mac to a CI time. Measured in CI: verify-2 without the wave 4 step 15 min 18 s (run 52929519722); the wave 4 step without Task 13 103 s, against 360 s on the Mac (job 164013749482). What Task 13 adds took 623 s on the Mac, so probably about 3 minutes there, and 11 at worst. The job then ends between about 20 and 28 minutes, inside its 30. ci.yml forbids a third raise of that cap and scripts/gates-for-pr.py holds it. The step's own cap went from 23 to 25 minutes for the three suites added. The first CI run of this branch gives the true time; the step's cap is lowered to it then, and if the job passes 25 minutes a step moves to the other half.
