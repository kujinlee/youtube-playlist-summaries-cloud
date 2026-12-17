Reviewed head: b30d490bd061017dabf43e36fd95d6e836bd9dfa

# nightly-dispatch (backlog #981) — round 1 — Claude half

Reviewed range: `origin/master...b30d490bd` (`705e02afe`, `b30d490bd`). 16 files, +1266 / -113.

## What I ran (at b30d490bd, in the worktree, nothing edited)

| Command | Result |
|---|---|
| `python3 scripts/sweep-gate.py --self-test` | 44/44 passed (rc 0) |
| `python3 scripts/session-state.py --self-test` | 185/185 passed (rc 0) |
| `python3 scripts/ci-capacity.py --self-test` | 901/901 passed (rc 0) |
| `python3 scripts/sweep-costs.py --self-test` | 69/69 passed (rc 0) |
| `python3 scripts/check-merge-ready.py --self-test` | 474/474 passed (rc 0) |
| `python3 scripts/check-plan-code.py --anchors .` | every anchor resolves exactly once: 119 manifests, 9384 entries (rc 0) |
| Parse `ci.yml` (Ruby `YAML.load_file`; no PyYAML is installed here) | parses. Jobs `verify, sweep-gate, mutation-sweep, mutation-sweep-complete`; triggers `pull_request, push, schedule, workflow_dispatch`; no job has a `name:` key, so the jobs API name is the job id `mutation-sweep-complete` |

No CI run of this branch exists (`gh run list --branch nightly-dispatch` is empty), so nothing below was OBSERVED on GitHub.

## Item (4): `needs` / `if` on each event (the item I was asked to weight)

The exact expressions at b30d490bd:

- `sweep-gate` (ci.yml:1314): `if: github.event_name == 'schedule' || github.event_name == 'workflow_dispatch'`
- `mutation-sweep` (ci.yml:1397-1398): `needs: sweep-gate`, `if: ${{ !cancelled() && (github.event_name != 'push' || github.ref != 'refs/heads/master') && ((github.event_name != 'schedule' && github.event_name != 'workflow_dispatch') || needs.sweep-gate.outputs.run == 'true') }}`
- `max-parallel` (ci.yml:1485): `${{ fromJSON(needs.sweep-gate.outputs.maxpar || '256') }}`
- `mutation-sweep-complete` (ci.yml:1870, 1884): `needs: [sweep-gate, mutation-sweep]`, `if: ${{ always() && (github.event_name != 'push' || github.ref != 'refs/heads/master') && ((github.event_name != 'schedule' && github.event_name != 'workflow_dispatch') || needs.sweep-gate.outputs.run != 'false') }}`

Per event:

| Event | sweep-gate | mutation-sweep | complete | Marker / alert |
|---|---|---|---|---|
| `pull_request` | skipped | `!cancelled()` true; clause 2 true; clause 3 true (not nightly) → **runs**; maxpar `'' \|\| '256'` → 256 | runs (as before) | the alert step only validates (`EVENT == pull_request`); no marker |
| push to `master` | skipped | clause 2 false → skipped (as before) | clause 2 false → skipped (as before) | none |
| push to `batch/**` | skipped | runs (as before) | runs; download/alert steps skipped by their `batch/` clause (as before) | none |
| `schedule` / `workflow_dispatch`, gate `run=true` | runs | runs, maxpar 6 or 12 | runs | marker on master attempt 1 when green; alert on red |
| same, gate `run=false` | runs | skipped | `'false' != 'false'` false → skipped | none, correct |
| same, gate CRASHED (no output) | failed | `'' == 'true'` false → skipped | `'' != 'false'` true → runs, `SWEEP=skipped` → red, files `sweep-red` | loud, as the docstring says |
| dispatch with `force: true` | runs, writes `run=true` without reading runs | runs | runs | as `run=true` |

**Verified against GitHub's docs** (via a fetch of the expressions and contexts pages): "A default status check of `success()` is applied unless you include one of these functions", and `!cancelled()` is the docs' recommended alternative to `always()` — so the implicit `success()` that would skip a dependant of a skipped need is NOT applied, and `mutation-sweep` runs on a pull request. `needs` is listed in the context availability of `jobs.<job_id>.strategy`. A nonexistent property dereferences to the empty string.
**Inferred, not verified:** that a skipped job's `outputs.maxpar` is that empty string (the docs do not speak of skipped jobs' outputs directly; `||` returning its right operand on `''` is the same idiom this file already relies on in `&& 135 || 70`); that the jobs API lists a job skipped by its `if:` with `conclusion: skipped` (the schema has the enum value; the docs do not say so for this case); and that `actions: read` is enough for both GETs (the docs say only "read access to the repository"). The first real dispatch is the test of all three, as backlog row 981 already says of `max-parallel`.

**I found no PR or push regression.** A PR run does not silently skip the sweep.

