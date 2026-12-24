#!/usr/bin/env python3
"""A registered gate's owner stop cannot fire without an open ask whose FILE NAME carries its slug (backlog #998).

    python3 scripts/check-owner-stop.py              # every registered stop, over this repository
    python3 scripts/check-owner-stop.py --root DIR   # another tree: its stop scripts and its docs/asks/
    python3 scripts/check-owner-stop.py --self-test  # 26 cases

WHY THIS EXISTS. `ci.yml` turns `check-inventory.py`'s rc 3 (the marketplace D1 checkpoint: a stop for the owner) into
a warning, so the stop fired in CI for days while nothing asked the owner anything. A stop nobody is asked about is a
stop nobody can clear. This guard is what fails.

WHAT IT CHECKS, AND NO MORE: that an open ask with the stop's slug in its FILE NAME exists. Not that the ask is about the
stop, and not that its date is a real day: a file so named asking about something else passes.

HOW. Each entry of `STOPS` is a script and the name of its declaration, a dict: `rc` (the exit code that IS the stop),
`step` (what the owner must do) and `ask` (a slug). The guard reads the declaration from the script's source, a literal
assigned once at the top level, so the script executes only when it is run, with `--root`, inside STOP_TIMEOUT_S.
When the script exits that `rc`, the guard requires an OPEN ask named `docs/asks/<YYYY-MM-DD>-<ask>.md`, or
`<YYYY-MM-DD>-<ask>-<n>.md` with `<n>` digits only (a second ask on the day of an answered one). The asks are read
only through `check-ask-store.py`, and only when some stop fired. A stop with no open ask has its script's own output
printed under the verdict (`  | ` lines), quoted and never parsed: the gate says why it stopped, this guard does not.
Quoted output is cut to QUOTE_LINES lines of QUOTE_CHARS characters, says how much was cut, and is escaped where it
would not print.

Exit codes: 0 no stop fired, or every fired stop has an open ask by that name; 1 a stop fired with none; 2 CANNOT RUN,
treat as NOT RUN (no stop registered, a declaration that cannot be read, a slug an earlier stop declares, a stop script
that itself failed, or was still running, or had left a process running on its output, after STOP_TIMEOUT_S, or any
problem in the ask store while a stop fired: the unreadable file may be the ask). 2 outranks 1; every stop's line is
printed, unless the guard itself breaks (INTERNAL ERROR, also 2).

BOUNDS. It knows the stops in `STOPS` and no others: a new gate that stops for the owner and is not registered is
invisible to it, and it does not scan `ci.yml`. It reads the working directory, so an untracked ask satisfies it locally
and not in CI. An ask answered before the gate's own record holds the answer is red in between; that is intended. So is
a stop that fires again after its answer; the guard cannot tell the two apart, and the line says so. A stop script that
runs out of time is killed; a process it started itself is not. The declaration is judged as the source spells it: a
script that changes it as it runs, by setting a key for example, is not noticed.
"""
from __future__ import annotations

import ast
import importlib.util
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

# (script path relative to --root, the name of its declaration)
STOPS = (("scripts/check-inventory.py", "OWNER_STOP"),)

# How long one stop script may run. Today's one takes under a second, so 60 s is slack for a loaded machine; and it is far
# under the CI job's 30 minutes, whose own expiry would cancel the job and name no stop.
STOP_TIMEOUT_S = 60

# How much of a stop script's output is quoted: its last lines, where a gate gives its verdict. check-inventory's stop
# prints three; one of them lists row ids.
QUOTE_LINES = 40
QUOTE_CHARS = 2000

NOT_RUN = "treat this as NOT RUN"
_SLUG = re.compile(r"[a-z0-9]+(-[a-z0-9]+)*")
_NUMERIC_TAIL = re.compile(r".*-[0-9]+")


class CannotRun(Exception):
    """An input this guard judges by could not be read: rc 2, never a pass and never "no ask"."""


