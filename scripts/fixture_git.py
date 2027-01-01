#!/usr/bin/env python3
"""ONE owner for the environment a self-test fixture runs `git` in (backlog #373).

    python3 scripts/fixture_git.py --self-test  # 86 cases

⛔ WHY THIS EXISTS. A fixture that builds a repository under a temp directory and runs `git` with the
caller's environment is not working in that directory when the caller exported `GIT_DIR` (a git hook
does; so does a shell that set it). `git -C <tmp>` and `cwd=<tmp>` do NOT override it. On 2026-09-14
`codex-review.py`'s fixture ran that way and wrote `user.name=t` and a temp `core.hooksPath` into the
LIVE `.git/config`; 355 commits were authored `t <t@example.com>` before anyone looked. Measured
2026-10-27 on master, with `GIT_DIR` exported to a victim repository under `mktemp -d`: four
`--self-test`s committed INTO the victim (`check-reference-namespace`, `page_chrome`, `begin-plan`,
`check-merge-ready` — the last also wrote `diff.external=true` into its config).

THE ENVIRONMENT, which is `check-diff-coverage.py`'s r2/r3 redesign (PR #415) lifted to one place:

  * CONSTRUCTED from an allow-list, never FILTERED from a deny-list. r1 there stripped `GIT_DIR` and
    its neighbours and r2 measured command-scope config (`GIT_CONFIG_COUNT`/`KEY_n`/`VALUE_n`,
    `GIT_CONFIG_PARAMETERS`) still arriving. NO inherited `GIT_*` variable passes.
  * host config OFF: `GIT_CONFIG_GLOBAL=/dev/null` (which also suppresses the XDG file — a `HOME`
    redirect alone does not) and `GIT_CONFIG_NOSYSTEM=1`; `GIT_TERMINAL_PROMPT=0` so nothing waits.
  * built at CALL time from `os.environ` (PR #415 r3: one computed up front let a case pass ambiently).
  * extras are an ALLOW-LIST too (`ALLOWED_EXTRA`: `HOME` and the author/committer identity and date).
    ⟳ r1 Cm4: this was a deny-list of eight names; `GIT_SHALLOW_FILE` and `GIT_EXEC_PATH` got through.

⭐ THE PROCESS, NOT THE CALL (#373 round 1, REDESIGN). Per-call `env=` isolated the fixture's own git
and nothing else: the PRODUCTION readers a self-test drives over its fixture repository inherit
`os.environ`, so a caller's `core.fsmonitor` ran 8, 6 and 182 times inside green suites, and a launch
the guard could not see (`os.system`, a variable argv, a wrapper) inherited everything. `isolated()`
REPLACES `os.environ` in place with `env()` (plus `PROCESS_PASSED`, the interpreter variables a
self-test's own Python children need) for its body and restores it exactly on every exit path, so
every child inherits isolation whatever its launch shape. EVERY dispatched `--self-test` entry (backlog #382) is
`import fixture_git` + `with fixture_git.isolated(): return <body>()` — imported lazily, so a lone copy
of a script (several suites copy one into a sandbox) still imports — and `check-fixture-git-isolation.py`
checks that shape.

WHAT WOULD MAKE THIS FAIL (its falsifier): with the `GIT_DIR`, `GIT_INDEX_FILE`, `GIT_OBJECT_DIRECTORY`,
`GIT_CONFIG_COUNT/KEY_n/VALUE_n` and `GIT_CONFIG_PARAMETERS` families and a hostile `HOME/.gitconfig`
and XDG config planted in `os.environ`, a git launched inside `isolated()` — by list, by `os.system`,
by `shell=True`, or by a reader that passes no `env=` — touches the victim or sees a planted key; or
`os.environ` differs after the block from before it.

⚠ BOUNDS. It isolates git's environment and config only, for the dynamic extent of the block. It does
not stop a fixture naming a real path itself, a thread running beside the block, or a copy of
`os.environ` taken BEFORE the block (the guard refuses module-level and default-argument copies).
`os.environb` IS covered: measured, CPython backs it with the same dict as `os.environ`.
"""

from __future__ import annotations

import contextlib
import os
import shutil
import sys
import tempfile

# The variables a fixture's git may see from the caller. Nothing named GIT_* is here, and nothing is
# added to this list without a reason: each one is a way for the host to reach the fixture.
PASSED_ENV = ("PATH", "HOME", "TMPDIR", "LANG", "LC_ALL", "LC_CTYPE", "USER", "LOGNAME", "SYSTEMROOT")
ISOLATION = {"GIT_CONFIG_GLOBAL": os.devnull, "GIT_CONFIG_NOSYSTEM": "1", "GIT_TERMINAL_PROMPT": "0"}
# The ONLY extras a caller may add. Anything else — a repository locator, a config channel, an exec path —
# is refused, so a new GIT_* variable git grows tomorrow is refused by default.
ALLOWED_EXTRA = ("HOME", "GIT_AUTHOR_NAME", "GIT_AUTHOR_EMAIL", "GIT_AUTHOR_DATE",
                 "GIT_COMMITTER_NAME", "GIT_COMMITTER_EMAIL", "GIT_COMMITTER_DATE")
# isolated() only: what the interpreter of a self-test's OWN Python children needs. Never a git variable.
# `PYTHONDONTWRITEBYTECODE` is a correctness setting of the mutation harness (`check-plan-code.child_env`), and
# `PLAN_CODE_MUTATION_RUN` its marker that a suite runs under it (`check-plan-code.mutation_env`, backlog #407).
PROCESS_PASSED = ("PYTHONDONTWRITEBYTECODE", "PLAN_CODE_MUTATION_RUN", "PYTHONPATH", "PYTHONHASHSEED", "PYTHONUTF8",
                  "PYTHONIOENCODING")


def env(**extra: str) -> dict[str, str]:
    """The environment for ONE fixture git call, read from `os.environ` NOW."""
    bad = sorted(k for k in extra if k not in ALLOWED_EXTRA)
    if bad:
        raise ValueError(f"fixture_git.env refuses {', '.join(bad)}: only {', '.join(ALLOWED_EXTRA)} may be added")
    return {**{k: os.environ[k] for k in PASSED_ENV if k in os.environ}, **ISOLATION, **extra}


def _replace_environ(target: dict[str, str]) -> None:
    for k in [k for k in os.environ if k not in target]:
        del os.environ[k]
    os.environ.update(target)


@contextlib.contextmanager
def isolated(**extra: str):
    """The environment of `_environment(**extra)`, and a raise out of the OUTERMOST block named on stdout.

    ⭐ A RAISE OUTSIDE ANY CASE (backlog #977). Every dispatched `--self-test` entry is
    `with fixture_git.isolated(): return <body>()`, so this block is the one place every suite passes through. A
    raise that escapes the body came from code outside any case (setup between cases): it ended the suite there,
    and before #977 its stdout said nothing — no `[FAIL]`, no summary — while the cases after it silently never
    ran (PR #760: `backlog_status.py` case 3.22). Now the outermost block prints `ended_early(exc)` — one
    `[FAIL] <ENDED_EARLY>` line `check-plan-code.parse_fail_names` reads — and RE-RAISES, so the rc stays non-zero (fail closed: swallowing would make
    `return <body>()` return None, and `sys.exit(None)` is 0).

    ⚠ IT CANNOT RUN THE LATER CASES. Python cannot resume a function after a raise left it; only code that never
    let the raise out can go on. That is `setup(name, thunk, case)`: a fixture built AS a case. Bounds: a raise
    inside a NESTED block is the caller's (a case driving `isolated()` may expect one) and prints nothing; ONLY
    `KeyboardInterrupt` (the person at the terminal) and `GeneratorExit` (a generator yielding inside the block,
    closed by its caller — normal closure, r2 Codex LOW) are exempt, re-raised unreported. Every other `BaseException` is reported (r1 Codex
    HIGH = Claude M1): a `SystemExit` from setup — argparse's `parser.error`, a driven `main` calling `sys.exit` —
    ended the suite as silently as any raise, and a `SystemExit(0)`/`(None)` would even exit 0, so that one is
    re-raised as `SystemExit(1)`. `suite_stop`'s deliberate ends (`Stopped`, `Fatal`) are `BaseException`s too, but
    `suite_stop._collect` catches both (and every other raise) around the body, so none reaches this block — it
    needs no exemption. A suite that prints fewer cases than its docstring declares is
    `check-selftest-counts.py`'s to report; this block does not read the declaration, since the declaration's
    reader would be a load outside the explain-wave-1 subset that ships this file (backlog #977)."""
    with _environment(**extra) as inner, _reports_a_raise():
        yield inner


