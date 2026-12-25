# Explain plugin wave 3, checkers spec: round 2 ruling (coordinator)

```yaml
round: 2
fixes_nontrivial: true
subject: spec-explain-wave-3-checkers
halves:
  codex: "GAP: alternation"
  claude: ran
findings:
  - id: CL-1
    severity: High
    aim: deliverable
    fix_induced: true
    component: done-items
    disposition: fixed
    summary: "C4 (c) removes one goal-tree file at a time, so removing both here would pass CI in silence"
  - id: CL-2
    severity: High
    aim: deliverable
    fix_induced: true
    component: cuts
    disposition: fixed
    summary: "each cut makes a case of the instrument true and no cut names the list of required cases, so the step goes red"
  - id: CL-3
    severity: Low
    aim: deliverable
    fix_induced: true
    component: cuts
    disposition: fixed
    summary: "cut L names the file of pinned counts and not the growth file that goes with it"
  - id: CL-4
    severity: Low
    aim: deliverable
    fix_induced: true
    component: cuts
    disposition: fixed
    summary: "two of the three suites do not print a passing case by name in a form the instrument reads"
  - id: CL-5
    severity: Low
    aim: deliverable
    fix_induced: true
    component: done-items
    disposition: fixed
    summary: "the Before line of C3 cites rows that cannot show observations (a) and (d)"
  - id: CL-6
    severity: Low
    aim: deliverable
    fix_induced: false
    component: done-items
    disposition: fixed
    summary: "C4 is a case of the instrument and its observation (d) is the instrument's own result"
  - id: CL-7
    severity: Low
    aim: deliverable
    fix_induced: true
    component: done-items
    disposition: fixed
    summary: "the words at the merge base name no commit that works on the merged tree"
```

REVIEW GAP: codex — alternation (rounds 2 and later run one half; this round is Claude's)

All 36 fact rows ran and reproduced. All seven findings are accepted; six come from the round 1 fold.

**The bet.** Its failure observation is that this subject thrashes in its first two rounds. Round 1 had no fix-caused
finding, so it has not, and the route is a fold. Round 3 decides it: a fix-caused High in `cuts` or `done-items` there
is thrashing, and this subject then goes to DEFER with no further fold. The page spec does not wait for it.

What the fold must do:

- **CL-1.** C4 (c) also removes both files at once and expects a non-zero exit that names them.
- **CL-2.** Cuts L and N name the wave 3 step's list of required cases, and the instrument where it repeats that list. C4
  says that CI requires C1 to C4.
- **CL-3** and **CL-4** in the cuts, priced. **CL-5**: a row that counts the NOT RUN lines, and NOT RUN for (d).
- **CL-6.** (d) is a person's observation and says so. **CL-7.** C4 names its own fixed commit, and P7 keeps the page
  build's.
