# Explain wave 3 checkers Task 6, the acceptance's four more steps: round 4 ruling (coordinator)

```yaml
round: 4
fixes_nontrivial: false
subject: explain-w3-checkers-task6
halves:
  codex: ran
  claude: alternation
findings:
  - id: CX4-1
    severity: Major
    aim: deliverable
    fix_induced: true
    component: _w3_accept_cases
    disposition: filed
    summary: "The allocator asks again for as long as the kernel hands out a port it already gave, with no bound, so a kernel that repeats one port for ever hangs the suite."
```

REVIEW GAP: claude — alternation

Codex alone read the round 3 fold `92cfad437`: NOT CONVERGED, one finding. This is the fourth bug hunt, so by the round
cap (`docs/review-method.md` §0 Q4c) a finding that is no Blocker is filed and not folded.

**CX4-1, filed as backlog #1102.** The reading is right: `unshared` has no bound. What it takes to happen is a kernel
that answers `bind` to port 0 with the same port for ever, among a range of thousands; the reviewer reached it by a
stand-in for `free_port`. The acceptance command is not touched: `unshared` lives in the self-test. Not a Blocker by the
prompt's own words, since the suite runs.

**What held:** six callers at once got six ports from a source that repeats itself; a NotRun raised inside the lock leaves
it free; the run given `port=free` starts no server.

**Thrashing or prose floor?** One finding from round 3's fold; round 3's own finding came from the build, so no two rounds
in a row carry one from a fold. Nothing is folded here, so no further round is owed.