ENDED_EARLY = "the suite ended early: a raise outside any case"
# ONE depth per PROCESS, not per module object: a script run as `__main__` and its own `import fixture_git` are two
# module objects (fixture_git's own suite is exactly that), and a per-module count made a nested block outermost.
_DEPTH = sys.__dict__.setdefault("_fixture_git_isolated_depth", [0])
# ⚠ BOUNDS (r3 Claude L2, L3), both outside every live suite: (a) `GeneratorExit` is exempt so a generator CLOSED by
# its caller is not a failure, which also lets a plain body that raises `GeneratorExit` itself end with rc 1 and no
# `[FAIL]` line; (b) the depth is per PROCESS, so a generator left SUSPENDED inside `isolated()` keeps it raised and
# the real outermost block then reports nothing (rc still 1). Neither is silent about the exit code.


@contextlib.contextmanager
def _reports_a_raise():
    _DEPTH[0] += 1
    try:
        yield
    except (KeyboardInterrupt, GeneratorExit):
        raise
    except BaseException as exc:  # noqa: BLE001 — a SystemExit from setup ends a suite as silently as any raise
        if _DEPTH[0] == 1:
            print("\n".join(ended_early(exc)), flush=True)
            if isinstance(exc, SystemExit) and (exc.code is None or exc.code == 0):
                raise SystemExit(1) from exc
        raise
    finally:
        _DEPTH[0] -= 1


def ended_early(exc: BaseException) -> list[str]:
    """The lines naming a raise that ended a suite outside any case. PURE but for reading the traceback.

    Where: the statement the suite's BODY was running when the raise left it (a helper it called may sit deeper).
    The body is the DEEPEST `_self_test*`/`self_test*` function below the function holding the `isolated()` block;
    when none is so named (backlog #991: `_run_body`), the function that block called, if it is in the same file;
    else the block's own function (its statement called a library, or raised itself). BOUND: a body not so named
    that sits below a wrapper which IS (`_self_test_guarded` calling `_run_body`) is located at that wrapper's call.
    BOUND (r1 CX-2, CL-5): the function the block called is taken as the body, and a traceback cannot say it is not:
    a decorated body not so named is located in its decorator's wrapper (unless a frame below the block IS so
    named: the deepest of those wins, as above), and cases written inline in the block, at
    the line of the same-file helper that raised.

    ALWAYS ONE LINE, AND IT ALWAYS PRINTS (r1 Codex M2/M3 = Claude L2). An exception whose `__str__` raises is
    named by its type alone, never by a second raise that replaces the report — ANY `BaseException` (r2 Codex
    HIGH): a `__str__` raising `SystemExit(0)` would otherwise replace the report AND exit 0. A `KeyboardInterrupt`
    landing inside the formatting is swallowed too; the raise being reported still propagates, non-zero; a message holding a line break is
    collapsed to one line (each break written `\\n`), so a message line starting `[FAIL] ` cannot forge a second
    case name for `check-plan-code.parse_fail_names` — the reader splits on `\\n`, and a text-mode reader turns a
    bare `\\r` into one, so every break `str.splitlines` knows is collapsed."""
    own = (isolated.__wrapped__.__code__, _reports_a_raise.__wrapped__.__code__)      # the block's two generators
    tb, seen = exc.__traceback__, []                    # (code, line) from the function holding the block, inwards
    while tb is not None:
        if tb.tb_frame.f_code not in own:
            seen.append((tb.tb_frame.f_code, tb.tb_lineno))
        tb = tb.tb_next
    below = [s for s in seen[1:] if s[0].co_name.startswith(("_self_test", "self_test"))][-1:]
    below = below or [s for s in seen[1:2] if s[0].co_filename == seen[0][0].co_filename]
    where = "".join(f" at {os.path.basename(code.co_filename)}:{line} in {code.co_name}" for code, line in below or seen[:1])
    try:
        what = raised(exc)
    except BaseException:  # noqa: BLE001 — formatting must never propagate ANYTHING (r2 Codex HIGH)
        what = f"RAISED {type(exc).__name__} (its message could not be formatted)"
    what = "\\n".join(what.splitlines())
    return [f"  [FAIL] {ENDED_EARLY}: got {what}{where}"]


class SetupFailed(Exception):
    """Raised by any use of a fixture whose `setup` raised — inside the case that uses it."""


class _Unbuilt:
    """What `setup` returns when its thunk raised: comparison, truth, hashing, calling, indexing, iterating, `len`,
    `in` and attribute access raise `SetupFailed`.

    ⚠ BOUND (r3 Claude L1): NOT every use. `is`, `isinstance`, `callable`, `str`/`repr`, and a container holding
    the SAME stand-in on both sides (`(bad,) == (bad,)`, `bad in [bad]` — identity is checked first) answer without
    raising, so a case built only on those can print `ok`. The suite still exits non-zero, because the
    `setup: <name>` case has already failed by name; use the fixture through its real API, not by identity.

    WHY `==`, `!=`, `bool()` and `hash()` RAISE (r2 Codex MEDIUM). Any answer a comparison gives can be the one a
    case wanted: the r1 fold made `==` False and `!=` True, and `case(n, lambda: bad != 1, True)` then PASSED on a
    fixture that was never built. A raise has no such answer. Inside a `got` thunk it fails THAT case by name;
    outside any case (a stand-in returned as `got`, or passed as `want`, compared by a runner outside its `try`)
    it ends the suite with the named `the suite ended early` line `isolated()` prints. Loud, never a false pass."""

    def __init__(self, name: str) -> None:
        object.__setattr__(self, "_name", name)

    def _refuse(self, *_a, **_k):
        raise SetupFailed(f"setup {object.__getattribute__(self, '_name')!r} raised, so this fixture was never built")

    def __getattr__(self, _attr):
        self._refuse()

    __call__ = __iter__ = __getitem__ = __len__ = __contains__ = __bool__ = __hash__ = __eq__ = __ne__ = _refuse


