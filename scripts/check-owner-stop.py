#!/usr/bin/env python3
"""A gate that stops for the owner cannot fire without an OPEN ask (backlog #998).

    python3 scripts/check-owner-stop.py              # every registered stop, over this repository
    python3 scripts/check-owner-stop.py --root DIR   # another tree: its stop scripts and its docs/asks/
    python3 scripts/check-owner-stop.py --self-test  # 16 cases

WHY THIS EXISTS. `ci.yml` turns `check-inventory.py`'s rc 3 (the marketplace D1 checkpoint: a stop for the owner) into
a warning, so the stop fired in CI for days while nothing asked the owner anything. A stop nobody is asked about is a
stop nobody can clear. This guard is what fails.

HOW. Each entry of `STOPS` is a script and the name of its declaration, a dict: `rc` (the exit code that IS the stop),
`step` (what the owner must do) and `ask` (a slug). The guard imports the declaration, runs the script with `--root`,
and, when the script exits that `rc`, requires an OPEN ask named `docs/asks/<YYYY-MM-DD>-<ask>.md`, or
`<YYYY-MM-DD>-<ask>-<n>.md` with `<n>` digits only (a second ask on the day of an answered one). The asks are read
only through `check-ask-store.py`, and only when some stop fired.

Exit codes: 0 no stop fired, or every fired stop has an open ask; 1 a stop fired with no open ask; 2 CANNOT RUN, treat
as NOT RUN (a declaration that cannot be read, a stop script that itself failed, or any problem in the ask store while
a stop fired: the unreadable file may be the ask). 2 outranks 1; every stop's line is printed.

BOUNDS. It knows the stops in `STOPS` and no others: a new gate that stops for the owner and is not registered is
invisible to it, and it does not scan `ci.yml`. It reads an ask's NAME, not whether its text is about the stop. It
reads the working directory, so an untracked ask satisfies it locally and not in CI. An ask answered before the gate's
own record holds the answer is red in between; that is intended, and the line says so.
"""
from __future__ import annotations

import importlib.util
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

# (script path relative to --root, the name of its declaration)
STOPS = (("scripts/check-inventory.py", "OWNER_STOP"),)

NOT_RUN = "treat this as NOT RUN"
_SLUG = re.compile(r"[a-z0-9]+(-[a-z0-9]+)*")
_NUMERIC_TAIL = re.compile(r".*-[0-9]+")


class CannotRun(Exception):
    """An input this guard judges by could not be read: rc 2, never a pass and never "no ask"."""


def ask_fits(stem: str, slug: str) -> bool:
    """True when the ask `stem` is `<YYYY-MM-DD>-<slug>` or `<YYYY-MM-DD>-<slug>-<n>`, `<n>` digits only. PURE.
    `declaration_problem` refuses a slug ending in `-<digits>`, so no stem fits two registered slugs."""
    return re.fullmatch(rf"[0-9]{{4}}-[0-9]{{2}}-[0-9]{{2}}-{re.escape(slug)}(-[0-9]+)?", stem) is not None


def declaration_problem(stop: object) -> str | None:
    """Why `stop` is not a declaration this guard can judge by, or None. PURE.
    `rc` is 3 or more: 0 is no stop, and 1 and 2 are the codes of a script that failed (Python's own among them)."""
    if not isinstance(stop, dict):
        return f"is not a dict ({type(stop).__name__})"
    missing = [k for k in ("rc", "step", "ask") if k not in stop]
    if missing:
        return f"has no {', '.join(missing)}"
    if type(stop["rc"]) is not int or not 3 <= stop["rc"] <= 255:
        return f"has rc {stop['rc']!r}, not a whole number from 3 to 255"
    if not isinstance(stop["step"], str) or not stop["step"].strip():
        return f"has step {stop['step']!r}, not a name"
    ask = stop["ask"]
    if not isinstance(ask, str) or not _SLUG.fullmatch(ask):
        return f"has ask {ask!r}, not a slug (lowercase letters, digits and single hyphens)"
    if _NUMERIC_TAIL.fullmatch(ask):
        return f"has ask {ask!r}, which ends in -<digits>: that tail is kept for a second ask on one day"
    return None


