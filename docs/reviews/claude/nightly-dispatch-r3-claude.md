Reviewed head: 0d7f25770c84fbbffa8afe19ae8f43b33c462337

# nightly-dispatch (backlog #981) — round 3 — Claude half

Mandate: REFUTE. I looked for a double sweep, a gap between sweeps over 78 h, and a stale flag on a healthy schedule. I built concrete
calendars and ran them through `decide()` itself, loaded from the worktree's `scripts/sweep-gate.py`. The thrashing marker is that any
finding caused by the r2 fold (d1d239211) means thrashing, so each finding below states `fix_induced` truthfully.

## Findings (severity order)

No BLOCKER, HIGH or MEDIUM. Three LOW, one INFO. **One is fix_induced, R3-CL-L2: a derivation comment's alarm promise.** No code
defect was caused by the r2 fold.

### R3-CL-L1 — LOW — a hand re-run of a run older than the fetch window takes its night from the clock, not from its own created_at
`scripts/sweep-gate.py:195`: `me = (_parse_time(mine[0]["created_at"]) if mine else now, me_key)`. Window: `fetch_since`, `:219`.

**Failing input (run through `decide()`):**
- Run 100 is the 12-18 01:57 PST dispatch, night 12-17. It swept, and the sweep was red.
- On 12-21 at 15:00 PST someone presses "Re-run all jobs" on run 100. `fetch_since` is 2026-12-19 20:00 UTC, so run 100 is not
  in `runs` and `mine` is empty.
- With `me = now`, the gate reads night 12-21, which is a sweep night, and returns `(True, 'night 2026-12-21 is a sweep night and no
  earlier run of it started a sweep, so it RUNS')`.
- At 12-22 01:57 the real dispatch, run 300 of night 12-21, sees no earlier run of night 12-21: run 100 was created 12-18, outside
  the window. It returns `(True, … so it RUNS)`.
- **Result: two full sweeps of master about 11 h apart.** The control holds: re-running the same run on 12-22 (a non-sweep night)
  stands it down, which is also wrong, because a re-run the human asked for is silently skipped.

**Evidence:** the docstring at `:50` says an older run "however it was re-run by hand — is never read". That covers how OTHER nights
read it, not the night the re-run assigns ITSELF.

**Bounded:** it needs a human action, and the cost is one extra sweep or one skipped re-run. Never a gap over 78 h.

**Fix sketch:** when `mine` is empty and the run is a re-run (`GITHUB_RUN_ATTEMPT` > 1), GET the run by id for its created_at, or
answer RUN without consuming a night.

**fix_induced: false.** The same `mine`-missing → `now` fallback is in the r1 head 3252ae026.

### R3-CL-L2 — LOW — the ⚠ BOUND comment promises a STALE line that its own estimates say does not fire
`scripts/sweep-gate.py:106-108`: "the start gap is 48 + 21 - 0.45 = 68.6 h … + 13 h = 81.6 h > 78 — one STALE line, which is the
true news that the dispatch stopped."

The marker gap is the start gap plus d2 minus d1. Taking d1 = 0 is sound for the UPPER bound at `:90-91`. It is not sound for a
claim that the alarm FIRES, because the last marker before the dispatch dies comes from a dispatch sweep. Its d1 is 6.5 h, measured
in the same comment at `:96`.

| Case | Dispatch sweep starts | Backstop created | Start gap | Marker gap (+13 − 6.5) |
|---|---|---|---|---|
| PDT | 01:57 PDT, 0.45 h after the tick | tick + 21 h, two nights later | 68.55 h | **75.05 h** |
| PST | 01:57 PST, 1.45 h after the tick | tick + 21 h, two nights later | 67.55 h | **74.05 h** |

Both marker gaps are under 78, so **no STALE line fires** when the dispatch stops on the estimates given. The "true news" this comment
promises is silent. Nothing in the code is wrong: 78 is still safe for healthy schedules. The defect is the documented guarantee,
which `docs/reviews/coordinator/nightly-dispatch-r2-coordinator.md:60` repeats.

**Fix:** state that a dead dispatch is NOT reliably announced by STALE (it is ~75 h, inside the limit), or derive the bound with
d1 = 6.5.

**fix_induced: true.** The text was added in the r2 fold (d1d239211, diff line +188). It replaced r1's "~76 h once — a STALE line".
This is a comment and alarm-promise defect, not a code defect, so I do not read it as thrashing in code. It IS caused by the r2 fold
and is reported as such.

### R3-CL-L3 — LOW — session-state.py ships without the file it now reads its limit from
`scripts/session-state.py:158`: `read_stale_hours(Path(__file__).with_name("sweep-gate.py"))`.

`docs/marketplace/shipping-sets.json` ships `scripts/session-state.py` in the `comprehensibility` package's installed_files. It ships
`check-features.py`, `fixture_git.py` and `goal-tree.py`, but not `sweep-gate.py`.

