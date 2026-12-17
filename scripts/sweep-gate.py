#!/usr/bin/env python3
"""Decide whether this CI run's nightly FULL mutation sweep runs, and how many shards it runs at once (backlog #981).

    python3 scripts/sweep-gate.py              # in CI (`sweep-gate` job): writes `run=` and `maxpar=` to $GITHUB_OUTPUT
    python3 scripts/sweep-gate.py --self-test  # 29 cases

WHY THIS EXISTS. MEASURED 2026-12-15/16: GitHub CREATED the run of ci.yml's `schedule` (cron '30 8 * * *') 9-21 h
after its cron tick (the 12-16 run at 19:02 UTC; the 12-15 run at 12-16 03:50 UTC). Its first job starts within
25 s of creation, so nothing in the repository queues it: the delay is GitHub's cron dispatcher. The full sweep
(~96 shards, 5-6 h) therefore landed in the working day and held 12 of the account's 20 runner slots, and pull
request CI took 3-6 h. So the nightly is now STARTED by the coordinator with `gh workflow run CI --ref master`
(a `workflow_dispatch` run, ~01:57 America/Los_Angeles), and the cron stays as a BACKSTOP that stands down when a
nightly already started.

THE TWO OUTPUTS (both written together, in ONE write, so the job never leaves one without the other):
  run     `workflow_dispatch`: always true — a person or the coordinator asked for this sweep.
          `schedule` (the backstop): false when a `schedule` or `workflow_dispatch` run of ci.yml on master was
          CREATED in the last WINDOW_HOURS (this run excluded), else true.
          ⛔ FAILS TOWARD MORE: when the runs cannot be read (gh fails, a page is unparseable, or shorter than its own
          total_count), the backstop RUNS — a doubled sweep costs runner time; a skipped one leaves master unswept.
  maxpar  DAY_MAXPAR when the America/Los_Angeles hour is in DAY_HOURS (08..21), else NIGHT_MAXPAR — a sweep that
          still lands in the working day leaves 14 of the 20 slots to pull requests, not 8. ⛔ A zone this runner
          cannot read is DAY_MAXPAR (the side that protects pull-request CI), announced.

WHAT A STOOD-DOWN BACKSTOP DOES IN ci.yml: `mutation-sweep` and `mutation-sweep-complete` are SKIPPED (their `if:`),
so it opens no `sweep-red` issue and uploads no `full-sweep-green` marker — it is not a full sweep, and the marker
is the only thing `session-state.py` counts as one. A gate job that CRASHED (no `run` output) skips the matrix but
not the aggregate job, which then reads `skipped`, goes red and files `sweep-red`: a broken gate is loud.
"""
from __future__ import annotations

import datetime as dt
import json
import os
import subprocess
import sys
import urllib.parse

SWEEP_EVENTS = ("schedule", "workflow_dispatch")   # the events whose ci.yml run is the nightly FULL sweep
WINDOW_HOURS = 20       # a nightly created this recently means the backstop stands down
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


def decide(event: str, runs: "list | None", why: "str | None", run_id: str, now: dt.datetime) -> tuple[bool, str]:
    """PURE. (run, reason). `runs` is the `schedule` and `workflow_dispatch` runs of ci.yml on master, each
    {id, event, created_at, head_branch}, or None with `why` when they could not be read."""
    if event == "workflow_dispatch":
        return True, "a workflow_dispatch run always sweeps — it was asked for"
    if event != "schedule":
        return True, f"the event is {event!r}, not the backstop: nothing to stand down for"
    if runs is None:
        return True, f"could not read the recent nightly runs ({why}), so the backstop RUNS (fails toward more)"
    for r in runs:
        try:
            if str(r["id"]) == str(run_id) or r["event"] not in SWEEP_EVENTS or r["head_branch"] != BRANCH:
                continue
            age = now - _parse_time(r["created_at"])
        except (KeyError, TypeError, ValueError) as exc:
            return True, f"a run record is unreadable ({exc!r}), so the backstop RUNS (fails toward more)"
        if dt.timedelta(0) <= age <= dt.timedelta(hours=WINDOW_HOURS):
            return False, (f"run {r['id']} ({r['event']}) was created {age.total_seconds() / 3600:.1f} h ago, within "
                           f"{WINDOW_HOURS} h: the nightly already started, so this backstop stands down")
    return True, f"no schedule or workflow_dispatch run of {WORKFLOW_FILE} on {BRANCH} in {WINDOW_HOURS} h"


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