def judge(rc: int, stop: dict, open_stems: list[str], answered_stems: list[str],
          problems: list[str]) -> tuple[int, str]:
    """This stop's exit code and its one line. PURE. `rc` is what the stop's script exited with."""
    if rc == 0:
        return 0, f"the owner stop {stop['step']} did not fire"
    if rc != stop["rc"]:
        return 2, (f"CANNOT RUN: the script exited {rc}, neither 0 nor its declared stop {stop['rc']}, so whether the "
                   f"owner stop {stop['step']} fired is not known — {NOT_RUN}")
    if problems:
        return 2, (f"CANNOT RUN: the owner stop {stop['step']} fired and the ask store has {len(problems)} problem(s), "
                   f"any of which may be its ask — {NOT_RUN}: {'; '.join(problems)}")
    fitting = [s for s in open_stems if ask_fits(s, stop["ask"])]
    if fitting:
        return 0, f"the owner stop {stop['step']} fired and its ask is open: docs/asks/{fitting[-1]}.md"
    was = [s for s in answered_stems if ask_fits(s, stop["ask"])]
    if was:
        return 1, (f"the owner stop {stop['step']} fired and its ask docs/asks/{was[-1]}.md IS answered, but the gate "
                   "still stops: the answer is not recorded where the gate reads it. Record it there, or open a new "
                   f"ask, docs/asks/<YYYY-MM-DD>-{stop['ask']}.md")
    return 1, (f"the owner stop {stop['step']} fired and no ask for it is open: write "
               f"docs/asks/<YYYY-MM-DD>-{stop['ask']}.md with /needs-you")


def _load(path: Path, name: str):
    """The module at `path`. Anything it raises, an exit included, is CannotRun: a script that cannot be imported has
    no declaration to read."""
    try:
        spec = importlib.util.spec_from_file_location(name, path)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
    except (Exception, SystemExit) as e:
        raise CannotRun(f"{path.name} could not be imported ({type(e).__name__}: {e})") from e
    return module


def read_declaration(script: Path, name: str) -> dict:
    module = _load(script, "owner_stop_" + re.sub(r"\W", "_", script.stem))
    if not hasattr(module, name):
        raise CannotRun(f"it declares no {name}")
    stop = getattr(module, name)
    why = declaration_problem(stop)
    if why is not None:
        raise CannotRun(f"its {name} {why}")
    return stop


def read_store(root: Path) -> tuple[list[str], list[str], list[str]]:
    """(open stems, answered stems, problems) of `root`'s ask store, through its one reader."""
    store = _load(ROOT / "scripts" / "check-ask-store.py", "check_ask_store")
    opened, problems = store.read_asks(root / store.ASKS_REL)
    answered, more = store.read_answered_asks(root / store.ASKS_REL)
    return ([a["stem"] for a in opened], [a["stem"] for a in answered],
            problems + [p for p in more if p not in problems])


