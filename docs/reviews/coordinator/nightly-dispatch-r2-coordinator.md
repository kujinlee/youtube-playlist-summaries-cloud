# Round 2 — `nightly-dispatch` (backlog #981) — coordinator — ⟳ NOT CONVERGED (Codex 3 HIGH); all 7 findings FIXED in the fold, the window rule REDESIGNED

```yaml
round: 2
fixes_nontrivial: true
subject: nightly-dispatch
halves:
  codex: ran
  claude: gap
findings:
  - {id: CX-H1, severity: High, aim: deliverable, fix_induced: true, component: sweep-gate-window, disposition: fixed}
  - {id: CX-H2, severity: High, aim: deliverable, fix_induced: true, component: sweep-gate-window, disposition: fixed}
  - {id: CX-H3, severity: High, aim: deliverable, fix_induced: true, component: sweep-gate-classify, disposition: fixed}
  - {id: CX-M1, severity: Medium, aim: deliverable, fix_induced: true, component: sweep-gate-classify, disposition: fixed}
  - {id: CX-M2, severity: Medium, aim: deliverable, fix_induced: true, component: session-state-limit, disposition: fixed}
  - {id: CX-M3, severity: Medium, aim: deliverable, fix_induced: true, component: session-state-limit, disposition: fixed}
  - {id: CX-L1, severity: Low, aim: deliverable, fix_induced: true, component: sweep-gate-window, disposition: fixed}
```

REVIEW GAP: claude — alternation

Codex ran on the r1 fold. NOT CONVERGED: three HIGH, three MEDIUM, one LOW, each caused by the r1 fold. The
coordinator ruled (12-17): **replace the rolling 30 h window with calendar parity.** Every finding below is answered
either by that redesign or by a narrower fix beside it.

## The rule now (`scripts/sweep-gate.py`)

- Every nightly run belongs to a NIGHT, named in America/Los_Angeles.
  - A dispatch's night is its local wall-clock `created_at` minus 12 h (`NIGHT_OFFSET_HOURS`).
  - A cron's night is that of the latest 08:30 UTC tick at or before its `created_at`, so lag cannot move it.
  - The arithmetic is on the naive local wall clock, so a DST change cannot move a run to another night.
- Sweep nights are those whose date ordinal is odd (`SWEEP_PARITY = 1`). Night 12-15 (ordinal 739,965) is the last
  real sweep (run 49879348669), so 12-16 stands down and 12-17 sweeps.
- On a non-sweep night, both events stand down.
- On a sweep night, a run sweeps unless an EARLIER same-night run (total order `created_at`, run id) STARTED a sweep
  or is LIVE and undecided.
- `force: true` on a dispatch always sweeps. A ref other than master never sweeps unless forced.
- An unreadable zone, run list or jobs read means RUN (fails toward more).

## Findings

| Finding | Outcome | Evidence |
|---|---|---|
| CX-H1 — the 30 h window does not name calendar nights: a 9 h-late cron and the next day's 21 h-late cron are 36 h apart, so both sweep; a late gate can age an earlier run out | FIXED by the redesign: same-night identity replaces every age bound. A cron's night comes from its tick, not its arrival | cases "⭐ a cron's night is its 08:30 UTC tick's …", "⭐ SAME-NIGHT identity replaces every age bound", "⭐ calendar, backstop only at 9 h, at 21 h, and alternating 9/21 h lag", "⭐ DST: both 01:57s …", "⭐ calendar across DST …", "…this run's night is read from its OWN created_at, not the clock …"; mutations on the offset, the tick edge, tick vs creation, the zone, the wall clock, same-night identity (×2) and the clock-vs-created_at read, all killed |
| CX-H2 — the backstop stood down for ANY dispatch, including one cancelled before its gate ran | FIXED: the backstop is no longer special. A same-night run holds it back only when it STARTED a sweep or is LIVE and undecided. A completed run that never started a shard holds nothing back | cases "⭐ r2 Codex H2 …", "⭐ calendar, one sweep night's dispatch CANCELLED before its gate (12-19) …"; mutation "a completed run that never started a shard holds the backstop back" killed |
| CX-H3 — gate success plus any non-`skipped` matrix record counted as a sweep, including a queued job or one cancelled before a runner took it | FIXED: STARTED = the gate succeeded AND at least one `mutation-sweep (…)` shard ran a step with a start time. MEASURED with read-only GETs: a job cancelled before a runner took it reports `started_at` and **0 steps** (run 49872804758); a skipped job also has 0 steps (run 49984147287). So `started_at` alone is not evidence; steps are | cases "⭐ r2 Codex H3: MIXED records …", "…a shard counts only with its gate's success …"; mutations on started steps, gate success, the aggregate job and the jq step filter, all killed |
| CX-M1 — `filter=latest` reads only a partial re-run's jobs and loses the first attempt's gate | FIXED: the jobs GET reads `filter=all`, paginated, every attempt. A live run is judged by its LATEST gate attempt and the shards of that attempt onward. Two gate records in ONE attempt is refused; one per attempt over two attempts is accepted | cases "⭐ the jobs GET is paginated, reads ALL attempts …", "⭐ a LIVE re-run is judged by its LATEST gate …", "…no such job is an empty list …"; mutations on `filter=all`, pagination, the select, the attempt rule (×2), and the `attempt`/`ran` shape checks, all killed |
| CX-M2 — the ast read ignored a non-int reassignment (`= 72` then `= unreadable` read 72) | FIXED: `read_stale_hours` walks the whole tree and counts EVERY binding of the name: plain (also in a tuple target), annotated, augmented, walrus, at any depth. Exactly one, a positive int literal, or CANNOT RUN | case "⭐ r2 Codex M2: EVERY binding of the name counts …" (7 files: re, aug, two, walrus, tup, ann, bare); 4 new mutations, killed on a copy by that case |
| CX-M3 — the 72 h derivation assumed markers exactly 48 h apart and leaned on the window's cadence | FIXED: re-derived for parity as 78 h; the arithmetic is in the code comment at `GREEN_STALE_HOURS`, in backlog row 981 and in the `docs/dev-process.md` row (below) | session-state cases "…79 h stale…", "exactly 78 h is fresh … marker 73 h old (the worst healthy backstop-only marker gap) is FRESH"; sweep-gate "the pinned constants" pins 78; mutation "the stale limit is the old 72 h" killed |
| CX-L1 — the pending-run bound was parsed from ci.yml's timeout expression; a rewrite made it unreadable | FIXED by removal: `SWEEP_BOUND`, `WINDOW_HOURS` and the ci.yml timeout parse are deleted. A live run is "live" until its gate decides; the sparse checkout is now sweep-gate.py alone | `git diff` of `scripts/sweep-gate.py` and ci.yml's `sweep-gate` job |

