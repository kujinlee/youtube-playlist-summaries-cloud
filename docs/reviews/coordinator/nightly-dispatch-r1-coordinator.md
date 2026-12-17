# Round 1 — `nightly-dispatch` (backlog #981) — coordinator — ⟳ NOT CONVERGED (Codex 2 HIGH); all 9 findings FIXED in the fold

```yaml
round: 1
fixes_nontrivial: true
subject: nightly-dispatch
halves:
  codex: ran
  claude: ran
findings:
  - {id: CX-H1, severity: High, aim: deliverable, fix_induced: false, component: sweep-gate-classify, disposition: fixed}
  - {id: CX-H2, severity: High, aim: deliverable, fix_induced: false, component: sweep-gate-order, disposition: fixed}
  - {id: CL-M1, severity: Medium, aim: deliverable, fix_induced: false, component: sweep-gate-window, disposition: fixed}
  - {id: CL-M2, severity: Medium, aim: deliverable, fix_induced: false, component: sweep-gate-classify, disposition: fixed}
  - {id: CL-M3, severity: Medium, aim: deliverable, fix_induced: false, component: ci-yml-ref, disposition: fixed}
  - {id: CL-M4, severity: Medium, aim: deliverable, fix_induced: false, component: sweep-gate-window, disposition: fixed}
  - {id: CL-L1, severity: Low, aim: deliverable, fix_induced: false, component: sweep-gate-order, disposition: fixed}
  - {id: CL-L2, severity: Low, aim: deliverable, fix_induced: false, component: session-state-limit, disposition: fixed}
  - {id: CL-L3, severity: Low, aim: deliverable, fix_induced: false, component: sweep-gate-classify, disposition: fixed}
```

Both halves ran on `b30d490bd`. Codex: NOT CONVERGED (2 HIGH). Claude: CONVERGED with four MEDIUM and three LOW, and it
asked for M1 and M2 to be folded before the first dispatch. The owner ruled on each finding (12-16). The fold replaces
the 44 h cadence with a **nights rule**. `scripts/sweep-gate.py` `decide` reads the nightly runs on master created in
the last 30 h (`WINDOW_HOURS`) that come strictly EARLIER in the total order (`created_at`, run id). A `schedule` run
stands down if any dispatch is among them. Otherwise, newest first, the first run that SWEPT or is under way stands the
night down. A run that aborted means RUN. A run that is neither is looked past.

| Finding | Outcome | Evidence |
|---|---|---|
| CX-H1 = CL-M2 — a crashed gate or failed aggregate was read as a sweep, so two nights in a row stood down | FIXED: `classify` reads the run's jobs. **swept** = `sweep-gate` success AND at least one `mutation-sweep` matrix job that ran (not all `skipped`). A crashed gate (`none`) is looked past, never counted as a sweep or an attempt | cases "⭐ r1 Codex H1 …" and "…a crashed gate is LOOKED PAST …" (a sweep 26 h behind it still SKIPs); mutations `r1 Codex H1` ×3 killed |
| CX-H2 = CL-L1 — two runs created in the same second both skipped | FIXED: a total order on (`created_at`, run id), and only runs strictly before this one count. Of two runs in one second, exactly one skips | case "⭐ r1 Codex H2 …"; mutations "order is by created_at only" and "own id is not its tie-break" killed |
| CL-M1 — the 44 h cadence had ~0.5 h of margin over the measured cron lag, and none under PDT | FIXED: the 30 h window. It covers one night plus a 25 h DST day plus the dispatch's spread, and stays under 48 h. A cron stands down for ANY dispatch in the window | cases "⭐ r1 Claude M1 …", "⭐ a DST night …", "⭐ the 30 h edge …"; mutations on the window value and edge, and on the stand-down (×3), killed |
| CL-M4 — on the backstop alone, ±6 h of cron jitter became 72 h gaps | FIXED by the same window: night-based, not hour-based. Cron-only: a cron that read a sweep 20–29 h back skips; the next one sweeps | case "⭐ cron only (no dispatch) …", including a stood-down schedule run at 20 h → RUN |
| CL-M3 — a dispatch on a non-master ref ran the full sweep and touched issues | FIXED: `decide` stands a non-master ref down unless forced. In ci.yml, the alert and download steps require `refs/heads/master` (or a PR ref) | cases "⭐ r1 Claude M3 …", "⭐ main: a dispatch on a feature ref …"; mutations on the ref check and on `main`'s GITHUB_REF killed |
| CL-L2 — session-state executed sweep-gate.py at import | FIXED: `read_stale_hours` parses it with `ast` (a single top-level positive int). An unreadable value is CANNOT RUN, never a crash or a default | cases "⭐ r1 Claude L2: the limit is READ …", "⭐ r1 Claude L2: an unreadable limit …"; 3 new mutations killed on a copy |
| CL-L3 — a hand re-run of an earlier run read as in progress and stood every night down | FIXED: an unanswered or running run counts as under way only within `SWEEP_BOUND`. The bound comes from ci.yml's schedule limit via sweep-costs' shape (135 min = 8100 s, also on the sparse checkout) | case "⭐ r1 Claude L3 …"; mutation on the bound killed |

