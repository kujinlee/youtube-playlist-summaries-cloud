#!/usr/bin/env python3
"""One owner for a `--self-test` split into PARTS that run at once, each in a child process of its own.

    python3 scripts/suite_parts.py --self-test  # 56 cases

WHY THIS EXISTS (backlog #823; design: `docs/reviews/coordinator/architecture-review-2026-12-05-parallel-parts.md`).
Two suites were split by hand and each got half of it right. A split suite decides a verdict, so its runner needs
cases of its own, and it can have them only when its parts, its command and its deadline are parameters.

THE PARENT calls `run_parts(parts, argv_for, record, *, deadline_s, env=None)`. Each part runs at once as the child
`argv_for(part)`, in a session of its own. `record(name, passed, detail)` is called on the calling thread for each case,
as it arrives, so `suite_stop.State.record` can end the run from inside it. The answer is an `Outcome`:

  * `problems`: `(part, why)` for each part whose result CANNOT BE USED, once per part. It crashed, could not be started,
    was cut at the deadline, gave no summary, wrote something unreadable or anything after its summary, ran nothing, or
    its summary disagrees with its records or with its exit status, or holds a number below 0 or above 100,000 (`MOST`).
    Also one for the parts together, when a `total` was given and does not add up, or when NOTHING WAS STARTED: this Python has
    no `os.waitid` (macOS before 3.13), or SIGCHLD is ignored in the calling process, so no part's exit status could be read.
  * `not_run`: how many cases the parts reported as NOT RUN. A part that is a problem adds none: its count is not
    believed either.

⛔ A PROBLEM IS CANNOT RUN, NOT A RED CASE (Phase 6 F5, settled in backlog #823). It is printed and returned, and never
passed to `record`. The caller must exit 2 when `problems` is not empty, UNLESS a case was red: then 1. Never 0. With
`suite_stop`, return 2 from the `tail`, which runs only when no case failed. Every reader of a suite's exit status takes
2 as red: `check-plan-code.py` (a mutant is NOT CHECKED), `check-selftest-counts.py`, `pre-ci-gates.py` (CANNOT RUN), `ci.yml`.

THE DEADLINE is looked at between records too. A case that `record` had not been given by then is not relayed, and its part
is a problem; a red case relayed before it stays red.

THE CHILD calls `child()` first, before anything replaces its environment. It returns None in a process that `run_parts`
did not start, else a `Child`: `record(name, passed, detail)` for each case, then `finish(ran, passed, not_run, total)`
once. Its exit status must be `fixture_git.suite_rc(passed, ran, not_run)`. `argv_for` must start the child itself, not
through a shell: the child ends itself when its parent process is not the one that called `run_parts`.

WHAT A PART PRINTS is not the protocol: records go through a pipe of their own. Its stdout and stderr are kept, and shown
when a case of it was red or it is a problem. Of any other part, only the lines that begin with `NOT RUN: ` are shown, and
only when its summary counts a case not run: they name those cases. What is shown is cut to its last 20,000 characters, each
line behind `<part> | `, so none can be read as a `[FAIL]` line, a `NOT RUN: ` line or a summary of the parent's.

HOW IT ENDS. However `run_parts` ends (the last part, the deadline, a raise out of `record`), the process group of every
part it started gets SIGKILL while its leader is unreaped, so its number cannot be another group's: the kernel is asked,
just before the first signal. Then the leaders are reaped, and the call waits until the groups are gone: 5 s in all,
and 0.1 s for each part that is still not reaped by then. When the process that called `run_parts` is killed, each part
sees that within about half a second and kills its own group, inside a case too.

⚠ STATED BOUNDS. A descendant that leaves the group (`setsid`, `setpgid`) is not killed. A part whose starter dies before
the part has called `child()` ends itself only when it gets there. A part held inside C code that keeps the GIL cannot see
that its starter is gone. An interrupt after a part's process has started and before `run_parts` holds it leaves that part
until its starter ends; one that lands inside the cleanup leaves each part not yet dealt with until then. One call of `record`
that never returns is not ended by the deadline. Something else in the calling process can reap a part, or ignore SIGCHLD
after the start: what the part left running is not killed, and the part is a problem, unless its status had been read by then.
If that happens after the cleanup asked, the cleanup still signals the part's number, for 0.1 s or so, and by then it may be
another group's. A record that a descendant writes after its part has exited can be lost.
The wait for the groups' end asks with signal 0, which delivers nothing, after the leaders were reaped: if a number was
given out again by then, it waits for another group, 5 s at most.
"""
from __future__ import annotations

import json
import os
import select
import signal
import subprocess
import sys
import tempfile
import threading
import time
from typing import Callable, NamedTuple, Optional

ENV = "SUITE_PARTS_CHILD"       # `<record pipe's descriptor>:<starter's pid>`, taken out of the environment by `child()`
TOGETHER = "(the parts together)"
POLL_S = 0.05                   # how often the parent asks whether a part has exited
WATCH_S = 0.5                   # how often a child asks whether its starter is still there
END_S = 5.0                     # for the reaping and the groups' end, all parts together; what can be added: HOW IT ENDS
SHOWN = 20_000                  # characters of a part's output
MOST = 100_000                  # the highest number a summary may hold: a caller may do something for each case NOT RUN


