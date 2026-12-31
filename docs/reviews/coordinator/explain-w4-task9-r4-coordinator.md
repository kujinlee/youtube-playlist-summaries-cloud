# Explain wave 4 Tasks 9 and 10, the threads template and the command file: round 4 ruling (coordinator)

```yaml
round: 4
fixes_nontrivial: false
subject: explain-w4-task9
halves:
  claude: alternation
  codex: ran
findings:
  - id: CX4-1
    severity: Minor
    aim: deliverable
    fix_induced: false
    component: the copy command of a refusal
    disposition: filed
    summary: "With a file in the place of the docs folder the printed copy command cannot work. Codex called it Major."
  - id: CX4-2
    severity: Minor
    aim: deliverable
    fix_induced: true
    component: the refusal in a page runner's clone
    disposition: declined
    summary: "The runner's variable, set by hand outside a runner, gives the runner's refusal. Codex called it Major."
  - id: CX4-3
    severity: Minor
    aim: deliverable
    fix_induced: true
    component: the goal-tree command file
    disposition: filed
    summary: "A build of all pages hides the snapshot line, so a fresh tree is called old."
```

REVIEW GAP: claude — alternation

Codex on 6ae5dc425: NOT CONVERGED. This is the fourth bug hunt, so by the round cap a finding that is no Blocker goes to the backlog. None is a Blocker: no file is lost and no old tree is called fresh.

**CX4-1, filed as backlog #1136, lowered to Minor.** True, and older than the last repair. The command fails with a plain message and changes nothing.

**CX4-2, declined, lowered to Minor.** The variable is private to the runner: `regen-pages.py` alone sets it, for its own children, and `explainer-serve.py` drops an inherited one. A person who sets it by hand asks for the runner's behaviour; goal-tree.py's own refusal has read it the same way since backlog #610.

**CX4-3, filed in the same row.** The mistake is on the safe side, and no refusal names a build of all pages. The bet for this round is lost by its letter: such a build logs a snapshot and its reader sees no line.

**What this round did not check.** Codex lists it: the locale, the page installed alone, most of the file and link variants, the new mutations run one by one. Of these, the fold's report covers the two new mutations and the target w3-no-tree-refusal, which runs the shipped files without the rest of the repository; the reads name UTF-8 in the code. The CI sweep runs every mutation when the branches land.

**Is this thrashing?** CX4-3 comes from the redesign of the command file. Round 3's finding in that component was older than round 2's repair, so there are not two consecutive rounds. No fold follows this round.

**Loosening.** The five lines Codex names are Task 2's change, approved by the owner on 2026-12-29 (question 1, answer B). Nothing in this subject is a loosening.
