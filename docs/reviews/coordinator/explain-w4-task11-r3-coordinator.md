# Explain wave 4, Task 11: round 3 ruling (coordinator)

```yaml
round: 3
fixes_nontrivial: true
subject: explain-w4-task11
halves:
  claude: ran
  codex: alternation
findings:
  - id: CL3-1
    severity: Minor
    aim: deliverable
    fix_induced: false
    component: nightly sweep signal
    disposition: fixed
    summary: "The stated bound leaves out a bare or separate git folder and a sparse main checkout."
  - id: CL3-2
    severity: Minor
    aim: deliverable
    fix_induced: true
    component: cases of cut 8
    disposition: fixed
    summary: "The shared stand-in answers git with a list of PRs, so the older cases keep the lines because the main checkout is unknown."
  - id: CL3-3
    severity: Minor
    aim: deliverable
    fix_induced: false
    component: cases of cut 8
    disposition: fixed
    summary: "Two wrong versions pass every case: an empty answer from git, and a strict reading of the workflow's text."
```

REVIEW GAP: codex — alternation

Claude read the tree at `36d658e9b`: CONVERGED, three Minors.

**CL3-1, fixed in words.** The bound now names the state itself: the folder that git's answer leads to and the running tree both lack the workflow. This repository is not in it.

**CL3-2, fixed.** The stand-in names the fixture's own folder, so its workflow decides the lines. With that workflow deleted, four older cases now go red.

**CL3-3, fixed.** The case of the main checkout that git cannot name has a third answer, an empty one. One workflow of the fixture holds a byte that is not UTF-8. Each of the two wrong versions now turns the suite red.

**Loosening.** Not one: no gate reads these lines, and the condition itself did not change.

FOLD: coordinator — CL3-1, CL3-2 and CL3-3, each with the fix that the finding names, in `scripts/session-state.py` alone.

**Phase 6.** Rounds 2 and 3 each had a finding in the cases that came from the fix before, so the rule asked for an architecture review: `docs/reviews/architecture-review-2026-12-30-state-report-cases.md`. It showed that the fix of CL3-2 could be deleted with every case green. Its redesign is taken as it stands: the shared stand-in raises on a command it was not written for. The other stand-ins are backlog #1127.

Round 4 goes to Codex. It reads this fold together with the Register step after Task 3.
