# Backlog #1134: round 1 ruling (coordinator)

```yaml
round: 1
fixes_nontrivial: true
subject: selftest-speed-1134
halves:
  claude: ran
  codex: ran
findings:
  - id: CX1-1
    severity: Major
    aim: deliverable
    fix_induced: false
    component: what a suite child shows when it runs in the suite's own process
    disposition: declined
    summary: "A converted case does not start the script's entry point."
  - id: CX1-2
    severity: Minor
    aim: deliverable
    fix_induced: false
    component: the cut of the suite out of the script
    disposition: fixed
    summary: "A decorator on the suite's body would stay behind and take the next function."
  - id: CX1-3
    severity: Minor
    aim: deliverable
    fix_induced: false
    component: the suite's clean-up
    disposition: fixed
    summary: "A failed set-up leaves the light folder, and an exception in the middle leaves run_capture replaced."
  - id: CL1-1
    severity: Minor
    aim: deliverable
    fix_induced: false
    component: what a suite child shows when it runs in the suite's own process
    disposition: fixed
    summary: "in_process ignores its time limit, so a subagent's slow capture is no longer seen."
  - id: CL1-2
    severity: Minor
    aim: deliverable
    fix_induced: false
    component: the cut of the suite out of the script
    disposition: fixed
    summary: "The same as CX1-2."
```

Claude on 36c10af3b: CONVERGED, two Minor. Codex on the same head: NOT CONVERGED, one Major.

**CX1-1, declined.** True of one case, not of the suite, which the finding says itself. Tried on the fold: with an entry point that ends every child at exit 42, the suite fails 17 of its 241 cases, the 512 MiB case among them. Claude's half tried thirteen mutants of production lines, old suite against new: none about the entry point is missed by the new one alone.

**CL1-1, fixed.** in_process takes the time, and a child that took longer than its limit gives what a killed one gives. Tried: a subagent's child that sleeps 13 s now fails the case Claude named. A child that never ends is not ended there; the docstring says so.

**CX1-2 and CL1-2, fixed** with a case on a small script of its own.

**CX1-3.** The first half needs `_light_scripts` called outside the suite: inside it, the folder for temporary files is fixture_git's own and goes away on every path (Claude's half interrupted it there and found nothing left). A comment says so. The second half is fixed: run_capture is put back with `__file__`.

**The price** goes from 12 s to 15 s. Claude's second pair of timings gives 14.3 s for CI, a price too low cuts a shard in CI, and 15 s fits. The real time is read from this branch's sweep before the merge; the backlog row's own condition is at most 12 s on a CI runner.

Only the self-test changed, but it changed what the cases can see, so another reader follows.
