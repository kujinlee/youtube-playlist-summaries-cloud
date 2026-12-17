#!/usr/bin/env python3
"""Decide whether this CI run's FULL mutation sweep runs, and how many shards it runs at once (backlog #981).

    python3 scripts/sweep-gate.py              # in CI (`sweep-gate` job): writes `run=` and `maxpar=` to $GITHUB_OUTPUT
    python3 scripts/sweep-gate.py --self-test  # 77 cases

WHY THIS EXISTS. MEASURED 2026-12-13..16: GitHub CREATED the run of ci.yml's `schedule` (cron '30 8 * * *') 10.5-21 h
after its cron tick (runs 49181875353, 49471031141, 49713275399, 49879348669: 15.5, 20.9, 19.3, 10.5 h; earlier
samples reached 9 h). Its first job starts within 25 s of creation, so the delay is GitHub's cron dispatcher. The full
sweep (96 shards; run 49879348669 took 6.5 h at max-parallel 12) therefore landed in the working day and held 12 of the
account's 20 runner slots, and pull-request CI took 3-6 h. So the sweep is now STARTED by the coordinator with
`gh workflow run CI --ref master` (a `workflow_dispatch` run, ~01:57 America/Los_Angeles), and the cron stays as a
BACKSTOP. ⟳ OWNER 2026-12-16 22:01: the full sweep need not run every night — EVERY OTHER NIGHT.

THE RULE IS CALENDAR PARITY (⟳ r2 fold, coordinator ruling 12-17). Every nightly run belongs to one NIGHT, a date:
  a DISPATCH's night is the America/Los_Angeles date of (its created_at - NIGHT_OFFSET_HOURS). 12 h puts the boundary
    at LOCAL NOON, halfway between two 01:57 targets: a dispatch from noon on D to 11:59 on D+1 is night D — so the
    01:57 dispatch, one ten hours late, and one started the evening before all name the same night. The subtraction is
    on the local WALL clock, so a 23 h or 25 h DST day moves no dispatch to another night.
  a CRON's night is the night of the 08:30 UTC TICK it was created for — the latest 08:30 UTC at or before its
    created_at — named exactly as a dispatch at that tick would be (00:30 PST / 01:30 PDT, so the previous date).
    ⚠ BOUND: this is unambiguous only while GitHub's lag stays UNDER 24 h (measured max 21 h). A run created 24 h or
    more after its tick is read as the NEXT tick's: it is then judged as that night's run — it may sweep a night
    early or stand down a night late, but the same-night rule below still allows at most one sweep per night.
  SWEEP NIGHTS are the nights whose `date.toordinal() % 2 == SWEEP_PARITY`. Parity has no memory, so no age, window
  or history can make two consecutive nights sweep or skip, and a DST change cannot shift it (it counts dates).

THE TWO OUTPUTS (both written together, in ONE write, so the job never leaves one without the other):
  run     ⭐ a `workflow_dispatch` with input `force: true` ALWAYS runs (the manual override).
          ⛔ Otherwise a nightly on a ref other than master NEVER runs: it would sweep a branch and file on
          master's issues (r1 Claude M3).
          On a NON-sweep night every nightly stands down.
          On a sweep night a nightly RUNS unless an EARLIER run of the SAME night (in the total order created_at,
          then run id — so of two runs created in one second exactly one is earlier, r1 Codex H2) either
            STARTED A SWEEP: in any attempt its `sweep-gate` job succeeded, and in any attempt at least one
              `mutation-sweep` matrix job STARTED — at least one of its steps has a start time. ⚠ MEASURED 12-17
              (run 49872804758): a job cancelled before a runner took it reports a `started_at` and ZERO steps; a
              skipped job likewise (run 49984147287), and a queued one has none. So the job's `started_at`, status
              and conclusion prove nothing; a started step does (r2 Codex H3). Jobs are read across ALL
              attempts (`filter=all`), so a partial re-run whose latest attempt lacks the gate keeps the earlier
              attempt's evidence (r2 Codex M1); or
            is LIVE AND UNDECIDED: not completed, and its latest gate has not yet decided against a sweep (no gate
              record, a gate still queued or running, or a gate that said run whose shards have not started).
          Anything else — completed without a started shard (cancelled before its gate, a crashed gate, a stood-down
          night, a startup failure), or live with a gate that failed or stood the night down — suppresses NOTHING
          (r2 Codex H2: a cancelled or unanswered dispatch no longer holds the backstop back).
          In practice the 01:57 dispatch comes first, so it sweeps and the backstop of its night stands down; when the
          dispatch is missing or cancelled the backstop sweeps; when a backstop came first (a late dispatch), the
          dispatch stands down. Same-night identity replaces every age bound: a run of another night — however
          recent, however long its gate has waited, however it was re-run by hand — is never read.
          THIS run's own night comes from ITS created_at, never from the clock (r3 Claude L1): a re-run
          (GITHUB_RUN_ATTEMPT > 1) that the window does not list is read by one GET of the run itself, so a hand
          re-run days later is still judged as the night it was created for. ⚠ BOUND: such a re-run sees only the
          runs inside the window, so an EARLIER run of its old night is not read — on a sweep night it RUNS (one
          sweep the human asked for); it never makes a current night sweep twice, because no current night reads it.
          ⛔ FAILS TOWARD MORE: when the runs or a run's jobs cannot be read (gh fails, a page is unparseable or
          shorter than its own total_count, a record is unreadable) or the zone cannot be read, it RUNS — a doubled
          sweep costs runner time; a skipped one leaves master unswept.
  maxpar  DAY_MAXPAR when the America/Los_Angeles hour is in DAY_HOURS (08..21), else NIGHT_MAXPAR — a sweep that
          still lands in the working day leaves 14 of the 20 slots to pull requests, not 8. ⛔ A zone this runner
          cannot read is DAY_MAXPAR (the side that protects pull-request CI), announced.

GREEN_STALE_HOURS is declared HERE and read by `session-state.py` (by parsing this file, never by running it): the age
past which the last GREEN full-sweep marker is STALE. Its derivation is the comment beside the constant.

⚠ BOUNDS. "Started" is read from job records, never from the gate's `run` output (the jobs API does not return
outputs): a gate that succeeded and a matrix job that started is a run whose gate said `run=true`, because ci.yml's
matrix runs on a nightly only then. A shard that timed out inside a run whose overall conclusion is `failure` counts
as a sweep that started (its `mutation-sweep-complete` is red, and so is a sweep-red issue).

WHAT A SKIPPED RUN DOES IN ci.yml: `mutation-sweep` and `mutation-sweep-complete` are SKIPPED (their `if:`), so it
opens no `sweep-red` issue and uploads no `full-sweep-green` marker — it is not a full sweep, and the marker is the
only thing `session-state.py` counts as one. A gate job that CRASHED (no `run` output) skips the matrix but not the
aggregate job, which then reads `skipped`, goes red and files `sweep-red`: a broken gate is loud — and it is not
counted as a sweep, so a later run of the same sweep night still sweeps.
"""
from __future__ import annotations

import datetime as dt
import json
import os
import subprocess
import sys
import urllib.parse