def fetch_runs(repo: str, now: dt.datetime, run=subprocess.run) -> tuple["list | None", "str | None"]:
    """The `schedule` and `workflow_dispatch` runs of ci.yml on master created since WINDOW_HOURS (+1 h of slack)
    ago — one read-only GET per event, so neither is cut off by the other's volume. (None, why) on any failure,
    or on a page shorter than its own total_count."""
    since = (now - dt.timedelta(hours=WINDOW_HOURS + 1)).strftime("%Y-%m-%dT%H:%M:%SZ")
    out = []
    for ev in SWEEP_EVENTS:
        q = urllib.parse.urlencode({"branch": BRANCH, "event": ev, "created": f">={since}", "per_page": 100})
        try:
            p = run(["gh", "api", f"repos/{repo}/actions/workflows/{WORKFLOW_FILE}/runs?{q}", "--jq",
                     "{t: .total_count, a: [.workflow_runs[] | {id, event, created_at, head_branch}]}"],
                    capture_output=True, text=True, timeout=GH_TIMEOUT)
        except (OSError, subprocess.SubprocessError) as exc:
            return None, f"gh did not run: {exc!r}"
        if p.returncode != 0:
            return None, f"gh exited {p.returncode}: {(p.stderr or p.stdout).strip()[:160]}"
        try:
            page = json.loads(p.stdout)
            if not isinstance(page, dict) or not isinstance(page.get("t"), int) or not isinstance(page.get("a"), list):
                raise ValueError("not one {t, a} page")
            if len(page["a"]) != page["t"]:
                raise ValueError(f"listed {len(page['a'])} of {page['t']} {ev} runs")
        except ValueError as exc:
            return None, f"gh output unparseable ({exc})"
        out += page["a"]
    return out, None