## Findings

### M1 — MEDIUM — the 44 h cadence has ~0.5 h of margin over the measured cron lag, and none under PDT: the backstop sweeps in the working day and pulls the cadence onto it
`scripts/sweep-gate.py:54` (`CADENCE_HOURS = 44`), `decide` at :97-110.

The dispatch is at 01:57 America/Los_Angeles. The NEXT night's cron tick is 08:30 UTC, and GitHub created it 9-21 h late (the docstring's measurement — two samples). The backstop of the night AFTER a sweep is therefore created at:
- PST (dispatch 09:57 UTC): D + 22 h 33 m + 9..21 h = **D + 31.5 .. 43.5 h** — under 44 h by 27 minutes at the measured maximum;
- PDT (dispatch 08:57 UTC): D + 23 h 33 m + 9..21 h = **D + 32.5 .. 44.5 h** — the measured maximum lag is already OVER 44 h.

Scenario (any summer night with a 21 h lag, or a winter night with a lag over 21.5 h — the bound came from two samples): the backstop's gate sees the dispatch sweep at 44.5 h, RUNS a full sweep created at ~14:30 PT, at `DAY_MAXPAR` 6 (so ~16 waves, ~10-12 h), through the working day. The next dispatch (D + 48 h) sees it in progress → SKIP; the one after (D + 72 h) sees it 27.5 h ago → SKIP; the next backstop is created 36-48 h after it and runs again if its lag is ≥ ~17 h. So once tripped, the full sweep can stay anchored to the daytime backstop for several cycles — the exact condition (`a sweep shard is still running at 10:00 America/Los_Angeles`) backlog row 981 names as its FAILS IF, and the reason #981 exists.
**Fix:** do not judge the backstop by the same 44 h rule. The backstop's only job is "the dispatch did not happen": a `schedule` run should stand down when ANY `workflow_dispatch` run of ci.yml on master (swept or stood down, not cancelled-before-gate) was created in the last ~30 h, and apply the 44 h rule only when there is none. Add a case at D + 44.5 h (a backstop the night after a dispatch sweep, PDT) that must SKIP.

### M2 — MEDIUM — a night whose gate CRASHED is counted as a sweep, so the next night stands down too: two nights with no sweep from one transient failure
`scripts/sweep-gate.py:104-108` (`r.get("conclusion") in SWEPT and job ... in SWEPT`), with `ci.yml:1884`.

When `sweep-gate` fails (checkout or setup-python transient, a Python error in the script), `mutation-sweep` is skipped and `mutation-sweep-complete` runs, reads `SWEEP=skipped` and fails. That run is then `conclusion: failure` with `mutation-sweep-complete: failure` — both in `SWEPT`. The next night's gate reads it as "swept 24 h ago", SKIPs, and master goes ~72 h without a full sweep from a run that swept nothing. It is not silent (the crashed night filed a `sweep-red` issue), but that issue says "a red sweep", not "no sweep ran, and the next night will also skip", and nobody reads it as the reason the next night is missing. It also trips the row's own FAILS IF ("two consecutive nights both stand down" in effect). The same holds for any other run where the aggregate is red because the matrix was skipped or cancelled wholesale rather than because a shard measured red.
**Fix:** read whether the sweep RAN, not whether the aggregate concluded: also take the `sweep-gate` job's conclusion (not `success` → not a sweep, so RUN), or read one `mutation-sweep (…)` matrix job and require it not `skipped`/`cancelled`. A case: run conclusion `failure`, `mutation-sweep-complete: failure`, `sweep-gate: failure` → RUN.