SWEEP_EVENTS = ("schedule", "workflow_dispatch")   # the events whose ci.yml run is a FULL sweep
CRON_TICK = dt.time(8, 30)    # ci.yml's `cron: '30 8 * * *'` (UTC); a self-test case reads ci.yml for it
NIGHT_OFFSET_HOURS = 12       # a night runs from local noon to local noon: see the docstring
# SWEEP_PARITY — which nights sweep. 1: odd ordinals. CHOSEN so that the nights already swept stay on parity: the last
# full sweep before this gate, run 49879348669 (a cron created 12-16 19:02 UTC for the 12-16 08:30 tick), is night
# 12-15, ordinal 739,965 (odd). So night 12-16 (ordinal 739,966) — the first dispatch
# after the merge, 12-17 01:57 — STANDS DOWN, and night 12-17 (12-18 01:57) SWEEPS: every other night, unbroken.
SWEEP_PARITY = 1
# GREEN_STALE_HOURS — the age past which the last GREEN full-sweep marker is STALE (session-state.py reads it).
#   The marker is uploaded at a sweep's COMPLETION, so a marker gap = the gap between sweep STARTS + (this sweep's
#   duration - the previous one's) <= the start gap + the longest duration (the previous one's taken as 0).
#   START GAPS (sweep nights are exactly two nights apart, by parity):
#     dispatch only: 48 h, + 1 h across a DST change (01:57 is local time), + <= 1 h of dispatch jitter (ESTIMATED:
#       the coordinator's session timer) = 50 h;
#     backstop only: 08:30 UTC ticks are exactly 48 h apart (UTC has no DST), each run created 9..21 h late
#       (MEASURED, see the docstring) -> 48 + (21 - 9) = 60 h.
#   DURATIONS: run 49879348669 (96 shards, max-parallel 12) took 6.5 h from creation to its last job (MEASURED, one
#     run). A dispatch starts at night, at NIGHT_MAXPAR 12. A backstop is created 17:30-05:30 UTC, mostly in the
#     working day, at DAY_MAXPAR 6: twice the waves, ~13 h (ESTIMATED). ci.yml's shard limit (`&sweep-limit`, 135 min
#     on a nightly; DOCUMENTATION for this derivation, not parsed) is the hard ceiling: 8 waves x 135 = 18 h at 12,
#     16 x 135 = 36 h at 6. A sweep slower than the estimates is itself news.
#   WORST HEALTHY MARKER GAP: dispatch 50 + 6.5 = 56.5 h; backstop 60 + 13 = 73 h.
#   78 = 73 + 5 h of margin. ALARM: STALE fires at (last marker + 78 h). The missed sweep's marker was due at the
#   latest at (last marker + 56.5 h) on the dispatch path and (+ 73 h) on the backstop, so the alarm comes 21.5 h or
#   5 h after it was due — within a day on both.
#   ⚠ BOUND — A DEAD DISPATCH IS NOT ANNOUNCED BY STALE (r3 Claude L2, correcting the r2 fold's claim that it was).
#   The night the dispatch dies after a sweep and the backstop takes over, the marker gap is the start gap 48 + 21 -
#   0.45 = 68.55 h (a 01:57 PDT dispatch is 0.45 h after its tick; 67.55 h in PST) + the backstop's 13 h - the
#   dispatch sweep's 6.5 h = 75.05 h (74.05 h) < 78: no STALE line, and none after, since the backstop alone stays
#   under 73 h. This is not a gap in sweeping — the backstop sweeps every sweep night — only in WHERE the sweep runs
#   (the working day, DAY_MAXPAR). NOTHING in this repository alarms on it: it is seen only where the dispatch is
#   started (the coordinator's session) or by hand with SWEEP_RUNS_HINT's listing in session-state.py. STALE fires on
#   that night only if the backstop sweep runs past ~16 h (PDT) / ~17 h (PST) instead of the estimated 13.
GREEN_STALE_HOURS = 78
GATE_JOB = "sweep-gate"                            # ci.yml's gate job: `success` = it answered
MATRIX_JOB = "mutation-sweep"                      # the matrix: `mutation-sweep (N)`, or one `mutation-sweep` if skipped
NIGHT_MAXPAR = 12       # ci-capacity.json's "the nightly sweep" jobs_at_once reads THIS line (`ci_schedule_parallel`)
DAY_MAXPAR = 6
DAY_HOURS = range(8, 22)   # 08:00-21:59 America/Los_Angeles
ZONE = "America/Los_Angeles"
WORKFLOW_FILE = "ci.yml"
BRANCH = "master"
MASTER_REF = "refs/heads/master"
GH_TIMEOUT = 30


def _parse_time(s: str) -> dt.datetime:
    t = dt.datetime.fromisoformat(str(s).replace("Z", "+00:00"))
    if t.tzinfo is None:
        raise ValueError(f"no time zone in {s!r}")
    return t


def night_of(event: str, created: dt.datetime, zone) -> dt.date:
    """PURE. The NIGHT (a date) a nightly run created at `created` (aware) belongs to; see the docstring."""
    anchor = created
    if event == "schedule":
        u = created.astimezone(dt.timezone.utc)
        anchor = dt.datetime.combine(u.date(), CRON_TICK, tzinfo=dt.timezone.utc)
        if anchor > u:
            anchor -= dt.timedelta(days=1)   # the latest tick AT OR BEFORE creation
    wall = anchor.astimezone(zone).replace(tzinfo=None)   # the local wall clock: DST moves no run to another night
    return (wall - dt.timedelta(hours=NIGHT_OFFSET_HOURS)).date()


def is_sweep_night(night: dt.date) -> bool:
    return night.toordinal() % 2 == SWEEP_PARITY


def _is_shard(j: dict) -> bool:
    return j.get("name") == MATRIX_JOB or str(j.get("name", "")).startswith(MATRIX_JOB + " (")


def _shard_started(j: dict) -> bool:
    """A matrix job a runner actually took: at least one step started (r2 Codex H3). MEASURED 12-17: a skipped, a
    queued, and a cancelled-before-a-runner job all report ZERO steps, so the step count alone separates them — a
    status or conclusion test beside it could never decide anything."""
    return type(j.get("ran")) is int and j["ran"] > 0


def classify(r: dict, jobs: list) -> str:
    """PURE. One earlier run of the same night -> "started" | "live" | "none" (see the docstring). `jobs` is the run's
    GATE_JOB and MATRIX_JOB records over ALL attempts, each {name, status, conclusion, attempt, ran}."""
    gates = [j for j in jobs if j.get("name") == GATE_JOB]
    shards = [j for j in jobs if _is_shard(j)]
    if any(g.get("conclusion") == "success" for g in gates) and any(_shard_started(s) for s in shards):
        return "started"
    if r.get("status") == "completed":
        return "none"      # completed and no shard ever started: stood down, crashed, cancelled, or never answered
    if gates:
        g = max(gates, key=lambda x: x["attempt"])
        if g.get("status") == "completed":
            if g.get("conclusion") != "success":
                return "none"   # its latest gate crashed or was cancelled: no shard of this attempt will run
            later = [s for s in shards if s["attempt"] >= g["attempt"]]
            if later and all(s.get("conclusion") == "skipped" for s in later):
                return "none"   # its latest gate stood the night down
    return "live"          # its gate has not decided yet, or it said run and its shards have not started


def decide(event: str, force: bool, ref: str, runs: "list | None", why: "str | None", run_id: str,
           now: dt.datetime, jobs_of, zone) -> tuple[bool, str]:
    """(run, reason). `runs` is the `schedule` and `workflow_dispatch` runs of ci.yml on master, each {id, event,
    created_at, head_branch, status, conclusion}, or None with `why` when they could not be read. `jobs_of(id)` is
    (the run's gate and matrix jobs as a list, None) or (None, why) on a failed read. `zone` is ZONE's tzinfo, or
    None when it could not be read."""
    if event not in SWEEP_EVENTS:
        return True, f"the event is {event!r}, not a nightly one: nothing to decide"
    if event == "workflow_dispatch" and force:
        return True, "a workflow_dispatch with force: true always sweeps (the manual override)"
    if ref != MASTER_REF:
        return False, f"a nightly on {ref!r}, not {MASTER_REF}: only master is swept nightly (force: true overrides)"
    if zone is None:
        return True, f"the zone {ZONE} could not be read, so the night cannot be named: it RUNS (fails toward more)"
    if runs is None:
        return True, f"could not read the recent nightly runs ({why}), so it RUNS (fails toward more)"
    try:
        me_key = int(run_id)
        mine = [r for r in runs if int(r["id"]) == me_key]
        # not listed: a first attempt the list has not caught up with, created moments ago, so `now` is its night;
        # a re-run is listed by main() from its own GET (r3 Claude L1)
        me = (_parse_time(mine[0]["created_at"]) if mine else now, me_key)
        night = night_of(event, me[0], zone)
        rows = sorted((((_parse_time(r["created_at"]), int(r["id"])), r) for r in runs
                       if r["event"] in SWEEP_EVENTS and r["head_branch"] == BRANCH),
                      key=lambda x: x[0], reverse=True)
        # strictly EARLIER in the total order (so never this run itself, whose key equals `me`), and of THIS night
        same = [r for k, r in rows if k < me and night_of(r["event"], k[0], zone) == night]
    except (KeyError, TypeError, ValueError, IndexError) as exc:
        return True, f"a run record is unreadable ({exc!r}), so it RUNS (fails toward more)"
    if not is_sweep_night(night):
        return False, f"night {night} is not a sweep night (every other night: ordinal parity), so it stands down"
    for r in same:
        jobs, jwhy = jobs_of(r["id"])
        if jwhy is not None:
            return True, f"could not read run {r['id']}'s jobs ({jwhy}), so it RUNS (fails toward more)"
        kind = classify(r, jobs)
        if kind == "started":
            return False, f"run {r['id']} ({r['event']}) already started a sweep on night {night}, so SKIP"
        if kind == "live":
            return False, (f"run {r['id']} ({r['event']}) of night {night} is in progress and its gate has not "
                           f"decided against a sweep: it may be sweeping, so SKIP")
    return True, f"night {night} is a sweep night and no earlier run of it started a sweep, so it RUNS"


