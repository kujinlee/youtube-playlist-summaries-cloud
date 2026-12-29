# Explain plugin wave 4, the goal tree: spec, round 2 ruling (coordinator)

```yaml
round: 2
fixes_nontrivial: true
subject: spec-explain-wave-4
halves:
  codex: ran
  claude: alternation
findings:
  - id: CX-1
    severity: Major
    aim: deliverable
    fix_induced: false
    component: done-items
    disposition: fixed
    summary: "P4 does not fail when the promised page from the older snapshot is missing."
  - id: CX-2
    severity: Major
    aim: deliverable
    fix_induced: true
    component: done-items
    disposition: fixed
    summary: "P9 passes when the ledger and threads conventions are missing."
  - id: CX-3
    severity: Major
    aim: deliverable
    fix_induced: true
    component: done-items
    disposition: fixed
    summary: "P8 never follows the command file here, so it does not observe the rebuild."
  - id: CX-4
    severity: Major
    aim: deliverable
    fix_induced: true
    component: questions
    disposition: fixed
    summary: "Question 1 prices a named hook at its next-project bar; H4 names it for the public bar."
  - id: CX-5
    severity: Major
    aim: deliverable
    fix_induced: true
    component: questions
    disposition: fixed
    summary: "Question 1 says the runner never shows unmerged work, but it reads the live ledger, log and plans."
  - id: CX-6
    severity: Major
    aim: deliverable
    fix_induced: true
    component: facts
    disposition: fixed
    summary: "P8 cites F25, run in a world, for a statement about this repository."
```

REVIEW GAP: claude — alternation

Codex read `b50e1b9c0`. NOT CONVERGED: no Blocker, six Majors. It ran 8 of the 27 facts rows and all eight held, as did the totals.
The coordinator read the text for each finding, the H4 record and the four cost entries of the inventory; it ran no facts row.

**CX-1, CX-2, CX-3: folded as proposed.** Each done item gains the observation that fails when the promised thing is missing.

**CX-4: folded, with both figures.** H4 contradicts itself for this one hook: its rule is "within 1 h", the hook's two bars are 0.5 and
2.0 h, and yet its list names the hook-regen hooks. The spec does not settle that. It says 3.0 h by the rule and 4.5 h by the list, and what
each makes of the difference. B is the cheaper answer under both, so the recommendation does not depend on it.

**CX-5: folded.** The cell says which inputs come from the remote's copy and which are read live, from the code of the runner.

**CX-6: folded by running it:** the runner in a clone of this repository with a scratch home and a stand-in `gh`, as a facts row, or NOT RUN.

Thrashing or prose floor? Neither yet: round 1 had no finding caused by a fix, so this is the first round that has them.
