# Round 1 — `build-811-t6` — coordinator

```yaml
round: 1
fixes_nontrivial: true
subject: build-811-t6
halves:
  claude: ran
  codex: ran
findings:
  - {id: R1-CX-B1, severity: BLOCKER, aim: deliverable, fix_induced: false, component: queue-rule, disposition: fix}
  - {id: R1-CL-M1, severity: MEDIUM, aim: deliverable, fix_induced: false, component: queue-rule, disposition: fix}
  - {id: R1-CL-L1, severity: LOW, aim: deliverable, fix_induced: false, component: queue-rule, disposition: fix}
  - {id: R1-CL-L2, severity: LOW, aim: deliverable, fix_induced: false, component: queue-rule, disposition: fix}
  - {id: R1-CL-L3, severity: LOW, aim: deliverable, fix_induced: false, component: queue-rule, disposition: fix}
  - {id: R1-CL-L4, severity: LOW, aim: deliverable, fix_induced: false, component: light-runs, disposition: fix}
```

NOT CONVERGED. Subject: the Task 6 build (`9ab27319..2ad737f5`) at f317bdfb. Both halves built real probes; every
Task 6 mutation and the renamed row-9 one was killed by its named case in a scratch clone (both halves); pins 310,
60 shards, 61 heavy jobs, 107 s agree; the two deleted fixture-variation exemptions are dead. No probe changed a verdict
or ran git outside home.

- **R1-CX-B1 (BLOCKER, fix)** = R1-CL-L1: "latest" is `max` by `created` (one-second resolution); with a green and a red
  run in the same second, gh's listing order decides whether the queue-rule line prints. Fix: break ties
  deterministically (`key=(created, id)`), and a case with both listing orders.
- **R1-CL-M1 (MEDIUM, fix)**: runs are matched by branch only; a green run on an OLDER head of the PR yields "PR #21 is
  green and conflicts" though nothing tested the head merge-tree compared. Fix: count only runs whose `sha` is the PR's
  current head; a case with a green run on an older head (no line).
- **R1-CL-L2 (LOW, fix)**: a deadline-cut merge-tree prints "answered None … (is its head in the local object store?)";
  print the `CannotRun` text instead.
- **R1-CL-L3 (LOW, fix)**: an exception other than CannotRun in one PR pair discards the lines already computed for the
  other pairs; keep per-pair lines, the failing pair gets a NOT RUN line naming it.
- **R1-CL-L4 (LOW, fix)**: the master light line is printed once per workflow run of the same commit with the whole
  event's job count, so the lines add up to double; print counts that sum correctly.

Next: one fresh Opus fold on build-811-s1-t6; then round 2, Claude only (alternation).
