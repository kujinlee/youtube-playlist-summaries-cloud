# Self-test cases that depend on timing (backlog #1082, #1095): round 3 ruling (coordinator)

```yaml
round: 3
fixes_nontrivial: false
subject: timing-cases-1082
halves:
  claude: ran
  codex: alternation
findings:
  - id: CL3-1
    severity: Minor
    aim: deliverable
    fix_induced: true
    component: grandchild case
    disposition: declined
    summary: "After an interrupt the cleanup waits 60 s before it kills the grandchild, and a second interrupt leaves it running."
  - id: CL3-2
    severity: Minor
    aim: deliverable
    fix_induced: false
    component: grandchild case
    disposition: declined
    summary: "An interrupt before the pid file is written leaves the shell and its sleep running until they end."
  - id: CL3-3
    severity: Minor
    aim: deliverable
    fix_induced: true
    component: grandchild case
    disposition: declined
    summary: "The last kill can raise when the pid has just gone or the kill is refused, so the run ends in a crash and not in a named red case."
```

REVIEW GAP: codex — alternation

The Claude half read the whole change at `482d29dca` and converged. Its claims B to G held: all eight new or changed mutations go red by the case they name, no product line changed, and the cases passed again and again with 24 busy loops beside them.

**CL3-1, CL3-2 and CL3-3, declined.** All three are true, and all three are in the cleanup of one self-test case. None can occur in a run that is not interrupted and whose gate is correct. The first two leave a `sleep` that ends by itself within 300 s. In the third the run is still red. The reviewer's six-line fix would work, but it would need one more round, and what it saves is one sleeping process after a double Ctrl-C.

**The bet.** No Blocker and no Major: held. At most one Minor: missed, there are three.

**Thrashing or prose floor?** Two rounds in a row have a finding that comes from the last fix, in the same component, the grandchild case. A redesign could remove it: kill by the child's process group, so that no pid file and no wait are needed. It is not done, because the findings are about an interrupted test run and not about the gate, and nothing is folded, so there is no next fix to cause another finding. The loop ends here.

Not run in any round: Linux, the mutation harness itself, and the other entries of both manifests. CI runs them on the pull request.
