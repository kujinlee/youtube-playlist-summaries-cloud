#!/usr/bin/env python3
"""One reporter and one exit rule for a guard's `--self-test`, so the mutation harness can STOP a suite early.

    python3 scripts/suite_stop.py --self-test  # 31 cases

WHY THIS EXISTS (backlog #481, plan `docs/superpowers/plans/2026-12-03-mutation-early-stop.md` D2). The
mutation harness runs a guard's whole suite for every mutant, though a kill is decided the moment the cases
the manifest entry names have failed. A guard that opts in (`MUTATION_EARLY_STOP = True`, read by the
harness from the CLEAN source) reports every case through `st.record`, and its entry returns
`suite_stop.run(body, summary, tail=None, stop=None)`. The harness hands a mutant run the stop as an
explicit argument, `--suite-stop <JSON>`, which the guard's dispatch passes to its entry; this module reads
neither `os.environ` nor `sys.argv` (`stop_arg(argv)` reads only the list it is GIVEN).

THE STOP ARGUMENT is one JSON object: `{"at": [<names>], "nonce": "<n>"}` (stop once every named case has
FAILED), `{"probe": "first", "nonce": "<n>"}` (stop at the first record, rc 6) or `{"probe": "red", ...}`
(record one synthetic failure first, then run the body FULL). Anything else is rc 2, CANNOT RUN.

THE EXIT RULE. Full run: `fixture_git.suite_rc(...)`, then the `tail` only when no case failed (None, 1 or
2). Stopped: 5 (`STOPPED_RC`). Stop probe: 6 (`PROBE_RC`). A failed `fatal=2` record: 2 in both modes. A
stop the body swallowed: 2 — whether nothing records after the swallow, or a later record raises the stop AGAIN
and that second raise reaches `run` (`Stopped` raised more than once; case 7b). So a body whose `finally:`
records during a stop is rc 2 too: conservative, and loud (its stop probe fails, F1). `run` registers ONE `atexit` hook that prints `suite_stop: exit <rc> <nonce>` as
the last stdout line (only when a nonce was given), flushes, and calls `os._exit(rc)`, so the process's rc is
the module's rc whatever the wrapper does after `run`.

⚠ BOUNDS, each asserted by a case so it cannot drift silently: a LATER case that ends the PROCESS
(`os._exit`) exits 0 in a full run and 5 in a stopped one (case 18); an `atexit` hook registered AFTER `run`
runs first and can end the process with its own rc (case 27). The module's own suite uses its own plain
reporter, never `run`: an outside observer, so a broken `run` cannot grade itself.
"""
from __future__ import annotations

import atexit
import json
import os
import re
import sys
import threading

STOPPED_RC = 5
PROBE_RC = 6
TOKEN = "suite_stop: exit"
RED_PROBE = "suite_stop red probe"


class Stopped(BaseException):
    """Raised by `State.record` once every named case has failed (or at the first record of a stop probe)."""


class Fatal(BaseException):
    """Raised by a FAILED `fatal=` record: it ends the body in both modes."""


