#!/usr/bin/env python3
"""Decide whether this CI run's FULL mutation sweep runs, and how many shards it runs at once (backlog #981).

    python3 scripts/sweep-gate.py              # in CI (`sweep-gate` job): writes `run=` and `maxpar=` to $GITHUB_OUTPUT
    python3 scripts/sweep-gate.py --self-test  # the cases below

WHY THIS EXISTS. MEASURED 2026-12-15/16: GitHub CREATED the run of ci.yml's `schedule` (cron '30 8 * * *') 9-21 h
after its cron tick (the 12-16 run at 19:02 UTC; the 12-15 run at 12-16 03:50 UTC). Its first job starts within
25 s of creation, so nothing in the repository queues it: the delay is GitHub's cron dispatcher. The full sweep
(~96 shards, 5-6 h) therefore landed in the working day and held 12 of the account's 20 runner slots, and pull
request CI took 3-6 h. So the sweep is now STARTED by the coordinator with `gh workflow run CI --ref master`
(a `workflow_dispatch` run, ~01:57 America/Los_Angeles), and the cron stays as a BACKSTOP.
⟳ OWNER 2026-12-16 22:01: the full sweep need not run every night — EVERY OTHER NIGHT.

THE TWO OUTPUTS (both written together, in ONE write, so the job never leaves one without the other):
  run     ⭐ a `workflow_dispatch` with input `force: true` ALWAYS runs (the manual override).
          ⛔ Otherwise a nightly on a ref other than master NEVER runs: it would sweep a branch and file on
          master's issues (r1 Claude M3).
          The rule is in NIGHTS, not hours (r1 Claude M1 + M4: an hour cadence could not hold the cron's 9-21 h lag):
            a `schedule` run (the backstop) STANDS DOWN whenever any `workflow_dispatch` run of ci.yml on master was
              created in the last WINDOW_HOURS — swept or not, the dispatch is alive, and the backstop's only job is
              a night with no dispatch;
            otherwise (a dispatch, or a backstop with no dispatch) it reads the earlier nightly runs of ci.yml on
              master created in the last WINDOW_HOURS, newest first in the TOTAL order (created_at, run id) — so of
              two runs created in the same second exactly one is "earlier" (r1 Codex H2 = Claude L1) — and skips
              every run that is NOT A SWEEP. The first run left decides:
                a sweep that STARTED (its `sweep-gate` job succeeded AND a `mutation-sweep` matrix job ran — any
                  conclusion but `skipped`), completed or still running -> SKIP: one swept within WINDOW_HOURS;
                a gate that has not answered yet, in a run created within SWEEP_BOUND -> SKIP: a sweep may be
                  starting (it reads the same history, so it answers the same);
                completed cancelled/timed_out/startup_failure/other -> RUN: an aborted sweep suppresses nothing;
              and no run left -> RUN.
            NOT A SWEEP (looked past): a night whose gate stood it down (gate success, every matrix job `skipped`);
            a gate that CRASHED (r1 Codex H1 = Claude M2 — the aggregate then fails, but no shard ran); a run whose
            gate is still unanswered past SWEEP_BOUND (r1 Claude L3: an old run re-run by hand holds no night back).
          WHY 30 h: dispatches are ~24 h apart (23 or 25 h across a DST change, since 01:57 is LOCAL time), so the
          night after a sweep is 23-25 h on (< 30: SKIP) and the night after that 46-50 h on (> 30: RUN) — exactly
          every other night, with 5 h of slack for a late dispatch. A backstop is created 9-21 h after 08:30 UTC, so
          on a healthy schedule a dispatch is always under 30 h behind it, and it stands down.
          ⛔ FAILS TOWARD MORE: when the runs or a run's jobs cannot be read (gh fails, a page is unparseable or
          shorter than its own total_count, a record is unreadable), it RUNS — a doubled sweep costs runner time; a
          skipped one leaves master unswept. A SWEEP_BOUND that cannot be derived looks past every unanswered gate.
  maxpar  DAY_MAXPAR when the America/Los_Angeles hour is in DAY_HOURS (08..21), else NIGHT_MAXPAR — a sweep that
          still lands in the working day leaves 14 of the 20 slots to pull requests, not 8. ⛔ A zone this runner
          cannot read is DAY_MAXPAR (the side that protects pull-request CI), announced.

SWEEP_BOUND is DERIVED, not declared: the nightly arm of ci.yml's `timeout-minutes: &sweep-limit` (read through
`sweep-costs.ci_sweep_shape`, the one reader of that line). A gate runs in minutes (its job's limit is 5) and is the
first job of its run, so one whole shard limit is the queue slack an unanswered gate is allowed.

GREEN_STALE_HOURS is declared HERE and read by `session-state.py` (by parsing this file, never by running it): the age
past which the last GREEN full-sweep marker is STALE. Its derivation is the comment beside the constant.

⚠ BOUNDS. "Started" is read from job conclusions, never from the gate's `run` output (the jobs API does not return
outputs): a gate that succeeded and a matrix job that is not `skipped` is a run whose gate said `run=true`, because
ci.yml's matrix runs on a nightly only then. A shard that timed out inside a run whose overall conclusion is `failure`
counts as a sweep that ran (its `mutation-sweep-complete` is red, and so is a sweep-red issue).

WHAT A SKIPPED RUN DOES IN ci.yml: `mutation-sweep` and `mutation-sweep-complete` are SKIPPED (their `if:`), so it
opens no `sweep-red` issue and uploads no `full-sweep-green` marker — it is not a full sweep, and the marker is the
only thing `session-state.py` counts as one. A gate job that CRASHED (no `run` output) skips the matrix but not the
aggregate job, which then reads `skipped`, goes red and files `sweep-red`: a broken gate is loud — and, above, it is
not counted as a sweep, so the next night sweeps.
"""
from __future__ import annotations