def fetch_since(now: dt.datetime, zone) -> dt.datetime:
    """PURE. The earliest creation time a run of THIS run's night can have: local noon of the night two before the one
    a dispatch at `now` would name. This run is a cron at most ONE night behind that (lag under 24 h), and its gate
    may have waited up to a day in the runner queue (a second); every run of its night was created after that night's
    local noon. A READ bound derived from the night, not a decision bound."""
    d = night_of("workflow_dispatch", now, zone) - dt.timedelta(days=2)
    return dt.datetime.combine(d, dt.time(NIGHT_OFFSET_HOURS), tzinfo=zone).astimezone(dt.timezone.utc)


def maxpar(now: dt.datetime) -> tuple[int, str]:
    """PURE but for the zone database. (max-parallel, reason) for a sweep starting at `now` (aware)."""
    try:
        from zoneinfo import ZoneInfo
        local = now.astimezone(ZoneInfo(ZONE))
    except Exception as exc:   # noqa: BLE001 — any zone failure takes the side that protects PR CI, announced
        return DAY_MAXPAR, f"::warning::the zone {ZONE} is unreadable here ({exc!r}), so max-parallel is {DAY_MAXPAR}"
    if local.hour in DAY_HOURS:
        return DAY_MAXPAR, f"{local:%H:%M} {ZONE} is in the working day (08-21): {DAY_MAXPAR} shards at once"
    return NIGHT_MAXPAR, f"{local:%H:%M} {ZONE} is outside the working day: {NIGHT_MAXPAR} shards at once"


def _gh(run, argv):
    try:
        p = run(["gh", "api", *argv], capture_output=True, text=True, timeout=GH_TIMEOUT)
    except (OSError, subprocess.SubprocessError) as exc:
        return None, f"gh did not run: {exc!r}"
    if p.returncode != 0:
        return None, f"gh exited {p.returncode}: {(p.stderr or p.stdout).strip()[:160]}"
    return p.stdout, None


