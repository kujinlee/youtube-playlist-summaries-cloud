#!/usr/bin/env python3
"""Decide whether this CI run's FULL mutation sweep runs, and how many shards it runs at once (backlog #981).

    python3 scripts/sweep-gate.py              # in CI (`sweep-gate` job): writes `run=` and `maxpar=` to $GITHUB_OUTPUT
    python3 scripts/sweep-gate.py --self-test  # 44 cases

WHY THIS EXISTS. MEASURED 2026-12-15/16: GitHub CREATED the run of ci.yml's `schedule` (cron '30 8 * * *') 9-21 h
after its cron tick (the 12-16 run at 19:02 UTC; the 12-15 run at 12-16 03:50 UTC). Its first job starts within
25 s of creation, so nothing in the repository queues it: the delay is GitHub's cron dispatcher. The full sweep
(~96 shards, 5-6 h) therefore landed in the working day and held 12 of the account's 20 runner slots, and pull
request CI took 3-6 h. So the sweep is now STARTED by the coordinator with `gh workflow run CI --ref master`
(a `workflow_dispatch` run, ~01:57 America/Los_Angeles), and the cron stays as a BACKSTOP.
⟳ OWNER 2026-12-16 22:01: the full sweep need not run every night — EVERY OTHER NIGHT (CADENCE_HOURS).

THE TWO OUTPUTS (both written together, in ONE write, so the job never leaves one without the other):
  run     The SAME rule for both nightly events (`schedule` and `workflow_dispatch`):
          ⭐ a `workflow_dispatch` with input `force: true` ALWAYS runs (the manual override).
          Otherwise read the earlier nightly runs of ci.yml on master created in the last CADENCE_HOURS + 1 h, newest
          first, skipping THIS run, one created after it, and every run that STOOD DOWN (its `mutation-sweep-complete`
          job is `skipped`) — a stood-down night is not a sweep, and counting it would chain skips forever. The first
          run left decides:
            in progress or queued (and created before this run) -> SKIP: a sweep is already under way;
            completed success/failure, and its sweep job ran   -> SKIP if created under CADENCE_HOURS ago, else RUN;
            completed cancelled/timed_out/startup_failure/other -> RUN: an aborted sweep suppresses nothing;
          and no run left -> RUN.
          ⛔ FAILS TOWARD MORE: when the runs or a run's jobs cannot be read (gh fails, a page is unparseable or
          shorter than its own total_count, a record is unreadable), it RUNS — a doubled sweep costs runner time; a
          skipped one leaves master unswept.
  maxpar  DAY_MAXPAR when the America/Los_Angeles hour is in DAY_HOURS (08..21), else NIGHT_MAXPAR — a sweep that
          still lands in the working day leaves 14 of the 20 slots to pull requests, not 8. ⛔ A zone this runner
          cannot read is DAY_MAXPAR (the side that protects pull-request CI), announced.

GREEN_STALE_HOURS is declared HERE and read by `session-state.py`: the age past which the last GREEN full-sweep marker
is STALE. With a sweep every other night, two healthy sweeps start ~48 h apart and each takes ~6 h; 60 h leaves
~6 h for a start that comes late. A backstop that GitHub creates later than that is itself worth an alarm.

⚠ BOUNDS. "In progress" is read from the run's own `status`; an earlier run whose gate has not yet answered counts as
in flight (it reads the same history, so it answers the same, unless it was forced). Two runs created in the same
second both see the other as later-or-equal and both decide alone. A shard that timed out inside a run whose overall
conclusion is `failure` counts as a sweep that ran (its `mutation-sweep-complete` is red, and so is a sweep-red issue).

WHAT A SKIPPED RUN DOES IN ci.yml: `mutation-sweep` and `mutation-sweep-complete` are SKIPPED (their `if:`), so it
opens no `sweep-red` issue and uploads no `full-sweep-green` marker — it is not a full sweep, and the marker is the
only thing `session-state.py` counts as one. A gate job that CRASHED (no `run` output) skips the matrix but not the
aggregate job, which then reads `skipped`, goes red and files `sweep-red`: a broken gate is loud.
"""
from __future__ import annotations

import datetime as dt
import json
import os
import subprocess
import sys
import urllib.parse