class State:
    """One run's record of its cases. `record` is the ONLY thing that prints a failure line.

    Every attribute that tells a stopped run from a full one is named `_stop_*` (build-481 r3 M2): the harness
    routes FULL an edit that SPELLS `_stop_` (`st._stop_wants`), and one that brings in the name it reads through
    (`st.__dict__`, `vars(st)` — build-481 Phase 6). ⚠ Not every read: an edit that re-uses a name already at its
    site that carries one of these is judged stopped (`check-plan-code.stop_routing`, its BOUNDS)."""

    def __init__(self, at=None, probe=None, tail=None):
        self._stop_wants = list(at or [])
        self._stop_left = set(self._stop_wants)
        self._stop_probe = probe
        self.tail = tail
        self.seen: set = set()
        self.ran = 0
        self.passed = 0
        self._stop_fired = False    # the stop was raised
        self._stop_raised = 0       # how many times `Stopped` was raised: a 2nd raise means the body caught the 1st
        self._stop_reached = False  # ...and `Stopped` reached `run`
        self.fatal = None

    def _count(self, name, passed, detail):
        self.ran += 1
        if passed:
            self.passed += 1
        else:
            print(f"  [FAIL] {name}" + ("" if detail is None else f": {detail}"))

    def _refusal(self, name):
        if not isinstance(name, str) or not name or name != name.strip() or "\n" in name or ": got " in name:
            return "unprintable case name"
        if name in self.seen:
            return f"duplicate case name: {name}"
        return None

    def record(self, name, passed, detail=None, fatal=None):
        """Count one case; print `  [FAIL] <name>[: <detail>]` when it failed; stop when the stop says so."""
        if threading.current_thread() is not threading.main_thread():
            self._count("record off the main thread", False, None)
            return
        if self._stop_fired:
            self._stop_raised += 1
            raise Stopped()
        refusal = self._refusal(name)
        if refusal is not None:
            self._count(refusal, False, None)
            return
        self.seen.add(name)
        self._count(name, bool(passed), detail)
        if not passed:
            self._stop_left.discard(name)
            if fatal is not None:
                self.fatal = fatal
        if self._stop_probe == "first" or (self._stop_wants and not self._stop_left):
            self._stop_fired = True
            self._stop_raised += 1
            raise Stopped()
        if not passed and fatal is not None:
            raise Fatal()


def stop_arg(argv):
    """The text after `--suite-stop` in the list GIVEN: None when the flag is absent, "" when it is last."""
    if "--suite-stop" not in argv:
        return None
    i = argv.index("--suite-stop")
    return argv[i + 1] if i + 1 < len(argv) else ""


DECLARATION = re.compile(r"--self-test\s+#\s*(\d+)\s+cases")


def declared_tail(doc):
    """A tail comparing the docstring's `--self-test  # N cases` with the cases that ran: None, 1 ([DRIFT]) or 2."""
    def tail(st):
        m = DECLARATION.search(doc or "")
        if m is None:
            print("suite_stop: no `--self-test  # N cases` declaration in the docstring — CANNOT RUN")
            return 2
        if int(m.group(1)) != st.ran:
            print(f"[DRIFT] the docstring declares {m.group(1)} cases; {st.ran} ran")
            return 1
        return None
    return tail


def _parse(stop):
    """(config, None) or (None, why). `stop=None` is a full run: ({}, None)."""
    if stop is None:
        return {}, None
    if not isinstance(stop, str) or stop == "":
        return None, "empty"
    try:
        obj = json.loads(stop)
    except ValueError:
        return None, "not JSON"
    if not isinstance(obj, dict):
        return None, "not one JSON object"
    unknown = sorted(set(obj) - {"at", "probe", "nonce"})
    if unknown:
        return None, f"unknown member(s) {unknown}"
    nonce = obj.get("nonce")
    if not isinstance(nonce, str) or not nonce:
        return None, "no nonce"
    if ("at" in obj) == ("probe" in obj):
        return None, "exactly one of `at` and `probe`"
    if "probe" in obj:
        if obj["probe"] not in ("first", "red"):
            return None, f"unknown probe {obj['probe']!r}"
        return {"probe": obj["probe"], "nonce": nonce}, None
    at = obj["at"]
    if not isinstance(at, list) or not at or not all(isinstance(n, str) and n for n in at):
        return None, "`at` is not a non-empty list of names"
    return {"at": at, "nonce": nonce}, None


