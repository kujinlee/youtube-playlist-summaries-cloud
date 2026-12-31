# Explain wave 4 Task 5 (cut 2), the question box on a first page: round 3 ruling (coordinator)

```yaml
round: 3
fixes_nontrivial: true
subject: explain-w4-task5
halves:
  claude: ran
  codex: alternation
findings:
  - id: CL3-1
    severity: Minor
    aim: deliverable
    fix_induced: false
    component: the page's address, asked for before the page is written
    disposition: fixed
    summary: "With a composer that does not parse, a direct run ends in a traceback and writes no page."
  - id: CL3-2
    severity: Minor
    aim: deliverable
    fix_induced: false
    component: the cases of cut 2
    disposition: fixed
    summary: "The case for a composer that will not load raises only SystemExit, so a guard narrowed to that stays green."
  - id: CL3-3
    severity: Minor
    aim: deliverable
    fix_induced: false
    component: the cases of cut 2
    disposition: fixed
    summary: "No case holds that the time spent loading the composer counts against the one time limit."
```

REVIEW GAP: codex — alternation

The Claude half on ad00424f7: CONVERGED, three Minor findings. The coordinator first put them in the backlog (commit cd3b9acc2). The decision check refused that, rightly: before the fourth bug hunt a finding is answered on the branch. They are fixed in bfb7301b4, written by the coordinator, so round 4 is Codex's. The backlog row is gone again; its number, 1135, was never on master.

**CL3-1, fixed.** It comes from cut 1 (Task 2). A direct run asks the composer where pages go before it writes; without the composer that place is unknown, so the run cannot tell whether the path it was given is a served one. It now ends with one CANNOT RUN line that names the file and says to put it back, exit 2, nothing written. On master the same command wrote the page with a warning: that is not restored, because the refusal of a served page needs the address.

**CL3-2, fixed.** The case runs with a SystemExit and with an ImportError.

**CL3-3, fixed.** In the time-limit case the load of the composer takes one second of the case's clock, and the second run must get the limit less 8.

**Tried by hand.** Three wrong versions of the script, the whole suite on each: the new guard taken away, the guard of _seed_retry narrowed to SystemExit, and the remaining time taken before the load. Each turned red exactly the case written for it (1165 of 1166). The script as it stands passes 1166 of 1166.

**Is this thrashing?** No finding of this round was made by the repair of round 2: CL3-3 is a further thing that the rewritten case could hold and that its older form did not hold either.

**Loosening.** Not a loosening beyond what the approved specification's question 1, answer B, allows, as ruled in round 2.
