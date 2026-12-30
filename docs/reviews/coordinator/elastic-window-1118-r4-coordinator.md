# The compaction hook reads the model's real window: round 4 ruling (coordinator)

```yaml
round: 4
fixes_nontrivial: false
subject: elastic-window-1118
halves:
  codex: ran
  claude: alternation
findings:
  - id: CX4-1
    severity: Minor
    aim: deliverable
    fix_induced: true
    component: compaction boundary hook
    disposition: filed
    summary: "A model notice that names synthetic would replace a known model. No such notice exists on disk. Filed as backlog 1124."
  - id: CX4-2
    severity: Minor
    aim: deliverable
    fix_induced: false
    component: compaction boundary hook
    disposition: declined
    summary: "A synthetic row counts as activity for the five quiet minutes. It does so on master too, and a turn that has just ended is activity."
  - id: CX4-3
    severity: Minor
    aim: deliverable
    fix_induced: true
    component: compaction boundary hook
    disposition: filed
    summary: "The condition that a reply is an assistant row can be deleted with no case red. No other row carries the fields. Filed as backlog 1124."
```

REVIEW GAP: claude — alternation

Codex read `61502d6a2`, ran the suite (120 of 120), counted 697 of 697 main-thread notices naming the next reply's model, and saw all five new mutations go red by name. The round cap applies: findings are filed unless one is a Blocker.

**CX4-1 was reported as a Blocker and is ruled a Minor.** The code does what the reviewer says. But its input was made up by the reviewer: counted on 12-29 16:57 over 1,352 transcript files, 0 of 3,045 model notices name `<synthetic>`; every id is a real model.
The harness writes `<synthetic>` on rows it makes itself in place of a reply, and a notice names the model in use. The case also needs a setting above 200,000; the owner's is 200,000. At that setting an id that does not parse gives a limit of 200,000 and no hold.

**CX4-2 is declined.** `last_at` is the same line on `origin/master`; this branch does not touch it. The end of a quiet turn is activity: the five minutes are meant to start there. The claim the reviewer was given (such a row changes no decision) was too wide: it is about the size and the model.

**CX4-3 is right about the cases.** No row on disk other than an assistant one has a `usage` or a `model` in its message (0), so the loss would not matter today.

**Loosening answers.** The reviewer marks five lines as a loosening because the hook now holds offers that master allowed at 200,000. That is the purpose of the change: the owner decided on 2026-11-06 that compaction waits for a pause after 200,000, up to 300,000, and asked on 2026-12-29 for the elastic window.

**Thrashing or prose floor?** Neither goes on. The redesign was bet to leave no Major about a kind of row; the two findings about kinds of row are about rows that do not exist. No code changes after this round.
