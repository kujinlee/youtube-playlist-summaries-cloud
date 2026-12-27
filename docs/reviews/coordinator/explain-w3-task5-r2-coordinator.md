# Explain wave 3 Task 5: round 2 ruling (coordinator)

```yaml
round: 2
fixes_nontrivial: true
subject: explain-w3-task5
halves:
  codex: ran
findings:
  - id: CX-1
    severity: BLOCKER
    aim: deliverable
    fix_induced: true
    component: check-explain-waves.py
    disposition: fixed
    summary: "the links of the first page are followed after two steps that can add the file a dead link names"
```

REVIEW GAP: claude — alternation

FOLD: coordinator — the finding names its own fix; the change is one small function that follows the links earlier, with its case, mutation and counts

**CX-1.** Round 1 moved the links step to the end, since it alone adds pages, and so its reading of the first page's links came after the tray and Refresh. Now
`first_followed` follows them as soon as the first step is met, before any other step runs, and the links step is handed the answers. A server that cannot start there
is said at the links step, CANNOT RUN. The new case is the reviewer's own run: the page a dead link names appears during the tray's step, and the acceptance is NOT MET at the links.
With the links followed late again, that case fails (run by the coordinator in a clone).

**Not the thrashing rule yet.** This finding was caused by round 1's fix. Round 1's own findings were in the first build. A finding in round 3 caused by this fix
would be the second round in a row, and calls for the architecture review of the acceptance.

**Run by the coordinator at the fold:** the suite passes (368); four of the five mutations first run were killed; the fifth, new in this fold, left the suite green because it only removed the reading, so it was replaced by one that follows the links late, and that one is killed; the four page targets pass on real builds; one real acceptance is
accepted, rc 0, and leaves no HOME. Not run: the older mutations, `--wave 3 --run`, wave 2's real acceptance, the full gates before a push.

**The next round goes to Codex**, since the coordinator wrote this fold.