def main(env=None, run=subprocess.run, now: "dt.datetime | None" = None) -> int:
    env = os.environ if env is None else env
    now = now or dt.datetime.now(dt.timezone.utc)
    event, run_id, repo = env.get("GITHUB_EVENT_NAME", ""), env.get("GITHUB_RUN_ID", ""), env.get("GITHUB_REPOSITORY", "")
    target = env.get("GITHUB_OUTPUT", "")
    if not target:
        print("CANNOT RUN — GITHUB_OUTPUT is not set, so there is nowhere to write the decision")
        return 2
    if event == "schedule":
        runs, why = fetch_runs(repo, now, run) if repo else (None, "GITHUB_REPOSITORY is not set")
    else:
        runs, why = [], None
    go, go_why = decide(event, runs, why, run_id, now)
    par, par_why = maxpar(now)
    with open(target, "a", encoding="utf-8") as f:
        f.write(f"run={'true' if go else 'false'}\nmaxpar={par}\n")
    print(f"sweep: {'RUN' if go else 'STAND DOWN'} — {go_why}")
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

    def r(i, ev, hours_ago, branch="master"):
        return {"id": i, "event": ev, "head_branch": branch,
                "created_at": (now - dt.timedelta(hours=hours_ago)).strftime("%Y-%m-%dT%H:%M:%SZ")}

    D = lambda runs, ev="schedule", why=None: decide(ev, runs, why, "999", now)[0]   # noqa: E731
    case("⭐ a dispatch run 9 h ago stands the backstop down", D([r(1, "workflow_dispatch", 9)]), False)
    case("a schedule run 3 h ago stands it down too (yesterday's backstop came late)", D([r(1, "schedule", 3)]), False)
    case("⭐ nothing in the window: the backstop RUNS", D([]), True)
    case("a dispatch run 21 h ago is outside the 20 h window: it RUNS", D([r(1, "workflow_dispatch", 21)]), True)
    case("the window's edge: 20 h exactly stands down, 20 h + 1 s runs",
         [D([r(1, "workflow_dispatch", 20)]), D([r(1, "workflow_dispatch", 20 + 1 / 3600)])], [False, True])
    case("⭐ THIS run is never its own reason to stand down", D([r(999, "schedule", 0)]), True)
    # A second run id AND a second `now`, in one case: 4242 is skipped only as THIS run, and run 7's age is read
    # from `later` (73 h, outside the window) — read from the suite's `now` it would be 1 h and stand down.
    later = now + dt.timedelta(days=3)
    case("this run's id compares as text (gh gives an int, the env a string), and the age is read from `now`",
         decide("schedule", [{"id": 4242, "event": "schedule", "head_branch": "master",
                              "created_at": (later - dt.timedelta(hours=1)).strftime("%Y-%m-%dT%H:%M:%SZ")},
                             r(7, "workflow_dispatch", 1)], None, "4242", later)[0], True)
    case("a push or a pull request run of ci.yml is not a nightly", D([r(1, "push", 1), r(2, "pull_request", 1)]), True)
    case("a nightly on another branch is not master's", D([r(1, "workflow_dispatch", 1, branch="feat")]), True)
    case("a run created in the FUTURE (clock skew) is no reason to stand down", D([r(1, "workflow_dispatch", -1)]), True)
    case("⭐ runs that could not be read: the backstop RUNS, and says why",
         decide("schedule", None, "gh exited 1: HTTP 502", "999", now),
         (True, "could not read the recent nightly runs (gh exited 1: HTTP 502), so the backstop RUNS (fails toward "
                "more)"))
    case("an unreadable record (no created_at, a naive time) RUNS",
         [D([{"id": 1, "event": "schedule", "head_branch": "master"}]),
          D([{**r(1, "schedule", 1), "created_at": "2026-12-16T10:00:00"}])], [True, True])
    case("⭐ a workflow_dispatch run ALWAYS sweeps, whatever ran before it",
         [D([r(1, "workflow_dispatch", 1)], ev="workflow_dispatch"), D(None, ev="workflow_dispatch", why="x")],
         [True, True])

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
    case("the two caps are pinned (ci-capacity.json's nightly row reads NIGHT_MAXPAR)", (NIGHT_MAXPAR, DAY_MAXPAR),
         (12, 6))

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
    case("...each GET names master, its event and a created>= bound of WINDOW_HOURS + 1 h",
         [all(s in a[2] for s in ("branch=master", f"event={ev}", "created=%3E%3D2026-12-15T22%3A02%3A00Z"))
          for a, ev in zip(calls, SWEEP_EVENTS)], [True, True])
    run, calls = fake([_pg(), _pg()])
    fetch_runs("acme/tools", now + dt.timedelta(days=3), run)
    case("...the GET names the repository it is given, and its bound moves with `now`",
         [(a[2].split("?")[0], "created=%3E%3D2026-12-18T22%3A02%3A00Z" in a[2]) for a in calls],
         [("repos/acme/tools/actions/workflows/ci.yml/runs", True)] * 2)
    run, _ = fake([P(0, json.dumps({"t": 2, "a": [r(1, "schedule", 1)]})), _pg()])
    case("⭐ a page SHORTER than its total_count is a reason, never a partial list",
         fetch_runs("o/r", now, run)[0], None)
    case("a gh failure is a reason naming it", fetch_runs("o/r", now, fake([P(1, "", "HTTP 502")])[0]),
         (None, "gh exited 1: HTTP 502"))
    case("unparseable output is a reason", (fetch_runs("o/r", now, fake([P(0, "<html>")])[0])[1] or "")[:22],
         "gh output unparseable ")

    with tempfile.TemporaryDirectory() as td:
        out = os.path.join(td, "out")

        def go(event, pages, t=now):
            open(out, "w").close()
            env = {"GITHUB_EVENT_NAME": event, "GITHUB_RUN_ID": "999", "GITHUB_REPOSITORY": "o/r",
                   "GITHUB_OUTPUT": out}
            run_, calls_ = fake(pages)
            rc = main(env, run_, t)
            return rc, open(out).read(), len(calls_)
        case("⭐ main: a backstop after tonight's dispatch writes run=false, with maxpar, in one write",
             go("schedule", [_pg(), _pg(r(1, "workflow_dispatch", 9))]), (0, "run=false\nmaxpar=6\n", 2))
        case("⭐ main: the 01:57 dispatch writes run=true and maxpar=12, and reads no runs",
             go("workflow_dispatch", [], dt.datetime(2026, 12, 16, 9, 57, tzinfo=dt.timezone.utc)),
             (0, "run=true\nmaxpar=12\n", 0))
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
