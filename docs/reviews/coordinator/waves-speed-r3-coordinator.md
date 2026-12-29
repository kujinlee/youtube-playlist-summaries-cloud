# The explain wave checker's self-test in four parts: round 3 ruling (coordinator)

```yaml
round: 3
fixes_nontrivial: true
subject: waves-speed
halves:
  codex: alternation
  claude: ran
findings:
  - id: CL3-1
    severity: Minor
    aim: deliverable
    fix_induced: true
    component: _still_answers
    disposition: fixed
    summary: "A live listener that never accepts, with a full queue, was read as a port let go."
  - id: CL3-2
    severity: Minor
    aim: deliverable
    fix_induced: false
    component: scripts/suite_parts.py
    disposition: declined
    summary: "A whole run says how many cases were NOT RUN, not which."
```

REVIEW GAP: codex — alternation

FOLD: coordinator — the finding gives the exact fix, one function, and the reviewer ran it.

Claude alone read `c8e4c1627`: CONVERGED, two Minors.

**CL3-1, right, and caused by the coordinator's own commit.** Fixed as the review says: only a refused connection counts as a free
port. One new case (a listener with a queue of one that never accepts; the same port once closed) and one new mutation that reads
any failure as a free port.

**CL3-2, right, and declined here.** No case of this suite can be NOT RUN in that way today, so there is nothing to print. It gets a
backlog row when master is merged in, for `scripts/suite_parts.py`, whose other callers it concerns as well.

Codex reads the fix next.
