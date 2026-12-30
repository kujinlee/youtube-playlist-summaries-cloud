#!/usr/bin/env python3
"""The backlog `status` facet's vocabulary: its four values, and the pending set (backlog #471), in ONE file.

    python3 scripts/backlog_vocab.py --self-test  # 13 cases

Split from `backlog_status.py` by explain wave 2, Task 5b (`docs/superpowers/plans/2026-12-09-explain-plugin-wave-2.md`):
the readers that ship (the backlog page's generator, `check-docs.py`) import THIS file, and the CLI's module answers
for every name here by forwarding to it. This file states the four values and nothing else does (case 1.2 of
`backlog_status.py`'s suite walks `scripts/` for a second statement). Its only sibling load is `fixture_git`, for
its suite. `scripts/backlog-status-migration.json` is this repository's record, never part of this file: with no
record beside it no row is pending, and every row is read by its own status word.
"""
from __future__ import annotations

import contextlib
import hashlib
import json
import os
import pathlib
import posixpath
import sys

# ONE module object (Decision 9 of the backlog #471 plan): run as `__main__`, this module is ALSO `backlog_vocab`, so
# the `import backlog_vocab` inside `backlog_status` and the generator returns this object and its `PENDING`.
# BOUND (r1 CX-H1): a SECOND module object made from this file by path (`spec_from_file_location` under another name)
# has its own pending set, which a binding of this one does not reach. Nothing does that outside goal-tree's mutation,
# which does it on purpose to prove its case sees the difference.
sys.modules.setdefault("backlog_vocab", sys.modules[__name__])

ROOT = pathlib.Path(__file__).resolve().parent.parent

# ── THE VOCABULARY — stated here and nowhere else (Decision 1; case 1.2 refuses a second statement) ──────────
STATUSES: tuple[str, ...] = ("open", "parked", "needs-you", "done")
NEEDS_YOU = "needs-you"
CLOSED: frozenset[str] = frozenset({"done"})


def row_pin(line: str) -> str:
    """PURE. The first 12 hex digits of the SHA-256 of the row's line, trailing whitespace stripped."""
    return hashlib.sha256(line.rstrip().encode("utf-8")).hexdigest()[:12]


# ── THE PENDING SET (Decisions 3, 6, 9 of the backlog #471 plan) ───────────────────────────────────────────────
# `PENDING` is read at CALL time by `is_pending`. With no record on disk it is empty: the project is taken to
# have no row in the older form of a status, so each row states its own. `EVERY_ROW` is bound only by a reader of the older form.
RECORD_PATH = pathlib.Path(__file__).resolve().parent / "backlog-status-migration.json"


class _EveryRow:
    """The pending set that holds every row: the older form's rule for all of them (the classifier)."""

    def __repr__(self) -> str:
        return "EVERY_ROW"


EVERY_ROW = _EveryRow()


def _no_repeat(pairs) -> dict:
    out: dict = {}
    for k, v in pairs:
        if k in out:
            raise ValueError(f"the record repeats the key {k!r}")
        out[k] = v
    return out


def norm_ask_path(p) -> str:
    """PURE. An ask path, repo-relative POSIX: an absolute path inside the repository made relative, every `\\`
    made `/`, a leading `./` removed. A path outside the repository raises."""
    s = str(p).replace("\\", "/")
    root = ROOT.as_posix()
    if s.startswith("/"):
        s = posixpath.normpath(s)
        if not s.startswith(root + "/"):
            raise ValueError(f"`{p}` is outside the repository {root}")
        s = s[len(root) + 1:]
    s = posixpath.normpath(s)
    if s == "." or s == ".." or s.startswith("../"):
        raise ValueError(f"`{p}` is outside the repository {root}")
    return s


def load_record(path) -> dict:
    """The record (Decision 9), refusing a repeated key at any depth and an ask path that is not canonical — a key
    of `asks` or a value of `decided` unequal to its own `norm_ask_path` raises, naming it. No second map is built,
    so the order of `asks` is the order on disk."""
    rec = json.loads(pathlib.Path(path).read_text(encoding="utf-8"), object_pairs_hook=_no_repeat)
    for p in list(rec.get("asks", {})) + list(rec.get("decided", {}).values()):
        if norm_ask_path(p) != p:
            raise ValueError(f"the record holds the ask path `{p}`, which is not canonical "
                             f"(`{norm_ask_path(p)}`)")
    return rec


