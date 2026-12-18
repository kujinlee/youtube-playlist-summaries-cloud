# Round 3 — `docker-on-demand` — coordinator — NOT CONVERGED (Claude 1 BLOCKER, fold-caused); 5 fixed, 0 filed

Half: [`claude/docker-on-demand-r3-claude.md`](../claude/docker-on-demand-r3-claude.md) (NOT CONVERGED, 1 BLOCKER, 4 LOW)
at `d704fc36f`.

REVIEW GAP: codex — alternation (round 3 runs ONE half)

Fold: `503cc7245`, plus `0a08702ba` (sweep-growth row). **The round-2 bet is LOST**: the BLOCKER (C3-1) and C3-3 were
caused by the r2 fold.

**Thrashing — the arming condition is met, and the test says FIX, not REDESIGN.** This is the second consecutive round
with findings caused by the previous fold, in one component (`with-db-state`/`with-db-signals`). `review-method.md` →
*The stop condition* gives one test: **"Can a redesign remove it?"**

| Finding | Redesign removes it? | Why |
|---|---|---|
| C3-1 `docker inspect` without `--type container` reads the volume `supabase stop` keeps under the same name | **No** | Any shape that asks Docker about the db container needs the container-typed query; it is one argument, and the self-test missed it because its fake answered "No such object" where real Docker gives a template error. The fake now answers like real Docker (confirmed read-only) |
| C3-3 `os.killpg` on a zombie group raises `PermissionError` on macOS | **No** | One exception type in one `except`; any forwarding design calls `killpg` |

Both are branch-coverage defects in code the design governs, not mechanism defects, so the table's action is FIX.
No Phase 6 review is convened. This is a judgment against a heuristic and is stated as such.

```yaml
round: 3
fixes_nontrivial: true
subject: docker-on-demand
halves:
  codex: gap
  claude: ran
findings:
  - {id: C3-1, severity: Blocker, aim: deliverable, fix_induced: true, component: with-db-state, disposition: fixed}
  - {id: C3-2, severity: Low, aim: deliverable, fix_induced: false, component: with-db-marker, disposition: fixed}
  - {id: C3-3, severity: Low, aim: deliverable, fix_induced: true, component: with-db-signals, disposition: fixed}
  - {id: C3-4, severity: Low, aim: deliverable, fix_induced: false, component: with-db-signals, disposition: fixed}
  - {id: C3-5, severity: Low, aim: deliverable, fix_induced: false, component: with-db-signals, disposition: fixed}
```

| Id | Finding | Disposition |
|---|---|---|
| C3-1 (BLOCKER) | After `supabase stop` the kept volume answered the untyped inspect, so every later start was CANNOT RUN | Fixed: `identity_cmd` runs `docker inspect --type container`; the fake now models real Docker's answers; case 24 runs the DEFAULT command (red: 17/29 fail without it) |
| C3-2 (LOW) | A stack started by hand in the same instant as the wrapper's start is recorded as the wrapper's | Fixed as text: "made impossible" → "avoided", plus a stated BOUND (no timestamp scheme added) |
| C3-3 (LOW) | `killpg` EPERM on a zombie group lost the command's rc | Fixed: `PermissionError` caught too; case 25 |
| C3-4 (LOW) | Under `nohup` the wrapper replaced an ignored SIGHUP | Fixed: `_trap` skips a signal already `SIG_IGN`; case 26 |
| C3-5 (LOW) | `release` ignored INT/TERM while still queued for the lock | Fixed: ignores set only after the lock is held; case 27 |

Checks at `0a08702ba`, re-run by the coordinator: self-test 29/29; mutation slice 30/30 killed, 30 attributed, 0
survivors; ratchet contract, fixture variation (3422 params), docs OK; sweep growth OK after a +32 s row (the fold
agent reported it covered — it was not on the committed tree; the check reads committed blobs only).

**Next: round 4 is past the round cap** (`review-method.md` §0 Q4c): one half (alternation — Codex); its findings are
FILED unless a BLOCKER.