**Failing input (measured):** I copied the tree, removed `scripts/sweep-gate.py`, and ran `python3 scripts/session-state.py
--self-test`. **181/188: 7 cases FAIL.** Among them are "the limit is sweep-gate's GREEN_STALE_HOURS: exactly 78 h is fresh…" and
"#651 redesign: a green marker 23 h old is FRESH…". Those now return `CANNOT RUN — … the staleness limit …`.

In an install, every found marker therefore reads CANNOT RUN. That is fail-loud, so it is not silent, but the line is permanently
degraded.

`check-publishability` already lists it as `install-root-unjudged`, the same class as the existing check-features and goal-tree
loads, and `check-shipping-sets --closure` reports 0 gaps. The closure check does not see a `with_name` sibling read.

**Fix:** ship `sweep-gate.py` in the package, or let the read's absence fall back to a declared default WITH the reason in the line.

**fix_induced: false.** Introduced in r1, when the read replaced the literal.

### R3-CL-I1 — INFO — transition: tonight's cron may already be on the old ci.yml
`scripts/sweep-gate.py:84-87` (SWEEP_PARITY comment) assumes "the first dispatch after the merge, 12-17 01:57 — STANDS DOWN". At
review time it is about 01:50 PST on 12-17, and the branch is not merged.

A run created before the merge uses the old ci.yml. It has no `sweep-gate` job, so `classify` reads it as "none". This applies to
tonight's dispatch, or to the 12-17 08:30 UTC tick's cron if GitHub creates it before the merge lands.

**Worst case:** one extra old-style sweep on night 12-16. The next gated sweep is night 12-17 (12-18 01:57), so the marker gap from
night 12-15's marker is about 63 h, under 78. No double sweep inside the gated regime and no breach. The comment's date simply goes
stale.

**fix_induced: false.**

## Refutation attempts that did NOT find a defect

| Attempt | Result |
|---|---|
| Daily 01:57 dispatch plus a cron 10.5 h late, 12-25 → 01-05 (year boundary; 12-31 is odd, 01-01 is even, ordinals are continuous) | sweeps exactly every other night, never twice in a night |
| The same across DST spring 2027-03-14 and DST fall 2027-11-07 | alternation unbroken |
| Dispatch at 23:59, 00:01 and 11:59 of one night | one night, one sweep; 12:01 is the next night (non-sweep) |
| Backstop only, lags of 9 and 21 h alternating | alternates; worst start gap 60 h, marker gap ≤ 73 h |
| Dispatch late, after that night's backstop already started | backstop sweeps, dispatch stands down (`started`) |
| Cron 24.5 h late | read as the next night: the documented bound |
| Two dispatches, one night; a pending one replaced (concurrency group, cancel-in-progress false) | the second reads the first as live or started and stands down; a cancelled pending run leaves no gate success and is "none" |
| Worst healthy marker gaps | backstop→backstop 60 + 13 = 73; dispatch→dispatch 50 + 6.5 = 56.5; dispatch→backstop ≤ 75.05 (R3-CL-L2). All are under 78, so no stale flag on a healthy schedule |
| `ci.yml`: `max-parallel: ${{ fromJSON(needs.sweep-gate.outputs.maxpar \|\| '256') }}`; `mutation-sweep` `needs: sweep-gate` + `run == 'true'`; `mutation-sweep-complete` `run != 'false'`; record steps only for refs/pull or master | consistent per event; a PR or push (gate skipped) gets 256 and the old path |
| `ci-capacity.py` `ci_schedule_parallel(ci_text, gate_text)` and workflow_dispatch counted heavy | no defect |
| `session-state.py` `read_stale_hours` (every binding counted: augmented, annotated, walrus, nested, tuple targets) | no defect beyond R3-CL-L3 |

## Suites (at 0d7f25770, nothing edited in the worktree)

| Command | Result |
|---|---|
| `python3 scripts/sweep-gate.py --self-test` | 72/72, rc 0 |
| `python3 scripts/session-state.py --self-test` | 188/188, rc 0 |
| `python3 scripts/check-plan-code.py --self-test` | 678/678, rc 0 |
| `python3 scripts/check-plan-code.py --anchors .` | every anchor resolves: 119 manifests, 9416 entries, rc 0 |
| `check-plan-code.py --mutate <copy> --only scripts/sweep-gate.py` (git-archive copy, no `--allow-long-local`) | 63 mutations, 63 killed, 0 survivors |
| 8 extra hand mutants on sweep-gate.py (drop `later and`; `>=`→`>`; fetch_since 2→1 days; the `mine` fallback; `<=` me; offset 11 and 13; DAY_HOURS widened) | 8/8 killed |
| The 9 backlog-#981 mutations in `scripts/mutations/session-state.json`, applied one at a time on the copy | 9/9 killed: self-test rc 1, the named case red in each |
| `session-state.py --self-test` with `sweep-gate.py` removed (R3-CL-L3 control) | 181/188, 7 FAIL |

No CI run of this head was observed. Nothing here was dispatched, pushed or committed.

VERDICT: CONVERGED
