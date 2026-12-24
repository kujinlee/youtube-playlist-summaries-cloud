# Backlog #1010 (the OVER-CAPACITY line): round 4 ruling (coordinator), the last round

Only the Codex half ran, on head `a5de005a0`: NOT CONVERGED, two MINOR, no BLOCKER. Neither names a run wrongly. This is the
fourth bug hunt, so by the round cap both are filed, as backlog #1034 (branch `file-ci-rows-1223`, PR #798). Nothing is
folded: the reviewed code is the code that merges.

REVIEW GAP: claude — alternation

```yaml
round: 4
fixes_nontrivial: false
subject: fix-1010
halves:
  codex: ran
  claude: gap
findings:
  - {id: CX4-1, severity: Minor, aim: deliverable, fix_induced: true, component: check-stalled-work, disposition: filed, summary: "many different job totals are cut at 200 characters, so the reason ends mid-list"}
  - {id: CX4-2, severity: Minor, aim: deliverable, fix_induced: false, component: check-stalled-work, disposition: filed, summary: "an unexpected exception in the job reader loses the over-capacity line"}
```

Both checked in the code by the coordinator: the reason passes through `shape(…, 200)`, and `capacity_facts` catches only
`CannotRun` around `started(…)`. On CX4-2 the hook still says CANNOT RUN, so the failure is loud; what is lost is the advice.

**Thrashing or prose floor?** Neither. Round 3 had no finding caused by round 2's fold, so CX4-1 does not make two rounds in
a row. The round 3 bet ("nothing caused by this fold") is lost on CX4-1 and held on the rest: no BLOCKER, no MAJOR.