import datetime as dt
import json
import os
import subprocess
import sys
import urllib.parse

SWEEP_EVENTS = ("schedule", "workflow_dispatch")   # the events whose ci.yml run is a FULL sweep
WINDOW_HOURS = 30       # "a sweep started within the last night": see the docstring's WHY 30 h
# GREEN_STALE_HOURS — the worst HEALTHY gap between two green markers, on each path, plus a margin:
#   dispatch only: sweeps are created 48 h apart, +1 h across a DST change (01:57 is local), and each runs ~5-7 h at
#     NIGHT_MAXPAR (ESTIMATED from the 5-6 h of the docstring) -> a marker gap of at most ~48 + 1 + (7 - 5) = 51 h;
#   cron only: runs are created 08:30 UTC + 9..21 h (MEASURED lag, two samples), so the 30 h rule lets a sweep
#     through at most 48 + (21 - 9) = 60 h after the last; at DAY_MAXPAR a sweep runs ~9-13 h (ESTIMATED, 16 waves)
#     -> a marker gap of at most ~60 + (13 - 9) = 64 h;
#   72 = 64 + 8 h of margin. A healthy schedule never reaches it; a DEAD one alarms 72 - 48 = 24 h after the sweep it
#   expected. ⚠ BOUND: the night the dispatch dies and the backstop takes over can reach ~76 h once — a STALE line
#   then is the true news that the dispatch stopped.
GREEN_STALE_HOURS = 72
SWEPT = ("success", "failure")                     # a completed run that swept (red or green)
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


def classify(r: dict, jobs: list, made: dt.datetime, now: dt.datetime, bound: "dt.timedelta | None") -> str:
    """PURE. One earlier nightly run -> "swept" | "pending" | "aborted" | "none" (see the docstring). `jobs` is the
    run's GATE_JOB and MATRIX_JOB records, each {name, status, conclusion}."""
    gate = [j for j in jobs if j.get("name") == GATE_JOB]
    shards = [j for j in jobs if j.get("name") == MATRIX_JOB or str(j.get("name", "")).startswith(MATRIX_JOB + " (")]
    done = r.get("status") == "completed"
    if gate and gate[0].get("conclusion") == "success":
        if shards and all(j.get("conclusion") == "skipped" for j in shards):
            return "none"                                     # the night stood down
        if shards:
            return "swept" if not done or r.get("conclusion") in SWEPT else "aborted"
    elif gate and gate[0].get("status") == "completed":
        # the gate CRASHED (or was cancelled): no shard ran. A run that then completed red is no sweep; one that was
        # cancelled or timed out is an aborted attempt.
        return "none" if not done or r.get("conclusion") in SWEPT else "aborted"
    if done:
        return "aborted"   # completed with no answered gate or no matrix listed (a startup failure lists no jobs)
    if bound is not None and now - made < bound:
        return "pending"   # its gate has not answered (or its matrix is not listed yet): a sweep may be starting
    return "none"          # unanswered past SWEEP_BOUND, or no bound to hold it to: not a sweep under way