def setup(name: str, thunk, case):
    """Build a fixture AS A CASE (backlog #977): `case(f"setup: {name}", <build>, True)`, then the value built.

    A raise inside `thunk` is the suite runner's to catch, so it is reported as the FAILED case `setup: <name>`
    and the suite goes on; the value returned is then a stand-in whose every use raises `SetupFailed` inside the
    case that uses it, so each later case runs and the ones that need the fixture fail by name. `case` must call
    a callable `got` inside its own `try` (a runner that does not lets the raise out, and `isolated()` names it).
    Each call is one case, passing or failing, so a suite's declared count is the same either way.

    ⛔ USE THE FIXTURE ONLY INSIDE A `got` THUNK (r1 Claude M2): `case(n, lambda: f(fx), 1)`, never
    `case(n, lambda: 1, fx.value)` nor `case(n, f(fx), 1)` — an argument is evaluated at the call site, outside any
    case, so its `SetupFailed` ends the suite there (`isolated()` names it, and every later case is lost). The
    same holds for a stand-in RETURNED as `got`: a runner compares it outside its `try`, and the comparison
    raises — on purpose (r2 Codex MEDIUM): a comparison that answered could answer what a case wanted."""
    built: list = []

    def build() -> bool:
        built.append(thunk())
        return True
    case(f"setup: {name}", build, True)
    return built[0] if built else _Unbuilt(name)


@contextlib.contextmanager
def _environment(**extra: str):
    """Replace `os.environ` with `env(**extra)` (plus `PROCESS_PASSED`) for the block; restore it exactly.

    `HOME` becomes a fresh EMPTY directory unless the caller passes one: a reader that builds its own
    environment from an allow-list keeping `HOME` but not `GIT_CONFIG_GLOBAL` (`check-diff-coverage`'s
    `constructed_env`, r1 XM2) would otherwise read the caller's `~/.gitconfig` inside the block.

    ⭐ THE BLOCK HAS ITS OWN TEMP DIRECTORY, removed on every exit path (backlog #512). `TMPDIR` and
    `tempfile.tempdir` both name a fresh `fixture-tmp-*` directory for the block, so every `mkdtemp`
    a suite makes, in this process or in a child (which inherits `TMPDIR`), lands inside it, and one
    `rmtree` removes them all, after a failed or raising case too. Measured 2026-11-07: 117,247
    entries in the host's `$TMPDIR`, most left by suites that never removed their worlds.
    `tempfile.tempdir` is set as well as `TMPDIR` because Python caches the directory on first use:
    `TMPDIR` alone would redirect the children and not this process. Bound: a process that outlives
    the block, or a path a suite names itself (`/tmp/...`, `dir=`), is not covered.

    ⟳ r1 (Codex R1-F1): both are restored in the OUTERMOST `finally`, to exactly what they were, an
    unset `TMPDIR` and a `None` cache included. The scratch `mkdtemp` itself fills an empty cache, so
    a block refused by `env()` (or a failed `mkdtemp`) must restore too, not only one that reached
    its `yield`."""
    saved = dict(os.environ)
    saved_tempdir = tempfile.tempdir
    try:
        scratch = tempfile.mkdtemp(prefix="fixture-tmp-")
        try:
            home = None if "HOME" in extra else tempfile.mkdtemp(prefix="fixture-home-", dir=scratch)
            inner = {**{k: saved[k] for k in PROCESS_PASSED if k in saved},
                     **env(**extra, **({} if home is None else {"HOME": home})), "TMPDIR": scratch}
            _replace_environ(inner)
            tempfile.tempdir = scratch
            yield inner
        finally:
            shutil.rmtree(scratch, ignore_errors=True)
    finally:
        tempfile.tempdir = saved_tempdir
        _replace_environ(saved)


# ── NOT RUN: a case whose optional subject is absent (explain wave 1, plan Task 8; spec §8 Q8-A) ─────────
# rc 4 means "every case that ran passed; N cases NOT RUN, named". It is the ONE rule for a suite's rc, so the
# three wave-1 suites cannot disagree about it: a failure outranks a NOT RUN, and a suite where nothing ran is
# CANNOT RUN (2), never 4. This repository requires rc 0 of every suite; rc 4 is for a tree that lacks a part.
NOT_RUN_RC = 4
_NOT_RUN: list[str] = []


def not_run(name: str, why: str) -> None:
    """Print `NOT RUN: <name> — <why>` and record the name. The case is not counted as run."""
    print(f"NOT RUN: {name} — {why}")
    _NOT_RUN.append(name)


def not_run_names() -> tuple[str, ...]:
    """The names recorded by `not_run`, in order."""
    return tuple(_NOT_RUN)


def report_not_run() -> int:
    """Print `<k> cases NOT RUN` when k > 0 (a suite calls it just before its summary line); return k."""
    k = len(_NOT_RUN)
    if k:
        print(f"{k} cases NOT RUN")
    return k


# THIS REPOSITORY, as opposed to a project the skills were installed into (explain wave 1 S6 r1, Codex C3 /
# Claude F1). Every project now has its own `docs/explainers`, so that directory says nothing about WHOSE tree
# this is. The shipping map does: it decides what ships, and is never itself in a shipped set, so only the
# source repository (and a `git archive` copy of it) holds it. A suite's REAL half runs iff this is true, and
# inside this repository an absent or empty page set is then a FAILURE, never a NOT RUN.
SOURCE_MARKER = "docs/marketplace/components.json"


def is_source_repository(root) -> bool:
    """True when `root` holds `SOURCE_MARKER` as a file — i.e. it is this repository, not a consumer project."""
    from pathlib import Path
    return (Path(root) / SOURCE_MARKER).is_file()


def suite_rc(passed: int, ran: int, not_run: int) -> int:
    """1 when a case that ran failed; 2 when nothing ran; 4 when cases were NOT RUN; else 0."""
    if passed < ran:
        return 1
    if ran == 0:
        return 2
    if not_run > 0:
        return NOT_RUN_RC
    return 0


# ── A CASE THAT RAISED, as the text its `[FAIL]` line carries (backlog #798) ─────────────────────────────────
# `check-plan-code.parse_fail_names` reads a case name up to the LAST `": got "` of its `[FAIL]` line, so a
# raise whose message holds that delimiter moves the split and the case becomes unattributable to the mutation
# harness. A suite's runner reports a raise as `raised(exc)`, never as `{exc}`: the message is cut to 200
# characters and every `": got"` in it loses its space — with or without the trailing space, so a message that
# ENDS in `": got"` cannot meet a printed `" want"` and form one. The break-up runs over the SEPARATOR as well as
# the message (r1 M1): this function's own `": "` followed by a message that STARTS with `got` re-formed the
# delimiter. The shape `peer-sites._raise_line` uses (backlog #775) — that one repr's the message, so its opening
# quote keeps a leading `got` apart. It lives here because every suite already imports this module inside
# `--self-test`, so it adds no load edge.
def raised(exc: BaseException, prefix: str = "RAISED", limit: "int | None" = 200) -> str:
    """`<prefix> <ExcType>: <message>`, the message cut to `limit` characters (None: not cut) with the
    got-delimiter broken up — in the message AND across the `": "` that joins it."""
    msg = str(exc) if limit is None else str(exc)[:limit]
    return f"{prefix} {type(exc).__name__}" + f": {msg}".replace(": got", ":got")


def python_stub(path, body: str, python: "str | None" = None) -> None:
    """Write a stand-in program at `path` that runs the Python `body` under `python` (None: the interpreter running now).
    A first line `#!<interpreter>` cannot name one whose path holds a space (backlog #908, backlog #1053), so `sh` starts
    it, quoted, on `<path>.py`, where the body is. `sys.argv[1:]` is what the stand-in was given; `__file__` is that `.py`.
    Every suite that needs such a stand-in writes it here."""
    import shlex
    path, python = os.fspath(path), python or sys.executable
    with open(path + ".py", "w", encoding="utf-8") as f:
        f.write(body)
    with open(path, "w", encoding="utf-8") as f:
        f.write(f'#!/bin/sh\nexec {shlex.quote(python)} "$0.py" "$@"\n')
    os.chmod(path, 0o755)