class Outcome(NamedTuple):
    problems: tuple             # ((part, why), ...)
    not_run: int


class _Part:
    """One part: its process once it is started, the read end of its record pipe, its output, and what it recorded."""

    def __init__(self, name, fd, out):
        self.name, self.fd, self.out, self.proc = name, fd, out, None
        self.buf, self.eof, self.bad, self.summary = b"", False, None, None
        self.ran = self.passed = 0

    def read(self, record: Callable, deadline: float) -> None:
        """Relay what is in the pipe now. Never waits, and never for an end of file: a descendant may hold the pipe.
        The deadline is looked at before each record: `record` may be slow, and what it has not had by then it never gets.
        The rounds are bounded for a descendant that keeps writing; they cover the largest pipe (1 MiB on Linux)."""
        for _ in range(0 if self.eof else 20):
            try:
                data = os.read(self.fd, 65536)
            except BlockingIOError:
                return
            if not data:
                self.eof = True
                return
            *lines, self.buf = (self.buf + data).split(b"\n")
            for line in lines:
                if time.monotonic() >= deadline:
                    self.bad = self.bad or "its cases were not all relayed at the deadline, so it was cut"
                    self.eof = True
                    return
                self._take(line, record)

    def _take(self, line: bytes, record: Callable) -> None:
        got = _message(line)
        if got is None or self.summary is not None:
            self._misplaced(line)
        if got is None:
            return
        if got[0] == "end":
            self.summary = self.summary or got[1:]
        else:                           # after the summary too: a red case is relayed, wherever it stands
            self.ran += 1
            self.passed += got[2]
            record(got[1], got[2], got[3])

    def _misplaced(self, line: bytes) -> None:
        self.bad = self.bad or f"it wrote {line[:80]!r} where a record belongs"

    def why(self, rc: int) -> Optional[str]:
        """Why this part's result cannot be used, now that it exited with `rc`; None when it can."""
        import fixture_git
        if self.buf:                    # a line with no end: it may be a red case that was cut
            self._misplaced(self.buf)
        if self.bad:
            return self.bad
        if self.summary is None:
            return f"exit {rc} after {self.ran} recorded case(s) and no summary: it crashed"
        _total, ran, passed, not_run = self.summary
        if (ran, passed) != (self.ran, self.passed):
            return f"exit {rc}; its summary says {passed}/{ran} passed, its records say {self.passed}/{self.ran}"
        if ran + not_run == 0:
            return f"exit {rc}; it ran no case"
        if rc != fixture_git.suite_rc(passed, ran, not_run):
            return f"exit {rc}, which is not the exit status of {passed}/{ran} passed, {not_run} not run"
        return None

    def show(self, only: str = "") -> None:
        """Print the end of what this part printed, or of its lines that begin with `only`."""
        self.out.seek(0)
        text = self.out.read().decode("utf-8", "replace")
        if only:
            text = "\n".join(line for line in text.splitlines() if line.startswith(only))
        if len(text) > SHOWN:
            print(f"{self.name} | ({len(text) - SHOWN} earlier characters not shown)")
        for line in text[-SHOWN:].splitlines():
            print(f"{self.name} | {line}")


def _message(line: bytes) -> Optional[list]:
    """`["case", name, passed, detail]` or `["end", total, ran, passed, not_run]`, no number below 0 or above `MOST`;
    None for anything else."""
    try:
        got = json.loads(line)
    except (ValueError, RecursionError):
        return None
    if not isinstance(got, list):
        return None
    kinds = [type(x) for x in got[1:]]
    if got[:1] == ["case"] and kinds in ([str, bool, str], [str, bool, type(None)]):
        return got
    if (got[:1] == ["end"] and kinds in ([int] * 4, [type(None), int, int, int])
            and all(0 <= (x or 0) <= MOST for x in got[1:])):
        return got
    return None


def _cannot_run() -> Optional[str]:
    """Why no part may be started in this process, or None. Asked once, before anything starts."""
    if not hasattr(os, "waitid"):
        return f"os.waitid is missing from Python {sys.version.split()[0]} (on macOS it needs 3.13 or later)"
    if signal.getsignal(signal.SIGCHLD) == signal.SIG_IGN:
        return "SIGCHLD is ignored in this process, so the exit status of every part would be lost"
    return None


