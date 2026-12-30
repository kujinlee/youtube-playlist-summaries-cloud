# Plan of explain wave 4, the goal tree in a new project: round 3 ruling (coordinator)

```yaml
round: 3
fixes_nontrivial: true
subject: explain-w4-plan
halves:
  codex: alternation
  claude: ran
findings:
  - id: CL3-1
    severity: Minor
    aim: deliverable
    fix_induced: true
    component: instrument tasks
    disposition: fixed
    summary: "accept_wave3 is a live run and reads no record; the plan does not say what WAVES[4].accept is, and no check reads the record."
  - id: CL3-2
    severity: Minor
    aim: deliverable
    fix_induced: true
    component: default branch
    disposition: fixed
    summary: "The table of readers misses four: _blocker, the line with the head of master, _since_merge and the text declared on master."
  - id: CL3-3
    severity: Minor
    aim: deliverable
    fix_induced: false
    component: default branch
    disposition: fixed
    summary: "With a failed lookup and a fetch that works, behind_master, behind_ff and ask_copies have no stated input."
  - id: CL3-4
    severity: Minor
    aim: deliverable
    fix_induced: true
    component: instrument tasks
    disposition: fixed
    summary: "passed is never given the exit code it needs, and w3_suite_run still runs all six suites of wave 3."
  - id: CL3-5
    severity: Minor
    aim: deliverable
    fix_induced: true
    component: instrument tasks
    disposition: fixed
    summary: "The anchor of the new entry of backlog_status.json matches twice."
```

REVIEW GAP: codex — alternation

The reviewer read `68d93101d` and says CONVERGED: no Blocker, no Major, five Minors. It ran three suites, cut 3 with its new entry, the fit of the sweep, the git answers under the branch lookup, and the suite of
`regen-pages.py`. The suites of `goal-tree.py`, `explainer-serve.py`, `check-explain-waves.py` and four others were not run in this round.

The coordinator checked all five in the code. All are accepted.

- **CL3-1.** `Wave.accept` has no default, `accept_main` hands it a world folder, and no step of `ci.yml` has `--acceptance`.
- **CL3-2.** `_blocker` compares the end of a text with `NOT_ON_MASTER`; the "since" answer, the page's first paragraph and the fixed `c[20:]` are where the review says.
- **CL3-3.** The three calls follow the merged section in `collect`, and nothing tells them that the lookup failed.
- **CL3-4.** The one call in `fetch_w3_mutations` keeps the output only; `w3_suite_run` answers for the six scripts of `WAVE3_BASE_COUNTS` through `wave3_suites`.
- **CL3-5.** `with bound_pending(EVERY_ROW):` stands in `scripts/backlog_status.py` twice.

**An error of the round 2 ruling, found by its fold.** That ruling said a checkout made by a full-history fetch is "probably without" the record of the remote's branch. Measured on git 2.49.0 it has the record. The
version of git on the CI runner is NOT VERIFIED.

**Thrashing or the end of prose?** Thrashing, by the rule and by the bet written before this round. CL3-4 and CL3-5 were made by the round 2 fold, and CL3-1 and CL3-2 in part, in the two components that carried
findings made by the round 1 fold. The severity fell from two Blockers and five Majors to five Minors, so the plan is close; but both rounds failed in one way. The plan says that something of wave 3 is reused, or that a
list of readers is complete, and the code differs. So no fold is written before an architecture review of the two components answers whether the design, or the way the plan states it, can remove that class. The
five findings are closed by what it decides.