def _collect(body, summary, tail=None, stop=None):
    """The collecting half of `run`: (rc, state, nonce). Registers no hook, so a suite may drive it in-process."""
    import fixture_git
    cfg, err = _parse(stop)
    if err is not None:
        print(f"suite_stop: CANNOT RUN — the stop argument is refused: {err}")
        return 2, State(tail=tail), None
    st = State(cfg.get("at"), cfg.get("probe"), tail)
    if st._stop_probe == "red":
        st._count(RED_PROBE, False, None)
    try:
        if body(st) is not None:
            st._count("suite body returned a value", False, None)
    except Stopped:
        st._stop_reached = True
    except Fatal:
        pass
    except BaseException as e:  # noqa: BLE001 — any other end of the body is a FAILED case, never a pass
        st._count(f"suite body ended early: {type(e).__name__}", False, None)
    # A stop is SWALLOWED when it never reached `run`, or when it reached it only on a LATER raise: the body caught
    # the first one and went on (build-481 r1 L3). Either way code the full run never reaches ran, so rc 2.
    swallowed = st._stop_fired and (not st._stop_reached or st._stop_raised > 1)
    if swallowed:
        print("stop swallowed")
    full = not (swallowed or st._stop_reached or st.fatal == 2)
    not_run = fixture_git.report_not_run() if full else 0
    print(summary.format(passed=st.passed, ran=st.ran, failed=st.ran - st.passed))
    if swallowed:
        rc = 2
    elif st.fatal == 2:
        rc = 2
    elif st._stop_reached:
        rc = PROBE_RC if st._stop_probe == "first" else STOPPED_RC
    else:
        rc = fixture_git.suite_rc(st.passed, st.ran, not_run)
        if st.passed == st.ran and tail is not None:
            said = tail(st)
            if said is None:
                pass
            elif type(said) is int and said in (1, 2):
                rc = said
            else:
                print(f"tail returned {said!r}")
                rc = 2
    return rc, st, cfg.get("nonce")


_HOOK: dict = {"armed": False, "rc": None, "nonce": None}


def _exit_hook():
    if _HOOK["nonce"]:
        print(f"{TOKEN} {_HOOK['rc']} {_HOOK['nonce']}")
    sys.stdout.flush()
    sys.stderr.flush()
    os._exit(_HOOK["rc"])


def _arm(rc, nonce):
    """Register the ONE exit hook. A second `run` in one process arms rc 2 (CANNOT RUN)."""
    if _HOOK["armed"]:
        _HOOK["rc"] = 2
        return
    _HOOK.update(armed=True, rc=rc, nonce=nonce)
    atexit.register(_exit_hook)


def run(body, summary, tail=None, stop=None):
    """Run `body(st)`, print `summary` (`{passed}`, `{ran}`, `{failed}`), arm the exit hook, return the rc."""
    rc, _st, nonce = _collect(body, summary, tail, stop)
    _arm(rc, nonce)
    return rc


# ── the suite ────────────────────────────────────────────────────────────────────────────────────────────
SUM = "\n{passed}/{ran} self-test cases passed"


def _self_test() -> int:
    """The suite, inside `fixture_git.isolated()`: its children inherit an isolated environment (backlog #373)."""
    import fixture_git
    with fixture_git.isolated():
        return _self_test_body()