def run_parts(parts, argv_for: Callable, record: Callable, *, deadline_s: float, env: Optional[dict] = None) -> Outcome:
    """Run every part at once, relay each case to `record`, and end everything that was started. See the module."""
    started: list = []
    problems: list = []
    not_run = 0

    def problem(name, why):
        problems.append((name, why))
        print(f"CANNOT RUN — part {name}: {why}. Any case it had not recorded is NOT RUN.")

    unfit = _cannot_run()
    if unfit is not None:
        problem(TOGETHER, unfit)
        return Outcome(tuple(problems), 0)
    deadline = time.monotonic() + deadline_s
    try:
        for name in parts:
            try:
                _start(started, name, argv_for(name), os.environ if env is None else env)
            except OSError as exc:
                problem(name, f"it could not be started ({type(exc).__name__}: {exc})")
        live = [p for p in started if p.proc is not None]
        while live:
            cut = time.monotonic() >= deadline
            for part in list(live):
                rc = _exited(part.proc)                    # BEFORE the read: all that an exited part wrote is in the pipe
                part.read(record, deadline)
                if rc is None and not cut:
                    continue
                live.remove(part)
                why = f"still running after {deadline_s} s, so it was cut" if rc is None else part.why(rc)
                not_run += part.summary[3] if why is None else 0
                if why is not None:
                    problem(part.name, why)
                if why is not None or part.passed < part.ran:
                    part.show()
                elif part.summary[3]:
                    part.show(only="NOT RUN: ")         # as `fixture_git.not_run` prints them
            if live:
                select.select([p.fd for p in live if not p.eof], [], [], POLL_S)
        summaries = [p.summary for p in started if p.summary is not None]
        totals = {s[0] for s in summaries if s[0] is not None}
        there = sum(s[1] + s[3] for s in summaries)
        if totals and not problems and totals != {there}:
            problem(TOGETHER, f"their summaries hold {there} case(s), and the total they gave is {sorted(totals)}")
        sys.stdout.flush()
        return Outcome(tuple(problems), not_run)
    finally:
        _end([p.proc for p in started if p.proc is not None])
        for part in started:
            os.close(part.fd)
            part.out.close()


def _start(started: list, name: str, argv: list, env) -> None:
    """The part is in `started` BEFORE its process exists, so nothing that can raise stands between the two: a process
    `_end` does not know of would be left running. `started` owns the read end and the output from then on."""
    out = tempfile.TemporaryFile()
    r, w = os.pipe()
    try:
        part = _Part(name, r, out)
        started.append(part)
        os.set_blocking(r, False)
        part.proc = subprocess.Popen(argv, stdin=subprocess.DEVNULL, stdout=out, stderr=subprocess.STDOUT, pass_fds=(w,),
                                     start_new_session=True, env={**env, ENV: f"{w}:{os.getpid()}"})
    finally:
        os.close(w)


def _exited(proc) -> Optional[int]:
    """The exit status of `proc`, or None while it runs. It is NOT reaped (WNOWAIT): only `_end` reaps."""
    try:
        info = os.waitid(os.P_PID, proc.pid, os.WEXITED | os.WNOWAIT | os.WNOHANG)
    except ChildProcessError:           # reaped by someone else (`record` waited for it, or set SIGCHLD to be ignored)
        proc.wait()                     # returns at once and marks it reaped, so `_end` signals nothing by this number
        return -signal.SIGCHLD
    if info is None:
        return None
    return info.si_status if info.si_code == os.CLD_EXITED else -info.si_status


def _signal(proc, sig: int, kill: Callable) -> bool:
    """Send `sig` to the group `proc` leads. False: no process there can take it. The group is gone, or (macOS) each of
    its members has exited, or it is not ours to signal; none of these is an error of the cleanup's."""
    try:
        kill(proc.pid, sig)
    except (ProcessLookupError, PermissionError):
        return False
    return True


def _end(procs: list, kill: Callable = os.killpg) -> None:
    """The ONE cleanup: SIGKILL each group whose leader is unreaped, then reap each leader, then wait for the groups' end.
    A leader already reaped is not signalled: its number may be another group's by now. `returncode` does not say it when
    something else reaped the leader, so the kernel is asked first, and `_exited` marks such a one. SIGKILL is sent again
    until it is refused, 20 times at most: one can miss a process that is being forked (macOS, see
    `check-selftest-counts.kill_group`)."""
    end = time.monotonic() + END_S
    for proc in procs:
        if proc.returncode is None:
            _exited(proc)
    ours = left = [p for p in procs if p.returncode is None]
    for _ in range(20):
        left = [p for p in left if _signal(p, signal.SIGKILL, kill)]
        if not left:
            break
        time.sleep(0.005)
    for proc in ours:
        try:
            proc.wait(timeout=max(0.1, end - time.monotonic()))
        except subprocess.TimeoutExpired:
            pass
    for proc in ours:
        while time.monotonic() < end and _signal(proc, 0, kill):
            time.sleep(0.005)


class Child:
    """A part's own side: what it sends to the `run_parts` that started it."""

    def __init__(self, fd: int):
        self._fd = fd

    def record(self, name: str, passed, detail=None) -> None:
        self._send(["case", str(name), bool(passed), None if detail is None else str(detail)])

    def finish(self, ran: int, passed: int, not_run: int = 0, total: Optional[int] = None) -> None:
        """The summary, once, after the last case. `total`: how many cases ALL the parts together must hold, when this
        part knows it; every part that gives one must give the same."""
        self._send(["end", total, ran, passed, not_run])

    def _send(self, message: list) -> None:
        data = (json.dumps(message) + "\n").encode("ascii")
        while data:
            data = data[os.write(self._fd, data):]