def ask_fits(stem: str, slug: str) -> bool:
    """True when the ask `stem` is `<YYYY-MM-DD>-<slug>` or `<YYYY-MM-DD>-<slug>-<n>`, `<n>` digits only. PURE.
    `declaration_problem` refuses a slug ending in `-<digits>`, so no stem fits two DIFFERENT
    registered slugs; `_check` refuses the same slug twice."""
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
        return 0, (f"the owner stop {stop['step']} fired and an open ask carries its slug in its file name: "
                   f"docs/asks/{fitting[-1]}.md")
    # `max` is by name, so from the tenth ask of one day on it names `-9`; the exit code does not depend on it.
    was = [s for s in answered_stems if ask_fits(s, stop["ask"])]
    if was:
        return 1, (f"the owner stop {stop['step']} fired and its ask docs/asks/{max(was)}.md IS answered, but the gate "
                   "still stops. This guard cannot tell which of two things happened; the gate's own output, below, may "
                   "say. Either that answer was never recorded where the gate reads it: record it, exactly as answered. "
                   "Or what it was given over has changed since: the owner has not answered THIS stop, so ask again in "
                   f"a NEW ask, docs/asks/<YYYY-MM-DD>-{stop['ask']}.md (or <YYYY-MM-DD>-{stop['ask']}-2.md, then -3, "
                   "when that day's name is taken), and never edit the gate's record to fit the old answer")
    return 1, (f"the owner stop {stop['step']} fired and no open ask carries its slug in its file name: write "
               f"docs/asks/<YYYY-MM-DD>-{stop['ask']}.md with /needs-you")


def quoted(said: list[str]) -> list[str]:
    """The last QUOTE_LINES of `said`, each cut to QUOTE_CHARS and escaped where it would not print. PURE."""
    cut = len(said) - QUOTE_LINES
    out = [f"({cut} earlier lines not shown)"] if cut > 0 else []
    for line in said[-QUOTE_LINES:]:
        more = f" ({len(line) - QUOTE_CHARS} more characters not shown)" if len(line) > QUOTE_CHARS else ""
        out.append("".join(c if c.isprintable() else c.encode("unicode_escape").decode()
                           for c in line[:QUOTE_CHARS]) + more)
    return out


def read_declaration(script: Path, name: str) -> dict:
    """The declaration `name` in `script`'s source, which is parsed and never executed."""
    try:
        tree = ast.parse(script.read_bytes())
        bound = [n for n in ast.walk(tree) if isinstance(n, ast.Name) and n.id == name and not isinstance(n.ctx, ast.Load)]
        if not bound:
            raise CannotRun(f"it declares no {name}")
        values = [n.value for n in tree.body if isinstance(n, ast.Assign) and n.targets == bound]
        if not values:
            raise CannotRun(f"it does not assign {name} exactly once, at the top level, as `{name} = <a literal dict>`")
        stop = ast.literal_eval(values[0])
    except CannotRun:
        raise
    except Exception as e:      # noqa: BLE001 — unreadable, not Python, or not a literal: no declaration to judge by
        raise CannotRun(f"its {name} could not be read from its source ({type(e).__name__}: {e})") from e
    why = declaration_problem(stop)
    if why is not None:
        raise CannotRun(f"its {name} {why}")
    return stop


def read_store(root: Path) -> tuple[list[str], list[str], list[str]]:
    """(open stems, answered stems, problems) of `root`'s ask store, through its one reader."""
    spec = importlib.util.spec_from_file_location("check_ask_store", ROOT / "scripts" / "check-ask-store.py")
    store = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(store)
    opened, problems = store.read_asks(root / store.ASKS_REL)
    answered, more = store.read_answered_asks(root / store.ASKS_REL)
    return ([a["stem"] for a in opened], [a["stem"] for a in answered],
            problems + [p for p in more if p not in problems])


def run_stop(root: Path, script: str, timeout_s: float) -> tuple[int, list[str]]:
    """(exit code, output lines) of `script --root <root>`, or CannotRun when it outlives `timeout_s`."""
    try:
        child = subprocess.run([sys.executable, str(root / script), "--root", str(root)], cwd=root,
                               stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=timeout_s)
    except subprocess.TimeoutExpired as e:
        raise CannotRun(f"{timeout_s} s after it was started, it or a process it started was still running, so whether "
                        "its owner stop fired is not known") from e
    return child.returncode, child.stdout.decode("utf-8", "replace").strip().splitlines()


