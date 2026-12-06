# Round 2 — `build-811-t8` — coordinator

```yaml
round: 2
fixes_nontrivial: false
subject: build-811-t8
halves:
  claude: skipped
  codex: ran
findings:
  - {id: R2-CX-B1, severity: BLOCKER, aim: deliverable, fix_induced: false, component: capacity-line, disposition: declined}
  - {id: R2-CX-B2, severity: BLOCKER, aim: deliverable, fix_induced: false, component: stalled-budget, disposition: filed}
  - {id: R2-CX-L1, severity: LOW, aim: deliverable, fix_induced: false, component: capacity-line, disposition: filed}
```

REVIEW GAP: claude — alternation (round topology: rounds 2+ run one half; both halves ran round 1).

CONVERGED by disposition: Codex wrote NOT CONVERGED, and no finding needs a change to Task 8's code. Subject
`922ee6e6..51dda8ba` (the round-1 fold). What held, by Codex's probes: the unread count prints in every failure mode;
the keep order holds over 24 listing orders with tied times and limit 2 with three runs; the 8-line cap keeps
OVER-CAPACITY; the stub-gh wiring case reaches `main --hook`, `main`, `run`, `hook_output`; 7,856 anchors each occur
once, pin 170; 63 shards, 64 jobs and the row-9 pins agree; growth row 569 s; `--fit` rc 0; 12 loosening checks
"not a loosening".

- **R2-CX-B1 (raised BLOCKER — DECLINED as a Task 8 defect, FILED as backlog #840)**: the hook counts with the five
  `--status` queries, the gate with those plus its recent-100 query, so a run with a status word GitHub adds later is
  counted by one and not the other. This is the plan's own decision (second Phase 6, R5-3: a sixth query did not fit
  `DEADLINE_S`), and the module docstring states the bound. It became a BLOCKER only because this round's brief said
  "a count differing from the gate's" without that exception — the brief's error, not the code's. The round-1 fold's
  separate `CAPACITY_SHARE` may let the sixth query fit now; #840 re-measures that.
- **R2-CX-B2 (raised BLOCKER — PRE-EXISTING, FILED as backlog #841)**: `Budget.call`'s cleanup drain waits 1 s + 1 s,
  so a grandchild that escaped the group holding the pipes returns the hook 0.52 s past a 1 s deadline. The code is
  from 2026-10-31 (blame `60a4b3634`), untouched by Task 8; it needs a child that leaves its process group.
- **R2-CX-L1 (LOW, FILED as backlog #842)**: the age is the (limit+1)-th oldest run's age, as the docstring says,
  which understates continuous overload when runs relay. Wording or state; not a wrong instruction.

Phase 6 not armed: no finding is fix-induced. The final tree is the one round 2 reviewed, apart from these records and
the backlog rows. Next: open Task 8's PR.