### M3 — MEDIUM — a `workflow_dispatch` on a non-master ref runs the full two-seed sweep and files/comments on master's `sweep-red` and `sweep-flaky` issues
`ci.yml:1314` (the gate's `if:` has no ref clause), `ci.yml:1398`, `scripts/sweep-red-alert.py:201-215`.

`workflow_dispatch` is new, and `gh workflow run CI --ref <any-branch>` (or the Actions UI's branch picker) is one keystroke away. On a feature ref: the gate reads MASTER's history (it filters `branch=master`) and, more than 44 h after a sweep or with `force`, writes `run=true`; the sweep runs full at 135 min and two seeds; `mutation-sweep-complete` runs the alert step (it exempts only `pull_request` and `refs/heads/batch/`), so a red branch sweep opens or comments on the `sweep-red` issue as if master were red, and a green one comments "full sweep green at <branch sha>" on master's open `sweep-red` issues. The marker is correctly master-only (`github.ref == 'refs/heads/master'`), so the alarm and the marker disagree about the same run. Before this branch no such path existed.
**Fix:** the gate writes `run=false` (announced) when `GITHUB_REF != refs/heads/master`, or add `github.ref == 'refs/heads/master'` to the nightly clause of both `if:`s; a case for a dispatch on `feat`.

### M4 — MEDIUM — on the backstop alone (no dispatch), the 44 h rule turns ±6 h of cron jitter into 72 h gaps, and the 60 h STALE alarm cannot hold
`scripts/sweep-gate.py:54-55` (`CADENCE_HOURS`, `GREEN_STALE_HOURS`), `session-state.py` (`FULL_SWEEP_STALE_HOURS`).

The coordinator's dispatch is a session-scoped cron (it dies with the session and expires in 7 days), so "cron only" is a real operating mode. Cron runs are created at 08:30 UTC + L, L in 9..21 h. Sweep on day 1 at L1; day 3's run is 48 + L3 - L1 h later and SKIPs whenever L1 - L3 > 4 h (e.g. L1 = 21, L3 = 9 → 36 h). Day 4 then runs, 72 h + (L4 - L1) after day 1 — up to ~72 h between green markers, past the 60 h STALE line, on a schedule where nothing is broken but the gate's own threshold. Conversely, the docstring's "60 h leaves ~6 h for a start that comes late" covers the dispatch only. So item (5)'s answer: a healthy dispatch schedule does not trip 60 h; a cron-only schedule trips it routinely; a broken dispatch that the cron backstops can stay under it only by luck of the lags.
**Fix:** M1's fix (backstop judged by "was there a dispatch") also lets the cron-only rule use a lower threshold (e.g. ≥ 30 h: a sweep the previous calendar night skips, two nights ago runs), which with lag spread 12 h gives gaps of 48 h ± 12 h, inside 60 h + run time. State the cron-only worst case in the `GREEN_STALE_HOURS` comment.

### L1 — LOW — two runs created in the same second BOTH skip; the docstring says both "decide alone"
`scripts/sweep-gate.py:97` (`if made > me: continue`) vs the docstring BOUNDS paragraph ("Two runs created in the same second both see the other as later-or-equal and both decide alone").
`made > me` keeps an EQUAL timestamp, so each sees the other as an earlier in-progress run and SKIPs — a night with no sweep. Improbable (a dispatch and a cron in one second), but the docstring states the opposite of the code. **Fix:** break ties by run id (`(made, id) > (me, my_id)`), which makes exactly one defer, and a case for the tie.

### L2 — LOW — `session-state.py` now executes `sweep-gate.py` at import
`scripts/session-state.py` (`_sweep_gate()` at module level, `FULL_SWEEP_STALE_HOURS = _sweep_gate().GREEN_STALE_HOURS`).
Any exception in sweep-gate.py's module body (a syntax error mid-edit, a bad import) now crashes the SessionStart block AND every ledger command (`--add`, `--done`), whose own docstring says the printing mode "must not fail the session". **Fix:** read the constant with a regex or `ast.literal_eval` over the file (as `ci-capacity.py` already does for `NIGHT_MAXPAR`), failing to CANNOT VERIFY for the STALE line only.

### L3 — LOW — an earlier run re-run by hand (`gh run rerun`) reads as "in progress" and stands every nightly in the 45 h window down
`scripts/sweep-gate.py:102-103`. A re-run keeps its `created_at` and goes back to `in_progress`; a re-run of one red shard of yesterday's sweep therefore SKIPs tonight's dispatch for as long as it runs. Bounded (a re-run ends), and a re-run is itself sweep work, so this is a note, not a fix request; if fixed, read `run_attempt` and treat an attempt > 1 in progress like the completed attempt before it.

## What I tried to break and could not

- **Chained skips** (item 1): a stood-down night is excluded by `conclusion == "skipped"` on `mutation-sweep-complete` and the loop looks past it; with D, C, D, C every 12-ish h the third dispatch sees only stood-down runs and D1 at 48 h (or nothing in the 45 h window) → RUN. Cases at sweep-gate.py:63-67 kill a removed `continue`.
- **In-progress runs** (item 1): an in-progress run whose own gate already stood it down is looked past (case at :275); one whose gate has not answered counts as a sweep under way, as documented.
- **Pagination**: the runs GET refuses a page shorter than `total_count` (fails toward RUN); the jobs GET is `--paginate`d and rejects two matching records.
- **A stood-down night publishing a marker or touching an issue** (item 2): `mutation-sweep-complete` is skipped on `run=false`, and the marker and alert steps live inside it — nothing runs.
- **Self-tests that pass with their guard removed** (item 6), by reading: removing `made > me`, the stood-down `continue`, the `len != t` check, or the force branch each flips a listed case. The anchors resolve.
- **The DAY/NIGHT `maxpar`** under DST: the zone, not an offset, is used and has a case in each season.

## Verdict

**CONVERGED** — no BLOCKER or HIGH (four MEDIUM, three LOW) — but M1 and M2 each defeat a stated FAILS IF of backlog row 981, and I would fold them before the first dispatch rather than file them.