def decide(event: str, force: bool, ref: str, runs: "list | None", why: "str | None", run_id: str,
           now: dt.datetime, jobs_of, bound: "dt.timedelta | None") -> tuple[bool, str]:
    """(run, reason). `runs` is the `schedule` and `workflow_dispatch` runs of ci.yml on master, each {id, event,
    created_at, head_branch, status, conclusion}, or None with `why` when they could not be read. `jobs_of(id)` is
    (the run's gate and matrix jobs as a list, None) or (None, why) on a failed read. `bound` is SWEEP_BOUND."""
    if event not in SWEEP_EVENTS:
        return True, f"the event is {event!r}, not a nightly one: nothing to decide"
    if event == "workflow_dispatch" and force:
        return True, "a workflow_dispatch with force: true always sweeps (the manual override)"
    if ref != MASTER_REF:
        return False, f"a nightly on {ref!r}, not {MASTER_REF}: only master is swept nightly (force: true overrides)"
    if runs is None:
        return True, f"could not read the recent nightly runs ({why}), so it RUNS (fails toward more)"
    window = dt.timedelta(hours=WINDOW_HOURS)
    try:
        me_key = int(run_id)
        mine = [r for r in runs if int(r["id"]) == me_key]
        me = (_parse_time(mine[0]["created_at"]) if mine else now, me_key)
        rows = sorted((((_parse_time(r["created_at"]), int(r["id"])), r) for r in runs
                       if r["event"] in SWEEP_EVENTS and r["head_branch"] == BRANCH),
                      key=lambda x: x[0], reverse=True)
    except (KeyError, TypeError, ValueError, IndexError) as exc:
        return True, f"a run record is unreadable ({exc!r}), so it RUNS (fails toward more)"
    # strictly EARLIER in the total order (so never this run itself, whose key equals `me`), and in the window
    rows = [(k[0], r) for k, r in rows if k < me and now - k[0] < window]
    if event == "schedule":
        d = [r for _, r in rows if r["event"] == "workflow_dispatch"]
        if d:
            return False, (f"the backstop stands down: dispatch run {d[0]['id']} was created under {WINDOW_HOURS} h "
                           f"ago, so the started nightly is alive")
    for made, r in rows:
        h = f"{(now - made).total_seconds() / 3600:.1f} h"
        jobs, jwhy = jobs_of(r["id"])
        if jwhy is not None:
            return True, f"could not read run {r['id']}'s jobs ({jwhy}), so it RUNS (fails toward more)"
        kind = classify(r, jobs, made, now, bound)
        if kind == "none":
            continue   # stood down, a crashed gate, or an unanswered gate past SWEEP_BOUND: not a sweep
        if kind == "swept":
            return False, (f"run {r['id']} ({r['event']}) started a sweep {h} ago ({r.get('status')}, "
                           f"{r.get('conclusion')}), under {WINDOW_HOURS} h: every other night, so SKIP")
        if kind == "pending":
            return False, f"run {r['id']} ({r['event']}, {h} ago) has a gate that has not answered: a sweep may be under way, SKIP"
        return True, (f"the last attempt, run {r['id']} ({h} ago), ended {r.get('conclusion')}, so it RUNS — an "
                      f"aborted sweep suppresses nothing")
    return True, f"no sweep of {WORKFLOW_FILE} on {BRANCH} started in {WINDOW_HOURS} h, so it RUNS"


def sweep_bound(ci_text: str, shape) -> tuple["dt.timedelta | None", "str | None"]:
    """SWEEP_BOUND: the nightly arm of ci.yml's `&sweep-limit`, read by `shape` (sweep-costs.ci_sweep_shape).
    (None, why) when it cannot be read — the caller then looks past every unanswered gate (fails toward more)."""
    try:
        return dt.timedelta(minutes=int(shape(ci_text)["limit"]["schedule"])), None
    except Exception as exc:   # noqa: BLE001 — any refusal or shape change is a reason, announced, never a crash
        return None, f"ci.yml's nightly time limit could not be read ({exc!r})"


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


def fetch_runs(repo: str, now: dt.datetime, run=subprocess.run) -> tuple["list | None", "str | None"]:
    """The `schedule` and `workflow_dispatch` runs of ci.yml on master created since WINDOW_HOURS (+1 h of slack)
    ago — one read-only GET per event, so neither is cut off by the other's volume. (None, why) on any failure,
    or on a page shorter than its own total_count."""
    since = (now - dt.timedelta(hours=WINDOW_HOURS + 1)).strftime("%Y-%m-%dT%H:%M:%SZ")
    out = []
    for ev in SWEEP_EVENTS:
        q = urllib.parse.urlencode({"branch": BRANCH, "event": ev, "created": f">={since}", "per_page": 100})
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
    """Run `run_id`'s GATE_JOB and MATRIX_JOB records as [{name, status, conclusion}]. Paginated: a full sweep has
    ~99 jobs. (None, why) on a failed or unparseable read, or on two GATE_JOB records."""
    sel = (f'.name == "{GATE_JOB}" or .name == "{MATRIX_JOB}" or (.name | startswith("{MATRIX_JOB} ("))')
    text, why = _gh(run, ["--paginate", f"repos/{repo}/actions/runs/{run_id}/jobs?filter=latest&per_page=100",
                          "--jq", f".jobs[] | select({sel}) | {{name, status, conclusion}}"])
    if why:
        return None, why
    try:
        found = [json.loads(line) for line in text.splitlines() if line.strip()]
        if any(not isinstance(j, dict) or not isinstance(j.get("name"), str) for j in found):
            raise ValueError("a job record is not {name, status, conclusion}")
        if sum(j["name"] == GATE_JOB for j in found) > 1:
            raise ValueError(f"{sum(j['name'] == GATE_JOB for j in found)} {GATE_JOB} records")
    except ValueError as exc:
        return None, f"gh output unparseable ({exc})"
    return found, None


def _load_bound(root: str) -> tuple["dt.timedelta | None", "str | None"]:
    """IO. SWEEP_BOUND from the checked-out ci.yml, through sweep-costs.ci_sweep_shape."""
    try:
        import importlib.util
        spec = importlib.util.spec_from_file_location("_sweep_costs_for_gate",
                                                      os.path.join(root, "scripts", "sweep-costs.py"))
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        text = open(os.path.join(root, ".github", "workflows", WORKFLOW_FILE), encoding="utf-8").read()
    except Exception as exc:   # noqa: BLE001 — announced; decide() then fails toward more
        return None, f"sweep-costs.py or ci.yml could not be read ({exc!r})"
    return sweep_bound(text, mod.ci_sweep_shape)


