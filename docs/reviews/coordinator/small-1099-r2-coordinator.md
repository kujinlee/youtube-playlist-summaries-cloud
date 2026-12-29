# Backlog #1099 and #1092, a self-test that left a process behind, and the tilde in --out: round 2 ruling (coordinator)

```yaml
round: 2
fixes_nontrivial: false
subject: small-1099
halves:
  codex: ran
  claude: alternation
findings:
  - id: CX-1
    severity: Minor
    aim: deliverable
    fix_induced: false
    component: _task2_cases grandchild
    disposition: declined
    summary: "End-of-file passes for a grandchild that ended and is not reaped yet; the old check of the pid did not."
```

REVIEW GAP: claude — alternation

Codex read `6c9949181`: CONVERGED, one Minor. The fold of round 1 holds: with either tilde fix taken out nothing is written
outside the fixture and the case goes red by its own name. Both of the coordinator's reasons against the round 1 Majors held.

**CX-1, declined; it is CX-4 of round 1 again.** The reviewer looked for a fault of `deadline_run` that the old check refuses
and the new one passes, and found none. Reaping an orphan is init's work and not the gate's. For the merge check: loosening
id 060b3c7155ec is this same point, accepted here with that reason.

Nothing is folded, so the loop closes here.

**NOT RUN:** anything on Linux; this pull request's CI is the first run there.
