# Explain wave 3 checkers Task 6, the acceptance's four more steps: round 3 ruling (coordinator)

```yaml
round: 3
fixes_nontrivial: true
subject: explain-w3-checkers-task6
halves:
  codex: ran
  claude: alternation
findings:
  - id: CX3-1
    severity: Major
    aim: deliverable
    fix_induced: false
    component: _w3_accept_cases
    disposition: fixed
    summary: "Two acceptance runs of one thread pool can be handed the same free port, since a port is let go before its server binds it; Task 6 added five such runs."
```

REVIEW GAP: claude — alternation

Codex alone read the round 2 fold `b7bc1af61` and the one risk that round 2 left open: NOT CONVERGED, one Major finding.

**CX3-1, fixed.** Traced in the code: `free_port` binds, closes and returns; the server binds the port much later, and
nothing tells one run of the pool what another was handed. The defect is older than Task 6, but its five more runs make it
likelier, and the suite runs again for every mutation of CI's sweep. The runs of the pool now draw from one
allocator that hands out no port twice, and it is the `find_port` of every run that names no other.

**Not taken from its fix:** the sockets held while choosing, which a record of what was handed out makes needless; and
the retry against a process outside the suite, which could take any port of any case in this file, is as likely as
before Task 6 for each run, and would hide a real failure to bind.

**Thrashing or prose floor?** Neither: the finding is in code of the build, not of a fold, and in another component than
round 2's.

FOLD: coordinator — the finding names its fix, one allocator in one suite function, and the next round is Codex's.
