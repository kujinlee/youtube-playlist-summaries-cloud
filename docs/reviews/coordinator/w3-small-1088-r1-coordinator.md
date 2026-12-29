# Backlog #1088 and #1103, one mutation for one cut, a kept page's real reason, and a stalled-work case: round 1 ruling (coordinator)

```yaml
round: 1
fixes_nontrivial: true
subject: w3-small-1088
halves:
  codex: ran
  claude: ran
findings:
  - id: CX-1
    severity: Major
    aim: deliverable
    fix_induced: false
    component: check-explain-waves manifest
    disposition: fixed
    summary: "Three new entries give only the first words of the case that must go red; the sweep compares whole names. The Claude half found the same (CL-1)."
  - id: CX-2
    severity: Minor
    aim: deliverable
    fix_induced: false
    component: without_their_own
    disposition: declined
    summary: "A chain of 1,101 keys that compete for the same mutations ends in a RecursionError."
```

Both halves read `7071fd00e`. Both: NOT CONVERGED, on the same Major and nothing else above Minor.

**CX-1 (CL-1 of the Claude half), fixed.** `check-plan-code.py` credits a kill only when the whole name of the red case
equals `expect`. The right case goes red each time, so the code and the cases stay as they are; the three entries now carry
the full names. The builder's own run did not show this because the local runner accepted a part of a name; it now compares
as the sweep does.

**CX-2, declined.** The keys are pairs of a cut and a script, twelve on the real tree. The Claude half ran a chain of 900.

**FOLD: coordinator —** both halves name the exact fix, and it is three strings in one manifest.

**NOT RUN:** `check-explain-waves.py --wave 3 --run --only w3-mutations-grew` by either half; anything on Linux.
