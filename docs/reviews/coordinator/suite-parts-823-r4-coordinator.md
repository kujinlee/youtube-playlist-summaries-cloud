# Backlog #823 slice 1 and #824 (one runner for a suite split into parts): round 4 ruling (coordinator)

```yaml
round: 4
fixes_nontrivial: false
subject: suite-parts-823
halves:
  codex: ran
  claude: gap
findings:
  - id: CX-1
    severity: MINOR
    aim: deliverable
    fix_induced: false
    component: suite-parts-callers
    disposition: declined
    summary: "a trailing `--part` with no name runs the whole suite"
  - id: CX-2
    severity: MINOR
    aim: deliverable
    fix_induced: false
    component: suite-parts-protocol
    disposition: declined
    summary: "a malformed or stale record pipe ends a part with a traceback, not a named failure"
```

REVIEW GAP: claude — alternation

This round read one change only: the isolation fix (commits 9b77d8eb8 and 5b7357628). Codex found nothing that change caused. It
ran both suites whole, applied the four re-bound mutations one at a time and saw each named case go red, and compared
the SIGCHLD refusal inside and outside the isolated block.

**Declined, both there before the change and both on the safe side.** CX-1: the run does more than was asked, never less, and
its count says so. CX-2: only a caller who sets the pipe variable by hand reaches it, the part exits non-zero, and a parent reads a part with
no record as a failure.

**Thrashing or prose floor?** Neither: nothing was folded, so there is no fix to cause a finding. No further round is owed.