SWEEP_EVENTS = ("schedule", "workflow_dispatch")   # the events whose ci.yml run is a FULL sweep
CADENCE_HOURS = 44      # every other night: a sweep created at least this long ago is due again
GREEN_STALE_HOURS = 60  # session-state.py's STALE line for the full-sweep-green marker (see the docstring)
SWEPT = ("success", "failure")                     # a completed run, or sweep job, that swept
SWEEP_JOB = "mutation-sweep-complete"              # ci.yml's aggregate job: `skipped` = the run stood down
NIGHT_MAXPAR = 12       # ci-capacity.json's "the nightly sweep" jobs_at_once reads THIS line (`ci_schedule_parallel`)
DAY_MAXPAR = 6
DAY_HOURS = range(8, 22)   # 08:00-21:59 America/Los_Angeles
ZONE = "America/Los_Angeles"
WORKFLOW_FILE = "ci.yml"
BRANCH = "master"
GH_TIMEOUT = 30


def _parse_time(s: str) -> dt.datetime:
    t = dt.datetime.fromisoformat(str(s).replace("Z", "+00:00"))
    if t.tzinfo is None:
        raise ValueError(f"no time zone in {s!r}")
    return t


def decide(event: str, force: bool, runs: "list | None", why: "str | None", run_id: str, now: dt.datetime,
           sweep_of) -> tuple[bool, str]:
    """(run, reason). `runs` is the `schedule` and `workflow_dispatch` runs of ci.yml on master, each {id, event,
    created_at, head_branch, status, conclusion}, or None with `why` when they could not be read. `sweep_of(id)` is
    (the run's SWEEP_JOB as {status, conclusion} or None when it lists none, None) or (None, why) on a failed read."""
    if event not in SWEEP_EVENTS:
        return True, f"the event is {event!r}, not a nightly one: nothing to decide"
    if event == "workflow_dispatch" and force:
        return True, "a workflow_dispatch with force: true always sweeps (the manual override)"
    if runs is None:
        return True, f"could not read the recent nightly runs ({why}), so it RUNS (fails toward more)"
    try:
        mine = [r for r in runs if str(r["id"]) == str(run_id)]
        me = _parse_time(mine[0]["created_at"]) if mine else now
        rows = sorted(((_parse_time(r["created_at"]), r) for r in runs
                       if str(r["id"]) != str(run_id) and r["event"] in SWEEP_EVENTS and r["head_branch"] == BRANCH),
                      key=lambda x: x[0], reverse=True)
    except (KeyError, TypeError, ValueError, IndexError) as exc:
        return True, f"a run record is unreadable ({exc!r}), so it RUNS (fails toward more)"
    for made, r in rows:
        if made > me:
            continue   # created after this run (or in the future, when this run is not listed): it decides alone
        age = now - made
        job, jwhy = sweep_of(r["id"])
        if jwhy is not None:
            return True, f"could not read run {r['id']}'s jobs ({jwhy}), so it RUNS (fails toward more)"
        if job is not None and job.get("conclusion") == "skipped":
            continue   # that run stood down: not a sweep
        h = f"{age.total_seconds() / 3600:.1f} h"
        if r.get("status") != "completed":
            return False, f"run {r['id']} ({r['event']}, {h} ago) is {r.get('status')}: a sweep is under way, SKIP"
        if r.get("conclusion") in SWEPT and job is not None and job.get("conclusion") in SWEPT:
            if age < dt.timedelta(hours=CADENCE_HOURS):
                return False, (f"run {r['id']} ({r['event']}) swept {h} ago ({r['conclusion']}), under "
                               f"{CADENCE_HOURS} h: every other night, so SKIP")
            return True, f"the last sweep, run {r['id']}, was {h} ago: at least {CADENCE_HOURS} h, so it RUNS"
        return True, (f"the last attempt, run {r['id']} ({h} ago), ended {r.get('conclusion')} (its {SWEEP_JOB}: "
                      f"{(job or {}).get('conclusion')}), so it RUNS — an aborted sweep suppresses nothing")
    return True, f"no sweep of {WORKFLOW_FILE} on {BRANCH} in {CADENCE_HOURS} h, so it RUNS"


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
    """The `schedule` and `workflow_dispatch` runs of ci.yml on master created since CADENCE_HOURS (+1 h of slack)
    ago — one read-only GET per event, so neither is cut off by the other's volume. (None, why) on any failure,
    or on a page shorter than its own total_count."""
    since = (now - dt.timedelta(hours=CADENCE_HOURS + 1)).strftime("%Y-%m-%dT%H:%M:%SZ")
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