def main(env=None, run=subprocess.run, now: "dt.datetime | None" = None, bound_of=_load_bound) -> int:
    env = os.environ if env is None else env
    now = now or dt.datetime.now(dt.timezone.utc)
    event, run_id, repo = env.get("GITHUB_EVENT_NAME", ""), env.get("GITHUB_RUN_ID", ""), env.get("GITHUB_REPOSITORY", "")
    ref = env.get("GITHUB_REF", "")
    force = env.get("FORCE", "") == "true"
    target = env.get("GITHUB_OUTPUT", "")
    if not target:
        print("CANNOT RUN — GITHUB_OUTPUT is not set, so there is nowhere to write the decision")
        return 2
    bound, bwhy = None, None
    if event in SWEEP_EVENTS and not (event == "workflow_dispatch" and force) and ref == MASTER_REF:
        runs, why = fetch_runs(repo, now, run) if repo else (None, "GITHUB_REPOSITORY is not set")
        bound, bwhy = bound_of(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
    else:
        runs, why = [], None
    go, go_why = decide(event, force, ref, runs, why, run_id, now, lambda i: fetch_jobs(repo, i, run), bound)
    par, par_why = maxpar(now)
    with open(target, "a", encoding="utf-8") as f:
        f.write(f"run={'true' if go else 'false'}\nmaxpar={par}\n")
    if bwhy:
        print(f"::warning::{bwhy}: an unanswered gate is not counted as a sweep under way")
    print(f"sweep: {'RUN' if go else 'SKIP'} — {go_why}")
    print(f"max-parallel: {par} — {par_why}")
    return 0


def _self_test() -> int:
    """The suite, inside `fixture_git.isolated()`: every `--self-test` runs isolated (backlog #382)."""
    import fixture_git
    with fixture_git.isolated():
        return _self_test_body()


def _self_test_body() -> int:
    import tempfile
    ok = fail = 0

    def case(label, got, want):
        nonlocal ok, fail
        if got == want:
            ok += 1
        else:
            fail += 1
            print(f"[FAIL] {label}: got {got!r} want {want!r}")

    now = dt.datetime(2026, 12, 16, 19, 2, tzinfo=dt.timezone.utc)
    _ts = lambda t: t.strftime("%Y-%m-%dT%H:%M:%SZ")   # noqa: E731
    BOUND = dt.timedelta(minutes=135)

    def r(i, ev, hours_ago, conclusion="success", status="completed", branch="master", at=None):
        return {"id": i, "event": ev, "head_branch": branch, "status": status,
                "conclusion": conclusion if status == "completed" else None,
                "created_at": _ts((at or now) - dt.timedelta(hours=hours_ago))}

    def j(name, conclusion, status="completed"):
        return {"name": name, "status": status, "conclusion": conclusion if status == "completed" else None}

    RAN = [j("sweep-gate", "success"), j("mutation-sweep (1)", "success"), j("mutation-sweep (2)", "failure")]
    RUNNING = [j("sweep-gate", "success"), j("mutation-sweep (1)", None, "in_progress")]
    STOOD = [j("sweep-gate", "success"), j("mutation-sweep", "skipped")]
    CRASHED = [j("sweep-gate", "failure"), j("mutation-sweep", "skipped")]
    UNANSWERED = [j("sweep-gate", None, "queued")]

    def jobs(table):
        return lambda i: (table.get(i, RAN), None)

    def D(runs, ev="schedule", force=False, why=None, table=None, ref="refs/heads/master", at=None, run_id="999"):
        return decide(ev, force, ref, runs, why, run_id, at or now, jobs(table or {}), BOUND)[0]

    # ── the nights rule: a dispatch sweeps unless a sweep started within WINDOW_HOURS ──
    case("⭐ a dispatch the night after a sweep (24 h): SKIP — every other night",
         D([r(1, "workflow_dispatch", 24)], ev="workflow_dispatch"), False)
    case("⭐ a dispatch two nights after a sweep (48 h): RUN",
         D([r(1, "workflow_dispatch", 48)], ev="workflow_dispatch"), True)
    case("⭐ the 30 h edge: a sweep 30 h - 1 s ago SKIPs, 30 h exactly RUNs",
         [D([r(1, "workflow_dispatch", 30 - 1 / 3600)], ev="workflow_dispatch"),
          D([r(1, "workflow_dispatch", 30)], ev="workflow_dispatch")], [False, True])
    # 01:57 America/Los_Angeles across the 2026-11-01 fall-back (a 25 h day) and the 2026-03-08 spring-forward (23 h).
    fall = dt.datetime(2026, 11, 2, 9, 57, tzinfo=dt.timezone.utc)     # 01:57 PST, 25 h after 01:57 PDT on 11-01
    spring = dt.datetime(2026, 3, 9, 8, 57, tzinfo=dt.timezone.utc)    # 01:57 PDT, 23 h after 01:57 PST on 03-08
    case("⭐ a DST night: the dispatch after a 25 h day and after a 23 h day still SKIPs the night after a sweep, and "
         "the one after that (49 h / 47 h) RUNs",
         [D([r(1, "workflow_dispatch", 25, at=fall)], ev="workflow_dispatch", at=fall),
          D([r(1, "workflow_dispatch", 23, at=spring)], ev="workflow_dispatch", at=spring),
          D([r(1, "workflow_dispatch", 49, at=fall)], ev="workflow_dispatch", at=fall),
          D([r(1, "workflow_dispatch", 47, at=spring)], ev="workflow_dispatch", at=spring)],
         [False, False, True, True])
    case("⭐ nothing in the window: RUN", D([], ev="workflow_dispatch"), True)
    case("a sweep that ended RED still counts as a sweep (its sweep-red issue is the alarm): SKIP at 24 h",
         D([r(1, "workflow_dispatch", 24, "failure")], ev="workflow_dispatch"), False)
    case("⭐ a workflow_dispatch with force: true ALWAYS runs, whatever ran (and reads nothing)",
         [D([r(1, "workflow_dispatch", 1)], ev="workflow_dispatch", force=True),
          D(None, ev="workflow_dispatch", force=True, why="x")], [True, True])
    case("force on a schedule run is no override (a cron has no inputs)",
         D([r(1, "schedule", 24)], force=True), False)
    # ── the backstop: stands down whenever a dispatch was created in the window ──
    case("⭐ r1 Claude M1: a backstop the night after a dispatch sweep, created D + 44.5 h (PDT, 21 h lag), with the "
         "stood-down dispatch of D + 24 h behind it: SKIP",
         D([r(2, "workflow_dispatch", 20.5), r(1, "workflow_dispatch", 44.5)], table={2: STOOD}), False)
    case("⭐ ...a backstop stands down for ANY dispatch in the window — stood down, crashed, cancelled, or forced",
         [D([r(2, "workflow_dispatch", 29)], table={2: STOOD}), D([r(2, "workflow_dispatch", 3)], table={2: CRASHED}),
          D([r(2, "workflow_dispatch", 3, "cancelled")])], [False, False, False])
    case("...but not for a dispatch 30 h or more ago: then the same rule as a dispatch (nothing started: RUN)",
         D([r(2, "workflow_dispatch", 30)], table={2: STOOD}), True)
    case("⭐ cron only (no dispatch): a backstop SKIPs a sweep under 30 h ago and RUNs one 30 h or more ago; a "
         "backstop that STOOD DOWN 20 h ago does not stand the next one down (only a dispatch does)",
         [D([r(1, "schedule", 29)]), D([r(1, "schedule", 30)]), D([r(1, "schedule", 20)], table={1: STOOD})],
         [False, True, True])
    # Cron runs are created 08:30 UTC + L, L in 9..21 h. Worst cases two nights on: 48 + 9 - 21 = 36 h, 48 + 21 - 9 = 60 h.
    case("⭐ cron only, worst lag jitter: the backstop two nights after a sweep RUNs at 36 h and at 60 h; the night "
         "after (24 + 21 - 9 = 36 h, or 24 + 9 - 21 = 12 h) runs only when past 30 h",
         [D([r(1, "schedule", 36)]), D([r(1, "schedule", 60 - 1 / 60)]), D([r(1, "schedule", 12)])], [True, True, False])
    # ── what counts as a sweep that STARTED (r1 Codex H1 = Claude M2) ──
    case("⭐ r1 Codex H1: a night whose gate CRASHED (gate failure, matrix skipped, the run red) is NOT a sweep: the "
         "next night RUNs",
         D([r(2, "workflow_dispatch", 24, "failure"), r(1, "workflow_dispatch", 48)], ev="workflow_dispatch",
           table={2: CRASHED}), True)
    case("...a crashed gate is LOOKED PAST, not an aborted attempt: a sweep 26 h behind it still SKIPs",
         D([r(2, "workflow_dispatch", 10, "failure"), r(1, "workflow_dispatch", 26)], ev="workflow_dispatch",
           table={2: CRASHED}), False)
    case("...a red run with its gate success but every matrix job skipped is a stood-down night, not a sweep",
         D([r(2, "workflow_dispatch", 24, "failure")], ev="workflow_dispatch", table={2: STOOD}), True)
    case("...a red run whose gate is cancelled and lists no shard is no sweep either",
         D([r(2, "workflow_dispatch", 24, "failure")], ev="workflow_dispatch",
           table={2: [j("sweep-gate", "cancelled")]}), True)
    case("...one matrix job that ran is enough (the rest skipped by a cancelled run is still a started sweep)",
         D([r(2, "workflow_dispatch", 24, "failure")], ev="workflow_dispatch",
           table={2: [j("sweep-gate", "success"), j("mutation-sweep (1)", "skipped"),
                      j("mutation-sweep (2)", "failure")]}), False)
    case("...`mutation-sweep-complete` is not the matrix: its record alone is not a shard that ran",
         D([r(2, "workflow_dispatch", 24, "failure")], ev="workflow_dispatch",
           table={2: [j("sweep-gate", "success"), j("mutation-sweep-complete", "failure")]}), True)
    # ── an aborted or stood-down run suppresses nothing ──
    case("⭐ the last attempt CANCELLED (11-12): RUN, though a sweep 29 h ago succeeded",
         D([r(2, "workflow_dispatch", 6, "cancelled"), r(1, "workflow_dispatch", 29)], ev="workflow_dispatch"), True)
    case("...timed_out and startup_failure RUN too, though a sweep 29 h ago succeeded (a startup failure lists no "
         "jobs at all)",
         [D([r(2, "workflow_dispatch", 6, "timed_out"), r(1, "workflow_dispatch", 29)], ev="workflow_dispatch"),
          D([r(2, "schedule", 6, "startup_failure"), r(1, "workflow_dispatch", 29)], ev="workflow_dispatch",
            table={2: []})], [True, True])
    case("⭐ a night that STOOD DOWN is not a sweep: look past it (24 h stood down, 29 h swept: SKIP; 31 h: RUN)",
         [D([r(2, "workflow_dispatch", 24), r(1, "schedule", 29)], ev="workflow_dispatch", table={2: STOOD}),
          D([r(2, "workflow_dispatch", 24), r(1, "schedule", 31)], ev="workflow_dispatch", table={2: STOOD})],
         [False, True])
    case("...a stood-down night alone is no sweep: RUN (two skips never chain into a third)",
         D([r(2, "workflow_dispatch", 24), r(3, "schedule", 20)], ev="workflow_dispatch", table={2: STOOD, 3: STOOD}),
         True)
    # ── a sweep in flight ──
    case("⭐ an earlier run whose sweep is RUNNING: SKIP — a sweep started",
         D([r(1, "workflow_dispatch", 2, status="in_progress")], ev="workflow_dispatch", table={1: RUNNING}), False)
    case("⭐ an earlier run whose gate has not answered, created within SWEEP_BOUND: SKIP — a sweep may be starting",
         [D([r(1, "schedule", 0.1, status="queued")], ev="workflow_dispatch", table={1: UNANSWERED}),
          D([r(1, "schedule", 2.2, status="in_progress")], ev="workflow_dispatch", table={1: []})], [False, False])
    case("⭐ r1 Claude L3: an unanswered gate in a run created PAST SWEEP_BOUND (an old run re-run by hand) holds "
         "nothing back: RUN; with no bound at all it is looked past too (fails toward more)",
         [D([r(1, "schedule", 2.25, status="in_progress")], ev="workflow_dispatch", table={1: UNANSWERED}),
          decide("workflow_dispatch", False, "refs/heads/master", [r(1, "schedule", 0.1, status="queued")], None,
                 "999", now, jobs({1: UNANSWERED}), None)[0]], [True, True])
    case("...an in-progress run whose own gate already stood it down: look past it",
         D([r(2, "schedule", 1, status="in_progress"), r(1, "workflow_dispatch", 31)], ev="workflow_dispatch",
           table={2: STOOD}), True)
    # ── the total order (r1 Codex H2 = Claude L1) ──
    later = now + dt.timedelta(days=3)
    case("⭐ a run created AFTER this one is never its reason",
         decide("workflow_dispatch", False, "refs/heads/master",
                [{**r(4242, "workflow_dispatch", 0, at=later), "created_at": _ts(later - dt.timedelta(hours=2))},
                 {**r(7, "schedule", 0, status="in_progress", at=later),
                  "created_at": _ts(later - dt.timedelta(hours=1))}],
                None, "4242", later, jobs({7: UNANSWERED}), BOUND)[0], True)
    tie = [r(500, "schedule", 0.05, status="in_progress"), r(501, "workflow_dispatch", 0.05, status="in_progress")]
    case("⭐ r1 Codex H2: two runs created in the SAME second, both in progress with unanswered gates: exactly ONE "
         "skips — the higher run id",
         [decide("schedule", False, "refs/heads/master", tie, None, "500", now, jobs({501: UNANSWERED}), BOUND)[0],
          decide("workflow_dispatch", False, "refs/heads/master", tie, None, "501", now, jobs({500: UNANSWERED}),
                 BOUND)[0]], [True, False])
    # ── which runs are read at all ──
    case("⭐ THIS run is never its own reason (gh gives an int id, the env a string)",
         D([r(999, "workflow_dispatch", 0, status="in_progress")], ev="workflow_dispatch", table={999: RUNNING}), True)
    case("a push or a pull request run of ci.yml is not a nightly",
         D([r(1, "push", 1), r(2, "pull_request", 1)], ev="workflow_dispatch"), True)
    case("a nightly on another branch is not master's (and a dispatch there does not stand the backstop down)",
         [D([r(1, "workflow_dispatch", 1, branch="feat")], ev="workflow_dispatch"),
          D([r(1, "workflow_dispatch", 1, branch="feat")])], [True, True])
    case("a run created in the FUTURE (clock skew) is no reason to skip",
         D([r(1, "workflow_dispatch", -1)], ev="workflow_dispatch"), True)
    case("a push or pull-request EVENT is not decided here: RUN", D([r(1, "schedule", 1)], ev="push"), True)
    # ── a nightly on a ref other than master (r1 Claude M3) ──
    case("⭐ r1 Claude M3: a dispatch on a feature ref never sweeps (whatever ran) — unless forced",
         [D([], ev="workflow_dispatch", ref="refs/heads/feat"), D(None, ev="workflow_dispatch", ref="refs/heads/feat",
                                                                   why="x"),
          D([], ev="workflow_dispatch", ref="refs/heads/feat", force=True)], [False, False, True])
    # ── fails toward more ──
    case("⭐ runs that could not be read: RUN, and says why",
         decide("schedule", False, "refs/heads/master", None, "gh exited 1: HTTP 502", "999", now, jobs({}), BOUND),
         (True, "could not read the recent nightly runs (gh exited 1: HTTP 502), so it RUNS (fails toward more)"))
    case("⭐ a run's jobs that could not be read: RUN",
         decide("workflow_dispatch", False, "refs/heads/master", [r(1, "schedule", 24)], None, "999", now,
                lambda i: (None, "gh exited 1: x"), BOUND)[0], True)
    case("an unreadable record (no created_at, a naive time, a non-numeric id) RUNS",
         [D([{"id": 1, "event": "schedule", "head_branch": "master"}], ev="workflow_dispatch"),
          D([{**r(1, "schedule", 24), "created_at": "2026-12-16T10:00:00"}], ev="workflow_dispatch"),
          D([r(1, "schedule", 24)], ev="workflow_dispatch", run_id="")], [True, True, True])

    M = lambda y, mo, d, h, mi: maxpar(dt.datetime(y, mo, d, h, mi, tzinfo=dt.timezone.utc))[0]   # noqa: E731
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
         (NIGHT_MAXPAR, DAY_MAXPAR, WINDOW_HOURS, GREEN_STALE_HOURS), (12, 6, 30, 72))

    # ── SWEEP_BOUND is derived from ci.yml (the nightly arm of `&sweep-limit`), never declared ──
    here = os.path.dirname(os.path.abspath(__file__))
    ci = open(os.path.join(here, "..", ".github", "workflows", WORKFLOW_FILE), encoding="utf-8").read()
    got_bound, _ = _load_bound(os.path.join(here, ".."))
    import importlib.util
    _spec = importlib.util.spec_from_file_location("_sc_test", os.path.join(here, "sweep-costs.py"))
    _sc = importlib.util.module_from_spec(_spec)
    _spec.loader.exec_module(_sc)
    case("⭐ SWEEP_BOUND on the real tree is ci.yml's nightly limit, read through sweep-costs.ci_sweep_shape",
         got_bound, dt.timedelta(minutes=_sc.ci_sweep_shape(ci)["limit"]["schedule"]))
    case("...it follows the text it is given (a nightly arm of 100 is 100 min), and an unreadable shape is a reason",
         [sweep_bound(ci, lambda t: {"limit": {"schedule": 100, "other": 70}}),
          (sweep_bound("x", _sc.ci_sweep_shape)[0], (sweep_bound("x", _sc.ci_sweep_shape)[1] or "")[:45])],
         [(dt.timedelta(minutes=100), None), (None, "ci.yml's nightly time limit could not be read")])
    with tempfile.TemporaryDirectory() as td:
        case("...a tree without sweep-costs.py is a reason, never a crash", _load_bound(td)[0], None)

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
    run, calls = fake([_pg(r(1, "schedule", 30)), _pg(r(2, "workflow_dispatch", 9))])
    got, why = fetch_runs("o/r", now, run)
    case("⭐ fetch asks once per nightly event and joins them", ([x["id"] for x in got], why), ([1, 2], None))
    case("...each GET names master, its event, a created>= bound of WINDOW_HOURS + 1 h, and status + conclusion",
         [all(s in a[2] for s in ("branch=master", f"event={ev}", "created=%3E%3D2026-12-15T12%3A02%3A00Z"))
          and "status, conclusion" in a[4] for a, ev in zip(calls, SWEEP_EVENTS)], [True, True])
    run, calls = fake([_pg(), _pg()])
    fetch_runs("acme/tools", now + dt.timedelta(days=3), run)
    case("...the GET names the repository it is given, and its bound moves with `now`",
         [(a[2].split("?")[0], "created=%3E%3D2026-12-18T12%3A02%3A00Z" in a[2]) for a in calls],
         [("repos/acme/tools/actions/workflows/ci.yml/runs", True)] * 2)
    run, _ = fake([P(0, json.dumps({"t": 2, "a": [r(1, "schedule", 1)]})), _pg()])
    case("⭐ a page SHORTER than its total_count is a reason, never a partial list",
         fetch_runs("o/r", now, run)[0], None)
    case("a gh failure is a reason naming it", fetch_runs("o/r", now, fake([P(1, "", "HTTP 502")])[0]),
         (None, "gh exited 1: HTTP 502"))
    case("unparseable output is a reason", (fetch_runs("o/r", now, fake([P(0, "<html>")])[0])[1] or "")[:22],
         "gh output unparseable ")
    _lines = lambda *js: P(0, "".join(json.dumps(x) + "\n" for x in js))   # noqa: E731
    run, calls = fake([_lines(j("sweep-gate", "success"), j("mutation-sweep (1)", "success"))])
    case("⭐ the jobs GET is paginated, names the run, selects the gate and the matrix (not the aggregate), and "
         "returns their records",
         (fetch_jobs("acme/tools", 77, run), calls[0][:3] == ["gh", "api", "--paginate"],
          any(a.startswith("repos/acme/tools/actions/runs/77/jobs?") for a in calls[0]),
          any('.name == "sweep-gate"' in a and 'startswith("mutation-sweep (")' in a
              and '.name == "mutation-sweep"' in a for a in calls[0])),
         (([j("sweep-gate", "success"), j("mutation-sweep (1)", "success")], None), True, True, True))
    case("...no such job is an empty list; two gate records, or garbage, or a gh failure, is a reason",
         [fetch_jobs("o/r", 1, fake([P(0, "")])[0]),
          (fetch_jobs("o/r", 1, fake([_lines(j("sweep-gate", "success"), j("sweep-gate", "failure"))])[0])[1]
           or "")[:22],
          (fetch_jobs("o/r", 1, fake([P(0, "<html>")])[0])[1] or "")[:22],
          (fetch_jobs("o/r", 1, fake([P(0, '{"a": 1}\n')])[0])[1] or "")[:22],
          fetch_jobs("o/r", 1, fake([P(1, "", "HTTP 404")])[0])],
         [([], None), "gh output unparseable ", "gh output unparseable ", "gh output unparseable ",
          (None, "gh exited 1: HTTP 404")])

    import re
    jobs_in_ci = re.findall(r"^  ([a-z][a-z-]*):\n", ci, re.M)
    case("⭐ ci.yml still has the two jobs the gate reads, with no `name:` (the jobs API reports a job's name, else its "
         "key, and a matrix job's as `key (value)`)",
         [(k in jobs_in_ci, bool(re.search(rf"^  {k}:\n(?:(?:    .*)?\n)*?    name:", ci, re.M)))
          for k in (GATE_JOB, MATRIX_JOB)], [(True, False), (True, False)])

    with tempfile.TemporaryDirectory() as td:
        out = os.path.join(td, "out")

        def go(event, pages, t=now, force="", ref="refs/heads/master", bound_of=lambda root: (BOUND, None)):
            open(out, "w").close()
            env = {"GITHUB_EVENT_NAME": event, "GITHUB_RUN_ID": "999", "GITHUB_REPOSITORY": "o/r",
                   "GITHUB_OUTPUT": out, "FORCE": force, "GITHUB_REF": ref}
            run_, calls_ = fake(pages)
            rc = main(env, run_, t, bound_of)
            return rc, open(out).read(), len(calls_)
        case("⭐ main: a backstop with a dispatch 9 h behind it writes run=false, with maxpar, in one write (2 GETs)",
             go("schedule", [_pg(), _pg(r(1, "workflow_dispatch", 9))]), (0, "run=false\nmaxpar=6\n", 2))
        case("⭐ main: the 01:57 dispatch the night after a sweep reads that run's jobs and writes run=false",
             go("workflow_dispatch", [_pg(), _pg(r(1, "workflow_dispatch", 24, at=now - dt.timedelta(hours=9.08))),
                                      _lines(*RAN)], dt.datetime(2026, 12, 16, 9, 57, tzinfo=dt.timezone.utc)),
             (0, "run=false\nmaxpar=12\n", 3))
        case("⭐ main: the 01:57 dispatch two nights after a sweep writes run=true and maxpar=12",
             go("workflow_dispatch", [_pg(), _pg()], dt.datetime(2026, 12, 16, 9, 57, tzinfo=dt.timezone.utc)),
             (0, "run=true\nmaxpar=12\n", 2))
        case("⭐ main: FORCE=true on a dispatch writes run=true and reads no runs",
             go("workflow_dispatch", [], force="true"), (0, "run=true\nmaxpar=6\n", 0))
        case("⭐ main: a dispatch on a feature ref writes run=false and reads no runs (r1 Claude M3)",
             go("workflow_dispatch", [], ref="refs/heads/feat"), (0, "run=false\nmaxpar=6\n", 0))
        case("main: an unanswered gate 1 h old holds the night with a bound, and not without one (main passes it)",
             [go("workflow_dispatch", [_pg(r(1, "schedule", 1, status="in_progress")), _pg(), _lines(*UNANSWERED)])[1],
              go("workflow_dispatch", [_pg(r(1, "schedule", 1, status="in_progress")), _pg(), _lines(*UNANSWERED)],
                 bound_of=lambda root: (None, "x"))[1]],
             ["run=false\nmaxpar=6\n", "run=true\nmaxpar=6\n"])
        case("main: a gh failure still writes run=true (fails toward more)",
             go("schedule", [P(1, "", "HTTP 502")]), (0, "run=true\nmaxpar=6\n", 1))
        case("main: no GITHUB_OUTPUT is CANNOT RUN (rc 2), never a silent default",
             main({"GITHUB_EVENT_NAME": "schedule"}, fake([])[0], now), 2)

    if fail:
        print(f"\n{ok} passed, {fail} FAILED")
        return 1
    print(f"\n{ok}/{ok + fail} self-test cases passed")
    return 0


if __name__ == "__main__":
    sys.exit(_self_test() if "--self-test" in sys.argv else main())