def child() -> Optional[Child]:
    """This process's `Child`, or None when `run_parts` did not start it. Its own children do not inherit the role."""
    spec = os.environ.pop(ENV, None)
    if spec is None:
        return None
    fd, starter = map(int, spec.split(":"))
    os.set_inheritable(fd, False)
    threading.Thread(target=_watch, args=(starter,), name="suite-parts-watch", daemon=True).start()
    return Child(fd)


def _watch(starter: int) -> None:
    """End this part when its starter is gone: its whole group, but only a group this process leads."""
    while os.getppid() == starter:
        time.sleep(WATCH_S)
    if os.getpgrp() == os.getpid():
        os.killpg(os.getpid(), signal.SIGKILL)
    os._exit(2)


# ── the suite: stub children only, no git, no server, no network ─────────────────────────────────────────────
def _self_test() -> int:
    import fixture_git
    with fixture_git.isolated():
        return _self_test_if_fit()


def _self_test_if_fit() -> int:
    unfit = _cannot_run()
    if unfit is not None:
        print(f"CANNOT RUN — {unfit}. No case was run.")
        return 2
    return _self_test_body()


def _self_test_body() -> int:
    import contextlib
    import io
    from pathlib import Path

    import fixture_git

    here = str(Path(__file__).resolve().parent)
    cases: list = []

    def case(name, got, want):
        cases.append(got == want)
        if got != want:
            print(f"  [FAIL] {name}: got {got!r} want {want!r}")

    # Every stub is this head and a few lines. `hang()` leaves a sleeping grandchild and sleeps; `sleeper()` only the first.
    head = (f"import os, subprocess, sys, time\nsys.path.insert(0, {here!r})\nimport suite_parts\nc = suite_parts.child()\n"
            "def sleeper(path):\n"
            "    p = subprocess.Popen(['sleep', '120'], stdin=subprocess.DEVNULL)\n"
            "    open(path + '.part', 'w').write(f'{os.getpid()} {p.pid}')\n"
            "    os.rename(path + '.part', path)\n"
            "def hang(path):\n"
            "    sleeper(path)\n"
            "    time.sleep(120)\n")
    green = "c.record('g1', True)\nc.record('g2', True)\nc.finish(2, 2)\n"

    def drive(stubs, deadline=25, record=None, env=None):
        """(the outcome, the records, what was printed) of `run_parts` over `{part: code}`; a part whose code is None is a
        program that does not exist. A raise out of `run_parts` is the outcome's one problem, of the part "raised"."""
        got, buf = [], io.StringIO()
        with contextlib.redirect_stdout(buf):
            try:
                out = run_parts(tuple(stubs), lambda p: [sys.executable, "-c", head + stubs[p]] if stubs[p] else [missing],
                                record or (lambda *a: got.append(a)), deadline_s=deadline, env=env)
            except BaseException as exc:  # noqa: BLE001 — the case reads which raise it was
                out = Outcome((("raised", type(exc).__name__),), 0)
        return out, got, buf.getvalue()

    def problem_of(code, **kw):
        """The reasons `run_parts` gave for the ONE part `p`."""
        out, _got, _text = drive({"p": code}, **kw)
        return [why for name, why in out.problems if name == "p"]

    def alive(pid) -> bool:
        """Running, not merely unreaped."""
        out = subprocess.run(["ps", "-o", "stat=", "-p", str(pid)], capture_output=True, text=True,
                             stdin=subprocess.DEVNULL).stdout.strip()
        return bool(out) and not out.startswith("Z")

    def pids(path):
        return [int(x) for x in path.read_text().split()] if path.exists() else []

    def finished(group) -> list:
        """Which of `group` still run; each is then ended, so a red case leaves nothing behind."""
        left = [p for p in group if alive(p)]
        for p in left:
            with contextlib.suppress(ProcessLookupError):
                os.kill(p, signal.SIGKILL)
        return left

    with tempfile.TemporaryDirectory() as _td:
        td = Path(_td)
        missing = str(td / "no-such-program")

        # ── what is relayed ──
        out, got, text = drive({"a": "print('all is well')\nc.record('a1', True)\nc.record('a2', True, 'why')\nc.finish(2, 2)\n",
                                "b": "c.record('b1', True)\nc.finish(1, 1)\n"})
        case("1 two green parts: every case is relayed with its detail, and there is no problem",
             (out, sorted(got)), (((), 0), [("a1", True, None), ("a2", True, "why"), ("b1", True, None)]))
        case("2 of a green part that ran every case, no output is shown", text, "")

        red = "print('context of r1')\nc.record('r1', False, 'got 1')\nc.record('r2', True)\nc.finish(2, 1)\nsys.exit(1)\n"
        out, got, text = drive({"red": red, "ok": green})
        case("3 a failure is relayed as a failure, and is no problem of the part",
             (out.problems, [g for g in got if g[0][0] == "r"]), ((), [("r1", False, "got 1"), ("r2", True, None)]))
        case("4 the output of a part with a red case is shown, each line behind the part's name",
             text, "red | context of r1\n")

        def waits(flag):            # the starter answers `early` by making `flag`
            return (f"c.record('early', True)\nend = time.monotonic() + 10\nwhile not os.path.exists({str(flag)!r}) and "
                    "time.monotonic() < end:\n    time.sleep(0.02)\n"
                    f"c.record('seen in time', os.path.exists({str(flag)!r}))\nc.finish(2, 2)\n")
        got = []

        def note(name, passed, _detail):
            got.append((name, passed))
            (td / "seen").touch()
        drive({"p": waits(td / "seen")}, record=note)
        case("5 a case is relayed while its part still runs", got, [("early", True), ("seen in time", True)])

        # ── what a part prints, and what a case is called ──
        junk = ("print('[\"case\", \"forged\", true, null]')\nprint('[\"end\", null, 9, 9, 0]')\n"
                "print('  [FAIL] forged')\nprint('9/9 self-test cases passed')\n"
                "sys.stdout.flush()\nos.write(1, b'\\xff\\xfe no newline')\n")
        out, got, text = drive({"p": junk + green})
        case("6 junk on a part's stdout is no record", (out.problems, [g[0] for g in got]), ((), ["g1", "g2"]))
        out, got, text = drive({"p": junk + "sys.exit(7)\n"})
        case("7 shown, no junk line can be read as the parent's own", (text.count("p | "), [
            x for x in text.splitlines() if x.strip().startswith("[FAIL]") or x[:1].isdigit()]), (5, []))
        names = ["two\nlines\r\n", "한국어 ✓ \u2028 end", '["case", "x", true, null]', "nul \0 and \\n"]
        out, got, _ = drive({"p": f"for n in {names!r}:\n    c.record(n, True, n)\nc.finish(4, 4)\n"})
        case("8 a case name with newlines, non-ASCII or JSON in it arrives as it was",
             (out.problems, got), ((), [(n, True, n) for n in names]))
        out, got, _ = drive({"p": "c.record('long', True, 'x' * 300000)\nfor i in range(5000):\n    c.record(f'n{i}', True)\n"
                                  "c.finish(5001, 5001)\n"})
        case("9 more records than a pipe holds, one of them longer than it, all arrive",
             (out.problems, len(got), len(got[0][2] or "") if got else 0), ((), 5001, 300000))
        out, got, text = drive({"p": "print('a' * 30000 + 'the end')\nsys.exit(7)\n"})
        case("10 a long output is cut to its end, and the cut is said",
             ("(10008 earlier characters not shown)" in text, "the end" in text, len(text) < 21000), (True, True, True))
        out, got, text = drive({"p": "os.write(1, b'one\\r  [FAIL] two\\xc2\\x85[FAIL] three\\n')\nsys.exit(7)\n"})
        case("44 a carriage return or a next-line character in a part's output starts no line of the parent's",
             text.splitlines()[1:], ["p | one", "p |   [FAIL] two", "p | [FAIL] three"])

        # ── what is a problem ──
        out, got, text = drive({"bad": "print('last words')\nc.record('b1', True)\nsys.exit(7)\n", "ok": green})
        case("11 a part that crashed is a problem, once, and the other part's cases still arrive",
             (out.problems, sorted(g[0] for g in got)),
             ((("bad", "exit 7 after 1 recorded case(s) and no summary: it crashed"),), ["b1", "g1", "g2"]))
        case("12 a problem is printed as CANNOT RUN with the part's output, and is not a [FAIL] line",
             (text.startswith("CANNOT RUN — part bad: exit 7"), "\nbad | last words\n" in text, "[FAIL]" in text),
             (True, True, False))
        case("13 a part ended by a signal is a problem",
             problem_of("import signal\nos.kill(os.getpid(), signal.SIGKILL)\n"),
             ["exit -9 after 0 recorded case(s) and no summary: it crashed"])
        case("14 a summary that counts more cases than were recorded is a problem",
             problem_of("c.record('x', True)\nc.finish(2, 2)\n"),
             ["exit 0; its summary says 2/2 passed, its records say 1/1"])
        case("15 a summary that hides a recorded failure is a problem",
             problem_of("c.record('x', False)\nc.finish(1, 1)\n"),
             ["exit 0; its summary says 1/1 passed, its records say 0/1"])
        case("16 a red part that exits 0 is a problem", problem_of("c.record('x', False)\nc.finish(1, 0)\n"),
             ["exit 0, which is not the exit status of 0/1 passed, 0 not run"])
        case("17 a green part that exits 1 is a problem", problem_of(green + "sys.exit(1)\n"),
             ["exit 1, which is not the exit status of 2/2 passed, 0 not run"])
        case("18 a part that ran no case is a problem, whatever it exits",
             problem_of("c.finish(0, 0)\nsys.exit(2)\n"), ["exit 2; it ran no case"])
        for n, (what, code, want) in enumerate((
                ("text that is no JSON", "os.write(c._fd, b'hello\\n')\n" + green,
                 ["it wrote b'hello' where a record belongs"]),
                ("a verdict that is no boolean", "c._send(['case', 'x', 1, None])\n" + green,
                 ["it wrote b'[\"case\", \"x\", 1, null]' where a record belongs"]),
                ("a case after the summary", green + "c.record('late', True)\n",
                 ["it wrote b'[\"case\", \"late\", true, null]' where a record belongs"]))):
            case(f"{19 + n} {what} in the record pipe is a problem", problem_of(code), want)
        case("39 a second summary is a problem", problem_of(green + "c.finish(2, 2)\n"),
             ["it wrote b'[\"end\", null, 2, 2, 0]' where a record belongs"])
        case("40 bytes with no newline after the summary are a problem: a cut record, and a whole red one",
             [problem_of(green + f"os.write(c._fd, {end!r})\n") for end in (b'["case", "cu', b'["case", "x", false, null]')],
             [["it wrote b'[\"case\", \"cu' where a record belongs"],
              ["it wrote b'[\"case\", \"x\", false, null]' where a record belongs"]])
        case("41 a negative number in a summary is a problem, wherever it stands",
             [[why.startswith("it wrote b'[\"end\"") for why in problem_of(f"c.record('x', True)\nc.finish({four})\n")]
              for four in ("1, 1, 0, -1", "-1, 1", "1, -1", "1, 1, -1")], [[True]] * 4)
        most = 100_000              # the module's `MOST`, written out again
        out, _, _ = drive({"p": f"c.record('x', True)\nc.finish(1, 1, {most})\nsys.exit(4)\n"})
        case("52 a number above the limit in a summary is a problem, wherever it stands, and the limit itself is not",
             ([[why.startswith("it wrote b'[\"end\"") for why in problem_of(f"c.record('x', True)\nc.finish({four})\n")]
               for four in (f"1, 1, 0, {most + 1}", f"{most + 1}, 1", f"1, {most + 1}", f"1, 1, {10 ** 100}")], out),
             ([[True]] * 4, ((), most)))
        out, got, _ = drive({"p": green + "c.record('late', False, 'why')\nsys.exit(1)\n"})
        case("42 a red case after the summary is relayed with its detail, and its part is a problem",
             (got[2:], [n for n, _why in out.problems]), ([("late", False, "why")], ["p"]))
        out, _, _ = drive({"none": None, "ok": green})
        case("22 a part that cannot be started is a problem, and the other parts run",
             [(n, w.split(":")[0]) for n, w in out.problems], [("none", "it could not be started (FileNotFoundError")])

        # ── cases not run, and the total ──
        out, _, _ = drive({"p": "c.record('x', True)\nc.finish(1, 1, not_run=2)\nsys.exit(4)\n", "ok": green})
        case("23 cases a part did not run are counted, and are no problem", out, ((), 2))
        skips = ("import fixture_git\nprint('context NOT RUN: x')\nfor n in {0!r}:\n    fixture_git.not_run(n, 'no page')\n"
                 "fixture_git.report_not_run()\nprint('1/1 self-test cases passed')\n"
                 "c.record('x', True)\nc.finish(1, 1, {1})\nsys.exit(4)\n")
        two = ["the 2nd", "9 cases NOT RUN"]
        case("55 a green part's cases not run are shown by name, behind the part's name, and nothing else it printed is",
             [drive({name: skips.format(names, len(names))})[2] for name, names in (("a", ["the 1st"]), ("b", two))],
             ["a | NOT RUN: the 1st — no page\n", "b | NOT RUN: the 2nd — no page\nb | NOT RUN: 9 cases NOT RUN — no page\n"])
        case("56 a `NOT RUN:` line of a green part that counts no case not run is not shown",
             drive({"p": "print('NOT RUN: a quoted line')\n" + green})[2], "")
        out, _, _ = drive({"p": "c.record('x', True)\nc.finish(2, 2, 3)\nsys.exit(4)\n",
                           "ok": "c.record('y', True)\nc.finish(1, 1, 2)\nsys.exit(4)\n"})
        case("53 a part that is a problem adds nothing to the cases not run",
             ([n for n, _why in out.problems], out.not_run), (["p"], 2))

        def total(a, b):
            out, _, _ = drive({"a": f"c.record('a', True)\nc.finish(1, 1, total={a})\n",
                               "b": f"c.record('b', True)\nc.finish(1, 1, total={b})\n"})
            return [name for name, _why in out.problems]
        case("24 a total the parts reach together is no problem", total(2, 2), [])
        case("25 a total the parts do not reach together is a problem of theirs", total(3, 3), [TOGETHER])
        case("26 parts that give different totals are a problem of theirs", total(2, 3), [TOGETHER])
        out, _, _ = drive({"a": "c.record('a', True)\nc.finish(1, 1, not_run=2, total=4)\nsys.exit(4)\n",
                           "b": "c.record('b', True)\nc.finish(1, 1, total=4)\n"})
        case("43 a case that was not run counts towards the total", out, ((), 2))

        # ── the end of a run ──
        for d in (2, 10, 60):       # 60 only when this Mac was too slow for the stub to get to its hang in 10
            path = td / f"cut-{d}"
            out, got, _ = drive({"slow": f"c.record('s1', True)\nhang({str(path)!r})\n", "ok": green}, deadline=d)
            cut = pids(path)
            if cut and (len(got) == 3 or d > 2):
                break
        case("27 a part still running at the deadline is a problem, once, and its earlier case was relayed",
             (out.problems, sorted(g[0] for g in got)),
             ((("slow", f"still running after {d} s, so it was cut"),), ["g1", "g2", "s1"]))
        case("28 nothing of a part that was cut is left running", (len(cut), finished(cut)), (2, []))
        for d in (2, 20):           # 20 only when this Mac was too slow for the first record to arrive in 2
            got, until = [], time.monotonic() + d + 0.5

            def slow(name, passed, _detail):
                got.append((name, passed))
                time.sleep(max(0.0, until - time.monotonic()))
            out, _, _ = drive({"p": "c.record('r', False)\nc.record('s', True)\nc.finish(2, 1)\nsys.exit(1)\n"}, d, slow)
            if got:
                break
        case("45 `record` is still busy at the deadline: no later case is relayed, and the part is a problem",
             (got, out.problems), ([("r", False)], (("p", "its cases were not all relayed at the deadline, so it was cut"),)))

        left = {}
        for how, code in (("crashed", "sys.exit(7)\n"), ("clean", green)):
            path = td / how
            out, _, _ = drive({"p": f"sleeper({str(path)!r})\n" + code})
            left[how] = (len(out.problems), len(pids(path)), finished(pids(path)))
        case("29 a part that exited and left a process: it is gone when the call returns, crash or not",
             left, {"crashed": (1, 2, []), "clean": (0, 2, [])})
        t0 = time.monotonic()
        out, _, _ = drive({"p": "if os.fork() == 0:\n    time.sleep(90)\n    os._exit(0)\n" + green}, deadline=40)
        case("30 a descendant that holds the record pipe open does not delay the part's end",
             (out.problems, time.monotonic() - t0 < 30), ((), True))

        class Stop(BaseException):
            pass

        def stop(name, _passed, _detail):
            path = td / "stopped"
            while name == "now" and not path.exists() and time.monotonic() < bound:
                time.sleep(0.02)
            raise Stop()
        bound = time.monotonic() + 60
        t0 = time.monotonic()
        out, _, _ = drive({"hung": f"hang({str(td / 'stopped')!r})\n", "red": "c.record('now', False)\ntime.sleep(120)\n"},
                          record=stop)
        group = pids(td / "stopped")
        case("31 a raise out of `record` ends the run at once: it goes through, and no part is left running",
             (out.problems, len(group), finished(group), time.monotonic() - t0 < 80), ((("raised", "Stop"),), 2, [], True))

        # ── the cleanup itself: `_end` ──
        def quick(code):
            return subprocess.Popen([sys.executable, "-c", code], start_new_session=True, stdin=subprocess.DEVNULL)

        def wait_exit(proc):
            while _exited(proc) is None:
                time.sleep(0.01)

        def ended(proc, kill=os.killpg):
            try:
                return _end([proc], kill), proc.returncode
            except Exception as exc:  # noqa: BLE001 — the case reads which raise it was
                return type(exc).__name__, proc.returncode

        def refuse(exc):
            def kill(_pid, _sig):
                raise exc("injected")
            return kill
        gone, lost, denied = quick("pass"), quick("pass"), quick("pass")
        for proc in (gone, lost, denied):
            wait_exit(proc)
        case("32 a part that has exited and is not reaped: the cleanup returns, and reaps it", ended(gone), (None, 0))
        case("33 a group already gone, or one that may not be signalled, is no error, and its leader is reaped",
             (ended(lost, refuse(ProcessLookupError)), ended(denied, refuse(PermissionError))), ((None, 0), (None, 0)))
        reaped, sent = quick("pass"), []
        reaped.wait()
        _end([reaped], lambda pid, sig: sent.append((pid, sig)))
        case("34 a leader already reaped is not signalled: its number may be another group's", sent, [])
        taken, held, sent = quick("pass"), quick("pass"), []
        os.waitpid(taken.pid, 0)    # as a SIGCHLD handler does: `taken` itself does not know that it was reaped
        wait_exit(held)

        def once(pid, sig):
            sent.append((pid, int(sig)))
            raise ProcessLookupError
        _end([held, taken], once)     # `taken` last: asking about the first part only is not enough
        case("54 a leader that something else reaped is not signalled either, and the other parts still are",
             (sent, held.returncode), ([(held.pid, int(signal.SIGKILL)), (held.pid, 0)], 0))

        def signals(kills, asks):
            """What `_end` sends to a group that takes SIGKILL `kills` times and then answers signal 0 `asks` times."""
            proc, sent, left = quick("pass"), [], {signal.SIGKILL: kills, 0: asks}

            def kill(_pid, sig):
                sent.append(int(sig))
                left[sig] -= 1
                if left[sig] < 0:
                    raise ProcessLookupError
            wait_exit(proc)
            _end([proc], kill)
            return sent.count(signal.SIGKILL), sent.count(0)
        case("50 the cleanup does not return while a group still answers", signals(0, 3), (1, 4))
        case("51 SIGKILL is sent again until the group refuses it, 20 times at most",
             (signals(2, 0), signals(99, 0)), ((3, 1), (20, 1)))

        real_part, real_popen, procs = _Part, subprocess.Popen, []

        def broken(*_a):
            raise RuntimeError("injected")

        def noted(*a, **kw):
            procs.append(real_popen(*a, **kw))
            return procs[-1]
        globals()["_Part"], subprocess.Popen = broken, noted
        try:
            out, _, _ = drive({"p": "time.sleep(120)\n"})
        finally:
            globals()["_Part"], subprocess.Popen = real_part, real_popen
        still = finished([p.pid for p in procs])
        for proc in procs:
            proc.wait()
        case("49 an error while a part is being set up goes through and leaves no process",
             (out.problems, len(still)), ((("raised", "RuntimeError"),), 0))

        # ── a system or a process no part may be started in, and an exit status lost all the same ──
        old, got = signal.getsignal(signal.SIGCHLD), []

        def ignore(name, passed, _detail):
            got.append((name, passed))
            signal.signal(signal.SIGCHLD, signal.SIG_IGN)
            (td / "ignored").touch()
        try:
            lost_status = problem_of(waits(td / "ignored"), record=ignore)
            refused = drive({"p": green, "q": green})
        finally:
            signal.signal(signal.SIGCHLD, old)
        case("35 a part whose exit status the system threw away (SIGCHLD ignored) is a problem, never a pass",
             (lost_status, len(got)), ([f"exit {-signal.SIGCHLD}, which is not the exit status of 2/2 passed, 0 not run"], 2))
        case("46 SIGCHLD already ignored: no part is started, and one problem says so",
             (refused[1], [(n, "SIGCHLD is ignored" in w) for n, w in refused[0].problems]), ([], [(TOGETHER, True)]))
        real_waitid, version = os.waitid, sys.version.split()[0]
        del os.waitid
        try:
            refused = drive({"p": green, "q": green})
        finally:
            os.waitid = real_waitid
        case("47 a Python without os.waitid: no part is started, and one problem names the call and the version",
             (refused[1], [(n, f"os.waitid is missing from Python {version}" in w) for n, w in refused[0].problems]),
             ([], [(TOGETHER, True)]))
        # The suite's body is replaced, so a runner that does not refuse here cannot start this suite inside itself.
        out = subprocess.run([sys.executable, "-c", (
            f"import os, sys\nsys.path.insert(0, {here!r})\nimport suite_parts\ndel os.waitid\n"
            "suite_parts._self_test_body = lambda: 9\nsys.exit(suite_parts._self_test())\n")], capture_output=True, text=True,
            stdin=subprocess.DEVNULL)
        case("48 there, this suite says CANNOT RUN with the same words and exits 2",
             (out.returncode, out.stdout.startswith("CANNOT RUN"), f"os.waitid is missing from Python {version}" in out.stdout),
             (2, True, True))

        # ── the starter is gone ──
        path = td / "orphan"
        starter = subprocess.Popen([sys.executable, "-c", (
            f"import sys\nsys.path.insert(0, {here!r})\nimport suite_parts\n"
            f"suite_parts.run_parts(('p',), lambda p: [sys.executable, '-c', {head + f'hang({str(path)!r})'!r}], print, "
            "deadline_s=120)\n")], start_new_session=True, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL)
        end = time.monotonic() + 60
        while not path.exists() and time.monotonic() < end:
            time.sleep(0.02)
        group = pids(path)
        starter.kill()
        starter.wait()
        end = time.monotonic() + 20
        while any(alive(p) for p in group) and time.monotonic() < end:
            time.sleep(0.1)
        case("36 the starter is killed while a part hangs: the part and what it started are gone soon after",
             (len(group), finished(group)), (2, []))
        # The part here is NOT its group's leader, and its starter (pid 0) is never its parent: it must end itself alone.
        inner = f"import os, sys, time\nsys.path.insert(0, {here!r})\nimport suite_parts\nsuite_parts.child()\ntime.sleep(30)\n"
        outer = subprocess.run([sys.executable, "-c", (
            "import os, subprocess, sys\nr, w = os.pipe()\n"
            f"print(subprocess.run([sys.executable, '-c', {inner!r}], pass_fds=(w,), "
            f"env={{**os.environ, {ENV!r}: f'{{w}}:0'}}).returncode)\n")], capture_output=True, text=True,
            start_new_session=True, stdin=subprocess.DEVNULL)
        case("37 a part that leads no group of its own ends itself and not the group it is in",
             (outer.returncode, outer.stdout), (0, "2\n"))

        # ── the child's side ──
        code = ("again = suite_parts.child()\n"
                f"c.record(repr((again, {ENV!r} in os.environ, os.get_inheritable(c._fd), os.environ.get('MINE'))), True)\n"
                "c.finish(1, 1)\n")
        out, got, _ = drive({"p": code}, env={**os.environ, "MINE": "yes"})
        case("38 a part's own children inherit neither its role nor its pipe, and it has the environment it was given",
             (out.problems, [g[0] for g in got]), ((), ["(None, False, False, 'yes')"]))

    passed = sum(cases)
    print(f"\n{passed}/{len(cases)} self-test cases passed")
    return fixture_git.suite_rc(passed, len(cases), 0)


if __name__ == "__main__":
    if sys.argv[1:] == ["--self-test"]:
        sys.exit(_self_test())
    print("usage: suite_parts.py --self-test", file=sys.stderr)
    sys.exit(2)
