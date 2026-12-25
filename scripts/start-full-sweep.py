#!/usr/bin/env python3
"""Start the nightly FULL mutation sweep of master, unless a recent one is running or green (backlog #1070).

  python3 scripts/start-full-sweep.py              # start it if one is due
  python3 scripts/start-full-sweep.py --dry-run    # say what it would do; starts nothing
  python3 scripts/start-full-sweep.py --self-test  # 17 cases

A full sweep is a run of ci.yml with the event `workflow_dispatch` on master, and this script is what sends one. TWO
CALLERS, in this order on an ordinary day:
  1. the owner's machine, at the daily wake (about 02:00 PST), so the sweep runs while no pull request waits on CI;
  2. `.github/workflows/nightly-sweep.yml`, a cron GitHub delays by hours: the FALLBACK for a night the machine slept.
The second finds the first's run and starts nothing.

THE RULE (`due`): start one unless a dispatched run of master, created in the last WINDOW_HOURS, is not finished or
finished `success`. A red or cancelled one does not count, so the fallback sweeps again after it.

WHY A WINDOW AND NOT "THE SAME COMMIT": pull requests merge between the two callers most nights, and a rule keyed on
the commit would then run a second sweep through the working day, which is what this script exists to prevent.

EXIT: 0 it started one, or none is due · 2 CANNOT RUN (gh failed, or its answer is unreadable): treat the sweep as
NOT STARTED. `scripts/session-state.py` flags master when no green sweep is recorded for 36 h, whatever failed here.

BOUNDS. Two callers inside the same few seconds can both start one: the workflow's concurrency group then runs them one
after the other. A run's conclusion covers `verify` too, so a green sweep beside a red `verify` counts as red here.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import subprocess
import sys

WORKFLOW, BRANCH, EVENT = "ci.yml", "master", "workflow_dispatch"
# Longer than the fallback's usual delay behind the wake (4-8 h, December 2026) and shorter than the day between two
# wakes, so last night's sweep never stands in for tonight's.
WINDOW_HOURS = 12
GH_TIMEOUT = 60
LIST = ["gh", "run", "list", "--workflow", WORKFLOW, "--branch", BRANCH, "--event", EVENT, "--limit", "20",
        "--json", "databaseId,status,conclusion,createdAt"]
START = ["gh", "workflow", "run", WORKFLOW, "--ref", BRANCH]


class CannotRun(Exception):
    """The question was not answered: never read as "none is due"."""


def due(listing: str, now: dt.datetime) -> tuple[bool, str]:
    """PURE. (start one?, why) from `gh run list`'s JSON. Anything it cannot read is CannotRun."""
    try:
        runs = json.loads(listing)
        if not isinstance(runs, list):
            raise ValueError("not a list of runs")
        for r in runs:
            made = dt.datetime.fromisoformat(r["createdAt"].replace("Z", "+00:00"))
            hours = (now - made).total_seconds() / 3600
            if hours > WINDOW_HOURS:
                continue
            if r["status"] != "completed":
                return False, f"run {r['databaseId']} started {hours:.1f} h ago and is {r['status']}"
            if r["conclusion"] == "success":
                return False, f"run {r['databaseId']} started {hours:.1f} h ago and is green"
    except (ValueError, KeyError, TypeError, AttributeError) as exc:
        raise CannotRun(f"gh's run list is unreadable ({type(exc).__name__}: {exc})") from exc
    return True, f"no full sweep of {BRANCH} from the last {WINDOW_HOURS} h is running or green"


def gh(cmd: list[str]) -> str:
    try:
        p = subprocess.run(cmd, capture_output=True, text=True, timeout=GH_TIMEOUT)
    except (OSError, subprocess.TimeoutExpired) as exc:
        raise CannotRun(f"`{' '.join(cmd[:3])}` did not answer ({type(exc).__name__})") from exc
    if p.returncode != 0:
        raise CannotRun(f"`{' '.join(cmd[:3])}` exited {p.returncode}: {p.stderr.strip()[:200]}")
    return p.stdout


def start(dry_run: bool, now: dt.datetime, run=gh) -> tuple[int, str]:
    try:
        wanted, why = due(run(LIST), now)
        if not wanted:
            return 0, f"NOT STARTED, none is due: {why}."
        if dry_run:
            return 0, f"WOULD START a full sweep of {BRANCH}: {why}."
        run(START)
    except CannotRun as exc:
        return 2, f"CANNOT RUN: {exc}. Treat tonight's full sweep as NOT STARTED."
    return 0, f"STARTED a full sweep of {BRANCH}: {why}."


def self_test() -> int:
    import fixture_git
    with fixture_git.isolated():
        return _self_test_body()