def _self_test_body() -> int:
    import contextlib
    import io
    import subprocess
    import tempfile
    import types
    from pathlib import Path

    here = Path(__file__).resolve().parent
    cases: list[tuple[str, bool]] = []

    def case(name, got, want):
        ok = got == want
        cases.append((name, ok))
        if not ok:
            print(f"  [FAIL] {name}: got {got!r} want {want!r}")

    # An INDEPENDENT copy of the two readers the harness applies (check-plan-code.py `parse_fail_names`,
    # `summary_total`), as literals here: the module must print what they read, not what it reads itself.
    def fails(out):
        return [l.strip()[7:].rsplit(": got ", 1)[0].strip() for l in out.split("\n")
                if l.strip().startswith("[FAIL] ")]

    def total(out):
        t = None
        for l in out.split("\n"):
            m = re.fullmatch(r"\s*(\d+)/(\d+) self-test cases passed\s*", l)
            if m:
                t = int(m.group(2))
        return t

    def last(out):
        lines = [l for l in out.split("\n") if l.strip()]
        return lines[-1] if lines else None

    def at(*names, nonce="n1"):
        return json.dumps({"at": list(names), "nonce": nonce})

    def drive(body, stop=None, tail=None, summary=SUM):
        """The collecting half, in-process: (rc, stdout, state). A raise is ('raised', <type>)."""
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            try:
                rc, st, _nonce = _collect(body, summary, tail, stop)
            except BaseException as e:  # noqa: BLE001 — the suite reports it as the rc
                return ("raised", type(e).__name__), buf.getvalue(), None
        return rc, buf.getvalue(), st

    def five(reds=(), log=None, extra=None):
        """c1..c5; a name in `reds` fails; each run name is appended to `log`; `extra(name)` runs first."""
        def body(st):
            for n in ("c1", "c2", "c3", "c4", "c5"):
                if extra is not None:
                    extra(n)
                if log is not None:
                    log.append(n)
                st.record(n, n not in reds)
        return body

    def logged(reds, stop=None, tail=None):
        log: list[str] = []
        rc, out, st = drive(five(reds, log), stop=stop, tail=tail)
        return rc, log, out

    with tempfile.TemporaryDirectory() as _td:
        td = Path(_td)

        # 1 ─ no stop argument: nothing stops
        rc, log, out = logged({"c2", "c4"})
        case("1 no stop argument: all five recorded, rc 1, the summary last",
             (rc, log, total(out), last(out)), (1, ["c1", "c2", "c3", "c4", "c5"], 5, "3/5 self-test cases passed"))

        # 2 ─ stops after the named case
        rc, log, out = logged({"c2"}, stop=at("c2"))
        case("2 at c2, c2 red: c3-c5 not run, the summary printed, rc 5",
             (rc, log, total(out)), (STOPPED_RC, ["c1", "c2"], 2))

        # 3 ─ waits for ALL named
        rc, log, out = logged({"c2", "c4"}, stop=at("c2", "c4"))
        case("3 at c2 and c4, both red: stops after c4, never after c2", (rc, log), (STOPPED_RC, ["c1", "c2", "c3", "c4"]))

        # 4 ─ an earlier unnamed red does not stop
        rc, log, out = logged({"c1", "c4"}, stop=at("c4"))
        case("4 at c4, c1 and c4 red: c2 and c3 ran, stops after c4",
             (rc, log, fails(out)), (STOPPED_RC, ["c1", "c2", "c3", "c4"], ["c1", "c4"]))

        # 5 ─ a named case that PASSES never stops
        rc, log, out = logged(set(), stop=at("c2"))
        case("5 at c2, c2 green: a full run, rc 0", (rc, log), (0, ["c1", "c2", "c3", "c4", "c5"]))

        # 6 ─ sticky
        box: dict = {}

        def sticky(st):
            st.record("c1", True)
            try:
                st.record("c2", False)
            except BaseException:  # noqa: BLE001 — the body under test swallows the stop on purpose
                pass
            try:
                st.record("c3", False)
                box["again"] = False
            except Stopped:
                box["again"] = True
        rc, out, st = drive(sticky, stop=at("c2"))
        case("6 sticky: a record after a swallowed stop raises again and counts nothing",
             (box.get("again"), getattr(st, "ran", None), "c3" in fails(out)), (True, 2, False))

        # 7 ─ swallowed stop, with later work
        side = td / "side-7"

        def swallow(st):
            try:
                st.record("c2", False)
            except BaseException:  # noqa: BLE001 — the body under test swallows the stop on purpose
                pass
            side.write_text("later work")
        rc, out, st = drive(swallow, stop=at("c2"))
        case("7 a swallowed stop with later work: rc 2 and 'stop swallowed' (F3)",
             (rc, "stop swallowed" in out, side.exists()), (2, True, True))

        # 7b ─ swallowed stop, then a LATER record whose sticky re-raise reaches `run` (build-481 r1 L3)
        def reraised(st):
            st.record("c1", True)
            try:
                st.record("c2", False)
            except BaseException:  # noqa: BLE001 — the body under test swallows the stop on purpose
                pass
            st.record("c3", True)
        rc, out, st = drive(reraised, stop=at("c2"))
        case("7b a swallowed stop whose LATER record re-raises it to run: rc 2 and 'stop swallowed', never 5 (F3)",
             (rc, "stop swallowed" in out), (2, True))

        # 8 ─ the module prints the failure line
        rc, out, st = drive(lambda st: st.record("a", False, "got 1 want 2"))
        case("8 the module prints the failure line, and parse_fail_names reads the name",
             ("  [FAIL] a: got 1 want 2" in out.split("\n"), fails(out)), (True, ["a"]))

        # 9 ─ a tail can only add red, and is never asked after a failure
        rc_i, _o, _s = drive(five(), tail=lambda st: 1)
        flag: dict = {}

        def flagging(st):
            flag["called"] = True
        rc_ii, _o, _s = drive(five({"c2"}), tail=flagging)
        mark = td / "mark-9"

        def writes(n):
            if n == "c4":
                mark.write_text("x")
        tail_iii = lambda st: None if mark.exists() else 1  # noqa: E731
        rc_full, _o, _s = drive(five({"c2"}, extra=writes), tail=tail_iii)
        mark.unlink(missing_ok=True)
        rc_stop, _o, _s = drive(five({"c2"}, extra=writes), stop=at("c2"), tail=tail_iii)
        case("9 a tail only adds red and is never asked after a failure: (i) green + tail 1, (ii) red + a flagging tail, "
             "(iii) a tail green only because a later case wrote a file, full then stopped",
             (rc_i, rc_ii, flag.get("called", False), rc_full, rc_stop), (1, 1, False, 1, STOPPED_RC))

        # 10 ─ duplicate name
        def dup(st):
            st.record("a", False)
            st.record("a", False)
        rc, out, st = drive(dup)
        case("10 a duplicate name: one [FAIL] a and one [FAIL] duplicate case name: a",
             (fails(out), fails(out).count("a")), (["a", "duplicate case name: a"], 1))

        # 11 ─ the configuration is the argument ONLY
        saved_argv = sys.argv[:]
        os.environ["PLAN_CODE_STOP_AT"] = "c2"
        sys.argv = [saved_argv[0], "--self-test", "--suite-stop", at("c2")]
        try:
            rc_env, log_env, _o = logged({"c2", "c4"})
        finally:
            sys.argv = saved_argv
            os.environ.pop("PLAN_CODE_STOP_AT", None)
        rc_a, log_a, _o = logged({"c2", "c4"}, stop=at("c2"))
        rc_b, log_b, _o = logged({"c2", "c4"}, stop=at("c4"))
        reads = []
        tree = __import__("ast").parse(Path(__file__).read_text())
        _ast = __import__("ast")
        skip = set()
        for node in tree.body:
            if isinstance(node, _ast.FunctionDef) and node.name.startswith("_self_test"):
                skip.update(id(n) for n in _ast.walk(node))
            if isinstance(node, _ast.If) and "__main__" in _ast.unparse(node.test):
                skip.update(id(n) for n in _ast.walk(node))
        for n in _ast.walk(tree):
            if id(n) in skip:
                continue
            if isinstance(n, _ast.Attribute) and isinstance(n.value, _ast.Name) and (
                    (n.value.id == "sys" and n.attr == "argv")
                    or (n.value.id == "os" and n.attr in ("environ", "environb", "getenv"))):
                reads.append(f"{n.value.id}.{n.attr}")
        case("11 the configuration is the argument only: (i) stop=None with the variable set and the flag in sys.argv "
             "is a full run; (ii) two runs in one process each honour their own list; (iii) no read of os.environ or "
             "sys.argv in the module",
             (rc_env, log_env, rc_a, log_a, rc_b, log_b, reads),
             (1, ["c1", "c2", "c3", "c4", "c5"], STOPPED_RC, ["c1", "c2"], STOPPED_RC, ["c1", "c2", "c3", "c4"], []))

        # 12 ─ malformed stop argument
        bad = ["notjson", json.dumps({"at": [], "nonce": "n"}), json.dumps({"at": [1], "nonce": "n"}),
               json.dumps({"probe": "maybe", "nonce": "n"}), json.dumps({"at": ["c2"], "probe": "first", "nonce": "n"}),
               json.dumps({"at": ["c2"]}), json.dumps({"at": ["c2"], "nonce": "n", "extra": 1}), ""]
        case("12 a malformed stop argument is rc 2, each, never a silent full run",
             [drive(five({"c2"}), stop=s)[0] for s in bad], [2] * len(bad))

        # 13 ─ the stop probe
        first = json.dumps({"probe": "first", "nonce": "n1"})
        rc_g, log_g, out_g = logged(set(), stop=first)
        rc_r, log_r, out_r = logged({"c1"}, stop=first)
        case("13 the stop probe stops after the first record, green or red, prints the summary, rc 6",
             (rc_g, log_g, total(out_g), rc_r, log_r, total(out_r)), (PROBE_RC, ["c1"], 1, PROBE_RC, ["c1"], 1))

        # 14 ─ the red probe
        def three(st):
            for n in ("c1", "c2", "c3"):
                st.record(n, True)
        rc, out, st = drive(three, stop=json.dumps({"probe": "red", "nonce": "n1"}))
        case("14 the red probe: all 3 run, [FAIL] suite_stop red probe once, rc 1",
             (rc, getattr(st, "ran", None), fails(out)), (1, 4, [RED_PROBE]))

        # 15 ─ not on the main thread
        def threaded(errs):
            def body(st):
                def worker():
                    try:
                        st.record("t", False)
                    except BaseException as e:  # noqa: BLE001 — the case reports what the thread saw
                        errs.append(type(e).__name__)
                th = threading.Thread(target=worker)
                th.start()
                th.join()
                st.record("c1", True)
            return body
        e_full: list = []
        e_stop: list = []
        _r, out_full, _s = drive(threaded(e_full))
        _r, out_stop, _s = drive(threaded(e_stop), stop=at("t"))
        case("15 a record off the main thread is a failed case of its own, and no stop is raised in that thread",
             (fails(out_full), e_full, fails(out_stop), e_stop),
             (["record off the main thread"], [], ["record off the main thread"], []))

        # 16 ─ a stopped run prints a parseable summary LAST
        rc, log, out = logged({"c2"}, stop=at("c2"))
        case("16 a stopped run prints a parseable summary last, its total the cases that ran",
             (total(out), last(out)), (2, "1/2 self-test cases passed"))

        # 17 ─ a later case ends the body
        def ends(n):
            if n == "c4":
                raise SystemExit(0)
        rc_f, out_f, _s = drive(five({"c2"}, extra=ends))
        rc_s, out_s, _s = drive(five({"c2"}, extra=ends), stop=at("c2"))
        case("17 a later case raising SystemExit(0): full rc 1 with 'suite body ended early: SystemExit'; stopped rc 5",
             (rc_f, "suite body ended early: SystemExit" in fails(out_f), "c2" in fails(out_f), rc_s),
             (1, True, True, STOPPED_RC))

        # 19 ─ the body returns a value (18 is with the children below)
        rc, out, st = drive(lambda st: 1)
        case("19 a body that returns a value is the failed case 'suite body returned a value', rc 1",
             (rc, fails(out)), (1, ["suite body returned a value"]))

        # 20 ─ an unprintable name
        def names(st):
            for n in ("a ", "a\nb", "x: got y"):
                st.record(n, True)
        _r, out_f, _s = drive(names)
        _r, out_s, _s = drive(names, stop=at("zz"))
        case("20 a name with a trailing space, a newline or ': got ' is the failed case 'unprintable case name', both modes",
             (fails(out_f), fails(out_s)), (["unprintable case name"] * 3, ["unprintable case name"] * 3))

        # 24 ─ a tail can say CANNOT RUN (21-23 are with the children below)
        rc_2, _o, _s = drive(five(), tail=lambda st: 2)
        rc_x, out_x, _s = drive(five(), tail=lambda st: "x")
        case("24 a tail returning 2 is rc 2; a tail returning 'x' is rc 2 and prints tail returned 'x'",
             (rc_2, rc_x, "tail returned 'x'" in out_x), (2, 2, True))

        # 25 ─ a fatal record
        def fatal_body(kind, passed, log):
            def body(st):
                for n in ("c1", "c2", "c3"):
                    log.append(n)
                    if n == "c2":
                        st.record(n, passed, fatal=kind)
                    else:
                        st.record(n, True)
            return body
        got25 = []
        for kind, passed in ((2, False), (1, False), (2, True)):
            for stop in (None, at("c2")):
                lg: list = []
                got25.append((drive(fatal_body(kind, passed, lg), stop=stop)[0], lg))
        c12 = ["c1", "c2"]
        c123 = ["c1", "c2", "c3"]
        case("25 a fatal record: (i) fatal=2 failed ends the body, rc 2 both modes; (ii) fatal=1 failed ends it, "
             "full 1 and stopped 5; (iii) fatal=2 passed: the body continues",
             got25, [(2, c12), (2, c12), (1, c12), (STOPPED_RC, c12), (0, c123), (0, c123)])

        # 29 ─ declared_tail reads every declaration form in use
        def dt(doc, ran):
            buf = io.StringIO()
            with contextlib.redirect_stdout(buf):
                try:
                    r = declared_tail(doc)(types.SimpleNamespace(ran=ran))
                except BaseException as e:  # noqa: BLE001 — the case reports the raise
                    r = ("raised", type(e).__name__)
            return r, "[DRIFT]" in buf.getvalue()
        forms = ["    x --self-test  # 3 cases\n", "    x --self-test   # 3 cases, binds only one port\n",
                 "    x --self-test # 3 cases\n"]
        case("29 declared_tail: None for each declaration form at 3; [DRIFT] and 1 at 4; 2 with no declaration",
             ([dt(f, 3) for f in forms], [dt(f, 4) for f in forms], dt("no declaration here", 3)[0]),
             ([(None, False)] * 3, [(1, True)] * 3, 2))

        # 30 ─ stop_arg reads only the list it is given
        saved_argv = sys.argv[:]
        sys.argv = [saved_argv[0], "--self-test", "--suite-stop", "Y"]
        try:
            def sa(argv):
                try:
                    return stop_arg(argv)
                except BaseException as e:  # noqa: BLE001 — the case reports the raise
                    return ("raised", type(e).__name__)
            got30 = [sa(["--self-test"]), sa(["--self-test", "--suite-stop", "X"]), sa(["--self-test", "--suite-stop"]),
                     sa(["--self-test"])]
        finally:
            sys.argv = saved_argv
        case("30 stop_arg reads only the list it is given: absent None, 'X', last '', and None while sys.argv holds it",
             got30, [None, "X", "", None])

        # ── the children: cases that assert a PROCESS rc or the token (18, 21-23, 26-28) ────────────────────
        child = td / "child.py"
        child.write_text(
            "import contextlib, os, shutil, sys\n"
            f"sys.path.insert(0, {str(here)!r})\n"
            "import suite_stop\n"
            "MODE = sys.argv[1]\n"
            "STOP = None if sys.argv[2] == '-' else sys.argv[2]\n"
            "def body(st):\n"
            "    for n in ('c1', 'c2', 'c3', 'c4', 'c5'):\n"
            "        print('ran', n)\n"
            "        if n == 'c4' and MODE == 'exit0':\n"
            "            os._exit(0)\n"
            "        st.record(n, n != 'c2')\n"
            "@contextlib.contextmanager\n"
            "def scratch(d):\n"
            "    os.makedirs(d)\n"
            "    try:\n"
            "        yield\n"
            "    finally:\n"
            "        shutil.rmtree(d)\n"
            "def main():\n"
            "    if MODE == 'cm':\n"
            "        with scratch(sys.argv[3]):\n"
            "            return suite_stop.run(body, '\\n{passed}/{ran} self-test cases passed', stop=STOP)\n"
            "    rc = suite_stop.run(body, '\\n{passed}/{ran} self-test cases passed', stop=STOP)\n"
            "    if MODE == 'ret0':\n"
            "        return 0\n"
            "    if MODE == 'raise':\n"
            "        raise RuntimeError('the wrapper raised')\n"
            "    if MODE == 'exit7':\n"
            "        sys.exit(7)\n"
            "    if MODE == 'late_hook':\n"
            "        import atexit\n"
            "        atexit.register(os._exit, 0)\n"
            "    return rc\n"
            "sys.exit(main())\n")

        def kid(mode, stop=None, *more):
            p = subprocess.run([sys.executable, str(child), mode, stop or "-", *more], capture_output=True, text=True,
                               timeout=60, stdin=subprocess.DEVNULL)
            return p.returncode, p.stdout

        # 18 ─ ⚠ the documented difference: a later case ends the PROCESS
        case("18 ⚠ documented difference: a later case calling os._exit(0): full rc 0, stopped rc 5",
             (kid("exit0")[0], kid("exit0", at("c2"))[0]), (0, STOPPED_RC))

        # 21 ─ the module's rc is the process's rc
        case("21 the module's rc is the process's rc, whatever the wrapper does after run: full 1, stopped 5",
             [kid(m, s)[0] for s in (None, at("c2")) for m in ("ret0", "raise", "exit7")], [1, 1, 1, 5, 5, 5])

        # 22 / 23 ─ the exit token, and the hook flushes
        rc_s, out_s = kid("plain", at("c2", nonce="n1"))
        rc_f, out_f = kid("plain")
        case("22 the exit token: a stopped child's last stdout line is 'suite_stop: exit 5 n1'; a full child prints none",
             (last(out_s), any(l.startswith(TOKEN) for l in out_f.split("\n"))), ("suite_stop: exit 5 n1", False))
        case("23 the hook flushes: with stdout a pipe, the summary and the token are both captured",
             ("1/2 self-test cases passed" in out_s.split("\n"), "suite_stop: exit 5 n1" in out_s.split("\n")),
             (True, True))

        # 26 ─ the block closes before the hook
        gone = td / "block-26"
        rc26, _o = kid("cm", at("c2"), str(gone))
        case("26 the block closes before the hook: rc 5 and the directory is gone", (rc26, gone.exists()),
             (STOPPED_RC, False))

        # 27 ─ ⚠ the documented difference: a later hook
        case("27 ⚠ documented difference: a hook registered after run calling os._exit(0) wins, rc 0",
             kid("late_hook")[0], 0)

        # 28 ─ the stop works inside the REAL isolated(), end to end
        real = td / "real.py"
        real.write_text(
            "import sys\n"
            f"sys.path.insert(0, {str(here)!r})\n"
            "import suite_stop\n"
            "def body(st):\n"
            "    for n in ('c1', 'c2', 'c3', 'c4', 'c5'):\n"
            "        print('ran', n)\n"
            "        st.record(n, n != 'c2')\n"
            "def _self_test(stop=None):\n"
            "    import fixture_git\n"
            "    with fixture_git.isolated():\n"
            "        return suite_stop.run(lambda st: body(st), '\\n{passed}/{ran} self-test cases passed', stop=stop)\n"
            "if __name__ == '__main__':\n"
            "    sys.exit(_self_test(suite_stop.stop_arg(sys.argv[1:])) if '--self-test' in sys.argv else 0)\n")

        def real_run(*args):
            p = subprocess.run([sys.executable, str(real), "--self-test", *args], capture_output=True, text=True,
                               timeout=60, stdin=subprocess.DEVNULL)
            return p.returncode, "ran c3" in p.stdout.split("\n"), last(p.stdout), \
                any(l.startswith(TOKEN) for l in p.stdout.split("\n"))
        case("28 the stop works inside the real isolated(): with the flag rc 5, c3 not run, the token last; "
             "without it a full run, rc 1, no token",
             (real_run("--suite-stop", at("c2", nonce="n1")), real_run()),
             ((STOPPED_RC, False, "suite_stop: exit 5 n1", True), (1, True, "4/5 self-test cases passed", False)))

    failures = sum(1 for _, ok in cases if not ok)
    print(f"\n{len(cases) - failures}/{len(cases)} self-test cases passed")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(_self_test() if "--self-test" in sys.argv else 0)
