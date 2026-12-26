# Batch of 12-25, the joined tree: round 2 ruling (coordinator)

```yaml
round: 2
fixes_nontrivial: false
subject: batch-1225b
halves:
  claude: ran
  codex: gap
findings:
  - id: CL-1
    severity: MAJOR
    aim: deliverable
    fix_induced: false
    component: sweep-costs.py
    disposition: fixed
    summary: "the docstring said 66 cases, the suite runs 67"
  - id: CL-2
    severity: MINOR
    aim: deliverable
    fix_induced: false
    component: check-merge-ready.py
    disposition: declined
    summary: "two messages still send a hold verified false to the owner"
  - id: CL-3
    severity: MINOR
    aim: deliverable
    fix_induced: false
    component: process-checklists.md
    disposition: declined
    summary: "the checklist still names the old place for a plan"
```

REVIEW GAP: codex — alternation

FOLD: coordinator — one digit in a docstring; no logic changes.

**CL-1, fixed.** Found independently by the full `check-selftest-counts.py` run on the joined tree: it was that run's only failure.

**CL-2 and CL-3, declined for this batch.** Both are true. Following either old text costs a question or a misplaced file, never a wrong merge, and
the merge gate's own text is not worth changing after its last review. The work is backlog #1081.

**Correction to the round 1 ruling on CX-1.** "The new rule is the narrower one" holds for the older folder layout only. The numbered layout
(`s/<number>/scratchpad`) is newly exempt: that is the change the owner approved. The conclusion stands.

**What this round settled.** The merges, the split of the ci-capacity suite, the nightly-start readers and the delete exemption's other routes were
read in full and held.
