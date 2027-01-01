# Backlog #1134, with backlogs #1123, #1124 and #1076 joined: round 2 ruling (coordinator)

```yaml
round: 2
fixes_nontrivial: true
subject: selftest-speed-1134
halves:
  claude: alternation
  codex: ran
findings:
  - id: CX2-1
    severity: Major
    aim: deliverable
    fix_induced: false
    component: what a suite child shows when it runs in the suite's own process
    disposition: fixed
    summary: "in_process answers 1 for an exit that names no status, None for a returned None and 256 for 256; a real child gives 0, 1 and 0."
```

REVIEW GAP: claude — alternation

Codex on 19b293c94: NOT CONVERGED, one Major.

**CX2-1, fixed.** The mapping is from the build, not from round 1's fold, which only named the result; so it is not fix-induced. No case and no line of the script gives any of the three today, so nothing was hidden, but a change of the script could have been. in_process now gives what the system keeps of a status, 0 for an exit that names none, and 1 for a status that is no number. One new case holds eight ways to end against their values.

**"A loosening" at row_gives (backlog #1124)** is the correction itself, declined as a loosening in round 1 of small-defects-1123; Codex says it raises nothing new.

**The join:** both sides' entries of the two logs are there, and the lengths of the manifests are the pins'. The reader did not show that every case stands once; the suites' own counts do: 392, 122 and now 242.