def _check(root: Path, stops: tuple, timeout_s: float) -> int:
    if not stops:
        print(f"CANNOT RUN: no stop is registered in STOPS, so nothing was checked — {NOT_RUN}")
        return 2
    codes = [0]
    store = None
    slugs: dict[str, str] = {}      # ask slug -> the stop that declared it first
    for script, name in stops:
        said: list[str] = []
        try:
            stop = read_declaration(root / script, name)
            if stop["ask"] in slugs:
                raise CannotRun(f"its {name} declares ask {stop['ask']!r}, which {slugs[stop['ask']]} declares too: one "
                                "open ask would satisfy both stops")
            slugs[stop["ask"]] = f"{script} ({name})"
            rc, said = run_stop(root, script, timeout_s)
            fired = rc == stop["rc"]
            if fired and store is None:
                store = read_store(root)
            open_stems, answered_stems, problems = store if fired else ([], [], [])
            code, line = judge(rc, stop, open_stems, answered_stems, problems)
            if code == 2 and not fired:
                line += f". Its last line: {quoted(said)[-1]}" if said else ". It printed nothing"
        except CannotRun as e:
            code, line = 2, f"CANNOT RUN: {e} — {NOT_RUN}"
        codes.append(code)
        print(f"{'ok' if code == 0 else 'FAIL'} — {script}: {line}")
        if code == 1:
            for told in quoted(said):       # the prefix also keeps a `::command::` line from being one to CI
                print(f"  | {told}")
    return max(codes)