def fetch_sweep_job(repo: str, run_id, run=subprocess.run) -> tuple["dict | None", "str | None"]:
    """Run `run_id`'s SWEEP_JOB as {status, conclusion}, or (None, None) when it lists none. Paginated: a full sweep
    has ~99 jobs, so the aggregate one can sit on a second page. (None, why) on a failed or unparseable read."""
    text, why = _gh(run, ["--paginate", f"repos/{repo}/actions/runs/{run_id}/jobs?filter=latest&per_page=100",
                          "--jq", f'.jobs[] | select(.name == "{SWEEP_JOB}") | {{status, conclusion}}'])
    if why:
        return None, why
    try:
        found = [json.loads(line) for line in text.splitlines() if line.strip()]
        if len(found) > 1 or any(not isinstance(j, dict) for j in found):
            raise ValueError(f"{len(found)} {SWEEP_JOB} records")
    except ValueError as exc:
        return None, f"gh output unparseable ({exc})"
    return (found[0] if found else None), None


def main(env=None, run=subprocess.run, now: "dt.datetime | None" = None) -> int:
    env = os.environ if env is None else env
    now = now or dt.datetime.now(dt.timezone.utc)
    event, run_id, repo = env.get("GITHUB_EVENT_NAME", ""), env.get("GITHUB_RUN_ID", ""), env.get("GITHUB_REPOSITORY", "")
    force = env.get("FORCE", "") == "true"
    target = env.get("GITHUB_OUTPUT", "")
    if not target:
        print("CANNOT RUN — GITHUB_OUTPUT is not set, so there is nowhere to write the decision")
        return 2
    if event in SWEEP_EVENTS and not (event == "workflow_dispatch" and force):
        runs, why = fetch_runs(repo, now, run) if repo else (None, "GITHUB_REPOSITORY is not set")
    else:
        runs, why = [], None
    go, go_why = decide(event, force, runs, why, run_id, now, lambda i: fetch_sweep_job(repo, i, run))
    par, par_why = maxpar(now)
    with open(target, "a", encoding="utf-8") as f:
        f.write(f"run={'true' if go else 'false'}\nmaxpar={par}\n")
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

    def r(i, ev, hours_ago, conclusion="success", status="completed", branch="master"):
        return {"id": i, "event": ev, "head_branch": branch, "status": status,
                "conclusion": conclusion if status == "completed" else None,
                "created_at": _ts(now - dt.timedelta(hours=hours_ago))}

    RAN, STOOD, PENDING = {"status": "completed", "conclusion": "success"}, \
        {"status": "completed", "conclusion": "skipped"}, {"status": "queued", "conclusion": None}
    REDJOB = {"status": "completed", "conclusion": "failure"}

    def jobs(table):
        return lambda i: (table.get(i, RAN), None)

    def D(runs, ev="schedule", force=False, why=None, table=None):
        return decide(ev, force, runs, why, "999", now, jobs(table or {}))[0]

    # ── the cadence: every other night ──
    case("⭐ a sweep 24 h ago (last night's): SKIP — every other night", D([r(1, "workflow_dispatch", 24)]), False)
    case("⭐ a sweep 48 h ago (two nights back): RUN", D([r(1, "workflow_dispatch", 48)]), True)
    case("⭐ the 44 h edge: 44 h - 1 s SKIPs, 44 h exactly RUNs",
         [D([r(1, "schedule", 44 - 1 / 3600)]), D([r(1, "schedule", 44)])], [False, True])
    case("⭐ nothing in the window: RUN", D([]), True)
    case("a sweep that ended RED still counts as a sweep (its sweep-red issue is the alarm): SKIP at 24 h",
         D([r(1, "workflow_dispatch", 24, "failure")], table={1: REDJOB}), False)
    case("⭐ a workflow_dispatch WITHOUT force follows the same cadence", D([r(1, "schedule", 24)], ev="workflow_dispatch"),
         False)
    case("⭐ a workflow_dispatch with force: true ALWAYS runs, whatever ran (and reads nothing)",
         [D([r(1, "workflow_dispatch", 1)], ev="workflow_dispatch", force=True),
          D(None, ev="workflow_dispatch", force=True, why="x")], [True, True])
    case("force on a schedule run is no override (a cron has no inputs)", D([r(1, "schedule", 24)], force=True), False)
    # ── an aborted or stood-down run suppresses nothing ──
    case("⭐ the last attempt CANCELLED (11-12): RUN, though a sweep 30 h ago succeeded",
         [D([r(2, "workflow_dispatch", 6, "cancelled"), r(1, "schedule", 30)], table={2: {"status": "completed",
                                                                                         "conclusion": "cancelled"}}),
          D([r(2, "workflow_dispatch", 6, "cancelled"), r(1, "schedule", 30)])], [True, True])
    case("...timed_out and startup_failure RUN too (a startup failure lists no jobs at all)",
         [D([r(2, "schedule", 6, "timed_out")]), decide("schedule", False, [r(2, "schedule", 6, "startup_failure")],
                                                         None, "999", now, lambda i: (None, None))[0]], [True, True])
    case("⭐ a night that STOOD DOWN is not a sweep: look past it (24 h stood down, 48 h swept: RUN; 30 h swept: SKIP)",
         [D([r(2, "schedule", 24), r(1, "workflow_dispatch", 48)], table={2: STOOD}),
          D([r(2, "schedule", 6), r(1, "workflow_dispatch", 30)], table={2: STOOD})], [True, False])
    case("...a stood-down night alone is no sweep: RUN (two skips never chain into a third)",
         D([r(2, "schedule", 24), r(3, "workflow_dispatch", 20)], table={2: STOOD, 3: STOOD}), True)
    case("a success run whose sweep job is missing or red-cancelled is an aborted attempt: RUN",
         [decide("schedule", False, [r(1, "schedule", 24)], None, "999", now, lambda i: (None, None))[0],
          D([r(1, "schedule", 24, "failure")], table={1: {"status": "completed", "conclusion": "cancelled"}})],
         [True, True])
    # ── a sweep in flight ──
    case("⭐ an earlier run in progress or queued: SKIP — a sweep is under way",
         [D([r(1, "workflow_dispatch", 2, status="in_progress")], table={1: PENDING}),
          D([r(1, "workflow_dispatch", 0.1, status="queued")], table={1: PENDING})], [False, False])
    case("...unless its own gate already stood it down: look past it",
         D([r(2, "schedule", 1, status="in_progress"), r(1, "workflow_dispatch", 48)], table={2: STOOD}), True)
    later = now + dt.timedelta(days=3)
    case("⭐ a run created AFTER this one is never its reason (the later of two simultaneous gates defers, not both)",
         decide("schedule", False, [{**r(4242, "schedule", 1), "created_at": _ts(later - dt.timedelta(hours=2))},
                                    {**r(7, "workflow_dispatch", 1, status="in_progress"),
                                     "created_at": _ts(later - dt.timedelta(hours=1))}],
                None, "4242", later, jobs({7: PENDING}))[0], True)
    # ── which runs are read at all ──
    case("⭐ THIS run is never its own reason (gh gives an int id, the env a string)",
         D([r(999, "schedule", 0, status="in_progress")], table={999: PENDING}), True)
    case("a push or a pull request run of ci.yml is not a nightly", D([r(1, "push", 1), r(2, "pull_request", 1)]), True)
    case("a nightly on another branch is not master's", D([r(1, "workflow_dispatch", 1, branch="feat")]), True)
    case("a run created in the FUTURE (clock skew) is no reason to skip", D([r(1, "workflow_dispatch", -1)]), True)
    case("a push or pull-request EVENT is not decided here: RUN", D([r(1, "schedule", 1)], ev="push"), True)
    # ── fails toward more ──
    case("⭐ runs that could not be read: RUN, and says why",
         decide("schedule", False, None, "gh exited 1: HTTP 502", "999", now, jobs({})),
         (True, "could not read the recent nightly runs (gh exited 1: HTTP 502), so it RUNS (fails toward more)"))
    case("⭐ a run's jobs that could not be read: RUN",
         decide("schedule", False, [r(1, "schedule", 24)], None, "999", now, lambda i: (None, "gh exited 1: x"))[0],
         True)
    case("an unreadable record (no created_at, a naive time) RUNS",
         [D([{"id": 1, "event": "schedule", "head_branch": "master"}]),
          D([{**r(1, "schedule", 24), "created_at": "2026-12-16T10:00:00"}])], [True, True])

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
         (NIGHT_MAXPAR, DAY_MAXPAR, CADENCE_HOURS, GREEN_STALE_HOURS), (12, 6, 44, 60))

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
    case("...each GET names master, its event, a created>= bound of CADENCE_HOURS + 1 h, and status + conclusion",
         [all(s in a[2] for s in ("branch=master", f"event={ev}", "created=%3E%3D2026-12-14T22%3A02%3A00Z"))
          and "status, conclusion" in a[4] for a, ev in zip(calls, SWEEP_EVENTS)], [True, True])
    run, calls = fake([_pg(), _pg()])
    fetch_runs("acme/tools", now + dt.timedelta(days=3), run)
    case("...the GET names the repository it is given, and its bound moves with `now`",
         [(a[2].split("?")[0], "created=%3E%3D2026-12-17T22%3A02%3A00Z" in a[2]) for a in calls],
         [("repos/acme/tools/actions/workflows/ci.yml/runs", True)] * 2)
    run, _ = fake([P(0, json.dumps({"t": 2, "a": [r(1, "schedule", 1)]})), _pg()])
    case("⭐ a page SHORTER than its total_count is a reason, never a partial list",
         fetch_runs("o/r", now, run)[0], None)
    case("a gh failure is a reason naming it", fetch_runs("o/r", now, fake([P(1, "", "HTTP 502")])[0]),
         (None, "gh exited 1: HTTP 502"))
    case("unparseable output is a reason", (fetch_runs("o/r", now, fake([P(0, "<html>")])[0])[1] or "")[:22],
         "gh output unparseable ")
    run, calls = fake([P(0, '{"status": "completed", "conclusion": "skipped"}\n')])
    case("⭐ the jobs GET is paginated, names the run and the aggregate job, and returns its record",
         (fetch_sweep_job("acme/tools", 77, run), calls[0][:3] == ["gh", "api", "--paginate"],
          any(a.startswith("repos/acme/tools/actions/runs/77/jobs?") for a in calls[0]),
          any('"mutation-sweep-complete"' in a for a in calls[0])),
         (({"status": "completed", "conclusion": "skipped"}, None), True, True, True))
    case("...no such job is (None, None); two, or garbage, or a gh failure, is a reason",
         [fetch_sweep_job("o/r", 1, fake([P(0, "")])[0]),
          (fetch_sweep_job("o/r", 1, fake([P(0, '{"a": 1}\n{"a": 2}\n')])[0])[1] or "")[:22],
          (fetch_sweep_job("o/r", 1, fake([P(0, "<html>")])[0])[1] or "")[:22],
          fetch_sweep_job("o/r", 1, fake([P(1, "", "HTTP 404")])[0])],
         [(None, None), "gh output unparseable ", "gh output unparseable ", (None, "gh exited 1: HTTP 404")])

    ci = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".github", "workflows", WORKFLOW_FILE),
              encoding="utf-8").read()
    import re
    m = re.search(r"^  mutation-sweep-complete:\n((?:(?:    .*)?\n)+)", ci, re.M)   # the job's key, then its body
    case("⭐ ci.yml still has the job the gate reads, with no `name:` (the jobs API reports a job's name, else its key)",
         (bool(m) and "runs-on:" in m.group(1), bool(m) and bool(re.search(r"^    name:", m.group(1), re.M))),
         (True, False))

    with tempfile.TemporaryDirectory() as td:
        out = os.path.join(td, "out")

        def go(event, pages, t=now, force=""):
            open(out, "w").close()
            env = {"GITHUB_EVENT_NAME": event, "GITHUB_RUN_ID": "999", "GITHUB_REPOSITORY": "o/r",
                   "GITHUB_OUTPUT": out, "FORCE": force}
            run_, calls_ = fake(pages)
            rc = main(env, run_, t)
            return rc, open(out).read(), len(calls_)
        _job = lambda c: P(0, json.dumps({"status": "completed", "conclusion": c}) + "\n")   # noqa: E731
        case("⭐ main: a backstop the night after a sweep writes run=false, with maxpar, in one write (3 GETs)",
             go("schedule", [_pg(), _pg(r(1, "workflow_dispatch", 9)), _job("success")]),
             (0, "run=false\nmaxpar=6\n", 3))
        case("⭐ main: the 01:57 dispatch two nights after a sweep writes run=true and maxpar=12",
             go("workflow_dispatch", [_pg(r(1, "schedule", 58)), _pg(), _job("success")],
                dt.datetime(2026, 12, 16, 9, 57, tzinfo=dt.timezone.utc)), (0, "run=true\nmaxpar=12\n", 3))
        case("⭐ main: FORCE=true on a dispatch writes run=true and reads no runs",
             go("workflow_dispatch", [], force="true"), (0, "run=true\nmaxpar=6\n", 0))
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