**New constants.** `WINDOW_HOURS = 30` (derivation above). `GREEN_STALE_HOURS = 72`: with dispatch only, sweeps
are at most 51 h apart; on the cron alone, at most 64 h (a 60 h creation gap plus ~4 h of shards, an estimate). The
limit adds 8 h of margin. A dead schedule alarms 24 h after its expected sweep. The night of the switch can reach
~76 h once. Both are re-derived in backlog row 981 and in the `docs/dev-process.md` row, which quoted 44 h and 60 h.

**Gates run on the fold tree.**
- Self-tests: sweep-gate 64/64, session-state 187/187, ci-capacity 901/901, sweep-costs 69/69, check-merge-ready
  474/474, check-fixture-variation 87/87, gen-backlog-page 284/284.
- check-docs OK. ci.yml parses. check-python-pin rc 0.
- Every anchor resolves (119 manifests).
- `--mutate --only scripts/sweep-gate.py`: 52/52 killed, each attributed to the case it names.
- The 6 new or re-anchored session-state mutations were killed on a copy, by their named cases. The full
  session-state manifest (184) was not run: over the time budget.

**Filed:** backlog row 984. A push that would cancel the branch's own in-progress CI run is refused. Measured
12-16: 15 of the last 25 PR runs were cancelled by a re-push.

**Still only inferred.**
- That `strategy.max-parallel` accepts a `needs` output. The first dispatch is its test.
- The cron's ~4 h shard spread inside the 64 h bound.
- That a skipped matrix appears as a single `mutation-sweep` record in the jobs API. This is read from the API
  shape, not yet observed on a stood-down night.

## Per-check answers (the flagged lines; owner's decision 12-16 22:01)

Codex answered ten of these `finding` and two `not a loosening`. Each "finding" describes exactly what the owner's
every-other-night decision intends. None is an unintended loosening.

| Check | Codex | Answer |
|---|---|---|
| 270a30153afe | finding: max-parallel gate-output form accepted | INTENDED: the matrix reads `maxpar` from the gate, as the owner's day/night cap requires; ci-capacity pins the form |
| cdbe096dd63f | finding: same | INTENDED: same reader, same pin |
| 8aff44e8da09 | finding: same | INTENDED: same reader, same pin |
| e505ac682d2c | finding: same | INTENDED: same reader, same pin |
| d8715c9af54e | finding: markers 36–60 h no longer STALE | INTENDED: an every-other-night sweep makes a 36–51 h gap healthy. The limit is now 72 h, derived above |
| 632a9e8e0c22 | finding: a 50 h marker not STALE | INTENDED: same derivation |
| fb91cf72129e | finding: a 50 h marker not STALE | INTENDED: same derivation |
| 72a405281c55 | not a loosening | agreed; the owner's decision is the intended change |
| 615c8a38d051 | not a loosening | agreed; the owner's decision is the intended change |
| 8a66b4f2187c | finding: two-event timeout expression accepted | INTENDED: a dispatch is the nightly now, so it carries the schedule's 135 min limit |
| 2e8e8b95223f | finding: same | INTENDED: same |
| 0d84a8d9ea5c | finding: two-event seed condition accepted | INTENDED: the dispatch nightly runs the schedule's two seeds |
