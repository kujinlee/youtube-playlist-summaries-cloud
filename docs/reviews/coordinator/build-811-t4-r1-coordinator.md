# Round 1 — `build-811-t4` — coordinator

```yaml
round: 1
fixes_nontrivial: true
subject: build-811-t4
halves:
  claude: ran
  codex: ran
findings:
  - {id: R1-CX-B1, severity: BLOCKER, aim: deliverable, fix_induced: false, component: exception-boundary, disposition: fix}
  - {id: R1-CL-B1, severity: BLOCKER, aim: deliverable, fix_induced: false, component: exception-boundary, disposition: fix}
  - {id: R1-CX-M1, severity: Medium, aim: deliverable, fix_induced: false, component: repair, disposition: fix}
  - {id: R1-CX-M2, severity: Medium, aim: deliverable, fix_induced: false, component: lock-cases, disposition: fix}
  - {id: R1-CL-M1, severity: Medium, aim: deliverable, fix_induced: false, component: lock-cases, disposition: fix}
  - {id: R1-CL-M2, severity: Medium, aim: deliverable, fix_induced: false, component: lock-cases, disposition: fix}
  - {id: R1-CL-M3, severity: Medium, aim: deliverable, fix_induced: false, component: lock-cases, disposition: fix}
  - {id: R1-CL-M4, severity: Medium, aim: deliverable, fix_induced: false, component: sweep-cost, disposition: fix}
  - {id: R1-CL-L1, severity: Low, aim: deliverable, fix_induced: false, component: repair, disposition: fix}
  - {id: R1-CL-L2, severity: Low, aim: deliverable, fix_induced: false, component: repair, disposition: fix}
  - {id: R1-CL-L3, severity: Low, aim: deliverable, fix_induced: false, component: reservation-age, disposition: fix}
  - {id: R1-CL-L4, severity: Low, aim: deliverable, fix_induced: false, component: hook-path, disposition: fix}
  - {id: R1-CL-L5, severity: Low, aim: deliverable, fix_induced: false, component: hook-path, disposition: fix}
```

**Both halves independently found the same BLOCKER (CX-B1 = CL-B1):** only `CannotRun` is caught, so a
filesystem error (a regular file at `.git/concurrency`, an unopenable lock, a failed save), a NaN/Infinity `at`,
deeply nested JSON or a non-ASCII digit `--run-id` escapes as a traceback with rc 1 — not CANNOT RUN rc 2, and
the override cannot pass it (P12). Nothing is wrongly ADMITTED, but the gate's contract (every failure is CANNOT
RUN) is broken and the coordinator is locked out.

**Fold direction:** two layers — convert each known filesystem/parse failure to `CannotRun` at its site, AND one
final boundary in every command mode that maps any other exception to CANNOT RUN rc 2 while preserving the
override path. CX-M1 = CL-L2 (same-second archive name collision) is one fix: never replace an existing archive.

**Coverage findings (CX-M2, CL-M1..M3):** add a two-process race on the HOOK path (not only `--ask`); a case that
goes red when the reservation is written after the lock is released; witnesses that `unread`/`pr-ready` starts
write no reservation; row 17 asserts its wait, not only measures it. CL-M4: re-price the self-test in the sweep
cost model to its measured time.

**Not filed, accepted:** the builder's deviations (in-process rows, row 17's `LOCK_DEADLINE_S + 20`, row 22's
chained pushes, row 19's `--run-id`, the `flying` rename) — both halves found them sound; Codex confirmed row 17
returns rc 0 instead of 2 with the lock removed.