def _initial_pending() -> dict:
    """The rows the record names, each with its pin; none when there is no record file. A file that is there is read,
    whatever it holds: an empty or broken one raises, and so does a link that leads nowhere."""
    if os.path.lexists(RECORD_PATH):
        return {int(k): v for k, v in load_record(RECORD_PATH)["pending"].items()}
    return {}


PENDING = _initial_pending()


def is_pending(num: int, line: str) -> bool:
    """Is row `num` (whose line is `line`) read by today's rule? Reads the module's `PENDING` at call time: every
    row under `EVERY_ROW`, else a listed number whose line still has its pinned bytes."""
    return PENDING is EVERY_ROW or PENDING.get(num) == row_pin(line)


@contextlib.contextmanager
def bound_pending(pins):
    """Rebind `PENDING` to `pins` (`{num: pin}`, keys int or decimal strings, or `EVERY_ROW`) for the body, and
    restore it on exit, even when the body raises."""
    global PENDING
    saved = PENDING
    PENDING = pins if pins is EVERY_ROW else {int(k): v for k, v in pins.items()}
    try:
        yield
    finally:
        PENDING = saved


# ── --self-test ─────────────────────────────────────────────────────────────────────────────────────────────────
def _self_test() -> int:
    """The suite, inside `fixture_git.isolated()`: every `--self-test` runs isolated (backlog #382)."""
    import fixture_git
    with fixture_git.isolated():
        return _self_test_body()