def _self_test_body() -> int:
    cases: list[tuple] = []

    def case(name: str, got, want) -> None:
        cases.append((name, got, want))

    now = dt.datetime(2026, 12, 26, 18, 0, tzinfo=dt.timezone.utc)

    def row(created: str, status: str = "completed", conclusion: str = "success", rid: int = 7) -> dict:
        return {"databaseId": rid, "status": status, "conclusion": conclusion, "createdAt": created}

    def due_of(*rows) -> bool:
        return due(json.dumps(list(rows)), now)[0]

    def raises(listing: str) -> bool:
        try:
            due(listing, now)
        except CannotRun:
            return True
        return False

    def world(listing: str = "[]", dry: bool = False, fail: str = "") -> tuple:
        """(exit code, first word of the message, the commands sent), against a fake gh."""
        sent = []

        def fake(cmd):
            sent.append(cmd)
            if fail and cmd[1] == fail:
                raise CannotRun("gh exited 1")
            return listing
        rc, msg = start(dry, now, run=fake)
        return rc, msg.split()[0], sent

    recent, old = "2026-12-26T10:00:00Z", "2026-12-26T05:59:00Z"      # 8 h, and 12 h and one minute, before `now`
    case("no run at all: one is due", due_of(), True)
    case("a green run 8 h old: none is due; the same run 12 h and a minute old: one is",
         [due_of(row(recent)), due_of(row(old))], [False, True])
    case("a running and a queued run count as well as a green one",
         [due_of(row(recent, s, "")) for s in ("in_progress", "queued")], [False, False])
    case("a red and a cancelled run do not count: one is due",
         [due_of(row(recent, "completed", c)) for c in ("failure", "cancelled")], [True, True])
    case("a run still going past the window does not count (a stuck run never stops tonight's sweep)",
         due_of(row(old, "in_progress", "")), True)
    case("a green run listed BELOW a red and an old one is still found",
         due_of(row(recent, "completed", "failure"), row(old), row(recent)), False)
    case("the reason names the run it found, at two runs",
         [f"run {i} " in due(json.dumps([row(recent, rid=i)]), now)[1] for i in (41, 52)], [True, True])
    case("a listing that is not JSON, not a list, or a row without its time or with an unreadable one is CannotRun",
         [raises(x) for x in ("", "{}", "[{}]", json.dumps([row("yesterday")]),
                                  json.dumps([{**row(recent), "createdAt": None}]))], [True] * 5)
    case("a time without a zone is CannotRun, never compared as if it were UTC", raises(json.dumps([row("2026-12-26T10:00:00")])),
         True)
    case("one is due: the listing is read, then the start is sent, in that order", world(), (0, "STARTED", [LIST, START]))
    case("none is due: nothing is sent after the listing", world(json.dumps([row(recent)])), (0, "NOT", [LIST]))
    later = now + dt.timedelta(hours=5)
    case("the clock is read: the green run that stops a start now is 13 h old five hours later, and one is due",
         [due(json.dumps([row(recent)]), later)[0], start(False, later, run=lambda cmd: json.dumps([row(recent)]))],
         [True, (0, "STARTED a full sweep of master: no full sweep of master from the last 12 h is running or green.")])
    case("--dry-run sends no start", world(dry=True), (0, "WOULD", [LIST]))
    case("the listing fails: CANNOT RUN, and no start is sent", world(fail="run"), (2, "CANNOT", [LIST]))
    case("the start fails: CANNOT RUN, never STARTED", world(fail="workflow"), (2, "CANNOT", [LIST, START]))
    case("both commands name master, and the listing asks for the event the start creates",
         ("--branch master --event workflow_dispatch" in " ".join(LIST), START[-2:]), (True, ["--ref", "master"]))

    def cannot(ask) -> str:
        try:
            ask()
        except CannotRun as exc:
            return str(exc)
        except OSError as exc:
            return f"a raw {type(exc).__name__}"
        return "answered"
    case("gh(): a command that exits non-zero, and one that is not installed, are each CannotRun naming the cause",
         ["exited 3: no" in cannot(lambda: gh([sys.executable, "-c", "import sys; sys.stderr.write('no'); sys.exit(3)"])),
          "did not answer (FileNotFoundError)" in cannot(lambda: gh(["/nonexistent/gh"]))], [True, True])

    failed = 0
    for name, got, want in cases:
        ok = got == want
        failed += not ok
        print(f"  ok     {name}" if ok else f"  [FAIL] {name}: got {got!r} want {want!r}")
    print(f"\n{len(cases) - failed}/{len(cases)} passed")
    return 1 if failed else 0


def main(argv: list[str]) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--self-test", action="store_true")
    ap.add_argument("--dry-run", action="store_true", help="say what it would do; start nothing")
    args = ap.parse_args(argv)
    if args.self_test:
        return self_test()
    rc, msg = start(args.dry_run, dt.datetime.now(dt.timezone.utc))
    print(msg, file=sys.stderr if rc else sys.stdout)
    return rc


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
