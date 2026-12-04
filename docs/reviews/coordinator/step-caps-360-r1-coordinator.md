# Round 1 — `step-caps-360` — coordinator — NOT CONVERGED; two caps raised to clear their inner timeouts, falsifier still owed

```yaml
round: 1
fixes_nontrivial: true
subject: step-caps-360
halves:
  codex: ran
  claude: ran
findings:
  - {id: CM1, severity: Medium, aim: deliverable, fix_induced: false, component: step-caps, disposition: fixed}
  - {id: CM2, severity: Medium, aim: deliverable, fix_induced: false, component: falsifier, disposition: fixed}
  - {id: XM1, severity: Medium, aim: deliverable, fix_induced: false, component: step-caps, disposition: filed}
  - {id: CL1, severity: Low, aim: deliverable, fix_induced: false, component: batch-ci, disposition: fixed}
  - {id: CL2, severity: Low, aim: deliverable, fix_induced: false, component: step-caps, disposition: filed}
  - {id: CL3, severity: Low, aim: deliverable, fix_induced: false, component: sweep-job, disposition: filed}
  - {id: CL4, severity: Low, aim: deliverable, fix_induced: false, component: prose, disposition: fixed}
  - {id: XL1, severity: Low, aim: deliverable, fix_induced: false, component: step-caps, disposition: fixed}
```

Both halves reviewed `0d930ce6`. The Claude half measured over 159 completed `verify` jobs (2026-11-27..12-03): no cap
would have failed a passing run (the largest max/cap ratio was 0.49).

- **CM1** (two caps fired before the script's own per-item timeout, so a hung suite was no longer named). **Fixed:**
  self-test counts 10 → 15 min (600 s per suite + 292 s normal run), explain wave-1 5 → 6 min (240 s per child + 112 s).
  Each basis comment now says the inner bound owns the step.
- **CM2 / Codex M2** (the falsifier was argued, not run). **Fixed in the row:** row 360 reads BUILT, FALSIFIER NOT RUN.
  The live run is a throwaway draft PR with `sleep 3600` in `npm ci`. It also answers **CL1** (does a step timeout
  read as `failure`, and so RED in `batch-ci.classify`, rather than CANCELLED?). The result goes into the row before merge.
- **XM1** (the job's 30-min limit can still win over a step cap late in the job). This is inherent to step caps under a job
  cap. It is **stated as a residue** in row 360 rather than fixed, because raising the job limit would undo the speed it buys.
- **CL2** (the self-test-counts margin grows ~8 s/day, with no report): **filed as backlog #800**.
- **CL3 / Codex L1** (`mutation-sweep`'s setup steps are uncapped, and `sweep_limit_pin` forbids capping them):
  **filed as backlog #801**.
- **CL4** (the basis maxima came from a 27 h window): **fixed**. The comments now cite the 159-job window where it
  raised the figure (checkout 21 s, setup-node 23 s, `npm ci` 22 s, shipping-sets 159 s). No cap changed.
- **XL1** (Typecheck was uncapped): **fixed** at 4 min (max 11 s). Uncapped steps that do no network I/O stay uncapped,
  per the row.

Decision-log bet for round 2: written before dispatch.
