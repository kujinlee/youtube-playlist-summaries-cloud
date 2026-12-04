# Round 1 — `build-811-t1` — coordinator

```yaml
round: 1
fixes_nontrivial: true
subject: build-811-t1
halves:
  claude: ran
  codex: ran
findings:
  - {id: CX-H1, severity: High, aim: deliverable, fix_induced: false, component: table-validation, disposition: fixed}
  - {id: CX-H2, severity: High, aim: deliverable, fix_induced: false, component: shard-count, disposition: fixed}
  - {id: CX-M1, severity: Medium, aim: deliverable, fix_induced: false, component: trigger-scan, disposition: fixed}
  - {id: CX-M2, severity: Medium, aim: tests, fix_induced: false, component: shard-count, disposition: fixed}
  - {id: CX-L1, severity: Low, aim: tests, fix_induced: false, component: trigger-scan, disposition: fixed}
  - {id: CL-F1, severity: Medium, aim: deliverable, fix_induced: false, component: table-validation, disposition: fixed}
  - {id: CL-F2, severity: Medium, aim: tests, fix_induced: false, component: table-validation, disposition: fixed}
  - {id: CL-F3, severity: Low, aim: deliverable, fix_induced: false, component: table-validation, disposition: fixed}
  - {id: CL-F4, severity: Low, aim: deliverable, fix_induced: false, component: trigger-scan, disposition: fixed}
  - {id: CL-F5, severity: Low, aim: deliverable, fix_induced: false, component: trigger-scan, disposition: fixed}
  - {id: CL-F6, severity: Low, aim: tests, fix_induced: false, component: table-validation, disposition: fixed}
  - {id: CL-F7, severity: Low, aim: tests, fix_induced: false, component: table-validation, disposition: fixed}
```

**Subject:** backlog #811 S1 Task 1 at `3f2f5b7a` (the resource table and the heavy-run count). Both halves ran
concurrently, each in its own detached worktree. Both returned NOT CONVERGED; neither raised a BLOCKER.

**One root cause, found independently by both halves:** `load_table` and the shard count accept malformed input and
return a number where the plan's fail-loud rule demands CANNOT RUN — a malformed table (wrong `schema`, a non-integer
`limit` such as 1.5, a non-list `not_limited`, unknown keys, a non-object document), and a malformed shard list
(`[]`, a list with an empty element). The Claude half showed the consequence: with `limit: 1.5` the decision admits a
second heavy run.

**The trigger scan** misses the inline `on: {pull_request: {types: [...]}}` flow-map form and a quoted
`pull_request` key (CX-M1, CL-F4, CL-F5).

**The tests:** a `set(...)` mutation of the shard count survives (no duplicate-shard fixture, CX-M2); the real-workflow
case passes if the trigger scan always returns `[]` (CX-L1); the missing-key case goes red only through a suite crash
(CL-F2); the "exactly one" checks and `verify` have no case (CL-F6, CL-F7).

**Disposition:** all twelve are folded by one fresh agent on top of Task 2 (`c247e9c4`); the dispositions above
record that intent and round 2 checks the fold. Two late commits the reviewers did not see are in round 2's
subject: `ddea6b83` (registration in `check-selftest-counts.py`) and Task 2's pin of the mutation count in
`expected_mutations.py`.