def fetch_runs(repo: str, since: dt.datetime, run=subprocess.run) -> tuple["list | None", "str | None"]:
    """The `schedule` and `workflow_dispatch` runs of ci.yml on master created at or after `since` (`fetch_since`) —
    one read-only GET per event, so neither is cut off by the other's volume. (None, why) on any failure, or on a
    page shorter than its own total_count."""
    stamp = since.astimezone(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    out = []
    for ev in SWEEP_EVENTS:
        q = urllib.parse.urlencode({"branch": BRANCH, "event": ev, "created": f">={stamp}", "per_page": 100})
        text, why = _gh(run, [f"repos/{repo}/actions/workflows/{WORKFLOW_FILE}/runs?{q}", "--jq",
                              "{t: .total_count, a: [.workflow_runs[] | "
                              "{id, event, created_at, head_branch, status, conclusion}]}"])
        if why:
            return None, why
        try:
            page = json.loads(text)
            if not isinstance(page, dict) or not isinstance(page.get("t"), int) or not isinstance(page.get("a"), list):
                raise ValueError("not one {t, a} page")
            if len(page["a"]) != page["t"]:
                raise ValueError(f"listed {len(page['a'])} of {page['t']} {ev} runs")
        except ValueError as exc:
            return None, f"gh output unparseable ({exc})"
        out += page["a"]
    return out, None


def fetch_jobs(repo: str, run_id, run=subprocess.run) -> tuple["list | None", "str | None"]:
    """Run `run_id`'s GATE_JOB and MATRIX_JOB records over ALL attempts (`filter=all`, r2 Codex M1) as
    [{name, status, conclusion, attempt, ran}], `ran` = the steps with a start time. Paginated: a full sweep has ~99
    jobs per attempt. (None, why) on a failed or unparseable read, or on two GATE_JOB records in one attempt."""
    sel = (f'.name == "{GATE_JOB}" or .name == "{MATRIX_JOB}" or (.name | startswith("{MATRIX_JOB} ("))')
    text, why = _gh(run, ["--paginate", f"repos/{repo}/actions/runs/{run_id}/jobs?filter=all&per_page=100",
                          "--jq", f".jobs[] | select({sel}) | {{name, status, conclusion, attempt: .run_attempt, "
                                  "ran: ([.steps[]? | select(.started_at != null)] | length)}"])
    if why:
        return None, why
    try:
        found = [json.loads(line) for line in text.splitlines() if line.strip()]
        if any(not isinstance(j, dict) or not isinstance(j.get("name"), str) or type(j.get("attempt")) is not int
               or type(j.get("ran")) is not int for j in found):
            raise ValueError("a job record is not {name, status, conclusion, attempt, ran}")
        per = [j["attempt"] for j in found if j["name"] == GATE_JOB]
        if len(per) != len(set(per)):
            raise ValueError(f"two {GATE_JOB} records in one attempt")
    except ValueError as exc:
        return None, f"gh output unparseable ({exc})"
    return found, None


def fetch_run(repo: str, run_id, run=subprocess.run) -> tuple["dict | None", "str | None"]:
    """The ONE run `run_id`, as fetch_runs projects it — so a re-run older than the window is named by its own
    created_at (r3 Claude L1). (None, why) on a failed read or a record without a created_at."""
    text, why = _gh(run, [f"repos/{repo}/actions/runs/{run_id}", "--jq",
                          "{id, event, created_at, head_branch, status, conclusion}"])
    if why:
        return None, why
    try:
        rec = json.loads(text)
        if not isinstance(rec, dict) or not isinstance(rec.get("created_at"), str):
            raise ValueError("not one run record with a created_at")
    except ValueError as exc:
        return None, f"gh output unparseable ({exc})"
    return rec, None


def _load_zone():
    """IO. (ZONE's tzinfo, None) or (None, why)."""
    try:
        from zoneinfo import ZoneInfo
        return ZoneInfo(ZONE), None
    except Exception as exc:   # noqa: BLE001 — announced; decide() then fails toward more
        return None, f"the zone {ZONE} is unreadable here ({exc!r})"


def main(env=None, run=subprocess.run, now: "dt.datetime | None" = None, zone_of=_load_zone) -> int:
    env = os.environ if env is None else env
    now = now or dt.datetime.now(dt.timezone.utc)
    event, run_id, repo = env.get("GITHUB_EVENT_NAME", ""), env.get("GITHUB_RUN_ID", ""), env.get("GITHUB_REPOSITORY", "")
    ref = env.get("GITHUB_REF", "")
    force = env.get("FORCE", "") == "true"
    target = env.get("GITHUB_OUTPUT", "")
    if not target:
        print("CANNOT RUN — GITHUB_OUTPUT is not set, so there is nowhere to write the decision")
        return 2
    zone, zwhy = zone_of()
    if event in SWEEP_EVENTS and not (event == "workflow_dispatch" and force) and ref == MASTER_REF and zone:
        runs, why = fetch_runs(repo, fetch_since(now, zone), run) if repo else (None, "GITHUB_REPOSITORY is not set")
        if (runs is not None and env.get("GITHUB_RUN_ATTEMPT", "1") not in ("", "1")
                and not any(isinstance(x, dict) and str(x.get("id")) == run_id for x in runs)):
            mine, mwhy = fetch_run(repo, run_id, run)     # a re-run the window does not list (r3 Claude L1)
            runs, why = (None, f"this re-run's own record: {mwhy}") if mine is None else (runs + [mine], None)
    else:
        runs, why = [], None
    go, go_why = decide(event, force, ref, runs, why, run_id, now, lambda i: fetch_jobs(repo, i, run), zone)
    par, par_why = maxpar(now)
    with open(target, "a", encoding="utf-8") as f:
        f.write(f"run={'true' if go else 'false'}\nmaxpar={par}\n")
    if zwhy:
        print(f"::warning::{zwhy}")
    print(f"sweep: {'RUN' if go else 'SKIP'} — {go_why}")
    print(f"max-parallel: {par} — {par_why}")
    return 0


def _self_test() -> int:
    """The suite, inside `fixture_git.isolated()`: every `--self-test` runs isolated (backlog #382)."""
    import fixture_git
    with fixture_git.isolated():
        return _self_test_body()


def _self_test_body() -> int:
    import re
    import tempfile
    from zoneinfo import ZoneInfo
    ok = fail = 0

    def safe(f):
        """f(), or a RAISED string: a mutant that makes a call raise must turn ITS case red, never crash the suite
        before any `[FAIL]` line is printed (r2 fold: two fetch_jobs mutants did)."""
        try:
            return f()
        except Exception as exc:   # noqa: BLE001 — any exception is a red case, printed
            return f"RAISED {exc!r}"

    def case(label, got, want):
        nonlocal ok, fail
        if got == want:
            ok += 1
        else:
            fail += 1
            print(f"[FAIL] {label}: got {got!r} want {want!r}")

    Z = ZoneInfo(ZONE)
    U = dt.timezone.utc
    D = dt.date
    now = dt.datetime(2026, 12, 17, 19, 2, tzinfo=U)     # a cron of night 12-16 (a non-sweep night) at 10.5 h lag
    snow = now + dt.timedelta(days=1)                    # the same, a night later: night 12-17, a sweep night
    _ts = lambda t: t.astimezone(U).strftime("%Y-%m-%dT%H:%M:%SZ")   # noqa: E731
    L = lambda y, mo, d, h, mi: dt.datetime(y, mo, d, h, mi, tzinfo=Z)   # noqa: E731  a local (LA) wall time

    def r(i, ev, at, conclusion="success", status="completed", branch="master"):
        return {"id": i, "event": ev, "head_branch": branch, "status": status,
                "conclusion": conclusion if status == "completed" else None, "created_at": _ts(at)}

    def j(name, conclusion, status="completed", attempt=1, ran=None):
        if ran is None:
            ran = 0 if conclusion == "skipped" or status == "queued" else 5
        return {"name": name, "status": status, "conclusion": conclusion if status == "completed" else None,
                "attempt": attempt, "ran": ran}

    RAN = [j("sweep-gate", "success"), j("mutation-sweep (1)", "success"), j("mutation-sweep (2)", "failure")]
    RUNNING = [j("sweep-gate", "success"), j("mutation-sweep (1)", None, "in_progress")]
    QUEUED = [j("sweep-gate", "success"), j("mutation-sweep (1)", None, "queued")]
    STOOD = [j("sweep-gate", "success"), j("mutation-sweep", "skipped")]
    CRASHED = [j("sweep-gate", "failure"), j("mutation-sweep", "skipped")]
    UNANSWERED = [j("sweep-gate", None, "queued")]

    def jobs(table):
        return lambda i: (table.get(i, RAN), None)

    def Dc(runs, ev="schedule", force=False, why=None, table=None, ref="refs/heads/master", at=None, run_id="999",
           zone=Z):
        return decide(ev, force, ref, runs, why, run_id, at or snow, jobs(table or {}), zone)[0]

    # snow = 12-18 19:02 UTC. Night 12-17's runs: its dispatch at 12-18 01:57 PST, its cron created from 12-18 08:30.
    DISP = L(2026, 12, 18, 1, 57)
    CRON = dt.datetime(2026, 12, 18, 17, 30, tzinfo=U)   # night 12-17's cron at 9 h lag

    # ── the night of a run ──
    case("⭐ a dispatch's night: local noon to local noon — 01:57, 11:59 and the evening before all name the "
         "previous evening's date; noon names its own",
         [night_of("workflow_dispatch", t, Z) for t in (L(2026, 12, 17, 1, 57), L(2026, 12, 17, 11, 59),
                                                         L(2026, 12, 16, 22, 0), L(2026, 12, 17, 12, 0))],
         [D(2026, 12, 16), D(2026, 12, 16), D(2026, 12, 16), D(2026, 12, 17)])
    case("⭐ a cron's night is its 08:30 UTC tick's: created 9 h, 21 h and 23 h 59 m after the 12-17 tick is night "
         "12-16, at the next tick it is 12-17; a minute before its own tick it is still the tick before",
         [night_of("schedule", dt.datetime(2026, 12, 17, 8, 30, tzinfo=U) + dt.timedelta(hours=h), Z)
          for h in (9, 21, 23 + 59 / 60, 24, -1 / 60)],
         [D(2026, 12, 16), D(2026, 12, 16), D(2026, 12, 16), D(2026, 12, 17), D(2026, 12, 15)])
    case("⭐ a cron and the 01:57 dispatch of the same morning share a night, in PST and in PDT (a July tick is 01:30 "
         "PDT, the dispatch 01:57 PDT = 08:57 UTC)",
         [night_of("schedule", dt.datetime(2026, 12, 17, 17, 30, tzinfo=U), Z),
          night_of("workflow_dispatch", L(2026, 12, 17, 1, 57), Z),
          night_of("schedule", dt.datetime(2026, 7, 2, 17, 30, tzinfo=U), Z),
          night_of("workflow_dispatch", dt.datetime(2026, 7, 2, 8, 57, tzinfo=U), Z)],
         [D(2026, 12, 16)] * 2 + [D(2026, 7, 1)] * 2)
    case("...the zone, not a fixed offset: 15:00 UTC on 12-17 is 07:00 PST (night 12-16) in Los Angeles but night "
         "12-17 read in UTC; 20:30 UTC is 12:30 PST, night 12-17 in both",
         [night_of("workflow_dispatch", dt.datetime(2026, 12, 17, 15, 0, tzinfo=U), Z),
          night_of("workflow_dispatch", dt.datetime(2026, 12, 17, 15, 0, tzinfo=U), U),
          night_of("workflow_dispatch", dt.datetime(2026, 12, 17, 20, 30, tzinfo=U), Z)],
         [D(2026, 12, 16), D(2026, 12, 17), D(2026, 12, 17)])
    # 2026-11-01 01:00-01:59 happens TWICE (PDT, then PST); 2026-03-08 02:00-02:59 never happens.
    case("⭐ DST: both 01:57s of the 11-01 fall-back are night 10-31; the 01:57 PST of the 03-08 spring-forward is night "
         "03-07 and the next 01:57 (PDT) is 03-08; 12:30 PDT on 03-08 is night 03-08 — the WALL clock (12 absolute "
         "hours before it is 23:30 PST on 03-07), so DST moves no run",
         [night_of("workflow_dispatch", dt.datetime(2026, 11, 1, 8, 57, tzinfo=U), Z),
          night_of("workflow_dispatch", dt.datetime(2026, 11, 1, 9, 57, tzinfo=U), Z),
          night_of("workflow_dispatch", dt.datetime(2026, 3, 8, 9, 57, tzinfo=U), Z),
          night_of("workflow_dispatch", dt.datetime(2026, 3, 9, 8, 57, tzinfo=U), Z),
          night_of("workflow_dispatch", dt.datetime(2026, 3, 8, 19, 30, tzinfo=U), Z)],
         [D(2026, 10, 31), D(2026, 10, 31), D(2026, 3, 7), D(2026, 3, 8), D(2026, 3, 8)])
    case("⭐ the parity: night 12-15 (the last sweep before this gate, run 49879348669, a cron created 12-16 19:02 UTC) "
         "swept; 12-16 (the first dispatch after the merge) stands down; 12-17 sweeps",
         [night_of("schedule", dt.datetime(2026, 12, 16, 19, 2, 39, tzinfo=U), Z),
          [is_sweep_night(D(2026, 12, d)) for d in (15, 16, 17)]],
         [D(2026, 12, 15), [True, False, True]])
    case("...consecutive nights alternate across a month end, a year end and both DST changes",
         [all(is_sweep_night(a) != is_sweep_night(a + dt.timedelta(days=1))
              for a in (D(2026, 11, 30), D(2026, 12, 31), D(2026, 10, 31), D(2026, 3, 7)))], [True])
    case("⭐ ci.yml's cron is still the tick this file names ('30 8 * * *')",
         re.findall(r"- cron: '([^']*)'", open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..",
                                                            ".github", "workflows", WORKFLOW_FILE),
                                               encoding="utf-8").read()),
         [f"{CRON_TICK.minute} {CRON_TICK.hour} * * *"])

    # ── the rule on one night ──
    case("⭐ a sweep night with nothing earlier: a dispatch RUNs, and so does a cron",
         [Dc([], ev="workflow_dispatch", at=DISP), Dc([], at=CRON)], [True, True])
    case("⭐ a NON-sweep night: a dispatch and a cron both stand down, whatever ran before",
         [Dc([], ev="workflow_dispatch", at=L(2026, 12, 17, 1, 57)), Dc([], at=now)], [False, False])
    case("⭐ the backstop after its night's dispatch STARTED a sweep (completed, or still running): SKIP",
         [Dc([r(1, "workflow_dispatch", DISP)], at=CRON),
          Dc([r(1, "workflow_dispatch", DISP, status="in_progress")], at=CRON, table={1: RUNNING})], [False, False])
    case("⭐ the backstop after its night's dispatch, still in progress and UNDECIDED (no gate yet, a queued gate, or a "
         "gate that said run with its shards queued): SKIP",
         [Dc([r(1, "workflow_dispatch", DISP, status="queued")], at=CRON, table={1: []}),
          Dc([r(1, "workflow_dispatch", DISP, status="in_progress")], at=CRON, table={1: UNANSWERED}),
          Dc([r(1, "workflow_dispatch", DISP, status="in_progress")], at=CRON, table={1: QUEUED})],
         [False, False, False])
    case("⭐ r2 Codex H2: the backstop after a dispatch CANCELLED before its gate, or one that never answered "
         "(startup failure): it SWEEPS — only started evidence or a live run holds it back",
         [Dc([r(1, "workflow_dispatch", DISP, "cancelled")], at=CRON, table={1: []}),
          Dc([r(1, "workflow_dispatch", DISP, "cancelled")], at=CRON, table={1: [j("sweep-gate", "cancelled")]}),
          Dc([r(1, "workflow_dispatch", DISP, "startup_failure")], at=CRON, table={1: []})], [True, True, True])
    case("...the backstop after a dispatch whose gate CRASHED, or that stood down, or was cancelled after its gate said "
         "run but before any shard started: it SWEEPS",
         [Dc([r(1, "workflow_dispatch", DISP, "failure")], at=CRON, table={1: CRASHED}),
          Dc([r(1, "workflow_dispatch", DISP)], at=CRON, table={1: STOOD}),
          Dc([r(1, "workflow_dispatch", DISP, "cancelled")], at=CRON,
             table={1: [j("sweep-gate", "success"), j("mutation-sweep (1)", "cancelled", ran=0)]})],
         [True, True, True])
    case("...a LIVE run whose gate already crashed, or already stood the night down, holds nothing back",
         [Dc([r(1, "workflow_dispatch", DISP, status="in_progress")], at=CRON, table={1: CRASHED}),
          Dc([r(1, "workflow_dispatch", DISP, status="in_progress")], at=CRON, table={1: STOOD}),
          Dc([r(1, "workflow_dispatch", DISP, status="in_progress")], at=CRON,
             table={1: [j("sweep-gate", "failure")]})], [True, True, True])
    case("⭐ r2 Codex H3: MIXED records — gate success, shards skipped, queued, and cancelled with no step run (as "
         "measured) — in a completed run is NO sweep: the backstop RUNs; one cancelled shard that ran a step is one",
         [Dc([r(1, "workflow_dispatch", DISP, "cancelled")], at=CRON,
             table={1: [j("sweep-gate", "success"), j("mutation-sweep (1)", "skipped"),
                        j("mutation-sweep (2)", None, "queued"), j("mutation-sweep (3)", "cancelled", ran=0)]}),
          Dc([r(1, "workflow_dispatch", DISP, "cancelled")], at=CRON,
             table={1: [j("sweep-gate", "success"), j("mutation-sweep (1)", "skipped"),
                        j("mutation-sweep (3)", "cancelled", ran=2)]})], [True, False])
    case("...a shard counts only with its gate's success, and a non-matrix job (`mutation-sweep-complete`) is no shard",
         [Dc([r(1, "workflow_dispatch", DISP, "failure")], at=CRON,
             table={1: [j("sweep-gate", "failure"), j("mutation-sweep (1)", "success")]}),
          Dc([r(1, "workflow_dispatch", DISP, "failure")], at=CRON,
             table={1: [j("sweep-gate", "success"), j("mutation-sweep-complete", "failure")]})], [True, True])
    case("⭐ r2 Codex M1: a partial re-run whose LATEST attempt lacks the gate keeps the earlier attempt's evidence: "
         "SKIP (and a live re-run's own queued shard does not undo it)",
         [Dc([r(1, "workflow_dispatch", DISP, "failure")], at=CRON,
             table={1: [j("sweep-gate", "success", attempt=1), j("mutation-sweep (1)", "failure", attempt=1),
                        j("mutation-sweep (1)", "success", attempt=2)]}),
          Dc([r(1, "workflow_dispatch", DISP, status="in_progress")], at=CRON,
             table={1: [j("sweep-gate", "success", attempt=1), j("mutation-sweep (2)", "success", attempt=1),
                        j("mutation-sweep (1)", None, "queued", attempt=2)]})], [False, False])
    case("...a re-run whose new gate stood down, after an attempt whose gate crashed: no sweep (the latest gate decides "
         "a live run; the earlier gate's failure proves nothing)",
         Dc([r(1, "workflow_dispatch", DISP, status="in_progress")], at=CRON,
            table={1: [j("sweep-gate", "failure", attempt=1), j("sweep-gate", "success", attempt=2),
                       j("mutation-sweep", "skipped", attempt=2)]}), True)
    case("⭐ a LIVE re-run is judged by its LATEST gate: after an attempt that stood down, a new gate still queued, or "
         "one that said run before its matrix is listed, is undecided: SKIP",
         [Dc([r(1, "workflow_dispatch", DISP, status="in_progress")], at=CRON,
             table={1: [j("sweep-gate", "success", attempt=1), j("mutation-sweep", "skipped", attempt=1),
                        j("sweep-gate", None, "queued", attempt=2)]}),
          Dc([r(1, "workflow_dispatch", DISP, status="in_progress")], at=CRON,
             table={1: [j("sweep-gate", "success", attempt=1), j("mutation-sweep", "skipped", attempt=1),
                        j("sweep-gate", "success", attempt=2)]})], [False, False])
    case("⭐ never two in one night: a dispatch after its night's backstop STARTED (a late dispatch) stands down; a "
         "second dispatch after the first stands down",
         [Dc([r(1, "schedule", CRON)], ev="workflow_dispatch", at=CRON + dt.timedelta(hours=1)),
          Dc([r(1, "workflow_dispatch", DISP)], ev="workflow_dispatch", at=DISP + dt.timedelta(hours=1))],
         [False, False])
    case("⭐ SAME-NIGHT identity replaces every age bound: a sweep the night before (24 h ago), a live, undecided "
         "run of an older night re-run by hand, and a cron created a minute before its tick (88 min before this "
         "dispatch, so the night before) hold nothing back",
         [Dc([r(1, "workflow_dispatch", DISP - dt.timedelta(days=1))], ev="workflow_dispatch", at=DISP),
          Dc([r(1, "schedule", CRON - dt.timedelta(days=2), status="in_progress")], at=CRON, table={1: UNANSWERED}),
          Dc([r(1, "schedule", dt.datetime(2026, 12, 18, 8, 29, tzinfo=U))], ev="workflow_dispatch", at=DISP)],
         [True, True, True])
    case("...a sweep night's cron at the latest lag (23 h 59 m) still sees its night's dispatch, 31 h earlier",
         Dc([r(1, "workflow_dispatch", DISP)], at=dt.datetime(2026, 12, 19, 8, 29, tzinfo=U)), False)
    case("a sweep that ended RED still counts as started: SKIP",
         Dc([r(1, "workflow_dispatch", DISP, "failure")], at=CRON), False)
    case("⭐ a workflow_dispatch with force: true ALWAYS runs — on a non-sweep night, after a sweep, unreadable runs",
         [Dc([], ev="workflow_dispatch", force=True, at=now),
          Dc([r(1, "workflow_dispatch", DISP)], ev="workflow_dispatch", force=True, at=DISP + dt.timedelta(hours=1)),
          Dc(None, ev="workflow_dispatch", force=True, why="x")], [True, True, True])
    case("force on a schedule run is no override (a cron has no inputs)", Dc([], force=True, at=now), False)
    # ── the total order (r1 Codex H2 = Claude L1) ──
    case("⭐ a run created AFTER this one is never its reason",
         Dc([r(4242, "workflow_dispatch", DISP), r(7, "schedule", CRON, status="in_progress")],
            ev="workflow_dispatch", run_id="4242", at=CRON + dt.timedelta(hours=1), table={7: UNANSWERED}), True)
    tie = [r(500, "schedule", CRON, status="in_progress"), r(501, "workflow_dispatch", CRON, status="in_progress")]
    case("⭐ r1 Codex H2: two runs of one night created in the SAME second, both undecided: exactly ONE skips — the "
         "higher run id",
         [decide("schedule", False, "refs/heads/master", tie, None, "500", CRON, jobs({501: UNANSWERED}), Z)[0],
          decide("workflow_dispatch", False, "refs/heads/master", tie, None, "501", CRON, jobs({500: UNANSWERED}),
                 Z)[0]], [True, False])
    case("⭐ THIS run is never its own reason (gh gives an int id, the env a string)",
         Dc([r(999, "workflow_dispatch", DISP, status="in_progress")], ev="workflow_dispatch", at=DISP,
            table={999: RUNNING}), True)
    case("...this run's night is read from its OWN created_at, not the clock: a cron created 12-18 08:29 UTC (night "
         "12-16, not a sweep night) whose gate runs at 08:31 (night 12-17, a sweep night, by the clock) stands down; "
         "and one created 12-19 08:29 UTC (night 12-17) whose gate runs at 08:31 still sees its night's dispatch",
         [Dc([r(999, "schedule", dt.datetime(2026, 12, 18, 8, 29, tzinfo=U))],
             at=dt.datetime(2026, 12, 18, 8, 31, tzinfo=U)),
          Dc([r(1, "workflow_dispatch", DISP), r(999, "schedule", dt.datetime(2026, 12, 19, 8, 29, tzinfo=U))],
             at=dt.datetime(2026, 12, 19, 8, 31, tzinfo=U))], [False, False])
    case("a push or a pull request run of ci.yml is not a nightly",
         Dc([r(1, "push", DISP), r(2, "pull_request", DISP)], at=CRON), True)
    case("a nightly on another branch is not master's", Dc([r(1, "workflow_dispatch", DISP, branch="feat")], at=CRON),
         True)
    case("a push or pull-request EVENT is not decided here: RUN", Dc([], ev="push", at=now), True)
    # ── a nightly on a ref other than master (r1 Claude M3) ──
    case("⭐ r1 Claude M3: a dispatch on a feature ref never sweeps (whatever ran) — unless forced",
         [Dc([], ev="workflow_dispatch", ref="refs/heads/feat", at=DISP),
          Dc(None, ev="workflow_dispatch", ref="refs/heads/feat", why="x", at=DISP),
          Dc([], ev="workflow_dispatch", ref="refs/heads/feat", force=True, at=now)], [False, False, True])
    # ── fails toward more ──
    case("⭐ runs that could not be read: RUN, and says why (even on a non-sweep night: the night was not read)",
         decide("schedule", False, "refs/heads/master", None, "gh exited 1: HTTP 502", "999", now, jobs({}), Z),
         (True, "could not read the recent nightly runs (gh exited 1: HTTP 502), so it RUNS (fails toward more)"))
    case("⭐ an unreadable zone: RUN, and says why", decide("schedule", False, "refs/heads/master", [], None, "999",
                                                          now, jobs({}), None),
         (True, f"the zone {ZONE} could not be read, so the night cannot be named: it RUNS (fails toward more)"))
    case("⭐ a same-night run's jobs that could not be read: RUN",
         decide("schedule", False, "refs/heads/master", [r(1, "workflow_dispatch", DISP)], None, "999", CRON,
                lambda i: (None, "gh exited 1: x"), Z)[0], True)
    case("an unreadable record (no created_at, a naive time, a non-numeric id) RUNS",
         [Dc([{"id": 1, "event": "schedule", "head_branch": "master"}], at=now),
          Dc([{**r(1, "schedule", now), "created_at": "2026-12-16T10:00:00"}], at=now),
          Dc([r(1, "schedule", now)], run_id="", at=now)], [True, True, True])

    # ── the two-week calendar: exactly every other night, never two in one night ──
    def simulate(plan):
        """plan: [(night, created, event, fate)]. Every run decides on the runs created before it, in order; a sweep
        is left IN PROGRESS (shards started), a stand-down completes with its matrix skipped. -> {night: sweeps}."""
        runs, table, swept = [], {}, {}
        for i, (night, at, ev, fate) in enumerate(sorted(plan, key=lambda p: p[1]), start=1):
            if fate == "cancel":
                runs.append(r(i, ev, at, "cancelled"))
                table[i] = []
                swept.setdefault(night, 0)
                continue
            runs.append(r(i, ev, at, status="in_progress"))
            go = decide(ev, False, "refs/heads/master", runs, None, str(i), at + dt.timedelta(minutes=1),
                        jobs(table), Z)[0]
            table[i] = RUNNING if go else STOOD
            if not go:
                runs[-1] = r(i, ev, at)
            swept[night] = swept.get(night, 0) + go
        return swept

    def every_other(swept):
        nights = sorted(swept)
        hit = [n for n in nights if swept[n]]
        return (max(swept.values()) <= 1, [(b - a).days for a, b in zip(hit, hit[1:])] == [2] * (len(hit) - 1),
                len(hit) == len(nights) // 2, all(swept[n] == is_sweep_night(n) for n in nights))

    def disp(n, hh=1, mm=57):   # night n's dispatch at hh:mm local the next morning
        return n, dt.datetime.combine(n + dt.timedelta(days=1), dt.time(hh, mm), tzinfo=Z), "workflow_dispatch", "ok"

    def cron(n, lag):            # night n's cron: the 08:30 UTC tick of n + 1, created `lag` h late
        tick = dt.datetime.combine(n + dt.timedelta(days=1), CRON_TICK, tzinfo=U)
        return n, tick + dt.timedelta(hours=lag), "schedule", "ok"

    weeks = [D(2026, 12, 16) + dt.timedelta(days=k) for k in range(14)]
    ALL = (True, True, True, True)
    case("⭐ calendar, dispatch only: every other night, one sweep each", every_other(simulate([disp(n) for n in weeks])),
         ALL)
    case("⭐ calendar, backstop only at 9 h, at 21 h, and alternating 9/21 h lag",
         [every_other(simulate([cron(n, lag) for n in weeks])) for lag in (9, 21)]
         + [every_other(simulate([cron(n, 9 if k % 2 else 21) for k, n in enumerate(weeks)])),
            every_other(simulate([cron(n, 21 if k % 2 else 9) for k, n in enumerate(weeks)]))], [ALL] * 4)
    case("⭐ calendar, mixed: a dispatch and a backstop every night (lag alternating 9/21 h): one sweep per sweep night",
         every_other(simulate([p for k, n in enumerate(weeks) for p in (disp(n), cron(n, 9 if k % 2 else 21))])), ALL)
    cancelled = [p for k, n in enumerate(weeks)
                 for p in ((n, disp(n)[1], "workflow_dispatch", "cancel") if n == D(2026, 12, 19) else disp(n),
                           cron(n, 21))]
    case("⭐ calendar, one sweep night's dispatch CANCELLED before its gate (12-19): that night's backstop sweeps, and "
         "the cadence holds", (every_other(simulate(cancelled)), simulate(cancelled)[D(2026, 12, 19)]), (ALL, 1))
    case("calendar, LATE dispatches (10:00 local, after a 9 h-lag backstop at 09:30 PST): the backstop sweeps, the "
         "dispatch stands down",
         every_other(simulate([p for n in weeks for p in (disp(n, 10, 0), cron(n, 9))])), ALL)
    fall = [D(2026, 10, 25) + dt.timedelta(days=k) for k in range(14)]
    spring = [D(2026, 3, 1) + dt.timedelta(days=k) for k in range(14)]
    case("⭐ calendar across DST: the 11-01 fall-back and the 03-08 spring-forward, dispatch only and mixed",
         [every_other(simulate([disp(n) for n in fall])), every_other(simulate([disp(n) for n in spring])),
          every_other(simulate([p for k, n in enumerate(fall) for p in (disp(n), cron(n, 9 if k % 2 else 21))])),
          every_other(simulate([p for k, n in enumerate(spring) for p in (disp(n), cron(n, 21 if k % 2 else 9))]))],
         [ALL] * 4)
    case("...the simulator's own check fails when a night sweeps twice or two nights in a row (it can fail)",
         [every_other({D(2026, 12, 17): 2, D(2026, 12, 18): 0}), every_other({D(2026, 12, 17): 1, D(2026, 12, 18): 1})],
         [(False, True, True, False), (True, False, False, False)])

    M = lambda y, mo, d, h, mi: maxpar(dt.datetime(y, mo, d, h, mi, tzinfo=U))[0]   # noqa: E731
    # PST is UTC-8 in December, PDT UTC-7 in July.
    case("⭐ 01:57 PST (09:57 UTC) is night: 12", M(2026, 12, 16, 9, 57), NIGHT_MAXPAR)
    case("⭐ 11:02 PST (19:02 UTC, the measured 12-16 backstop) is day: 6", M(2026, 12, 16, 19, 2), DAY_MAXPAR)
    case("the day's edges in PST: 07:59 night, 08:00 day, 21:59 day, 22:00 night",
         [M(2026, 12, 16, 15, 59), M(2026, 12, 16, 16, 0), M(2026, 12, 17, 5, 59), M(2026, 12, 17, 6, 0)],
         [NIGHT_MAXPAR, DAY_MAXPAR, DAY_MAXPAR, NIGHT_MAXPAR])
    case("⭐ the zone, not a fixed offset: 15:30 UTC is 08:30 PDT in July (day), 07:30 PST in December (night)",
         [M(2026, 7, 1, 15, 30), M(2026, 12, 1, 15, 30)], [DAY_MAXPAR, NIGHT_MAXPAR])
    case("the reason names the local time and the zone, at `now` (11:02 PST)",
         maxpar(now)[1][:43], "11:02 America/Los_Angeles is in the working")
    case("the pinned constants (ci-capacity reads NIGHT_MAXPAR; session-state reads GREEN_STALE_HOURS)",
         (NIGHT_MAXPAR, DAY_MAXPAR, GREEN_STALE_HOURS, SWEEP_PARITY, NIGHT_OFFSET_HOURS), (12, 6, 78, 1, 12))

    # ── the read bound covers every run of this run's night ──
    case("⭐ fetch_since: local noon two nights before the clock's own — for a gate at 12-19 08:29 UTC (night 12-17's "
         "cron at its latest lag) it is 12-16 20:00 UTC, before night 12-17's earliest run (12-17 noon PST)",
         (fetch_since(dt.datetime(2026, 12, 19, 8, 29, tzinfo=U), Z),
          fetch_since(dt.datetime(2026, 12, 19, 8, 29, tzinfo=U), Z)
          <= dt.datetime.combine(D(2026, 12, 17), dt.time(12), tzinfo=Z)),
         (dt.datetime(2026, 12, 16, 20, 0, tzinfo=U), True))
    case("...the bound is the ZONE's noon: the same clock read in UTC gives 12-16 12:00 UTC, not 20:00",
         fetch_since(dt.datetime(2026, 12, 19, 8, 29, tzinfo=U), U), dt.datetime(2026, 12, 16, 12, 0, tzinfo=U))
    case("...and with that cron's gate queued a further day (12-20 08:28 UTC) it still reaches night 12-17's noon; in "
         "PDT noon is 19:00 UTC",
         (fetch_since(dt.datetime(2026, 12, 20, 8, 28, tzinfo=U), Z)
          <= dt.datetime.combine(D(2026, 12, 17), dt.time(12), tzinfo=Z),
          fetch_since(dt.datetime(2026, 7, 10, 9, 0, tzinfo=U), Z)),
         (True, dt.datetime(2026, 7, 7, 19, 0, tzinfo=U)))

    class P:
        def __init__(self, rc, out, err=""):
            self.returncode, self.stdout, self.stderr = rc, out, err

    def fake(pages):
        calls = []

        def run(argv, **kw):
            calls.append(argv)   # past the scripted pages: an empty page, so an extra GET is COUNTED, not a crash
            return pages[len(calls) - 1] if len(calls) <= len(pages) else P(0, '{"t": 0, "a": []}')
        return run, calls

    _pg = lambda *a: P(0, json.dumps({"t": len(a), "a": list(a)}))   # noqa: E731
    run, calls = fake([_pg(r(1, "schedule", now)), _pg(r(2, "workflow_dispatch", now))])
    got, why = fetch_runs("o/r", dt.datetime(2026, 12, 15, 20, 0, tzinfo=U), run)
    case("⭐ fetch asks once per nightly event and joins them", ([x["id"] for x in got], why), ([1, 2], None))
    case("...each GET names master, its event, the created>= bound it is given (in UTC), and status + conclusion",
         [all(s in a[2] for s in ("branch=master", f"event={ev}", "created=%3E%3D2026-12-15T20%3A00%3A00Z"))
          and "status, conclusion" in a[4] for a, ev in zip(calls, SWEEP_EVENTS)], [True, True])
    run, calls = fake([_pg(), _pg()])
    fetch_runs("acme/tools", L(2026, 7, 7, 12, 0), run)
    case("...the GET names the repository it is given, and a local bound is written in UTC",
         [(a[2].split("?")[0], "created=%3E%3D2026-07-07T19%3A00%3A00Z" in a[2]) for a in calls],
         [("repos/acme/tools/actions/workflows/ci.yml/runs", True)] * 2)
    run, _ = fake([P(0, json.dumps({"t": 2, "a": [r(1, "schedule", now)]})), _pg()])
    case("⭐ a page SHORTER than its total_count is a reason, never a partial list",
         fetch_runs("o/r", now, run)[0], None)
    got = []
    for rid in (4242, 77):
        run, calls = fake([P(0, json.dumps(r(rid, "workflow_dispatch", now)))])
        got.append((fetch_run("acme/tools", rid, run)[0]["id"], calls[0][2]))
    case("fetch_run GETs the run it is NAMED, in the repository it is given (two ids, so neither is a constant)",
         got, [(4242, "repos/acme/tools/actions/runs/4242"), (77, "repos/acme/tools/actions/runs/77")])
    case("a gh failure is a reason naming it", fetch_runs("o/r", now, fake([P(1, "", "HTTP 502")])[0]),
         (None, "gh exited 1: HTTP 502"))
    case("unparseable output is a reason", (fetch_runs("o/r", now, fake([P(0, "<html>")])[0])[1] or "")[:22],
         "gh output unparseable ")
    _lines = lambda *js: P(0, "".join(json.dumps(x) + "\n" for x in js))   # noqa: E731
    run, calls = fake([_lines(j("sweep-gate", "success"), j("mutation-sweep (1)", "success"))])
    case("⭐ the jobs GET is paginated, reads ALL attempts (r2 Codex M1), names the run, selects the gate and the matrix "
         "(not the aggregate), and projects the attempt and the started steps",
         (fetch_jobs("acme/tools", 77, run), calls[0][:3] == ["gh", "api", "--paginate"],
          any(a.startswith("repos/acme/tools/actions/runs/77/jobs?filter=all&") for a in calls[0]),
          any('.name == "sweep-gate"' in a and 'startswith("mutation-sweep (")' in a
              and '.name == "mutation-sweep"' in a and "attempt: .run_attempt" in a
              and "select(.started_at != null)" in a for a in calls[0])),
         (([j("sweep-gate", "success"), j("mutation-sweep (1)", "success")], None), True, True, True))
    case("...no such job is an empty list; one gate per attempt over two attempts is fine; two gates in ONE attempt, a "
         "record without attempt or ran, garbage, or a gh failure, is a reason",
         safe(lambda: [fetch_jobs("o/r", 1, fake([P(0, "")])[0]),
          len(fetch_jobs("o/r", 1, fake([_lines(j("sweep-gate", "success"),
                                                j("sweep-gate", "failure", attempt=2))])[0])[0]),
          (fetch_jobs("o/r", 1, fake([_lines(j("sweep-gate", "success"), j("sweep-gate", "failure"))])[0])[1]
           or "")[:22],
          (fetch_jobs("o/r", 1, fake([_lines({"name": "sweep-gate", "status": "completed", "attempt": 1})])[0])[1]
           or "")[:22],
          (fetch_jobs("o/r", 1, fake([_lines({"name": "sweep-gate", "status": "completed", "ran": 1})])[0])[1]
           or "")[:22],
          (fetch_jobs("o/r", 1, fake([P(0, "<html>")])[0])[1] or "")[:22],
          (fetch_jobs("o/r", 1, fake([P(0, '{"a": 1}\n')])[0])[1] or "")[:22],
          fetch_jobs("o/r", 1, fake([P(1, "", "HTTP 404")])[0])]),
         [([], None), 2, "gh output unparseable ", "gh output unparseable ", "gh output unparseable ",
          "gh output unparseable ",
          "gh output unparseable ", (None, "gh exited 1: HTTP 404")])

    here = os.path.dirname(os.path.abspath(__file__))
    ci = open(os.path.join(here, "..", ".github", "workflows", WORKFLOW_FILE), encoding="utf-8").read()
    jobs_in_ci = re.findall(r"^  ([a-z][a-z-]*):\n", ci, re.M)
    case("⭐ ci.yml still has the two jobs the gate reads, with no `name:` (the jobs API reports a job's name, else its "
         "key, and a matrix job's as `key (value)`)",
         [(k in jobs_in_ci, bool(re.search(rf"^  {k}:\n(?:(?:    .*)?\n)*?    name:", ci, re.M)))
          for k in (GATE_JOB, MATRIX_JOB)], [(True, False), (True, False)])

    with tempfile.TemporaryDirectory() as td:
        out = os.path.join(td, "out")

        def go(event, pages, t=now, force="", ref="refs/heads/master", zone_of=lambda: (Z, None), attempt=None):
            open(out, "w").close()
            env = {"GITHUB_EVENT_NAME": event, "GITHUB_RUN_ID": "999", "GITHUB_REPOSITORY": "o/r",
                   "GITHUB_OUTPUT": out, "FORCE": force, "GITHUB_REF": ref}
            if attempt is not None:
                env["GITHUB_RUN_ATTEMPT"] = attempt
            run_, calls_ = fake(pages)
            rc = main(env, run_, t, zone_of)
            return rc, open(out).read(), len(calls_), calls_
        case("⭐ main: the backstop of a non-sweep night (12-16, at 11:02 PST) writes run=false, with maxpar, in one "
             "write (2 GETs, reading from fetch_since)",
             go("schedule", [_pg(), _pg()])[:3] + ("created=%3E%3D2026-12-14T20%3A00%3A00Z" in go("schedule", [])[3][0][2],),
             (0, "run=false\nmaxpar=6\n", 2, True))
        case("⭐ main: the 01:57 dispatch of a sweep night (12-17) with nothing earlier writes run=true and maxpar=12",
             go("workflow_dispatch", [_pg(), _pg()], DISP)[:3], (0, "run=true\nmaxpar=12\n", 2))
        case("⭐ main: the backstop of that night, its dispatch's sweep listed, reads that run's jobs and writes run=false",
             go("schedule", [_pg(), _pg(r(1, "workflow_dispatch", DISP)), _lines(*RAN)], CRON)[:3],
             (0, "run=false\nmaxpar=6\n", 3))
        case("⭐ main: FORCE=true on a dispatch writes run=true and reads no runs",
             go("workflow_dispatch", [], force="true")[:3], (0, "run=true\nmaxpar=6\n", 0))
        case("⭐ main: a dispatch on a feature ref writes run=false and reads no runs (r1 Claude M3)",
             go("workflow_dispatch", [], DISP, ref="refs/heads/feat")[:3], (0, "run=false\nmaxpar=12\n", 0))
        case("main: an unreadable zone writes run=true and reads no runs (fails toward more)",
             go("schedule", [], zone_of=lambda: (None, "x"))[:3], (0, "run=true\nmaxpar=6\n", 0))
        case("main: a gh failure still writes run=true (fails toward more)",
             go("schedule", [P(1, "", "HTTP 502")])[:3], (0, "run=true\nmaxpar=6\n", 1))
        # r3 Claude L1: a hand re-run, days later, of a dispatch older than the window. Its OWN night is read, never
        # the clock's: each pair below has the clock on the opposite parity, so the clock would give the other answer.
        OLD_SWEEP = r(999, "workflow_dispatch", L(2026, 12, 18, 1, 57))    # night 12-17, a sweep night
        OLD_SKIP = r(999, "workflow_dispatch", L(2026, 12, 17, 1, 57))     # night 12-16, not one
        T_SKIP = dt.datetime(2026, 12, 22, 23, 0, tzinfo=U)                # 15:00 PST: night 12-22, not a sweep night
        T_SWEEP = dt.datetime(2026, 12, 21, 23, 0, tzinfo=U)               # 15:00 PST: night 12-21, a sweep night
        got = go("workflow_dispatch", [_pg(), _pg(), P(0, json.dumps(OLD_SWEEP))], T_SKIP, attempt="2")
        case("⭐ main: a re-run (attempt 2) the window does not list is named by its OWN created_at — night 12-17, a "
             "sweep night, RUNS on a non-sweep-night clock — read by ONE GET of the run itself",
             (got[:3], got[3][2][2] if len(got[3]) > 2 else None),
             ((0, "run=true\nmaxpar=6\n", 3), "repos/o/r/actions/runs/999"))
        case("⭐ main: ...and a re-run of a NON-sweep night stands down on a sweep-night clock (r3: the clock made it a "
             "second sweep of night 12-21)",
             go("workflow_dispatch", [_pg(), _pg(), P(0, json.dumps(OLD_SKIP))], T_SWEEP, attempt="2")[:3],
             (0, "run=false\nmaxpar=6\n", 3))
        case("main: a re-run whose own GET fails or is unreadable RUNS (fails toward more)",
             [go("workflow_dispatch", [_pg(), _pg(), P(1, "", "HTTP 502")], T_SKIP, attempt="2")[:3],
              go("workflow_dispatch", [_pg(), _pg(), P(0, '{"id": 999}')], T_SKIP, attempt="2")[:3],
              # fetch_run itself refuses the record (decide's own catch would also RUN, for a different reason)
              [(safe(lambda t=t: fetch_run("o/r", 999, fake([P(0, t)])[0]))[1] or "")[:22]
               for t in ('{"id": 999}', '{"id": 999, "created_at": null}', "[1]")]],
             [(0, "run=true\nmaxpar=6\n", 3)] * 2 + [["gh output unparseable "] * 3])
        case("main: a first attempt, or a re-run the window already lists, makes no extra GET",
             [go("workflow_dispatch", [_pg(), _pg()], T_SKIP, attempt="1")[:3],
              go("workflow_dispatch", [_pg(), _pg(OLD_SWEEP)], T_SKIP, attempt="2")[:3]],
             [(0, "run=false\nmaxpar=6\n", 2), (0, "run=true\nmaxpar=6\n", 2)])
        case("main: no GITHUB_OUTPUT is CANNOT RUN (rc 2), never a silent default",
             main({"GITHUB_EVENT_NAME": "schedule"}, fake([])[0], now), 2)
    case("_load_zone reads the zone", str(_load_zone()[0]), ZONE)

    if fail:
        print(f"\n{ok} passed, {fail} FAILED")
        return 1
    print(f"\n{ok}/{ok + fail} self-test cases passed")
    return 0


if __name__ == "__main__":
    sys.exit(_self_test() if "--self-test" in sys.argv else main())