def runner_attributes_raise(drive) -> bool:
    """Drive a suite's REAL runner with a case that raises (backlog #798 r1 M2). PURE but for the capture.

    `drive(name, thunk)` must hand the suite's own runner a case named `name` whose `thunk` raises. The message
    both STARTS with `got ` and holds `": got "`, so a runner that interpolates the exception itself — rather
    than through `raised` — prints a `[FAIL]` line whose LAST `": got "` sits inside the message. True when the
    `[FAIL]` lines it printed (stdout and stderr) parse back, by `check-plan-code.parse_fail_names`'s rule, to
    exactly `[name]`; a raise out of `drive` is False. The CALLER restores its own pass/fail counters: the probe
    case is red by construction, and only the caller can see them."""
    import contextlib
    import io
    name = "a: b"

    def boom():
        raise ValueError("got 1: got 2")
    buf = io.StringIO()
    try:
        with contextlib.redirect_stdout(buf), contextlib.redirect_stderr(buf):
            drive(name, boom)
    except Exception:                                   # noqa: BLE001 - a runner that lets the raise out failed
        return False
    return [l.strip()[7:].rsplit(": got ", 1)[0].strip()
            for l in buf.getvalue().split("\n") if l.strip().startswith("[FAIL] ")] == [name]


def _self_test() -> int:
    """The suite, inside `fixture_git.isolated()`: it builds git repositories (backlog #373)."""
    import fixture_git
    with fixture_git.isolated():
        return _self_test_body()


