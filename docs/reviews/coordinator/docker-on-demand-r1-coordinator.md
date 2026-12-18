# Round 1 — `docker-on-demand` — coordinator — NOT CONVERGED (Claude BLOCKER); 12 fixed, 0 filed

Halves: [`claude/docker-on-demand-r1-claude.md`](../claude/docker-on-demand-r1-claude.md) (NOT CONVERGED, 1 BLOCKER, 1 HIGH,
3 MEDIUM, 2 LOW) and [`codex/docker-on-demand-r1-codex.md`](../codex/docker-on-demand-r1-codex.md) (NOT CONVERGED, 2 HIGH,
2 MEDIUM, 1 LOW), both at `6fa350abd`. Claude F2 and Codex 1 are the same defect (the stale STARTED marker); listed once.
Fold: `1196a567a` (code) and `0b4e1f7af` (sweep-growth row). Each fix's case was written first and seen red on the
old code (9 of the 17 cases then present), except the SIGTERM-during-start case, added after the fix (its mutation goes red).

```yaml
round: 1
fixes_nontrivial: true
subject: docker-on-demand
halves:
  codex: ran
  claude: ran
findings:
  - {id: CF1, severity: Blocker, aim: deliverable, fix_induced: false, component: with-db-state, disposition: fixed}
  - {id: CF2, severity: High, aim: deliverable, fix_induced: false, component: with-db-marker, disposition: fixed}
  - {id: XH2, severity: High, aim: deliverable, fix_induced: false, component: with-db-signals, disposition: fixed}
  - {id: CF3, severity: Medium, aim: deliverable, fix_induced: false, component: with-db-signals, disposition: fixed}
  - {id: CF4, severity: Medium, aim: deliverable, fix_induced: false, component: with-db-signals, disposition: fixed}
  - {id: CF5, severity: Medium, aim: deliverable, fix_induced: false, component: package-scripts, disposition: fixed}
  - {id: XM3, severity: Medium, aim: deliverable, fix_induced: false, component: with-db-state, disposition: fixed}
  - {id: XM4, severity: Medium, aim: deliverable, fix_induced: false, component: with-db-signals, disposition: fixed}
  - {id: CF6, severity: Low, aim: deliverable, fix_induced: false, component: with-db-marker, disposition: fixed}
  - {id: CF7, severity: Low, aim: deliverable, fix_induced: false, component: with-db-tests, disposition: fixed}
  - {id: XL5, severity: Low, aim: deliverable, fix_induced: false, component: with-db-tests, disposition: fixed}
```

| Id | Finding | Disposition |
|---|---|---|
| CF1 (BLOCKER) | The user count lived in a per-checkout dir, but every worktree shares one Supabase stack: one worktree's wrapper stopped the stack under another's run (reproduced) | Fixed: state is keyed on the stack, `~/.cache/with-db/<project_id>` (fallback: the clone's git common dir); new case: two checkouts of one stack share it, a third stack gets its own |
| CF2 = XH1 (HIGH) | The STARTED marker survived a kill, so a later run could stop a stack someone started by hand | Fixed: the marker records the db container's id and start time; a stop happens only if that same instance still runs; any other instance or a down stack drops the marker |
| XH2 (HIGH) | Ctrl-C during startup bypassed cleanup | Fixed: registration and start are inside the `try/finally`; a pre-start marker lets the same process stop what it half-started; a dead process's pre-start marker is dropped |
| CF3 (MEDIUM) | SIGTERM skipped the release | Fixed: SIGTERM/SIGHUP before the command exit 128+N through release; during it they are forwarded; the stop is shielded |
| CF4 (MEDIUM) | Ctrl-C force-killed the child 0.25 s later, and the rc was Python's | Fixed: `Popen`, the wrapper ignores SIGINT while waiting; the command's own rc returns (7 in the case) |
| CF5 (MEDIUM) | `test:e2e` wrapped though its suite targets the local app; `test:e2e:cloud` (which uses Supabase) not wrapped | Fixed: swapped. Note: from the MAIN checkout `.env.local` sets `STORAGE_BACKEND=supabase`, so plain `test:e2e` there serves the cloud app — that is a wrong-app run caused by the env file, not a stack need; the wrapper's docstring BOUND names unwrapped stack users (`npm run dev`, `npm run worker`, main-checkout `test:e2e`) |
| XM3 (MEDIUM) | pid reuse kept a dead user alive | Fixed: each pid file carries the process start time; a mismatch is a dead user; an unreadable start time trusts the pid (fails safe: holds the stack up) |
| XM4 (MEDIUM) | A negative rc became 254 | Fixed: 128+N |
| CF6 (LOW) | `supabase status` failing was read as "down" | Fixed: a running db container means the stack is used, unmarked, never stopped |
| CF7 (LOW) | Untested `supabase start` failure; one fixture-variation exemption mis-stated | Fixed: new case; case 2 now really exits 3; all six exemption reasons rewritten |
| XL5 (LOW) | Case 1 did not prove the command ran | Fixed: a sentinel file |

Checks at `0b4e1f7af`, re-run by the coordinator: `with-db.py --self-test` 18/18; ratchet contract OK; fixture
variation OK; documentation integrity OK; sweep growth covered. Mutation sweep over `with-db.json`: 17/17 killed
(fold agent's run). No real Docker or Supabase was started by any check.

Round 2: ONE half (alternation) — Codex. Decision-log row appended before it.
