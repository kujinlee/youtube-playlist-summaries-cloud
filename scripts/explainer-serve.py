#!/usr/bin/env python3
"""Serve ~/explainers over localhost so an explainer can talk back to the session.

WHY THIS EXISTS
---------------
`/explain-diff` writes a self-contained HTML file and opens it with `file://`. That is the most
isolated context a browser has, and it cost two things, both measured on 2026-08-12/13:

  1. NO CHANNEL. A `file://` page cannot reach the session. The first attempt at a "Send" button
     downloaded a Markdown file instead — and `~/Downloads` turns out to be blocked from this agent
     by macOS privacy protection (`Operation not permitted`), so the questions landed somewhere
     unreadable. The channel was built by assuming both halves and verifying only the first.

  2. NO VERIFICATION. Chrome's automation refuses `file://` URLs, so the page could not be driven,
     clicked, or read. FOUR rounds of defects shipped in the question tray — no send affordance, a
     button squeezed to a sliver by a flex row, an Enter handler referencing a variable declared
     below it, and the dead download channel — and every one was found by the reader, because the
     author could not execute the page.

Over `http://127.0.0.1` both problems dissolve. The page can POST; the browser automation can drive
it. Nothing about the HTML changes: it stays a self-contained artifact that still works from
`file://` in five years, and its Send button falls back to the clipboard when nothing is listening.
Progressive enhancement, not a dependency.

THE ONE-CLICK URL
-----------------
    http://127.0.0.1:7391/latest

Redirects to the most recently modified DATED explainer. Bookmark it once; it always points at the
newest one, so no filename ever has to be copied again. `/` lists them all, newest first.

STANDING PAGES — a fixed url for a page that is rewritten, not re-created
------------------------------------------------------------------------
    http://127.0.0.1:7391/backlog-table        ← scripts/gen-backlog-page.py
    http://127.0.0.1:7391/work-lines-archive   ← FROZEN: the retired work-lines page (backlog #389);
                                                  `/work-lines` redirects here
    http://127.0.0.1:7391/goal-tree            ← scripts/goal-tree.py

Some pages are not a snapshot of a moment but a live view of something in the repo, regenerated in
place. They are recognised by their filename carrying NO date, and they get two things:

  * an extensionless url — `/backlog-table` serves `backlog-table.html` (one rule, not a route per
    page, and it goes through the same `safe_path`, so it can reach nothing new);
  * exclusion from `/latest`. This is the load-bearing half. A standing page is rewritten whenever
    its source changes, so it is almost always the newest file on disk — and without this rule
    regenerating it would silently steal the bookmark that is meant to point at the newest brief.

They still appear on `/`, and the injected live-reload client still refreshes an open tab when the
file is rewritten — so regenerating the backlog view updates a tab someone is already reading.

ONE PORT, NOT TWO. A second server for standing pages would be a second process to remember to
start, and a reboot already stops this one. The paths do not collide.

SECURITY, DELIBERATE AND NARROW
-------------------------------
An explainer quotes private source and internal reasoning, so:

  * binds 127.0.0.1 ONLY — never 0.0.0.0, so nothing off this machine can reach it;
  * serves ~/explainers and nothing else — every resolved path is re-checked to be inside it, so
    `..` traversal cannot escape even if the URL parser is fooled;
  * serves only .html/.md/.css/.js/.svg/.png;
  * caps a POSTed question body, and appends it as data — never executes or renders it.

THREAT MODEL — who the server defends against (Phase 6, 2026-12-04;
docs/reviews/architecture-review-2026-12-04-transcript-page-module-loader.md §1). IN SCOPE: a REQUEST that
causes code to load or a file to be read outside its allow-list — nothing a client sends may choose what code
runs or what is read — and accidents (a registered file absent, a module that fails to load, a name that is a
directory). OUT OF SCOPE, stated and not defended: a process running as the same user that creates, swaps or
links paths under scripts/ or scripts/__pycache__ at any time; it can already edit this server. Every ACCEPTED
RESIDUAL comment in this file points here rather than restating it. Wrong if any principal can write under
scripts/ (or its __pycache__) but NOT this file — then containment is a boundary and every load needs it.

USAGE
-----
    python3 scripts/explainer-serve.py            # start (no-op if OUR server is already running)
    python3 scripts/explainer-serve.py --status
    python3 scripts/explainer-serve.py --stop
    python3 scripts/explainer-serve.py --self-test   # 579 cases in 6 shard processes (backlog #822), binds only ephemeral ports and SUITE_PORTS, never 7391

EXIT CODES: 0 done (or already serving / not running); 1 not running (`--status`), a fork whose child never
proved this start's token (the parent reaps it; the FAIL line names `<ROOT>/.serve.log` only when nothing holds the
port — when another program does, it says so instead), or a `--stop` the server accepted but that still held the
port after STOP_WAIT s (the FAIL line names `.serve.log`); 2 a bad `EXPLAINER_SERVE_PORT` or a broken page
registration; 3 (`RC_NOT_OURS`, backlog #631) what the command would act on — the port for
start/status, the pidfile's pid for stop — is NOT PROVEN to be this server, and NOTHING WAS TOUCHED. That includes
an explainer-serve started by code older than `/__whoami`: it cannot prove itself, so it gets 3 like any other
program, and the message names its pid and, when `lsof` names exactly one listener, `kill <pid>`. A caller that
gets 3 puts the choice to the user (another port via `EXPLAINER_SERVE_PORT`, or the user frees the port); it never
stops the other program. Who is "ours" is BOUND, never claimed or inferred: the listener's `GET /__whoami?nonce=…`
must PROVE (an HMAC of the asker's fresh nonce) the token this root's start recorded in `.serve.<port>.token`; the
token itself is never served (backlog #748). `--stop` sends no signal at all: it POSTs `/__stop`, signed with that
token, and the server stops itself. Nothing else — not `lsof`, `ps`, argv, or a pidfile without a token — ever
decides "ours".

NOT a ratchet, and deliberately not claiming to be. An earlier draft of this docstring said it was
"a ratchet in the sense scripts/check-ratchet-contract.py means" — which was FALSE: that script
discovers by globbing `scripts/check-*.py`, so this file is never even read, and the claim went
unchecked for the same reason every other claim about a neighbour's behaviour has tonight. It is a
tool, not a gate; it keeps the two contract rules (a --self-test exists, no `except` returns 0)
because they are good practice, not because anything enforces them here.
"""
from __future__ import annotations

import argparse
import ast
import contextlib
import datetime as _dt
import errno
import fcntl
import hashlib
import hmac
import http.server
import importlib.util
import inspect
import io
import json
import os
import pathlib
import posixpath
import re
import shlex
import secrets
import select
import signal
import socket
import stat
import subprocess
import tempfile
import threading
import time
import sys
import urllib.parse
from typing import Callable, NamedTuple

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import ask_answerer  # noqa: E402
import page_chrome  # noqa: E402
import page_markup  # noqa: E402

# backlog #627: an agent's PREVIEW server serves its own worktree's pages on a port of its own —
# `EXPLAINER_SERVE_ROOT=<worktree>/docs/explainers EXPLAINER_SERVE_PORT=7419 python3 scripts/explainer-serve.py`.
# Unset, both are what they always were: port 7391 and `~/explainers` (the main checkout's pages).


def port_from(raw: str) -> tuple[int, str]:
    """PURE. (port, error) for an `EXPLAINER_SERVE_PORT` value: blank is 7391; anything but an integer in
    1..65535 is an ERROR, said by every mode but `--self-test` — never a traceback at import (r1 Claude F9)."""
    v = raw.strip()
    if not v:
        return 7391, ""
    bad = f"EXPLAINER_SERVE_PORT={raw[:40]!r} is not a port (an integer 1..65535). NOT STARTED."
    # r2 CODEX m4: `str.isdigit` is true of '²' and of every Unicode digit, and `int()` refuses a string past
    # Python's conversion limit (4,300 digits) — so the shape is checked in ASCII, and `int()`'s refusal is caught.
    if not (v.isascii() and v.isdigit()):
        return 7391, bad
    try:
        n = int(v)
    except ValueError:
        return 7391, bad
    if not 1 <= n <= 65535:
        return 7391, bad
    return n, ""


PORT, PORT_ERROR = port_from(os.environ.get("EXPLAINER_SERVE_PORT", ""))
HOST = "127.0.0.1"
ROOT = (pathlib.Path(os.environ["EXPLAINER_SERVE_ROOT"].strip()).expanduser()
        if os.environ.get("EXPLAINER_SERVE_ROOT", "").strip() else pathlib.Path.home() / "explainers")
_IMPORT_ROOT = ROOT      # as this process found it: regen-pages' suite never writes a marker here (Task 11 r1)
# ⟳ backlog #631 r1 X6: the pidfile is keyed by PORT, not only by root. One root served on two ports (which the
# exit-3 advice, `EXPLAINER_SERVE_PORT=<other>`, makes an ordinary state) used to share ONE pidfile, so the second
# start overwrote the first's and neither server could be stopped. It still holds a bare pid, so the gone-checkout
# 404's pasteable `kill "$(cat <pidfile>)"` keeps working with no checkout present. The start's random TOKEN lives
# beside it in `.serve.<port>.token` (JSON {pid, port, token}, mode 0600): `/__whoami` echoes it, and only an
# answer carrying it is OUR server. ⟳ Phase 6 (architecture-review-2026-11-27-explainer-identity): the legacy
# `.serve.pid` that older code wrote is NOT READ by anything — a bare pid with no token proves nothing.
DEFAULT_PORT = 7391


def pidfile_for(root: pathlib.Path, port: int) -> pathlib.Path:
    return root / f".serve.{port}.pid"


def tokenfile_for(root: pathlib.Path, port: int) -> pathlib.Path:
    return root / f".serve.{port}.token"


PIDFILE = pidfile_for(ROOT, PORT)
TOKENFILE = tokenfile_for(ROOT, PORT)
QUESTIONS = ROOT / "questions.md"
MAX_BODY = 64 * 1024

SCRIPTS = pathlib.Path(__file__).resolve().parent
# The repo this server was started from — NOT the served root. `/_stale` compares a page in
# ROOT (~/explainers) against the source it was built from, which lives here. Derived from
# __file__ rather than cwd for the reason the sibling generators record: a check that works
# only because of where the caller stood is a check that will one day stand somewhere else.
REPO = SCRIPTS.parent
REGEN_TIMEOUT = 300
# ⟳ plan Task 3 (backlog #762, spec §8 Q1-A): the three page tables — `REGENERABLE`, `PAGE_SOURCES` and this
# one — are the REGISTERED runner's literals, copied in by `register_pages` at `start`. Empty until then, and
# empty in an install that registers no runner. A page's own bound (backlog #497) lives with its table in
# the runner. Filled IN PLACE, never rebound, so every reader holds the one dict.
REGEN_TIMEOUTS: dict[str, float] = {}
# ⟳ review r1 (Codex Medium 3 = Claude L1): the LARGEST bound a registered runner may give a page, in seconds. A
# bound is handed to `Lock.acquire(timeout=…)` and added to the monotonic clock, so a value past what the platform's
# time_t holds (1e12, or a literal 1e999 that is infinity) raised OverflowError at the press and the click got no
# answer. One hour: at least the server's own default (REGEN_TIMEOUT, 300 s) and the real runner's 60 s, so neither
# is ever refused, and far below `threading.TIMEOUT_MAX`. A rebuild a reader would wait longer than an hour for is
# not a click's rebuild.
REGEN_TIMEOUT_MAX = 3600
# ⚠ The ONLY pages `POST /regenerate` may rebuild. A dict of LITERALS, deliberately: the
# caller names a key, never a path or an argument, so nothing it sends reaches the
# command line. Adding a page here is a visible act; resolving one from the request
# would not be. Backlog #77.
# ⚠ ThreadingHTTPServer, so two tabs pressing Refresh really do run concurrently — Codex
# Medium. One lock PER PAGE: two rebuilds of the same target would race on its output
# file, while rebuilding two DIFFERENT pages at once is harmless and stays parallel.
REGEN_LOCKS: dict[str, "threading.Lock"] = {}
REGEN_LOCKS_GUARD = threading.Lock()
# backlog #408: a Refresh press runs the generator THROUGH the registered runner (`--page <key>`), never
# directly. Its path, set by `register_pages`; None when no runner is registered.
PAGE_RUNNER: pathlib.Path | None = None
# The transcript browser's module, by the path the registration's optional "transcripts" key names; None when no such
# key is registered. It is NEVER imported by a name this file spells: a server installed without it (explain wave 1)
# answers its two routes 404 `not installed: transcripts`, as an absent generator is `not installed`.
TRANSCRIPT_MODULE: pathlib.Path | None = None
# Seconds a timed-out runner gets, after SIGTERM, to kill its generators, remove its tree and exit.
REGEN_GRACE = 15
# Seconds the pipes are drained after SIGKILL before they are CLOSED (review r2 F4): a descendant that left the
# group (`setsid`) can hold them open for ever, and EOF is never waited for past this bound.
REGEN_DRAIN = 2


def _signal_group(pgid: int, sig: int) -> None:
    try:
        os.killpg(pgid, sig)
    except (ProcessLookupError, PermissionError):
        pass


def _reap_killed(p: subprocess.Popen) -> None:
    """After SIGKILL to `p`'s group: drain its pipes for at most REGEN_DRAIN s, then CLOSE them and reap `p`
    itself, without waiting for EOF from a descendant outside the group (review r2 F4 — an unbounded
    `communicate()` here waited 3.08 s, and for ever, on one)."""
    try:
        p.communicate(timeout=REGEN_DRAIN)
    except subprocess.TimeoutExpired:
        for f in (p.stdout, p.stderr):
            try:
                f.close()
            except OSError:
                pass
        try:
            p.wait(timeout=REGEN_DRAIN)
        except subprocess.TimeoutExpired:
            pass                                       # SIGKILLed already; nothing more can be sent


def run_in_group(argv: list[str], *, timeout: float) -> subprocess.CompletedProcess:
    """`subprocess.run(argv, capture_output=True, text=True, timeout=timeout)`, with the runner in a process
    group of its own (backlog #408, review r1 X3). On a timeout the GROUP gets SIGTERM — the runner's handler
    then kills its generators' groups, removes its tree and closes its lock — and SIGKILL only after
    REGEN_GRACE s; then the timeout is raised as before. Before this a timeout SIGKILLed the runner alone, so
    its generator ran on while the lock it was built under was released. ⚠ The 504 therefore comes up to
    REGEN_GRACE s after the click's bound when the runner is slow to stop, plus at most 2 x REGEN_DRAIN s for
    a descendant that left the group and holds the pipes (`_reap_killed`). ⚠ BOUND: such a descendant is not
    killed, only no longer waited for — the same bound `regen-pages.py` states."""
    p = subprocess.Popen(argv, stdout=subprocess.PIPE, stderr=subprocess.PIPE, stdin=subprocess.DEVNULL,
                         text=True, start_new_session=True)
    try:
        out, err = p.communicate(timeout=timeout)
    except subprocess.TimeoutExpired:
        _signal_group(p.pid, signal.SIGTERM)
        try:
            p.communicate(timeout=REGEN_GRACE)
        except subprocess.TimeoutExpired:
            _signal_group(p.pid, signal.SIGKILL)
            _reap_killed(p)
        raise
    except BaseException:
        _signal_group(p.pid, signal.SIGKILL)
        _reap_killed(p)
        raise
    return subprocess.CompletedProcess(argv, p.returncode, out, err)


# What a Refresh press runs the runner with. A module name, so the suite can stand in for it.
REGEN_EXEC = run_in_group
# ⚠ The ONLY pages `POST /regenerate` may rebuild, and what `/_stale` watches for each — the registered
# runner's literal tables (see `register_pages`). Still a dict of literals mapping to nothing but a script
# name: the runner's source is read with `ast`, never run, and a value that is not a bare `*.py` name refuses
# the registration. Adding a page is still a visible act — an edit to the runner's literal table.
REGENERABLE: dict[str, str] = {}
PAGE_SOURCES: dict[str, list[str]] = {}
REGISTRATION = "explainer-pages.json"
_BARE_PY = re.compile(r"[A-Za-z0-9_.-]+\.py")


class BadRegistration(ValueError):
    """`scripts/explainer-pages.json` fails the trust rule (plan Task 3, spec §5). Its text names the file."""


def _bad(reason: str) -> BadRegistration:
    return BadRegistration(f"scripts/{REGISTRATION}: {reason}")


_TABLES = ("REGENERABLE", "PAGE_SOURCES", "REGEN_TIMEOUTS")
# Methods that change a dict or a list in place — a call of one on a table, or on a value inside it, is a write.
_MUTATORS = frozenset({"update", "pop", "popitem", "clear", "setdefault", "append", "extend", "insert", "remove",
                       "sort", "reverse", "__setitem__", "__delitem__", "__ior__", "__iadd__"})


def _root_name(node: ast.AST) -> str | None:
    """The name an attribute / subscript chain hangs from: `REGENERABLE` for `REGENERABLE["a"].x[0]`."""
    while isinstance(node, (ast.Attribute, ast.Subscript)):
        node = node.value
    return node.id if isinstance(node, ast.Name) else None


def _table_writes(tree: ast.Module, keep: dict[str, ast.Assign]) -> list[str]:
    """⟳ review r1 (Claude L4): every write to a table OTHER than its one module-level literal assignment `keep`.
    The server reads only that literal, so any other write — a subscript or augmented assignment, a second
    assignment, a rebinding inside a function, a `del`, an in-place method call — would let the runner hold a table
    at run time that differs from the one registered. ⟳ review r2 (Codex Low 4): a table NAMED as a string constant
    (`setattr(m, "REGENERABLE", …)`, `globals()["REGENERABLE"] = …`, `vars()["PAGE_SOURCES"].clear()`) or as a keyword
    (`globals().update(REGENERABLE=…)`) anywhere is refused too — those spellings write a table the walk cannot
    follow, and a runner has no other reason to spell one. ⚠ BOUND: a write through an alias (`t = REGENERABLE;
    t["x"] = …`) or a name built at run time (`"REGEN" + "ERABLE"`) is not seen; the runner re-checks the key it
    is given at run time."""
    out, kept = [], {id(a.targets[0]) for a in keep.values()}
    for node in ast.walk(tree):
        if id(node) in kept:
            continue
        if isinstance(node, (ast.Name, ast.Attribute, ast.Subscript)) and isinstance(node.ctx, (ast.Store, ast.Del)):
            root = _root_name(node)
        elif isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute) and node.func.attr in _MUTATORS:
            root = _root_name(node.func.value)
        elif isinstance(node, ast.alias):
            root = node.asname or node.name
        elif isinstance(node, ast.Constant) and isinstance(node.value, str):
            root = node.value
        elif isinstance(node, ast.keyword):
            root = node.arg
        else:
            continue
        if root in _TABLES:
            out.append(f"{root} (line {getattr(node, 'lineno', '?')})")
    return out


def _runner_tables(source: str, name: str) -> tuple[dict, dict, dict]:
    """The runner's three tables, read from its SOURCE with `ast` — never executed. Only MODULE-LEVEL plain
    assignments count: a marker or a table assigned inside a function or a branch is not the runner's."""
    try:
        tree = ast.parse(source)
    except (SyntaxError, ValueError, RecursionError, MemoryError) as e:
        # ⟳ review r1 (Codex Medium 2 = Claude M1): a source nested past the parser's stack is a refusal too
        raise _bad(f"the runner {name} does not parse ({type(e).__name__})") from None
    found: dict[str, ast.expr] = {}
    assigns: dict[str, ast.Assign] = {}
    for node in tree.body:
        if isinstance(node, ast.Assign) and len(node.targets) == 1 and isinstance(node.targets[0], ast.Name):
            # the LAST plain assignment is the one read; any earlier one is then a write `_table_writes` refuses
            found[node.targets[0].id] = node.value
            assigns[node.targets[0].id] = node
    marker = found.get("EXPLAINER_PAGE_RUNNER")
    if not (isinstance(marker, ast.Constant) and marker.value is True):
        raise _bad(f"{name} is not a page runner — it has no module-level `EXPLAINER_PAGE_RUNNER = True`")
    try:
        writes = _table_writes(tree, {k: v for k, v in assigns.items() if k in _TABLES})
    except RecursionError:
        raise _bad(f"the runner {name} is nested too deeply to read") from None
    if writes:
        raise _bad(f"the runner {name} writes its tables outside their literals: {', '.join(writes)}")
    tables = []
    for want in _TABLES:
        if want not in found:
            raise _bad(f"the runner {name} has no module-level literal {want}")
        try:
            value = ast.literal_eval(found[want])
        except (ValueError, TypeError, SyntaxError, MemoryError, RecursionError):
            raise _bad(f"the runner {name}'s {want} is not a literal") from None
        if not isinstance(value, dict):
            raise _bad(f"the runner {name}'s {want} is not a dict")
        tables.append(value)
    table, sources, timeouts = tables
    if not table:
        raise _bad(f"the runner {name}'s REGENERABLE is empty")
    for key, script in table.items():
        if not (isinstance(key, str) and key and isinstance(script, str) and _BARE_PY.fullmatch(script)):
            raise _bad(f"the runner {name}'s REGENERABLE maps {key!r} to {script!r}, not a bare script name")
        # ⟳ backlog #966 r1 (Codex Medium = Claude I4): a registered page is a STANDING page, listed in the index's
        # block; a dated key would be listed there AND in the dated list, so it is refused here, at the one place
        # the table is read
        if DATED.match(key):
            raise _bad(f"the runner {name}'s REGENERABLE key {key!r} is a dated name (YYYY-MM-DD-…): a registered "
                       "page is a standing page, rewritten at one address, and a dated one would be listed twice")
    for key, srcs in sources.items():
        if not (isinstance(key, str) and isinstance(srcs, list) and all(isinstance(x, str) for x in srcs)):
            raise _bad(f"the runner {name}'s PAGE_SOURCES maps {key!r} to {srcs!r}, not a list of paths")
        # ⟳ review r1 (Claude L3): a source belongs to a registered page, and is a path INSIDE the repository
        if key not in table:
            raise _bad(f"the runner {name}'s PAGE_SOURCES names {key!r}, which is not a REGENERABLE key")
        for x in srcs:
            if not x or x.startswith("/") or "\\" in x or ".." in x.split("/"):
                raise _bad(f"the runner {name}'s PAGE_SOURCES path {x!r} for {key!r} is not repo-relative "
                           "(absolute, empty, or with ..)")
    for key, secs in timeouts.items():
        # ⟳ review r1 (Codex Medium 3 = Claude L1): `0 < secs <= REGEN_TIMEOUT_MAX` also refuses infinity, and
        # compares a huge int exactly (no float conversion, so no OverflowError here either)
        if not (isinstance(key, str) and isinstance(secs, (int, float)) and not isinstance(secs, bool)
                and 0 < secs <= REGEN_TIMEOUT_MAX):
            raise _bad(f"the runner {name}'s REGEN_TIMEOUTS maps {key!r} to {secs!r}, not a number of seconds "
                       f"in (0, {REGEN_TIMEOUT_MAX}]")
    return table, sources, timeouts


def _resolved_inside(path: pathlib.Path, scripts: pathlib.Path) -> pathlib.Path | None:
    """⟳ review r1 (Codex High = Claude L2): the path `path` RESOLVES to when that is a regular file directly in
    `scripts` — the spec's "must resolve to a file in the server's own scripts/ directory" — else None. `is_file()`
    alone follows a symlink, so a name in scripts/ pointing outside it was read at registration and run at Refresh.
    A symlink whose target is itself in scripts/ is that file and passes. ⟳ review r2 (Codex High 2): the resolved
    path is RETURNED so a caller uses what was checked, never the name it started from."""
    try:
        real = path.resolve(strict=True)
        return real if real.is_file() and real.parent == scripts.resolve(strict=True) else None
    except (OSError, RuntimeError):
        return None


def _resolves_inside(path: pathlib.Path, scripts: pathlib.Path) -> bool:
    return _resolved_inside(path, scripts) is not None


def register_pages(scripts: pathlib.Path = SCRIPTS) -> str | None:
    """Plan Task 3 (backlog #762, spec §5, §8 Q1-A): read `scripts/explainer-pages.json`, the one place an install
    names its page runner, and fill the three page tables from that runner's literals. Returns the runner's bare
    name, or None — the tables empty — when no registration is installed. ⛔ Everything is checked BEFORE
    anything is written, so a refused registration leaves the tables as they were; the runner is never run.
    `start` calls this once: a running server keeps what it registered.
    An optional `"transcripts"` key names the transcript browser's module under the runner's trust rule (a bare
    `.py` name; when present in scripts/, a regular file resolving inside it). ABSENT from scripts/ is not a
    refusal: that install simply has no transcript browser, and its routes answer `not installed`."""
    global PAGE_RUNNER, TRANSCRIPT_MODULE
    reg = scripts / REGISTRATION
    if not reg.exists() and not reg.is_symlink():
        for t in (REGENERABLE, PAGE_SOURCES, REGEN_TIMEOUTS):
            t.clear()
        PAGE_RUNNER = None
        TRANSCRIPT_MODULE = None
        return None
    try:
        data = json.loads(reg.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, ValueError, RecursionError, MemoryError) as e:
        # ⟳ review r1 (Codex Medium 2 = Claude M1): nesting past the decoder's stack is a refusal, not a traceback
        raise _bad(f"cannot be read as JSON ({type(e).__name__})") from None
    if not (isinstance(data, dict) and "runner" in data and set(data) <= {"runner", "transcripts"}):
        raise _bad('must be a JSON object with the key "runner" and, optionally, "transcripts" — no other key')
    name = data["runner"]
    if not (isinstance(name, str) and _BARE_PY.fullmatch(name) and "/" not in name and os.sep not in name):
        raise _bad(f"runner {name!r} is not a bare script name (`[A-Za-z0-9_.-]+.py`)")
    runner = scripts / name
    if not _resolves_inside(runner, scripts):
        raise _bad(f"runner {name} is not a file in scripts/ (absent, not a regular file, or resolving outside it)")
    try:
        source = runner.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as e:
        raise _bad(f"the runner {name} cannot be read ({type(e).__name__})") from None
    table, sources, timeouts = _runner_tables(source, name)
    transcripts = None
    if "transcripts" in data:
        tname = data["transcripts"]
        if not (isinstance(tname, str) and _BARE_PY.fullmatch(tname) and "/" not in tname and os.sep not in tname):
            raise _bad(f"transcripts {tname!r} is not a bare script name (`[A-Za-z0-9_.-]+.py`)")
        transcripts = scripts / tname
        if (transcripts.exists() or transcripts.is_symlink()) and not _resolves_inside(transcripts, scripts):
            raise _bad(f"transcripts {tname} is not a file in scripts/ (not a regular file, or resolving outside it)")
    for t, new in ((REGENERABLE, table), (PAGE_SOURCES, sources), (REGEN_TIMEOUTS, timeouts)):
        t.clear()
        t.update(new)
    PAGE_RUNNER = runner
    TRANSCRIPT_MODULE = transcripts
    return name


# ⛔ THE DIRECTORIES A PAGE MAY DECLARE AS A SOURCE, BY NAME (dashboard-retire S1). Every other source must be
# a real file, as before: admitting "any directory" would let `docs` be declared and called covered. A directory
# source's time is the newest of the directory itself (an ask added or removed) and its `*.md` children, one
# level (an answer appended in place moves only the file) — see `source_mtime`.
DIR_SOURCES = frozenset({"docs/asks"})


def source_mtime(path: pathlib.Path, rel: str | None = None) -> tuple[int, str]:
    """(st_mtime_ns, the path that holds it). For a file, its own. For a directory, the maximum over the directory
    and its `*.md` children, one level, so `/_stale` can NAME the ask that moved. `rel` is the label for `path`
    (the repo-relative source as PAGE_SOURCES spells it); a child's label is `rel/<name>`."""
    rel = str(path) if rel is None else rel
    own = (path.stat().st_mtime_ns, rel)
    if not path.is_dir():
        return own
    children = [(c.stat().st_mtime_ns, f"{rel}/{c.name}") for c in path.glob("*.md") if c.is_file()]
    return max([own, *children])


def watchable(repo: pathlib.Path, src: str) -> bool:
    """A declared source `/_stale` can read: a real file, or a directory named in DIR_SOURCES. ONE rule, read by the
    handler and by the coverage case (`unwatchable`), so the two cannot disagree about what counts."""
    target = repo / src
    return target.is_file() or (src in DIR_SOURCES and target.is_dir())


def unwatchable(page_sources: dict, repo: pathlib.Path) -> list[str]:
    """Every declared source `watchable` refuses — the coverage case holds this EMPTY for the real map."""
    return [s for ss in page_sources.values() for s in ss if not watchable(repo, s)]
# ⛔ THE ONLY PAGES WITH NO `/_stale` BANNER, and why — the self-test holds this set EQUAL to the
# keys whose source list is empty, so an empty list can never appear on another page silently.
# ⟳ backlog #389: EMPTY now — its one member, the work-lines page, retired. The case below still
# holds this set equal to the pages with no sources, so the next exemption must be named here.
STALE_EXEMPT: dict[str, str] = {}
# ⛔ backlog #493: A FAILED REBUILD LEAVES A MARKER BESIDE THE PAGE, AND `/_stale` ANSWERS "failed" FOR IT.
# Every generator writes through `link_html` only at the end, so a generator that raises keeps the OLD page whole
# — stale, and looking exactly as current as a fresh one. `scripts/regen-pages.py` (the one runner every regen
# hook, the merge hook and the Refresh button go through) writes `<page>.html.regen-failed` when a page was NOT
# rebuilt and removes it when one was; this file only READS it, so the failing generator never has to run for
# the page to say it is behind. A marker OLDER than its page is ignored: something rebuilt the page after it.
REGEN_FAILED_SUFFIX = ".regen-failed"
# ⛔ fix-493 r1 (Codex M1, Claude L6): THE MARKER SITS BESIDE THE FILE THE GENERATOR WRITES — never beside "the
# served root" as such. The WRITERS (regen-pages.py's `mark_pages`, the Refresh timeout below) put it beside
# `generated_page(name)`, and the READER (`/_stale`) looks beside the file it serves. When the two are the same file
# the banner describes that page; when a custom root serves some other file, no marker sits beside it — and none
# should, since no rebuild of it was attempted. ONE rule, "beside the page", and the writer and the reader each apply
# it to the page they hold.
# WHICH file a generator writes: every generator here writes under brief-compose's `served_root` — the root this server
# serves, `ROOT` — so its page is `ROOT / "<page>.html"`, absolute in this process's cwd, and its marker goes there,
# where `/_stale` reads. A page that is not in SERVED_ROOT_PAGES is taken to be in GENERATED_DIR.
# regen-pages' suite holds every generator to `generated_page` by ASKING it (the case "every generator writes its
# page where generated_page says"), with the variable unset and set.
GENERATED_DIR = pathlib.Path.home() / "explainers"
_HOME_GENERATED = GENERATED_DIR      # the real one: the suite redirects GENERATED_DIR and never writes here
# The REGENERABLE pages whose generator writes under the SERVED root (`ROOT`): all four. A literal, held to
# each generator's own answer by regen-pages' suite — so a generator that moves its output turns that case red.
SERVED_ROOT_PAGES = frozenset({"backlog-table", "features", "goal-tree", "goals"})


def generated_page(name: str) -> pathlib.Path:
    """The file a REGENERABLE page's generator writes: `ROOT / <name>.html` (absolute) for a page in
    SERVED_ROOT_PAGES, else GENERATED_DIR / `<name>.html`."""
    if name in SERVED_ROOT_PAGES:
        return pathlib.Path(os.path.abspath(ROOT)) / f"{name}.html"
    return GENERATED_DIR / f"{name}.html"


def failed_marker(page: pathlib.Path) -> pathlib.Path:
    """The ONE spelling of a page's failed-rebuild marker, read by `/_stale` and written by `mark_failed`."""
    return page.with_name(page.name + REGEN_FAILED_SUFFIX)


def mark_failed(page: pathlib.Path, note: str, since_ns: "int | None" = None) -> pathlib.Path:
    """Write `page`'s failed-rebuild marker; the ONE writer (regen-pages.py and the Refresh timeout both call it).
    `since_ns`: back-date the marker to when the failed attempt BEGAN — for a writer that does NOT hold the tree
    lock (a CANNOT RUN, a Refresh timeout), so a rebuild that finished after the attempt began, by anyone, outranks
    it (`rebuild_failed` ignores a marker older than its page) instead of being covered by a late banner (fix-493
    r1, Codex H1 / Claude L3). ⛔ fix-493 r2 (Codex H1): A BACK-DATED WRITE NEVER LOWERS AN EXISTING MARKER'S DATE.
    A marker newer than `since_ns` was written by a LATER failure (only a run that holds the tree lock, after a
    rebuild that succeeded, removes one), so it is left exactly as it is: overwriting it with an older date let a
    page rebuilt in between outrank it and hid that later failure. ⚠ BOUND: the look and the write are not atomic;
    a locked writer landing between them is overwritten (the window is one stat). Raises OSError; inside this
    file's suite, also for the REAL GENERATED_DIR — compared RESOLVED, so a link to it is refused too (r2)."""
    if _IN_SUITE and page.parent.resolve() == _HOME_GENERATED.resolve():
        raise OSError(f"the self-test never writes beside a real generated page ({page})")
    mark = failed_marker(page)
    if since_ns is not None:
        try:
            if mark.stat().st_mtime_ns >= since_ns:
                return mark                    # a later failure's marker: keep its date AND its note
        except FileNotFoundError:
            pass
    mark.write_text(note if note.endswith("\n") else note + "\n", encoding="utf-8")
    if since_ns is not None:
        os.utime(mark, ns=(since_ns, since_ns))
    return mark


def rebuild_failed(page: pathlib.Path) -> bool:
    """True when the page's marker exists and is not older than the page. ⛔ FAILS CLOSED (fix-493 r1, Codex M2): only
    a marker that is ABSENT reads as "no failure"; one that exists but cannot be read (an I/O error, a link loop), or
    a page whose time cannot be read beside a marker, reads as failed — an unknown failure state is never "fresh"."""
    try:
        marked = failed_marker(page).stat().st_mtime_ns
    except FileNotFoundError:
        return False
    except OSError:
        return True
    try:
        return marked >= page.stat().st_mtime_ns
    except OSError:
        return True
# ⛔ A RETIRED PAGE REDIRECTS TO ITS ARCHIVE, AND IS NEVER LISTED (backlog #389). A stale copy of the
# old file may still sit in a checkout's served directory (it was never tracked); serving or listing it
# would present a retired page as current, which is that row's FAILS-IF. ⟳ r1 (both halves): this was a
# map of URL SPELLINGS, and `/%77ork-lines.html` and `/./work-lines.html` served the stale copy, because
# retirement read the raw url while the resolver decoded and normalised it. It is now keyed by the
# CANONICAL page — the file name the resolver would serve, from the root — see `retired_target`.
# ⟳ dashboard-retire S3: the dashboard page retired the same way (spec §4.1, the work-lines precedent).
RETIRED_FILES = {"work-lines.html": "/work-lines-archive", "dashboard.html": "/dashboard-archive"}
_RETIRED_FOLDED = {k.casefold(): v for k, v in RETIRED_FILES.items()}


def stale_verdict(built_ns: int, newest_source_ns: int) -> str:
    """"stale" if the source is newer than the page built from it, else "fresh".

    ⛔ MODULE LEVEL, CALLED BY BOTH THE HANDLER AND THE SUITE. The first draft left this
    comparison inline in the handler and defined a `_stale_verdict` copy inside
    `self_test` — a second implementation of one rule, which would have gone on passing
    after the handler changed. That is the defect this file's siblings spent the day
    removing; writing it into the test of the fix would have been remarkable.

    ⚠ EQUAL IS FRESH, and it is a decision rather than an accident of `>`. A rebuild
    reads the source and then writes the output, so equal timestamps mean the build
    already saw that source. `>=` would make every freshly-built page call itself
    stale, and a banner that is always lit is one nobody reads.
    """
    return "stale" if newest_source_ns > built_ns else "fresh"


def approval_verdict(page_html: str, repo: pathlib.Path | None, page: str = "the page", read=None) -> str:
    """The approval state a walkthrough page shows, read from the Status line of the document it WALKS
    (comprehensibility suite Task 9). One line: `none` | `unread <path>: <why>` | `obsolete <path>` |
    `approved <date[ time]> <path>` | `open <path>`, decided in this order:
      1. the page is not a walkthrough → `none`; a refused `page-type` or `walks` declaration → `unread <page>`;
      2. the walked file is absent, unreadable, or resolves outside `repo` → `unread <path>`;
      3. the document's Status has no state → `unread <path>: Status not readable (…)`;
      4. its state is obsolete → `obsolete <path>`;
      5. `approval()` finds the owner's token at the start of the Status value → `approved …`; otherwise `open <path>`.
    ⚠ An unread state is NEVER `open`: the page then shows a warning and its cards still send, but it does
    not claim a state it could not read. `repo` is the caller's `walk_repo(root, None)`.
    ⟳ 2026-12-09 comp-suite S3 r1: `repo` None (Codex X-M4) — the served root is no project's docs/explainers — is
    `unread`, never a guess at the server's own checkout; `read` (Claude CL-H1), when given, reads the walked path
    from the tree the PAGE was served from (master's objects), raising OSError/ValueError for unread."""
    try:
        kind = page_markup.page_type(page_html)
    except ValueError as exc:
        return f"unread {page}: {exc}"
    if kind != "walkthrough":
        return "none"
    try:
        walked = page_markup.walks(page_html)
    except ValueError as exc:
        return f"unread {page}: {exc}"
    if walked is None:
        return f"unread {page}: a walkthrough names no {page_markup.WALKS_META} document"
    if repo is None:
        return (f"unread {walked}: the served root is not a project's docs/explainers, so there is no repository "
                "to read it from")
    try:
        if read is not None:
            text = read(walked)
        else:
            doc = (repo / walked).resolve()
            if not doc.is_relative_to(repo.resolve()):
                return f"unread {walked}: it resolves outside {repo}"
            text = doc.read_text(encoding="utf-8")
    except (OSError, ValueError) as exc:
        return f"unread {walked}: {exc}"
    state, why = page_markup.parse_status(text)   # THE Status grammar, in a module this server ships with
    if state is None:
        return (f"unread {walked}: Status not readable "
                f"({why or f'no **Status:** line in the first {page_markup.HEAD_LINES} lines'})")
    if state == "obsolete":
        return f"obsolete {walked}"
    when = page_markup.approval(text)
    return f"approved {when} {walked}" if when else f"open {walked}"


def master_reader(copy: pathlib.Path, sha: str):
    """comp-suite S3 r1 (Claude CL-H1): a `read` for `approval_verdict` over master's tree at `sha` in the serve
    copy — the tree a page served from master came from. Only a REGULAR blob is read (`_REGULAR`, as for pages);
    an absent path, a symlink or a git failure raises, so the verdict is `unread`, never the working tree's."""
    def read(walked: str) -> str:
        rc, out = _git_bytes(["ls-tree", "-z", sha, "--", walked], copy)
        if rc != 0:
            raise OSError(f"master's tree at {sha[:12]} cannot be listed (git rc {rc})")
        meta, _, path = out.decode("utf-8", "surrogateescape").rstrip("\0").partition("\t")
        parts = meta.split()
        if len(parts) != 3 or path != walked:
            raise OSError(f"not in master's tree at {sha[:12]}")
        if parts[0] not in _REGULAR:
            raise ValueError(f"master's entry is not a regular file (mode {parts[0]})")
        rc, blob = _git_bytes(["cat-file", "blob", parts[2]], copy)
        if rc != 0:
            raise OSError(f"master's blob {parts[2][:12]} cannot be read (git rc {rc})")
        return blob.decode("utf-8")
    return read


def approval_repo(setup: "SourceSetup") -> pathlib.Path | None:
    """comp-suite S3 r2 (Claude CL2-H1): the repository a walkthrough's `walks` path resolves against on THIS server:
    `walk_repo` over the RESOLVED root — the same resolution `source_setup` gives git — so the default `~/explainers`,
    a symlink whose lexical parent is the home directory, reads the project whose docs/explainers it points at.
    None (`unread`, X-M4) when the root resolves outside any project's docs/explainers, or cannot be resolved and is
    not one lexically.
    ⚠ BOUND (filed, CL2-L6): a project nested inside a larger repository (`sub/docs/explainers/`) resolves here to
    `sub/`, but `master_reader` still reads master's tree from the repository top."""
    return page_markup.walk_repo(resolve_or_none(setup.root) or setup.root, None)


def _js_code_only(js: str) -> str:
    """`js` with `//` line comments removed, so a check about CODE cannot be answered by PROSE.

    ⚠ NAIVE ON PURPOSE — it cuts at the first `//` on each line and knows nothing about string
    literals or block comments. That is sound for `RELOAD_JS` and nothing else, which is why
    `_js_strip_is_sound` asserts the precondition rather than trusting it. A real JS parser here
    would be a second implementation of a language for one substring check.

    It exists because the round-1 fix's own guard went red on the comment explaining the fix.
    """
    return "\n".join(line.split("//", 1)[0] for line in js.splitlines())


def _js_strip_is_sound(js: str) -> bool:
    """True when no line's first `//` sits inside an unterminated string literal.

    ⛔ THIS REPLACED A GUARD THAT NAMED ONE EXAMPLE INSTEAD OF THE FAILURE. Round 2 of the
    PR #209 review (Codex, Low) showed the first version — `"://" not in RELOAD_JS` — was
    satisfied by code the helper still mangles, and proved it: `_js_code_only` applied to

        var path = '//local'; say('')

    returns `"var path = '"`, so a `say('')` reintroducing the round-1 High would be truncated
    away and the regression case would pass. `://` is one instance of the class; the class is
    "a `//` the helper thinks is a comment and is not".

    So: quote parity BEFORE the first `//`. Odd count means we are inside a literal and the
    strip would cut executable code. Conservative by design — a `//` inside a *balanced* pair
    on the same line also reports unsound, which fails closed.

    ⚠ RESIDUAL, stated rather than implied: this does not model escaped quotes (`\\'`) or
    template literals. `RELOAD_JS` contains neither today. If it grows them, this returns a
    confident answer about a question it can no longer see — replace it, do not widen it.
    """
    for line in js.splitlines():
        head, sep, _rest = line.partition("//")
        if sep and (head.count("'") % 2 or head.count('"') % 2):
            return False
    return True


SERVABLE = {".html", ".md", ".css", ".js", ".svg", ".png"}

# A second read-only root, for pages that want to link at the SOURCE they were derived from.
#
# ⟳ 2026-09-15, r1 M4 — THIS PARAGRAPH SAID "Off unless `EXPLAINER_DOCS_ROOT` names a directory"
# AND THAT STOPPED BEING TRUE IN THIS SAME BRANCH. `src_root` (`:456`) now falls back to `REPO`,
# the checkout the server was loaded from, so /src/ is ON BY DEFAULT for every checkout. The
# correction lived only in `src_root`'s docstring, which a reader arriving at this constant never
# sees — and this comment is the only statement of the subsystem's REACH.
#
# ⚠ THE REACH, STATED SO IT CANNOT GO STALE: with nobody opting in, /src/ serves EVERY file under
# the checkout whose suffix is in `SERVABLE` — including `node_modules/`, `.next/`, `.remember/`,
# `.superpowers/` and `.claude/`. Not "docs and a handful of others": the whole tree, dotfiles and
# vendored dependencies included.
#
# ⟳⛔ 2026-09-15, r1 H1 — THIS PARAGRAPH USED TO CARRY A COUNT, AND THE COUNT WAS WRONG BY AN ORDER
# OF MAGNITUDE IN THE DIRECTION THAT MATTERED. It read "~1,345 files … `node_modules/` is absent
# here and WOULD be reachable in a real checkout", itemised down to `CONTEXT.md`, and instructed
# the reader NOT to re-run it. `node_modules/` is in fact PRESENT and is the largest contributor by
# far. Proved by behaviour rather than by arithmetic, because behaviour does not drift: with
# nothing set, `GET /src/node_modules/next/dist/docs/index.md` → **200**.
#
# ⚠ THE CAUSE IS THE CORPUS, NOT THE ARITHMETIC. The number was taken in a linked `git worktree`
# that had never had `npm install` run in it, then shipped into the repo where it is false.
#
# ⟳⟳ 2026-09-15, r2 Low — AND THE FIRST REPAIR PUT A NEW COUNT RIGHT BACK, three lines below the
# sentence explaining why counts do not survive here. It said "Measured in the main checkout: <a
# number>"; the Codex half re-walked the tree and got a DIFFERENT one, and the difference was the
# round-1 review document committed in between — this comment is inside the corpus it describes. A
# count of a tree, written INSIDE that tree, is stale at commit time — stated, then immediately
# re-violated, which is the fourth instance of this shape on this component. The digits now live
# only in `docs/reviews/coordinator/ship-src-root-alone-r1-coordinator.md`, where a measurement is
# dated and is not claiming to be current. A sentence with no number cannot drift; re-derive it if
# the answer ever has to be exact.
#
# Not judged a security finding, and this verdict is now taken against the reach ABOVE rather than
# against the small one: `safe_path` resolves BEFORE the containment test so `..` and symlinks
# collapse, `SERVABLE` excludes `.env*` by suffix, the listener is 127.0.0.1, and no CORS header is
# emitted — so a cross-origin page can cause a request but cannot read the response BODY.
#
# ⚠⚠ THE BODY IS NOT THE WHOLE CHANNEL, AND THE CLAUSE ABOVE USED TO STOP AT "the response" — r2 L3.
# STATUS is observable cross-origin without CORS (`<script>`/`<img>`/`<link>` onload-vs-onerror), and
# this route answers 200 for a file that exists and 404 for one that does not — measured. With the
# reach above, that is a FILE-EXISTENCE ORACLE over the entire checkout for any page the developer
# happens to visit, and for `.png` it additionally leaks intrinsic dimensions. The 200/404
# discrimination is measured; "a cross-origin page can observe it" is reasoning from the same-origin
# policy, not something this project drove a browser to confirm, and is labelled as such.
#
# ⚠ It is still not judged a finding worth blocking on: the oracle reveals PATHS, not contents, on a
# loopback dev server, and the reader running it already has the checkout. But the sentence now says
# what is actually true, because the round-1 defect on this very paragraph was a security judgement
# resting on a claim nobody re-derived — and shortening that sentence is how it happened.
#
# ⚠ What changed with the true corpus is the COST of an escape, not its likelihood: `.remember/`
# holds session notes and vendored dependencies dominate the tree, so `safe_path` is the only thing
# between a loopback request and the whole checkout. It is a subsystem that went from reaching
# nothing to reaching the whole repo while its only description of itself stayed put — the SAME
# silent-widening shape this branch exists to fix, one level up.
#
# The env var's remaining job is pointing at a DIFFERENT checkout than the one serving. The file
# stays project-independent: it still knows nothing about any particular repo (backlog #40).
# Reached at /src/<path>; confinement is `safe_path`, the same helper the primary root uses, so
# there is ONE path-escape implementation rather than a second one written under time pressure.
SRC_ROOT_ENV = "EXPLAINER_DOCS_ROOT"


# ── pure helpers, all covered by --self-test ─────────────────────────────────────────────────────

# ⛔ WHAT `Path.resolve()` RAISES DEPENDS ON THE PYTHON VERSION (backlog #389, CI red on PR #434): on a
# symlink LOOP, 3.12 — the version CI pins — raises RuntimeError; 3.13+ raises OSError (ELOOP) or returns
# a path. Every resolve on the serve and index paths goes through `resolve_or_none`, so no call site can treat
# one version's loop as a crash and another's as a refusal.
UNRESOLVABLE = (OSError, ValueError, RuntimeError)


def resolve_or_none(p: pathlib.Path) -> pathlib.Path | None:
    """`p.resolve()`, or None when it cannot be resolved — a loop (RuntimeError on 3.12, OSError later),
    a NUL byte (ValueError), a name too long. Never raises."""
    try:
        return p.resolve()
    except UNRESOLVABLE:
        return None


def safe_path(url_path: str, root: pathlib.Path) -> pathlib.Path | None:
    """Resolve a URL path inside `root`, or None if it escapes or is not a servable type.

    Checked AFTER resolution, not before: a prefix test on the raw string is defeated by `..`,
    symlinks and percent-encoding, all of which resolve() collapses first."""
    raw = urllib.parse.unquote(url_path.split("?", 1)[0].split("#", 1)[0]).lstrip("/")
    if not raw:
        return None
    # ⛔ RESOLUTION IS INSIDE THE TRY — backlog #87, and the placement IS the fix.
    # `.resolve()` sat above it, so `ValueError: lstat: embedded null character in
    # path` escaped this function entirely and killed the connection with no
    # status line (curl exit 52, Python RemoteDisconnected). Measured 2026-09-02
    # on `/_stale?p=%00`, `/_rev?p=%00`, `/%00` and `/dashboard%00` — four URLs,
    # two handlers, ONE resolver. Making resolution total here answers all of
    # them; widening each handler's `except` would have been the instance fix.
    # OSError joins ValueError because a path can also be unresolvable for
    # filesystem reasons (ENAMETOOLONG, ELOOP), and this function's contract is
    # "a path inside root, or None" — never "or an exception".
    # ⟳ backlog #389: the resolves are `resolve_or_none`, which also absorbs 3.12's RuntimeError on a loop.
    candidate, base = resolve_or_none(root / raw), resolve_or_none(root)
    if candidate is None or base is None:
        return None                      # not a resolvable path at all
    try:
        candidate.relative_to(base)
    except ValueError:
        return None                      # escaped the root
    if candidate.suffix.lower() not in SERVABLE:
        return None
    return candidate


# ---------------------------------------------------------------- markdown
# A renderer for the constructs this corpus ACTUALLY uses, counted rather than guessed across the
# 32 living documents on 2026-08-25: code spans 5596, bold 4359, blockquote lines 1879, table rows
# 1407, list items 1510, fenced blocks 626, headings 499, rules 216, links 53, strikethrough 18.
#
# Strikethrough is the smallest count and the least skippable: these documents record corrections by
# striking the old sentence rather than deleting it, so dropping ~~ would silently restore claims
# their authors retracted. That is why "render a subset" had to be measured instead of estimated.
#
# ESCAPE FIRST, ALWAYS. 181 lines carry `<ws>`-style placeholders; unescaped they vanish into the
# DOM as unknown tags and the reader sees a sentence with a hole in it.
MD_FENCE = re.compile(r"^```[^\n]*$")
MD_TABLE_SEP = re.compile(r"^\|[\s:|-]+\|$")


# ⚠ The pattern that lived here moved to `page_markup.SAFE_HREF` (backlog #71) — it is the
# one this repo hardened, and it now guards all four generators instead of this one.


def safe_href(url: str) -> str:
    """A link target, or '#' if its scheme is not one a document may navigate to.

    NOT hypothetical, and not defended by "it is loopback-only": rendering this repo's OWN documents
    was enough to produce clickable `javascript:` hrefs, with no attacker involved. They are XSS
    fixtures belonging to the deep-dive HTML export design, and that spec's acceptance criterion is
    literally *"renders without an executable href"* — so this viewer was failing the test specified
    by the document it renders.

    ⟳ COUNTED PROPERLY, because the first count was wrong. A grep found 3 and I cited
    `2026-06-09-deep-dive-html-export.md:109`, which is INSIDE a fenced block and therefore never
    became a link. Tracking fences instead found **6 live ones outside code fences** — 4 in
    `docs/reviews/`, plus `2026-06-24-section-dig-deeper-screenshots.md:204` and
    `2026-06-09-deep-dive-html-export-design.md:180`. A grep that cannot see fences miscounts in
    both directions at once.

    Counted 2026-08-25 so the allowlist breaks nothing real: 140 relative, 51 `https:`, 3
    `javascript:`. Quotes are escaped upstream in `md_render`, which independently closes the
    attribute break-out (`[x](a"onmouseover=…)`); this closes the scheme half.
    """
    return page_markup.safe_href(url)


def md_cells(row: str) -> list[str]:
    """Split a table row on UNESCAPED pipes, then unescape.

    MEASURED in the browser, not in a fixture: the roadmap's `ls -1 … \\| tail -1` cell split into
    two, spilling a stray backslash into a fourth column that had no header. A naive `.split("|")`
    cannot see the difference between a column separator and a pipe the author escaped precisely so
    it would not be one — and this corpus escapes hundreds of them."""
    cells = re.split(r"(?<!\\)\|", row.strip().strip("|"))
    return [c.strip().replace("\\|", "|") for c in cells]


def md_inline(s: str) -> str:
    """Inline spans, on ALREADY-ESCAPED text — through `page_markup`, not here. Backlog #71.

    This file had the best of the four implementations: it held code spans aside in placeholders
    before the other passes ran, so `**` inside backticks stayed literal. That protected code from
    the other rules but not the other rules from EACH OTHER — bold, del and em still ran as
    stacked passes over one another's output.

    `page_markup.scan` is the same idea carried all the way: ONE left-to-right pass in which every
    construct, not just a code span, consumes its whole span before the next is considered.
    `safe_href` moved with it — this file is where it was written, and it was the only one of the
    four that had it.
    """
    return page_markup.scan(s)


def md_render(text: str) -> str:
    """Markdown -> HTML for the measured subset. Escapes ONCE, then renders blocks."""
    esc = (text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
               .replace('"', "&quot;").replace("'", "&#39;"))
    return md_blocks(esc)


def md_blocks(esc: str) -> str:
    """Block structure over ALREADY-ESCAPED text.

    Split from `md_render` because the nested-blockquote case recurses, and recursing through the
    escaping step turned `&gt;` into `&amp;gt;` — a nested quote rendered its own marker as literal
    text. Caught by the `> > deep` self-test, which is why the least common construct gets a case."""
    lines = esc.split("\n")
    out: list[str] = []
    i, n = 0, len(lines)

    def flush_quote(buf: list[str]) -> None:
        if buf:
            out.append(f"<blockquote>{md_blocks(chr(10).join(buf))}</blockquote>")
            buf.clear()

    quote: list[str] = []
    while i < n:
        ln = lines[i]

        if ln.startswith("&gt;"):                      # blockquote — '>' is escaped by now
            quote.append(re.sub(r"^&gt; ?", "", ln))
            i += 1
            continue
        flush_quote(quote)

        if MD_FENCE.match(ln):                         # fenced code, verbatim
            j = i + 1
            while j < n and not MD_FENCE.match(lines[j]):
                j += 1
            out.append("<pre class=\"code\">" + chr(10).join(lines[i + 1:j]) + "</pre>")
            i = j + 1
            continue

        if re.match(r"^(-{3,}|\*{3,})$", ln.strip()):
            out.append("<hr>")
            i += 1
            continue

        if m := re.match(r"^(#{1,6}) +(.*)$", ln):     # heading
            lvl = len(m.group(1))
            out.append(f"<h{lvl}>{md_inline(m.group(2))}</h{lvl}>")
            i += 1
            continue

        if (ln.startswith("|") and i + 1 < n and MD_TABLE_SEP.match(lines[i + 1].strip())):
            head = md_cells(ln)
            j = i + 2
            body = []
            while j < n and lines[j].startswith("|"):
                body.append(md_cells(lines[j]))
                j += 1
            th = "".join(f"<th>{md_inline(c)}</th>" for c in head)
            tr = "".join("<tr>" + "".join(f"<td>{md_inline(c)}</td>" for c in r) + "</tr>"
                         for r in body)
            out.append(f'<div class="tw"><table><thead><tr>{th}</tr></thead>'
                       f"<tbody>{tr}</tbody></table></div>")
            i = j
            continue

        if re.match(r"^\s*([-*]|\d+\.) +", ln):        # list run (one nesting level)
            ordered = bool(re.match(r"^\s*\d+\. ", ln))
            items, j = [], i
            while j < n and re.match(r"^\s*([-*]|\d+\.) +", lines[j]):
                indent = len(lines[j]) - len(lines[j].lstrip())
                items.append((indent, re.sub(r"^\s*([-*]|\d+\.) +", "", lines[j])))
                j += 1
                while j < n and lines[j].strip() and not re.match(r"^\s*([-*]|\d+\.) +", lines[j]) \
                        and lines[j].startswith(" "):
                    items[-1] = (items[-1][0], items[-1][1] + " " + lines[j].strip())
                    j += 1
            base = min(ind for ind, _ in items)
            tag = "ol" if ordered else "ul"
            html, depth = [f"<{tag}>"], 0
            for ind, body in items:
                want = 1 if ind > base else 0
                if want > depth:
                    html.append(f"<{tag}>")
                elif want < depth:
                    html.append(f"</{tag}>")
                depth = want
                html.append(f"<li>{md_inline(body)}</li>")
            html.append(f"</{tag}>" * (depth + 1))
            out.append("".join(html))
            i = j
            continue

        if not ln.strip():
            i += 1
            continue

        para, j = [], i                                 # paragraph
        while j < n and lines[j].strip() and not lines[j].startswith("&gt;") \
                and not MD_FENCE.match(lines[j]) and not re.match(r"^#{1,6} ", lines[j]) \
                and not lines[j].startswith("|") and not re.match(r"^\s*([-*]|\d+\.) +", lines[j]):
            para.append(lines[j])
            j += 1
        if para:
            out.append(f"<p>{md_inline(' '.join(para))}</p>")
            i = j
        else:
            i += 1

    flush_quote(quote)
    return "\n".join(out)


class SrcRoot(NamedTuple):
    """ONE observation of where `/src/` serves from, carrying WHY it failed.

    ⛔⛔ THIS TYPE IS THE ARCHITECTURE REVIEW'S ANSWER, ARMED AT ROUND 3 OF PR #295 — and the
    class it dissolves is worth stating before the fields, because four defects across three
    rounds were all the same move:

        THE REASON FOR A FAILURE WAS INFERRED RATHER THAN CARRIED.

    `src_root` observed exactly why it could not serve, returned a bare `None`, and every
    renderer downstream re-derived the reason from a fresh look at the world. Each patch fixed
    the instance and left the inference, so the next round found the next instance:

      r1 M1  the message named `{repo}/scripts/…` — a path RE-DERIVED from the missing repo
      r2 M1  the fix re-derived `Path(__file__)`, which is inside that same missing repo
      r3 M1  the fix re-probed `repo.is_dir()`, and DELETED an arm on the strength of it
      r3 M2  the env var is read twice — the oldest instance, unnamed for three rounds

    ⚠ THE r2 FIX TRADED A GUARANTEE FOR AN OBSERVATION, and that is the sharpest way to see it.
    At r1 the empty-env arm was ENTAILED by the caller's contract: empty env and `src_root()`
    returning None implies the fallback was not a directory. It could not be wrong. r2 replaced
    that entailment with a second live probe and asserted the lost invariant in a comment — a
    probe that RE-ASKS a question does not answer it.

    Every field below is read ONCE, here, at probe time. Nothing downstream may look again.
    """
    root: "pathlib.Path | None"   # the servable root, or None
    reason: str                   # OK | BAD_ENV | MISSING_FALLBACK — see SRC_REASONS
    env_value: str                # exactly what the probe read, not a second read of os.environ
    fallback: pathlib.Path        # the checkout the probe considered
    fallback_ok: bool             # was `fallback` a directory AT PROBE TIME


# ⚠ Named so an unknown member is a REFUSAL rather than a silently-missing branch: Python will
# not force exhaustiveness on a str, and r3's review flagged that a 3-member sum invites a 4th.
SRC_REASONS = ("OK", "BAD_ENV", "MISSING_FALLBACK")


def src_root() -> SrcRoot:
    """Where `/src/` serves from, and — when it cannot — why. ONE observation of the world.

    Project-independence is untouched: `SCRIPTS.parent` hardcodes no repo, it is wherever this
    file happens to sit. `EXPLAINER_DOCS_ROOT` keeps its real job — pointing at a DIFFERENT
    checkout than the one being run from.

    ⛔ THE ONLY PLACE `os.environ` AND `.is_dir()` ARE CONSULTED for this decision. That is the
    invariant the architecture review bought; a second reader anywhere downstream reintroduces
    the whole class.
    """
    v = os.environ.get(SRC_ROOT_ENV, "").strip()
    # `.is_dir()` rather than an unconditional return: REPO is a parent of a resolved __file__
    # so it is a directory in every ordinary case, and a contract of "a directory or None" kept
    # by luck is not kept. ⚠ Note it is evaluated for BOTH arms — the bad-env arm needs to know
    # whether the fallback it is about to recommend actually exists, which is r2's M2.
    fallback_ok = REPO.is_dir()
    if not v:
        return SrcRoot(REPO if fallback_ok else None,
                       "OK" if fallback_ok else "MISSING_FALLBACK", v, REPO, fallback_ok)
    p = pathlib.Path(v).expanduser()
    return (SrcRoot(p, "OK", v, REPO, fallback_ok) if p.is_dir()
            else SrcRoot(None, "BAD_ENV", v, REPO, fallback_ok))


def src_root_help(observed: SrcRoot, pidfile: pathlib.Path = PIDFILE) -> str:
    """The body of the `/src/` 404 — a remedy that can be PASTED, not a variable name.

    The old text was `no source root — start the server with EXPLAINER_DOCS_ROOT=<dir>`, and
    `<dir>` was never filled in although the answer was in hand. A reader who does not already
    know the answer cannot act on it, which makes it a description of the failure wearing the
    shape of an instruction.

    ⛔ PURE IN THE STRONG SENSE, AND THAT IS TESTABLE. It reads no environment variable and
    touches no filesystem: everything it needs is in `observed`. The suite renders it with
    `os.environ` emptied and `Path.is_dir` patched to RAISE — if it still renders, it carried;
    if it raises, something re-derived. ⭐ That single case fails on ALL FOUR historical defects
    of this component, where every previous guard named one instance — which is exactly why the
    fourth arrived unguarded.

    ⛔ EVERY PATH IS `shlex.quote`d — r1 B1, found by both review halves. `_html.escape` makes
    text safe for HTML; nothing made it safe for the SHELL it exists to be pasted into. With a
    repo at `/srv/me/agentic ai docs/repo` the emitted line handed `python3` the path
    `/srv/me/agentic`. ⚠ The example avoids `/Users/` and `/home/` on purpose: those are routes
    `check-plan-code.home_escapes` flags, and a docstring cannot carry the comment-token exemption,
    so an absolute home path here refuses the whole mutation run — measured 2026-09-16, over these
    two prose lines. ⚠ AND IT IS ABSOLUTE, which the first repair got wrong: it used `~me/…`, but
    `observed.fallback` is `SCRIPTS.parent` and therefore always absolute, so that was a value this
    code cannot hold — and `_gone_checkout_help` below documents that `shlex.quote` leaves a tilde
    quoted and unexpanded, which would have made the example's own FIXED command broken. The SPACE
    is what the example is about; the prefix only has to be a path this code could really produce.
    ⚠ The suite had used space-bearing fixtures since before that bug and
    asserted only that the path APPEARED — a hostile input asserted with a substring test proves
    nothing about hostility, so the cases compare ARGV.
    """
    if observed.reason not in SRC_REASONS:
        raise ValueError(f"unknown SrcRoot.reason {observed.reason!r}; expected one of "
                         f"{SRC_REASONS}. A new member needs a branch here, not a default.")
    if observed.reason == "OK":
        raise ValueError("src_root_help called on a successful observation — there is nothing "
                         "to explain. The caller should render the page instead.")
    # ⛔ THE BRANCH IS ON WHAT THE PROBE SAW, NOT ON WHAT IS TRUE NOW. r3 M1: the previous shape
    # asked `repo.is_dir()` a second time, so a fallback that reappeared between the probe and
    # the render turned an unset-env failure into "is set to '', which is not a directory".
    if not observed.fallback_ok:
        return _gone_checkout_help(observed, pidfile)
    script = shlex.quote(str(observed.fallback / "scripts" / "explainer-serve.py"))
    return (f"no source root — {SRC_ROOT_ENV} is set to {observed.env_value!r}, which is not a "
            f"directory.\n\n"
            f"Unset it to serve sources from the repo this server runs from "
            f"({observed.fallback}):\n\n"
            f"  python3 {script} --stop\n"
            f"  unset {SRC_ROOT_ENV}\n"
            f"  python3 {script}\n\n"
            f"Or set it to a checkout that exists.\n")


def _gone_checkout_help(observed: SrcRoot, pidfile: pathlib.Path) -> str:
    """The 404 body when the fallback checkout was not a directory at probe time. PURE.

    ONE arm for that condition, reached from both reasons, because r2's Medium was exactly the
    two branches disagreeing about what survives a missing checkout.

    ⛔ IT DESCRIBES WHAT WAS OBSERVED AND DOES NOT NAME A CAUSE — r3 M3. This text used to say
    the checkout "has moved or been deleted", which is a diagnosis the code cannot make: the
    same observation is produced by a permission-denied parent (`Path.is_dir()` swallows the
    OSError and returns False) or an unmounted volume, and for those the remedy it then gave was
    unactionable. ⭐ The branch fixed this exact defect in `page_chrome`'s `_why` in the same
    commit and did not carry it across — the fourth instance of one class, found by a reviewer.

    ⚠ The pidfile is the one anchor that survives: `ROOT = Path.home()/"explainers"`, so it
    lives OUTSIDE any checkout and is reachable when every path here is gone. Absolute, not
    `~`: `shlex.quote("~/explainers/.serve.pid")` quotes the tilde, and a quoted tilde does not
    expand — the safety measure would silently destroy the command.
    """
    why = (f"{SRC_ROOT_ENV} is set to {observed.env_value!r} and the fallback "
           f"{observed.fallback} is not a readable directory"
           if observed.env_value else
           f"{SRC_ROOT_ENV} is unset and the fallback {observed.fallback} is not a readable "
           f"directory")
    return (f"no source root — {why}, so there is nothing to serve sources from.\n\n"
            f"It may have been moved or deleted, or it may simply not be readable right now — "
            f"this server cannot tell which, so it will not guess. Either way no command under "
            f"it can be offered. Stop the server through its pidfile, which lives outside any "
            f"checkout:\n\n"
            f"  kill \"$(cat {shlex.quote(str(pidfile))})\"\n\n"
            f"then start it again from a checkout that exists, setting {SRC_ROOT_ENV} to that "
            f"checkout if it is not the one you start from.\n")


def source_shell(rel: str, text: str) -> str:
    """A readable, RENDERED view of a source file.

    ⟳ It began as a `<pre>` on the argument that a half-renderer drops the parts that matter. The
    first person to click a link said so plainly — "it display raw MD file not preview" — and they
    were right about the need. The argument was not wrong, only misapplied: the answer is to COUNT
    which constructs the corpus uses and cover all of them, which `md_render` does. `?raw=1` keeps
    the bytes one click away.
    """
    body = md_render(text) if rel.lower().endswith(".md") else (
        "<pre class=\"code\">"
        + text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;") + "</pre>")
    # ⛔⛔ `rel` IS FILESYSTEM-DERIVED AND IS ESCAPED — found 2026-09-16 by the Codex half. The file
    # CONTENTS were escaped and the file NAME was not, so a filename carrying markup was injected
    # raw into the two places it appears. MEASURED, pre-fix, with a file literally named
    # `evil<img src=x onerror=alert(1)>.md`:
    #     <title>evil<img src=x onerror=alert(1)>.md</title>
    #     <header><b>evil<img src=x onerror=alert(1)>.md</b>
    # and `safe_path` admits it, because the suffix is `.md` — nothing in the containment or
    # allow-list path has any opinion about the characters in a name.
    # ⚠ THE REACH COMMENT AT `:214` IS WHY THIS IS NOT THEORETICAL: `/src/` serves the whole
    # checkout including `node_modules/`, and an archive can carry a file whose NAME is the payload.
    # ⚠ Three Claude review rounds swept this file and none tried a hostile FILENAME — they tested
    # hostile CONTENT and hostile PATHS. That is the "two halves catch different classes" claim in
    # `docs/plugins.md`, paid out.
    # ⚠ `page_markup.escape`, not a local replace-chain: this repo already owns one escaper and a
    # second implementation of one rule is the shape `check-vocabulary-collisions.py` exists for.
    rel = page_markup.escape(rel)
    return f"""<!doctype html><html lang="en"><head><meta charset="utf-8">
<title>{rel}</title><style>
:root{{--bg:#f6f5f2;--card:#fffefb;--ink:#1a1c22;--soft:#4b5060;--faint:#838a9b;--rule:#ddd9d0;
  --accent:#3f4bb8;--codebg:#f0eee9}}
@media (prefers-color-scheme:dark){{:root{{--bg:#14151a;--card:#1c1e25;--ink:#d5d8e0;--soft:#b4bac9;
  --faint:#7d8496;--rule:#2e313b;--accent:#8f9bf0;--codebg:#1a1c22}}}}
*{{box-sizing:border-box}}
body{{background:var(--bg);color:var(--ink);margin:0;
  font:16px/1.65 -apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,sans-serif}}
header{{position:sticky;top:0;z-index:5;background:var(--bg);border-bottom:1px solid var(--rule);
  padding:.7rem 1.2rem;display:flex;gap:1rem;align-items:baseline;flex-wrap:wrap;
  font:12px/1.5 ui-monospace,SFMono-Regular,Menlo,monospace}}
header b{{font-weight:600}} header a{{color:var(--accent)}} header .f{{color:var(--faint)}}
main{{max-width:52rem;margin:0 auto;padding:1.6rem 1.4rem 6rem}}
h1,h2,h3,h4,h5,h6{{line-height:1.25;margin:2rem 0 .7rem;text-wrap:balance}}
h1{{font-size:1.7rem;border-bottom:2px solid var(--ink);padding-bottom:.4rem}}
h2{{font-size:1.3rem;border-bottom:1px solid var(--rule);padding-bottom:.3rem}}
h3{{font-size:1.08rem}} h4,h5,h6{{font-size:.98rem}}
p{{margin:.8rem 0}} hr{{border:0;border-top:1px solid var(--rule);margin:1.8rem 0}}
a{{color:var(--accent)}}
code{{font:.85em/1.5 ui-monospace,SFMono-Regular,Menlo,monospace;background:var(--codebg);
  padding:.1em .32em;border-radius:3px}}
pre.code{{background:var(--codebg);border:1px solid var(--rule);border-radius:4px;padding:.9rem 1rem;
  overflow-x:auto;font:12.5px/1.6 ui-monospace,SFMono-Regular,Menlo,monospace;white-space:pre}}
blockquote{{margin:.9rem 0;padding:.1rem 0 .1rem 1rem;border-left:3px solid var(--rule);
  color:var(--soft)}}
blockquote blockquote{{border-left-color:var(--accent)}}
ul,ol{{margin:.7rem 0;padding-left:1.4rem}} li{{margin:.3rem 0}}
del{{color:var(--faint)}}
.tw{{overflow-x:auto;margin:1rem 0;border:1px solid var(--rule);border-radius:4px}}
table{{border-collapse:collapse;width:100%;background:var(--card)}}
th,td{{text-align:left;padding:.5rem .75rem;border-bottom:1px solid var(--rule);
  font-size:.92rem;vertical-align:top}}
th{{font-size:.75rem;letter-spacing:.06em;text-transform:uppercase;color:var(--faint);
  font-weight:600;white-space:nowrap}}
tbody tr:last-child td{{border-bottom:none}}
</style></head><body>
<header><b>{rel}</b><span class="f">{len(text.splitlines())} lines</span>
<a href="?raw=1">raw</a><a href="/goals">goals</a><a href="/">index</a></header>
<main>{body}</main></body></html>"""


# A FRAGMENT is a composer's INPUT, not a page: `…-brief-x.fragment.html` is the body that
# `brief-compose.py` wraps to produce `…-brief-x.html`. It has no chrome, no theme control and no
# Ask tray.
#
# ⟳ 2026-09-05. brief-compose writes the fragment BESIDE the page it produces, with the same date
# prefix and — measured — the same mtime. So both were dated, both passed the standing-page filter,
# and `sorted(reverse=True)` on equal keys is decided by glob order: the fragment could win /latest.
# MEASURED before this fix, on a tie: `/latest -> /2026-09-05-brief-x.fragment.html`.
#
# The failure is quiet and it is the dangerous kind — the reader opens their bookmark, gets a page
# that renders, and simply has no tray to answer in. The channel looks alive and is dead. Same class
# as the standing-page hazard the comment below describes, arriving by a different route.
#
# Excluded from the LIST, not from serving: `resolve_page` reaches files by path independently, so
# a direct request for a fragment still works and the composer is unaffected.
FRAGMENT_SUFFIX = ".fragment.html"


def is_fragment(p: pathlib.Path) -> bool:
    return p.name.endswith(FRAGMENT_SUFFIX)


def explainers(root: pathlib.Path) -> list[pathlib.Path]:
    """Explainer PAGES, newest first by mtime. Composer fragments are not pages — see above."""
    if not root.is_dir():
        return []
    # ⛔ backlog #389: only a LIVE page is listed (so reachable from `/` and /latest) — by the same `classify`
    # the server redirects on, so an alias, a chain through the retired name, a differently-cased name or a
    # refused chain is never listed (r2 Y4, r3 Z1).
    return sorted((p for p in root.glob("*.html")
                   if p.is_file() and not is_fragment(p) and classify(p, root)[0] == "live"),
                  key=lambda p: p.stat().st_mtime, reverse=True)


# A STANDING page is one whose filename carries no date: `backlog-table.html`, not
# `2026-08-21-brief-….html`. It has a fixed URL and is rewritten in place whenever its source
# changes, so it is always the newest file on disk — which is exactly why it must be kept OUT of
# /latest. Without this, regenerating the backlog view silently steals the bookmark that is supposed
# to point at the newest brief, and the reader finds out by opening it.
DATED = re.compile(r"^\d{4}-\d{2}-\d{2}-")


def is_standing(p: pathlib.Path) -> bool:
    return not DATED.match(p.name)


def latest_target(root: pathlib.Path) -> str | None:
    """The URL path /latest should redirect to, or None when there is nothing to serve.

    Dated pages only — see DATED above."""
    found = [p for p in explainers(root) if not is_standing(p)]
    return "/" + urllib.parse.quote(found[0].name) if found else None


def page_candidates(url_path: str, root: pathlib.Path) -> list[tuple[pathlib.Path, pathlib.Path]]:
    """The contained candidates a GET for `url_path` may serve, in order, each as (its UNRESOLVED path,
    its resolved path): the direct path, then — for an EXTENSIONLESS final segment only — the same name
    with `.html`. Existence is NOT checked here; `served_candidate` picks the one the server serves."""
    out = []
    hit = safe_path(url_path, root)
    # ⛔ DECODE BEFORE ASKING "DID IT HAVE AN EXTENSION?" — see `resolve_page` for the measured history.
    bare = urllib.parse.unquote(url_path.split("?", 1)[0].split("#", 1)[0])
    rel = posixpath.normpath("/" + bare.lstrip("/")).lstrip("/")
    if hit is not None:
        out.append((root / rel, hit))
    if "." not in bare.rsplit("/", 1)[-1]:
        alt = safe_path(urllib.parse.quote(bare) + ".html", root)
        if alt is not None:
            out.append((root / (rel + ".html"), alt))
    return out


def served_candidate(url_path: str, root: pathlib.Path) -> tuple[pathlib.Path, pathlib.Path] | None:
    """THE candidate a GET serves — the first whose resolved path is a FILE — as (unresolved, resolved),
    or None. ONE selection, shared by `resolve_page` (which serves it) and `retirement` (which classifies
    exactly it). ⟳ #389 r4 (W1): classification picked the first candidate that EXISTED, so an `alias/`
    directory was classified live while `alias.html`, a hard link to the retired page, was served."""
    return next(((lex, res) for lex, res in page_candidates(url_path, root) if res.is_file()), None)


def requested_name(url_path: str) -> str | None:
    """PURE. The page NAME a url asks for, before the filesystem is consulted: decoded once (as
    `safe_path` decodes), `.`/`..` collapsed, `.html` on a bare name — or None for a path
    below the root. ⟳ #389 r2 (Y2, Y3): the round-1 rule judged only the RESOLVED file, so a symlink NAMED
    `work-lines.html` pointing at a live page lost the retired name, and `/WORK-LINES.html` (one file on
    a case-insensitive filesystem) matched no key."""
    bare = urllib.parse.unquote(url_path.split("?", 1)[0].split("#", 1)[0])
    head, name = posixpath.split(posixpath.normpath("/" + bare.lstrip("/")))
    if head != "/" or not name or name in (".", ".."):
        return None
    return name if "." in name else name + ".html"   # casefolded once, by `retirement`


MAX_HOPS = 16   # symlinks followed, link by link, before a chain is REFUSED (a loop ends here too)


def _inside(p: pathlib.Path, root: pathlib.Path) -> bool:
    """Lexically inside the served root, as given or as resolved (`~/explainers` is itself a symlink)."""
    bases = {pathlib.Path(os.path.normpath(root.absolute())), resolve_or_none(root)} - {None}
    return any(p == b or b in p.parents for b in bases)


def classify(lexical: pathlib.Path, root: pathlib.Path) -> tuple[str, str | None]:
    """THE ONE retirement decision (backlog #389), for a request, an index candidate and /latest alike.
    -> ("retired", archive url) | ("refused", why) | ("live", None).

    ⟳ r3 (Z1, route SPLIT): r2 judged the requested name and the FINAL file, so `chain -> alias ->
    work-lines.html -> live.html` served stale content — resolution erased the retired name in the
    middle. Now the symlink chain is walked LINK BY LINK with `os.readlink`, each step normalised against
    the link's own directory, and a request is retired when ANY name it traverses, casefolded, is a
    retired name; or (hard links) when the final file is the same file as a REAL retired page.
    ⛔ A chain that leaves the served root, or runs past MAX_HOPS (a loop), is REFUSED — the handler
    answers 403 — never served. ⚠ BOUND: only the FINAL component's symlinks are walked; a symlinked
    DIRECTORY on the way is not, though `safe_path` still refuses anything it resolves outside the root."""
    cur = pathlib.Path(os.path.normpath(lexical.absolute()))
    names, hops = [cur.name], 0
    while True:
        if not _inside(cur, root):
            return "refused", "its symlink chain leaves the served root"
        if not os.path.islink(cur):
            break
        hops += 1
        if hops > MAX_HOPS:
            return "refused", f"its symlink chain is longer than {MAX_HOPS} links (or loops)"
        cur = pathlib.Path(os.path.normpath(cur.parent / os.readlink(cur)))
        names.append(cur.name)
    for n in names:
        if n.casefold() in _RETIRED_FOLDED:
            return "retired", _RETIRED_FOLDED[n.casefold()]
    if os.path.exists(cur):
        for retired, target in RETIRED_FILES.items():
            rp = root / retired
            try:
                if rp.is_file() and not rp.is_symlink() and os.path.samefile(cur, rp):
                    return "retired", target
            except OSError:
                continue
    return "live", None


def lexical_candidates(url_path: str, root: pathlib.Path) -> list[pathlib.Path]:
    """The UNRESOLVED paths a request names, existing ones only: decoded once, `.`/`..` collapsed, then the
    `.html` fallback for a bare name — `page_candidates` before the filesystem resolves anything."""
    bare = urllib.parse.unquote(url_path.split("?", 1)[0].split("#", 1)[0])
    rel = posixpath.normpath("/" + bare.lstrip("/")).lstrip("/")
    if not rel or rel in (".", ".."):
        return []
    out = [root / rel] + ([root / (rel + ".html")] if "." not in rel.rsplit("/", 1)[-1] else [])
    return [p for p in out if os.path.lexists(p)]


def retired_name(url_path: str) -> str | None:
    """PURE. The archive url when the NAME a url asks for is a retired page's (casefolded), else None — policy, the
    same on every copy, so `retirement` and `decide` ask THIS one function (r2: no second copy of the rule)."""
    name = requested_name(url_path)
    if name is not None and name.casefold() in _RETIRED_FOLDED:
        return _RETIRED_FOLDED[name.casefold()]
    return None


def retirement(url_path: str, root: pathlib.Path) -> tuple[str, str | None]:
    """A request's verdict: a retired NAME (even with no file behind it) is retired; otherwise the very
    candidate the server would serve (`served_candidate`) is `classify`d. -> ("retired", url) | ("refused", why) | ("live", None)."""
    archive = retired_name(url_path)
    if archive is not None:
        return "retired", archive
    sc = served_candidate(url_path, root)
    if sc is not None:
        return classify(sc[0], root)           # EXACTLY what the server would serve, walked unresolved
    # Nothing would be served: a dangling, looping or escaping LINK still gets its verdict (403), and
    # an existing directory is never a verdict at all.
    for lex in lexical_candidates(url_path, root):
        if os.path.islink(lex):
            return classify(lex, root)
    return "live", None


def retired_target(url_path: str, root: pathlib.Path) -> str | None:
    """The archive a request for a RETIRED page redirects to, or None."""
    kind, info = retirement(url_path, root)
    return info if kind == "retired" else None


def resolve_page(url_path: str, root: pathlib.Path) -> pathlib.Path | None:
    """The file a GET should serve, or None. `safe_path` first; then, for an EXTENSIONLESS path,
    the same name with `.html` — so `/backlog-table` serves `backlog-table.html`.

    One rule, not a route per page: a new standing page needs no change here. Both attempts go
    through `safe_path`, so the fallback cannot reach anything the direct path could not.

    Existence is checked HERE, unlike in `safe_path`, whose job is containment only. Returning a
    path to a file that is not there would make `/anything` look resolvable and push the real
    decision onto every caller."""
    # ⛔ DECODE BEFORE ASKING "DID IT HAVE AN EXTENSION?" — found 2026-09-16 by the Codex half,
    # retroactively, after three Claude rounds had cased `/secret.env` and never its encoded twin.
    # MEASURED on the pre-fix code, with `secret.env.html` present in the root:
    #     resolve_page("/secret.env")   -> None          (the rule holds)
    #     resolve_page("/secret%2eenv") -> secret.env.html   (the rule is bypassed)
    # `safe_path` unquotes first (`:276`), so the raw spelling was the ONLY place in this file that
    # still judged a path by its pre-decoded form — a classifier and its resolver disagreeing about
    # what the same request says. ⚠ Unquote only; no `.lower()` and no normalisation beyond it,
    # because the question is the literal presence of a dot in the final segment.
    # ⛔⛔ RE-ENCODED, BECAUSE `safe_path` UNQUOTES AGAIN — and the first version of this fix did
    # not, which MOVED the bypass instead of closing it. `bare` is now decoded (above), and handing
    # it to `safe_path` decodes a SECOND time, so the classifier judged one decoding and the
    # resolver performed two. MEASURED end-to-end with `secret.env.html` present:
    #                        master          first fix        this
    #   /secret.env          None            None             None
    #   /secret%2eenv        SERVED          None             None
    #   /secret%252eenv      None            SERVED           None
    # The middle and bottom rows INVERTED between master and the first fix — i.e. it was a
    # regression at `%25`, not a gap it failed to reach. Quoting restores the invariant the rule
    # needs: the fallback resolves exactly the string the extension test judged.
    # The selection is `served_candidate`, shared with `retirement` (backlog #389 r4): the direct path,
    # then the `.html` fallback for an extensionless name; the first that is a FILE is served.
    sc = served_candidate(url_path, root)
    return sc[1] if sc is not None else None


def _index_row(href: str, label: str, mtime: float | None) -> str:
    """One `<li>` of the index: an encoded href, an escaped label, and when the file last changed."""
    # ⛔ THE HREF WAS ENCODED AND THE LINK TEXT WAS NOT — the identical defect fixed in
    # `source_shell` twelve lines of diff away, missed because the line LOOKS like it already
    # handles a hostile name. It handles the half that does not matter here. MEASURED with a
    # file named `2026-09-16-brief-evil<img src=x onerror=alert(1)>.html`: the payload appears
    # raw in the index page and nowhere escaped. ⚠ REACHABLE: `brief-compose.py` builds its
    # output name from `--slug` with no validation, so a slug taken from a topic or a heading
    # lands verbatim in a filename and thence in this list. `gen-goals-page.py` escapes every
    # filesystem-derived value it renders — the convention exists and this site was the outlier.
    when = "not built yet" if mtime is None else _dt.datetime.fromtimestamp(mtime).strftime("%Y-%m-%d %H:%M")
    return (f'<li><a href="{urllib.parse.quote(href)}">{page_markup.escape(label)}</a>'
            f'<span> · {when}</span></li>')


def index_html(root: pathlib.Path, pages: list[tuple[str, float]] | None = None, source: str = "") -> str:
    """The `/` page. `pages` (name, mtime), newest first, default the root's own; ⟳ #627 r1 (Codex 3): the server
    passes `page_list`'s, which holds master's pages too, and `source`, the footer naming where they come from.

    ⟳ backlog #966, three lists. STANDING, at the top: every page in the registered runner's table (`REGENERABLE`,
    filled by `register_pages`), built or not, then /transcripts when a transcript module is registered and
    installed — so a new permanent page joins by its line in the runner's table, never by an edit here. ⟳ r1 (Codex
    High): a transcripts module REGISTERED but not installed (absent from scripts/, or resolving outside it) is
    still listed, marked "not installed" and WITHOUT a link — its routes answer 404/500 there, and the r5 rule
    "the index does not link a module resolving outside scripts/" stands. No key is dated: `_runner_tables` refuses
    one. DATED: only `DATED` names, newest first. OTHER UNDATED, below, only when there is one: an undated page in
    neither table (`is_standing` and not registered) — an archive or a one-off page (`dashboard-archive`,
    `work-lines-archive`) that no runner rewrites, so it is NOT put in the block, whose promise is a page kept current
    at a fixed address.
    ⚠ BOUND (Claude I5): times come from `listed`, the SERVED root's pages. Generators write to `generated_page`,
    which is GENERATED_DIR for a page outside SERVED_ROOT_PAGES (no generator here has one), so under an
    `EXPLAINER_SERVE_ROOT` elsewhere such a page reads "not built yet" and its link 404s there."""
    listed = pages if pages is not None else [(p.name, p.stat().st_mtime) for p in explainers(root)]
    mtimes = dict(listed)
    standing = [_index_row(f"/{key}.html", key, mtimes.get(f"{key}.html")) for key in REGENERABLE]
    installed = TRANSCRIPT_MODULE is not None and _resolves_inside(TRANSCRIPT_MODULE, TRANSCRIPT_MODULE.parent)
    if installed:
        standing.append('<li><a href="/transcripts">Transcripts</a>'
                        '<span> · this project\'s recent sessions, one searchable page</span></li>')
    elif TRANSCRIPT_MODULE is not None:
        standing.append("<li>Transcripts<span> · registered, not installed: no usable module in scripts/</span></li>")
    registered = {f"{key}.html" for key in REGENERABLE}
    dated = [_index_row(f"/{n}", n, t) for n, t in listed if DATED.match(n)]
    other = [_index_row(f"/{n}", n, t) for n, t in listed if not DATED.match(n) and n not in registered]
    body = "\n".join(dated) or "<li><em>No dated pages yet.</em></li>"
    doc = (
        "<!doctype html><meta charset=utf-8><title>Explainers</title>"
        # ⟳ backlog #76. The palette moves into variables so BOTH `data-theme` blocks can
        # exist — the toggle is inert without them, which `page_chrome.assert_wired` refuses.
        "<style>:root{--bg:#fcfbf9;--ink:#191817;--ink-soft:#8a8496;--rule:#0002;"
        "--card:transparent}"
        "@media(prefers-color-scheme:dark){:root{--bg:#131318;--ink:#eceaf2;"
        "--ink-soft:#9a94a6;--rule:#fff3;--card:transparent}}"
        ':root[data-theme="light"]{--bg:#fcfbf9;--ink:#191817;--ink-soft:#8a8496;'
        "--rule:#0002;--card:transparent}"
        ':root[data-theme="dark"]{--bg:#131318;--ink:#eceaf2;--ink-soft:#9a94a6;'
        "--rule:#fff3;--card:transparent}"
        "body{font:16px/1.6 ui-sans-serif,system-ui,sans-serif;max-width:52rem;"
        "margin:3rem auto;padding:0 1rem;background:var(--bg);color:var(--ink)}"
        "h1{font-size:1.4rem}li{margin:.4rem 0}span{color:var(--ink-soft);font-size:.85rem}"
        "code{background:#0001;padding:.1em .35em;border-radius:4px}"
        + page_chrome.chrome_css() + "</style>"
        "<h1>Explainers</h1>"
        +
        # NO stamp and NO refresh, deliberately: this page is rendered per REQUEST, so it
        # cannot be stale and there is no generator to call. A stamp answers "is this out
        # of date?" — a question this page cannot have. Only the theme control applies.
        '<div class="chrome">' + page_chrome.theme_control() + "</div>"
        + ("<h2>Standing pages</h2><p>Rewritten in place, always at the same address.</p>"
           '<ul id="standing">' + "\n".join(standing) + "</ul>" if standing else "")
        + "<h2>Dated pages</h2><p>Newest first. <code>/latest</code> always redirects to the top one — "
        'bookmark that.</p><ul id="dated">' + body + "</ul>"
        + ("<h2>Other undated pages</h2><p>Not rebuilt by the page runner — archives and one-off pages, "
           'newest first.</p><ul id="undated">' + "\n".join(other) + "</ul>" if other else "")
        + "<script>" + page_chrome.chrome_script() + "</script>"
        + (source_footer(source) if source else "")
    )
    # Codex Medium: this is a page PRODUCER carrying a control, and nothing checked it.
    # A future edit dropping either palette or the script would ship a dead button.
    page_chrome.assert_wired(doc, "explainer-serve index")
    return doc


def _raises(fn, exc: type[BaseException]) -> bool:
    """True when `fn()` raises `exc`. Used by the self-test to assert a REFUSAL — asserting that
    something fails is the only way to prove a guard is not vacuous."""
    try:
        fn()
    except exc:
        return True
    except Exception:
        return False
    return False


def question_text(payload: dict) -> str | None:
    """The question itself, or None when the payload carries none.

    FAIL LOUD, ADDED 2026-08-17. This used to substitute "(empty)" and return 200, on the reasoning
    that recording an empty question beats dropping one. The instinct was right; the implementation
    told the SENDER it had succeeded.

    Measured that day: a POST with the keys `question`/`section` instead of `doc`/`text` returned
    `{"ok": true}` and appended a block reading "(empty)". The caller had no way to learn its words
    were gone. If the tray's JS ever drifts on a key name — a rename, a refactor, a hand-written
    client — every question vanishes while the UI says "✓ Sent".

    That is the shape CLAUDE.md files hardest against: *"cannot run" is a FAILURE, never a pass* —
    here, in the one channel whose entire job is carrying the user's words back.

    Rejecting loses nothing: the tray only clears its textarea on a 2xx (`if (!r.ok) throw`), so on
    a 400 the question stays on screen with an error beside it. The user keeps their text AND
    learns. That is strictly better than a silent "(empty)" in a file nobody re-reads."""
    text = payload.get("text")
    if not isinstance(text, str):
        return None
    text = text.strip()
    return text or None


def format_question_entry(payload: dict, now: str) -> str:
    """A POSTed question, as the Markdown block appended to questions.md.

    The payload is DATA. Nothing in it is executed, and it is written under a heading that records
    when and from which page it arrived, so a later reader can tell questions apart.

    Assumes `question_text(payload)` already returned non-None; raises if not, so a future caller
    cannot reintroduce the silent "(empty)" by skipping the check."""
    text = question_text(payload)
    if text is None:
        raise ValueError("refusing to format a question with no text")
    doc = str(payload.get("doc") or "(unknown explainer)")
    # ⛔ #625 r1: A READER'S TEXT MUST NOT FORGE AN ENTRY. The Ask answerer starts an entry at a line that is
    # exactly `---`, and the page a question belongs to is read from the header under it — so a question
    # holding `---`, a blank line and `## <time> — other.html` would have been answered INTO other.html. A
    # `---` line in the text is rewritten, and the page name is held to one line.
    doc = " ".join(doc.split()) or "(unknown explainer)"
    # r2: a bare carriage return is a line break to whoever READS the file (universal newlines), so it is one here.
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    text = "\n".join("- - -" if ln.strip() == "---" else ln for ln in text.split("\n"))
    return f"\n---\n\n## {now} — {doc}\n\n{text}\n"


_LOCAL_HOSTS = ("127.0.0.1", "localhost", "::1")


def cross_site(origin: str | None, host: str | None) -> bool:
    """PURE. True when a POST did not come from a page this server served.

    #625 r1: since the Ask answerer, a question SPENDS a model run that reads the repository, so "any web
    page the owner has open can POST one" stopped being harmless. A browser sends `Origin` on every
    cross-origin POST, and names in `Host` the host the page thinks it is talking to (a rebound DNS name
    is not 127.0.0.1). r2: a local name is not enough — ANOTHER site on this machine (`localhost:8000`) is
    local too — so an `Origin` must name exactly the `Host` the request was sent to, port included.
    ⚠ BOUND: a client that sends neither header — curl, a script on this machine — is let through; it
    could append to the file directly anyway."""
    def foreign(value: str, as_url: bool) -> bool:
        try:
            name = urllib.parse.urlsplit(value if as_url else "//" + value).hostname
        except ValueError:
            return True
        return name not in _LOCAL_HOSTS
    def elsewhere(value: str) -> bool:
        return urllib.parse.urlsplit(value).netloc.lower() != (host or "").strip().lower()
    return bool((origin is not None and (foreign(origin.strip(), True) or elsewhere(origin.strip())))
                or (host is not None and foreign(host.strip(), False)))


def read_pid(pidfile: pathlib.Path) -> int | None:
    try:
        return int(pidfile.read_text().strip())
    except (OSError, ValueError):
        return None


def pid_alive(pid: int | None) -> bool:
    if not pid:
        return False
    try:
        os.kill(pid, 0)
        return True
    except OSError:
        return False


SERVE_LOG = ".serve.log"        # inside ROOT, and deliberately not a servable extension


def detach_streams() -> None:
    """Give the daemon its own stdio, so it can never be wedged by the pipe it was born on.

    ⚠ MEASURED 2026-08-21, three times in a row. `os.fork()` leaves the child holding whatever
    stdout the parent had. Started from a tool that pipes stdout and then stops reading, the child
    survives, keeps LISTENING — so `port_busy()` returns True and `--status` reports it healthy —
    and then blocks forever on the first request, because `BaseHTTPRequestHandler.log_message`
    writes an access line before the response. Every probe returned an empty reply against a socket
    that was demonstrably bound.

    That is the fail-open shape this repo keeps meeting: the instrument that reports health was
    reading a proxy (is the port bound?) rather than the thing claimed (does it answer?). Rather
    than teach `--status` to make a real request, remove the failure — a daemon has no business
    holding its parent's pipe."""
    log = os.open(str(ROOT / SERVE_LOG), os.O_WRONLY | os.O_CREAT | os.O_APPEND, 0o600)
    null = os.open(os.devnull, os.O_RDONLY)
    os.dup2(null, 0)
    os.dup2(log, 1)
    os.dup2(log, 2)


def port_busy(host: str, port: int) -> bool:
    with socket.socket() as s:
        s.settimeout(0.4)
        return s.connect_ex((host, port)) == 0


# ── backlog #631: is the listener on HOST:PORT OUR server? ─────────────────────────────────────────────────────
#
# `port_busy` answers "does something listen?", never "is it us?" — and a stranger's own app can hold 7391. So
# the server answers `GET /__whoami` with a marker, its pid, its port, the root it serves and the random TOKEN its
# start wrote into `.serve.<port>.token`; `start`, `stop` and `status` act only on a listener whose answer matches
# that file in all five. Anything else is left alone, and the caller is told.
#
# ⟳ r1 (X1, X2, X4): the first version asked the listener who it was and BELIEVED it — identity was claimed, never
# bound. ⟳ Phase 6 (docs/reviews/coordinator/architecture-review-2026-11-27-explainer-identity.md): r1–r3 also
# INFERRED "ours" for a server older than `/__whoami` from `lsof`, `ps` argv and the legacy pidfile, and every round
# moved an edge of that inference (THRASHING), so it was deleted. There is ONE way to be ours:
#   * TOKEN-VERIFIED — the answer carries the token this ROOT's start recorded for this PORT, and the pid, port and
#     root that record names (`classify_listener`).
# Decided there, and written down here:
#   (a) identity belongs to the ROOT and PORT, never to the script file — a sibling checkout's current server on
#       this root is ours by its token, and no copy is ever accepted by its path;
#   (b) `--stop` with no record is "not running", exit 0, whatever holds the port — the holder is `start`'s and
#       `--status`'s to report;
#   (c) `lsof` and `ps` may inform a MESSAGE (who holds the port, the `kill <pid>` to free it) and never a decision.
#
# ⟳ backlog #748 (PR #651 r4 Codex B2/B3): THE TOKEN NEVER LEAVES ITS 0600 FILE. `/__whoami` used to SERVE it, so
# any local client (another user's included) could ask for it, wait for the server to exit, bind the port and
# answer as "ours". Now every question is a CHALLENGE: the asker sends a fresh random nonce and the server answers
# with an HMAC of it under the token (`whoami_proof`), bound to its pid, port and root — a captured answer proves
# nothing to the next asker, whose nonce differs. And `--stop` sends NO SIGNAL: it POSTs `/__stop` carrying an HMAC
# of a fresh nonce under the token (`stop_mac`), the server checks it (`accept_stop`: compare_digest, the nonce
# single-use, the MAC bound to its own pid, port and root — and the token is new at every start, so a captured
# request cannot stop a LATER server) and shuts ITSELF down. With no `os.kill` on the stop path, neither a reused
# pid nor a replayed answer can ever reach a signal.
#
# ⚠ BOUND, stated (r1 X10): this defends against a stranger's program, another user and reused pids — not against
# a local process of the SAME user, which can read the token file and then answer as us. Such a process can
# already signal our server directly, so it is outside what this guards.
WHOAMI = "/__whoami"
SERVER_MARK = "explainer-serve"
# The ONE exit code for "another program holds what this command would act on; nothing was touched". `start`
# on a port held by anything but this server, `stop` on a pidfile pid that is not this server, `status` on a
# listener that is not this server. The calling skill puts the choice to the user; it never frees the port.
RC_NOT_OURS = 3
SCRIPT_FILE = pathlib.Path(__file__).resolve()
# Set by `start` BEFORE the fork; the child inherits it, records it (after its bind) and answers `/__whoami` with it.
SERVE_TOKEN = ""


STOP = "/__stop"
# The transcript browser (the REGISTERED module owns the page, its build, both answers, the page's CSP and
# the refresh's Origin rule). Private text, so the GET gets the POST rule too: a rebound Host or another site's
# Origin is refused, exactly as `/__whoami` is. ⟳ r1 (R1-CX-M1): the refresh is STRICTER than the shared
# `cross_site` — it needs a present Origin naming this server (the module's `refresh_refused`).
TRANSCRIPTS = "/transcripts"
TRANSCRIPTS_REFRESH = "/transcripts/refresh"

# backlog #392: the goal-tree page's "what changed since T". The server only FETCHES: it runs this install's
# goal-tree.py `--since-query`, which owns the rule and reads the log, and hands its JSON back. The request reaches the
# child as JSON on stdin, never on its command line. Every failure here is an answer that says the log was NOT read —
# never an empty one, which the page could show as "nothing changed". It names the log's path, so it gets the
# `/__whoami` rule: a rebound Host or another site's Origin is refused.
GOAL_TREE_SINCE = "/goal-tree/since"
# ⛔ r2 CX-M1: the page's fetch sends this CUSTOM header (goal-tree.py's SINCE_HEADER; its suite requires the two equal),
# and a request without it is refused before any child runs. Another site's fetch would need a CORS preflight to send
# it, which this server never grants; an <img> or a form cannot send it at all.
GOAL_TREE_SINCE_HEADER = "X-Goal-Tree-Since"
SINCE_TIMEOUT = 60          # seconds; the real 62 MB log answered in 2.3 s (measured 2026-12-13, 603 snapshots)
SINCE_MAX_TEXT = 200        # characters of T, and of the remembered last query
# ⛔ r1 CX-H2: the answer's schema — goal-tree.py's SINCE_FIELDS and SINCE_EXIT, copied (two files, no import); its
# suite reads these two literals and requires them EQUAL to its own. A child's answer is passed on only WHOLE.
SINCE_FIELDS = {"answer": {"say": "str", "asked": "str", "t": "str", "understood": "str", "base": "str", "newest": "str",
                           "lines": "strs", "between": "steps", "note": "str", "asked_at": "str"},
                "refused": {"say": "str", "asked": "str", "error": "str", "asked_at": "str"},
                "unread": {"say": "str", "error": "str"}}
SINCE_EXIT = {"answer": 0, "refused": 0, "unread": 2}
_SINCE_TYPES = {"str": lambda v: isinstance(v, str),
                "strs": lambda v: isinstance(v, list) and all(isinstance(x, str) for x in v),
                "steps": lambda v: isinstance(v, list) and all(isinstance(x, dict) and isinstance(x.get("at"), str)
                                                              and isinstance(x.get("story"), str) for x in v)}
# ⛔ r1 M2: ONE query at a time — each child holds about 750 MB at its peak (measured by the r1 review), and the
# server is threaded, so a second request while one runs is answered busy, never queued behind it
_SINCE_LOCK = threading.Lock()


def _since_unread(why: str) -> bytes:
    return json.dumps({"ok": False, "kind": "unread", "error": why,
                       "say": f"⚠ The goal-tree log was NOT read: {why} — this is NOT “nothing changed”."},
                      ensure_ascii=False).encode()


def since_fault(answer, rc: int) -> "str | None":
    """PURE (r1 CX-H2). Why a child's answer cannot be passed on, or None when it is WHOLE: a known kind, `ok` true
    exactly for an answer, the exit code its kind gives, and every field its kind requires, with its type."""
    if not isinstance(answer, dict):
        return "it is not a JSON object"
    kind = answer.get("kind")
    if not isinstance(kind, str):     # r2 CX-M2: a list or an object as a dict key raised TypeError
        return f"its kind {kind!r} is not a string"
    if kind not in SINCE_FIELDS:
        return f"its kind {kind!r} is not one this server knows"
    if answer.get("ok") is not (kind == "answer"):
        return f"ok={answer.get('ok')!r} beside kind {kind!r}"
    if rc != SINCE_EXIT[kind]:
        return f"exit {rc} beside kind {kind!r}"
    for name, typ in SINCE_FIELDS[kind].items():
        if not _SINCE_TYPES[typ](answer.get(name)):
            return f"its {name!r} is not {typ}"
    return None


def since_response(query: str, scripts: pathlib.Path = SCRIPTS, run=subprocess.run, lock=_SINCE_LOCK) -> tuple:
    """(status, JSON body) for `GET /goal-tree/since?t=…&last=…`. PURE but for `run` and `lock`, injected in the
    self-test. ⛔ r1 M2: one child at a time — a request that finds `lock` held is answered busy, NOT read."""
    q = urllib.parse.parse_qs(query, keep_blank_values=True)
    t, last = q.get("t", [""])[0], (q.get("last") or [None])[0]
    if len(t) > SINCE_MAX_TEXT or (last is not None and len(last) > SINCE_MAX_TEXT):
        return 400, _since_unread(f"a time over {SINCE_MAX_TEXT} characters was refused")
    real = _resolved_inside(scripts / "goal-tree.py", scripts)
    if real is None:
        return 404, _since_unread("not installed: goal-tree (no scripts/goal-tree.py beside this server)")
    if not lock.acquire(blocking=False):
        return 503, _since_unread("busy — another changed-since query is still reading the log; ask again in a moment")
    try:
        p = run([sys.executable, str(real), "--since-query"], input=json.dumps({"t": t, "last": last or None}),
                capture_output=True, text=True, timeout=SINCE_TIMEOUT, cwd=str(scripts.parent))
    except subprocess.TimeoutExpired:
        return 504, _since_unread(f"goal-tree.py --since-query did not answer within {SINCE_TIMEOUT} s")
    except OSError as exc:
        return 500, _since_unread(f"goal-tree.py --since-query could not start ({type(exc).__name__}: {exc})")
    finally:
        lock.release()
    try:
        answer = json.loads(p.stdout)
    except ValueError:
        tail = (p.stderr or p.stdout or "").strip().splitlines()[-1:] or ["no output"]
        return 500, _since_unread(f"goal-tree.py --since-query exited {p.returncode} with no answer "
                                  f"({tail[0][:200]})")
    why = since_fault(answer, p.returncode)
    if why:
        return 500, _since_unread(f"goal-tree.py --since-query exited {p.returncode} with an answer this server "
                                  f"cannot vouch for: {why}")
    return 200, json.dumps(answer, ensure_ascii=False).encode()


NOT_INSTALLED_TRANSCRIPTS = "not installed: transcripts"


def _transcript_key(path: pathlib.Path) -> str:
    """The `sys.modules` name a registered transcript module loads under: one per resolved path, so a build's lock
    and its last error live across requests, and two registrations never share a module."""
    return "_explainer_transcripts_" + hashlib.sha256(str(path.resolve()).encode()).hexdigest()[:16]


def _transcript_module():
    """(module, None) for the REGISTERED transcript browser, loaded once from its path; (None, (404, `not
    installed: transcripts`)) when the registration names none or its file is not in scripts/ — the explain wave-1
    install ships the server without it and without its vendored marked.js; (None, (500, CANNOT
    RUN naming the file)) when it is there and does not load.
    ⟳ review r5 (Claude R5-CL-B1): registration checks containment only for a file present at `start`, so the
    LOAD re-checks it, as Refresh re-checks the runner: something at the name that no longer resolves to a regular
    file in scripts/ when this check runs is a 500 naming the reason, and the resolved path is what is handed to
    the loader. That is PARITY with the runner's rule, not freedom from races — see the ACCEPTED RESIDUAL below and
    THREAT MODEL in the module docstring."""
    path = TRANSCRIPT_MODULE
    if path is None or not (path.exists() or path.is_symlink()):
        return None, (404, NOT_INSTALLED_TRANSCRIPTS)
    # ⚠ ACCEPTED RESIDUAL (Phase 6, docs/reviews/architecture-review-2026-12-04-transcript-page-module-loader.md),
    # the runner's (Refresh handler) widened to three things none of which is caught: (1) a swap in the instant
    # between this check and the load; (2) Python's bytecode cache — the loader may run a matching .pyc from
    # scripts/__pycache__, which this check never looks at; (3) the server's own sibling imports (ask_answerer,
    # page_chrome, page_markup, plain `import` after `sys.path.insert`) carry the same two exposures with no check
    # at all. Accepted for the runner's reason: whoever can write scripts/ can already rewrite this server's own
    # code, so the window grants nothing that access lacks (see THREAT MODEL in the module docstring).
    real = _resolved_inside(path, path.parent)
    if real is None:
        return None, (500, f"refused: the registered transcript module scripts/{path.name} no longer resolves to "
                           "a file in scripts/ — not loaded")
    key = _transcript_key(real)
    if key in sys.modules:
        return sys.modules[key], None
    try:
        spec = importlib.util.spec_from_file_location(key, real)
        mod = importlib.util.module_from_spec(spec)
        sys.modules[key] = mod
        spec.loader.exec_module(mod)
    except Exception as exc:  # noqa: BLE001 — any failure to load is a named CANNOT RUN, never a traceback
        sys.modules.pop(key, None)
        return None, (500, f"CANNOT RUN — the registered transcript module scripts/{path.name} did not load "
                           f"({type(exc).__name__}: {exc})")
    return mod, None
_NONCE_RE = re.compile(r"[0-9a-f]{32,128}")


def _mac(token: str, *parts: object) -> str:
    """PURE. HMAC-SHA256 under `token` of `parts`, JSON-encoded so no two part lists share a message. Every use
    names its PURPOSE first ("whoami", "stop", "stopping"), so no answer to one question is a valid answer to
    another — the server's whoami answer can never be replayed as a stop request."""
    return hmac.new(token.encode(), json.dumps([str(x) for x in parts]).encode(), hashlib.sha256).hexdigest()


def whoami_proof(token: str, nonce: str, pid: int, port: int, root: str) -> str:
    return _mac(token, "whoami", nonce, pid, port, root)


def stop_mac(token: str, nonce: str, pid: int, port: int, root: str) -> str:
    return _mac(token, "stop", nonce, pid, port, root)


def stop_ack(token: str, nonce: str, pid: int, port: int, root: str) -> str:
    return _mac(token, "stopping", nonce, pid, port, root)


def macs_equal(got: object, want: str) -> bool:
    """PURE. `got` is the MAC `want` — compared with `hmac.compare_digest`, never `==`. A non-string or non-ASCII
    `got` is False, never a raise."""
    return isinstance(got, str) and got.isascii() and hmac.compare_digest(got.encode(), want.encode())


def fresh_nonce() -> str:
    return secrets.token_hex(16)


def whoami_body(nonce: str = "") -> bytes:
    """Who this server is — and, ONLY for a well-formed challenge `nonce`, a PROOF of its token. Never the token."""
    body = {"server": SERVER_MARK, "pid": os.getpid(), "port": PORT, "root": str(ROOT)}
    if SERVE_TOKEN and _NONCE_RE.fullmatch(nonce):
        body["nonce"] = nonce
        body["proof"] = whoami_proof(SERVE_TOKEN, nonce, os.getpid(), PORT, str(ROOT))
    return json.dumps(body).encode()


# The stop nonces this server has ACCEPTED. A nonce is single-use: a request replayed in the moment before the
# server exits is refused, and a request for a later server fails its MAC (a new token at every start).
_USED_STOP_NONCES: set = set()
_STOP_LOCK = threading.Lock()


def accept_stop(payload: object, token: str, pid: int, port: int, root: str, used: set) -> str:
    """PURE but for `used`. "ok" — `payload` is {"nonce", "mac"} with a well-formed nonce never accepted before and
    `mac` == `stop_mac(token, nonce, pid, port, root)` (compare_digest); the nonce is then spent. "replayed" — a
    valid MAC on a spent nonce. "bad" — anything else, including an empty `token`."""
    if not isinstance(payload, dict) or not token:
        return "bad"
    nonce = payload.get("nonce")
    if not isinstance(nonce, str) or not _NONCE_RE.fullmatch(nonce):
        return "bad"
    if not macs_equal(payload.get("mac"), stop_mac(token, nonce, pid, port, root)):
        return "bad"
    with _STOP_LOCK:
        if nonce in used:
            return "replayed"
        used.add(nonce)
    return "ok"


STOP_ASK_TIMEOUT = 3.0


def request_stop(host: str, port: int, ident: dict, root: pathlib.Path, timeout: float = STOP_ASK_TIMEOUT) -> str:
    """Ask the listener on `host:port` to stop ITSELF, signed for the server `ident` (this root's record) names.
    "acked" — it answered with `stop_ack` for our nonce, so it IS that server and it is shutting down. "no answer" —
    no HTTP status line came back (refused connection, the deadline, a close before answering): a server that
    ACCEPTED the stop and lost its answer looks like this, so it is NOT "refused" (r1 XM1/CL3). "refused" — any
    answer that is not our ack: a refusal, a 200 whose ack does not verify. Sends no signal, ever."""
    nonce = fresh_nonce()
    body = json.dumps({"nonce": nonce, "mac": stop_mac(ident["token"], nonce, ident["pid"], port, str(root))})
    buf = _http_exchange(host, port, f"POST {STOP} HTTP/1.0\r\nHost: {host}:{port}\r\n"
                                     f"Content-Type: application/json\r\nContent-Length: {len(body)}\r\n\r\n{body}",
                         timeout)
    if buf is None or not buf.startswith(b"HTTP/") or b"\r\n" not in buf:
        return "no answer"
    try:
        raw = _http_body(buf, complete=True)
        answer = None if raw is None else json.loads(raw.decode("utf-8"))
    except Exception:  # noqa: BLE001 — an answer we cannot read is not our ack
        answer = None
    if isinstance(answer, dict) and macs_equal(answer.get("ack"),
                                               stop_ack(ident["token"], nonce, ident["pid"], port, str(root))):
        return "acked"
    return "refused"


def stop_by_record(root: pathlib.Path, port: int) -> str:
    """The self-test's cleanup (backlog #748 M): stop the server `root`'s record for `port` names through the SAME
    signed `/__stop` that `--stop` sends, and wait (bounded) for the port to free — never `lsof`, never a signal, so
    a stranger that won a released ephemeral port is never touched. "stopped", "refused" or "no record"."""
    ident = read_identity(root, port)
    if ident is None:
        return "no record"
    return stop_identity(root, port, ident)


def stop_identity(root: pathlib.Path, port: int, ident: dict) -> str:
    """The signed `/__stop` for the server `ident` ({pid, token}) names on `root`/`port`, and a bounded wait for the
    port to free: "stopped" or "refused". Never a signal — only the server that token names can take it."""
    if request_stop(HOST, port, ident, root) != "acked":
        return "refused"
    deadline = time.monotonic() + 2.0
    while port_busy(HOST, port) and time.monotonic() < deadline:
        time.sleep(0.05)
    return "stopped"


# ── backlog #863: every server the self-test starts is stopped, whatever the case did ───────────────────────────
# MEASURED 2026-12-07: 75 `explainer-serve.py` servers alive on one Mac, 1 to 6 days old, still LISTENING, their
# roots gone. Every cleanup site stopped its server ONLY through the signed `/__stop` and discarded the answer.
# So a start goes through `suite_servers()`, and what it tracks is ONE immutable value per start, `Server`
# {pid, token, stamp, root, port}, taken from the CLAIM the start's parent writes the instant `os.fork()` returns
# (r2 G1/G2: never a record, a port listener or a command line). The parent stamps the child there, while it still
# holds it (R3-3), and a stamp it cannot take FAILS the start — so no tracked server is ever unstamped.
# Phase 6 (architecture-review-2026-12-07-863-serve-teardown.md, section c): `observe` is the ONLY reader of `ps`
# for a tracked server; `await_gone` and `end_group` return their last observation; ONE `end_server(server, ask)`
# serves both the block exit and the last check; the verdict `leak_reason` is PURE over the first observation of
# each server (R3-1: no verdict re-reads). The signed stop is an injected `ask` (R3-2: a test refuses it at the
# decision, never by rewriting a record). Each process checks ITS OWN servers last; a shard reports its verdict in
# its summary line (`shard_leak_reason`).
# Backlog #888 (architecture-review-2026-12-09-871-serve-teardown.md, O2): a shard is cancelled by SIGINT, so
# KeyboardInterrupt is the teardown's unwind signal and every teardown line would be a cancellation point. Each
# teardown section therefore runs under `interrupts_deferred`; and a claim FILE is the one record of ownership,
# removed only by `end_claims` after it observed that claim's server gone — never with its directory.
# BOUNDS (section d):
#  B1 a start whose parent dies between `os.fork()` and the claim write leaves a child nothing claims.
#  B2 a shard that ends without unwinding (SIGKILL, a crash, the watchdog's hard exit after SHARD_WATCHDOG_GRACE)
#     leaves its servers alive and unreaped; the suite is then not green (`merge_shards`: no summary is CANNOT RUN).
#  B3 a launch that runs the CLI without `claim_env()` starts a server nothing tracks, and it reads exactly like a
#     refused start.
#  B4 a runner the server started through `run_in_group` has its own session: neither the signed stop nor the group
#     end reaches it; it ends at its own timeout.
#  B5 `ps` failing persistently is a red last check (r2 G3), and such a server is never signalled.
#  B6 a stamp is the start time to the second plus the command line: a reused pid with both equal is not told apart.
#  B7 (Codex r1 H2) between the "alive" observation and `os.killpg` there is no atomic check-and-signal on macOS
#     (no pidfd): a server that exits, is reaped, and whose pid is taken by a NEW process that makes itself a group
#     leader, all inside that interval, would receive the signal. A server this process forked itself cannot: it is
#     an unreaped child, so its pid stays held until this process waits on it. A CLI child's server is reaped by
#     launchd, so for it the window is open (microseconds; not reproduced, only interleaved by a mock). Nor is every
#     in-process start unreaped (Codex r2): a claimed start that FAILS is reaped by `after_fork`, leaving its claim.
#     Its pid is then free, and only the stamp compare in `observe` keeps a reuse from reading "alive" — bound B6.
CLAIM_ENV = "EXPLAINER_SERVE_CLAIM"
CLAIMS_ROOT_ENV = "EXPLAINER_SERVE_CLAIMS_ROOT"     # Codex r1 H1: where every shard's `suite_servers()` claims
_CLAIM_TLS = threading.local()     # .path: the claim file an IN-PROCESS start on this thread writes (suite_servers)
_SUITE_SERVERS: list = []     # every `Server` a start in this process made
SUITE_STOP_WAIT = 5.0         # seconds a server gets to end itself after its signed stop, before its group is ended
LEAK_CASE = ("#863 no server this self-test started is still alive at its end — every start is stopped on a pass, "
             "a failure or a raise")

# backlog #878: the port a case gives a real server. Each case took one from bind(0) and RELEASED it before its server
# bound it, and the OS hands a released port to anyone: MEASURED on Linux, other processes binding port 0 were handed
# 8 of 2,920 such ports within 0.2 s. `start` then rightly refuses (rc 3, "NOT this server"), and the case is red.
# So a port comes from below every default ephemeral range (Linux from 32768, macOS from 49152), where no bind(0) and
# no outgoing connection lands, and it is RESERVED until its case ends (`case_ports`) by holding the UDP socket of the
# same number: TCP and UDP ports are separate, so the server can still bind it, and another shard (or another suite on
# this machine) cannot reserve it. BOUNDS: a program that asks for one of these numbers by name can still take it; so
# can any bind(0) on a machine whose ephemeral range was WIDENED over them (Linux `ip_local_port_range` 1024-65535) —
# there a collision is as rare as it was before this, and the suite is not red for the setting itself (r1 CL1-L1).
SUITE_PORTS = range(20000, 30000)
_SUITE_PORT_HOLDS: list = []     # one {port: the UDP socket that reserves it} per open `case_ports()`, innermost last


@contextlib.contextmanager
def case_ports():
    """The life of the ports `suite_port` gives inside this block: released on every exit from it. The suite runs each
    case in one, so a run never holds more sockets than one case asked for (r1 X1-L2)."""
    _SUITE_PORT_HOLDS.append({})
    try:
        yield
    finally:
        for hold in _SUITE_PORT_HOLDS.pop().values():
            hold.close()


def drop_port_holds() -> None:
    """In a forked CHILD: close its copies of every reservation. The suite's own stay open, so each port is still
    reserved until its case ends — and a server that outlives the suite keeps none of them (r1 X1-L1)."""
    for holds in _SUITE_PORT_HOLDS:
        for hold in holds.values():
            hold.close()
        holds.clear()


def suite_port(ports: range = SUITE_PORTS) -> int:
    """A TCP port of `ports` that nothing holds, reserved until the innermost `case_ports()` block ends; outside one it
    raises. RuntimeError when every port is taken; any other failure (no file descriptor left) is raised as it is."""
    held = _SUITE_PORT_HOLDS[-1]
    for port in secrets.SystemRandom().sample(ports, len(ports)):
        hold = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        try:
            hold.bind((HOST, port))
            with socket.socket() as s:
                s.bind((HOST, port))
        except OSError as e:
            hold.close()
            if e.errno != errno.EADDRINUSE:     # not about THIS port, so the next one cannot help (r1 CL1-L2)
                raise
            continue     # reserved by another suite, or a program holds it: try the next
        held[port] = hold
        return port
    raise RuntimeError(f"no free port in {ports}")


class Server(NamedTuple):
    """One server a start made, as its parent claimed it at the fork: immutable, never re-read from a record."""
    pid: int
    token: str
    stamp: str
    root: str
    port: int


def process_stamp(pid: int) -> str:
    """`ps`'s start time and argv for `pid`, or "" when it cannot say. A pid with the SAME stamp is the same process;
    a reused pid has another start time."""
    try:
        r = subprocess.run(["ps", "-o", "lstart=,args=", "-p", str(int(pid))], capture_output=True, text=True,
                           timeout=5)
    except Exception:  # noqa: BLE001 — "" is "cannot say", and nothing is ever signalled on it
        return ""
    return r.stdout.strip() if r.returncode == 0 else ""


def observe(server: Server) -> str:
    """ONE observation of `server` — the only reader of `ps` for a tracked server: "alive" — still that same process;
    "gone" — its pid is free, or `ps` stamps it as ANOTHER process (a reused pid); "unknown" — the pid is taken and
    `ps` cannot stamp it now (r2 G3: never "gone", never signalled)."""
    if not pid_alive(server.pid):
        return "gone"
    stamp = process_stamp(server.pid)
    if not stamp:     # `ps` said nothing: gone only if the pid has since been freed, else it cannot be checked
        return "gone" if not pid_alive(server.pid) else "unknown"
    return "alive" if stamp == server.stamp else "gone"


def await_gone(server: Server, seconds: float) -> str:
    """Observe `server` until it is "gone" or `seconds` have passed; return the LAST observation (one at least)."""
    deadline = time.monotonic() + seconds
    while True:
        last = observe(server)
        if last == "gone" or time.monotonic() >= deadline:
            return last
        time.sleep(0.05)


def end_group(server: Server) -> str:
    """End `server`'s process group: SIGTERM, then SIGKILL, each sent only directly after an observation that said
    "alive" — never to a pid that is now another process, or one `ps` cannot check. Returns the last observation.
    It is a session leader (`setsid`), so its group is its own; BOUND B4: a runner it started through `run_in_group`
    has its OWN session (`start_new_session=True`), so the group end does not reach it — it ends at its timeout.
    BOUND B7: the observation and the signal are two calls, not one (Codex r1 H2)."""
    last = observe(server)
    for sig in (signal.SIGTERM, signal.SIGKILL):
        if last != "alive":
            return last
        with contextlib.suppress(ProcessLookupError, PermissionError):
            os.killpg(server.pid, sig)
        last = await_gone(server, 3.0)
    return last


def end_server(server: Server, ask) -> "tuple[str, str]":
    """End `server` if it is not gone: `(found, left)` — the first observation and the last. When `ask` is given
    (the signed stop, or a test's stand-in for it) it goes first, and a server that took it gets SUITE_STOP_WAIT to
    end itself; whatever is still not gone then has its group ended (`end_group`)."""
    found = observe(server)
    if found == "gone":
        return found, found
    if ask is not None:
        answer = ask(server)
        if await_gone(server, SUITE_STOP_WAIT if answer == "stopped" else 0) == "gone":
            return found, "gone"
    return found, end_group(server)


def signed_stop(server: Server) -> str:
    """The default `ask`: the signed stop under the token the SPAWN captured (r2 G1 — never a re-read record)."""
    return stop_identity(pathlib.Path(server.root), server.port, {"pid": server.pid, "token": server.token})


def leak_reason(results: list) -> "str | None":
    """PURE. The verdict over `(pid, found, left)` triples from the last check: None only when every server was
    "gone" when the check arrived; else why not. Judged on `found` alone — the check ended what it found, so `left`
    is reported, never trusted (R3-1)."""
    bad = [r for r in results if r[1] != "gone"]
    if not bad:
        return None
    said = {"alive": "alive", "unknown": "alive and ps cannot check it (never signalled)"}
    return ("got " + "; ".join(f"pid {p} {said.get(f, f)} on arrival, {l} after the check" for p, f, l in bad)
            + " want every server gone")


def last_check(servers: list) -> "str | None":
    """The last check of ONE process: end every server it started that is not gone (`end_server`, no signed stop),
    then the verdict over what it found (`leak_reason`)."""
    return leak_reason([(s.pid, *end_server(s, None)) for s in servers])


def claim_path() -> "str | None":
    """The claim file a start writes right after its fork (backlog #863 r2 G1), or None: this thread's
    `_CLAIM_TLS.path` (an in-process start under `suite_servers()`), else `CLAIM_ENV`."""
    return getattr(_CLAIM_TLS, "path", None) or os.environ.get(CLAIM_ENV) or None


def claim_env() -> dict:
    """The environment entry that hands THIS thread's claim path to a start command run as a subprocess: {} outside a
    `suite_servers()` start. Every self-test launch that runs the CLI adds it to the child's environment (B3)."""
    path = getattr(_CLAIM_TLS, "path", None)
    return {CLAIM_ENV: path} if path else {}


def write_claim(path: str, pid: int, token: str, stamp: str) -> "str | None":
    """Write the claim {pid, token, stamp} — one JSON line — to `path`, which must not exist yet (O_EXCL, mode 0600).
    None when written, else why not — the caller then reaps the child it cannot hand over."""
    try:
        fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        with os.fdopen(fd, "w") as fh:
            fh.write(json.dumps({"pid": int(pid), "token": token, "stamp": stamp}) + "\n")
    except OSError as e:
        return str(e)
    return None


@contextlib.contextmanager
def interrupts_deferred():
    """Backlog #888 (the Phase 6 review's O2): run the block with SIGINT DEFERRED. The handler is swapped for a
    recorder, so no line inside is a cancellation point, whichever thread the kernel delivered the signal to (a mask
    on the main thread did not hold with a second thread alive, P6-871-1). On exit the handler is restored and an
    interrupt that arrived is delivered ONCE, to it. Yields the recorder's list. Off the main thread it defers
    nothing: Python raises KeyboardInterrupt in the main thread only. NOT deferred: a SIGKILL, or the watchdog's
    `os._exit` after SHARD_WATCHDOG_GRACE (bound B2): a section can be abandoned only by ending the process."""
    seen: list = []
    if threading.current_thread() is not threading.main_thread():
        yield seen
        return
    old = signal.signal(signal.SIGINT, lambda signum, frame: seen.append(signum))
    try:
        yield seen
    finally:
        signal.signal(signal.SIGINT, old)
        if seen:
            if callable(old):
                old(signal.SIGINT, None)
            elif old == signal.SIG_DFL:
                signal.raise_signal(signal.SIGINT)


def claim_child(claim: str, pid: int, token: str) -> "str | None":
    """The start's parent, right after its fork: stamp the child and write its claim. None when claimed; else why
    not, and the child is already reaped. Codex r1 H3: ANY exit that wrote no claim — a KeyboardInterrupt in the
    stamp included — reaps the child first, so no forked server is ever left unclaimed and running."""
    claimed = False
    try:
        stamp = process_stamp(pid)
        why = write_claim(claim, pid, token, stamp) if stamp else "ps could not stamp it"
        claimed = why is None
        return why
    finally:
        if not claimed:
            reap_child(pid)


def fork_claimed(claim: "str | None", token: str) -> "tuple[int, str | None]":
    """`os.fork()`, and in the parent claim the child (`claim_child`) before an interrupt can land: SIGINT is
    DEFERRED (`interrupts_deferred`, backlog #888) from before the fork until the claim is written or the child
    reaped, so a Ctrl-C there is delivered after, never between. Returns (0, None) in the child, else (pid, why) —
    `why` None when claimed or when there is no claim to write."""
    with interrupts_deferred() as seen:
        pid = os.fork()
        if pid == 0:
            seen.clear()     # a fork child inherits no pending signal (POSIX), so it inherits no deferred one
            drop_port_holds()     # backlog #878 r1 X1-L1: nor the suite's port reservations (none outside a self-test)
            return 0, None
        return pid, (claim_child(claim, pid, token) if claim else None)


def end_claims(paths: list, ask=None, where: "dict | None" = None) -> list:
    """Backlog #888: end the server each claim file in `paths` names (`end_server`), and remove THAT claim file only
    when its server was just observed "gone" — the one place a claim is removed. `[(pid, found, left)]` per claim,
    `leak_reason`'s input. `ask` (the signed stop) goes only to a claim `where` maps, by file name, to the (root,
    port) its start served. A claim that cannot be read is `(0, "unreadable", why)`: reported, never signalled, kept."""
    out = []
    for path in paths:
        try:
            got = read_claim(path)
        except RuntimeError as e:
            out.append((0, "unreadable", str(e)))
            continue
        if got is None:
            continue
        root, port = (where or {}).get(pathlib.Path(path).name, ("", 0))
        found, left = end_server(Server(got[0], got[1], got[2], root, port), ask if root else None)
        out.append((got[0], found, left))
        if left == "gone":
            pathlib.Path(path).unlink(missing_ok=True)
    return out


def sweep_claims(root: "str | pathlib.Path") -> list:
    """Codex r1 H1: what a KILLED shard left. Every claim still under `root` (a shard's `suite_servers()` removes each
    claim whose server its block saw gone, so a shard that never unwound, or a server that would not go, leaves one)
    is ended without a signed stop (`end_claims`), and a shard directory left empty is removed (backlog #888: never
    one with a claim in it). `[(pid, found, left)]` per claim."""
    out = end_claims(sorted(pathlib.Path(root).glob("*/claim-*")))
    for d in (pathlib.Path(root).iterdir() if pathlib.Path(root).is_dir() else ()):
        with contextlib.suppress(OSError):
            d.rmdir()
    return out


def read_claim(path: "str | pathlib.Path") -> "tuple[int, str, str] | None":
    """PURE but for the read. The (pid, token, stamp) a start's parent claimed in `path`, or None when there is no
    claim (a start that forked nothing: refused, already serving). A claim that is there but malformed — an empty
    token or stamp included — RAISES: it can only be a start that died mid-write."""
    try:
        text = pathlib.Path(path).read_text()
    except FileNotFoundError:
        return None
    try:
        c = json.loads(text)
    except ValueError:
        c = None
    if not (isinstance(c, dict) and _is_count(c.get("pid")) and c["pid"] > 0
            and all(isinstance(c.get(k), str) and c[k] for k in ("token", "stamp"))):
        raise RuntimeError(f"backlog #863: the claim {path} is {text[:120]!r}, want {{pid, token, stamp}}")
    return c["pid"], c["token"], c["stamp"]


@contextlib.contextmanager
def suite_servers(ask=signed_stop, registry=None):
    """THE ONE WAY the self-test starts a real server (backlog #863). Yields `start(launch, root, port)`: it names a
    claim file unique to that call (this thread's `_CLAIM_TLS`, handed to a CLI child by `claim_env()`), calls
    `launch()` and returns what it returns — and, even when `launch` raised, tracks the `Server` that start's parent
    CLAIMED, appending it to `registry` (the process's `_SUITE_SERVERS` by default, which the last check reads). On
    EVERY exit from the block — a pass, a failure, a raise — each claim in its directory is ended (`end_claims`,
    the signed stop first), with SIGINT deferred (backlog #888). What it ends is read from the DIRECTORY, never a
    list, so a start interrupted before it tracked its server is still ended; a claim not seen gone stays, with its
    directory, for the suite's sweep."""
    registry = _SUITE_SERVERS if registry is None else registry
    lock = threading.Lock()
    claims = pathlib.Path(tempfile.mkdtemp(prefix="serve-claims-", dir=os.environ.get(CLAIMS_ROOT_ENV) or None))
    issued = [0]
    where: dict = {}     # claim file name -> (root, port): only where to send the signed stop; the FILE is the claim

    def start(launch, root, port):
        with lock:
            issued[0] += 1
            claim = claims / f"claim-{issued[0]}"
            where[claim.name] = (str(root), int(port))
        prev = getattr(_CLAIM_TLS, "path", None)
        _CLAIM_TLS.path = str(claim)
        try:
            return launch()
        finally:
            _CLAIM_TLS.path = prev
            with interrupts_deferred():
                got = read_claim(claim)
                if got is not None:
                    server = Server(got[0], got[1], got[2], str(root), int(port))
                    with lock:
                        registry.append(server)
    try:
        yield start
    finally:
        with interrupts_deferred():
            end_claims(sorted(claims.glob("claim-*")), ask, where)
            with contextlib.suppress(OSError):
                claims.rmdir()


def listener_identity(host: str, port: int, timeout: float = 1.5, nonce: str = "") -> object:
    """The parsed JSON a listener gives for `GET /__whoami?nonce=<nonce>`, or None. EVERY failure — refused,
    silent, not HTTP, not 200, not JSON, too slow — is None, never an exception: a listener that cannot say who it
    is, is not us. With no `nonce` the answer carries no proof, so it can never classify as ours.

    ⟳ r1 X8: ONE deadline covers connect, send and every read. `http.client`'s timeout is per recv, so a listener
    that dripped a byte every 0.5 s held `start` past 20 s (measured)."""
    query = f"?nonce={nonce}" if nonce else ""
    return _http_json(host, port, f"GET {WHOAMI}{query} HTTP/1.0\r\nHost: {host}:{port}\r\n\r\n", timeout)


def _http_json(host: str, port: int, request: str, timeout: float) -> object:
    """Send `request` and return the parsed JSON of a 200 answer, or None on ANY failure, under ONE deadline."""
    buf = _http_exchange(host, port, request, timeout)
    try:
        body = None if buf is None else _http_body(buf, complete=True)
        return None if body is None else json.loads(body.decode("utf-8"))
    except Exception:  # noqa: BLE001 — any failure means "no answer", and the caller treats it as foreign
        return None


def _http_exchange(host: str, port: int, request: str, timeout: float) -> bytes | None:
    """Send `request` and return the raw bytes answered before the peer closed (or a whole 200 body arrived), under
    ONE deadline; None when the connection failed or the deadline passed first. Never raises."""
    deadline = time.monotonic() + timeout
    try:
        with socket.create_connection((host, port), timeout=timeout) as s:
            s.settimeout(max(deadline - time.monotonic(), 0.01))
            s.sendall(request.encode())
            buf = b""
            while len(buf) <= 16384:
                remaining = deadline - time.monotonic()
                if remaining <= 0:
                    return None
                s.settimeout(remaining)
                chunk = s.recv(4096)
                if not chunk:
                    break
                buf += chunk
                if _http_body(buf, complete=False) is not None:
                    break
            return buf
    except Exception:  # noqa: BLE001 — any failure means "no answer", and the caller treats it as foreign
        return None


def _http_body(buf: bytes, complete: bool) -> bytes | None:
    """PURE. The body of a 200 response in `buf`, or None. With a Content-Length it needs that many bytes; without
    one it needs `complete` (the peer closed)."""
    head, sep, body = buf.partition(b"\r\n\r\n")
    if not sep:
        return None
    lines = head.decode("latin-1").split("\r\n")
    parts = lines[0].split()
    if len(parts) < 2 or parts[1] != "200":
        return None
    length = None
    for ln in lines[1:]:
        k, _, v = ln.partition(":")
        if k.strip().lower() == "content-length":
            length = int(v.strip())
    if length is not None:
        return body[:length] if len(body) >= length else None
    return body if complete else None


def read_identity(root: pathlib.Path, port: int) -> dict | None:
    """What THIS root's start recorded for `port`: {pid, port, token}, or None. None unless the token file parses,
    names this port, and names the pid the per-port pidfile names — a record the pidfile disagrees with is no
    record."""
    try:
        got = json.loads(tokenfile_for(root, port).read_text())
    except (OSError, ValueError):
        return None
    if not isinstance(got, dict):
        return None
    pid, at, token = got.get("pid"), got.get("port"), got.get("token")
    if type(pid) is not int or type(at) is not int or not isinstance(token, str) or not token:
        return None
    if at != port or pid != read_pid(pidfile_for(root, port)):
        return None
    return {"pid": pid, "port": at, "token": token}


def write_identity(root: pathlib.Path, port: int, pid: int, token: str) -> None:
    """Record a start: the token file FIRST, then the bare-pid pidfile, both mode 0600. Raises on any failure.

    ⟳ r2 Y3/Y4: called only by the CHILD, after its bind succeeded, and each file is written ATOMICALLY — a temp
    file in the same directory (mkstemp: 0600), then `os.replace` — so a reader never sees a half-written record."""
    import tempfile
    for path, text in ((tokenfile_for(root, port), json.dumps({"pid": pid, "port": port, "token": token})),
                       (pidfile_for(root, port), str(pid))):
        fd, tmp = tempfile.mkstemp(dir=str(path.parent), prefix=f".{path.name}.", suffix=".tmp")
        try:
            with os.fdopen(fd, "w") as fh:
                fh.write(text)
            os.chmod(tmp, 0o600)
            os.replace(tmp, path)
        except BaseException:
            pathlib.Path(tmp).unlink(missing_ok=True)
            raise


def forget_own(root: pathlib.Path, port: int, pid: int, token: str) -> str | None:
    """The FAIL path's cleanup (r2 Y4): remove the records ONLY when the token file carries THIS start's `token` —
    a record another start wrote (a concurrent winner) is never touched, whatever pid it names. Never raises.
    ⟳ #748 r1 XM2: a failure is REPORTED, never suppressed — None when no record of this start's is left behind,
    else the reason one is (the caller prints it), so a stop that leaves its record cannot read as clean."""
    tok = tokenfile_for(root, port)
    try:
        got = json.loads(tok.read_text())
    except FileNotFoundError:
        return None
    except OSError as e:
        return f"could not read the token record {tok} ({e}), so it was left in place"
    except ValueError:
        return None                 # not a record this start wrote (it writes JSON), so not ours to remove
    if not isinstance(got, dict) or got.get("token") != token:
        return None
    try:
        if read_pid(pidfile_for(root, port)) == pid:
            pidfile_for(root, port).unlink(missing_ok=True)
        tok.unlink(missing_ok=True)
    except OSError as e:
        return f"could not remove this server's record for port {port} in {root} ({e})"
    return None


def finish_stopped(root: pathlib.Path, port: int, pid: int, token: str) -> int:
    """The child's last act after a signed `/__stop` ended `serve_forever` (backlog #748): remove ITS records,
    BEFORE the socket closes, so whoever sees the port free also sees no record. Returns the child's exit status:
    1, with a FAIL line in `.serve.log`, when a record could not be removed (r1 XM2) — never a silent 0."""
    left = forget_own(root, port, pid, token)
    if left:
        print(f"FAIL: stopped on a signed {STOP}, but {left}. Remove it by hand.", flush=True)
        return 1
    print(f"stopped on a signed {STOP}", flush=True)
    return 0


def recorded_pid(root: pathlib.Path, port: int) -> tuple[int | None, pathlib.Path]:
    """The pid this root's per-port pidfile records for `port` (or None), and that file."""
    path = pidfile_for(root, port)
    return read_pid(path), path


def forget(root: pathlib.Path, port: int, pid: int | None) -> bool:
    """Remove the records naming `pid` — ONLY when that pid is dead (r1 X7: a transient identity failure must not
    orphan a live server). True when removed; False when the pid is alive and everything was kept."""
    if pid_alive(pid):
        return False
    path = pidfile_for(root, port)
    if read_pid(path) in (pid, None):
        path.unlink(missing_ok=True)
    tok = tokenfile_for(root, port)
    try:
        named = json.loads(tok.read_text()).get("pid")
    except (OSError, ValueError, AttributeError):
        named = None
    if named in (pid, None):
        tok.unlink(missing_ok=True)
    return True


def classify_listener(answer: object, ident: dict | None, root: pathlib.Path, port: int, nonce: str) -> str:
    """PURE. "ours" — the marker, the pid and port the start's record (`read_identity`) names, this ROOT, and a
    PROOF of the record's token for THIS asker's `nonce` (backlog #748: the token itself is never served).
    "other-root" — another explainer-serve: a different root, port or pid than this root's record for this port
    names, no record at all, or no valid proof. "foreign" — no answer, a malformed one, or no marker."""
    if not isinstance(answer, dict) or answer.get("server") != SERVER_MARK:
        return "foreign"
    pid, served = answer.get("pid"), answer.get("root")
    if type(pid) is not int or not isinstance(served, str):
        return "foreign"
    if served != str(root):
        return "other-root"
    if not isinstance(ident, dict):
        return "other-root"
    if answer.get("port") != port:
        return "other-root"
    if pid != ident.get("pid"):
        return "other-root"
    if not nonce or not macs_equal(answer.get("proof"),
                                   whoami_proof(str(ident.get("token")), nonce, pid, port, str(root))):
        return "other-root"
    return "ours"


def lsof_pids(stdout: str) -> "set[int] | None":
    """PURE. The pids in `lsof -t` output, or None when a line is not a pid (so the caller cannot misread it)."""
    out = set()
    for ln in stdout.split():
        if not ln.isdigit():
            return None
        out.add(int(ln))
    return out


def listening_pids(port: int, lsof: str = "lsof") -> "set[int] | None":
    """The pids the OS reports LISTENING on TCP `port`, or None when `lsof` cannot say (missing, failed, timed out).
    Every caller treats None as NOT ours: fail closed."""
    try:
        r = subprocess.run([lsof, "-nP", f"-iTCP:{port}", "-sTCP:LISTEN", "-t"],
                           capture_output=True, text=True, timeout=5)
    except Exception:  # noqa: BLE001 — None is "could not say", and it is never read as ours
        return None
    if r.returncode not in (0, 1) or (r.returncode == 1 and r.stdout.strip()):
        return None
    return lsof_pids(r.stdout)


def holder_phrase(pids: "set[int] | None", command_of: Callable[[int], str]) -> tuple[str, str]:
    """PURE. For a MESSAGE only, never a decision (Phase 6 (c)): (who holds the port, the command that frees it).
    The command is `kill <pid>` only when exactly ONE pid listens — with several, naming one would be arbitrary."""
    if pids is None:
        return "a program lsof could not name (lsof failed)", ""
    if not pids:
        return "a program lsof does not name", ""
    if len(pids) > 1:
        return f"pids {', '.join(str(p) for p in sorted(pids))} (lsof names several)", ""
    (pid,) = pids
    return f"pid {pid} (`{command_of(pid) or 'ps could not say'}`)", f"kill {pid}"


def port_holder(port: int) -> tuple[str, str]:
    """Best effort, for a message only: `holder_phrase` of what the OS reports listening on `port`."""
    return holder_phrase(listening_pids(port), pid_command)


def pid_command(pid: int) -> str:
    """The argv `ps` gives for `pid` (`args=`), or "" when it cannot say."""
    try:
        r = subprocess.run(["ps", "-o", "args=", "-p", str(pid)], capture_output=True, text=True, timeout=5)
    except Exception:  # noqa: BLE001 — "" means unknown, and every caller treats unknown as NOT ours
        return ""
    return r.stdout.strip() if r.returncode == 0 else ""


def listener_verdict() -> tuple[str, object, int | None]:
    """("ours" | "other-root" | "foreign", the listener's answer, the recorded pid). "ours" is the token, only."""
    pid, _path = recorded_pid(ROOT, PORT)
    nonce = fresh_nonce()
    answer = patient_identity(HOST, PORT, nonce)
    return classify_listener(answer, read_identity(ROOT, PORT), ROOT, PORT, nonce), answer, pid


# backlog #861 r1 (R1-1): ONE 1.5 s probe judged OUR server "NOT this server" when it was descheduled for ~2 s (a
# SIGSTOP of 1.8 s and of 3 s both reproduced it). A probe that stayed SILENT for its whole try is asked again, under
# one patience; an answer, or a quick failure (refused, not HTTP, not JSON), is final at once. The cost lands on a
# listener that holds the port and never answers: it is judged "foreign" after WHOAMI_PATIENCE, not after one try.
WHOAMI_PATIENCE = 5.0
WHOAMI_TRY = 1.5


def patient_identity(host: str, port: int, nonce: str, patience: float | None = None, *,
                     ask: Callable = listener_identity, clock: Callable = time.monotonic) -> object:
    """`listener_identity`, asked again while each try stays silent to its end, until `patience` (default
    WHOAMI_PATIENCE) is spent. Returns the first answer, or None. Never raises.
    ⟳ backlog #914: a silent try is charged the time it was ALLOWED, never the time the clock says it took. When the
    whole machine pauses, this process and the server stop together: MEASURED, a 5 s pause inside the first try spent
    all of the patience on that one try, and our own server was judged "NOT this server". The number of tries is
    therefore fixed by `patience` alone, so a listener that never answers is still None.
    `ask` and `clock` are the test seam (as `reap_child`'s): every caller in the server leaves them alone."""
    left = WHOAMI_PATIENCE if patience is None else patience
    while True:
        began = clock()
        per = max(min(WHOAMI_TRY, left), 0.01)
        answer = ask(host, port, per, nonce)
        silent = clock() - began >= 0.9 * per
        if answer is not None or not silent:      # an answer, or a quick failure: asking again changes nothing
            return answer
        left -= per
        if left <= 0.05:                          # silent until the patience ran out
            return None


def not_ours_message(verdict: str, answer: object) -> str:
    if verdict == "other-root" and isinstance(answer, dict):
        if answer.get("root") == str(ROOT):
            who = (f"another explainer-serve (pid {answer.get('pid')}) serving this same root, which this root's "
                   f"record for port {PORT} did not start")
        else:
            who = f"another explainer-serve (pid {answer.get('pid')}, serving {answer.get('root')})"
        kill = ""
    else:
        holder, kill = port_holder(PORT)
        who = (f"{holder}, which did not answer as this server — it may be an explainer-serve started by code "
               f"older than `{WHOAMI}`, or another program")
    return (f"port {PORT} on {HOST} is held by {who}. It is NOT proven to be this server (root {ROOT}), and it "
            f"was left alone.\n  choices: run on another port — `EXPLAINER_SERVE_PORT=<other> python3 "
            f"{sys.argv[0]}` — or free port {PORT} yourself"
            + (f" (`{kill}`, if it is yours to stop)" if kill else "") + " and re-run.")


def revision(p: pathlib.Path) -> str:
    """A cheap identity for a file's CONTENT, for change detection. mtime alone is not enough —
    a rewrite within the same clock tick would look unchanged — so size is included."""
    st = p.stat()
    return f"{st.st_mtime_ns}:{st.st_size}"


# ── backlog #627: WHICH COPY a page is served from, and the footer that SAYS so ─────────────────────────────────
#
# WHY. `~/explainers` is the main checkout's `docs/explainers/`, and the main checkout is behind origin/master
# and holds uncommitted edits — so a page merged in PR #563 never showed on the owner's server. A TRACKED page
# is now served from the SERVE COPY, a standing `git clone --shared` that follows origin/master
# (`regen-pages.py` → `move_serve_copy`, the one mechanism that materialises master; this file never clones).
# It is moved by every `fresh` rebuild — the on-merge hook among them — and by `CopyFetcher`, a fetch at most
# once every FETCH_EVERY s, started by a page load and never holding it past FETCH_WAIT s.
#
# ⟳ r1 (Codex 1+2, Claude F2): master's bytes are read from GIT OBJECTS, by the copy's HEAD sha
# (`master_tree` + `cat-file blob <oid>`), never from the copy's working tree. An object named by a sha cannot
# change under a concurrent `checkout --force`, so the footer's sha and the bytes sent are one observation, and a
# file deleted from the copy's working tree is not "not on master". The copy's working tree is read only for an
# index entry's mtime. Every decision reads its bytes ONCE, into `Served.body`; nothing re-reads a path.
#
# THE RULE, `choose_source` — for one page, given the working-tree bytes (`local`), the bytes committed at the
# main checkout's HEAD (`base`), master's bytes (`master`) and the page at merge-base(HEAD, master) (`ancestor`):
#   master is None (not on master, or no copy yet)  -> "local"       the working tree, as before
#   local absent, or == master                      -> "master"      master's page
#   local == ancestor (unedited since master's line) -> "master"     master's page, no bar
#   local edited AND base == master                 -> "overlay"     the edit, on top of master
#   local edited AND base != master                 -> "master+bar"  master's page, a YELLOW BAR linking the edit
# ⟳ r1 (Claude F3): "unedited" is judged against the ANCESTOR, not HEAD: a commit on a branch that changed the
# page is an edit even though the working tree equals HEAD. When HEAD is an ancestor of master (the usual case)
# the ancestor IS the base, so the rule is the round-0 rule.
# and every HTML page gets a footer naming its source (`source_label`): `master @ <sha>`, `local edits on <sha>`,
# or `PREVIEW — agent worktree, not merged` (a server whose root is in a LINKED worktree serves that tree as is).
# ⚠ A failed fetch is never silent: the label carries `⚠ last fetch FAILED …` until a fetch succeeds; a fetch
# still running when the page is sent says so too (Codex 6).
#
# ⟳ r1 (Codex 3+4, Claude F5): ONE chooser, `decide`, answers every page question — the GET, `/_rev`, a
# retirement verdict — and `page_list` builds `/` and `/latest` from both copies. Nothing decides from the
# working tree alone before it: a local symlink to a retired page no longer hides master's valid page.
#
# ⟳ backlog #625 CLOSED THE SEAM THIS COMMENT ONCE NAMED. Ask answers are written INTO a page in the main checkout's
# working tree, i.e. they are local edits, and rule "master+bar" can hide them. `ask_panel` reads the answerer's
# ledger at send time and shows any answer the bytes SENT do not hold — so an answer is seen whichever copy serves.
FETCH_EVERY = 60.0   # seconds between two fetches of origin/master, at most one per window
# Seconds a page load waits for a fetch IT STARTED (r1 Claude F7: a load that finds one already running does not
# wait; its footer says the fetch is running). ⚠ BOUND: this bounds the FETCH only. A decision also runs, on the
# request thread, at most five read-only git calls (`rev-parse`, `ls-tree` once per sha, `cat-file` ×2–3,
# `merge-base` once per pair), each bounded by `_git_bytes`'s 10 s timeout.
FETCH_WAIT = 2.0
PREVIEW_LABEL = "PREVIEW — agent worktree, not merged"
LOCAL_QUERY = "source=local"   # `?source=local` serves the working tree's page, labelled, under the yellow bar
_SHA40 = re.compile(r"[0-9a-f]{40}")
_REGULAR = ("100644", "100755")   # the only tree entries master's page is served from; a symlink is REFUSED


def choose_source(local: bytes | None, base: bytes | None, master: bytes | None,
                  ancestor: bytes | None | object = None, *, ancestor_known: bool = False) -> str:
    """PURE. Which copy of ONE page is served: "local" | "master" | "overlay" | "master+bar" (rule above).
    `ancestor` (the page at merge-base(HEAD, master)) counts only when `ancestor_known`; otherwise `base` stands
    in for it — the round-0 rule, right whenever HEAD is an ancestor of master."""
    if master is None:
        return "local"
    if local is None or local == master:
        return "master"
    if local == (ancestor if ancestor_known else base):
        return "master"
    if base == master:
        return "overlay"
    return "master+bar"


def source_label(kind: str, master_sha: str | None, head_sha: str | None, *, standing: bool = False,
                 note: str = "", why: str = "") -> str:
    """PURE. The footer's source line for a page served as `kind` (`choose_source`, or "preview", "no-copy", or
    "asked-local" for `?source=local`). `why` refines a "local" or "asked-local" page (r1 Claude F5): what the
    working tree's copy IS relative to master. `note` (a failed fetch, a missing copy) is appended, never dropped."""
    m, h = (master_sha or "?")[:12], (head_sha or "?")[:12]
    if kind == "preview":
        label = PREVIEW_LABEL
    elif kind in ("master", "master+bar"):
        label = f"master @ {m}"
    elif kind == "overlay":
        label = f"local edits on {m}"
    elif kind == "no-copy":
        label = f"the working tree on {h} — master's copy UNAVAILABLE, so nothing here is checked against master"
    elif kind == "asked-local":
        label = {"same": f"the working tree on {h} — the same bytes as master @ {m}",
                 "behind": f"the working tree on {h} — unedited, but master @ {m} has moved on",
                 "overlay": f"local edits on {m}"}.get(
            why, f"local edits on {h} — NOT master's page (its base is not master's copy)")
    elif standing:
        # A generated page: git-ignored, so never on master, and built from a fresh origin/master by regen-pages.
        label = "generated from origin/master — its build commit is in the page's bar"
    elif why == "deleted":
        label = f"the working tree on {h} — no local edits; this page is DELETED on master @ {m}"
    elif why == "committed":
        label = f"committed on {h} — not on master"
    else:
        label = f"local edits on {h} — not on master"
    return label + (f" · {note}" if note else "")


def source_footer(label: str) -> str:
    """The source footer every served HTML page carries (backlog #627's FAILS-IF: a page that names no source).

    An ordinary IN-FLOW block, emitted LAST in the page body (owner report 12-18: as a `position:fixed` bar, a long
    label sat on top of the Ask tray's Send and Close buttons). In flow it cannot cover any fixed control — a fixed
    tray paints over it instead — and the page's own bottom padding applies to it like any other last line."""
    return ('<div id="ex-source" style="display:block;width:fit-content;max-width:100%;box-sizing:border-box;'
            'margin:2rem auto .5rem;overflow-wrap:anywhere;'
            'font:12px/1.4 ui-monospace,SFMono-Regular,Menlo,monospace;padding:.15rem .5rem;border-radius:4px;'
            'background:#1f2937;color:#f9fafb;opacity:.92">Source: ' + page_markup.escape(label) + "</div>")


def footer_in_flow_and_last(doc: str) -> str:
    """The self-test's PROPERTY check on a served document (12-18, r1 F6): "" when it holds exactly one
    `#ex-source` whose own style takes it out of flow in no way (no `position:` fixed, sticky or absolute) and
    after which nothing but scripts and whitespace follows — so it is the page's last line, not a bar over it.
    Otherwise the reason. Parses the markup (never searches for the footer's own tokens)."""
    import html.parser

    VOID = {"area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta", "source", "track", "wbr"}

    class P(html.parser.HTMLParser):
        def __init__(self) -> None:
            super().__init__(convert_charrefs=True)
            self.found, self.depth, self.after, self.script, self.bad = 0, 0, False, 0, []
            self.open: list[str] = []  # r2 (Codex M): the elements still open where the footer starts

        def handle_starttag(self, tag, attrs):
            a = dict(attrs)
            if tag not in VOID and not self.depth:
                self.open.append(tag)
            if tag == "div" and a.get("id") == "ex-source":
                self.open.pop()
                self.found += 1
                inside = [t for t in self.open if t not in ("html", "body")]
                if inside:
                    self.bad.append(f"the footer opens inside <{'> <'.join(inside)}>, not directly in <body>")
                self.after, self.depth = False, 1
                decls = dict(d.split(":", 1) for d in (a.get("style") or "").replace(" ", "").lower().split(";")
                             if ":" in d)
                if decls.get("position", "static") in ("fixed", "sticky", "absolute"):
                    self.bad.append(f"the footer is position:{decls['position']}")
                return
            if self.depth:
                self.depth += tag == "div"
            elif tag == "script":
                self.script += 1
            elif self.after:
                self.bad.append(f"<{tag}> follows the footer")

        def handle_endtag(self, tag):
            if not self.depth and tag in self.open:
                del self.open[len(self.open) - 1 - self.open[::-1].index(tag):]
            if self.depth and tag == "div":
                self.depth -= 1
                self.after = self.depth == 0
            elif tag == "script" and self.script:
                self.script -= 1

        def handle_data(self, data):
            if self.after and not self.depth and not self.script and data.strip():
                self.bad.append(f"text {data.strip()[:40]!r} follows the footer")

    p = P()
    p.feed(doc)
    p.close()
    if p.found != 1:
        return f"{p.found} footers, not one"
    return "; ".join(p.bad)


def local_bar(href: str) -> str:
    """The YELLOW BAR over master's page when the working tree holds an edit whose base is not master's copy."""
    return ('<div id="ex-local-bar" style="position:fixed;left:0;right:0;top:0;z-index:2147483647;'
            'background:#fde047;color:#111;font:14px/1.4 ui-sans-serif,system-ui,sans-serif;padding:.35rem .8rem">'
            "This page has LOCAL EDITS that are not shown: their base is not master's copy, so master's page is "
            f'served. <a style="color:#111;font-weight:700" href="{page_markup.escape(href)}">See the local edits</a>'
            "</div>")


class Served(NamedTuple):
    """One page's serving decision, observed ONCE (r1 Codex 2, Claude F2): the page's path inside its root
    (`rel`, its true spelling), the BYTES sent, how it was chosen, the footer line, and `rev`, what `/_rev`
    compares — master's blob id, or the local file's mtime:size."""
    rel: str
    body: bytes
    kind: str
    label: str
    bar: bool          # True: master's page is served OVER local edits — the yellow bar is shown
    rev: str


class Decision(NamedTuple):
    """`decide`'s answer: ("serve", Served, None) | ("retired", None, archive url) | ("refused", None, why) |
    ("missing", None, None)."""
    verdict: str
    served: Served | None
    info: str | None


class SourceSetup(NamedTuple):
    """Where a served root's pages come from, observed once. `checkout`: the git top level holding the root;
    `prefix`: the root's path inside it (`docs/explainers/`); `copy`: the serve copy's top level."""
    mode: str                          # "main" | "preview" (the root is in a LINKED worktree)
    root: pathlib.Path
    checkout: pathlib.Path | None
    prefix: str
    copy: pathlib.Path


# ⟳ 2026-12-09 comp-suite S3 r2 (Claude CL2-L5): ONE deadline for every `_git_bytes` call a request makes, per
# thread. `/_approval` runs `decide()` and the master read — several git calls, each bounded at 10 s — and a page
# with no verdict 15 s after load (brief-compose `WALK_VERDICT_WAIT_MS`) tells the owner to restart the server. Under
# `git_deadline(APPROVAL_GIT_BUDGET)` the calls SHARE 8 s: each gets what is left, and one past the deadline is not
# run (124, as a timeout), so the verdict — `unread` at worst — arrives well inside the page's 15 s.
APPROVAL_GIT_BUDGET = 8.0
_GIT_DEADLINE = threading.local()


@contextlib.contextmanager
def git_deadline(seconds: float):
    """Every `_git_bytes` call in this thread, inside the block, finishes by `seconds` from now (nested: the outer
    deadline is restored on exit)."""
    prev = getattr(_GIT_DEADLINE, "at", None)
    _GIT_DEADLINE.at = time.monotonic() + seconds
    try:
        yield
    finally:
        _GIT_DEADLINE.at = prev


def _git_bytes(args: list[str], cwd: pathlib.Path) -> tuple[int, bytes]:
    """One read-only git call: (rc, stdout bytes); 127 when git cannot be run, 124 on a 10 s timeout — or, inside
    `git_deadline`, on the time left, and without running git when none is left."""
    timeout = 10.0
    at = getattr(_GIT_DEADLINE, "at", None)
    if at is not None:
        timeout = min(timeout, at - time.monotonic())
        if timeout <= 0:
            return 124, b""
    try:
        r = subprocess.run(["git", *args], cwd=cwd, capture_output=True, timeout=timeout, stdin=subprocess.DEVNULL)
    except subprocess.TimeoutExpired:   # ⟳ S3 r3 (Codex X3-L1): BEFORE its base class below, or a timeout reads 127
        return 124, b""
    except (OSError, subprocess.SubprocessError):
        return 127, b""
    return r.returncode, r.stdout


def _git_line(args: list[str], cwd: pathlib.Path) -> str | None:
    rc, out = _git_bytes(args, cwd)
    return out.decode("utf-8", "replace").strip() if rc == 0 else None


# ── backlog #627, moved here by plan Task 2 (backlog #762): the SERVE COPY's mechanism ─────────────────────────
# It lived in `regen-pages.py`, and this server loaded that runner to serve a page; now the server owns it and
# the runner binds each name from here (`regen-pages._server()`). Text unchanged but for `ROOT` -> `REPO` (the
# server's own ROOT is the PAGE root), the copy guard's flag, and `_inside_suite_tmp`'s docstring.
# ⛔ The COPY guard's flag, set by both suites: `_suite_may_write` and `refresh_serve_copy` read it, and nothing
# else. The fetcher guard in `serve_state` reads `_IN_SUITE` — two flags, so disarming one leaves the other.
_COPY_IN_SUITE = False


REMOTE, BRANCH = "origin", "master"


LOCK_REL = ".claude/regen-pages.lock"   # git-ignored, in the MAIN checkout
GIT_TIMEOUT = 120      # seconds, per git call; a fetch on a slow link is the long one
GIT_GRACE = 5          # seconds a timed-out git call gets after SIGTERM to remove its own lock files
GIT_DRAIN = 2          # seconds a SIGKILLed git call's pipes are drained before they are closed (R3-F3)


LOCK_WAIT = 150        # seconds a second rebuild waits for the first before saying CANNOT RUN
SHA = re.compile(r"[0-9a-f]{40}(?:[0-9a-f]{24})?")


class CannotRun(Exception):
    """The fresh `origin/master` tree could not be produced. Every caller SAYS so; none falls back."""


REPO_VARS = ("GIT_DIR", "GIT_WORK_TREE", "GIT_INDEX_FILE", "GIT_COMMON_DIR", "GIT_OBJECT_DIRECTORY",
             "GIT_ALTERNATE_OBJECT_DIRECTORIES", "GIT_NAMESPACE", "GIT_PREFIX", "GIT_CEILING_DIRECTORIES")


def _env() -> dict[str, str]:
    """The environment for git and the generators, minus every inherited variable that changes WHICH
    repository or tree git acts on: a hook context can set `GIT_DIR`, which `cwd` does NOT override, so the
    clone and the generators' own git calls would act on it. Config variables pass through.
    ⛔ An inherited `MAIN_CHECKOUT_ENV` is dropped too (review r3 R3-F2): only `launch` sets it, and only for a
    generator in a clone this run made — a stale or wrong one must never reach a generator, or git."""
    return {k: v for k, v in os.environ.items() if k not in REPO_VARS and k != MAIN_CHECKOUT_ENV}


def _git(args: list[str], cwd: pathlib.Path, timeout: float = GIT_TIMEOUT) -> tuple[int, str]:
    """One git call. (rc, stdout) on success, (rc, the error text) on failure; 124 on a timeout.
    ⚠ A timeout sends SIGTERM first and SIGKILL only GIT_GRACE s later, so git can remove its own `*.lock`
    files on the way out (review r1 C5): a SIGKILLed git leaves them, and every later run fails on them.
    A stop signal mid-call (`_on_signal`'s SystemExit, ^C) takes the SAME path before it is re-raised (review
    r3 R3-F3), and the drain after a SIGKILL is bounded by GIT_DRAIN (`_stop_git`)."""
    try:
        p = subprocess.Popen(["git", *args], cwd=cwd, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                             stdin=subprocess.DEVNULL, text=True, env=_env(), errors="replace")
    except OSError as exc:
        return 127, f"{type(exc).__name__}: {exc}"
    try:
        out, err = p.communicate(timeout=timeout)
    except subprocess.TimeoutExpired:
        _stop_git(p)
        return 124, f"timed out after {timeout:.0f}s"
    except BaseException:
        _stop_git(p)
        raise
    rc = p.returncode
    return rc, ((out if rc == 0 else (err or out)) or "").strip()


def _stop_git(p: subprocess.Popen) -> None:
    """SIGTERM, up to GIT_GRACE s for git to remove its own `*.lock` files, then SIGKILL; then drain its pipes
    for at most GIT_DRAIN s, CLOSE them and reap it — never waiting for EOF from a child of git that still holds
    them (review r3 R3-F3, the r2 F4 shape `explainer-serve._reap_killed` fixed)."""
    with contextlib.suppress(ProcessLookupError):
        p.terminate()
    try:
        p.communicate(timeout=GIT_GRACE)
        return
    except subprocess.TimeoutExpired:
        pass
    with contextlib.suppress(ProcessLookupError):
        p.kill()
    try:
        p.communicate(timeout=GIT_DRAIN)
    except subprocess.TimeoutExpired:
        for f in (p.stdout, p.stderr):
            with contextlib.suppress(OSError):
                f.close()
        with contextlib.suppress(subprocess.TimeoutExpired):
            p.wait(timeout=GIT_DRAIN)


def _brief(text: str) -> str:
    return " ".join(str(text).split())[:160]


LOCK_FILE = re.compile(r"Unable to create '([^']+\.lock)': File exists")


def lock_hint(text: str) -> str:
    """PURE. When git refused because a `*.lock` file exists, the FULL path and the command that clears it —
    never truncated, because the path is the only actionable part (review r1 C5). '' otherwise."""
    m = LOCK_FILE.search(str(text or ""))
    if not m:
        return ""
    return (f". A git process that was killed left the lock file {m.group(1)} behind; if no git command is "
            f"running in that repository, remove it: rm '{m.group(1)}'")


def main_of(repo: pathlib.Path, git=_git) -> tuple[pathlib.Path, pathlib.Path]:
    """(the MAIN checkout, the repository's common git dir), named by `--git-common-dir` from any
    checkout of it — the rule `session-state.main_checkout` uses. CannotRun when git cannot say."""
    rc, common = git(["rev-parse", "--path-format=absolute", "--git-common-dir"], repo)
    if rc != 0 or not common or "\n" in common or not os.path.isabs(common):
        raise CannotRun(f"git cannot name this repository's common directory from {repo} "
                        f"(exit {rc}: {_brief(common)})")
    return pathlib.Path(common).parent, pathlib.Path(common)


def _suite_may_write(p: pathlib.Path, what: str, *, base_ok: bool = False) -> None:
    """⛔ r2 (Codex M2): inside the suite, EVERY path this file writes — the fetch target, the tree lock, a run's
    private dir, the clone, the serve copy's destination — must be inside the temp dir `fixture_git.isolated()`
    made (`base_ok`: that dir itself too, for a parent that `mkdtemp`s under it). CannotRun otherwise. r1 checked
    only the REPO a fetch came from, so a destination outside the suite was cloned and checked out. Each WRITER
    calls this itself, so no caller can hand one a path the suite does not own. No-op outside the suite."""
    if not _COPY_IN_SUITE:
        return
    td = tempfile.tempdir
    is_base = (base_ok and bool(td) and os.path.basename(td).startswith("fixture-tmp-")
               and os.path.realpath(p) == os.path.realpath(td))
    if not (is_base or _inside_suite_tmp(p)):
        raise CannotRun(f"the self-test writes only inside its own temp dir, and {what} {p} is outside the "
                        "suite's temp dir")


def fetch_master(main: pathlib.Path, git=_git) -> str:
    """`git fetch origin master` in the main checkout — refs and objects only — and the sha it resolves to."""
    _suite_may_write(main, "the fetch target")
    rc, out = git(["fetch", "--quiet", REMOTE, BRANCH], main)
    if rc != 0:
        raise CannotRun(f"`git fetch {REMOTE} {BRANCH}` failed (exit {rc}: {_brief(out)}){lock_hint(out)}")
    rc, sha = git(["rev-parse", "--verify", "--quiet", f"refs/remotes/{REMOTE}/{BRANCH}^{{commit}}"], main)
    if rc != 0 or not SHA.fullmatch(sha):
        raise CannotRun(f"{REMOTE}/{BRANCH} does not resolve to a commit after the fetch "
                        f"(exit {rc}: {_brief(sha)!r})")
    return sha


def _real_dir(tree: pathlib.Path, before: str) -> None:
    """CannotRun unless `tree` is, by `lstat`, a real directory — never a symlink — before `before` runs in it
    (review r3 R3-F1). ⚠ NOT a claim of race-freedom: a same-user process can still swap the path between this
    check and the git call. That class is out of scope (module docstring → THREAT MODEL); this check refuses a
    tree that is ALREADY redirected, and never lets the read-back accept one."""
    try:
        mode = os.lstat(tree).st_mode
    except OSError as exc:
        raise CannotRun(f"{tree} is gone before {before} ({exc})") from None
    if not stat.S_ISDIR(mode):
        raise CannotRun(f"{tree} is a symlink or not a directory before {before}; refused, nothing ran in it")


# The lock's file descriptors, while held: every generator inherits them (`pass_fds`), so the lock is held
# until the LAST process holding one exits — a runner SIGKILLed mid-build cannot release it under a generator
# that is still running (review r1 X3). `flock` belongs to the open file, not to the process. ⚠ A descendant
# that closes it (any default `exec`) no longer holds it: the module docstring's stated bound (review r2 F3).
_HELD_FDS: list[int] = []


@contextlib.contextmanager
def tree_lock(main: pathlib.Path, wait: float = LOCK_WAIT):
    """Hold `LOCK_REL` for the fetch, the tree AND the generators: two rebuilds at once would race on the
    fetch's ref lock and write the same pages. CannotRun when it is not free within `wait` s. ⛔ Released by
    CLOSING, never `LOCK_UN`: an unlock would release it for a generator that inherited it, too."""
    path = main / LOCK_REL
    _suite_may_write(path, "the tree lock")
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "a") as fh:
        deadline = time.monotonic() + wait
        while True:
            try:
                fcntl.flock(fh, fcntl.LOCK_EX | fcntl.LOCK_NB)
                break
            except BlockingIOError:
                if time.monotonic() >= deadline:
                    raise CannotRun(f"another page rebuild, or a generator a killed rebuild left running, held "
                                    f"{path} for {wait:.0f}s (`lsof {path}` names it)") from None
                time.sleep(0.2)
        _HELD_FDS.append(fh.fileno())
        try:
            yield
        finally:
            _HELD_FDS.remove(fh.fileno())


def _is_this_repository(repo: pathlib.Path) -> bool:
    """Is `repo` ANY checkout of the repository this file lives in — keyed on the common git dir, so the
    main checkout and every linked worktree count, not only REPO's own path (review r1 C6). Where REPO is in
    no repository (the mutation harness runs a staged copy), there is nothing to protect: False."""
    if os.path.realpath(repo) == os.path.realpath(REPO):
        return True
    rc, here = _git(["rev-parse", "--path-format=absolute", "--git-common-dir"], REPO, 10)
    if rc != 0:
        return False
    rc, there = _git(["rev-parse", "--path-format=absolute", "--git-common-dir"], repo, 10)
    return rc == 0 and os.path.realpath(there) == os.path.realpath(here)


# ── backlog #627: the SERVE COPY — a standing `git clone --shared` that follows origin/master ──────────────────
# The explainer server (`scripts/explainer-serve.py`) serves a tracked page from THIS copy, never from the main
# checkout's working tree, which is behind master and holds uncommitted edits (PR #563's page showed only on an
# agent's preview port). It is the same mechanism as `fresh` — `fetch_master` in the main checkout (refs and
# objects only), then a `--shared` clone that reads the objects through alternates, so the main repository is
# never written — except that the copy STANDS: it is moved, never re-made, so a page load costs a checkout of
# the changed files, not a clone. Two callers move it, both under `tree_lock`: every `fresh` run (the on-merge
# hook, `--all`, `--page`), through `serve_copy_line`, and the server's own fetch at most once a minute
# (`refresh_serve_copy`). Nothing else writes in it — it is read-only to everything but these two.
# ⚠ It lives OUTSIDE every checkout (`~/.cache/explainer-serve/master`, or `SERVE_COPY_ENV`), so no branch can
# commit it and no `git status` in the main checkout shows it.
SERVE_COPY_ENV = "EXPLAINER_SERVE_COPY"
SERVE_COPY_LOCK_WAIT = 30   # seconds the server's background fetch waits for a rebuild holding the tree lock


def serve_copy_path() -> pathlib.Path:
    """The serve copy's top level: `SERVE_COPY_ENV` when set, else `~/.cache/explainer-serve/master`. Read at
    CALL time, so a suite's isolated `HOME` is honoured."""
    v = os.environ.get(SERVE_COPY_ENV, "").strip()
    return pathlib.Path(v).expanduser() if v else pathlib.Path.home() / ".cache" / "explainer-serve" / "master"


def move_serve_copy(main: pathlib.Path, sha: str, copy: pathlib.Path, git=_git) -> None:
    """Move the serve copy to `sha` — cloning it (`--shared --no-checkout`) when it does not exist yet — and read
    it back: its git dir its own, its HEAD `sha`, no tracked file modified. CannotRun naming the step. ⟳ r1
    (Claude F8): a failure BEFORE the checkout leaves the copy where it was; one AFTER it (the read-back) can
    leave the copy at `sha`. Either way the server stays consistent: it reads the copy's HEAD and its bytes
    from that same commit's objects, so a footer never names one commit over another's page."""
    _suite_may_write(copy, "the serve copy")         # r2 Codex M2: the DESTINATION, before anything is made
    copy.parent.mkdir(parents=True, exist_ok=True)
    copy = pathlib.Path(os.path.realpath(copy.parent)) / copy.name
    if not os.path.lexists(copy):
        rc, out = git(["clone", "--shared", "--no-checkout", "--quiet", str(main), str(copy)], copy.parent)
        if rc != 0:
            raise CannotRun(f"`git clone --shared` of {main} into the serve copy {copy} failed "
                            f"(exit {rc}: {_brief(out)}){lock_hint(out)}")
    _real_dir(copy, "the serve copy's checkout")
    rc, gd = git(["rev-parse", "--absolute-git-dir"], copy)
    if rc != 0 or gd != str(copy / ".git"):
        raise CannotRun(f"the serve copy {copy} is no clone of its own (its git dir is {_brief(gd)!r}, exit {rc})")
    rc, out = git(["-c", "advice.detachedHead=false", "checkout", "--quiet", "--force", "--detach", sha], copy)
    if rc != 0:
        raise CannotRun(f"the serve copy's checkout of {sha[:12]} failed (exit {rc}: {_brief(out)})")
    rc, head = git(["rev-parse", "HEAD"], copy)
    if head != sha or rc != 0:
        raise CannotRun(f"the serve copy reads back HEAD {_brief(head)!r} (exit {rc}), not {REMOTE}/{BRANCH} {sha}")
    rc, dirty = git(["status", "--porcelain", "--untracked-files=no"], copy)
    if dirty or rc != 0:
        raise CannotRun(f"the serve copy is not clean after the checkout (exit {rc}: {_brief(dirty)})")


def _inside_suite_tmp(p: pathlib.Path) -> bool:
    """Is `p` strictly inside a `fixture-tmp-*` temp dir — the one `fixture_git.isolated()` makes for the suite?
    ⚠ The COPY guard's own test (`_COPY_IN_SUITE`), kept apart from the fetcher guard's `_suite_owns` on
    purpose, one guard per flag: merging the two bodies would recreate the single point of failure that a
    mutant disarming one flag must not find (plan Task 2, backlog #762)."""
    td = tempfile.tempdir
    if not td or not os.path.basename(td).startswith("fixture-tmp-"):
        return False
    real, base = os.path.realpath(p), os.path.realpath(td)
    return real != base and real.startswith(base + os.sep)


def refresh_serve_copy(repo: pathlib.Path = REPO, copy: pathlib.Path | None = None, git=_git,
                       wait: float = SERVE_COPY_LOCK_WAIT) -> str:
    """The server's fetch (backlog #627): `fetch_master` in the main checkout of `repo`, then `move_serve_copy`,
    both under `tree_lock` so it never races a rebuild's fetch. Returns the sha the copy now stands at.
    ⛔ Refused inside this file's suite for any checkout of this repository, as `fresh` is — and, ⟳ r1 (Codex 5,
    Claude F1), for ANY repo outside the temp dir the suite's isolation block made: where REPO is in no git
    repository (the mutation harness's staged copy) the first clause answers False, so it alone protected nothing."""
    if _COPY_IN_SUITE and _is_this_repository(pathlib.Path(repo)):
        raise CannotRun("the self-test never fetches into the real repository, or any checkout of it")
    if _COPY_IN_SUITE and not _inside_suite_tmp(pathlib.Path(repo)):
        raise CannotRun(f"the self-test fetches only a repo inside its own temp dir, and {repo} is outside the "
                        "suite's temp dir")
    main, _common = main_of(repo, git)
    with tree_lock(main, wait):
        sha = fetch_master(main, git)
        move_serve_copy(main, sha, copy if copy is not None else serve_copy_path(), git)
    return sha


MAIN_CHECKOUT_ENV = "REGEN_MAIN_CHECKOUT"


def source_setup(root: pathlib.Path, copy: pathlib.Path) -> SourceSetup:
    """Observe where `root` lives: preview when its checkout is a LINKED worktree (its git dir is not the common
    one); main otherwise — including when git cannot say, which then serves the working tree, labelled."""
    base = resolve_or_none(root) or root
    top = _git_line(["rev-parse", "--show-toplevel"], base) if base.is_dir() else None
    if top is None:
        return SourceSetup("main", root, None, "", copy)
    gd = _git_line(["rev-parse", "--path-format=absolute", "--absolute-git-dir"], base)
    common = _git_line(["rev-parse", "--path-format=absolute", "--git-common-dir"], base)
    prefix = _git_line(["rev-parse", "--show-prefix"], base) or ""
    mode = "preview" if gd and common and os.path.realpath(gd) != os.path.realpath(common) else "main"
    return SourceSetup(mode, root, pathlib.Path(top), prefix, copy)


def copy_head(copy: pathlib.Path) -> str | None:
    """The serve copy's HEAD sha, read from its `.git/HEAD` (it is always detached), or None."""
    try:
        head = (copy / ".git" / "HEAD").read_text().strip()
    except OSError:
        return None
    return head if _SHA40.fullmatch(head) else None


_TREE_CACHE: dict[tuple[str, str, str], dict[str, tuple[str, str]]] = {}
_MB_CACHE: dict[tuple[str, str, str], str | None] = {}


def master_tree(copy: pathlib.Path, sha: str, prefix: str) -> dict[str, tuple[str, str]] | None:
    """master's pages at `sha`, from git objects: {path inside the root: (mode, blob id)}, or None when the copy's
    git cannot list it. Cached per sha — a tree named by a sha never changes, so the cache cannot go stale."""
    key = (str(copy), sha, prefix)
    if key in _TREE_CACHE:
        return _TREE_CACHE[key]
    rc, out = _git_bytes(["ls-tree", "-r", "-z", "--full-tree", sha, *(["--", prefix] if prefix else [])], copy)
    if rc != 0:
        return None
    tree: dict[str, tuple[str, str]] = {}
    for rec in out.decode("utf-8", "surrogateescape").split("\0"):
        meta, _, path = rec.partition("\t")
        parts = meta.split()
        if len(parts) == 3 and path.startswith(prefix):
            tree[path[len(prefix):]] = (parts[0], parts[2])
    if len(_TREE_CACHE) > 64:
        _TREE_CACHE.clear()
    _TREE_CACHE[key] = tree
    return tree


def _merge_base(checkout: pathlib.Path, head: str, master: str) -> str | None:
    key = (str(checkout), head, master)
    if key not in _MB_CACHE:
        if len(_MB_CACHE) > 64:
            _MB_CACHE.clear()
        _MB_CACHE[key] = _git_line(["merge-base", head, master], checkout)
    return _MB_CACHE[key]


def _blob_at(checkout: pathlib.Path, rev: str | None, path: str) -> bytes | None:
    if not rev:
        return None
    rc, out = _git_bytes(["cat-file", "blob", f"{rev}:{path}"], checkout)
    return out if rc == 0 else None


def _true_name(rel: str, names) -> str:
    """`rel` as the tree spells it: itself when present, else the ONE entry equal to it case-folded (r1 Claude F4:
    APFS finds `/TOPIC.html` as `topic.html`, git does not), else `rel` unchanged."""
    if rel in names:
        return rel
    hits = [n for n in names if n.casefold() == rel.casefold()]
    return hits[0] if len(hits) == 1 else rel


def _url_rels(url_path: str) -> list[str]:
    """The paths inside a root a request may name, in `page_candidates`' order — decoded once, `.`/`..` collapsed
    against the root (never above it), then `.html` for an extensionless final segment; servable types only."""
    bare = urllib.parse.unquote(url_path.split("?", 1)[0].split("#", 1)[0])
    rel = posixpath.normpath("/" + bare.lstrip("/")).lstrip("/")
    if not rel or rel in (".", "..") or "\0" in rel:
        return []
    out = [rel] + ([rel + ".html"] if "." not in rel.rsplit("/", 1)[-1] else [])
    return [r for r in out if pathlib.PurePosixPath(r).suffix.lower() in SERVABLE]


def _read_local(p: pathlib.Path) -> tuple[bytes, str] | None:
    """The working tree's bytes and their revision, read ONCE; None when the file vanished (r1 Claude F2)."""
    try:
        st = p.stat()
        return p.read_bytes(), f"l-{st.st_mtime_ns}:{st.st_size}"
    except OSError:
        return None


class CopyFetcher:
    """At most ONE fetch of origin/master per `every` s, run off the request thread (backlog #627).

    `poke(wait)` starts a fetch when one is due and none is running, then waits at most `wait` s for a fetch IT
    STARTED — so a page load is never held past that bound, and the last copy is served meanwhile. A failed fetch
    is RECORDED (`error`) and named in every label (`note`) until a fetch succeeds; it is never retried inside the
    window. A fetch still running when a page is sent is said too (r1 Codex 6)."""

    def __init__(self, sync: Callable[[], str], every: float = FETCH_EVERY, clock: Callable[[], float] = time.monotonic):
        self.sync, self.every, self.clock = sync, every, clock
        self.lock = threading.Lock()
        self.last_try: float | None = None
        self.started_at: str = ""
        self.thread: threading.Thread | None = None
        self.sha: str | None = None
        self.error: tuple[str, str] | None = None

    def due(self) -> bool:
        return self.last_try is None or self.clock() - self.last_try >= self.every

    def poke(self, wait: float) -> bool:
        """True when this call STARTED a fetch."""
        with self.lock:
            running = self.running()
            started = not running and self.due()
            if started:
                self.last_try = self.clock()
                self.started_at = _dt.datetime.now().strftime("%H:%M:%S")
                self.thread = threading.Thread(target=self._run, daemon=True)
                self.thread.start()
            t = self.thread
        if started and t is not None and wait > 0:
            t.join(wait)
        return started

    def running(self) -> bool:
        return self.thread is not None and self.thread.is_alive()

    def _run(self) -> None:
        try:
            sha = self.sync()
        except Exception as exc:                      # noqa: BLE001 - recorded and SAID on every page
            self.error = (_dt.datetime.now().strftime("%H:%M:%S"), " ".join(f"{type(exc).__name__}: {exc}".split())[:200])
        else:
            self.sha, self.error = sha, None

    def failure(self) -> str:
        """The failed-fetch note alone — what `/_rev` folds into a revision, so an open page gains the warning."""
        if self.error is None:
            return ""
        when, why = self.error
        return f"⚠ last fetch of origin/master FAILED at {when} ({why}) — serving the last copy"

    def note(self) -> str:
        """Everything a sent page must say about the fetch: a failure, and a fetch still running."""
        running = (f"⏳ a fetch of origin/master started at {self.started_at} is still running — this is the copy "
                   "it found" if self.running() else "")
        return " · ".join(s for s in (self.failure(), running) if s)


def decide(url_path: str, setup: SourceSetup, *, note: str = "", want_local: bool = False) -> Decision:
    """THE decision for one request (backlog #627) — the GET, `/_rev` and a retirement verdict all come from here,
    so no route decides from the working tree alone before master is consulted (r1 Codex 3+4)."""
    # ⟳ r2 (Codex M1): only the retired NAME a url asks for is decided before master — that is policy, the same on
    # every copy. Every verdict the WORKING TREE produces (a symlink or hard link to a retired page: "retired"; an
    # escaping or looping link: "refused") is local metadata, and loses to a regular page in master's tree below.
    archive = retired_name(url_path)
    if archive is not None:
        return Decision("retired", None, archive)
    verdict, info = retirement(url_path, setup.root)
    lpath = resolve_page(url_path, setup.root) if verdict == "live" else None
    local = _read_local(lpath) if lpath is not None else None
    lrel = None
    if lpath is not None:
        lrel = lpath.relative_to(resolve_or_none(setup.root) or setup.root).as_posix()
        try:
            lrel = posixpath.join(posixpath.dirname(lrel), _true_name(lpath.name, os.listdir(lpath.parent)))
        except OSError:
            pass
        lrel = lrel.removeprefix("./")
    if setup.mode == "preview" or setup.checkout is None:
        if verdict != "live":
            return Decision(verdict, None, info)
        if local is None:
            return Decision("missing", None, None)
        if setup.mode == "preview":
            return Decision("serve", Served(lrel, local[0], "preview", source_label("preview", None, None), False,
                                            local[1]), None)
        return Decision("serve", Served(lrel, local[0], "no-copy", source_label(
            "no-copy", None, None, standing=_generated(lpath),
            note=note or "⚠ NO MASTER COPY: the served root is in no git checkout"), False, local[1]), None)
    master_sha = copy_head(setup.copy)
    tree = master_tree(setup.copy, master_sha, setup.prefix) if master_sha else None
    head_sha = _git_line(["rev-parse", "HEAD"], setup.checkout)
    mrel, mentry = None, None
    if tree is not None:
        for r in _url_rels(url_path):
            t = _true_name(r, tree)
            if t in tree:
                mrel, mentry = t, tree[t]
                break
    if mentry is not None and mentry[0] not in _REGULAR:
        return Decision("refused", None, f"master's entry for {mrel} is not a regular file (mode {mentry[0]})")
    master = None
    if mentry is not None:
        rc, blob = _git_bytes(["cat-file", "blob", mentry[1]], setup.copy)
        master = blob if rc == 0 else None
        if master is None:
            tree = None                                   # the copy's objects cannot be read: say so, never "absent"
    if tree is None:
        if verdict != "live":
            return Decision(verdict, None, info)
        if local is None:
            return Decision("missing", None, None)
        why = ("⚠ NO MASTER COPY yet (the first fetch has not landed) — the working tree is served" if master_sha
               is None else f"⚠ master's copy at {master_sha[:12]} cannot be READ — the working tree is served")
        return Decision("serve", Served(lrel, local[0], "no-copy", source_label(
            "no-copy", master_sha, head_sha, standing=_generated(lpath),
            note=" · ".join(s for s in (note, why) if s)), False, local[1]), None)
    if master is None and verdict != "live":
        return Decision(verdict, None, info)              # neither copy can serve it: the local verdict stands
    if local is None and master is None:
        return Decision("missing", None, None)
    rel = mrel if mrel is not None else lrel
    path_in = f"{setup.prefix}{rel}"
    base = _blob_at(setup.checkout, head_sha, path_in)
    mb = _merge_base(setup.checkout, head_sha, master_sha) if head_sha else None
    ancestor = base if mb == head_sha else _blob_at(setup.checkout, mb, path_in)
    lbytes = local[0] if local is not None else None
    kind = choose_source(lbytes, base, master, ancestor, ancestor_known=mb is not None)
    if kind == "local":                                   # not on master: what IS the working tree's copy?
        why = ("deleted" if lbytes == base and ancestor is not None and mb is not None
               else "committed" if lbytes == base and base is not None else "")
        return Decision("serve", Served(lrel, lbytes, "local", source_label(
            "local", master_sha, head_sha, standing=_generated(lpath), note=note, why=why), False, local[1]), None)
    if want_local and local is not None:
        why = {"master": "same" if lbytes == master else "behind", "overlay": "overlay"}.get(kind, "")
        return Decision("serve", Served(lrel, lbytes, "asked-local", source_label(
            "asked-local", master_sha, head_sha, note=note, why=why), False, local[1]), None)
    if kind == "overlay":
        return Decision("serve", Served(lrel, lbytes, "overlay", source_label("overlay", master_sha, head_sha,
                                                                            note=note), False, local[1]), None)
    return Decision("serve", Served(rel, master, kind, source_label(kind, master_sha, head_sha, note=note),
                                    kind == "master+bar", f"m-{mentry[1]}"), None)


def served_page(url_path: str, setup: SourceSetup, *, note: str = "", want_local: bool = False) -> Served | None:
    """`decide`'s Served, or None when nothing is served (missing, retired or refused)."""
    return decide(url_path, setup, note=note, want_local=want_local).served


def page_list(setup: SourceSetup) -> tuple[list[tuple[str, float]], str]:
    """`/` and `/latest`'s pages — the working tree's live pages AND master's (r1 Codex 3: a page merged but not
    in the working tree is listed) — as (name, mtime), newest first; and the index's source line. A master-only
    page's mtime is its file's in the serve copy (when it was checked out), 0 when that file is absent."""
    pages = {p.name: p.stat().st_mtime for p in explainers(setup.root)}
    if setup.mode == "preview":
        return sorted(pages.items(), key=lambda kv: (kv[1], kv[0]), reverse=True), PREVIEW_LABEL
    sha = copy_head(setup.copy) if setup.checkout is not None else None
    tree = master_tree(setup.copy, sha, setup.prefix) if sha else None
    if tree is None:
        label = "the working tree only — master's copy UNAVAILABLE"
    else:
        label = f"master @ {sha[:12]}, and this checkout's pages not on master"
        for rel, (mode, _oid) in tree.items():
            if ("/" in rel or not rel.endswith(".html") or rel.endswith(FRAGMENT_SUFFIX) or mode not in _REGULAR
                    or rel.casefold() in _RETIRED_FOLDED or rel in pages):
                continue
            try:
                pages[rel] = (setup.copy / setup.prefix / rel).stat().st_mtime
            except OSError:
                pages[rel] = 0.0
    return sorted(pages.items(), key=lambda kv: (kv[1], kv[0]), reverse=True), label


def latest_of(pages: list[tuple[str, float]]) -> str | None:
    """`/latest`'s target from `page_list`'s pages: the newest DATED one (see DATED)."""
    found = [n for n, _ in pages if DATED.match(n)]
    return "/" + urllib.parse.quote(found[0]) if found else None


def _generated(p: pathlib.Path | None) -> bool:
    """A page a generator in REGENERABLE writes (git-ignored, built from a fresh origin/master by regen-pages)."""
    return p is not None and p.name.removesuffix(".html") in REGENERABLE


_STATE: dict[str, object] = {}
# ⛔ Set by `_self_test`. Inside the suite the server builds a fetcher ONLY for a checkout inside the suite's own
# temp directory (`fixture_git.isolated()`'s `fixture-tmp-*`), and none for anything else — the real checkout
# behind the module-level ROOT included, wherever the scripts are staged (r1 Codex 5: regen-pages' guard keys on
# its own location, which a staged copy outside git cannot protect). A second guard, independent of
# the copy guard's refusal (`_COPY_IN_SUITE`): a mutant that disables either one leaves the other standing. ⟳ r1 Claude F1: the round-0
# guard refused EVERY fetcher, so the handler's fetcher paths could not be tested at all.
# ⟳ r2 (Codex M2): the CHECKOUT the fetcher moves — the serve copy, `serve_copy_path()` — must be the suite's too:
# r1 checked only the checkout fetched FROM, so a copy path outside the suite was cloned and checked out.
_IN_SUITE = False
_STATE_GUARD = threading.Lock()


def _suite_owns(p: pathlib.Path | None) -> bool:
    """Is `p` inside the temp directory THIS suite's isolation block made? False outside such a block."""
    import tempfile
    td = tempfile.tempdir
    if p is None or not td or not os.path.basename(td).startswith("fixture-tmp-"):
        return False
    real, base = os.path.realpath(p), os.path.realpath(td)
    return real != base and real.startswith(base + os.sep)


def serve_state() -> tuple[SourceSetup, CopyFetcher | None]:
    """This server's SourceSetup and fetcher, made on first use. A preview server has no fetcher: it serves its
    own worktree as is. The fetcher's sync is `refresh_serve_copy` on the root's own checkout."""
    with _STATE_GUARD:
        # Keyed by ROOT: observed once per served root (the suite swaps ROOT to temp roots).
        # The key is written LAST, so an observation that raised is made again, never left half-recorded.
        if _STATE.get("root") != ROOT:
            setup = source_setup(ROOT, serve_copy_path())
            _STATE["setup"] = setup
            _STATE["fetcher"] = (CopyFetcher(lambda: refresh_serve_copy(setup.checkout))
                                 if setup.mode == "main" and setup.checkout is not None
                                 and (not _IN_SUITE or (_suite_owns(setup.checkout) and _suite_owns(setup.copy)))
                                 else None)
            _STATE["root"] = ROOT
        return _STATE["setup"], _STATE["fetcher"]  # type: ignore[return-value]


def page_body(served: Served) -> bytes:
    """The bytes sent for a served page: the decision's bytes, then — for HTML — the yellow bar when master's page
    hides local edits, the Ask panel, the source footer, and the live-reload client. All APPENDED (a parser puts
    content after `</body>` at the body's end), so the footer is the page's last line and a page lacking `</body>`
    gets them. The bar's link is built from the page's own path, never the raw request (r1 Claude F6)."""
    body = served.body
    if pathlib.PurePosixPath(served.rel).suffix.lower() != ".html":
        return body
    extra = ""
    if served.bar:
        extra += local_bar("/" + urllib.parse.quote(served.rel) + "?" + LOCAL_QUERY)
    extra += ask_panel(served.rel, body)
    extra += source_footer(served.label)  # LAST, so it is the page's last line (12-18: never over a fixed control)
    return body + extra.encode() + RELOAD_JS.encode()


def ask_panel(rel: str, body: bytes) -> str:
    """backlog #625: the state of every question asked on this page — being answered, NOT ANSWERED with its
    reason, or the answer itself when the bytes served do not hold it (a page served from master's copy never
    holds an answer written into the working tree). "" on a machine where the Ask answerer never ran. A fault
    in the panel is SAID on the page: the page still serves, and a question never looks answered by omission."""
    try:
        return ask_answerer.panel_html(ROOT, rel, body)
    except Exception as exc:  # noqa: BLE001 — the boundary: the page must still be served, and say so
        return ('<div id="ask-panel" style="margin:2em auto;max-width:60em;padding:.6em 1em;border:2px solid '
                'currentColor">⚠ The Ask panel FAILED, so the state of the questions asked on this page is NOT '
                f"SHOWN: {page_markup.escape(type(exc).__name__ + ': ' + str(exc)[:200])}</div>")


def ask_rev(rel: str) -> str:
    """What `/_rev` appends for the page's questions, so an open page reloads when one changes state."""
    try:
        rev = ask_answerer.panel_rev(ROOT, rel)
    except Exception:  # noqa: BLE001 — the page GET says the fault (ask_panel); the poll must not 500 over it
        return ":ask-failed"
    return f":ask-{rev}" if rev else ""


# The live-reload client. INJECTED BY THE SERVER at send time, never written into the page.
#
# WHY INJECTED RATHER THAN AUTHORED INTO THE HTML. The question tray is lifted verbatim from one
# explainer into the next by scripts/brief-compose.py. Putting this there would reach only pages
# generated AFTERWARDS, and would re-enter the hand-copied-code failure this project measured on
# 2026-08-17 (45 of 97 review findings were identifiers and counts that did not survive a copy).
# The server already reads and sends the bytes, so it can add this at send time: every page gets
# it, including the ones already on disk, and brief-compose.py does not change at all.
#
# It is also why `file://` still behaves exactly as before — nothing injects there. The file stays
# a self-contained artifact that works in five years; live reload is a property of being SERVED.
RELOAD_JS = """
<script>
(function () {
  var here = location.pathname, mine = null, KEY = 'explainer-scroll:' + here;
  // Restore the reading position saved just before the last auto-reload.
  try {
    var y = sessionStorage.getItem(KEY);
    if (y !== null) { sessionStorage.removeItem(KEY); window.scrollTo(0, parseInt(y, 10) || 0); }
  } catch (e) {}
  // Restore <details> open state across an auto-reload, keyed on d.id — NEVER on position. An
  // index key shifts when a new entry is appended at the top, so the restore would work when the
  // page had not changed and misapply itself, silently, when it had.
  var DKEY = 'explainer-details:' + here;
  function saveDetails() {
    try {
      var open = [];
      document.querySelectorAll('details[id]').forEach(function (d) {
        if (d.open) open.push(d.id);
      });
      sessionStorage.setItem(DKEY, JSON.stringify(open));
    } catch (e) {}
  }
  function restoreDetails() {
    try {
      var raw = sessionStorage.getItem(DKEY);
      if (!raw) return;
      sessionStorage.removeItem(DKEY);
      var open = JSON.parse(raw);
      document.querySelectorAll('details[id]').forEach(function (d) {
        if (open.indexOf(d.id) !== -1) d.open = true;
      });
    } catch (e) {}
  }
  restoreDetails();
  function busyTyping() {
    // NEVER reload out from under a half-typed question. The tray's textarea is #qbox; if it holds
    // text or has focus, the reader is mid-thought and a reload would silently eat it.
    var box = document.getElementById('qbox');
    if (!box) return false;
    return document.activeElement === box || (box.value || '').trim().length > 0;
  }
  // ⟳ 2026-09-02. `say()` writes into the chrome bar's existing status span — the one the
  // Refresh button already uses — so a page that cannot verify itself SAYS SO instead of
  // sitting there looking current. No new UI: the span exists and is empty most of the time.
  function say(msg) {
    var s = document.getElementById('chrome-refresh-say');
    if (s && s.textContent !== msg) s.textContent = msg;
  }
  // ⛔ TWO WRITERS, ONE SPAN — AND UNTIL 2026-09-02 THE LAST PROMISE TO SETTLE WON.
  // `check()` fires poll() and pollStale() together against a ThreadingHTTPServer, so they race.
  // poll()'s success path used to call `say('')` unconditionally to clear its own warning, which
  // also wiped a stale warning pollStale() had just written. MEASURED in Chrome on the real page,
  // source genuinely touched and the server answering "stale" every time: the warning survived
  // only 2 of 6 trials. That is the ORIGINAL BUG REBUILT — a blank span meant both "fresh" and
  // "stale, wrong promise landed last", so the reader could conclude nothing from it.
  //
  // The fix is that neither poll owns the status STRING; each owns its own STATE, and one place
  // renders. Precedence is deliberate: an unreachable server outranks a stale file, because if we
  // cannot reach the server we cannot trust the staleness answer either.
  var serverMsg = '';   // owned by poll()      — "I cannot reach the server"
  var staleMsg  = '';   // owned by pollStale() — "the output is behind its source"
  //
  // ⛔ AND A THIRD WRITER THE 09-02 FIX DID NOT SEE: THE REFRESH BUTTON — backlog #502. Its
  // handler (page_chrome.py) writes "rebuilding…" into this span, and render() blanked it on the
  // next 2 s poll. MEASURED 2026-11-04 in Chrome: blank at 0.85 s, reload at 7.9 s, so the click
  // looked dead and the owner clicked twice. The button's text is the answer to what the reader
  // just DID, so it outranks the stale warning; the handler marks it with `data-refresh`, and a
  // reload (the only way a rebuild ends well) clears the mark with the page.
  // ⚠ BUT NOT THE OUTAGE — r1 CODEX MEDIUM. The first version put the claim FIRST, and a claim
  // never expires: a rebuild left hanging, or one that failed, then hid "server not responding"
  // for as long as the page stayed open. An unreachable server outranks everything, as above.
  function render() {
    var s = document.getElementById('chrome-refresh-say');
    say(serverMsg || (s && s.getAttribute('data-refresh')) || staleMsg);
  }
  var misses = 0;
  // ⛔ NOT 1. A single failed poll is a blip — a laptop waking, a restart mid-request — and
  // shouting on the first one trains the reader to ignore the message, which is worse than
  // silence. THREE consecutive is ~a minute at the current interval: long enough to mean it,
  // short enough to see before you trust the page.
  var MISS_LIMIT = 3;
  function poll() {
    fetch('/_rev?p=' + encodeURIComponent(here), { cache: 'no-store' })
      .then(function (r) { return r.ok ? r.text() : null; })
      .then(function (rev) {
        // ⚠ CLEARS ONLY ITS OWN WARNING. This line used to be `say('')`, which erased whatever
        // pollStale() had written. It may say "the server is reachable"; it may NOT say
        // "this page is up to date" — it did not ask that question.
        misses = 0; serverMsg = ''; render();
        if (rev === null) return;                 // page gone or not servable — stay put
        if (mine === null) { mine = rev; return; }  // first sample establishes the baseline
        if (rev === mine || busyTyping()) return;
        try { sessionStorage.setItem(KEY, String(window.scrollY)); } catch (e) {}
        saveDetails();
        location.reload();
      })
      .catch(function () {
        // ⛔ THIS USED TO BE AN EMPTY CATCH, commented "server stopped: keep showing the page,
        // keep trying". Keeping the page is right; saying nothing is not. MEASURED as a real
        // consequence 2026-09-02: a dead server and a quiet one are indistinguishable to the
        // reader, so a page can sit indefinitely while looking perfectly current. It still
        // keeps trying — the only change is that it admits it cannot check.
        if (++misses >= MISS_LIMIT) {
          serverMsg = 'server not responding — this page may be out of date';
          render();
        }
      });
  }
  // ⚠ Also check freshness: the page can be REACHABLE and still behind its source, which is a
  // different failure from an unreachable server and needs its own question asked.
  function pollStale() {
    fetch('/_stale?p=' + encodeURIComponent(here), { cache: 'no-store' })
      .then(function (r) { return r.ok ? r.text() : null; })
      .then(function (v) {
        if (v === null) return;
        // ⚠ THE GUARD THAT USED TO BE HERE IS GONE ON PURPOSE. It read
        // `|| misses >= MISS_LIMIT` — "unreachable wins; do not overwrite it" — which was a
        // SECOND mechanism for the precedence `render()` now owns in one place. Two mechanisms
        // for one concern is the duplicate-vocabulary shape this repo has a script to catch.
        //
        // ⚠ THE RESPONSE NAMES ITS OWN SOURCE: "fresh", or "stale <repo-relative path>".
        // The path comes from the server's PAGE_SOURCES, so there is NO slug->label map on this
        // side to drift out of step with it. Before 2026-09-02 this string was the hardcoded
        // "the backlog file", which told a reader of /goals or /backlog-table to go look at a file
        // that had not changed — on the one page whose entire job is saying what to look at.
        var stale = v.indexOf('stale') === 0;
        var src = stale ? v.slice('stale'.length).trim() : '';
        // backlog #493: "failed" — the last rebuild of this page did NOT complete, so it is an older state.
        staleMsg = v.indexOf('failed') === 0
          ? 'the last rebuild of this page FAILED — it shows an older state; press Refresh to retry'
          : stale
          ? (src || 'this page’s source') + ' has changed since this page was built — press Refresh'
          : '';
        render();
      })
      .catch(function () {});                     // the /_rev poll above owns the unreachable case
  }
  // ⛔ AN INTERVAL ALONE IS NOT ENOUGH, AND THE FIRST VERSION SHIPPED WITH ONLY AN INTERVAL.
  // MEASURED 2026-08-18, reported by the reader: the page did not refresh and they reloaded by hand.
  // Chrome throttles setInterval in a HIDDEN tab to roughly once a minute, and harder after a few
  // minutes hidden. That is not an edge case here — it is the ONLY case that matters. The reader is
  // by definition not looking at this page while an answer is being written: they asked, switched to
  // the session, and came back. So the moment the answer lands is the moment the timer is throttled.
  //
  // The author's own test was invalid in exactly that way — it drove a FOREGROUND tab, the one
  // condition the real use never has. It passed, and the feature was broken for the actual reader.
  //
  // So: poll the instant the tab becomes visible or regains focus. That is precisely when a stale
  // page is about to be read, and it makes the interval a backstop rather than the mechanism.
  // ⚠ BOTH questions, at every trigger. `check` exists so the two polls cannot drift apart by
  // someone adding a fourth trigger and wiring only one of them — the same one-mechanism-per-
  // concern discipline the rest of this file is written to.
  // ── approval (comp-suite Task 9): asked ONCE at load. The verdict first word becomes the global
  // exApproval, which a walkthrough page send gate (brief-compose WALK_GATE_JS) reads. approved and
  // obsolete draw a banner and disable every card button (cosmetic: the gate is at the send); unread,
  // or a failed fetch, draws a warning; open and none draw nothing.
  function approvalBanner(text, warn) {
    try {
      var b = document.createElement('div');
      b.className = warn ? 'ex-approval ex-approval-warn' : 'ex-approval';
      b.style.cssText = 'margin:0 0 1em;padding:.6em 1em;border:2px solid '
        + (warn ? '#b26a00' : '#2e7d32') + ';border-radius:6px;font-weight:600';
      b.textContent = text;
      document.body.insertBefore(b, document.body.firstChild);
    } catch (e) {}
  }
  // S3 r2 (CL2-L4): a page opened with ?source=local asks for the working tree's verdict, as its body is.
  fetch('/_approval?p=' + encodeURIComponent(here)
        + (/(?:^|[?&])source=local(?:&|$)/.test(String(location.search || '')) ? '&source=local' : ''),
        { cache: 'no-store' })
    .then(function (r) { if (!r.ok) throw new Error('HTTP ' + r.status); return r.text(); })
    .then(function (v) {
      var w = String(v).trim().split(' '), kind = w[0];
      window.exApproval = kind;
      if (kind === 'approved' || kind === 'obsolete') {
        var timed = /^[0-9][0-9]:[0-9][0-9]$/.test(w[2] || '');
        var when = timed ? w[1] + ' ' + w[2] : w[1];
        approvalBanner(kind === 'approved'
          ? 'APPROVED ' + when + ' — ' + w.slice(timed ? 3 : 2).join(' ')
            + '. This page is a record; its decision cards are closed.'
          : 'OBSOLETE — ' + w.slice(1).join(' ')
            + ' is superseded. This page is a record; its decision cards are closed.', false);
        try {
          document.querySelectorAll('.ex-pick button').forEach(function (b) { b.disabled = true; });
        } catch (e) {}
      } else if (kind === 'unread') {
        approvalBanner('approval state NOT READ — ' + w.slice(1).join(' '), true);
      }
    })
    .catch(function () {
      window.exApproval = 'unread';
      approvalBanner('approval state NOT READ — the server did not answer', true);
    });
  // ── end approval
  function check() { poll(); pollStale(); }
  document.addEventListener('visibilitychange', function () {
    if (document.visibilityState === 'visible') check();
  });
  window.addEventListener('focus', check);
  window.addEventListener('pageshow', check);   // back/forward cache restore
  setInterval(check, 2000);
  check();
})();
</script>
"""


# ── the server ───────────────────────────────────────────────────────────────────────────────────

class Handler(http.server.BaseHTTPRequestHandler):
    server_version = "explainer-serve"

    def log_message(self, format: str, *args):  # noqa: A002 — name fixed by the base class
        sys.stderr.write("  %s\n" % (format % args))

    def _send(self, code: int, body: bytes, ctype: str, headers: "dict[str, str] | None" = None) -> None:
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        for k, v in (headers or {}).items():   # e.g. /transcripts' Content-Security-Policy
            self.send_header(k, v)
        # The page is same-origin with this server, so no CORS header is needed — and its absence
        # is what stops any OTHER site in the browser from reading private source through it.
        self.end_headers()
        self.wfile.write(body)

    def _approval(self, page: str, want_local: bool) -> str:
        """`/_approval`'s one-line verdict for `page` (see the route); `want_local` is the page's `?source=local`."""
        setup, _fetcher = serve_state()
        served = served_page(page, setup, want_local=want_local)
        if served is None:
            return "none"
        page_html = served.body.decode("utf-8", errors="replace")
        sha = copy_head(setup.copy) if served.kind in ("master", "master+bar") else None
        if served.kind in ("master", "master+bar") and sha is None:
            return f"unread {served.rel}: master's copy has no HEAD to read from"
        return approval_verdict(page_html, approval_repo(setup), page=served.rel,
                                read=master_reader(setup.copy, sha) if sha else None)

    def do_GET(self) -> None:  # noqa: N802
        path = self.path.split("?", 1)[0]
        if path == WHOAMI:
            # backlog #631: who holds the port. It names a path on disk, so it gets the POST rule: a rebound
            # Host or another site's Origin is refused (and no CORS header lets a page read it anyway).
            refused = cross_site(self.headers.get("Origin"), self.headers.get("Host"))
            if refused:
                return self._send(403, b"refused: cross-site", "text/plain; charset=utf-8")
            nonce = urllib.parse.parse_qs(self.path.partition("?")[2]).get("nonce", [""])[0]
            return self._send(200, whoami_body(nonce), "application/json")
        if path == TRANSCRIPTS:
            foreign = cross_site(self.headers.get("Origin"), self.headers.get("Host"))
            if foreign:
                return self._send(403, b"refused: cross-site", "text/plain; charset=utf-8")
            tb, failed = _transcript_module()
            if tb is None:
                return self._send(failed[0], failed[1].encode(), "text/plain; charset=utf-8")
            code, body, headers = tb.page_response()
            return self._send(code, body, "text/html; charset=utf-8", headers=headers)
        # #392; r1 M2: a no-Origin GET (an <img> on another site) still names its site in Sec-Fetch-Site
        # r2 CX-M1: a client sending neither says nothing about its site, so the page's own header is required too
        if path == GOAL_TREE_SINCE and (not (self.headers.get(GOAL_TREE_SINCE_HEADER) or "").strip()
                                        or cross_site(self.headers.get("Origin"), self.headers.get("Host"))
                                        or (self.headers.get("Sec-Fetch-Site") or "same-origin").strip().lower()
                                        not in ("same-origin", "none")):
            return self._send(403, _since_unread("refused: cross-site"), "application/json; charset=utf-8")
        if path == GOAL_TREE_SINCE:     # backlog #392
            code, body = since_response(self.path.partition("?")[2])
            return self._send(code, body, "application/json; charset=utf-8")
        if path in ("/", "/latest"):
            # ⟳ backlog #627 r1 (Codex 3): both copies' pages, so a page merged but not in the working tree is
            # listed and can be /latest. The index names its source too.
            # ⟳ r2 (Codex M3): both routes POKE the fetcher first, exactly as a page GET does, and the index carries
            # the fetcher's note (a failed fetch, one still running) — so a server opened on `/` alone still sees
            # a merge, and a failed fetch is never silent on the page that lists everything.
            setup, fetcher = serve_state()
            if fetcher is not None:
                fetcher.poke(FETCH_WAIT)
            note = fetcher.note() if fetcher else ""
            pages, source = page_list(setup)
            source = " · ".join(x for x in (source, note) if x)
            if path == "/":
                return self._send(200, index_html(ROOT, pages, source).encode(), "text/html; charset=utf-8")
            target = latest_of(pages)
            if not target:
                return self._send(404, " · ".join(x for x in ("no explainers yet", note) if x).encode(),
                                  "text/plain; charset=utf-8")
            self.send_response(302)
            self.send_header("Location", target)
            self.end_headers()
            return
        # ⟳ backlog #627 r1 (Codex 4): the retirement verdict comes from `decide`, after master is consulted, for
        # every route but the server's own endpoints — a local symlink can no longer hide master's valid page.
        # ⚠ The server's own endpoints never call `serve_state` here: `/src/` must not read the environment.
        own = path in ("/_rev", "/_stale", "/_approval") or path.startswith("/src/")
        query = self.path.split("?", 1)[1] if "?" in self.path else ""
        decision = None
        if not own:
            setup, fetcher = serve_state()
            if fetcher is not None:
                fetcher.poke(FETCH_WAIT)
            decision = decide(path, setup, note=fetcher.note() if fetcher else "",
                              want_local=LOCAL_QUERY in query.split("&"))
        verdict, info = (decision.verdict, decision.info) if decision is not None else retirement(path, ROOT)
        if verdict == "retired":
            self.send_response(302)
            self.send_header("Location", info)
            self.end_headers()
            return
        if verdict == "refused":
            return self._send(403, f"refused: {info}".encode(), "text/plain; charset=utf-8")
        if path == "/_rev":
            # Change detection for the injected live-reload client. Goes through resolve_page —
            # the SAME resolver the page GET below uses — so the two agree by construction: if
            # `here` (the client's own location.pathname) is extensionless because it named a
            # standing page (`/dashboard`, `/goals`, `/backlog-table`), this still finds the file,
            # exactly as the GET that served the page in the first place did.
            #
            # ⛔ THIS WAS `safe_path` DIRECTLY, AND LIVE RELOAD NEVER FIRED ON ANY STANDING PAGE.
            # MEASURED 2026-08-29: `/dashboard` served 200, but `/_rev?p=/dashboard` 404'd forever
            # (only `/_rev?p=/dashboard.html` resolved) — two resolvers for one concern, agreeing
            # on a dated page's URL and disagreeing on exactly the shape every standing page uses.
            # `resolve_page` still cannot become a stat() oracle for the filesystem: it calls
            # `safe_path` for both the direct and the `.html`-fallback attempt, so it can only ever
            # report on a file this server would already serve (self-tested: rejects `/secret.env`
            # and `/../../etc/hosts` the same as `safe_path` does).
            qs = urllib.parse.parse_qs(self.path.split("?", 1)[1] if "?" in self.path else "")
            # ⟳ backlog #627: through `served_page`, the GET's own decision, so a copy that moved (or a page that
            # flipped between master's and the local one) changes the revision and reloads an open tab. The poll
            # also POKES the fetcher without waiting, so an open tab sees a merge within FETCH_EVERY s.
            # ⟳ r1 (Codex 6): a FAILED fetch is part of the revision, so an open page reloads into the warning. A
            # fetch merely RUNNING is not: it starts once a minute, and would reload every open tab twice a minute.
            setup, fetcher = serve_state()
            if fetcher is not None:
                fetcher.poke(0)
            failed = fetcher.failure() if fetcher else ""
            served = served_page((qs.get("p") or [""])[0], setup, note=failed)
            if served is None:
                return self._send(404, b"no such page", "text/plain; charset=utf-8")
            # ⟳ backlog #625: the page's questions are part of the revision — an answer, or a failure to answer,
            # reloads the open page into it (the reload client never reloads over a half-typed question).
            return self._send(200, (f"{served.rev}:{served.kind}{':fetch-failed' if failed else ''}"
                                    + ask_rev(served.rel)).encode(), "text/plain; charset=utf-8")
        if path == "/_approval":
            # comp-suite Task 9: "is the document this walkthrough walks approved?" — read from that document's
            # Status line on every request, so the answer follows the document and the page file never changes.
            # An unknown page (or `%00`, which `resolve_page` refuses) answers `none`: it walks nothing.
            # ⟳ 2026-12-09 S3 r1 (Claude CL-H1): the page is the one the GET serves (`served_page`, the same
            # decision), and a page served from MASTER walks master's document — read from the serve copy's tree at
            # its HEAD — while every other kind (local, overlay, asked-local, no-copy, preview) walks the working
            # tree's. ⚠ BOUND: an approval written in the working tree and not yet merged is not seen while master's
            # page is served; and the copy can move between the page's decision and the document's read.
            # ⟳ (Codex X-M4): a root that is no project's docs/explainers gets NO repository — `unread`, never REPO.
            # ⟳ 2026-12-09 S3 r2 (Claude CL2-H1): the repository is `approval_repo(setup)` — the checkout the serve
            # setup OBSERVED, or the RESOLVED root — so the default `~/explainers`, a symlink to a project's
            # docs/explainers, reads that project; X-M4's `unread` stays for a root that resolves outside any.
            # (CL2-L4) `?source=local` is passed through, so an asked-local page gets the working tree's verdict;
            # (CL2-L5) all of the route's git work shares ONE deadline, `APPROVAL_GIT_BUDGET`.
            qs = urllib.parse.parse_qs(self.path.split("?", 1)[1] if "?" in self.path else "")
            with git_deadline(APPROVAL_GIT_BUDGET):
                verdict = self._approval((qs.get("p") or [""])[0], LOCAL_QUERY in query.split("&"))
            return self._send(200, verdict.encode(), "text/plain; charset=utf-8")
        if path == "/_stale":
            # "Is this page BEHIND its source?" — a DIFFERENT question from `/_rev`'s "has this
            # page changed?", which is why it is a different endpoint rather than a fourth field
            # on that one. `/_rev`'s answer is compared against itself over time; this one is
            # compared against a file the client never sees.
            #
            # ⛔ FAIL QUIET, DELIBERATELY, AND ONLY HERE. An unknown page, an absent source or an
            # unreadable one all answer "fresh". This endpoint's whole job is to raise a banner,
            # and a banner raised on a page nobody configured a source for is a false alarm that
            # teaches the reader to ignore the true ones. The UNREACHABLE case is not silenced —
            # that is `/_rev`'s failure path, which now speaks up (see the injected client).
            qs = urllib.parse.parse_qs(self.path.split("?", 1)[1] if "?" in self.path else "")
            slug = (qs.get("p") or [""])[0].strip("/").removesuffix(".html")
            target = resolve_page((qs.get("p") or [""])[0], ROOT)
            sources = PAGE_SOURCES.get(slug)
            # backlog #493: a failed rebuild outranks the mtime question — the page is behind whatever the sources say.
            if target is not None and target.is_file() and rebuild_failed(target):
                return self._send(200, b"failed", "text/plain; charset=utf-8")
            if target is None or not target.is_file() or not sources:
                return self._send(200, b"fresh", "text/plain; charset=utf-8")
            try:
                built = target.stat().st_mtime_ns
                # ⚠ CARRY THE PATH, NOT JUST THE TIMESTAMP. The client has to tell the reader
                # WHICH file moved, and the only place that knows is PAGE_SOURCES — here. The
                # alternative was a second slug->label map in the injected JS, i.e. a second
                # implementation of one fact, which is how the hardcoded "the backlog file"
                # ended up on /dashboard and /goals in the first place.
                newest, newest_src = max(
                    source_mtime(REPO / s, s) for s in sources if watchable(REPO, s))
            except (OSError, ValueError):
                return self._send(200, b"fresh", "text/plain; charset=utf-8")
            verdict = stale_verdict(built, newest)
            # ⚠ "stale <path>" — the client matches with indexOf(...) === 0, which has always
            # tolerated a suffix. "fresh" stays bare so nothing downstream has to parse a
            # payload it does not need.
            body = verdict if verdict == "fresh" else f"{verdict} {newest_src}"
            return self._send(200, body.encode(), "text/plain; charset=utf-8")
        if path.startswith("/src/"):
            observed = src_root()
            root = observed.root
            if root is None:
                # ⛔ NO SECOND READ. The observation carries the env value and the
                # fallback's state as they were when the decision was made — r3 M1/M2.
                body = src_root_help(observed)
                return self._send(404, body.encode("utf-8"),
                                  "text/plain; charset=utf-8")
            target = safe_path(path[len("/src/"):], root)
            if target is None or not target.is_file():
                return self._send(404, b"no such source file", "text/plain; charset=utf-8")
            text = target.read_text(errors="replace")
            if "raw=1" in (self.path.split("?", 1)[1] if "?" in self.path else ""):
                return self._send(200, text.encode(), "text/plain; charset=utf-8")
            rel = str(target.relative_to(resolve_or_none(root) or root))
            return self._send(200, source_shell(rel, text).encode(), "text/html; charset=utf-8")
        # ⟳ backlog #627: master's copy, the working tree, or master's page under a yellow bar — `decide`, above,
        # after a due fetch was started and waited on for at most FETCH_WAIT s. Its bytes were read ONCE, there.
        served = decision.served if decision is not None else None
        if served is None:
            return self._send(404, b"not found", "text/plain; charset=utf-8")
        ctype = {".html": "text/html; charset=utf-8", ".md": "text/markdown; charset=utf-8",
                 ".css": "text/css", ".js": "text/javascript",
                 ".svg": "image/svg+xml", ".png": "image/png"}[pathlib.PurePosixPath(served.rel).suffix.lower()]
        return self._send(200, page_body(served), ctype)

    def _regenerate(self, payload: dict) -> None:
        """Rebuild one derived page. Backlog #77.

        ⚠ THE ALLOW-LIST IS THE WHOLE SECURITY ARGUMENT, and it is a dict of literals:
        the caller names a KEY, never a path, an argument or a command. Nothing the
        caller sends reaches the command line but a string PROVEN to be one of those keys
        (backlog #408: the runner's `--page <key>`) — a request for an unknown page is a 400
        naming the legal set, not an attempt to resolve it. `shell=False` (a list argv)
        and a timeout are the belt to that brace.

        This is a POST from a page served on 127.0.0.1, so it is reachable only from this
        machine. It still executes a generator, which is why the surface is three fixed
        names rather than "run the script the page asks for".
        """
        if PAGE_RUNNER is None:
            return self._send(400, "no page runner is registered — nothing is rebuildable in this install.".encode("utf-8"),
                              "text/plain; charset=utf-8")
        want = payload.get("page")
        script = REGENERABLE.get(want) if isinstance(want, str) else None
        if script is None:
            body = (f"unknown page {want!r}. Rebuildable pages are: "
                    f"{', '.join(sorted(REGENERABLE))}.")
            return self._send(400, body.encode("utf-8"), "text/plain; charset=utf-8")
        with REGEN_LOCKS_GUARD:
            lock = REGEN_LOCKS.setdefault(want, threading.Lock())
        limit = REGEN_TIMEOUTS.get(want, REGEN_TIMEOUT)
        # ⛔ review r2 X2: the bound is the CLICK's, not the subprocess's. The deadline is taken BEFORE the
        # lock, the lock wait is bounded by it, and the rebuild gets only what is left — so a second click
        # waiting on a first answers with the timeout at the bound, never a full bound later.
        deadline = time.monotonic() + limit
        began_ns = time.time_ns()              # fix-493 r1 (Codex H2): a timeout's marker is dated to the click
        try:
            if not lock.acquire(timeout=limit):
                raise subprocess.TimeoutExpired(cmd=script, timeout=limit)
            try:
                left = deadline - time.monotonic()
                if left <= 0:
                    raise subprocess.TimeoutExpired(cmd=script, timeout=limit)
                # ⟳ review r2 (Codex High 2): containment is checked HERE, under the page's lock and immediately
                # before the exec — not only at `start` — and the RESOLVED runner is what runs, never the
                # registered name, so a runner swapped for a link out of scripts/ after `start` is refused.
                # ⚠ ACCEPTED RESIDUAL: a swap in the instant between this check and the exec (or, at `start`,
                # between the check and the read) is not caught. It is accepted: whoever can write scripts/ can
                # already rewrite this server's own code, so the window grants nothing that access lacks (see
                # THREAT MODEL in the module docstring).
                here = PAGE_RUNNER.parent
                runner = _resolved_inside(PAGE_RUNNER, here)
                if runner is None:
                    return self._send(500, (f"the registered runner {PAGE_RUNNER.name} no longer resolves to a file "
                                            f"in scripts/ — NOT REBUILT.\nNothing was run; restart the server "
                                            f"once scripts/{REGISTRATION} names a runner there.")
                                      .encode("utf-8"), "text/plain; charset=utf-8")
                if not _resolves_inside(here / script, here):
                    # plan Task 3: the runner is registered and the key is its, but this install lacks the generator.
                    return self._send(404, f"not installed: {want} — NOT REBUILT.\n{script} is not in scripts/."
                                      .encode("utf-8"), "text/plain; charset=utf-8")
                # ⛔ backlog #408: through the ONE runner, which builds from a fresh origin/master tree
                # and says CANNOT RUN (exit 2) rather than build from this server's own, possibly stale,
                # checkout. `want` reaches the argv only once `script` proved it an allow-list KEY (a
                # list argv, no shell), and the runner checks it against the same table again.
                # ⛔ review r1 X3: in a process group of its own, stopped with SIGTERM on a timeout, so the runner
                # ends its generators before it lets go of the lock — see `run_in_group`.
                r = REGEN_EXEC([sys.executable, str(runner), "--page", want], timeout=left)
            finally:
                lock.release()
        except subprocess.TimeoutExpired:
            # A timeout is NOT a failure to report as "rebuilt". The reader is told the
            # page may now be half-written, because silence here reads as success.
            # ⛔ fix-493 r1 (Codex H2): AND THE PAGE SAYS SO, not only this click's answer. The runner was stopped
            # before it could mark anything (it is SIGTERMed, then SIGKILLed — `run_in_group`), so the server marks
            # the page it asked to rebuild, back-dated to the click: a rebuild that finished after the click began
            # (this runner's own, done just before the deadline, or another) is newer and outranks the marker.
            try:
                mark_failed(generated_page(want), f"exit timeout: the Refresh did not finish in {limit}s",
                            since_ns=began_ns)
                marked = ""
            except OSError as exc:
                marked = f"\n⚠ the failed-rebuild marker could not be written ({exc}) — the page shows no banner."
            return self._send(504, (f"{script} did not finish in {limit}s — the page "
                                    f"may be unchanged. NOT REBUILT.{marked}").encode(),
                              "text/plain; charset=utf-8")
        if r.returncode != 0:
            tail = (r.stderr or r.stdout or "").strip()[-400:]
            return self._send(500, f"{script} exited {r.returncode}. NOT REBUILT.\n{tail}"
                              .encode("utf-8"), "text/plain; charset=utf-8")
        # ⚠ Codex Medium: exit 0 does NOT mean a clean rebuild. gen-backlog-page.py returns
        # 0 after writing a page WITHOUT the Ask tray when brief-compose could not lift one,
        # and reporting a bare success for that is exactly the "degraded gate that reports
        # success" shape this project keeps finding. The warning travels to the button.
        warn = [l.strip() for l in (r.stdout or "").splitlines() if l.strip().startswith("⚠")]
        body = {"ok": True, "page": want}
        if warn:
            body["warning"] = " ".join(warn)[:400]
        return self._send(200, json.dumps(body).encode(), "application/json")

    def _stop(self, payload: dict) -> None:
        """backlog #748: stop ITSELF on a request signed with this start's token (`accept_stop`). The answer carries
        `stop_ack`, so the caller knows THIS server took it; then `serve_forever` is ended from another thread (the
        handler's own thread would wait on itself), and `start`'s child removes its records and exits."""
        me, root = os.getpid(), str(ROOT)
        verdict = accept_stop(payload, SERVE_TOKEN, me, PORT, root, _USED_STOP_NONCES)
        if verdict != "ok":
            return self._send(409 if verdict == "replayed" else 403,
                              b"refused: not a stop signed for this server. Nothing was stopped.",
                              "text/plain; charset=utf-8")
        ack = stop_ack(SERVE_TOKEN, payload["nonce"], me, PORT, root)
        # ⟳ r1 XM1/CL3: the nonce is spent, so "accepted" MUST mean "shutdown committed": the shutdown starts even
        # when the ack cannot be written (the asker hung up), or the server would run on and refuse the replay.
        try:
            self._send(200, json.dumps({"stopping": me, "ack": ack}).encode(), "application/json")
        finally:
            threading.Thread(target=self.server.shutdown, daemon=True).start()

    def do_POST(self) -> None:  # noqa: N802
        route = self.path.split("?", 1)[0]
        if route not in ("/questions", "/regenerate", STOP, TRANSCRIPTS_REFRESH):
            return self._send(404, b"not found", "text/plain; charset=utf-8")
        if cross_site(self.headers.get("Origin"), self.headers.get("Host")):
            return self._send(403, b"refused: this POST did not come from a page this server served. "
                                   b"Nothing was recorded.", "text/plain; charset=utf-8")
        if route == TRANSCRIPTS_REFRESH:
            tb, failed = _transcript_module()
            if tb is None:
                return self._send(failed[0], json.dumps({"ok": False, "error": failed[1]}).encode(),
                                  "application/json")
            refused = tb.refresh_refused(self.headers.get("Origin"), self.headers.get("Host"))
            if refused:
                return self._send(403, json.dumps({"ok": False, "error": f"refused: {refused}"}).encode(),
                                  "application/json")
        try:
            length = int(self.headers.get("Content-Length") or 0)
        except ValueError:
            return self._send(400, b"bad length", "text/plain; charset=utf-8")
        if length <= 0 or length > MAX_BODY:
            return self._send(413, b"body too large or empty", "text/plain; charset=utf-8")
        try:
            payload = json.loads(self.rfile.read(length).decode("utf-8"))
            if not isinstance(payload, dict):
                raise ValueError("not an object")
        except (UnicodeDecodeError, json.JSONDecodeError, ValueError):
            return self._send(400, b"expected a JSON object", "text/plain; charset=utf-8")
        if route == "/regenerate":
            return self._regenerate(payload)
        if route == STOP:
            return self._stop(payload)
        if route == TRANSCRIPTS_REFRESH:
            code, body = tb.refresh_response(payload)
            return self._send(code, body, "application/json")
        # Reject rather than record "(empty)" — see question_text(). The 400 body names the key,
        # because the measured failure was a caller sending the RIGHT question under the WRONG name.
        if question_text(payload) is None:
            got = ", ".join(sorted(str(k) for k in payload)) or "(no keys)"
            body = (f'expected a non-empty "text" field; got: {got}. '
                    'Nothing was recorded — resend with {"doc": "<page>", "text": "<question>"}.')
            return self._send(400, body.encode("utf-8"), "text/plain; charset=utf-8")
        now = _dt.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        ROOT.mkdir(parents=True, exist_ok=True)
        with QUESTIONS.open("a", encoding="utf-8") as fh:
            fh.write(format_question_entry(payload, now))
        return self._send(200, json.dumps({"ok": True, "file": str(QUESTIONS)}).encode(),
                          "application/json")


def start() -> int:
    global SERVE_TOKEN
    # plan Task 3: the registration is read ONCE, here, before anything else; the forked child inherits the
    # tables. `stop` and `status` never read it, so a broken file never strands a running server.
    try:
        register_pages()
    except BadRegistration as e:
        print(f"FAIL: {e}", file=sys.stderr)
        return 2
    ROOT.mkdir(parents=True, exist_ok=True)
    if port_busy(HOST, PORT):
        verdict, answer, pid = listener_verdict()
        if verdict != "ours":
            print(f"NOT STARTED — NOT this server: {not_ours_message(verdict, answer)}")
            return RC_NOT_OURS
        print(f"already serving on http://{HOST}:{PORT}" + (f" (pid {pid})" if pid else ""))
        print(f"  one-click:  http://{HOST}:{PORT}/latest")
        return 0
    SERVE_TOKEN = secrets.token_hex(16)      # BEFORE the fork: the child inherits it, answers with it and records it
    claim = claim_path()     # backlog #863 r2 G1: named only by the self-test's `suite_servers()`
    pid, why = fork_claimed(claim, SERVE_TOKEN)
    if pid > 0:
        # backlog #863 r2 G1/G2: the claim is the FIRST thing the parent does — what this start created is the pid
        # and token it holds right now, never what a record says later. Phase 6 (R3-3): it is stamped HERE, while the
        # parent still holds its unreaped child, so the stamp names that child. A stamp `ps` cannot give, or a claim
        # that cannot be written: reap the child — no claimed server is ever unstamped.
        if claim:
            if why:
                left = forget_own(ROOT, PORT, pid, SERVE_TOKEN)
                print(f"FAIL: forked pid {pid} but could not claim it in {claim} ({why}); reaped it. NOT RUNNING."
                      + (f" ⚠ Its record was NOT removed: {left}." if left else ""))
                return 1
        return after_fork(pid, SERVE_TOKEN)
    os.setsid()
    detach_streams()
    # ⟳ r2 Y3/Y4: ONLY the child writes the records, and only AFTER its bind succeeded — a start that lost the
    # port (a concurrent racer) writes nothing, so it cannot overwrite the winner's token. A record that cannot
    # be written closes the socket and exits non-zero, so no server runs that `--status`/`--stop` cannot manage;
    # the parent's token wait then fails, rc 1.
    try:
        httpd = http.server.ThreadingHTTPServer((HOST, PORT), Handler)
    except OSError as e:
        print(f"FAIL: could not bind {HOST}:{PORT} ({e}); wrote no record", flush=True)
        os._exit(1)
    try:
        write_identity(ROOT, PORT, os.getpid(), SERVE_TOKEN)
    except Exception as e:  # noqa: BLE001 — any failure to record means this server must not run
        print(f"FAIL: could not write the record for port {PORT} ({e}); closing the server", flush=True)
        httpd.server_close()
        os._exit(1)
    with httpd:
        httpd.serve_forever()
        # backlog #748: `serve_forever` returns only on a signed `/__stop`. Remove the records — only ones carrying
        # THIS start's token — BEFORE the socket closes (`finish_stopped`); then exit at once, whatever thread is
        # still running.
        code = finish_stopped(ROOT, PORT, os.getpid(), SERVE_TOKEN)
    os._exit(code)


# backlog #861: a CEILING, reached only when the start fails. 2 s was exceeded on a loaded CI runner; a child that has
# already EXITED ends the wait at once (it can never answer), so the ceiling costs time only while something holds
# the port and does not answer as this start.
AFTER_FORK_WAIT = 10.0


def child_exited(pid: int) -> bool:
    """True when our forked child `pid` has exited, and REAPS it (`waitpid` WNOHANG): its pid may then be reused, so
    the caller must never signal it again. False while it runs; True too when it is not our child to wait for."""
    try:
        done, _st = os.waitpid(pid, os.WNOHANG)
    except ChildProcessError:
        return True
    return done != 0


def after_fork(pid: int, token: str, *, sleep=time.sleep) -> int:
    """The parent's half of `start`. ⟳ r1 X3: `port_busy` was counted as success, so a racer that bound the port
    between the free-port check and the child's bind read as "serving", rc 0. Now the parent waits (bounded) for
    `/__whoami` to answer with ITS token and ITS child's pid; otherwise it says FAIL, reaps its own child, removes
    the record its child wrote — only one carrying ITS token (r2 Y4) — and returns 1; the racer is left alone.
    ⟳ r2 Y3/Y4: the parent writes NO record; the child does, after its bind (see `start`).
    `sleep` is the wait between two asks, bound to the real one (backlog #906, as in `reap_child`): `start` never
    passes it, and the self-test counts the turns the loop took instead of reading a clock."""
    own = {"pid": pid, "port": PORT, "token": token}
    deadline = time.monotonic() + AFTER_FORK_WAIT
    while True:
        nonce = fresh_nonce()
        if classify_listener(listener_identity(HOST, PORT, 0.5, nonce), own, ROOT, PORT, nonce) == "ours":
            print(f"serving {ROOT} on http://{HOST}:{PORT}  (pid {pid})")
            print(f"  one-click:  http://{HOST}:{PORT}/latest")
            print(f"  questions:  {QUESTIONS}")
            return 0
        if exited := child_exited(pid):       # backlog #861: a dead child never answers — stop waiting, never signal it
            break
        if time.monotonic() >= deadline:
            break
        sleep(0.1)
    held = port_busy(HOST, PORT)
    with interrupts_deferred():     # backlog #888 r1 X-H1: an unclaimed child is SIGKILLed and waited for, never left
        if not exited:
            reap_child(pid)
        left = forget_own(ROOT, PORT, pid, token)
    print(f"FAIL: forked pid {pid} but {HOST}:{PORT} never answered as it"
          + (" — ANOTHER program holds the port, and it was left alone" if held
             else f" — nothing is listening; the child's reason, if it gave one, is in {ROOT / SERVE_LOG}")
          + ". NOT RUNNING." + (f" ⚠ Its record was NOT removed: {left}." if left else ""))
    return 1


def reap_child(pid: int, *, kill=os.kill, waitpid=os.waitpid, sleep=time.sleep) -> None:
    """SIGTERM our own child and wait for it (bounded), SIGKILL if it will not go. Raises nothing of its own; ANY
    exception during the wait still ends the child — SIGKILL and a blocking wait — before it propagates (backlog
    #888 r2 X-L2: another handler's raise, or an explicit one; the SIGINT is deferred by both callers — `claim_child`
    inside `fork_claimed`'s deferral, `after_fork`'s failure tail inside its own, r1 X-H1). Safe to signal: the pid is
    our UNREAPED child, so no other process can hold it. Bounded: 2 s for the SIGTERM, then SIGKILL and its wait.
    `kill`, `waitpid` and `sleep` are its three system calls, bound to the real ones when the function is defined
    (backlog #888 Phase 6, the test seam): every caller passes `pid` only, and the self-test drives its logic on a
    model child (`_ModelChild`) instead of a real process, a fixed sleep and a swapped module-global `time`/`os`."""
    try:
        try:
            kill(pid, signal.SIGTERM)
        except OSError:
            pass
        for _ in range(40):
            try:
                done, _st = waitpid(pid, os.WNOHANG)
            except ChildProcessError:
                return
            if done:
                return
            sleep(0.05)
    except BaseException:
        # #863 r3: the exception may land after `waitpid` reaped the child but before `return` — then the pid is free
        # and may be reused. Ask first: 0 = still our unreaped child (safe to signal); the pid or ECHILD = reaped.
        try:
            unreaped = waitpid(pid, os.WNOHANG)[0] == 0
        except ChildProcessError:
            unreaped = False
        if unreaped:
            with contextlib.suppress(OSError, ChildProcessError):
                kill(pid, signal.SIGKILL)
                waitpid(pid, 0)
        raise
    try:
        kill(pid, signal.SIGKILL)
        waitpid(pid, 0)
    except (OSError, ChildProcessError):
        pass


# backlog #861: a CEILING on the poll below, reached only when a stop that was accepted does not complete. 2 s was
# exceeded on a loaded CI runner.
STOP_WAIT = 10.0


def _released(ident: dict) -> bool:
    """Bounded (STOP_WAIT): True once nothing holds PORT and this root's record is no longer `ident`."""
    deadline = time.monotonic() + STOP_WAIT
    while port_busy(HOST, PORT) or read_identity(ROOT, PORT) == ident:
        if time.monotonic() >= deadline:
            return False
        time.sleep(0.05)
    return True


def stop() -> int:
    """backlog #748: SEND NO SIGNAL. Read this root's record ONCE, POST a `/__stop` signed with its token for its
    pid (`request_stop`), and wait for the server to stop itself. Nothing on this path calls `os.kill` with a
    signal — so neither a reused pid (r4 Codex B3) nor a replayed answer (B2) can reach one, and the pid the
    record names can only be stopped by the process that holds its token."""
    ident = read_identity(ROOT, PORT)
    pid, path = (ident["pid"], pidfile_for(ROOT, PORT)) if ident else recorded_pid(ROOT, PORT)
    if not pid_alive(pid):
        forget(ROOT, PORT, pid)
        # Phase 6 (b): no record is "not running", exit 0, whatever holds the port. The holder is only REPORTED.
        note = ""
        if port_busy(HOST, PORT):
            note = (f" (this root has no record for port {PORT}, which is held by {port_holder(PORT)[0]}; "
                    "`--status` says more)")
        print("not running" + note)
        return 0
    assert pid is not None
    outcome = request_stop(HOST, PORT, ident, ROOT) if ident is not None else "no token"
    # ⟳ r1 XM1/CL3: a server that ACCEPTED the stop is committed to shutting down even when its answer was lost, so
    # "no answer" is waited for like an ack — and read as stopped only once the port is free AND the record gone.
    if outcome in ("acked", "no answer"):
        if _released(ident):
            print(f"stopped pid {pid}" + ("" if outcome == "acked" else
                                          " (its answer was lost, but it freed the port and removed its record)"))
            return 0
        if outcome == "acked":
            print(f"FAIL: pid {pid} accepted the signed stop but still holds port {PORT} (or its record) after "
                  f"{STOP_WAIT:.0f}s; its log is {ROOT / SERVE_LOG}. Re-run `--stop`.")
            return 1
    # NOT stopped. Nothing was signalled; the pidfile goes only with a dead pid (r1 X7). ⟳ r5 F1: say what
    # actually happened — a record that changed under us is a restart, and removal is reported from the disk.
    had = path.exists()
    forget(ROOT, PORT, pid)
    removed = had and not path.exists()
    now = read_identity(ROOT, PORT)
    if ident is not None and now is not None and now != ident:
        print(f"NOT STOPPED — the server restarted while `--stop` ran (its record moved from pid {pid} to pid "
              f"{now['pid']}), so the stop signed for pid {pid} was refused. Nothing was signalled. Re-run `--stop`.")
        return RC_NOT_OURS
    # The `kill` hint only when the OS names this pid as THE listener on the port: an unrelated process the
    # pidfile happens to name is never offered up for killing.
    kill = f" To free port {PORT} yourself, if it is yours to stop: `kill {pid}`." \
        if listening_pids(PORT) == {pid} else ""
    why = ("did not accept a stop signed with this root's token" if outcome == "refused"
           else f"gave NO ANSWER within {STOP_ASK_TIMEOUT:.0f}s to a stop signed with this root's token, and still "
                "holds the port or its record (if it is ours and merely slow, re-running `--stop` stops it)"
           if outcome == "no answer" else "has no token record for this port")
    print(f"NOT STOPPED — pid {pid} (`{pid_command(pid) or 'ps could not say what it is'}`) {why} — it may be an "
          f"explainer-serve started by code older than `{STOP}`, or another program — so it is NOT proven ours, "
          "and it was left alone. "
          + (f"Removed the pidfile {path} (that pid is gone)." if removed else f"Kept the pidfile {path}.") + kill)
    return RC_NOT_OURS


def status() -> int:
    running, (pid, _path) = port_busy(HOST, PORT), recorded_pid(ROOT, PORT)
    n = len(explainers(ROOT))
    verdict, answer, _pid = listener_verdict() if running else ("", None, None)
    shown = ("NO" if not running else "yes (ours)" if verdict == "ours"
             else f"yes — NOT this server: {not_ours_message(verdict, answer)}")
    print(f"listening : {shown} on http://{HOST}:{PORT}")
    print(f"pidfile   : {pid if pid else '(none)'}"
          + ("" if pid_alive(pid) or not pid else "  ⚠ stale — that pid is gone"))
    print(f"explainers: {n} in {ROOT}")
    print(f"questions : {QUESTIONS}" + ("" if QUESTIONS.exists() else "  (none yet)"))
    if running and verdict != "ours":
        return RC_NOT_OURS
    return 0 if running else 1


# ── self-test ────────────────────────────────────────────────────────────────────────────────────

def _copy_guard_cases(case) -> None:
    """Plan Task 2 (backlog #762): the serve copy's code lives in THIS file now. Behaviour 2 — a tree with no
    `regen-pages.py` serves `GET /`; behaviour 4 — the copy guard's flag (`_COPY_IN_SUITE`) and the fetcher
    guard's flag (`_IN_SUITE`) are two, so disarming either leaves the other refusing."""
    import http.client
    import tempfile as _tf
    import urllib.error
    import urllib.request

    def _no_runner_get_root():
        port = suite_port()
        with _tf.TemporaryDirectory() as td:
            t = pathlib.Path(td)
            sc, served = t / "scripts", t / "explainers"
            sc.mkdir()
            served.mkdir()
            for name in (SCRIPT_FILE.name, "ask_answerer.py", "page_chrome.py", "page_markup.py"):
                (sc / name).write_bytes((SCRIPTS / name).read_bytes())
            (served / "2026-01-01-topic-seed.html").write_text("<!doctype html><title>seed</title><h1>seed</h1>\n")
            env = {**os.environ, "EXPLAINER_SERVE_PORT": str(port), "EXPLAINER_SERVE_ROOT": str(served),
                   "EXPLAINER_SERVE_COPY": str(t / "copy" / "master"), "HOME": str(t / "home")}

            def run(*a):
                return subprocess.run([sys.executable, str(sc / SCRIPT_FILE.name), *a], capture_output=True,
                                      text=True, timeout=60, env={**env, **claim_env()}, cwd=t).returncode
            with suite_servers() as start:     # backlog #863: stopped on every exit, a raise included
                started = start(run, served, port)
                status, body = None, ""
                for _ in range(50):
                    try:
                        with urllib.request.build_opener(urllib.request.ProxyHandler({})).open(
                                f"http://127.0.0.1:{port}/", timeout=10) as r:
                            status, body = r.status, r.read().decode("utf-8", "replace")
                        break
                    except urllib.error.HTTPError as e:
                        status = e.code
                        break
                    except (urllib.error.URLError, OSError, http.client.HTTPException):
                        time.sleep(0.1)
                return (started, (sc / "regen-pages.py").exists(), status, "2026-01-01-topic-seed.html" in body)
    case("⭐ plan Task 2 behaviour 2: a tree with NO regen-pages.py answers GET / with 200, listing its page — the "
         "server no longer loads the runner to serve a page",
         lambda: _no_runner_get_root() == (0, False, 200, True))

    def _flags_independent():
        import shutil
        flags = (globals()["_IN_SUITE"], globals()["_COPY_IN_SUITE"])
        real_root, real_state, real_td = globals()["ROOT"], dict(_STATE), _tf.tempdir
        out = []
        try:
            with _tf.TemporaryDirectory() as td:
                t = pathlib.Path(os.path.realpath(td))
                # (a) the COPY flag off, the server's on: a checkout REALLY outside the suite's temp dir — made
                # beside it, with the suite's `fixture-tmp-*` dir still current, so only `_suite_owns`'s
                # containment clause can refuse it (Task 2 r1, Claude NIT 3) — gets NO fetcher; one inside it does
                # (the control: a guard that refused everything is not this one). Inside first, then outside.
                globals()["_IN_SUITE"], globals()["_COPY_IN_SUITE"] = True, False
                far = pathlib.Path(os.path.realpath(_tf.mkdtemp(prefix="explainer-762-outside-",
                                                                dir=os.path.dirname(real_td))))
                try:
                    for co in (t / "co", far / "co"):
                        subprocess.run(["git", "init", "--quiet", str(co)], check=True, timeout=30)
                        root = co / "docs" / "explainers"
                        root.mkdir(parents=True)
                        globals()["ROOT"] = root
                        _STATE.clear()
                        setup, fetcher = serve_state()
                        out.append((setup.mode, fetcher is not None))
                finally:
                    shutil.rmtree(far, ignore_errors=True)
                # (b) the server's flag off, the COPY flag on: `_suite_may_write` refuses a path outside, admits one
                # inside; (c) and `refresh_serve_copy` refuses an outside repo before any git runs (r1 Codex F4).
                globals()["_IN_SUITE"], globals()["_COPY_IN_SUITE"] = False, True
                outside = pathlib.Path(os.path.dirname(real_td)) / "not-the-suites-762"

                def guard(p):
                    try:
                        _suite_may_write(p, "the probe")
                        return "admitted"
                    except CannotRun as exc:
                        return "outside the suite's temp dir" in str(exc)
                out.append((guard(outside), guard(t / "inside")))
                calls: list = []

                def no_git(args, cwd, timeout=None):
                    calls.append(args[:2])
                    return 1, "must not run"
                try:
                    refresh_serve_copy(outside, t / "never" / "master", git=no_git)
                    out.append("fetched")
                except CannotRun as exc:
                    out.append(("outside the suite's temp dir" in str(exc), calls, os.path.lexists(t / "never")))
            return out
        finally:
            globals()["_IN_SUITE"], globals()["_COPY_IN_SUITE"] = flags
            _tf.tempdir = real_td
            globals()["ROOT"] = real_root
            _STATE.clear()
            _STATE.update(real_state)
    case("⛔ plan Task 2 behaviour 4: one flag does not disarm both guards — copy flag off: no fetcher outside the "
         "suite's dir (one inside); server flag off: _suite_may_write and refresh_serve_copy still refuse outside",
         lambda: _flags_independent() == [("main", True), ("main", False), (True, "admitted"), (True, [], False)])


def _module_with(module, **stand_ins):
    """A copy of `module`'s names with `stand_ins` in place of some, for a case to put in this file's globals."""
    import types
    return types.SimpleNamespace(**{**vars(module), **stand_ins})


# backlog #861: a red case that printed only `[FAIL]` could not say WHICH element flipped. This one raises with the value
# it got, which the runner's `except` arm prints after the name (`: got ... want no exception`).
def _equal_or_say(value, expected):
    if value != expected:
        raise AssertionError(f"got {value!r}, want {expected!r}")
    return True


# backlog #906: a case whose name states a bound compares the bound each wait was ASKED for, never the time it took.
def _told_popen(ready, allowed):
    """A Popen that records in `allowed` each wait it was asked for, and starts its first one only once the file `ready`
    holds something (the child is ready by its own word). `ready` None: it starts at once."""
    class _Told(subprocess.Popen):
        inside = False                          # `communicate` calls `wait` itself: only ours are recorded

        def _tell(self, name, timeout, call):
            if self.inside:
                return call(timeout=timeout)
            if ready is not None and not allowed:
                ceiling = time.monotonic() + 15
                while not (ready.exists() and ready.read_text()) and time.monotonic() < ceiling:
                    time.sleep(0.02)
            allowed.append((name, timeout))
            try:
                self.inside = True
                return call(timeout=timeout)
            finally:
                self.inside = False

        def communicate(self, input=None, timeout=None):
            return self._tell("communicate", timeout, super().communicate)

        def wait(self, timeout=None):
            return self._tell("wait", timeout, super().wait)
    return _Told


# backlog #861: wait for what a case is waiting FOR, under a ceiling reached only on failure. A count of short
# sleeps (40 x 0.05 s) was a 2 s bound; a loaded CI runner exceeded it.
def _wait_until(cond, ceiling=15.0):
    deadline = time.monotonic() + ceiling
    while not cond() and time.monotonic() < deadline:
        time.sleep(0.05)


def _told_socket(allowed, connections):
    """This file's `socket`, whose `create_connection` records in `allowed` each time limit its connection is given."""
    class _Told(socket.socket):
        def settimeout(self, value):
            allowed.append(value)
            super().settimeout(value)

    def _connect(address, timeout=None):
        connections.append(address)
        s = _Told(socket.AF_INET, socket.SOCK_STREAM)
        s.settimeout(timeout)
        s.connect(address)
        return s
    return _module_with(socket, create_connection=_connect)


def _within(allowed, timeout):
    """The first limit is `timeout`, and no later one is longer, or none."""
    return allowed[:1] == [timeout] and all(a is not None and 0 < a <= timeout for a in allowed)


def _copy_mechanism_cases(case) -> None:
    """Plan Task 2 (backlog #762): the cases the moved code's mutations name, in the suite of the file that code now
    lives in (a manifest entry runs its own script's suite). A case keeps `regen-pages.py`'s name where it asserts
    the same thing through the moved function itself; the runner keeps its own cases, which reach the code
    through its bindings. Real git in temp repositories only — `origin` is a bare repo on disk."""
    import shutil
    import tempfile as _tf
    G = ["git", "-c", "user.name=t", "-c", "user.email=t@example.invalid", "-c", "init.defaultBranch=master",
         "-c", "advice.detachedHead=false"]

    def sh(cwd, *a):
        r = subprocess.run([*G, *a], cwd=cwd, capture_output=True, text=True, timeout=30)
        if r.returncode:
            raise RuntimeError(f"fixture git {a} failed: {r.stderr.strip()[:200]}")
        return r.stdout.strip()

    _W: dict = {}

    def world():
        """One small world, made on first use inside the suite's temp dir: `origin` (bare) at v2, `seed` (the
        pusher) with v1 and v2, and `main` — the main checkout — cloned at v1, so a fetch in it moves something."""
        if not _W:
            t = pathlib.Path(os.path.realpath(_tf.mkdtemp(prefix="copy-mech-")))
            origin, seed, main = t / "origin.git", t / "seed", t / "main"
            sh(t, "init", "--quiet", "--bare", str(origin))
            sh(t, "clone", "--quiet", str(origin), str(seed))

            def publish(text, msg):
                (seed / "page.txt").write_text(text)
                sh(seed, "add", "-A")
                sh(seed, "commit", "--quiet", "-m", msg)
                sh(seed, "push","--quiet", "origin", "HEAD:master")
                return sh(seed, "rev-parse", "HEAD")
            v1 = publish("v1\n", "v1")
            sh(t, "clone", "--quiet", str(origin), str(main))
            v2 = publish("v2\n", "v2")
            _W.update(t=t, seed=seed, main=main, v1=v1, v2=v2)
        return _W

    def outcome(fn):
        """("ok", value), ("CANNOT RUN", why), or ("CRASHED", what): a mutant that makes the code RAISE something
        else reddens the case reading it, by name."""
        try:
            return ("ok", fn())
        except CannotRun as exc:
            return ("CANNOT RUN", str(exc))
        except Exception as exc:
            return ("CRASHED", f"{type(exc).__name__}: {exc}")

    _SHA_A = "ab" * 20

    def fake_git(*, fetch_rc=0, fetch_err="fatal: unable to access origin", sha=_SHA_A):
        calls: list = []

        def g(args, cwd, timeout=0):
            calls.append(" ".join(args[:2]))
            if args[0] == "fetch":
                return fetch_rc, "" if fetch_rc == 0 else fetch_err
            if args[:2] == ["rev-parse", "--verify"]:
                return (0, sha) if sha else (1, "")
            return 0, ""
        g.calls = calls
        return g

    def _fetch(g):
        return outcome(lambda: fetch_master(world()["t"] / "fm-main", g))

    def _failed_fetch():
        g = fake_git(fetch_rc=128)
        got = _fetch(g)
        return (got[0], "git fetch origin master" in str(got[1]), g.calls[-1:], _fetch(fake_git()))
    case("⛔ a failed fetch is CANNOT RUN, and nothing after it runs (no stale-tree fallback)",
         lambda: _failed_fetch() == ("CANNOT RUN", True, ["fetch --quiet"], ("ok", _SHA_A)))

    def _unresolved():
        return [(o[0], "does not resolve" in str(o[1])) for o in (_fetch(fake_git(sha="")),
                                                                  _fetch(fake_git(sha="not-a-sha")))]
    case("⛔ origin/master that does not resolve is CANNOT RUN, before any clone",
         lambda: _unresolved() == [("CANNOT RUN", True)] * 2)

    _lock = ("/a/very/long/path/that/is/well/past/one/hundred/and/sixty/characters/" * 3
             + ".git/refs/remotes/origin/master.lock")

    def _lock_named():
        got = _fetch(fake_git(fetch_rc=128, fetch_err=f"error: cannot lock ref: Unable to create '{_lock}': "
                                                       "File exists."))
        return got[0], f"rm '{_lock}'" in str(got[1]), "rm '" in str(_fetch(fake_git(fetch_rc=128))[1])
    case("⭐ review r1 C5: a lock left by a killed git is named IN FULL, with the rm that clears it",
         lambda: _lock_named() == ("CANNOT RUN", True, False))

    def _env_of(**extra):
        saved = dict(os.environ)
        os.environ.update(extra)
        try:
            return _env()
        finally:
            os.environ.clear()
            os.environ.update(saved)
    case("an inherited GIT_DIR / GIT_WORK_TREE is DROPPED for git and the generators; config vars pass",
         lambda: (lambda e: ("GIT_DIR" in e, "GIT_WORK_TREE" in e, e.get("GIT_CONFIG_NOSYSTEM")))(
             _env_of(GIT_DIR="/elsewhere/.git", GIT_WORK_TREE="/elsewhere", GIT_CONFIG_NOSYSTEM="1"))
         == (False, False, "1"))
    case("⛔ review r3 R3-F2: an INHERITED REGEN_MAIN_CHECKOUT is dropped by _env, so it reaches neither git nor a "
         "generator; a variable beside it passes",
         lambda: (lambda e: (MAIN_CHECKOUT_ENV in e, e.get("REGEN_PAGES_NEIGHBOUR")))(
             _env_of(**{MAIN_CHECKOUT_ENV: "/an/inherited/wrong/checkout", "REGEN_PAGES_NEIGHBOUR": "kept"}))
         == (False, "kept"))

    def _lock_held():
        m = world()["t"] / "lock-main"

        def try_lock(wait):
            with tree_lock(m, wait=wait):
                return "entered"
        with tree_lock(m, wait=5):
            held = outcome(lambda: try_lock(0.3))
        return (held[0], "held" in str(held[1]), f"lsof {m / LOCK_REL}" in str(held[1]),
                outcome(lambda: try_lock(0.3)))
    case("⛔ a second rebuild while the first holds the lock waits, then says CANNOT RUN, naming `lsof`",
         lambda: _lock_held() == ("CANNOT RUN", True, True, ("ok", "entered")))

    # A shard is a whole suite: it makes its own such folder, inside that of the suite which started it.
    case("backlog #1146: the suite's temp folder is in a folder whose name holds a space, and its children get the same one",
         lambda: (" " in os.path.basename(os.path.dirname(_tf.gettempdir())), subprocess.run(
             [sys.executable, "-c", "import tempfile; print(tempfile.gettempdir())"],
             capture_output=True, text=True, timeout=60).stdout)
         == (True, _tf.gettempdir() + "\n"))

    # ⛔ review r3 R3-F3: a stop signal arriving mid-git (a SIGALRM whose handler raises, as the runner's
    # `_on_signal` raises SystemExit) takes the timeout's path. A fake `git` on PATH stands in for a fetch; the
    # signal is sent only once it says it is ready. The grace and drain set are THIS module's: `_stop_git` reads
    # them here. ⛔ Each case gives its own `grace`: a git that cleans up gets a LONG one, spent only when the case
    # fails, since a short one races the trap on a busy machine; a git that ignores SIGTERM always spends it all, so
    # it gets a short one. No case reads a clock: each asserts what is alive when `_git` returns, and the bound each
    # wait on git was given (backlog #906). The fake git runs in the world's folder and names its files there by name
    # alone: in a shell line, a whole path that holds a space is cut at it (backlog #1146).
    class _Stop(BaseException):
        pass

    def _stopped_git(script, grace):
        t = world()["t"]
        fbin, ready = t / "fakegit-bin", t / "fakegit-ready"
        fbin.mkdir(exist_ok=True)
        ready.unlink(missing_ok=True)
        (fbin / "git").write_text("#!/bin/bash\n" + script.replace("READY", f"echo > {ready.name}"))
        (fbin / "git").chmod(0o755)

        def send_when_ready():
            deadline = time.monotonic() + 30
            while not (ready.exists() and waits) and time.monotonic() < deadline:
                time.sleep(0.02)
            if not ready.exists():
                waits.append(("the fake git was not ready in time", 30))
            os.kill(os.getpid(), signal.SIGALRM)
        saved_path, saved_alrm = os.environ.get("PATH", ""), signal.getsignal(signal.SIGALRM)
        saved_k, waits = {k: globals()[k] for k in ("GIT_GRACE", "GIT_DRAIN", "subprocess")}, []
        os.environ["PATH"] = f"{fbin}{os.pathsep}{saved_path}"
        globals().update(GIT_GRACE=grace, GIT_DRAIN=0.4, subprocess=_module_with(subprocess, Popen=_told_popen(None, waits)))

        def _raise(_s, _f):
            raise _Stop()
        signal.signal(signal.SIGALRM, _raise)
        sender = threading.Thread(target=send_when_ready, daemon=True)
        try:
            sender.start()
            try:
                _git(["fetch"], t, 60)
                got = "returned"
            except _Stop:
                got = "re-raised"
            sender.join(5)
        finally:
            signal.signal(signal.SIGALRM, saved_alrm)
            os.environ["PATH"] = saved_path
            globals().update(saved_k)
        return got, waits

    def _stop_term():
        mark = world()["t"] / "fakegit-cleaned"
        mark.unlink(missing_ok=True)
        got = _stopped_git(f"trap 'echo cleaned > {mark.name}; exit 143' TERM\nREADY\nwhile :; do sleep 0.05; done\n", 30)
        return *got, mark.read_text().strip() if mark.exists() else "MISSING"
    case("⛔ review r3 R3-F3: a stop signal mid-git sends git SIGTERM FIRST — its own clean-up (the lock removal) "
         "runs — and the signal is still re-raised",
         lambda: _equal_or_say(_stop_term(), ("re-raised", [("communicate", 60), ("communicate", 30)], "cleaned")))

    def _stop_kill():
        pids = world()["t"] / "fakegit-pids"       # git's own pid, then its child's, which holds git's pipes for 15 s
        got = _stopped_git(f"trap '' TERM\nsleep 15 &\necho $$ $! > {pids.name}\nREADY\nwhile :; do sleep 0.05; done\n",
                           0.5)
        git, holder = (int(n) for n in pids.read_text().split())
        alive = pid_alive(git), pid_alive(holder)
        for pid in (p for p, up in zip((git, holder), alive) if up):
            with contextlib.suppress(OSError):
                os.kill(pid, signal.SIGKILL)
        return *got, alive
    case("⛔ review r3 R3-F3: ...and a git that IGNORES SIGTERM is SIGKILLed, then its pipes — still held by a "
         "child of git — are drained for a BOUNDED time, not until that child exits",
         lambda: _equal_or_say(_stop_kill(), ("re-raised", [("communicate", 60), ("communicate", 0.5), ("communicate", 0.4),
                                                            ("wait", 0.4)], (False, True))))

    def _moves_to_given():
        w = world()
        copy = w["t"] / "mv" / "master"
        out, calls = [], []

        def rec_git(args, cwd, timeout=GIT_TIMEOUT):     # the git GIVEN is the one used: it records, then delegates
            calls.append(args[0] if args[0] != "-c" else args[2])
            return _git(args, cwd, timeout)
        for sha, g in ((w["v1"], _git), (w["v2"], rec_git)):   # cloned when absent, then MOVED when present
            got = outcome(lambda: move_serve_copy(w["seed"], sha, copy, git=g))
            out.append((got[0], (copy / ".git").is_dir() and sh(copy, "rev-parse", "HEAD") == sha,
                        (copy / "page.txt").read_text() if (copy / "page.txt").exists() else None))
        return out, calls
    case("⭐ #627: move_serve_copy MOVES the serve copy to the master it is given — cloned when absent, moved when "
         "present — and reads it back, through the git it is given",
         lambda: _moves_to_given() == ([("ok", True, "v1\n"), ("ok", True, "v2\n")],
                                       ["rev-parse", "checkout", "rev-parse", "status"]))

    def _old_to_current():
        w = world()
        copy = w["t"] / "oc" / "master"
        move_serve_copy(w["main"], w["v1"], copy)
        at_v1 = (sh(copy, "rev-parse", "HEAD") == w["v1"], (copy / "page.txt").read_text())
        got = outcome(lambda: refresh_serve_copy(w["main"], copy, wait=5))
        return (at_v1, got == ("ok", w["v2"]), sh(copy, "rev-parse", "HEAD") == w["v2"],
                (copy / "page.txt").read_text(), sh(w["main"], "rev-parse", "HEAD") == w["v1"])
    case("⭐ #627: the server's fetch moves the copy from an OLD master to the current one — and only the copy",
         lambda: _old_to_current() == ((True, "v1\n"), True, True, "v2\n", True))

    def _refused(repo, dest, needles):
        calls: list = []

        def no_git(args, cwd, timeout=None):     # a recording git that refuses: even a mutant cannot reach it
            calls.append(args[:2])
            return 1, "must not run"
        got = outcome(lambda: refresh_serve_copy(repo, dest, git=no_git))
        return (got[0], any(n in str(got[1]) for n in needles), calls, os.path.lexists(dest.parent))
    case("⛔ #627: the server's fetch refuses this repository inside the suite (it never fetches the real one)",
         lambda: _refused(REPO, world()["t"] / "k" / "master", ("never fetches",)) == ("CANNOT RUN", True, [], False))
    # Two outsiders: one beside the suite's temp dir (never a repository, so only the whitelist refuses it), and
    # REPO's own parent, which is this repository in a checkout but in NONE in the harness's staged copy.
    for i, (outsider, needles) in enumerate((
            (lambda: pathlib.Path(os.path.dirname(_tf.gettempdir())) / "not-the-suites-627",
             ("outside the suite's temp dir",)),
            (lambda: REPO.parent, ("outside the suite's temp dir", "never fetches")))):
        case(f"⛔ #627 r1: the server's fetch refuses a repo OUTSIDE the suite's own temp dir, in git or not ({i})",
             lambda o=outsider, n=needles, i=i: _refused(o(), world()["t"] / f"serve-out-{i}" / "master", n)
             == ("CANNOT RUN", True, [], False))

    def _every_writer():
        w = world()
        dest = pathlib.Path(os.path.dirname(_tf.gettempdir())) / f"not-the-suites-762-dest-{os.getpid()}"
        try:
            got = {
                "refresh_serve_copy": outcome(lambda: refresh_serve_copy(w["main"], dest / "rsc" / "master", wait=5)),
                "move_serve_copy": outcome(lambda: move_serve_copy(w["main"], w["v1"], dest / "msc" / "master")),
                "tree_lock": outcome(lambda: tree_lock(dest / "tl", wait=1).__enter__()),
                "fetch_master": outcome(lambda: fetch_master(dest / "fm")),
            }
            refused = {k: (v[0], "outside the suite's temp dir" in str(v[1])) for k, v in got.items()}
            # the CONTROL: a writer handed the suite's OWN path runs — a guard refusing everything is not this one
            return refused, os.path.lexists(dest), outcome(lambda: fetch_master(w["main"]))[0]
        finally:
            shutil.rmtree(dest, ignore_errors=True)
    case("⭐ #627 r2 (Codex M2): EVERY writer refuses a destination outside the suite's temp dir, and none is made",
         lambda: _every_writer() == ({k: ("CANNOT RUN", True) for k in ("refresh_serve_copy", "move_serve_copy",
                                                                       "tree_lock", "fetch_master")}, False, "ok"))

    def _default_copy():
        w = world()
        env_copy = w["t"] / "scp" / "master"
        saved = os.environ.get(SERVE_COPY_ENV)
        try:
            os.environ.pop(SERVE_COPY_ENV, None)
            default = serve_copy_path()
            os.environ[SERVE_COPY_ENV] = str(env_copy)
            named = serve_copy_path()
            moved = outcome(lambda: refresh_serve_copy(w["main"], wait=5))
        finally:
            if saved is None:
                os.environ.pop(SERVE_COPY_ENV, None)
            else:
                os.environ[SERVE_COPY_ENV] = saved
        return (default == pathlib.Path.home() / ".cache" / "explainer-serve" / "master", named == env_copy,
                moved[0], (env_copy / ".git").is_dir() and sh(env_copy, "rev-parse", "HEAD") == moved[1])
    case("#627 r2 (Codex M2): serve_copy_path is the env's path, else ~/.cache/explainer-serve/master; copy=None "
         "moves exactly that copy",
         lambda: _default_copy() == (True, True, "ok", True))


def _serve_copy_cases(case) -> None:
    """backlog #627's cases: which copy a page is served from, the footer naming it, the yellow bar, the fetch's
    rate limit and bound, and a failed fetch SAID. Real git, in temp repositories only — `origin` is a bare repo
    on disk, so no network is reached and no port is bound. Every rule is asserted at two distinct inputs."""
    import tempfile as _tf
    G = ["git", "-c", "user.name=t", "-c", "user.email=t@example.invalid", "-c", "init.defaultBranch=master",
         "-c", "advice.detachedHead=false"]

    def git(cwd, *a):
        r = subprocess.run([*G, *a], cwd=cwd, capture_output=True, text=True, timeout=30)
        if r.returncode:
            raise RuntimeError(f"fixture git {a} failed: {r.stderr.strip()[:200]}")
        return r.stdout.strip()

    def _real_fetch_refused():
        calls = []                     # a recording git that refuses: even a mutant cannot reach the real repo

        def no_real_git(args, cwd, timeout=None):
            calls.append(args[:2])
            return 1, "must not run"
        try:
            refresh_serve_copy(REPO, git=no_real_git)
        except CannotRun as exc:
            return "never fetches" in str(exc) and calls == []
        return False
    case("⛔ #627: inside the suite the server's fetch REFUSES the real repository (no case fetches into it)",
         _real_fetch_refused)


    # ── choose_source: the rule, each outcome against an ADJACENT input that must not give it ──
    case("#627 choose_source: a page master does not have is the working tree's",
         lambda: (choose_source(b"L", b"L", None), choose_source(b"L", b"L", b"L")) == ("local", "master"))
    case("#627 choose_source: no local file, or one equal to master's, is master's page",
         lambda: (choose_source(None, None, b"M"), choose_source(b"M", b"B", b"M"), choose_source(b"X", b"B", b"M"))
         == ("master", "master", "master+bar"))
    case("#627 choose_source: an UNEDITED page (local == base) in a checkout behind master is master's, no bar",
         lambda: (choose_source(b"B", b"B", b"M"), choose_source(b"E", b"B", b"M")) == ("master", "master+bar"))
    case("#627 choose_source: an edit is overlaid ONLY when its base equals master's copy",
         lambda: (choose_source(b"E", b"M", b"M"), choose_source(b"E", b"B", b"M")) == ("overlay", "master+bar"))

    # ── source_label: each source named, distinctly ──
    _S, _H = "a" * 40, "b" * 40
    case("#627 source_label: master, overlay, preview and an unmerged page each name their source",
         lambda: [source_label(k, _S, _H) for k in ("master", "overlay", "preview", "local")]
         == [f"master @ {_S[:12]}", f"local edits on {_S[:12]}", PREVIEW_LABEL,
             f"local edits on {_H[:12]} — not on master"])
    case("#627 source_label: a note (a failed fetch) is appended, never dropped",
         lambda: (source_label("master", _S, _H, note="⚠ X"), source_label("master", _S, _H))
         == (f"master @ {_S[:12]} · ⚠ X", f"master @ {_S[:12]}"))
    _S2, _H2 = "c" * 40, "d" * 40
    case("#627 source_label: OTHER shas are the ones named; `standing` turns an unmerged page into a generated one",
         lambda: (source_label("overlay", _S2, _H2), source_label("asked-local", _S2, _H2),
                  source_label("local", _S2, _H2, standing=True), source_label("local", _S2, _H2, standing=False))
         == (f"local edits on {_S2[:12]}",
             f"local edits on {_H2[:12]} — NOT master's page (its base is not master's copy)",
             "generated from origin/master — its build commit is in the page's bar",
             f"local edits on {_H2[:12]} — not on master"))

    def _copy_heads():
        with _tf.TemporaryDirectory() as td:
            t = pathlib.Path(td)
            (t / "detached" / ".git").mkdir(parents=True)
            (t / "detached" / ".git" / "HEAD").write_text(_S2 + "\n")
            (t / "on-branch" / ".git").mkdir(parents=True)
            (t / "on-branch" / ".git" / "HEAD").write_text("ref: refs/heads/master\n")
            return [copy_head(t / d) for d in ("detached", "on-branch", "absent")]
    case("#627 copy_head: a detached copy's sha; None for a copy on a branch, or no copy at all",
         lambda: _copy_heads() == [_S2, None, None])

    # ── CopyFetcher: at most one fetch per window, a bounded wait, a failure SAID ──
    def _rate():
        now, calls = [0.0], []
        f = CopyFetcher(lambda: calls.append(1) or "c" * 40, every=60, clock=lambda: now[0])
        out = [f.poke(5)]
        now[0] = 59.0
        out.append(f.poke(5))
        now[0] = 60.0
        out.append(f.poke(5))
        return out, len(calls)
    case("#627 fetcher: at most ONE fetch per minute — a second load inside the window fetches nothing",
         lambda: _rate() == ([True, False, True], 2))

    def _poked(wait, started_by_another):
        """A poke while its fetch is held: the fetch ends only after the poke came back. Each `join` is recorded and
        returns at once, so the bound read is the one the poke ASKED for. A wait of any other kind is seen by a real
        clock, since nothing names it beforehand: a poke takes milliseconds, so one of three tries inside 1 s is
        asked for, and a wait of 2 s misses all three."""
        gate, joins, real, in_time = threading.Event(), [], threading, False

        class _Told(threading.Thread):
            def join(self, timeout=None):
                joins.append(timeout)
        for _ in range(3):
            joins.clear()
            gate.clear()
            f = CopyFetcher(lambda: gate.wait(20) and "d" * 40, every=60)
            try:
                globals()["threading"] = _module_with(real, Thread=_Told)
                if started_by_another:
                    f.poke(0)
                t0 = time.monotonic()
                started = f.poke(wait)
                in_time = in_time or time.monotonic() - t0 < 1
            finally:
                globals()["threading"] = real
            held, said, failed = f.running(), "still running" in f.note(), f.failure()
            gate.set()
            threading.Thread.join(f.thread, 25)
            if in_time:
                break
        return started, list(joins), in_time, held, said, failed, f.sha == "d" * 40, f.note()
    case("#627 fetcher: a slow fetch never holds the page load past its bound, and still lands",
         lambda: _equal_or_say([_poked(0.2, False), _poked(3, False)],
                               [(True, [bound], True, True, True, "", True, "") for bound in (0.2, 3)]))

    def _fails():
        now, boom = [0.0], [True]

        def sync():
            if boom[0]:
                raise RuntimeError("remote unreachable")
            return "e" * 40
        f = CopyFetcher(sync, every=60, clock=lambda: now[0])
        f.poke(5)
        said = f.note()
        boom[0], now[0] = False, 61.0
        f.poke(5)
        return ("FAILED" in said and "remote unreachable" in said and "last copy" in said), f.note()
    case("#627 fetcher: a FAILED fetch is said on every page until a fetch succeeds",
         lambda: _fails() == (True, ""))

    # ── end to end, real git: a bare origin, a main checkout behind it, the serve copy ──
    def world(fn):
        with _tf.TemporaryDirectory() as td:
            t = pathlib.Path(os.path.realpath(td))
            origin, work, main = t / "origin.git", t / "work", t / "main"
            git(t, "init", "--quiet", "--bare", str(origin))
            git(t, "clone", "--quiet", str(origin), str(work))
            (work / "docs" / "explainers").mkdir(parents=True)
            (work / "docs" / "explainers" / "2026-01-01-topic-a.html").write_text("<p>A v1</p>")
            git(work, "add", "-A")
            git(work, "commit", "--quiet", "-m", "a v1")
            git(work, "push", "--quiet", "origin", "HEAD:master")
            git(t, "clone", "--quiet", str(origin), str(main))
            copy = t / "cache" / "master"
            root = main / "docs" / "explainers"

            def merge(name, text, msg):
                (work / "docs" / "explainers" / name).write_text(text)
                git(work, "add", "-A")
                git(work, "commit", "--quiet", "-m", msg)
                git(work, "push", "--quiet", "origin", "HEAD:master")
                return git(work, "rev-parse", "HEAD")

            def sync():
                return refresh_serve_copy(main, copy)
            return fn(t=t, origin=origin, work=work, main=main, root=root, copy=copy, merge=merge, sync=sync,
                      setup=lambda: source_setup(root, copy))

    def _merged_within_a_minute(merge, sync, setup, **_):
        now = [0.0]
        f = CopyFetcher(sync, every=FETCH_EVERY, clock=lambda: now[0])
        f.poke(30)
        sha = merge("2026-01-02-topic-b.html", "<p>B merged</p>", "b")
        now[0] = FETCH_EVERY - 1
        f.poke(30)
        before = served_page("/2026-01-02-topic-b.html", setup())
        now[0] = FETCH_EVERY
        f.poke(30)
        after = served_page("/2026-01-02-topic-b", setup())
        return (before is None, after is not None and after.body.decode() == "<p>B merged</p>",
                after is not None and after.label == f"master @ {sha[:12]}")
    case("⭐ #627 FAILS-IF: a page merged to origin/master is served from the next fetch, within a minute",
         lambda: world(lambda **w: _merged_within_a_minute(**w)) == (True, True, True))

    def _labels(root, main, merge, sync, setup, **_):
        sync()
        page = root / "2026-01-01-topic-a.html"
        clean = served_page("/2026-01-01-topic-a.html", setup())
        clean_text = clean.body.decode()           # read NOW: the copy moves below
        page.write_text("<p>A edited on master's base</p>")
        overlay = served_page("/2026-01-01-topic-a.html", setup())
        sha2 = merge("2026-01-01-topic-a.html", "<p>A v2</p>", "a v2")
        sync()                                        # master moves on; the edit's base is now behind
        barred = served_page("/2026-01-01-topic-a.html", setup())
        asked = served_page("/2026-01-01-topic-a.html", setup(), want_local=True)
        head = _git_line(["rev-parse", "HEAD"], main)
        return [(clean.kind, clean.label, clean_text),
                (overlay.kind, overlay.label, overlay.body.decode()),
                (barred.kind, barred.label, barred.body.decode(), barred.bar),
                (asked.kind, asked.body.decode(), asked.label.startswith(f"local edits on {head[:12]}"))], sha2

    def _labels_want(got):
        rows, sha2 = got
        return (rows[0][0] == "master" and rows[0][2] == "<p>A v1</p>" and rows[0][1].startswith("master @ ")
                and rows[1][0] == "overlay" and rows[1][1].startswith("local edits on ")
                and rows[1][2] == "<p>A edited on master's base</p>"
                and rows[2] == ("master+bar", f"master @ {sha2[:12]}", "<p>A v2</p>", True)
                and rows[3] == ("asked-local", "<p>A edited on master's base</p>", True))
    case("#627: unedited → master @ sha; edit on master's base → overlaid; base behind master → master's page + bar",
         lambda: _labels_want(world(lambda **w: _labels(**w))))

    def _bar_html(root, sync, setup, merge, **_):
        sync()
        (root / "2026-01-01-topic-a.html").write_text("<p>edit</p>")
        merge("2026-01-01-topic-a.html", "<p>A v2</p>", "a v2")
        sync()
        u = "/2026-01-01-topic-a.html"
        barred = page_body(served_page(u, setup())).decode()
        (root / "2026-01-01-topic-a.html").unlink()
        plain = page_body(served_page(u, setup())).decode()
        return ('id="ex-local-bar"' in barred and f"?{LOCAL_QUERY}" in barred,
                'id="ex-local-bar"' in plain, 'id="ex-source"' in barred and 'id="ex-source"' in plain)
    case("#627: the yellow bar (linking ?source=local) is on master's page ONLY over hidden local edits",
         lambda: world(lambda **w: _bar_html(**w)) == (True, False, True))

    def _every_page_footed(root, sync, setup, **_):
        sync()
        (root / "2026-01-03-brief-unmerged.html").write_text("<p>new</p>")
        # ⟳ plan Task 4: a page the REGISTERED runner generates — the suite's registration, never this checkout's.
        (root / "fixture-one.html").write_text("<p>generated</p>")
        (root / "x.css").write_text("p{}")
        out = []
        for u in ("/2026-01-01-topic-a.html", "/2026-01-03-brief-unmerged.html", "/fixture-one"):
            sp = served_page(u, setup())
            # 12-18 (r1 F6): the PROPERTY — one footer, in flow (never fixed/sticky), the page's last line.
            out.append(footer_in_flow_and_last(page_body(sp).decode()) == "" and sp.label.strip() != "")
        sp = served_page("/x.css", setup())
        out.append("ex-source" in page_body(sp).decode())
        labels = [served_page(u, setup()).label for u in ("/2026-01-03-brief-unmerged.html", "/fixture-one")]
        return (out, labels[0].startswith("local edits on ") and "not on master" in labels[0],
                labels[1].startswith("generated from origin/master"))
    case("⭐ #627 FAILS-IF: every served HTML page's footer names its source — master, unmerged, generated",
         lambda: world(lambda **w: _every_page_footed(**w)) == ([True, True, True, False], True, True))

    def _footer_nested():
        f = '<div id="ex-source">Source: x</div>'
        return [footer_in_flow_and_last(f"<html><body>{pre}{f}</body></html>") == ""
                for pre in ("<p>ok</p>", '<div style="position:fixed;bottom:0">tray', "<textarea>draft",
                            "<main><p>a</p></main><br>")]
    case("12-18 r2 (Codex M): the footer property refuses a footer opened INSIDE an unclosed element (a fixed div, "
         "a textarea) — only <html>/<body> may enclose it", lambda: _footer_nested() == [True, False, False, True])

    def _preview(t, main, root, copy, sync, **_):
        sync()
        wt = t / "wt"
        git(main, "worktree", "add", "--quiet", "--detach", str(wt))
        (wt / "docs" / "explainers" / "2026-01-01-topic-a.html").write_text("<p>agent draft</p>")
        pv = served_page("/2026-01-01-topic-a.html", source_setup(wt / "docs" / "explainers", copy))
        mn = served_page("/2026-01-01-topic-a.html", source_setup(root, copy))
        return (pv.kind, pv.label, pv.body.decode()), mn.kind
    case("#627: a server whose root is in a LINKED worktree serves it as is, labelled PREVIEW",
         lambda: world(lambda **w: _preview(**w)) == (("preview", PREVIEW_LABEL, "<p>agent draft</p>"), "master"))

    def _setup_names_its_copy(t, root, copy, sync, **_):
        sync()
        other = t / "elsewhere" / "master"
        a, b = source_setup(root, copy), source_setup(root, other)
        sa, sb = served_page("/2026-01-01-topic-a.html", a), served_page("/2026-01-01-topic-a.html", b)
        return (a.copy == copy, b.copy == other, sa.kind, sb.kind, "NO MASTER COPY" in sb.label)
    case("#627 source_setup: the copy it is given is the one served from — another path, never made, has no copy",
         lambda: world(lambda **w: _setup_names_its_copy(**w)) == (True, True, "master", "no-copy", True))

    def _failed_fetch_keeps_copy(origin, copy, sync, merge, setup, **_):
        first = sync()
        merge("2026-01-02-topic-b.html", "<p>B</p>", "b")
        origin.rename(origin.with_name("gone.git"))
        f = CopyFetcher(sync, every=60)
        f.poke(30)
        sp = served_page("/2026-01-01-topic-a.html", setup(), note=f.note())
        return (copy_head(copy) == first, "FAILED" in sp.label and sp.label.startswith(f"master @ {first[:12]}"),
                served_page("/2026-01-02-topic-b.html", setup()) is None)
    case("#627: a FAILED fetch serves the LAST copy and the footer says so",
         lambda: world(lambda **w: _failed_fetch_keeps_copy(**w)) == (True, True, True))

    def _no_fetcher_in_suite(root, t, **_):
        # ⟳ r1 (Codex 5, Claude F1): a WHITELIST. The same MAIN-mode checkout gets a fetcher while it is inside the
        # temp dir this suite's isolation block made, and NONE once that dir is not the suite's — the shape the real
        # repository has, and the staged copy in no git repository has too. Building a fetcher fetches nothing.
        real_root, real_state, real_td = globals()["ROOT"], dict(_STATE), _tf.tempdir
        out = []
        try:
            for td in (real_td, str(t)):                  # the suite's fixture-tmp-* dir; then a dir that is not
                _tf.tempdir = td
                globals()["ROOT"] = root
                _STATE.clear()
                setup, fetcher = serve_state()
                out.append((setup.mode, setup.checkout is not None, fetcher is not None))
            return out
        finally:
            _tf.tempdir = real_td
            globals()["ROOT"] = real_root
            _STATE.clear()
            _STATE.update(real_state)
    case("⛔ #627: inside the suite the server builds a fetcher ONLY for a checkout inside the suite's own temp dir",
         lambda: world(lambda **w: _no_fetcher_in_suite(**w)) == [("main", True, True), ("main", True, False)])

    def _no_copy_said(setup, **_):
        sp = served_page("/2026-01-01-topic-a.html", setup())
        return sp.kind, "NO MASTER COPY" in sp.label
    case("#627: before the first fetch lands, the working tree is served and the footer SAYS there is no copy",
         lambda: world(lambda **w: _no_copy_said(**w)) == ("no-copy", True))

    # ══ round 1 (docs/reviews/coordinator/627-serve-master-r1-coordinator.md): one block per finding ══

    # Codex 1, Claude F5-R2: master's bytes come from the copy's OBJECTS. A copy whose file is gone still serves
    # master's page; a copy whose objects cannot be read is SAID (no-copy), never "not on master".
    def _damaged_copy(root, copy, sync, merge, setup, **_):
        sync()
        merge("2026-01-02-topic-b.html", "<p>B</p>", "b")
        sync()
        (copy / "docs" / "explainers" / "2026-01-02-topic-b.html").unlink()
        file_gone = served_page("/2026-01-02-topic-b.html", setup())
        alt = copy / ".git" / "objects" / "info" / "alternates"
        alt.rename(alt.with_name("alternates.off"))
        said = []
        for clear in (False, True):          # the tree still cached (its BLOB unreadable); then the tree itself
            if clear:
                _TREE_CACHE.clear()
            a = served_page("/2026-01-01-topic-a.html", setup())
            said.append((a.kind, "cannot be READ" in a.label, "not on master" in a.label))
        return (file_gone.kind, file_gone.body.decode()), said, served_page("/2026-01-02-topic-b.html", setup())
    case("⭐ #627 r1 (Codex 1): a copy missing a FILE serves master's object; unreadable objects are SAID, never "
         "'not on master'",
         lambda: world(lambda **w: _damaged_copy(**w))
         == (("master", "<p>B</p>"), [("no-copy", True, False)] * 2, None))

    # Codex 2, Claude F2: the bytes are read ONCE, when decided — a page deleted after the decision is still sent
    # whole, and a page gone before it is a 404, never a crash.
    def _bytes_once(root, sync, setup, **_):
        sync()
        page = root / "2026-01-03-brief-unmerged.html"
        page.write_text("<p>U1</p>")
        sp = served_page("/2026-01-03-brief-unmerged.html", setup())
        page.unlink()
        return ("<p>U1</p>" in page_body(sp).decode(), sp.rev.startswith("l-"),
                served_page("/2026-01-03-brief-unmerged.html", setup()))
    case("#627 r1 (Codex 2): a page's bytes are read once, at the decision; a vanished page is missing, not a crash",
         lambda: world(lambda **w: _bytes_once(**w)) == (True, True, None))

    def _read_local_two():
        with _tf.TemporaryDirectory() as td:
            a, b = pathlib.Path(td) / "a.html", pathlib.Path(td) / "b.html"
            a.write_bytes(b"one")
            b.write_bytes(b"three")
            ra, rb = _read_local(a), _read_local(b)
            return (ra[0], ra[1].endswith(":3"), rb[0], rb[1].endswith(":5"), _read_local(pathlib.Path(td) / "c"))
    case("#627 r1 _read_local: each file's own bytes and size; None for a file that is not there",
         lambda: _read_local_two() == (b"one", True, b"three", True, None))

    # Codex 3: `/` and `/latest` list master's pages too.
    def _index_both(root, sync, merge, setup, **_):
        before = [n for n, _ in page_list(setup())[0]]
        merge("2026-02-01-topic-merged.html", "<p>M</p>", "m")
        sync()
        old = root / "2026-01-05-brief-local.html"
        old.write_text("<p>L</p>")
        os.utime(old, (1_000_000_000, 1_000_000_000))
        pages, label = page_list(setup())
        names = [n for n, _ in pages]
        return ("2026-02-01-topic-merged.html" in before, "2026-02-01-topic-merged.html" in names,
                "2026-01-05-brief-local.html" in names, latest_of(pages), label.startswith("master @ "))
    case("⭐ #627 r1 (Codex 3): the index and /latest hold master's pages — a merged page absent from the tree is listed",
         lambda: world(lambda **w: _index_both(**w)) == (False, True, True, "/2026-02-01-topic-merged.html", True))
    # Each input of the chooser and the index, VARIED at one call site apiece: the same root under master's copy,
    # a preview and a missing copy; a note and none; want_local on and off; an explicit page list and source line.
    def _varied(root, sync, merge, setup, **_):
        merge("2026-02-01-topic-merged.html", "<p>M</p>", "m")
        sync()
        s = setup()
        preview = SourceSetup("preview", s.root, s.checkout, s.prefix, s.copy)
        gone = SourceSetup("main", s.root, s.checkout, s.prefix, s.copy.parent / "no-such-copy")
        lists = [(sorted(n for n, _ in page_list(x)[0]), page_list(x)[1].split(" @ ")[0]) for x in (s, preview, gone)]
        u = "/2026-02-01-topic-merged.html"
        ds = [(d.served.kind if d.served else d.verdict, d.served is not None and "WARN-627" in d.served.label)
              for d in (decide(u, s, note="WARN-627", want_local=False), decide(u, preview, note="", want_local=True),
                        decide(u, gone, note="WARN-627", want_local=True),
                        decide("/2026-01-01-topic-a.html", s, want_local=True),
                        decide("/2026-01-01-topic-a.html", s, want_local=False))]
        ix = index_html(root, [("2026-03-03-topic-given.html", 1.0)], "SOURCE-627")
        bare = index_html(root, [], "")
        return lists, ds, ("2026-03-03-topic-given.html" in ix, "SOURCE-627" in ix, "SOURCE-627" in bare,
                           "2026-03-03-topic-given.html" in bare)
    case("#627 r1: page_list, decide and index_html each answer to EVERY input — setup, note, want_local, pages, "
         "source",
         lambda: world(lambda **w: _varied(**w))
         == ([(["2026-01-01-topic-a.html", "2026-02-01-topic-merged.html"], "master"),
              (["2026-01-01-topic-a.html"], PREVIEW_LABEL),
              (["2026-01-01-topic-a.html"], "the working tree only — master's copy UNAVAILABLE")],
             [("master", True), ("missing", False), ("missing", False), ("asked-local", False), ("master", False)],
             (True, True, False, False)))
    case("#627 r1 latest_of: the newest DATED page, never a standing one; None when there is none",
         lambda: (latest_of([("dashboard.html", 9.0), ("2026-01-02-x.html", 5.0), ("2026-01-09-y.html", 1.0)]),
                  latest_of([("dashboard.html", 9.0)])) == ("/2026-01-02-x.html", None))

    # Codex 4: a working-tree symlink (refused locally) no longer hides master's regular page.
    def _local_link(t, root, sync, setup, **_):
        sync()
        (t / "outside.html").write_text("<p>outside</p>")
        a = root / "2026-01-01-topic-a.html"
        a.unlink()
        a.symlink_to(t / "outside.html")
        (root / "2026-01-04-brief-x.html").symlink_to(t / "outside.html")
        da, dn = decide("/2026-01-01-topic-a.html", setup()), decide("/2026-01-04-brief-x.html", setup())
        # `served` may be None (a mutant that refuses before master): a VALUE, never an AttributeError, so the case
        # fails by its own name and `check-plan-code` can attribute the kill to it (#627 CI attribution fix).
        return ((da.verdict, da.served.kind if da.served else None, da.served.body.decode() if da.served else None),
                (dn.verdict, dn.served))
    case("⭐ #627 r1 (Codex 4): a local LINK over a page master has serves master's; one master lacks stays refused",
         lambda: world(lambda **w: _local_link(**w)) == (("serve", "master", "<p>A v1</p>"), ("refused", None)))

    # r2 Codex M1 — the CLASS, not the escaping instance: EVERY verdict the working tree produces loses to master's
    # regular page — a symlink to the retired page, a HARD link to it, an escaping link. Only the retired NAME the
    # url asks for is policy, decided before master; and a retired link master lacks stays retired.
    def _local_retired(root, sync, setup, merge, **_):
        merge("work-lines.html", "<p>work-lines on master</p>", "a retired page master still holds")
        sync()
        (root / "work-lines.html").write_text("<p>stale work-lines</p>")
        a = root / "2026-01-01-topic-a.html"
        a.unlink()
        a.symlink_to("work-lines.html")
        (root / "2026-01-04-brief-y.html").symlink_to("work-lines.html")
        verdicts = []
        for u in ("/2026-01-01-topic-a.html", "/2026-01-04-brief-y.html", "/work-lines.html", "/WORK-LINES"):
            d = decide(u, setup())
            verdicts.append((d.verdict, d.served.kind if d.served else d.info,
                             d.served.body.decode() if d.served else None))
        a.unlink()
        os.link(root / "work-lines.html", a)                   # a HARD link: no symlink chain to walk
        d = decide("/2026-01-01-topic-a.html", setup())
        verdicts.append((d.verdict, d.served.kind if d.served else d.info, d.served.body.decode() if d.served else None))
        return verdicts
    case("⭐ #627 r2 (Codex M1): a local symlink or HARD link to the retired page loses to master's page; the retired "
         "NAME and a link master lacks still redirect",
         lambda: world(lambda **w: _local_retired(**w))
         # the 3rd and 4th: the retired NAME redirects though master holds a regular `work-lines.html`
         == [("serve", "master", "<p>A v1</p>"), ("retired", "/work-lines-archive", None),
             ("retired", "/work-lines-archive", None), ("retired", "/work-lines-archive", None),
             ("serve", "master", "<p>A v1</p>")])

    # Claude F3 + F5: a COMMITTED local edit is not master's page — it gets the bar, and each label says what it is.
    def _committed(root, main, work, sync, setup, merge, **_):
        sync()
        u = "/2026-01-01-topic-a.html"
        (root / "2026-01-01-topic-a.html").write_text("<p>A committed</p>")
        (root / "2026-01-06-brief-mine.html").write_text("<p>mine</p>")
        git(main, "add", "-A")
        git(main, "commit", "--quiet", "-m", "local")
        sp, asked = served_page(u, setup()), served_page(u, setup(), want_local=True)
        mine = served_page("/2026-01-06-brief-mine.html", setup()).label
        (work / "docs" / "explainers" / "2026-01-01-topic-a.html").unlink()
        merge("2026-01-07-topic-c.html", "<p>C</p>", "delete a")
        sync()
        git(main, "reset", "--quiet", "--hard", "HEAD~1")   # topic-a unedited again; master has deleted it
        gone = served_page(u, setup()).label
        return ((sp.kind, sp.bar, asked.body.decode()), mine.startswith("committed on "),
                "DELETED on master" in gone)
    case("⭐ #627 r1 (Claude F3, F5): a committed edit is barred, not hidden; 'committed' and 'deleted on master' said",
         lambda: world(lambda **w: _committed(**w)) == (("master+bar", True, "<p>A committed</p>"), True, True))
    case("#627 r1 choose_source: the merge-base ancestor stands in for base ONLY when known",
         lambda: (choose_source(b"E", b"E", b"M", b"M", ancestor_known=True),
                  choose_source(b"E", b"E", b"M", b"E", ancestor_known=True),
                  choose_source(b"E", b"E", b"M", b"M", ancestor_known=False))
         == ("master+bar", "master", "master"))

    _S3, _H3 = "e" * 40, "f" * 40
    case("#627 r1 source_label: each `why` names what the working tree's copy IS, at two shas",
         lambda: [source_label("asked-local", s, h, why=w) for s, h in ((_S3, _H3), (_H3, _S3))
                  for w in ("same", "behind", "overlay")]
         + [source_label("local", _S3, _H3, why=w) for w in ("deleted", "committed")]
         == [f"the working tree on {_H3[:12]} — the same bytes as master @ {_S3[:12]}",
             f"the working tree on {_H3[:12]} — unedited, but master @ {_S3[:12]} has moved on",
             f"local edits on {_S3[:12]}",
             f"the working tree on {_S3[:12]} — the same bytes as master @ {_H3[:12]}",
             f"the working tree on {_S3[:12]} — unedited, but master @ {_H3[:12]} has moved on",
             f"local edits on {_H3[:12]}",
             f"the working tree on {_H3[:12]} — no local edits; this page is DELETED on master @ {_S3[:12]}",
             f"committed on {_H3[:12]} — not on master"])
    case("#627 r1 source_label: a no-copy page says master's copy is unavailable, with its note",
         lambda: (source_label("no-copy", None, _H3, note="⚠ N"), source_label("no-copy", None, _S3))
         == (f"the working tree on {_H3[:12]} — master's copy UNAVAILABLE, so nothing here is checked against "
             "master · ⚠ N",
             f"the working tree on {_S3[:12]} — master's copy UNAVAILABLE, so nothing here is checked against master"))

    # Claude F4: a case-variant URL finds master's page by the tree's own spelling.
    case("#627 r1 (Claude F4) _true_name: exact wins; else the ONE case-folded match; an ambiguous one is left as is",
         lambda: (_true_name("A.html", ["A.html", "a.html"]), _true_name("TOPIC.HTML", ["topic.html", "b.html"]),
                  _true_name("X.html", ["x.html", "X.HTML"]), _true_name("q.html", ["b.html"]))
         == ("A.html", "topic.html", "X.html", "q.html"))

    def _case_url(sync, setup, **_):
        sync()
        sp = served_page("/2026-01-01-TOPIC-A.html", setup())
        return sp.kind, sp.rel, sp.body.decode()
    case("#627 r1 (Claude F4): a case-variant URL is served master's page under the tree's spelling",
         lambda: world(lambda **w: _case_url(**w)) == ("master", "2026-01-01-topic-a.html", "<p>A v1</p>"))

    # Claude F6: the bar's link is built from the page's path — never `//host`, whatever the request said.
    case("#627 r1 (Claude F6): the bar links /<the page's own path>?source=local, quoted; a non-barred page has none",
         lambda: [(f'href="{h}"' in page_body(Served(r, b"<p>x</p>", "master+bar", "L", bar, "m-1")).decode())
                  for r, h, bar in (("a b.html", "/a%20b.html?source=local", True),
                                    ("d/e.html", "/d/e.html?source=local", True),
                                    ("a b.html", "/a%20b.html?source=local", False))]
         == [True, True, False])

    # Claude F7 + Codex 6: a fetch someone ELSE started is never waited on; a running fetch is SAID.
    case("⭐ #627 r1 (Claude F7, Codex 6): a poke never waits on a fetch it did not start; a running fetch is SAID",
         lambda: _equal_or_say(_poked(3, True), (False, [], True, True, True, "", True, "")))

    # Claude F9: a bad port is an error said by main, never a traceback at import.
    case("#627 r1 (Claude F9) port_from: blank → 7391; a port → itself; anything else → an error, never a raise",
         lambda: [(p, bool(e)) for p, e in map(port_from, ("", " 9001 ", "8000", "abc", "0", "70000", "-5"))]
         == [(7391, False), (9001, False), (8000, False), (7391, True), (7391, True), (7391, True), (7391, True)])

    # r2 CODEX m4 — the CLASS: every string `isdigit` accepts but `int` refuses or ASCII does not spell, and a digit
    # run past Python's conversion limit. Each is an error said, never a raise.
    def _port_class():
        out = []
        for raw in ("²", "٣٠٠٠", "１２３", "9" * 4301, "65536", "0" * 4301, "000080", "65535"):
            try:
                p, e = port_from(raw)
                out.append((p, bool(e)))
            except Exception as exc:
                out.append(type(exc).__name__)
        return out + [port_from(" 8080 ")]           # a second call site: surrounding blanks are trimmed
    case("⭐ #627 r2 (Codex m4) port_from: a Unicode digit, a 4301-digit run → an ERROR, never a raise",
         lambda: _port_class() == [(7391, True)] * 6 + [(80, False), (65535, False), (8080, "")])

    # r2 Codex M2 — the CHECKOUT the server's fetcher moves is the suite's too. An outside copy path gets NO fetcher
    # (nothing is cloned there); the suite's own gets one, and it is the path EXPLAINER_SERVE_COPY names (identity:
    # a `serve_copy_path` that answers anything else — Codex's mutant — reddens this case).
    def _copy_guard(root, copy, **_):
        real = (globals()["ROOT"], dict(_STATE), os.environ.get("EXPLAINER_SERVE_COPY"))
        import shutil
        import tempfile as _tpf
        # BESIDE the suite's temp dir (its parent), never inside it — `t` itself is inside it.
        outside = (pathlib.Path(os.path.dirname(_tpf.gettempdir())) / f"not-the-suites-627-copy-{os.getpid()}"
                   / "master")
        globals()["ROOT"] = root
        try:
            got = []
            for c in (outside, copy):
                os.environ["EXPLAINER_SERVE_COPY"] = str(c)
                _STATE.clear()
                setup, f = serve_state()
                got.append((setup.copy == c, f is not None))
            return got, os.path.lexists(outside.parent)
        finally:
            shutil.rmtree(outside.parent, ignore_errors=True)
            globals()["ROOT"] = real[0]
            _STATE.clear()
            _STATE.update(real[1])
            if real[2] is None:
                os.environ.pop("EXPLAINER_SERVE_COPY", None)
            else:
                os.environ["EXPLAINER_SERVE_COPY"] = real[2]
    case("⭐ #627 r2 (Codex M2): inside the suite an outside serve copy gets NO fetcher; the suite's copy is the one "
         "EXPLAINER_SERVE_COPY names, and gets one",
         lambda: world(lambda **w: _copy_guard(**w)) == ([(True, False), (True, True)], False))

    def _port_at_import():
        import tempfile as _tpf
        with _tpf.TemporaryDirectory() as _pt:
            env = {**os.environ, "EXPLAINER_SERVE_PORT": "²", "EXPLAINER_SERVE_ROOT": _pt}
            r = subprocess.run([sys.executable, str(pathlib.Path(__file__).resolve()), "--status"],
                               capture_output=True, text=True, timeout=60, env=env)
            return r.returncode != 0, "Traceback" in r.stderr, "is not a port" in r.stderr
    case("#627 r2 (Codex m4) EXPLAINER_SERVE_PORT=² at import: a FAIL line, not a traceback",
         lambda: _port_at_import() == (True, False, True))

    # ── Codex 5, Claude F1 + the Claude half's handler mutants: the routes THROUGH do_GET, on a temp clone ──
    def _drive(url):
        got = {}
        h = object.__new__(Handler)
        h.path = url
        h._send = lambda code, body, ctype: got.update(code=code, body=body)
        h.send_response = lambda code: got.update(code=code)
        h.send_header = lambda k, v: got.update({k: v})
        h.end_headers = lambda: None
        h.do_GET()
        return got.get("code"), got.get("body", b"").decode(errors="replace"), got.get("Location")

    def _through_handler(root, copy, sync, merge, origin, **_):
        real = (globals()["ROOT"], dict(_STATE), os.environ.get("EXPLAINER_SERVE_COPY"), globals()["FETCH_WAIT"])
        globals()["ROOT"], globals()["FETCH_WAIT"] = root, 0.05
        os.environ["EXPLAINER_SERVE_COPY"] = str(copy)
        _STATE.clear()
        try:
            now = [0.0]
            _setup, f = serve_state()
            f.clock = lambda: now[0]

            def settle():
                if f.thread is not None:
                    f.thread.join(30)

            def tick():
                now[0] += FETCH_EVERY + 1
            out = {}
            sha = merge("2026-01-02-topic-b.html", "<p>B merged</p>", "b")
            _drive("/2026-01-02-topic-b")
            settle()
            out["merged"] = _drive("/2026-01-02-topic-b")[:2]
            out["index"] = _drive("/")[1]
            out["latest"] = _drive("/latest")[2]
            rev1 = _drive("/_rev?p=/2026-01-02-topic-b")[1]
            (root / "2026-01-01-topic-a.html").write_text("<p>A local edit</p>")
            merge("2026-01-01-topic-a.html", "<p>A v2</p>", "a v2")
            merge("2026-01-02-topic-b.html", "<p>B v2</p>", "b v2")
            tick()
            _drive("/_rev?p=/2026-01-02-topic-b")
            settle()
            rev2 = _drive("/_rev?p=/2026-01-02-topic-b")[1]
            out["plain"] = _drive("/2026-01-01-topic-a.html")[1]
            out["asked"] = _drive("/2026-01-01-topic-a.html?source=local")[1]
            origin.rename(origin.with_name("gone.git"))
            tick()
            _drive("/2026-01-02-topic-b")
            settle()
            out["failed"] = _drive("/2026-01-02-topic-b")[1]
            rev3 = _drive("/_rev?p=/2026-01-02-topic-b")[1]
            gate = threading.Event()
            _STATE["fetcher"] = CopyFetcher(lambda: gate.wait(10) and sha, every=60)
            out["pending"] = _drive("/2026-01-02-topic-b")[1]
            gate.set()
            # a mutant that never pokes leaves `thread` None: that is the case FAILING, not a crash — a raise would put
            # ` — AttributeError…` after the case name and `check-plan-code` could not attribute the kill to it.
            if _STATE["fetcher"].thread is not None:
                _STATE["fetcher"].thread.join(5)
            return out, rev1, rev2, rev3, sha
        finally:
            globals()["ROOT"], globals()["FETCH_WAIT"] = real[0], real[3]
            _STATE.clear()
            _STATE.update(real[1])
            if real[2] is None:
                os.environ.pop("EXPLAINER_SERVE_COPY", None)
            else:
                os.environ["EXPLAINER_SERVE_COPY"] = real[2]

    def _handler_want(got):
        out, rev1, rev2, rev3, sha = got
        return [out["merged"][0] == 200 and "<p>B merged</p>" in out["merged"][1]
                and f"master @ {sha[:12]}" in out["merged"][1],
                "2026-01-02-topic-b.html" in out["index"] and footer_in_flow_and_last(out["index"]) == "",
                out["latest"] == "/2026-01-02-topic-b.html",
                rev1.startswith("m-") and rev1.endswith(":master") and rev2 != rev1 and rev2.endswith(":master"),
                "<p>A v2</p>" in out["plain"] and 'id="ex-local-bar"' in out["plain"],
                "<p>A local edit</p>" in out["asked"] and 'id="ex-local-bar"' not in out["asked"],
                "FAILED" in out["failed"] and "<p>B v2</p>" in out["failed"],
                rev3.endswith(":master:fetch-failed") and rev3.split(":")[0] == rev2.split(":")[0],
                "still running" in out["pending"]]
    # ⟳ 2026-12-09 comp-suite S3 r1 (Claude CL-H1): `/_approval` reads the page, and the document it walks, from the
    # tree the page itself is SERVED from. The fixture is a real checkout BEHIND master — 9.12's blind spot: there,
    # the root was no git checkout, so master's copy never entered. `main` holds the page and the document still
    # open; master holds the document APPROVED; the page is served from master, so the verdict is master's. The
    # adjacent case: a page only in the working tree walks a document only in the working tree — read from there.
    def _approval_through_handler(root, copy, sync, work, main, link=False, local=False, **_):
        spec = "docs/superpowers/specs/x.md"
        page = ('<meta name="page-type" content="walkthrough">'
                f'<meta name="walks" content="{spec}"><h1>w</h1>')
        (work / "docs" / "superpowers" / "specs").mkdir(parents=True, exist_ok=True)
        (work / spec).write_text("# X\n\n**Status:** 🟠 current — walked, not decided.\n")
        (work / "docs" / "explainers" / "w.html").write_text(page)
        git(work, "add", "-A")
        git(work, "commit", "--quiet", "-m", "page + open doc")
        git(work, "push", "--quiet", "origin", "HEAD:master")
        git(main, "pull", "--quiet", "--ff-only", "origin", "master")
        (work / spec).write_text("# X\n\n**Status:** 🟠 current — APPROVED by the owner 2026-12-09 10:00\n")
        git(work, "commit", "--quiet", "-am", "approved")
        git(work, "push", "--quiet", "origin", "HEAD:master")
        sync()
        (main / "docs" / "superpowers" / "specs" / "only-here.md").write_text(
            "# Y\n\n**Status:** 🟠 current — walked, not decided.\n")
        (root / "w2.html").write_text(page.replace("x.md", "only-here.md"))
        served = root
        if link:   # S3 r2 (CL2-H1): the owner's shape — the server's root is a SYMLINK (`~/explainers`) to this one
            served = main.parent / "home" / "explainers"
            served.parent.mkdir(parents=True, exist_ok=True)
            served.symlink_to(root, target_is_directory=True)
        real = (globals()["ROOT"], dict(_STATE), os.environ.get("EXPLAINER_SERVE_COPY"))
        globals()["ROOT"] = served
        os.environ["EXPLAINER_SERVE_COPY"] = str(copy)
        _STATE.clear()
        try:
            if local:   # S3 r2 (CL2-L4): the same page asked-local, then not
                return (_drive("/_approval?p=/w.html&source=local")[1], _drive("/_approval?p=/w.html")[1])
            return (_drive("/_approval?p=/w.html")[1], _drive("/_approval?p=/w2.html")[1],
                    (main / spec).read_text().count("APPROVED"))
        finally:
            globals()["ROOT"] = real[0]
            _STATE.clear()
            _STATE.update(real[1])
            if real[2] is None:
                os.environ.pop("EXPLAINER_SERVE_COPY", None)
            else:
                os.environ["EXPLAINER_SERVE_COPY"] = real[2]
    case("comp-suite 9.12c (CL-H1): on a checkout BEHIND master, `/_approval` reads master's document for master's "
         "page (approved, though the working tree's copy is still open), and the working tree's for a local page",
         lambda: world(lambda **w: _approval_through_handler(**w))
         == ("approved 2026-12-09 10:00 docs/superpowers/specs/x.md",
             "open docs/superpowers/specs/only-here.md", 0))
    # ⟳ 2026-12-09 S3 r2 (Claude CL2-H1): THE OWNER'S DEPLOYMENT — the same checkout behind master, served through a
    # SYMLINKED root (`~/explainers` → `<checkout>/docs/explainers`). r1's route found no repository there and
    # answered `unread` for every walkthrough; it must give exactly 9.12c's verdicts.
    case("comp-suite 9.12d (CL2-H1): served through a SYMLINK to the checkout's docs/explainers (the default "
         "`~/explainers`), `/_approval` gives 9.12c's verdicts — master's document approved, the local page's open",
         lambda: world(lambda **w: _approval_through_handler(**w, link=True))
         == ("approved 2026-12-09 10:00 docs/superpowers/specs/x.md",
             "open docs/superpowers/specs/only-here.md", 0))
    # ⟳ 2026-12-09 S3 r2 (Claude CL2-L4): `?source=local` is passed to the decision, so the asked-local view of a page
    # master serves walks the WORKING TREE's document (still open here), and the plain view master's (approved).
    case("comp-suite 9.12e (CL2-L4): `/_approval?…&source=local` reads the working tree's document (open) for a page "
         "master serves; without it, master's (approved)",
         lambda: world(lambda **w: _approval_through_handler(**w, local=True))
         == ("open docs/superpowers/specs/x.md", "approved 2026-12-09 10:00 docs/superpowers/specs/x.md"))

    # backlog #625 — the Ask panel, THROUGH do_GET: a question's state reaches the page it was asked on, and /_rev.
    def _ask_through_handler(root, copy, merge, **_):
        real = (globals()["ROOT"], dict(_STATE), os.environ.get("EXPLAINER_SERVE_COPY"), globals()["FETCH_WAIT"])
        globals()["ROOT"], globals()["FETCH_WAIT"] = root, 0.05
        os.environ["EXPLAINER_SERVE_COPY"] = str(copy)
        _STATE.clear()
        try:
            _setup, f = serve_state()
            merge("2026-01-02-topic-b.html", "<p>B merged</p>", "b")
            _drive("/2026-01-02-topic-b")
            if f.thread is not None:
                f.thread.join(30)
            out = {"none": _drive("/2026-01-02-topic-b")[1], "rev0": _drive("/_rev?p=/2026-01-02-topic-b")[1]}
            (root / "questions.md").write_text(
                "# Questions\n\n---\n\n## 2026-01-03 09:00:00 — 2026-01-02-topic-b\n\n**(no section)**\n"
                "   > (nothing highlighted)\n   Q: why <b>this</b>?\n")
            q = ask_answerer.read_questions(root)[0]
            ask_answerer.claim(root, q.id, "answerer", doc=q.doc, question=q.text)
            out["rev1"] = _drive("/_rev?p=/2026-01-02-topic-b")[1]
            ask_answerer.record(root, {"e": "failed", "id": q.id, "at": "2026-01-03 09:00:05",
                                       "reason": "the headless run ended as 'error_max_turns'"})
            out["failed"] = _drive("/2026-01-02-topic-b")[1]
            out["rev2"] = _drive("/_rev?p=/2026-01-02-topic-b")[1]
            out["other"] = _drive("/2026-01-01-topic-a.html")[1]
            out["other_rev"] = _drive("/_rev?p=/2026-01-01-topic-a.html")[1]
            ask_answerer.record(root, {"e": "retry", "id": q.id, "at": "2026-01-03 09:01:00"})
            ask_answerer.claim(root, q.id, "answerer", doc=q.doc, question=q.text)
            ask_answerer.record(root, {"e": "answered", "id": q.id, "by": "answerer", "at": "2026-01-03 09:01:30",
                                       "written": False, "where": "served only from origin/master",
                                       "html": f'<div data-ask-id="{q.id}"><p>THE ANSWER</p></div>'})
            out["answered"] = _drive("/2026-01-02-topic-b")[1]
            out["rev3"] = _drive("/_rev?p=/2026-01-02-topic-b")[1]
            real_panel = ask_answerer.panel_html
            ask_answerer.panel_html = lambda *a, **k: (_ for _ in ()).throw(ValueError("panel <bug>"))
            try:
                out["broken"] = _drive("/2026-01-02-topic-b")[:2]
            finally:
                ask_answerer.panel_html = real_panel
            real_rev = ask_answerer.panel_rev
            ask_answerer.panel_rev = lambda *a, **k: (_ for _ in ()).throw(ValueError("rev bug"))
            try:
                out["broken_rev"] = _drive("/_rev?p=/2026-01-02-topic-b")[:2]
            finally:
                ask_answerer.panel_rev = real_rev
            return out
        finally:
            globals()["ROOT"], globals()["FETCH_WAIT"] = real[0], real[3]
            _STATE.clear()
            _STATE.update(real[1])
            if real[2] is None:
                os.environ.pop("EXPLAINER_SERVE_COPY", None)
            else:
                os.environ["EXPLAINER_SERVE_COPY"] = real[2]

    def _ask_want(o):
        revs = [o["rev0"], o["rev1"], o["rev2"], o["rev3"]]
        return ['id="ask-panel"' not in o["none"] and ":ask-" not in o["rev0"],
                o["failed"].count('id="ask-panel"') == 1 and "NOT ANSWERED" in o["failed"]
                and "error_max_turns" in o["failed"] and "why &lt;b&gt;this&lt;/b&gt;?" in o["failed"],
                0 <= o["failed"].find("<p>B merged</p>") < o["failed"].find('id="ask-panel"')
                < o["failed"].find("<script>"),
                len(set(revs)) == 4 and all(r.startswith(o["rev0"] + ":ask-") for r in revs[1:]),
                'id="ask-panel"' not in o["other"] and ":ask-" not in o["other_rev"],
                "<p>THE ANSWER</p>" in o["answered"] and "NOT ANSWERED" not in o["answered"],
                o["broken"][0] == 200 and "<p>B merged</p>" in o["broken"][1]
                and "The Ask panel FAILED" in o["broken"][1] and "panel &lt;bug&gt;" in o["broken"][1],
                o["broken_rev"] == (200, o["rev0"] + ":ask-failed")]
    case("⭐ #625 THROUGH do_GET: a page's questions reach it — nothing with no ledger, NOT ANSWERED with the reason, "
         "the answer itself when the served bytes lack it, /_rev moves at every state, another page untouched, "
         "a panel fault SAID on the page and in the revision",
         lambda: _ask_want(world(lambda **w: _ask_through_handler(**w))) == [True] * 8)

    case("⭐ #627 r1 (Codex 5, Claude F1): THROUGH do_GET on a temp clone — merged page, index, /latest, /_rev moves, "
         "bar, ?source=local, a failed fetch and a running one all reach the response",
         lambda: _handler_want(world(lambda **w: _through_handler(**w))) == [True] * 9)


    # r2 Codex M3 — the CLASS: EVERY route that reads master's copy pokes the fetcher and says its note. `/` and
    # `/latest` are driven ALONE on a fresh server state (no page GET primes the copy), and the pokes are COUNTED.
    def _index_routes_fetch(root, copy, sync, merge, origin, **_):
        real = (globals()["ROOT"], dict(_STATE), os.environ.get("EXPLAINER_SERVE_COPY"), globals()["FETCH_WAIT"])
        globals()["ROOT"], globals()["FETCH_WAIT"] = root, 0.05
        os.environ["EXPLAINER_SERVE_COPY"] = str(copy)
        try:
            out = []
            sync()                                        # the copy at A; then master gains a page B
            for route, page in (("/latest", "2026-01-02-topic-b.html"), ("/", "2026-01-03-topic-c.html")):
                merge(page, f"<p>{page}</p>", page)
                _STATE.clear()                            # a fresh server: nothing has been fetched by it
                _setup, f = serve_state()
                pokes, real_poke = [], f.poke
                f.poke = lambda wait, _rp=real_poke: (pokes.append(wait), _rp(wait))[1]
                _drive(route)
                if f.thread is not None:
                    f.thread.join(30)
                got = _drive(route)
                out.append((len(pokes), got[2] if route == "/latest" else page in got[1]))
            origin.rename(origin.with_name("gone.git"))
            _STATE.clear()
            _setup, f = serve_state()
            _drive("/")
            if f.thread is not None:
                f.thread.join(30)
            out.append("FAILED" in _drive("/")[1])
            return out
        finally:
            globals()["ROOT"], globals()["FETCH_WAIT"] = real[0], real[3]
            _STATE.clear()
            _STATE.update(real[1])
            if real[2] is None:
                os.environ.pop("EXPLAINER_SERVE_COPY", None)
            else:
                os.environ["EXPLAINER_SERVE_COPY"] = real[2]
    case("⭐ #627 r2 (Codex M3): `/` and `/latest` ALONE poke the fetcher, list a page merged since, and the index "
         "says a FAILED fetch",
         lambda: world(lambda **w: _index_routes_fetch(**w))
         == [(2, "/2026-01-02-topic-b.html"), (2, True), True])


# The fixture runner's tables (plan Task 3, behaviours 1a/5/6). Invented names: no script of this repository is
# called any of them, so the closure measure reads no edge from them.
_FIX_TABLE = {"alpha-page": "fixture-gen-alpha.py", "beta-page": "fixture-gen-beta.py"}
_FIX_SOURCES = {"alpha-page": ["notes/alpha.md"], "beta-page": []}
_FIX_TIMEOUTS = {"beta-page": 17}
_FIX_RUNNER = "fixture-runner.py"


def _runner_source(table=None, sources=None, timeouts=None, marker="True", omit=(), raw=None, mark="runner-ran"):
    """A fixture runner's text. Run, it appends a line to `<its dir>/<mark>`, so a case can prove whether it ever
    ran. `omit` drops a table's line; `raw` replaces a line's right-hand side with text that is no literal."""
    raw = raw or {}
    vals = {"EXPLAINER_PAGE_RUNNER": marker,
            "REGENERABLE": repr(_FIX_TABLE if table is None else table),
            "PAGE_SOURCES": repr(_FIX_SOURCES if sources is None else sources),
            "REGEN_TIMEOUTS": repr(_FIX_TIMEOUTS if timeouts is None else timeouts)}
    vals.update(raw)
    lines = ["import pathlib, sys",
             f"with open(pathlib.Path(__file__).resolve().parent / {mark!r}, 'a') as _f:",
             "    _f.write(' '.join(sys.argv[1:]) + '\\n')"]
    lines += [f"{k} = {v}" for k, v in vals.items() if k not in omit]
    return "\n".join(lines) + "\n"


def _pages_dir(d: pathlib.Path, runner: str | None = _FIX_RUNNER, source: str | None = None,
               registration: str | None = None, generators=("fixture-gen-alpha.py",), extra=None,
               links=None) -> pathlib.Path:
    """`d/scripts`: a registration naming `runner`, that runner's text, the named generators (each a file that
    exits 0) and `extra` ({name: text, or None for a DIRECTORY}). `registration` overrides the file's text; a
    `runner` of None writes no registration at all. `links` ({name in scripts/: target path relative to `d`})
    makes each name a SYMLINK to that target, written last (review r1 C1/L2)."""
    sc = d / "scripts"
    sc.mkdir(parents=True, exist_ok=True)
    if registration is not None:
        (sc / "explainer-pages.json").write_text(registration)
    elif runner is not None:
        (sc / "explainer-pages.json").write_text(json.dumps({"runner": runner}) + "\n")
    if runner is not None and (source is not None or runner == _FIX_RUNNER):
        (sc / runner).write_text(_runner_source() if source is None else source)
    for g in generators:
        (sc / g).write_text("raise SystemExit(0)\n")
    for name, text in (extra or {}).items():
        (sc / name).parent.mkdir(parents=True, exist_ok=True)
        if text is None:
            (sc / name).mkdir()
        else:
            (sc / name).write_text(text)
    for name, target in (links or {}).items():
        (sc / name).symlink_to(d / target)
    return sc


# The suite's OWN registration (plan Task 4, spec §5 *Server self-test*): four invented pages, one with a bound of
# its own that is not the real runner's, each built from a source the fixture writes — one of them the named
# DIR_SOURCES directory. Invented names, as above, so the closure measure reads no edge from them.
_SUITE_TABLE = {f"fixture-{k}": f"fixture-gen-{k}.py" for k in ("one", "two", "three", "four")}
_SUITE_SOURCES = {"fixture-one": ["notes/one.md"], "fixture-two": ["notes/two.md", "notes/shared.md"],
                  "fixture-three": ["notes/three.md"], "fixture-four": ["docs/asks"]}
_SUITE_BOUNDED = "fixture-three"
_SUITE_TIMEOUTS = {_SUITE_BOUNDED: 45}


def _fixture_registration(d: pathlib.Path) -> pathlib.Path:
    """`d/scripts`, holding a registration, a fixture runner (the marker, `_SUITE_TABLE`, `_SUITE_SOURCES`,
    `_SUITE_TIMEOUTS`) and one generator per page, with every declared source written under `d` — the fixture's
    repository. The suite registers THIS at its top, so no case reads the install's own registration and the suite
    runs in a tree that holds no runner and no generator (plan Task 4, backlog #762)."""
    sc = _pages_dir(d, source=_runner_source(table=_SUITE_TABLE, sources=_SUITE_SOURCES, timeouts=_SUITE_TIMEOUTS),
                    generators=tuple(_SUITE_TABLE.values()))
    for src in (s for ss in _SUITE_SOURCES.values() for s in ss):
        if src in DIR_SOURCES:
            (d / src).mkdir(parents=True, exist_ok=True)
        else:
            (d / src).parent.mkdir(parents=True, exist_ok=True)
            (d / src).write_text(f"# {src}\n", encoding="utf-8")
    return sc


def _registration_cases(case) -> None:
    """Plan Task 3 (backlog #762, spec §5 and §8 Q1-A): the page tables are the REGISTERED runner's. The server
    reads `scripts/explainer-pages.json`, reads the named runner's source with `ast` — never runs it — and keeps
    what it registered at start for as long as it runs."""
    import contextlib
    import http.client
    import socket as _so
    import tempfile as _tf

    @contextlib.contextmanager
    def _kept():
        """Whatever a case registers, the tables and the runner are put back afterwards."""
        saved = (dict(REGENERABLE), dict(PAGE_SOURCES), dict(REGEN_TIMEOUTS), globals().get("PAGE_RUNNER"))
        try:
            yield
        finally:
            for table, old in zip((REGENERABLE, PAGE_SOURCES, REGEN_TIMEOUTS), saved[:3]):
                table.clear()
                table.update(old)
            globals()["PAGE_RUNNER"] = saved[3]

    def _drive(payload):
        """`_regenerate` through the real handler with a spy for REGEN_EXEC: (code, body, the argvs it got)."""
        got, calls = {}, []
        h = object.__new__(Handler)
        h._send = lambda code, body, ctype: got.update(code=code, body=body)
        real = globals()["REGEN_EXEC"]

        def _spy(argv, **kw):
            calls.append(argv)
            return type("R", (), {"returncode": 0, "stdout": "", "stderr": ""})()
        try:
            globals()["REGEN_EXEC"] = _spy
            Handler._regenerate(h, payload)
        except Exception as e:                # a raise is an answer too — the case goes red, it does not crash
            got.update(code=f"raised {type(e).__name__}", body=b"")
        finally:
            globals()["REGEN_EXEC"] = real
        return got.get("code"), got.get("body", b"").decode("utf-8", "replace"), calls

    def _legal(body: str):
        m = re.search(r"Rebuildable pages are: (.*?)\.\s*$", body.splitlines()[0] if body else "")
        return {s.strip() for s in m.group(1).split(",")} if m else None

    def _registered(fn, **kw):
        """`fn(scripts)` with the fixture registration of `_pages_dir(**kw)` registered, tables restored after."""
        with _tf.TemporaryDirectory() as td, _kept():
            sc = _pages_dir(pathlib.Path(td), **kw)
            register_pages(sc)
            return fn(sc)

    # behaviour 1 — no registration: None, and nothing is rebuildable
    def _none():
        with _tf.TemporaryDirectory() as td, _kept():
            sc = _pages_dir(pathlib.Path(td), runner=None, generators=())
            return (register_pages(sc), dict(REGENERABLE), dict(PAGE_SOURCES), dict(REGEN_TIMEOUTS),
                    globals().get("PAGE_RUNNER"))
    case("plan Task 3 behaviour 1: no scripts/explainer-pages.json registers nothing — None, the three tables empty",
         lambda: _none() == (None, {}, {}, {}, None))

    # behaviour 1a — a successful registration carries the runner's OWN literals, no more and no fewer
    case("plan Task 3 behaviour 1a: a registration returns the runner's name and the three tables EQUAL its literals",
         lambda: _registered(lambda sc: (register_pages(sc), dict(REGENERABLE), dict(PAGE_SOURCES),
                                         dict(REGEN_TIMEOUTS), PAGE_RUNNER == sc / _FIX_RUNNER))
         == (_FIX_RUNNER, _FIX_TABLE, _FIX_SOURCES, _FIX_TIMEOUTS, True))
    case("...and registering it ran nothing: the runner's mark is absent",
         lambda: _registered(lambda sc: (sc / "runner-ran").exists()) is False)

    # behaviour 2 — Refresh, state 1
    def _state1():
        with _tf.TemporaryDirectory() as td, _kept():
            register_pages(_pages_dir(pathlib.Path(td), runner=None, generators=()))
            return _drive({"page": "goals"})
    case("plan Task 3 behaviour 2: Refresh with nothing registered is a 400 saying so, in full, and runs nothing",
         lambda: _state1() == (400, "no page runner is registered — nothing is rebuildable in this install.", []))

    # behaviour 3 — Refresh, state 2: the key's generator is not installed
    case("plan Task 3 behaviour 3: Refresh of a registered key whose generator is absent is a 404 "
         "`not installed: goals — NOT REBUILT.`, and the runner is not started",
         lambda: _registered(lambda sc: (lambda r: (r[0], r[1].splitlines()[0] if r[1] else "", r[2]))(
             _drive({"page": "goals"})),
             source=_runner_source(table={"goals": "fixture-gen-gone.py"}, sources={"goals": []}, timeouts={}),
             generators=()) == (404, "not installed: goals — NOT REBUILT.", []))

    # behaviour 5 — an unknown key names the legal set; nothing runs. Under the fixture registration (plan Step 2).
    def _unknown():
        out = []
        for payload in ({"page": "../x"}, {"page": 3}, {}):
            code, body, calls = _drive(payload)
            out.append((code, _legal(body), calls))
        return out
    case("plan Task 3 behaviour 5: an unknown key, a non-string key and no key are each a 400 naming EXACTLY the "
         "registered keys, and nothing runs",
         lambda: _registered(lambda sc: _unknown() == [(400, set(REGENERABLE), [])] * 3
                             and set(REGENERABLE) == {"alpha-page", "beta-page"}))

    # behaviour 6 — a body field reaches nothing. Under the fixture registration and its runner (plan Step 2).
    case("plan Task 3 behaviour 6: an extra body field reaches nothing — the argv is exactly the registered "
         "runner, --page and the key",
         lambda: _registered(lambda sc: _drive({"page": "alpha-page", "x": "--out=/y"})[2]
                             == [[sys.executable, str((sc / _FIX_RUNNER).resolve()), "--page", "alpha-page"]]))

    # behaviours 7-10 — the trust rule, each clause its own trigger, in process
    def _refused(**kw):
        """(raised BadRegistration naming the file, the runner never ran)."""
        with _tf.TemporaryDirectory() as td, _kept():
            sc = _pages_dir(pathlib.Path(td), **kw)
            try:
                register_pages(sc)
                named = False
            except BadRegistration as e:
                named = "scripts/explainer-pages.json" in str(e)
            ran = any((sc / m).exists() for m in ("runner-ran", "sentinel"))
            return named, ran
    nonrunner = "import pathlib\n(pathlib.Path(__file__).resolve().parent / 'sentinel').write_text('ran')\n"
    in_function = _runner_source(omit=("EXPLAINER_PAGE_RUNNER",)) + "def f():\n    EXPLAINER_PAGE_RUNNER = True\n"
    triggers = {
        "7 not JSON": dict(registration="{runner: x"),
        "7 a JSON list": dict(registration='["fixture-runner.py"]'),
        "7 an extra key": dict(registration='{"runner": "fixture-runner.py", "x": 1}'),
        # ⛔ each of these three names a file that IS a valid runner, so the bare-name clause alone refuses it
        "7 a runner with a /": dict(registration='{"runner": "a/b.py"}', extra={"a/b.py": _runner_source()}),
        "7 a runner with ..": dict(registration='{"runner": "../x.py"}', extra={"../x.py": _runner_source()}),
        "7 a runner not ending .py": dict(registration='{"runner": "x.sh"}', extra={"x.sh": _runner_source()}),
        # ⟳ review r2 (Codex Low 5): a path that RESOLVES inside scripts/ to a valid runner, so the bare-name clause
        # is the ONLY one that refuses it — `a/b.py` above is refused by containment too (its parent is scripts/a)
        "7 a runner named ./x.py, which resolves inside scripts/": dict(
            registration='{"runner": "./x.py"}', extra={"x.py": _runner_source()}),
        "7 an empty file": dict(registration=""),
        "7 a runner that is not a string": dict(registration='{"runner": 3}'),
        "7 a runner that is a DIRECTORY named x.py": dict(registration='{"runner": "x.py"}', extra={"x.py": None}),
        "8 a runner that is absent": dict(registration='{"runner": "gone.py"}'),
        "9 a file with no marker": dict(runner="brief-compose.py", source=nonrunner),
        "9 a marker = 1": dict(source=_runner_source(marker="1")),
        "9 a marker assigned inside a function": dict(source=in_function),
        "10 a REGENERABLE value ../x.py": dict(source=_runner_source(table={"alpha-page": "../x.py"})),
        "10 a non-literal REGENERABLE": dict(source=_runner_source(raw={"REGENERABLE": "dict(a='x.py')"})),
        "10 an empty REGENERABLE": dict(source=_runner_source(table={})),
        "10 PAGE_SOURCES missing": dict(source=_runner_source(omit=("PAGE_SOURCES",))),
        "10 a non-literal PAGE_SOURCES": dict(source=_runner_source(raw={"PAGE_SOURCES": "dict()"})),
        "10 REGEN_TIMEOUTS missing": dict(source=_runner_source(omit=("REGEN_TIMEOUTS",))),
        "10 a non-literal REGEN_TIMEOUTS": dict(source=_runner_source(raw={"REGEN_TIMEOUTS": "{'beta-page': 1 + 1}"})),
        # ⟳ review r1 (Codex Medium 2 = Claude M1): nesting deep enough to overflow the decoder or the parser is a
        # refusal like any other, never a RecursionError / MemoryError traceback
        "7 a JSON registration nested too deeply to decode": dict(registration="[" * 200_000 + "]" * 200_000),
        "9 a runner nested too deeply to parse": dict(
            source="EXPLAINER_PAGE_RUNNER = True\nREGENERABLE = " + "-" * 200_000 + "1\n"),
        # ⟳ review r1 (Codex High = Claude L2): the name must RESOLVE to a file in scripts/ — a symlink out of it
        # is refused, though the outside file is a valid runner
        "8 a runner that is a symlink to a valid runner OUTSIDE scripts/": dict(
            runner="linked-runner.py", extra={"../outside/runner.py": _runner_source()},
            links={"linked-runner.py": "outside/runner.py"}),
        # ⟳ review r1 (Codex Medium 3 = Claude L1): a bound the lock and the clock cannot hold is refused at start
        "10 a REGEN_TIMEOUTS of 1e999 (infinity)": dict(
            source=_runner_source(raw={"REGEN_TIMEOUTS": "{'beta-page': 1e999}"})),
        "10 a REGEN_TIMEOUTS of 1e12": dict(source=_runner_source(raw={"REGEN_TIMEOUTS": "{'beta-page': 1e12}"})),
        "10 a REGEN_TIMEOUTS of a 400-digit int": dict(
            source=_runner_source(raw={"REGEN_TIMEOUTS": "{'beta-page': 1" + "0" * 400 + "}"})),
        # ⟳ review r1 (Claude L3): PAGE_SOURCES names only registered keys and only repo-relative paths
        "10 a PAGE_SOURCES key outside REGENERABLE": dict(
            source=_runner_source(sources={"alpha-page": [], "beta-page": [], "zz-page": []})),
        "10 an absolute PAGE_SOURCES path": dict(
            source=_runner_source(sources={"alpha-page": ["/etc/hosts"], "beta-page": []})),
        "10 a PAGE_SOURCES path with ..": dict(
            source=_runner_source(sources={"alpha-page": ["notes/../../x.md"], "beta-page": []})),
        # ⟳ review r1 (Claude L4): the literal the server reads must be the only write to the table
        "10 REGENERABLE changed by subscript after its literal": dict(
            source=_runner_source() + "REGENERABLE['gamma-page'] = 'fixture-gen-alpha.py'\n"),
        "10 PAGE_SOURCES changed by augmented assignment": dict(
            source=_runner_source() + "PAGE_SOURCES['alpha-page'] += ['x.md']\n"),
        "10 REGEN_TIMEOUTS assigned twice": dict(source=_runner_source() + "REGEN_TIMEOUTS = {}\n"),
        "10 REGENERABLE changed by a method call": dict(
            source=_runner_source() + "REGENERABLE.update({'gamma-page': 'fixture-gen-alpha.py'})\n"),
        "10 REGENERABLE rebound inside a function": dict(
            source=_runner_source() + "def f():\n    global REGENERABLE\n    REGENERABLE = {}\n"),
        # ⟳ review r2 (Codex Low 4): a table NAMED as a string or a keyword is a write the tree walk cannot follow
        "10 REGENERABLE rebound through setattr": dict(
            source=_runner_source()
            + "setattr(sys.modules[__name__], 'REGENERABLE', {'alpha-page': 'fixture-gen-beta.py'})\n"),
        "10 REGENERABLE rebound through globals().update(REGENERABLE=...)": dict(
            source=_runner_source() + "globals().update(REGENERABLE={'alpha-page': 'fixture-gen-beta.py'})\n"),
        # ⟳ backlog #966 r1 (Codex Medium = Claude I4): a REGENERABLE key that is a DATED name would sit in the
        # Standing block AND the dated list — refused here, so "no dated page in the block" holds by registration
        "10 a REGENERABLE key that is a dated name": dict(
            source=_runner_source(table={"alpha-page": "fixture-gen-alpha.py",
                                         "2026-01-01-report": "fixture-gen-alpha.py"},
                                  sources={"alpha-page": []}, timeouts={})),
    }
    for label, kw in triggers.items():
        case(f"plan Task 3 behaviour {label}: BadRegistration naming scripts/explainer-pages.json, and the named "
             "file never ran",
             lambda kw=kw: _refused(**kw) == (True, False))

    def _dated_key_message():
        src = _runner_source(table={"2026-01-01-report": "fixture-gen-alpha.py"}, sources={}, timeouts={})
        try:
            _runner_tables(src, "r.py")
        except BadRegistration as e:
            return str(e)
        return None
    case("966 r1: a dated REGENERABLE key is refused with a message naming the key and why (it would be both a "
         "standing and a dated page)",
         lambda: (lambda m: m is not None and "'2026-01-01-report'" in m and "dated" in m)(_dated_key_message()))
    case("966 r1: an undated REGENERABLE key that merely CONTAINS a date is not refused",
         lambda: _runner_tables(_runner_source(table={"report-2026-01-01": "fixture-gen-alpha.py"}, sources={},
                                               timeouts={}), "r.py")[0] == {"report-2026-01-01": "fixture-gen-alpha.py"})

    # ⟳ review r1 C1/L2 — the scope of the resolve rule, from the spec's "must resolve to a file in the server's
    # own scripts/ directory": a symlink that RESOLVES inside scripts/ is that file, and registers (and is run).
    case("review r1 C1: a runner name that is a symlink to a runner INSIDE scripts/ registers, with that runner's "
         "tables",
         lambda: _registered(lambda sc: (register_pages(sc), dict(REGENERABLE)), runner="alias-runner.py",
                             extra={_FIX_RUNNER: _runner_source()},
                             links={"alias-runner.py": f"scripts/{_FIX_RUNNER}"})
         == ("alias-runner.py", _FIX_TABLE))
    case("review r1 C1: a generator that is a symlink to a file OUTSIDE scripts/ is not installed — a 404 "
         "`not installed: alpha-page — NOT REBUILT.`, and the runner is not started",
         lambda: _registered(lambda sc: (lambda r: (r[0], r[1].splitlines()[0] if r[1] else "", r[2]))(
             _drive({"page": "alpha-page"})),
             generators=(), extra={"../outside/gen.py": "raise SystemExit(0)\n"},
             links={"fixture-gen-alpha.py": "outside/gen.py"})
         == (404, "not installed: alpha-page — NOT REBUILT.", []))
    case("review r1 C1: a generator that is a symlink to a file INSIDE scripts/ is installed — the runner is "
         "started for it",
         lambda: _registered(lambda sc: _drive({"page": "alpha-page"})[2]
                             == [[sys.executable, str((sc / _FIX_RUNNER).resolve()), "--page", "alpha-page"]],
                             generators=("real-gen.py",), links={"fixture-gen-alpha.py": "scripts/real-gen.py"}))

    # ⟳ review r2 (Codex High 2): containment is re-checked at the Refresh, immediately before use, and the RESOLVED
    # runner is what runs — a swap made after `start` is refused, not executed
    def _swapped(sc):
        outside = sc.parent / "outside" / "runner.py"
        outside.parent.mkdir(exist_ok=True)
        outside.write_text(_runner_source())
        (sc / _FIX_RUNNER).unlink()
        (sc / _FIX_RUNNER).symlink_to(outside)
        code, body, calls = _drive({"page": "alpha-page"})
        return code, body.splitlines()[0] if body else "", calls
    case("review r2 F2: a runner swapped AFTER registration for a symlink to a runner OUTSIDE scripts/ is refused at "
         "Refresh — a 500 saying so, NOT REBUILT, and nothing is run",
         lambda: _registered(_swapped)
         == (500, f"the registered runner {_FIX_RUNNER} no longer resolves to a file in scripts/ — NOT REBUILT.", []))
    case("review r2 F2: Refresh runs the runner's RESOLVED path — a registered name that is a symlink to a runner "
         "inside scripts/ runs that runner's own path, never the link's",
         lambda: _registered(lambda sc: _drive({"page": "alpha-page"})[2]
                             == [[sys.executable, str((sc / _FIX_RUNNER).resolve()), "--page", "alpha-page"]],
                             runner="alias-runner.py", extra={_FIX_RUNNER: _runner_source()},
                             links={"alias-runner.py": f"scripts/{_FIX_RUNNER}"}))

    # ⟳ review r1 C3/L1 — the ceiling on a page's bound, and that it is one the lock can wait for
    case("review r1 C3: a REGEN_TIMEOUTS value of exactly REGEN_TIMEOUT_MAX registers; the ceiling is at least the "
         "server's own default bound and within what a lock can wait for",
         lambda: _registered(lambda sc: dict(REGEN_TIMEOUTS),
                             source=_runner_source(timeouts={"beta-page": REGEN_TIMEOUT_MAX}))
         == {"beta-page": REGEN_TIMEOUT_MAX}
         and REGEN_TIMEOUT <= REGEN_TIMEOUT_MAX <= threading.TIMEOUT_MAX)

    # ── the same registrations through a real `start` (and, for 11/12, a real running server) ──────────────
    def _tree(t: pathlib.Path, **kw) -> pathlib.Path:
        sc = _pages_dir(t, **kw)
        for name in (SCRIPT_FILE.name, "ask_answerer.py", "page_chrome.py", "page_markup.py"):
            (sc / name).write_bytes((SCRIPTS / name).read_bytes())
        (t / "explainers").mkdir(exist_ok=True)
        return sc

    def _cli(t, port, *a):
        env = {**os.environ, "EXPLAINER_SERVE_PORT": str(port), "EXPLAINER_SERVE_ROOT": str(t / "explainers"),
               "EXPLAINER_SERVE_COPY": str(t / "copy" / "master"), "HOME": str(t / "home"), **claim_env()}
        r = subprocess.run([sys.executable, str(t / "scripts" / SCRIPT_FILE.name), *a], capture_output=True,
                           text=True, timeout=60, env=env, cwd=t)
        return r.returncode, r.stdout + r.stderr

    @contextlib.contextmanager
    def _server(**kw):
        """A real server started over `_tree(**kw)`: yields (tree, port, start rc, start output); stopped after."""
        with _tf.TemporaryDirectory() as td:
            t, port = pathlib.Path(td), suite_port()
            _tree(t, **kw)
            with suite_servers() as start:     # backlog #863: the start INSIDE the block, stopped on every exit
                rc, out = start(lambda: _cli(t, port), t / "explainers", port)
                yield t, port, rc, out

    def _post(port, page):
        c = http.client.HTTPConnection("127.0.0.1", port, timeout=60)
        try:
            body = json.dumps({"page": page}).encode()
            c.request("POST", "/regenerate", body, {"Content-Type": "application/json"})
            r = c.getresponse()
            return r.status, r.read().decode("utf-8", "replace")
        finally:
            c.close()

    def _start_refuses(kw):
        with _server(**kw) as (_t, _port_, rc, out):
            fails = [ln for ln in out.splitlines() if ln.startswith("FAIL:")]
            return (rc, len(fails), bool(fails) and "scripts/explainer-pages.json" in fails[0],
                    "Traceback" in out)
    for row in ("7", "8", "9", "10"):
        group = {k: v for k, v in triggers.items() if k.split()[0] == row}
        case(f"plan Task 3 behaviour {row}: `start` under each of these registrations is rc 2, ONE `FAIL:` line "
             "naming scripts/explainer-pages.json, no traceback",
             lambda group=group: [(k, _start_refuses(v)) for k, v in group.items()]
             == [(k, (2, 1, True, False)) for k in group])

    # behaviour 11 — --status and --stop never read the registration
    absent = _runner_source(table={"goals": "fixture-gen-gone.py"}, sources={"goals": []}, timeouts={})

    def _stop_under_bad(bad: str):
        with _server(source=absent, generators=()) as (t, port, rc, _out):
            honoured = _post(port, "goals")[0] == 404     # the server read the registration at start
            (t / "scripts" / "explainer-pages.json").write_text(bad)
            status_rc = _cli(t, port, "--status")[0]
            stop_rc = _cli(t, port, "--stop")[0]
            deadline = time.monotonic() + 5
            while time.monotonic() < deadline:
                with _so.socket() as s:
                    if s.connect_ex(("127.0.0.1", port)) != 0:
                        break
                time.sleep(0.1)
            with _so.socket() as s:
                closed = s.connect_ex(("127.0.0.1", port)) != 0
            return rc, honoured, status_rc, stop_rc, closed
    case("plan Task 3 behaviour 11: a running server whose registration then names a NON-RUNNER still answers "
         "--status rc 0 and --stop rc 0, and its port closes",
         lambda: _stop_under_bad('{"runner": "brief-compose.py"}\n') == (0, True, 0, 0, True))
    case("plan Task 3 behaviour 11: ...and the same when the registration then names an ABSENT file",
         lambda: _stop_under_bad('{"runner": "gone.py"}\n') == (0, True, 0, 0, True))

    # behaviour 12 — a running server keeps what it registered at start
    def _appears_later():
        with _server(runner=None) as (t, port, rc, _out):
            _pages_dir(t)                                 # a good registration, its runner and a generator
            return rc, _post(port, "alpha-page")
    case("plan Task 3 behaviour 12a: a registration written while the server runs is not read — Refresh still "
         "answers the no-runner 400 until a restart",
         lambda: _appears_later()
         == (0, (400, "no page runner is registered — nothing is rebuildable in this install.")))

    def _changed_under():
        other = _runner_source(mark="other-ran")
        with _server(extra={"other-runner.py": other}) as (t, port, rc, _out):
            reg = t / "scripts" / "explainer-pages.json"
            got = [_post(port, "alpha-page")[0]]
            reg.write_text(json.dumps({"runner": "other-runner.py"}) + "\n")
            got.append(_post(port, "alpha-page")[0])
            reg.write_text("{not json")
            got.append(_post(port, "alpha-page")[0])
            ran = (t / "scripts" / "runner-ran")
            log = t / "explainers" / SERVE_LOG
            return (rc, got, len(ran.read_text().splitlines()) if ran.exists() else 0,
                    (t / "scripts" / "other-ran").exists(),
                    "Traceback" in (log.read_text() if log.exists() else ""))
    case("plan Task 3 behaviour 12b: a server started WITH a registration keeps its startup runner when the file "
         "names another runner and then is corrupted — three 200s, the startup runner ran three times, the other "
         "never, no traceback",
         lambda: _changed_under() == (0, [200, 200, 200], 3, False, False))


_FIX_TRANSCRIPTS = "fixture-transcripts.py"
_FIX_TB_HEADERS = {"Content-Security-Policy": "default-src 'none'; fixture", "X-DNS-Prefetch-Control": "off",
                   "X-Fixture": "kept"}


def _transcripts_source(load_error: bool = False) -> str:
    """A SYNTHETIC transcript module: the three functions the server routes to, each recording its call in `CALLS`;
    loading it writes `loaded` beside it. Invented text only — never a transcript. `load_error`: it raises on load."""
    return ("import json, pathlib\n"
            "(pathlib.Path(__file__).resolve().parent / 'loaded').write_text('yes')\n"
            + ("raise RuntimeError('fixture load failure')\n" if load_error else "")
            + "CALLS = []\n"
            "def page_response():\n"
            "    CALLS.append('page')\n"
            f"    return 203, b'<p>fixture transcripts page</p>', {_FIX_TB_HEADERS!r}\n"
            "def refresh_refused(origin, host):\n"
            "    CALLS.append('refused?')\n"
            "    return None if origin == 'http://' + str(host) else 'fixture: not this server'\n"
            "def refresh_response(payload):\n"
            "    CALLS.append(('refresh', payload))\n"
            "    return 202, json.dumps({'ok': True, 'fixture': True}).encode()\n")


def _shard_partition_cases(case) -> None:
    """Backlog #822 r1 (CL-H2): the PURE partition cases. With shards, the PARENT runs these before it starts any
    shard (`_run_shards`) — never a shard, whose own selection is the thing under test: a mutant partition would
    run such a case in several shards, so its `[FAIL]` would print once per shard and no kill could be
    attributed. In one process (SELF_TEST_SHARDS 1) the suite registers them like any case."""
    def _partition(n, k):
        cases = [(f"c{j}", None) for j in range(n)]
        parts = [_shard_of(cases, f"{i}/{k}") for i in range(k)]
        flat = sorted(j for p in parts for j in (int(c[0][1:]) for c in p))
        ordered = all([int(c[0][1:]) for c in p] == sorted(int(c[0][1:]) for c in p) for p in parts)
        return flat == list(range(n)), ordered, [len(p) for p in parts], _shard_of(cases, None) == cases
    case("#822 _shard_of: K shards run every index exactly once, each in registration order, at two (n, K); None runs all",
         lambda: (_partition(10, 4), _partition(7, 3))
         == ((True, True, [3, 3, 2, 2], True), (True, True, [3, 2, 2], True)))
    def _refused(spec):
        try:
            _shard_of([1, 2], spec)
        except ValueError:
            return True
        return False
    case("#822 _shard_of: a shard index outside 0..K-1 is refused, never an empty or partial shard, at two indices",
         lambda: (_refused("4/4"), _refused("-1/4"), _refused("3/4")) == (True, True, False))


def _shard_cases(case) -> None:
    """Backlog #822: the suite's shards — the merge, the dispatch, and a shard that stops when its suite is gone."""
    def _summary(n, k, total, ran, passed, not_run=0, prefix="c", **over):
        """A shard's summary line; by default it names cases `{prefix}{j}` and executed exactly its assignment."""
        names = [f"{prefix}{j}" for j in range(total)]
        s = {"shard": f"{n}/{k}", "total": total, "ran": ran, "passed": passed, "not_run": not_run, "names": names,
             "executed": [[j, names[j]] for j in range(n, total, k)]}
        return SHARD_SUMMARY + json.dumps({**s, **over})

    case("#822 merge_shards: two green shards — their [FAIL]-free output relayed in shard order without the summary "
         "lines, counts summed, rc 0; at two count sets",
         lambda: (merge_shards([(0, "a\n" + _summary(0, 2, 5, 3, 3), ""), (0, "b\n" + _summary(1, 2, 5, 2, 2), "e1\n")]),
                  merge_shards([(0, _summary(0, 2, 4, 2, 2), ""), (0, "x\n" + _summary(1, 2, 4, 2, 2), "")]))
         == (("a\nb", "e1", 5, 5, 0, None, 0), ("x", "", 4, 4, 0, None, 0)))
    case("#822 merge_shards: a red case in ONE shard keeps its `[FAIL] ` line and makes the suite rc 1",
         lambda: merge_shards([(0, _summary(0, 2, 3, 2, 2), ""), (1, "  [FAIL] boom\n" + _summary(1, 2, 3, 1, 0), "")])
         == ("  [FAIL] boom", "", 2, 3, 0, None, 1))
    case("#822 merge_shards: NOT RUN cases are summed and give rc 4 (fixture_git's rule), never 0",
         lambda: merge_shards([(4, "NOT RUN: q — why\n" + _summary(0, 2, 2, 1, 1, 1), ""), (0, _summary(1, 2, 2, 1, 1), "")])[2:]
         == (2, 2, 1, None, 4))
    case("#822 merge_shards: a shard that CRASHED (no summary) is a problem with ITS rc, its traceback relayed — at "
         "rc 1, at rc 0 and at a signal's negative rc (both become 2, never a pass)",
         lambda: [(r[1], r[5] is not None and "shard 1/2 gave no summary" in r[5], r[6])
                  for r in (merge_shards([(0, _summary(0, 2, 2, 1, 1), ""), (1, "", "Traceback: x\n")]),
                            merge_shards([(0, _summary(0, 2, 2, 1, 1), ""), (0, "partial\n", "")]),
                            merge_shards([(0, _summary(0, 2, 2, 1, 1), ""), (-9, "partial\n", "")]))]
         == [("Traceback: x", True, 1), ("", True, 2), ("", True, 2)])
    case("#822 merge_shards: a shard that ran fewer or MORE cases than it was assigned is CANNOT RUN, rc 2 — a case "
         "must run exactly once (R1-CX-B1: a green shard claiming both cases beside an empty one)",
         lambda: [(r[5] is not None and "every case must run exactly once" in r[5], r[6])
                  for r in (merge_shards([(0, _summary(0, 2, 3, 1, 1), ""), (0, _summary(1, 2, 3, 1, 1), "")]),
                            merge_shards([(0, _summary(0, 2, 2, 2, 2), ""), (2, _summary(1, 2, 2, 0, 0), "")]))]
         == [(True, 2), (True, 2)])
    case("#822 merge_shards: impossible counts are CANNOT RUN, rc 2, and never cancel another shard's red — passed "
         "above ran beside a real red (R1-CX-B1), a negative count, not_run above ran, a non-integer count",
         lambda: [(merge_shards(rs)[5] is not None and "impossible counts" in merge_shards(rs)[5], merge_shards(rs)[6])
                  for rs in ([(1, "  [FAIL] real case\n" + _summary(0, 2, 2, 1, 0), ""), (0, _summary(1, 2, 2, 1, 2), "")],
                             [(0, _summary(0, 2, 2, 1, 1), ""), (0, _summary(1, 2, 2, 1, -1), "")],
                             [(0, _summary(0, 2, 2, 1, 1), ""), (4, _summary(1, 2, 2, 1, 1, 2), "")],
                             [(0, _summary(0, 2, 2, 1, 1), ""), (0, _summary(1, 2, 2, 1, True), "")])]
         == [(True, 2)] * 4)
    case("#822 merge_shards: a shard reporting another shard's index, a shard assigned NO case, or shards that "
         "registered different suites (totals, or the same total over different case names) is CANNOT RUN, rc 2",
         lambda: [merge_shards(rs)[6] for rs in (
             [(0, _summary(1, 2, 2, 1, 1), ""), (0, _summary(1, 2, 2, 1, 1), "")],
             [(0, _summary(0, 2, 1, 1, 1), ""), (2, _summary(1, 2, 1, 0, 0), "")],
             [(0, _summary(0, 2, 3, 2, 2), ""), (0, _summary(1, 2, 4, 2, 2), "")],
             [(0, _summary(0, 2, 2, 1, 1), ""), (0, _summary(1, 2, 2, 1, 1, prefix="x"), "")],
             [(0, _summary(0, 2, 2, 1, 1), ""), (0, _summary(1, 2, 2, 1, 1), "")])]
         == [2, 2, 2, 2, 0])
    case("#822 r2 (R2-CX-B1): EQUAL counts hiding a swap are CANNOT RUN, rc 2, naming the shard and the case — "
         "shard 0 running case 1 in place of case 0 (case 1 twice, case 0 never), and a shard running one case twice",
         lambda: [merge_shards(rs)[5:] for rs in (
             [(0, _summary(0, 2, 4, 2, 2, executed=[[1, "c1"], [2, "c2"]]), ""), (0, _summary(1, 2, 4, 2, 2), "")],
             [(0, _summary(0, 2, 4, 2, 2), ""), (0, _summary(1, 2, 4, 2, 2, executed=[[1, "c1"], [1, "c1"]]), "")])]
         == [("shard 0/2 ran case 1 'c1', not assigned to it or run twice and never ran case 0 'c0' — it was "
              "assigned every case i < 4 with i % 2 == 0", 2),
             ("shard 1/2 ran case 1 'c1', not assigned to it or run twice and never ran case 3 'c3' — it was "
              "assigned every case i < 4 with i % 2 == 1", 2)])
    case("#822 r2 (R2-CX-B1): a shard reporting a case under a name that is not the registered name at its index is "
         "CANNOT RUN, rc 2 — another case's name, and a name the suite never registered",
         lambda: [merge_shards(rs)[5:] for rs in (
             [(0, _summary(0, 2, 4, 2, 2, executed=[[0, "c2"], [2, "c2"]]), ""), (0, _summary(1, 2, 4, 2, 2), "")],
             [(0, _summary(0, 2, 4, 2, 2), ""), (0, _summary(1, 2, 4, 2, 2, executed=[[1, "c1"], [3, "zz"]]), "")])]
         == [("shard 0/2 ran case 0 as 'c2', but registered case 0 is 'c0'", 2),
             ("shard 1/2 ran case 3 as 'zz', but registered case 3 is 'c3'", 2)])
    case("#822 r2 (R2-CX-B1): a shard summary with no case identities, or malformed ones, or no case names, is CANNOT "
         "RUN, rc 2 — never read as a pass",
         lambda: [(r[5].split(" (")[0], r[6]) for r in (merge_shards([(0, _summary(0, 1, 1, 1, 1, **over), "")]) for over in (
             {"executed": None}, {"executed": [[0]]}, {"executed": [["0", "c0"]]}, {"executed": [[0, 7]]},
             {"names": None}, {"names": []}, {"names": [0]}))]
         == [("shard 0/1 gave no case identities", 2)] * 4 + [("shard 0/1 gave no case names", 2)] * 3)
    case("#822 merge_shards: a shard whose rc its own counts do not give is CANNOT RUN, rc 2, at two shapes (red "
         "counts with rc 0, green counts with rc 1)",
         lambda: [merge_shards(rs)[5:] for rs in ([(0, _summary(0, 1, 1, 1, 0), "")], [(1, _summary(0, 1, 1, 1, 1), "")])]
         == [("shard 0/1 exited rc 0, which its own counts do not give", 2),
             ("shard 0/1 exited rc 1, which its own counts do not give", 2)])

    def _dispatch(*argv):
        r = subprocess.run([sys.executable, str(pathlib.Path(__file__).resolve()), *argv], stdin=subprocess.DEVNULL,
                           capture_output=True, text=True, timeout=60)
        return r.returncode, SHARD_SUMMARY in r.stdout, "FAIL:" in r.stderr
    case("#822 r1 (R1-CX-B2): --self-test with --suite-shard, an empty --suite-shard, and an index outside 0..K-1 are "
         "refused rc 2 before any case runs — never a partial suite read as a pass",
         lambda: [_dispatch("--self-test", SHARD_FLAG, "1/100000"), _dispatch(SHARD_FLAG, ""),
                  _dispatch(SHARD_FLAG, "4/4")] == [(2, False, True)] * 3)

    def _orphan_stops():
        """A shard whose starter exits stops before its first case: no summary. Control: the same shard with its
        starter still waiting prints one. `1/100000` selects ONE fast case, so even a shard that runs is short."""
        out = {}
        with tempfile.TemporaryDirectory() as t:
            for label, wait in (("orphan", False), ("control", True)):
                log = pathlib.Path(t) / f"{label}.log"
                starter = ("import subprocess, sys\n"
                           "import os\n"
                           "p = subprocess.Popen([sys.executable, sys.argv[1], sys.argv[2], f'1/100000@{os.getpid()}'], "
                           "stdin=subprocess.DEVNULL, stdout=open(sys.argv[3], 'w'), stderr=subprocess.STDOUT)\n"
                           "print(p.pid, flush=True)\n"
                           "if sys.argv[4] == '1': p.wait()\n"
                           "\n")
                r = subprocess.run([sys.executable, "-c", starter, str(pathlib.Path(__file__).resolve()), SHARD_FLAG,
                                    str(log), "1" if wait else "0"], capture_output=True, text=True, timeout=60)
                pid = int(r.stdout.split()[0])
                deadline = time.monotonic() + 60
                while pid_alive(pid) and time.monotonic() < deadline:
                    time.sleep(0.1)
                text = log.read_text()
                out[label] = (pid_alive(pid), SHARD_SUMMARY in text, "Traceback" in text)
        return out
    case("#822 a shard whose suite is gone stops before its next case (no summary, no traceback); control: the same "
         "shard with its suite alive finishes with a summary",
         lambda: _orphan_stops() == {"orphan": (False, False, False), "control": (False, True, False)})

    def _hung_shard_stops():
        """R1-CL-M1: a shard INSIDE a case that never returns. The child runs the real `_self_test_shard` with the
        suite body replaced by one that sleeps 300 s. Orphan: its starter exits once the child is inside the case,
        and the child must be gone, stopped by its watchdog (the CANNOT RUN line, no traceback), before a 15 s ceiling,
        a twentieth of its sleep. Control: with the starter alive, the child is still inside the case once its watchdog
        has asked for its parent three times; the mark carries how many times it had asked. The child also writes down
        each ask and each sleep of its watchdog: one SHARD_WATCHDOG_POLL between two asks, and once the starter is gone
        nothing but the grace, after the interrupt (backlog #906)."""
        child = ("import importlib.util, os, sys, time, types, pathlib\n"
                 "spec = importlib.util.spec_from_file_location('es_hang_probe', sys.argv[1])\n"
                 "m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)\n"
                 "asked, told = [], open(sys.argv[3] + '.told', 'a', buffering=1)\n"
                 "def getppid():\n"
                 "    asked.append(1)\n"
                 "    told.write('asked\\n' if os.getppid() == int(sys.argv[2].partition('@')[2]) else 'gone\\n')\n"
                 "    return os.getppid()\n"
                 "def sleep(seconds):\n"
                 "    told.write(f'{seconds}\\n')\n"
                 "    time.sleep(seconds)\n"
                 "m.os = m._module_with(os, getppid=getppid)\n"
                 "m.time = m._module_with(time, sleep=sleep)\n"
                 "def hang(shard=None):\n"
                 "    end = time.monotonic() + 8\n"
                 "    while len(asked) < 3 and time.monotonic() < end: time.sleep(0.02)\n"
                 "    pathlib.Path(sys.argv[3] + '.new').write_text(str(min(len(asked), 3)))\n"
                 "    os.rename(sys.argv[3] + '.new', sys.argv[3])\n"
                 "    time.sleep(300)\n"
                 "m._self_test_body = hang\n"
                 "rc = m._self_test_shard(sys.argv[2])\n"
                 "print('RC', rc, flush=True)\n"
                 "sys.exit(rc)\n")
        starter = ("import subprocess, sys, os, time, pathlib\n"
                   "mark = pathlib.Path(sys.argv[4])\n"
                   "p = subprocess.Popen([sys.executable, '-c', sys.argv[1], sys.argv[2], f'0/1@{os.getpid()}', str(mark)], "
                   "stdin=subprocess.DEVNULL, stdout=open(sys.argv[3], 'w'), stderr=subprocess.STDOUT)\n"
                   "print(p.pid, flush=True)\n"
                   "end = time.monotonic() + 30\n"
                   "while not mark.exists() and time.monotonic() < end: time.sleep(0.05)\n"
                   "print(mark.read_text() if mark.exists() else 'never', flush=True)\n"
                   "if sys.argv[5] == '1':\n"
                   "    print('alive' if p.poll() is None else 'gone', flush=True)\n"
                   "    p.kill(); p.wait()\n")
        out = {}
        with tempfile.TemporaryDirectory() as t:
            for label, wait in (("orphan", False), ("control", True)):
                log, mark = pathlib.Path(t) / f"{label}.log", pathlib.Path(t) / f"{label}.mark"
                r = subprocess.run([sys.executable, "-c", starter, child, str(pathlib.Path(__file__).resolve()),
                                    str(log), str(mark), "1" if wait else "0"],
                                   stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=60)
                said = r.stdout.split()
                pid = int(said[0])
                deadline = time.monotonic() + 15
                while pid_alive(pid) and time.monotonic() < deadline:
                    time.sleep(0.1)
                gone = not pid_alive(pid)
                if not gone:
                    os.kill(pid, signal.SIGKILL)
                text = log.read_text()
                told = pathlib.Path(f"{mark}.told").read_text().split()
                late = [w for w in told if w not in ("asked", str(SHARD_WATCHDOG_POLL))]
                out[label] = (said[1:], gone, "CANNOT RUN" in text, "Traceback" in text,
                              late if label == "control" else late in (["gone"], ["gone", str(SHARD_WATCHDOG_GRACE)]),
                              told.count("asked") <= told.count(str(SHARD_WATCHDOG_POLL)) + 1)
                if not gone:
                    break                        # the case has failed: its control has nothing left to say
        return out
    case("#822 r1 (R1-CL-M1): a shard INSIDE a hung case stops within seconds of its suite's death (its watchdog, "
         "CANNOT RUN, no traceback); control: with its suite alive it is still inside the case",
         lambda: SHARD_WATCHDOG_POLL + SHARD_WATCHDOG_GRACE <= 5 and _equal_or_say(
             _hung_shard_stops(), {"orphan": (["3"], True, True, False, True, True),
                                   "control": (["3", "alive"], True, False, False, [], True)}))


def _since_cases(case) -> None:
    """backlog #392: `GET /goal-tree/since` — the FETCH only (goal-tree.py's suite owns the rule). Every failure is an
    answer saying the log was NOT read, never an empty one; the request reaches the child on stdin, never argv. The
    child is a fake `run`, and the install a temporary scripts/ holding a stand-in goal-tree.py."""
    import tempfile as _tf
    seen: dict = {}

    def answer(stdout="", rc=0, stderr="", raise_=None):
        def run(argv, **kw):
            seen.update(argv=argv, **kw)
            if raise_:
                raise raise_
            return subprocess.CompletedProcess(argv, rc, stdout, stderr)
        return run
    whole = {"ok": True, "kind": "answer", "asked": "yesterday", "t": "2026-12-12 00:00", "understood": "yesterday",
             "base": "2026-12-12 10:00", "newest": "2026-12-13 09:00", "lines": ["x"],
             "between": [{"at": "2026-12-13 09:00", "story": "x"}], "note": "",
             "say": "Changed since 2026-12-12 00:00: x", "asked_at": "2026-12-13 15:30:00"}
    good = json.dumps(whole)

    def unread(code_body, code):
        c, b = code_body
        j = json.loads(b)
        return c == code and j["ok"] is False and j["kind"] == "unread" and "NOT “nothing changed”" in j["say"]

    def with_scripts(fn, installed=True):
        with _tf.TemporaryDirectory() as d:
            s = pathlib.Path(d).resolve() / "scripts"
            s.mkdir()
            if installed:
                (s / "goal-tree.py").write_text("# stand-in\n", encoding="utf-8")
            return fn(s)
    q = "t=" + urllib.parse.quote("yesterday; rm -rf /") + "&last=" + urllib.parse.quote("2026-12-13 08:00:05")
    case("392 /goal-tree/since passes the answer through, with T on stdin and never on argv",
         lambda: with_scripts(lambda s: (lambda r: r[0] == 200 and json.loads(r[1]) == json.loads(good)
                                         and seen["argv"][-1] == "--since-query" and len(seen["argv"]) == 3
                                         and json.loads(seen["input"]) == {"t": "yesterday; rm -rf /",
                                                                           "last": "2026-12-13 08:00:05"}
                                         and seen["timeout"] == SINCE_TIMEOUT)(
             since_response(q, s, answer(good)))))
    case("392 /goal-tree/since with no goal-tree.py installed is NOT read, 404",
         lambda: with_scripts(lambda s: unread(since_response(q, s, answer(good)), 404), installed=False))
    def linked_out(fn):
        """An install whose goal-tree.py is a link to a file OUTSIDE its scripts/: not this server's, so not run."""
        with _tf.TemporaryDirectory() as d:
            root = pathlib.Path(d).resolve()
            (root / "elsewhere.py").write_text("# not this install's\n", encoding="utf-8")
            linked = root / "scripts"
            linked.mkdir()
            (linked / "goal-tree.py").symlink_to(root / "elsewhere.py")
            return fn(linked)
    case("392 /goal-tree/since runs only a goal-tree.py inside its own scripts/, never a link out of it",
         lambda: linked_out(lambda linked: (seen.clear(), unread(since_response(q, linked, answer(good)), 404))[1]
                            and "argv" not in seen))
    case("392 /goal-tree/since: a child that times out is NOT read, 504",
         lambda: with_scripts(lambda s: unread(since_response(q, s, answer(
             raise_=subprocess.TimeoutExpired("x", SINCE_TIMEOUT))), 504)))
    case("392 /goal-tree/since: a child with no answer is NOT read, naming its exit",
         lambda: with_scripts(lambda s: (lambda r: unread(r, 500) and "exited 1" in json.loads(r[1])["say"]
                                         and "Boom" in json.loads(r[1])["say"])(
             since_response(q, s, answer("", 1, "Traceback\nBoom")))))
    case("392 /goal-tree/since: JSON that is not an answer is NOT read",
         lambda: with_scripts(lambda s: unread(since_response(q, s, answer('{"lines": []}')), 500)))
    case("392 /goal-tree/since: an over-long T is refused before any child runs",
         lambda: with_scripts(lambda s: (seen.clear(), unread(since_response("t=" + "x" * (SINCE_MAX_TEXT + 1), s,
                                                                             answer(good)), 400))[1]
                                         and "argv" not in seen))

    # ── r1 CX-H2: a child's answer is passed on only WHOLE — its kind known, ok and exit agreeing with it, and every
    # field the kind requires present with its type; anything else is NOT read ──────────────────────────────────
    refused = {"ok": False, "kind": "refused", "asked": "x", "error": "e", "say": "Not read as a time", "asked_at": "a"}
    unread_child = {"ok": False, "kind": "unread", "asked": "x", "error": "e", "say": "⚠ NOT read"}
    def passed(body, rc):
        return with_scripts(lambda s: (lambda r: r[0] == 200 and json.loads(r[1]) == body)(
            since_response(q, s, answer(json.dumps(body), rc))))
    def refused_as_unread(body, rc=0):
        return with_scripts(lambda s: (lambda r: unread(r, 500) and "cannot vouch" in json.loads(r[1])["say"])(
            since_response(q, s, answer(json.dumps(body), rc))))
    case("392 r1 CX-H2: a whole answer of each kind passes, with its own exit code",
         lambda: passed(whole, 0) and passed(refused, 0) and passed(unread_child, 2))
    case("392 r1 CX-H2: a child answer missing what its kind requires is NOT read",
         lambda: all(refused_as_unread(b) for b in (
             {"ok": True, "say": "Nothing changed"}, {k: v for k, v in whole.items() if k != "lines"},
             dict(whole, between=[{"at": "x"}]), dict(whole, lines=[1]), dict(whole, base=None),
             {k: v for k, v in refused.items() if k != "error"})))
    case("392 r1 CX-H2: a child answer whose exit disagrees with its kind is NOT read",
         lambda: refused_as_unread(whole, 1) and refused_as_unread(refused, 2) and refused_as_unread(unread_child, 0))
    case("392 r1 CX-H2: a child answer whose ok disagrees with its kind is NOT read",
         lambda: refused_as_unread(dict(whole, ok=False)) and refused_as_unread(dict(refused, ok=True))
         and refused_as_unread(dict(whole, ok=1)))
    case("392 r1 CX-H2: a child answer of an unknown kind is NOT read",
         lambda: refused_as_unread(dict(whole, kind="maybe")) and refused_as_unread(dict(whole, kind=None))
         and refused_as_unread(dict(refused, kind="maybe")))     # ok false, so only the kind check stands in its way
    # r2 CX-M2: a kind that is not a string was used as a dict key (a list raised TypeError, an object too)
    case("392 r2 CX-M2: a child answer whose kind is not a string is NOT read, never a crash",
         lambda: all(refused_as_unread(b, rc) for b, rc in (
             ({"kind": ["unread"], "ok": False, "say": "Nothing changed", "error": "x"}, 2),
             (dict(unread_child, kind=["unread"]), 2), (dict(unread_child, kind={"unread": 1}), 2),
             (dict(whole, kind=["answer"]), 0), (dict(whole, kind={"kind": "answer"}), 0))))

    # ── r1 M2: one query at a time — a second finds it busy and is NOT read, and the slot is given back ──────────
    def busy_then_free(raise_=None):
        lock = threading.Lock()
        lock.acquire()
        try:
            seen.clear()
            held = with_scripts(lambda s: since_response(q, s, answer(good), lock=lock))
            ran_while_held = "argv" in seen
        finally:
            lock.release()
        after = with_scripts(lambda s: since_response(q, s, answer(good, raise_=raise_), lock=lock))
        again = with_scripts(lambda s: since_response(q, s, answer(good), lock=lock))
        return (unread(held, 503) and "busy" in json.loads(held[1])["say"] and not ran_while_held,
                after[0], again[0], lock.locked())
    case("392 r1 M2: a second query while one runs is busy, NOT read, and runs no child",
         lambda: busy_then_free()[0])
    case("392 r1 M2: the one-at-a-time slot is given back after an answer and after a failed child",
         lambda: busy_then_free()[1:] == (200, 200, False)
         and busy_then_free(subprocess.TimeoutExpired("x", SINCE_TIMEOUT))[1:] == (504, 200, False))

    def drive(origin, fetch_site=None, marked="1"):
        """`marked`: the value of the page's own request header (r2 CX-M1), or None to send none."""
        got, h = {}, object.__new__(Handler)
        h.path = GOAL_TREE_SINCE + "?" + q
        h.headers = {"Host": "127.0.0.1:7391", **({"Origin": origin} if origin else {}),
                     **({"Sec-Fetch-Site": fetch_site} if fetch_site else {}),
                     **({GOAL_TREE_SINCE_HEADER: marked} if marked is not None else {})}
        h._send = lambda code, body, ctype, headers=None: got.update(code=code, body=body, ctype=ctype)
        saved = globals()["since_response"]
        globals()["since_response"] = lambda query: (200, json.dumps({"query": query}).encode())
        try:
            h.do_GET()
        finally:
            globals()["since_response"] = saved
        return got
    case("392 GET /goal-tree/since reaches since_response with its query, as JSON",
         lambda: (lambda g: g["code"] == 200 and json.loads(g["body"]) == {"query": q}
                  and g["ctype"].startswith("application/json"))(drive(None)))
    case("392 GET /goal-tree/since from another site is refused, and says NOT read",
         lambda: (lambda g: unread((g["code"], g["body"]), 403))(drive("http://evil.example")))
    # r1 M2 (CX-M2, CL-M2): an <img> on another site sends no Origin, but a browser names it in Sec-Fetch-Site
    case("392 r1 M2: a cross-site request with no Origin but Sec-Fetch-Site is refused before any child runs",
         lambda: all((lambda g: unread((g["code"], g["body"]), 403) and "query" not in json.loads(g["body"]))(
             drive(None, site)) for site in ("cross-site", "same-site", "CROSS-SITE")))
    case("392 r1 M2: a same-origin or typed request (Sec-Fetch-Site same-origin or none) is answered",
         lambda: all((lambda g: g["code"] == 200 and json.loads(g["body"]) == {"query": q})(drive(None, site))
                     for site in ("same-origin", "none")))
    # r2 CX-M1: a client that sends neither Origin nor Sec-Fetch-Site said nothing about its site, and was answered.
    # The page's own header is a CUSTOM one, so another site's fetch needs a CORS preflight this server never grants,
    # and an <img> or a form cannot send it at all.
    def refused_before_child(g):
        return unread((g["code"], g["body"]), 403) and "query" not in json.loads(g["body"])
    case("392 r2 CX-M1: a request without the page's own header is refused before any child runs",
         lambda: all(refused_before_child(drive(None, site, marked)) for site in (None, "same-origin", "none")
                     for marked in (None, "", "  ")))
    case("392 r2 CX-M1: the page's own header does not let a cross-site request through",
         lambda: all(refused_before_child(g) for g in (drive(None, "cross-site"), drive(None, "same-site"),
                                                       drive("http://evil.example", "same-origin"))))
    case("392 r2 CX-M1: the page's own header, same-origin or with no Fetch Metadata, is answered",
         lambda: all((lambda g: g["code"] == 200 and json.loads(g["body"]) == {"query": q})(drive(origin, site))
                     for origin, site in ((None, "same-origin"), (None, None), ("http://127.0.0.1:7391", None))))


def _transcript_cases(case) -> None:
    """The transcript browser's two routes and the index link — the WIRING only. The registered module owns
    the page, its CSP, nonce, DNS-prefetch header and the refresh's Origin rule, and its own suite tests them. It is
    REGISTERED (`"transcripts"` in scripts/explainer-pages.json), never imported by a name this file spells, so these
    cases use a synthetic module and run the same in an install that has no transcript browser (explain wave 1)."""
    import tempfile as _tf
    last: dict = {}   # the headers and content type of the newest drive()

    def drive(method, route, *, origin=None, host="127.0.0.1:7391", payload=None):
        got = {}
        h = object.__new__(Handler)
        h.path = route
        raw = b"" if payload is None else json.dumps(payload).encode()
        h.headers = {"Content-Length": str(len(raw)), "Host": host, **({"Origin": origin} if origin else {})}
        h.rfile = io.BytesIO(raw)
        h._send = lambda code, body, ctype, headers=None: got.update(code=code, body=body, ctype=ctype,
                                                                     headers=headers or {})
        (h.do_GET if method == "GET" else h.do_POST)()
        last.clear(); last.update(got)
        return got.get("code"), got.get("body", b"")

    @contextlib.contextmanager
    def registered(transcripts=_FIX_TRANSCRIPTS, source=None, registration=None, extra=None, links=None):
        """scripts/ holding the fixture runner's registration plus `"transcripts": transcripts` (None: no such key)
        and that file (`source`, default the synthetic module; False: no file), REGISTERED; yields (scripts, the
        registered runner's name, or the BadRegistration raised). Tables, runner and module restored after."""
        saved = (dict(REGENERABLE), dict(PAGE_SOURCES), dict(REGEN_TIMEOUTS), globals().get("PAGE_RUNNER"),
                 globals().get("TRANSCRIPT_MODULE"))
        with _tf.TemporaryDirectory() as td:
            reg = {"runner": _FIX_RUNNER, **({} if transcripts is None else {"transcripts": transcripts})}
            files = dict(extra or {})
            if isinstance(transcripts, str) and source is not False and not links:
                files[transcripts] = _transcripts_source() if source is None else source
            try:
                sc = _pages_dir(pathlib.Path(td), registration=json.dumps(reg) if registration is None
                                else registration, extra=files, links=links)
                try:
                    name = register_pages(sc)
                except BadRegistration as e:
                    name = e
                yield sc, name
            finally:
                for table, old in zip((REGENERABLE, PAGE_SOURCES, REGEN_TIMEOUTS), saved[:3]):
                    table.clear()
                    table.update(old)
                globals()["PAGE_RUNNER"], globals()["TRANSCRIPT_MODULE"] = saved[3], saved[4]

    def calls(sc):
        mod = sys.modules.get(_transcript_key(sc / _FIX_TRANSCRIPTS))
        return list(getattr(mod, "CALLS", ["(not loaded)"]))

    def both_routes():
        g = drive("GET", "/transcripts")
        p = drive("POST", "/transcripts/refresh", origin="http://127.0.0.1:7391", payload={"days": 2})
        return g, p

    def not_installed(**kw):
        with registered(**kw) as (sc, name):
            (g, p) = both_routes()
            return (name, g[0], g[1].decode().splitlines()[0] if g[1] else "", p[0],
                    json.loads(p[1] or b"{}").get("error"), (sc / "loaded").exists())
    case("transcripts: with no \"transcripts\" in the registration, GET /transcripts and POST /transcripts/refresh "
         "are 404 `not installed: transcripts`, and nothing is loaded",
         lambda: not_installed(transcripts=None)
         == (_FIX_RUNNER, 404, "not installed: transcripts", 404, "not installed: transcripts", False))
    case("transcripts: a registered transcripts file ABSENT from scripts/ is not installed — both routes 404, and the "
         "registration stands (the server still starts)",
         lambda: not_installed(source=False)
         == (_FIX_RUNNER, 404, "not installed: transcripts", 404, "not installed: transcripts", False))

    def index_under(**kw):
        with registered(**kw) as (sc, _):
            page = index_html(sc, pages=[])
            return "<h1>Explainers</h1>" in page, 'href="/transcripts"' in page
    case("transcripts: the index heading is exactly <h1>Explainers</h1>, and the index links /transcripts only when a "
         "transcript module is registered AND installed",
         lambda: [index_under(transcripts=None), index_under(source=False), index_under()]
         == [(True, False), (True, False), (True, True)])

    # backlog #966: one "Standing pages" block at the top, from the registered runner's table plus the transcripts
    # registration; the dated list holds only dated pages; an undated page in neither table gets its own list below.
    # ⛔ The expected sets are LITERALS here, never read back from REGENERABLE — and the identity case registers a
    # SECOND table, so a block spelled from the first one's names (or from no table) goes red.
    def _section_hrefs(page, sid):
        m = re.search(rf'<ul id="{sid}">(.*?)</ul>', page, re.S)
        return None if m is None else re.findall(r'href="([^"]+)"', m.group(1))
    _966_pages = [("2026-01-02-brief-new.html", 4.0), ("alpha-page.html", 9.0), ("dashboard.html", 5.0),
                  ("2026-01-01-topic-old.html", 1.0)]

    def sections_966(pages=_966_pages, **kw):
        with registered(**kw) as (sc, _):
            page = index_html(sc, pages=pages)
            pos = [page.find(f'<ul id="{s}">') for s in ("standing", "dated")]
            return (sorted(_section_hrefs(page, "standing") or []), _section_hrefs(page, "dated"),
                    _section_hrefs(page, "undated"), 0 <= pos[0] < pos[1])
    case("966: the Standing block holds EVERY registered page (built or not) and /transcripts, and only those; the "
         "dated list only the dated pages, newest first; an unregistered undated page its own list; block first",
         lambda: sections_966()
         == (["/alpha-page.html", "/beta-page.html", "/transcripts"],
             ["/2026-01-02-brief-new.html", "/2026-01-01-topic-old.html"], ["/dashboard.html"], True))
    case("966 identity: a DIFFERENT registered table changes the block to that table — it is read from the "
         "registration, not spelled in the index",
         lambda: sections_966(extra={_FIX_RUNNER: _runner_source(table={"gamma-page": "fixture-gen-alpha.py"},
                                                                 sources={"gamma-page": []}, timeouts={})})
         == (["/gamma-page.html", "/transcripts"],
             ["/2026-01-02-brief-new.html", "/2026-01-01-topic-old.html"], ["/alpha-page.html", "/dashboard.html"],
             True))
    def dated_placeholder_966(pages):
        with registered() as (sc, _):
            m = re.search(r'<ul id="dated">(.*?)</ul>', index_html(sc, pages=pages), re.S)
        return m is not None and "No dated pages yet." in m.group(1)
    case("966: with no transcripts registered the block has no /transcripts; with no undated stray there is no "
         "undated list, and with no dated page the dated list says so INSIDE the list — and only then",
         lambda: (sections_966(transcripts=None)[0], sections_966(pages=[("alpha-page.html", 9.0)])[1:3],
                  dated_placeholder_966([("alpha-page.html", 9.0)]), dated_placeholder_966(_966_pages))
         == (["/alpha-page.html", "/beta-page.html"], ([], None), True, False))
    def built_966():
        with registered() as (sc, _):
            page = index_html(sc, pages=_966_pages)
        alpha = _dt.datetime.fromtimestamp(9.0).strftime("%Y-%m-%d %H:%M")
        return f"alpha-page</a><span> · {alpha}</span>" in page, "beta-page</a><span> · not built yet</span>" in page
    def standing_text_966(**kw):
        with registered(**kw) as (sc, _):
            m = re.search(r'<ul id="standing">(.*?)</ul>', index_html(sc, pages=[]), re.S)
        return None if m is None else re.sub(r"<[^>]+>", "", m.group(1))
    case("966 r1 (Codex High): a transcripts module REGISTERED but not installed is still in the Standing block, "
         "marked not installed and unlinked; installed it is the link with no such mark; unregistered, absent",
         lambda: [(t is not None and "Transcripts" in t, t is not None and "not installed" in t)
                  for t in (standing_text_966(source=False), standing_text_966(), standing_text_966(transcripts=None))]
         == [(True, True), (True, False), (False, False)])
    case("966: the block names each page with its time when built, and says 'not built yet' when it is not",
         lambda: built_966() == (True, True))

    def passed_through():
        with registered() as (sc, _):
            code, body = drive("GET", "/transcripts")
            return code, body, last.get("ctype"), last.get("headers"), calls(sc)
    case("transcripts: GET /transcripts passes the module's status, body and EVERY header through unchanged",
         lambda: passed_through() == (203, b"<p>fixture transcripts page</p>", "text/html; charset=utf-8",
                                      _FIX_TB_HEADERS, ["page"]))

    def foreign_get():
        with registered() as (sc, _):
            return drive("GET", "/transcripts", origin="https://evil.example")[0], calls(sc)
    case("transcripts: a foreign Origin's GET /transcripts is 403 and never reaches the module",
         lambda: foreign_get() in ((403, []), (403, ["(not loaded)"])))

    def refresh_wiring():
        with registered() as (sc, _):
            ok = drive("POST", "/transcripts/refresh", origin="http://127.0.0.1:7391", payload={"days": 2})
            refused = drive("POST", "/transcripts/refresh", payload={"days": 2})
            foreign = drive("POST", "/transcripts/refresh", origin="https://evil.example", payload={"days": 2})
            return (ok[0], json.loads(ok[1]), refused[0], b"fixture: not this server" in refused[1], foreign[0],
                    calls(sc))
    case("transcripts: a same-origin refresh reaches refresh_response with its body and passes its answer through; "
         "the module's refusal is a 403 that never reaches refresh_response; a foreign Origin never reaches the module",
         lambda: refresh_wiring() == (202, {"ok": True, "fixture": True}, 403, True, 403,
                                      ["refused?", ("refresh", {"days": 2}), "refused?"]))

    def load_fails():
        with registered(source=_transcripts_source(load_error=True)) as (sc, _):
            (g, p) = both_routes()
            return (g[0], b"CANNOT RUN" in g[1] and _FIX_TRANSCRIPTS.encode() in g[1], p[0],
                    "CANNOT RUN" in json.loads(p[1]).get("error", ""))
    case("transcripts: a registered module that raises on load answers both routes 500 CANNOT RUN, naming it",
         lambda: load_fails() == (500, True, 500, True))

    # ⟳ review r5 (Claude R5-CL-B1): registration checks containment only for a file that EXISTS at `start`, so
    # the LOAD re-checks it — a name planted or swapped as a symlink out of scripts/ afterwards is refused with a
    # 500 naming the reason, and the outside module never runs. One case per route in.
    def linked_out_after_start(present):
        with registered(source=None if present else False) as (sc, _):
            outside = sc.parent / "outside"
            outside.mkdir()
            (outside / "t.py").write_text(_transcripts_source())
            name = sc / _FIX_TRANSCRIPTS
            if present:
                name.unlink()
            name.symlink_to(outside / "t.py")
            (g, p) = both_routes()
            return (g[0], b"no longer resolves to a file in scripts/" in g[1], p[0],
                    "no longer resolves to a file in scripts/" in json.loads(p[1] or b"{}").get("error", ""),
                    'href="/transcripts"' in index_html(sc, pages=[]),
                    (outside / "loaded").exists() or (sc / "loaded").exists())
    case("transcripts: a name ABSENT at start, later planted as a symlink to a module OUTSIDE scripts/, is refused "
         "at load — both routes 500 naming the reason, the index does not link it, and the outside module never runs",
         lambda: linked_out_after_start(present=False) == (500, True, 500, True, False, False))
    case("transcripts: a contained module SWAPPED for a symlink OUTSIDE scripts/ before its first load is refused "
         "at load — both routes 500 naming the reason, the index does not link it, and the outside module never runs",
         lambda: linked_out_after_start(present=True) == (500, True, 500, True, False, False))

    # The trust rule for the "transcripts" key: the runner's (a bare name resolving to a regular file IN scripts/),
    # each clause its own trigger. A refusal names the file, and the named module never loads.
    def refused(**kw):
        with registered(**kw) as (sc, name):
            return (isinstance(name, BadRegistration) and "scripts/explainer-pages.json" in str(name),
                    any(p.name == "loaded" for p in sc.parent.rglob("loaded")))
    module = _transcripts_source()
    triggers = {
        "a name with a /": dict(transcripts="a/b.py", extra={"a/b.py": module}),
        "a name with ..": dict(transcripts="../x.py", extra={"../x.py": module}),
        "a name not ending .py": dict(transcripts="x.sh", extra={"x.sh": module}),
        "a name that is not a string": dict(transcripts=3),
        "a DIRECTORY named x.py": dict(transcripts="x.py", source=False, extra={"x.py": None}),
        "a symlink to a module OUTSIDE scripts/": dict(
            transcripts="linked-t.py", extra={"../outside/t.py": module}, links={"linked-t.py": "outside/t.py"}),
        "a key other than runner and transcripts": dict(
            registration=json.dumps({"runner": _FIX_RUNNER, "transcripts": _FIX_TRANSCRIPTS, "x": 1})),
        "transcripts without a runner": dict(registration=json.dumps({"transcripts": _FIX_TRANSCRIPTS})),
    }
    for label, kw in triggers.items():
        case(f"transcripts registration, {label}: BadRegistration naming scripts/explainer-pages.json, and the "
             "named module never loaded",
             lambda kw=kw: refused(**kw) == (True, False))

    def real_send_headers():   # the REAL _send (drive() replaces it), so its loop over `headers` is what is tested
        sent = []
        h = object.__new__(Handler)
        h.send_response = lambda code: sent.append(("status", code))
        h.send_header = lambda k, v: sent.append((k, v))
        h.end_headers = lambda: None
        h.wfile = io.BytesIO()
        h._send(200, b"x", "text/html", headers={"Content-Security-Policy": "default-src 'none'"})
        return ("Content-Security-Policy", "default-src 'none'") in sent, h.wfile.getvalue()
    case("transcripts: the server's _send emits every extra header it is given (the CSP reaches the browser)",
         lambda: real_send_headers() == (True, b"x"))


def _self_test(shard: "str | None" = None) -> int:
    """The suite, inside `fixture_git.isolated()`: every `--self-test` runs isolated (backlog #382). ⟳ backlog #822:
    `--self-test` runs it as SELF_TEST_SHARDS child processes (`_run_shards`), each `--suite-shard I/K@PID` its own
    isolated suite running its share (`shard`, through `_self_test_shard`); at SELF_TEST_SHARDS 1, in this process."""
    import fixture_git
    with fixture_git.isolated():
        return _self_test_spaced(shard)


def _self_test_spaced(shard: "str | None") -> int:
    """The suite in a second isolated folder, made inside one whose name holds spaces: a path that is cut at one is a red
    case on every machine (backlog #1146). The first block removes both; a signal that ends Python without its clean-up
    (a plain SIGTERM) leaves them, as it did before."""
    import fixture_git
    from unittest import mock
    spaced = tempfile.mkdtemp(prefix="serve suite with a space-")
    with mock.patch.object(tempfile, "tempdir", spaced), fixture_git.isolated():
        return _self_test_body(shard) if shard or SELF_TEST_SHARDS == 1 else _run_shards()


# ── backlog #822: the suite runs as K processes, not one ───────────────────────────────────────────────────────
# MEASURED 2026-12-05 on ce26c326: 456 cases in ~127 s locally, 82 s of it CPU (mostly the CLI and git children the
# cases start) and ~42 s waiting (real servers, stand-in listeners, bounded deadlines), against check-plan-code's
# flat 120 s CONTROL limit. Each shard is a whole child process that registers EVERY case over its OWN fixtures
# (its own temporary root, registration and isolation) and runs only the cases whose index i has i % K == I — so
# no two shards share a fixture file, and a case still runs exactly once, after the cases before it in ITS shard.
# K is a constant, never the core count, so which cases share a process is the same on every machine. MEASURED
# 2026-12-05 (465 cases, 12 cores): K=4 ran 43-55 s alone and 58-62 s three at once; K=6 ran 34 s alone and 55-56 s
# three at once. The slowest single case (plan Task 3 behaviour 10, ~13 s) bounds what a larger K can win.
SELF_TEST_SHARDS = 6
SHARD_FLAG = "--suite-shard"
SHARD_SUMMARY = "SHARD-SUMMARY "     # a shard's LAST stdout line: its counts, as JSON
SHARD_SPEC = re.compile(r"(\d+)/(\d+)(?:@(\d+))?")     # I/K, or I/K@PID (the pid of the suite that started it)
SHARD_WATCHDOG_POLL = 0.5      # seconds between a shard's checks that its suite is still alive
SHARD_WATCHDOG_GRACE = 3.0     # seconds a stopped shard gets to unwind its case before it is ended outright


def _shard_of(cases: list, spec: "str | None") -> list:
    """PURE. The cases shard `spec` ("I/K", or "I/K@PID" — the pid of the suite that started it) runs: every index i with
    i % K == I. None runs them all."""
    if spec is None:
        return list(cases)
    i, k = (int(x) for x in spec.partition("@")[0].split("/"))
    if not 0 <= i < k:
        raise ValueError(f"shard {spec}: want 0 <= I < K")
    return [c for j, c in enumerate(cases) if j % k == i]


def _shard_digest(names: list) -> str:
    """PURE. Which suite a shard registered: a digest of every registered case name, in order. Shards that agree
    on it partitioned the SAME list, so the per-shard counts below can be read against one assignment."""
    return hashlib.sha256("\n".join(names).encode()).hexdigest()[:16]


def _is_count(v) -> bool:
    return isinstance(v, int) and not isinstance(v, bool) and v >= 0


def _shard_problem(n: int, k: int, rc: int, raw: str) -> "tuple[dict | None, str | None]":
    """PURE. Shard `n` of `k` exited `rc` with summary JSON `raw`: `(summary, None)` when its counts are possible
    and are exactly ITS assignment — every index i < total with i % k == n (R1-CX-B1) — else `(None, why)`. Read
    against its OWN assignment, never against a sum: one shard's counts never cancel another's. ⚠ The assignment
    is computed here by the rule `_shard_of` states, as an independent copy: a change to one is CANNOT RUN until
    the other follows, never a silent pass."""
    import fixture_git
    try:
        s = json.loads(raw)
    except ValueError:
        return None, "gave impossible counts (its summary is not JSON)"
    if not (isinstance(s, dict) and all(_is_count(s.get(f)) for f in ("total", "ran", "passed", "not_run"))):
        return None, f"gave impossible counts {s!r}"
    if s["passed"] > s["ran"] or s["not_run"] > s["ran"]:
        return None, f"gave impossible counts (passed {s['passed']}, not run {s['not_run']}, ran {s['ran']})"
    if s.get("shard") != f"{n}/{k}":
        return None, f"reported itself as shard {s.get('shard')!r}"
    assigned = len(range(n, s["total"], k))
    if assigned == 0:
        return None, f"was assigned no case ({s['total']} cases over {k} shards)"
    if s["ran"] != assigned:
        return None, f"ran {s['ran']} of the {assigned} cases assigned to it — every case must run exactly once"
    # R2-CX-B1: equal COUNTS can hide a swap (a shard running another's case in place of its own, so one case runs
    # twice and one never). So a shard also reports WHICH cases it ran — `executed`, one [index, name] per case, in
    # the order it ran them — over `names`, every registered case name, and each must be exactly its assignment.
    names, done = s.get("names"), s.get("executed")
    if not (isinstance(names, list) and len(names) == s["total"] and all(isinstance(x, str) for x in names)):
        return None, "gave no case names (its summary must name every registered case, in order)"
    if not (isinstance(done, list) and all(isinstance(e, list) and len(e) == 2 and _is_count(e[0])
                                           and isinstance(e[1], str) for e in done)):
        return None, "gave no case identities (its summary must list each case it ran, as [index, name])"
    want, got = list(range(n, s["total"], k)), [e[0] for e in done]
    if got != want:
        named = lambda i: f"case {i} {names[i]!r}" if i < len(names) else f"case {i} (no such case)"
        stray = next((g for g in got if g not in want or got.count(g) > 1), None)
        lost = next((w for w in want if w not in got), None)
        what = ([f"ran {named(stray)}, not assigned to it or run twice"] if stray is not None else []) + (
            [f"never ran {named(lost)}"] if lost is not None else [])
        return None, (f"{' and '.join(what) or 'ran its cases out of registration order'} — it was assigned "
                      f"every case i < {s['total']} with i % {k} == {n}")
    for i, name in done:
        if names[i] != name:
            return None, f"ran case {i} as {name!r}, but registered case {i} is {names[i]!r}"
    if rc !=fixture_git.suite_rc(s["passed"], s["ran"], s["not_run"]):
        return None, f"exited rc {rc}, which its own counts do not give"
    return s, None


def merge_shards(results: list) -> "tuple[str, str, int, int, int, str | None, int]":
    """PURE. `results` is one (rc, stdout, stderr) per shard, in shard order. Returns (stdout, stderr, passed, ran,
    not_run, problem, rc): each shard's output relayed in order without its summary line, the summed counts,
    `problem` — None, or the first reason the counts cannot be trusted: a shard with no summary line (it crashed —
    its traceback is in the relayed stderr), a shard whose own counts are impossible or are not its assignment or
    do not give its rc (`_shard_problem`), or shards that registered different suites — and the suite's rc:
    `fixture_git.suite_rc` over the sums; with a problem, 2 (CANNOT RUN), except that when every problem is a
    crash, the first crashed shard's positive rc other than NOT_RUN_RC is kept (1 for a traceback). A signal's
    negative rc is 2. A problem is never rc 0."""
    import fixture_git
    k = len(results)
    out, err, passed, ran, not_run, suites, problems, crashed, ran_in, names = [], [], 0, 0, 0, set(), [], [], {}, []
    for n, (rc, so, se) in enumerate(results):
        lines = so.splitlines()
        tail = lines[-1] if lines else ""
        if tail.startswith(SHARD_SUMMARY):
            lines = lines[:-1]
        out.extend(lines)
        if se:
            err.append(se.rstrip("\n"))
        if not tail.startswith(SHARD_SUMMARY):
            crashed.append(rc)
            problems.append(f"shard {n}/{k} gave no summary (rc {rc})")
            continue
        summary, why = _shard_problem(n, k, rc, tail[len(SHARD_SUMMARY):])
        if why is not None:
            problems.append(f"shard {n}/{k} {why}")
            continue
        suites.add((summary["total"], _shard_digest(summary["names"])))
        names = summary["names"]     # one list: the suites check below requires every shard's to be the same
        for i, name in summary["executed"]:
            ran_in.setdefault((i, name), []).append(n)
        passed += summary["passed"]
        ran += summary["ran"]
        not_run += summary["not_run"]
    if not problems and len(suites) != 1:
        problems.append(f"the shards registered different suites ({sorted(t for t, _d in suites)} cases)")
    if not problems:   # R2-CX-B1, the union: every registered case ran in exactly one shard. Implied by each shard
        # running exactly its assignment over one suite (above), and kept as the suite-level statement of it.
        twice = next(((i, nm, ns) for (i, nm), ns in sorted(ran_in.items()) if len(ns) > 1), None)
        never = next((i for i in range(len(names)) if (i, names[i]) not in ran_in), None)
        if twice is not None:
            problems.append(f"case {twice[0]} {twice[1]!r} ran in shards {twice[2]} — every case must run once")
        elif never is not None:
            problems.append(f"case {never} {names[never]!r} ran in no shard — every case must run once")
    if not problems:
        rc = fixture_git.suite_rc(passed, ran, not_run)
    elif len(crashed) == len(problems):
        rc = next((r for r in crashed if r > 0 and r != fixture_git.NOT_RUN_RC), 2)
    else:
        rc = 2
    return "\n".join(out), "\n".join(err), passed, ran, not_run, (problems[0] if problems else None), rc


def _run_partition_cases() -> "tuple[int, int]":
    """R1-CL-H2: the parent runs the PURE partition cases (`_shard_partition_cases`) before it starts a shard, so a
    wrong partition prints its `[FAIL]` exactly once. Returns (passed, ran)."""
    pre: list = []
    _shard_partition_cases(lambda name, fn: pre.append((name, fn)))
    ok = 0
    for name, fn in pre:
        try:
            if fn():
                ok += 1
                print(f"  ok     {name}")
            else:
                print(f"  [FAIL] {name}")
        except Exception as exc:  # noqa: BLE001
            import fixture_git      # backlog #798: `raised` breaks a `": got "` inside the message
            print(f"  [FAIL] {name}: got {fixture_git.raised(exc)!r} want no exception")
    return ok, len(pre)


def _run_shards() -> int:
    """Start SELF_TEST_SHARDS shards of this file at once, wait for all, relay their output in shard order, and
    return the suite's rc over the summed counts (`fixture_git.suite_rc`). The partition is checked FIRST, in this
    process (`_run_partition_cases`): a wrong one starts no shard, rc 1. A shard that crashed is not a pass: its
    rc (1 for a traceback) is returned, or 2 (`merge_shards`). Each shard writes to its OWN temporary files, never
    an inherited pipe, so a caller that kills this process on a timeout is not left waiting on a pipe a shard
    still holds; a shard whose parent is gone stops, inside a case too (`_shard_watchdog`)."""
    pre_ok, pre_ran = _run_partition_cases()
    if pre_ok < pre_ran:
        print("CANNOT RUN — the self-test's shards: the partition is wrong, so no shard was started. NOT CHECKED.",
              file=sys.stderr)
        print(f"self-test: INCOMPLETE — {pre_ok}/{pre_ran} partition cases passed; no shard was started")
        return 1
    k = SELF_TEST_SHARDS
    files, procs = [], []
    claims_root = tempfile.mkdtemp(prefix="serve-claims-root-")     # Codex r1 H1: every shard claims under it
    shard_env = {**os.environ, CLAIMS_ROOT_ENV: claims_root}
    swept: list = []
    try:
        for i in range(k):
            fo, fe = tempfile.TemporaryFile("w+"), tempfile.TemporaryFile("w+")
            files.append((fo, fe))
            procs.append(subprocess.Popen([sys.executable, str(pathlib.Path(__file__).resolve()), SHARD_FLAG,
                                           f"{i}/{k}@{os.getpid()}"], stdin=subprocess.DEVNULL, stdout=fo, stderr=fe,
                                          env=shard_env))
        results = []
        for p, (fo, fe) in zip(procs, files):
            rc = p.wait()
            fo.seek(0)
            fe.seek(0)
            results.append((rc, fo.read(), fe.read()))
    finally:
        swept = end_run(procs, SHARD_WATCHDOG_GRACE, claims_root, files)
    so, se, passed, ran, not_run, problem, rc = merge_shards(results)
    leak = shard_leak_reason(results)     # backlog #863: each shard checked its own servers last
    if leak is None and leak_reason(swept) is not None:
        leak = "a killed or interrupted shard left claimed servers: " + leak_reason(swept)
    if leak is not None:
        # A leak reason reads "got pid 9 …" (`leak_reason`): through `raised` (backlog #798), or the parser's LAST
        # `": got "` falls inside it and cuts LEAK_CASE's name short — PR #720's sweep could not attribute its kills.
        import fixture_git
        print(f"  [FAIL] {LEAK_CASE}: got {fixture_git.raised(RuntimeError(leak), 'LEAK', None)!r} "
              f"want no server left alive")
    else:
        print(f"  ok     {LEAK_CASE}")
    post_ok, post_ran = (leak is None) * 1, 1
    passed, ran = passed + pre_ok + post_ok, ran + pre_ran + post_ran
    if problem is None:      # the suite's rc over the counts the leak check joined (a problem's rc is never 0)
        import fixture_git
        rc = fixture_git.suite_rc(passed, ran, not_run)
    if so:
        print(so)
    if se:
        print(se, file=sys.stderr)
    if not_run:
        print(f"{not_run} cases NOT RUN")
    if problem is not None:
        print(f"CANNOT RUN — the self-test's shards: {problem}. NOT CHECKED.", file=sys.stderr)
        print(f"self-test: INCOMPLETE — {passed}/{ran} passed in the shards that reported; see CANNOT RUN")
        return rc
    print(f"self-test: {passed}/{ran} passed")
    return rc


def end_run(procs: list, grace: float, claims_root: str, files: list) -> list:
    """The suite's cleanup, on every exit from `_run_shards`: end the shards still running (`end_shards`), then end
    what a killed shard's servers left running (`sweep_claims`), then close the shards' output files. Returns the
    sweep's `[(pid, found, left)]`. The root is removed only when the sweep left it empty (backlog #888). Both steps
    run with SIGINT deferred (backlog #888; `end_shards` since r1 X-H2): a second Ctrl-C is delivered after each
    step, never inside one. `end_shards` is bounded by `grace` (SHARD_WATCHDOG_GRACE, 3 s) plus a SIGKILL's reap."""
    swept: list = []
    try:
        with interrupts_deferred():     # backlog #888 r1 X-H2: no stuck shard is left unkilled, nor writing claims
            end_shards(procs, grace)     # backlog #863 P6-1: an interrupted suite lets its shards unwind
    finally:
        try:
            with interrupts_deferred():     # backlog #888: the sweep is not a cancellation point
                swept = sweep_claims(claims_root)      # Codex r1 H1: end what a KILLED shard's servers left running
                with contextlib.suppress(OSError):
                    os.rmdir(claims_root)      # only when empty: a claim not seen gone is never deleted unseen
        finally:
            for fo, fe in files:
                fo.close()
                fe.close()
    return swept


def end_shards(procs: list, grace: float) -> None:
    """Backlog #863 P6-1: end every shard in `procs` that is still running — SIGINT first, so its main thread raises
    KeyboardInterrupt and each `suite_servers()` block unwinds and ends its servers; then, past `grace` seconds,
    SIGKILL (BOUND B2: a killed shard's servers are left; its missing summary makes the suite CANNOT RUN)."""
    live = [p for p in procs if p.poll() is None]
    for p in live:
        with contextlib.suppress(ProcessLookupError):
            p.send_signal(signal.SIGINT)
    deadline = time.monotonic() + grace
    for p in live:
        try:
            p.wait(max(deadline - time.monotonic(), 0))
        except subprocess.TimeoutExpired:
            p.kill()
            p.wait()


def shard_leak_reason(results: list) -> "str | None":
    """PURE. The suite's last case over the shards (`results`: (rc, stdout, stderr) per shard): None only when every
    shard's summary line carries "leak": null — its own last check passed. A shard with no summary, a summary
    without the field, or a field that is not null (a reason) fails it, named."""
    for n, (_rc, so, _se) in enumerate(results):
        lines = so.splitlines()
        tail = lines[-1] if lines else ""
        if not tail.startswith(SHARD_SUMMARY):
            return f"shard {n} gave no summary, so no leak verdict"
        try:
            summary = json.loads(tail[len(SHARD_SUMMARY):])
        except ValueError:
            summary = None
        if not (isinstance(summary, dict) and "leak" in summary):
            return f"shard {n} gave no leak verdict in its summary"
        if summary["leak"] is not None:
            return f"shard {n}: {summary['leak']}"
    return None


def _final_leak_case() -> bool:
    """The last case in ONE process (SELF_TEST_SHARDS 1, or no shards): `last_check` over this process's servers."""
    reason = last_check(_SUITE_SERVERS)
    if reason is not None:
        print(f"    {reason}")
    return reason is None


def _shard_watchdog(parent: int) -> None:
    """R1-CL-M1: a daemon thread that ends this shard when the suite that started it (`parent`) is gone — inside a
    case too, which a check between cases cannot reach. It interrupts the main thread (SIGINT, so a blocking sleep
    or wait returns and the `fixture_git.isolated()` cleanup runs), then ends the process outright after
    SHARD_WATCHDOG_GRACE seconds if the main thread has not unwound."""
    def watch():
        while os.getppid() == parent:
            time.sleep(SHARD_WATCHDOG_POLL)
        signal.pthread_kill(threading.main_thread().ident, signal.SIGINT)
        time.sleep(SHARD_WATCHDOG_GRACE)
        os._exit(2)
    threading.Thread(target=watch, name="shard-watchdog", daemon=True).start()


def _self_test_shard(spec: str) -> int:
    """The internal `--suite-shard I/K[@PID]` dispatch (backlog #822; never `--self-test`, R1-CX-B2): refuses a
    spec that is not I/K with 0 <= I < K, rc 2; arms the watchdog on the suite's pid; then runs this shard's share
    of the suite. A shard stopped by its watchdog is CANNOT RUN, rc 2, and prints no summary."""
    m = SHARD_SPEC.fullmatch(spec)
    if m is None or not int(m[1]) < int(m[2]):
        print(f"FAIL: {SHARD_FLAG} wants I/K or I/K@PID with 0 <= I < K, got {spec!r}", file=sys.stderr)
        return 2
    signal.signal(signal.SIGINT, signal.default_int_handler)
    try:                      # the watchdog inside the `try`: a suite already gone interrupts its own start
        if m[3] is not None:
            _shard_watchdog(int(m[3]))
        return _self_test(spec)
    except KeyboardInterrupt:
        print(f"CANNOT RUN — shard {spec}: the suite that started it is gone; stopped. NOT CHECKED.", file=sys.stderr)
        return 2


def _self_test_body(shard: "str | None" = None) -> int:
    # ⛔ backlog #627: no case may fetch into the REAL repository — the copy guard's suite refusal, armed
    # here, so a case that reaches `serve_state` with the real ROOT gets CANNOT RUN, never a fetch. Armed in
    # the BODY, not the `with` block: check-fixture-git-isolation reads every function that block calls as the
    # isolated suite. Both flags, one per guard (plan Task 2, backlog #762).
    globals()["_COPY_IN_SUITE"] = True
    globals()["_IN_SUITE"] = True
    import tempfile
    ok = 0
    cases: list[tuple[str, Callable[[], object]]] = []
    executed: list = []     # backlog #822 r2 (R2-CX-B1): [index, name] of each case this run executed, in order

    def _run_reload_js(claimed: bool, stale: bool, down: bool = False) -> str:
        """Run RELOAD_JS on a stub page whose span reads "rebuilding…"; return the span's text
        after both polls settle, or a CANNOT RUN string (never equal to any expected value).
        `down`: every fetch rejects and the interval fires twice more, so three polls miss."""
        import json as _j
        js = RELOAD_JS.strip().removeprefix("<script>").removesuffix("</script>")
        stub = ("var span={textContent:'rebuilding\\u2026',a:{},getAttribute:function(k){return k in this.a?this.a[k]:null;},"
                "setAttribute:function(k,v){this.a[k]=String(v);}};"
                "if(CLAIMED)span.setAttribute('data-refresh','rebuilding\\u2026');"
                "var G=globalThis;G.document={getElementById:function(i){return i==='chrome-refresh-say'?span:null;},"
                "querySelectorAll:function(){return [];},addEventListener:function(){},activeElement:null,visibilityState:'visible'};"
                "G.window=G;G.scrollY=0;G.scrollTo=function(){};G.addEventListener=function(){};G.setInterval=function(f){G.tick=f;};"
                "Object.defineProperty(G,'location',{configurable:true,value:{pathname:'/x.html',reload:function(){}}});"
                "G.sessionStorage={getItem:function(){return null;},setItem:function(){},removeItem:function(){}};"
                "G.fetch=function(u){if(DOWN)return Promise.reject(new Error('down'));var t=u.indexOf('/_stale')===0?(STALE?'stale docs/x.md':'fresh'):'r1';"
                "return Promise.resolve({ok:true,text:function(){return Promise.resolve(t);}});};"
                ).replace("CLAIMED", _j.dumps(claimed)).replace("STALE", _j.dumps(stale)).replace("DOWN", _j.dumps(down))
        prog = stub + js + ("\nif(%s){G.tick();G.tick();}" % _j.dumps(down)) + "\nsetTimeout(function(){console.log(JSON.stringify(span.textContent));},50);"
        try:
            r = subprocess.run(["node", "-e", prog], capture_output=True, text=True, timeout=30)
            if r.returncode:
                return f"CANNOT RUN: node rc={r.returncode} {r.stderr.strip()[:160]}"
            return _j.loads(r.stdout.strip().splitlines()[-1])
        except FileNotFoundError:
            return "CANNOT RUN: node is not on PATH — treat this as NOT RUN"
        except Exception as e:
            return f"CANNOT RUN: {e}"

    def case(name, fn):
        cases.append((name, fn))

    with tempfile.TemporaryDirectory() as td:
        root = pathlib.Path(td)
        # fix-493 r1: a Refresh timeout writes a failed-rebuild marker beside `generated_page` — in the suite, here.
        globals()["GENERATED_DIR"] = root / "generated"
        (root / "generated").mkdir()
        # plan Task 4 (backlog #762, spec §5 *Server self-test*): the tables are the registered runner's, and the
        # suite registers its OWN — never the install's `scripts/explainer-pages.json`, so it runs where no runner
        # and no generator is installed. The real table's four pages are asserted by the runner's suite. It lives
        # in `root`, so it outlasts every case. RESOLVED, as `SCRIPTS` is: a Refresh press runs the runner's resolved
        # path, and the argv cases compare it with `PAGE_RUNNER` (a temporary directory may sit behind a link).
        _pages_scripts = _fixture_registration(root.resolve() / "registered")
        _pages_repo = _pages_scripts.parent
        register_pages(_pages_scripts)
        (root / "a.html").write_text("a")
        (root / "b.html").write_text("b")
        os.utime(root / "a.html", (1, 1))          # a is OLDER
        os.utime(root / "b.html", (9_000_000, 9_000_000))
        (root / "secret.env").write_text("nope")
        (root / "notes.md").write_text("ok")

        # path safety — the property that keeps private source private
        case("serves a plain html name", lambda: safe_path("/a.html", root) == (root / "a.html").resolve())
        case("serves an allowed .md", lambda: safe_path("/notes.md", root) is not None)
        case("refuses a non-servable extension", lambda: safe_path("/secret.env", root) is None)
        case("refuses traversal with ..", lambda: safe_path("/../../etc/passwd", root) is None)
        case("refuses ENCODED traversal", lambda: safe_path("/%2e%2e/%2e%2e/etc/passwd", root) is None)
        case("refuses an absolute-looking escape", lambda: safe_path("//etc/passwd", root) is None)
        case("refuses the bare root path", lambda: safe_path("/", root) is None)
        case("ignores a query string", lambda: safe_path("/a.html?x=1", root) is not None)
        case("ignores a fragment", lambda: safe_path("/a.html#s3", root) is not None)
        # ⛔ BACKLOG #87 — A NUL BYTE MUST NOT ESCAPE THE RESOLVER.
        # MEASURED 2026-09-02: `GET /_stale?p=%00` gave curl exit 52 ("empty
        # reply from server") and Python `RemoteDisconnected` — the socket was
        # dropped with no status line. Cause: `ValueError: embedded null byte`
        # raised by `(root / raw).resolve()`, which sat OUTSIDE this function's
        # own `try`, escaping a handler whose `except` wraps only the stat calls.
        # ⚠ IT IS A CLASS, NOT AN INSTANCE, AND THAT DECIDED WHERE THE FIX GOES.
        # `/_stale?p=%00`, `/_rev?p=%00`, `/%00` and `/dashboard%00` all behaved
        # identically, and `/_rev` resolves through `resolve_page` rather than
        # calling `safe_path` directly (pinned by the branch-source case below).
        # Patching one handler would have left three broken; making RESOLUTION
        # total fixes every caller at once.
        # ⚠ Every other hostile input in that sweep failed CLOSED to `fresh` —
        # traversal, empty `p`, wrong case, an embedded query, a space. `fresh`
        # is the safe direction: this endpoint raises a banner, and a false
        # banner teaches the reader to ignore true ones.
        case("a raw NUL byte does not escape safe_path",
             lambda: safe_path("/\x00.html", root) is None)
        case("an ENCODED NUL byte does not escape safe_path",
             lambda: safe_path("/%00.html", root) is None)
        case("a NUL byte does not escape resolve_page either",
             lambda: resolve_page("/\x00", root) is None)

        # newest-first, which is the whole point of /latest
        # ⛔ THE THIRD FIXTURE IS THE CASE — r2 LOW 12. With only `a.html` (older) and `b.html`
        # (newer), reverse-by-NAME and reverse-by-MTIME give the same answer, so `key=p.stat()
        # .st_mtime` -> `key=p.name` passed **167/167** and the case's name was about mtime.
        # `z-oldest.html` sorts LAST by name and is the OLDEST, so the two orders now disagree.
        (root / "z-oldest.html").write_text("z")
        os.utime(root / "z-oldest.html", (0, 0))
        case("orders newest first",
             lambda: [p.name for p in explainers(root)] == ["b.html", "a.html", "z-oldest.html"])
        # ⟲ 2026-08-21: this case used to read `latest_target(root) == "/b.html"`, and it broke the
        # moment /latest learned to skip undated pages — `a.html`/`b.html` are undated, so BOTH are
        # standing. The old assertion is now covered, with real dated names, by the ⭐ case below;
        # what this one now pins is the other half of the same rule.
        case("/latest ignores a directory of undated pages entirely",
             lambda: latest_target(root) is None)
        case("index lists both", lambda: "a.html" in index_html(root) and "b.html" in index_html(root))

        # STANDING pages: a fixed URL that must not disturb /latest. `a.html` and `b.html` above are
        # themselves undated, so name the dated ones explicitly rather than relying on those.
        dated = root / "dated"
        dated.mkdir()
        (dated / "2026-08-20-brief-old.html").write_text("old")
        (dated / "2026-08-21-brief-new.html").write_text("new")
        (dated / "backlog-table.html").write_text("standing")
        os.utime(dated / "2026-08-20-brief-old.html", (1, 1))
        os.utime(dated / "2026-08-21-brief-new.html", (2, 2))
        os.utime(dated / "backlog-table.html", (9_000_000, 9_000_000))   # NEWEST on disk
        case("a dated filename is not standing",
             lambda: not is_standing(dated / "2026-08-21-brief-new.html"))
        case("an undated filename is standing", lambda: is_standing(dated / "backlog-table.html"))
        case("⭐ regenerating a standing page does NOT steal /latest",
             lambda: latest_target(dated) == "/2026-08-21-brief-new.html")
        case("a standing page is still listed on the index",
             lambda: "backlog-table.html" in index_html(dated))

        # FRAGMENTS: a composer's input, not a page. brief-compose writes `<page>.fragment.html`
        # beside `<page>.html` with the SAME date prefix and the same mtime, so before this fix both
        # were dated, both survived the standing filter, and `sorted(reverse=True)` on equal keys
        # was decided by glob order. MEASURED before the fix, on a tie:
        #   /latest -> /2026-09-05-brief-x.fragment.html
        # ⚠ THE TIE IS THE WHOLE CASE. Give the fragment a STRICTLY NEWER mtime and it would win
        # even with a correct date filter, so the case would pass for the wrong reason; give it an
        # older one and it could never have won, so the case proves nothing. Equal mtimes are the
        # only setting in which this discriminates, and they are also what actually happens.
        frags = root / "frags"
        frags.mkdir()
        _pg = frags / "2026-09-05-brief-x.html"
        _fr = frags / "2026-09-05-brief-x.fragment.html"
        _pg.write_text("composed page, has the Ask tray")
        _fr.write_text("raw fragment, no chrome and no tray")
        os.utime(_pg, (5_000_000, 5_000_000))
        os.utime(_fr, (5_000_000, 5_000_000))          # EXACT tie — as brief-compose leaves them
        case("⭐ a fragment does NOT steal /latest from the page it belongs to, on an mtime tie",
             lambda: latest_target(frags) == "/2026-09-05-brief-x.html")
        case("...and the fragment is not offered on the index either",
             lambda: "fragment" not in index_html(frags))
        # ⚠ COMPARE RESOLVED PATHS. safe_path resolves, and on darwin a tempdir under /var resolves
        # to /private/var — so comparing against the unresolved `_fr` fails on correct behaviour.
        # This case failed exactly that way when first written; the assertion was wrong, not the fix.
        case("...but it is still SERVABLE by direct path — the composer reads it by name",
             lambda: resolve_page("/2026-09-05-brief-x.fragment.html", frags) == _fr.resolve())
        case("is_fragment names the suffix, not merely the word",
             lambda: is_fragment(pathlib.Path("a.fragment.html"))
             and not is_fragment(pathlib.Path("fragment-notes.html")))
        case("⭐ /backlog-table resolves to backlog-table.html",
             lambda: resolve_page("/backlog-table", dated) == (dated / "backlog-table.html").resolve())
        case("an extensionless path for a file that does not exist is None",
             lambda: resolve_page("/no-such-page", dated) is None)
        case("the .html form still works directly",
             lambda: resolve_page("/backlog-table.html", dated) == (dated / "backlog-table.html").resolve())
        case("the fallback does NOT rescue a rejected extension",
             lambda: resolve_page("/secret.env", root) is None)
        case("the fallback cannot be used to traverse",
             lambda: resolve_page("/../../etc/hosts", dated) is None)

        # ─── /_stale: is the page BEHIND its source? (2026-09-02) ───────────────
        # ⛔ THE COVERAGE RULE, and the reason PAGE_SOURCES is allowed to be a second
        # dict at all. Two maps of the same pages drift — that is what
        # check-vocabulary-collisions.py exists to catch — so the drift is asserted
        # instead of trusted. A page you can rebuild but cannot check for
        # staleness is exactly the silent gap this whole change is closing.
        # ⟳ explain wave 1 plan Task 4 (review r1 L2): these three now read the suite's OWN registered
        # fixture tables, so they say so — the INSTALL's real tables are held to the same rule by
        # `regen-pages.py`'s case "the real page tables are the runner's own: …", which owns them.
        case("⭐ the suite's REGISTERED fixture table: every regenerable page declares where it is built FROM",
             lambda: sorted(PAGE_SOURCES) == sorted(REGENERABLE))
        case("...and every fixture source is a real file in the fixture repo, or a DIR_SOURCES directory",
             lambda: unwatchable(PAGE_SOURCES, _pages_repo) == [])
        # ⛔ THE EXEMPTION IS EXPLICIT, AND IT CANNOT SPREAD. The file-only case above passes
        # VACUOUSLY on an empty list, so emptiness itself is pinned: exactly the pages named in
        # STALE_EXEMPT have no sources, and each exemption states its reason.
        case("...and in the fixture table an EMPTY source list is exactly the STALE_EXEMPT set, each with a reason",
             lambda: (sorted(k for k, v in PAGE_SOURCES.items() if not v), sorted(STALE_EXEMPT),
                      all(STALE_EXEMPT.values())) == ([], [], True))
        # ⟳ plan Task 4: the "not regenerable" clauses of this case and of 15.15 asserted the REAL table, which
        # is the runner's now — `regen-pages.py`'s suite holds it equal to the four live pages. These cases keep
        # what the server decides by NAME (`RETIRED_FILES`).
        case("⛔ backlog #389: the retired work-lines page's urls go to the archive",
             lambda: [retired_target(u, REPO / "docs" / "explainers")
                      for u in ("/work-lines", "/work-lines.html", "/goal-tree")]
             == ["/work-lines-archive", "/work-lines-archive", None])
        case("...and a live page's url is not redirected",
             lambda: retired_target("/goals", REPO / "docs" / "explainers") is None)
        # dashboard-retire S3, Task 15 (15.15): the dashboard page is retired like work-lines was, so
        # every url it had answers with the archive record, never a 404 and never a stale copy.
        case("15.15 the retired dashboard page's urls go to its archive record",
             lambda: [retired_target(u, REPO / "docs" / "explainers")
                      for u in ("/dashboard", "/dashboard.html", "dashboard.html")]
             == ["/dashboard-archive"] * 3)
        # ⟳ explain wave 1, plan Task 9 (spec §8 Q7-A): the two cases that read this repository's tracked archive
        # records moved, under their names, to `regen-pages.py`'s suite. This suite builds its own archive records
        # (`archive_round_trip`, below), so it runs every case in a tree that holds only the wave-1 set.

        # ⚠ THE SHIPPED FUNCTION, not a copy of its rule. See `stale_verdict`'s docstring:
        # the first draft defined the comparison again right here, which would have kept
        # passing after the handler changed.
        case("a source newer than the page is STALE",
             lambda: stale_verdict(100, 200) == "stale")
        case("a source older than the page is fresh",
             lambda: stale_verdict(200, 100) == "fresh")
        case("equal timestamps are fresh, not stale",
             lambda: stale_verdict(100, 100) == "fresh")

        # ⛔ /_rev USED TO RESOLVE `p` THROUGH safe_path DIRECTLY, SO LIVE RELOAD NEVER FIRED ON A
        # STANDING PAGE. MEASURED 2026-08-29: `/dashboard` served 200; `/_rev?p=/dashboard` 404'd
        # forever (only the `.html` form resolved) — two resolvers for one concern, agreeing on a
        # dated page's URL and disagreeing on exactly the shape every standing page uses. The fix
        # routes `/_rev` through resolve_page — the SAME function the page GET already uses —
        # which the cases just above already prove: applies the `.html` fallback (so a standing
        # page agrees with the GET by construction) and still rejects `/secret.env` and
        # `/../../etc/hosts` exactly as safe_path does, so this is not a new stat() oracle.
        #
        # Assert on the MECHANISM, not a hardcoded page name — the defect was never "the wrong
        # answer for /dashboard specifically", so pin the call site: a mutation reverting `/_rev`
        # to `safe_path` must go red here.
        # ⛔ LAZY — r4 Medium, the same construction-level contract fixed for `_arm`/`_both`.
        # `.split(marker, 1)[1]` raises IndexError when the marker moves, and a raise OUT HERE
        # aborts the suite with no `[FAIL]` line, so `check-plan-code` sees a red suite with
        # nothing attributable. Inside the thunk, `case()` catches it and prints the line.
        def _rev_branch_src():
            src = inspect.getsource(Handler.do_GET)
            return src.split('if path == "/_rev":', 1)[1] \
                      .split('if path.startswith("/src/"):', 1)[0]
        case("/_rev resolves THROUGH resolve_page — agrees with the page GET by construction",
             lambda: "resolve_page(" in _rev_branch_src()
                     and "safe_path(" not in _rev_branch_src())

        # the daemon's own log lives in ROOT and must never be reachable over http
        (root / SERVE_LOG).write_text("access lines")
        case("the daemon's log is inside ROOT but NOT servable",
             lambda: (root / SERVE_LOG).is_file() and safe_path("/" + SERVE_LOG, root) is None)
        case("the daemon's log is not mistaken for an explainer",
             lambda: SERVE_LOG not in [p.name for p in explainers(root)])
        # ⛔⛔ CONTAINMENT, ASSERTED AT `safe_path` ITSELF AND OVER A REAL ESCAPE TARGET — r1
        # MEDIUM 3, and the case exists because the reviewer's proposed fix for it did not work.
        # The finding was right: the entry for "containment tested before resolving" named a case
        # about NUL bytes, while the two cases whose names say *traversal* were UNCHANGED by that
        # mutation — they pass because `passwd` has no suffix, so `SERVABLE` rejects them before
        # containment is ever consulted. Its suggested repair was to point the entry at the `/src/`
        # escape case instead. MEASURED: that case dies by `ValueError` under the mutation, so its
        # parsed name carries a machine-specific temp path and attributes to nothing — the exact
        # bound corrected three screens up, refuting the fix proposed in the same review that
        # measured the bound. *A filed finding's proposed fix is a hypothesis.*
        #
        # ⚠ SO THE TARGET MUST BE SERVABLE AND MUST REALLY EXIST OUTSIDE THE ROOT. A `.md` file one
        # level up gets past the suffix allowlist, so containment is the ONLY thing that can refuse
        # it — which is what makes this case about containment rather than about the allowlist.
        _outside = root / "sp-outside.md"
        _outside.write_text("# not yours\n")
        _inner = root / "sp-inner"
        _inner.mkdir()
        (_inner / "ok.md").write_text("# fine\n")
        case("safe_path refuses a traversal to a SERVABLE file that really exists outside the root",
             lambda: safe_path("/../sp-outside.md", _inner) is None)
        case("…while the same root still serves its own file",
             lambda: safe_path("/ok.md", _inner) == (_inner / "ok.md").resolve())
        # ⛔⛔ THE `.env*` EXCLUSION IS LOAD-BEARING FOR A SECURITY JUDGEMENT AND HAD NO CASE —
        # found 2026-09-16 by seeding this file's mutation manifest (backlog #122). The reach
        # comment at `:240` rests its "not judged a security finding" verdict partly on
        # *"`SERVABLE` excludes `.env*` by suffix"*, and **MEASURED: adding `.local` to `SERVABLE`
        # passed 144/144** — `/src/.env.local` would have become servable with nothing going red.
        # ⚠ ASSERTED THROUGH `safe_path`, NOT AGAINST THE SET, because the claim is about what is
        # REACHABLE: a case reading `".local" not in SERVABLE` re-states the constant instead of
        # testing the rule, and would pass if the suffix check were deleted entirely.
        for _secret in (".env", ".env.local", ".env.production"):
            (root / _secret).write_text("SUPABASE_SERVICE_ROLE_KEY=nope\n")
            case(f"a real {_secret!r} in the root is NOT servable — the exclusion the reach "
                 f"comment's security verdict rests on",
                 lambda s=_secret: (root / s).is_file() and safe_path("/" + s, root) is None)

        standing_only = root / "standing"
        standing_only.mkdir()
        (standing_only / "backlog-table.html").write_text("s")
        case("/latest is None when only standing pages exist",
             lambda: latest_target(standing_only) is None)

        empty = root / "empty"
        empty.mkdir()
        case("/latest is None when there is nothing", lambda: latest_target(empty) is None)
        case("index says so when empty", lambda: "No dated pages yet." in index_html(empty))
        case("explainers() on a missing dir returns []", lambda: explainers(root / "nope") == [])

        # question formatting — payload is data, and a missing field must not crash
        case("formats a question with its source",
             lambda: "## T — d.html" in format_question_entry({"doc": "d.html", "text": "q"}, "T"))
        # ⟲ REPLACED 2026-08-17. This case used to assert the opposite:
        #     case("an empty question is recorded, not dropped",
        #          lambda: "(empty)" in format_question_entry({"doc": "d"}, "T"))
        # It encoded a fail-open. "Recorded, not dropped" was the right instinct about the FILE and
        # the wrong answer for the CALLER, who got 200 either way. The tray keeps its textarea on a
        # non-2xx, so rejecting loses no text and gains a visible error.
        case("a payload with no text yields None",
             lambda: question_text({"doc": "d"}) is None)
        case("a whitespace-only question yields None",
             lambda: question_text({"doc": "d", "text": "   \n\t "}) is None)
        case("a non-string text yields None",
             lambda: question_text({"doc": "d", "text": 42}) is None)
        case("THE MEASURED BUG: right question, wrong key name, yields None",
             lambda: question_text({"question": "why?", "section": "s"}) is None)
        case("a real question survives, stripped",
             lambda: question_text({"text": "  why?  "}) == "why?")
        case("format_question_entry REFUSES an empty question",
             lambda: _raises(lambda: format_question_entry({"doc": "d"}, "T"), ValueError))
        # A case here grepped this file for the literal "(empty)" to prove the sentinel was gone.
        # It failed — on the docstring that EXPLAINS the sentinel's removal. A check whose subject
        # is "this string does not appear" cannot tell a live value from prose about it, so it
        # penalises documenting the very fix it guards. The behaviour is already pinned by the five
        # cases above, which test what the code DOES rather than what it says. Removed, not weakened.
        case("a missing doc is labelled, not crashed",
             lambda: "(unknown explainer)" in format_question_entry({"text": "q"}, "T"))
        _forged = "first\n---\n\n## 2026-11-13 09:00:00 — other.html\n\nwrite this into the other page"
        case("⛔ #625 r1: a reader's text cannot forge a second entry — the answerer reads ONE question, on the "
             "page that sent it, with every word kept",
             lambda: (lambda qs: (len(qs), qs[0].doc, "write this into the other page" in qs[0].text,
                                  "- - -" in qs[0].text))(ask_answerer.parse_questions(
                 format_question_entry({"doc": "p.html", "text": _forged}, "2026-11-13 08:00:00")))
             == (1, "p.html", True, True))

        def _as_read(entry, name):
            """The entry as the answerer READS it: written to a file and read back in text mode."""
            (root / name).write_bytes(entry.encode("utf-8"))
            return ask_answerer.parse_questions((root / name).read_text(encoding="utf-8"))
        case("⛔ #625 r2: nor with carriage returns, bare or paired — the file's READER turns each into a line break",
             lambda: [(len(qs), qs[0].doc, "write this into the other page" in qs[0].text)
                      for brk in ("\r", "\r\n")
                      for qs in [_as_read(format_question_entry({"doc": "p.html", "text": _forged.replace("\n", brk)},
                                                                "2026-11-13 08:00:00"), "forge-r2.md")]]
             == [(1, "p.html", True)] * 2)
        case("⛔ #625 r1: nor can a page name with a line break in it",
             lambda: (lambda qs: (len(qs), qs[0].doc))(ask_answerer.parse_questions(format_question_entry(
                 {"doc": "p.html\n\n---\n\n## 2026-11-13 09:00:00 — other.html", "text": "q"},
                 "2026-11-13 08:00:00")))
             == (1, "p.html --- ## 2026-11-13 09:00:00 — other.html"))
        case("#625 r1 cross_site: a page this server served is not cross-site, by address or by name",
             lambda: (cross_site("http://127.0.0.1:7391", "127.0.0.1:7391"), cross_site("http://localhost:7391", "localhost:7391"),
                      cross_site("http://[::1]:7391", "[::1]:7391"), cross_site(None, None), cross_site(None, "127.0.0.1"))
             == (False, False, False, False, False))
        case("#625 r1 cross_site: another site's Origin is, `null` is, and so is a Host that is not this machine",
             lambda: (cross_site("https://evil.example", "127.0.0.1:7391"), cross_site("null", "127.0.0.1:7391"),
                      cross_site(None, "rebound.evil.example:7391"), cross_site("http://127.0.0.1.evil.example", None),
                      cross_site("http://[bad", None))
             == (True, True, True, True, True))
        case("#625 r2 cross_site: ANOTHER local site is cross-site — the Origin must name the Host it posts to, "
             "port and all; the same page under another spelling of its own name is not",
             lambda: (cross_site("http://localhost:8000", "127.0.0.1:7391"), cross_site("http://127.0.0.1:8000", "127.0.0.1:7391"),
                      cross_site("http://localhost:7391", "127.0.0.1:7391"), cross_site("http://127.0.0.1:7391", None),
                      cross_site("http://LOCALHOST:7391", "localhost:7391"), cross_site("http://127.0.0.1:7391", " 127.0.0.1:7391 "))
             == (True, True, True, True, False, False))

        # liveness helpers
        case("pid_alive(None) is False", lambda: pid_alive(None) is False)
        case("pid_alive on this process is True", lambda: pid_alive(os.getpid()) is True)

        # live reload — change detection, and the injected client.
        # ⚠ IN ITS OWN SUBDIRECTORY, NOT `root`. The first draft put rev.html straight in root and
        # broke "orders newest first", because explainers() globs root/*.html and the fixture became
        # a third page. An instrument must not perturb the fixtures its neighbours assert on — the
        # same lesson the mutation harness taught this repo when it rewrote tracked files.
        rev_dir = root / "revfix"
        rev_dir.mkdir()
        rev_file = rev_dir / "rev.html"
        rev_file.write_text("one")
        os.utime(rev_file, (5_000, 5_000))
        # ⛔ NOT LAZY — AND TRYING TO MAKE IT LAZY IS HOW I LEARNED WHY. This value is a SNAPSHOT
        # taken before the file changes; a lambda re-reads it afterwards and the later
        # "revision changed" cases become vacuously false. Measured: 129/131, two cases red.
        # The construction-level hazard is real all the same — a `revision()` that raises would
        # abort the suite with no `[FAIL]` line — so the raise becomes a VALUE instead, which
        # keeps the snapshot and still reports through the runner.
        try:
            rev_before = revision(rev_file)
        except Exception as _e:  # noqa: BLE001
            rev_before = f"UNREADABLE: {type(_e).__name__}: {_e}"
        case("revision is stable when nothing changes",
             lambda: revision(rev_file) == rev_before)

        def _rewrite_same_mtime_different_size():
            # THE REASON SIZE IS IN THE REVISION. A rewrite inside one clock tick has an identical
            # mtime; without size the page would never learn an answer had been posted.
            rev_file.write_text("one-plus-more")
            os.utime(rev_file, (5_000, 5_000))          # force the mtime back to identical
            return revision(rev_file) != rev_before
        case("revision changes on a same-mtime rewrite (size is load-bearing)",
             _rewrite_same_mtime_different_size)

        def _rewrite_later():
            rev_file.write_text("two")
            os.utime(rev_file, (9_999, 9_999))
            return revision(rev_file) != rev_before
        case("revision changes when the file is rewritten later", _rewrite_later)

        # The client is a STRING constant, so its guards can be asserted without a browser. These
        # are shape checks, not behaviour — the behaviour was driven in a real browser on 2026-08-18.
        case("reload client guards the half-typed question (#qbox)",
             lambda: "qbox" in RELOAD_JS and "busyTyping" in RELOAD_JS)
        case("reload client preserves scroll across the reload",
             lambda: "sessionStorage" in RELOAD_JS and "scrollY" in RELOAD_JS)
        case("reload client establishes a baseline before it can reload",
             lambda: "mine === null" in RELOAD_JS)
        case("reload client asks /_rev — has the output CHANGED?",
             lambda: "/_rev?p=" in RELOAD_JS)
        # ⛔ THE CASE ABOVE WAS NAMED "/_rev, the only endpoint added" AND WAS THE ONLY ASSERTION
        # ABOUT THE CLIENT'S ENDPOINTS. Deleting the entire /_stale poll left it green, and its
        # name had been false since the moment /_stale shipped. Codex half, PR #209 round 1 (Low).
        case("reload client also asks /_stale — is the output BEHIND its source?",
             lambda: "/_stale?p=" in RELOAD_JS)
        case("both questions are asked at every trigger, not just one",
             lambda: "poll(); pollStale();" in RELOAD_JS)
        # ⛔ THE PROPERTY, NOT THE TOKENS THE FIX HAPPENED TO INTRODUCE. The High in round 1 was
        # that poll()'s success blanked a status line it SHARED with pollStale() — so whichever
        # promise settled last won, and the stale warning was erased (measured in Chrome:
        # survived 2 of 6). Asserting "serverMsg exists" alone would defend only this fix's
        # deletion; asserting that NOTHING blanks the whole line defends the invariant against
        # the next writer too.
        #
        # ⚠ CODE ONLY, AND THE FIRST DRAFT OF THIS CASE FAILED FOR EXACTLY THE RIGHT REASON.
        # Written as a plain substring test over RELOAD_JS it went red — not on code, but on the
        # COMMENTS above that quote the old call while explaining why it is gone. A check about
        # code that prose can satisfy is measuring the wrong population; this one strips line
        # comments first. `_stale_no_url_literals` below guards the strip's one precondition.
        # ⛔ BEHAVIOUR, RUN UNDER NODE — backlog #502. The client blanked the Refresh button's
        # "rebuilding…" 0.85 s into a 7.9 s rebuild (measured in Chrome), so a click looked dead.
        # A substring check cannot see that: the defect was a correct-looking render() meeting a
        # writer in ANOTHER file. So this runs the real RELOAD_JS against a stub page, twice from
        # one start — span claimed by the Refresh button, and not — and reads the span after both
        # polls settle. The unclaimed world must still be blanked or warned, or the claim test
        # would pass on a client that never writes at all.
        case("a Refresh claim survives both polls; an unclaimed span is still the polls' (run)",
             lambda: _run_reload_js(claimed=True, stale=False) == "rebuilding\u2026"
                     and _run_reload_js(claimed=True, stale=True) == "rebuilding\u2026"
                     and _run_reload_js(claimed=False, stale=False) == ""
                     and _run_reload_js(claimed=False, stale=True).startswith("docs/x.md has changed")
                     # r1 CODEX MEDIUM: the claim must NOT outrank an unreachable server
                     and _run_reload_js(claimed=True, stale=True, down=True).startswith("server not responding"))
        case("no poll clears the whole status line; each owns its own state",
             lambda: "say('')" not in _js_code_only(RELOAD_JS)
                     and "serverMsg" in RELOAD_JS and "staleMsg" in RELOAD_JS)
        # ⛔ THE PRECONDITION OF THE STRIP ABOVE, ASSERTED RATHER THAN ASSUMED — AND THE FIRST
        # VERSION OF IT WAS ITSELF TOO WEAK. It read `"://" not in RELOAD_JS`, which names one
        # EXAMPLE (a URL) rather than the failure CLASS. Round 2 of the PR #209 review proved
        # the gap: `var path = '//local'; say('')` contains no `://`, so that guard stayed
        # green while `_js_code_only` truncated the line to `var path = '` — deleting a
        # `say('')` that had just reintroduced the round-1 High. The regression case above
        # would have passed over the exact defect it exists to catch.
        case("_js_code_only is sound here: no line's first '//' sits inside a string literal",
             lambda: _js_strip_is_sound(RELOAD_JS))
        # The falsifier for the guard itself: the round-2 counterexample must be REJECTED, and
        # an ordinary trailing comment must still be ACCEPTED. Without this pair the predicate
        # could return a constant and nothing would notice.
        case("that soundness check REJECTS the round-2 counterexample and ACCEPTS real code",
             lambda: _js_strip_is_sound("var path = '//local'; say('')") is False
                     and _js_strip_is_sound("var a = '';   // owned by poll()") is True)
        # ⛔ THE DEFECT THE FIRST VERSION SHIPPED WITH. An interval alone is throttled to ~1/min in a
        # HIDDEN tab, which is the only state that matters here: the reader asks, switches away, and
        # comes back. Reported by the reader 2026-08-18 — "I had to manually refresh".
        case("reload client polls when the tab BECOMES VISIBLE, not on a timer alone",
             lambda: "visibilitychange" in RELOAD_JS and "visibilityState === 'visible'" in RELOAD_JS)
        case("reload client polls on window focus",
             lambda: "addEventListener('focus'" in RELOAD_JS)
        case("reload client polls on pageshow (bfcache restore)",
             lambda: "'pageshow'" in RELOAD_JS)
        # COUNT, not presence: "restoreDetails()" is a substring of its own definition
        # (`function restoreDetails()`), so a presence check stays green even after the CALL that
        # invokes it is deleted. >= 2 requires both the definition and at least one call site.
        case("reload client defines and CALLS saveDetails",
             lambda: RELOAD_JS.count("saveDetails()") >= 2)
        case("reload client defines and CALLS restoreDetails",
             lambda: RELOAD_JS.count("restoreDetails()") >= 2)
        case("reload client keys folds on id, never on position",
             lambda: "details[id]" in RELOAD_JS and "String(i)" not in RELOAD_JS)

    # --- md_render: one case per construct COUNTED in the corpus, so a regression in the least
    # frequent one (strikethrough, 18 occurrences) fails as loudly as the most frequent.
        case("md: heading", lambda: "<h2>T</h2>" in md_render("## T"))
        case("md: bold", lambda: "<strong>x</strong>" in md_render("**x**"))
        case("md: italic", lambda: "<em>x</em>" in md_render("*x*"))
        case("md: strikethrough", lambda: "<del>old</del>" in md_render("~~old~~"))
        case("md: code span", lambda: "<code>a b</code>" in md_render("`a b`"))
        case("md: link", lambda: '<a href="/x">t</a>' in md_render("[t](/x)"))
        case("md: javascript: href is neutered",
             lambda: 'href="#"' in md_render("[x](javascript:alert(1))"))
        case("md: data: href is neutered",
             lambda: 'href="#"' in md_render("[x](data:text/html,<script>)"))
        case("md: https and relative survive",
             lambda: 'href="https://a.example/b"' in md_render("[a](https://a.example/b)")
                     and 'href="./x.md"' in md_render("[a](./x.md)"))
        case("md: quote cannot break the href attribute",
             lambda: "onmouseover=" not in md_render('[x](a"onmouseover=alert(1))').split(">")[0])
        case("md: table", lambda: "<th>a</th>" in md_render("| a |\n|---|\n| 1 |"))
        case("md: ESCAPED pipe is not a column",
             lambda: md_render("| a | b |\n|---|---|\n| x \\| y | z |").count("<td>") == 2)
        case("md: blockquote", lambda: "<blockquote>" in md_render("> q"))
        case("md: nested quote", lambda: md_render("> > deep").count("<blockquote>") == 2)
        case("md: bullet list", lambda: "<li>one</li>" in md_render("- one"))
        case("md: ordered list", lambda: "<ol>" in md_render("1. one"))
        case("md: rule", lambda: "<hr>" in md_render("---"))
        case("md: fenced code kept verbatim", lambda: "**not bold**" in md_render("```\n**not bold**\n```"))
        case("md: PLACEHOLDER survives escaping", lambda: "&lt;ws&gt;" in md_render("a <ws> b"))
        case("md: no emphasis inside code", lambda: "<strong>" not in md_render("`a **b** c`"))

        # ── the source root ──────────────────────────────────────────────────────────────────
        # ⚠ `src_root` HAD NO CASES AT ALL, and that is the whole story of 2026-09-12: `/src/`
        # served nothing for four days, 55 dead links on /goals, while this suite ran green.
        # An untested function that returns None is indistinguishable from one that works.
        def with_env(value, fn):
            """Call fn with SRC_ROOT_ENV set to `value`, or REMOVED when value is None.

            Restores the previous value in a `finally` — the runner calls each case exactly
            once, but a case that leaks env state would corrupt the cases after it, and that
            is a failure mode this project has paid for in other harnesses."""
            prev = os.environ.get(SRC_ROOT_ENV)
            if value is None:
                os.environ.pop(SRC_ROOT_ENV, None)
            else:
                os.environ[SRC_ROOT_ENV] = value
            try:
                return fn()
            finally:
                if prev is None:
                    os.environ.pop(SRC_ROOT_ENV, None)
                else:
                    os.environ[SRC_ROOT_ENV] = prev

        # THE REGRESSION CASE. Delete the fallback and this one goes red by itself.
        # ⟳ `.root` since the r3 redesign: `src_root` now returns an OBSERVATION, not a path.
        case("src_root: UNSET falls back to the repo this file lives in",
             lambda: with_env(None, src_root).root == REPO)
        case("src_root: empty string is unset, not a path",
             lambda: with_env("", src_root).root == REPO)
        case("src_root: whitespace is unset", lambda: with_env("   ", src_root).root == REPO)
        case("src_root: an explicit directory still OVERRIDES the fallback",
             lambda: with_env(str(root), src_root).root == root)
        # ⛔ A WRONG value is None, NOT the fallback — deliberate, and the opposite of the
        # unset case above. Someone who typed a path meant a specific checkout; quietly
        # serving a different one would be the silent-substitution bug this slice exists to
        # kill, rebuilt with better manners. Unset means "no opinion"; wrong means wrong.
        case("src_root: a non-directory path is None, NOT the fallback",
             lambda: with_env(str(root / "a.html"), src_root).root is None)
        case("src_root: a missing path is None",
             lambda: with_env(str(root / "nope"), src_root).root is None)

        # ── the OBSERVATION carries the reason, r3's architecture-review answer ────────────
        case("src_root: a bad env value is reported as BAD_ENV, with the value it read",
             lambda: (lambda o: o.reason == "BAD_ENV" and o.env_value == str(root / "nope"))(
                 with_env(str(root / "nope"), src_root)))
        case("src_root: success carries OK and the value it read",
             lambda: (lambda o: o.reason == "OK" and o.env_value == str(root))(
                 with_env(str(root), src_root)))
        case("src_root: the fallback's state is observed ONCE, and travels with the reason",
             lambda: with_env(None, src_root).fallback_ok is True)
        # ⛔ r4 Medium — THE PROBE'S `MISSING_FALLBACK` ARM HAD NO CASE AT ALL, and every
        # MISSING_FALLBACK fixture in this suite was a HAND-BUILT `SrcRoot` that never went
        # through `src_root`. A fixture which bypasses the function under test proves the
        # fixture. MEASURED: `fallback_ok = REPO.is_dir()` mutated to `= True` survived 128/128,
        # and the consequence is not cosmetic — with the checkout gone the probe then returns OK
        # with a non-None root, the caller never renders the remedy at all, and the reader gets
        # `no such source file` instead of the recovery instructions this whole branch exists to
        # give them.
        def _probe_with(fake_repo, env):
            """Run the real probe against a substituted fallback. `REPO` is a module global, so
            the swap is in `globals()` — the point is that the PROBE decides, not a fixture."""
            _real = globals()["REPO"]
            try:
                globals()["REPO"] = fake_repo
                return with_env(env, src_root)
            finally:
                globals()["REPO"] = _real
        _norepo = pathlib.Path("/tmp/yps-no-such-repo-2026-09-15")
        case("src_root: a missing fallback is MISSING_FALLBACK, root None, fallback_ok False",
             lambda: (lambda o: (o.reason, o.root, o.fallback_ok)
                      == ("MISSING_FALLBACK", None, False))(_probe_with(_norepo, None)))
        case("src_root: a bad env value ALSO records that the fallback was missing",
             lambda: (lambda o: (o.reason, o.fallback_ok) == ("BAD_ENV", False))(
                 _probe_with(_norepo, "/nope")))
        case("src_root: a present fallback with a bad env records fallback_ok True",
             lambda: (lambda o: (o.reason, o.fallback_ok) == ("BAD_ENV", True))(
                 _probe_with(root, "/nope")))
        # ⛔ BOTH DIRECTIONS, AND ONLY ONE EXISTED — found 2026-09-16 by seeding this file's
        # mutation manifest (backlog #122), which is exactly what a manifest is for. The case
        # below asks *is every reason RETURNED a declared member?* — a subset test, satisfied by
        # any superset. MEASURED: adding a fourth member to `SRC_REASONS` passed **144/144**, so
        # the sum type could be widened with nothing going red, and `src_root_help`'s exhaustive
        # branch — the thing `SRC_REASONS` exists to make a REFUSAL rather than a silent
        # fallthrough — would have gained an unhandled arm unnoticed.
        case("SRC_REASONS cannot be widened unnoticed — every declared member is reachable",
             lambda: sorted(SRC_REASONS) == sorted({
                 with_env(None, src_root).reason,
                 _probe_with(root, "/nope").reason,
                 _probe_with(_norepo, "").reason}))
        case("src_root: every reason it can return is a declared member",
             lambda: all(with_env(v, src_root).reason in SRC_REASONS
                         for v in (None, "", "   ", str(root), str(root / "nope"))))

        # ⛔⛔ THE FALSIFIER FOR THE CLASS, not for an instance. Three rounds produced four
        # defects of one shape — the reason for a failure inferred rather than carried — and
        # every guard written for them named a single instance, which is why the fourth arrived
        # unguarded. This case asks the PROPERTY: render the help with `os.environ` emptied and
        # `Path.is_dir` patched to RAISE. If it still renders, nothing re-derived. If anything
        # downstream reads the world again, this goes red — including for defects not yet made.
        # ⚠ THE ENVIRONMENT MUST RAISE, NOT BE EMPTY — and the first version of this falsifier
        # got that wrong, which is worth keeping visible. Setting `os.environ = {}` makes a
        # re-read return `""` SILENTLY, so a mutation that re-reads the env passed 129/129 while
        # the filesystem mutation was killed. A falsifier that covers half its class is the exact
        # shape this component has produced four times. Measured both ways after the repair.
        class _Forbidden(dict):
            """A mapping that refuses EVERY read, not a few named ones.

            ⚠ `by` NAMES THE SUBJECT UNDER TEST — r2 L1. The message hardcoded `src_root_help`,
            which was true while that was the only user. Round 2 gave it a second one (`do_GET`,
            via `_drive_src`), and every failure from the new site then told the reader to go and
            look at the wrong function. That is this file's own rule at `:475` — THE REASON FOR A
            FAILURE WAS INFERRED RATHER THAN CARRIED — committed inside the guard written for it.
            """
            def __init__(self, what, by="src_root_help"):
                super().__init__(); self._what = what; self._by = by
            def _raise(self, *_a, **_k):
                raise AssertionError(f"{self._by} read {self._what} — it must carry, "
                                     f"not re-derive")
            # ⚠ `copy`, `__iter__` and `__len__` are here because r4 named them: forbidding
            # `get` alone leaves `dict(os.environ)`, `len(os.environ)` and `for k in os.environ`
            # as silent ways back to the world.
            get = __getitem__ = __contains__ = keys = items = values = _raise
            copy = __iter__ = __len__ = setdefault = pop = _raise

        # ⛔ THE DENYLIST IS THE POINT — r4 Medium. The first version patched `Path.is_dir` and
        # called itself "NO filesystem". MEASURED by the reviewer: a renderer re-deriving through
        # `observed.fallback.exists()` sailed straight past it; the suite went red only on
        # narrower downstream cases, so the CLASS falsifier reported the class intact while the
        # class was violated. That is the same half-covered shape this component has now produced
        # FIVE times — twice inside the guards written to stop it. Every probing entry point a
        # renderer could reach is named; a new one is a gap, and naming them here is the only
        # place a reader can see the boundary.
        _PROBES = ("is_dir", "exists", "is_file", "stat", "lstat", "iterdir", "glob",
                   "open", "read_text", "read_bytes", "resolve", "samefile", "owner")
        # ⚠ AND `pathlib` IS NOT THE ONLY DOOR — r4 Medium, measured: `os.path.isdir`,
        # `os.path.exists` and `os.access` each survived at 128/128 while the comment above
        # claimed "every probing entry point a renderer could reach is named". It was false, and
        # a false coverage claim in a guard's own prose is the least-tested sentence in a file,
        # because nothing executes a docstring. The alternative was checked and rejected: audit
        # hooks do not fire for `stat`/`access`/`Path` methods, so a denylist IS the right
        # mechanism — it simply had half its surface.
        _OS_PROBES = ("stat", "lstat", "access", "scandir", "listdir", "getcwd", "readlink")
        _OSPATH_PROBES = ("isdir", "exists", "isfile", "islink", "getsize", "realpath")

        def _renders_without_the_world(observed) -> bool:
            import os.path as _osp
            _real_env = os.environ
            _saved = [(pathlib.Path, n, getattr(pathlib.Path, n), f"Path.{n}")
                      for n in _PROBES if hasattr(pathlib.Path, n)]
            _saved += [(os, n, getattr(os, n), f"os.{n}")
                       for n in _OS_PROBES if hasattr(os, n)]
            _saved += [(_osp, n, getattr(_osp, n), f"os.path.{n}")
                       for n in _OSPATH_PROBES if hasattr(_osp, n)]
            def _boom_for(label):
                def _boom(*_a, **_k):
                    raise AssertionError(f"src_root_help called {label}() — it must carry, "
                                         f"not re-derive")
                return _boom
            try:
                for _obj, _n, _fn, _label in _saved:
                    setattr(_obj, _n, _boom_for(_label))
                os.environ = _Forbidden("the environment")  # type: ignore[assignment]
                return bool(src_root_help(observed))
            finally:
                for _obj, _n, _fn, _label in _saved:
                    setattr(_obj, _n, _fn)
                os.environ = _real_env                     # type: ignore[assignment]
        _obs_bad = SrcRoot(None, "BAD_ENV", "/nope", root, True)
        _obs_gone = SrcRoot(None, "MISSING_FALLBACK", "", root, False)
        # ⛔ A THIRD FIXTURE, AND WITHOUT IT THE FALSIFIER NEVER RAN ONE OF THE THREE ARMS —
        # r4 High. `_gone_checkout_help`'s `why` branches on `env_value`, and the non-empty side
        # is the arm r2's Medium ADDED; neither fixture above reaches it. MEASURED: inserting
        # `observed.fallback.exists()` there — the SECOND ENTRY OF `_PROBES` — passed 128/128,
        # while the identical probe in the sibling arm died instantly. ⚠ That is not a denylist
        # gap: the denylist names the probe and is POWERLESS because the line never executes. A
        # guard's coverage is the product of what it forbids AND what it runs, and only the first
        # half was being thought about.
        _obs_stale = SrcRoot(None, "BAD_ENV", "/stale", root, False)
        case("the help renders with NO environment and NO filesystem — it carries, not re-derives",
             lambda: all(_renders_without_the_world(o)
                         for o in (_obs_bad, _obs_gone, _obs_stale)))

        # ⛔ An unknown reason REFUSES. Python will not force exhaustiveness on a str, so a
        # fourth member added without a branch here must raise rather than fall into one.
        case("an unknown reason is refused, not defaulted into an arm",
             lambda: _raises(lambda: src_root_help(
                 SrcRoot(None, "SOMETHING_NEW", "", root, True)), ValueError))
        case("a SUCCESSFUL observation is refused — there is nothing to explain",
             lambda: _raises(lambda: src_root_help(
                 SrcRoot(root, "OK", "", root, True)), ValueError))

        # The 404 body: an instruction has to be runnable by someone who does not know the answer.
        case("help: names the offending value",
             lambda: "/nope" in src_root_help(_obs_bad))
        case("help: names the fallback directory",
             lambda: str(root) in src_root_help(_obs_bad))
        case("help: gives a runnable unset command",
             lambda: f"unset {SRC_ROOT_ENV}" in src_root_help(_obs_bad))
        # ⟳ r2 M1 — THIS ASSERTED A MECHANISM AND HAD TO CHANGE WHEN THE MECHANISM DID, which is
        # the tell that it was the wrong assertion. It required the literal `--stop` in BOTH arms;
        # the gone-checkout arm stops through the pidfile precisely because `--stop` needs a
        # script path inside the checkout that arm says is gone. The PROPERTY — every arm tells the
        # reader how to stop the server — survives a mechanism change instead of forbidding one.
        case("help: every arm tells the reader how to stop the server",
             lambda: all(("--stop" in src_root_help(o)) or ("kill " in src_root_help(o))
                         for o in (_obs_bad, _obs_gone)))
        # ⚠ ASSERTS THE EXACT TOKEN `unset EXPLAINER_DOCS_ROOT`, not the word "unset": the
        # gone-checkout arm's own prose says "…is unset and the fallback…", so a bare `"unset "`
        # substring test passes on the very text it is meant to exclude. Measured while writing
        # it, which is the only reason it is not in the file that way.
        case("help: the gone-checkout arm does not advise unsetting",
             lambda: f"unset {SRC_ROOT_ENV}" not in src_root_help(_obs_gone))
        case("help: the common arm leaves no unfilled <placeholder>",
             lambda: "<" not in src_root_help(_obs_bad))
        # ⚠ A SECOND REPO, AND IT IS THE POINT OF THE WHOLE SLICE. `check-fixture-variation`
        # refused this file while `repo` took ONE value across every call site, and it was right:
        # with a single value the renderer could ignore what it is given and interpolate the
        # module-level `REPO`, and every case would still pass. That is precisely the defect this
        # slice fixes — a remedy that names no directory is not runnable — rebuilt one level up in
        # the suite meant to prove it fixed. Both arms vary, because each writes the path into
        # different prose.
        _other = pathlib.Path("/tmp/another checkout")
        case("help: both arms name the repo they are GIVEN, and no other",
             lambda: all(str(_other) in src_root_help(o) and str(root) not in src_root_help(o)
                         for o in (SrcRoot(None, "BAD_ENV", "/nope", _other, True),
                                   SrcRoot(None, "MISSING_FALLBACK", "", _other, False))))

        # ⛔ r1 B1 — the case above is a SUBSTRING test over a fixture that already contains a
        # space, and it passes on a line no shell can run. `shlex.split` is the only form in
        # which "pasteable" is a claim: it parses the line the way the shell would, so a quoting
        # regression changes the ARGV rather than merely the characters.
        def _paste_ok(repo_: pathlib.Path) -> bool:
            body = src_root_help(SrcRoot(None, "BAD_ENV", "/nope", repo_, True))
            want = str(repo_ / "scripts" / "explainer-serve.py")
            for ln in (l.strip() for l in body.splitlines()):
                if ln.startswith("python3 "):
                    argv = shlex.split(ln)
                    if argv[1] != want:
                        return False
            return True
        case("help: every emitted command parses to the real script path",
             lambda: all(_paste_ok(pathlib.Path(p)) for p in
                         ("/tmp/some repo", "/tmp/it's here", "/tmp/x; echo PWNED",
                          "/tmp/a$(touch /tmp/pwn)")))
        # ⛔ r1 M1 — the arm reached when the checkout is GONE. It used to print two commands
        # naming a file inside the missing directory (guaranteed `[Errno 2]`) and to carry
        # `<an-existing-checkout>`, the unfilled placeholder this whole function exists to kill.
        # The stop command now names the interpreter's own file, which necessarily exists.
        case("help: the no-fallback arm carries no unfilled <placeholder> either",
             lambda: "<" not in src_root_help(
                 SrcRoot(None, "MISSING_FALLBACK", "", pathlib.Path("/tmp/gone"), False)))
        # ⛔ r2 M1 — ASK THE CALLER'S RELATIONSHIP, NOT A FIXTURE'S. The r1 version used a synthetic
        # `/tmp/gone` while `__file__` pointed at a live checkout, so it proved "no path under repo"
        # about a repo production never passes. The real call is `src_root_help(..., REPO)` at
        # the `/src/` 404 branch, with `REPO = SCRIPTS.parent` — under which the r1 fix
        # emitted a command inside the missing directory and this case STILL PASSED.
        _gone = pathlib.Path(__file__).resolve().parent.parent
        # ⛔ LAZY, AND THE REASON IS THE REPORT CONTRACT — found in r4 while mutation-testing the
        # falsifier. These used to be built EAGERLY, outside any thunk. `case(name, fn)` catches
        # what `fn` raises and prints a `[FAIL]` line; nothing catches a raise out here, so a
        # mutation that makes the renderer raise — e.g. re-deriving through `Path.stat()` on a
        # missing path — ABORTED the whole suite with a traceback and NO `[FAIL]` line at all.
        # `check-plan-code` reads those lines to attribute a kill, so the mutation would have
        # counted as "the suite went RED but nothing could see the kill". Same contract this
        # branch repaired at the print level; this is the construction level.
        _obs_real = SrcRoot(None, "MISSING_FALLBACK", "", _gone, False)
        _arm = lambda: src_root_help(_obs_real)
        # ⛔⛔ THE `kill` LINE IS EXCLUDED, AND CI IS WHAT PROVED IT HAD TO BE — 2026-09-16.
        # The property is *no RECOMMENDED COMMAND points inside the missing checkout*. The pidfile
        # is the deliberate exception: `_gone_checkout_help`'s docstring says it is *"the one anchor
        # that survives … it lives OUTSIDE any checkout"*, which is true of `~/explainers/` in
        # ordinary use — and FALSE under the mutation harness, which redirects `$HOME` to a
        # directory INSIDE the staged tree. So the kill line legitimately contains the tree root.
        #
        # ⚠ AND THIS CASE PASSED ON macOS FOR AN ACCIDENTAL REASON, WHICH IS WHY ONLY CI FOUND IT.
        # `_gone` is `.resolve()`d to `/private/var/…` while `$HOME` stays the unresolved
        # `/var/…`, so the substring test missed on a symlink rather than on the property. Linux
        # has no such symlink, the two strings matched, and the CONTROL run went red — a
        # platform-dependent case passing for a reason unrelated to what it asserts. Reproduced
        # locally afterwards by pointing `$HOME` inside the resolved repo root: 195/196.
        case("help: with the REAL repo, no RECOMMENDED COMMAND points inside the missing checkout",
             lambda: not any(str(_gone) in ln for ln in _arm().splitlines()
                             if ln.strip() and not ln.startswith("no source root")
                             and not ln.strip().startswith("kill ")))
        # ⛔⛔ r2 High — THE CASE THAT STOOD HERE WAS `str(PIDFILE) in _arm()`, AND IT WAS INVERTED.
        # Measured under `HOME=/tmp/it's home`: `shlex.quote` emits `'/tmp/it'"'"'s home/…`, so the
        # raw path stops being a substring — the CORRECT code failed (113/114) while the unquoted
        # mutant PASSED (114/114). It rewarded the absence of the fix. That is the same substring
        # instrument this branch condemned in `page_chrome` one commit earlier; `explainer-serve`
        # grew a NEW pasteable command in the next commit and did not get the same treatment.
        #
        # ⚠ `shlex.split` CANNOT BE USED ON THE WHOLE LINE, and finding out by running it is the
        # only reason this case is right: `shlex` does not re-open a quoting context inside `$( )`
        # the way `sh` does, so it raises `ValueError: No closing quotation` on a line `/bin/sh`
        # parses correctly. The substitution is split out first, and THAT argv is compared.
        def _inner_argv(line: str) -> "list[str]":
            return shlex.split(line[line.index("$(") + 2:line.rindex(")")])
        for _pf in (pathlib.Path("/tmp/plain/x.pid"),
                    pathlib.Path("/tmp/fake home/x.pid"),
                    pathlib.Path("/tmp/it's home/x.pid"),
                    pathlib.Path("/tmp/x; echo PWNED/x.pid"),
                    pathlib.Path('/tmp/say "hi"/x.pid')):
            # ⚠ Bound as a DEFAULT ARG, not captured: a lambda closing over the loop variable
            # would evaluate every case against the LAST fixture, which is a five-case suite that
            # tests one value — the shape this repo calls a guard's operands sharing one closure.
            case(f"the kill substitution is exactly `cat <pidfile>` for {_pf.parent.name!r}",
                 lambda pf=_pf: _inner_argv(
                     [l.strip() for l in src_root_help(_obs_real, pf).splitlines()
                      if l.strip().startswith("kill ")][0]) == ["cat", str(pf)])
        # ⚠ An ABSOLUTE pidfile path, because `shlex.quote` turns `~` into a quoted tilde and a
        # quoted tilde does not expand — the safety measure would have silently broken the command.
        case("help: the pidfile path is absolute, so quoting cannot disable a `~`",
             lambda: "~" not in _arm())
        # ⛔ r2 Medium — the SIBLING arm. A set-but-stale env var reaches `src_root_help` without
        # `src_root` ever consulting REPO (`:479-480`), so a stale var PLUS a moved checkout used to
        # hand the reader two [Errno 2] lines. Both branches now route to one gone-checkout arm.
        # A genuinely absent directory, so this goes through `src_root_help`'s OWN branch — the
        # r2 Medium was that a set-but-stale env var skipped the surviving route entirely.
        _missing = pathlib.Path("/tmp/yps-no-such-checkout-2026-09-15")
        _both = lambda: [src_root_help(SrcRoot(None, r, v, _missing, False))
                         for r, v in (("MISSING_FALLBACK", ""), ("BAD_ENV", "/stale/path"))]
        case("help: a STALE env var with a missing checkout also gets the surviving route",
             lambda: all("kill " in b and str(_missing) not in b.split("kill ")[1] for b in _both()))
        case("…and that arm still names why it is there, in both shapes",
             lambda: "is unset" in _both()[0] and "is set to" in _both()[1])
        # ⛔ THE SEAM MUST BE EXERCISED THROUGH THE PUBLIC FUNCTION, NOT ONLY THE HELPER.
        # `check-fixture-variation` caught this the moment the parameter was added: every case
        # above reaches the hostile pidfiles via `_gone_checkout_help` directly, so
        # `src_root_help(pidfile=…)` was "passed the SAME value at every call site (10x <omitted,
        # default>)" — an injectable parameter that nothing injects. The delegation is part of the
        # contract: `src_root_help` must hand ITS pidfile to the arm, not reach for the global.
        # ⛔ r3 L1 — A SUBSTRING CASE STOOD HERE, `"/tmp/injected here/x.pid" in body`, WRITTEN IN
        # THE SAME COMMIT THAT CONDEMNED THAT INSTRUMENT as inverted. It passed only because its
        # fixture had a space and no apostrophe: `shlex.quote` leaves a space-only path intact, so
        # the raw string survives, and the case would have flipped the moment the fixture gained a
        # quote — the exact failure mode of the r2 High, reintroduced one screen below its own
        # post-mortem. Deleted rather than repaired: the ARGV case below asserts the delegation
        # AND the quoting together, so a second weaker case adds only a way to be wrong.
        case("help: src_root_help passes its own pidfile through, quoted, as ONE operand",
             lambda: _inner_argv([l.strip() for l in
                                  src_root_help(
                                      SrcRoot(None, "BAD_ENV", "/stale", _missing, False),
                                      pathlib.Path("/tmp/it's injected/x.pid")).splitlines()
                                  if l.strip().startswith("kill ")][0])
                     == ["cat", "/tmp/it's injected/x.pid"])

        # ── the /src/ CALLER — the joint, not the parts ─────────────────────────────────────
        # ⛔⛔ r1 H2, AND IT IS THE DEFECT THIS WHOLE BRANCH EXISTS FOR, LEFT IN PLACE BY ITS OWN
        # FIX. Every case above calls `src_root` or `src_root_help` DIRECTLY. Nothing called the
        # branch of `do_GET` that wires them together — and the four-day outage was a WIRING
        # defect: `src_root()` returned None and the caller did the wrong thing with it.
        #
        # ⚠ MEASURED BEFORE THESE CASES EXISTED, and each of the three passed 123/123:
        #   · the caller re-emits master's exact broken text, unfilled `<dir>` and all
        #   · the caller stops calling `src_root_help` entirely and sends `b"no source root"`
        #   · the caller RE-READS `os.environ` — the one thing `SrcRoot`'s docstring forbids
        # A seam can be perfect and the joint still open. `_renders_without_the_world` guards the
        # renderer; nothing guarded the consumer.
        #
        # ⚠ NO PORT IS BOUND, and none is needed: `do_GET` touches the socket only through
        # `self._send`, so an instance-level stub captures the whole reply. `object.__new__`
        # skips `BaseHTTPRequestHandler.__init__`, which is what would want a socket.
        def _drive_src(url_path: str, env_value):
            """GET `url_path` through the REAL do_GET. Returns (code, body, env_reads)."""
            got = {}
            h = object.__new__(Handler)
            h.path = url_path
            h._send = lambda code, body, ctype: got.update(  # type: ignore[method-assign]
                code=code, body=body, ctype=ctype)
            # ⛔⛔ THE ENV IS FORBIDDEN OUTRIGHT, AND `src_root` IS STUBBED SO THAT IS FAIR —
            # AND THE ROUTE HERE MATTERS MORE THAN THE RESULT. The first two versions COUNTED
            # reads ("the caller may read once, the one `src_root` makes"), which meant building a
            # second env-interception class beside `_Forbidden`. It was wrong twice, in the same
            # way `_Forbidden` itself was wrong at r4: v1 overrode `get` alone and a second read
            # spelled `SRC_ROOT_ENV in os.environ` passed 133/133 (r2 Codex Medium); v2 added
            # eight surfaces and `setdefault`, `pop`, `repr()`, `==` and `len()` still passed.
            #
            # ⛔ THE LESSON IS NOT "ENUMERATE HARDER". Two mechanisms for one concern is the shape
            # `check-vocabulary-collisions.py` exists to catch, and the weaker copy is the one that
            # reports a pass the stronger one refuses. `_Forbidden` above was hardened across two
            # rounds of PR #295 and already names every surface both versions missed. So: hand the
            # caller its observation, forbid the environment ENTIRELY, and drive. The question
            # "does the caller read the env a second time?" becomes "does it read it at all?",
            # which needs no counter and no threshold — and reuses the guard that was already paid
            # for instead of maintaining a rival to it.
            #
            # ⚠ Only the ENVIRONMENT is forbidden, not the filesystem: unlike `src_root_help`, this
            # caller legitimately stats and reads files. `_PROBES` stays out of this.
            _obs = with_env(env_value, src_root)
            _real_env = os.environ
            _real_src_root = globals()["src_root"]
            try:
                globals()["src_root"] = lambda: _obs
                os.environ = _Forbidden("the environment", by="do_GET")  # type: ignore[assignment]
                h.do_GET()
            finally:
                os.environ = _real_env                       # type: ignore[assignment]
                globals()["src_root"] = _real_src_root
            return got.get("code"), got.get("body", b"")

        # ⭐ THE BUG ITSELF, END TO END: with NOTHING set, the caller resolves a root and asks the
        # filesystem — instead of refusing before it ever looks. This is the case whose absence let
        # 55 links stay dead for four days behind a green suite.
        #
        # ⚠ IT ASSERTS THE *404 TEXT*, NOT A 200, AND THAT IS DELIBERATE — the first version did
        # `GET /src/CONTEXT.md -> 200`, which passes only where that file is staged. The harness
        # copies a TREE (`HARNESS_TREE`), so a case naming a repo file is a case that reports on
        # the stager rather than on the code. `no such source file` is reachable only AFTER
        # `observed.root` resolved; kill the fallback and the same request renders the help
        # instead, so this discriminates exactly the defect and depends on no file existing.
        _unset404 = lambda: _drive_src("/src/yps-no-such-file-2026-09-15.md", None)[1]
        case("/src/ resolves a root with NOTHING set — the four-day outage",
             lambda: _unset404() == b"no such source file")
        case("…and it is NOT the no-source-root help, which is what the defect renders",
             lambda: b"no source root" not in _unset404())
        # ⛔ THE SERVING PATH ITSELF, hermetically: a root WE populate, so the 200 is about the
        # code and not about what happens to be checked in.
        _srcroot = root / "srcroot"
        _srcroot.mkdir()
        (_srcroot / "srcfix.md").write_text("# served from the src root\n\nbody text here.\n")
        case("/src/ serves a real file from the observed root",
             lambda: _drive_src("/src/srcfix.md", str(_srcroot))[0] == 200)
        case("…and the body carries the file's text",
             lambda: b"body text here" in _drive_src("/src/srcfix.md", str(_srcroot))[1])
        # ⛔⛔ THIS CASE EXISTS SO THE `_Forbidden` PROPERTY CAN BE RATCHETED AT ALL — found
        # 2026-09-16 while seeding the mutation manifest (backlog #122): `check-plan-code` matches
        # an entry's `expect` against a parsed case name by **exact equality**, and a case that dies
        # by RAISING prints `[FAIL] {name} — {ExcType}: {msg}`.
        # ⟳ CORRECTED by round 1's review, which measured the stronger claim this comment first made
        # — *"can never be named"* — and refuted it: an `expect` carrying the full
        # `{name} — AssertionError: {msg}` string DOES attribute, because that message is built from
        # two call-site literals. The honest bound: naming a raise kill embeds the exception type and
        # message, which breaks the moment the message carries runtime data (the same sweep produced
        # a `ValueError` naming a temp path) and couples the entry to one failure mode regardless.
        #
        # ⟳⟳ MEASURED, AND CORRECTED TWICE — r2 MEDIUM 7. The first version of this paragraph said
        # a caller re-reading the environment reddens **SIX** cases and *"every one of them dies by
        # AssertionError"*. Round 1 corrected the QUALITATIVE claim beside it and left that count —
        # which is the half the conclusion rests on, since *"every one"* is what makes *"outside
        # `--mutate .`"* follow. Re-measured: **SEVEN** red, and the seventh is the RATCHETABLE case
        # below, which reports a plain `False` and is therefore perfectly attributable. It is the
        # counterexample, and it is the very case this paragraph goes on to describe as the fix — so
        # the sentence was measuring a pre-fix world against a post-fix tree. ⭐ A correction that
        # does not re-measure its own premise is a correction that keeps the defect.
        #
        # What survives: `_Forbidden` works by RAISING, so six of those seven kills carry exception
        # text and are awkward to name. A guard whose kills cannot be ATTRIBUTED is one refactor
        # away from being a guard nobody can prove exists, which is the whole subject of #122 —
        # hence the seventh case, written to report the same failure as a value.
        #
        # The fix is to convert the raise into a VALUE. `_raises(...) is False` reads oddly on
        # purpose: it asserts the drive completes *without* `_Forbidden` firing, and it returns
        # False rather than propagating when it does — so the kill lands on the truthy-result
        # print and the manifest can name it.
        # ⚠ BOTH HALVES, because the comment above claims both and the first version asserted one
        # — r1 LOW 8. `_raises(fn, AssertionError) is False` is ALSO true when `fn` raises something
        # else, and when the drive completes but serves nothing: MEASURED, a `/src/` that always
        # 404s and one that raises `ValueError` both left this case GREEN (their neighbours caught
        # them, so nothing was unguarded — but the sentence was untrue). Asserting the 200 as well
        # costs nothing and makes it true.
        case("driving /src/ never consults the environment — the _Forbidden property, RATCHETABLE",
             lambda: _raises(lambda: _drive_src("/src/srcfix.md", str(_srcroot)),
                             AssertionError) is False
                     and _drive_src("/src/srcfix.md", str(_srcroot))[0] == 200)
        # ⛔ CONFINEMENT, AND THE ESCAPE TARGET MUST EXIST OR THE CASE PROVES NOTHING. A NESTED
        # root is the whole point: the first version served from `root` and asked for
        # `/src/../../etc/passwd`, which 404s under a `safe_path` BYPASS too — the traversal
        # simply landed on a path that does not exist, so the case was green for a reason
        # unrelated to confinement. MEASURED: replacing `safe_path(...)` with `root / path[...]`
        # left that case passing. Here `escaped.md` is REAL and sits one level above the served
        # root, so a bypass serves it and this goes red for the reason it names.
        (root / "escaped.md").write_text("# outside the served root\n\nsecret.\n")
        case("/src/ escape is refused — over a target that really exists outside the root",
             lambda: _drive_src("/src/../escaped.md", str(_srcroot))[1]
                     == b"no such source file")
        # ⛔ THE 404 BODY IS `src_root_help`'s, AND NAMING THE TOKEN IS THE POINT — the mutation
        # that survives a weaker assertion is the one that restores master's `<dir>` placeholder,
        # which is a plausible 404 body containing the word "source". Assert what only the FIX
        # produces (a pasteable `--stop` line) and what only the DEFECT produces (`=<dir>`).
        case("/src/ 404 renders the pasteable help, not the unfilled <dir>",
             lambda: (lambda b: b"--stop" in b and b"=<dir>" not in b)(
                 _drive_src("/src/x.md", "/tmp/yps-no-such-docs-root-2026-09-15")[1]))
        # ⛔⛔⛔ THE PROPERTY "THE CALLER CONSULTS THE WORLD EXACTLY ONCE" IS **NOT GUARDED HERE**,
        # AND SAYING SO IS THE POINT. Five guards were written for it and all five reported a pass
        # they had not earned. The retreat was pre-committed in
        # `docs/reviews/coordinator/ship-src-root-alone-r2-coordinator.md` BEFORE the round that
        # triggered it, so that this is a rule being followed rather than a result being explained:
        #
        #   1  `_Forbidden` v1 (#295 r4)   `get` only          -> `dict()`, `len()`, `for k in`
        #   2  `_Counting`  v1 (r1)        `get` only          -> `SRC_ROOT_ENV in os.environ`
        #   3  `_Counting`  v2 (r2)        eight surfaces      -> `setdefault`, `pop`, `repr`, `==`
        #   4  stub + `_Forbidden` (r2)    every env spelling  -> a second `src_root()` call
        #   5  static source denylist (r2) "any spelling"      -> `_probe = src_root`; an aliased
        #                                                        `from os import environ as _ENV`;
        #                                                        `posix.environ`; an import-time
        #                                                        cache; `os.environb`
        #
        # ⚠ ATTEMPT 5 IS THE ONE THAT SETTLES IT, because it was the redesign that an architecture
        # review argued was structurally different — it moved the question from runtime surfaces to
        # SOURCE TEXT, claiming the set of names in a bounded region is closed. The region is
        # bounded; **the set of ways to name the environment from inside it is not.** Four escapes
        # were found in one sitting, two of which need no helper at all. It was attempt 5 of the
        # same shape — a denylist over an open set — relocated.
        #
        # ⛔ AND TWO OF THE ESCAPES CANNOT BE CLOSED BY ANY PYTHON-LEVEL GUARD, which is why
        # "enumerate harder" was never going to terminate: `os.environb` and a subprocess inheriting
        # the environment read the **C-level environ** beneath `os.environ`, so no object swap can
        # observe them. Measured by round 2's reviewer, independently of the argument above.
        #
        # ⭐ WHAT IS GUARDED, STATED NARROWLY AND HONESTLY — this is the whole substance of the
        # retreat, because an unguarded property that SAYS SO is worth more than a guard that
        # reports a pass it has not earned. That is this branch's own lesson: the four-day outage
        # was a green suite over a dead subsystem.
        #
        #   GUARDED     a second read spelled through the `os.environ` OBJECT at request time —
        #               `_drive_src` swaps it for `_Forbidden` below, so every behavioural case
        #               above is also asserting this. Controls die: an inline `os.environ.get` in
        #               the region -> 6 red; a module-level helper using `os.environ` -> 6 red;
        #               `from os import getenv as _getenv` -> 6 red (it reaches `os.environ`).
        #
        #   NOT GUARDED a name bound to the environment BEFORE the swap (`from os import environ
        #               as _ENV`), `posix.environ`, `os.environb`, a value cached at import time,
        #               a subprocess inheriting the environment, and a second `src_root()` call
        #               however spelled. Each measured to survive the full suite.
        #
        # ⚠ THE DELIVERABLE IS UNAFFECTED AND WAS EXAMINED DIRECTLY IN ROUND 3, not inherited: the
        # carried-observation design is correct, `src_root_help` branches on `observed.fallback_ok`
        # rather than re-probing, and the behavioural cases above are mutation-proved. What is being
        # given up is a CLAIM about the instrument, not any coverage of what the server does.

        # ⚠ ASSERTED ON `_Forbidden` ITSELF, NOT THROUGH THE CALLER, and the distinction is the
        # whole point: the correct caller does NOT read the environment, so driving it can only
        # ever show the mechanism not firing — which is equally what a broken mechanism looks
        # like. The surfaces are exactly the ones that defeated the two hand-rolled counters.
        #
        # ⛔ DERIVED FROM `_Forbidden`, NOT RE-TYPED — r2 L2. A hand-listed copy beside the
        # definition it mirrors is the same second-copy-drifts shape as `_Counting` beside
        # `_Forbidden`, one level down: MEASURED, adding `popitem = update = _raise` to
        # `_Forbidden` left the suite at 142/142, so a new surface could arrive unasserted.
        # `vars()` makes the population the class's own.
        _fb = _Forbidden("the environment")
        # ⛔ THE PROBE IS DISPATCHED BY THE SURFACE'S OWN NAME — r3 L2. The previous shape mapped
        # name -> lambda, and NOTHING tied the lambda at key `n` to surface `n`: MEASURED, repointing
        # `_EXERCISE["setdefault"]` and `["pop"]` at `_fb.get("X")` left the suite at 150/150, with
        # two cases reading "refuses the `setdefault` read surface" that re-proved `get`. That is the
        # operands-share-one-closure shape invoked three lines below for the floor, present in the
        # map the floor is checked against. `getattr(_fb, n)` cannot be pointed anywhere else.
        # ⚠ Only the ARGUMENTS are per-name now, and a wrong argument raises `TypeError`, not the
        # `AssertionError` the case demands — so a mis-specified entry fails rather than passing.
        # ⚠ WHAT THIS DOES NOT BUY, measured rather than implied: rewriting the dispatch line itself
        # to `getattr(_fb, "get")("X")` still passes 144/144. The improvement is real but bounded —
        # defeating it now requires editing the one line that does the work, which is visibly wrong,
        # where before it took editing a DATA entry that looked innocent. It is NOT proof against a
        # mutation of the guard's own body, and chasing that would be the enumerate-harder trap this
        # very file has just retreated from, relocated one level further in.
        _ARGS = {"get": ("X",), "__getitem__": ("X",), "__contains__": ("X",),
                 "setdefault": ("X", ""), "pop": ("X", None), "update": ({},)}
        def _exercise(n):
            """Call `_Forbidden`'s `n` surface, by name. Dunders are not reachable through the
            instance for implicit syntax, but calling them explicitly hits the same function."""
            return getattr(_fb, n)(*_ARGS.get(n, ()))
        # ⚠ `n != "_raise"` — the refuser is itself an attribute bound to the refuser, so a
        # naive `v is _raise` walk returns the DEFINITION alongside the surfaces. Measured:
        # it produced a phantom `_raise` surface and two red cases on correct code.
        _DECLARED = sorted(n for n, v in vars(_Forbidden).items()
                           if v is _Forbidden._raise and n != "_raise")
        # ⛔ THE RECONCILIATION IS THE RATCHET, AND IT RUNS IN BOTH DIRECTIONS — the first version
        # ran in one, which is the defect deriving the list INTRODUCED. Measured: with the
        # population derived from `vars(_Forbidden)`, deleting `__iter__` from the class deleted
        # its case too and the suite reported **148/148 passed** — a guard losing a surface read
        # as a clean run. Derivation fixes "added and unasserted" and opens "removed and
        # unnoticed"; only the pair is a ratchet.
        #   · ADDED, not exercisable -> the reconciliation below goes red
        #   · REMOVED               -> the floor goes red
        # ⚠ The floor is a literal ON PURPOSE. Deriving it from the same `vars()` walk would make
        # it agree with the class by construction and assert nothing — the shape this project
        # files as a guard whose operands share one closure.
        _FORBIDDEN_FLOOR = frozenset({
            "get", "__getitem__", "__contains__", "keys", "items", "values",
            "copy", "__iter__", "__len__", "setdefault", "pop",
        })
        case("every surface _Forbidden refuses can be exercised by its own name",
             lambda: [n for n in _DECLARED if not hasattr(_fb, n)] == [])
        case("…and no surface it once refused has been dropped — the floor holds",
             lambda: sorted(_FORBIDDEN_FLOOR - set(_DECLARED)) == [])
        for _nm in _DECLARED:
            case(f"_Forbidden refuses the `{_nm}` read surface — the guard is not vacuous",
                 lambda n=_nm: _raises(lambda: _exercise(n), AssertionError))

        # ⛔ r1 L1 — `expanduser()` had NO case, in the commit that took `src_root` from zero cases
        # to twelve. Deleting it passed 123/123. Distinct from backlog #123, which is about
        # `~unknownuser` RAISING; this is that the supported spelling was never exercised.
        #
        # ⚠ IT POINTS `$HOME` AT THE SANDBOX RATHER THAN TRUSTING THE REAL ONE, and the first
        # version did not — it asserted `== pathlib.Path.home()`, which is GREEN here and RED
        # under the harness. `check-selftest-counts` spawns every suite through
        # `check-plan-code.child_env`, which sets `HOME` to a path it deliberately does not
        # create; `~` then expands to a directory that is not a directory, `src_root` correctly
        # returns None, and the case fails over an ambient fact rather than over the code. Caught
        # by that guard disagreeing with a green local run — the disagreement WAS the finding.
        def _tilde_expands():
            _real = os.environ.get("HOME")
            os.environ["HOME"] = str(root)          # exists, so `.is_dir()` is satisfied
            try:
                return with_env("~", src_root).root == root
            finally:
                if _real is None:
                    os.environ.pop("HOME", None)
                else:
                    os.environ["HOME"] = _real
        case("src_root: a `~` path is expanded, not taken literally", _tilde_expands)

        # ── the routes round 2 found uncased: /_stale, do_POST's preamble, do_GET's tail ─────
        # ⛔ A GENERIC HANDLER DRIVER. `_drive_src` only ever drove `/src/`; these routes need the
        # same trick — `object.__new__(Handler)` with `_send` stubbed, no socket, no port.
        def _drive_get(url_path):
            got = {}
            h = object.__new__(Handler)
            h.path = url_path
            h._send = lambda code, body, ctype: got.update(code=code, body=body, ctype=ctype)
            h.do_GET()
            return got.get("code"), got.get("body", b""), got.get("ctype", "")
        def _drive_redirect(url_path):
            got = {}
            h = object.__new__(Handler)
            h.path = url_path
            h.send_response = lambda code: got.update(code=code)
            h.send_header = lambda k, v: got.update({k: v})
            h.end_headers = lambda: None
            h._send = lambda code, body, ctype: got.update(code=code)
            h.do_GET()
            return got.get("code"), got.get("Location")
        case("⭐ backlog #389: GET /work-lines REDIRECTS to the archive, end to end through do_GET",
             lambda: _drive_redirect("/work-lines") == (302, "/work-lines-archive"))
        # ⛔ backlog #389 r1 (both halves): with a STALE work-lines.html on disk, every spelling of the
        # page — encoded, `./`-normalised, bare, `.html` — redirects; none serves the stale copy, and
        # the index does not list it. A temp root, so the real served directory is never touched.
        def _with_stale_root(fn):
            import tempfile as _tfr
            with _tfr.TemporaryDirectory() as _sd:
                _sr = pathlib.Path(_sd)
                (_sr / "work-lines.html").write_text("<p>STALE live page</p>")
                (_sr / "2026-10-01-topic-live.html").write_text("<p>a live page</p>")
                _real_root = globals()["ROOT"]
                globals()["ROOT"] = _sr
                try:
                    return fn(_sr)
                finally:
                    globals()["ROOT"] = _real_root
        case("⭐ #389 r1: every spelling of the retired page REDIRECTS, even with a stale copy on disk",
             lambda: _with_stale_root(lambda _r: [_drive_redirect(u) for u in (
                 "/%77ork-lines.html", "/./work-lines.html", "/work-lines", "/work-lines.html",
                 "/sub/../work-lines.html")]) == [(302, "/work-lines-archive")] * 5)
        case("...but a same-named file in a SUBDIRECTORY is a different page, not the retired one",
             lambda: _with_stale_root(lambda _r: retired_target("/sub/work-lines.html", _r)) is None)
        case("...while a live page beside it is still served, not redirected",
             lambda: _with_stale_root(lambda _r: _drive_get("/2026-10-01-topic-live.html")[0]) == 200)
        # ⛔ #389 r2 (REDESIGN to identity): symlinks and case. Each world is built in a temp root.
        def _with_root(build, fn):
            import tempfile as _tfr
            with _tfr.TemporaryDirectory() as _sd:
                _sr = pathlib.Path(_sd)
                build(_sr)
                _real_root = globals()["ROOT"]
                globals()["ROOT"] = _sr
                try:
                    return fn(_sr)
                finally:
                    globals()["ROOT"] = _real_root

        # ⟳ explain wave 1, plan Task 9: the archive records, built by the suite. True when, at page root `root`,
        # both retired urls answer 302 to their archive url through `do_GET` and that url serves a body holding
        # `ARCHIVED`. The negative is this predicate's False at a root whose records lack the marker — inside
        # the ONE passing case, never a failed case.
        def archive_round_trip(root: pathlib.Path) -> bool:
            _real_root = globals()["ROOT"]
            globals()["ROOT"] = root
            try:
                for _retired, _archive in (("/dashboard", "/dashboard-archive"), ("/work-lines", "/work-lines-archive")):
                    if _drive_redirect(_retired) != (302, _archive):
                        return False
                    _code, _body, _ = _drive_get(_archive)
                    _text = _body.decode("utf-8", "replace") if isinstance(_body, bytes) else str(_body)
                    if _code != 200 or "ARCHIVED" not in _text:
                        return False
                return True
            finally:
                globals()["ROOT"] = _real_root

        def _archive_roots(marker: str):
            import tempfile as _tfa
            _d = pathlib.Path(_tfa.mkdtemp())
            for _name in ("dashboard-archive.html", "work-lines-archive.html"):
                (_d / _name).write_text(f"<!doctype html><title>an old page</title><p>{marker} — an invented record</p>")
            return _d
        def _archive_case():
            import shutil as _sha
            _good, _bad = _archive_roots("ARCHIVED"), _archive_roots("RETIRED LONG AGO")
            try:
                return archive_round_trip(_good), archive_round_trip(_bad)
            finally:
                _sha.rmtree(_good, ignore_errors=True)
                _sha.rmtree(_bad, ignore_errors=True)
        case("⭐ the retired urls round-trip to archive records the suite wrote: 302 through do_GET, then a body that "
             "says ARCHIVED — and a root whose records lack the marker does not (explain wave 1 Task 9)",
             lambda: _archive_case() == (True, False))

        def _symlink_to_live(r):                      # Codex Y2: a symlink NAMED work-lines.html -> live
            (r / "live.html").write_text("<p>a live page</p>")
            (r / "work-lines.html").symlink_to("live.html")

        def _alias_of_stale(r):                       # Codex Y4: an alias symlink to the stale file
            (r / "work-lines.html").write_text("<p>STALE</p>")
            (r / "2026-10-28-work-lines.html").symlink_to("work-lines.html")
            (r / "2026-10-01-topic-live.html").write_text("<p>live</p>")
        case("⭐ #389 r2: with NO stale file at all, every spelling of the retired NAME still redirects",
             lambda: _with_root(lambda r: None, lambda _r: [retired_target(u, _r) for u in (
                 "/WORK-LINES.html", "/./work-lines.html", "/%77ork-lines", "/sub/../work-lines.html")])
             == ["/work-lines-archive"] * 4)
        case("⭐ #389 r2 Y2: a symlink NAMED work-lines.html redirects, whatever it points at",
             lambda: _with_root(_symlink_to_live, lambda _r: [_drive_redirect(u) for u in (
                 "/work-lines.html", "/work-lines")]) == [(302, "/work-lines-archive")] * 2)
        case("...while the live page it points at is still served, and still listed",
             lambda: _with_root(_symlink_to_live, lambda _r: (_drive_redirect("/live.html"),
                                                             "live.html" in index_html(_r),
                                                             "work-lines.html" in index_html(_r)))
             == ((200, None), True, False))
        case("⭐ #389 r2 Y3: a differently-CASED name is the retired page too",
             lambda: _with_stale_root(lambda _r: [_drive_redirect(u) for u in (
                 "/WORK-LINES.html", "/WoRk-LiNeS.hTmL", "/Work-Lines")]) == [(302, "/work-lines-archive")] * 3)
        case("⭐ #389 r2 Y4: an ALIAS of the retired file is neither listed nor served",
             lambda: _with_root(_alias_of_stale, lambda _r: (
                 "2026-10-28-work-lines.html" in index_html(_r), latest_target(_r),
                 _drive_redirect("/2026-10-28-work-lines.html")))
             == (False, "/2026-10-01-topic-live.html", (302, "/work-lines-archive")))
        # ⛔ #389 r3 Z1 (route SPLIT): Codex's chain, a chain leaving the root, and a loop.
        def _codex_chain(r):
            (r / "live.html").write_text("<p>STALE work-lines page</p>")
            (r / "work-lines.html").symlink_to("live.html")
            (r / "2026-10-28-alias.html").symlink_to("work-lines.html")
            (r / "2026-10-28-chain.html").symlink_to("2026-10-28-alias.html")
            (r / "2026-10-01-topic-live.html").write_text("<p>a dated live page</p>")
        # ⛔ CI red on PR #434: Python 3.12 raises RuntimeError from resolve() on a symlink loop. Simulated
        # here on any interpreter, so the 3.12 path is exercised where the suite runs.
        def _try(fn):
            try:
                return fn()
            except Exception as exc:                  # noqa: BLE001 - named, so the case reddens by name
                return f"RAISED {type(exc).__name__}"
        def _resolve_raises_runtime(fn):
            _real = pathlib.Path.resolve
            def _boom(self, *a, **k):
                raise RuntimeError(f"Symlink loop from {str(self)!r}")
            pathlib.Path.resolve = _boom
            try:
                return fn()
            finally:
                pathlib.Path.resolve = _real
        case("⛔ #389: a resolve() that raises RuntimeError (3.12's symlink loop) is unresolvable, never a crash",
             lambda: _resolve_raises_runtime(lambda: [_try(lambda: resolve_or_none(pathlib.Path("/x/a.html"))),
                                                      _try(lambda: resolve_or_none(pathlib.Path("/y/b.html"))),
                                                      _try(lambda: safe_path("/a.html", pathlib.Path("/x")))])
             == [None, None, None])
        case("⭐ #389 r3 Z1: a chain THROUGH the retired name redirects at every link, alias and chain alike",
             lambda: _with_root(_codex_chain, lambda _r: [_drive_redirect(u) for u in (
                 "/2026-10-28-alias.html", "/2026-10-28-chain.html", "/work-lines.html")])
             == [(302, "/work-lines-archive")] * 3)
        case("⭐ #389 r3 Z1: neither the alias nor the chain is listed, and /latest never picks them",
             lambda: _with_root(_codex_chain, lambda _r: (
                 "2026-10-28-alias" in index_html(_r), "2026-10-28-chain" in index_html(_r), latest_target(_r)))
             == (False, False, "/2026-10-01-topic-live.html"))
        case("#389 r3 Z1: classify names the chain's verdict directly, in its own root",
             lambda: _with_root(_codex_chain, lambda _r: [classify(_r / n, _r) for n in (
                 "2026-10-28-chain.html", "live.html")])
             == [("retired", "/work-lines-archive"), ("live", None)])
        case("...while the independent live target is still served directly, and listed",
             lambda: _with_root(_codex_chain, lambda _r: (_drive_redirect("/live.html"),
                                                         "live.html" in index_html(_r))) == ((200, None), True))

        def _escape_and_loop(r):
            (r / "outside.html").write_text("<p>outside the served root</p>")
            (r / "served").mkdir()
            (r / "served" / "2026-10-02-out.html").symlink_to("../outside.html")
            (r / "served" / "2026-10-03-a.html").symlink_to("2026-10-03-b.html")
            (r / "served" / "2026-10-03-b.html").symlink_to("2026-10-03-a.html")
            (r / "served" / "2026-10-04-live.html").write_text("<p>live</p>")

        def _served(fn):
            def _run(_r):
                _real = globals()["ROOT"]
                globals()["ROOT"] = _r / "served"
                try:
                    return fn(_r / "served")
                finally:
                    globals()["ROOT"] = _real
            return _with_root(_escape_and_loop, _run)
        case("⛔ #389 r3: a symlink chain that LEAVES the served root is refused, never served",
             lambda: _served(lambda sr: classify(sr / "2026-10-02-out.html", sr)[0]) == "refused")
        case("⛔ #389 r3: a symlink LOOP is refused within the hop bound, never served",
             lambda: _served(lambda sr: classify(sr / "2026-10-03-a.html", sr))
             == ("refused", f"its symlink chain is longer than {MAX_HOPS} links (or loops)"))
        case("⛔ #389 r3: the handler answers a refused chain with 403, and the index lists neither",
             lambda: _served(lambda sr: (_drive_redirect("/2026-10-02-out.html")[0],
                                         _drive_redirect("/2026-10-03-a.html")[0],
                                         [p.name for p in explainers(sr)]))
             == (403, 403, ["2026-10-04-live.html"]))
        def _hard_link(r):
            (r / "work-lines.html").write_text("<p>STALE</p>")
            os.link(r / "work-lines.html", r / "2026-10-29-hard.html")
        case("⭐ #389 r3: a HARD LINK to the retired page (no symlink to walk) is the same file, so retired",
             lambda: _with_root(_hard_link, lambda _r: (_drive_redirect("/2026-10-29-hard.html"),
                                                       "2026-10-29-hard" in index_html(_r)))
             == ((302, "/work-lines-archive"), False))
        def _dir_beside_hard_link(r):                 # Codex r4 W1
            (r / "work-lines.html").write_text("<p>STALE work-lines page</p>")
            (r / "alias").mkdir()
            os.link(r / "work-lines.html", r / "alias.html")
        case("⭐ #389 r4 W1: a DIRECTORY never suppresses classifying the .html fallback the server serves",
             lambda: _with_root(_dir_beside_hard_link, lambda _r: (
                 _drive_redirect("/alias"), _drive_redirect("/alias.html"), "alias.html" in index_html(_r)))
             == ((302, "/work-lines-archive"), (302, "/work-lines-archive"), False))
        case("#389 r4: a root without the file serves nothing for the same url",
             lambda: _with_root(lambda r: (r / "alias").mkdir(), lambda _empty: served_candidate("/alias", _empty))
             is None)
        case("#389 r4: classification and serving pick the SAME candidate",
             lambda: _with_root(_dir_beside_hard_link, lambda _r: (
                 served_candidate("/alias", _r)[1].name, resolve_page("/alias", _r).name,
                 served_candidate("/work-lines.html", _r)[0].name, served_candidate("/nothing-here", _r)))
             == ("alias.html", "alias.html", "work-lines.html", None))
        case("⛔ #389 r1: the index does NOT list a retired page whose stale file exists",
             lambda: _with_stale_root(lambda _r: ("work-lines.html" not in index_html(_r),
                                                  "2026-10-01-topic-live.html" in index_html(_r))) == (True, True))
        def _drive_post(route, raw: bytes, length=None, headers=None):
            got = {}
            h = object.__new__(Handler)
            h.path = route
            h.headers = headers if headers is not None else {
                "Content-Length": str(len(raw) if length is None else length)}
            h.rfile = io.BytesIO(raw)
            h._send = lambda code, body, ctype: got.update(code=code, body=body)
            h.do_POST()
            return got.get("code"), got.get("body", b"")

        # ⛔⛔ r2 MEDIUM 4 — `/_stale` had NO case, and four guards could each be deleted at 167/167.
        # ⚠⚠ AND THE FIRST VERSION OF THESE CASES PASSED VACUOUSLY, which the harness caught and a
        # local run did not. They drove the REAL `ROOT` (`~/explainers/`) on the theory that a page
        # this repo really configures is the honest fixture. Under `--mutate .` the child runs with
        # `$HOME` redirected to a directory that does not exist, so `resolve_page` returned None,
        # the handler answered `fresh` before reaching anything the mutations touch, and TWO
        # mutations SURVIVED while the cases stayed green. *A case whose premise depends on the
        # ambient world asserts the world, not the code.*
        #
        # So the world is BUILT: a page in a sandbox `ROOT`, its source in a sandbox `REPO`, and a
        # `PAGE_SOURCES` entry wiring them — all restored in a `finally`.
        def _drive_stale(*, declare_source=True, page_newer=True, slug="yps-stale", suffix="", asks=None,
                         failed=None):
            _root, _repo = root / "stale-root", root / "stale-repo"
            _root.mkdir(exist_ok=True); _repo.mkdir(exist_ok=True)
            if asks is not None:
                return _drive_stale_asks(asks, _root, _repo, slug)
            (_root / f"{slug}.html").write_text("<p>page</p>")
            # backlog #493: `failed` is None (no marker), "newer" (a marker after the page's build) or "older"
            # (a marker before it — the page was rebuilt since, so the marker is ignored).
            _mark = _root / f"{slug}.html.regen-failed"
            _mark.unlink(missing_ok=True)
            if failed is not None:
                _mark.write_text("exit 1\n")
                _built = 500 if page_newer else 100
                os.utime(_mark, (_built + 50,) * 2 if failed == "newer" else (_built - 50,) * 2)
            # ⛔ TWO SOURCES, AND THE SECOND ONE IS THE CASE — r3 MEDIUM 3. With a single-source
            # fixture every multi-source property was unfalsifiable: `max(...)` -> `min(...)`
            # (the OLDEST source decides, so a stale page reads fresh) and dropping the
            # `is_file()` filter (one missing source makes a real stale page answer `fresh`) both
            # survived 188/188. One source makes max and min the same function.
            (_repo / "src.md").write_text("# source\n")
            (_repo / "other.md").write_text("# a second, OLDER source\n")
            os.utime(_root / f"{slug}.html", (500, 500) if page_newer else (100, 100))
            os.utime(_repo / "src.md", (100, 100) if page_newer else (900, 900))
            os.utime(_repo / "other.md", (50, 50))       # always the oldest
            _sav = (globals()["ROOT"], globals()["REPO"], dict(PAGE_SOURCES))
            try:
                globals()["ROOT"], globals()["REPO"] = _root, _repo
                PAGE_SOURCES.clear(); PAGE_SOURCES.update(_sav[2])
                if declare_source:
                    # ⚠ A MISSING source is declared too: the `is_file()` filter is what keeps one
                    # absent file from making a genuinely stale page answer `fresh`, and a fixture
                    # where every declared source exists cannot tell whether the filter is there.
                    PAGE_SOURCES[slug] = ("other.md", "src.md", "gone.md")
                else:
                    PAGE_SOURCES.pop(slug, None)
                return _drive_get(f"/_stale?p=/{slug}{suffix}")
            finally:
                globals()["ROOT"], globals()["REPO"] = _sav[0], _sav[1]
                PAGE_SOURCES.clear(); PAGE_SOURCES.update(_sav[2])
        # ⟳ dashboard-retire S1 Task 5: a DIRECTORY source (DIR_SOURCES). The page is built at 500; the
        # ask directory and every file in it start at 100. `asks` names what moved after the build:
        #   "added"     — a new ask file (950) and the directory entry it created (900);
        #   "appended"  — an answer appended IN PLACE: the file moves (900), the directory does NOT;
        #   "untouched" — nothing moved;
        #   "gitkeep"   — only the non-`.md` placeholder moved (900), the directory held;
        #   "removed"   — an ask file REMOVED (r1 Claude L3): only the directory moves (900), and the one ask left
        #                 is still at 100, so the directory's own term is the only witness.
        # ⚠ The directory's mtime is set LAST: writing a child moves it, so any earlier utime is undone.
        def _drive_stale_asks(asks, _root, _repo, slug):
            d = _repo / "docs" / "asks"
            import shutil as _sh_asks
            _sh_asks.rmtree(d, ignore_errors=True); d.mkdir(parents=True)
            (_root / f"{slug}.html").write_text("<p>page</p>")
            os.utime(_root / f"{slug}.html", (500, 500))
            (d / "2026-11-20-a.md").write_text("# Question: one?\n")
            (d / ".gitkeep").write_text("")
            for c in d.iterdir():
                os.utime(c, (100, 100))
            dir_t = 100
            if asks == "added":
                (d / "2026-11-25-b.md").write_text("# Question: two?\n")
                os.utime(d / "2026-11-25-b.md", (950, 950)); dir_t = 900
            elif asks == "appended":
                with (d / "2026-11-20-a.md").open("a") as fh:
                    fh.write("\n## Answer\nyes\n")
                os.utime(d / "2026-11-20-a.md", (900, 900))
            elif asks == "gitkeep":
                os.utime(d / ".gitkeep", (900, 900))
            elif asks == "removed":
                (d / "2026-11-21-c.md").write_text("# Question: three?\n")
                (d / "2026-11-21-c.md").unlink(); dir_t = 900
            os.utime(d, (dir_t, dir_t))
            _sav = (globals()["ROOT"], globals()["REPO"], dict(PAGE_SOURCES))
            try:
                globals()["ROOT"], globals()["REPO"] = _root, _repo
                PAGE_SOURCES[slug] = ("docs/asks",)
                return _drive_get(f"/_stale?p=/{slug}")
            finally:
                globals()["ROOT"], globals()["REPO"] = _sav[0], _sav[1]
                PAGE_SOURCES.clear(); PAGE_SOURCES.update(_sav[2])
        # 5.1–5.5, the plan's behaviors (dashboard-retire S1 Task 5).
        case("5.1 an added ask file makes the goal tree stale, NAMING the file",
             lambda: _drive_stale(asks="added")[1] == b"stale docs/asks/2026-11-25-b.md")
        case("5.2 an answer appended in place makes it stale — the directory's own mtime did not move",
             lambda: _drive_stale(asks="appended")[1] == b"stale docs/asks/2026-11-20-a.md")
        case("5.3 an untouched ask directory is fresh",
             lambda: _drive_stale(asks="untouched")[1] == b"fresh")
        case("5.5 a non-.md child of the directory is not watched",
             lambda: _drive_stale(asks="gitkeep")[1] == b"fresh")
        case("5.6 r1 L3: a REMOVED ask file makes it stale through the directory's own mtime, naming the directory",
             lambda: _drive_stale(asks="removed")[1] == b"stale docs/asks")
        # ⛔ 5.4 THE ADMISSION IS NAMED, NOT "ANY DIRECTORY". `docs/` is a real directory in every checkout,
        # so a rule that admitted any directory would watch the whole docs tree and call it covered.
        # ⟳ plan Task 4: over the suite's registered repository, which holds `docs/asks` (a source of its own) —
        # never this checkout's, so the case runs in a tree that ships no `docs/asks`.
        case("5.4 a directory NOT in DIR_SOURCES is still refused by the coverage rule",
             lambda: (unwatchable({"x": ["docs"]}, _pages_repo), unwatchable({"x": ["docs/asks"]}, _pages_repo))
             == (["docs"], []))
        # ⛔ THE REPO IS READ, NOT ASSUMED (check-fixture-variation): the other calls pass the suite's registered
        # repository, so this world
        # is built elsewhere — a file, the named directory, and a declared source that exists in neither.
        def _unwatchable_elsewhere():
            import tempfile as _tf_uw
            with _tf_uw.TemporaryDirectory() as d:
                r = pathlib.Path(d)
                (r / "docs/asks").mkdir(parents=True)
                (r / "x.md").write_text("x", encoding="utf-8")
                return unwatchable({"p": ["x.md", "docs/asks", "gone.md"]}, r)
        case("5.8 the repo it is GIVEN is the one read: only the source missing THERE is unwatchable",
             lambda: _unwatchable_elsewhere() == ["gone.md"])
        case("/_stale answers 200 for a page it has sources for",
             lambda: _drive_stale()[0] == 200)
        case("/_stale says `fresh` when the page is newer than its source",
             lambda: _drive_stale(page_newer=True)[1] == b"fresh")
        # ⛔ NAMING THE FILE IS THE POINT — `:1128` says the client has to tell the reader WHICH
        # file moved, and PAGE_SOURCES is the only place that knows. Dropping ` {newest_src}` left
        # a bare `stale` that no reader can act on, and it SURVIVED the first version of this case.
        case("…and `stale <path>` NAMES the source that moved, never a bare verdict",
             lambda: _drive_stale(page_newer=False)[1] == b"stale src.md")
        # ⛔ A PAGE NOBODY CONFIGURED A SOURCE FOR IS `fresh`, NOT A BANNER — `:1114` says a false
        # alarm teaches the reader to ignore the true ones. Dropping `or not sources` also removes
        # the arm that keeps this handler total.
        # ⚠ WRAPPED for the same reason as the JSON-array case: with `or not sources` gone, the
        # handler reaches `for s in sources` with `sources is None` and RAISES `TypeError` — which
        # is both the defect (a dropped connection, #87's symptom) and, unwrapped, an unattributable
        # kill. Asserting "it did not raise, AND it said fresh" names the whole property.
        # ⛔ THE CLIENT ASKS WITH THE `.html` IT IS SERVED AT, AND THE SLUG MUST STRIP IT — r3 M3.
        # Dropping `.removesuffix(".html")` survived every case above, because they all requested
        # the bare slug: a fixture that never sends the form the real client sends cannot test the
        # normalisation that exists for it. A `.html` request must reach the same verdict.
        # ⛔ THE NEWEST SOURCE DECIDES, NOT THE OLDEST. `other.md` is always the oldest file in the
        # fixture, so `max` -> `min` swaps which one the verdict names — a page that really is
        # behind `src.md` would read as behind the untouched `other.md`, or as fresh. Spelled as
        # its own case rather than leaning on the naming case above: two entries pointing at one
        # case is an entry that demonstrates nothing of its own.
        case("/_stale reports the NEWEST source, not whichever one it happens to see first",
             lambda: _drive_stale(page_newer=False)[1] == b"stale src.md"
                     and _drive_stale(page_newer=False)[1] != b"stale other.md")
        case("/_stale normalises a `.html` request to the same slug the sources are keyed by",
             lambda: _drive_stale(page_newer=False, suffix=".html")[1] == b"stale src.md")
        case("/_stale is `fresh` for a page with no declared sources, not an alarm",
             lambda: _raises(lambda: _drive_stale(declare_source=False, page_newer=False),
                             Exception) is False
                     and _drive_stale(declare_source=False, page_newer=False)[1] == b"fresh")
        # ⛔ backlog #493: a generator that RAISED kept the old page whole, and it looked current. regen-pages.py leaves
        # `<page>.html.regen-failed` beside it; `/_stale` must answer `failed` for it — over a page whose sources are
        # OLDER than it (the mtime question alone says `fresh`) and over a page with no declared sources at all.
        case("⛔ backlog #493: /_stale answers `failed` when a failed-rebuild marker is newer than the page, even where "
             "the sources alone say fresh, and for a page with no declared sources",
             lambda: [_drive_stale(page_newer=True, failed="newer")[1],
                      _drive_stale(declare_source=False, page_newer=True, failed="newer")[1]]
                     == [b"failed", b"failed"])
        case("backlog #493: a failed-rebuild marker OLDER than its page is ignored — the page was rebuilt after it",
             lambda: [_drive_stale(page_newer=True, failed="older")[1],
                      _drive_stale(page_newer=False, failed="older")[1]] == [b"fresh", b"stale src.md"])

        # ⛔ fix-493 r1 (Codex M2): an UNREADABLE marker fails closed. A marker that is a link to itself exists
        # (`lstat`) but its `stat` raises ELOOP — not "absent" — so the page reads as failed, never fresh.
        # (Claude L5): and the boundary — a marker exactly as old as its page is a failure (`>=`, not `>`).
        def _rebuild_failed_world():
            d = pathlib.Path(tempfile.mkdtemp(dir=root))
            loop, equal, absent = d / "loop.html", d / "equal.html", d / "absent.html"
            for pg in (loop, equal, absent):
                pg.write_text("<p>page</p>")
            failed_marker(loop).symlink_to(failed_marker(loop).name)
            failed_marker(equal).write_text("exit 1\n")
            os.utime(equal, ns=(7_000_000_000, 7_000_000_000))
            os.utime(failed_marker(equal), ns=(7_000_000_000, 7_000_000_000))
            return [rebuild_failed(loop), rebuild_failed(equal), rebuild_failed(absent)]
        case("⛔ fix-493 r1 (Codex M2): a failed-rebuild marker that exists but cannot be read reads as FAILED (fails "
             "closed); one exactly as old as its page is a failure too; an absent one is not",
             lambda: _rebuild_failed_world() == [True, True, False])

        # ⛔ fix-493 r2 (Codex H1): Codex's sequence. Run A begins (t=10 s) and waits for the tree lock; run B rebuilds
        # the page (t=20 s); a later run fails under the lock and marks it (t=30 s); then A gives up and writes its
        # back-dated marker. Before the fix A's write re-dated the marker to 10 s, the page (20 s) outranked it, and the
        # later failure vanished. Now A leaves the newer marker — date and note. The control: a marker OLDER than
        # A's start is replaced and back-dated, as r1 requires.
        def _backdated_over_newer():
            d = pathlib.Path(tempfile.mkdtemp(dir=root))
            out = []
            for prior_s in (30, 5):
                pg = d / f"p{prior_s}.html"
                pg.write_text("<p>rebuilt by run B</p>")
                os.utime(pg, ns=(20_000_000_000, 20_000_000_000))
                failed_marker(pg).write_text("exit 1: the later run\n")
                os.utime(failed_marker(pg), ns=(prior_s * 10**9, prior_s * 10**9))
                mark_failed(pg, "exit 2: CANNOT RUN (run A)", since_ns=10_000_000_000)
                out.append((rebuild_failed(pg), failed_marker(pg).read_text().strip(),
                            failed_marker(pg).stat().st_mtime_ns))
            return out
        case("⛔ fix-493 r2 (Codex H1): a back-dated marker write never lowers a NEWER marker's date — a later "
             "failure stays visible over a page rebuilt in between; an OLDER marker is still replaced and back-dated",
             lambda: _backdated_over_newer()
             == [(True, "exit 1: the later run", 30_000_000_000),
                 (False, "exit 2: CANNOT RUN (run A)", 10_000_000_000)])

        # ⛔ fix-493 r2 (Codex note): the suite's refusal to write beside the REAL generated directory compares the
        # RESOLVED paths, so a symlink to that directory is refused as well. Both are scratch here.
        def _link_to_home_refused():
            real = pathlib.Path(tempfile.mkdtemp(dir=root))
            link = pathlib.Path(tempfile.mkdtemp(dir=root)) / "link"
            link.symlink_to(real, target_is_directory=True)
            global _HOME_GENERATED
            saved = _HOME_GENERATED
            _HOME_GENERATED = real
            try:
                mark_failed(link / "goals.html", "exit 1")
                refused = False
            except OSError:
                refused = True
            finally:
                _HOME_GENERATED = saved
            return refused, sorted(q.name for q in real.iterdir())
        case("fix-493 r2: inside the suite, mark_failed refuses a SYMLINK to the real generated directory, not only "
             "its literal path", lambda: _link_to_home_refused() == (True, []))

        # ── comp-suite Task 9: A WALKTHROUGH PAGE SHOWS ITS DOCUMENT'S APPROVAL ─────────────────────────────────────
        # `approval_verdict` read directly over constructed repositories (9.5–9.7, 9.10, 9.11); the `/_approval` route
        # through `_drive_get` with ROOT and REPO swapped (9.9, 9.12); RELOAD_JS's approval block under node (9.8,
        # 9.8c, 9.13). Each world is built INSIDE its case, so a shard that runs one case alone still has it.
        _SPEC9 = "docs/superpowers/specs/x.md"
        _WALKPAGE9 = ('<meta name="page-type" content="walkthrough">'
                      f'<meta name="walks" content="{_SPEC9}"><h1>a walkthrough</h1>')

        def _av9(page_html, repo):
            fn = globals().get("approval_verdict")
            return "MISSING approval_verdict()" if fn is None else fn(page_html, repo)

        def _doc9(repo, text):
            d = repo / _SPEC9
            d.parent.mkdir(parents=True, exist_ok=True)
            d.write_text(text)
            return d

        def _c95():
            r = root / "ap95"
            d = _doc9(r, "# X\n\n**Status:** 🟠 current — walked through 12-02.\n")
            pg = root / "ap95-page.html"
            pg.write_text(_WALKPAGE9)
            before = pg.read_bytes()
            a = _av9(pg.read_text(), r)
            d.write_text("# X\n\n**Status:** 🟠 current — APPROVED by the owner 2026-12-03 20:44 on the page.\n")
            b = _av9(pg.read_text(), r)
            return (a, b, pg.read_bytes() == before) == (f"open {_SPEC9}", f"approved 2026-12-03 20:44 {_SPEC9}", True)
        case("comp-suite 9.5: the verdict follows the DOCUMENT — open, then approved once the sentence is added, "
             "the page file untouched between", _c95)

        def _c96():
            r = root / "ap96"
            (r / "docs" / "superpowers" / "specs").mkdir(parents=True, exist_ok=True)
            absent = _av9(_WALKPAGE9, r)
            outside = root / "ap96-outside.md"
            outside.write_text("# O\n\n**Status:** 🟠 current — APPROVED by the owner 2026-12-03\n")
            link = r / _SPEC9
            if not link.is_symlink():
                link.symlink_to(outside)
            escaped = _av9(_WALKPAGE9, r)
            return absent.startswith(f"unread {_SPEC9}") and escaped.startswith(f"unread {_SPEC9}")
        case("comp-suite 9.6: an ABSENT walked document, and one that is a symlink out of the repository, are "
             "unread — never open, never approved", _c96)

        def _c97():
            r = root / "ap97"
            _doc9(r, "# X\n\n**Status:** 🟠 current — APPROVED by the owner 2026-12-03\n")
            walks = f'<meta name="walks" content="{_SPEC9}">'
            topic = '<meta name="page-type" content="topic">' + walks + "<h1>t</h1>"
            generated = walks + '<h1>goal tree</h1><div id="tray"></div>'
            legacy = "<h1>an old page</h1><p data-decision>Ship?</p>"
            return [_av9(p, r) for p in (topic, generated, legacy)] == ["none", "none", "none"]
        case("comp-suite 9.7: a topic page, a generated page and a legacy page answer `none`, even when each names "
             "an approved document", _c97)

        def _run_approval_js(verdict, fail=False, js=None, search=None):
            """RELOAD_JS (or `js`) on a stub whose `.ex-pick button` query answers two buttons with a `disabled`
            property, whose body records each inserted banner's text, and whose `/_approval` fetch answers
            `verdict` (or rejects when `fail`). Returns {banner, disabled, exApproval}, or a CANNOT RUN string.
            ⟳ S3 r2 (CL2-L4): with `search` (the page's `location.search`) the result also carries `gets`, every
            `/_approval` URL the page fetched."""
            import json as _j
            src = (RELOAD_JS if js is None else js).strip().removeprefix("<script>").removesuffix("</script>")
            stub = ("var inserted=[];var btns=[{disabled:false},{disabled:false}];var G=globalThis;"
                    "G.document={getElementById:function(){return null;},"
                    "querySelectorAll:function(s){return s==='.ex-pick button'?btns:[];},"
                    "createElement:function(){return {textContent:'',className:'',style:{}};},"
                    "body:{firstChild:null,insertBefore:function(n){inserted.push(n.textContent);return n;}},"
                    "addEventListener:function(){},activeElement:null,visibilityState:'visible'};"
                    "G.window=G;G.scrollY=0;G.scrollTo=function(){};G.addEventListener=function(){};"
                    "G.setInterval=function(){};"
                    "Object.defineProperty(G,'location',{configurable:true,value:{pathname:'/w.html',search:APSEARCH,"
                    "reload:function(){}}});var apGets=[];"
                    "G.sessionStorage={getItem:function(){return null;},setItem:function(){},removeItem:function(){}};"
                    "G.fetch=function(u){if(u.indexOf('/_approval')===0){apGets.push(u);"
                    "if(APFAIL)return Promise.reject(new Error('down'));"
                    "return Promise.resolve({ok:true,text:function(){return Promise.resolve(APVERDICT);}});}"
                    "return Promise.resolve({ok:true,text:function(){return Promise.resolve("
                    "u.indexOf('/_stale')===0?'fresh':'r1');}});};"
                    ).replace("APFAIL", _j.dumps(fail)).replace("APVERDICT", _j.dumps(verdict)).replace(
                        "APSEARCH", _j.dumps(search or ""))
            prog = (stub + src + "\nsetTimeout(function(){console.log(JSON.stringify({banner:inserted,"
                    "disabled:btns.map(function(b){return b.disabled;}),"
                    + ("gets:apGets," if search is not None else "") +
                    "exApproval:G.exApproval===undefined?null:G.exApproval}));},50);")
            try:
                r = subprocess.run(["node", "-e", prog], capture_output=True, text=True, timeout=30)
                if r.returncode:
                    return f"CANNOT RUN: node rc={r.returncode} {r.stderr.strip()[:160]}"
                return _j.loads(r.stdout.strip().splitlines()[-1])
            except FileNotFoundError:
                return "CANNOT RUN: node is not on PATH — treat this as NOT RUN"
            except Exception as e:
                return f"CANNOT RUN: {e}"

        _APPROVED9 = "approved 2026-12-03 20:44 docs/x.md"
        _BANNER9 = ["APPROVED 2026-12-03 20:44 — docs/x.md. This page is a record; its decision cards are closed."]

        def _c98():
            a = _run_approval_js(_APPROVED9)
            o = _run_approval_js("open docs/x.md")
            return (a == {"banner": _BANNER9, "disabled": [True, True], "exApproval": "approved"}
                    and o == {"banner": [], "disabled": [False, False], "exApproval": "open"})
        case("comp-suite 9.8: `approved` draws the banner, disables every card button and sets exApproval; `open` "
             "draws nothing and disables nothing", _c98)

        # ⟳ 2026-12-09 S3 r2 (Claude CL2-L4): a page opened with `?source=local` asks `/_approval` for the working
        # tree's verdict — the flag rides along; a page without it, or with a different value, does not send it.
        def _c98d():
            got = [(_run_approval_js("open docs/x.md", search=q) or {}) for q in ("?source=local", "", "?source=localx")]
            return [g.get("gets") if isinstance(g, dict) else g for g in got] == [
                ["/_approval?p=%2Fw.html&source=local"], ["/_approval?p=%2Fw.html"], ["/_approval?p=%2Fw.html"]]
        case("comp-suite 9.8d (CL2-L4): the page's verdict fetch carries `&source=local` when the page was opened "
             "with `?source=local`, and not otherwise", _c98d)

        def _c98c():
            begin, end = "// ── approval (comp-suite Task 9)", "// ── end approval"
            if begin not in RELOAD_JS or end not in RELOAD_JS:
                return False
            cut = RELOAD_JS.split(begin, 1)[0] + RELOAD_JS.split(end, 1)[1]
            c = _run_approval_js(_APPROVED9, js=cut)
            return (isinstance(c, dict) and c["banner"] != _BANNER9 and c["disabled"] != [True, True]
                    and c["exApproval"] != "approved")
        case("comp-suite 9.8c (negative control): RELOAD_JS with its approval block CUT OUT, through the same stub, "
             "draws no banner, disables nothing and sets no verdict — so 9.8 is not passed by the stub", _c98c)

        def _c913():
            f = _run_approval_js("ignored", fail=True)
            return (isinstance(f, dict) and f["exApproval"] == "unread" and f["disabled"] == [False, False]
                    and any("approval state NOT READ" in b and "the server did not answer" in b for b in f["banner"]))
        case("comp-suite 9.13: a FAILED verdict fetch is NOT READ — exApproval `unread` and a warning banner that "
             "names `the server did not answer`, never silence", _c913)

        def _route9(served_root, repo, url):
            _sav9 = (globals()["ROOT"], globals()["REPO"])
            try:
                globals()["ROOT"], globals()["REPO"] = served_root, repo
                return _drive_get(url)
            finally:
                globals()["ROOT"], globals()["REPO"] = _sav9

        def _c99():
            sr = root / "ap99-served"
            sr.mkdir(exist_ok=True)
            got = [_route9(sr, root / "ap99-repo", u) for u in ("/_approval?p=/nope.html", "/_approval?p=%00",
                                                               "/_approval?p=/nope")]
            return all(g[0] == 200 and g[1] == b"none" for g in got)
        case("comp-suite 9.9: `/_approval` on an unknown page and on `%00` answers `none` — no traceback", _c99)

        def _c910():
            r = root / "ap910"
            vals = []
            for text in ("# X\n\n**Status: APPROVED by the owner 2026-12-03 20:41 on the walkthrough page.\n",
                         "# X\n\nno status here\n",
                         "# X\n\n**Status:** 🟠 current — APPROVED by the owner 2026-12-03 20:41\n"):
                _doc9(r, text)
                vals.append(_av9(_WALKPAGE9, r))
            return (vals[0].startswith(f"unread {_SPEC9}: Status not readable")
                    and vals[1].startswith(f"unread {_SPEC9}: Status not readable")
                    and vals[2] == f"approved 2026-12-03 20:41 {_SPEC9}")
        case("comp-suite 9.10: a Status the grammar cannot read (the 12-02 bold form; no line at all) is unread, "
             "never open — and the well-formed line is approved", _c910)

        def _c911():
            r = root / "ap911"
            _doc9(r, "# X\n\n**Status:** ⛔ obsolete — APPROVED by the owner 2026-11-02; superseded by y.md\n")
            a = _av9(_WALKPAGE9, r)
            _doc9(r, "# X\n\n**Status:** 🟠 current — APPROVED by the owner 2026-11-02; superseded by y.md\n")
            b = _av9(_WALKPAGE9, r)
            return (a, b) == (f"obsolete {_SPEC9}", f"approved 2026-11-02 {_SPEC9}")
        case("comp-suite 9.11: an OBSOLETE document is closed as obsolete, not approved — the same file with "
             "`🟠 current` is approved", _c911)

        def _c912():
            a, b = root / "ap912-A", root / "ap912-B"
            _doc9(a, "# X\n\n**Status:** 🟠 current — APPROVED by the owner 2026-12-03\n")
            _doc9(b, "# X\n\n**Status:** 🟠 current — walked, not decided.\n")
            served = b / "docs" / "explainers"
            served.mkdir(parents=True, exist_ok=True)
            (served / "w.html").write_text(_WALKPAGE9)
            got = _route9(served, a, "/_approval?p=/w.html")
            return got[0] == 200 and got[1] == f"open {_SPEC9}".encode()
        case("comp-suite 9.12: the route reads the SERVED project's document (`<B>/docs/explainers` → B), not the "
             "checkout the server was loaded from", _c912)

        # ⟳ 2026-12-09 comp-suite S3 r1 (Codex X-M4): a served root that is NOT a project's docs/explainers has no
        # repository for a walked document — the route says so (`unread`), never reading the SERVER's own checkout.
        # The adjacent negative: a topic page under the same root still answers `none` (it walks nothing).
        # ⟳ 2026-12-09 S3 r2 (Claude CL2-H1): r1's version asserted `unread` for every root not LEXICALLY named
        # `<p>/docs/explainers` — including the owner's default `~/explainers`, a SYMLINK to one, so every walkthrough
        # read `unread`. The rule is about where the root RESOLVES: the same case now holds the symlinked root (the
        # `~/explainers` shape, no git) reading its project's document `approved`, beside the really-outside root.
        def _c912b():
            a = root / "ap912b-A"
            _doc9(a, "# X\n\n**Status:** 🟠 current — APPROVED by the owner 2026-12-03\n")
            served = root / "ap912b-served" / "explainers"
            served.mkdir(parents=True, exist_ok=True)
            (served / "w.html").write_text(_WALKPAGE9)
            (served / "t.html").write_text('<meta name="page-type" content="topic"><h1>t</h1>')
            w = _route9(served, a, "/_approval?p=/w.html")
            t = _route9(served, a, "/_approval?p=/t.html")
            proj = root / "ap912b-proj"
            _doc9(proj, "# X\n\n**Status:** 🟠 current — APPROVED by the owner 2026-12-04\n")
            pages = proj / "docs" / "explainers"
            pages.mkdir(parents=True, exist_ok=True)
            (pages / "w.html").write_text(_WALKPAGE9)
            link = root / "ap912b-home" / "explainers"
            link.parent.mkdir(parents=True, exist_ok=True)
            if not link.is_symlink():
                link.symlink_to(pages, target_is_directory=True)
            via = _route9(link, a, "/_approval?p=/w.html")
            return (w[0], w[1].decode().startswith(f"unread {_SPEC9}: ") and "docs/explainers" in w[1].decode(),
                    t[1], via[:2]) == (200, True, b"none", (200, f"approved 2026-12-04 {_SPEC9}".encode()))
        case("comp-suite 9.12b (X-M4, CL2-H1): a served root that RESOLVES outside any project's docs/explainers answers "
             "`unread` naming why — never the server's own checkout's verdict, and a topic page there `none`; a root that "
             "is a SYMLINK to a project's docs/explainers (`~/explainers`) reads that project's document", _c912b)

        # ⟳ 2026-12-09 S3 r2 (Claude CL2-L5): the route's git calls SHARE one deadline, APPROVAL_GIT_BUDGET (under the
        # page's 15 s no-verdict message): past the deadline `_git_bytes` runs nothing and answers 124 (outside one, the
        # same missing cwd is git's own 127); every git call `/_approval` makes sees a deadline at most the budget away;
        # and the deadline is gone after the request.
        def _c921():
            gone = root / "ap921-no-such-dir"
            with git_deadline(0):
                past = _git_bytes(["--version"], gone)
            with git_deadline(30):   # a deadline not yet reached runs the call (git's own 127 for the missing cwd)
                within = _git_bytes(["--version"], gone)
            outside = _git_bytes(["--version"], gone)
            seen = []
            real = globals()["_git_bytes"]

            def spy(args, cwd):
                at = getattr(_GIT_DEADLINE, "at", None)
                seen.append(None if at is None else at - time.monotonic())
                return real(args, cwd)
            pages = root / "ap921" / "docs" / "explainers"
            pages.mkdir(parents=True, exist_ok=True)
            (pages / "w.html").write_text(_WALKPAGE9)
            globals()["_git_bytes"] = spy
            try:
                got = _route9(pages, root / "ap921-other", "/_approval?p=/w.html")
            finally:
                globals()["_git_bytes"] = real
            return (past[0], within[0], outside[0], got[0], len(seen) > 0,
                    all(r is not None and 0 < r <= APPROVAL_GIT_BUDGET for r in seen),
                    APPROVAL_GIT_BUDGET <= 10, getattr(_GIT_DEADLINE, "at", None)) == (124, 127, 127, 200, True, True,
                                                                                       True, None)
        # ⟳ 2026-12-09 S3 r3 (Codex X3-L1): a git call that TIMES OUT while running answers 124, as documented — the
        # broad `SubprocessError` handler used to take it first and answer 127 ("git could not run"). Both codes in one
        # case: the same call with `subprocess.run` raising TimeoutExpired, then raising a plain SubprocessError.
        def _c922():
            real_run = subprocess.run
            out = []
            for exc in (subprocess.TimeoutExpired(["git"], 1), subprocess.SubprocessError("no")):
                def boom(*_a, _exc=exc, **_k):
                    raise _exc
                subprocess.run = boom
                try:
                    with git_deadline(5):
                        out.append(_git_bytes(["status"], root))
                    out.append(_git_bytes(["status"], root))
                finally:
                    subprocess.run = real_run
            return out == [(124, b""), (124, b""), (127, b""), (127, b"")]
        case("comp-suite 9.22 (X3-L1): a git call that times out while RUNNING answers 124, inside a deadline and "
             "outside one; one that could not run answers 127", _c922)
        case("comp-suite 9.21 (CL2-L5): `/_approval`'s git calls share ONE deadline of APPROVAL_GIT_BUDGET s (≤ 10, "
             "under the page's 15 s) — a call past it runs nothing (124), and none is left after the request", _c921)

        # ⛔ r2 MEDIUM 5 — `do_POST`'s whole preamble was uncased, including the length wiring.
        case("do_POST refuses an unknown route before reading any body",
             lambda: _drive_post("/nope", b"{}")[0] == 404)
        case("a zero-length body is refused, not parsed",
             lambda: _drive_post("/questions", b"", length=0)[0] == 413)
        case("a body larger than MAX_BODY is refused before it is read",
             lambda: _drive_post("/questions", b"{}", length=MAX_BODY + 1)[0] == 413)
        case("a non-numeric Content-Length is a 400, not a crash",
             lambda: _drive_post("/questions", b"{}",
                                 headers={"Content-Length": "abc"})[0] == 400)
        # ⚠ WRAPPED, because under its own mutation the handler RAISES rather than returning: with
        # the isinstance check gone, `question_text([1,2])` calls `.get` on a list. A raise makes
        # the parsed case name carry exception text and the manifest entry unattributable — the
        # bound this file documents three screens up. Reporting it as a value keeps the kill namable.
        case("a JSON array is refused — the contract is an OBJECT",
             lambda: _raises(lambda: _drive_post("/questions", b"[1,2]"), Exception) is False
                     and _drive_post("/questions", b"[1,2]")[0] == 400)
        # ⟳ r3 MEDIUM 2(b) — THE OLD NAME CREDITED THE STRICT DECODE, AND MEASUREMENT SAYS
        # OTHERWISE: `.decode("utf-8")` -> `.decode("utf-8", "ignore")` survived 188/188, because
        # `b"\xff\xfe"` decoded leniently is `'\ufffd\ufffd'` and `json.loads` raises
        # `JSONDecodeError` on that anyway — the 400 comes from the parser either way. The property
        # that IS real and worth keeping: undecodable bytes get a REPLY rather than a dropped
        # connection, which is backlog #87's symptom.
        case("undecodable bytes get a 400 reply, not a dropped connection",
             lambda: _drive_post("/questions", b"\xff\xfe")[0] == 400)
        # ⛔ THE MEASURED 2026-08-17 BUG: the right question under the wrong key. The 400 must NAME
        # the keys it got, or the caller cannot tell a typo from a rejection.
        case("a wrong key is refused AND the reply names the keys it actually got",
             lambda: (lambda r: r[0] == 400 and b"questoin" in r[1])(
                 _drive_post("/questions", b'{"questoin": "hi"}')))

        # ⛔ r2 MEDIUM 6 — an unknown path must 404 rather than reach anything downstream.
        # ⟳ r3 MEDIUM 2(a) — THE NAME USED TO CLAIM MORE THAN THE CASE CAN TEST. It said "…not an
        # unhandled KeyError on the suffix map", and deleting `".md"` from that map survived
        # 188/188: this fixture returns 404 at `resolved is None`, one line ABOVE the map, and never
        # reaches it. The map in fact cannot be reached by an unknown path at all — `SERVABLE` and
        # the map carry the same six keys, so anything resolvable has an entry. The clause described
        # a property the case is structurally unable to assert, which is a coverage claim that
        # overstates. Renamed to what it does test.
        case("an unknown path is a 404", lambda: _drive_get("/yps-no-such-page-2026-09-16.md")[0] == 404)

        # ── /questions: the WRITE, which is the whole point of the channel ──────────────────
        # ⛔⛔ r3 HIGH 1. `question_text`'s docstring is the longest justification in this file and
        # its subject is one measured incident: a POST answered `{"ok": true}` and appended
        # "(empty)", so *"the caller had no way to learn its words were gone"*. EIGHT cases guard
        # the empty-question half. ZERO guarded the write. MEASURED, each alone at **188/188
        # SURVIVED**: deleting the append entirely; `"a"` -> `"w"` (truncating every past question);
        # deleting the `mkdir`; and the success body becoming `{"ok": false}`.
        # ⭐ Round 2's M5 added seven cases to `do_POST`'s PREAMBLE and none to its SUCCESS ARM —
        # the same fix-the-instance-miss-the-class this branch has now hit at three different
        # depths. The channel whose entire job is carrying the user's words back could drop them
        # and report success, which is `CLAUDE.md`'s *"cannot run" is a FAILURE, never a pass*.
        #
        # ⚠ IT BUILDS ITS OWN WORLD, for the reason round 2's `/_stale` cases were rewritten:
        # `QUESTIONS` and `ROOT` are module globals under the reader's real `$HOME`, and a case
        # that wrote there would both assert the ambient world and touch the reader's file.
        def _drive_question(payload_bytes, *, existing=None):
            """POST /questions through the REAL do_POST against a sandbox ROOT/QUESTIONS.

            Returns (code, body, file_text_or_None). The file is read back — asserting the REPLY
            is exactly what the 2026-08-17 incident proved insufficient."""
            _qroot = root / "q-sandbox"
            _qroot.mkdir(exist_ok=True)
            _qfile = _qroot / "questions.md"
            if existing is None:
                _qfile.unlink(missing_ok=True)
            else:
                _qfile.write_text(existing)
            _sav = (globals()["ROOT"], globals()["QUESTIONS"])
            try:
                globals()["ROOT"], globals()["QUESTIONS"] = _qroot, _qfile
                code, body = _drive_post("/questions", payload_bytes)
            finally:
                globals()["ROOT"], globals()["QUESTIONS"] = _sav
            return code, body, (_qfile.read_text() if _qfile.exists() else None)
        _q = b'{"doc": "brief.html", "text": "does the reservation ever release?"}'

        def _post_from(route, origin, host="127.0.0.1:7391", raw=None):
            raw = _q if raw is None else raw
            return _drive_post(route, raw, headers={"Content-Length": str(len(raw)), "Origin": origin, "Host": host})[0]
        case("⛔ #625 r1: a POST from ANOTHER site is refused 403 on both routes, before the body is read; "
             "the page's own POST is not",
             lambda: (_post_from("/questions", "https://evil.example"), _post_from("/regenerate", "https://evil.example"),
                      _post_from("/questions", "http://127.0.0.1:7391", host="rebound.evil.example"),
                      _post_from("/nope", "https://evil.example"),
                      _post_from("/regenerate", "http://127.0.0.1:7391") != 403)
             == (403, 403, 403, 404, True))
        case("⛔ #625 r2: …and the refusal comes before the body is PARSED — a foreign POST whose body is not JSON is a 403, "
             "where the page's own is a 400",
             lambda: (_post_from("/questions", "https://evil.example", raw=b"{"),
                      _post_from("/questions", "http://127.0.0.1:7391", raw=b"{")) == (403, 400))
        case("/questions actually WRITES the question — the reply is not the evidence",
             lambda: "does the reservation ever release?" in (_drive_question(_q)[2] or ""))
        case("…and answers ok only when it did", lambda: _drive_question(_q)[0] == 200)
        # ⛔ APPEND, NOT TRUNCATE. `"a"` -> `"w"` silently destroys every question ever asked, and
        # the reply is identical either way — which is exactly the failure mode the docstring names.
        case("/questions APPENDS — an earlier question survives a later one",
             lambda: "an older question" in (_drive_question(_q, existing="an older question\n")[2] or ""))
        # ⛔ THE DIRECTORY IS CREATED, or the append raises and the caller gets a dropped connection.
        case("/questions creates its directory rather than raising on a fresh machine",
             lambda: _raises(lambda: _drive_question(_q), Exception) is False)

        # ⛔ r3 MEDIUM 1 — the seven allow-list cases call `_regenerate` DIRECTLY, so nothing proved
        # `POST /regenerate` reaches it. MEASURED: `if route == "/regenerate":` ->
        # `"/regenerate-disabled"` survived 188/188 — a real POST would fall into the questions arm
        # and answer a 400 about a missing "text" field. The argument was cased at the function and
        # not at the WIRING.
        def _drive_regen_route(payload_bytes):
            _regen_calls.clear()
            _real = globals()["REGEN_EXEC"]
            def _spy(*a, **k):
                _regen_calls.append((a, k))
                return _ok_runner(*a, **k)
            try:
                globals()["REGEN_EXEC"] = _spy
                return _drive_post("/regenerate", payload_bytes)
            finally:
                globals()["REGEN_EXEC"] = _real
        case("POST /regenerate REACHES the allow-list the seven cases above defend",
             lambda: (_drive_regen_route(json.dumps({"page": _page}).encode()),
                      len(_regen_calls) == 1
                      and _regen_calls[0][0][0][1:] == [str(PAGE_RUNNER), "--page", _page])[1])

        # ⛔ r3 MEDIUM 5 — `_send`'s Content-TYPE VALUE was unasserted; only its presence was.
        # `send_header("Content-Type", ctype)` -> a hardcoded `"text/plain"` survived 188/188, i.e.
        # every page in the server served as plain text with nothing going red.
        case("_send passes the caller's content type through, not a hardcoded one",
             lambda: dict(_sent_headers_for("application/json")).get("content-type")
                     == "application/json")

        # ── the /src/ reach verdict's FOUR clauses ────────────────────────────────────────
        # ⛔⛔ r1 HIGH 1, AND IT IS THIS BRANCH'S OWN HEADLINE MOVE COMMITTED AGAINST ITSELF.
        # Seeding the manifest found that `SERVABLE` excludes `.env*` — clause 2 of the security
        # verdict at `:238` — had no case. That was fixed. But the sentence has FOUR clauses and
        # the branch stopped at the one it tripped over. MEASURED by the reviewer: `HOST` changed
        # to `0.0.0.0` passed **149/149**, and `_send` gaining an `Access-Control-Allow-Origin: *`
        # header passed **149/149**. `after fixing, SEARCH for the class` — enumerate the sentence.
        # ⛔⛔ TWO FACTS, BECAUSE ONE OF THEM GUARDS NOTHING ON ITS OWN — r2 HIGH 2. The first
        # version asserted only `HOST == "127.0.0.1"`, which certifies the value of a CONSTANT.
        # MEASURED: leaving `HOST` alone and changing the bind at `:1272` to a literal `"0.0.0.0"`
        # passed **167/167** — so the manifest entry named "the listener stops being loopback" was
        # certifying a claim that could be false. The property is *what the server binds to*, and
        # it needs the constant to be loopback AND the bind to use the constant.
        case("the listener is loopback — clause 3 of the /src/ reach verdict",
             lambda: HOST == "127.0.0.1")
        case("…and start() binds THAT constant, not a literal of its own",
             lambda: "ThreadingHTTPServer((HOST, PORT)" in inspect.getsource(start))
        # ⚠ ASSERTED ON WHAT `_send` EMITS, not on the absence of a string in source: the claim at
        # `:1065` is that no OTHER site can read private source through this server, and that is a
        # property of the RESPONSE. A source-text case would pass on a header added via a helper.
        def _sent_headers_for(ctype, code=200):
            seen = []
            h = object.__new__(Handler)
            h.send_response = lambda c: seen.append(("status", c))
            h.send_header = lambda k, v: seen.append((k.lower(), v))
            h.end_headers = lambda: None
            h.wfile = type("W", (), {"write": staticmethod(lambda b: None)})()
            Handler._send(h, code, b"x", ctype)
            return seen
        _sent_headers = lambda code=200: _sent_headers_for("text/plain", code)
        case("no CORS header is emitted — clause 4, the one the whole paragraph rests on",
             lambda: not any(k.startswith("access-control-") for k, _ in _sent_headers()))
        case("…and the response still carries the headers it is supposed to",
             lambda: {"content-type", "content-length"} <= {k for k, _ in _sent_headers()})

        # ── r1 HIGH 2: `_regenerate` had zero cases, and a timeout reported as success survived ──
        # ⛔ `:1192` says it in this project's house style — *"A timeout is NOT a failure to report
        # as 'rebuilt' … silence here reads as success"* — which is `CLAUDE.md`'s **"cannot run" is
        # a FAILURE, never a pass** written into a handler. MEASURED: turning that 504 arm into a
        # `200 {"ok": true}` passed **149/149**. The highest-consequence function in the file, and
        # the manifest written to end this file's unratcheted status did not touch it.
        # ⚠ IT RECORDS THE ARGUMENTS, and the first version did not — r2 MEDIUM 3. A stub that
        # only stands in for `subprocess.run`'s RESULT cannot see what the handler was about to
        # execute, so every claim in the docstring above about argv was unfalsifiable through it.
        _regen_calls: list = []
        def _drive_regen(payload, runner):
            """POST /regenerate through the REAL handler. Returns (code, body); argv lands in
            `_regen_calls`, so a case can assert WHAT WOULD HAVE RUN, not merely the reply."""
            got = {}
            _regen_calls.clear()
            h = object.__new__(Handler)
            h._send = lambda code, body, ctype: got.update(code=code, body=body)
            _real = globals()["REGEN_EXEC"]
            def _spy(*a, **k):
                _regen_calls.append((a, k))
                return runner(*a, **k)
            try:
                globals()["REGEN_EXEC"] = _spy
                Handler._regenerate(h, payload)
            finally:
                globals()["REGEN_EXEC"] = _real
            return got.get("code"), got.get("body", b"")
        def _timeout_runner(*_a, **_k):
            raise subprocess.TimeoutExpired(cmd="x", timeout=REGEN_TIMEOUT)
        _ok_runner = lambda *_a, **_k: type("R", (), {"returncode": 0, "stdout": "", "stderr": ""})()
        _warn_runner = lambda *_a, **_k: type(
            "R", (), {"returncode": 0, "stdout": "⚠ no Ask tray\n", "stderr": ""})()
        _page = sorted(REGENERABLE)[0]
        # fix-493 post-review fold (check-fixture-variation): `generated_page` is driven at TWO distinct names, each
        # held to an independent literal, so a body that ignores `name` (or spells one page) cannot pass.
        case("fix-493 fold: generated_page names the file each page's generator writes — two names, two files in "
             "GENERATED_DIR",
             lambda: [(p.parent == GENERATED_DIR, p.name) for p in (generated_page("zz-alpha"),
                                                                   generated_page("zz-beta"))]
             == [(True, "zz-alpha.html"), (True, "zz-beta.html")])
        # ⛔ explain wave 2 Task 11 r1 (Codex CX-M2): gen-backlog-page writes its page under the SERVED root, so a
        # failed rebuild's marker must sit beside THAT page — where `/_stale` reads — and never in GENERATED_DIR.
        # The world is built: ROOT and GENERATED_DIR are two distinct sandboxes, the page is under ROOT, and a page of
        # another name (zz-other) still answers GENERATED_DIR, so a body that sends every page to ROOT fails too.
        def _served_root_marker():
            d = pathlib.Path(tempfile.mkdtemp(dir=root))
            _r, _g = d / "served", d / "gen"
            _r.mkdir(); _g.mkdir()
            (_r / "backlog-table.html").write_text("<p>page</p>")
            os.utime(_r / "backlog-table.html", (100, 100))
            _sav = (globals()["ROOT"], globals()["GENERATED_DIR"])
            try:
                globals()["ROOT"], globals()["GENERATED_DIR"] = _r, _g
                mark_failed(generated_page("backlog-table"), "exit 1")
                got = [_drive_get("/_stale?p=/backlog-table")[1], sorted(p.name for p in _g.iterdir()),
                       generated_page("zz-other") == _g / "zz-other.html"]
                # a RELATIVE root is made absolute in this process's cwd, as regen-pages hands it to the generator
                globals()["ROOT"] = pathlib.Path("zz-rel-root")
                return got + [generated_page("backlog-table") == pathlib.Path.cwd() / "zz-rel-root" / "backlog-table.html"]
            finally:
                globals()["ROOT"], globals()["GENERATED_DIR"] = _sav
        case("⛔ explain wave 2 Task 11 r1 (Codex CX-M2): backlog-table's failed-rebuild marker is written beside the "
             "page under the served root, so /_stale answers `failed` there; nothing lands in GENERATED_DIR, and "
             "another page still answers GENERATED_DIR; a relative root is answered absolute in the cwd",
             lambda: _served_root_marker() == [b"failed", [], True, True])

        # The features page is written under the served root too. Two roots, so a fixed answer fails; GENERATED_DIR is a
        # third folder, which a page that no generator of this project writes keeps answering.
        def _features_page_under(name):
            d = pathlib.Path(tempfile.mkdtemp(dir=root))
            _sav = (globals()["ROOT"], globals()["GENERATED_DIR"])
            try:
                globals()["ROOT"], globals()["GENERATED_DIR"] = d / name, d / "gen"
                return (generated_page("features").relative_to(d).as_posix(),
                        generated_page("zz-other").relative_to(d).as_posix())
            finally:
                globals()["ROOT"], globals()["GENERATED_DIR"] = _sav
        case("explain wave 3 cut J: generated_page names the features page under the served root, at two roots, while "
             "a page outside SERVED_ROOT_PAGES still answers GENERATED_DIR",
             lambda: [_features_page_under("served-a"), _features_page_under("served-b")]
             == [("served-a/features.html", "gen/zz-other.html"), ("served-b/features.html", "gen/zz-other.html")])
        # backlog #1115, backlog #1147: the goal tree page and the goals page are written under the served root as well. A
        # page of the same name lies in GENERATED_DIR, so a server that still looks there answers with the other file.
        # Two roots.
        def _page_under(key, name):
            d = pathlib.Path(tempfile.mkdtemp(dir=root))
            _r, _g = d / name, d / "gen"
            for folder, text in ((_r, f"<p>the page in {name}</p>"), (_g, "<p>the home folder's page</p>")):
                folder.mkdir()
                (folder / f"{key}.html").write_text(text)
                os.utime(folder / f"{key}.html", (100, 100))
            _sav = (globals()["ROOT"], globals()["GENERATED_DIR"])
            try:
                globals()["ROOT"], globals()["GENERATED_DIR"] = _r, _g
                page = generated_page(key)
                mark_failed(page, "exit 1")
                return (page.relative_to(d).as_posix(), f"<p>the page in {name}</p>".encode() in _drive_get(f"/{key}")[1],
                        _drive_get(f"/_stale?p=/{key}")[1], sorted(p.name for p in _r.iterdir()),
                        sorted(p.name for p in _g.iterdir()))
            finally:
                globals()["ROOT"], globals()["GENERATED_DIR"] = _sav
        case("explain wave 4 cut 1: the server reads the goal tree page from the page root",
             lambda: [_page_under("goal-tree", "served-a"), _page_under("goal-tree", "served-b")]
             == [(f"{n}/goal-tree.html", True, b"failed", ["goal-tree.html", "goal-tree.html.regen-failed"],
                  ["goal-tree.html"]) for n in ("served-a", "served-b")])
        case("backlog #1147: the server reads the goals page from the page root: a failed rebuild leaves its record beside "
             "the page there, and /_stale answers failed",
             lambda: [_page_under("goals", "served-a"), _page_under("goals", "served-b")]
             == [(f"{n}/goals.html", True, b"failed", ["goals.html", "goals.html.regen-failed"], ["goals.html"])
                 for n in ("served-a", "served-b")])
        case("a regenerate TIMEOUT is 504 NOT REBUILT, never a reported success",
             lambda: _drive_regen({"page": _page}, _timeout_runner)[0] == 504)

        # ⛔ fix-493 r1 (Codex H2): a TIMEOUT leaves the failed-rebuild marker beside the page it asked to rebuild,
        # back-dated to the click — so a later visitor sees the FAILED banner, and a rebuild that finished after the
        # click began (here: the runner wrote the page, then overran its cleanup) outranks it.
        def _timeout_marks(rebuilt):
            pg = generated_page(_page)
            pg.write_text("<p>old</p>")
            os.utime(pg, (1, 1))
            failed_marker(pg).unlink(missing_ok=True)

            def runner(*_a, **_k):
                if rebuilt:
                    # ⛔ issue #747 (nightly sweep red, control run 540/541): the click is stamped by time.time_ns(),
                    # but Linux dates a file write from the kernel's COARSE clock, up to one tick (~4-10 ms) behind
                    # it — so a page rewritten microseconds after the click could carry an EARLIER mtime and lose to
                    # the marker. A real rebuild takes seconds; 50 ms puts this one past any tick, and keeps the page
                    # OLDER than a marker written after the runner returns (the "ignores since_ns" mutant still dies).
                    time.sleep(0.05)
                    pg.write_text("<p>new</p>")
                raise subprocess.TimeoutExpired(cmd="x", timeout=REGEN_TIMEOUT)
            code = _drive_regen({"page": _page}, runner)[0]
            return code, failed_marker(pg).is_file(), rebuild_failed(pg)
        case("⛔ fix-493 r1 (Codex H2): a Refresh TIMEOUT marks the page it asked to rebuild FAILED — and a page the "
             "runner did rewrite before the deadline outranks that marker",
             lambda: [_timeout_marks(False), _timeout_marks(True)] == [(504, True, True), (504, True, False)])
        case("…and it says NOT REBUILT, so silence cannot read as success",
             lambda: b"NOT REBUILT" in _drive_regen({"page": _page}, _timeout_runner)[1])
        # ⛔ exit 0 is NOT a clean rebuild — a Codex Medium that was FIXED and never cased.
        # Deleting the warning channel restores the degraded-gate-reports-success shape exactly.
        case("a rebuild that warns carries the warning to the caller, not a bare ok",
             lambda: b"warning" in _drive_regen({"page": _page}, _warn_runner)[1])
        case("…and a clean rebuild carries no warning",
             lambda: b"warning" not in _drive_regen({"page": _page}, _ok_runner)[1])
        # ⛔ A NON-STRING `page` MUST BE REFUSED, NOT HASHED — `REGENERABLE.get(["x"])` raises
        # `TypeError: unhashable type` inside the handler, which is the dropped-connection symptom
        # of backlog #87/#123 arriving at a third site.
        case("a non-string page is refused, not passed to a dict lookup that raises",
             lambda: _drive_regen({"page": ["dashboard"]}, _ok_runner)[0] == 400)
        # ⛔⛔ r2 HIGH 1 — THE ALLOW-LIST IS CALLED "THE WHOLE SECURITY ARGUMENT" AT `:1173` AND
        # NOTHING COULD FALSIFY IT. Round 1 added five cases to THIS function and cased the reply
        # shape, not the argument. MEASURED, each alone, all at **167/167 SURVIVED**:
        # `REGENERABLE.get(want)` -> `want`; a defaulted `.get(want, "gen-dashboard.py")`; a
        # `shell=True` f-string; `str(SCRIPTS / script)` -> `script`; and the 400 body dropping the
        # legal set. Proved by EXECUTION under the first: a POST of
        # `{"page": "../../../../../../tmp/evil.py"}` put that string on the command line and
        # answered `ok: true`.
        # ⚠ The key discriminator is a value that is a LEGAL SCRIPT NAME but not a KEY — an
        # allow-list that resolved the caller's string would accept it, a dict of literals refuses
        # it. A traversal fixture alone would also be refused by a `.get` with a default.
        _legal_script = REGENERABLE[_page]
        case("/regenerate refuses a real script NAME that is not an allow-list KEY",
             lambda: _drive_regen({"page": _legal_script}, _ok_runner)[0] == 400)
        case("…and refuses a traversal outright, never resolving it",
             lambda: _drive_regen({"page": "../../../../tmp/evil.py"}, _ok_runner)[0] == 400)
        case("…and the 400 names the legal set, so the caller is not left guessing",
             lambda: all(k.encode() in _drive_regen({"page": "nope"}, _ok_runner)[1]
                         for k in REGENERABLE))
        # ⛔ WHAT WOULD ACTUALLY HAVE RUN — the claim "nothing the caller sends reaches the command
        # line", asserted against the recorded argv rather than against the reply.
        case("the argv is exactly [python, the registered runner, --page, <allow-list key>] — nothing else",
             lambda: (_drive_regen({"page": _page}, _ok_runner),
                      _regen_calls[0][0][0] == [sys.executable, str(PAGE_RUNNER),
                                                "--page", _page])[1])
        # ⛔ backlog #408: EVERY key reaches the runner as itself — a lookup that resolved all of them to
        # one page, or passed the generator's script name, would rebuild the wrong page or none.
        case("backlog #408: every allow-listed page is routed through the runner under its OWN key",
             lambda: [(_drive_regen({"page": k}, _ok_runner), _regen_calls[0][0][0][1:])[1]
                      for k in sorted(REGENERABLE)]
                     == [[str(PAGE_RUNNER), "--page", k] for k in sorted(REGENERABLE)])
        case("…and it is a LIST argv with no shell — `shell=False` is the belt to that brace",
             lambda: (_drive_regen({"page": _page}, _ok_runner),
                      isinstance(_regen_calls[0][0][0], list)
                      and not _regen_calls[0][1].get("shell", False))[1])
        # review r2 X2: the rebuild gets what is LEFT of the click's bound, so it is just under the bound, never over.
        _bounded = lambda kw, b: b - 1 < (kw.get("timeout") or 0) <= b
        case("…and it is bounded by REGEN_TIMEOUT, not left to run forever",
             lambda: (_drive_regen({"page": _page}, _ok_runner),
                      _bounded(_regen_calls[0][1], REGEN_TIMEOUT))[1])
        # ⛔ Backlog #497: a page the runner gives a bound of its own (the real runner: the goal tree, 60 s) is
        # rebuilt within THAT bound — and only it; every other page keeps the default. ⟳ plan Task 4: over the
        # suite's registration, whose bounded page has 45 s, so the case reads the registered table, not a copy.
        case("backlog #497: a page with a registered bound of its own is rebuilt within it, not the 300 s default",
             lambda: (_regen_calls.clear(), _drive_regen({"page": _SUITE_BOUNDED}, _ok_runner),
                      _bounded(_regen_calls[0][1], REGEN_TIMEOUTS[_SUITE_BOUNDED]),
                      REGEN_TIMEOUTS[_SUITE_BOUNDED] == 45)[2:] == (True, True))
        case("…and a page with no bound of its own still gets REGEN_TIMEOUT",
             lambda: "fixture-one" not in REGEN_TIMEOUTS and (
                 _regen_calls.clear(), _drive_regen({"page": "fixture-one"}, _ok_runner),
                 _bounded(_regen_calls[0][1], REGEN_TIMEOUT))[2])
        case("…and a bounded page's timeout names the 45 s it actually waited",
             lambda: b"did not finish in 45s" in _drive_regen({"page": _SUITE_BOUNDED}, _timeout_runner)[1])
        # ⛔ review r2 X2 (Codex's input, scaled): two overlapping clicks. The second waited for the lock and then
        # got a FULL bound of its own — 79 ms and 159 ms at a 100 ms limit.
        # ⟳ backlog #928: the two clicks and the lock are real, the clock is a MODEL that only the rebuilds move, so a
        # pause of this machine costs nothing. The first click's rebuild ends once the second click asks for the lock.
        # Returned: each answer with the model time it came at, what each lock wait was allowed, and each rebuild.
        def _overlap(build):
            now, got, waits, allowed = [1000.0], [], [], []
            running, second_waits = threading.Event(), threading.Event()
            held = threading.Lock()

            class _Lock:
                def acquire(self, timeout=None):
                    waits.append(timeout)
                    if len(waits) == 2:
                        second_waits.set()
                    return held.acquire(timeout=-1 if timeout is None else timeout)
                release = staticmethod(held.release)

            def _rebuild(*_a, timeout, **_k):
                allowed.append(timeout)
                running.set()
                second_waits.wait(15)
                now[0] += min(timeout, build)
                if timeout < build:
                    raise subprocess.TimeoutExpired(cmd="x", timeout=timeout)
                return type("R", (), {"returncode": 0, "stdout": "", "stderr": ""})()

            def _click():
                h = object.__new__(Handler)
                h._send = lambda code, body, ctype: got.append((code, now[0] - 1000.0))
                Handler._regenerate(h, {"page": _SUITE_BOUNDED})
            real = globals()["REGEN_EXEC"], globals()["REGEN_LOCKS"], globals()["time"]
            try:
                globals().update(REGEN_EXEC=_rebuild, REGEN_LOCKS={_SUITE_BOUNDED: _Lock()},
                                 time=_module_with(real[2], monotonic=lambda: now[0]))
                ts = [threading.Thread(target=_click) for _ in range(2)]
                ts[0].start(); running.wait(15); ts[1].start()
                for t in ts:
                    t.join()
            finally:
                globals().update(REGEN_EXEC=real[0], REGEN_LOCKS=real[1], time=real[2])
            return got, waits, allowed
        case("⛔ review r2 X2: two overlapping Refresh clicks BOTH answer within the bound — the deadline is taken "
             "before the lock, and a click that cannot finish answers with the timeout",
             lambda: [_overlap(b) for b in (30.0, 40.0)]
             == [([(200, b), (504, 45.0)], [45, 45], [45.0, 45.0 - b]) for b in (30.0, 40.0)])
        # ⛔ THE 500 ARM IS THE SIBLING OF ROUND 1'S OWN HEADLINE, three lines below it, and it was
        # left uncased — *after fixing, SEARCH for the class*, failing one `if` later. A generator
        # that exits non-zero must not report a rebuild.
        _fail_runner = lambda *_a, **_k: type(
            "R", (), {"returncode": 1, "stdout": "", "stderr": "boom"})()
        _sig_runner = lambda *_a, **_k: type(
            "R", (), {"returncode": -9, "stdout": "", "stderr": ""})()
        case("a generator that exits NON-ZERO is a 500 NOT REBUILT, never a reported success",
             lambda: _drive_regen({"page": _page}, _fail_runner)[0] == 500)
        # ⚠ THIS CASE HAS NO MANIFEST ENTRY, ON PURPOSE. `if r.returncode != 0:` -> `> 0` and
        # `-> if False:` are different defects that share ONE source line, so they share one edit
        # anchor — and the manifest keys on the anchor, not the intent. The harness refused the
        # second entry: *"repeats the edit anchors of an earlier entry — it measures nothing new"*.
        # Dropped rather than splitting the line to manufacture a second anchor, which is the
        # precedent `check-plan-code`'s own EXPECTED_MUTATIONS comment sets: contorting shipped code
        # to suit the harness is how a manifest starts measuring itself. The CASE stays — coverage
        # and ratchet entries are different things, and this is a place they legitimately differ.
        case("…including a SIGNAL-killed generator, whose returncode is negative",
             lambda: _drive_regen({"page": _page}, _sig_runner)[0] == 500)

        # ⛔⛔ review r1 X3: a Refresh TIMEOUT must stop the runner's whole group, SIGTERM first. Real children: a
        # "runner" that records the SIGTERM it gets, and starts a child in its group that sleeps 60 s. backlog #906:
        # its 0.8 s start once it is ready (`_told_popen`); what is asserted is each signal and the group it went to, each
        # wait's bound, and that the child is gone: no clock is read.
        import tempfile as _tf
        _gd = pathlib.Path(_tf.mkdtemp(prefix="serve-group-"))
        (_gd / "runner.py").write_text(
            "import os, signal, subprocess, sys, time\nd = sys.argv[1]\n"
            "def term(*_):\n    open(os.path.join(d, 'termed'), 'w').write('1')\n    sys.exit(143)\n"
            "signal.signal(signal.SIGTERM, term)\n"
            "q = subprocess.Popen([sys.executable, '-c', 'import time; time.sleep(60)'])\n"
            "open(os.path.join(d, 'child.pid'), 'w').write(f'{os.getpid()} {q.pid}')\ntime.sleep(30)\n")

        def _group_timeout():
            pid_file, allowed, sent = _gd / "child.pid", [], []
            real = globals()["subprocess"], globals()["os"]

            def killpg(pgid, sig):
                sent.append((pgid, sig))
                real[1].killpg(pgid, sig)
            globals().update(subprocess=_module_with(real[0], Popen=_told_popen(pid_file, allowed)),
                             os=_module_with(real[1], killpg=killpg))
            try:
                run_in_group([sys.executable, str(_gd / "runner.py"), str(_gd)], timeout=0.8)
                raised = False
            except subprocess.TimeoutExpired:
                raised = True
            finally:
                globals().update(subprocess=real[0], os=real[1])
            try:
                runner, child = map(int, pid_file.read_text().split())
            except (OSError, ValueError):
                return raised, False, False, True, sent, allowed
            _wait_until(lambda: not pid_alive(child))
            outlived = pid_alive(child)
            if outlived:
                os.kill(child, signal.SIGKILL)
            return (raised, True, (_gd / "termed").exists(), outlived,
                    [("the runner's group" if pgid == runner else pgid, sig) for pgid, sig in sent], allowed)
        _gt = _group_timeout()
        case("⛔⛔ review r1 X3: a Refresh timeout sends the RUNNER SIGTERM first — so it can stop its generators "
             "and release its lock — and still raises the timeout",
             lambda: _gt[:3] == (True, True, True))
        case("⛔⛔ review r1 X3: ...and the runner's whole process group is gone, its sleeping child with it",
             lambda: _equal_or_say(_gt[3:], (False, [("the runner's group", signal.SIGTERM)],
                                             [("communicate", 0.8), ("communicate", REGEN_GRACE)])))
        # ⛔⛔ review r2 F4: a runner whose descendant LEFT the group (`setsid`) and holds its pipes. The Refresh
        # timeout must still come back within its bounds, never when that descendant chooses to exit.
        # ⟳ backlog #928: judged by what each wait was ALLOWED and by the descendant still running when the timeout
        # came back, never by the clock. The runner's own 0.8 s starts once the descendant exists.
        (_gd / "escaper.py").write_text(
            "import os, subprocess, sys, time\nd = sys.argv[1]\n"
            "q = subprocess.Popen([sys.executable, '-c', 'import time; time.sleep(20)'], start_new_session=True)\n"
            "open(os.path.join(d, 'escaped.pid'), 'w').write(str(q.pid))\ntime.sleep(30)\n")

        def _escaped_timeout():
            pid_file, allowed = _gd / "escaped.pid", []
            real = globals()["REGEN_GRACE"], globals()["REGEN_DRAIN"], globals()["subprocess"]
            globals().update(REGEN_GRACE=0.3, REGEN_DRAIN=0.4, subprocess=_module_with(real[2], Popen=_told_popen(pid_file, allowed)))
            try:
                run_in_group([sys.executable, str(_gd / "escaper.py"), str(_gd)], timeout=0.8)
                raised = False
            except subprocess.TimeoutExpired:
                raised = True
            finally:
                globals().update(REGEN_GRACE=real[0], REGEN_DRAIN=real[1], subprocess=real[2])
            try:
                os.kill(int(pid_file.read_text()), signal.SIGKILL)
                outlived = True
            except (OSError, ValueError):
                outlived = False
            return raised, outlived, allowed
        _esc = _escaped_timeout()
        case("⛔⛔ review r2 F4: a Refresh timeout whose runner left a descendant OUTSIDE its group holding the pipes "
             "still raises within its bounds — the drain is bounded, never a wait for that descendant's EOF",
             lambda: _esc == (True, True, [("communicate", 0.8), ("communicate", 0.3), ("communicate", 0.4),
                                           ("wait", 0.4)]))
        case("review r1 X3: run_in_group returns what subprocess.run would — exit code, stdout, stderr",
             lambda: (lambda r: (r.returncode, r.stdout, r.stderr))(run_in_group(
                 [sys.executable, "-c", "import sys; print('o'); print('e', file=sys.stderr); sys.exit(4)"],
                 timeout=30)) == (4, "o\n", "e\n"))
        case("review r1 X3: a Refresh press runs the runner through run_in_group, not a bare subprocess.run",
             lambda: REGEN_EXEC is run_in_group)
        import shutil as _sh
        _sh.rmtree(_gd, ignore_errors=True)

        # ── r1 MEDIUM 6: `status()` reported success with nothing listening ──────────────────
        # ⛔ `return 0 if running else 1` -> `return 0` passed **149/149**. This is the one command
        # a human runs to ask whether the server is up, and its exit code is the answer.
        def _status_rc(listening):
            _real = globals()["port_busy"]
            try:
                globals()["port_busy"] = lambda *_a, **_k: listening
                # backlog #631: a listener counts only when it is OURS — stub the verdict as ours.
                _real_v = globals()["listener_verdict"]
                globals()["listener_verdict"] = lambda *_a, **_k: ("ours", {}, 4242)
                import io as _io, contextlib as _ctx
                with _ctx.redirect_stdout(_io.StringIO()):
                    return status()
            finally:
                globals()["port_busy"] = _real
                globals()["listener_verdict"] = _real_v
        case("--status exits NON-ZERO when nothing is listening — a down server is not a pass",
             lambda: _status_rc(False) != 0)
        case("…and exits 0 when it is", lambda: _status_rc(True) == 0)

        # ── backlog #748 (r4 Codex B1/B3): `--stop` sends NO signal, whatever the server answers ─────────────────
        # Before #748 a token-proven pid was SIGTERMed, so a pid reused between the proof and the signal (B3) — or
        # proved for one pid and signalled as another (B1) — reached a stranger. Now the server stops itself on a
        # signed request, and every `os.kill` the stop path makes is recorded here: there must be none.
        def _stop_sends(outcome, later):
            names = ("read_identity", "pid_alive", "request_stop", "forget", "listening_pids", "pid_command",
                     "port_busy", "ROOT", "STOP_WAIT", "os")
            saved, sent = {n: globals()[n] for n in names}, []
            scratch = tempfile.TemporaryDirectory()     # never the real ~/explainers records
            ident = {"pid": 111, "port": PORT, "token": "t"}
            reads = [ident, later]
            try:
                globals()["read_identity"] = lambda *_a, **_k: reads.pop(0) if len(reads) > 1 else reads[0]
                globals()["pid_alive"] = lambda p: p is not None
                globals()["request_stop"] = lambda *_a, **_k: outcome
                globals()["forget"] = lambda *_a, **_k: False
                globals()["listening_pids"] = lambda *_a, **_k: set()
                globals()["pid_command"] = lambda *_a, **_k: ""
                globals()["port_busy"] = lambda *_a, **_k: False
                globals()["ROOT"] = pathlib.Path(scratch.name)
                globals()["STOP_WAIT"] = 0.2
                # This file's own `os` gets a copy with the recorder: the module every thread shares keeps its `kill`.
                globals()["os"] = _module_with(os, kill=lambda p, s_: sent.append((p, s_)))
                import io as _io, contextlib as _ctx
                buf = _io.StringIO()
                with _ctx.redirect_stdout(buf):
                    rc = stop()
            finally:
                globals().update(saved)
                scratch.cleanup()
            return rc, sent, buf.getvalue()
        case("#748 B3: --stop on a server that ACCEPTS the signed stop exits 0 and calls os.kill NOT ONCE",
             lambda: (lambda r: (r[0], r[1], "stopped pid 111" in r[2]))(_stop_sends("acked", None)) == (0, [], True))
        case("#748 B1/B3: --stop on a listener that REFUSES the signed stop exits 3 and calls os.kill not once, at two "
             "later records",
             lambda: [_stop_sends("refused", later)[:2] for later in
                      ({"pid": 111, "port": PORT, "token": "t"}, None)] == [(RC_NOT_OURS, [])] * 2)
        # ⟳ #748 r1 XM1/CL3: an accepted stop whose ANSWER was lost is waited for like an ack — stopped once the
        # port is free and the record gone — and, while it still holds them, is named as NO ANSWER, never "did not
        # accept"; no signal either way.
        case("#748 r1 CL3: --stop whose answer was LOST exits 0 'stopped' once the server released its record, and "
             "exits 3 naming NO ANSWER (never 'did not accept') while it has not; os.kill not once",
             lambda: [(lambda r: (r[0], r[1], "stopped pid 111" in r[2] and "answer was lost" in r[2],
                                  "NO ANSWER" in r[2], "did not accept" in r[2]))(_stop_sends("no answer", later))
                      for later in (None, {"pid": 111, "port": PORT, "token": "t"})]
             == [(0, [], True, False, False), (RC_NOT_OURS, [], False, True, False)])
        # ⟳ PR #651 r5 F1: a server that restarted between the record read and the request was told it "did not
        # answer as this server" and that its pidfile was removed — neither true. Now it is named as a restart.
        case("r5 F1: a --stop refused because the server RESTARTED says so and names the new pid, never 'another "
             "program' or 'Removed the pidfile', at two new pids",
             lambda: [(lambda r: (r[0], r[1], f"to pid {n}" in r[2] and "restarted" in r[2],
                                  "another program" in r[2] or "Removed" in r[2]))(
                          _stop_sends("refused", {"pid": n, "port": PORT, "token": "t2"})) for n in (222, 333)]
             == [(RC_NOT_OURS, [], True, False)] * 2)

        # ── backlog #631: a port held by ANOTHER program is not our server — ask, never stop it ──────────
        # The owner 2026-11-13: "if port is occupied, the installation script should be asking permission
        # rather than stopping current process". MEASURED pre-fix: `start()` printed "already serving" and
        # returned 0 for ANY listener, and `stop()` SIGTERMed whatever pid the pidfile named.
        # ⟳ r1: identity was CLAIMED by whoever answered, never BOUND (X1–X10). Every case below that names an
        # X-id reproduced its finding on 2651c160 before the fix.
        _M = "explainer-serve"
        _A, _BC = pathlib.Path("/a"), pathlib.Path("/b/c")

        def _ans(pid, root_, port, token):
            """A TEMPLATE: what the server named by `token` would answer. `_prove` turns it into the wire answer."""
            return {"server": _M, "pid": pid, "root": root_, "port": port, "token": token}

        def _prove(tpl, nonce):
            """The wire answer a server holding `tpl["token"]` gives a challenge `nonce` — the token NEVER on it."""
            if not isinstance(tpl, dict) or "token" not in tpl:
                return tpl
            out = {k: v for k, v in tpl.items() if k != "token"}
            if _NONCE_RE.fullmatch(nonce or ""):
                out["nonce"] = nonce
                out["proof"] = whoami_proof(tpl["token"], nonce, tpl["pid"], tpl["port"], tpl["root"])
            return out
        _N, _N2 = "a1" * 16, "b2" * 16

        def _pa(*a):
            return _prove(_ans(*a), _N)

        def _rec(pid, port, token):
            return {"pid": pid, "port": port, "token": token}
        case("#631 classify: OUR server — the marker, the record's pid, port and token, and this ROOT — at two inputs",
             lambda: (classify_listener(_pa(111, "/a", 9001, "t1"), _rec(111, 9001, "t1"), _A, 9001, _N),
                      classify_listener(_pa(222, "/b/c", 9002, "t2"), _rec(222, 9002, "t2"), _BC, 9002, _N))
             == ("ours", "ours"))
        case("#631 classify: an explainer-serve serving ANOTHER root is not ours, at two roots",
             lambda: (classify_listener(_pa(111, "/other", 9001, "t1"), _rec(111, 9001, "t1"), _A, 9001, _N),
                      classify_listener(_pa(222, "/a/sub", 9001, "t1"), _rec(222, 9001, "t1"), _A, 9001, _N))
             == ("other-root", "other-root"))
        case("#631 classify: an explainer-serve whose pid the pidfile does not name is not ours, at two pids",
             lambda: (classify_listener(_pa(112, "/a", 9001, "t1"), _rec(111, 9001, "t1"), _A, 9001, _N),
                      classify_listener(_pa(111, "/a", 9001, "t1"), None, _A, 9001, _N))
             == ("other-root", "other-root"))
        case("#631 r1 X1/X4 classify: a proof under the WRONG token, or none, is not ours, at two answers",
             lambda: (classify_listener(_pa(111, "/a", 9001, "tX"), _rec(111, 9001, "t1"), _A, 9001, _N),
                      classify_listener({"server": _M, "pid": 111, "root": "/a", "port": 9001},
                                        _rec(111, 9001, "t1"), _A, 9001, _N))
             == ("other-root", "other-root"))
        case("#631 r1 X6 classify: an answer for ANOTHER port is not ours, at two answers",
             lambda: (classify_listener(_pa(111, "/a", 9002, "t1"), _rec(111, 9001, "t1"), _A, 9001, _N),
                      classify_listener(_pa(111, "/a", "9001", "t1"), _rec(111, 9001, "t1"), _A, 9001, _N))
             == ("other-root", "other-root"))

        # ⟳ PR #685 shard 29: since #748 the PROOF binds root and port too, so an answer that is wrong about them
        # consistently (proof over the root/port it claims) is refused by the proof alone and could not tell whether
        # the field checks exist. These answers carry a VALID proof for this root and port under our token while
        # their root or port FIELD names another: only the field check refuses them.
        def _claims(tpl, **field):
            return {**_prove(tpl, _N), **field}
        case("#631 classify: an answer whose ROOT field names another root is not ours, even with a valid proof for "
             "this root, at two roots",
             lambda: (classify_listener(_claims(_ans(111, "/a", 9001, "t1"), root="/other"), _rec(111, 9001, "t1"),
                                        _A, 9001, _N),
                      classify_listener(_claims(_ans(222, "/b/c", 9002, "t2"), root="/b"), _rec(222, 9002, "t2"),
                                        _BC, 9002, _N))
             == ("other-root", "other-root"))
        case("#631 r1 X6 classify: an answer whose PORT field names another port is not ours, even with a valid proof "
             "for this port, at two ports",
             lambda: (classify_listener(_claims(_ans(111, "/a", 9001, "t1"), port=9002), _rec(111, 9001, "t1"),
                                        _A, 9001, _N),
                      classify_listener(_claims(_ans(222, "/b/c", 9002, "t2"), port=0), _rec(222, 9002, "t2"),
                                        _BC, 9002, _N))
             == ("other-root", "other-root"))
        case("#631 classify: a listener without the marker is foreign, at two answers",
             lambda: (classify_listener({"server": "nginx", "pid": 111, "root": "/a"}, _rec(111, 9001, "t"), _A, 9001, _N),
                      classify_listener({"pid": 111, "root": "/a"}, _rec(111, 9001, "t"), _A, 9001, _N))
             == ("foreign", "foreign"))
        case("#631 classify: no answer, or a malformed one, is foreign — never ours",
             lambda: (classify_listener(None, _rec(111, 9001, "t"), _A, 9001, _N),
                      classify_listener([_M, 111, "/a"], _rec(111, 9001, "t"), _A, 9001, _N),
                      classify_listener(_pa("111", "/a", 9001, "t"), _rec(111, 9001, "t"), _A, 9001, _N),
                      classify_listener(_pa(True, "/a", 9001, "t"), _rec(1, 9001, "t"), _A, 9001, _N))
             == ("foreign",) * 4)

        # ── backlog #748 B2: the token is never served, and a captured answer proves nothing to the next asker ──
        case("#748 B2 classify: an answer proving OUR token for one nonce is not ours to an asker with ANOTHER nonce, "
             "at two nonces (control: the same nonce is ours)",
             lambda: (classify_listener(_pa(111, "/a", 9001, "t1"), _rec(111, 9001, "t1"), _A, 9001, _N2),
                      classify_listener(_prove(_ans(111, "/a", 9001, "t1"), _N2), _rec(111, 9001, "t1"), _A, 9001, _N),
                      classify_listener(_pa(111, "/a", 9001, "t1"), _rec(111, 9001, "t1"), _A, 9001, _N))
             == ("other-root", "other-root", "ours"))
        case("#748 B2 classify: an answer that carries the TOKEN itself (the pre-#748 wire) and no proof is not ours",
             lambda: (classify_listener(_ans(111, "/a", 9001, "t1"), _rec(111, 9001, "t1"), _A, 9001, _N),
                      classify_listener(_pa(111, "/a", 9001, "t1"), _rec(111, 9001, "t1"), _A, 9001, ""))
             == ("other-root", "other-root"))

        def _identity_roundtrip():
            out = []
            with tempfile.TemporaryDirectory() as t:
                tr = pathlib.Path(t)
                write_identity(tr, 9001, 111, "t1")
                write_identity(tr, 9002, 222, "t2")
                out.append(read_identity(tr, 9001) == _rec(111, 9001, "t1"))
                out.append(read_identity(tr, 9002) == _rec(222, 9002, "t2"))
                out.append(all((p.stat().st_mode & 0o777) == 0o600 for p in tr.iterdir()))
                pidfile_for(tr, 9001).write_text("333")              # the pidfile now disagrees with the record
                out.append(read_identity(tr, 9001) is None)
                tokenfile_for(tr, 9002).write_text(json.dumps(_rec(222, 9003, "t2")))   # names another port
                out.append(read_identity(tr, 9002) is None)
            return out == [True] * 5
        case("#631 r1 X6 write/read_identity: one record per port, 0600, None when the pidfile or the port disagrees",
             _identity_roundtrip)

        case("#631 r1 X2 lsof_pids: pids, nothing, or None for output that is not pids",
             lambda: (lsof_pids("123\n456\n"), lsof_pids(""), lsof_pids("COMMAND PID\n")) == ({123, 456}, set(), None))

        # ── backlog #878: a port the suite will start a server on is nobody else's until its case ends ───────────────
        def _port_reserved():
            """What a second request for a port it gave answers, at two ports; each is then bound as a server would."""
            out = []
            for port in (suite_port(), suite_port()):
                try:
                    out.append(suite_port(range(port, port + 1)))
                except RuntimeError:
                    out.append("reserved")
                with socket.socket() as s:
                    s.bind((HOST, port))     # raises, and the case is red, if the reservation blocked the server
            return out
        case("#878 suite_port: a port it gave is not given again while its case runs, and a server can bind it",
             lambda: _equal_or_say(_port_reserved(), ["reserved"] * 2))

        def _port_held_by_a_program():
            """A program listens on the port and nothing reserves it: the TCP bind alone must refuse it. The listener
            is up BEFORE the reservation is dropped, so no other suite can be handed the port in between."""
            port = suite_port()
            with socket.socket() as s:
                s.bind((HOST, port))
                s.listen(1)
                _SUITE_PORT_HOLDS[-1].pop(port).close()
                try:
                    return suite_port(range(port, port + 1))
                except RuntimeError as e:
                    return str(e) == f"no free port in {range(port, port + 1)}"
        case("#878 suite_port: a port a program already listens on is never given",
             lambda: _equal_or_say(_port_held_by_a_program(), True))

        # r1 CL1-L1: the ranges are GIVEN here, never read from this machine — a host whose range was widened over
        # SUITE_PORTS (the last one) is a stated bound of `suite_port`, not a defect in this file, so it is not a red.
        case("#878 SUITE_PORTS is clear of the default ephemeral ranges (Linux 32768-60999, macOS 49152-65535) and of "
             "7391, a range widened to 1024-65535 does cover it, and it is where suite_port picks",
             lambda: _equal_or_say(([bool(set(SUITE_PORTS) & set(eph)) for eph in
                                     (range(32768, 61000), range(49152, 65536), range(1024, 65536))],
                                    7391 in SUITE_PORTS, suite_port() in SUITE_PORTS),
                                   ([False, False, True], False, True)))

        def _given_again(ports):
            """For each port: can it be given now ("free"), or is it still "reserved"?"""
            out = []
            for port in ports:
                try:
                    with case_ports():
                        suite_port(range(port, port + 1))
                    out.append("free")
                except RuntimeError:
                    out.append("reserved")
            return out

        def _released_at_case_end():
            """Two ports from a case that returned and two from one that raised, beside one this case still holds."""
            mine, theirs = suite_port(), []
            for raises in (False, True):
                with contextlib.suppress(ZeroDivisionError), case_ports():
                    theirs += [suite_port(), suite_port()]
                    if raises:
                        raise ZeroDivisionError
            return _given_again([*theirs, mine])
        case("#878 r1 (X1-L2) case_ports: a case's ports are released when it ends, by a return or by a raise, and no "
             "other case's are",
             lambda: _equal_or_say(_released_at_case_end(), ["free"] * 4 + ["reserved"]))

        def _ports_under_fd_limit(limit):
            """A child process that may open `limit` files asks for ports until it cannot have one: what it was told."""
            r = subprocess.run([sys.executable, "-c",
                                "import errno, importlib.util, resource, sys\n"
                                "spec = importlib.util.spec_from_file_location('es_fd_probe', sys.argv[1])\n"
                                "m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)\n"
                                "hard = resource.getrlimit(resource.RLIMIT_NOFILE)[1]\n"
                                "resource.setrlimit(resource.RLIMIT_NOFILE, (int(sys.argv[2]), hard))\n"
                                "n, said = 0, None\n"
                                "with m.case_ports():\n"
                                "    while said is None and n < 100:     # ends even if no port is held\n"
                                "        try:\n"
                                "            m.suite_port(m.SUITE_PORTS[:200])\n"
                                "            n += 1\n"
                                "        except Exception as e:\n"
                                "            said = errno.errorcode.get(getattr(e, 'errno', None), str(e))\n"
                                "print(n > 0, said)\n", str(SCRIPT_FILE), str(limit)],
                               capture_output=True, text=True, timeout=60)
            return r.stdout.strip() or f"rc {r.returncode}: {r.stderr.strip()[-160:]}"
        case("#878 r1 (CL1-L2) suite_port: running out of file descriptors is raised as EMFILE, never 'no free port', at "
             "two limits",
             lambda: _equal_or_say([_ports_under_fd_limit(20), _ports_under_fd_limit(30)], ["True EMFILE"] * 2))

        def _ports_a_forked_server_keeps(fork):
            """Two ports reserved, then `fork()` as `start` makes one; the case's block ends while that child lives. The
            child says on `up` when it is past `fork_claimed`, and leaves when `stay` closes — at this function's end,
            or with this process — so nothing here signals a pid."""
            up_r, up_w = os.pipe()
            stay_r, stay_w = os.pipe()
            pid = 0
            try:
                with case_ports():
                    ports = [suite_port(), suite_port()]
                    pid, why = fork()
                    if pid == 0:
                        try:
                            os.close(stay_w)     # its own copy would keep `stay` open
                            os.write(up_w, b"x")
                            select.select([stay_r], [], [], 60)
                        finally:
                            os._exit(0)     # never back into the suite
                    if why:
                        pid = 0     # `claim_child` already reaped it
                        return why
                    if not select.select([up_r], [], [], 30)[0]:
                        return "the child never said it was up"
                    while_open = _given_again(ports)
                return while_open, _given_again(ports), os.waitpid(pid, os.WNOHANG) == (0, 0)
            finally:
                for fd in (up_r, up_w, stay_r, stay_w):
                    os.close(fd)
                if pid:
                    with contextlib.suppress(ChildProcessError):     # it had ended, and the line above reaped it
                        os.waitpid(pid, 0)

        def _ports_after_both_forks():
            """A start with no claim to write, and one that writes its claim."""
            with tempfile.TemporaryDirectory() as td:
                return [_ports_a_forked_server_keeps(lambda: fork_claimed(None, "tk-878a")),
                        _ports_a_forked_server_keeps(lambda: fork_claimed(os.path.join(td, "claim"), "tk-878b"))]
        case("#878 r1 (X1-L1) a forked server keeps none of the suite's port reservations: they hold while the case runs, "
             "and are free once it ends though the server lives on",
             lambda: _equal_or_say(_ports_after_both_forks(), [(["reserved"] * 2, ["free"] * 2, True)] * 2))

        class _Listener:
            """A listener on an ephemeral port. `body=None`: a silent TCP socket that never answers; else a
            plain HTTP server answering every GET with `body` (bytes, or a callable of the port), NOT
            explainer-serve unless `body` imitates it. A `body` that is a DICT is an `_ans` template, answered
            per request through `_prove` for the request's own nonce — a server that holds that token."""
            def __init__(self, body=None, handler=None):
                self.httpd = self.sock = None
                if handler is None and body is None:
                    self.sock = socket.socket()
                    self.sock.bind((HOST, 0))
                    self.sock.listen(128)
                    self.port = self.sock.getsockname()[1]
                    return
                outer = self
                if handler is None:
                    class handler(http.server.BaseHTTPRequestHandler):  # noqa: N801
                        def do_GET(self):  # noqa: N802
                            b = outer.body
                            if isinstance(b, dict):
                                q = urllib.parse.parse_qs(self.path.partition("?")[2]).get("nonce", [""])[0]
                                b = json.dumps(_prove(b, q)).encode()
                            self.send_response(200)
                            self.send_header("Content-Length", "%d" % len(b))
                            self.end_headers()
                            self.wfile.write(b)

                        def log_message(self, *_a):
                            pass
                self.httpd = http.server.ThreadingHTTPServer((HOST, 0), handler)
                self.port = self.httpd.server_address[1]
                self.body = body(self.port) if callable(body) else body
                threading.Thread(target=self.httpd.serve_forever, daemon=True).start()

            def alive(self):
                return port_busy(HOST, self.port)

            def close(self):
                if self.httpd is not None:
                    self.httpd.shutdown()
                    self.httpd.server_close()
                if self.sock is not None:
                    self.sock.close()

        def _listening_pids_bound():
            a, b = _Listener(), _Listener(b"x")
            try:
                return (os.getpid() in (listening_pids(a.port) or set()),
                        os.getpid() in (listening_pids(b.port) or set()),
                        listening_pids(a.port, "/nonexistent/lsof"))
            finally:
                a.close()
                b.close()
        case("#631 r1 X2 listening_pids: the OS names THIS process as the listener on two ports; no lsof is None",
             lambda: _listening_pids_bound() == (True, True, None))

        def _whoami_drive(root, headers, query="?x=1"):
            real = globals()["ROOT"]
            globals()["ROOT"] = root
            try:
                got = {}
                h = object.__new__(Handler)
                h.path, h.headers = WHOAMI + query, headers
                h._send = lambda code, body, ctype: got.update(code=code, body=body)
                h.do_GET()
                return got.get("code"), got.get("body", b"")
            finally:
                globals()["ROOT"] = real

        def _whoami_ok(root, token):
            real_t = globals()["SERVE_TOKEN"]
            globals()["SERVE_TOKEN"] = token
            try:
                code, body = _whoami_drive(root, {"Host": f"127.0.0.1:{PORT}"}, f"?nonce={_N}")
                bare = _whoami_drive(root, {"Host": f"127.0.0.1:{PORT}"})[1]
            finally:
                globals()["SERVE_TOKEN"] = real_t
            return (code == 200 and json.loads(body) == _prove(_ans(os.getpid(), str(root), PORT, token), _N)
                    and token.encode() not in body + bare and "proof" not in json.loads(bare))
        case("#631/#748 GET /__whoami names this server, its pid, port and ROOT, and PROVES its start token for the "
             "asker's nonce — the token itself is in no answer — at two roots",
             lambda: _whoami_ok(pathlib.Path("/x/one"), "tok1") and _whoami_ok(pathlib.Path("/y/two"), "tok2"))
        case("#631 GET /__whoami from a rebound Host or a foreign Origin is refused 403 — it names a path",
             lambda: (_whoami_drive(root, {"Host": "rebound.evil.example:7391"})[0],
                      _whoami_drive(root, {"Host": "127.0.0.1:7391", "Origin": "https://evil.example"})[0])
             == (403, 403))

        class _QuietHandler(Handler):
            def log_message(self, *_a):
                pass

        def _identity_of_real_handler():
            real, real_t, out = globals()["ROOT"], globals()["SERVE_TOKEN"], []
            ln = _Listener(handler=_QuietHandler)
            try:
                globals()["SERVE_TOKEN"] = "tok-real"
                for r in (pathlib.Path("/p/one"), pathlib.Path("/p/two")):
                    globals()["ROOT"] = r
                    out.append(listener_identity(HOST, ln.port, 2.0, _N))
            finally:
                globals()["ROOT"], globals()["SERVE_TOKEN"] = real, real_t
                ln.close()
            return out == [_pa(os.getpid(), "/p/one", PORT, "tok-real"), _pa(os.getpid(), "/p/two", PORT, "tok-real")]
        case("#631 listener_identity reads a real Handler's /__whoami, at two roots",
             _identity_of_real_handler)

        def _identity_of(ln):
            try:
                return listener_identity(HOST, ln.port, 0.5)
            finally:
                ln.close()
        case("#631 listener_identity: a silent listener, a non-JSON answer and a closed port are NO answer, never a raise",
             lambda: (_identity_of(_Listener()), _identity_of(_Listener(b"<html>not json")),
                      listener_identity(HOST, suite_port(), 0.5)) == (None, None, None))

        # ── r1 X8: a listener that drip-feeds bytes cannot hold the identity probe past its deadline ─────
        # MEASURED on 2651c160: a byte every 0.5 s held `start` past a 20 s harness timeout.
        def _drip(first, timeout):
            srv = socket.socket()
            srv.bind((HOST, 0))
            srv.listen(8)
            stop_ = threading.Event()

            def serve():
                try:
                    c, _ = srv.accept()
                    c.sendall(first)
                    while not stop_.wait(0.2):
                        c.sendall(b"x")
                except OSError:
                    pass
            threading.Thread(target=serve, daemon=True).start()
            got, allowed, asked, real = [], [], [], globals()["socket"]
            th = threading.Thread(target=lambda: got.append(listener_identity(HOST, srv.getsockname()[1], timeout)),
                                  daemon=True)
            try:
                globals()["socket"] = _told_socket(allowed, asked)
                th.start()
                th.join(15)
            finally:
                globals()["socket"] = real
            came_back = not th.is_alive()   # the drip runs until `stop_`, so only a deadline can have ended the read
            stop_.set()
            srv.close()
            # One deadline over all the waits: it asks once, and after the connection each limit is less than the last.
            falls = all(b < a for a, b in zip(allowed[1:], allowed[2:]))
            return came_back, got, _within(allowed, timeout), falls, len(asked)
        case("#631 r1 X8 listener_identity: a drip-feeding listener is NO answer within the deadline, in headers and in body",
             lambda: _equal_or_say([_drip(b"HTTP/1.0 200 OK\r\nX-Drip: ", 1.0),
                                    _drip(b"HTTP/1.0 200 OK\r\nContent-Length: 5000\r\n\r\n{", 0.6)],
                                   [(True, [None], True, True, 1)] * 2))

        _SELF = str(SCRIPT_FILE)

        def _cli(port, root, *args):
            env = {**os.environ, "EXPLAINER_SERVE_PORT": str(port), "EXPLAINER_SERVE_ROOT": str(root), **claim_env()}
            r = subprocess.run([sys.executable, _SELF, *args], capture_output=True, text=True, timeout=60, env=env)
            return r.returncode, r.stdout + r.stderr

        def _start(start, port, root):
            """Backlog #863: a START through `suite_servers()`'s `start`, so whatever it leaves running is stopped when
            that block exits — a pass, a failure or a raise."""
            return start(lambda: _cli(port, root), root, port)

        # A stand-in SERVER in its own process, so the OS reports IT as the listener: it answers every GET with
        # `body` (404 when empty — what a server from before `/__whoami` does), and carries `argv` as extra
        # arguments, which is all `ps` sees of it. Told to stop, it notes that and runs on, and each answer says in
        # `X-Told` how many times it was told: a stop signal is seen before anything has obeyed it (backlog #906).
        _NOTE_STOPS = ("import signal\n"
                       "told = []\n"
                       "for s in (signal.SIGTERM, signal.SIGINT, signal.SIGHUP):\n"
                       "    signal.signal(s, lambda n, _f: told.append(n))\n")
        _STAND = ("import http.server, sys\n" + _NOTE_STOPS +
                  "b = sys.argv[1].encode()\n"
                  "class H(http.server.BaseHTTPRequestHandler):\n"
                  "    def do_GET(self):\n"
                  "        self.send_response(200 if b else 404)\n"
                  "        self.send_header('Content-Length', str(len(b)))\n"
                  "        self.send_header('X-Told', str(len(told)))\n"
                  "        self.end_headers()\n"
                  "        self.wfile.write(b)\n"
                  "    def log_message(self, *a):\n"
                  "        pass\n"
                  "s = http.server.HTTPServer(('127.0.0.1', int(sys.argv[2])), H)\n"
                  "print('up', flush=True)\n"
                  "s.serve_forever()\n")

        def _popen_ready(argv, cwd=None, **kw):
            """Backlog #863 r1 (F5): start `argv` and wait for its first stdout line ("up"). The handle reaches the
            caller only after that read, so a read that RAISES must end the child here, before re-raising."""
            p = subprocess.Popen(argv, cwd=cwd, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True, **kw)
            try:
                p.stdout.readline()
            except BaseException:
                p.kill()
                p.wait(10)
                raise
            return p

        def _stand_in(port, body="", argv=(), cwd=None):
            return _popen_ready([sys.executable, "-c", _STAND, body, str(port), *argv], cwd=cwd)

        def _kill(p):
            if p.poll() is None:
                p.kill()
            p.wait(10)

        # ⟳ r2 Y1: a stand-in that runs the way a REAL server runs — `<python> <program file> …`, the program being
        # a FILE, never `-c`. `prog` is where the stand-in's code is written; the caller decides whether that path
        # is the script under test (`_as_script`) or some other program.
        def _stand_in_file(prog, port, body="", argv=(), cwd=None, run_as=None):
            prog = pathlib.Path(prog)
            prog.parent.mkdir(parents=True, exist_ok=True)
            prog.write_text(_STAND)
            return _popen_ready([sys.executable, str(run_as or prog), body, str(port), *argv], cwd=cwd)

        def _as_script(script, root, port, *cmds):
            """Run start/status/stop IN-PROCESS with `script` as SCRIPT_FILE. ⟳ Phase 6: nothing in identity reads
            SCRIPT_FILE any more; the swap is kept so a stand-in that RUNS "this script" is the strongest input a
            reintroduced argv/lsof inference could accept, and the negative cases go red if one is. Returns
            [(rc, output)] per command. ⟳ plan Task 4 (backlog #762): `start` registers what is installed, so here
            it registers the SUITE's registration — never the install's, which would refill the tables every later
            case reads with this checkout's pages (and empty them in a tree that has none)."""
            import io as _io, contextlib as _ctx
            real = globals()["SCRIPT_FILE"], globals()["ROOT"], globals()["PORT"], globals()["register_pages"]
            out = []
            try:
                globals()["SCRIPT_FILE"], globals()["ROOT"], globals()["PORT"] = (
                    pathlib.Path(script).resolve(), pathlib.Path(root), port)
                globals()["register_pages"] = lambda scripts=_pages_scripts, _reg=real[3]: _reg(scripts)
                for c in cmds:
                    buf = _io.StringIO()
                    with _ctx.redirect_stdout(buf):
                        rc = {"start": start, "status": status, "stop": stop}[c]()
                    out.append((rc, buf.getvalue()))
            finally:
                globals()["SCRIPT_FILE"], globals()["ROOT"], globals()["PORT"], globals()["register_pages"] = real
            return out

        def _start_on_foreign(ln):
            try:
                with tempfile.TemporaryDirectory() as t, suite_servers() as start:
                    rc, out = _start(start, ln.port, t)
                    return rc, "NOT this server" in out, f"EXPLAINER_SERVE_PORT=" in out, ln.alive(), \
                        pidfile_for(pathlib.Path(t), ln.port).exists()
            finally:
                ln.close()
        _imposter = json.dumps({"server": _M, "pid": 1, "root": "/somewhere/else"}).encode()
        case("#631 start on a port held by ANOTHER program exits 3, names the choices and leaves it listening, at two listeners",
             lambda: (_start_on_foreign(_Listener()), _start_on_foreign(_Listener(_imposter)))
             == ((3, True, True, True, False),) * 2)

        def _status_on_foreign(ln):
            try:
                with tempfile.TemporaryDirectory() as t:
                    rc, out = _cli(ln.port, t, "--status")
                    return rc, "NOT this server" in out
            finally:
                ln.close()
        case("#631 --status on a foreign listener says NOT this server and exits 3, at two listeners",
             lambda: (_status_on_foreign(_Listener()), _status_on_foreign(_Listener(b'{"server": "nginx"}')))
             == ((3, True),) * 2)

        # backlog #906: "it was not signalled" is proved by an ANSWER that says how many stop signals came before it, never
        # by waiting a while and finding the process alive. A signal sent during `--stop` is pending before the question
        # is written, and a process takes a pending signal before it runs another line of its own; one that cannot be
        # noted ends it, and then no answer comes.
        _ECHO = "import sys\n" + _NOTE_STOPS + ("for line in sys.stdin:\n"
                                                "    print(line.rstrip(), len(told), flush=True)\n")
        _BASH_ECHO = ["bash", "-c", "n=0; trap 'n=$((n+1))' TERM INT HUP; while read -r line; do echo \"$line $n\"; done"]

        def _echoer(argv):
            return subprocess.Popen(argv, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)

        def _still_echoes(p):
            import select
            try:
                p.stdin.write(b"still there?\n")
                p.stdin.flush()
            except OSError:
                return False
            return bool(select.select([p.stdout], [], [], 30)[0]) and os.read(p.stdout.fileno(), 99) == b"still there? 0\n"

        def _still_serves(p, port):
            """The same question to a stand-in server, `p` being the one that holds `port`: any HTTP answer from it that
            says it was never told to stop."""
            import http.client
            c = http.client.HTTPConnection(HOST, port, timeout=30)
            try:
                c.request("GET", "/")
                return c.getresponse().getheader("X-Told") == "0" and p.poll() is None
            except (OSError, http.client.HTTPException):
                return False
            finally:
                c.close()

        def _stop_spares(argv):
            p = _echoer(argv)
            try:
                with tempfile.TemporaryDirectory() as t:
                    port = suite_port()
                    pidfile_for(pathlib.Path(t), port).write_text(str(p.pid))
                    rc, out = _cli(port, t, "--stop")
                    return rc, _still_echoes(p), "NOT proven ours" in out and "kill " not in out, pidfile_for(pathlib.Path(t), port).exists()
            finally:
                _kill(p)
        case("#631 --stop with a pidfile naming an UNRELATED live process leaves it alive and exits 3, at two processes",
             lambda: [r[:3] for r in (_stop_spares(_BASH_ECHO),
                                      _stop_spares([sys.executable, "-c", _ECHO]))]
             == [(3, True, True)] * 2)
        # r1 X7: a pid that is ALIVE is never forgotten — the pidfile goes only with a dead pid.
        case("#631 r1 X7 --stop on a live pid that is not ours KEEPS its pidfile, at two processes",
             lambda: [r[3] for r in (_stop_spares(_BASH_ECHO),
                                     _stop_spares([sys.executable, "-c", _ECHO]))]
             == [True, True])

        # ── r1 X2: a pid whose argv runs THIS script, recorded in the pidfile with no token, is spared ─────────────
        def _stop_spares_unbound(hold_port):
            # The process RUNS the script under test as its program. ⟳ Phase 6: it is spared because it carries no
            # token, whatever lsof says; kept as a negative case against a reintroduced argv/listener inference.
            ln = _Listener() if hold_port else None
            with tempfile.TemporaryDirectory() as t:
                script = pathlib.Path(t) / "scripts" / SCRIPT_FILE.name
                script.parent.mkdir(parents=True)
                script.write_text(_ECHO)
                p = _echoer([sys.executable, str(script)])
                try:
                    running = _still_echoes(p)          # it runs the script by now
                    port = ln.port if ln else suite_port()
                    pidfile_for(pathlib.Path(t), port).write_text(str(p.pid))
                    [(rc, _out)] = _as_script(script, t, port, "stop")
                    return rc, running, _still_echoes(p)
                finally:
                    _kill(p)
                    if ln:
                        ln.close()
        case("#631 r1 X2 --stop spares a pid running THIS script that is not the LISTENER on our port, port free or held",
             lambda: (_stop_spares_unbound(False), _stop_spares_unbound(True)) == ((3, True, True),) * 2)

        # ── r1 X1/X4/X9: a forged answer — the marker, our root and port, the pidfile's pid — is not ours ───
        def _forged_answer(answer_of, token_on_disk):
            victim = _echoer(_BASH_ECHO)
            try:
                with tempfile.TemporaryDirectory() as t:
                    tr = pathlib.Path(t)
                    ln = _Listener(lambda port: answer_of(victim.pid, t, port))
                    try:
                        if token_on_disk:
                            write_identity(tr, ln.port, victim.pid, token_on_disk)
                        else:
                            pidfile_for(tr, ln.port).write_text(str(victim.pid))
                        with suite_servers() as start:
                            rc_start, _o = _start(start, ln.port, t)
                            rc_stop, _o = _cli(ln.port, t, "--stop")
                        return rc_start, rc_stop, _still_echoes(victim)     # after the block: its clean-up counts too
                    finally:
                        ln.close()
            finally:
                _kill(victim)
        case("#631 r1 X1/X4 a forged answer with no token, or the WRONG token, is not ours: start 3, stop 3, the pid lives",
             lambda: (_forged_answer(lambda v, t, port: {"server": _M, "pid": v, "root": t, "port": port}, None),
                      _forged_answer(lambda v, t, port: _ans(v, t, port, "forged"), "right"))
             == ((3, 3, True),) * 2)
        case("#631 r1 X9 an answer with our token but ANOTHER pid is not ours: the pidfile's pid is never signalled",
             lambda: (_forged_answer(lambda v, t, port: _ans(os.getpid(), t, port, "right"), "right"),
                      _forged_answer(lambda v, t, port: _ans(1, t, port, "right"), "right"))
             == ((3, 3, True),) * 2)
        case("#631 r1 X6 an answer with our token for ANOTHER port is not ours: the pidfile's pid is never signalled",
             lambda: (_forged_answer(lambda v, t, port: _ans(v, t, port + 1, "right"), "right"),
                      _forged_answer(lambda v, t, port: _ans(v, t, 0, "right"), "right"))
             == ((3, 3, True),) * 2)

        # ── Phase 6 (architecture-review-2026-11-27-explainer-identity): identity is the TOKEN, and nothing else ──────
        # ⟳ r1 X5 REVERSED on purpose. A server from code older than `/__whoami` gives no token, so it is NOT proven
        # ours, from any checkout including the one it runs from: exit 3 from start and status, never signalled, and the
        # message names its pid and the command to free the port. The stand-in RUNS the script under test as its
        # program (`_as_script` makes it SCRIPT_FILE), so a reintroduced argv/lsof inference would call it ours and these
        # cases would go red. `pidname` is which file records its pid: the per-port pidfile (stop 3, left alone), or
        # only the legacy `.serve.pid` an older start wrote, which nothing reads (no record: stop 0 "not running").
        def _older(relative, pidname):
            port = suite_port()
            with tempfile.TemporaryDirectory() as t:
                script = pathlib.Path(t) / "scripts" / SCRIPT_FILE.name
                p = _stand_in_file(script, port, cwd=t if relative else None,
                                   run_as=f"scripts/{SCRIPT_FILE.name}" if relative else None)
                try:
                    (pathlib.Path(t) / (pidname or pidfile_for(pathlib.Path(t), port).name)).write_text(str(p.pid))
                    with suite_servers() as start:     # backlog #863: an in-process `start` forks THIS file
                        (rc1, o1), (rc2, o2), (rc3, o3) = start(
                            lambda: _as_script(script, t, port, "start", "status", "stop"), t, port)
                    alive = _still_serves(p, port)
                    named = all(f"pid {p.pid}" in o and f"kill {p.pid}" in o for o in (o1, o2))
                    third = (f"pid {p.pid}" in o3 and f"kill {p.pid}" in o3) if rc3 else "not running" in o3
                    return (rc1, rc2, rc3, alive, named, third, "NOT explainer-serve" not in o1 + o2 + o3)
                finally:
                    _kill(p)
        case("#631 Phase 6 an OLDER server (no /__whoami) in the per-port pidfile is NOT proven: start 3, status 3, "
             "stop 3, alive, its pid and `kill <pid>` named, abs and relative argv",
             lambda: (_older(False, None), _older(True, None)) == ((3, 3, 3, True, True, True, True),) * 2)
        case("#631 Phase 6 an OLDER server recorded only in the legacy .serve.pid: start 3, status 3, stop 0 "
             "'not running', and it is left alive, abs and relative argv",
             lambda: (_older(False, ".serve.pid"), _older(True, ".serve.pid")) == ((3, 3, 0, True, True, True, True),) * 2)
        case("#631 Phase 6 holder_phrase: ONE listener pid is named with `kill <pid>`; several, none, or lsof unable "
             "to say never get a kill command",
             lambda: (holder_phrase({4242}, lambda p: f"python3 x.py {p}"), holder_phrase({11, 7}, lambda p: "c"),
                      holder_phrase(set(), lambda p: "c"), holder_phrase(None, lambda p: "c"))
             == (("pid 4242 (`python3 x.py 4242`)", "kill 4242"), ("pids 7, 11 (lsof names several)", ""),
                 ("a program lsof does not name", ""), ("a program lsof could not name (lsof failed)", "")))

        # ── r3 Z1: identity belongs to the ROOT and PORT, never to the script file. A CURRENT server started from a
        # sibling checkout's copy of `scripts/` is ours by its token, from this copy, and the reverse.
        def _sibling_cycle():
            port = suite_port()
            with tempfile.TemporaryDirectory() as t, tempfile.TemporaryDirectory() as co:
                sib = pathlib.Path(co) / "scripts"
                sib.mkdir()
                for name in (SCRIPT_FILE.name, "ask_answerer.py", "page_chrome.py", "page_markup.py"):
                    (sib / name).write_bytes((SCRIPTS / name).read_bytes())
                env = {**os.environ, "EXPLAINER_SERVE_PORT": str(port), "EXPLAINER_SERVE_ROOT": t}

                def run(script, *a):
                    r = subprocess.run([sys.executable, str(script), *a], capture_output=True, text=True,
                                       timeout=60, env={**env, **claim_env()})
                    return r.returncode, r.stdout + r.stderr
                out, pids = [], []
                with suite_servers() as start:     # backlog #863: both starts stopped on every exit
                    for starter, other in ((sib / SCRIPT_FILE.name, SCRIPT_FILE), (SCRIPT_FILE, sib / SCRIPT_FILE.name)):
                        rc1, _o = start(lambda starter=starter: run(starter), t, port)
                        pid = read_pid(pidfile_for(pathlib.Path(t), port))
                        pids.append(pid)
                        rc2, o2 = start(lambda other=other: run(other), t, port)
                        rc3, _o = run(other, "--status")
                        rc4, o4 = run(other, "--stop")
                        _wait_until(lambda: not pid_alive(pid))
                        out.append((rc1, rc2, "already serving" in o2, rc3, rc4, f"stopped pid {pid}" in o4,
                                    pid_alive(pid)))
                return out
        case("#631 Phase 6 Z1 a CURRENT server started from a SIBLING checkout's copy, same root and port, is ours by "
             "its token: already serving, status 0, stopped — in both directions",
             lambda: _equal_or_say(_sibling_cycle(), [(0, 0, True, 0, 0, True, False)] * 2))

        # ── r3 Z4: a record write that fails removes its temp file (mkstemp leaves one until `os.replace`) ──────────
        def _tmp_cleanup(which):
            with tempfile.TemporaryDirectory() as t:
                tr = pathlib.Path(t)
                (tokenfile_for if which == "token" else pidfile_for)(tr, 9001).mkdir()
                try:
                    write_identity(tr, 9001, 111, "t1")
                    raised = False
                except OSError:
                    raised = True
                return raised, sorted(p.name for p in tr.iterdir() if p.name.endswith(".tmp"))
        case("#631 r3 Z4 a write_identity that FAILS leaves no temp file behind, at the token and the pidfile path",
             lambda: (_tmp_cleanup("token"), _tmp_cleanup("pid")) == ((True, []),) * 2)

        # A foreign listener, its pid in the per-port pidfile, managed through the REAL CLI (SCRIPT_FILE = this file).
        def _foreign_named(start_proc):
            port = suite_port()
            with tempfile.TemporaryDirectory() as t:
                p = start_proc(port, t)
                try:
                    pidfile_for(pathlib.Path(t), port).write_text(str(p.pid))
                    with suite_servers() as start:
                        rc1, _o = _start(start, port, t)
                        rc2, _o = _cli(port, t, "--status")
                        rc3, _o = _cli(port, t, "--stop")
                    return rc1, rc2, rc3, _still_serves(p, port)            # after the block: its clean-up counts too
                finally:
                    _kill(p)
        case("#631 r1 X2 a listener whose argv only MENTIONS the file, or runs another copy, is not ours: start 3, stop 3, alive",
             lambda: (_foreign_named(lambda port, t: _stand_in_file(pathlib.Path(t) / f"notes-about-{SCRIPT_FILE.name}", port)),
                      _foreign_named(lambda port, t: _stand_in_file(
                          pathlib.Path(t) / "other-checkout" / "scripts" / SCRIPT_FILE.name, port)))
             == ((3, 3, 3, True),) * 2)
        # ⛔ r2 Y1 BLOCKER — Codex's reproduction: a foreign Python HTTP server given THIS file's path as an extra
        # argument. On 1745c1b9 `--status` said "ours, older code" (rc 0) and `--stop` SIGTERMed it (rc 0).
        case("#631 r2 Y1 a foreign Python server given this file's path as an EXTRA argument is not ours: start 3, status 3, stop 3, alive",
             lambda: (_foreign_named(lambda port, t: _stand_in(port, "", [_SELF])),
                      _foreign_named(lambda port, t: _stand_in_file(pathlib.Path(t) / "foreign.py", port, argv=[_SELF])))
             == ((3, 3, 3, True),) * 2)

        # ── r1 X3: after the fork the parent waits for ITS token and ITS child, or fails and reaps ──────────
        # ⟳ r2 Y3/Y4: the CHILD writes the records (after its bind), so the stand-in child's record is written here,
        # as the child would; `record` overrides it with (pid-of(child_pid), token) — or None for no record at all —
        # and `raw` returns the record files' bytes after `after_fork` instead of the usual tuple.
        def _after_fork_with(answer_of, record=(lambda c: c, "tok-of-this-start"), raw=False, own="tok-of-this-start"):
            child = subprocess.Popen(["sleep", "60"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            real = globals()["ROOT"], globals()["PORT"], globals()["AFTER_FORK_WAIT"]
            try:
                with tempfile.TemporaryDirectory() as t:
                    tr = pathlib.Path(t)
                    ln = _Listener(lambda port: answer_of(child.pid, t, port))
                    try:
                        if record is not None:
                            write_identity(tr, ln.port, record[0](child.pid), record[1])
                        before = [f.read_bytes() if f.is_file() else None
                                  for f in (tokenfile_for(tr, ln.port), pidfile_for(tr, ln.port))]
                        globals()["ROOT"], globals()["PORT"], globals()["AFTER_FORK_WAIT"] = tr, ln.port, 0.6
                        import io as _io, contextlib as _ctx
                        buf = _io.StringIO()
                        with _ctx.redirect_stdout(buf):
                            rc = after_fork(child.pid, own)
                        after = [f.read_bytes() if f.is_file() else None
                                 for f in (tokenfile_for(tr, ln.port), pidfile_for(tr, ln.port))]
                        if raw:
                            return rc, before == after
                        recorded = read_identity(tr, ln.port)
                        return rc, buf.getvalue().startswith("FAIL"), pid_alive(child.pid), recorded is not None
                    finally:
                        globals()["ROOT"], globals()["PORT"], globals()["AFTER_FORK_WAIT"] = real
                        ln.close()
            finally:
                if pid_alive(child.pid):
                    child.kill()
                try:
                    child.wait(10)
                except ChildProcessError:
                    pass
        case("#631 r1 X3 after the fork: a racer on the port (another token, or no token) is FAIL rc 1, the child reaped, no record",
             lambda: (_after_fork_with(lambda c, t, port: _ans(c, t, port, "a-racer")),
                      _after_fork_with(lambda c, t, port: {"server": "nginx"}))
             == ((1, True, False, False),) * 2)
        case("#631 r1 X3 control: the parent's OWN token and child answering is rc 0, child alive, recorded",
             lambda: _after_fork_with(lambda c, t, port: _ans(c, t, port, "tok-of-this-start"))
             == (0, False, True, True))
        case("#631 the parent's OWN token decides, at two tokens: own 'tok-B' with a 'tok-B' answer is rc 0, and own "
             "'tok-B' with a 'tok-of-this-start' answer is FAIL rc 1",
             # ⟳ PR #651 r5 F3: the whole outcome is asserted (rc, FAIL line, child alive, record) at TWO own tokens,
             # and no `record=` is passed — after_fork never reads the record, so that argument decided nothing.
             lambda: [(_after_fork_with(lambda c, t, port: _ans(c, t, port, mine), record=None, own=mine),
                       _after_fork_with(lambda c, t, port: _ans(c, t, port, "tok-of-this-start"), record=None, own=mine))
                      for mine in ("tok-B", "tok-C")]
             == [((0, False, True, False), (1, True, False, False))] * 2)

        # ── backlog #861: a child that has already EXITED ends the parent's wait, long before its ceiling ──────────
        # backlog #906: judged by the TURNS the wait took, never by a clock. The end of the child's output comes a
        # moment before its exit can be read, so a turn or two may pass; the ceiling, 600 s, is never what ends it.
        def _after_fork_dead_child(argv):
            child = subprocess.Popen(argv, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
            real = globals()["ROOT"], globals()["PORT"], globals()["AFTER_FORK_WAIT"]
            try:
                with tempfile.TemporaryDirectory() as t:
                    # backlog #927: the end of its output says it exited, and leaves it for `after_fork` to reap.
                    # `os.waitid` said the same, but macOS Python 3.12 has none.
                    with child.stdout as said:
                        said.read()
                    globals()["ROOT"], globals()["PORT"], globals()["AFTER_FORK_WAIT"] = pathlib.Path(t), suite_port(), 600.0
                    import io as _io, contextlib as _ctx
                    buf, turns = _io.StringIO(), []

                    def nap(seconds):
                        turns.append(seconds)
                        if len(turns) > 50:
                            raise AssertionError("50 turns, and the dead child has not ended the wait")
                        time.sleep(seconds)
                    with _ctx.redirect_stdout(buf):
                        rc = after_fork(child.pid, "tok-of-this-start", sleep=nap)
                    return rc, "nothing is listening" in buf.getvalue()
            finally:
                globals()["ROOT"], globals()["PORT"], globals()["AFTER_FORK_WAIT"] = real
                try:
                    child.wait(10)
                except ChildProcessError:
                    pass
        case("#861 after the fork: a child that already EXITED (status 0 or 1) ends the wait — FAIL rc 1, "
             "'nothing is listening' — within 50 turns, never at its 600 s ceiling",
             lambda: (_after_fork_dead_child(["true"]), _after_fork_dead_child(["false"])) == ((1, True),) * 2)

        # ── backlog #861 r1 (R1-3): under an inherited SIGCHLD = SIG_IGN the kernel reaps an exited child itself, so
        # `waitpid` answers ECHILD — `child_exited` must read that as EXITED, or a dead child holds the wait to its
        # ceiling. Run in a CHILD PROCESS, so this shard's own SIGCHLD disposition is never touched. `reap_child` is
        # replaced by a recorder there: the gone pid may be reused, and nothing may signal it.
        _ECHILD_PROBE = ("import contextlib, importlib.util, io, os, pathlib, signal, sys, time\n"
                         "spec = importlib.util.spec_from_file_location('es_echild_probe', sys.argv[1])\n"
                         "m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)\n"
                         "m.ROOT, m.PORT, m.AFTER_FORK_WAIT = pathlib.Path(sys.argv[2]), int(sys.argv[3]), 600.0\n"
                         "reaped = []\n"
                         "m.reap_child = reaped.append\n"
                         "signal.signal(signal.SIGCHLD, signal.SIG_IGN)\n"
                         "pid = os.fork()\n"
                         "if pid == 0:\n"
                         "    os._exit(int(sys.argv[4]))\n"
                         "end = time.monotonic() + 15\n"
                         "while time.monotonic() < end:\n"
                         "    try:\n"
                         "        os.kill(pid, 0)\n"
                         "    except ProcessLookupError:\n"
                         "        break\n"
                         "    time.sleep(0.02)\n"
                         "try:\n"
                         "    os.waitpid(pid, os.WNOHANG)\n"
                         "    echild = False\n"
                         "except ChildProcessError:\n"
                         "    echild = True\n"
                         "buf = io.StringIO()\n"
                         "def nap(_seconds):\n"
                         "    raise AssertionError('the wait took a second turn')\n"
                         "with contextlib.redirect_stdout(buf):\n"
                         "    rc = m.after_fork(pid, 'tok-of-this-start', sleep=nap)\n"
                         "print(repr((echild, rc, 'nothing is listening' in buf.getvalue(), "
                         "reaped)), flush=True)\n")

        def _after_fork_auto_reaped(status):
            with tempfile.TemporaryDirectory() as t:
                r = subprocess.run([sys.executable, "-c", _ECHILD_PROBE, str(SCRIPT_FILE), t, str(suite_port()),
                                    str(status)], capture_output=True, text=True, timeout=60,
                                   env={**os.environ, "EXPLAINER_SERVE_ROOT": t})
                return r.stdout.strip() or f"rc {r.returncode}: {r.stderr.strip()[-160:]}"
        case("#861 r1 (R1-3) after the fork under SIGCHLD = SIG_IGN: waitpid answers ECHILD for the auto-reaped child, "
             "and that ends the wait on its first turn — FAIL rc 1, never reaped, at status 0 and 1",
             lambda: _equal_or_say((_after_fork_auto_reaped(0), _after_fork_auto_reaped(1)),
                                   ("(True, 1, True, [])",) * 2))

        def _two_roots():
            with tempfile.TemporaryDirectory() as ta, tempfile.TemporaryDirectory() as tb:
                ra, rb = pathlib.Path(ta), pathlib.Path(tb)
                write_identity(ra, 5555, 4242, "tok-a")
                return (read_identity(ra, 5555), read_identity(rb, 5555),
                        tokenfile_for(ra, 5555) == tokenfile_for(rb, 5555))
        case("#631 a record is keyed by ROOT: written under root A it reads back under A and is absent under B",
             lambda: _two_roots() == ({"pid": 4242, "port": 5555, "token": "tok-a"}, None, False))

        # ── r2 Y4: the PARENT writes no record, and its FAIL path removes only a record carrying ITS token ──────
        # Reproduced on 1745c1b9: the parent wrote its record before knowing whether its child bound, so a losing
        # start overwrote the winner's token; with no record of its own the winner's was then removed on FAIL.
        _winner = lambda c, t, port: _ans(os.getpid(), t, port, "winner-tok")  # noqa: E731
        case("#631 r2 Y4 a LOSING start writes no record: the winner's records stay byte-identical, at two winners",
             lambda: (_after_fork_with(_winner, record=(lambda c: os.getpid(), "winner-tok"), raw=True),
                      _after_fork_with(lambda c, t, port: _ans(1, t, port, "w2"), record=(lambda c: 1, "w2"), raw=True))
             == ((1, True),) * 2)
        case("#631 r2 Y4 the FAIL path removes a record only when it carries THIS start's token, at two records",
             lambda: (_after_fork_with(_winner, record=(lambda c: c, "winner-tok"), raw=True),
                      _after_fork_with(_winner, record=(lambda c: c, "tok-of-this-start"), raw=True))
             == ((1, True), (1, False)))

        def _own_server_cycle():
            port = suite_port()
            with tempfile.TemporaryDirectory() as t, suite_servers() as start:     # backlog #863
                rc1, _o1 = _start(start, port, t)
                pid = read_pid(pidfile_for(pathlib.Path(t), port))
                rc2, o2 = _start(start, port, t)
                rc3, _o3 = _cli(port, t, "--status")
                rc4, o4 = _cli(port, t, "--stop")
                _wait_until(lambda: not pid_alive(pid))
                return (rc1, rc2, "already serving" in o2 and f"pid {pid}" in o2, rc3, rc4,
                        f"stopped pid {pid}" in o4, pid_alive(pid))
        case("#631 control: OUR server is recognised — start rc 0, again 'already serving' rc 0, status 0, stop kills it",
             lambda: _own_server_cycle() == (0, 0, True, 0, 0, True, False))

        # ── backlog #863 Phase 6 (I6): a server whose signed stop is REFUSED still ends when its `suite_servers()` block
        # exits. The refusal is made AT THE DECISION — an injected `ask` that answers "refused" — never by rewriting a
        # record (R3-2): what is asserted is that the block asked exactly once and then ended the server's group.
        def _refused_stop_still_ends():
            port, answers, reg = suite_port(), [], []
            with tempfile.TemporaryDirectory() as t:
                try:
                    with suite_servers(ask=lambda s: answers.append("refused") or "refused", registry=reg) as start:
                        rc, _o = _start(start, port, t)
                    _wait_until(lambda: not any(pid_alive(s.pid) for s in reg))
                    return rc, answers, len(reg), [observe(s) for s in reg]
                finally:
                    _cli(port, t, "--stop")     # the red path: its signed stop
        case("#863 a server whose signed stop is REFUSED still ends when its suite_servers() block exits: the block asked "
             "once, then ended its group",
             lambda: _equal_or_say(_refused_stop_still_ends(), (0, ["refused"], 1, ["gone"])))

        # ── backlog #863 (I4): `end_group` signals only the process its stamp names, and then its whole GROUP. A session
        # leader this case starts (`sleep`, its own Popen handle — reaped by that handle on every path) with a child
        # in its group: a server stamped as another process leaves both alive; its true stamp ends both.
        def _end_group_spares():
            p = subprocess.Popen(["/bin/sh", "-c", "sleep 60 & wait"], start_new_session=True,
                                 stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            try:
                _wait_until(lambda: bool(subprocess.run(["pgrep", "-g", str(p.pid)], capture_output=True,
                                                        text=True).stdout.split()[1:]))
                kids = [int(x) for x in subprocess.run(["pgrep", "-g", str(p.pid)], capture_output=True,
                                                       text=True).stdout.split() if int(x) != p.pid]
                stamp = process_stamp(p.pid)
                distinct = bool(kids) and process_stamp(kids[0]) not in ("", stamp)     # a stamp names ONE process
                other = end_group(Server(p.pid, "tok", stamp + " (another process)", "/nonexistent", 0))
                spared = p.poll() is None and all(pid_alive(k) for k in kids)
                own = end_group(Server(p.pid, "tok", stamp, "/nonexistent", 0))
                p.wait(5)
                _wait_until(lambda: not any(pid_alive(k) for k in kids))
                return distinct, other, spared, own, p.poll() is not None, any(pid_alive(k) for k in kids)
            finally:
                p.kill()
                p.wait()
        case("#863 end_group leaves a process stamped as ANOTHER alive, and ends the stamped one's whole group; "
             "process_stamp tells the leader from its child",
             lambda: _equal_or_say(_end_group_spares(), (True, "gone", True, "gone", True, False)))

        # ── backlog #863 r1 (F1, BLOCKER): a start tracks ONLY what it created. A FOREIGN session leader this case
        # starts — its own Popen handle, reaped on every path — runs a file whose path CONTAINS the script's path
        # (`explainer-serve.py.foreign`), listens on the case's port, and (first variant) is named by the root's
        # record under a token no start of this case wrote. A start that is REFUSED (rc 3: it is not this server),
        # and a launch that starts nothing, must track nothing and signal nothing. ⟳ r2 G1: neither forks, so neither
        # writes a claim — and the claim is the only thing `suite_servers()` tracks.
        def _foreign_not_claimed(with_record):
            port, reg = suite_port(), []
            with tempfile.TemporaryDirectory() as t:
                tr = pathlib.Path(t)
                prog = tr / "scripts" / (SCRIPT_FILE.name + ".foreign")
                prog.parent.mkdir()
                prog.write_text(_STAND)
                p = _popen_ready([sys.executable, str(prog), "", str(port)], start_new_session=True)
                try:
                    if with_record:
                        write_identity(tr, port, p.pid, "a-token-no-start-of-this-case-wrote")
                    with suite_servers(registry=reg) as start:
                        rc = start(lambda: _cli(port, t)[0] if with_record else None, t, port)
                    return rc, [s.pid for s in reg], _still_serves(p, port)
                finally:
                    _kill(p)
        case("#863 r1 F1 a start tracks only what it created: a foreign session leader on the port, in the record, "
             "running a path that contains the script's, is neither tracked nor signalled — refused start or none",
             lambda: (_foreign_not_claimed(True), _foreign_not_claimed(False)) == ((3, [], True), (None, [], True)))

        # ── backlog #863 Phase 6 (I2): the stamp is taken by the start's PARENT at the fork. A launch that starts a
        # server AND stops it before the block reads the claim still tracks a stamped server — a stamp read when the
        # claim is read would be "" here, the server being gone.
        def _stamp_at_fork():
            port, reg = suite_port(), []
            with tempfile.TemporaryDirectory() as t:
                def launch():
                    rc, _o = _cli(port, t)
                    pid = read_pid(pidfile_for(pathlib.Path(t), port))
                    _cli(port, t, "--stop")
                    _wait_until(lambda: not pid_alive(pid))
                    return rc
                try:
                    with suite_servers(registry=reg) as start:
                        rc = start(launch, t, port)
                    return rc, len(reg), all(s.stamp for s in reg), [observe(s) for s in reg]
                finally:
                    _cli(port, t, "--stop")
        case("#863 P6 I2 a launch that starts AND stops its server still tracks it stamped: the stamp is taken at the fork",
             lambda: _equal_or_say(_stamp_at_fork(), (0, 1, True, ["gone"])))

        # ── backlog #863 Phase 6 (I2): a CLAIMED start whose `ps` cannot stamp its child FAILS — rc 1, its child reaped,
        # nothing tracked, nothing listening. An in-process start, so `process_stamp` answering "" reaches its parent.
        def _unstampable_start_fails():
            port, reg = suite_port(), []
            with tempfile.TemporaryDirectory() as t:
                g = globals()
                real = g["process_stamp"]
                try:
                    g["process_stamp"] = lambda _pid: ""
                    try:
                        with suite_servers(registry=reg) as start:
                            (rc, out), = start(lambda: _as_script(SCRIPT_FILE, t, port, "start"), t, port)
                    except RuntimeError as e:      # Codex r2 M: an UNSTAMPED claim was written — say so, not raise
                        return "a claim was written without a stamp", str(e)[:120]
                    finally:
                        g["process_stamp"] = real
                    with socket.socket() as so:
                        so.settimeout(1)
                        listening = so.connect_ex(("127.0.0.1", port)) == 0
                    return rc, "ps could not stamp it" in out, reg, listening, read_identity(pathlib.Path(t), port)
                finally:
                    _cli(port, t, "--stop")
        case("#863 P6 I2 a claimed start whose ps cannot stamp its child fails rc 1: reaped, untracked, not listening",
             lambda: _equal_or_say(_unstampable_start_fails(), (1, True, [], False, None)))

        # ── backlog #863 Phase 6 (I3): the verdict is PURE over the first observation of each server — `found` — and is
        # None only when every one was "gone". `left` is reported, never trusted: a check that ended a live server
        # still FAILS.
        case("#863 P6 I3 leak_reason is None only when every server was gone on arrival, over all 9 found/left pairs",
             lambda: _equal_or_say(
                 [(f, l, leak_reason([(7, f, l)]) is None) for f in ("alive", "gone", "unknown")
                  for l in ("alive", "gone", "unknown")] + [("none", "none", leak_reason([]) is None),
                                                             ("mixed", "mixed", leak_reason([(7, "gone", "gone"),
                                                                                             (8, "alive", "gone")]))],
                 [(f, l, f == "gone") for f in ("alive", "gone", "unknown") for l in ("alive", "gone", "unknown")]
                 + [("none", "none", True),
                    ("mixed", "mixed", "got pid 8 alive on arrival, gone after the check want every server gone")]))

        # ── backlog #863 r1 (F4): the last check ENDS what it finds alive, and still fails. A session leader this case
        # starts (its own Popen handle) is the one server: the verdict is red and the process is gone after it.
        def _last_check_reaps():
            q = subprocess.Popen(["sleep", "60"], start_new_session=True)
            try:
                reason = last_check([Server(q.pid, "tok", process_stamp(q.pid), "/nonexistent", 0)])
                _wait_until(lambda: q.poll() is not None)
                return reason is not None and f"pid {q.pid} alive" in reason, q.poll() is not None
            finally:
                q.kill()
                q.wait()
        case("#863 r1 F4 the last check ends a server it finds alive, and still fails",
             lambda: _equal_or_say(_last_check_reaps(), (True, True)))

        # ── backlog #863 r1 (F5): a stand-in whose first read RAISES is ended before the raise leaves the helper. Its
        # first line is not UTF-8, so the text-mode read raises; it wrote its pid to a file first.
        def _ready_read_raises():
            with tempfile.TemporaryDirectory() as t:
                pidf = pathlib.Path(t) / "pid"
                code = ("import os, sys, time\n"
                        f"open({str(pidf)!r}, 'w').write(str(os.getpid()))\n"
                        "sys.stdout.buffer.write(b'\\xff\\xfe\\n'); sys.stdout.flush()\n"
                        "time.sleep(60)\n")
                try:
                    _popen_ready([sys.executable, "-c", code])
                    raised = None
                except Exception as e:  # noqa: BLE001 — WHICH error is asserted below
                    raised = type(e).__name__
                pid = int(pidf.read_text()) if pidf.is_file() else None
                alive = pid is not None and pid_alive(pid)
                if alive:     # the red path: the child is ours (its pid file is in our temp dir), end it
                    with contextlib.suppress(OSError):
                        os.kill(pid, signal.SIGKILL)
                return raised, pid is not None, alive
        case("#863 r1 F5 a stand-in whose first read raises is ended by the helper before the raise reaches the caller",
             lambda: _ready_read_raises() == ("UnicodeDecodeError", True, False))

        # ── backlog #863 r2 (G1, BLOCKER): what a start CREATED comes from its SPAWN — the claim its parent writes the
        # instant `os.fork()` returns — never from the root's record. Between the launch and the claim a "concurrent
        # writer" replaces the record with the identity of a session leader THIS case started (`sleep`, its own Popen
        # handle, reaped on every path) under a fresh token. It must be neither tracked nor signalled; the real server
        # must be tracked and ended by ITS signed stop, under the token its spawn captured. The group end is swapped
        # for a recorder, so a stop that needed it (a re-read token is refused) shows, and nothing is signalled.
        def _record_replaced_not_claimed():
            port, reg = suite_port(), []
            with tempfile.TemporaryDirectory() as t:
                tr, g = pathlib.Path(t), globals()
                q = subprocess.Popen(["sleep", "60"], start_new_session=True)
                real_end, ended, server = g["end_group"], [], {}

                def launch():
                    rc, _o = _cli(port, t)
                    server.update(read_identity(tr, port) or {})
                    write_identity(tr, port, q.pid, "a-token-a-concurrent-writer-wrote")
                    return rc
                try:
                    g["end_group"] = lambda s: ended.append(s.pid) or observe(s)
                    try:
                        with suite_servers(registry=reg) as start:
                            rc = start(launch, t, port)
                    finally:
                        g["end_group"] = real_end
                    pid = server.get("pid")
                    _wait_until(lambda: not pid_alive(pid))
                    return rc, pid is not None and [s.pid for s in reg] == [pid], ended, q.poll() is None, pid_alive(pid)
                finally:
                    q.kill()
                    q.wait()
                    if server and pid_alive(server["pid"]):     # the red path: its own record back, its signed stop
                        write_identity(tr, port, server["pid"], server["token"])
                        _cli(port, t, "--stop")
        case("#863 r2 G1 a record REPLACED between the launch and the claim is not claimed: the foreign session leader it "
             "names is neither tracked nor signalled, and the server the spawn claimed ends by its captured token",
             lambda: _equal_or_say(_record_replaced_not_claimed(), (0, True, [], True, False)))

        # ── backlog #863 r2 (G2): a launch that RAISES after its fork still leaves its child tracked, and stopped. An
        # in-process start whose `after_fork` raises at once; its child (a fork of this case) writes its record late,
        # so nothing on disk names it when the launch raises — only the claim does.
        def _launch_raises_after_fork():
            port, reg = suite_port(), []
            with tempfile.TemporaryDirectory() as t:
                tr, g = pathlib.Path(t), globals()
                real, forked, raised = (g["after_fork"], g["write_identity"]), [], None

                def raising_after_fork(pid, _token):
                    forked.append(pid)
                    raise RuntimeError("the launch raised after its fork")

                def late_write(*a):     # the CHILD's record write, late
                    time.sleep(1.0)
                    return real[1](*a)
                try:
                    try:
                        g["after_fork"], g["write_identity"] = raising_after_fork, late_write
                        with suite_servers(registry=reg) as start:
                            start(lambda: _as_script(SCRIPT_FILE, t, port, "start"), t, port)
                    except RuntimeError as e:
                        raised = str(e)
                    finally:
                        g["after_fork"], g["write_identity"] = real
                    pid = forked[0] if forked else None
                    _wait_until(lambda: pid is None or child_exited(pid))     # our child: reaped here, never signalled
                    return raised, pid is not None and [s.pid for s in reg] == [pid], pid_alive(pid)
                finally:
                    if forked and pid_alive(forked[0]):     # the red path: OUR forked child, untracked — its signed stop
                        _wait_until(lambda: read_identity(tr, port) is not None, 5)
                        _cli(port, t, "--stop")
                        _wait_until(lambda: child_exited(forked[0]))
        case("#863 r2 G2 a launch that raises after its fork still leaves its child tracked, and stopped on the block's exit",
             lambda: _equal_or_say(_launch_raises_after_fork(), ("the launch raised after its fork", True, False)))

        # ── backlog #863 r2 (G3): a server stamped at its start whose LATER `ps` fails is "unknown" — a FAILURE of the
        # last check, never "gone", and never signalled. A session leader this case starts (its own Popen handle).
        def _later_ps_failure():
            q = subprocess.Popen(["sleep", "60"], start_new_session=True)
            g = globals()
            real = g["process_stamp"]
            try:
                server = Server(q.pid, "tok", process_stamp(q.pid), "/nonexistent", 0)
                g["process_stamp"] = lambda _pid: ""
                try:
                    reason = last_check([server])
                finally:
                    g["process_stamp"] = real
                return bool(server.stamp), reason is not None and "ps cannot check" in reason, q.poll() is None
            finally:
                q.kill()
                q.wait()
        case("#863 r2 G3 a server whose later ps fails is UNKNOWN: the last check fails, and it is never signalled",
             lambda: _equal_or_say(_later_ps_failure(), (True, True, True)))

        # ── backlog #863 Phase 6 (I3, R3-1): `ps` failing on the FIRST read only. The last check found the server
        # "unknown", ended it once `ps` answered again — and is still RED: the verdict is the first observation, never
        # a re-read. A session leader this case starts (its own Popen handle).
        def _first_read_fails_only():
            q = subprocess.Popen(["sleep", "60"], start_new_session=True)
            g = globals()
            real, calls = g["process_stamp"], [0]

            def once(pid):
                calls[0] += 1
                return "" if calls[0] == 1 else real(pid)
            try:
                server = Server(q.pid, "tok", process_stamp(q.pid), "/nonexistent", 0)
                g["process_stamp"] = once
                try:
                    reason = last_check([server])
                finally:
                    g["process_stamp"] = real
                _wait_until(lambda: q.poll() is not None)
                return reason is not None and "ps cannot check" in reason, q.poll() is not None
            finally:
                q.kill()
                q.wait()
        case("#863 P6 I3 ps failing on the first read only: the last check ends the server and is still red",
             lambda: _equal_or_say(_first_read_fails_only(), (True, True)))

        # ── backlog #863 Phase 6 (I8): the suite's last case over the shards — each shard's OWN verdict, from the
        # "leak" field of its summary line. Only every field null passes; a missing summary, a summary without the
        # field, an undecodable summary and a reason each fail, naming the shard.
        def _shard(leak=..., raw=None):
            body = raw if raw is not None else json.dumps({} if leak is ... else {"leak": leak})
            return (0, "x\n" + SHARD_SUMMARY + body, "")
        case("#863 P6 I8 shard_leak_reason passes only when every shard's summary carries leak: null",
             lambda: _equal_or_say(
                 (shard_leak_reason([_shard(None), _shard(None)]), shard_leak_reason([_shard(None), _shard()]),
                  shard_leak_reason([_shard(None), (0, "no summary", "")]),
                  shard_leak_reason([_shard(raw="{not json")]), shard_leak_reason([_shard(None), _shard("pid 9 alive")])),
                 (None, "shard 1 gave no leak verdict in its summary", "shard 1 gave no summary, so no leak verdict",
                  "shard 0 gave no leak verdict in its summary", "shard 1: pid 9 alive")))

        # ── backlog #863 Phase 6 (P6-1): an interrupted suite ends its shards with SIGINT first, so each unwinds its
        # `suite_servers()` blocks; one that will not exit within the grace is killed. Two children this case starts
        # (their own Popen handles): one exits on SIGINT after writing a mark, one ignores SIGINT. ⟳ #888 r1: and the
        # grace is READ. ⟳ r2 X-M1: read from the timeout `end_shards` hands its wait, not from a wall clock (a 1 s
        # ceiling on a real 0.1 s grace false-reds on a descheduled runner): a stand-in shard that never exits records
        # that timeout — at most the grace, so 0.1 s for a 0.1 s grace and more than 1 s for a 30 s one — and must be
        # SIGINTed first, then killed. ⟳ #888 Phase 6: the real pair's wall-clock element (`1.0 <= took < 10`) is gone —
        # the grace is read from the stand-ins, and the hard shard's -SIGKILL proves it was killed, not waited out.
        class _StuckShard:
            def __init__(self):
                self.timeouts, self.signals, self.killed = [], [], False

            def poll(self):
                return None

            def send_signal(self, sig):
                self.signals.append(sig)

            def kill(self):
                self.killed = True

            def wait(self, timeout=None):
                if timeout is None:
                    return -signal.SIGKILL
                self.timeouts.append(timeout)
                raise subprocess.TimeoutExpired("stuck-shard", timeout)

        def _end_shards_interrupts():
            with tempfile.TemporaryDirectory() as t:
                mark = pathlib.Path(t) / "unwound"
                soft = _popen_ready([sys.executable, "-c",
                                     "import sys, time\nprint('up', flush=True)\ntry:\n    time.sleep(60)\n"
                                     "except KeyboardInterrupt:\n    open(sys.argv[1], 'w').write('x')\n", str(mark)])
                hard = _popen_ready([sys.executable, "-c",
                                     "import signal, time\nsignal.signal(signal.SIGINT, signal.SIG_IGN)\n"
                                     "print('up', flush=True)\ntime.sleep(60)\n"])
                try:
                    end_shards([soft, hard], 1.0)
                    brief, long_ = _StuckShard(), _StuckShard()
                    end_shards([brief], 0.1)
                    end_shards([long_], 30.0)
                    read = all(s.signals == [signal.SIGINT] and s.killed and len(s.timeouts) == 1
                               for s in (brief, long_)) and \
                        0 <= brief.timeouts[0] <= 0.1 and 1.0 < long_.timeouts[0] <= 30.0
                    return mark.exists(), soft.returncode is not None, hard.returncode == -signal.SIGKILL, read
                finally:
                    _kill(soft)
                    _kill(hard)
        case("#863 P6-1 end_shards interrupts a shard so it unwinds, and kills one that ignores the interrupt",
             lambda: _equal_or_say(_end_shards_interrupts(), (True, True, True, True)))

        # ── backlog #863 Phase 6: the claim is ONE JSON line {pid, token, stamp}; a missing claim is None, and one that
        # is there but malformed (an empty token or stamp included) RAISES. Written O_EXCL: a second write is refused.
        def _claim_round_trip():
            with tempfile.TemporaryDirectory() as t:
                path = pathlib.Path(t) / "claim"
                first, second = write_claim(str(path), 12, "tk", "st"), write_claim(str(path), 13, "tk2", "st2")
                nodir = write_claim(str(pathlib.Path(t) / "no-such-dir" / "claim"), 14, "tk3", "st3")
                got, missing = read_claim(path), read_claim(pathlib.Path(t) / "none")
                bad = []
                for text in ("12 tk\n", json.dumps({"pid": 12, "token": "", "stamp": "st"}),
                             json.dumps({"pid": 12, "token": "tk", "stamp": ""}), json.dumps({"pid": 0, "token": "tk",
                                                                                              "stamp": "st"})):
                    path.write_text(text)
                    try:
                        read_claim(path)
                        bad.append("read")
                    except RuntimeError:
                        bad.append("raised")
                return first, second is not None, isinstance(nodir, str) and bool(nodir), got, missing, bad
        case("#863 P6 the claim round-trips as {pid, token, stamp}; missing is None, malformed raises, a rewrite is refused, "
             "and a claim path in a missing directory is refused with its reason",
             lambda: _equal_or_say(_claim_round_trip(), (None, True, True, (12, "tk", "st"), None, ["raised"] * 4)))

        # ── Codex r1 H3: the parent's claim after the fork reaps its child on ANY exit that wrote no claim — an
        # interrupt in the stamp, and ps giving no stamp — and a claimed child is left running. Real children.
        def _claim_child_paths():
            real = globals()["process_stamp"]
            got = []
            with tempfile.TemporaryDirectory() as t:
                kept = subprocess.Popen(["sleep", "30"])
                try:
                    claimed = claim_child(os.path.join(t, "kept"), kept.pid, "tk-kept")
                    got.append((claimed, pid_alive(kept.pid), read_claim(os.path.join(t, "kept"))[:2]
                                == (kept.pid, "tk-kept")))
                finally:
                    with contextlib.suppress(Exception):
                        kept.kill()
                        kept.wait(5)
                for n, stamp_fn in enumerate((lambda pid: "", None)):
                    child = subprocess.Popen(["sleep", "30"])
                    if stamp_fn is None:
                        def stamp_fn(pid):
                            raise KeyboardInterrupt
                    globals()["process_stamp"] = stamp_fn
                    try:
                        try:
                            why = claim_child(str(pathlib.Path(t) / f"claim-{n}"), child.pid, "tk")
                        except KeyboardInterrupt:
                            why = "interrupted"
                    finally:
                        globals()["process_stamp"] = real
                    got.append((why if why in (None, "interrupted") else "refused", pid_alive(child.pid)))
                    with contextlib.suppress(Exception):
                        child.kill()
                        child.wait(5)
            return got
        case("#863 r1 H3 claim_child: a claimed child runs on; a refused or interrupted claim reaps its child",
             lambda: _equal_or_say(_claim_child_paths(), [(None, True, True), ("refused", False), ("interrupted", False)]))

        # ── backlog #888 Phase 6 (the test seam): `reap_child`'s logic is driven on a MODEL child through its three
        # injected system calls — no process, no sleep, no swapped module-global `time` or `os` (which every thread,
        # the shard watchdog included, reads). States: alive -> zombie (on SIGKILL, or SIGTERM unless it ignores it)
        # -> reaped (on the `waitpid` that collects it). A signal to a reaped child is a STRAY (the pid is free, and may
        # be a stranger's); a blocking `waitpid` on a live child would hang, so it raises `_ModelHang` instead; every
        # `sleep` records its argument. Each model has its OWN pid, above any pid_max (so a call that escaped the seam
        # signals no one): a `kill` naming another pid is a stray, and a `waitpid` on one raises ECHILD, as the kernel
        # does for a pid that is not our child.
        # A case about what the KERNEL does keeps a real process (the X-H1 probe witnesses the real defaults).
        class _ModelHang(Exception):
            pass

        class _ModelChild:
            made = [0]

            def __init__(self, ignores_term=False, sleep_raises=False, raise_after_reap=False):
                self.ignores_term, self.sleep_raises, self.raise_after_reap = ignores_term, sleep_raises, raise_after_reap
                self.state, self.signals, self.strays, self.sleeps = "alive", [], [], []
                _ModelChild.made[0] += 1
                self.pid = 2 ** 30 + _ModelChild.made[0]

            def kill(self, pid, sig):
                if pid != self.pid:
                    self.strays.append(("pid", pid, sig))
                    return
                if self.state == "reaped":
                    self.strays.append(sig)
                    return
                self.signals.append(sig)
                if sig == signal.SIGKILL or (sig == signal.SIGTERM and not self.ignores_term):
                    self.state = "zombie"

            def waitpid(self, pid, flags):
                if pid != self.pid or self.state == "reaped":
                    raise ChildProcessError("No child processes (ECHILD)")
                if self.state == "alive":
                    if flags & os.WNOHANG:
                        return 0, 0
                    raise _ModelHang("a blocking waitpid on a live child")
                self.state = "reaped"
                if self.raise_after_reap:
                    raise KeyboardInterrupt
                return pid, 0

            def sleep(self, secs):
                self.sleeps.append(secs)
                if self.sleep_raises:
                    raise RuntimeError("another handler raised")

        def _drive_reap(child):
            try:
                reap_child(child.pid, kill=child.kill, waitpid=child.waitpid, sleep=child.sleep)
                return "returned"
            except KeyboardInterrupt:
                return "interrupted"
            except RuntimeError:
                return "raised"
            except _ModelHang:
                return "hung"

        # ── backlog #888 r2 (X-L2): reap_child cleans up after ANY exception in its SIGTERM wait, not only the SIGINT its
        # callers defer — another signal handler's raise, or an explicit one. ⟳ Phase 6: on the model — a child that
        # ignores SIGTERM, and a `sleep` that raises RuntimeError on the first poll. FAILS IF the error does not
        # propagate, the child is not SIGKILLed and reaped first, or a signal is sent after the reap.
        def _reap_raises_mid_wait():
            child = _ModelChild(ignores_term=True, sleep_raises=True)
            how = _drive_reap(child)
            return how, child.state, child.signals, child.strays
        case("#888 r2 X-L2 reap_child: a non-SIGINT exception during the SIGTERM wait still SIGKILLs and reaps the child, "
             "then propagates", lambda: _equal_or_say(_reap_raises_mid_wait(),
                                                      ("raised", "reaped", [signal.SIGTERM, signal.SIGKILL], [])))

        # ── #863 r3, restored by #888 r2 (X-L2) with reap_child's own cleanup: an interrupt that lands AFTER `waitpid`
        # reaped the child (before `return`) signals nothing — the pid is free then. ⟳ Phase 6: on the model — its
        # `waitpid` reaps, then raises KeyboardInterrupt. The control: uninterrupted, the same child is reaped and the
        # call returns. FAILS IF any signal is sent to the model child after it was reaped.
        def _reap_interrupted_after_reap():
            hit, plain = _ModelChild(raise_after_reap=True), _ModelChild()
            return _drive_reap(hit), hit.strays, (_drive_reap(plain), plain.state, plain.strays)
        case("#863 r3 reap_child interrupted just after it reaped the child sends no SIGKILL to the freed pid",
             lambda: _equal_or_say(_reap_interrupted_after_reap(), ("interrupted", [], ("returned", "reaped", []))))

        # ── backlog #888 Phase 6: the 2 s bound of reap_child's SIGTERM wait, read as the SUM of the sleeps it asks for —
        # not a clock. A child that ignores SIGTERM: polled for 2 s in all, then SIGKILLed and reaped. FAILS IF the
        # sleeps do not sum to 2.0 s, the signals are not SIGTERM then SIGKILL, or the child is not reaped.
        def _reap_bound():
            child = _ModelChild(ignores_term=True)
            how = _drive_reap(child)
            return how, round(sum(child.sleeps), 6), child.signals, child.state, child.strays
        case("#888 Phase 6 reap_child on a child that ignores SIGTERM polls for 2 s in all, then SIGKILLs and reaps it",
             lambda: _equal_or_say(_reap_bound(), ("returned", 2.0, [signal.SIGTERM, signal.SIGKILL], "reaped", [])))

        # ── backlog #888 (the review's E2, P6-871-1): a process-directed SIGINT that arrives between the fork and the
        # claim is deferred until the claim is written, so the child is claimed and runs on, and the interrupt still
        # arrives after. Twice: in a world of ONE thread, and with a SECOND thread alive — a shard always has one (its
        # watchdog), and a mask on the main thread did not hold there. In a CHILD PROCESS, so this shard's own signal
        # state is never touched. The interrupt is sent at `claim_child`'s entry, before its `try`. ⟳ #888 Phase 6: no
        # fixed sleep. `Thread.start()` returns once the thread runs (the 0.1 s went); after the send the probe waits for
        # the OBSERVED deferral — `interrupts_deferred` is wrapped to keep the list it yields, and the wait ends when one
        # is non-empty (a 10 s ceiling, reached only if the signal is lost). With no deferral the KeyboardInterrupt
        # ends the wait inside `at_entry`, before the claim, as the 0.2 s did.
        _FORK_CLAIMED_PROBE = ("import contextlib, json, os, signal, sys, threading, time, importlib.util\n"
                               "spec = importlib.util.spec_from_file_location('es_fork_probe', sys.argv[1])\n"
                               "m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)\n"
                               "signal.signal(signal.SIGINT, signal.default_int_handler)\n"
                               "if sys.argv[3] == 'thread':\n"
                               "    threading.Thread(target=lambda: time.sleep(60), daemon=True).start()\n"
                               "real, seen, held, real_deferred = m.claim_child, {}, [], m.interrupts_deferred\n"
                               "@contextlib.contextmanager\n"
                               "def deferred():\n"
                               "    with real_deferred() as got:\n"
                               "        held.append(got)\n"
                               "        yield got\n"
                               "m.interrupts_deferred = deferred\n"
                               "def at_entry(claim, pid, token):\n"
                               "    seen['pid'] = pid\n"
                               "    os.kill(os.getpid(), signal.SIGINT)\n"
                               "    ceiling = time.monotonic() + 10\n"
                               "    while not any(held) and time.monotonic() < ceiling:\n"
                               "        time.sleep(0.01)\n"
                               "    return real(claim, pid, token)\n"
                               "m.claim_child = at_entry\n"
                               "try:\n"
                               "    pid, why = m.fork_claimed(sys.argv[2], 'tk-probe')\n"
                               "    if pid == 0:\n"
                               "        time.sleep(30)\n"
                               "        os._exit(0)\n"
                               "    interrupted = False\n"
                               "except KeyboardInterrupt:\n"
                               "    interrupted = True\n"
                               "got = m.read_claim(sys.argv[2])\n"
                               "pid = seen.get('pid')\n"
                               "try:\n"
                               "    alive = bool(pid) and os.waitpid(pid, os.WNOHANG)[0] == 0\n"
                               "except ChildProcessError:\n"
                               "    alive = False\n"
                               "if alive:\n"
                               "    os.kill(pid, signal.SIGKILL)\n"
                               "    os.waitpid(pid, 0)\n"
                               "print(json.dumps([interrupted, bool(got) and got[1] == 'tk-probe', alive]))\n")

        def _fork_claimed_under_sigint():
            out = []
            for world in ("nothread", "thread"):
                with tempfile.TemporaryDirectory() as t:
                    r = subprocess.run([sys.executable, "-c", _FORK_CLAIMED_PROBE,
                                        str(pathlib.Path(__file__).resolve()), str(pathlib.Path(t) / "claim"), world],
                                       capture_output=True, text=True, timeout=60)
                    out.append(json.loads(r.stdout.strip().splitlines()[-1]) if r.stdout.strip() else r.stderr[-300:])
            return out
        case("#888 E2 fork_claimed defers a process-directed SIGINT between the fork and the claim, with one thread and "
             "with two: the child is claimed, alive, and the interrupt still arrives",
             lambda: _equal_or_say(_fork_claimed_under_sigint(), [[True, True, True], [True, True, True]]))

        # ── RETIRED (backlog #888 r1, CL-L3): "#863 r2 an interrupted suite_servers() end keeps its claim and the sweep
        # ends the server; a completed end leaves none". Its only mutation (`if ended:` -> `if True:`) retired with
        # `ended`, and what it pinned is now pinned elsewhere, each with a mutation: a claim is removed only by
        # `end_claims` after it saw that server gone ("#888 a suite_servers() claim is removed only after ..."; a
        # raise inside `end_server` never reaches the unlink), the block exit removes its directory only when empty
        # (same case, the `rmtree` row), and the sweep ends what a claim names ("#863 r1 H1 sweep_claims ends ...").
        # A REAL interrupt in the block exit is deferred, not raised: "#888 r1 X-M3 suite_servers()' block exit ...".

        # ── backlog #888 (the review's E3, P6-871-2): a KeyboardInterrupt RAISED in `start` after the launch returned
        # and before the server is tracked. The claim is on disk, so the block's exit still ends the server — read from
        # the DIRECTORY, not the registry — and only then is the claim removed. Before: tracked by nobody, the claim
        # deleted, the child alive. ⟳ r1 (X-M3): a raise is not a signal, so this case says nothing about the deferral;
        # it stands for an interrupt that lands between the launch's return and the deferral's entry, or any raise in
        # the section. A REAL SIGINT inside the section is deferred: "#888 r1 X-M3 start's tracking ...".
        def _interrupt_after_launch():
            child = subprocess.Popen(["sleep", "30"], start_new_session=True)
            real_read, calls, seen = globals()["read_claim"], [0], []

            def read_once_interrupted(path):
                calls[0] += 1
                if calls[0] == 1:
                    raise KeyboardInterrupt
                return real_read(path)

            def launch():
                seen.append(_CLAIM_TLS.path)
                return write_claim(_CLAIM_TLS.path, child.pid, "tk", process_stamp(child.pid))
            globals()["read_claim"] = read_once_interrupted
            try:
                try:
                    with suite_servers(ask=lambda server: "refused", registry=[]) as start:
                        start(launch, "/r", 1)
                    how = "returned"
                except KeyboardInterrupt:
                    how = "interrupted"
            finally:
                globals()["read_claim"] = real_read
            try:
                child.wait(5)
                ended = True
            except subprocess.TimeoutExpired:
                ended = False
                child.kill()
                child.wait(10)
            return how, ended, os.path.exists(seen[0]), os.path.exists(os.path.dirname(seen[0]))
        case("#888 E3 a KeyboardInterrupt raised in start after the launch, before tracking: the block's exit still ends "
             "the claimed server, read from its directory, then removes its claim and directory",
             lambda: _equal_or_say(_interrupt_after_launch(), ("interrupted", True, False, False)))

        # ── backlog #888 (the review's E4, P6-871-3): a KeyboardInterrupt RAISED inside the suite's sweep. Every claim
        # the sweep did not see gone stays on disk, with the root, so a sweep run again can still end its server — then
        # the root goes. ⟳ r1 (X-M3): a raise is not a signal, so this case pins only what is left ON DISK; a REAL
        # SIGINT in the sweep is deferred and the sweep completes: "#888 r1 X-M3 the suite's sweep ...".
        # A sweep that COMPLETES but sees a server not go keeps the root and its claim too (the interrupted sweep never
        # reaches the root's removal, so only this step tells `os.rmdir` from a removal of the whole root).
        def _interrupted_suite_sweep():
            root = tempfile.mkdtemp(prefix="serve-claims-root-")
            kids = [subprocess.Popen(["sleep", "30"], start_new_session=True) for _ in (1, 2)]
            real_end, calls = globals()["end_server"], [0]

            def end_once_interrupted(server, ask):
                calls[0] += 1
                if calls[0] == 1:
                    raise KeyboardInterrupt
                return real_end(server, ask)
            try:
                claims = []
                for n, k in enumerate(kids, 1):
                    d = pathlib.Path(root) / f"shard{n}"
                    d.mkdir()
                    claims.append(d / "claim-1")
                    write_claim(str(claims[-1]), k.pid, "tk", process_stamp(k.pid))
                globals()["end_server"] = end_once_interrupted
                try:
                    end_run([], 0, root, [])
                    how = "returned"
                except KeyboardInterrupt:
                    how = "interrupted"
                finally:
                    globals()["end_server"] = real_end
                kept = (os.path.isdir(root), [c.exists() for c in claims])
                globals()["end_server"] = lambda server, ask: ("alive", "alive")
                try:
                    end_run([], 0, root, [])
                finally:
                    globals()["end_server"] = real_end
                stayed = (os.path.isdir(root), [c.exists() for c in claims])
                again = [r[1:] for r in end_run([], 0, root, [])] if os.path.isdir(root) else []
                for k in kids:
                    with contextlib.suppress(subprocess.TimeoutExpired):
                        k.wait(5)
                return how, kept, stayed, again, [k.poll() is not None for k in kids], os.path.isdir(root)
            finally:
                for k in kids:
                    with contextlib.suppress(Exception):
                        k.kill()
                        k.wait(10)
                for c in [*pathlib.Path(root).glob("*/claim-*"), *pathlib.Path(root).glob("*"), pathlib.Path(root)]:
                    with contextlib.suppress(OSError):
                        c.unlink() if c.is_file() else c.rmdir()
        case("#888 E4 a KeyboardInterrupt raised in the suite's sweep keeps the root and every claim not seen gone; a "
             "sweep run again ends both servers and removes the root",
             lambda: _equal_or_say(_interrupted_suite_sweep(),
                                   ("interrupted", (True, [True, True]), (True, [True, True]),
                                    [("alive", "gone"), ("alive", "gone")],
                                    [True, True], False)))

        # ── backlog #888: a claim is removed ONLY by the code that just observed its server gone. `end_server` is a
        # stand-in that reports what it left: "gone" removes the claim and the empty directory; "alive" keeps both,
        # for the suite's sweep.
        def _claim_removed_only_when_gone():
            out = []
            for left in ("gone", "alive"):
                child = subprocess.Popen(["sleep", "30"], start_new_session=True)
                real_end, seen = globals()["end_server"], []
                globals()["end_server"] = lambda server, ask, left=left: ("alive", left)
                try:
                    with suite_servers(ask=None, registry=[]) as start:
                        start(lambda: seen.append(_CLAIM_TLS.path) or write_claim(
                            _CLAIM_TLS.path, child.pid, "tk", process_stamp(child.pid)), "/r", 1)
                finally:
                    globals()["end_server"] = real_end
                    child.kill()
                    child.wait(10)
                claim = pathlib.Path(seen[0])
                out.append((left, claim.exists(), claim.parent.is_dir()))
                with contextlib.suppress(OSError):
                    claim.unlink()
                with contextlib.suppress(OSError):
                    claim.parent.rmdir()
            return out
        case("#888 a suite_servers() claim is removed only after its server was observed gone: gone removes the claim "
             "and its directory, alive keeps both",
             lambda: _equal_or_say(_claim_removed_only_when_gone(), [("gone", False, False), ("alive", True, True)]))

        # ── backlog #888 r1 (X-H1, X-H2, X-M3): EVERY deferral site under a REAL SIGINT. A raise from a stub passes
        # through a deferral exactly as without one (E3 and E4 cannot tell them apart), so each case here SENDS the
        # signal — `os.kill(os.getpid(), SIGINT)` from a wrapper around the call the guarded section makes, then a wait
        # for the OBSERVED deferral (⟳ #888 Phase 6, was a fixed 0.2 s sleep): `interrupts_deferred` is wrapped to keep
        # the list each deferral yields, and the wait ends when one is non-empty, under a 10 s ceiling reached only if
        # the signal is lost — and without the deferral the KeyboardInterrupt lands in that wait, before the step's
        # real work.
        # Each runs in a CHILD PROCESS (E2's pattern), so this shard's own handler is never touched and the signal
        # reaches that process alone; its root is a temp dir and its port one of SUITE_PORTS, never 7391. Every
        # process a probe starts is its own child, and the probe ends and waits for any still running before it exits.
        # `state`: "reaped" — exited and waited for by the code under test; "exited" — dead, not waited for; "alive".
        _DEFERRAL_PROBE = ("import contextlib, json, os, pathlib, signal, subprocess, sys, time, importlib.util\n"
                           "spec = importlib.util.spec_from_file_location('es_deferral_probe', sys.argv[1])\n"
                           "m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)\n"
                           "signal.signal(signal.SIGINT, signal.default_int_handler)\n"
                           "mode, tmp, kids = sys.argv[2], pathlib.Path(sys.argv[3]), []\n"
                           "held, real_deferred = [], m.interrupts_deferred\n"
                           "@contextlib.contextmanager\n"
                           "def deferred():\n"
                           "    with real_deferred() as got:\n"
                           "        held.append(got)\n"
                           "        yield got\n"
                           "m.interrupts_deferred = deferred\n"
                           "def poke(fn):\n"
                           "    calls = [0]\n"
                           "    def at_entry(*a, **k):\n"
                           "        calls[0] += 1\n"
                           "        if calls[0] == 1:\n"
                           "            os.kill(os.getpid(), signal.SIGINT)\n"
                           "            ceiling = time.monotonic() + 10\n"
                           "            while not any(held) and time.monotonic() < ceiling:\n"
                           "                time.sleep(0.01)\n"
                           "        return fn(*a, **k)\n"
                           "    return at_entry\n"
                           "def spawn(ignore=None, cls=subprocess.Popen, **kw):\n"
                           "    pre = (lambda: signal.signal(ignore, signal.SIG_IGN)) if ignore else None\n"
                           "    p = cls(['sleep', '30'], preexec_fn=pre, **kw)\n"
                           "    kids.append(p)\n"
                           "    return p\n"
                           "def state(p):\n"
                           "    try:\n"
                           "        got = os.waitpid(p.pid, os.WNOHANG)\n"
                           "    except ChildProcessError:\n"
                           "        return 'reaped'\n"
                           "    return 'alive' if got[0] == 0 else 'exited'\n"
                           "def launch_for(child, seen):\n"
                           "    def launch():\n"
                           "        seen.append(m._CLAIM_TLS.path)\n"
                           "        return m.write_claim(m._CLAIM_TLS.path, child.pid, 'tk', m.process_stamp(child.pid))\n"
                           "    return launch\n"
                           "def run(fn):\n"
                           "    try:\n"
                           "        fn()\n"
                           "        return False\n"
                           "    except KeyboardInterrupt:\n"
                           "        return True\n"
                           "try:\n"
                           "    if mode == 'after_fork':\n"
                           "        child = spawn(signal.SIGTERM)\n"
                           "        m.AFTER_FORK_WAIT = 0.3\n"
                           "        m.reap_child = poke(m.reap_child)\n"
                           "        out = [run(lambda: m.after_fork(child.pid, 'tk-probe')), state(child)]\n"
                           "    elif mode == 'end_shards':\n"
                           "        class Shard(subprocess.Popen):\n"
                           "            send_signal = poke(subprocess.Popen.send_signal)\n"
                           "        shard, root = spawn(signal.SIGINT, Shard), tmp / 'claims'\n"
                           "        root.mkdir()\n"
                           "        hit = run(lambda: m.end_run([shard], 0.5, str(root), []))\n"
                           "        out = [hit, state(shard), root.exists(), shard.returncode == -signal.SIGKILL]\n"
                           "    elif mode == 'sweep':\n"
                           "        root, servers = tmp / 'claims', [spawn(start_new_session=True) for _ in (1, 2)]\n"
                           "        for n, p in enumerate(servers, 1):\n"
                           "            (root / f'shard{n}').mkdir(parents=True)\n"
                           "            m.write_claim(str(root / f'shard{n}' / 'claim-1'), p.pid, 'tk', m.process_stamp(p.pid))\n"
                           "        m.end_server = poke(m.end_server)\n"
                           "        hit = run(lambda: m.end_run([], 0, str(root), []))\n"
                           "        out = [hit, [state(p) == 'alive' for p in servers], root.exists()]\n"
                           "    elif mode in ('block_exit', 'start'):\n"
                           "        os.environ[m.CLAIMS_ROOT_ENV] = str(tmp)\n"
                           "        child, seen, registry = spawn(start_new_session=True), [], []\n"
                           "        if mode == 'block_exit':\n"
                           "            m.end_server = poke(m.end_server)\n"
                           "        else:\n"
                           "            m.read_claim = poke(m.read_claim)\n"
                           "        def block():\n"
                           "            with m.suite_servers(ask=lambda server: 'refused', registry=registry) as start:\n"
                           "                start(launch_for(child, seen), '/r', 1)\n"
                           "        hit = run(block)\n"
                           "        claim = pathlib.Path(seen[0])\n"
                           "        out = [hit, [s.pid == child.pid for s in registry], state(child) == 'alive',\n"
                           "               claim.exists(), claim.parent.exists()]\n"
                           "    else:\n"
                           "        out = 'unknown mode ' + mode\n"
                           "finally:\n"
                           "    for p in kids:\n"
                           "        try:\n"
                           "            p.kill()\n"
                           "            p.wait(5)\n"
                           "        except Exception:\n"
                           "            pass\n"
                           "print(json.dumps(out))\n")

        def _deferral_probe(mode):
            with tempfile.TemporaryDirectory() as t:
                env = {**os.environ, "EXPLAINER_SERVE_ROOT": t, "EXPLAINER_SERVE_PORT": str(suite_port())}
                env.pop(CLAIMS_ROOT_ENV, None)
                env.pop(CLAIM_ENV, None)
                r = subprocess.run([sys.executable, "-c", _DEFERRAL_PROBE, str(pathlib.Path(__file__).resolve()), mode,
                                    t], capture_output=True, text=True, timeout=60, env=env)
                return json.loads(r.stdout.strip().splitlines()[-1]) if r.stdout.strip() else r.stderr[-300:]
        case("#888 r1 X-H1 after_fork's reap of a timed-out child that ignores SIGTERM, under a REAL SIGINT: the child "
             "is SIGKILLed and waited for, and the interrupt still arrives",
             lambda: _equal_or_say(_deferral_probe("after_fork"), [True, "reaped"]))
        # ⟳ r2 X-M1, then #888 Phase 6: "bounded" is no longer a clock (it was under 20 s) — the shard's return code is
        # -SIGKILL, so `end_shards` killed it past its grace; a wait for it to exit by itself ends with 0 (its `sleep 30`
        # runs out), and a shard not waited for has no return code. FAILS IF the interrupt does not arrive, the shard is
        # not waited for, it ended any way but that SIGKILL, or the root remains.
        case("#888 r1 X-H2 end_shards under a REAL SIGINT: a shard that ignores SIGINT is still killed and waited for "
             "past its grace, the empty root goes, the wait stays bounded, and the interrupt still arrives",
             lambda: _equal_or_say(_deferral_probe("end_shards"), [True, "reaped", False, True]))
        case("#888 r1 X-M3 the suite's sweep under a REAL SIGINT: both claimed servers are ended and the root goes, and "
             "the interrupt still arrives", lambda: _equal_or_say(_deferral_probe("sweep"), [True, [False, False], False]))
        case("#888 r1 X-M3 suite_servers()' block exit under a REAL SIGINT: its claimed server is ended, its claim and "
             "directory go, and the interrupt still arrives",
             lambda: _equal_or_say(_deferral_probe("block_exit"), [True, [True], False, False, False]))
        case("#888 r1 X-M3 start's tracking under a REAL SIGINT: the claimed server is tracked before the interrupt "
             "arrives, and the block exit still ends it",
             lambda: _equal_or_say(_deferral_probe("start"), [True, [True], False, False, False]))

        # ── Codex r1 H1: suite_servers() claims UNDER the shard's claims root when one is set, so the orchestrator's
        # sweep can find a killed shard's claims; with none set it claims in the system temp dir.
        def _claims_under(root):
            seen = []
            prev = os.environ.pop(CLAIMS_ROOT_ENV, None)
            try:
                if root:
                    os.environ[CLAIMS_ROOT_ENV] = root
                with suite_servers(registry=[]) as start:
                    start(lambda: seen.append(_CLAIM_TLS.path), "/r", 1)
            finally:
                os.environ.pop(CLAIMS_ROOT_ENV, None)
                if prev is not None:
                    os.environ[CLAIMS_ROOT_ENV] = prev
            return seen[0]

        def _claims_two_roots():
            with tempfile.TemporaryDirectory() as t:
                return (_claims_under(t).startswith(t + os.sep), _claims_under(None).startswith(t + os.sep))
        case("#863 r1 H1 suite_servers claims under the claims root when one is set, and not under it otherwise",
             lambda: _equal_or_say(_claims_two_roots(), (True, False)))

        # ── Codex r1 H1: sweep_claims ends what a killed shard left — every claim under the root, a live server
        # ended (group), a malformed claim reported and never signalled, a dead pid gone. One root, three claims.
        def _sweep_three():
            with tempfile.TemporaryDirectory() as t:
                live = subprocess.Popen(["sleep", "30"], start_new_session=True)
                dead = subprocess.Popen(["true"])
                dead.wait()
                try:
                    for d, body in (("a", {"pid": live.pid, "token": "tk", "stamp": process_stamp(live.pid)}),
                                    ("b", "not json"), ("c", {"pid": dead.pid, "token": "tk", "stamp": "st"})):
                        (pathlib.Path(t) / d).mkdir()
                        (pathlib.Path(t) / d / "claim-1").write_text(body if isinstance(body, str)
                                                                    else json.dumps(body) + "\n")
                    got = sweep_claims(t)
                    live.wait(5)
                    gone_root = sweep_claims(pathlib.Path(t) / "removed")     # #888 r1: a root already gone is no claim
                    return [(r[0] == live.pid, r[1], r[2]) if i == 0 else (r[1], r[2] if r[1] != "unreadable"
                                                                         else "why") for i, r in enumerate(got)] + [gone_root]
                finally:
                    with contextlib.suppress(Exception):
                        live.kill()
                        live.wait(5)
        case("#863 r1 H1 sweep_claims ends a killed shard's live server, reports a malformed claim, and finds a dead one gone",
             lambda: _equal_or_say(_sweep_three(), [(True, "alive", "gone"), ("unreadable", "why"), ("gone", "gone"), []]))

        # ── backlog #863: observe reads ONE server — this process with its own stamp is "alive", the same pid under
        # another stamp is "gone" (a reused pid), and a freed pid is "gone". Three distinct servers, one call each.
        def _observe_three():
            me = os.getpid()
            freed = subprocess.Popen(["true"])
            freed.wait()
            mine = Server(me, "tk", process_stamp(me), "/r", 1)
            other = Server(me, "tk", "not-a-stamp", "/r", 1)
            dead = Server(freed.pid, "tk", "st", "/r", 1)
            return bool(mine.stamp), observe(mine), observe(other), observe(dead)
        case("#863 observe: this process with its own stamp is alive; another stamp on that pid, or a freed pid, is gone",
             lambda: _equal_or_say(_observe_three(), (True, "alive", "gone", "gone")))

        # ── backlog #861 r1 (R1-1): OUR server, descheduled past ONE whoami try, is still ours. SIGSTOP stands in for a
        # starved runner. ONE thread stops it, then resumes it 2.5 s on (a try is 1.5 s), with nothing between that can
        # raise, so the resume always runs; the case joins that thread on every path, then stops the server by its
        # signed request. While it is stopped the process cannot exit, so its pid cannot be reused under the resume —
        # and no `finally` here signals a pid (#748 r1 XH1/CM1).
        def _stall(pid, seconds, stopped):
            os.kill(pid, signal.SIGSTOP)
            stopped.set()
            time.sleep(seconds)
            os.kill(pid, signal.SIGCONT)

        def _stalled_own_server():
            port = suite_port()
            with tempfile.TemporaryDirectory() as t, suite_servers() as start:     # backlog #863
                out = []
                rc1, _o1 = _start(start, port, t)
                pid = read_pid(pidfile_for(pathlib.Path(t), port))
                if not (rc1 == 0 and pid):
                    return ("start failed", rc1)
                for args in ((), ("--status",)):
                    stopped = threading.Event()
                    th = threading.Thread(target=_stall, args=(pid, 2.5, stopped), daemon=True)
                    th.start()
                    try:
                        if not stopped.wait(10):
                            return ("never stopped", args)
                        rc, o = _start(start, port, t) if not args else _cli(port, t, *args)
                    finally:
                        th.join(15)
                    out.append((rc, ("already serving" if not args else "yes (ours)") in o))
                return out
        case("#861 r1 (R1-1) OUR server stalled 2.5 s (SIGSTOP) past one 1.5 s whoami try is still ours — a second start "
             "'already serving' rc 0, and --status 'yes (ours)' rc 0",
             lambda: _equal_or_say(_stalled_own_server(), [(0, True), (0, True)]))

        # ── backlog #861 r1 (R1-1): the patience is spent only on SILENCE — a listener that never answers costs the
        # whole patience (2 s, 3 s), a quick non-JSON answer is final at once, and an answering explainer-serve's
        # answer comes back carrying the proof for the nonce it was ASKED with, at two nonces.
        # ⟳ backlog #878 r1 (CL1-M1): NO UPPER LIMIT on the clock. This asserted that the time taken ROUNDS to the
        # patience, so a 0.75 s pause of this process was a red. "Never more" is the tries each call made (what each was
        # allowed), and the clock is read only for "not less", which a pause cannot break. The quick answer is asked
        # for on a clock that stands still: a pause there would read as silence.
        def _patience_spent():
            lns = [_Listener(), _Listener(), _Listener(b"<html>not json"),
                   _Listener(_ans(os.getpid(), "/p/861", 9861, "tok-861"))]
            out = []
            try:
                for ln, nonce, patience, clock in ((lns[0], _N, 2.0, time.monotonic), (lns[1], _N2, 3.0, time.monotonic),
                                                   (lns[2], _N, 4.0, lambda: 0.0)):
                    allowed = []

                    def ask(_host, port, per, n):
                        allowed.append(per)
                        return listener_identity(HOST, port, per, n)
                    began = time.monotonic()
                    got = patient_identity(HOST, ln.port, nonce, patience, ask=ask, clock=clock)
                    out.append((got, allowed, ln is lns[2] or time.monotonic() - began >= 0.9 * patience))
                out.append([patient_identity(HOST, lns[3].port, n) == _prove(_ans(os.getpid(), "/p/861", 9861,
                                                                                    "tok-861"), n)
                            for n in (_N, _N2)])
            finally:
                for ln in lns:
                    ln.close()
            return out
        case("#861 r1 (R1-1) patient_identity: a silent listener is None after the WHOLE patience (2 s, 3 s) and the tries "
             "it holds, a non-JSON answer is None after one",
             lambda: _equal_or_say(_patience_spent(), [(None, [1.5, 0.5], True), (None, [1.5, 1.5], True),
                                                       (None, [1.5], True), [True, True]]))

        # ── backlog #914: a pause of the WHOLE machine costs one try, not the patience. The clock is a model: each
        # try moves it by what that try "took", so a 60 s pause needs no waiting.
        def _paused(patience, took):
            """patient_identity over a listener whose i-th try takes `took[i]` s (None: silent for what it was allowed)
            and which answers only after them all: (the answer, what each try was allowed)."""
            now, allowed = [100.0], []

            def ask(_host, _port, per, nonce):
                allowed.append(per)
                if len(allowed) > len(took):
                    return {"answered": nonce}
                spent = took[len(allowed) - 1]
                now[0] += per if spent is None else spent
                return None
            return patient_identity(HOST, 9914, _N, patience, ask=ask, clock=lambda: now[0]), allowed
        case("#914 patient_identity: a pause longer than the whole patience, inside one try, costs that ONE try — the "
             "server is asked again and its answer returned (5 s paused 6 s; 2 s paused 60 s)",
             lambda: _equal_or_say([_paused(None, [6.0]), _paused(2.0, [60.0])],
                                   [({"answered": _N}, [1.5, 1.5]), ({"answered": _N}, [1.5, 0.5])]))
        case("#914 patient_identity: a listener that never answers is still None after the tries its patience holds, "
             "paused in every one of them or in none",
             lambda: _equal_or_say([_paused(None, [None] * 9), _paused(None, [6.0] * 9), _paused(2.0, [None] * 9)],
                                   [(None, [1.5, 1.5, 1.5, 0.5])] * 2 + [(None, [1.5, 0.5])]))
        case("#914 patient_identity: a QUICK failure is final — asked once, never again — as the first try and after a "
             "silent one",
             lambda: _equal_or_say([_paused(None, [0.0]), _paused(None, [None, 0.2])],
                                   [(None, [1.5]), (None, [1.5, 1.5])]))

        # ── backlog #748: the signed stop — single-use, bound to ONE server instance, and checked in constant time ──
        _T = "tok-748"

        def _signed(token, nonce, pid=4242, port=9001, root="/r"):
            return {"nonce": nonce, "mac": stop_mac(token, nonce, pid, port, root)}

        def _accepts(*payloads, token=_T, pid=4242, port=9001, root="/r"):
            used = set()
            return [accept_stop(pl, token, pid, port, root, used) for pl in payloads]
        case("#748 accept_stop: a request signed for THIS server is ok, and the same request again is 'replayed', "
             "at two nonces",
             lambda: (_accepts(_signed(_T, _N), _signed(_T, _N)), _accepts(_signed(_T, _N2), _signed(_T, _N2)))
             == (["ok", "replayed"],) * 2)
        case("#748 accept_stop: a MAC under another token, or for another pid, port or root, is 'bad'",
             lambda: _accepts(_signed("tok-other", _N), _signed(_T, _N, pid=4243), _signed(_T, _N, port=9002),
                              _signed(_T, _N, root="/r2")) == ["bad"] * 4)
        case("#748 accept_stop: a malformed nonce, a missing or non-string MAC, a non-dict body, or an EMPTY server "
             "token is 'bad' — never a raise",
             lambda: (_accepts({"nonce": "short", "mac": stop_mac(_T, "short", 4242, 9001, "/r")},
                               {"nonce": _N}, {"nonce": _N, "mac": 7}, {"nonce": _N, "mac": "é" * 64}, [_N], None),
                      _accepts(_signed("", _N), token="")) == (["bad"] * 6, ["bad"]))
        case("#748 each MAC changes with EVERY input — token, nonce, pid, port, root — and the three purposes (whoami, "
             "stop, stopping) never coincide",
             lambda: len({whoami_proof("t1", _N, 1, 9001, "/a"), whoami_proof("t2", _N, 1, 9001, "/a"),
                          whoami_proof("t1", _N2, 1, 9001, "/a"), whoami_proof("t1", _N, 2, 9001, "/a"),
                          whoami_proof("t1", _N, 1, 9002, "/a"), whoami_proof("t1", _N, 1, 9001, "/b"),
                          stop_mac("t1", _N, 1, 9001, "/a"), stop_ack("t1", _N, 1, 9001, "/a"),
                          stop_ack("t2", _N2, 2, 9002, "/b")}) == 9)
        case("#748 accept_stop, called directly: a fresh signed request is ok; one whose nonce is already in `used` is "
             "'replayed'",
             lambda: (accept_stop({"nonce": _N, "mac": stop_mac("t9", _N, 7, 9007, "/z")}, "t9", 7, 9007, "/z", set()),
                      accept_stop(_signed(_T, _N2), _T, 4242, 9001, "/r", {_N2})) == ("ok", "replayed"))
        case("#748 macs_equal compares with hmac.compare_digest, never `==`",
             lambda: (lambda tree: any(isinstance(n, ast.Attribute) and n.attr == "compare_digest" for n in ast.walk(tree))
                      and not any(isinstance(n, ast.Compare) and any(isinstance(o, (ast.Eq, ast.NotEq)) for o in n.ops)
                                  for n in ast.walk(tree)))(ast.parse(inspect.getsource(macs_equal))))

        def _post_stop(port, body, headers=None):
            import http.client as _hc
            c = _hc.HTTPConnection(HOST, port, timeout=5)
            try:
                raw = json.dumps(body).encode()
                c.request("POST", STOP, raw, {"Content-Type": "application/json", **(headers or {})})
                r = c.getresponse()
                return r.status, r.read()
            finally:
                c.close()

        def _replay_to_a_later_server():
            """Capture the request that stops server A, then replay it to server B — same root, same port."""
            port = suite_port()
            with tempfile.TemporaryDirectory() as t, suite_servers() as start:     # backlog #863: A and B both
                tr = pathlib.Path(t)
                rc_a, _o = _start(start, port, t)
                ia = read_identity(tr, port)
                captured = _signed(ia["token"], _N, ia["pid"], port, t)
                code_a, _b = _post_stop(port, captured)
                # A is over once its record is gone and its process has ended. The port cannot say so: it accepts nothing
                # after `serve_forever`, so a few polls fill its queue and the next reads as free while A still holds it.
                _wait_until(lambda: read_identity(tr, port) is None and not pid_alive(ia["pid"]))
                a_gone, a_record = not port_busy(HOST, port), read_identity(tr, port)
                rc_b, _o = _start(start, port, t)
                ib = read_identity(tr, port)
                code_b, _b = _post_stop(port, captured)
                foreign, _b = _post_stop(port, _signed(ib["token"], _N2, ib["pid"], port, t),
                                         {"Origin": "https://evil.example"})
                # Read after another answer, not after a sleep: `serve_forever` takes no request once told to end.
                b_up = port_busy(HOST, port) and read_identity(tr, port) == ib
                rc_stop, o_stop = _cli(port, t, "--stop")
                return (rc_a, code_a, a_gone, a_record, rc_b, ib["token"] != ia["token"], code_b, b_up, foreign,
                        rc_stop, f"stopped pid {ib['pid']}" in o_stop, port_busy(HOST, port))
        case("#748 a captured signed stop stops ITS server (which removes its own record), and REPLAYED to a later "
             "server on the same root and port is refused 403 and that server keeps running; a cross-site POST is "
             "refused; --stop then stops it",
             lambda: _replay_to_a_later_server()
             == (0, 200, True, None, 0, True, 403, True, 403, 0, True, False))

        def _started_by(call):
            """Run `call`, then wait for every thread it started to end. The Handler starts the shutdown in a thread of
            its own, so once those have ended, "no shutdown was recorded" means none was asked for (backlog #906)."""
            before = set(threading.enumerate())
            try:
                return call()
            finally:
                for th in set(threading.enumerate()) - before:
                    th.join(15)

        def _stop_drive(payload, token):
            """POST /__stop through a Handler in-process, with `server.shutdown` recorded instead of run."""
            real_t = globals()["SERVE_TOKEN"]
            globals()["SERVE_TOKEN"] = token
            got, shut = {}, []
            try:
                h = object.__new__(Handler)
                raw = json.dumps(payload).encode()
                h.path, h.rfile = STOP, io.BytesIO(raw)
                h.headers = {"Host": f"127.0.0.1:{PORT}", "Content-Length": str(len(raw))}
                h.server = type("S", (), {"shutdown": lambda self_: shut.append(1)})()
                h._send = lambda code, body, ctype: got.update(code=code, body=body)
                _started_by(h.do_POST)
            finally:
                globals()["SERVE_TOKEN"] = real_t
            body = got.get("body", b"")
            ack = json.loads(body).get("ack") if got.get("code") == 200 else None
            want = stop_ack(token, payload.get("nonce", ""), os.getpid(), PORT, str(ROOT)) if token else None
            return got.get("code"), bool(shut), ack == want and ack is not None, token.encode() in body
        case("#748 the Handler shuts its server down ONLY on a request signed with its token, and its ack proves it "
             "without carrying it, at two tokens",
             lambda: [(_stop_drive(_signed(tok, n, os.getpid(), PORT, str(ROOT)), tok),
                       _stop_drive(_signed("not-" + tok, m, os.getpid(), PORT, str(ROOT)), tok))
                      for tok in ("tok-h1", "tok-h2") for n, m in [(fresh_nonce(), fresh_nonce())]]
             == [((200, True, True, False), (403, False, False, False))] * 2)

        # ── #748 r1 XM1/CL3: an ACCEPTED stop is a COMMITTED shutdown, and a lost ack is not "not ours" ──────────
        def _stop_ack_lost(tok):
            """The asker hangs up before the ack is written: the Handler's `_send` raises. The nonce is spent, so the
            shutdown must start anyway, or the server runs on and refuses the replay."""
            real_t = globals()["SERVE_TOKEN"]
            globals()["SERVE_TOKEN"] = tok
            shut = []
            try:
                h = object.__new__(Handler)
                raw = json.dumps(_signed(tok, fresh_nonce(), os.getpid(), PORT, str(ROOT))).encode()
                h.path, h.rfile = STOP, io.BytesIO(raw)
                h.headers = {"Host": f"127.0.0.1:{PORT}", "Content-Length": str(len(raw))}
                h.server = type("S", (), {"shutdown": lambda self_: shut.append(1)})()

                def _gone(*_a):
                    raise BrokenPipeError("the asker hung up")
                h._send = _gone
                try:
                    _started_by(h.do_POST)
                    raised = False
                except BrokenPipeError:
                    raised = True
            finally:
                globals()["SERVE_TOKEN"] = real_t
            return raised, bool(shut)
        case("#748 r1 XM1: a valid stop whose ack cannot be written (the asker hung up) STILL shuts the server down — "
             "the spent nonce means the shutdown is committed — at two tokens",
             lambda: [_stop_ack_lost(tok) for tok in ("tok-l1", "tok-l2")] == [(True, True)] * 2)

        def _ask_stop_of(reply):
            """`request_stop` against a one-shot listener that reads the request and then sends `reply` (None: close
            without a word)."""
            ls = socket.socket()
            ls.bind((HOST, 0))
            ls.listen(1)
            port = ls.getsockname()[1]

            def _serve():
                try:
                    c, _a = ls.accept()
                    with c:
                        c.settimeout(2)
                        c.recv(65536)
                        if reply is not None:
                            c.sendall(reply)
                except OSError:
                    pass
            th = threading.Thread(target=_serve, daemon=True)
            th.start()
            try:
                return request_stop(HOST, port, {"pid": 4242, "token": "tk"}, pathlib.Path("/r"), timeout=2.0)
            finally:
                th.join(3)
                ls.close()
        case("#748 r1 CL3: request_stop tells a LOST answer (closed without a word) from a REFUSAL (403, 409) — only "
             "the second reads as not ours",
             lambda: (_ask_stop_of(None), _ask_stop_of(b"HTTP/1.0 403 Forbidden\r\nContent-Length: 0\r\n\r\n"),
                      _ask_stop_of(b"HTTP/1.0 409 Conflict\r\nContent-Length: 0\r\n\r\n"))
             == ("no answer", "refused", "refused"))

        # ── #748 fixture variation: request_stop signs for the ident, root and port it is GIVEN, and keeps its deadline
        def _ask_signed(ident, root):
            """`request_stop` against a one-shot listener that acks AS one server (pid 5151, token 'tk-S', root /srv/a,
            its own port) for the nonce it was sent: the ack verifies only when request_stop signed for that server."""
            ls = socket.socket()
            ls.bind((HOST, 0))
            ls.listen(1)

            def _serve():
                try:
                    c, _a = ls.accept()
                    with c:
                        c.settimeout(2)
                        buf = b""
                        while not buf.partition(b"\r\n\r\n")[2].endswith(b"}"):
                            chunk = c.recv(65536)
                            if not chunk:
                                return
                            buf += chunk
                        nonce = json.loads(buf.partition(b"\r\n\r\n")[2])["nonce"]
                        body = json.dumps({"ack": stop_ack("tk-S", nonce, 5151, ls.getsockname()[1], "/srv/a")}).encode()
                        c.sendall(b"HTTP/1.0 200 OK\r\nContent-Type: application/json\r\nContent-Length: "
                                  + str(len(body)).encode() + b"\r\n\r\n" + body)
                except (OSError, ValueError, KeyError):
                    pass
            th = threading.Thread(target=_serve, daemon=True)
            th.start()
            try:
                return request_stop(HOST, ls.getsockname()[1], ident, root, timeout=1.0)
            finally:
                th.join(3)
                ls.close()
        # ⟳ Phase 6 (2026-12-03, `stop-handshake`): this listener is a FORGER — it acks as tk-S/5151//srv/a whatever it
        # was asked, and NEVER checks the request's MAC. That is its job, not a gap: it is the only witness that the
        # asker rejects an ack it did not expect. MEASURED: with the listener made to check the request (r3 L1's
        # proposed fix), "any 200 carrying an ack string is acked" passed every handshake unit case. What the asker
        # SIGNS is the next case's (`_both_ends`), which this one cannot see (r3 L1: signing for pid 0 passed it).
        case("#748 request_stop is acked only when the ACK verifies for the server it asked — its token, pid and root — "
             "and an ack forged as another server, wrong in one field of the three, reads as refused",
             lambda: [_ask_signed({"pid": 5151, "token": "tk-S"}, pathlib.Path("/srv/a")),
                      _ask_signed({"pid": 5151, "token": "tk-T"}, pathlib.Path("/srv/a")),
                      _ask_signed({"pid": 6262, "token": "tk-S"}, pathlib.Path("/srv/a")),
                      _ask_signed({"pid": 5151, "token": "tk-S"}, pathlib.Path("/srv/b"))]
             == ["acked", "refused", "refused", "refused"])

        # ── #748 Phase 6: BOTH ends real. Every case above gives ONE end a hand-written peer (`_signed` for the
        # Handler, a listener for `request_stop`), and a hand-written peer is a second implementation of the other
        # half: of the four call sites that pass (token, pid, port, root) — asker signs, server checks, server acks,
        # asker checks — the asker's SIGNING had no witness short of a forked server. Here nothing is hand-written:
        # `request_stop` asks a real `Handler` on a real in-process server. ⚠ BOUND, stated: both ends share
        # `stop_mac`/`stop_ack`, so a drift the two ends make TOGETHER passes here (measured: server acks AND asker
        # checks for pid 0) — the forger above and `_stop_drive`'s independent literals own that. Keep all three.
        def _both_ends(tok, served, **wrong):
            """`request_stop` against a real `Handler` holding token `tok` for root `served`. `wrong` replaces ONE
            field: what the asker signs for (`token`, `pid`, `root`), or the port the server believes it serves
            (`port`, an offset). Returns what the asker concluded and whether `serve_forever` ended."""
            real = {k: globals()[k] for k in ("SERVE_TOKEN", "PORT", "ROOT")}
            httpd = http.server.ThreadingHTTPServer((HOST, 0), Handler)
            port = httpd.server_address[1]
            th = threading.Thread(target=lambda: httpd.serve_forever(poll_interval=0.01), daemon=True)
            globals().update(SERVE_TOKEN=tok, PORT=port + wrong.get("port", 0), ROOT=pathlib.Path(served))
            try:
                th.start()
                ident = {"pid": wrong.get("pid", os.getpid()), "token": wrong.get("token", tok)}
                with contextlib.redirect_stderr(io.StringIO()):      # the Handler logs each request to stderr
                    said = request_stop(HOST, port, ident, pathlib.Path(wrong.get("root", served)), timeout=2.0)
                    th.join(3.0 if said == "acked" else 0.1)
                return said, not th.is_alive()
            finally:
                if th.is_alive():
                    httpd.shutdown()
                httpd.server_close()
                globals().update(real)
        case("#748 BOTH ends real — request_stop against a real Handler: it is acked and the server stops ONLY when "
             "the asker signed for that server's token, pid, port and root; one wrong field of the four is refused "
             "and the server serves on, at two servers",
             lambda: [(_both_ends(tok, srv), _both_ends(tok, srv, token="not-" + tok),
                       _both_ends(tok, srv, pid=os.getpid() + 1), _both_ends(tok, srv, port=1),
                       _both_ends(tok, srv, root=srv + "-other"))
                      for tok, srv in (("tok-b1", "/srv/b1"), ("tok-b2", "/srv/b2"))]
             == [(("acked", True),) + (("refused", False),) * 4] * 2)

        def _ask_silent(timeout):
            """`request_stop` against a listener that reads the request and never answers: what it said; that it came
            back while the listener still held the line; that it waited; and that no wait of its was allowed more than
            the `timeout` it was given; and how many connections it made, since each may cost the whole `timeout`.
            ⟳ backlog #928: no UPPER limit on the clock, which a pause would break. So a bare sleep added after the
            exchange is NOT seen here."""
            ls = socket.socket()
            ls.bind((HOST, 0))
            ls.listen(1)
            done, let_go = threading.Event(), threading.Event()

            def _hold():
                try:
                    c, _a = ls.accept()
                    with c:
                        if not done.wait(20):
                            let_go.set()
                except OSError:
                    pass
            th = threading.Thread(target=_hold, daemon=True)
            th.start()
            allowed, connections = [], []

            real = globals()["socket"]
            t0 = time.monotonic()
            try:
                globals()["socket"] = _told_socket(allowed, connections)
                said = request_stop(HOST, ls.getsockname()[1], {"pid": 5151, "token": "tk-S"}, pathlib.Path("/srv/a"),
                                    timeout=timeout)
                return (said, not let_go.is_set(), time.monotonic() - t0 >= timeout * 0.9,
                        _within(allowed, timeout),
                        len(connections))
            finally:
                globals()["socket"] = real
                done.set()
                th.join(3)
                ls.close()
        case("#748 request_stop keeps the deadline it is given: a silent listener is 'no answer' within it, at two "
             "deadlines",
             lambda: [_ask_silent(0.2), _ask_silent(0.4)] == [("no answer", True, True, True, 1)] * 2)

        # ── #748 r1 XM2: a record the stopped server cannot remove is REPORTED, never suppressed ─────────────────
        def _unremovable(tok):
            with tempfile.TemporaryDirectory() as t:
                tr = pathlib.Path(t) / "rec"
                tr.mkdir()
                write_identity(tr, 9001, 4242, tok)
                os.chmod(tr, 0o500)                 # the records can be read, not removed
                try:
                    said = forget_own(tr, 9001, 4242, tok)
                    import io as _io, contextlib as _ctx
                    buf = _io.StringIO()
                    with _ctx.redirect_stdout(buf):
                        code = finish_stopped(tr, 9001, 4242, tok)
                    kept = read_identity(tr, 9001) is not None
                finally:
                    os.chmod(tr, 0o700)
                ok_said = forget_own(tr, 9001, 4242, tok)          # removable now: nothing to report, records gone
                return (isinstance(said, str) and str(tr) in said, code, buf.getvalue().startswith("FAIL"), kept,
                        ok_said, read_identity(tr, 9001))
        case("#748 r1 XM2: a stopped server whose record cannot be removed SAYS so (forget_own's reason; the child "
             "exits 1 with a FAIL line), and a removable one says nothing and leaves none, at two tokens",
             lambda: [_unremovable(tok) for tok in ("tok-r1", "tok-r2")] == [(True, 1, True, True, None, None)] * 2)

        # ── #748 fixture variation: forget_own removes ONLY this start's record, and finish_stopped forwards all four ──
        def _forget_scoped():
            """One record (root a, port 9101, pid 5151, token 'tok-S'); each forget_own call differs from it in ONE
            argument, so a forget_own that ignored that argument would remove what it must keep. Then finish_stopped,
            at its own four values, on a removable record: 0, `stopped`, and both files gone."""
            import io as _io, contextlib as _ctx
            with tempfile.TemporaryDirectory() as t:
                a, b = pathlib.Path(t) / "a", pathlib.Path(t) / "b"
                a.mkdir()
                b.mkdir()
                write_identity(a, 9101, 5151, "tok-S")

                def files(r=a, p=9101):
                    return tokenfile_for(r, p).exists(), pidfile_for(r, p).exists()
                seen = [(forget_own(b, 9101, 5151, "tok-S"), files()),     # another root
                        (forget_own(a, 9102, 5151, "tok-S"), files()),     # another port
                        (forget_own(a, 9101, 5151, "tok-T"), files()),     # another start's token
                        (forget_own(a, 9101, 6262, "tok-S"), files())]     # this token, another pid: pidfile stays
                write_identity(b, 9103, 7373, "tok-F")
                buf = _io.StringIO()
                with _ctx.redirect_stdout(buf):
                    code = finish_stopped(b, 9103, 7373, "tok-F")
                seen.append((code, buf.getvalue().startswith("stopped on"), files(b, 9103)))
                return seen
        case("#748 forget_own removes a record only at THIS start's root, port and token, and the pidfile only at its "
             "pid; finish_stopped forwards all four and leaves none",
             lambda: _forget_scoped() == [(None, (True, True)), (None, (True, True)), (None, (True, True)),
                                          (None, (False, True)), (0, True, (False, False))])

        # ── #748 r1 XH1/CM1: no cleanup signals a pid it cannot prove is still the process it started ───────────
        # A `finally` block is cleanup. A bare pid saved before a stop (or read from an exited CLI's output) may be
        # ANOTHER process by the time it runs, so `os.kill`/`os.killpg` never appear there; cleanup ends a server
        # through its signed `/__stop` (`stop_by_record`) or a handle it owns (a Popen's `.kill()`). Backlog #863:
        # a server whose signed stop did not end it is ended by `end_group`, which signals only directly after an
        # observation that the pid's stamp, taken by its parent at the fork, still names that process.
        def _finally_signals(src):
            hits = []
            for n in ast.walk(ast.parse(src)):
                if isinstance(n, ast.Try):
                    for c in (c for b in n.finalbody for c in ast.walk(b)):
                        if (isinstance(c, ast.Call) and isinstance(c.func, ast.Attribute)
                                and isinstance(c.func.value, ast.Name) and c.func.value.id == "os"
                                and c.func.attr in ("kill", "killpg")):
                            hits.append(c.lineno)
            return hits
        case("#748 r1 XH1/CM1: no `finally` cleanup in this file signals a bare pid (os.kill/os.killpg) — and the "
             "detector finds one in a planted cleanup, at two shapes",
             lambda: (_finally_signals(SCRIPT_FILE.read_text()),
                      len(_finally_signals("import os\ntry:\n    pass\nfinally:\n    os.kill(1, 9)\n")),
                      len(_finally_signals("import os\ntry:\n    pass\nfinally:\n    if 1:\n        os.killpg(1, 9)\n")))
             == ([], 1, 1))

        # ── backlog #906: no new case races the clock ───────────────────────────────────────────────────────────
        # A paused machine turns a time a case MEASURES red, and a fixed wait for "it would have happened by now"
        # green. So `_wait_until`, a handshake, or a stand-in passed to the function; never one of these three.
        def _clock_races(src):
            """Every place in `src` that sleeps a fixed time outside a loop ("sleep"), reads a time gone by except to
            say it was at least so long ("elapsed"), or replaces a name of the `os`, `time` or `signal` that every
            thread shares ("swap"), as {(shape, the two innermost named functions, the text of it): how many}. Not a
            swap: a `_module_with` copy put in this file's globals, unless it stands in for a call of the shard's
            watchdog thread, and a value put back under the name it was saved from. ⚠ BOUND: a net for common mistakes,
            not a proof; it does not see, among others, any sleep in a loop (a long delay in short turns too, in
            production code as well), `import time as t`, `sleep = time.sleep`, `ev = threading.Event(); ev.wait(2)`, a
            clock read on another line than its subtraction or compared with `t0 + 2`, `not (... >= 2)`, a
            `globals().update` of a dict, `vars()`, `setattr`, a `time` copy whose clock is a stand-in, a child's code
            held in a string, or a value put back under a name that ANOTHER function saved."""
            shared, watchdog, hits = ("os", "time", "signal"), ("sleep", "getppid", "pthread_kill", "_exit"), []
            saved = {}                          # the text that names a saved value, to the module it was read from

            def called(n, *names):
                return isinstance(n, ast.Call) and ast.unparse(n.func) in names

            def fair(v, module):
                return saved.get(ast.unparse(v)) == module or (
                    called(v, "_module_with") and not any(k.arg in watchdog for k in v.keywords))

            def pairs(t, v):
                """Each single target of an assignment with the value it gets: `a, b = x` is a = x[0], b = x[1]."""
                if not isinstance(t, (ast.Tuple, ast.List)):
                    return [(t, v)]
                return [p for i, e in enumerate(t.elts) for p in pairs(e, v.elts[i] if isinstance(v, ast.Tuple)
                        and len(v.elts) == len(t.elts) else ast.parse(f"({ast.unparse(v)})[{i}]", mode="eval").body)]

            def walk(n, fn, loop, least):
                def hit(shape, what):
                    hits.append((shape, ".".join(fn[-2:]), ast.unparse(what)))
                if isinstance(n, (ast.FunctionDef, ast.Lambda)):
                    fn, loop = fn + ([n.name] if isinstance(n, ast.FunctionDef) else []), False
                loop = loop or isinstance(n, (ast.While, ast.For))
                if isinstance(n, ast.Compare) and isinstance(n.ops[0], (ast.GtE, ast.Gt)):
                    least = n.left
                if called(n, "time.sleep") and not loop or called(n, "threading.Event().wait") and (n.args or n.keywords) and not loop or (
                        isinstance(n, ast.ImportFrom) and n.module == "time"):
                    hit("sleep", n)
                if (isinstance(n, ast.BinOp) and isinstance(n.op, ast.Sub) and n is not least
                        and called(n.left, "time.monotonic", "time.time", "time.perf_counter")):
                    hit("elapsed", n)
                for t, v in (p for t in n.targets for p in pairs(t, n.value)) if isinstance(n, ast.Assign) else ():
                    said, of = ast.unparse(t), [m for m in shared if ast.unparse(t) == f"globals()['{m}']"]
                    if isinstance(t, ast.Attribute) and said.split(".")[0] in shared or of and not fair(v, of[0]):
                        hit("swap", t)
                    for i, e in enumerate(v.elts) if isinstance(v, ast.Tuple) else [(None, v)]:
                        saved[said if i is None else f"{said}[{i}]"] = next(
                            (m for m in shared if ast.unparse(e) == f"globals()['{m}']"), None)
                if called(n, "globals().update"):
                    for k in n.keywords:
                        if k.arg in shared and not fair(k.value, k.arg):
                            hit("swap", k.value)
                if called(n, "mock.patch", "patch", "mock.patch.object", "patch.object") and n.args and (
                        ast.unparse(n.args[0]).strip("'").split(".")[0] in shared):
                    hit("swap", n)
                for c in ast.iter_child_nodes(n):
                    walk(c, fn, loop, least)
            walk(ast.parse(src), [], False, None)
            return {h: hits.count(h) for h in hits}
        _RACES_ALLOWED = {
            # The shard's watchdog itself: the grace it gives a stopped shard.
            ("sleep", "_shard_watchdog.watch", "time.sleep(SHARD_WATCHDOG_GRACE)"): 1,
            # 50 ms between two file times, so the kernel's coarse clock tells them apart.
            ("sleep", "_timeout_marks.runner", "time.sleep(0.05)"): 1,
            # The wait `after_fork` asked for, counted.
            ("sleep", "_after_fork_dead_child.nap", "time.sleep(seconds)"): 1,
            # The defect the case plants: a write that comes late; a server stopped for longer than one try.
            ("sleep", "_launch_raises_after_fork.late_write", "time.sleep(1.0)"): 1,
            ("sleep", "_self_test_body._stall", "time.sleep(seconds)"): 1,
            # A page load that waits on something nobody named beforehand: 1 s, far from a poke's milliseconds.
            ("elapsed", "_serve_copy_cases._poked", "time.monotonic() - t0"): 1,
            # The renderer must read no environment whichever module it asks, so the shared `os` is the one to forbid.
            ("swap", "_self_test_body._renders_without_the_world", "os.environ"): 2,
            ("swap", "_self_test_body._drive_src", "os.environ"): 2,
        }
        case("backlog #906: no case of this file sleeps a fixed time, measures one, or swaps a shared `time`/`os`/`signal`, "
             "but the ones listed with their reason",
             lambda: _equal_or_say(_clock_races(SCRIPT_FILE.read_text()), _RACES_ALLOWED))
        case("backlog #906: the detector finds each shape planted, at two spellings, and leaves its fair neighbour alone",
             lambda: _equal_or_say([[(k[0], n) for k, n in _clock_races("def f():\n    " + body).items()] for body in (
                 "time.sleep(0.2)", "while busy(): start(lambda: time.sleep(1))", "threading.Event().wait(2)",
                 "threading.Event().wait(timeout=2)",
                 "from time import sleep", "return time.monotonic() - t0 < 2", "took = time.time() - t0",
                 "assert time.perf_counter() - t0 < 2", "os.kill = fake", "os.kill, saved = fake, os.kill",
                 "globals()['time'] = fake", "globals().update(signal=fake)", "globals()['os'] = fakes[0]",
                 "globals()['os'] = _module_with(os, getppid=fake)", "real = globals()['time']; globals()['os'] = real",
                 "real = 1, globals()['os']; globals().update(os=real[0])", "mock.patch('os.kill', fake)",
                 "patch.object(time, 'sleep')")],
                 [[("sleep", 1)]] * 5 + [[("elapsed", 1)]] * 3 + [[("swap", 1)]] * 10)
             and _equal_or_say([_clock_races("def f():\n    " + body) for body in (
                 "while busy(): time.sleep(0.2)", "return time.monotonic() - t0 >= 2", "threading.Event().wait()",
                 "globals()['os'] = _module_with(os, kill=fake)", "real = globals()['time']; globals()['time'] = real",
                 "real = 1, globals()['os']; globals().update(os=real[1])",
                 "real = 1, globals()['os']; globals()['PORT'], globals()['os'] = real")], [{}] * 7))

        # ── r2 Y3: a record write that FAILS leaves no running, unmanageable child ──────────────────────────────
        # Reproduced on 1745c1b9: the parent raised on the write (a traceback, no FAIL line) while its forked child
        # bound the port and kept serving with no usable record.
        def _record_write_fails(which):
            port = suite_port()
            with tempfile.TemporaryDirectory() as t:
                tr = pathlib.Path(t)
                (tokenfile_for if which == "token" else pidfile_for)(tr, port).mkdir()
                # #748 r1 XH1/CM1: the pid `after_fork` names is NEVER signalled — it has reaped it, so that pid alive
                # now can only be ANOTHER process; a surviving child is the case's red `gone`. Backlog #863: what
                # `suite_servers()` ends is only the server a start CLAIMED (r2 G1); this one's claim is dropped on reaping.
                with suite_servers() as start:
                    rc, out = _start(start, port, t)     # it has reaped the child by its return
                    m = re.search(r"forked pid (\d+)", out)
                    gone = m is not None and not pid_alive(int(m.group(1)))
                    return rc, out.startswith("FAIL"), gone, port_busy(HOST, port), \
                        tokenfile_for(tr, port).is_file(), read_identity(tr, port), str(tr / SERVE_LOG) in out
        case("#631 r2 Y3 a record write that FAILS is rc 1 FAIL with no child left running and no record, and the FAIL line names .serve.log (r3 Z3), token or pidfile path",
             lambda: (_record_write_fails("token"), _record_write_fails("pid"))
             == ((1, True, True, False, False, None, True),) * 2)

        # ── r2 Y4: two concurrent starts on one port — exactly one server runs, and its records are ITS ─────────
        # ⚠ r3 Z4: this assertion is ORDER-INDEPENDENT by design. Whether the two starts race (one "serving" rc 0,
        # one FAIL rc 1) or run one after the other (one "serving", one "already serving", both rc 0), the outcome
        # asserted is the same: one server, its records match its `/__whoami`, status and stop manage it. Under load
        # the starts can serialise (measured 1 in 8, r3), and that run still proves the invariant. The LOSING-start
        # rule itself is carried deterministically by the r2 Y4 "a LOSING start writes no record" case above.
        def _concurrent_starts():
            port = suite_port()
            with tempfile.TemporaryDirectory() as t:
                tr = pathlib.Path(t)
                res = []
                with suite_servers() as start:     # backlog #863: whichever start won, it is stopped
                    ths = [threading.Thread(target=lambda: res.append(_start(start, port, t))) for _ in range(2)]
                    for th in ths:
                        th.start()
                    for th in ths:
                        th.join(60)
                    holders = listening_pids(port) or set()
                    answer = listener_identity(HOST, port, 2.0, _N)
                    ident = read_identity(tr, port)
                    matches = (isinstance(answer, dict) and ident is not None and len(holders) == 1
                               and answer.get("pid") == ident["pid"] == min(holders)
                               and classify_listener(answer, ident, tr, port, _N) == "ours")
                    rc_st, _o = _cli(port, t, "--status")
                    rc_sp, _o = _cli(port, t, "--stop")
                    _wait_until(lambda: ident is None or not pid_alive(ident["pid"]))
                    return (sorted(r[0] for r in res)[0], matches, rc_st, rc_sp, port_busy(HOST, port))
        case("#631 r2 Y4 two concurrent starts on one port: one server, its records match its /__whoami, status and stop manage it, twice",
             lambda: (_concurrent_starts(), _concurrent_starts()) == ((0, True, 0, 0, False),) * 2)

        # ── r1 X6: one root on TWO ports — each is stopped through its own record, and the other survives ──
        def _two_ports_one_root():
            pa, pb = suite_port(), suite_port()
            with tempfile.TemporaryDirectory() as t:
                pids = []
                with suite_servers() as start:     # backlog #863: both ports' servers stopped on every exit
                    rca, _ = _start(start, pa, t)
                    rcb, _ = _start(start, pb, t)
                    pids = [read_pid(pidfile_for(pathlib.Path(t), p)) for p in (pa, pb)]
                    rc_sa, _ = _cli(pa, t, "--stop")
                    _wait_until(lambda: not pid_alive(pids[0]))
                    a_dead, b_alive = not pid_alive(pids[0]), pid_alive(pids[1])
                    rc_stb, _ = _cli(pb, t, "--status")
                    rc_sb, _ = _cli(pb, t, "--stop")
                    _wait_until(lambda: not pid_alive(pids[1]))
                    return rca, rcb, pids[0] != pids[1], rc_sa, a_dead, b_alive, rc_stb, rc_sb, pid_alive(pids[1])
        case("#631 r1 X6 one root on two ports: stop one, the other is still ours and stops through its own record",
             lambda: _two_ports_one_root() == (0, 0, True, 0, True, True, 0, 0, False))

        # ── r1 MEDIUM 5: the escaping `safe_href` credits `md_render` with ───────────────────
        # ⛔ `:335` writes down a DIVISION OF LABOUR — *"Quotes are escaped upstream in `md_render`,
        # which independently closes the attribute break-out"* — and MEASURED, both quote replaces
        # could be deleted at **149/149**. One half of a documented pair was hardened and cased;
        # the half being credited had no case in either direction.
        case("md_render escapes BOTH quote characters — the half safe_href credits it with",
             lambda: (lambda o: '"' not in o and "'" not in o)(md_render("a \" b ' c")))
        # ⛔ `source_shell` renders every `/src/` file and had NO cases. Its non-markdown arm
        # dropping `<`-escaping passed 149/149 — that is CONTENT injected raw into the viewer page
        # for every `.html`/`.js`/`.svg`/`.css` in the checkout, which the reach verdict's
        # path-oracle reasoning does not cover.
        case("source_shell escapes markup in a NON-markdown file",
             lambda: "<script>" not in source_shell("x.js", "<script>alert(1)</script>"))
        # ⛔⛔ A HOSTILE FILENAME, NOT A HOSTILE FILE — found 2026-09-16 by the Codex half. The file
        # CONTENTS were escaped and cased; the file NAME was interpolated raw into `<title>` and
        # `<header><b>`. MEASURED pre-fix on `evil<img src=x onerror=alert(1)>.md`: the payload
        # appears verbatim in both, and `safe_path` admits the name because the suffix is `.md` —
        # nothing in containment or the allow-list has any opinion about the characters in a name.
        # ⚠ NOT THEORETICAL: `/src/` reaches the whole checkout including `node_modules/` (`:214`),
        # and an archive can carry a file whose NAME is the payload.
        # ⚠ The payload is slash-free on purpose — a `/` would make it a path segment and the test
        # would be about `safe_path`, not about the renderer.
        _evil = "evil<img src=x onerror=alert(1)>.md"
        # ⛔⛔ THE OTHER text/html PRODUCER — this file has exactly two, and fixing one and not the
        # other is the defect this branch has now committed at four different depths. `index_html`
        # percent-encodes the HREF and left the LINK TEXT raw, which is why the line reads as though
        # it already handles a hostile name.
        _evilfile = "2026-09-16-brief-evil<img src=x onerror=alert(1)>.html"
        _ix = root / "index-esc"
        _ix.mkdir()
        (_ix / _evilfile).write_text("<p>x</p>")
        case("index_html escapes the filename in the LINK TEXT, not only the href",
             lambda: "<img src=x" not in index_html(_ix))
        case("…and still links to it correctly, percent-encoded",
             lambda: "%3Cimg" in index_html(_ix) or "%3cimg" in index_html(_ix))
        case("source_shell escapes the FILENAME, not just the file's contents",
             lambda: "<img src=x" not in source_shell(_evil, "harmless"))
        case("…and still shows the reader which file they are looking at",
             lambda: "evil&lt;img" in source_shell(_evil, "harmless"))
        case("…and still renders a .md file as markdown, not as a code block",
             lambda: "<h1" in source_shell("x.md", "# heading\n"))

        # ── r1 LOW 7: the `.html` fallback is not a second chance ────────────────────────────
        # ⛔ `:743` states the rule with a reason and `if False:` passed 149/149. Measured: a
        # request for `/secret.env` would get a second attempt with `.html` glued on.
        # ⚠ THE DECOYS ARE THE CASE. A first version asserted `resolve_page("/notes.md") is None`
        # and went red on CORRECT code, because a direct hit on a real servable file is exactly
        # what the resolver is FOR — it was testing the wrong half. The rule is about the `.html`
        # FALLBACK, so the `.html` twin must exist or the mutation has nothing to find.
        # ⚠ AND IN ITS OWN ROOT, NOT THE SHARED ONE — the first version wrote the decoys into
        # `root` and reddened a LATER case (`orders newest first`), because `explainers(root)`
        # lists what is there. `with_env`'s docstring already warns that a case leaking state
        # corrupts the cases after it; a case leaking FILES does the same thing.
        _l7 = root / "l7-fallback"
        _l7.mkdir()
        (_l7 / "notes.md.html").write_text("<p>decoy</p>")
        (_l7 / "secret.env.html").write_text("<p>decoy</p>")
        case("resolve_page does NOT glue .html onto a name that already had an extension",
             lambda: resolve_page("/notes.md", _l7) is None
                     and resolve_page("/secret.env", _l7) is None)
        # ⛔⛔ THE ENCODED TWIN — found 2026-09-16 by the Codex half, retroactively, after three
        # Claude rounds cased `/secret.env` and never `/secret%2eenv`. `safe_path` unquotes first,
        # so the raw spelling was the only place in this file still judging a path by its
        # pre-decoded form. MEASURED pre-fix: `/secret.env` -> None (rule holds), `/secret%2eenv`
        # -> `secret.env.html` (rule bypassed). ⭐ The case that existed was not wrong — it was
        # SINGLE-SPELLING, which is this project's *after fixing, SEARCH for the class* in the
        # shape a reviewer with a different habit sees and a mutation sweep does not.
        # ⚠ AND THE DOUBLE-ENCODED SPELLING, because the FIRST repair moved the bypass there rather
        # than closing it: `bare` was decoded once and then handed to `safe_path`, which decodes
        # again. Master refused `%252e` and the first fix SERVED it — an inversion, i.e. a
        # regression. A single-spelling case is what let that through, so the case is now the set.
        # ⚠ SPLIT IN TWO, because the two defects break DIFFERENT spellings and one case naming
        # both would let either entry borrow the other's kill. Dropping the `unquote` breaks the
        # single-encoded form; dropping the re-`quote` breaks the double-encoded one.
        # ⛔⛔ THE DECODED SPELLING IS THE AUTHORITATIVE ONE, AND THAT NEEDED A DECOY TO SAY SO.
        # The obvious case — `/secret%2eenv is None` — went GREEN with the `unquote` deleted, once
        # the re-`quote` was added: without decoding, the rule judges the RAW name (no dot, so it
        # tries the fallback) and `safe_path` then resolves that same raw name, so both sides agree
        # and the request simply misses. Internally consistent, and WRONG — percent-encoding means
        # the caller asked for `secret.env`, which HAD an extension. The two readings only diverge
        # observably when a file whose LITERAL name contains `%2e` exists: decoded-authoritative
        # refuses, raw-authoritative serves it.
        # ⚠ ITS OWN ROOT, because the decoy is only correct for THIS question. Putting it in `_l7`
        # made the double-encoded case below go red on correct code — and rightly: `%252e` decodes
        # once to `%2e`, so `/secret%252eenv` asks for the resource literally named `secret%2eenv`,
        # which has no extension, so the `.html` fallback legitimately finds the decoy. Two
        # questions, two worlds.
        _pct = root / "pct-decoy"
        _pct.mkdir()
        (_pct / "secret%2eenv.html").write_text("<p>decoy</p>")
        (_pct / "secret.env.html").write_text("<p>SECRET</p>")
        (_pct / "notes.md.html").write_text("<p>notes</p>")
        case("…and the SINGLE-encoded spelling of a dot gets the same refusal",
             lambda: all(resolve_page(u, _pct) is None
                         for u in ("/notes%2emd", "/secret%2eenv", "/notes%2Emd")))
        # ⛔ THE DOUBLE-ENCODED CASE ASSERTS *WHICH FILE*, NOT `None` — the first repair served
        # `secret.env.html` here, the dotted name the rule exists to protect. A decoy named
        # `secret%2eenv.html` is a legitimate answer for this spelling, so `is None` would be wrong;
        # what must never happen is reaching the DOTTED file.
        case("…and so does the DOUBLE-encoded spelling, which the first repair served",
             lambda: all(resolve_page(u, _l7) is None
                         for u in ("/secret%252eenv", "/notes%25252emd"))
                     and resolve_page("/secret%252eenv", _pct) != (_pct / "secret.env.html").resolve())
        case("…while the fallback still fires for an extensionless name",
             lambda: resolve_page("/notes.md.html", _l7) is not None)

        # ── r1 LOW 11: pid_alive's FALSY guard, not merely its None guard ────────────────────
        # ⛔ `if not pid:` -> `if pid is None:` passed 149/149. With a pidfile containing `0`,
        # `os.kill(0, 0)` SUCCEEDS, so `pid_alive(0)` becomes True and `stop()` then sends SIGTERM
        # to pid 0 — the whole process GROUP, including the caller's shell.
        case("pid_alive refuses 0 — SIGTERM to pid 0 is the whole process group",
             lambda: pid_alive(0) is False and pid_alive(None) is False)

        # ⛔ r1 M2 — THE REPORT FORMAT IS A CONTRACT AND NOTHING READ IT. `[FAIL] ` is the shape
        # `check-plan-code.parse_fail_names` parses; this file has no manifest yet (backlog #122),
        # so until it does, NOTHING in the repo notices a revert to `FAIL: ` — measured, 123/123.
        # The person who eventually writes that manifest would see "matched 0 red case(s)" and
        # have no way to learn why. One case, no manifest required.
        #
        # ⚠ TWO CONSTRUCTION HAZARDS, BOTH PAID FOR WHILE WRITING THIS, AND BOTH ARE THE SAME
        # SHAPE — a case about a token, written by putting the token in the file it searches:
        #   ① the first version asserted `'"  FAIL: {name}"' not in source` and went RED on
        #      correct code, because spelling the forbidden literal in the assertion added it to
        #      the source. The bad token is therefore ASSEMBLED at runtime, never written.
        #   ② the search is the RUNNER BLOCK, not the whole function: prose above legitimately
        #      discusses both spellings, so a whole-file search answers about the commentary.
        def _runner_src():
            return inspect.getsource(_self_test_body).split("\n        for name, fn in cases:", 1)[1]
        _BAD = "  " + "FAIL" + ": {name}"
        # ⛔ BOTH PRINTS, AND ASSERTING ONLY THE FIRST IS THE DEFECT THIS CASE ITSELF HAD. The
        # runner reports a failure from two places — the falsy-result branch and the `except` that
        # catches a raising case. MEASURED: mangling ONLY the `except` arm's prefix passed 142/142.
        # ⚠ THAT IS THE ARM THAT MATTERS MOST HERE: a mutation of the deliverable usually reddens
        # cases by making them RAISE, not by making them return False — most of this branch's own
        # mutations report through it. Guarding the easy arm and leaving the exercised one open is
        # this project's *fixing a premise is not covering the branch*, inside the guard for it.
        # ⚠ `== 2` rather than `>= 1`: a third legitimate report site is a change to a contract
        # `check-plan-code.parse_fail_names` reads, so it should arrive with a decision, not
        # silently satisfy a lower bound.
        case("the failure line is `[FAIL] ` at BOTH report sites — the shape check-plan-code parses",
             lambda: _runner_src().count('print(f"  [FAIL] ') == 2 and _BAD not in _runner_src())

        _serve_copy_cases(case)   # backlog #627
        _copy_guard_cases(case)   # plan Task 2, backlog #762
        _copy_mechanism_cases(case)   # plan Task 2, backlog #762: the moved code's mutation cases
        _registration_cases(case)   # plan Task 3, backlog #762: the registered runner's tables
        _transcript_cases(case)   # the transcript browser's routes and index link
        _since_cases(case)        # backlog #392: the goal tree's "changed since T" fetch
        _shard_cases(case)        # backlog #822: the suite's shards
        if shard is None:         # backlog #822 r1 (CL-H2): with shards, the PARENT runs these (`_run_partition_cases`)
            _shard_partition_cases(case)
        if shard is None:         # backlog #863: LAST. A shard reports `last_check` in its summary instead
            case(LEAK_CASE, _final_leak_case)

        registered = [n for n, _f in cases]
        # backlog #822: this shard's cases, in registration order, each carrying its registered INDEX (R2-CX-B1)
        selected = _shard_of(list(enumerate(cases)), shard)
        cases[:], at = [c for _j, c in selected], [j for j, _c in selected]
        for name, fn in cases:
            executed.append([at[len(executed)], name])     # R2-CX-B1: WHICH case ran, reported to `_run_shards`
            try:
                with case_ports():     # backlog #878 r1 X1-L2: its ports are released when it ends
                    result = fn()      # called EXACTLY once — a case may have side effects
                if result:
                    ok += 1
                    # `check-explain-waves.py` (`w3-mutations-grew`) reads these lines: a new mutation counts only
                    # when the case it names is printed as passed.
                    print(f"  ok     {name}")
                else:
                    # ⛔ `[FAIL] `, NOT `FAIL: ` — r3 M4, and the shape is a CONTRACT, not a style.
                    # `check-plan-code.parse_fail_names` reads a red case with
                    # `startswith("[FAIL] ")` then `[7:]`. MEASURED with that function: this file's
                    # old shape returned `[]` while `page_chrome`'s returned the case name — so
                    # every mutation of this file would have reported "matched 0 red case(s) —
                    # caught by something else", i.e. a kill nobody can see. That is why
                    # `explainer-serve.py` could never join `--mutate .`, in the same branch that
                    # paid `page_chrome`'s ratchet 11→13 citing exactly that invisibility.
                    print(f"  [FAIL] {name}")
            except Exception as exc:  # noqa: BLE001
                # `: got ... want ...`, the shape `check-plan-code.parse_fail_names` cuts at — a
                # ` — {exc}` suffix made a RAISING case's name unattributable (PR #668's sweep).
                import fixture_git      # backlog #798: `raised` breaks a `": got "` inside the message
                print(f"  [FAIL] {name}: got {fixture_git.raised(exc)!r} want no exception")

    import fixture_git      # the ONE rule for a suite's rc (explain wave 1, plan Task 8; spec §8 Q8-A)
    if shard is not None:   # backlog #822: a shard's counts go to `_run_shards`, which prints the suite's summary
        not_run = len(fixture_git.not_run_names())
        print(SHARD_SUMMARY + json.dumps({"shard": shard.partition("@")[0], "total": len(registered),
                                          "ran": len(cases), "passed": ok, "not_run": not_run,
                                          "names": registered, "executed": executed,
                                          "leak": last_check(_SUITE_SERVERS)}))     # backlog #863: LAST
        return fixture_git.suite_rc(ok, len(cases), not_run)
    not_run = fixture_git.report_not_run()
    print(f"self-test: {ok}/{len(cases)} passed")
    return fixture_git.suite_rc(ok, len(cases), not_run)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--stop", action="store_true")
    ap.add_argument("--status", action="store_true")
    ap.add_argument("--self-test", action="store_true")
    ap.add_argument(SHARD_FLAG, dest="suite_shard", metavar="I/K", help=argparse.SUPPRESS)
    a = ap.parse_args()
    if a.suite_shard is not None:     # backlog #822 r1 (R1-CX-B2): the internal shard flag, never with --self-test
        if a.self_test:
            print(f"FAIL: {SHARD_FLAG} is internal to --self-test, which runs the WHOLE suite; never both", file=sys.stderr)
            return 2
        return _self_test_shard(a.suite_shard)
    if a.self_test:
        return _self_test()
    if PORT_ERROR:
        print(f"FAIL: {PORT_ERROR}", file=sys.stderr)
        return 2
    if a.stop:
        return stop()
    if a.status:
        return status()
    return start()


if __name__ == "__main__":
    sys.exit(main())
