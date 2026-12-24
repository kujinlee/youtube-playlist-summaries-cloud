# Explain plugin wave 3, page spec: round 2 ruling (coordinator)

```yaml
round: 2
fixes_nontrivial: true
subject: spec-explain-wave-3-page
halves:
  codex: "GAP: alternation"
  claude: ran
findings:
  - id: CL-1
    severity: High
    aim: deliverable
    fix_induced: true
    component: cuts
    disposition: fixed
    summary: "cut J no longer names the server and the page runner, and a suite case that CI runs goes red without them"
  - id: CL-2
    severity: High
    aim: deliverable
    fix_induced: true
    component: done-items
    disposition: fixed
    summary: "the failure P8 (d) stages ends the build before the composing step, so a cut that loses a tray there would pass"
  - id: CL-3
    severity: High
    aim: deliverable
    fix_induced: true
    component: done-items
    disposition: fixed
    summary: "P7 (d) compares with the merge base, so it is false on master once the wave has landed"
  - id: CL-4
    severity: Low
    aim: deliverable
    fix_induced: true
    component: done-items
    disposition: fixed
    summary: "P7 (a) lets cases move between two files and P7 (d) counts each file's list alone"
  - id: CL-5
    severity: Low
    aim: deliverable
    fix_induced: true
    component: owner-tables
    disposition: fixed
    summary: "Q5a option C is priced against wave 2 and not against option A: 14 components and 8.75 hours, not 17 and 16.75"
  - id: CL-6
    severity: Low
    aim: deliverable
    fix_induced: true
    component: cuts
    disposition: fixed
    summary: "the wave instrument's own mutation list is in no Files cell and no price"
```

REVIEW GAP: codex — alternation (rounds 2 and later run one half; this round is Claude's)

All 57 fact rows ran and reproduced, and no untrue sentence about present behaviour was found outside the table. All six
findings are accepted, and all six are in text the round 1 fold wrote.

**The bet.** The row written before round 1 says that this half converges within two rounds; it did not. The failure
observation written with it is that the subject thrashes in its first two rounds, which means fix-caused findings in two
consecutive rounds of one component. Round 1 had none (its findings were in text the split carried over), so that has
not happened, and the route is a fold. Round 3 decides it: a fix-caused High in `cuts` or `done-items` there is
thrashing, and this subject then goes to DEFER with no further fold.

What the fold must do:

- **CL-1.** Both files are back in cut J with their hours and mutation entries, and their two suites are in P7 (a). What
  Refresh answers in a new project stays as written.
- **CL-2.** The stand-in composer still answers where pages go when it is loaded, and fails only when it is run. The
  item also observes that the composing step was reached.
- **CL-3.** P7 names one fixed commit from before the wave, as wave 2 does. **CL-4.** P7 (d) counts the two lists together
  where P7 (a) counts the two suites together.
- **CL-5** and **CL-6** as the review says, with every total that depends on them.