def main(argv: list[str], stops: tuple = STOPS, timeout_s: float = STOP_TIMEOUT_S) -> int:
    """`_check`, behind a net: an exception no rule anticipated is rc 2, never Python's own 1, which is this guard's
    code for "no open ask"."""
    if argv == ["--self-test"]:
        sys.exit(_self_test())      # here, so a `__main__` that drops its own `sys.exit` still reds this suite
    for stream in (sys.stdout, sys.stderr):     # a string no encoder accepts is printed escaped, never raised
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(errors="backslashreplace")
    if argv and (len(argv) != 2 or argv[0] != "--root"):
        print("usage: check-owner-stop.py [--root DIR] | --self-test", file=sys.stderr)
        return 2
    root = Path(argv[1]).resolve() if argv else ROOT
    try:
        return _check(root, stops, timeout_s)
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

        def world(rc: int, asks: "dict[str, str | bytes] | None", declared: str = f"OWNER_STOP = {GOOD}",
                  prints: str = "the stop script spoke\nand gave its reason") -> Path:
            """A tree with one stop script, `scripts/stop.py`, that runs `declared`, prints `prints` and exits `rc`, or 99
            unless it was run in this tree with `--root <this tree>`; and a `docs/asks/` holding `.gitkeep` and `asks`,
            or none at all for None."""
            root = (Path(tmp) / f"w{len(made)}").resolve()
            made.append(root)
            (root / "scripts").mkdir(parents=True)
            (root / "scripts" / "stop.py").write_text(
                f"import os, subprocess, sys, time\n{declared}\nif __name__ == '__main__':\n"
                f"    print({prints!r}, flush=True)\n"
                f"    sys.exit({rc} if (sys.argv[1:], os.getcwd()) == (['--root', {str(root)!r}], {str(root)!r}) else 99)\n")
            if asks is not None:
                (root / "docs" / "asks").mkdir(parents=True)
                (root / "docs" / "asks" / ".gitkeep").write_text("")
                for name, text in asks.items():
                    add(root, name, text)
            return root

        def add(root: Path, name: str, text: "str | bytes") -> None:
            (root / "docs" / "asks" / name).write_bytes(text if isinstance(text, bytes) else text.encode())

        def quiet(argv: list[str], stops: tuple = ONE, timeout_s: float = STOP_TIMEOUT_S) -> tuple[int, str]:
            buf = io.StringIO()
            with contextlib.redirect_stdout(buf), contextlib.redirect_stderr(buf):
                rc = main(argv, stops, timeout_s)
            return rc, buf.getvalue()

        def run(root: Path, stops: tuple = ONE) -> tuple[int, str]:
            return quiet(["--root", str(root)], stops)

        def rc_and(root: Path, *says: str) -> tuple:
            rc, out = run(root)
            return (rc, *(s in out for s in says))

        def acceptance() -> tuple:
            root = world(7, {})
            before = rc_and(root, "FAIL — scripts/stop.py", "H9", WANTED)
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
        case("an ANSWERED ask is not open: exit 1, naming the LATEST answered ask and BOTH causes, claiming neither",
             lambda: rc_and(world(7, {f"2026-12-22-{SLUG}.md": ANSWERED, f"2026-12-22-{SLUG}-2.md": ANSWERED}),
                            f"docs/asks/2026-12-22-{SLUG}-2.md IS answered", "the gate still stops",
                            "cannot tell which", "was never recorded where the gate reads it",
                            "has changed since", "never edit the gate's record to fit"), (1, *[True] * 6))
        case("a second ask on one day: the answered line names a free file name, and the guard accepts that name",
             lambda: (rc_and(world(7, {f"2026-12-22-{SLUG}.md": ANSWERED}),
                             f"{WANTED} (or <YYYY-MM-DD>-{SLUG}-2.md, then -3, when that day's name is taken)"),
                      rc_and(world(7, {f"2026-12-22-{SLUG}.md": ANSWERED, f"2026-12-22-{SLUG}-2.md": ANSWERED,
                                       f"2026-12-22-{SLUG}-3.md": OPEN}), f"file name: docs/asks/2026-12-22-{SLUG}-3.md")),
             ((1, True), (0, True)))
        case("a stop with no open ask prints every line its script printed under the verdict; a satisfied one does not",
             lambda: [[line for line in run(world(7, asks))[1].splitlines() if line.startswith("  | ")]
                      for asks in ({}, {f"2026-12-22-{SLUG}.md": ANSWERED}, {f"2026-12-22-{SLUG}.md": OPEN})],
             [["  | the stop script spoke", "  | and gave its reason"]] * 2 + [[]])
        case("quoted output is bounded and escaped, the last line under a rc 2 too, and says how much was cut",
             lambda: ([line for line in run(world(7, {}, prints="gone\ngone\na\x1b[2K\0b" + "\nz" * QUOTE_LINES))[1]
                       .splitlines() if line.startswith("  | ")][:3],
                      quoted(["gone", "a\x1b[2K\0b"] + ["z"] * (QUOTE_LINES - 1))[:3], quoted(["z"] * QUOTE_LINES)[0],
                      quoted(["y" * QUOTE_CHARS]) == ["y" * QUOTE_CHARS],
                      rc_and(world(8, {}, prints="y" * (QUOTE_CHARS + 7)),
                             "Its last line: " + "y" * QUOTE_CHARS + " (7 more characters not shown)\n")),
             (["  | (3 earlier lines not shown)", "  | z", "  | z"],
              ["(1 earlier lines not shown)", "a\\x1b[2K\\x00b", "z"], "z", True, (2, True)))
        case("a stop that did not fire exits 0 with a fitting ask, with none, and with docs/asks/ missing",
             lambda: [rc_and(world(0, asks), "did not fire") for asks in ({f"2026-12-22-{SLUG}.md": OPEN}, {}, None)],
             [(0, True)] * 3)
        case("a stop script that exits 1, 2 or any code not its own is NOT RUN, quoting its last line, open ask or not",
             lambda: [rc_and(world(rc, {f"2026-12-22-{SLUG}.md": OPEN}), NOT_RUN, "Its last line: and gave its reason")
                      for rc in (1, 2, 8)], [(2, True, True)] * 3)
        case("an unreadable ask store while the stop fired is NOT RUN, never `no ask`",
             lambda: [rc_and(world(7, asks), NOT_RUN, "slug in its file name") for asks in (
                 None, {f"2026-12-22-{SLUG}.md": b"# Which \xff bar?\n"}, {f"{SLUG}.md": OPEN},
                 {f"2026-12-22-{SLUG}.md": OPEN, "Not An Ask.md": OPEN})], [(2, True, False)] * 4)
        case("a script that is absent, is not Python, or declares no such name is NOT RUN",
             lambda: [rc_and(root, NOT_RUN) for root in (
                 (lambda r: ((r / "scripts" / "stop.py").unlink(), r)[1])(world(7, {})),
                 world(7, {}, "this is not python"), world(7, {}, f"OTHER = {GOOD}"))], [(2, True)] * 3)
        case("the declaration is read from the source: a script that would exit, or fail an import, is never run for it",
             lambda: [read_declaration(world(7, {}, f"OWNER_STOP = {GOOD}\n{then}") / "scripts" / "stop.py", "OWNER_STOP")
                      for then in ("raise SystemExit(9)", "import no_such_module_here")], [STOP] * 2)
        case("a declaration that is no literal, or a name bound twice or not at the top level, is NOT RUN",
             lambda: [rc_and(world(7, {}, d), NOT_RUN, "INTERNAL ERROR") for d in (
                 "OWNER_STOP = dict(rc=7, step='H9', ask='pick-a-bar')", f"OWNER_STOP = {GOOD}\nOWNER_STOP = {GOOD}",
                 f"OWNER_STOP = {GOOD}\nif True:\n    OWNER_STOP = {GOOD}", f"if True:\n    OWNER_STOP = {GOOD}")],
             [(2, True, False)] * 4)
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

        def outranks(names: tuple) -> tuple:
            rc, out = run(world(7, {}), tuple(("scripts/stop.py", n) for n in names))
            return rc, WANTED in out, "declares no ABSENT" in out
        case("2 outranks 1 in EITHER order: a stop with no ask and an unreadable declaration exit 2, both lines printed",
             lambda: [outranks(("OWNER_STOP", "ABSENT")), outranks(("ABSENT", "OWNER_STOP"))], [(2, True, True)] * 2)

        def shared(other: str) -> tuple:
            """Two stops of one script, both fired, the first's ask open; `other` is the second's slug."""
            root = world(7, {f"2026-12-22-{SLUG}.md": OPEN},
                         f"OWNER_STOP = {GOOD}\nTWIN = {{'rc': 7, 'step': 'H10', 'ask': {other!r}}}")
            rc, out = run(root, (("scripts/stop.py", "OWNER_STOP"), ("scripts/stop.py", "TWIN")))
            return rc, f"declares ask '{SLUG}'" in out and NOT_RUN in out
        case("two registered stops with one slug are NOT RUN, though its ask is open; with two slugs each is judged",
             lambda: (shared(SLUG), shared("another-bar")), ((2, True), (1, False)))
        case("an empty table of stops is NOT RUN, never a silent 0",
             lambda: (lambda r: (r[0], NOT_RUN in r[1], "INTERNAL ERROR" in r[1]))(run(world(7, {}), ())),
             (2, True, False))
        # Independent literals, never built from STOPS or OWNER_STOP: this is what notices the registration going away.
        case("the SHIPPED table registers check-inventory's owner stop, its declaration reads, and main defaults to it",
             lambda: (("scripts/check-inventory.py", "OWNER_STOP") in STOPS,
                      read_declaration(ROOT / "scripts" / "check-inventory.py", "OWNER_STOP"),
                      read_declaration(world(7, {}, f"OTHER = {GOOD}") / "scripts" / "stop.py", "OTHER"),
                      main.__defaults__ == (STOPS, STOP_TIMEOUT_S), 0 < STOP_TIMEOUT_S <= 270),
             (True, {"rc": 3, "step": "H4", "ask": "marketplace-d1-checkpoint"}, STOP, True, True))

        def slow(then: str) -> tuple:
            """A stop script that runs `then` as it loads, past a small bound, its ask open: waited for, it would exit 7
            and so pass."""
            root = world(7, {f"2026-12-22-{SLUG}.md": OPEN}, f"OWNER_STOP = {GOOD}\n{then}")
            rc, out = quiet(["--root", str(root)], ONE, 0.5)
            return (rc, "scripts/stop.py: CANNOT RUN: 0.5 s after it was started, it or a process it started was still "
                        "running" in out, "INTERNAL ERROR" in out)
        case("a stop script not done within the bound, or a child holding its output, is NOT RUN, naming script and bound",
             lambda: [slow("time.sleep(6)"), slow("subprocess.Popen(['sleep', '6'])")], [(2, True, False)] * 2)

        def as_a_process() -> int:
            """This file run as CI runs it, its SHIPPED table over a tree whose check-inventory.py stops with no ask."""
            root = world(3, {}, "OWNER_STOP = {'rc': 3, 'step': 'H4', 'ask': 'marketplace-d1-checkpoint'}")
            (root / "scripts" / "stop.py").rename(root / "scripts" / "check-inventory.py")
            return subprocess.run([sys.executable, str(Path(__file__).resolve()), "--root", str(root)],
                                  stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=60).returncode
        case("run as a process, the guard's exit code is its verdict", as_a_process, 1)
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