def _self_test_body() -> int:
    import subprocess
    import tempfile
    import fixture_git
    ok = fail = 0

    def case(name: str, got, want: object = True) -> None:
        nonlocal ok, fail
        try:
            v = got() if callable(got) else got
        except Exception as e:                                # noqa: BLE001
            v = fixture_git.raised(e)
        if v == want:
            ok += 1
            print(f"  ok     {name}")
        else:
            fail += 1
            print(f"  [FAIL] {name}: got {v!r}, want {want!r}")

    def err(fn) -> str:
        try:
            fn()
            return "no error"
        except Exception as e:                                # noqa: BLE001
            return f"{type(e).__name__}: {e}"

    def rec(**extra) -> dict:
        return dict({"build_commit": "x", "counts": {}, "pending": {}, "asks": {}, "decided": {}}, **extra)

    A, B = "docs/asks/a.md", "docs/asks/b.md"
    here = pathlib.Path(__file__).resolve()

    # An INDEPENDENT literal of the four values (a case over a set loops an independent copy, never the code's own
    # set). `backlog_status.py`'s case 1.2 skips a suite's body for exactly that reason. (Moved from that suite.)
    four = ("open", "parked", "needs-you", "done")
    case("the four values are these four, in this order",
         lambda: (STATUSES == four, CLOSED == frozenset({"done"}), NEEDS_YOU == "needs-you", NEEDS_YOU in STATUSES),
         (True, True, True, True))

    # (Moved from `backlog_status.py`'s suite, its case 3.15.)
    def _repeated_key():
        out = []
        with tempfile.TemporaryDirectory() as td:
            for i, body in enumerate(('{"build_commit": "x", "counts": {}, "pending": {}, "pending": {}, "asks": {}, '
                                      '"decided": {}}',
                                      '{"build_commit": "x", "counts": {}, "pending": {"2": "a", "2": "b"}, "asks": {}, '
                                      '"decided": {}}',
                                      '{"build_commit": "x", "counts": {}, "pending": {}, "asks": {"docs/asks/a.md": '
                                      '{"2": "a", "2": "b"}}, "decided": {}}')):
                (pathlib.Path(td) / f"r{i}.json").write_text(body, encoding="utf-8")
                out.append(err(lambda: load_record(pathlib.Path(td) / f"r{i}.json")).startswith("ValueError"))
        return out

    case("a record with a repeated key is refused", _repeated_key, [True, True, True])

    # (Moved from `backlog_status.py`'s suite, its case 3.28.)
    def _canonical():
        out = []
        bodies = ({"asks": {"./docs/asks/x.md": {}, "docs/asks/x.md": {}}}, {"asks": {"docs\\asks\\x.md": {}}},
                  {"decided": {"2": "./docs/asks/x.md"}}, {"asks": {B: {}, A: {}}})
        with tempfile.TemporaryDirectory() as td:
            for i, extra in enumerate(bodies):
                f = pathlib.Path(td) / f"c{i}.json"
                f.write_text(json.dumps(rec(**extra)), encoding="utf-8")
                if i < 3:
                    e = err(lambda: load_record(pathlib.Path(td) / f"c{i}.json"))
                    bad = "docs\\asks\\x.md" if i == 1 else "./docs/asks/x.md"
                    out.append((e.startswith("ValueError"), bad in e))
                else:
                    out.append(list(load_record(f)["asks"]))
        return out

    case("a record holding a non-canonical or doubled ask path is refused", _canonical,
         [(True, True), (True, True), (True, True), [B, A]])

    # `norm_ask_path` at each spelling one path can take, and at a second path (two distinct inputs).
    case("an ask path is normalised to one spelling, and a path outside the repository is refused",
         lambda: ([norm_ask_path(p) for p in ("./docs/asks/x.md", str(ROOT / "docs/asks/x.md"), "docs/asks/x.md",
                                               "docs\\asks\\x.md", "docs/asks/sub/../y.md")],
                  [err(lambda: norm_ask_path(p)).startswith("ValueError") for p in ("/elsewhere/x.md", "../x.md")],
                  norm_ask_path("./docs/asks/z.md")),
         (["docs/asks/x.md"] * 4 + ["docs/asks/y.md"], [True, True], "docs/asks/z.md"))

    # Behaviour 9 too: beside no record the import does not raise and no row is pending.
    def _found_from_script():
        probe = ("import sys; sys.path.insert(0, sys.argv[1]); import backlog_vocab as b; "
                 "print(b.RECORD_PATH.resolve()); "
                 "print('EVERY_ROW' if b.PENDING is b.EVERY_ROW else sorted(b.PENDING.items()))")
        with tempfile.TemporaryDirectory() as t, tempfile.TemporaryDirectory() as d, \
                tempfile.TemporaryDirectory() as t2:
            ts, t2s = pathlib.Path(t) / "scripts", pathlib.Path(t2) / "scripts"
            for s in (ts, t2s, pathlib.Path(d) / "scripts"):
                s.mkdir()
            for s in (ts, t2s):
                (s / "backlog_vocab.py").write_bytes(here.read_bytes())
            (t2s / "fixture_git.py").write_bytes((here.parent / "fixture_git.py").read_bytes())
            (ts / "backlog-status-migration.json").write_text(json.dumps(rec(pending={"3": "aaaaaaaaaaaa"})),
                                                              encoding="utf-8")
            decoy = json.dumps(rec(pending={"4": "bbbbbbbbbbbb"}))
            for f in (pathlib.Path(d) / "backlog-status-migration.json",
                      pathlib.Path(d) / "scripts" / "backlog-status-migration.json"):
                f.write_text(decoy, encoding="utf-8")
            outs = [subprocess.run([sys.executable, "-c", probe, str(s)], cwd=d, capture_output=True, text=True,
                                   timeout=120) for s in (ts, t2s)]
            want = str((ts / "backlog-status-migration.json").resolve())
            lines = [p.stdout.split("\n") for p in outs]
            return (lines[0][0] == want, lines[0][1], [p.returncode for p in outs], lines[1][1])

    case("the record is found from the script, not the current directory", _found_from_script,
         (True, "[(3, 'aaaaaaaaaaaa')]", [0, 0], "[]"))

    # Explain wave 4 cut 3: what `PENDING` is, beside each state of the record file.
    def _beside(*records):
        """`PENDING` as a child reads it from a copy of this file, once for each of `records`: the bytes of the record
        file beside the copy, a path that a link in its place names, `dict` for a folder in its place, or None for no
        file. An import that raises answers with the exception's type."""
        probe = ("import sys; sys.path.insert(0, sys.argv[1])\n"
                 "try:\n"
                 "    import backlog_vocab as b\n"
                 "    print(b.PENDING)\n"
                 "except Exception as e:\n"
                 "    print(type(e).__name__)\n")
        said = []
        for body in records:
            with tempfile.TemporaryDirectory() as td:
                (pathlib.Path(td) / "backlog_vocab.py").write_bytes(here.read_bytes())
                beside = pathlib.Path(td) / "backlog-status-migration.json"
                if isinstance(body, pathlib.Path):
                    beside.symlink_to(body)
                elif body is dict:
                    beside.mkdir()
                elif body is not None:
                    beside.write_bytes(body)
                p = subprocess.run([sys.executable, "-c", probe, td], cwd=td, capture_output=True, text=True,
                                   timeout=120)
            said.append(p.stdout.strip() if p.returncode == 0 else f"rc {p.returncode}: {p.stderr[-200:]}")
        return said

    def _pins(**pending) -> bytes:
        return json.dumps(rec(pending={k[1:]: v for k, v in pending.items()})).encode("utf-8")

    case("explain wave 4 cut 3: no record file, no row is pending", lambda: _beside(None), ["{}"])
    case("explain wave 4 cut 3: a record file decides as before",
         lambda: _beside(_pins(n3="aaaaaaaaaaaa", n5="bbbbbbbbbbbb"),
                         _pins(n4="cccccccccccc", n6="dddddddddddd", n9="eeeeeeeeeeee")),
         ["{3: 'aaaaaaaaaaaa', 5: 'bbbbbbbbbbbb'}", "{4: 'cccccccccccc', 6: 'dddddddddddd', 9: 'eeeeeeeeeeee'}"])
    case("explain wave 4 cut 3: a record with nothing pending, and an empty file, are as today",
         lambda: _beside(_pins(), b"", b'{"asks": {}, "decided": {}}', b'{"pending": {"3": "a"}, "pending": {}}'),
         ["{}", "JSONDecodeError", "KeyError", "ValueError"])

    def _linked():
        with tempfile.TemporaryDirectory() as td:
            real = pathlib.Path(td) / "real.json"
            real.write_bytes(_pins(n8="ffffffffffff"))
            return _beside(real, pathlib.Path(td) / "gone.json")

    case("explain wave 4 cut 3: a link in the record's place is read, and one that leads nowhere raises", _linked,
         ["{8: 'ffffffffffff'}", "FileNotFoundError"])
    case("explain wave 4 cut 3: a folder in the record's place raises, and is not an absent record",
         lambda: _beside(dict, None), ["IsADirectoryError", "{}"])

    # With no record nothing is pending, so our own could be lost with every page unchanged: this case is what says so.
    own = "explain wave 4 cut 3: our own record file is present"
    if fixture_git.is_source_repository(ROOT):
        case(own, lambda: (RECORD_PATH.is_file(), len(load_record(RECORD_PATH)["decided"]) > 0), (True, True))
    else:
        fixture_git.not_run(own, f"{ROOT.name} is not this repository (it holds no {fixture_git.SOURCE_MARKER})")

    # Contract (e): run as `__main__` (this suite is), this object is the one `import backlog_vocab` returns, so a
    # binding entered here is what every importer reads.
    def _main_alias():
        import importlib
        pins = {7: "aaaaaaaaaaaa"}
        me = sys.modules[__name__]
        with bound_pending(pins):
            seen = importlib.import_module("backlog_vocab").PENDING
        return sys.modules.get("backlog_vocab") is me, seen == pins

    case("run as __main__, this module is the one backlog_vocab, and a binding entered here is what an importer "
         "reads", _main_alias, (True, True))

    # `bound_pending` restores on a raise; `is_pending` and `row_pin` at two distinct inputs each.
    def _bound_and_pinned():
        l7, l8 = "| 7 | **T7** | x |", "| 8 | **T8** | y |"
        before = PENDING
        try:
            with bound_pending({"7": row_pin(l7)}):
                inside = (is_pending(7, l7), is_pending(7, l8), is_pending(8, l8), sorted(PENDING))
                raise KeyError("body")
        except KeyError:
            pass
        with bound_pending(EVERY_ROW):
            every = (is_pending(7, l7), is_pending(8, l8))
        return (inside, every, PENDING is before, row_pin(l7) != row_pin(l8), row_pin(l7 + "  ") == row_pin(l7),
                len(row_pin(l8)))

    case("bound_pending restores on a raise, and is_pending reads the pinned bytes of a listed row",
         _bound_and_pinned, ((True, False, False, [7]), (True, True), True, True, True, 12))

    not_run = fixture_git.report_not_run()
    print(f"\n{ok}/{ok + fail} passed")
    if ok + fail + not_run != 13:
        print(f"  [DRIFT] the docstring declares 13 cases; the suite ran {ok + fail}, with {not_run} NOT RUN")
        return 1
    return fixture_git.suite_rc(ok, ok + fail, not_run)


if __name__ == "__main__":
    if "--self-test" in sys.argv:
        sys.exit(_self_test())
    print(__doc__)
    sys.exit(2)