def _check(root: Path, stops: tuple) -> int:
    codes = [0]
    store = None
    for script, name in stops:
        try:
            stop = read_declaration(root / script, name)
            child = subprocess.run([sys.executable, str(root / script), "--root", str(root)], cwd=root,
                                   stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
            fired = child.returncode == stop["rc"]
            if fired and store is None:
                store = read_store(root)
            open_stems, answered_stems, problems = store if fired else ([], [], [])
            code, line = judge(child.returncode, stop, open_stems, answered_stems, problems)
            if code == 2 and not fired:
                said = child.stdout.decode("utf-8", "replace").strip().splitlines()
                line += f". Its last line: {said[-1]}" if said else ". It printed nothing"
        except CannotRun as e:
            code, line = 2, f"CANNOT RUN: {e} — {NOT_RUN}"
        codes.append(code)
        print(f"{'ok' if code == 0 else 'FAIL'} — {script}: {line}")
    return max(codes)


def main(argv: list[str], stops: tuple = STOPS) -> int:
    """`_check`, behind a net: an exception no rule anticipated is rc 2, never Python's own 1, which is this guard's
    code for "no open ask"."""
    if argv == ["--self-test"]:
        return _self_test()
    for stream in (sys.stdout, sys.stderr):     # a string no encoder accepts is printed escaped, never raised
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(errors="backslashreplace")
    if argv and (len(argv) != 2 or argv[0] != "--root"):
        print("usage: check-owner-stop.py [--root DIR] | --self-test", file=sys.stderr)
        return 2
    root = Path(argv[1]).resolve() if argv else ROOT
    try:
        return _check(root, stops)
    except Exception as e:      # noqa: BLE001 — the net; rc 2, never success
        print(f"INTERNAL ERROR: check-owner-stop.py raised {type(e).__name__}: {e}; this is a defect in the guard, "
              f"not a verdict on a stop — {NOT_RUN}.")
        return 2


def _self_test() -> int:
    """The suite, inside `fixture_git.isolated()`: every `--self-test` runs isolated (backlog #382)."""
    import fixture_git
    with fixture_git.isolated():
        return _self_test_body()


def _self_test_body() -> int:
    import contextlib
    import io
    import tempfile
    import fixture_git

    ran = passed = 0

    def case(name: str, got, want) -> None:
        nonlocal ran, passed
        ran += 1
        try:
            value = got()
        except (SystemExit, Exception) as e:  # noqa: BLE001 — a raise, an exit included, is this case's failure, never the suite's end
            value = fixture_git.raised(e)
        if value == want:
            passed += 1
            print(f"  ok     {name}")
        else:
            print(f"[FAIL] {name}: got {value!r} want {want!r}")

    SLUG = "pick-a-bar"                                    # the fixture stop's ask
    WANTED = "docs/asks/<YYYY-MM-DD>-pick-a-bar.md"        # an independent literal of the name the guard must print
    GOOD = "{'rc': 7, 'step': 'H9', 'ask': 'pick-a-bar'}"
    STOP = {"rc": 7, "step": "H9", "ask": SLUG}
    OPEN, ANSWERED = "# Which bar?\n\nA or B.\n", "# Which bar?\n\nA or B.\n\n## Answer\n\nA.\n"
    ONE = (("scripts/stop.py", "OWNER_STOP"),)

    with tempfile.TemporaryDirectory(prefix="owner-stop-") as tmp:
        made: list[Path] = []

        def world(rc: int, asks: "dict[str, str | bytes] | None", declared: str = f"OWNER_STOP = {GOOD}") -> Path:
            """A tree with one stop script, `scripts/stop.py`, that exits `rc`, or 99 unless it was run with
            `--root <this tree>`; and a `docs/asks/` holding `.gitkeep` and `asks`, or none at all for None."""
            root = (Path(tmp) / f"w{len(made)}").resolve()
            made.append(root)
            (root / "scripts").mkdir(parents=True)
            (root / "scripts" / "stop.py").write_text(
                f"import sys\n{declared}\nif __name__ == '__main__':\n"
                f"    print('the stop script spoke')\n"
                f"    sys.exit({rc} if sys.argv[1:] == ['--root', {str(root)!r}] else 99)\n")
            if asks is not None:
                (root / "docs" / "asks").mkdir(parents=True)
                (root / "docs" / "asks" / ".gitkeep").write_text("")
                for name, text in asks.items():
                    add(root, name, text)
            return root

        def add(root: Path, name: str, text: "str | bytes") -> None:
            (root / "docs" / "asks" / name).write_bytes(text if isinstance(text, bytes) else text.encode())

        def quiet(argv: list[str], stops: tuple = ONE) -> tuple[int, str]:
            buf = io.StringIO()
            with contextlib.redirect_stdout(buf), contextlib.redirect_stderr(buf):
                rc = main(argv, stops)
            return rc, buf.getvalue()

        def run(root: Path, stops: tuple = ONE) -> tuple[int, str]:
            return quiet(["--root", str(root)], stops)

        def rc_and(root: Path, *says: str) -> tuple:
            rc, out = run(root)
            return (rc, *(s in out for s in says))

        def acceptance() -> tuple:
            root = world(7, {})
            before = rc_and(root, "scripts/stop.py", "H9", WANTED)
            add(root, f"2026-12-22-{SLUG}.md", OPEN)
            return before, rc_and(root, f"docs/asks/2026-12-22-{SLUG}.md")
        case("a fired stop with no open ask exits 1 naming the script, the step and the ask; the open ask makes it 0",
             acceptance, ((1, True, True, True), (0, True)))
        case("an open ask with a numeric tail satisfies the stop, beside the answered ask of the same day",
             lambda: rc_and(world(7, {f"2026-12-22-{SLUG}.md": ANSWERED, f"2026-12-22-{SLUG}-2.md": OPEN}),
                            f"docs/asks/2026-12-22-{SLUG}-2.md"), (0, True))
        case("an open ask whose name is only ADJACENT to the slug does not satisfy the stop",
             lambda: [rc_and(world(7, {f"2026-12-22-{n}.md": OPEN}), WANTED)
                      for n in (f"{SLUG}x", f"x-{SLUG}", "another-thing", f"{SLUG}-b")], [(1, True)] * 4)
        case("an ANSWERED ask is not open: exit 1, saying it IS answered and the gate still stops",
             lambda: rc_and(world(7, {f"2026-12-22-{SLUG}.md": ANSWERED}), f"docs/asks/2026-12-22-{SLUG}.md IS answered",
                            "the gate still stops", "not recorded where the gate reads it"), (1, True, True, True))
        case("a stop that did not fire exits 0 with a fitting ask, with none, and with docs/asks/ missing",
             lambda: [rc_and(world(0, asks), "did not fire") for asks in ({f"2026-12-22-{SLUG}.md": OPEN}, {}, None)],
             [(0, True)] * 3)
        case("a stop script that exits 1, 2 or any code not its own is NOT RUN, quoting its last line, open ask or not",
             lambda: [rc_and(world(rc, {f"2026-12-22-{SLUG}.md": OPEN}), NOT_RUN, "the stop script spoke")
                      for rc in (1, 2, 8)], [(2, True, True)] * 3)
        case("an unreadable ask store while the stop fired is NOT RUN, never `no ask`",
             lambda: [rc_and(world(7, asks), NOT_RUN, "is open", "no ask for it") for asks in (
                 None, {f"2026-12-22-{SLUG}.md": b"# Which \xff bar?\n"}, {f"{SLUG}.md": OPEN},
                 {f"2026-12-22-{SLUG}.md": OPEN, "Not An Ask.md": OPEN})], [(2, True, False, False)] * 4)
        case("a script that is absent, cannot be imported, or declares no such name is NOT RUN",
             lambda: [rc_and(root, NOT_RUN) for root in (
                 (lambda r: ((r / "scripts" / "stop.py").unlink(), r)[1])(world(7, {})),
                 world(7, {}, "raise SystemExit(0)"), world(7, {}, "this is not python"),
                 world(7, {}, f"OTHER = {GOOD}"))], [(2, True)] * 4)
        case("a declaration missing rc, step or ask, or that is no dict, is NOT RUN",
             lambda: [rc_and(world(7, {}, f"OWNER_STOP = {d}"), NOT_RUN, "INTERNAL ERROR") for d in (
                 "{'step': 'H9', 'ask': 'a'}", "{'rc': 7, 'ask': 'a'}", "{'rc': 7, 'step': 'H9'}", "7")],
             [(2, True, False)] * 4)
        case("a declared ask that is not a slug, or that ends in -<digits>, is NOT RUN; the slug of row one is accepted",
             lambda: [declaration_problem({**STOP, "ask": a}) is None
                      for a in ("Pick", "a b", "a--b", "-a", "a-", "", 3, "a-2", "a-b-12", "a2", SLUG)],
             [False] * 9 + [True, True])
        case("a declared rc is 3 to 255: 0, the failure codes 1 and 2, a bool and a string are refused; step is a name",
             lambda: ([declaration_problem({**STOP, "rc": rc}) is None for rc in (0, 1, 2, 256, True, "3", 3, 255)],
                      declaration_problem({**STOP, "step": " "}) is None), ([False] * 6 + [True, True], False))

        def outranks() -> tuple:
            root = world(7, {})
            rc, out = run(root, (("scripts/stop.py", "OWNER_STOP"), ("scripts/stop.py", "ABSENT")))
            return rc, WANTED in out, "declares no ABSENT" in out
        case("2 outranks 1: a stop with no ask, then an unreadable declaration, exits 2 and prints both lines",
             outranks, (2, True, True))
        case("ask_fits is anchored at both ends of the slug and takes a digits-only tail",
             lambda: ([ask_fits("2026-12-22-a", "a"), ask_fits("2026-12-22-a-b", "a-b"),
                       ask_fits("2026-12-22-a-b-2", "a-b"), ask_fits("2026-12-22-a-12", "a")],
                      [ask_fits(s, g) for s, g in (("2026-12-22-ab", "a"), ("2026-12-22-x-a", "a"), ("a", "a"),
                                                   ("2026-12-22-a-b-c", "a-b"), ("2026-12-22-a-b", "a"))]),
             ([True] * 4, [False] * 5))
        case("no ask fits two registered slugs, one a prefix of the other",
             lambda: [(ask_fits(s, "a-b"), ask_fits(s, "a")) for s in ("2026-12-22-a-b", "2026-12-22-a-b-3")],
             [(True, False)] * 2)
        case("an exception no rule anticipated is exit 2 through the net, never Python's own 1",
             lambda: (lambda r: (r[0], "INTERNAL ERROR" in r[1], NOT_RUN in r[1]))(run(world(7, {}), ((7, "X"),))),
             (2, True, True))
        case("an unknown argument and a --root with no directory are exit 2",
             lambda: [quiet(a)[0] for a in (["--rooot", tmp], ["--root"])], [2, 2])

    print(f"\n{passed}/{ran} self-test cases passed")
    return fixture_git.suite_rc(passed, ran, 0)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