## GREEN_STALE_HOURS = 78

Green markers on parity are two nights apart: 48 h.
- **Dispatch path:** 48 + 1 (DST) + 1 (dispatch jitter) + 6.5 (a full sweep at max-parallel 12) = 56.5 h.
- **Backstop-only path:** 48 + (21 − 9) (worst minus best measured cron lag) = 60 h, + ~13 h of sweep at
  max-parallel 6 (the working day) = 73 h.
- **Limit:** 73 + 5 h margin = **78 h**. A skipped non-sweep night is no alarm. A missed sweep night alarms 21.5 h
  (dispatch path) or 5 h (backstop path) after its marker was due.
- The night the backstop takes over from a dispatch can reach ~81.6 h once, giving one STALE line. That is true news:
  the dispatch was missed.

## Redesign: why parity

The r1 rule decided from AGE: which runs were created in the last 30 h. Age is a proxy for "the same night", and
the proxy fails wherever arrival time and intended night drift apart. GitHub's cron dispatcher creates the
`schedule` run 9–21 h after its tick (measured), so:
- two crons 36 h apart sit in different 30 h windows and BOTH sweep (CX-H1);
- a gate that runs late ages an earlier run out of its window;
- every patch (a wider window, a bound on a live run, a cron-yields-to-any-dispatch rule) added a parameter tuned
  to measured lags. Each one opened a new edge: CX-H2 came from the yield rule, CX-L1 from the live-run bound.

That is the failure class: **a rule over elapsed time cannot name which night a run belongs to**, so every finding
was one more lag that the constants did not cover. Parity removes the class. A run's night is a pure function of
its own `created_at` (the cron through its tick), so lag stops mattering. Which nights sweep is a pure function of
the date. The only cross-run question left is "did an earlier run of THIS night start a sweep?", read from job
evidence and not from time. No window, no bound, no lag constant remains. The two-week simulations (`simulate()`:
dispatch only, cron at 9 h / 21 h / alternating lag, mixed, a cancelled dispatch, late dispatches, DST fall and
spring) each show exactly one sweep per sweep night and none on the others.

## Gates run on the fold tree

- Self-tests: sweep-gate 72/72, session-state 188/188, ci-capacity 901/901, sweep-costs 69/69, check-merge-ready
  474/474, check-fixture-variation 87/87 (live: OK), gen-backlog-page 284/284, check-publishability 190/190,
  check-plan-code 678/678, check-usage-pace 447/447. check-docs OK. ci.yml parses.
- `--anchors .`: every anchor resolves (119 manifests).
- `--mutate --only scripts/sweep-gate.py`: 63/63 killed, each attributed to the case it names.
- The 7 backlog #981 session-state mutations (3 r1, 4 new M2) were killed on a copy, by their named cases. The full
  session-state manifest (188) was not run: over the 10-minute local budget (112 min).
- Repaired along the way: the r1 branch added `scripts/mutations/sweep-gate.json` without declaring it in
  `docs/marketplace/shipping-sets.json`, so check-publishability's live-tree cases were red (`mutation-manifests`
  CANNOT RUN). It is declared now (expected_count 119 → 120); 190/190.
- Also repaired, from r1: check-plan-code's self-test was 676/678. The new target had no row in the committed
  cost table, and was missing from the "declared counts name every manifest that ships" list. Both are added
  (a hand row of 1 s, timed at 0.20 s locally, × 1.44, rounded up); `sweep-costs.py --fit` FITS; 678/678.
  sweep-gate.py now declares `# 72 cases` for check-selftest-counts.

## Still only inferred

- That `strategy.max-parallel` accepts a `needs` output. The first dispatch is its test.
- The ~13 h backstop sweep at max-parallel 6, and the 6.5 h at 12, are estimates from the shard count and the
  cost table, not a measured nightly.
- That a shard which ran even one step means the sweep reached real work. Steps are the best signal the jobs API
  offers; a shard killed during setup counts as started.

## Per-check answers (the flagged lines)

The r1 answers stand: every flagged line is the owner's every-other-night decision (12-16 22:01). The STALE limit
in those lines is 78 h now, not 72 h; the derivation is above.
