# Explain wave 4 Task 5 (cut 2), the question box on a first page: round 4 ruling (coordinator)

```yaml
round: 4
fixes_nontrivial: false
subject: explain-w4-task5
halves:
  claude: alternation
  codex: ran
findings:
  - id: CX4-1
    severity: Major
    aim: deliverable
    fix_induced: true
    component: the page's address, asked for before the page is written
    disposition: declined
    summary: "A composer that becomes unreadable between two loads of one run ends in a traceback."
  - id: CX4-2
    severity: Major
    aim: deliverable
    fix_induced: false
    component: the page's address, asked for before the page is written
    disposition: filed
    summary: "With a composer that will not load, a run that the page runner starts is refused and writes no page."
  - id: CX4-3
    severity: Major
    aim: deliverable
    fix_induced: false
    component: the cases of cut 2
    disposition: filed
    summary: "The time-limit case ends the suite when its first build raises."
  - id: CX4-4
    severity: Major
    aim: deliverable
    fix_induced: true
    component: the cases of cut 2
    disposition: filed
    summary: "The case for a refused direct build tries only a SyntaxError."
  - id: CX4-5
    severity: Minor
    aim: deliverable
    fix_induced: false
    component: the refusal of a served page
    disposition: declined
    summary: "A project with no runner may write the home folder's page, which master refused."
```

REVIEW GAP: claude — alternation

Codex on 85785df60. This is the fourth bug hunt, so by the round cap a finding that is no Blocker goes to the backlog. None is a Blocker: no page says something false and no page is lost.

**CX4-1, declined.** It needs the file to change between two reads that are microseconds apart in one run. The run then ends loudly with nothing written.

**CX4-2, filed as backlog #1135.** True, and the prompt's claim B was wrong: the runner gives no address, so the run needs the composer to know it. The outcome is one clear line, a runner that reports the failure, and the served page left as it was. It comes from cut 1, not from the last repair, which only turned the traceback into a line.

**CX4-3 and CX4-4, filed in the same row.** The shipped code is right in both; the cases could hold more. In CX4-3 the suite still goes red, without the case's name.

**CX4-5, declined.** It is the approved specification's question 1, answer B, ruled in explain-w4-task2. The merge check will stop on it and the coordinator answers it there with that approval.

**Is this thrashing?** The rule needs two consecutive rounds with a finding that the previous repair made, in one component. Round 3 had none.

**Loosening.** A loosening in the five lines of the served-page refusal, approved by the owner on 2026-12-29 (question 1, answer B). The other lines are not.