def _self_test_body() -> int:
    import subprocess
    import sys
    import tempfile
    from pathlib import Path

    cases: list[tuple[str, bool]] = []

    def case(name: str, got: object, want: object) -> None:
        cases.append((name, got == want))
        if got != want:
            print(f"  [FAIL] {name}: got {got!r} want {want!r}")

    def tree_hash(root: Path) -> list[tuple[str, bytes]]:
        return sorted((str(p.relative_to(root)), p.read_bytes()) for p in root.rglob("*") if p.is_file())

    def outcome(fn) -> str:
        try:
            fn()
            return "accepted"
        except ValueError:
            return "refused"

    snapshot = dict(os.environ)
    with tempfile.TemporaryDirectory() as td:
        t = Path(td)
        victim, home, work, marker = t / "victim", t / "home", t / "work", t / "marker"
        for d in (victim, home / ".config" / "git", work):
            d.mkdir(parents=True)
        clean = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
        clean.update(GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_NOSYSTEM="1")
        subprocess.run(["git", "init", "-q", str(victim)], env=clean, check=True, capture_output=True)
        # A hostile fsmonitor: any git that READS the caller's config in a worktree runs it.
        fsmon = t / "fsmon"
        fsmon.write_text(f"#!/bin/sh\necho fsmonitor >> {marker}\nexit 1\n")
        fsmon.chmod(0o755)
        (home / ".gitconfig").write_text(f"[user]\n\tname = hostile-home\n[fixture]\n\thome = 1\n"
                                         f"[core]\n\tfsmonitor = {fsmon}\n")
        (home / ".config" / "git" / "config").write_text("[fixture]\n\txdg = 1\n")
        before = tree_hash(victim)
        planted = dict(GIT_DIR=str(victim / ".git"), GIT_WORK_TREE=str(victim),
                       GIT_INDEX_FILE=str(victim / ".git" / "index"), GIT_COMMON_DIR=str(victim / ".git"),
                       GIT_OBJECT_DIRECTORY=str(victim / ".git" / "objects"),
                       GIT_CONFIG_COUNT="2", GIT_CONFIG_KEY_0="fixture.count", GIT_CONFIG_VALUE_0="1",
                       GIT_CONFIG_KEY_1="core.fsmonitor", GIT_CONFIG_VALUE_1=str(fsmon),
                       GIT_CONFIG_PARAMETERS="'fixture.params=1'", HOME=str(home),
                       XDG_CONFIG_HOME=str(home / ".config"), PYTHONDONTWRITEBYTECODE="1", PLAN_CODE_MUTATION_RUN="1")
        try:
            os.environ.update(planted)
            e = env()
            case("no inherited GIT_* variable reaches the environment",
                 sorted(k for k in e if k.startswith("GIT_")), sorted(ISOLATION))
            case("host config is off: GIT_CONFIG_GLOBAL is /dev/null and NOSYSTEM is set",
                 (e.get("GIT_CONFIG_GLOBAL"), e.get("GIT_CONFIG_NOSYSTEM"), e.get("GIT_TERMINAL_PROMPT")), (os.devnull, "1", "0"))
            case("XDG_CONFIG_HOME is not on the allow-list", "XDG_CONFIG_HOME" in e, False)
            case("an allow-listed variable passes (PATH)", e.get("PATH"), os.environ.get("PATH"))

            def g(*a: str) -> subprocess.CompletedProcess:
                return subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@t", *a], cwd=work,
                                      env=env(), capture_output=True, text=True)
            g("init", "-q")
            (work / "f.txt").write_text("x")
            g("add", "-A")
            committed = g("commit", "-qm", "c")
            case("a fixture commit under the planted environment succeeds", committed.returncode, 0)
            case("...and lands in the FIXTURE repository",
                 g("rev-list", "--count", "HEAD").stdout.strip(), "1")
            case("⭐ ...and the victim GIT_DIR pointed at is byte-identical", tree_hash(victim) == before, True)
            listed = g("config", "--list").stdout
            case("⭐ command-scope config (GIT_CONFIG_COUNT/PARAMETERS) does not reach git",
                 ("fixture.count" in listed, "fixture.params" in listed), (False, False))
            case("⭐ a hostile HOME/.gitconfig and XDG config do not reach git",
                 ("fixture.home" in listed, "fixture.xdg" in listed, "hostile-home" in listed), (False, False, False))
            # Built at CALL time: a change to os.environ after one call is seen by the next.
            os.environ["LANG"], was = "xx_fixture", os.environ.get("LANG")
            try:
                case("env() reads os.environ at CALL time, not once at import", env().get("LANG"), "xx_fixture")
            finally:
                if was is None:
                    os.environ.pop("LANG", None)
                else:
                    os.environ["LANG"] = was
            # ⟳ r1 Cm4: extras are an ALLOW-LIST. An independent copy of it, so dropping a name reddens its case.
            for name in ("HOME", "GIT_AUTHOR_NAME", "GIT_AUTHOR_EMAIL", "GIT_AUTHOR_DATE",
                         "GIT_COMMITTER_NAME", "GIT_COMMITTER_EMAIL", "GIT_COMMITTER_DATE"):
                try:
                    kept = env(**{name: "x"}).get(name)
                except ValueError:
                    kept = "refused"
                case(f"an allowed extra is kept ({name})", kept, "x")
            for refused in ("GIT_DIR", "GIT_INDEX_FILE", "GIT_OBJECT_DIRECTORY", "GIT_CONFIG_COUNT",
                            "GIT_SHALLOW_FILE", "GIT_EXEC_PATH", "XDG_CONFIG_HOME"):
                case(f"an extra that is not on the allow-list is refused ({refused})",
                     outcome(lambda: env(**{refused: "x"})), "refused")

            # ── isolated(): the block's OWN temp directory, removed on every exit (backlog #512) ──
            # This suite runs inside isolated() itself, so the temp directory it sees is private: an
            # entry count before and after a block is not disturbed by any other process.
            host_tmp = tempfile.gettempdir()
            entries = lambda: sorted(os.listdir(host_tmp))  # noqa: E731
            before_tmp = entries()
            with isolated():
                block_tmp = os.environ.get("TMPDIR")
                case("⭐ inside isolated(), TMPDIR is a fresh directory directly under the caller's",
                     (block_tmp != host_tmp, os.path.dirname(block_tmp or "") == host_tmp,
                      os.path.isdir(block_tmp or "")), (True, True, True))
                case("...and this process's tempfile uses it too (Python caches the directory)",
                     tempfile.gettempdir(), block_tmp)
                made = tempfile.mkdtemp(prefix="leak-")
                kid = subprocess.run(["sh", "-c", 'mktemp -d "${TMPDIR:-/tmp}/kid-XXXXXX"'],
                                     capture_output=True, text=True).stdout.strip()
                py_kid = subprocess.run([sys.executable, "-c", "import tempfile; print(tempfile.mkdtemp())"],
                                        capture_output=True, text=True).stdout.strip()
                case("...so an in-process mkdtemp, a child's mktemp and a child's mkdtemp all land inside it",
                     [os.path.dirname(p) for p in (made, kid, py_kid)], [block_tmp] * 3)
                with isolated(HOME=str(t)):
                    nested_tmp = os.environ.get("TMPDIR")
                    case("a NESTED isolated() takes its own temp directory, inside the outer one",
                         os.path.dirname(nested_tmp or ""), block_tmp)
                case("...removes it on leaving, and gives the outer one back",
                     (os.path.exists(nested_tmp or "x"), tempfile.gettempdir(), os.path.isdir(block_tmp or "")),
                     (False, block_tmp, True))
            case("⭐ FAILS IF a suite leaks: after isolated() the caller's temp directory holds exactly what it held",
                 entries(), before_tmp)
            case("...and this process's tempfile names the caller's directory again", tempfile.gettempdir(), host_tmp)
            tempfile.tempdir = host_tmp   # so a red case above cannot crash the cases below (a removed directory)
            try:
                with isolated():
                    tempfile.mkdtemp(prefix="failed-case-")
                    raise KeyError("a failed case")
            except KeyError:
                pass
            case("⭐ a block that RAISES leaves nothing behind either", entries(), before_tmp)
            tempfile.tempdir = host_tmp   # likewise: a red restore must not crash the cases below
            try:
                with isolated(GIT_DIR="x"):
                    pass
            except ValueError:
                pass
            case("a refused isolated() leaves nothing behind", entries(), before_tmp)

            # ⟳ r1 (Codex R1-F1, Claude R1-F1): the prior state is restored EXACTLY, from a state this suite
            # never otherwise sees (it runs inside isolated(), so its cache is always set). Each case enters a
            # block from a chosen (TMPDIR, tempfile.tempdir) and reads both back. With TMPDIR unset, `TEMP`
            # (dropped inside the block) points the scratch mkdtemp at the private directory, not the host /tmp.
            sibling = t / "sibling-tmp"
            sibling.mkdir()

            def prior_state_after(path: str, tmpdir: str | None, cache: str | None) -> tuple:
                keep_env, keep_cache = dict(os.environ), tempfile.tempdir
                try:
                    os.environ["TEMP"] = host_tmp
                    if tmpdir is None:
                        os.environ.pop("TMPDIR", None)
                    else:
                        os.environ["TMPDIR"] = tmpdir
                    tempfile.tempdir = cache
                    try:
                        if path == "refused":
                            with isolated(GIT_DIR="x"):
                                pass
                        else:
                            with isolated():
                                if path == "raising":
                                    raise KeyError("a failed case")
                    except (KeyError, ValueError):
                        pass
                    return os.environ.get("TMPDIR", "<unset>"), tempfile.tempdir
                finally:
                    _replace_environ(keep_env)
                    tempfile.tempdir = keep_cache

            for path in ("normal", "raising", "refused"):
                case(f"⭐ from TMPDIR unset and a None cache, a {path} block restores both exactly",
                     prior_state_after(path, None, None), ("<unset>", None))
                case(f"⭐ from TMPDIR set and a None cache, a {path} block restores both exactly",
                     prior_state_after(path, host_tmp, None), (host_tmp, None))
            case("⭐ a cache naming a directory other than TMPDIR is given back as that directory, not reset",
                 prior_state_after("normal", host_tmp, str(sibling)), (host_tmp, str(sibling)))
            case("...and none of the prior-state blocks leaves anything behind", entries(), before_tmp)

            # ── isolated(): the PROCESS, so every launch shape inherits it ───────────────────
            outer = dict(os.environ)
            leak_cfg = victim / ".git" / "config"
            work2 = t / "work2"
            work2.mkdir()
            with isolated() as inner:
                case("inside isolated(), os.environ IS the isolated environment", dict(os.environ), inner)
                case("...with no planted GIT_* variable", sorted(k for k in os.environ if k.startswith("GIT_")),
                     sorted(ISOLATION))
                case("...with HOME a fresh EMPTY directory, not the caller's (r1 XM2)",
                     (os.environ.get("HOME") != str(home), sorted(os.listdir(os.environ["HOME"]))), (True, []))
                case("...and the interpreter's own settings kept (PYTHONDONTWRITEBYTECODE)",
                     os.environ.get("PYTHONDONTWRITEBYTECODE"), "1")
                case("...and the mutation harness's run marker kept (PLAN_CODE_MUTATION_RUN, backlog #407)",
                     os.environ.get("PLAN_CODE_MUTATION_RUN"), "1")
                child = subprocess.run([sys.executable, "-c", "import os; print(os.environ.get('GIT_DIR'))"],
                                       capture_output=True, text=True).stdout.strip()
                case("⭐ a child launched with NO env= inherits the isolated environment", child, "None")
                rc = os.system(f"cd {work2} && git init -q && git -c user.name=t -c user.email=t@t "
                               f"commit -q --allow-empty -m s && git config fixture.leak yes")
                case("⭐ os.system git inside isolated() works in its own directory", rc, 0)
                subprocess.run("git config fixture.shell yes", shell=True, cwd=work2)
                subprocess.run(["git", "config", "fixture.merge", "yes"], cwd=work2, env={**env(), **os.environ})
                subprocess.run(["git", "status"], cwd=work2, capture_output=True)  # a reader that passes no env=
                case("⭐ ...and none of os.system, shell=True or {**env(), **os.environ} touched the victim",
                     (tree_hash(victim) == before, "leak" in leak_cfg.read_text()), (True, False))
                case("⭐ ...nor ran the caller's fsmonitor", marker.exists(), False)
                with isolated(HOME=str(t)) as nested:
                    case("a NESTED isolated() takes its extras", os.environ.get("HOME"), str(t))
                case("...and on leaving it the OUTER isolated environment is back exactly", dict(os.environ), inner)
            case("⭐ on leaving isolated() os.environ is restored EXACTLY", dict(os.environ), outer)
            child = subprocess.run([sys.executable, "-c", "import os; print(os.environ.get('GIT_DIR'))"],
                                   capture_output=True, text=True).stdout.strip()
            case("...at the PROCESS level too: a child sees the planted GIT_DIR again", child, planted["GIT_DIR"])
            try:
                with isolated():
                    raise KeyError("boom")
            except KeyError:
                pass
            case("⭐ an exception inside isolated() still restores os.environ exactly", dict(os.environ), outer)
            try:
                with isolated(GIT_DIR="x"):
                    pass
                got = "accepted"
            except ValueError:
                got = "refused"
            case("isolated() refuses an extra env() refuses, and leaves os.environ untouched",
                 (got, dict(os.environ) == outer), ("refused", True))


            def returns_inside():
                with isolated():
                    return os.environ.get("GIT_DIR"), os.environ.get("GIT_CONFIG_GLOBAL")
            case("a `return` from inside isolated() returns the isolated view...", returns_inside(), (None, os.devnull))
            case("...and restores os.environ exactly on the way out", dict(os.environ), outer)
            # CONTROL, so the fsmonitor case above is not ambient: the same reader OUTSIDE isolated(), with the
            # repository locators dropped (so the victim is not touched) but the caller's config kept, runs it.
            subprocess.run(["git", "status"], cwd=work2, capture_output=True,
                           env={k: v for k, v in os.environ.items()
                                if k not in ("GIT_DIR", "GIT_WORK_TREE", "GIT_INDEX_FILE", "GIT_COMMON_DIR",
                                             "GIT_OBJECT_DIRECTORY")})
            case("control: outside isolated() the same reader DOES run the caller's fsmonitor", marker.exists(), True)
        finally:
            _replace_environ(snapshot)
        case("os.environ is restored on the way out", dict(os.environ), snapshot)

    # ── a suite's rc when cases are NOT RUN (explain wave 1, plan Task 8; spec §8 Q8-A) ──────────────
    # A raise is a value here, so a missing rule reads `[FAIL]` with a reason, never a dead suite.
    def attempt(fn):
        try:
            return fn()
        except Exception as exc:  # noqa: BLE001
            return f"raised {type(exc).__name__}"
    rule = lambda *a: attempt(lambda: suite_rc(*a))  # noqa: E731
    case("suite_rc at three inputs: all ran and passed is 0; a NOT RUN is 4; a failure AND a NOT RUN is 1 "
         "(a failure outranks a NOT RUN)", (rule(5, 5, 0), rule(5, 5, 2), rule(4, 5, 2)), (0, 4, 1))
    case("suite_rc: a suite where nothing ran is 2 (CANNOT RUN), never 4, however many cases are NOT RUN",
         (rule(0, 0, 3), rule(0, 0, 0)), (2, 2))
    case("NOT_RUN_RC is 4, the rc suite_rc gives a NOT RUN", (globals().get("NOT_RUN_RC"), rule(1, 1, 1)), (4, 4))
    import contextlib as _cl
    import io as _io
    kept = list(globals().get("_NOT_RUN", []))
    heard = _io.StringIO()
    with _cl.redirect_stdout(heard):
        said = attempt(lambda: (not_run("a case", "its page is absent"), not_run("b case", "x"),
                                not_run_names(), report_not_run()))
    if isinstance(globals().get("_NOT_RUN"), list):
        globals()["_NOT_RUN"][:] = kept
    case("not_run prints `NOT RUN: <name> — <why>` and records the name; report_not_run prints "
         "`<k> cases NOT RUN` and returns k",
         (heard.getvalue().splitlines(), said if isinstance(said, str) else said[2:]),
         (["NOT RUN: a case — its page is absent", "NOT RUN: b case — x", "2 cases NOT RUN"],
          (("a case", "b case"), 2)))
    with _cl.redirect_stdout(_io.StringIO()) as quiet:
        none = attempt(lambda: report_not_run())
    case("report_not_run with no NOT RUN prints nothing and returns 0", (quiet.getvalue(), none), ("", 0))

    # ── which tree is THIS repository (explain wave 1 S6 r1: Codex C3 / Claude F1) ─────────────────────
    # A consumer project has its own docs/explainers, so "that directory exists" no longer says "this repo".
    # Three trees: the marker as a file, no marker (a consumer with its own pages), the marker as a directory.
    with tempfile.TemporaryDirectory() as _sd:
        _s = Path(_sd)
        for _n in ("ours", "foreign", "odd"):
            (_s / _n / "docs" / "explainers").mkdir(parents=True)
            (_s / _n / "docs" / "explainers" / "a.html").write_text("<p>a page</p>")
        (_s / "ours" / "docs" / "marketplace").mkdir()
        (_s / "ours" / "docs" / "marketplace" / "components.json").write_text("{}")
        (_s / "odd" / "docs" / "marketplace" / "components.json").mkdir(parents=True)
        _is = globals().get("is_source_repository")
        case("is_source_repository: the tree holding the shipping map (docs/marketplace/components.json) is this "
             "repository; a consumer with its own pages but no map is not, nor is a map that is a directory",
             [attempt(lambda n=n: _is(_s / n)) if _is else "missing" for n in ("ours", "foreign", "odd")],
             [True, False, False])

    # ── a raise's `[FAIL]` text stays attributable (backlog #798) ────────────────────────────────────────────
    # The split is `check-plan-code.parse_fail_names`'s rule, typed as a literal so this module takes no import
    # edge. Compared to True, never to the parsed string: a failing case prints its `got`, and a `got` holding
    # the delimiter would move the split and make THIS case unattributable (peer-sites r1 M1). No case name
    # holds the delimiter either.
    def _parsed(line: str) -> str:
        return line.strip()[7:].rsplit(": got ", 1)[0].strip()
    _r = globals().get("raised")
    case("raised: a message carrying the got-delimiter (spaced, or at its end) still parses back to the case "
         "name, and a long message is cut",
         attempt(lambda: (_parsed(f"[FAIL] a: b: got {_r(ValueError('x: got y'))!r} want 1") == "a: b",
                          _parsed(f"[FAIL] a: b: got {_r(ValueError('x: got'))} want 1") == "a: b",
                          len(_r(ValueError("x" * 5000))) < 300,
                          _r(KeyError("k"), "raised").startswith("raised KeyError: "))),
         (True, True, True, True))
    # r1 M1: the `": "` this function adds, followed by a message STARTING with `got`, re-formed the delimiter.
    case("raised: a message that STARTS with got (or is just got) still parses back to the case name, and "
         "limit=None keeps the whole message",
         attempt(lambda: [_parsed(f"[FAIL] a: b: got {_r(ValueError(m))} want 1") == "a: b"
                          for m in ("got 3 want 4", "got ", "got", "x: got")]
                 + [len(_r(ValueError("x" * 5000), limit=None)) > 5000]),
         [True, True, True, True, True])

    # r1 M2: the probe drives a runner, so it must tell one that prints through `raised` from one that does not.
    def _runner(fmt):
        def run(name, thunk):
            try:
                thunk()
            except Exception as exc:                    # noqa: BLE001
                print(f"[FAIL] {name}: got {fmt(exc)!r} want 1")
        return run
    _probe = globals().get("runner_attributes_raise")
    case("runner_attributes_raise: True for a runner printing through raised, False for one interpolating the "
         "exception, False for one that lets the raise out",
         attempt(lambda: (_probe(_runner(_r)),
                          _probe(_runner(lambda e: f"raised {type(e).__name__}: {e}")),
                          _probe(lambda n, t: t()))),
         (True, False, False))

    # ── a raise OUTSIDE any case (backlog #977) ─────────────────────────────────────────────────────────────
    # A fixture suite, run as a child the way every `--self-test` runs: setup code between case one and case two
    # raises. Before #977 its stdout held `ok one` and nothing else: no `[FAIL]`, no summary, cases two and three
    # never ran, and only the rc and a stderr traceback said anything (PR #760, case 3.22 never reported).
    _fx_src = ('"""A fixture suite.\n\n    python3 fx.py --self-test  # 3 cases\n"""\nimport sys\n\n\n'
               'def _self_test():\n    import fixture_git\n    with fixture_git.isolated():\n'
               '        return _self_test_body()\n\n\n'
               'def _self_test_body():\n    n = []\n\n'
               '    def case(name, got, want):\n        n.append(got == want)\n'
               '        print(("  ok     " if got == want else "  [FAIL] ") + name)\n\n'
               '    case("one", 1, 1)\n'
               '    table = SETUP\n'
               '    case("two", 2, 2)\n    case("three", 3, 3)\n'
               '    print(f"\\n{sum(n)}/{len(n)} passed")\n    return 0 if all(n) else 1\n\n\n'
               'if __name__ == "__main__":\n    sys.exit(_self_test() if "--self-test" in sys.argv else 0)\n')

    def _fx(setup: str, src: str = _fx_src) -> tuple:
        """(rc, stdout lines) of the fixture suite `src` with `setup` as its between-case statement."""
        with tempfile.TemporaryDirectory() as d:
            src = src.replace("SETUP", setup)
            (Path(d) / "fx.py").write_text(src)
            p = subprocess.run([sys.executable, "fx.py", "--self-test"], cwd=d, capture_output=True, text=True,
                               timeout=60, env=dict(os.environ, PYTHONPATH=str(Path(__file__).resolve().parent)))
            return p.returncode, p.stdout.split("\n")
    _ended = globals().get("ENDED_EARLY", "ENDED_EARLY missing")

    def _fxr(*a, **k) -> tuple:
        r = attempt(lambda: _fx(*a, **k))
        return r if isinstance(r, tuple) else (None, [r])
    _at = f"fx.py:{_fx_src.split(chr(10)).index('    table = SETUP') + 1} in _self_test_body"
    _rc, _out = _fxr('{}["missing"]')
    _fails = [l for l in _out if l.strip().startswith("[FAIL] ")]
    case("⭐ backlog #977: a raise OUTSIDE any case is ONE named `[FAIL]` on stdout, carrying the raise and the "
         "line it came from, and the suite exits non-zero; the cases after it never ran",
         (_rc != 0, [_parsed(l) for l in _fails], ["KeyError" in l and _at in l
                                                   for l in _fails], any("two" in l for l in _out)),
         (True, [_ended], [True], False))
    _rc0, _out0 = _fxr("{}")
    case("backlog #977: the control (the same suite, its setup building) reports no `[FAIL]`, runs all three cases "
         "and exits 0",
         (_rc0, [l for l in _out0 if "[FAIL]" in l], _out0[-2:]),
         (0, [], ["3/3 passed", ""]))

    # backlog #991: a body NOT named `_self_test*` was located at the wrapper's `return _run_body()` line, and under a
    # wrapper not so named either (`check-ask-store.py`'s form) nowhere at all. Each world raises between its cases.
    def _located(src: str, setup: str, statement: str) -> tuple:
        """(the location printed is `statement`'s own line, the function named) for the suite `src`. With no location
        it says so in fixed words, never the child's line (r1 CL-1): that line's own `: got `, printed inside this
        case's `got`, is where `check-plan-code.parse_fail_names` would cut this case's name."""
        rc, out = _fxr(setup, src=src)
        line = [l.strip() for l in src.replace("SETUP", setup).split("\n")].index(statement) + 1
        said = [l.rsplit(" at ", 1)[-1] if " at " in l else "no location" for l in out if "[FAIL]" in l]
        at = said[0].split(" in ") if len(said) == 1 else [f"{len(said)} fail lines, rc {rc}", ""]
        return at[0] == f"fx.py:{line}", at[-1]
    _miss = '{}["missing"]'
    _run = _fx_src.replace("_self_test_body", "_run_body")
    _impure = _fx_src.replace("_self_test", "_impure_self_test")
    # The raise comes from a HELPER the body called: the location stays on the body's own statement.
    _deep = _run.replace("def _run_body():\n", 'def _load():\n    return {}["missing"]\n\n\ndef _run_body():\n')
    case("backlog #991: a raise in a body not named `_self_test*` is located at the body's own raising statement — "
         "under `_self_test`, under a wrapper not so named, and when a helper the body called raised",
         [attempt(lambda: _located(_run, _miss, f"table = {_miss}")),
          attempt(lambda: _located(_impure, _miss, f"table = {_miss}")),
          attempt(lambda: _located(_deep, "_load()", "table = _load()"))],
         [(True, "_run_body"), (True, "_impure_self_test_body"), (True, "_run_body")])
    # The forms that were right before #991, each kept: the block's own statement calls a library that raises
    # (`check-publishability.py` makes its folder there) or raises itself; and a `_self_test*` body below a wrapper
    # that is so named too (`check-review-recorded.py`).
    _lib = _fx_src.replace("        return _self_test_body()\n",
                           '        import json\n        d = json.loads("{")\n        return _self_test_body()\n')
    _own = _fx_src.replace("        return _self_test_body()\n",
                           "        d = 1 / 0\n        return _self_test_body()\n")
    case("backlog #991: a raise in the isolated() block's own statement, or in a library it called, stays located at "
         "that statement",
         [attempt(lambda: _located(_lib, "{}", 'd = json.loads("{")')),
          attempt(lambda: _located(_own, "{}", "d = 1 / 0"))],
         [(True, "_self_test"), (True, "_self_test")])
    _guard = _fx_src.replace("return _self_test_body()\n\n\n",
                             "return _self_test_guarded()\n\n\ndef _self_test_guarded():\n"
                             "    return _self_test_body()\n\n\n")
    case("backlog #991: a `_self_test*` body below a wrapper also named `_self_test*` stays located in the body",
         attempt(lambda: _located(_guard, _miss, f"table = {_miss}")), (True, "_self_test_body"))

    # r1 (Codex HIGH = Claude M1): a SystemExit from setup ended the suite as silently as any raise — and
    # `sys.exit(0)` exited 0. Each between-case statement below is an EXPRESSION (`table = <it>`), so a raise is
    # spelled as a generator's throw.
    def _parsed_fails(out) -> list:
        return [_parsed(l) for l in out if l.strip().startswith("[FAIL] ")]
    _throw = '(_ for _ in ()).throw({})'
    _rcx0, _outx0 = _fxr('__import__("sys").exit(0)')
    _rcx2, _outx2 = _fxr('__import__("sys").exit(2)')
    case("backlog #977 r1: a SystemExit outside any case is the named `[FAIL]` too — sys.exit(0) exits NON-zero "
         "(1), sys.exit(2) keeps its 2 — and the cases after it never ran",
         (_rcx0, _parsed_fails(_outx0), _rcx2, _parsed_fails(_outx2), any("two" in l for l in _outx0 + _outx2)),
         (1, [_ended], 2, [_ended], False))
    _rck, _outk = _fxr(_throw.format("KeyboardInterrupt()"))
    case("backlog #977 r1: a KeyboardInterrupt outside any case is the person at the terminal — no `[FAIL]` line, "
         "and it still ends the run non-zero",
         (_rck not in (0, None), _parsed_fails(_outk)), (True, []))
    # r1 (Codex M2 = Claude L2): an exception whose __str__ raises — the report must not be replaced by that raise.
    _rcs, _outs = _fxr(_throw.format('type("Odd", (Exception,), {"__str__": lambda s: 1 / 0})()'))
    case("backlog #977 r1: an exception whose __str__ raises is still the named `[FAIL]`, by its type",
         (_rcs != 0, _parsed_fails(_outs), ["Odd" in l and _at in l for l in _outs if "[FAIL]" in l]),
         (True, [_ended], [True]))
    # r2 (Codex HIGH): a __str__ raising a BaseException — SystemExit(0) — replaced the report and exited 0.
    _rcz, _outz = _fxr(_throw.format(
        'type("Odd", (Exception,), {"__str__": lambda s: (_ for _ in ()).throw(SystemExit(0))})()'))
    case("backlog #977 r2: an exception whose __str__ raises SystemExit(0) is still ONE named `[FAIL]`, by its type, "
         "and the suite exits non-zero",
         (_rcz not in (0, None), _parsed_fails(_outz), ["Odd" in l and _at in l for l in _outz if "[FAIL]" in l]),
         (True, [_ended], [True]))
    # r2 (Codex LOW): a generator yielding inside isolated(), closed by its caller, raises GeneratorExit at the
    # yield — normal closure, not a failure.
    def _closed_gen() -> tuple:
        with tempfile.TemporaryDirectory() as d:
            (Path(d) / "gen.py").write_text(
                "import fixture_git\n\n\ndef g():\n    with fixture_git.isolated():\n        yield 1\n\n\n"
                "it = g()\nnext(it)\nit.close()\nprint('closed')\n")
            p = subprocess.run([sys.executable, "gen.py"], cwd=d, capture_output=True, text=True, timeout=60,
                               env=dict(os.environ, PYTHONPATH=str(Path(__file__).resolve().parent)))
            # A bool, never the stray line: printed as this case's `got`, its `": got "` would move
            # `parse_fail_names`'s split and make this case unattributable (measured on its own mutant).
            return p.returncode, "[FAIL]" not in p.stdout, "closed" in p.stdout
    case("backlog #977 r2: a generator closed by its caller inside isolated() (GeneratorExit) prints no `[FAIL]` "
         "and the run goes on",
         attempt(_closed_gen), (0, True, True))
    # r1 (Codex M3): a multi-line message put its second line, `  [FAIL] unrelated case`, on stdout as a SECOND
    # case name `parse_fail_names` read — a mutant attributed to a case that never ran.
    _rcm, _outm = _fxr(_throw.format('ValueError("bad\\n  [FAIL] unrelated case")'))
    case("backlog #977 r1: a multi-line message stays ONE `[FAIL]` line — the parsed fail names are exactly the "
         "ended-early name, and the location sits on that line",
         (_rcm != 0, _parsed_fails(_outm), ["bad" in l and _at in l for l in _outm if "[FAIL]" in l]),
         (True, [_ended], [True]))

    # A raise inside a NESTED isolated() is the caller's: a case that drives isolated() and expects it to raise
    # (this suite does, above) must not have a stray `[FAIL]` printed into its output. Only the outermost reports.
    def _nested():
        buf = _io.StringIO()
        try:
            with _cl.redirect_stdout(buf), isolated():
                raise ValueError("inner")
        except ValueError as e:
            return buf.getvalue() == "", str(e)
        return buf.getvalue() == "", "no raise"
    # Compared as a bool, never as the text: a stray line holds `": got "`, and printed as this case's `got` it
    # would move `parse_fail_names`'s split and make this case unattributable (measured on its own mutant).
    case("backlog #977: a raise inside a NESTED isolated() prints nothing and still propagates",
         attempt(_nested), (True, "inner"))

    # `setup(name, thunk, case)`: a fixture built AS a case, so a raise is a named failure and later cases run.
    def _setup_world():
        seen: list = []

        def rec(name, got, want):
            try:
                v = got() if callable(got) else got
            except Exception as e:                      # noqa: BLE001
                v = _r(e)
            seen.append((name, v == want, v if v != want else None))
        _setup = globals()["setup"]
        good = _setup("a table", lambda: {"k": 1}, rec)
        bad = _setup("a loader", lambda: {}["missing"], rec)
        rec("uses the table", lambda: good["k"], 1)
        rec("uses the loader", lambda: bad.parse("x"), "anything")
        rec("runs after", 2, 2)
        return [(n, ok, (v or "").split(":")[0]) for n, ok, v in seen]
    case("⭐ backlog #977: setup() builds a fixture as a case — a raise is a FAILED case named `setup: <name>`, its "
         "stand-in raises SetupFailed inside each case that uses it, and every later case still runs",
         attempt(_setup_world),
         [("setup: a table", True, ""), ("setup: a loader", False, "RAISED KeyError"),
          ("uses the table", True, ""), ("uses the loader", False, "RAISED SetupFailed"), ("runs after", True, "")])

    # r2 (Codex MEDIUM): the r1 fold made the stand-in's `!=` True, so `bad != 1` PASSED a case on a fixture that
    # was never built. Every comparison raises SetupFailed now: inside a `got` thunk that fails the case by name.
    def _compare_world():
        seen: list = []

        def rec(name, got, want):
            try:
                v = got() if callable(got) else got
            except Exception as e:                      # noqa: BLE001
                v = _r(e)
            seen.append((name, v == want, str(v).split(":")[0]))
        bad = globals()["setup"]("a loader", lambda: {}["missing"], rec)
        rec("differs from one", lambda: bad != 1, True)
        rec("equals one", lambda: bad == 1, False)
        rec("hashes", lambda: hash(bad), 0)
        rec("runs after", 2, 2)
        return seen
    case("backlog #977 r2: a comparison with setup()'s stand-in inside a case FAILS that case by name — "
         "`bad != 1` want True, `bad == 1` want False and hash(bad) are each SetupFailed, never a pass",
         attempt(_compare_world),
         [("setup: a loader", False, "RAISED KeyError"), ("differs from one", False, "RAISED SetupFailed"),
          ("equals one", False, "RAISED SetupFailed"), ("hashes", False, "RAISED SetupFailed"),
          ("runs after", True, "2")])
    # r2: a stand-in RETURNED as `got` is compared by the runner outside its `try`: the suite ends LOUDLY with the
    # named line, never a pass. The child's runner calls a callable `got` inside its try and compares outside it.
    _cmp = ('__import__("fixture_git").setup("a loader", lambda: {}["missing"], case); '
            'case("returns the stand-in", lambda: table, {"k": 1})')
    _fx_cmp = _fx_src.replace(
        '    def case(name, got, want):\n        n.append(got == want)\n',
        '    def case(name, got, want):\n        try:\n            got = got() if callable(got) else got\n'
        '        except Exception:\n            got = "RAISED"\n        n.append(got == want)\n')
    _rcc, _outc = _fxr(_cmp, src=_fx_cmp)
    case("backlog #977 r2: setup()'s stand-in returned as `got` ends the suite LOUDLY — the failed setup case and "
         "the named ended-early line, non-zero, and no pass for the case that returned it",
         (_rcc != 0, _parsed_fails(_outc), any("returns the stand-in" in l for l in _outc)),
         (True, ["setup: a loader", _ended], False))

    with tempfile.TemporaryDirectory() as td:
        def _stub_says(folder: str) -> str:
            """What a stand-in prints when its interpreter is reached through a link in a folder of this name."""
            d = Path(td) / folder
            d.mkdir()
            (d / "python3").symlink_to(sys.executable)
            python_stub(d / "tool", "import sys\nprint(sys.argv[1:])\n", str(d / "python3"))
            try:
                r = subprocess.run([str(d / "tool"), folder, "-o", "a b"], capture_output=True, text=True)
            except OSError as exc:
                return f"did not start: {type(exc).__name__}"
            return r.stdout.strip()
        folders = ("plain", "with space", "it's quoted")
        case("backlog #908, backlog #1053: a python stand-in starts under an interpreter whose path holds a space or a quote",
             [_stub_says(f) for f in folders], [str([f, "-o", "a b"]) for f in folders])
        python_stub(Path(td) / "unnamed", "import sys\nprint(sys.executable)\n")
        case("backlog #1053: a stand-in written without naming an interpreter runs under the one running now",
             subprocess.run([str(Path(td) / "unnamed")], capture_output=True, text=True).stdout.strip(), sys.executable)

    failures = sum(1 for _, ok in cases if not ok)
    print(f"\n{len(cases) - failures}/{len(cases)} self-test cases passed")
    return 1 if failures else 0


if __name__ == "__main__":
    import sys
    sys.exit(_self_test() if "--self-test" in sys.argv else 0)
