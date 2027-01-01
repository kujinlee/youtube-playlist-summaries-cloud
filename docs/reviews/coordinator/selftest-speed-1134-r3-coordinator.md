# Backlog #1134, with backlogs #1123, #1124 and #1076 joined: round 3 ruling (coordinator)

```yaml
round: 3
fixes_nontrivial: true
subject: selftest-speed-1134
halves:
  claude: ran
  codex: alternation
findings:
  - id: CL3-1
    severity: Minor
    aim: deliverable
    fix_induced: false
    component: what a suite child shows when it runs in the suite's own process
    disposition: fixed
    summary: "The one case of a subagent's own capture no longer started a process, so a limit too short to start Python, or a print child that needs the memory of the capture, passed the suite."
  - id: CL3-2
    severity: Minor
    aim: deliverable
    fix_induced: true
    component: what a suite child shows when it runs in the suite's own process
    disposition: fixed
    summary: "A main that gives no status is 0 for a real print child and was 1 in in_process."
  - id: CL3-3
    severity: Minor
    aim: deliverable
    fix_induced: false
    component: what a suite child shows when it runs in the suite's own process
    disposition: fixed
    summary: "The docstring of _light_scripts said nothing writes in the folder; Python writes bytecode there."
  - id: CL3-4
    severity: Minor
    aim: deliverable
    fix_induced: true
    component: what a suite child shows when it runs in the suite's own process
    disposition: fixed
    summary: "The row of backlog #1134 counted one new case; there are two."
```

REVIEW GAP: codex — alternation

Claude on 16a09587d: CONVERGED, no Blocker, no Major, four Minor. All four are fixed; the fixes are in the self-test, one docstring and one backlog row. No production line changed.

**CL3-1.** The subagent's one capture and one print are real processes again. The two mutants of the finding were written anew by the coordinator and run on the repaired tree: a limit of 0.04 s for a subagent's print, and a print child that needs what the capture left in memory. Each ends 241/242, through the case the finding names. The suite is 242/242.

**CL3-2** comes from round 2's fix, so it is fix-induced; round 2's own finding was not, so this is one round of it, not two. in_process now gives 0 for a print and 1 for a capture, and the case of the endings holds both.

**The bet of round 2 is lost in part:** no Blocker and no Major, but two production mutants that the old suite kills did pass the new one. That is why CL3-1 was repaired and not left as a stated bound.

**The three flagged places** of a gate: not a loosening, as the reader says; its one loss, CL3-1, is repaired.
