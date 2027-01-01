#!/usr/bin/env python3
"""Render `docs/backlog.md` as a browsable HTML page at a STABLE url.

    python3 scripts/gen-backlog-page.py          # → <EXPLAINER_SERVE_ROOT, else ~/explainers>/backlog-table.html
    python3 scripts/gen-backlog-page.py --print-out  # the path a run with no --out writes, and nothing else
    python3 scripts/gen-backlog-page.py --self-test  # 358 cases
    open http://127.0.0.1:7391/backlog-table     # after scripts/explainer-serve.py

WHY THIS EXISTS
---------------
`docs/backlog.md` is 55 rows of dense prose in a six-column markdown table, and the question people
actually ask of it — *"what is left, and what are these things?"* — is not answerable by reading it
top to bottom. Asked twice on 2026-08-21, the second time explicitly: *"list out remaining backlogs
with their descriptions so that I can understand what are they."*

A `/brief` page cannot hold this. A brief is a DATED SNAPSHOT of one moment that needs a decision;
the backlog is a STANDING CATALOG that outlives every brief. Folding one into the other means the
next brief either duplicates 41 rows or silently drops them, and `/latest` moves the moment another
brief is written. Hence a separate page at a fixed address that a bookmark can hold.

THE FILENAME IS THE URL CONTRACT
--------------------------------
Written to `backlog-table.html` in the page root — `EXPLAINER_SERVE_ROOT` when set, else `~/explainers`, the ONE rule
`brief-compose.py` → `served_root` holds (explain wave 2 Task 11) — no date prefix, deliberately. `explainer-serve.py`
serves `/backlog-table` from it and, because the name is undated, EXCLUDES it from `/latest`, so
regenerating this page never steals the bookmark that points at the newest brief. Regeneration also
lands in place, which means the server's live-reload poller refreshes any open tab by itself.

WHAT IS DERIVED AND WHAT IS WRITTEN BY HAND
-------------------------------------------
Everything except the page content in `docs/backlog-page.json` is parsed from `docs/backlog.md` in this
run — counts, statuses, sizes, the full text of every entry. Nothing is summarised from recall; this project
has measured what that costs (`docs/backlog.md` #49, and the five-row cost table where four rows were
unsupported). (Until explain wave 2 Task 10 that content was five literals in this script; `main` now reads
the data file once and hands it to `build`. An absent file is empty content, and `main` says so in one line.)

The data file's `groups` are the exception and are honest about it: a plain-English line per open item,
grouped by what the item IS rather than by how loud its severity marker is. Severity ordering actively hides
the most important fact in the list — that six of the high-severity items are ONE problem wearing
six numbers.

Their COMPLETENESS is not at stake, because the groups are not how an item reaches the reader — every
row gets its own card from the table regardless. Measured 2026-09-11 by deleting a group and
re-rendering: the member kept its card and the count did not move. That is what made backlog
#90's clause 0 possible — grouping is OPT-IN, an ungrouped open item is NORMAL rather than a
debt, and anything no group names is enumerated under "The rest, one line each".

⛔ THIS NO LONGER REFUSES, AND THAT REVERSES THE ORIGINAL TRADE (user's decision, 2026-09-09:
*"refusing refresh is not appropriate"*). The old contract said "a loud stop beats a quiet
omission". MEASURED: the stop was not loud. The grouping (then the `GROUPS` literal) named three
items that closed on 2026-09-01/04, the build raised, and — because NOTHING CALLS THIS GENERATOR — the page simply stayed at its
2026-09-04 12:38 state through 21 commits, looking exactly like a current one. A stale grouping now
costs a ⚠ line and an on-page notice; the view is always rebuilt.

A NOTE ON THE OPEN/CLOSED RULE
------------------------------
Not reimplemented here. `CELL_SPLIT` is imported from `scripts/check-docs.py` and the same test is
applied — Status cell, closed iff it contains a check mark — so this page and the marker ratchet
cannot disagree about what is open. ⟳ 2026-11-20 (agenda-row-state r1 C2): ONE narrowing, `status_closed` —
a ✅ that FOLLOWS an open marker (🔴🟠🟡🟢⏳) in the Status cell, under an Item cell not led by ✅, is a
finished HALF and the row is open. The marker ratchet would refuse such a row anyway when its Item cell leads
with a severity marker; the narrowing closes the case it cannot see (no Item marker at all). r3 (Phase 6, backlog-closed-rule): the
r2 clause that let a later `✅ FIXED` close the row was REVERTED — the cell is written newest-first, so only its
first mark is state. The two tables in the file have DIFFERENT column counts, so each
row is read against its own header rather than a fixed width; a positional read that assumed one
shape is exactly how #46 and #50 were once closed while both were open.
"""
from __future__ import annotations

from typing import BinaryIO, Callable, Iterable, Iterator, Sequence

import argparse
import contextlib
import functools
import html
import os
import inspect
import io
import json
import importlib.util
import pathlib
import re
import shutil
import subprocess
import datetime as _dt
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import page_chrome  # noqa: E402
import page_markup  # noqa: E402
import ask_answerer  # noqa: E402  (backlog #886: the regenerated mark)
import backlog_vocab as _BS  # noqa: E402  (backlog #471: the four values and the pending set, read at call time)
import tempfile

REPO = pathlib.Path(__file__).resolve().parent.parent
BACKLOG = REPO / "docs/backlog.md"
# explain wave 2 Task 12 (cut H): the starting backlog this script SHIPS with — beside the script, so a project that
# installed only the script's component still has it — and the rc of the refusal that points at it. A missing or
# table-less backlog is a project that has not started one, not a defect: rc 2, like every other "nothing to build
# from" refusal here, never the traceback it was.
TEMPLATE = pathlib.Path(__file__).with_name("backlog-template.md")
REFUSED_NO_BACKLOG = 2
PAGE_NAME = "backlog-table.html"
# backlog #475: the explain pages a row links back to. The directory of the tree this script RUNS in (on the normal
# path a fresh clone of origin/master, `regen-pages.py`), never the directory `--out` writes into.
EXPLAINERS = REPO / "docs/explainers"


@functools.cache
def _brief_compose():
    """`brief-compose.py`, loaded by path (its name has a hyphen) the first time the page root is asked for — never at
    import, so importing this module reads no environment and loads no composer."""
    spec = importlib.util.spec_from_file_location("brief_compose", REPO / "scripts/brief-compose.py")
    if spec is None or spec.loader is None:                       # pragma: no cover - unreachable
        raise RuntimeError("cannot load scripts/brief-compose.py — refusing to guess the page root")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def default_out(env=os.environ) -> pathlib.Path:
    """Where a run with no `--out` writes: `served_root(env) / "backlog-table.html"` (explain wave 2 Task 11, cut G).

    The page root is `brief-compose.py` → `served_root`'s, the ONE rule, read when `main` runs: `EXPLAINER_SERVE_ROOT`
    when set, else `~/explainers`. This adds NO second rule: a variable naming a file or a missing directory is
    refused by `served_root` (it raises `SystemExit` with its message, which `main` prints as rc 2), and its one
    exception — the variable naming this project's own `docs/explainers`, not yet made — is returned missing, and
    `main` makes it only after the page has built. Until Task 11 the path was `DEFAULT_OUT`, `Path.home()` resolved at
    import, so a set variable was ignored and the page went to `$HOME/explainers` (spec §4 finding 4)."""
    return _brief_compose().served_root(env) / PAGE_NAME


# explain wave 2, cut E: a card draws a row's `epic:` as plain marked text with this title, never as a link — the page
# does not read the node tree, so the name is shown as written and judged by the side that owns the node names.
EPIC_TITLE = "an epic, as written: this page does not check that it names a node of the features tree"
# The ONE CSS rule for the back-link element, added to <style> only when some card draws one: with no subject page
# the page is the page it was before backlog #475.
EXPLAINED_RULE = (f".{page_markup.EXPLAINED_CLASS}{{margin:.3rem 0 .1rem;font-family:var(--sans);"
                  f"font-size:.82rem;color:var(--ink-2)}}")


def _cell_split() -> re.Pattern[str]:
    """Borrow the row splitter from the ratchet that owns it, so there is ONE definition of where a
    table cell ends. `\\|` inside a cell is an escaped literal, not a column boundary, and three
    rows of the backlog contain one."""
    spec = importlib.util.spec_from_file_location("check_docs", REPO / "scripts/check-docs.py")
    if spec is None or spec.loader is None:                       # pragma: no cover - unreachable
        raise RuntimeError("cannot load scripts/check-docs.py — refusing to guess the split rule")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod.CELL_SPLIT


CELL_SPLIT = _cell_split()

SEVERITY = {"🔴": "crit", "🟠": "high", "🟡": "med", "🟢": "low", "✅": "done"}
SEV_NAME = {"crit": "critical", "high": "high", "med": "medium", "low": "low",
            "done": "closed", "none": "unmarked"}


# ⛔ THE INDEX'S WORDS ARE PINNED, IN TWO FILES THAT MUST AGREE — and r1's High is why. The first
# version of this claimed that keeping the index OUT of `GROUPS` was a mechanical barrier against
# the retired bin returning as framed prose. The reviewer refuted it by measurement: rewriting this
# dek into a catch-all framing claim left the suite at 164/164 and the guard at exit 0. What stopped
# it was review discipline wearing the word "mechanical".
#
# Now `check-group-claims.py` holds its own copy of both strings and REFUSES when they diverge, so
# changing them is a deliberate act touching two files.
#
# ⛔ THAT GUARDS THIS FIELD, NOT THE PAGE. r2 found the broader claim false too: prose emitted
# ELSEWHERE — the preface above the groups, or new markup around this section — could characterise
# the index without touching either string. No fourth mechanism is being added for it, because
# nothing can stop prose from characterising something and each partial fix invites the same
# finding again. The scope and the residue are written out in `check-group-claims.py`'s docstring.
INDEX_TITLE = "The rest, one line each"
INDEX_DEK = ("No claim here — these open items simply belong to no group, which is the normal "
             "case. Anything with a summary shows it; anything without shows just the row. Both "
             "are fine.")

# label, what it means for the reader, css class, sort rank (lower starts sooner)
RELATIONS: dict[str, tuple[str, str, str, int]] = {
    "survives": ("survives it", "The root does not fix this. Real work either way — safe to start "
                 "now.", "live", 1),
    "partly-dissolved-by": ("mostly deleted by", "Most of this goes when the root lands; a named "
                            "residue survives.", "part", 2),
    "blocked-by": ("blocked by", "Cannot start until the root lands.", "block", 3),
    "dissolved-by": ("deleted by", "This disappears when the root lands. Starting it means "
                     "building a guard for an address that is about to stop existing.", "kill", 4),
}


# ─── THE DATA FILE — a project's page content, read by ONE loader (explain wave 2, plan Task 8; spec §8 Q2-A) ─────
# `docs/backlog-page.json` holds a project's summaries, groups, answers, roots and dependencies — the five literals this
# script carried until plan Task 10 — plus `notes`: the commentary that stood beside them, which JSON cannot carry as
# comments — shape-checked here and never rendered. `RELATIONS` stays in this script: it is vocabulary, not content
# (spec §4 finding 3). An ABSENT file is an empty page's content; every other defect is a `PageDataError` naming the
# file and the key. `main` loads it ONCE and hands the `PageData` to `build`, which threads it to every helper that
# renders content; nothing reads it at import, so a tree with no data file imports this module (plan Task 10).
DATA = REPO / "docs" / "backlog-page.json"
DATA_VERSION = 1
DATA_KEYS = ("version", "summaries", "groups", "answers", "roots", "depends", "notes")
NOTE_NAMES = ("SUMMARIES", "GROUPS", "ANSWERS", "ROOTS", "DEPENDS")
GROUP_FIELDS = ("title", "framing", "falsifier", "members")
ROOT_FIELDS = ("label", "detail")
# A row key is a backlog row number written canonically: no leading zero, no row 0 (the backlog's rows start at 1),
# at most six digits. r1 CX-M1/CX-L1: "03" and "3" both became row 3 (last one won), and a 5,000-digit key escaped as
# int()'s raw ValueError; the bound refuses both before int() is ever called.
ROW_KEY = re.compile(r"[1-9][0-9]{0,5}")


class PageDataError(ValueError):
    """The data file exists and is not a page's content: the message names the file and the key."""


class PageData:
    """A project's page content, as `load_page_data` read it; `PageData()` is the empty content of an absent file.
    A plain class, not a `dataclasses.dataclass`: under `from __future__ import annotations` a dataclass looks its
    module up in `sys.modules`, and the scripts that load this file by path (`check-group-claims.py` among them) do
    not register it there, so the decorator would raise at their import (measured: an AttributeError at import)."""
    FIELDS = ("summaries", "groups", "answers", "roots", "depends")

    def __init__(self, summaries: dict[int, str] | None = None,
                 groups: list[tuple[str, str, str, list[int]]] | None = None,
                 answers: dict[int, list[tuple[str, str]]] | None = None,
                 roots: dict[str, dict[str, str]] | None = None,
                 depends: dict[int, tuple[str, str, str]] | None = None) -> None:
        self.summaries = {} if summaries is None else summaries
        self.groups = [] if groups is None else groups
        self.answers = {} if answers is None else answers
        self.roots = {} if roots is None else roots
        self.depends = {} if depends is None else depends

    def __eq__(self, other: object) -> bool:
        return isinstance(other, PageData) and all(getattr(self, f) == getattr(other, f) for f in self.FIELDS)

    def __repr__(self) -> str:
        return "PageData(" + ", ".join(f"{f}={getattr(self, f)!r}" for f in self.FIELDS) + ")"


def load_page_data(path: pathlib.Path) -> PageData:
    """`path` read as a data file. Absent: an empty `PageData`. Anything else wrong — unreadable, a directory, not JSON,
    a key repeated in any object, nesting too deep to parse, a string that is not UTF-8 text, not an object, a key
    unknown or missing, an unsupported `version`, a row key or group member that is not a row number (`ROW_KEY`), an
    inner value of the wrong shape, a relation outside `RELATIONS` — raises `PageDataError` naming `path` and the key.
    A symlink to nothing is refused, as a directory is (r1 CL-M2): it is a file someone meant to be there, not absent."""
    if path.is_symlink() and not path.exists():
        raise PageDataError(f"{path}: a symlink to nothing ({os.readlink(path)}) — not an absent file")
    try:
        text = path.read_text(encoding="utf-8")
    except FileNotFoundError:
        return PageData()
    except (OSError, UnicodeDecodeError) as exc:
        raise PageDataError(f"{path}: cannot be read: {exc}") from exc
    return _page_shape(path, _parsed(path, text))


def _shown(value) -> str:
    """ONE quoting rule for every key or value a `PageDataError` names (r3 CL-L2): a string is its repr, cut past 24
    characters to the first 24 and its length; a number the same over its repr; anything else only its type, so no
    container is ever printed whole."""
    if isinstance(value, str):
        return repr(value) if len(value) <= 24 else repr(value[:24]) + f"… ({len(value)} characters)"
    if value is None or isinstance(value, (bool, int, float)):
        shown = repr(value)
        return shown if len(shown) <= 24 else shown[:24] + f"… ({len(shown)} characters)"
    return f"a {type(value).__name__}"


def _refusal(path: pathlib.Path, key: str, why: str) -> PageDataError:
    return PageDataError(f"{path}: key {_shown(key)}: {why}")


def _is_utf8(s: str) -> bool:
    """r3 CL-L5: a JSON `\\ud800` escape decodes to a lone surrogate, which loads and then fails a later UTF-8 write."""
    try:
        s.encode("utf-8")
    except UnicodeEncodeError:
        return False
    return True


def _parsed(path: pathlib.Path, text: str) -> object:
    """The file's `text` parsed. Refuses a key repeated in any object, a key that is not UTF-8 text, and nesting too
    deep for the parser. The ONLY place a RecursionError is caught (r3 CL-L1): the shape walk below follows a fixed
    schema and never recurses on the input, so a RecursionError there is a bug and must surface as one."""
    def unique(pairs: list) -> dict:
        """r1 CX-M2: `json.loads` keeps the LAST of a repeated key, so `"version": 2, "version": 1` loaded as 1."""
        out = {}
        for k, v in pairs:
            if not _is_utf8(k):
                raise _refusal(path, k, "is not UTF-8 text (a lone surrogate escape)")
            if k in out:
                raise _refusal(path, k, "repeated in one object (JSON keeps only the last; this file may not repeat "
                                        "a key)")
            out[k] = v
        return out

    try:
        return json.loads(text, object_pairs_hook=unique)
    except PageDataError:
        raise
    except RecursionError as exc:                      # r1 CL-L2: 200,000 nested `[` overflowed the parser's stack
        raise PageDataError(f"{path}: nested too deeply to read: {exc}") from exc
    except ValueError as exc:
        raise PageDataError(f"{path}: not JSON: {exc}") from exc


def _page_shape(path: pathlib.Path, doc: object) -> PageData:
    """`load_page_data`'s shape walk over the parsed `doc`. It walks the fixed schema (`DATA_KEYS`, `GROUP_FIELDS`,
    `ROOT_FIELDS`) one level per field and never recurses: a value nested deeper than the schema is refused for its
    type at the level the schema stops."""
    def bad(key: str, why: str) -> PageDataError:
        return _refusal(path, key, why)

    if not isinstance(doc, dict):
        raise PageDataError(f"{path}: the top level is a {type(doc).__name__}, not an object")
    unknown = sorted(set(doc) - set(DATA_KEYS))
    if unknown:
        raise bad(unknown[0], f"unknown key (the keys are {', '.join(DATA_KEYS)})")
    missing = [k for k in DATA_KEYS if k not in doc]
    if missing:
        raise bad(missing[0], "missing")
    if type(doc["version"]) is not int or doc["version"] != DATA_VERSION:
        raise bad("version", f"unsupported version {_shown(doc['version'])} (this script reads version "
                             f"{DATA_VERSION})")

    def text_of(key: str, value, what: str) -> str:
        if not isinstance(value, str):
            raise bad(key, f"{what} is a {type(value).__name__}, not a string")
        if not _is_utf8(value):
            raise bad(key, f"{what} is not UTF-8 text (a lone surrogate escape)")
        return value

    def obj(key: str, value, what: str) -> dict:
        if not isinstance(value, dict):
            raise bad(key, f"{what} is a {type(value).__name__}, not an object")
        return value

    def row_number(value) -> bool:
        """A group member is a row number by the same rule as a row key: an int (never a bool), 1-999999."""
        return type(value) is int and 1 <= value <= 999999

    def rows(key: str) -> dict[int, object]:
        out = {}
        for k, v in obj(key, doc[key], "the value").items():
            if ROW_KEY.fullmatch(k) is None:
                raise bad(key, f"row key {_shown(k)} is not a row number written canonically (1-999999, no leading "
                               f"zero)")
            out[int(k)] = v
        return out

    def fixed(key: str, value, fields: tuple, what: str) -> dict:
        got = obj(key, value, what)
        extra = sorted(set(got) - set(fields))
        if extra:
            raise bad(key, f"{what} has a field {_shown(extra[0])} (its fields are {', '.join(fields)})")
        lacking = [f for f in fields if f not in got]
        if lacking:
            raise bad(key, f"{what} lacks the field {lacking[0]!r} (its fields are {', '.join(fields)})")
        return got

    def seq(key: str, value, length: int, what: str) -> list:
        if not isinstance(value, list) or len(value) != length:
            raise bad(key, f"{what} is not a list of {length}")
        return value

    summaries = {n: text_of("summaries", v, f"row {n}") for n, v in rows("summaries").items()}
    if not isinstance(doc["groups"], list):
        raise bad("groups", "the value is not a list")
    groups = []
    for i, g in enumerate(doc["groups"]):
        g = fixed("groups", g, GROUP_FIELDS, f"group {i}")
        members = g["members"]
        if not isinstance(members, list):
            raise bad("groups", f"group {i}'s members are a {type(members).__name__}, not a list")
        seen = set()
        for m in members:                              # r3 CL-L4: held to the row-key rule, and no repeats
            if not row_number(m):
                raise bad("groups", f"group {i}'s member {_shown(m)} is not a row number (an integer 1-999999)")
            if m in seen:
                raise bad("groups", f"group {i} repeats member {m}")
            seen.add(m)
        groups.append((text_of("groups", g["title"], f"group {i}'s title"),
                       text_of("groups", g["framing"], f"group {i}'s framing"),
                       text_of("groups", g["falsifier"], f"group {i}'s falsifier"), list(members)))
    answers = {}
    for n, pairs in rows("answers").items():
        if not isinstance(pairs, list):
            raise bad("answers", f"row {n} is not a list of pairs")
        answers[n] = [tuple(text_of("answers", s, f"row {n}'s pair") for s in seq("answers", p, 2, f"row {n}'s pair"))
                      for p in pairs]
    roots = {slug: {f: text_of("roots", r[f], f"root {_shown(slug)}'s {f}") for f in ROOT_FIELDS}
             for slug, r in ((s, fixed("roots", v, ROOT_FIELDS, f"root {_shown(s)}"))
                             for s, v in obj("roots", doc["roots"], "the value").items())}
    depends = {}
    for n, v in rows("depends").items():
        rel, root, note = (text_of("depends", s, f"row {n}'s entry") for s in seq("depends", v, 3, f"row {n}"))
        if rel not in RELATIONS:
            raise bad("depends", f"row {n}'s relation {_shown(rel)} is none of {', '.join(RELATIONS)}")
        depends[n] = (rel, root, note)
    for name, lines in obj("notes", doc["notes"], "the value").items():
        if name not in NOTE_NAMES:
            raise bad("notes", f"{_shown(name)} names no literal (the names are {', '.join(NOTE_NAMES)})")
        if not isinstance(lines, list):
            raise bad("notes", f"{_shown(name)} is not a list of strings")
        for j, line in enumerate(lines):
            text_of("notes", line, f"{_shown(name)}'s line {j}")
    return PageData(summaries, groups, answers, roots, depends)


def depends_errors(depends: dict, roots: dict, open_nums: set[int]) -> list[str]:
    """PURE. Same posture as `sanitise_groups`: the prose may be wrong, the graph may not be
    incoherent. A dependency that says DO NOT START must not be pointing at nothing."""
    errors = []
    for item, (rel, root, _note) in sorted(depends.items()):
        if item not in open_nums:
            errors.append(f"#{item} has a dependency but is not an open item")
        if rel not in RELATIONS:
            errors.append(f"#{item}: unknown relation {rel!r} (known: {sorted(RELATIONS)})")
        if root in roots:
            continue
        if root.isdigit():
            if int(root) not in open_nums:
                errors.append(f"#{item} depends on #{root}, which is not an open item")
            elif int(root) == item:
                errors.append(f"#{item} depends on itself")
        else:
            errors.append(f"#{item} names root {root!r}, which is not in ROOTS")
    # item → item edges could cycle; named roots cannot. Walk only the numeric ones.
    for start in depends:
        seen, cur = {start}, depends[start][1]
        while cur.isdigit() and int(cur) in depends:
            nxt = int(cur)
            if nxt in seen:
                errors.append(f"dependency cycle through #{nxt}")
                break
            seen.add(nxt)
            cur = depends[nxt][1]
    return sorted(set(errors))


def dependency_svg(by_num: dict, data: PageData) -> str:
    """The dependency graph as INLINE SVG, laid out from `data.depends` so it cannot disagree with the
    markers beside each item.

    WHY NOT MERMAID HERE. Mermaid needs a renderer, and this page inherits the explain-diff rule —
    self-contained, no CDN, still readable in five years. Vendoring mermaid would put ~1MB of
    library into a 419KB page to draw seven nodes. The mermaid SOURCE is emitted below the diagram
    instead, because that is the part worth having: it renders wherever mermaid already works —
    GitHub, an ADR, a PR body — as `docs/superpowers/specs/2026-08-10-serve-path-deadline-design.md`
    already does."""
    ROW, PAD, RX, RW, IX, IW = 46, 26, 14, 200, 392, 290
    out = []
    for rk, root in data.roots.items():
        # ⚠ `n in by_num` — PRE-EXISTING, found 2026-09-10 while verifying backlog #110 end to end,
        # and reproduced identically on master. A number DEPENDS names that is not among the rows
        # crashed here with a bare `KeyError` inside `build`, so the page was not written at all and
        # the reader got a traceback instead of this file's own refusal grammar. The way to make it
        # happen is to decorate row #17 — a dependency root — which is exactly the failure #110 is
        # filed about, and it silently made #110's own promise ("the page still builds and tells
        # you") false for the three highest-severity items on it. Nothing goes unsaid by skipping:
        # `depends_errors` already reports "#N has a dependency but is not an open item".
        kids = sorted((n for n, (_, r, _) in data.depends.items() if r == rk and n in by_num),
                      key=lambda n: (dep_rank(n, data), n))
        if not kids:
            continue
        h = max(140, len(kids) * ROW + PAD * 2)
        mid = h / 2
        rows = []
        for i, n in enumerate(kids):
            rel = data.depends[n][0]
            lbl, _why, css, _ = RELATIONS[rel]
            y = PAD + i * ROW + ROW / 2
            # Strip markdown before it reaches an SVG label too — `transferClassA` in #19's title
            # rendered its backticks literally. Truncate to what the box can actually hold: 290px
            # of box minus the 52px id gutter, at ~6.2px per character.
            clean = re.sub(r"[*`]", "", by_num[n]["title"])
            title = html.escape(clean[:36] + ("…" if len(clean) > 36 else ""))
            # a cubic from the root's right edge to the item's left edge; flat when aligned
            rows.append(
                f'<path class="e e-{css}" d="M{RX+RW} {mid} C{RX+RW+70} {mid}, {IX-70} {y}, {IX} {y}"/>'
                # label sits just LEFT of its own node, right-aligned — one per row. Placed at the
                # curve midpoint they collided into an unreadable stack, all six within ~40px.
                # y-16, not y-6: at y-6 the incoming curve passed straight through the text
                # and "DELETED BY" read as struck through. Above the box top, the row is clear.
                f'<text class="elabel e-{css}" x="{IX-10}" y="{y-16}" '
                f'text-anchor="end">{lbl}</text>'
                f'<a href="#i{n}"><rect class="n n-{css}" x="{IX}" y="{y-15}" width="{IW}" '
                f'height="30" rx="3"/>'
                f'<text class="nid" x="{IX+12}" y="{y+4}">#{n}</text>'
                f'<text class="ntitle" x="{IX+52}" y="{y+4}">{title}</text></a>')
        out.append(
            f'<figure class="depmap">'
            # The root's full statement lives HERE and nowhere else. Removing the duplicate panel
            # first deleted it outright — the page said "start here" and never said what the thing
            # was. The count check below is what caught that, one edit after it caught the copy.
            f'<p class="rootdetail"><b>{html.escape(root["label"])}</b> — {root["detail"]}</p>'
            f'<svg viewBox="0 0 {IX+IW+12} {h}" role="img" '
            f'aria-label="Dependency map: {html.escape(root["label"])} and the {len(kids)} items it '
            f'governs"><rect class="n n-root" x="{RX}" y="{mid-26}" width="{RW}" height="52" '
            f'rx="3"/><text class="rootlbl" x="{RX+RW/2}" y="{mid-4}" text-anchor="middle">'
            f'{html.escape(root["label"])}</text>'
            f'<text class="rootsub" x="{RX+RW/2}" y="{mid+14}" text-anchor="middle">'
            f'start here · parked</text>' + "".join(rows) + '</svg>'
            f'<figcaption>Arrows read <em>root → item</em>: what the addressing slice does to each '
            f'item if it lands. Click a box to jump to the entry.</figcaption></figure>')
    return "".join(out)


def dependency_mermaid(by_num: dict, data: PageData) -> str:
    """The same graph as mermaid source, for pasting where mermaid renders.

    ⚠ NOT RENDERED HERE — mermaid is not installed and this page cannot fetch it, so this string is
    emitted from the same data as the SVG above but its rendering is unverified. `#` is kept out of
    node labels on purpose: mermaid reads `#nnn;` as an entity, and a label is not worth the risk."""
    lines = ["flowchart LR"]
    for rk, root in data.roots.items():
        # ⚠ `n in by_num` — PRE-EXISTING, found 2026-09-10 while verifying backlog #110 end to end,
        # and reproduced identically on master. A number DEPENDS names that is not among the rows
        # crashed here with a bare `KeyError` inside `build`, so the page was not written at all and
        # the reader got a traceback instead of this file's own refusal grammar. The way to make it
        # happen is to decorate row #17 — a dependency root — which is exactly the failure #110 is
        # filed about, and it silently made #110's own promise ("the page still builds and tells
        # you") false for the three highest-severity items on it. Nothing goes unsaid by skipping:
        # `depends_errors` already reports "#N has a dependency but is not an open item".
        kids = sorted((n for n, (_, r, _) in data.depends.items() if r == rk and n in by_num),
                      key=lambda n: (dep_rank(n, data), n))
        if not kids:
            continue
        rid = re.sub(r"[^a-zA-Z0-9]", "_", rk)
        lines.append(f'  {rid}(["{root["label"]} — start here"])')
        for n in kids:
            rel = data.depends[n][0]
            # Strip markdown before it reaches a mermaid label: a backtick opens a markdown-string
            # in mermaid, and `transferClassA` in #19's title leaked one through. Quotes too.
            raw = re.sub(r"[*`]", "", by_num[n]["title"]).replace('"', "'")
            title = raw[:44] + ("…" if len(raw) > 44 else "")
            lines.append(f'  {rid} -->|{RELATIONS[rel][0]}| item{n}["item {n} · {title}"]')
        for n in kids:
            lines.append(f'  class item{n} {data.depends[n][0].replace("-", "_")};')
    lines += [
        "  classDef survives fill:#0f7268,stroke:#0f7268,color:#fff;",
        "  classDef partly_dissolved_by fill:#a8690b,stroke:#a8690b,color:#fff;",
        "  classDef blocked_by fill:#6b7686,stroke:#6b7686,color:#fff;",
        "  classDef dissolved_by fill:#ad3a22,stroke:#ad3a22,color:#fff;",
    ]
    return "\n".join(lines)


def dep_rank(num: int, data: PageData) -> int:
    """Sort key inside a group: no dependency first, then survives, …, deleted-by last. The whole
    point of the ordering is that what may evaporate sinks below what has to be done regardless."""
    d = data.depends.get(num)
    return RELATIONS[d[0]][3] if d else 0


def waiting_on(size: str) -> tuple[str, str]:
    """What the item is blocked on, derived from the Size cell — which is where this project already
    records it (`M + design`, `S (decision) + S (impl)`). Not a second source of truth."""
    s = size.lower()
    if "design" in s:
        return "design", "a design conversation"
    if "decision" in s:
        return "decision", "a decision from you"
    if "study" in s:
        return "study", "a feasibility study"
    return "work", "nothing — just the work"


def plain(text: str) -> str:
    """Emphasis stripped, then escaped. Used where markup would be noise rather than meaning."""
    return html.escape(re.sub(r"[*`]", "", text).strip())


def md(text: str) -> str:
    """Escape, then render the inline markdown — through `page_markup`, not here. Backlog #71.

    ⚠ WHAT THIS FILE USED TO DO, AND WHY IT WAS WRONG. Four stacked `re.sub` passes: code, then
    bold, then em, then links. Stacked passes are blind to each other's OUTPUT, so the `*em*` pass
    reached inside the `<code>` element the code pass had just emitted. MEASURED 2026-08-30 over the
    213 strings this file actually renders: **7 crossed tag spans and 12 cases of markup emitted
    inside a code span** — including `docs/backlog.md`'s own `select count(*) filter (…)`, which
    reached the page as `select count(<em>) filter …`, and row #24's `*caption*`, which is inside
    backticks and was italicised straight through them.

    It also rendered `[text](url)` with **no href sanitiser at all**, while
    `explainer-serve.safe_href` had existed unshared for days.

    `page_markup.scan` is one left-to-right pass: a construct consumes its whole span before the
    next is considered, so a span cannot begin in one region and end in another. Both counts are
    now 0, with no real emphasis or link lost.

    `.strip()` is preserved — it was this function's behaviour and the cells rely on it.
    """
    return page_markup.render_inline(text.strip())


# ─── body layout: the SAME words, laid out for a human (owner, 2026-11-02) ──────────────────────
#
# Asked for 2026-11-02 (paraphrased): keep every word of a row as it is, and only lay it out for a
# human reader, with line breaks and indentation. A row's body is one line in `docs/backlog.md` — median
# 1,588 characters, p90 about 4,000 — and it rendered as one paragraph.
#
# `layout_body` takes what `md` RENDERED and only INSERTS block tags at cut points; it never
# rewrites a character of it. So the visible text of the new rendering is the old one's, by
# construction — and `--self-test` checks exactly that over every real row, not just fixtures.
# Cuts are made only at nesting depth 0 and outside tags, so no inline element is split. A label
# inside a code span is never cut, because `page_markup` renders a code span's `**` literally:
# there is no `<strong>` in it to find.
#
# The rules:
#   1. a bold lead-in label (`**FAILS IF:**`, `**Fix:**` …: bold text ending in `:`) starts a new
#      block, with any glyph run just before it (`⚠`, `⛔`, `⭐`) — unless a letter, digit or comma
#      precedes it, which means it sits mid-sentence;
#   2. the provenance — a leading `(filed 🟠)`, or `— filed/found/raised … .` right after the title —
#      becomes its own small muted line. The clause ends at its FIRST sentence end (`.` `?` `!`); if
#      a bold span, a ⭐/⛔/⚠ glyph or a sentence end inside an element comes first, or the clause
#      runs past 40 words, there is NO muted line — muted text is the text a reader skips, so a
#      clause that may hold the row's argument stays in the body (PR #475 r1, Claude F2);
#   3. a run `(a) … (b) …` or `(1) … (2) …` (in order, from a/1, outside parentheses) inside a
#      block becomes an indented list; the markers stay, as words. A run is REFUSED unless every
#      item has at least 3 words after its marker, none starts with `or`/`and`/`,`, and no marker
#      directly follows a word that makes it a reference (`exit (2)`, `step (3)`) — `WARN (1) or
#      CANNOT RUN (2).` is a sentence, not a list (PR #475 r1, Codex M1 + Claude F3);
#   4. nothing else — a long sentence is left as it is. Every rule, when unsure, leaves one block:
#      an un-split row is the old rendering, a wrong split is a new defect.
_LAYOUT_TAG = re.compile(r"<(/?)([a-zA-Z]+)[^>]*>")
_LAYOUT_VOID = {"br", "img", "wbr", "hr"}
_LAYOUT_LABEL = re.compile(r"<strong>((?:(?!</strong>).)*?)</strong>", re.S)
_LAYOUT_PROV_TAG = re.compile(r"\(filed [^)<]{0,12}\)\s*")
_LAYOUT_PROV = re.compile(r"[—–-] (?:filed|found|raised|split|surfaced|spotted|discovered|noticed|"
                          r"reported|measured)\b")
_LAYOUT_LABEL_MAX = 80
_LAYOUT_PROV_MAX = 700
_LAYOUT_PROV_WORDS = 40
_LAYOUT_PROV_STOP = "⭐⛔⚠"
_LAYOUT_MARKER = re.compile(r"\((?:[a-z]|[1-9])\)")
_LAYOUT_ENUM_MIN_WORDS = 3
_LAYOUT_ENUM_JOINERS = ("or", "and")
_LAYOUT_ENUM_REF_WORDS = {"exit", "code", "codes", "case", "cases", "item", "items", "row", "rows",
                          "step", "steps"}


def _layout_text0(h: str) -> list[bool]:
    """PURE. Per index of `h`: True when that character is visible text at element depth 0."""
    mask = [False] * len(h)
    depth, i = 0, 0
    for m in _LAYOUT_TAG.finditer(h):
        if depth == 0:
            for k in range(i, m.start()):
                mask[k] = True
        if m.group(2).lower() not in _LAYOUT_VOID:
            depth = max(0, depth - 1) if m.group(1) else depth + 1
        i = m.end()
    if depth == 0:
        for k in range(i, len(h)):
            mask[k] = True
    return mask


def _layout_depth0(h: str, pos: int) -> bool:
    """PURE. Is position `pos` (a tag start or a text index) at element depth 0?"""
    depth = 0
    for m in _LAYOUT_TAG.finditer(h, 0, pos):
        if m.end() > pos:
            break
        if m.group(2).lower() not in _LAYOUT_VOID:
            depth = max(0, depth - 1) if m.group(1) else depth + 1
    return depth == 0


def _visible_before(h: str, pos: int) -> str:
    """PURE. The last visible, non-space character before `pos` ('' at the start)."""
    s = re.sub(r"\s+$", "", _LAYOUT_TAG.sub("", h[:pos]))
    return s[-1:] if s else ""


def _label_cuts(h: str) -> list[int]:
    """PURE. Rule 1: the indices of `h` where a bold lead-in label's block begins."""
    cuts, mask = [], _layout_text0(h)
    for m in _LAYOUT_LABEL.finditer(h):
        inner = html.unescape(_LAYOUT_TAG.sub("", m.group(1))).strip()
        if not inner.endswith(":") or len(inner) > _LAYOUT_LABEL_MAX or m.start() == 0:
            continue
        if not _layout_depth0(h, m.start()):
            continue
        p = m.start()
        # carry a glyph-only run (`⚠ `, `⛔ `, `⭐⭐ `) with the label: it introduces it
        while True:
            q = p
            while q > 0 and h[q - 1].isspace():
                q -= 1
            r = q
            while r > 0 and not h[r - 1].isspace() and h[r - 1] not in "<>;":
                r -= 1
            tok = h[r:q]
            # …and an enumeration marker `(1)` / `(a)`: `(1) **Binary:** x` is ONE item, so the cut
            # goes before the marker, not between it and its label (PR #475 r1, Claude F1)
            if tok and r < q and (all(not (c.isalnum() or c in ".!?;:,)(\"'*`&_-—–[]") for c in tok)
                                  or _LAYOUT_MARKER.fullmatch(tok)) \
                    and all(mask[k] for k in range(r, q)):
                p = r
            else:
                break
        prev = _visible_before(h, p)
        if prev and (prev.isalnum() or prev == ","):
            continue
        cuts.append(p)
    return cuts


def _prov_span(h: str) -> tuple[int, int] | None:
    """PURE. Rule 2: the [start, end) of the `— filed … .` clause right after the title, or None."""
    t = _LAYOUT_LABEL.match(h)
    if not t:
        return None
    ws = re.match(r"\s*", h[t.end():]).end()
    start = t.end() + ws
    if not _LAYOUT_PROV.match(h, start):
        return None
    tags = {m.start(): m for m in _LAYOUT_TAG.finditer(h, start)}
    stack: list[str] = []
    paren, k, stop = 0, start, min(len(h), start + _LAYOUT_PROV_MAX)
    while k < stop:
        t = tags.get(k)
        if t:
            name = t.group(2).lower()
            if name == "strong":                      # a bold span inside: give up, not cut
                return None
            if name not in _LAYOUT_VOID:
                if t.group(1):
                    stack = stack[:-1]
                else:
                    stack.append(name)
            k = t.end()
            continue
        c = h[k]
        if "code" in stack:
            k += 1
            continue
        if c in _LAYOUT_PROV_STOP:
            return None
        if c == "(":
            paren += 1
        elif c == ")":
            paren = max(0, paren - 1)
        elif c in ".?!" and paren == 0 and (k + 1 == len(h) or h[k + 1].isspace()):
            if stack:                                 # a sentence ends inside <em>: no clean cut
                return None
            if len(visible_text(h[start:k + 1]).split()) > _LAYOUT_PROV_WORDS:
                return None
            return start, k + 1
        k += 1
    return None


def _enum_cuts(seg: str) -> list[int]:
    """PURE. Rule 3: the start of each marker of the first in-order `(a) (b) …` / `(1) (2) …` run in
    `seg`, outside parentheses and at depth 0; [] when there is no run of two or more."""
    mask = _layout_text0(seg)
    for alphabet in ("abcdefghijklmnopqrstuvwxyz", "123456789"):
        run: list[int] = []
        paren, k = 0, 0
        while k < len(seg):
            if not mask[k]:
                k += 1
                continue
            m = re.match(r"\(([a-z]|[1-9])\)", seg[k:k + 3])
            at_word = k == 0 or seg[k - 1].isspace()
            if m and paren == 0 and at_word and m.group(1) in alphabet:
                idx = alphabet.index(m.group(1))
                if idx == len(run):
                    run.append(k)
                elif idx == 0 and len(run) < 2:
                    run = [k]
                k += 3
                continue
            if seg[k] == "(":
                paren += 1
            elif seg[k] == ")":
                paren = max(0, paren - 1)
            k += 1
        if len(run) >= 2 and _enum_run_ok(seg, run):
            return run
    return []


def _enum_run_ok(seg: str, run: list[int]) -> bool:
    """PURE. Is this marker run a LIST, not a sentence that cites items? One rule: every item has at
    least 3 words after its marker, none opens with `or`/`and`/`,`, and no marker follows a word
    that makes it a reference (`exit (2)`, `step (3)`)."""
    for a, b in zip(run, run[1:] + [len(seg)]):
        before = visible_text(seg[:a]).split()
        if before and before[-1].lower().strip(".,;:") in _LAYOUT_ENUM_REF_WORDS:
            return False
        words = visible_text(seg[a + 3:b]).split()
        if len(words) < _LAYOUT_ENUM_MIN_WORDS:
            return False
        if words[0].lower() in _LAYOUT_ENUM_JOINERS or words[0].startswith(","):
            return False
    return True


def _layout_block(seg: str, cls: str = "seg") -> str:
    cuts = _enum_cuts(seg) if cls == "seg" else []
    if not cuts:
        return f'<div class="{cls}">{seg}</div>'
    items = [seg[a:b] for a, b in zip(cuts, cuts[1:] + [len(seg)])]
    return (f'<div class="{cls}">{seg[:cuts[0]]}<ol class="enum">'
            + "".join(f"<li>{it}</li>" for it in items) + "</ol></div>")


# A row this long that lays out as ONE block is a wall of text on the page, because its prose gives
# `layout_body` nothing to cut at (owner, 2026-11-05: rows 500-504, written after PR #475, rendered
# as one block). 600 is MEASURED: every one-block row under it was a genuine one-liner (longest 557),
# every one over it a multi-clause argument (shortest 639). The remedy is in the ROW, never here:
# give it the cues the rules above read — a short bold `**Fix:**` label, an `(a) (b)` run.
LAYOUT_MIN_CHARS = 600


def unlaid_rows(rows: Sequence[dict], min_chars: int = LAYOUT_MIN_CHARS) -> list[int]:
    """PURE. The numbers of rows whose body is at least `min_chars` long and still lays out as ONE
    block — the rows a reader meets as a wall of text."""
    return [r["num"] for r in rows if len(r["body"]) >= min_chars and _one_block(layout_body(md(r["body"])))]


def _one_block(h: str) -> bool:
    """A laid-out body is ONE block when it has fewer than two `seg`/`prov` blocks, unless it holds an `(a) (b)`
    list AND its prose outside the list is under `LAYOUT_MIN_CHARS` — a list IS layout (row-cues r1 Codex M4: an
    882-character row of two list items was named), but not for a wall of prose in front of it (r2 Codex M1)."""
    if len(re.findall(r'<div class="(?:seg|prov)">', h)) >= 2:
        return False
    outside = re.sub(r'<ol class="enum">.*?</ol>', "", h, flags=re.S)
    return outside == h or len(visible_text(outside)) >= LAYOUT_MIN_CHARS


# ⟳ backlog #231 (sweep cost): MEMOISED, because it is PURE — a function of `h` and this module's
# constants only. A page build lays out every real row, the suite builds the page about a dozen times,
# and this was ~60% of the suite's CPU; the mutation sweep runs the suite once per entry. A mutant
# that edits the body below is still what computes every value cached here: the cache lives for ONE
# process, and each mutant is its own process.
@functools.lru_cache(maxsize=None)
def layout_body(h: str) -> str:
    """PURE. `md(body)` → the same HTML with block structure inserted (see the rules above).

    Known bound, accepted (PR #475 r2, Codex findings 1-2): the list rule refuses some genuine lists
    — rows 153, 311 and 423 (an item ending `case;`/`step;` reads as a reference) and rows 222, 224
    and 340 (`(b) or …` alternatives) render unsplit, which fails toward less layout, by design."""
    if not h:
        return h
    blocks: list[tuple[int, int, str]] = []
    head = 0
    m = _LAYOUT_PROV_TAG.match(h)
    if m and _layout_text0(h)[0]:
        blocks.append((0, m.end(), "prov"))
        head = m.end()
    prov = _prov_span(h[head:])
    cuts = [c for c in _label_cuts(h) if c > head]
    if prov:
        ps, pe = prov[0] + head, prov[1] + head
        cuts = [c for c in cuts if c >= pe]
        blocks += [(head, ps, "seg"), (ps, pe, "prov")]
        head = pe
    for c in cuts:
        if c > head:
            blocks.append((head, c, "seg"))
            head = c
    blocks.append((head, len(h), "seg"))
    merged: list[tuple[int, int, str]] = []
    for a, b, cls in blocks:
        if merged and not h[a:b].strip():          # a whitespace-only gap joins the block before it
            merged[-1] = (merged[-1][0], b, merged[-1][2])
        else:
            merged.append((a, b, cls))
    return "".join(_layout_block(h[a:b], cls) for a, b, cls in merged if b > a)


def visible_text(h: str) -> str:
    """PURE. Tags stripped, entities decoded, whitespace collapsed — what a reader SEES."""
    return " ".join(html.unescape(_LAYOUT_TAG.sub("", h)).split())


# ─── change history, read out of git rather than tracked separately ─────────────────────────────
#
# WHY GIT AND NOT A SNAPSHOT FILE. "What changed since I last looked?" needs a BEFORE. The obvious
# implementation writes a copy of the backlog beside the page and diffs against it — a second
# record of the same facts, which can drift from the first and has no answer for "changed when".
# `docs/backlog.md` has been version-controlled since 2026-06-20; every edit is already recorded,
# with a timestamp. Reading that history cannot disagree with the file, because it IS the file.
#
# MEASURED: 55 versions, ~1,930 row-instances, 1.0 s for the whole walk.
#
# A row is matched by its ITEM NUMBER and compared as raw text. Deliberately looser than `parse` —
# older versions of the file have a different column layout, and a history walk that refused to
# read them would report "no history" for the very items that have been around longest.
ROW = re.compile(r"^\|\s*(\d+)\s*\|(.*)$")


def rows_of(text: str) -> dict[int, str]:
    """Item number → its row's raw text, for one version of the file.

    ⚠ THIS IS A SECOND READING OF "WHAT IS A ROW", and `parse`'s own docstring argues at length
    against exactly that — r2 finding M-4 (Claude) pointed out the argument sits ninety lines below
    an unmentioned counter-example. Said plainly rather than quietly: this regex knows nothing of
    sections, headers or table blocks, and it is deliberately kept that way, because its job is to
    diff HISTORICAL versions of the file whose structure may not match today's. Its keys are only
    ever read through `hist.get`, so a key `parse` does not produce is ignored rather than rendered.
    ⛔ What it must NOT become is a second answer to "is this row on the page" — that question has
    one owner, and it is `parse`. ⚠ THAT SENTENCE IS A CONVENTION, NOT A GUARD: nothing observes it,
    and this project has measured what the difference is worth ("a convention catches what you READ;
    a script catches what is THERE"). `scripts/check-vocabulary-collisions.py` exists for exactly
    this class — one mechanism per concern — and teaching it about this pair is follow-up work,
    named here so the gap is visible rather than implied away by the ⛔."""
    out = {}
    for line in text.splitlines():
        m = ROW.match(line)
        if m:
            out[int(m.group(1))] = m.group(2).rstrip()
    return out


def changes_from_versions(versions: Iterable[tuple[str, int, str]]) -> dict[int, dict]:
    """PURE. Versions OLDEST FIRST as (sha, unix_ts, file_text) → per item:

        first   when the item first appeared
        last    when its row last differed from the version before it
        sha     the commit that change landed in
        prev    the row's text immediately BEFORE that change, or None if it never changed

    An item that vanishes and returns is treated as new again — rare, and "new again" is the more
    useful reading of a re-filed number than a silent join across the gap."""
    hist: dict[int, dict] = {}
    prev_version: dict[int, str] = {}
    for sha, ts, text in versions:
        cur = rows_of(text)
        for num, text_now in cur.items():
            if num not in prev_version:
                hist[num] = dict(first=ts, last=ts, sha=sha, prev=None)
            elif prev_version[num] != text_now:
                h = hist.setdefault(num, dict(first=ts, last=ts, sha=sha, prev=None))
                h.update(last=ts, sha=sha, prev=prev_version[num])
        prev_version = cur
    return hist


WORD_OR_KEY = re.compile(r"\b(?:backlog|PR) #\d+\S*|\S+")


# A private-use code point: no row's text carries it (any that did is removed first), so the token
# cannot be confused with content (row-cues r1 Codex M2: a literal `¶` vanished into a break).
DIFF_BREAK = "\ue000"


def _diff_words(t: str) -> list[str]:
    """The diff's tokens: the row's VISIBLE text, with a `DIFF_BREAK` token wherever `layout_body`
    would start a labelled block. The cut points are `_label_cuts`' own — the body's rule, glyphs,
    nesting, code spans and the 80-character limit included — so the diff cannot break where the
    body does not (row-cues r1 Codex M3: a second regex here disagreed with it on three inputs)."""
    h = md(t.replace(DIFF_BREAK, ""))
    for c in sorted(_label_cuts(h), reverse=True):
        h = f"{h[:c]} {DIFF_BREAK} {h[c:]}"
    return WORD_OR_KEY.findall(visible_text(h))


def word_diff(before: str, after: str) -> str:
    """Word-level diff as HTML — deletions struck through, insertions marked.

    Diffs the PLAIN text, not the markdown. Diffing the source and then converting would splice
    `<del>` through the middle of an emphasis run and produce broken tags; the diff view trades
    formatting for correctness, which is the right way round for something read only when someone
    already wants the detail."""
    import difflib
    # A key (`PR #445`) is ONE token, so the diff never splits it across `<del>`/`<ins>` where no
    # link can reach it (backlog #470: every key on a generated page is a link).
    # A bold lead-in label (`**Fix:**`) is where the entry's own layout breaks a block; the diff
    # breaks there too (owner 2026-11-05: the diff of a laid-out entry was one wall of text).
    a, b = (_diff_words(t) for t in (before, after))
    out = []
    for tag, i1, i2, j1, j2 in difflib.SequenceMatcher(None, a, b, autojunk=False).get_opcodes():
        if tag in ("delete", "replace"):
            out.append("<del>" + html.escape(" ".join(a[i1:i2])) + "</del>")
        if tag in ("insert", "replace"):
            out.append("<ins>" + html.escape(" ".join(b[j1:j2])) + "</ins>")
        if tag == "equal":
            out.append(html.escape(" ".join(a[i1:i2])))
    return " ".join(out).replace(DIFF_BREAK, '<span class="brk"></span>')


class ShapeError(Exception):
    """A row whose column count disagrees with its table's header. Raised, never skipped — the
    Status cell would be somewhere other than where this code thinks it is, and reading the wrong
    cell is how a closed marker written for something else once closed two open items."""


# ⛔ THE DECLARED TABLE SCHEMAS (backlog #381 r2, Codex X1). `parse` validated SHAPE — a row's width
# against its header — and not SCHEMA: a six-column table headed `Bundel` gave every row
# `bundle=""` through `col.get`, so its tags vanished from every reader and the features checker
# passed where master failed. A `| # |` header must now be one of these, compared after
# lowercasing and collapsing spaces, or `parse` raises `ShapeError` naming the table. Measured
# 2026-10-27 over `docs/backlog.md`: exactly two `| # |` headers exist, one of each.
# ── KIND AND PARENTAGE (backlog #394, the owner's decision R4 on 2026-10-28) ──────────────────────
# Every row gets ONE kind — story, task or defect — and zero or more EXPLICIT parent links. They are
# DECLARED in a marker at the END of the Item cell, never detected from prose:
#     … the row's item text … ⟦kind: task · part of: backlog #17 · epic: corrections-in-cloud⟧
# Why there: the Item cell exists in BOTH table schemas (the second table has no Bundle cell); the
# Bundle cell is the TAG cell, and grouping tags and parentage stay separate (ruling 2), so
# the features checker never reads a kind as an area; the Status cell carries the closure ✅ and, after its
# last NEEDS-OWNER, the goal tree's NEEDS YOU text; and a new COLUMN would change every row's width and
# the schemas every reader checks. Rulings: (1) only three kinds — a decision is a task plus its
# NEEDS-OWNER marker; (3) adding missing coverage is a task, a defect only when a claim is false
# because of the gap.
# ⚠ RESTRICTION (PR #442 r1 m3): an Item cell can NEVER contain `⟦` or `⟧` outside its one trailing
# marker — not even quoted in inline code, and a single such row refuses the whole page. To document
# the syntax in a row, put the example in its Status cell. Skipping backticked spans was rejected: it
# would be a second grammar inside this one.
KINDS = ("story", "task", "defect")
KIND_MARK = re.compile(r"\s*⟦([^⟦⟧]*)⟧\s*$")
PARENT_FIELD = re.compile(r"part of: backlog #(\d+)|epic: ([a-z0-9]+(?:-[a-z0-9]+)*)")


def kind_mark(item: str, num: str) -> tuple[str, str | None, list[tuple[str, object]]]:
    """PURE. (the item text WITHOUT its marker, kind or None, parents). A missing marker is kind None —
    REPORTED by `missing_kind_notes`, never guessed. ⛔ REFUSED (ShapeError, naming the row): an
    unknown kind, a marker without `kind:` first, a field that is not `part of: backlog #N` or
    `epic: <anchor>`, and a `⟦` or `⟧` left in the text (a marker that is not the cell's ending)."""
    m = KIND_MARK.search(item)
    if not m:
        if "⟦" in item or "⟧" in item:
            raise ShapeError(f"row {num}: a ⟦…⟧ marker must END the Item cell — {item[-60:]!r}")
        return item, None, []
    fields = [f.strip() for f in m.group(1).split("·")]
    head = fields[0]
    if not head.startswith("kind:"):
        raise ShapeError(f"row {num}: the marker must start `kind:` — {m.group(0).strip()!r}")
    kind = head[len("kind:"):].strip()
    if kind not in KINDS:
        raise ShapeError(f"row {num}: unknown kind {kind!r}; a row is one of {', '.join(KINDS)}")
    parents: list[tuple[str, object]] = []
    for f in fields[1:]:
        pm = PARENT_FIELD.fullmatch(f)
        if not pm:
            raise ShapeError(f"row {num}: {f!r} is not `part of: backlog #N` or `epic: <anchor>`")
        parents.append(("backlog", int(pm.group(1))) if pm.group(1) else ("epic", pm.group(2)))
    rest = item[:m.start()]
    if "⟦" in rest or "⟧" in rest:
        raise ShapeError(f"row {num}: a second ⟦…⟧ marker in the Item cell")
    return rest.rstrip(), kind, parents


def missing_kind_notes(rows: list[dict]) -> list[str]:
    """PURE. One note per row with NO kind — reported on the page and by the features checker, never guessed."""
    return [f"row {r['num']} declares no kind — add `⟦kind: story|task|defect⟧` at the end of its "
            f"Item cell" for r in rows if r.get("kind") is None]


def parent_errors(rows: list[dict], anchors: set[str] | None) -> list[str]:
    """PURE. A parent link naming a row that does not exist or the row itself — and, when `anchors` is given, an
    `epic:` that is not in it. The page passes None (explain wave 2, cut E): it owns the rows, so it judges
    `part of: backlog` parents, and the side that owns the node names — the features checker, which passes its
    CURRENT, SETTLED slugs (a former `was:` slug and a `proposed:` one are left out, r3 F3) — judges `epic:`."""
    nums = {r["num"] for r in rows}
    out = []
    for r in rows:
        for k, v in r.get("parents") or []:
            if k == "backlog" and v == r["num"]:
                out.append(f"row {r['num']} names ITSELF as its parent")
            elif k == "backlog" and v not in nums:
                out.append(f"row {r['num']}: `part of: backlog #{v}` names a row that does not exist")
            elif k == "epic" and anchors is not None and v not in anchors:
                out.append(f"row {r['num']}: `epic: {v}` is not a current, settled node in docs/features.md")
    return out


TABLE_SCHEMAS = (
    ("#", "item", "touches", "size", "bundle", "status"),   # ## Items
    ("#", "item", "status"),                                 # ## Found during testing
)


# The first line of an item table: `| # |`. ONE pattern, read by `block_error`, `parse` and `read_backlog` (explain
# wave 2 Task 12), so "this file holds a backlog table" cannot mean two things.
ITEM_HEADER = re.compile(r"^\|\s*#\s*\|")


# Non-item tables a block may legitimately begin with — legends, keys. Measured 2026-10-27: the real
# `docs/backlog.md` has NONE (its only two table blocks are the item tables above), so this is empty
# on purpose. A block it names is not read for rows; a numbered line inside one still raises.
LEGEND_SCHEMAS: tuple[tuple[str, ...], ...] = ()


def block_error(first: str, section: str) -> str | None:
    """PURE. Why a table BLOCK — a maximal run of lines starting with `|` — may not begin with
    `first`, or None when `first` is a declared header (an item schema's `| # |`, or a legend).

    ⛔ backlog #381 r4, Codex X1, and the CLASS three rounds entered by three routes: a row that
    master's positional read saw and this parser loses. Rounds 2 and 3 closed a misspelled header
    and an unread decorated row UNDER a `| # |` header; round 4 put the decorated row under a
    header that is not `| # |` at all (`| No |`), or under none, where `header` is never live and
    the row was skipped before `unread` could see it. So every block must BEGIN with a declared
    header, and an undeclared or missing one names the block's first line.

    ⚠ FENCES ARE NOT SPECIAL, deliberately: `parse` already reads a fenced table as real rows (see
    its fence note), and master's features checker read a fenced row too, so skipping fenced blocks
    here would be the one way to make master red and this green. `docs/backlog.md` has 0 fences."""
    if ITEM_HEADER.match(first):
        return None                     # an item header; `header_error` checks its columns
    cells = tuple(" ".join(c.strip().lower().split()) for c in CELL_SPLIT.split(first)[1:-1])
    if cells in LEGEND_SCHEMAS:
        return None
    return (f"a table block under `## {section}` begins with {first.strip()[:70]!r}, which is not a "
            f"declared header — every table in docs/backlog.md must open with `| # | Item | … |` "
            f"(or a legend named in LEGEND_SCHEMAS); a block with no header, or another one, hides "
            f"its rows from every reader")


def header_error(header: list[str], section: str) -> str | None:
    """PURE. Why a `| # |` header is not a declared schema, or None when it is one."""
    if tuple(" ".join(c.split()) for c in header) in TABLE_SCHEMAS:
        return None
    return (f"the table under `## {section}` has header {' | '.join(header)!r}, which is not a "
            f"declared backlog table — expected one of: "
            + "; ".join(" | ".join(t) for t in TABLE_SCHEMAS))


DELIMITER_CELL = re.compile(r"^:?-+:?$")


def is_delimiter(line: str) -> bool:
    r"""The `|---|---|` rule under a table header — decided CELL BY CELL.

    ⚠ THREE SPELLINGS OF THIS HAVE BEEN WRONG, each in its own direction, so the rule is GFM's
    rather than a regex over the whole line:
      * `^\|[\s:|-]+\|$` accepted `| | | |` and `| : | : |` — a half-typed row read as a
        delimiter and dropped in silence (r1 M-3);
      * anchoring on `\|$` rejected `|---|---|---`, a valid delimiter with its outer pipe omitted,
        and reported a healthy file (r2 M-1);
      * one hyphen ANYWHERE in the line accepted `| : | - | : |`, whose first cell is not a
        delimiter cell at all (r3, Codex).
    ⛔ ONE hyphen per cell, not three. Three is a convention; GFM's delimiter cell is optional
    colon, one or more hyphens, optional colon — so `|-|-|-|` and `| - | - | - |` are real
    delimiters, and reporting them would be the cry-wolf failure backlog #92 is filed about."""
    s = line.strip()
    # ⚠ A PIPE IS REQUIRED. `---` on its own is a horizontal rule, and without this it satisfied
    # every cell test and consumed a table's delimiter slot.
    if "|" not in s:
        return False
    # ⚠ No `bool(cells)` guard: `str.split` never returns an empty list (verified over "", "|",
    # "||", " | "), so it could not be False and read as a guarded case that was not one (r4 L-2).
    return all(DELIMITER_CELL.match(c.strip()) for c in s.strip("|").split("|"))


def row_ish(line: str) -> bool:
    """Could a reader have meant this line as a row of the table it sits in?

    ⛔ THE TEST IS THE PREFIX LENGTH, and both obvious alternatives are measured failures.
    `startswith("|")` misses `⭐| 5 | … |` — a decoration one character to the LEFT of the one
    #110 is filed about. "Contains a pipe" reports this file's own house style back at it:
    `> paragraphs of literal `|` on GitHub …` is real prose in `docs/backlog.md` and was being
    called a lost backlog item (r3, both halves).

    A decoration on a number cell is a character or two — `⭐`, `#3`, `- `, an indent. Prose that
    merely mentions a pipe has whole words in front of it. Three characters is the line between
    them, and it is a JUDGEMENT — so BOTH SIDES OF THE BOUNDARY are pinned at 3 and at 4, not at 3
    and at 24. r4 measured that sentence false in the upward direction: the negative case used a
    whole sentence, so raising the limit to 20 changed nothing anyone could see."""
    # ⚠ THE ORIGINAL LINE, not the stripped one (r4, Codex). Stripping first meant a four-space
    # indented pipe line was reported — and four spaces in Markdown is a CODE BLOCK, so that line
    # was never going to be a table row. The docstring and the code disagreed and the code was the
    # wrong one of the two. One leading space, which IS one of #110's decorations, is index 1.
    i = line.find("|")
    return 0 <= i <= 3


def report_run(rows: list[dict], unread: Sequence[str], data: PageData) -> None:
    """Everything a completed run says on the terminal, in one place, for BOTH success arms.

    ⛔ IT EXISTS BECAUSE THE ARMS DISAGREED, and the case that caught it is in this file's own
    suite. `main` succeeds two ways — with an Ask tray and without one — and the no-tray arm
    returned before ANY of the drift notes were printed. So a run that had already gone wrong once
    (no tray) also silently dropped the GROUPS and DEPENDS drift warnings, and the reader
    got the smaller half of the truth exactly when they needed the larger one. This is r1 finding
    M-1's shape a third time; the answer is one function rather than a third copy of the block.

    ⚠ The ⚠ prefix is the existing channel: `explainer-serve._regenerate` collects those lines into
    the Refresh button's warning, and the backlog regen hook keeps each ⚠ line with its three-space
    continuations."""
    report_unread(unread)
    for note in drift_notes_for(rows, unread, data=data):
        print(f"⚠  {note}")


def report_explainers(notes: Sequence[str]) -> None:
    """backlog #475: each explain-page note as a ⚠ line, the channel `explainer-serve._regenerate` collects."""
    for note in notes:
        print(f"⚠  explain pages: {note}")


def report_unread(unread: Sequence[str]) -> None:
    """PRINT the unread report. One ⚠ line, then indented detail.

    ⛔ MODULE LEVEL, not a closure inside `main`, and r2 finding H-2 is why: as a closure nothing
    could call it, so a mutation that marked EVERY line with ⚠ — reverting r1's M-2 fix outright —
    left the suite at 110/110. `explainer-serve` collects the ⚠ lines and cuts the join at 400
    characters, so marking all of them spends the whole budget and pushes the other warnings out of
    the Refresh button. The indent is the shape the Ask-tray failure above already uses, and
    the backlog regen hook keeps an indented line that follows any ⚠ line."""
    for n, line in enumerate(unread_note(unread)):
        print(f"⚠  UNREAD: {line}" if n == 0 else f"   UNREAD: {line}")


def unread_note(unread: Sequence[str]) -> list[str]:
    """Display lines for rows the parser could not read — EMPTY when there were none. Line 0 is a
    SUMMARY that must stand alone; everything after it is detail.

    ⚠ It QUOTES each line rather than counting them. A bare count tells a reader that something is
    missing from the page and gives them no way to find it; this file has already paid for an
    unactionable warning once (r2 finding R2-9, three runs before anyone learned why the Ask tray
    had gone).

    ⛔ WHY LINE 0 IS SHORT, AND WHY THE PREFIX IS NOT IN HERE — r1 finding M-2, MEASURED TWICE.
    `explainer-serve` joins every line starting with ⚠ and cuts the join at 400 characters. The
    first fix folded the remedy into the summary to save it from the cut; measured, that made the
    summary 230 characters, took the note to 585, and left 2 of 6 warnings in the Refresh button —
    the same displacement the finding was about, one round later. So the two channels get different
    amounts: `main` marks ONLY line 0 with ⚠, the rest goes out indented, and the page box — which
    has no budget at all — renders every line. The `UNREAD:` prefix is added by each channel, so
    the string this returns is not a format anybody else has to parse."""
    if not unread:
        return []
    shown, extra = unread[:3], len(unread) - 3
    return [f"{len(unread)} line(s) in docs/backlog.md sit inside a table and were not read — "
            f"no card here, and on no count"] + \
           [ln.strip()[:110] + ("…" if len(ln.strip()) > 110 else "") for ln in shown] + \
           ([f"… and {extra} more"] if extra > 0 else []) + \
           ["a row must start with `|` and its number cell must be a bare integer — "
            "no ⭐, no #, no leading space"]


OPEN_MARKS = "🔴🟠🟡🟢⏳"     # a Status cell's open markers: severity and pending (agenda-row-state r1 C2)


def status_closed(status: str, sev: str) -> bool:
    """PURE (agenda-row-state r1 C2). A row is closed when its Status cell carries ✅ — EXCEPT a cell that names an
    open marker (🔴🟠🟡🟢⏳) BEFORE its first ✅, under an Item cell that does not lead with ✅ either: that is a
    PARTLY-DONE cell whose ✅ ticks a finished half (`🟡 PARTLY DONE — items (1)-(4) ✅ …`), and it is open. A
    cell that opens `🟠 OPEN …` and later says `✅ **FIXED …**` under a `✅ (was 🟠)` Item cell stays closed: the
    Item cell says done (eight live rows on 2026-11-20 have that shape; none changes its reading under this rule).
    WHY THE FIRST MARK: the backlog writes a row's NEWEST state at the FRONT of its Status cell and keeps the history
    after it (`✅ **DONE …** … PREVIOUSLY: 🟠 STILL OPEN …`), so a ✅ later in the cell is history, not state, and no
    clause here reads one (Phase 6, docs/reviews/architecture-review-2026-11-20-backlog-closed-rule.md: the r2 clause
    that did — a ✅ before a capitalised FIXED/CLOSED/… anywhere — was reverted after it closed reopened rows).
    ⚠ BOUND: a cell written oldest-first under an Item cell with no marker (`🟢 FILED …; ✅ FIXED …`) reads OPEN.
    Its cure is to write the closure FIRST (`✅ FIXED … — FILED …`), or to lead the Item cell with ✅; 0 of 636 live
    rows and 0 of 352 historical versions of the file read differently under the reverted clause."""
    if "✅" not in status:
        return False
    first = next((c for c in status if c == "✅" or c in OPEN_MARKS), "✅")
    return first == "✅" or sev == "done"


def parse(lines: Sequence[str], unread: list[str] | None = None) -> list[dict]:
    """Rows, in file order. Pass `unread` to also collect the lines this REFUSED TO READ.

    ⚠ AN OUT-PARAMETER, deliberately, and the alternative was measured against it: returning a
    tuple would rewrite eleven call sites, and a separate walker that re-derived "am I inside a
    table with a header" would be a second implementation of one rule — which this repo has
    watched drift into fabricating text on a live page. There is ONE walk. What the caller gets is
    the same walk's other half.

    ⛔ WHAT MAKES THIS NOT SELF-REFERENTIAL (backlog #110, portable-practices §21). The dropped
    lines are recognised from the FILE'S OWN TEXT — a line inside a table block that this walk did
    not read, decided from the line itself and never from the parse result — so the expectation and
    the subject no longer share a source. The completeness case in
    the suite below was blind precisely because both of its sides came out of this function."""
    rows: list[dict] = []
    header: list[str] = []
    section = ""
    # ⚠ NOT "the line after the header" — r3 finding M-2. A decorated row sitting between the
    # header and the delimiter consumed that one-line window, so the GENUINE delimiter one line
    # later was reported too, carrying a remedy ("the number cell must be a bare integer") that is
    # nonsense about `|---|---|---`. A false warning stapled to a real one is how a reader learns
    # to skim the box. The window is now "until this table has had its delimiter".
    seen_delimiter = False
    # ⛔ FENCE TRACKING WAS HERE IN r1 AND IS REVERTED (r2, Codex) — the reason is WHERE the fix
    # lived. Skipping ``` regions was meant to stop a false POSITIVE in the report; implemented in
    # this walk it also changed what `parse` READS, so its own bugs deleted real rows: `~~~` and
    # indented fences were not recognised at all, and an UNCLOSED fence silently dropped 61 of 110
    # rows. Trading "the warning is noisy" for "rows disappear" is a bad trade, and `docs/backlog.md`
    # has 0 fences today, so the trade bought nothing. A fenced example table is therefore still
    # READ as real rows — pre-existing, older and worse than the noise beside it, and its own slice.
    in_block = False
    for line in lines:
        starts_block = line.startswith("|") and not in_block
        in_block = line.startswith("|")
        if starts_block:
            why = block_error(line, section)
            if why:
                raise ShapeError(why)
        if line.startswith("## "):
            # ⚠ `seen_delimiter` is NOT reset here (r4 L-3): `header` is emptied, and nothing is
            # reported while `header` is falsy, so this reset could be removed with the suite
            # green. The `| # |` branch below is the one that carries the rule, and the input
            # that proves it is a file with TWO item tables — which `docs/backlog.md` is.
            section, header = line[3:].strip(), []
            continue
        if ITEM_HEADER.match(line):
            header = [c.strip().lower() for c in CELL_SPLIT.split(line)[1:-1]]
            why = header_error(header, section)
            if why:
                raise ShapeError(why)
            seen_delimiter = False
            continue
        if not re.match(r"^\|\s*\d+\s*\|", line):
            # ⭐ backlog #110. This branch used to be a bare `continue` — the ONE path out of this
            # function that lost a row without saying so. Its sibling (a width that disagrees with
            # the header) has raised since day one; this one dropped ⭐-, #- and space-decorated
            # rows in silence, and the page's completeness invariant could not see it.
            #
            # ⛔ THE GATE IS `header`, WHICH IS THE GATE THE READ BRANCH BELOW USES, and r3's
            # Blocking is why it has to be. r1 gated here on `header` too; r2 narrowed it to a
            # contiguous block, to stop a legend table in the same section reporting healthy rows.
            # MEASURED in r3: reading never narrowed with it. A row is read wherever `header` is
            # live, so between the end of the block and the end of the section a plain
            # `| 111 | … |` was READ ONTO THE PAGE while `| ⭐111 | … |` was dropped in silence —
            # #110's defect verbatim, with this branch's own ratchet green over it.
            #
            # r1's false positives are answered by the FILTER instead. A legend row IS still
            # reported, and that is right rather than noise: where `header` is live,
            # `| 5 | Bundle E |` in a legend is read as item 5 or raises on its width, so a second
            # table there is a hazard and saying so is the service.
            if not header:
                continue
            if not seen_delimiter and is_delimiter(line):
                seen_delimiter = True
                continue
            if unread is not None and row_ish(line):
                unread.append(line)
            continue
        cells = [c.strip() for c in CELL_SPLIT.split(line)[1:-1]]
        if not header or len(cells) != len(header):
            raise ShapeError(f"row has {len(cells)} cells, header has {len(header)}: {line[:70]}")
        col = dict(zip(header, cells))
        # ⚠ A THIRD OUTCOME, and until r4's L-6 this file's own docstring said there were two.
        # A table whose width matches but whose column NAMES do not (`| # | Key | Note |`) reached
        # `main` as a bare `KeyError` traceback rather than its `REFUSED:` grammar, because the
        # handler catches `ShapeError` only. Raised as the sibling it is instead of widening the
        # handler, so the message names the columns. Pre-existing — `master` has the same two lines.
        missing = [c for c in ("#", "item", "status") if c not in col]
        if missing:
            raise ShapeError(f"header has no {', '.join(missing)} column: {line[:70]}")
        num, item, status = col["#"], col["item"], col["status"]
        item, kind, parents = kind_mark(item, num)

        sev, rest, was = "none", item, ""
        if item and item[0] in SEVERITY:
            sev, rest = SEVERITY[item[0]], item[1:].strip()
        # A closed row reads `✅ (was 🟡) **Title** — …`, and others carry different leading
        # decoration (a ⚠️, a renumbering note). Anchoring the title at position 0 failed on seven
        # rows and put literal `**` in the heading — found by reading the BUILT PAGE, not the source.
        w = re.match(r"\(was\s*(.+?)\)\s*", rest)
        if w:
            was, rest = w.group(1).strip(), rest[w.end():]
        m = re.search(r"\*\*(.+?)\*\*", rest[:400], re.S)
        title = m.group(1) if m and m.start() <= 60 else rest[:80]

        # backlog #471 (Decisions 5, 6): a PENDING row (none while no record exists) is read by today's rule, and
        # the pending test comes FIRST; every other row's state is its Status cell's first token, compared exactly
        # with the four values read from `_BS.STATUSES` at call time, and any other token, or none, is refused.
        pending = _BS.is_pending(int(num), line)
        if pending:
            state, prose, closed = None, status, status_closed(status, sev)
        else:
            tok = (status.split() or [""])[0]
            if tok not in _BS.STATUSES:
                found = f"`{tok[:40]}`" if tok else "nothing"
                raise ShapeError(f"backlog #{num}: its Status cell starts with {found}, which is not a status word; "
                                 f"begin the cell with one of these ({', '.join(_BS.STATUSES)}), then put a "
                                 "space before any other text")
            state = tok
            prose = status[len(tok):].lstrip()
            closed = state in _BS.CLOSED
        rows.append(dict(
            num=int(num), sev=sev, title=title, body=rest, section=section, was=was,
            touches=col.get("touches", ""), size=col.get("size", ""), bundle=col.get("bundle", ""),
            status=status, closed=closed, state=state, prose=prose, pending=pending, kind=kind, parents=parents,
            # ⚠ read, not inferred. The first version of this flag WAS an inference ("says MERGED
            # but has no ✅") and it fired on #46, #50 and #54 — all genuinely open, all merely
            # DESCRIBING a wrong closure. A derived flag that is wrong is worse than no flag.
            warned=("⚠" in status),
        ))
    return rows


def _batch_blob(stream: BinaryIO, name: bytes) -> tuple[bytes | None, bool]:
    """The next answer of `committed_versions`' batch read, which must be the one for `name` -> (the blob, or None when
    it is not one whole blob; whether the next answer can be read). Git writes `<name> <type> <size>`, that many bytes
    and one newline, or `<name> missing`. Any other shape (another name, a line that is no header, a body cut short, a
    byte that is not that newline) leaves the reader at an unknown place in the output, where a line of the file could
    pass for a header, so nothing after it may be read."""
    said, _, answer = stream.readline().partition(b" ")
    if said != name:
        return None, False
    head = re.fullmatch(rb"([a-z]+) (\d+)\n", answer)
    if head is None:
        return None, answer == b"missing\n"
    size = int(head[2])
    body = stream.read(size + 1)                             # the content, then the one newline git adds
    whole = body[size:] == b"\n"
    return body[:size] if whole and head[1] == b"blob" else None, whole


def committed_versions(entries: Sequence[tuple[str, int]]) -> Iterator[tuple[str, int, str]]:
    """`docs/backlog.md` at each (sha, unix_ts), in the order given, as (sha, unix_ts, text).

    ONE `git cat-file --batch` for all of them (backlog #1045): a `git show` per commit was 525 processes, and it grew
    with every commit. A version the batch does not answer is asked of `git show`, which decides as it always did: the
    file's text, or no version there. One text is held at a time; all 525 together were 2.5 GB.

    Each object is sent as its name twice: git looks up the first and `%(rest)` prints the second back, so an answer
    says which object it is for. A missing object is answered with the name either way."""
    if not entries:
        return
    with tempfile.TemporaryFile() as asked:                  # a file, not a pipe: both ends of a pipe could fill
        asked.write("".join(f"{sha}:docs/backlog.md {sha}:docs/backlog.md\n" for sha, _ in entries).encode())
        asked.seek(0)
        batch = subprocess.Popen(["git", "-C", str(REPO), "cat-file",
                                  "--batch=%(rest) %(objecttype) %(objectsize)"], stdin=asked,
                                 stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
        in_step = True
        try:
            for sha, ts in entries:
                name = f"{sha}:docs/backlog.md".encode()
                blob, in_step = _batch_blob(batch.stdout, name) if in_step else (None, False)
                if blob is None:
                    one = subprocess.run(["git", "-C", str(REPO), "show", f"{sha}:docs/backlog.md"],
                                         capture_output=True)
                    if one.returncode != 0:
                        continue
                    blob = one.stdout
                yield sha, ts, io.TextIOWrapper(io.BytesIO(blob)).read()     # decoded as `text=True` decodes
        finally:
            batch.stdout.close()
            batch.kill()
            batch.wait()


def with_working(versions: Iterable[tuple[str, int, str]], working_text: str) -> Iterator[tuple[str, int, str]]:
    """`versions`, then the working copy when it differs from the last of them; nothing when there are none."""
    last = None
    for version in versions:
        last = version[2]
        yield version
    if last is not None and last != working_text:
        yield "working", int(BACKLOG.stat().st_mtime), working_text


def attach_history(rows: list[dict], working_text: str) -> None:
    """Hang each row's change history off it, in place. Impure by design — it shells out to git.

    THE WORKING COPY IS THE LAST VERSION. An edit that has not been committed is still a change the
    reader wants to see; keying only off commits would show the page as unchanged immediately after
    the edit that changed it, which is the exact staleness this feature exists to remove. It is
    appended only when it actually differs from HEAD, so a clean tree produces no phantom entry."""
    log = subprocess.run(["git", "-C", str(REPO), "log", "--format=%H %ct", "--",
                          "docs/backlog.md"], capture_output=True, text=True)
    entries = [(sha, int(ts)) for sha, ts in (ln.split() for ln in log.stdout.splitlines() if ln.strip())]
    entries.reverse()                                       # git logs newest first; walk forwards
    hist = changes_from_versions(with_working(committed_versions(entries), working_text))
    live = rows_of(working_text)
    for r in rows:
        h = hist.get(r["num"])
        # `raw` is the CURRENT row text, so the diff compares like with like — the same
        # whole-row form `prev` was captured in, not the parsed-out body.
        r["hist"] = dict(h, raw=live.get(r["num"], "")) if h else None


# ─── the Bundle cell — ONE owner, three readers ─────────────────────────────────────────────────
# ⛔ backlog #381. `bundle_tags` used to be the only reader that understood this cell; the features
# page compared the RAW string (`r["bundle"] in n.areas`) and the features checker collected raw strings
# too, so `docs/features.md` had to list `(cloud/money)` AND `(cloud / money)` and a row could carry
# ONE tag. Every reader now goes through `cell_tags`: this page for its filter and chips,
# `gen-features-page` for which node a row lands under, the features checker for what is "in use".
#
# THE GRAMMAR. A cell is one or more `(tag)` groups separated by whitespace and/or commas —
# `(tooling) (comprehensibility)`, `(cloud/money), (tooling)`. Inside a group a slash is a family,
# as it always was. Parentheses delimit, rather than a comma or a space, because 49 rows already
# write a space INSIDE a tag (`(test infra)`, `(concurrency safety)`, `(process / deliverable #2)`)
# and every one of them had to keep its meaning — a whitespace grammar would have split them all.
TAG_SENTINELS = {"", "—", "-", "Item"}
TAG_GROUP = re.compile(r"\(([^()]*)\)")
# ⛔ NO `|` INSIDE A GROUP, escaped or not (backlog #381 r1, Codex M1 = Claude m5). The card joins
# `data-tags` with `|` and the filter script splits on it, so `(a \| b)` would be offered as a filter
# that matches nothing. Refused here, so such a cell is MALFORMED and reported like the others.
TAG_CELL = re.compile(r"^\(([^()|]*)\)(?:[\s,]*\(([^()|]*)\))*$")


def normalise_tag(raw: str) -> str:
    """PURE. One tag in its comparable form: lowercase, runs of space collapsed, ` / ` between
    levels, one pair of outer parentheses dropped. `(Cloud/ money)` and `cloud / money` are equal."""
    parts = [" ".join(x.lower().split()) for x in raw.strip().strip("()").strip().split("/")]
    return " / ".join(x for x in parts if x)


def cell_tags(raw: str) -> tuple[list[str], bool]:
    """PURE. `(leaf tags, malformed)` — the tags the cell WRITES, in cell order, each normalised.

    `—`, `-`, an empty cell and the `Item` header are no tags. ⛔ A MALFORMED CELL IS NOT DROPPED
    AND NOT REFUSED HERE: anything that is not a run of `(…)` groups — `cloud`, `(a) (b`, `x (y)` —
    is read as ONE tag by the pre-#381 rule (outer parens stripped, slash still a family) and
    flagged. Not dropped, because a row with no tag falls out of every feature and every filter
    but `untagged`, which is a silent loss. Not refused, because the owner ruled 2026-09-09 that a
    page refuses to refresh over drift is worse than a page that SAYS it drifted
    (`sanitise_groups`). The flag is what makes it loud: this page lists the row in its drift box,
    and the features checker — the CI gate over the same cell — FAILS on it."""
    s = (raw or "").strip()
    if s in TAG_SENTINELS:
        return [], False
    if TAG_CELL.match(s):
        out: list[str] = []
        empty = False
        for g in TAG_GROUP.findall(s):
            if g.strip() and g.strip() in TAG_SENTINELS:
                continue                    # `(—)`: a group that says "no tag", by design
            t = normalise_tag(g)
            if not t:
                # ⛔ AN EMPTY GROUP IS MALFORMED, not silently nothing (backlog #381, the DEFER
                # termination probes): `()`, `( )` or `( / )` names no tag and no sentinel. Dropping
                # it in silence made master's gate red (it read `()` as an area no node claims) and
                # this one green. The other groups' tags are still returned.
                empty = True
                continue
            if t not in out:
                out.append(t)
        return out, empty
    legacy = s.strip("()").strip()
    t = "" if legacy in TAG_SENTINELS else normalise_tag(legacy)
    return ([t] if t else []), True


def tag_lineage(tag: str) -> list[str]:
    """PURE. `cloud / money` → `["cloud", "cloud / money"]`: the tag and every family above it."""
    parts = tag.split(" / ")
    return [" / ".join(parts[:k + 1]) for k in range(len(parts))]


def nearest_claim(tag: str, areas) -> str | None:
    """PURE. The area in `areas` (normalised tags) that CLAIMS `tag`: the longest one that equals it
    or is a family above it. `None` when nothing does.

    ⚠ NEAREST, not ANY. `docs/features.md` has a node for `(cloud)` and another for
    `(cloud/money)`; under "any ancestor matches" every money row would also land under the
    `(cloud)` node, and "claimed by exactly one node" would stop being true of a single tag.
    Nearest keeps each tag with one node, and still lets an UNCLAIMED leaf (`cloud / new`) fall
    to its family's node instead of to nowhere."""
    best = None
    for a in areas:
        if (tag == a or tag.startswith(a + " / ")) and (best is None or len(a) > len(best)):
            best = a
    return best


def bundle_tags(raw: str) -> list[str]:
    """PURE. The Bundle cell as the FILTER tags it assigns: every leaf and every family above it.

    A slash is a family, so `(cloud/money)` assigns BOTH `cloud` and `cloud / money`: asking for
    `cloud` must find the money, test, UX, security, quality and frontend items too, which was
    the whole complaint that prompted this ("I could not see backlogs in bundle such as
    Comprehensibility"). Several groups assign the union, each tag once. An untagged row gets
    `untagged` rather than nothing, because a filter option with no name cannot be chosen, and a
    row with no tag must still be reachable.
    """
    out: list[str] = []
    for leaf in cell_tags(raw)[0]:
        for t in tag_lineage(leaf):
            if t not in out:
                out.append(t)
    return out or ["untagged"]


def malformed_tag_errors(rows: list[dict]) -> list[str]:
    """PURE. One drift note naming every row whose Bundle cell `cell_tags` had to guess at."""
    bad = sorted(r["num"] for r in rows if cell_tags(r.get("bundle", ""))[1])
    if not bad:
        return []
    return [f"rows whose Bundle cell is not a run of `(tag)` groups: {bad} — each is read as ONE "
            f"tag; write every tag in its own parentheses, e.g. `(tooling) (comprehensibility)`"]


def bundle_options(rows: list[dict]) -> list[tuple[str, int, int]]:
    """PURE. `(tag, open_count, total_count)`, commonest first then alphabetical.

    DERIVED FROM THE ROWS, never a hand-kept list — the mistake a hand-kept grouping makes (the data file's
    `groups`, once the `GROUPS` literal), and the one that froze this page for five days. A tag that stops being used disappears from the control by
    itself; a new one appears the first time it is written in the table.

    ⚠ BOTH COUNTS, and that is not padding. The list defaults to showing OPEN items, so a label
    reading `comprehensibility (26)` sits above 10 visible rows — measured 2026-09-09, and a count
    that disagrees with what the reader then sees is the same class of quiet wrongness this page
    exists to remove. Showing `10 open · 26 total` is true under either filter.
    """
    opens: dict[str, int] = {}
    totals: dict[str, int] = {}
    for r in rows:
        for tag in bundle_tags(r.get("bundle", "")):
            totals[tag] = totals.get(tag, 0) + 1
            if not r.get("closed"):
                opens[tag] = opens.get(tag, 0) + 1
    return sorted(((k, opens.get(k, 0), v) for k, v in totals.items()),
                  key=lambda kv: (-kv[1], -kv[2], kv[0]))


def sanitise_groups(groups: list, open_nums: set[int]) -> tuple[list, list[str]]:
    """PURE. GROUPS as it can safely be RENDERED, plus what had to be corrected to get there.

    ⛔ THIS REPLACES A REFUSAL, BY THE USER'S DECISION 2026-09-09: *"refusing refresh is not
    appropriate"*. The old behaviour raised `ShapeError` when GROUPS named an item that is no
    longer open, or named one twice. Both are real drift and both are worth SAYING — but neither
    makes the page assert anything false, because the remedy in each case is to show LESS:

      * an item that is no longer open is dropped from its group (it still renders in the
        closed list, from the row itself);
      * an item claimed by two groups is kept in the first and dropped from the second.

    The page always builds. A stale grouping now costs a warning, not the whole view — which is
    the trade the five-day freeze settled: the page frozen at 2026-09-04 told its reader nothing,
    while a page with one group slightly out of date would have told them almost everything.
    """
    notes, seen, out = [], set(), []
    dropped_closed: list[int] = []
    dropped_dupe: list[int] = []
    for title, framing, falsifier, nums in groups:
        kept = []
        for n in nums:
            if n not in open_nums:
                dropped_closed.append(n); continue
            if n in seen:
                dropped_dupe.append(n); continue
            seen.add(n); kept.append(n)
        out.append((title, framing, falsifier, kept))
    if dropped_closed:
        # ⚠ "no longer open" is an INFERENCE from absence, and r2 finding H-1 measured it stating
        # something false: three rows the parser could not read left `open_nums`, and this line
        # then announced they had closed. `sanitise_groups` cannot see the unread list — it is pure
        # over the numbers it is given — so the caller qualifies the sentence instead. See `build`.
        notes.append(f"GROUPS still names {len(dropped_closed)} item(s) that are no longer open: "
                     f"{sorted(set(dropped_closed))} — dropped from their group for this build")
    if dropped_dupe:
        notes.append(f"item(s) claimed by more than one group: {sorted(set(dropped_dupe))} — kept "
                     f"in the first group only")
    return out, notes


# backlog #471 Task 5: the page's state filter. A pending row's card says today's reading, `undecided-closed` or
# `undecided-open` (the absence of a status word, not a fifth value); the closed filter keeps the closed value and the
# pending rows that read closed today. ONE rule: `state_shown` here, `state_shown_js` the page's copy built from the same
# set, emitted once between marker comments (case 5.2 runs it under `node`). `undecided-closed` leaves in Task 7.
# status-s2 r1 (Claude L4): a FUNCTION, so `_BS.CLOSED` is read at call time (Decision 1), never bound at import.
def shown_closed() -> frozenset:
    return _BS.CLOSED | {"undecided-closed"}


def _rule_words(closed: bool) -> str:
    """The footer's rule, worded from `_BS.STATUSES` (never a second statement of the four values): the values that
    are closed (or open), each in `<code>`, joined as prose, with `is`/`are`."""
    ws = [f"<code>{v}</code>" for v in _BS.STATUSES if (v in _BS.CLOSED) == closed]
    return (", ".join(ws[:-1]) + " and " + ws[-1] if len(ws) > 1 else ws[0]) + (" are" if len(ws) > 1 else " is")
def state_shown_js() -> str:
    return ("function stateShown(filter, state){ var closed = %s.indexOf(state) >= 0; "
            "return filter === 'all' || (filter === 'closed') === closed; }" % json.dumps(sorted(shown_closed())))


def state_shown(filter_: str, state: str) -> bool:
    """PURE. Does the state filter `filter_` (`open`, `closed` or `all`) keep a card whose `data-state` is `state`?"""
    return filter_ == "all" or (filter_ == "closed") == (state in shown_closed())


def card_state(r: dict) -> str:
    """PURE. A card's `data-state`: the row's status word, or for a pending row today's reading, `undecided-closed` or
    `undecided-open`. (`parse` refuses a non-pending row with no word, so a parsed row always has one; the fallback
    reads a hand-built row by `closed`.)"""
    if r.get("pending"):
        return "undecided-closed" if r["closed"] else "undecided-open"
    return r.get("state") or ("done" if r["closed"] else "open")


def contradiction_errors(rows: list[dict]) -> list[str]:
    """PURE. Rows whose two statements of closed-ness DISAGREE.

    ⛔ THIS EXISTS BECAUSE THE DISAGREEMENT USED TO BE A `KeyError`. Closed-ness is written
    in TWO cells — the Item cell's leading ✅ marker (which `SEVERITY` maps to "done") and the
    Status cell (which `closed` reads, deliberately, see `parse`). When a row carries the marker
    but the Status cell does not, the row is OPEN with severity "done", and the sort's
    `order[r["sev"]]` has no such key. MEASURED 2026-09-09 on rows 81, 82, 98 and 99: a bare
    `KeyError: 'done'` traceback, and — because nothing CALLS this generator — a page frozen
    since 2026-09-04 with no reader able to tell.

    A crash and a refusal are not the same thing. A refusal names the rows and says what to do;
    a traceback says a dict lookup failed. This turns the one into the other. It does NOT pick
    a winner between the two cells: which one is authoritative is a design question, and a
    generator is the wrong place to settle it.
    """
    # backlog #471 Task 5: PENDING rows only. A row with a status word is closed by its word, and an Item cell that
    # leads with ✅ on such a row is check-docs' refusal (`backlog_marker_errors`), not this one.
    bad = sorted(r["num"] for r in rows if r.get("pending") and not r["closed"] and r["sev"] == "done")
    if not bad:
        return []
    return [f"rows carry a ✅ marker while their Status cell does not, so they are open and done "
            f"at once: {bad} — add the ✅ to the Status cell (the cell `closed` reads), or drop "
            f"the marker"]


# ─── rendering ──────────────────────────────────────────────────────────────────────────────────

def drift_notes_for(rows: list[dict], unread: Sequence[str] = (), *, data: PageData) -> list[str]:
    """Everything the page and the terminal both say about drift — ONE list, built once.

    ⛔ IT EXISTS BECAUSE THE TWO CHANNELS DISAGREED (r3 finding H-3). `build` post-processed
    `sanitise_groups`' output and `main` did not, so the page said *"…or could not be READ this
    run"* and the terminal said the flat, false *"no longer open"* — about an item that is open.
    The terminal is the channel the backlog regen hook surfaces at the moment
    someone types the decorated row, so the reader most likely to act got the wrong sentence and
    the reader who may never open the page got the right one. That was exactly backwards.

    ⚠ THE QUALIFICATION COVERS BOTH FAMILIES, not one (r3 finding H-1). `sanitise_groups` and
    `depends_errors` BOTH decide from `open_nums`, and an unread row has already left it — so both
    of them infer "closed" from an absence the unread row itself caused. Qualified rather than
    suppressed: the drift underneath may be real, and hiding it would trade a false sentence for a
    missing one."""
    open_nums = {r["num"] for r in rows if not r["closed"]}
    notes = contradiction_errors(rows)
    notes += malformed_tag_errors(rows)
    notes += missing_kind_notes(rows)
    notes += sanitise_groups(data.groups, open_nums)[1]
    notes += [f"DEPENDS: {e}" for e in depends_errors(data.depends, data.roots, open_nums)]
    if not unread:
        return notes
    return [n + " — or could not be READ this run; see the incomplete-view box"
            if ("no longer open" in n or "is not an open item" in n) else n
            for n in notes]


def attach_explainers(rows: list[dict], found: dict) -> list[str]:
    """PURE. Set `r["explained"]` (a list of page names, sorted, possibly empty) on every row from
    `found`'s `("backlog", N)` entries (`page_markup.subject_pages`' shape), and return one sentence per such entry
    whose N is no row. An entry of any other kind is neither attached nor reported: the backlog page links back only
    a `backlog #N` subject (`page_markup.SUBJECT_HOME`)."""
    by_num = {str(r["num"]): r for r in rows}
    for r in rows:
        r["explained"] = []
    unplaced: list[str] = []
    for (kind, key), pages in sorted(found.items()):
        if kind != "backlog":
            continue
        row = by_num.get(key)
        if row is None:
            unplaced.append(f"{', '.join(pages)}: declares subject backlog #{key}, which is no "
                            f"row of docs/backlog.md, so no card links it")
            continue
        row["explained"] = sorted(row["explained"] + list(pages))
    return unplaced


def card(r: dict, data: PageData) -> str:
    sev = "done" if r["closed"] else r["sev"]
    flag = ('<span class="flag" title="This row&#39;s own Status cell carries a warning — read it '
            'before trusting any summary of this item">&#9888; see status</span>') if r["warned"] else ""
    meta = "".join(
        f'<span class="chip"><b>{lbl}</b>{md(val)}</span>'
        for lbl, val in (("was ", r["was"]), ("touches ", r["touches"]), ("size ", r["size"]))
        if val and val not in {"—", "-"})

    # THE TAGS ARE SHOWN, not merely filterable — the user asked for both, and a filter over a
    # value the card never displays is a control with no referent. Only the LEAVES are drawn: an
    # item tagged `cloud / money` shows one chip, while `data-tags` still carries `cloud` so the
    # family filter finds it. Drawing both would put "cloud" on the card twice and say nothing
    # extra. A row with several tags draws one chip per tag it WRITES (backlog #381).
    # backlog #394: the row's KIND, and its declared parents — a row as a link to its card; an epic as plain marked
    # text (explain wave 2, cut E): this page does not read the node tree, so it cannot know the name is a node.
    kindchip = (f'<span class="chip kind k-{html.escape(r["kind"])}"><b>kind </b>{html.escape(r["kind"])}'
                f'</span>' if r.get("kind") else "")
    parentlinks = "".join(
        f'<span class="chip parent"><b>part of </b><a href="#i{v}">backlog #{v}</a></span>' if k == "backlog"
        else f'<span class="chip parent"><b>epic </b><span class="epic-slug" title="{EPIC_TITLE}">'
             f'{html.escape(str(v))}</span></span>'
        for k, v in r.get("parents") or [])
    tags = bundle_tags(r["bundle"])
    tagchips = "".join(
        f'<button class="tag" data-tag="{html.escape(tg)}" '
        f'title="show every item tagged {html.escape(tg)}">{html.escape(tg)}</button>'
        for tg in cell_tags(r["bundle"])[0])

    h = r.get("hist")
    # ⚠ VISIBLE, not silent. An item whose history could not be reconstructed — renumbered, or the
    # table restructured under it — must say so. Rendering it as "unchanged" would be the same
    # class of lie as a check that passes because it could not run.
    if h is None:
        stamp, attrs = '<span class="age unknown">history unavailable</span>', ' data-nohist="1"'
    else:
        stamp = (f'<span class="age" data-first="{h["first"]}" data-last="{h["last"]}">'
                 f'{_ago(h["last"])}</span>')
        attrs = f' data-first="{h["first"]}" data-changed="{h["last"]}"'

    # The same dependency marker rides on the card, not only in the group table — a deep link
    # (#i20) lands here, and "do not start this" is the one thing that must not be left behind.
    dep = ""
    if r["num"] in data.depends:
        rel, root, note = data.depends[r["num"]]
        lbl, why, css, _ = RELATIONS[rel]
        rootname = data.roots[root]["label"] if root in data.roots else f"#{root}"
        dep = (f'<div class="depbox d-{css}"><b>{lbl} {html.escape(rootname.lower())}</b>'
               f'<span>{html.escape(why)}</span>' + (f'<span>{note}</span>' if note else "")
               + '</div>')

    # backlog #475: the pages that explain this row, OUTSIDE the folded entry so the link shows without opening it.
    # Drawn on the meta line's own line: with none it is "", and the card is byte-for-byte what it was.
    explained = page_markup.explained_html(r.get("explained") or [])

    # backlog #471 Task 5: the row's status word as a chip; a PENDING row has none and says so with the `undecided`
    # badge — its own class, never `.badge` (the since-last-visit script writes into the first `.badge`).
    if r.get("pending"):
        statechip = ('<span class="undecided" title="this row has no status word yet: the owner has not answered '
                     'it, so it reads by the old rule">undecided</span>')
    else:
        statechip = f'<span class="chip state s-{html.escape(card_state(r))}"><b>status </b>{html.escape(card_state(r))}</span>'

    diff = ""
    if h and h.get("prev") is not None:
        diff = (f'<details class="diffbox"><summary>what changed in this entry</summary>'
                f'<div class="diff">{word_diff(h["prev"], h["raw"])}</div></details>')

    return f"""
<article class="item" data-sev="{sev}" data-kind="{html.escape(r.get('kind') or 'none')}" data-state="{card_state(r)}" data-tags="{html.escape('|'.join(tags))}"{attrs} id="i{r['num']}">
  <div class="num"><a href="#i{r['num']}">#{r['num']}</a></div>
  <div class="body">
    <div class="titleline"><span class="badge" hidden></span><h3>{md(r['title'])}</h3>{flag}</div>
    <div class="meta">{statechip}{kindchip}{parentlinks}{tagchips}{meta}{stamp}</div>{explained}
    {dep}
    <details><summary>the full entry, as filed</summary>
      <div class="prose">{layout_body(md(r['body']))}</div>
      <div class="status"><b>Status cell</b>{layout_body(md(r['prose']))}</div>
      {diff}
    </details>
  </div>
</article>"""


def _ago(ts: int, now: int | None = None) -> str:
    """Human distance, computed at BUILD time. The page also recomputes nothing — a static page
    that says "2 days ago" a week later is lying, so the absolute date rides along in the title."""
    import datetime
    when = datetime.datetime.fromtimestamp(ts)
    days = (datetime.datetime.now() - when).days if now is None else (now - ts) // 86400
    rel = "today" if days <= 0 else ("yesterday" if days == 1 else f"{days}d ago")
    return f'<time datetime="{when:%Y-%m-%d}" title="{when:%Y-%m-%d %H:%M}">{rel}</time>'


def build(rows: list[dict], sha: str, edited: str, stamp: str,
          generated_at: str = "", unread: Sequence[str] = (), *, data: PageData) -> str:
    open_rows = [r for r in rows if not r["closed"]]
    closed_rows = [r for r in rows if r["closed"]]
    by_sev = {k: sum(1 for r in open_rows if r["sev"] == k)
              for k in ("crit", "high", "med", "low", "none")}
    flagged = [r for r in rows if r["warned"]]
    by_num = {r["num"]: r for r in rows}
    # backlog #471 Task 5: counted from the status word, pending rows apart; each filter button's count is the number
    # of cards `state_shown` keeps under it, so a pending closed row counts under `closed` in the button and the list.
    by_state = {v: sum(1 for r in rows if not r.get("pending") and card_state(r) == v) for v in _BS.STATUSES}
    n_pending = sum(1 for r in rows if r.get("pending"))
    shown = {fv: sum(1 for r in rows if state_shown(fv, card_state(r))) for fv in ("open", "closed", "all")}

    open_nums = {r["num"] for r in open_rows}

    # ⛔ NOTHING BELOW REFUSES ANY MORE — the user's decision, 2026-09-09: *"refusing refresh is
    # not appropriate"*. Every one of these was a hand-kept list disagreeing with the table, and
    # every one of them froze the whole page rather than the part it was about. MEASURED: GROUPS
    # named three items that had closed on 2026-09-01/04, so the page stood at its 2026-09-04
    # 12:38 state through 21 commits, and — because nothing CALLS this generator — no reader could
    # tell. A view that is one group out of date beats a view that is five days out of date.
    #
    # Each drift is DROPPED from the render and REPORTED as a ⚠ line, which `_regenerate` already
    # forwards to the Refresh button as "rebuilt WITH A WARNING". Showing less is always safe here;
    # showing something false is not, and none of these can make the page assert anything false.
    # ⚠ ONE BUILDER, called here and by `main` — see `drift_notes_for`. The comment that used to
    # stand at `main`'s copy said "a second call cannot disagree with the one `build` made"; it was
    # true until this branch added post-processing on one side only (r3 finding H-3).
    drift_notes = drift_notes_for(rows, unread, data=data)
    groups_ok, _ = sanitise_groups(data.groups, open_nums)
    # ⚠ backlog #110's note is NOT folded in here — r1 finding H-2. This box is headed "built from
    # a grouping that has drifted" and closes with "every row on this page was read from
    # docs/backlog.md in this run", pointing the reader at the generator. All three sentences are
    # false of an unread row, and the last two contradict the note directly above them. It gets its
    # own box below, with its own heading and the right file named.

    # ⭐ THE REST, AND IT IS AN INDEX RATHER THAN A GROUP — backlog #90's policy, adopted
    # 2026-09-11. Under clause 0 grouping is OPT-IN, so an open item belonging to no group is
    # NORMAL and not a debt. There is therefore nothing here to be ashamed of and no warning to
    # print: the section that used to say "nobody has described them yet" is gone with the
    # `undescribed` function that computed it.
    #
    # HOW THIS DIFFERS FROM THE BIN IT REPLACES: the retired group carried a FRAMING —
    # "Instruments and habits. Cheap individually" — which characterised its members and could not
    # be false. This carries no claim, and says so in its own dek. A group asserts; an index
    # enumerates.
    #
    # ⛔ THAT IS A DESCRIPTION OF INTENT, NOT A GUARANTEE, and three review rounds each measured a
    # broader version of it false. Exactly what holds, stated as a property rather than a promise:
    # the empty falsifier keeps this entry out of rule 1's reach, and rule 4 makes rewording these
    # two strings a TWO-FILE EDIT. ⚠ It does NOT prevent the rewording — measured: change both
    # copies together and the guard exits 0, by design. What it buys is that the change appears in
    # a diff as two files rather than one line. And NOTHING here touches prose elsewhere on the
    # page. Full scope and residue: `check-group-claims.py`'s docstring.
    rest = sorted(open_nums - {n for _, _, _, ns in groups_ok for n in ns})
    groups_for_page = list(groups_ok)
    if rest:
        groups_for_page.append((INDEX_TITLE, INDEX_DEK, "", rest))

    order = {"crit": 0, "high": 1, "med": 2, "low": 3, "none": 4}
    # ⚠ `.get`, not `[]`. A row carrying a ✅ marker while its Status cell does not is OPEN with
    # severity "done" — a real contradiction, reported in `drift_notes` — but it must not take the
    # page down with a `KeyError`. It sorts last. MEASURED 2026-09-09 on rows 81, 82, 98, 99.
    open_rows.sort(key=lambda r: (order.get(r["sev"], len(order)), r["num"]))
    closed_rows.sort(key=lambda r: r["num"])

    gate_of, groups_html = {}, ""
    for gi, (title, framing, _falsifier, items) in enumerate(groups_for_page, 1):
        # ORDERED, not as listed. Items that survive the root — or have no root — come first;
        # anything the root deletes sinks to the bottom, because that is work you should not start.
        ordered = sorted(items, key=lambda n: (dep_rank(n, data), n))

        used_roots = {data.depends[n][1] for n in ordered if n in data.depends}
        starthere = ""
        for rk in sorted(used_roots):
            if rk not in data.roots:
                continue
            tally = {}
            for n in ordered:
                if n in data.depends and data.depends[n][1] == rk:
                    tally.setdefault(data.depends[n][0], []).append(n)
            bits = " · ".join(
                f'<b>{len(v)}</b> {RELATIONS[k][0]}'
                + " (" + ", ".join(f'<a href="#i{n}">#{n}</a>' for n in sorted(v)) + ")"
                for k, v in sorted(tally.items(), key=lambda kv: RELATIONS[kv[0]][3]))
            # ⟲ 2026-08-22, reported from the page: "the stable-addressing slice appears twice."
            # It did — this panel used to repeat the root's title AND its whole ADR paragraph,
            # which the map above already carries. The full statement belongs in ONE place; what a
            # group needs locally is only "which root governs my items, and what does it do to
            # them", plus a way back to the picture. Especially for group 5, whose single blocked
            # item sits far below the map.
            starthere += (f'<p class="rootref"><a href="#order">the stable-addressing slice</a>'
                          f' governs these — {bits}</p>')

        trs = ""
        for n in ordered:
            # ⭐ THE SUMMARY IS LOOKED UP, NOT CARRIED. Until 2026-09-11 a group held
            # `(number, sentence)` pairs, which nested TWO independent things: a claim about a
            # SET (the framing) and a plain-English line about ONE ROW. The nesting is why
            # retiring a group would have deleted 22 perfectly good sentences along with a
            # framing that asserted nothing — measured at 27 items before the split. Separated,
            # a summary outlives any grouping and an ungrouped item can still have one.
            # `.get`, not `[]`: a summary is OPTIONAL, which is the whole of clause 0.
            line = data.summaries.get(n, "")
            r = by_num[n]
            cls, label = waiting_on(r["size"])
            gate_of[n] = cls
            mark = ""
            if n in data.depends:
                rel, root, note = data.depends[n]
                lbl, why, css, _ = RELATIONS[rel]
                rootname = data.roots[root]["label"] if root in data.roots else f"#{root}"
                mark = (f'<span class="dep d-{css}" title="{html.escape(why)}">{lbl} '
                        f'{html.escape(rootname.lower())}</span>'
                        + (f'<span class="depnote">{note}</span>' if note else ""))
            trs += (f'<tr class="{"dep-row" if n in data.depends else ""}">'
                    f'<td class="mono"><a href="#i{n}">#{n}</a>'
                    f'<span class="dot s-{r["sev"]}" title="filed as {SEV_NAME[r["sev"]]} severity">'
                    f'</span></td><td>{line}{mark}</td>'
                    f'<td class="gate g-{cls}">{label}</td></tr>')
        qa = "".join(
            f'<details class="qa"><summary><span class="qmark">asked</span>{q}</summary>'
            f'<div class="qabody">{a}</div></details>' for q, a in data.answers.get(gi, []))
        # ⚠ The number and the count are SIBLINGS of the h3, not children — for the same reason
        # the item badge is. MEASURED: a question asked from this heading arrived tagged
        # "1Paid work can be lost when a video's address changes6". Third instance of one defect
        # (askbtn, then .badge/.flag, now .gn/.cnt), so the rule is now stated where headings are
        # built: NOTHING but the heading's own words goes inside an h2 or h3 on this page.
        groups_html += (f'<section class="grp"><div class="grphead"><span class="gn">{gi}</span>'
                        f'<h3>{title}</h3><span class="cnt">{len(items)}</span></div>'
                        f'<p class="framing">{framing}</p>{starthere}{qa}'
                        f'<div class="tw"><table class="glist"><tbody>{trs}</tbody></table></div>'
                        f'</section>')
    depsvg = dependency_svg(by_num, data)
    depmap = (depsvg +
              '<details class="mmd"><summary>the same graph as mermaid source</summary>'
              '<p>For pasting where mermaid already renders — GitHub, an ADR, a PR body. This page '
              'draws its own diagram instead: it may not fetch a renderer, and vendoring one would '
              'add about a megabyte to draw seven nodes.</p>'
              f'<pre><code>{html.escape(dependency_mermaid(by_num, data))}</code></pre></details>')

    # plan Task 10: the order section is the dependency map's, so a project whose data file draws no edge gets none
    # of it — no heading over nothing, and no mermaid source for an empty graph. This repository's page keeps it.
    order_html = ('<h3 class="mapo" id="order">The order to start in</h3>\n'
                  '<p class="framing">Every dependency recorded, drawn from the same data as the markers beside each\n'
                  'item. A root is not always a backlog row — the one below is a parked decision, which is why it\n'
                  f'could not be expressed by pointing at an item number.</p>\n{depmap}\n') if depsvg else ""

    gates = {k: sum(1 for n in gate_of if gate_of[n] == k)
             for k in ("design", "decision", "study", "work")}

    def stat(n, label, cls=""):
        return f'<div class="stat {cls}"><span class="n">{n}</span><span class="l">{label}</span></div>'

    # ⟲ NOT TRUNCATED, and that is the fix. This column used to cut the Status cell at 110
    # characters, which meant the one table whose entire job is to say WHAT IS WRONG WITH THIS ROW
    # stopped mid-sentence. It also forced a nowrap monospace column so wide that the Item column
    # collapsed to roughly one word per line. Full text, wrapped, Item given room.
    flagrows = "".join(
        f'<tr><td class="mono"><a href="#i{r["num"]}">#{r["num"]}</a></td>'
        f'<td class="what">{plain(r["title"])}</td>'
        f'<td class="why">{md(r["status"])}</td></tr>' for r in flagged)
    # COLLAPSED BY DEFAULT (2026-08-22). Reproducing seven Status cells in full is the right content
    # — the truncated version cut mid-sentence in the one table whose job is to say what is wrong —
    # but at full length it pushed the actual backlog below the fold on every visit. A <details>
    # keeps both: the headline and the count are always visible, the evidence is one click away.
    # The count is the part that decides whether to look, so it must never be behind the click.
    tagopts = "".join(
        f'<option value="{html.escape(k)}">{html.escape(k)} — {op} open &middot; {tot} total</option>'
        for k, op, tot in bundle_options(rows))

    # ⚠ THE DRIFT IS ON THE PAGE, not only on a terminal nobody is watching. Every note here used
    # to be a refusal, and the refusal's whole audience was a stdout stream — which is precisely
    # how a five-day-old page kept looking current.
    # ⭐ backlog #110, and DELIBERATELY A SECOND BOX rather than a fifth kind of drift note. Every
    # other note here is about a row that IS on the page and says something odd about itself; this
    # one is about a row that is not on the page at all, and its remedy is in a different file. It
    # reuses `.drift`'s styling because a new class would need its own light and dark values and
    # the theme-token guard is right to demand them (backlog #102).
    unread_box = ""
    if unread:
        unread_box = ('<div class="drift"><b>&#9888; this view is INCOMPLETE — '
                      f'{len(unread)} line(s) in <code>docs/backlog.md</code> could not be read'
                      '</b><ul>'
                      # ⚠ `[1:]` — line 0 is the standalone SUMMARY the terminal needs, and
                      # this box has a heading saying the same thing (r2 finding L-4).
                      + "".join(f"<li>{html.escape(n)}</li>" for n in unread_note(unread)[1:])
                      + '</ul><p>Each line above sits inside a table but is not a row this page '
                        'can read, so it has no card here and is counted nowhere. Fix them in '
                        '<code>docs/backlog.md</code> — a row must begin with <code>|</code> and '
                        'its number cell must be a bare integer.</p></div>')

    drift = ""
    if drift_notes:
        drift = ('<div class="drift"><b>&#9888; this view is built from a grouping that has '
                 'drifted</b><ul>'
                 + "".join(f"<li>{html.escape(n)}</li>" for n in drift_notes)
                 + '</ul><p>' + (
                     'The items themselves are current — every row on this page was read from '
                     '<code>docs/backlog.md</code> in this run. What is out of date is the '
                     'hand-written grouping in <code>scripts/gen-backlog-page.py</code>.'
                     if not unread else
                     'Every row this page COULD read was read from <code>docs/backlog.md</code> in '
                     'this run — see the box above for the ones it could not. What is out of date '
                     'here is the hand-written grouping in '
                     '<code>scripts/gen-backlog-page.py</code>.')
                 + '</p></div>')

    callout = (f'<details class="callout"><summary><span class="warncount">{len(flagged)}</span>'
               f'rows carry a warning in their own Status cell'
               f'<span class="hint">read these before trusting any summary of them</span></summary>'
               f'<p>The rows the backlog itself flags as mis-recorded, half done, or read wrongly by '
               f'an earlier pass. Nothing is inferred — the &#9888; is written in the file.</p>'
               f'<div class="tw"><table class="warn"><thead><tr><th>#</th><th>Item</th>'
               f'<th>What its status says</th></tr></thead><tbody>{flagrows}</tbody></table></div>'
               f'</details>') if flagged else ""

    explained_css = EXPLAINED_RULE + "\n" if any(r.get("explained") for r in rows) else ""
    # ⛔ backlog #886: the head carries the mark that tells the Ask answerer this page is REBUILT on every Refresh.
    return f"""{ask_answerer.regenerated_head("Backlog — every item, in plain sight", "gen-backlog-page.py")}
<style>
:root{{
  --ink:#12161c; --ink-2:#39424f; --ink-3:#6b7686; --ink-faint:#6b7686;
  --ground:#f7f6f3; --panel:#ffffff; --card:#ffffff; --line:#dfdcd5; --line-2:#eceae5;
  --measured:#0f7268; --problem:#ad3a22; --structural:#3d5a86;
  --pending:#a8690b; --pending-bg:#fdf4e3; --ink-soft:#39424f; --good:#0f7268;
  /* ⚠ THE SHIM'S OWN VOCABULARY, and these four are needed because THE LIFTED ASK TRAY READS
     THEM, with no fallback — measured: --bg, --rule, --structure by the tray and SHIM, --defect
     by the tray. Without a light value they keep the shim's DARK value on OS-dark + toggled-light,
     which is backlog #102 on this page. Mapped onto this page's own colours, not invented.
     ⛔ AN EARLIER VERSION OF THIS COMMENT SAID THE OPPOSITE AND WAS WRONG (r3 R3-4): it claimed
     SHIM's `body` paint WINS over this page's. It cannot — SHIM paints with
     `:where(html, body)`, which contributes ZERO specificity, and its own docstring says so:
     "This one is always losable." The page's `body{{background:var(--ground)}}` at (0,0,1) beats
     (0,0,0) whatever the source order. `--bg` does still reach `html`, whose background paints the
     canvas, so it shows in overscroll and gutters — real, but not what the old comment claimed. */
  --bg:#f7f6f3; --rule:#dfdcd5; --structure:#3d5a86; --defect:#ad3a22;
  --serif:Georgia,'Iowan Old Style','Times New Roman',serif;
  --sans:ui-sans-serif,system-ui,-apple-system,'Segoe UI',sans-serif;
  --mono:ui-monospace,'SF Mono',Menlo,Consolas,monospace;
}}
@media (prefers-color-scheme:dark){{:root{{
  --ink:#e7e9ee; --ink-2:#a9b2c0; --ink-3:#7a8494; --ink-faint:#7a8494;
  --ground:#101318; --panel:#171b22; --card:#171b22; --line:#2a3039; --line-2:#20252d;
  --measured:#4fc9b8; --problem:#f0836a; --structural:#8fb0e0;
  --pending:#eab464; --pending-bg:#251d10; --ink-soft:#a9b2c0; --good:#4fc9b8;
  --bg:#101318; --rule:#2a3039; --structure:#8fb0e0; --defect:#f0836a;
}}}}
:root[data-theme="dark"]{{
  --ink:#e7e9ee; --ink-2:#a9b2c0; --ink-3:#7a8494; --ink-faint:#7a8494;
  --ground:#101318; --panel:#171b22; --card:#171b22; --line:#2a3039; --line-2:#20252d;
  --measured:#4fc9b8; --problem:#f0836a; --structural:#8fb0e0;
  --pending:#eab464; --pending-bg:#251d10; --ink-soft:#a9b2c0; --good:#4fc9b8;
  --bg:#101318; --rule:#2a3039; --structure:#8fb0e0; --defect:#f0836a;
}}
:root[data-theme="light"]{{
  --ink:#12161c; --ink-2:#39424f; --ink-3:#6b7686; --ink-faint:#6b7686;
  --ground:#f7f6f3; --panel:#ffffff; --card:#ffffff; --line:#dfdcd5; --line-2:#eceae5;
  --measured:#0f7268; --problem:#ad3a22; --structural:#3d5a86;
  --pending:#a8690b; --pending-bg:#fdf4e3; --ink-soft:#39424f; --good:#0f7268;
  --bg:#f7f6f3; --rule:#dfdcd5; --structure:#3d5a86; --defect:#ad3a22;
}}
*{{box-sizing:border-box}}
body{{margin:0;background:var(--ground);color:var(--ink);font-family:var(--sans);
     font-size:16px;line-height:1.55;-webkit-font-smoothing:antialiased}}
/* UNSCOPED, and that is the point. This page had five link rules — .qabody a,
   .depmap a, .rootref a, .num a, td.mono a — and every one of them was correct.
   The links they did NOT reach (three, in .prose and .status, rendered from
   md(r['body']), so the count grows with every markdown link filed into a
   backlog item) fell through to the browser default #0000EE: 1.98:1 on the dark
   --ground and 1.84:1 on --card, against WCAG AA's 4.5. A per-container rule
   only ever covers the containers someone remembered; this one covers the next
   container too. More specific rules still win, including .num a's deliberate
   `color:inherit`. MEASURED 2026-08-29: --structural clears AA on all six
   surfaces, 6.40:1 worst case. */
a{{color:var(--structural)}}
.wrap{{max-width:56rem;margin:0 auto;padding:2.5rem 1.25rem 6rem}}
h1{{font-family:var(--serif);font-size:2.1rem;line-height:1.15;margin:0 0 .5rem;
    text-wrap:balance;letter-spacing:-.01em}}
.dek{{font-family:var(--serif);font-size:1.02rem;color:var(--ink-2);margin:0 0 1.75rem;
      max-width:44rem}}
h2{{font-family:var(--sans);font-size:.78rem;text-transform:uppercase;letter-spacing:.13em;
    color:var(--ink-3);margin:3rem 0 1rem;padding-bottom:.5rem;border-bottom:1px solid var(--line)}}
.stats{{display:flex;flex-wrap:wrap;gap:.5rem;margin:0 0 1.5rem}}
.stat{{flex:1 1 7rem;background:var(--panel);border:1px solid var(--line);border-radius:2px;
       padding:.7rem .85rem;border-left:3px solid var(--ink-3)}}
.stat .n{{display:block;font-family:var(--mono);font-size:1.5rem;font-variant-numeric:tabular-nums;
          line-height:1.1}}
.stat .l{{display:block;font-size:.72rem;text-transform:uppercase;letter-spacing:.08em;
          color:var(--ink-3);margin-top:.2rem}}
.stat.high{{border-left-color:var(--problem)}} .stat.high .n{{color:var(--problem)}}
.stat.med{{border-left-color:var(--pending)}} .stat.med .n{{color:var(--pending)}}
.stat.done{{border-left-color:var(--measured)}} .stat.done .n{{color:var(--measured)}}

.grp{{margin:0 0 2rem}}
.grphead{{display:flex;align-items:baseline;gap:.6rem;margin:0 0 .35rem}}
.grp h3{{font-family:var(--serif);font-size:1.18rem;font-weight:400;margin:0;
         text-wrap:balance;flex:1;min-width:0}}
.gn{{font-family:var(--mono);font-size:.78rem;color:var(--ink-faint);border:1px solid var(--line);
     border-radius:2px;padding:.05rem .4rem;flex:none;align-self:center}}
.cnt{{margin-left:auto;font-family:var(--mono);font-size:.75rem;color:var(--ink-faint);flex:none;
      align-self:center}}
.framing{{font-family:var(--serif);font-size:.95rem;color:var(--ink-2);margin:0 0 .7rem;
          max-width:44rem}}
/* ── THE ASK BOX ─────────────────────────────────────────────────────────────────────────────
   MEASURED 2026-08-22 on the served page: `#qbox` computed `color: rgb(231,233,238)` over
   `background: rgb(255,255,255)` — near-white text on a white field, reported as "font color is
   too light". The tray is LIFTED verbatim by brief-compose.py and spliced AFTER this block, so a
   plain `#qbox` rule here loses the cascade; two ids win without touching the lifted code.
   Both sides are pinned, because fixing only the colour leaves the pair theme-dependent. */
#tray #qbox{{color:var(--ink);background:var(--card);border-color:var(--line);
     caret-color:var(--ink);-webkit-text-fill-color:var(--ink)}}
#tray #qbox::placeholder{{color:var(--ink-3);opacity:1;-webkit-text-fill-color:var(--ink-3)}}
#tray #qbox:focus{{outline:2px solid var(--structural);outline-offset:1px}}
.qa{{border:1px solid var(--line);border-left:3px solid var(--structural);border-radius:2px;
     background:var(--panel);padding:.5rem .8rem;margin:0 0 .8rem;max-width:46rem}}
.qa > summary{{font-family:var(--serif);font-size:.92rem;color:var(--ink);cursor:pointer;
     list-style:none;border-bottom:0;display:flex;gap:.5rem;align-items:baseline}}
.qa > summary::-webkit-details-marker{{display:none}}
.qmark{{font-family:var(--sans);font-size:.6rem;font-weight:700;text-transform:uppercase;
     letter-spacing:.09em;color:var(--structural);border:1px solid var(--structural);
     border-radius:2px;padding:.05rem .3rem;flex:none;align-self:center}}
.qabody{{font-family:var(--serif);font-size:.92rem;line-height:1.65;color:var(--ink-2);
     margin-top:.6rem;padding-top:.6rem;border-top:1px solid var(--line-2)}}
.qabody p{{margin:.55rem 0}}
.qabody code{{font-family:var(--mono);font-size:.85em;background:var(--line-2);
     padding:.05rem .25rem;border-radius:2px}}
.qabody a{{color:var(--structural)}}
table.glist{{border-top:1px solid var(--line)}}
table.glist td{{font-size:.92rem;line-height:1.5}}
table.glist td:first-child{{width:4.6rem}}
table.glist td:nth-child(2){{font-family:var(--serif);color:var(--ink-2)}}
table.glist tr:hover td{{background:var(--panel)}}
.mapo{{font-family:var(--serif);font-size:1.18rem;font-weight:400;margin:2rem 0 .35rem}}
.depmap{{margin:0 0 .8rem;max-width:46rem}}
.depmap svg{{width:100%;height:auto;display:block}}
.depmap .n{{fill:var(--panel);stroke:var(--line);stroke-width:1}}
.depmap .n-root{{fill:var(--panel);stroke:var(--structural);stroke-width:2}}
.depmap .n-kill{{stroke:var(--problem)}} .depmap .n-part{{stroke:var(--pending)}}
.depmap .n-block{{stroke:var(--ink-3)}} .depmap .n-live{{stroke:var(--measured)}}
.depmap .e{{fill:none;stroke-width:1.5;opacity:.85}}
.depmap .e-kill{{stroke:var(--problem);stroke-dasharray:4 3}}
.depmap .e-part{{stroke:var(--pending);stroke-dasharray:6 3}}
.depmap .e-block{{stroke:var(--ink-3);stroke-dasharray:2 3}}
.depmap .e-live{{stroke:var(--measured)}}
.depmap .elabel{{font-family:var(--sans);font-size:9.5px;letter-spacing:.04em;
     text-transform:uppercase;fill:var(--ink-3)}}
.depmap .elabel.e-kill{{fill:var(--problem)}} .depmap .elabel.e-part{{fill:var(--pending)}}
.depmap .elabel.e-live{{fill:var(--measured)}}
.depmap .nid{{font-family:var(--mono);font-size:11px;fill:var(--ink-3)}}
.depmap .ntitle{{font-family:var(--sans);font-size:11.5px;fill:var(--ink)}}
.depmap .rootlbl{{font-family:var(--serif);font-size:13px;fill:var(--ink);font-weight:600}}
.depmap .rootsub{{font-family:var(--sans);font-size:9px;fill:var(--structural);
     text-transform:uppercase;letter-spacing:.09em}}
.depmap a{{cursor:pointer}} .depmap a:hover .n{{fill:var(--line-2)}}
.depmap figcaption{{font-family:var(--serif);font-size:.82rem;color:var(--ink-3);margin-top:.4rem}}
.mmd{{margin:0 0 1.4rem;max-width:46rem}}
.mmd > summary{{font-size:.76rem;color:var(--ink-3);cursor:pointer;list-style:none;
     border-bottom:1px dashed var(--line);display:inline-block}}
.mmd > summary::-webkit-details-marker{{display:none}}
.mmd p{{font-family:var(--serif);font-size:.85rem;color:var(--ink-2);margin:.5rem 0}}
.mmd pre{{overflow-x:auto;background:var(--panel);border:1px solid var(--line);border-radius:2px;
     padding:.7rem .85rem;font-family:var(--mono);font-size:.72rem;line-height:1.5;
     white-space:pre;color:var(--ink-2)}}
.depmap .rootdetail{{font-family:var(--serif);font-size:.9rem;color:var(--ink-2);
      margin:0 0 .8rem;max-width:44rem}}
.depmap .rootdetail b{{color:var(--ink)}}
.rootref{{font-family:var(--sans);font-size:.78rem;color:var(--ink-3);margin:0 0 .7rem;
      padding-left:.7rem;border-left:2px solid var(--structural);max-width:46rem}}
.rootref b{{font-family:var(--mono);color:var(--ink)}}
.rootref a{{color:var(--structural)}}
.dep{{display:inline-block;font-family:var(--sans);font-size:.62rem;font-weight:700;
      text-transform:uppercase;letter-spacing:.07em;border-radius:2px;padding:.05rem .35rem;
      margin-left:.45rem;white-space:nowrap;cursor:help;vertical-align:.08em}}
.depnote{{font-family:var(--sans);font-size:.72rem;color:var(--ink-3);margin-left:.4rem}}
.d-kill{{background:var(--problem);color:var(--ground)}}
.d-part{{background:var(--pending);color:var(--ground)}}
.d-block{{background:var(--ink-3);color:var(--ground)}}
.d-live{{background:var(--measured);color:var(--ground)}}
tr.dep-row td{{opacity:.92}}
.depbox{{display:flex;flex-wrap:wrap;gap:.2rem .6rem;align-items:baseline;margin:.4rem 0 0;
      padding:.35rem .6rem;border-radius:2px;font-size:.78rem;background:var(--line-2)}}
.depbox b{{font-family:var(--sans);font-size:.62rem;font-weight:700;text-transform:uppercase;
      letter-spacing:.07em;border-radius:2px;padding:.05rem .35rem;color:var(--ground)}}
.depbox span{{font-family:var(--serif);color:var(--ink-2)}}
.depbox.d-kill b{{background:var(--problem)}} .depbox.d-part b{{background:var(--pending)}}
.depbox.d-block b{{background:var(--ink-3)}} .depbox.d-live b{{background:var(--measured)}}
.dot{{display:inline-block;width:.5rem;height:.5rem;border-radius:50%;margin-left:.4rem;
      vertical-align:.05em}}
.dot.s-high,.dot.s-crit{{background:var(--problem)}}
.dot.s-med{{background:var(--pending)}}
.dot.s-low,.dot.s-none{{background:var(--line)}}
.gate{{font-family:var(--sans);font-size:.7rem;white-space:nowrap;width:9.5rem;
       color:var(--ink-faint);text-transform:uppercase;letter-spacing:.05em}}
.gate.g-design,.gate.g-decision,.gate.g-study{{color:var(--pending);font-weight:600}}
.gate.g-work{{color:var(--measured)}}

.bar{{position:sticky;top:0;z-index:5;background:var(--ground);border-bottom:1px solid var(--line);
      padding:.7rem 0;margin:0 0 1.5rem;display:flex;flex-wrap:wrap;gap:.4rem;align-items:center}}
.bar b{{font-size:.72rem;text-transform:uppercase;letter-spacing:.1em;color:var(--ink-3);
        margin-right:.3rem}}
button.f{{font:inherit;font-size:.8rem;padding:.25rem .7rem;border-radius:100px;cursor:pointer;
          background:transparent;color:var(--ink-2);border:1px solid var(--line)}}
button.f:hover{{border-color:var(--ink-3)}}
button.f[aria-pressed="true"]{{background:var(--ink);color:var(--ground);border-color:var(--ink)}}
button.f:focus-visible{{outline:2px solid var(--structural);outline-offset:2px}}

.seen{{border:1px solid var(--line);border-left:3px solid var(--structural);border-radius:2px;
       background:var(--panel);padding:.6rem .9rem;margin:0 0 .8rem}}
.seenline{{display:flex;flex-wrap:wrap;gap:.5rem .9rem;align-items:center;font-size:.82rem}}
.seenline b{{font-size:.7rem;text-transform:uppercase;letter-spacing:.1em;color:var(--ink-3)}}
#seencounts{{font-family:var(--mono);font-variant-numeric:tabular-nums;color:var(--ink)}}
.since{{margin-left:auto;font-size:.72rem;color:var(--ink-3);display:flex;gap:.35rem;
        align-items:center}}
.since select{{font:inherit;font-size:.78rem;background:var(--card);color:var(--ink);
               border:1px solid var(--line);border-radius:2px;padding:.1rem .3rem}}
button.f[disabled]{{opacity:.4;cursor:default}}
.badge{{font-family:var(--sans);font-size:.6rem;font-weight:700;text-transform:uppercase;
        letter-spacing:.09em;border-radius:2px;padding:.1rem .35rem;flex:none;align-self:center;
        color:var(--ground)}}
.badge.b-new{{background:var(--structural)}}
.badge.b-updated{{background:var(--pending)}}
.badge.b-closed{{background:var(--measured)}}
/* backlog #471: the filter buttons' counts, and a pending row's mark (its own class, never .badge) */
.fn{{font-family:var(--mono);font-size:.72rem;opacity:.75}}
.undecided{{font-family:var(--sans);font-size:.6rem;font-weight:700;text-transform:uppercase;letter-spacing:.06em;padding:.05rem .35rem;border:1px dashed var(--ink-3);border-radius:2px;color:var(--ink-3)}}
.item[data-fresh="1"]{{box-shadow:inset 3px 0 0 var(--structural)}}
.age{{font-size:.7rem;color:var(--ink-faint);font-family:var(--mono);white-space:nowrap;
      align-self:center}}
.age.unknown{{color:var(--pending)}}
.age time{{border-bottom:1px dotted var(--line);cursor:help}}
.diffbox{{margin-top:.8rem;padding-top:.7rem;border-top:1px solid var(--line-2)}}
.diff .brk{{display:block;height:.5rem}}
.diff{{font-family:var(--serif);font-size:.9rem;line-height:1.7;color:var(--ink-3);margin-top:.6rem;
       max-width:44rem}}
.diff del{{background:rgba(173,58,34,.14);color:var(--problem);text-decoration:line-through;
           text-decoration-thickness:1px;padding:.02rem .1rem;border-radius:2px}}
.diff ins{{background:rgba(15,114,104,.14);color:var(--measured);text-decoration:none;
           padding:.02rem .1rem;border-radius:2px}}
@media (prefers-color-scheme:dark){{
  .diff del{{background:rgba(240,131,106,.16)}} .diff ins{{background:rgba(79,201,184,.14)}}
}}
:root[data-theme="dark"] .diff del{{background:rgba(240,131,106,.16)}}
:root[data-theme="dark"] .diff ins{{background:rgba(79,201,184,.14)}}
.item{{display:flex;gap:.9rem;background:var(--card);border:1px solid var(--line);border-radius:2px;
       padding:.85rem 1rem;margin-bottom:.5rem;border-left:3px solid var(--line)}}
.item[data-sev="crit"],.item[data-sev="high"]{{border-left-color:var(--problem)}}
.item[data-sev="med"]{{border-left-color:var(--pending)}}
.item[data-sev="low"]{{border-left-color:var(--ink-3)}}
.item[data-sev="done"]{{border-left-color:var(--measured);opacity:.72}}
.item[hidden]{{display:none}}
.num{{font-family:var(--mono);font-size:.9rem;color:var(--ink-3);min-width:2.4rem;padding-top:.15rem;
      font-variant-numeric:tabular-nums}}
.num a{{color:inherit;text-decoration:none}} .num a:hover{{color:var(--ink)}}
.body{{flex:1;min-width:0}}
/* The badge and the ⚠ flag are SIBLINGS of the h3, never children of it — the Ask tray reads a
   heading by walking its childNodes and skipping only `.askbtn`, so anything else living inside
   an h3 is silently prepended to the question the reader sends. That exact defect is recorded in
   the explain-diff skill ("…had never workedask"); putting a badge in there would reintroduce it
   under a new class name. */
.titleline{{display:flex;align-items:baseline;gap:.45rem;margin-bottom:.35rem}}
.item h3{{font-family:var(--sans);font-size:.98rem;font-weight:600;margin:0;line-height:1.35;
          flex:1;min-width:0}}
.flag{{font-family:var(--sans);font-size:.62rem;font-weight:600;text-transform:uppercase;
       letter-spacing:.08em;color:var(--pending);background:var(--pending-bg);
       border:1px solid var(--pending);border-radius:100px;padding:.05rem .45rem;flex:none;
       align-self:center;white-space:nowrap}}
.meta{{display:flex;flex-wrap:wrap;gap:.35rem;margin-bottom:.2rem}}
.chip{{font-size:.72rem;color:var(--ink-3);border:1px solid var(--line-2);border-radius:2px;
       padding:.05rem .4rem;max-width:100%;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}}
.chip b{{font-weight:600;text-transform:uppercase;letter-spacing:.06em;font-size:.62rem;
         color:var(--ink-faint)}}
.chip code{{font-family:var(--mono);font-size:.88em}}
/* A tag is a CONTROL, not decoration — it filters on click, so it must look pressable and keep a
   visible focus ring. Sized like .chip on purpose: same row, same weight, one extra affordance. */
.tag{{font-size:.72rem;font-family:inherit;color:var(--ink-2);background:var(--panel);
  border:1px solid var(--line-2);border-radius:2px;padding:.1rem .4rem;margin-right:.3rem;
  cursor:pointer;letter-spacing:.02em}}
.tag:hover{{color:var(--ink);border-color:var(--ink-3)}}
.tag:focus-visible{{outline:2px solid var(--measured);outline-offset:1px}}
.drift{{border:1px solid var(--pending);border-left-width:3px;border-radius:2px;
  padding:.6rem .8rem;margin:.8rem 0;font-size:.86rem;background:var(--pending-bg)}}
.drift b{{display:block;margin-bottom:.3rem}}
.drift ul{{margin:.3rem 0 .4rem 1.1rem}}
.drift p{{margin:.3rem 0 0;color:var(--ink-2)}}
details{{margin-top:.4rem}}
summary{{font-size:.76rem;color:var(--ink-3);cursor:pointer;list-style:none;display:inline-block;
         border-bottom:1px dashed var(--line)}}
summary::-webkit-details-marker{{display:none}}
summary:hover{{color:var(--ink-2)}}
.prose{{font-family:var(--serif);font-size:.95rem;line-height:1.6;color:var(--ink-2);
        margin:.7rem 0 0;max-width:44rem}}
.prose .seg{{margin:0 0 .55rem}}
.prose .seg:last-child{{margin-bottom:0}}
.prose .prov{{font-family:var(--sans);font-size:.76rem;line-height:1.45;color:var(--ink-3);
        margin:-.2rem 0 .6rem}}
.prose ol.enum{{list-style:none;margin:.3rem 0 .1rem;padding:0 0 0 1.3rem}}
.prose ol.enum li{{margin:.2rem 0}}
.prose code,.status code,.why code{{font-family:var(--mono);font-size:.85em;
        background:var(--line-2);padding:.05rem .25rem;border-radius:2px}}
.status{{font-family:var(--serif);font-size:.9rem;color:var(--ink-2);margin-top:.8rem;
         padding-top:.7rem;border-top:1px solid var(--line-2)}}
.status b{{font-family:var(--sans);font-size:.62rem;text-transform:uppercase;letter-spacing:.09em;
           color:var(--ink-faint);display:block;margin-bottom:.2rem}}
.callout{{background:var(--pending-bg);border:1px solid var(--pending);border-left-width:3px;
          border-radius:2px;padding:.7rem 1.15rem;margin:0 0 1rem}}
.callout > summary{{font-family:var(--sans);font-size:.9rem;color:var(--pending);cursor:pointer;
        list-style:none;display:flex;align-items:baseline;gap:.5rem;flex-wrap:wrap;
        border-bottom:0;font-weight:600}}
.callout > summary::-webkit-details-marker{{display:none}}
/* A disclosure needs to LOOK like one, or a collapsed section reads as the whole section. */
.callout > summary::after{{content:"▸ show";font-weight:400;font-size:.72rem;margin-left:auto;
        text-transform:uppercase;letter-spacing:.07em;opacity:.85}}
.callout[open] > summary::after{{content:"▾ hide"}}
.callout[open] > summary{{margin-bottom:.3rem}}
.warncount{{font-family:var(--mono);font-size:1rem;font-variant-numeric:tabular-nums;
        border:1px solid var(--pending);border-radius:2px;padding:0 .35rem;flex:none}}
.hint{{font-family:var(--serif);font-weight:400;font-size:.82rem;color:var(--ink-3);
        font-style:italic}}
.callout p{{font-family:var(--serif);font-size:.93rem;margin:.4rem 0 .8rem;color:var(--ink-2)}}
.tw{{overflow-x:auto}}
table{{border-collapse:collapse;width:100%;font-size:.84rem}}
th,td{{text-align:left;padding:.45rem .6rem;border-bottom:1px solid var(--line);vertical-align:top}}
th{{font-size:.65rem;text-transform:uppercase;letter-spacing:.09em;color:var(--ink-faint)}}
td.mono{{font-family:var(--mono);font-variant-numeric:tabular-nums;white-space:nowrap}}
td.mono a{{color:var(--structural)}}
table.warn td.what{{font-family:var(--sans);font-weight:600;min-width:13rem;width:26%}}
table.warn td.why{{font-family:var(--serif);font-size:.9rem;line-height:1.5;color:var(--ink-2)}}
.foot{{margin-top:3rem;padding-top:1rem;border-top:1px solid var(--line);font-family:var(--mono);
       font-size:.74rem;color:var(--ink-3);line-height:1.9}}
.foot b{{color:var(--ink-2);font-weight:600}}
.empty{{font-family:var(--serif);color:var(--ink-3);padding:1.5rem 0}}
@media (max-width:720px){{
  table.warn td.what{{min-width:8rem}}
  .gate{{width:auto}}
}}
@media (max-width:620px){{.item{{flex-direction:column;gap:.2rem}} h1{{font-size:1.65rem}}}}
{explained_css}{page_chrome.chrome_css()}
</style>

<div class="ex-column wrap">
<h1>The backlog, item by item</h1>
{page_chrome.chrome_bar("backlog-table", generated_at)}
<p class="dek">Every row of <code>docs/backlog.md</code>, parsed in this run — not summarised. The
severity stripe records severity <em>when the item was filed</em>; the Status cell is the only live
truth, which is why it is reproduced verbatim inside every card.</p>

<div class="stats">
  {stat(len(open_rows), "open")}
  {stat(by_sev['crit'] + by_sev['high'], "filed high", "high")}
  {stat(gates['design'], "need a design talk", "med")}
  {stat(gates['decision'] + gates['study'], "need your decision", "med")}
  {stat(gates['work'], "just need doing", "done")}
</div>

{callout}

<h2>What these actually are</h2>
<p class="dek">Grouped by what the item <em>is</em>, not by how loud its marker is. The group
headings are the one part of this page written by hand and the only part that can go out of date —
every item below was read from the file in this run. An open item can never go missing: anything no
group names is listed under <em>The rest, one line each</em>, and anything a group names that is no
longer open is dropped with a note at the top. Each number opens its full entry.</p>

<p class="dek" id="vocab"><b>Three words on this page mean three different things, and it is worth
thirty seconds to keep them apart.</b> A <b>tag</b> answers <em>what is this item about?</em> — it
is read straight out of the file's Bundle column, it is how the filter above works, and it cannot
be wrong, only useless. A <b>group</b> answers <em>what do these items have in common that is worth
asserting?</em> — it is a <em>claim</em>, written by hand, and it <em>can</em> be wrong, which is
why every group carries a stated falsifier and why belonging to one is optional. A <b>slice</b> is
neither: it is a piece of work that has to land <em>first</em>, and items are not filed <em>in</em>
it — they are joined <em>to</em> it by one of four edges, because the interesting question is not
which bucket an item sits in but whether it still exists after the slice lands. Tags and groups
both answer <em>which items?</em>; a slice answers <em>in what order, and does this survive?</em>
See the map below.</p>

{order_html}
{groups_html}

<h2>Every row, as filed</h2>

<div class="seen" id="seen" hidden>
  <div class="seenline">
    <b id="seentitle">Since your last visit</b>
    <span id="seencounts"></span>
    <label class="since">baseline
      <select id="sincesel">
        <option value="visit" selected>last visit</option>
        <option value="7">7 days</option>
        <option value="30">30 days</option>
        <option value="0">everything</option>
      </select>
    </label>
    <button class="f" id="onlychanged" aria-pressed="false">show only these</button>
    <button class="f" id="marks">mark all as seen</button>
  </div>
</div>

<div class="bar" role="group" aria-label="Filter items">
  <b>show</b>
  <button class="f" data-k="state" data-v="open" aria-pressed="true">open <span class="fn">{shown['open']}</span></button>
  <button class="f" data-k="state" data-v="closed" aria-pressed="false">closed <span class="fn">{shown['closed']}</span></button>
  <button class="f" data-k="state" data-v="all" aria-pressed="false">all <span class="fn">{shown['all']}</span></button>
  <span style="flex:1"></span>
  <b>severity</b>
  <button class="f" data-k="sev" data-v="high" aria-pressed="false">high+</button>
  <button class="f" data-k="sev" data-v="med" aria-pressed="false">medium</button>
  <button class="f" data-k="sev" data-v="low" aria-pressed="false">low</button>
  <button class="f" data-k="sev" data-v="all" aria-pressed="true">any</button>
  <span style="flex:1"></span>
  <b><label for="tagsel">tag</label></b>
  <select id="tagsel" aria-label="Filter by tag">
    <option value="all">any tag — {len(open_rows)} open &middot; {len(rows)} total</option>{tagopts}
  </select>
  <button class="f" id="tagclear" hidden>clear tag</button>
</div>
{unread_box}{drift}

<div id="list">
{''.join(card(r, data) for r in open_rows)}
{''.join(card(r, data) for r in closed_rows)}
</div>
<p class="empty" id="none" hidden>Nothing matches that combination.</p>

<div class="foot">
<b>Source</b> docs/backlog.md @ <b>{sha}</b> — last edited {edited}<br>
<b>Rows parsed</b> {len(rows)} &nbsp;·&nbsp; <b>open</b> {len(open_rows)} &nbsp;·&nbsp;
<b>closed</b> {len(closed_rows)} &nbsp;·&nbsp; open by severity: crit {by_sev['crit']},
high {by_sev['high']}, med {by_sev['med']}, low {by_sev['low']}, unmarked {by_sev['none']}<br>
<b>By status</b> <span id="bystatus">{', '.join(f'{v} {by_state[v]}' for v in _BS.STATUSES)}; undecided {n_pending}</span><br>
<b>Open/closed rule</b> the Status cell's first word: {_rule_words(True)} closed; {_rule_words(False)} open
(<code>scripts/backlog_vocab.py</code>). A row still waiting
for the owner's answer to backlog #471 has no word yet and is marked <i>undecided</i>; it reads by the old rule (a ✅
in its Status cell, the cell <code>scripts/check-docs.py</code> reads)<br>
<b>Regenerate</b> python3 scripts/gen-backlog-page.py &nbsp;·&nbsp; <b>Built</b> {stamp}
</div>
</div>

<script>/*stateShown:begin*/{state_shown_js()}/*stateShown:end*/
(function(){{
  var f = {{state:'open', sev:'all', tag:'all'}};
  var items = [].slice.call(document.querySelectorAll('.item'));
  function apply(){{
    var n = 0;
    items.forEach(function(el){{
      var st = el.dataset.state, sv = el.dataset.sev;
      var okS = stateShown(f.state, st);
      var okV = f.sev === 'all'
        || (f.sev === 'high' && (sv === 'high' || sv === 'crit'))
        || (f.sev === 'med' && sv === 'med')
        || (f.sev === 'low' && (sv === 'low' || sv === 'none'));
      // TAGS ARE A LIST, not a value: an item tagged `cloud / money` carries both `cloud` and
      // `cloud / money`, so asking for the family finds the members.
      var tg = (el.dataset.tags || '').split('|');
      var okT = f.tag === 'all' || tg.indexOf(f.tag) !== -1;
      var show = okS && okV && okT;
      el.hidden = !show;
      if (show) n++;
    }});
    document.getElementById('none').hidden = n > 0;
  }}
  document.querySelectorAll('button.f').forEach(function(b){{
    b.addEventListener('click', function(){{
      var k = b.dataset.k;
      f[k] = b.dataset.v;
      document.querySelectorAll('button.f[data-k="' + k + '"]').forEach(function(o){{
        o.setAttribute('aria-pressed', String(o === b));
      }});
      apply();
    }});
  }});
  var tagsel = document.getElementById('tagsel');
  var tagclear = document.getElementById('tagclear');
  function setTag(v){{
    f.tag = v;
    if (tagsel.value !== v) tagsel.value = v;
    tagclear.hidden = (v === 'all');
    apply();
  }}
  tagsel.addEventListener('change', function(){{ setTag(tagsel.value); }});
  tagclear.addEventListener('click', function(){{ setTag('all'); }});
  // Clicking a tag ON a card filters to it — the chip is the control, so the reader never has to
  // find the same word again in a dropdown of 27.
  document.addEventListener('click', function(ev){{
    var b = ev.target.closest ? ev.target.closest('button.tag') : null;
    if (!b) return;
    ev.preventDefault();
    setTag(b.dataset.tag);
    window.scrollTo({{top: 0, behavior: 'smooth'}});
  }});

  // A deep link (#i41) must win over the default filter, or the row it points at is hidden.
  if (location.hash && /^#i\\d+$/.test(location.hash)) {{
    var t = document.querySelector(location.hash);
    if (t && !stateShown('open', t.dataset.state)) {{
      document.querySelector('button.f[data-k="state"][data-v="all"]').click();
      t.scrollIntoView();
    }}
  }}
  apply();

  // ── "since your last visit" ────────────────────────────────────────────────────────────────
  //
  // The baseline is PER READER, and this page is static with no server-side notion of who is
  // looking, so it lives in localStorage. A first visit sets the baseline to now and says so
  // rather than flooring the reader with 41 NEW badges — the honest reading of "since your last
  // visit" when there has not been one.
  var KEY = 'backlog-table:lastSeen';
  var seen = document.getElementById('seen');
  var counts = document.getElementById('seencounts');
  var title = document.getElementById('seentitle');
  var sel = document.getElementById('sincesel');
  var only = document.getElementById('onlychanged');
  var mark = document.getElementById('marks');
  var newest = 0;
  items.forEach(function(el){{
    var c = +(el.dataset.changed || 0);
    if (c > newest) newest = c;
  }});

  var stored = parseInt(localStorage.getItem(KEY) || '', 10);
  var firstVisit = !(stored > 0);
  if (firstVisit) {{ stored = Math.floor(Date.now()/1000); localStorage.setItem(KEY, String(stored)); }}

  function baseline(){{
    var v = sel.value;
    if (v === 'visit') return stored;
    if (v === '0') return 0;
    return Math.floor(Date.now()/1000) - (+v) * 86400;
  }}

  function classify(){{
    var since = baseline(), n = 0, c = 0, u = 0, unknown = 0;
    items.forEach(function(el){{
      var b = el.querySelector('.badge');
      if (el.dataset.nohist) {{ unknown++; el.dataset.fresh = '0'; b.hidden = true; return; }}
      var first = +el.dataset.first, chg = +el.dataset.changed;
      var label = null;
      if (first > since) {{ label = 'new'; n++; }}
      else if (chg > since) {{
        if (stateShown('closed', el.dataset.state)) {{ label = 'closed'; c++; }}
        else {{ label = 'updated'; u++; }}
      }}
      el.dataset.fresh = label ? '1' : '0';
      b.hidden = !label;
      if (label) {{ b.textContent = label; b.className = 'badge b-' + label; }}
    }});
    var parts = [];
    if (n) parts.push(n + ' new');
    if (c) parts.push(c + ' closed');
    if (u) parts.push(u + ' updated');
    title.textContent = firstVisit && sel.value === 'visit'
      ? 'First visit — baseline set to now'
      : (sel.value === 'visit' ? 'Since your last visit' : 'Since ' +
         (sel.value === '0' ? 'the beginning' : sel.value + ' days ago'));
    counts.textContent = parts.length ? parts.join('  ·  ')
      : (firstVisit && sel.value === 'visit'
         ? 'changes will be highlighted from now on'
         : 'nothing has changed');
    if (unknown) counts.textContent += '  ·  ' + unknown + ' with no history';
    only.disabled = !parts.length;
    seen.hidden = false;
    if (only.getAttribute('aria-pressed') === 'true' && !parts.length) {{
      only.setAttribute('aria-pressed', 'false');
    }}
    apply();
  }}

  // Folded into the existing filter rather than bolted beside it — two independent hide/show
  // passes over the same elements is how one of them ends up silently winning.
  var baseApply = apply;
  apply = function(){{
    baseApply();
    if (only.getAttribute('aria-pressed') !== 'true') return;
    var n = 0;
    items.forEach(function(el){{
      if (!el.hidden && el.dataset.fresh !== '1') el.hidden = true;
      if (!el.hidden) n++;
    }});
    document.getElementById('none').hidden = n > 0;
  }};

  sel.addEventListener('change', classify);
  only.addEventListener('click', function(){{
    only.setAttribute('aria-pressed', String(only.getAttribute('aria-pressed') !== 'true'));
    apply();
  }});
  mark.addEventListener('click', function(){{
    stored = Math.max(newest, Math.floor(Date.now()/1000));
    localStorage.setItem(KEY, String(stored));
    firstVisit = false;
    sel.value = 'visit';
    only.setAttribute('aria-pressed', 'false');
    classify();
  }});
  classify();
}})();
</script>
<script>{page_chrome.chrome_script()}</script>
"""


# ─── self-test ──────────────────────────────────────────────────────────────────────────────────

SAMPLE = """## Items

| # | Item | Touches | Size | Bundle | Status |
|---|------|---------|------|--------|--------|
| 1 | 🟠 **Alpha** — a thing that `breaks` | lib/a.ts | M + design | A | open pending |
| 2 | ✅ (was 🟡) **Beta** — done now | lib/b.ts | S | A | done ✅ **MERGED** |
| 3 | 🟢 **Gamma** — small | c.ts | XS | (loose) | open ⚠ half done |

## Found during testing (2026-06-19/20)

| # | Item | Status |
|---|------|--------|
| 9 | ✅ **Delta** — a bug | done ✅ fixed |
"""


# ⚠ Every row below is one a HUMAN would call a row of this table, and every one of them is a
# decoration this file's own house style already uses somewhere: a ⭐ headline marker, a `#` before
# an id, an indent. `parse` reads none of them, and until backlog #110 it said nothing.
DECORATED = """## Items

| # | Item | Touches | Size | Bundle | Status |
|---|------|---------|------|--------|--------|
| 1 | 🟠 **Alpha** — read normally | a.ts | S | A | open pending |
| ⭐2 | 🟠 **Star** — a ⭐ ahead of the number | b.ts | S | A | open pending |
| #3 | 🟠 **Hash** — a # ahead of the number | c.ts | S | A | open pending |
 | 4 | 🟠 **Indent** — one leading space | d.ts | S | A | open pending |
⭐| 5 | 🟠 **Outside** — the ⭐ is before the pipe, so nothing about this line starts with one | e.ts | S | A | open pending |
"""


# ── link contrast, MEASURED on the emitted stylesheet ───────────────────────────────────────────
# ⟲ Added 2026-08-29. This page carried FIVE per-container link rules, every one of them correct,
# and still served three links at the browser default #0000EE — 1.98:1 on the dark --ground, 1.84:1
# on --card, against WCAG AA's 4.5 — because those links sat in containers nobody had enumerated
# (.prose and .status, rendered from md(r['body']), so the count grows with the backlog).
#
# A guard asserting those five selectors were PRESENT would have passed on exactly that page. So
# this measures the RATIO instead, across every palette block. The sibling defect in
# gen-dashboard.py was found the same day by a guard that checked presence and let three
# colour-value mutations through; see the note above contrast_failures there.
# ⟲ Round 2 replaced a flat FOREGROUNDS x SURFACES cross-product, which was wrong in both
# directions and passed only because the data hid it. It MISSED `.num a{color:inherit}` — 70 of
# this page's links, taking their colour from `.num` (`--ink-3`) — so a mutation to 1.37:1
# SURVIVED at 64/64. And it would have over-asserted: `--ink-3` measures 4.26:1 on `--ground`
# and 4.22:1 on `--pending-bg`, under AA, so simply adding it to the foreground list reddens a
# CORRECT page. `.num a` only ever renders inside `.item`, whose background is `--card`.
#
# So: explicit (foreground, surface) pairs. The cross-product asserted pairs that never occur
# and missed pairs that do.
LINK_MIN = 4.5
LINK_PAIRS: tuple[tuple[str, str], ...] = (
    # `a` is unscoped, so its colour can land on any surface the page paints.
    ("--structural", "--ground"), ("--structural", "--card"),
    ("--structural", "--panel"), ("--structural", "--pending-bg"),
    ("--ink-3", "--card"),        # .num a inherits .num's colour; .item is --card
    ("--ink", "--card"),          # .num a:hover
)

# Every selector in this page's stylesheet that colours a link, and where its colour comes from.
# `link_rule_drift` asserts the emitted CSS still matches this exactly — that is the ONLY thing
# keeping LINK_PAIRS honest as the page grows. Round 2's defect was a link rule the model had
# never heard of; a new one now fails loudly instead of being silently unmeasured.
# `.depmap a` sets no colour (SVG, coloured by fill) and is listed so its absence is deliberate.
LINK_RULES: dict[str, str] = {
    "a": "var(--structural)",
    ".qabody a": "var(--structural)",
    ".rootref a": "var(--structural)",
    "td.mono a": "var(--structural)",
    ".num a": "inherit",
    ".num a:hover": "var(--ink)",
    ".depmap a": "",
    ".depmap a:hover .n": "",
}

# ⟲ Round 2, second pass. Modelling `.num a` as "inherit" was NOT enough: repointing the
# PARENT — `.num{color:var(--ink-3)}` -> `var(--line)`, 1.37:1 — left `.num a` itself untouched,
# so the drift check saw nothing and the contrast check went on measuring `--ink-3`, a variable
# the links no longer use. MEASURED: that mutation survived at 69/69 against the first version
# of this guard. An inherited colour has to be modelled at its SOURCE, or the model describes a
# page that no longer exists.
LINK_INHERITS: dict[str, tuple[str, str]] = {
    ".num a": (".num", "var(--ink-3)"),
}


def _luminance(colour: str) -> float:
    """WCAG relative luminance of an #rgb or #rrggbb colour."""
    h = colour.lstrip("#")
    if len(h) == 3:
        h = "".join(c * 2 for c in h)
    if len(h) != 6:
        raise ShapeError(f"not a hex colour: {colour!r}")

    def chan(c: float) -> float:
        return c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4

    r, g, b = (int(h[i:i + 2], 16) / 255 for i in (0, 2, 4))
    return 0.2126 * chan(r) + 0.7152 * chan(g) + 0.0722 * chan(b)


def link_contrast_errors(page: str, minimum: float = LINK_MIN) -> list[str]:
    """Every link-colour / surface pair below `minimum`, in EVERY :root palette.

    All four blocks are checked, not just the two media-query ones.

    ⚠ THIS SENTENCE USED TO BE FALSE, and that is worth keeping. It read "the page has a
    manual theme toggle, so `:root[data-theme=…]` is live CSS, not decoration" — and no
    such toggle existed anywhere in the repo. Measured 2026-08-31 for backlog #76:
    `setAttribute('data-theme')` and `documentElement.dataset.theme` returned ZERO hits
    across `scripts/` and across every live page. The palettes were written in
    anticipation, the control was never built, and a guard spent real work validating
    renderings no reader could reach while stating the opposite as fact. It is true now
    because `page_chrome.theme_control()` is on the page and `page_chrome.assert_wired()`
    refuses to write a page where it would not work — a claim about a mechanism needs the
    mechanism, not a comment.

    RAISES ShapeError when it cannot find the palettes or the unscoped rule. A contrast
    check that never reached a stylesheet has not passed — and from a list of zero
    failures the two are indistinguishable.
    """
    blocks = re.findall(r'(:root(?:\[data-theme="\w+"\])?)\{([^}]*)\}', page)
    if len(blocks) < 2:
        raise ShapeError(f"expected several :root palettes, found {len(blocks)}")
    # ANCHORED to the start of a line, and that is load-bearing. A bare substring test
    # for "a{color:var(--structural)}" is satisfied by the SCOPED rules — `.qabody a{…}`,
    # `.rootref a{…}` and `td.mono a{…}` all contain it — so it stays true with the
    # unscoped rule deleted, which is precisely the state that shipped. Measured while
    # writing this guard: the unanchored version passed on the defect it exists to catch.
    if not re.search(r"^a\{color:var\(--structural\)\}", page, re.M):
        raise ShapeError("no UNSCOPED a{} rule — links outside the scoped selectors "
                         "fall back to the browser default")

    def hexes(body: str) -> dict[str, str]:
        return dict(re.findall(r"(--[a-z0-9-]+):\s*(#[0-9a-fA-F]{3,6})\b", body))

    base = hexes(blocks[0][1])
    if not base:
        raise ShapeError("the first :root palette parsed EMPTY")
    out: list[str] = []
    for sel, body in blocks:
        pal = {**base, **hexes(body)}          # later blocks OVERRIDE, they do not replace
        for fg, bg in LINK_PAIRS:
            if fg not in pal or bg not in pal:
                out.append(f"{sel}: {fg} or {bg} is undefined")
                continue
            a, b = _luminance(pal[fg]), _luminance(pal[bg])
            ratio = (max(a, b) + 0.05) / (min(a, b) + 0.05)
            if ratio < minimum:
                out.append(f"{sel}: {fg} {pal[fg]} on {bg} {pal[bg]} = {ratio:.2f}:1")
    return out


def link_rule_drift(page: str) -> list[str]:
    """Selectors that colour a link but are not in LINK_RULES, and vice versa.

    LINK_PAIRS is a hand-written model of where link colours land, and a hand-written model
    goes stale the moment someone adds a rule. This is what makes it fail loudly instead:
    round 2's defect was `.num a{color:inherit}`, a rule the model had never heard of, whose
    70 links were therefore never measured. Any NEW link rule now reddens this case until it
    is added here and paired in LINK_PAIRS.
    """
    css = page[page.index("<style>"):page.index("</style>")]
    colours: dict[str, str] = {}
    for sel, body in re.findall(r"([^{}\n]*?)\{([^}]*)\}", css):
        m = re.search(r"color:\s*([^;}]+)", body)
        colours[sel.strip()] = m.group(1).strip() if m else ""
    found = {s: c for s, c in colours.items() if re.search(r"(^|[\s>])a($|[:\s.])", s)}
    if not found:
        raise ShapeError("found NO link rules at all — the selector scan is broken, not the page")
    out = []
    # An inherited link colour lives on the PARENT, so that is where drift has to be detected.
    for sel, (parent, want) in LINK_INHERITS.items():
        if sel not in found:
            out.append(f"LINK_INHERITS names {sel!r} but the page no longer emits it")
        elif parent not in colours:
            out.append(f"{sel!r} inherits from {parent!r}, which the page no longer emits")
        elif colours[parent] != want:
            out.append(f"{sel!r} inherits from {parent!r}, modelled {want!r} but emitted "
                       f"{colours[parent]!r} — LINK_PAIRS is now measuring the wrong variable")
    for sel in sorted(set(found) | set(LINK_RULES)):
        want, got = LINK_RULES.get(sel), found.get(sel)
        if want is None:
            out.append(f"UNMODELLED link rule {sel!r} -> {got!r}: add it to LINK_RULES and pair "
                       f"its colour in LINK_PAIRS, or its links go unmeasured")
        elif got is None:
            out.append(f"LINK_RULES names {sel!r} but the page no longer emits it")
        elif want != got:
            out.append(f"{sel!r} colour changed: modelled {want!r}, emitted {got!r}")
    return out


def self_test() -> int:
    """The suite, inside `fixture_git.isolated()`: it builds git repositories (backlog #373)."""
    import fixture_git
    with fixture_git.isolated():
        return _self_test_spaced()


def _self_test_spaced() -> int:
    """The suite in a second isolated folder, made inside one whose name holds spaces: a path that is cut at one is a red
    case on every machine (backlog #1146). The first block removes both; a signal that ends Python without its clean-up
    (a plain SIGTERM) leaves them, as it did before."""
    import fixture_git
    from unittest import mock
    spaced = tempfile.mkdtemp(prefix="backlog page with a space-")
    with mock.patch.object(tempfile, "tempdir", spaced), fixture_git.isolated():
        return _self_test_body()


def _self_test_body() -> int:
    cases: list[tuple[str, "Callable[[], object]", bool]] = []

    def case(name, fn):
        cases.append((name, fn, False))

    # explain wave 2 Task 13 (cut I; spec §8 Q5 carrying wave-1 Q7-A and Q8-A): a REAL-CONTENT case reads this
    # repository's own content — docs/backlog.md or docs/backlog-page.json (Task 14 moved the regen hook's cases to
    # the hook's own suite). It runs where those are this repository's (`fixture_git.is_source_repository`), and
    # anywhere else it is NOT RUN by name, never failed and never passed. Every other case builds its own world and
    # runs everywhere: a `case` that reads the real backlog fails in a fresh repository, which is what
    # `check-explain-waves.py`'s `w2-suites-fresh` reads.
    def real_case(name, fn):
        cases.append((name, fn, True))

    import fixture_git
    _here = fixture_git.is_source_repository(REPO)

    # plan Task 10: this repository's page content, read once the way `main` reads it. Every case that drove the real
    # page through the five literals hands `build`, `card` and the rest this instead, so each asserts what it did.
    # r1 CL-M1: with no data file (or one that will not load) the suite still reaches its tally. `_real` is then a
    # stand-in whose every use raises naming the file, and each value derived from it at body level goes through
    # `_from_real`, which hands back that same stand-in. So each case that reads this repository's content FAILS inside
    # its case, naming the file, and nothing raises before the first case runs (it was a StopIteration traceback).
    class _NoRealData:
        def __init__(self, why: str) -> None:
            self._why = f"{why} — this case reads this repository's page content from that file"

        def _refuse(self, *_args, **_kwargs):
            raise FileNotFoundError(self.__dict__["_why"])

        __getattr__ = __iter__ = __contains__ = __getitem__ = __len__ = __bool__ = __str__ = _refuse
        __eq__ = __ne__ = __lt__ = __gt__ = __le__ = __ge__ = __hash__ = _refuse

    def _from(real, fn):
        """`fn()`, a value derived from `real`; `real` itself when it is the stand-in."""
        return real if isinstance(real, _NoRealData) else fn()

    try:
        _real = (load_page_data(DATA) if DATA.exists() or DATA.is_symlink()
                 else _NoRealData(f"{DATA}: absent"))
    except PageDataError as exc:
        _real = _NoRealData(" ".join(str(exc).split()))

    def _from_real(fn):
        return _from(_real, fn)

    # backlog #471 Task 6: every read of the REAL backlog in this suite goes through here. A refusal is recorded and
    # the file re-read with a vocabulary that admits any word, so collection goes on and every case still reports;
    # the case below is what fails on it. (Each read is eager, so one refusal raised before any case could print a
    # `[FAIL]` line naming what it killed: the mutant that removes the pending test was killed but not attributed.)
    _real_refused: list[str] = []

    class _AnyWord(tuple):
        def __contains__(self, _word) -> bool:
            return True

    def _real_parse() -> list[dict]:
        text = BACKLOG.read_text().splitlines()
        try:
            return parse(text)
        except ShapeError as exc:
            _real_refused.append(str(exc))
            saved = _BS.STATUSES
            _BS.STATUSES = _AnyWord(saved)
            try:
                return parse(text)
            finally:
                _BS.STATUSES = saved

    def _from_backlog(fn):
        """`fn()`, a value derived at body level from the real backlog; with no backlog, the stand-in that raises naming
        it (explain wave 2 Task 13: such a value was read eagerly, so a fresh repository raised before the first case)."""
        return fn() if BACKLOG.is_file() else _NoRealData(f"{BACKLOG}: absent")

    def _from_content(fn):
        """`fn()`, a value derived at body level from the real backlog AND the real data file; the first absent one's
        stand-in otherwise."""
        return _from_real(lambda: _from_backlog(fn))

    real_case("the real backlog parses: every row outside the pending set carries one of the four words",
              lambda: bool(_real_parse()) and not _real_refused)

    def _msg_of(fn) -> str:
        try:
            fn()
        except Exception as exc:                   # noqa: BLE001 - the message is the subject
            return str(exc)
        return ""

    case("explain wave 2 Task 10 r1 CL-M1: with no data file the suite's stand-in for this repository's content "
         "raises naming the file on every use (an attribute, iteration, membership, indexing, a comparison), and a "
         "value derived from it is that stand-in, so a real-content case fails inside its case, never before the tally",
         lambda: (lambda s: ([("w2-absent/backlog-page.json" in _msg_of(f)) for f in (
             lambda: s.depends, lambda: list(s), lambda: 1 in s, lambda: s[0], lambda: 3 != s, lambda: s.count("x"))],
             _from(s, lambda: 1 / 0) is s, _from(PageData(), lambda: 7)))(
             _NoRealData("/x/w2-absent/backlog-page.json: absent"))
         == ([True] * 6, True, 7))

    def _unread_of(src: Sequence[str]) -> list[str]:
        """Parse `src` for its DROPPED lines only. Called inside a lambda, never above one."""
        seen: list[str] = []
        parse(src, unread=seen)
        return seen

    def _legacy_parse(src, unread=None):
        """backlog #471 Task 5: `parse` over rows that are all PENDING (today's rule) — for a case about the old
        reading, which still reads a pending row until the owner answers it."""
        with _BS.bound_pending(_BS.EVERY_ROW):
            return parse(src, unread)

    lines = SAMPLE.splitlines()
    rows = parse(lines)
    by = {r["num"]: r for r in rows}

    case("backlog #1146: the suite's temp folder is in a folder whose name holds a space, and its children get the same one",
         lambda: (" " in os.path.basename(os.path.dirname(tempfile.gettempdir())), subprocess.run(
             [sys.executable, "-c", "import tempfile; print(tempfile.gettempdir())"],
             capture_output=True, text=True, timeout=60).stdout)
         == (True, tempfile.gettempdir() + "\n"))

    def _wrote_path(out: str) -> "str | None":
        """The path of a run's `wrote` line, whole: only the count of rows that ends the line is not part of it, so a
        path may hold a space, or two and a bracket (backlog #1146). BOUND: a path that itself ends in such a count, or
        that holds a line break, is cut there."""
        m = re.search(r"^wrote (.+?)(?:  \(\d+ rows, [^()]*\))?$", out, re.M)
        return None if m is None else m.group(1)

    case("backlog #1146: the path of a `wrote` line is read whole, with two spaces and a bracket inside it, with the count "
         "of rows behind it and without",
         lambda: [_wrote_path(s) for s in ("x\nwrote /a/b  (c)/p.html  (3 rows, 2 open)\ny", "wrote /a/b  (c/p q.html",
                                           "wrote /a/p.html  (1 rows, 0 open, Ask tray lifted)", "nothing")]
         == ["/a/b  (c)/p.html", "/a/b  (c/p q.html", "/a/p.html", None])
    case("reads both tables, six-column and three-column", lambda: len(rows) == 4)

    def _published(text):
        """(the rows `publish_rows` tells page_markup exist, its warning) for a backlog holding `text`
        (None: no file). `page_markup.ROWS` is restored, so no later case sees it."""
        saved = page_markup.ROWS
        try:
            with tempfile.TemporaryDirectory() as tmp:
                if text is None:                # a checkout with no docs/ at all
                    warn = publish_rows(pathlib.Path(tmp) / "not-a-checkout")
                    return page_markup.ROWS, warn
                (pathlib.Path(tmp) / "docs").mkdir()
                (pathlib.Path(tmp) / "docs" / "backlog.md").write_text(text)
                warn = publish_rows(pathlib.Path(tmp))
                return page_markup.ROWS, warn
        finally:
            page_markup.use_rows(saved)

    case("publish_rows: the rows THIS parser reads are the rows that exist (backlog #470)",
         lambda: _published(SAMPLE) == (frozenset(r["num"] for r in rows), None))
    case("publish_rows: an unreadable backlog WARNS and leaves every key linked, never an empty set",
         lambda: (lambda got: got[0] is None and "NOT READ" in (got[1] or ""))(_published(None)))
    case("the three-column row is read against ITS header", lambda: by[9]["title"] == "Delta")
    case("a row whose width disagrees with its header RAISES", lambda: _raises(
        lambda: parse(["| # | Item | Status |", "|---|---|---|", "| 5 | x | y | z |"]), ShapeError))
    case("a row before any header RAISES rather than guessing", lambda: _raises(
        lambda: parse(["| 5 | x | open y |"]), ShapeError))

    # ── backlog #394 — ONE kind per row and explicit parent links, in a marker ending the Item cell ──
    _K = ("| # | Item | Touches | Size | Bundle | Status |\n|---|---|---|---|---|---|\n"
          "| 17 | **Root** body ⟦kind: story⟧ | x | S | (tooling) | open |\n"
          "| 19 | **Child** split out of #17 ⟦kind: task · part of: backlog #17 · epic: feature-map⟧ | x | S "
          "| (tooling) | open |\n"
          "| 20 | **Bare** no marker | x | S | (tooling) | open |\n")
    _kr = {r["num"]: r for r in parse(_K.splitlines())}
    case("#394: the kind and the parents are READ from the marker",
         lambda: [(_kr[n]["kind"], _kr[n]["parents"]) for n in (17, 19, 20)]
         == [("story", []), ("task", [("backlog", 17), ("epic", "feature-map")]), (None, [])])
    case("#394: the marker is not part of the item's text — title and body never show it",
         lambda: ("⟦" not in _kr[19]["body"], _kr[19]["title"]) == (True, "Child"))
    case("#394: the kind is NOT a tag — the Bundle cell is untouched, so the features checker cannot read it as an area",
         lambda: cell_tags(_kr[19]["bundle"]) == (["tooling"], False))
    case("⛔ #394: an UNKNOWN kind is refused, naming the row",
         lambda: _raises(lambda: kind_mark("**x** ⟦kind: decision⟧", "7"), ShapeError)
         and "unknown kind 'decision'" in _msg_of(lambda: kind_mark("**x** ⟦kind: decision⟧", "7")))
    case("#394: a refusal NAMES the row it is about",
         lambda: ("row 7:" in _msg_of(lambda: kind_mark("**x** ⟦kind: epic⟧", "7")),
                  "row 312:" in _msg_of(lambda: kind_mark("**x** ⟦kind: epic⟧", "312"))) == (True, True))
    case("⛔ #394: a marker that does not START with kind: is refused, and says so",
         lambda: "must start `kind:`" in _msg_of(lambda: kind_mark("**x** ⟦part of: backlog #1⟧", "7")))
    case("⛔ #394: a parent field in any other shape is refused (a bare #N, a tag)",
         lambda: [_raises(lambda f=f: kind_mark(f"**x** ⟦kind: task · {f}⟧", "7"), ShapeError)
                  for f in ("part of: #17", "(tooling)", "parent: backlog #17")] == [True, True, True])
    case("⛔ #394: a ⟦…⟧ that does not END the cell, or a second one, is refused",
         lambda: [_raises(lambda t=t: kind_mark(t, "7"), ShapeError)
                  for t in ("**x** ⟦kind: task⟧ trailing prose", "**x** ⟦kind: task⟧ ⟦kind: story⟧")]
         == [True, True])
    case("#394: a row with NO kind is REPORTED, never guessed",
         lambda: missing_kind_notes(list(_kr.values())) == [
             "row 20 declares no kind — add `⟦kind: story|task|defect⟧` at the end of its Item cell"])
    case("⛔ #394: a parent naming a missing row, the row itself or an unregistered anchor is refused",
         lambda: parent_errors([dict(_kr[19], parents=[("backlog", 99), ("backlog", 19), ("epic", "nope")])]
                               + [_kr[17]], {"feature-map"})
         == ["row 19: `part of: backlog #99` names a row that does not exist",
             "row 19 names ITSELF as its parent",
             "row 19: `epic: nope` is not a current, settled node in docs/features.md"])
    # explain wave 2 Task 7 (cut E): the three cases that read the node tree through `node_slugs` left with it. The
    # former-slug and the empty-vocabulary assertions moved to the features checker's own suite; the proposed-node
    # one it already held ("F3: an epic naming a proposed node FAILS the gate").
    case("#394: valid parents raise nothing", lambda: parent_errors(list(_kr.values()), {"feature-map"}) == [])
    _kc = _from_real(lambda: card(dict(_kr[19], hist=None), _real))
    real_case("#394: the card SHOWS the kind, LINKS a backlog parent and draws an epic as plain marked text (cut E)",
              lambda: ('data-kind="task"' in _kc, '<b>kind </b>task' in _kc,
                       '<a href="#i17">backlog #17</a>' in _kc,
                       f'<b>epic </b><span class="epic-slug" title="{EPIC_TITLE}">feature-map</span>' in _kc,
                       '<a href="/goals">' in _kc)
              == (True, True, True, True, False))
    real_case("#394: a kind-less card says so in its data attribute, not a guess",
              lambda: 'data-kind="none"' in card(dict(_kr[20], hist=None), _real))

    # ── backlog #110 — a line inside a table that is NOT read must be REPORTED ──────────────────
    # The sibling branch (a row whose width disagrees with its header) has raised since day one.
    # This one was a bare `continue`, and the page's completeness invariant could not see it
    # because expectation and subject both came out of `parse`.
    #
    # ⚠ Every case here calls through a FUNCTION rather than a value computed once above. A fixture
    # evaluated at registration time takes the whole suite down with it, and a suite that dies emits
    # no `FAIL <name>` line at all — which reads to a harness as "no case covered this", the exact
    # report-format contract this repo measured on 2026-09-10.
    def _dropped() -> list[str]:
        return _unread_of(DECORATED.splitlines())

    # ── THE RULE: inside a block, anything not read is reported, whatever it looks like ──────────
    case("a ⭐ before the number is reported, not silently dropped",
         lambda: any("⭐2" in ln for ln in _dropped()))
    case("a # before the number is reported",
         lambda: any("#3" in ln for ln in _dropped()))
    case("one leading space is reported",
         lambda: any(ln.strip().startswith("| 4 |") for ln in _dropped()))
    # ⭐ r1 finding M-3 (Claude). A decoration OUTSIDE the leading pipe was a silent miss under the
    # first rule, and worse than a miss: the line did not look like a table line, so it ended the
    # block and switched the guard off for every row below it.
    case("a ⭐ before the PIPE is reported — the rule is not a spelling test",
         lambda: any(ln.startswith("⭐|") for ln in _dropped()))
    case("all four decorations are caught, and the readable row still parses",
         lambda: len(_dropped()) == 4
         and [r["num"] for r in parse(DECORATED.splitlines())] == [1])
    case("a line with a single pipe inside a block is reported",
         lambda: _unread_of(["## Items", "| # | Item | Status |", "|---|---|---|",
                             "| 5 | x | open y |", "|⭐6"]) == ["|⭐6"])
    # ⭐ r1 finding M-3 (Claude). `| | | |` is a half-typed row somebody is about to fill in.
    # ⚠ THE POSITION IS THE WHOLE CASE, and the first version of it was unfalsifiable: written with
    # the blank row in the BODY it passes whatever `SEPARATOR_ROW` says, because down there nothing
    # consults the regex at all. Reverting the hyphen requirement killed 0 of 108 cases. It has to
    # sit DIRECTLY under the header — the one position where the regex decides — or it is testing
    # the premise instead of the branch.
    case("an all-blank row DIRECTLY under the header is a row, not a delimiter",
         lambda: _unread_of(["## Items", "| # | Item | Status |", "| | | |",
                             "| 5 | x | open y |"]) == ["| | | |"])
    case("a colons-only row directly under the header is a row too",
         lambda: _unread_of(["## Items", "| # | Item | Status |", "| : | : | : |",
                             "| 5 | x | open y |"]) == ["| : | : | : |"])
    case("an all-blank row in the BODY is reported as well",
         lambda: _unread_of(["## Items", "| # | Item | Status |", "|---|---|---|",
                             "| 5 | x | open y |", "| | | |"]) == ["| | | |"])
    # ⭐ r1 finding M1 (Codex). The delimiter is a POSITION, not a spelling: the same text is a
    # valid GFM delimiter under a header and an ordinary row three lines down, so these two cases
    # MUST disagree about identical input.
    case("a hyphen-only row in the BODY is reported, not mistaken for a delimiter",
         lambda: _unread_of(["## Items", "| # | Item | Status |", "|---|---|---|",
                             "| 5 | x | open y |", "| - | - | - |"]) == ["| - | - | - |"])
    case("the same text DIRECTLY under the header IS the delimiter, and is not reported",
         lambda: _unread_of(["## Items", "| # | Item | Status |", "| - | - | - |",
                             "| 5 | x | open y |"]) == [])

    # ── THE POPULATION, asserted separately from the rule (portable-practices §21) ───────────────
    case("the delimiter under the header is not reported",
         lambda: not any(set(ln.strip()) <= set("|-: ") for ln in _dropped()))
    # ⟳ backlog #381 r4: a table that is not a declared one is REFUSED, naming its first line. This
    # case used to assert that such a table reported NOTHING — the silence the round-4 probe used.
    case("a table with no `| # |` header of its own REFUSES, naming the block",
         lambda: "'| Key | Meaning |'" in _shape_of(["## Items", "| Key | Meaning |", "|---|---|",
                                                      "| A | Bundle A |"]))
    case("…and a headerless block (it opens on a data row or a delimiter) REFUSES too",
         lambda: "⭐999" in _shape_of(["## Probe", "| ⭐999 | x | f | S | (n) | open |"])
         and "'|---|---|'" in _shape_of(["## Probe", "|---|---|", "| a | b |"]))
    # Codex r4's probe verbatim: master's gate read this row, and the round-3 parser skipped it.
    case("a table headed `| No |` REFUSES — the r4 probe",
         lambda: "'| No | Item | Touches | Size | Bundle | Status |'" in _shape_of(
             ["## Probe", "| No | Item | Touches | Size | Bundle | Status |", "|---|---|---|---|---|---|",
              "| ⭐999 | 🟡 **Probe** | f | S | (not-claimed) | open |"]))
    # ⛔ r1 finding H-1 was REVERSED by r3's Blocking, and this case records the reversal rather
    # than quietly dropping it. r1 asked for a legend table in the Items section to report nothing;
    # r2 delivered that by narrowing the report to a contiguous block, and r3 measured what the
    # narrowing cost — a decorated row below the block vanished exactly where a plain one rendered.
    # In a section where `header` is live, a legend row is NOT harmless: `| 5 | Bundle E |` there is
    # read as item 5, or raises on its width. So it is reported, and the delimiter is not.
    # ⟳ backlog #381 r4: an UNDECLARED legend now refuses outright; a DECLARED one in a section
    # where `header` is live is still reported, row by row.
    _LEGEND_DOC = ["## Items", "| # | Item | Status |", "|---|---|---|",
                   "| 5 | x | open y |", "", "Markers used above:", "",
                   "| Marker | Meaning |", "|---|---|", "| 🟠 | high |"]
    case("a legend table in the SAME section is reported — it is a hazard, not decoration",
         lambda: "'| Marker | Meaning |'" in _shape_of(_LEGEND_DOC)
         and _with_legend(lambda: _unread_of(_LEGEND_DOC))
         == ["| Marker | Meaning |", "|---|---|", "| 🟠 | high |"])
    # ⚠ r4 L-3. TWO `| # |` tables, which is what `docs/backlog.md` actually is — this is the
    # input that makes the header branch's `seen_delimiter` reset load-bearing.
    case("a second `| # |` table gets its own delimiter, not the first table's",
         lambda: _unread_of(["## Items", "| # | Item | Status |", "|---|---|---|",
                             "| 5 | x | open y |", "",
                             "## Found", "| # | Item | Status |", "|---|---|---|",
                             "| 9 | a | open b |"]) == [])
    # ⚠ r4 L-6. Right width, wrong column names — the third outcome, which used to be a traceback.
    case("a table whose columns are named differently REFUSES rather than crashing",
         lambda: _raises(lambda: parse(["## Items", "| # | Key | Note |", "|---|---|---|",
                                        "| 7 | a | b |"]), ShapeError))
    # ⛔ backlog #381 r2, Codex X1 — SCHEMA, not only shape. The probe verbatim: a six-column table
    # whose header misspells `Bundle` used to parse, giving every row an empty Bundle cell.
    _PROBE = ["## Probe", "| # | Item | Touches | Size | Bundel | Status |", "|---|---|---|---|---|---|",
              "| 999 | 🟡 **Probe** | f | S | (not-claimed) | open |"]
    case("a six-column table whose header misspells Bundle REFUSES, naming the table",
         lambda: "`## Probe`" in _shape_of(_PROBE) and "bundel" in _shape_of(_PROBE))
    case("both declared schemas parse, in any spacing and case",
         lambda: len(parse(["## Items", "|  #  | ITEM | Touches | Size |  Bundle  | Status |",
                            "|---|---|---|---|---|---|", "| 1 | x | f | S | (a) | open |",
                            "## Found", "| # | Item | Status |", "|---|---|---|", "| 2 | y | open |"])) == 2)
    _OWN = ["## Items", "| # | Item | Status |", "|---|---|---|",
            "| 5 | x | open y |", "", "## Markers", "",
            "| Marker | Meaning |", "|---|---|", "| 🟠 | high |"]
    case("a legend table in its OWN section reports nothing — once it is DECLARED",
         lambda: _with_legend(lambda: (_unread_of(_OWN), len(parse(_OWN)))) == ([], 1)
         and "'| Marker | Meaning |'" in _shape_of(_OWN))

    # ⭐⭐ THE BLOCKING FROM r3, AND ITS FALSIFIER. The two populations are asserted against EACH
    # OTHER, not each alone — which is the only form that can catch a report gate drifting narrower
    # than the read gate. Same context, same row, one character apart.
    _CONTEXTS = [
        [],                                                    # straight under the delimiter
        ["", "some prose"],                                    # after a blank line and prose
        ["### Notes"],                                         # after a sub-heading
        ["<!-- note -->"],                                     # after an HTML comment
        ["", "| Marker | Meaning |", "|---|---|", "| 🟠 | x |", ""],   # after a second table
        ["## Something else"],                                 # a NEW section: neither, and that
    ]                                                          # is what makes this non-vacuous

    def _read_vs_reported(ctx: list[str]) -> tuple[bool, bool]:
        head = ["## Items", "| # | Item | Status |", "|---|---|---|", "| 5 | x | open y |"] + ctx
        try:
            # ⚠ A RAISE COUNTS AS "not read", and it is the honest reading: with no live header the
            # plain row does not reach the page either — it stops the build LOUDLY, which is the
            # pre-existing fail-closed sibling this whole item was filed next to.
            read = any(r["num"] == 111 for r in parse(head + ["| 111 | new | open pending |"]))
        except ShapeError:
            read = False
        # ⟳ backlog #381 r4: the decorated row has THREE outcomes now — reported in `unread`,
        # REFUSED (a `ShapeError`, as loud as a report), or silent. Silent is the defect.
        seen: list[str] = []
        try:
            parse(head + ["| ⭐111 | new | pending |"], unread=seen)
        except ShapeError:
            return read, "refused"
        return read, "reported" if any("⭐111" in ln for ln in seen) else "silent"

    case("wherever a plain row would be READ, a decorated one is REPORTED",
         lambda: all(_read_vs_reported(c)[1] != "silent" for c in _CONTEXTS)
         and all(_read_vs_reported(c)[1] == "reported" for c in _CONTEXTS if _read_vs_reported(c)[0]))
    case("…and the pairing is not vacuous — it covers both answers",
         lambda: {_read_vs_reported(c)[0] for c in _CONTEXTS} == {True, False}
         and {_read_vs_reported(c)[1] for c in _CONTEXTS} == {"reported", "refused"})

    # ⟳ THE RESIDUE THAT WAS PINNED HERE IS CLOSED (backlog #381 r4). Where no `| # |` header is
    # live a decorated row was neither read nor reported, and this case asserted that silence as
    # "the one stated gap". It needed no allowlist of decorations after all: a row with no header is
    # a table BLOCK with no header, and `block_error` refuses the block, whatever its first cell.
    case("a decorated row where NO item table is open is REFUSED — the stated gap is closed",
         lambda: _raises(lambda: parse(["## Notes", "| ⭐111 | new | pending |"]), ShapeError)
         and _raises(lambda: parse(["## Notes", "| 111 | new | open pending |"]), ShapeError))

    # ⭐ r3, both halves. `row_ish`'s three-character prefix is a judgement, so both sides of it are
    # pinned: a decoration is short, prose that merely mentions a pipe is not.
    case("a three-character prefix before the pipe still reads as a decorated row",
         lambda: _unread_of(["## Items", "| # | Item | Status |", "|---|---|---|",
                             "-- | 5 | x |"]) == ["-- | 5 | x |"])
    case("prose that merely mentions a pipe is not a lost row",
         lambda: _unread_of(["## Items", "| # | Item | Status |", "|---|---|---|",
                             "| 5 | x | open y |",
                             "> paragraphs of literal `|` on GitHub. Both are enforced by a check"])
         == [])

    # ⭐ r3 finding M-2. A decorated row between the header and the delimiter used to consume the
    # one-line window, so the genuine delimiter was reported too — a false warning stapled to a
    # real one.
    case("a decorated row before the delimiter does not make the delimiter a finding",
         lambda: _unread_of(["## Items", "| # | Item | Status |", "| ⭐2 | x | y |",
                             "|---|---|---|", "| 5 | x | open y |"]) == ["| ⭐2 | x | y |"])
    # ⭐ r3, Codex. GFM's delimiter cell is `:?-+:?`, per CELL. Three spellings of this have been
    # wrong; these pin all three directions at once.
    case("a one-hyphen-per-cell delimiter is a delimiter (GFM, not the 3-hyphen convention)",
         lambda: is_delimiter("|-|-|-|") and is_delimiter("| - | - | - |")
         and is_delimiter("|:--|:-:|--:|"))
    # ⚠ `---|---` IS THE CASE, not `---|---|---`. Both spellings survive `.split("|")[1:-1]`,
    # which drops the outer CELLS instead of the outer PIPES; only a two-cell delimiter with both
    # outer pipes omitted tells them apart. Measured — the three-cell version left the mutant green.
    case("a delimiter may omit its outer pipes",
         lambda: is_delimiter("---|---") and is_delimiter("---|---|---")
         and is_delimiter("| --- | ---"))
    case("a horizontal rule is not a table delimiter",
         lambda: not is_delimiter("---") and not is_delimiter("- - -"))
    case("a cell that is not a delimiter cell makes it not a delimiter",
         lambda: not is_delimiter("| : | - | : |") and not is_delimiter("| | | |")
         and not is_delimiter("| 5 | x | open y |"))
    # ⚠ r4 finding M-2. Every negative above fails on its FIRST character, so none of them can see
    # the end anchor: dropping the `$` survived 152/152. A cell that STARTS like a delimiter and
    # then keeps going is the one that needs it — and it is a real half-typed row.
    case("a cell that starts like a delimiter and continues is not one",
         lambda: not is_delimiter("|--- draft, fill me in ---|---|")
         and not is_delimiter("|---x|---|"))
    # ⚠ r4 finding M-1, the boundary itself — 3 passes, 4 does not, and the negative is one
    # character over rather than a whole sentence over.
    case("the row_ish boundary is pinned on BOTH sides, at 3 and at 4",
         lambda: row_ish("abc| 5 | x |") and not row_ish("abcd| 5 | x |"))
    # ⚠ r2 finding L-1. The comment claimed a blank line AND `## ` both end the block; only the
    # first was pinned, and deleting the `## ` reset killed 0 of 110 cases. Same class as r1's L-3.
    # ⟳ backlog #381 r4: the row after the new section opens a NEW block, which has no header and
    # refuses — so the case still proves the `## ` line ended the first block.
    case("a new `## ` section closes the block",
         lambda: "`## Notes`" in _shape_of(["## Items", "| # | Item | Status |", "|---|---|---|",
                                           "| 5 | x | open y |", "## Notes", "| ⭐9 | x | y |"]))
    case("the block ends at a blank line",
         lambda: _unread_of(["## Items", "| # | Item | Status |", "|---|---|---|",
                             "| 5 | x | open y |", "", "ordinary prose"]) == [])
    # ⭐ r2 finding M3 (Codex). Healthy Markdown written directly under a table, with no blank line
    # between, is not a lost backlog row.
    case("a sub-heading straight after the table ends it, and is not reported",
         lambda: _unread_of(["## Items", "| # | Item | Status |", "|---|---|---|",
                             "| 5 | x | open y |", "### Notes", "ordinary prose"]) == [])
    case("an HTML comment straight after the table ends it, and is not reported",
         lambda: _unread_of(["## Items", "| # | Item | Status |", "|---|---|---|",
                             "| 5 | x | open y |", "<!-- note -->"]) == [])
    # ⭐ THE CONTROL. If this fires on well-formed input the ⚠ becomes noise, and a detector people
    # learn to skip is the failure mode backlog #92 is filed about.
    case("well-formed tables report nothing unread",
         lambda: _unread_of(SAMPLE.splitlines()) == [])
    # ⚠ r1 finding L-1 (Claude): the case that stood here passed with the whole feature deleted.
    # This one cannot — `parse` without the parameter raises TypeError — and it pins the property
    # that actually matters: collecting the dropped lines does not change what is read.
    case("passing `unread` changes nothing about what is READ",
         lambda: [r["num"] for r in parse(DECORATED.splitlines())]
         == [r["num"] for r in parse(DECORATED.splitlines(), unread=[])] == [1])

    # ── THE DELIVERY. r2 finding H-2: nine mutations reverting every channel round 1 added left
    # the suite 110/110 green. The rule was well covered and nothing asserted that a human is ever
    # told, which is this whole item's own failure mode wearing a different hat.
    # ⚠ THE REAL ROWS, not SAMPLE. `build` renders GROUPS and DEPENDS, which name real item
    # numbers, so a four-row fixture raises `KeyError(19)` before it can render anything. Memoised
    # because each call renders the whole page.
    _built_cache: dict[tuple, str] = {}

    def _built(unread: list[str]) -> str:
        if tuple(unread) not in _built_cache:
            _built_cache[tuple(unread)] = build(
                [dict(r, hist=None) for r in _real_parse()],
                "sha", "2026-01-01 00:00", "stamp", unread=list(unread), data=_real)
        return _built_cache[tuple(unread)]

    def _box(page: str, opener: str) -> str:
        """The one box, or "" — so a case cannot pass on a word that appears elsewhere on a
        2 MB page. `"INCOMPLETE" not in page` was the first spelling of the case below and it
        failed on a backlog ROW that happens to contain the word."""
        i = page.find(opener)
        return page[i:page.find("</div>", i) + 6] if i >= 0 else ""

    _INC, _DRIFT = "&#9888; this view is INCOMPLETE", "&#9888; this view is built from a grouping"

    # ⭐ PRE-EXISTING, and it falsified this change's own promise. `dependency_svg` indexed
    # `by_num[n]` for every number DEPENDS names; an unread row that is a dependency child took the
    # whole build down with a KeyError before any warning could print. Reproduced on master.
    def _without_dep_row() -> list[dict]:
        gone = next(iter(_real.depends))
        return [dict(r, hist=None) for r in _real_parse()
                if r["num"] != gone]

    real_case("the dependency map survives a number DEPENDS names but the file does not carry",
              lambda: isinstance(dependency_svg({r["num"]: r for r in _without_dep_row()}, _real), str)
              and isinstance(dependency_mermaid({r["num"]: r for r in _without_dep_row()}, _real), str))
    real_case("and so does the whole page — an unread dependency row does not take the build down",
              lambda: "&#9888; this view is INCOMPLETE" in build(
                  _without_dep_row(), "sha", "2026-01-01 00:00", "stamp", unread=["| ⭐17 | x | y |"], data=_real))

    # ── r3 H-1 / H-3 (Claude) and M3 (Codex): ONE drift list, both channels, both note families ──
    def _rows_missing(num: int) -> list[dict]:
        return [dict(r, hist=None) for r in _real_parse()
                if r["num"] != num]

    _dep = _from_real(lambda: next(iter(_real.depends)))

    # ⚠ r4 L-5. `contradiction_errors(rows)` is [] on the real file, so folding it into
    # `drift_notes_for` was unverified in either channel — `notes = []` survived. A synthetic row
    # that says ✅ in its marker and stays open is the input that gives the family a population.
    real_case("the contradiction family reaches the drift channel too",
              lambda: any("contradict" in n.lower() or "✅" in n
                          for n in drift_notes_for([dict(num=1, sev="done", closed=False, title="t",
                                                         body="b", section="Items", was="", touches="",
                                                         size="S", bundle="A", status="pending",
                                                         warned=False, hist=None, pending=True)], [], data=_real)))
    real_case("the GROUPS family reaches the drift channel at all",
              lambda: any("no longer open" in n for n in drift_notes_for(_drifted_rows([]), [], data=_real)))
    real_case("a GROUPS note is qualified while something is unread",
              lambda: any("no longer open" in n and "could not be READ this run" in n
                          for n in drift_notes_for(_drifted_rows([]), ["| ⭐2 | x |"], data=_real)))
    real_case("a DEPENDS note is qualified too, not just a GROUPS one",
              lambda: any("is not an open item" in n and "could not be READ this run" in n
                          for n in drift_notes_for(_rows_missing(_dep), ["| ⭐%d | x |" % _dep], data=_real)))
    real_case("and neither is qualified when nothing is unread",
              lambda: not any("could not be READ this run" in n
                              for n in drift_notes_for(_rows_missing(_dep), [], data=_real)))
    real_case("the page renders exactly the notes the builder produced",
              lambda: sorted(re.findall(r"<li>([^<]*)</li>",
                                        _box(_drifted(["| ⭐2 | x |"]), _DRIFT)))
              == sorted(html.escape(n) for n in drift_notes_for(_drifted_rows(["| ⭐2 | x |"]),
                                                                ["| ⭐2 | x |"], data=_real)))

    real_case("the page carries an INCOMPLETE box when a row could not be read",
              lambda: _INC in _built(["| ⭐2 | x | y |"]))
    real_case("and carries none when every row was read",
              lambda: _INC not in _built([]))
    real_case("the box quotes the line, so the reader can find it",
              lambda: "⭐2" in _box(_built(["| ⭐2 | x | y |"]), _INC))
    # ⚠ r2 finding L-3. Arbitrary file text reaches a rendered page here.
    real_case("the box escapes the line it quotes",
              lambda: "&lt;script&gt;" in _box(_built(["| <script> | x |"]), _INC)
              and "<script>" not in _box(_built(["| <script> | x |"]), _INC))

    # ⚠ r1 finding H-2 named this case and r2 found it had not been written: the drift box's
    # closing sentence reassured the reader that every row had been read, printed directly under a
    # box saying three had not. ⚠ THE DRIFT BOX ONLY RENDERS WHEN SOMETHING HAS DRIFTED, and the
    # real file has drifted in no way today — asserting on `_built` alone passed vacuously in BOTH
    # directions. So one row GROUPS names is forced closed, which is what produces the box.
    # ⚠ A NUMBER GROUPS NAMES AND `DEPENDS` DOES NOT — r4 finding H-1. The first GROUPS entry is
    # 17, which is also a DEPENDS key, so forcing it closed produced BOTH notes and every
    # GROUPS-side assertion was satisfied by the DEPENDS one. Deleting the whole GROUPS family from
    # the drift channel survived 152/152.
    _gnum = _from_real(lambda: next(n for *_, its in _real.groups for n in its if n not in _real.depends))

    def _drifted_rows(_unread: list[str]) -> list[dict]:
        return [dict(r, hist=None, closed=True) if r["num"] == _gnum else dict(r, hist=None)
                for r in _real_parse()]

    # Memoised like `_built` (backlog #231): seven calls over two distinct inputs, each a full page.
    _drifted_cache: dict[tuple, str] = {}

    def _drifted(unread: list[str]) -> str:
        if tuple(unread) not in _drifted_cache:
            _drifted_cache[tuple(unread)] = build(_drifted_rows(unread), "sha", "2026-01-01 00:00",
                                                  "stamp", unread=unread, data=_real)
        return _drifted_cache[tuple(unread)]

    real_case("the drift box exists to be asserted about (the fixture is not vacuous)",
              lambda: _DRIFT in _drifted([]) and _DRIFT in _drifted(["| ⭐2 | x |"]))
    real_case("the page does not claim every row was read while one was not",
              lambda: "every row on this page was read" in _box(_drifted([]), _DRIFT)
              and "every row on this page was read" not in _box(_drifted(["| ⭐2 | x |"]), _DRIFT))
    # ⚠ r2 finding H-1's other half: with a row unread, "no longer open" is a guess made from an
    # absence the unread row itself caused, and it was measured announcing that two OPEN items had
    # closed.
    real_case("a `no longer open` note is qualified while anything is unread",
              lambda: "could not be READ this run" in _box(_drifted(["| ⭐2 | x |"]), _DRIFT)
              and "could not be READ this run" not in _box(_drifted([]), _DRIFT))

    def _printed(unread: list[str]) -> list[str]:
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            report_unread(unread)
        return buf.getvalue().splitlines()

    case("exactly one printed line is marked ⚠ — the rest are indented detail",
         lambda: sum(1 for ln in _printed(["| ⭐2 | x |", "| ⭐3 | x |"]) if ln.startswith("⚠")) == 1
         and all(ln.startswith("   UNREAD: ")
                 for ln in _printed(["| ⭐2 | x |", "| ⭐3 | x |"])[1:]))
    case("nothing is printed when nothing was unread",
         lambda: _printed([]) == [])
    # ⭐⭐ THE END-TO-END CASE, and r3 finding H-2 is why the two source-shape proxies that stood
    # here are not enough on their own. They assert that two strings appear twice in `main`; they
    # cannot see whether the list those calls receive still holds anything. One inserted line —
    # `unread.clear()` after `attach_history` — killed the whole feature in production with both
    # proxies satisfied and the suite green. So `main` is RUN, against a doctored copy of the real
    # backlog, and both the terminal output and the written page are read back.
    #
    # ⚠ `attach_history` is stubbed: it reads every historical version of docs/backlog.md through
    # one `git cat-file --batch`, which is seconds of work irrelevant to this path. ⚠ `--out` and `$HOME` both
    # point into a `TemporaryDirectory`, so nothing reaches `~/explainers/`. The one file written
    # outside it is `main`'s intermediate fragment (`NamedTemporaryFile`, the system temp dir),
    # which is unlinked in its own `finally` — named here because r4 read the previous wording as
    # claiming otherwise.
    _e2e_cache: dict[int, tuple[str, str]] = {}
    _E2E_ROW = 3                                 # an open row of SAMPLE
    _E2E_DATA = {"version": 1, "summaries": {str(_E2E_ROW): "Gamma, one line"},
                 "groups": [{"title": "One group", "framing": "f", "falsifier": "x", "members": [1, _E2E_ROW]}],
                 "answers": {}, "roots": {"r": {"label": "The root", "detail": "d"}},
                 "depends": {str(_E2E_ROW): ["survives", "r", "n"]}, "notes": {}}

    def _e2e_cards() -> list[int]:
        return sorted(int(n) for n in re.findall(r'<article class="item"[^>]* id="i(\d+)">', _main_end_to_end()[1]))

    def _main_end_to_end() -> tuple[str, str]:
        if 0 in _e2e_cache:                      # ⚠ r4 L-8: called seven times, and each call
            return _e2e_cache[0]                 # re-rendered the page and spawned brief-compose.
        # ⚠ THE ROW MATTERS. Decorating an item nothing else mentions leaves `main`'s drift notes
        # identical whether or not they were told about the unread list, so `drift_notes_for(rows,
        # ())` passed 150/150 — r3 finding H-3 reopening itself. `_E2E_ROW` is named by the world's
        # DEPENDS and is a member of its one group, so its absence changes what the other notes say.
        # explain wave 2 Task 13 (cut I): the world is the suite's OWN — `SAMPLE` as the backlog and a data
        # file written here — so these cases run in any repository. Until then they doctored a copy of this
        # repository's backlog by a row its DEPENDS names; in a fresh repository that row is absent, the
        # replace changed nothing, and four of them failed with no unread row (measured in the wave-2 world).
        doctored = SAMPLE.replace(f"\n| {_E2E_ROW} |", f"\n| ⭐{_E2E_ROW} |", 1)
        with tempfile.TemporaryDirectory() as tmp:
            src = pathlib.Path(tmp) / "backlog.md"
            src.write_text(doctored)
            data_file = pathlib.Path(tmp) / "backlog-page.json"
            data_file.write_text(json.dumps(_E2E_DATA), encoding="utf-8")
            out = pathlib.Path(tmp) / "page.html"
            saved_data = globals()["DATA"]
            saved_backlog, saved_hist = globals()["BACKLOG"], globals()["attach_history"]
            saved_seed = globals()["_seed_retry"]
            saved_argv, saved_home = sys.argv, os.environ.get("HOME")
            saved_serve = os.environ.get("EXPLAINER_SERVE_ROOT")
            saved_repo = page_markup.REPO      # `main` sets it (backlog #470); later cases expect None
            saved_rows = page_markup.ROWS      # ...and the rows that exist, the same way
            buf = io.StringIO()
            try:
                globals()["BACKLOG"] = src
                globals()["DATA"] = data_file
                globals()["attach_history"] = lambda rows, text: None
                # explain wave 2 Task 12 (speed): no first-page seed retry. The composer still runs ONCE and refuses
                # (no page to lift a tray from), so this stays the no-Ask-tray arm the HOME note below names. Without
                # the stub `main` re-ran the composer with the seed page over this full-size page, a second compose
                # that took the suite from ~65 s to ~129 s and that no case here asserts on (the retry is behaviour
                # 8-10's subject, in a small world).
                globals()["_seed_retry"] = lambda rc, output: ([], "")
                sys.argv = ["gen-backlog-page.py", "--out", str(out)]
                # ⚠ HOME REDIRECTED (r4 L-7). Without it, WHICH of `main`'s two success arms this
                # exercises is decided by whether the developer happens to have `~/explainers/` —
                # so the case asserted about the composed page on one machine and the fallback
                # `write_text` on another, and its name said neither. Redirected, it is always the
                # no-Ask-tray arm; the tray arm is covered by the source-shape proxy below, which
                # is now a statement about a KNOWN gap rather than an unknown one. It is also the
                # insurance this project has already paid for once: until explain wave 2 Task 11 the
                # default destination resolved `Path.home()` at import, so only the explicit `--out`
                # kept the reader's live page out of this. `default_out` now reads the root when
                # `main` runs, and the explicit `--out` still wins over it.
                os.environ["HOME"] = tmp
                # r3 LOW-2: the composer's default root reads EXPLAINER_SERVE_ROOT before HOME
                # (`brief-compose.served_root`), so a developer's populated root would flip the arm back.
                os.environ.pop("EXPLAINER_SERVE_ROOT", None)
                with contextlib.redirect_stdout(buf):
                    main()
            finally:
                globals()["BACKLOG"] = saved_backlog
                globals()["DATA"] = saved_data
                globals()["attach_history"] = saved_hist
                globals()["_seed_retry"] = saved_seed
                sys.argv = saved_argv
                page_markup.use_repo(saved_repo)
                page_markup.use_rows(saved_rows)
                if saved_home is None:
                    os.environ.pop("HOME", None)
                else:
                    os.environ["HOME"] = saved_home
                if saved_serve is None:
                    os.environ.pop("EXPLAINER_SERVE_ROOT", None)
                else:
                    os.environ["EXPLAINER_SERVE_ROOT"] = saved_serve
            _e2e_cache[0] = buf.getvalue(), (out.read_text() if out.exists() else "")
            return _e2e_cache[0]

    # r3 LOW-1: the no-Ask-tray arm the comments above name is ASSERTED, not only claimed. Before the `_seed_retry`
    # stub this harness silently took the tray arm (the seed retry succeeded) and no case went red.
    case("main RUN end to end takes the no-Ask-tray arm (one compose, it refuses)",
         lambda: "WITHOUT the Ask tray" in _main_end_to_end()[0])
    case("main RUN end to end reports the unread row on the terminal",
         lambda: any(ln.startswith("⚠  UNREAD: 1 line(s)") for ln in _main_end_to_end()[0].splitlines()))
    case("…and the page it wrote carries the INCOMPLETE box naming that row",
         lambda: "&#9888; this view is INCOMPLETE" in _main_end_to_end()[1]
         and f"⭐{_E2E_ROW}" in _main_end_to_end()[1])
    # explain wave 2 Task 13 r1 (Codex M = Claude L-1): the size floor comes back, sized to THIS world. The page SAMPLE
    # builds measured 43,245 characters in the wave-2 world and 42,942 in a copy of this repository, and its last card
    # opens at about 31,200. 36,000 is far below the whole page and above every card, so a page cut short after its
    # cards (which the card list alone passes) goes red. Bound: a cut that keeps more than 36,000 characters passes.
    case("…and the page was written at all — an unread row does not stop the build",
         lambda: _e2e_cards() == [1, 2, 9] and len(_main_end_to_end()[1]) > 36_000)
    # explain wave 2 Task 13 (the spec's mutation): the card set IS SAMPLE's, read rows only — so a harness that reads
    # this repository's backlog again (where these cases would also pass, on its rows) goes red HERE, not only in a fresh
    # repository, where that read raises.
    case("explain wave 2 Task 13: main RUN end to end reads the suite's OWN backlog — its page's cards are exactly "
         "SAMPLE's rows less the unread one, and no other repository's",
         lambda: _e2e_cards() == sorted(r["num"] for r in parse(SAMPLE.splitlines()) if r["num"] != _E2E_ROW))
    # ⭐ r3 finding H-3, end to end. The terminal is the channel the hook surfaces at the moment
    # someone types the row; it was printing the flat, FALSE "no longer open" while the page — which
    # they may never open — got the qualified, true one.
    case("the terminal carries the SAME qualified notes the page does",
         lambda: "could not be READ this run" in _main_end_to_end()[0]
         and "could not be READ this run" in _main_end_to_end()[1])
    # ⚠ The two proxies are KEPT beside the run above, and they are proxies: they cover the arm the
    # end-to-end case did not happen to take (with or without the Ask tray), which no in-process
    # run can force without adding a test-only branch to `main`.
    case("both of main's success paths report — neither arm is silent",
         lambda: inspect.getsource(main).count("report_run(rows, unread, data)") == 2)
    case("main hands the unread list to BOTH parse and build — the box is wired",
         lambda: inspect.getsource(main).count("unread=unread") == 2)

    # ⭐ r4 finding H-2. `report_run`'s THIRD channel — the "no description in GROUPS" block — is
    # the only one that fires on the real `docs/backlog.md` today (ten items, #110 among them), and
    # three mutations deleting it left 152/152 green. It is asserted here through the same captured
    # stdout the other two channels use.
    def _run_printed(rows: list[dict], unread: list[str]) -> list[str]:
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            report_run(rows, unread, _real)
        return buf.getvalue().splitlines()

    # ⚠ Annotated: `dict(r, hist=None)`'s only typed keyword is `None`, so a checker infers
    # `dict[str, None]` and then calls every `r["num"]` a `None`. The annotation says what the row
    # actually is rather than what one keyword happens to look like.
    _REAL_ROWS: list[dict] = _from_backlog(lambda: [dict(r, hist=None) for r in _real_parse()])

    # ⛔ FOUR CASES RETIRED WITH THEIR SUBJECT, 2026-09-11 — the ONE sanctioned kind of coverage
    # fall, recorded here with the count and the reason rather than left as a silent drop.
    # `undescribed()` and `report_run`'s third channel are GONE: under backlog #90's clause 0 an
    # ungrouped open item is normal, so "N open item(s) have no description" is no longer a
    # finding to report. The cases were `the undescribed fixture is not vacuous`, `the
    # undescribed block is printed`, `...and it is SILENT when every open item has a sentence`
    # and `its count is the number of items with no sentence`.
    #
    # ⚠ THREE OF THOSE FOUR WERE WRITTEN THIS MORNING, to fix cases that measured the POPULATION
    # instead of the RULE. They were correct and they are still being deleted, because the rule
    # itself stopped existing — that is retirement-with-subject, not a ratchet fall. The
    # distinction matters: a case deleted because its subject is gone costs nothing; a case
    # deleted because it became inconvenient costs exactly the defect it used to catch.

    # ⚠ r4 finding M-3. The ⚠ PREFIX is the delivery mechanism — `explainer-serve` collects only
    # lines that start with it — and replacing it with three spaces survived 152/152 under both
    # HOMEs. Every drift note must carry it.
    real_case("every drift note is marked ⚠, which is what the Refresh button collects",
              lambda: all(any(ln.startswith("⚠  ") and note[:40] in ln
                              for ln in _run_printed(_drifted_rows([]), []))
                          for note in drift_notes_for(_drifted_rows([]), [], data=_real)))

    # explain wave 2 Task 14 (spec §8 Q6-B): the five cases that ran the regen hook's awk program live in
    # `scripts/check-regen-backlog-hook.py`, shipped with the hook, so this suite names no hook.

    # ── THE NOTE ────────────────────────────────────────────────────────────────────────────────
    # ⚠ It NAMES the line. A bare count says a row is missing and not which one, and this file has
    # already measured what an unactionable warning costs (r2 finding R2-9).
    case("the note quotes the offending line rather than counting it",
         lambda: any("⭐2" in ln for ln in unread_note(["| ⭐2 | x |"])))
    case("no note at all when nothing was unread",
         lambda: unread_note([]) == [])
    # ⭐ r3 finding M-6. The COUNT is the number a reader acts on, and `len(unread) + 1` in either
    # the note or the box heading passed 127/127. A box saying "2 line(s)" over one quoted line
    # sends someone hunting for a row that does not exist.
    case("the note's total is the number of unread lines",
         lambda: unread_note(["| ⭐2 | x |", "| ⭐3 | x |"])[0].startswith("2 line(s)")
         and unread_note(["| ⭐2 | x |"])[0].startswith("1 line(s)"))
    real_case("the box's heading carries the same total",
              lambda: "INCOMPLETE — 2 line(s)" in _box(_built(["| ⭐2 | x |", "| ⭐3 | x |"]), _INC))
    # ⭐ r3 finding L-1. `[1:]` — dropping the duplicate summary from the box, which has a heading
    # already — was reverted to `[0:]` at 127/127 green, and the box then said it twice.
    real_case("the box lists the detail lines only, not its own heading again",
              lambda: len(re.findall(r"<li>", _box(_built(["| ⭐2 | x |"]), _INC)))
              == len(unread_note(["| ⭐2 | x |"])) - 1)
    # ⭐ r3 finding L-2. Deleting the box's whole remedy paragraph passed 127/127 — the case that
    # looked like it covered this tests `unread_note`, and the box's remedy is a separate literal.
    real_case("the box says what to do, in the file the reader must edit",
              lambda: "bare integer" in _box(_built(["| ⭐2 | x |"]), _INC)
              and "docs/backlog.md" in _box(_built(["| ⭐2 | x |"]), _INC))
    # ⭐ r1 finding M-2 (Claude). `explainer-serve` joins every ⚠ line and cuts at 400 characters,
    # so an uncapped note spends the whole budget and pushes the other warnings out of the button.
    # ⚠ FOUR, not nine (r4 L-4). With nine the tail reads "… and 6 more", which `extra > 1` also
    # produces; only a fourth line distinguishes "say something about the one you did not quote"
    # from "say nothing about it".
    case("a fourth unread line is accounted for, not dropped in silence",
         lambda: unread_note([f"| ⭐{n} | x |" for n in range(4)])[-2].endswith("1 more"))
    case("the quote is cut at 110 characters, not merely cut somewhere",
         lambda: len(unread_note(["| " + "x" * 200 + " |"])[1]) == 111
         and unread_note(["| " + "x" * 105 + " |"])[1].endswith("|"))
    case("the note quotes at most three lines and says how many more there are",
         lambda: len(unread_note([f"| ⭐{n} | x |" for n in range(9)])) == 6
         and any(ln.endswith("6 more") for ln in unread_note([f"| ⭐{n} | x |" for n in range(9)])))
    # ⚠ r2 finding L-2. A quote cut mid-word with no mark cannot be searched for verbatim, and
    # dropping `.strip()` or the cut killed 0 of 110 cases.
    case("a quote longer than the cut is marked as cut",
         lambda: unread_note(["| " + "x" * 200 + " |"])[1].endswith("…")
         and not unread_note(["| short |"])[1].endswith("…"))
    case("a quoted line is stripped, so an indented row still reads as a row",
         lambda: unread_note(["    | ⭐2 | x |"])[1].startswith("| ⭐2"))
    case("the remedy is said, whatever the count",
         lambda: all(any("bare integer" in ln for ln in unread_note(u))
                     for u in ([["| ⭐2 | x |"]] + [[f"| ⭐{n} | x |" for n in range(9)]])))
    # ⭐ THE RATCHET ON M-2. Line 0 is the only line marked ⚠, so it is the only one that spends
    # the Refresh button's 400-character budget. If it grows past a quarter of that budget the
    # other warnings start losing their place, which is the finding itself.
    case("the summary line stays well inside the Refresh button's budget",
         lambda: len(unread_note([f"| ⭐{n} | x |" for n in range(9)])[0]) <= 100)

    case("closed iff the Status cell has a check mark",
         lambda: by[2]["closed"] and by[9]["closed"] and not by[1]["closed"] and not by[3]["closed"])
    # agenda-row-state r1 C2: a PARTLY-DONE Status cell whose ✅ ticks a finished half is OPEN — unless the Item
    # cell says done (the live shape `✅ (was 🟠)` + `🟠 OPEN … ✅ FIXED …`, eight rows on 2026-11-20)
    case("⭐ r1 C2: a ✅ AFTER an open marker in the Status cell is a finished half — open, unless the Item cell is ✅",
         lambda: [status_closed("🟡 **PARTLY DONE** — items (1)-(4) ✅ merged in PR #509; item (5) open", "none"),
                  status_closed("🟡 **PARTLY DONE** — items (1)-(4) ✅ merged in PR #509; item (5) open", "med"),
                  status_closed("⏳ BUILT, PR pending — half (1) ✅", "none"),
                  status_closed("🟠 **OPEN** — … ✅ **FIXED 2026-10-26**", "done"),
                  status_closed("  **✅ MERGED** PR #1", "none"),
                  status_closed("✅ (was ⏳) merged PR #606 — 🟡 a follow-up filed", "none"),
                  status_closed("*(renumbered)* ✅ ADOPTED", "none"),
                  status_closed("🟡 open, nothing done", "done"),
                  status_closed("🟡 open", "none")]
         == [False, False, False, True, True, True, True, False, False])
    # r3 (Phase 6): the Status cell is newest-first, so a ✅ AFTER an open marker is HISTORY — these read OPEN under a
    # marker-less Item cell (r3 F1's inputs, and r2 Codex m1's oldest-first row, whose cure is to write the closure first)
    case("⭐ r3 Phase 6: only the FIRST status mark is state — a later ✅ with a capitalised FIXED/CLOSED/DONE/MERGED is "
         "history and the row reads OPEN (a reopened row, a finished half, an owed tick, an oldest-first closure)",
         lambda: [status_closed(s, "none") for s in (
                      "🟠 **REOPENED 2026-11-07** — its trigger fired again; previously ✅ CLOSED 2026-10-24",
                      "🟡 **PARTLY DONE** — (1) ✅ DONE in PR #9; (2) open",
                      "⏳ … ✅ FIXED in part",
                      "⏳ pending — the ✅ MERGED tick is owed when PR #9 merges",
                      "🟡 open — ✅ **(was 🟠)** FIXED half (1)",
                      "🟢 FILED 2026-01-01; ✅ FIXED 2026-02-01")]
                 + [status_closed("✅ FIXED 2026-02-01 — 🟢 FILED 2026-01-01", "none")]
         == [False] * 6 + [True])
    case("r1 C2: the parser reads a PARTLY-DONE row (no Item marker, a finished half's ✅) as OPEN",
         lambda: [r["closed"] for r in _legacy_parse(["## Items", "", "| # | Item | Status |", "|---|---|---|",
                                               "| 900 | **Partly done** — x | 🟡 **PARTLY DONE** — (1) ✅ PR #509; (2) open |",
                                               "| 901 | **Done** — x | ✅ merged PR #510 |"], [])] == [False, True])
    case("severity comes from the leading marker", lambda: by[1]["sev"] == "high")
    case("a closed row keeps its ORIGINAL severity out of the title",
         lambda: by[2]["title"] == "Beta" and by[2]["was"] == "🟡")
    case("the body keeps the whole cell, so no prefix is dropped",
         lambda: "done now" in by[2]["body"])
    case("no title carries a literal bold marker",
         lambda: all("**" not in r["title"] for r in rows))
    case("the warning flag is READ, not inferred",
         lambda: by[3]["warned"] and not by[1]["warned"])

    # ⚠ The three inline-markup cases that stood here are DELETED (backlog #71). Inline rendering
    # is `page_markup`'s behaviour and is asserted by its own cases; re-asserting it here would be
    # a second copy of one rule. ONE case is kept, and it is not about markup — it pins the
    # `.strip()` this file's callers depend on, which is genuinely local to `md`.
    case("md strips the cell before rendering",
         lambda: md("   **a**   ") == "<strong>a</strong>")
    case("plain strips emphasis so a cut cannot land mid-marker",
         lambda: plain("**Loud** and `quiet`") == "Loud and quiet")

    # ⟳ 2026-09-09. `coverage_errors` is GONE, superseded by `sanitise_groups`, which reports the
    # same two drifts and then renders anyway. These cases moved with the behaviour rather than
    # being deleted, so the record shows the contract was changed on purpose, not lost.
    case("a matching grouping needs no correction",
         lambda: sanitise_groups([("g", "f", "x", [1, 2])], {1, 2}) == (
             [("g", "f", "x", [1, 2])], []))
    # ⟳ 2026-09-11. This used to read "an ungrouped open item is not a correction — `undescribed`
    # renders it". Under backlog #90's clause 0 an ungrouped open item is NORMAL, not something
    # to render specially, so the second half went with `undescribed`. The first half is the part
    # that still says something: leaving an open item out of every group is not drift.
    case("an ungrouped open item is not a correction",
         lambda: sanitise_groups([("g", "f", "x", [1])], {1, 2})[1] == [])
    case("a group naming a CLOSED item drops it and SAYS SO, instead of refusing",
         lambda: sanitise_groups([("g", "f", "x", [1, 7])], {1}) == (
             [("g", "f", "x", [1])], ["GROUPS still names 1 item(s) that are no longer open: "
                                        "[7] — dropped from their group for this build"]))
    case("a duplicate across groups is kept in the FIRST and reported",
         lambda: sanitise_groups([("a", "f", "x", [1]), ("b", "g", "y", [1])], {1})[0]
         == [("a", "f", "x", [1]), ("b", "g", "y", [])]
         and "more than one group" in " ".join(
             sanitise_groups([("a", "f", "x", [1]), ("b", "g", "y", [1])], {1})[1]))
    # ⚠ THE FALSIFIER FIELD IS CARRIED, NOT DROPPED. `sanitise_groups` rebuilds each tuple, so a
    # fourth field is exactly the kind of thing a rebuild silently loses — and the guard that
    # reads it would then report every group as having no falsifier, which looks like a finding
    # about the DATA rather than about this function.
    case("sanitise_groups carries the falsifier through untouched",
         lambda: sanitise_groups([("g", "f", "the falsifier", [1])], {1})[0][0][2]
         == "the falsifier")
    # ⛔ THE FALSIFIER FOR THE WHOLE CHANGE: the 2026-09-04 defect must no longer stop a build.
    case("the drift that froze the page for five days now only WARNS",
         lambda: sanitise_groups([("g", "f", "x", [78, 83, 87, 1])],
                                 {1})[0] == [("g", "f", "x", [1])])

    # ─ tags ─────────────────────────────────────────────────────────────────
    case("a slash tag assigns the family AND the leaf",
         lambda: bundle_tags("(cloud/money)") == ["cloud", "cloud / money"])
    case("a plain tag assigns itself only",
         lambda: bundle_tags("(comprehensibility)") == ["comprehensibility"])
    case("an em dash and an empty cell are BOTH `untagged`, never nameless",
         lambda: bundle_tags("—") == ["untagged"] and bundle_tags("") == ["untagged"])
    case("tag options are derived from the rows, commonest first",
         lambda: bundle_options([{"bundle": "(cloud/money)"}, {"bundle": "(cloud/test)"},
                                 {"bundle": "(tooling)"}])[0] == ("cloud", 2, 2))
    case("an item counts once per tag it carries, so the family total includes the leaves",
         lambda: {k: (o, tt) for k, o, tt in bundle_options([{"bundle": "(cloud/money)"}])}
         == {"cloud": (1, 1), "cloud / money": (1, 1)})
    # ⚠ the label must not disagree with the default view: a CLOSED row counts in `total`, never
    # in `open`. This is the 2026-09-09 "(26)" over 10 visible rows, pinned.
    case("a closed row counts toward total but not toward open",
         lambda: bundle_options([{"bundle": "(x)", "closed": True},
                                 {"bundle": "(x)", "closed": False}]) == [("x", 1, 2)])

    # ─ several tags in one cell (backlog #381) ──────────────────────────────
    case("a cell with TWO tags assigns both, in cell order",
         lambda: bundle_tags("(tooling) (comprehensibility)") == ["tooling", "comprehensibility"])
    case("a comma between groups separates them exactly as a space does",
         lambda: cell_tags("(tooling), (comprehensibility)") == (["tooling", "comprehensibility"], False)
         and cell_tags("(tooling),(comprehensibility)") == (["tooling", "comprehensibility"], False))
    case("hierarchy and several tags together: each group keeps its own family",
         lambda: bundle_tags("(cloud/money) (tooling)") == ["cloud", "cloud / money", "tooling"])
    case("a tag is normalised — case, runs of space, spaces around the slash",
         lambda: cell_tags("( Cloud/  Money )") == (["cloud / money"], False)
         and normalise_tag("(cloud / money)") == normalise_tag("cloud/money") == "cloud / money")
    case("two spellings of one tag in one cell are ONE tag, not two",
         lambda: cell_tags("(cloud/money) (cloud / money)") == (["cloud / money"], False))
    case("an EMPTY group is MALFORMED, and the cell's other tags survive it",
         lambda: (cell_tags("()"), cell_tags("( )"), cell_tags("( / )"), cell_tags("(tooling) ()"))
         == (([], True), ([], True), ([], True), (["tooling"], True))
         and malformed_tag_errors([{"num": 6, "bundle": "()"}]) != [])
    case("a sentinel inside parentheses is still no tag",
         lambda: cell_tags("(—)") == ([], False) and bundle_tags("()") == ["untagged"])
    # ⛔ THE MALFORMED RULE: read as ONE tag by the pre-#381 rule and FLAGGED — never dropped.
    case("a malformed cell is read as ONE tag and flagged, never dropped",
         lambda: (cell_tags("cloud"), cell_tags("(cloud/money"), cell_tags("(a) (b"))
         == ((["cloud"], True), (["cloud / money"], True), (["a) (b"], True)))
    case("a `|` inside a tag group, escaped or not, is MALFORMED",
         lambda: cell_tags("(a \\| b) (tooling)")[1] is True and cell_tags("(a | b)")[1] is True
         and cell_tags("(tooling) (comprehensibility)")[1] is False)
    case("a malformed cell reaches the drift notes, naming the row",
         lambda: malformed_tag_errors([{"num": 7, "bundle": "cloud"}, {"num": 8, "bundle": "(x)"}])
         and "[7]" in malformed_tag_errors([{"num": 7, "bundle": "cloud"}])[0]
         and malformed_tag_errors([{"num": 8, "bundle": "(x) (y)"}]) == [])
    real_case("drift_notes_for carries the malformed-cell note",
              lambda: any("not a run of `(tag)` groups" in n for n in drift_notes_for(
                  [dict(num=9, sev="high", closed=False, bundle="cloud")], data=_real)))
    case("the nearest claiming area wins, and an unclaimed leaf falls to its family",
         lambda: (nearest_claim("cloud / money", ["cloud", "cloud / money"]),
                  nearest_claim("cloud / new", ["cloud", "cloud / money"]),
                  nearest_claim("cloudy", ["cloud"]), nearest_claim("tooling", ["cloud"]))
         == ("cloud / money", "cloud", None, None))
    # ⛔ THE FAILS-IF, filter half: a two-tag row is counted under BOTH tags, per tag.
    case("the filter lists a two-tag row under EACH of its tags, counts derived per tag",
         lambda: {k: (o, tt) for k, o, tt in bundle_options(
             [{"bundle": "(tooling) (comprehensibility)", "closed": False},
              {"bundle": "(tooling)", "closed": True}])}
         == {"tooling": (1, 2), "comprehensibility": (1, 1)})

    # ⟳ 2026-09-09. These pin a refusal that USED TO BE A `KeyError` — see `contradiction_errors`.
    _row = lambda n, sev, closed: dict(num=n, sev=sev, closed=closed, pending=True)   # backlog #471: pending rows only
    case("a ✅ marker with no ✅ in Status REFUSES, naming the rows",
         lambda: "81" in " ".join(contradiction_errors([_row(81, "done", False)])))
    case("...and a consistent set does not",
         lambda: contradiction_errors([_row(1, "high", False), _row(2, "done", True)]) == [])
    case("a CLOSED row without the marker is NOT a contradiction (the near-miss that would over-fire)",
         lambda: contradiction_errors([_row(3, "med", True)]) == [])

    case("waiting_on reads the gate out of the Size cell",
         lambda: waiting_on("M + design")[0] == "design"
         and waiting_on("S (decision) + S (impl)")[0] == "decision"
         and waiting_on("M (study)")[0] == "study"
         and waiting_on("XS")[0] == "work")

    # ── the dependency graph ────────────────────────────────────────────────────────────────────
    R = {"root-a": {"label": "A", "detail": "d"}}
    case("a clean graph produces no errors",
         lambda: depends_errors({1: ("survives", "root-a", "")}, R, {1}) == [])
    case("an unknown relation is refused",
         lambda: "unknown relation" in " ".join(
             depends_errors({1: ("vanishes", "root-a", "")}, R, {1})))
    case("a dependency on a CLOSED item is refused",
         lambda: "not an open item" in " ".join(
             depends_errors({1: ("blocked-by", "7", "")}, R, {1})))
    case("a dependency ON a closed item is refused even with a valid relation",
         lambda: depends_errors({1: ("blocked-by", "2", "")}, R, {1, 2}) == [])
    case("an item that is not open cannot carry a dependency",
         lambda: "not an open item" in " ".join(
             depends_errors({9: ("survives", "root-a", "")}, R, {1})))
    # ⭐ The trap that made named roots necessary. #52 says "blocked on unparking blob addressing
    # (task #47)" — TASK 47, while BACKLOG 47 is the knowledge graph. A bare number would have
    # silently recorded an edge to the wrong item; an unknown root name cannot.
    case("an unknown root NAME is refused rather than guessed",
         lambda: "not in ROOTS" in " ".join(
             depends_errors({1: ("survives", "task-47", "")}, R, {1})))
    case("self-dependency is refused",
         lambda: "depends on itself" in " ".join(
             depends_errors({1: ("blocked-by", "1", "")}, R, {1})))
    case("a two-item cycle is caught",
         lambda: "cycle" in " ".join(depends_errors(
             {1: ("blocked-by", "2", ""), 2: ("blocked-by", "1", "")}, R, {1, 2})))
    real_case("dep_rank puts un-blocked work before work the root deletes",
              lambda: dep_rank(19, _real) < dep_rank(17, _real) < dep_rank(52, _real) < dep_rank(20, _real))
    real_case("an item with no dependency sorts first of all",
              lambda: dep_rank(999, _real) == 0 and dep_rank(999, _real) < dep_rank(19, _real))
    # ⭐ measures the SHIPPED graph, not a fixture — same posture as the GROUPS coverage case
    real_case("DEPENDS is coherent against the REAL backlog", lambda: depends_errors(
             _real.depends, _real.roots,
             {r["num"] for r in _real_parse() if not r["closed"]}) == [])
    real_case("every relation used by DEPENDS is defined",
              lambda: all(rel in RELATIONS for rel, _, _ in _real.depends.values()))

    # ── change history ──────────────────────────────────────────────────────────────────────────
    V = [("a", 100, "| 1 | alpha |\n| 2 | beta |"),
         ("b", 200, "| 1 | alpha |\n| 2 | beta CHANGED |"),
         ("c", 300, "| 1 | alpha |\n| 2 | beta CHANGED |\n| 3 | gamma |")]
    h = changes_from_versions(V)

    case("rows_of keys a version by item number",
         lambda: rows_of("| 7 | x |\nnot a row\n| 8 | y |") == {7: " x |", 8: " y |"})
    case("an untouched item's last-change is its first appearance",
         lambda: h[1]["first"] == 100 and h[1]["last"] == 100)
    case("an untouched item has no previous text to diff",
         lambda: h[1]["prev"] is None)
    case("a changed item records WHEN and in which commit",
         lambda: h[2]["last"] == 200 and h[2]["sha"] == "b")
    case("a changed item keeps the text it changed FROM",
         lambda: h[2]["prev"] == " beta |")
    case("an item added later is first-seen at its own version, not the file's",
         lambda: h[3]["first"] == 300 and h[3]["last"] == 300)
    case("a later version that changes nothing moves no timestamps",
         lambda: changes_from_versions(V + [("d", 400, V[-1][2])])[2]["last"] == 200)
    case("history of an empty file is empty, not an error",
         lambda: changes_from_versions([]) == {})

    # ── backlog #1045: every committed version comes from ONE git read, not one process per commit ──
    _BATCH_STANDIN = ("import subprocess, sys\nsent = sys.stdin.read()\n"
                      "asked = [line.split()[0] for line in sent.splitlines()]\n"
                      "def real(): sys.stdout.flush(); subprocess.run(sys.argv[1:], input=sent, text=True)\n")

    def _history_world(texts: list, working: str, batch=None, show_fails: bool = False) -> tuple:
        """`attach_history` over a real repository holding one commit per text (None deletes the file,
        "/" puts a directory in its place)
        -> (each row's history with commits named c0, c1…, the git subcommands it ran, the commit row 1 last
        changed in when the working copy IS the last commit). `batch`, a python program, stands in for
        `git cat-file`: `asked` holds the object names sent to it, and `real()` prints what the real command answers.
        `show_fails` makes every `git show` a git that exits 128."""
        import fixture_git
        keep, real_popen, ran = (REPO, BACKLOG), subprocess.Popen, []
        with tempfile.TemporaryDirectory() as td:
            root = pathlib.Path(td)
            f = root / "docs/backlog.md"
            f.parent.mkdir()

            def git(*a: str, at: int = 0) -> str:
                when = f"@{1000 + at} +0000"
                return subprocess.run(["git", "-C", td, *a], capture_output=True, text=True, check=True,
                                      env=fixture_git.env(GIT_AUTHOR_NAME="t", GIT_AUTHOR_EMAIL="t@t",
                                                          GIT_COMMITTER_NAME="t", GIT_COMMITTER_EMAIL="t@t",
                                                          GIT_AUTHOR_DATE=when, GIT_COMMITTER_DATE=when)).stdout.strip()
            git("init", "-q")
            names = {}
            for n, text in enumerate(texts):
                shutil.rmtree(f) if f.is_dir() else f.unlink(missing_ok=True)
                if text == "/":
                    f.mkdir()
                    (f / "inside").write_text("x", encoding="utf-8")
                elif text is not None:
                    f.write_bytes(text.encode("utf-8"))
                git("add", "docs", at=n) if text is not None else git("rm", "-q", "--cached", "docs/backlog.md")
                git("commit", "-q", "--allow-empty", "-m", "c", at=n)
                names[git("rev-parse", "HEAD")] = f"c{n}"

            class Popen(real_popen):
                def __init__(self, args, *a, **k):
                    ran.append(args[3])
                    if args[3] == "cat-file" and batch is not None:
                        args = [sys.executable, "-c", _BATCH_STANDIN + batch, *args]
                    if args[3:4] == ["show"] and show_fails:
                        args = [sys.executable, "-c", "raise SystemExit(128)"]
                    super().__init__(args, *a, **k)
            f.write_text(working, encoding="utf-8")
            os.utime(f, (5000, 5000))
            rows, clean = [{"num": 1}, {"num": 2}], [{"num": 1}]
            globals().update(REPO=root, BACKLOG=f)
            subprocess.Popen = Popen
            try:
                attach_history(rows, working)
                spawned = list(ran)
                attach_history(clean, (texts[-1] or "").replace("\r", ""))
            finally:
                subprocess.Popen = real_popen
                globals().update(REPO=keep[0], BACKLOG=keep[1])
        def told(r: dict) -> tuple:
            h = r["hist"]
            return r["num"], h and (h["first"], h["last"], names.get(h["sha"], h["sha"]), h["prev"])
        return [told(r) for r in rows], spawned, told(clean[0])[1]

    # CRLF, a non-ASCII row, and a line spelled like plain `--batch`'s header: the bytes are counted, never searched.
    _HIST = ["| 1 | one |\n", "| 1 | one |\r\n| 2 | 🟡 two |\r\n" + "0" * 40 + " blob 3\n",
             "| 1 | one |\n| 2 | 🟢 two |\n", "| 1 | uno |\n| 2 | 🟢 two |\n"]
    _HIST_WANT = [(1, (1000, 1003, "c3", " one |")), (2, (1001, 5000, "working", " 🟢 two |"))]
    _HIST_NOW = "| 1 | uno |\n| 2 | 🟣 two |\n"

    case("backlog #1045: the history is read by two git processes, whether the file has 2 commits or 4, and it is right",
         lambda: (_history_world(_HIST[:2], _HIST[1].replace("\r", ""))[:2],
                  _history_world(_HIST, _HIST_NOW)[:2])
         == (([(1, (1000, 1000, "c0", None)), (2, (1001, 1001, "c1", None))], ["log", "cat-file"]),
             (_HIST_WANT, ["log", "cat-file"])))
    case("backlog #1045: a commit that deleted the file is skipped, so the version before it is the one compared",
         lambda: _history_world([_HIST[0], None, _HIST[3]], _HIST[3])[:2]
         == ([(1, (1000, 1002, "c2", " one |")), (2, (1002, 1002, "c2", None))], ["log", "cat-file", "show"]))
    case("backlog #1045: a commit with a directory at the path is not read as the file — that version alone is asked of `git show`",
         lambda: _history_world([_HIST[0], "/", _HIST[3]], _HIST[3])[:2]
         == ([(1, (1002, 1002, "c2", None)), (2, (1002, 1002, "c2", None))], ["log", "cat-file", "show"]))
    case("backlog #1045: a batch read that answers nothing loses no history — each version is asked of `git show`",
         lambda: _history_world(_HIST, _HIST_NOW, batch="pass")[:2]
         == (_HIST_WANT, ["log", "cat-file"] + ["show"] * 4))
    case("backlog #1045: a batch read cut off inside a version is not taken for that version",
         lambda: _history_world(_HIST, _HIST_NOW, batch="print(asked[0] + ' blob 12\\n| 1 | o', end='')")[:2]
         == (_HIST_WANT, ["log", "cat-file"] + ["show"] * 4))
    # Both outputs go wrong at the first version and then hold a well-formed answer for the second: the size 10 is one
    # too small for "| 1 | one |", and the other output opens with a line that is no header.
    case("backlog #1045: after an answer of the wrong shape nothing more is taken from the batch, for that version or a later one",
         lambda: [_history_world(_HIST, _HIST_NOW, batch=f"print({bad} + asked[1] + ' blob 11\\n| 1 | bad |')")[:2]
                  for bad in ("asked[0] + ' blob 10\\n| 1 | one |'", "'no header\\n'")]
         == [(_HIST_WANT, ["log", "cat-file"] + ["show"] * 4)] * 2)
    # The real answers follow one that nobody asked for: a line naming no object, then a whole blob. In the third output
    # the answer for the first version is lost, so the first one read is a good answer for the second.
    case("backlog #1045: an answer that names another object is no version's, and every version stays with its own commit",
         lambda: [_history_world(_HIST, _HIST_NOW, batch=out)[:2]
                  for out in ("print('extra missing'); real()", "print('0' * 40 + ' blob 11\\n| 1 | bad |'); real()",
                              "print(asked[1] + ' blob 11\\n| 1 | bad |')")]
         == [(_HIST_WANT, ["log", "cat-file"] + ["show"] * 4)] * 3)
    case("backlog #1045: a working copy equal to the last commit adds no version of its own",
         lambda: (list(with_working([("c3", 1003, "same")], "same")), list(with_working([], "new")),
                  _history_world(_HIST, _HIST_NOW)[2],
                  _history_world(["| 1 | one |\n", "| 1 | uno |\n"], "| 1 | one |\n")[0])
         == ([("c3", 1003, "same")], [], (1000, 1003, "c3", " one |"),
             [(1, (1000, 5000, "working", " uno |")), (2, None)]))
    case("backlog #1045: when git can read no version at all, no row claims a history (as before the batch read)",
         lambda: _history_world(_HIST, _HIST_NOW, batch="pass", show_fails=True)[0] == [(1, None), (2, None)])
    # An item can only be reported NEW or UPDATED if `first` and `last` differ where they should;
    # if the walk collapsed them the page would silently report nothing has ever changed.
    case("first and last are NOT the same field",
         lambda: h[2]["first"] == 100 and h[2]["last"] == 200)

    # ── the page says each thing ONCE ───────────────────────────────────────────────────────────
    # ⟲ Added 2026-08-22 after a reader reported "the stable-addressing slice appears twice in this
    # page". It did: the global map and the per-group panel each carried the root's full statement.
    # Duplication is invisible to the author — you write the second copy on purpose — so it needs a
    # count, not a convention.
    _page = _from_content(lambda: build([dict(r, hist=None) for r in _real_parse()],
                                        "sha", "2026-01-01 00:00", "stamp", data=_real))
    # r1 CL-M1: with no data file there are no roots to name, so ONE case stands for them and fails naming the file.
    for _rk, _root in [("(each)", None)] if isinstance(_real, _NoRealData) else list(_real.roots.items()):
        real_case(f"the full statement of root {_rk!r} appears exactly once",
                  lambda r=_root: _page.count(r["detail"]) == 1)
    real_case("the dependency map is drawn exactly once", lambda: _page.count("<figure class=\"depmap\"") == 1)

    # ── AN ITEM IN NO GROUP STILL REACHES THE READER — re-aimed 2026-09-11 ─────────────────────
    # ⛔ THE DEFECT THIS LINE OF CASES REPLACES, and the user hit it twice. First the generator
    # REFUSED while four items sat unwritten, so the page stayed a day behind and looked current.
    # Then the replacement rendered them under "Filed, but nobody has described them yet", which
    # made a normal state look like debt and accumulated twelve rows before anyone noticed.
    # Under backlog #90's clause 0 neither happens: grouping is opt-in and the leftovers are an
    # INDEX, not a bucket of shame.
    #
    # ⚠ THE WIRING, not the predicate. This repo keeps finding a correct predicate that nothing
    # calls, so this drives the REAL `build` over the REAL backlog with one item pulled out of a
    # SURVIVING group — #17, which is group 1's first member — and asks whether it still reaches
    # the page, with its summary intact.
    # plan Task 10: the altered grouping is a COPY of the content handed to `build`, where it swapped a global before.
    _short = _from_real(lambda: [(g[0], g[1], g[2], [n for n in g[3] if n != 17]) for g in _real.groups])
    _rows17 = _from_backlog(lambda: [dict(r, hist=None) for r in _real_parse()])
    _ungrouped_page = _from_content(lambda: build(_rows17, "sha", "2026-01-01 00:00", "stamp", data=PageData(
        _real.summaries, _short, _real.answers, _real.roots, _real.depends)))
    # ⚠ THE HEADING MARKUP, not the bare phrase — and the suite caught this the moment the page
    # gained a paragraph explaining the index BY NAME. A phrase in prose and a rendered section
    # are different claims; greping the phrase made "the section exists" true whenever the page
    # merely mentioned it, and the negative arm below went red rather than silently passing.
    real_case("an item in no group lands in the index instead of vanishing",
              lambda: "<h3>The rest, one line each</h3>" in _ungrouped_page)
    real_case("...and it keeps its summary there, rather than rendering as a bare row",
              lambda: _real.summaries[17][:40] in _ungrouped_page)
    # ⚠ THE NEGATIVE ARM. Without it the case above passes on a page that shows the index
    # ALWAYS — including when every open item is grouped, which is the state the index exists to
    # stay out of. The real GROUPS covers less than every open item, so this drives a fixture
    # where one group claims them all.
    _allrows = _from_backlog(lambda: [dict(r, hist=None) for r in _real_parse()])
    _every = _from(_allrows, lambda: [("all of it", "one group claims every open item", "x",
                                       [r["num"] for r in _allrows if not r["closed"]])])
    _full_page = _from_content(lambda: build(_allrows, "sha", "2026-01-01 00:00", "stamp", data=PageData(
        _real.summaries, _every, _real.answers, _real.roots, _real.depends)))
    real_case("...and the index is ABSENT when every open item is grouped",
              lambda: "<h3>The rest, one line each</h3>" not in _full_page)
    real_case("the page is built either way, never refused",
              lambda: len(_ungrouped_page) > 1000 and len(_full_page) > 1000)

    # ── links are READABLE, in every palette this page can be rendered under ────────────────────
    real_case("every link colour clears WCAG AA on every surface it lands on, all four palettes",
              lambda: link_contrast_errors(str(_page)) == [])
    # ⟲ Round 2. The case above measures a HAND-WRITTEN model of which colour lands on which
    # surface; this one asserts the page still matches that model. Without it the model silently
    # stops describing the page — which is exactly how `.num a`'s 70 links went unmeasured.
    real_case("the page's link rules still match the model that LINK_PAIRS is built from",
              lambda: link_rule_drift(_page) == [])
    # ⟲ The threshold, pinned EXPLICITLY. `LINK_MIN = 4.5 -> 0.0` is currently caught, but only
    # incidentally — by a positive-assertion case that happens to need a non-empty result. Luck is
    # not a guard: state it. (`CONTRAST_MIN` in gen-dashboard.py had the same hole and was NOT
    # caught at all; measured, it survived at 111/111.)
    case("the contrast floor is WCAG AA, not a number someone lowered", lambda: LINK_MIN == 4.5)
    case("...and every modelled link colour is actually paired with a surface",
         lambda: {fg for fg, _ in LINK_PAIRS} == {"--structural", "--ink-3", "--ink"})
    real_case("a NEW link rule the model has not heard of is reported, not ignored",
              lambda: any("UNMODELLED" in e for e in link_rule_drift(
                  _page.replace("</style>", ".newthing a{color:var(--problem)}</style>", 1))))
    real_case("a link rule that CHANGES colour is reported",
              lambda: any("colour changed" in e for e in link_rule_drift(
                  _page.replace(".rootref a{color:var(--structural)}",
                                ".rootref a{color:var(--line)}", 1))))
    case("a scan that matches no link rules RAISES rather than reporting no drift",
         lambda: _raises(lambda: link_rule_drift("<style>body{color:red}</style>"), ShapeError))
    # ⟲ The round-2 survivor, exactly as the reviewer wrote it: repoint the PARENT of an
    # inherited link colour. `.num a` is untouched, so the first version of this guard saw
    # nothing and the contrast check kept measuring a variable the links no longer use.
    real_case("repointing .num's colour is CAUGHT — the parent is where an inherited colour drifts",
              lambda: any("inherits from" in e for e in link_rule_drift(
                  _page.replace(".num{font-family:var(--mono);font-size:.9rem;color:var(--ink-3);",
                                ".num{font-family:var(--mono);font-size:.9rem;color:var(--line);", 1))))
    real_case("...and deleting the parent rule entirely is also caught",
              lambda: any("no longer emits" in e for e in link_rule_drift(
                  _page.replace(".num{font-family:var(--mono);font-size:.9rem;color:var(--ink-3);",
                                ".numGONE{font-family:var(--mono);font-size:.9rem;color:var(--ink-3);", 1))))
    # The round-2 survivor itself, pinned: .num's colour is what .num a inherits, and it is
    # measured against --card because .item — the only place .num renders — is --card.
    real_case("breaking .num's colour is now CAUGHT (it was the round-2 survivor at 1.37:1)",
              lambda: link_contrast_errors(
                  _page.replace("--ink-3:#6b7686", "--ink-3:#dfdcd5")
                       .replace("--ink-3:#7a8494", "--ink-3:#2a3039")) != [])
    # The instrument's own falsifiers. It returns a LIST, so a stylesheet it could not parse
    # would otherwise report "no failures" and be indistinguishable from a readable page.
    case("a page with no palette RAISES rather than reporting no failures",
         lambda: _raises(lambda: link_contrast_errors("<style>a{color:red}</style>"), ShapeError))
    _PAL = (':root{--structural:#3d5a86;--ground:#fff;--card:#fff;--panel:#fff;'
            '--pending-bg:#fff;--ink:#000}\n:root[data-theme="dark"]{}')
    case("a page with palettes but NO unscoped a{} rule RAISES — the defect that shipped",
         lambda: _raises(lambda: link_contrast_errors(_PAL), ShapeError))
    # The NEAR-MISS, which is the whole reason the check is anchored: a page carrying only
    # the SCOPED rules satisfies a bare `"a{color:var(--structural)}" in page` test. That is
    # the exact stylesheet this fix replaced, and an unanchored guard calls it clean.
    case("...and so does one with ONLY the scoped rules, which a substring test would pass",
         lambda: _raises(lambda: link_contrast_errors(
             _PAL + "\n.qabody a{color:var(--structural)}\ntd.mono a{color:var(--structural)}"),
             ShapeError))
    # The measurement itself, pinned against hand-computed values — a broken luminance
    # formula would otherwise make every ratio above pass.
    def _ratio(fg: str, bg: str) -> float:
        a, b = _luminance(fg), _luminance(bg)
        return (max(a, b) + 0.05) / (min(a, b) + 0.05)

    case("black on white is 21:1", lambda: round(_ratio("#000000", "#ffffff"), 2) == 21.0)
    case("a colour against itself is 1:1", lambda: round(_ratio("#3d5a86", "#3d5a86"), 2) == 1.0)
    case("shorthand hex expands (--card is #fff, not #ffffff)",
         lambda: round(_ratio("#fff", "#ffffff"), 2) == 1.0)
    case("the defect this fixed measures what the comment claims: 1.98 on --ground",
         lambda: round(_ratio("#0000EE", "#101318"), 2) == 1.98)
    case("...and 1.84 on --card", lambda: round(_ratio("#0000EE", "#171b22"), 2) == 1.84)
    real_case("every group's root reference links to the map, which exists",
              lambda: 'id="order"' in _page and _page.count('href="#order"') >= 1)

    # ── the mermaid export ──────────────────────────────────────────────────────────────────────
    _rows = _from_backlog(lambda: {r["num"]: r for r in _real_parse()})
    _mmd = _from_content(lambda: dependency_mermaid(_rows, _real))
    real_case("mermaid export declares a flowchart", lambda: _mmd.startswith("flowchart LR"))
    real_case("mermaid has one edge per dependency",
              lambda: _mmd.count("-->") == len(_real.depends))
    # ⚠ a backtick opens a markdown-string in mermaid; #19's title contains one
    real_case("no markdown survives into a mermaid label",
              lambda: all(c not in _mmd.split("classDef")[0] for c in "`*"))
    real_case("no unescaped quote can close a mermaid label early",
              lambda: all(ln.count('"') % 2 == 0 for ln in _mmd.splitlines()))
    real_case("every mermaid node id is a bare identifier",
              lambda: all(re.match(r"^\s+\w+", ln) for ln in _mmd.splitlines()[1:] if ln.strip()))
    real_case("the svg and the mermaid describe the SAME edge count",
              lambda: dependency_svg(_rows, _real).count('class="e e-') == _mmd.count("-->"))

    case("word_diff marks a deletion and an insertion",
         lambda: "<del>old</del>" in word_diff("the old text", "the new text")
         and "<ins>new</ins>" in word_diff("the old text", "the new text"))
    case("word_diff keeps a key whole, so no <del>/<ins> splits it away from any link",
         lambda: "<del>PR #445),</del> <ins>PR #445;</ins>" in word_diff("see PR #445), x", "see PR #445; x"))
    case("word_diff leaves untouched words unmarked",
         lambda: word_diff("same words here", "same words here") == "same words here")
    case("word_diff escapes html in BOTH sides",
         lambda: "<script>" not in word_diff("<script>a</script>", "<script>b</script>"))
    case("word_diff strips markdown rather than splicing tags through it",
         lambda: "**" not in word_diff("**bold** a", "**bold** b"))
    # owner 2026-11-05: the diff breaks where the entry's layout does — at a bold lead-in label after a
    # sentence end — and nowhere mid-sentence; the break is markup, never a visible character.
    _wd = word_diff("x. **Fix:** old, **Also:** y", "x. **Fix:** new, **Also:** y")
    _B = '<span class="brk"></span>'
    case("word_diff breaks only where the BODY does — never after a glyph mid-sentence, inside a code span, "
         "or at an over-long label; a literal ¶ or the sentinel itself stays text (row-cues r1 Codex M2, M3)",
         lambda: [_B in word_diff(t, t) for t in ("word ⚠ **Fix:** value", "`x. **Fix:** y`",
                                                   "x. **" + "L" * 81 + ":** y", "a ¶ b", "a \ue000 b",
                                                   "x. ⚠ **Fix:** y")]
         == [False, False, False, False, False, True]
         and word_diff("a ¶ b", "a ¶ b") == "a ¶ b")
    case("word_diff breaks before a lead-in label after a sentence end, not after a comma (owner 2026-11-05)",
         lambda: (_wd.count('<span class="brk"></span>'), _wd.index('<span class="brk"></span>') < _wd.index("Fix:"),
                  DIFF_BREAK in _wd, visible_text(_wd).split()) ==
         (1, True, False, ["x.", "Fix:", "old,", "new,", "Also:", "y"]))

    # ⭐ The one case that measures the SHIPPED grouping rather than a fixture. If an item is filed
    # or closed and GROUPS is not updated, this fails here — before anyone opens the page.
    real = _from_backlog(_real_parse)
    # ⭐ THE INVARIANT THAT MUST HOLD WHATEVER THE GROUPING HAS DRIFTED TO: every open item in the
    # REAL backlog reaches the page exactly once — inside a group, or in the index. Asserting that
    # GROUPS is pristine would re-create the coupling that froze the page for five days, because
    # closing a row would then fail the suite.
    #
    # ⚠ READ OFF THE RENDERED PAGE, NOT RE-DERIVED. The obvious form — `placed + (open - placed)
    # == open` — is a TAUTOLOGY: it is true of any `placed` whatsoever and would pass with the
    # index section deleted outright. This repo has shipped that shape before under the name
    # "a case that cannot fail". So the second half is parsed back out of the HTML the index
    # actually produced, which fails the moment the section stops rendering what it claims.
    _open_real = _from_backlog(lambda: {r["num"] for r in real if not r["closed"]})
    _san = _from_content(lambda: sanitise_groups(_real.groups, _open_real)[0])
    _placed = _from_content(lambda: [n for *_, its in _san for n in its])
    _real_rows = _from_backlog(lambda: [dict(r, hist=None) for r in real])
    _real_page = _from_content(lambda: build(_real_rows, "sha", "2026-01-01 00:00", "stamp", data=_real))
    # ⛔ BOUNDED AT THE NEXT HEADING, and the unbounded version is why this comment exists. The
    # first draft was `split(...)[-1]`, which keeps everything AFTER the heading — including the
    # full "Every row, as filed" table below it, where every open item appears. `_indexed` then
    # collapsed to "all unplaced items" and the invariant became the tautology the paragraph
    # above warns about. Written, then committed three lines later; caught by MEASURING the
    # section and getting 113 items in a 27-item index.
    _idx = _from_content(lambda: _real_page.split("<h3>The rest, one line each</h3>", 1)[-1].split("<h2", 1)[0]
                      if "<h3>The rest, one line each</h3>" in _real_page else "")
    _indexed = _from_content(lambda: {n for n in _open_real - set(_placed) if f'#i{n}">#{n}</a>' in _idx})
    real_case("every open item reaches the page exactly once — in a group, or in the index",
              lambda: len(_placed) == len(set(_placed))
              and set(_placed).isdisjoint(_indexed)
              and set(_placed) | _indexed == _open_real)
    real_case("the real file parses at all (fail-closed on a restructure)", lambda: len(real) > 20)
    # ⟳ backlog #381 r4: with every block required to open on a declared header, the real file must
    # still give one row per item line — relative to the file, never a constant (337 today).
    real_case("the REAL backlog yields one row per `| <number> |` line under the block-header rule",
              lambda: len(real) == sum(bool(re.match(r"^\|\s*\d+\s*\|", ln))
                                       for ln in BACKLOG.read_text().splitlines()) > 0)
    # ⛔ backlog #381: EVERY CELL PARSES TO EXACTLY WHAT THE PRE-#381 RULE GIVES IT, GROUP BY GROUP.
    # `_legacy` is the pre-#381 `bundle_tags`, copied VERBATIM and frozen here, so the comparison is
    # against an independent copy rather than the code under test. A multi-tag cell has no pre-#381
    # reading as a whole, so the oracle applies the old rule to EACH `(…)` group and takes the union
    # in order; a cell that is not purely groups gets the old rule over the whole cell.
    # ⟳ r1: this compared single-group rows only, above a constant floor of 300 — 315 remained after
    # the retag, so ~15 more multi-tagged rows would have turned it red for no defect. It now
    # compares EVERY row, and the comparison set must BE every row and must not be empty.
    def _legacy(raw: str) -> list[str]:
        s = (raw or "").strip().strip("()").strip()
        if not s or s in {"—", "-", "Item"}:
            return ["untagged"]
        parts = [" ".join(x.lower().split()) for x in s.split("/")]
        parts = [x for x in parts if x]
        if not parts:
            return ["untagged"]
        return [" / ".join(parts[:k + 1]) for k in range(len(parts))]

    def _oracle(raw: str) -> list[str]:
        groups = re.findall(r"\([^()]*\)", raw or "")
        if not groups or re.sub(r"\([^()]*\)|[\s,]", "", raw):
            return _legacy(raw)
        out = [t for g in groups for t in _legacy(g) if t != "untagged"]
        return list(dict.fromkeys(out)) or ["untagged"]
    real_case("every REAL row parses to exactly the tags the pre-#381 rule gives each of its groups",
              lambda: bool(real)
              and [r["num"] for r in real if bundle_tags(r["bundle"]) != _oracle(r["bundle"])] == [])
    real_case("the REAL backlog has no malformed Bundle cell",
              lambda: malformed_tag_errors(real) == [])
    # ⛔ THE FAILS-IF, card half: a two-tag row DRAWS both chips and its `data-tags` carries both
    # families, which is what the filter's `split('|')` reads.
    _two = _from_content(lambda: card(dict(real[0], bundle="(cloud/money) (tooling)", hist=None), _real))
    _one = _from_content(lambda: card(dict(real[-1], bundle="(tooling)", hist=None), _real))
    real_case("a two-tag card draws a chip per tag and carries every filter tag",
              lambda: _two.count('class="tag"') == 2
              and 'data-tags="cloud|cloud / money|tooling"' in _two
              and _one.count('class="tag"') == 1 and 'data-tags="tooling"' in _one)
    # ⭐ THE RATCHET the floor above only pretends to be. `> 20` tolerates losing 88 of 110 rows;
    # this fails on the FIRST row the parser cannot read, and names it. Anchored to the file's own
    # lines rather than to `parse`'s output, which is the whole of backlog #110.
    real_case("the REAL backlog has no row the parser silently skips",
              lambda: _unread_of(BACKLOG.read_text().splitlines()) == [])
    # PR #442 r1 (both halves) re-decided four rows by the owner's rulings; pinned so a re-tag that
    # undoes a reviewed decision goes red here rather than silently.
    _re = _from_backlog(lambda: {r["num"]: r for r in real})
    real_case("#394: the REAL backlog keeps the kinds and parents round 1 re-decided (PR #442 r1 X1, m1, m2)",
              lambda: [(_re[n]["kind"], _re[n]["parents"]) for n in (222, 195, 53, 107)]
              == [("task", []), ("task", []), ("task", []), ("defect", [])])
    case("#394: an Item cell cannot QUOTE the marker, even in inline code — the stated restriction (PR #442 r1 m3)",
         lambda: "a second" in _msg_of(lambda: kind_mark("x `⟦kind: task⟧` prose ⟦kind: task⟧", "9")))
    real_case("#394: the REAL backlog — every row declares a kind, and every parent link resolves",
              lambda: (missing_kind_notes(real), parent_errors(real, None)) == ([], []))
    # ⭐ The live counterpart: the REAL backlog must not state closed-ness two ways at once.
    # This is what a bare KeyError looked like on 2026-09-09 (rows 81, 82, 98, 99).
    real_case("the REAL backlog does not contradict itself about what is closed",
              lambda: contradiction_errors(real) == [])

    # ── body layout (owner, 2026-11-02): the SAME words, laid out. `layout_body` may only INSERT
    # block tags. The falsifier is the visible text, over fixtures AND every real row.
    def _lay(src: str) -> str:
        return layout_body(md(src))

    def _blocks(src: str) -> list[str]:
        return re.findall(r'<div class="(?:seg|prov)">', _lay(src))

    # ⛔ owner 2026-11-05: a LONG row must give the layout something to cut at. Fixtures first, so
    # the threshold and the count are pinned apart from today's backlog; then every real row.
    _wall = "**T** — " + "word " * 140                       # ≥ 600 characters, no cue
    _cued = "**T** — " + "word " * 70 + ". **Fix:** " + "word " * 70
    _short = "**T** — " + "word " * 100                      # under 600: a one-liner may stay one block
    case("unlaid_rows: a long row with no cue is named; a cued one and a short one are not",
         lambda: (unlaid_rows([{"num": 7, "body": _wall}, {"num": 8, "body": _cued},
                               {"num": 9, "body": _short}]),
                  len(_short) < LAYOUT_MIN_CHARS <= len(_wall), LAYOUT_MIN_CHARS) == ([7], True, 600))
    _li = "**T** — intro text here: (a) " + "first item word " * 30 + "(b) " + "second item word " * 30
    case("unlaid_rows: a long row laid out as an (a) (b) list is NOT a wall (row-cues r1 Codex M4)",
         lambda: len(_li) >= LAYOUT_MIN_CHARS and '<ol class="enum">' in layout_body(md(_li))
         and unlaid_rows([{"num": 5, "body": _li}]) == [])
    _lw = "**T** — " + "wall word " * 100 + ": (a) first item with enough words here (b) second item with enough words here"
    case("unlaid_rows: a list does NOT excuse a wall of prose in front of it (row-cues r2 Codex M1)",
         lambda: '<ol class="enum">' in layout_body(md(_lw)) and unlaid_rows([{"num": 6, "body": _lw}]) == [6])
    case("unlaid_rows: the threshold is a parameter — the short row is named once it is lowered",
         lambda: unlaid_rows([{"num": 9, "body": _short}], min_chars=len(_short)) == [9])
    real_case("the Status cell is laid out by the same rules as the body (owner 2026-11-05, backlog #40)",
              lambda: (lambda c: c[c.index('<div class="status">'):].count('<div class="seg">') >= 2)(
                  card(dict(_kr[20], hist=None, status="open — filed x. ⟳ **Decided by the user:** y",
                            prose="— filed x. ⟳ **Decided by the user:** y"), _real)))   # backlog #471: the card draws `prose`
    real_case("⛔ every REAL row of 600+ characters lays out into two or more blocks — add a short bold "
              "label (`**Fix:**`) or an `(a) (b)` run to any row named here (owner, 2026-11-05)",
              lambda: unlaid_rows(real) == [])

    def _same_words_html(old: str, new: str) -> bool:
        # The new rendering must be the ORIGINAL HTML with only the layout wrappers inserted:
        # strip exactly the tags `layout_body` adds (`<div class="seg|prov">`, `<ol class="enum">`,
        # the `<li>` directly inside that `<ol>`, and their closers, matched by a stack) and the rest
        # must equal `old` byte for byte — so `alpha<br>beta` cannot become `alphabeta` (PR #475 r2,
        # Codex finding 3). A block boundary is NOT zero-width either: each inserted wrapper must sit
        # next to whitespace (or a `<br>`) the original already had — `see (x)` + new line + `Fix: y`
        # from `see (x)**Fix:** y` fails, as does a cut inside a word (PR #475 r1, Claude F4).
        # The stack holds (tag name, is-wrapper, is-the-enum-list): a closer must match the name it
        # pops, and a `<li>` is a wrapper only directly inside `<ol class="enum">` (PR #475 r3, F2).
        # The visible text is compared TOO: the byte compare cannot see a wrapper inserted inside a
        # tag, because the whitespace check strips the host tag with it (PR #475 r3, F1).
        if visible_text(old) != visible_text(new):
            return False
        out: list[str] = []
        stack: list[tuple[str, bool, bool]] = []
        k = 0
        for t in re.finditer(r"<(/?)(div|ol|li)\b[^>]*>", new):
            out.append(new[k:t.start()])
            k = t.end()
            if t.group(1):
                if not stack or stack[-1][0] != t.group(2):
                    return False
                wrap = stack.pop()[1]
            else:
                enum = t.group(0) == '<ol class="enum">'
                wrap = bool(enum or re.fullmatch(r'<div class="(?:seg|prov)">', t.group(0))
                            or (t.group(0) == "<li>" and stack and stack[-1][2]))
                stack.append((t.group(2), wrap, enum))
            out.append("\x00" if wrap else t.group(0))
        out.append(new[k:])
        n_html = "".join(out)
        if stack or n_html.replace("\x00", "") != old:
            return False
        br = re.compile(r"<br\s*/?>")
        o = _LAYOUT_TAG.sub("", br.sub(" ", old))
        n = _LAYOUT_TAG.sub("", br.sub(" ", n_html))
        i = 0
        for piece in n.split("\x00")[:-1]:
            i += len(piece)
            if 0 < i < len(o) and not (o[i - 1].isspace() or o[i].isspace()):
                return False
        return True

    def _same_words(src: str) -> bool:
        return _same_words_html(md(src), _lay(src))

    _LAY_FIX = [
        "**Title** text. **FAILS IF:** x.",
        "a. ⚠ **Fix:** y",
        "it fires with **no types:** here",
        "x. `**FAILS IF:** y` z",
        "a. **Big claim** b",
        "a. *see. **X:** y* z",
        "**T** — filed 2026-11-02 from PR #1 (r2. see x). Rest. **Fix:** go.",
        "(filed 🟠) **T** — found 2026-11-01. Rest.",
        "**Fix:** either (a) drop the one; (b) keep the two; (c) merge all three.",
        "**Work:** (1) the first part, (2) the second part.",
        # items of 3+ words, so `_enum_run_ok` passes the run and only the paren / order / depth-0 rule
        # refuses it (PR #475 r3: 1-2-word items masked all three mutations)
        "x (see (a) one more thing and (b) two more things) y",
        "x (b) one more thing and (a) two more things y",
        "x `z (a) one more thing (b) two more things` y",
        "plain words only, nothing to lay out.",
        "",
        "x. (1) **A:** the first one. (2) **B:** the second one.",
        "it prints a WARN (1) or CANNOT RUN (2).",
        "no decision (a) or (b) is recorded here.",
        "exit (1) means the gate failed, exit (2) means it could not run.",
        "pick (a) two words (b) then three more words",
        "x (1), the first one here; (2), the second one here.",
        "**T** — filed 2026-11-01, asked why? Rest of it. **Fix:** go.",
        "**T** — filed 2026-11-01 ⭐ the claim. Rest.",
        "**T** — filed by **me**. Rest.",
        "**T** — filed *a. b* c. Rest.",
        "**T** — filed " + "w " * 40 + "end. Rest.",
        "**T** — filed `a. b` here. Rest.",
        "x (1) or the first thing here (2) and the second thing here.",
    ]
    case("layout: a bold lead-in label starts its own block",
         lambda: _lay(_LAY_FIX[0]).count('<div class="seg">') == 2
         and '<div class="seg"><strong>FAILS IF:</strong> x.</div>' in _lay(_LAY_FIX[0]))
    case("layout: a glyph before a label travels with the label",
         lambda: '<div class="seg">⚠ <strong>Fix:</strong> y</div>' in _lay(_LAY_FIX[1]))
    case("layout: a label mid-sentence (a letter before it) is not split",
         lambda: len(_blocks(_LAY_FIX[2])) == 1)
    case("layout: a label inside a code span is not split",
         lambda: len(_blocks(_LAY_FIX[3])) == 1)
    case("layout: bold without a colon is not a label",
         lambda: len(_blocks(_LAY_FIX[4])) == 1)
    case("layout: a label nested inside another element is not split",
         lambda: len(_blocks(_LAY_FIX[5])) == 1)
    case("layout: the filed-provenance clause is its own muted line, ending outside parentheses",
         lambda: '<div class="prov">— filed 2026-11-02 from PR #1 (r2. see x).</div>' in _lay(_LAY_FIX[6])
         and '<strong>Fix:</strong> go.</div>' in _lay(_LAY_FIX[6]))
    case("layout: a leading (filed …) marker and a found-provenance are both set apart",
         lambda: _lay(_LAY_FIX[7]).startswith('<div class="prov">(filed 🟠) </div>')
         and '<div class="prov">— found 2026-11-01.</div>' in _lay(_LAY_FIX[7]))
    case("layout: an (a) (b) (c) run inside a sentence becomes an indented list",
         lambda: '<strong>Fix:</strong> either <ol class="enum"><li>(a) drop the one; </li>'
                 '<li>(b) keep the two; </li><li>(c) merge all three.</li></ol>' in _lay(_LAY_FIX[8]))
    case("layout: a (1) (2) run becomes a list too",
         lambda: _lay(_LAY_FIX[9]).count("<li>") == 2)
    case("layout: markers inside parentheses are not a list",
         lambda: "<ol" not in _lay(_LAY_FIX[10]))
    case("layout: markers out of order are not a list",
         lambda: "<ol" not in _lay(_LAY_FIX[11]))
    case("layout: markers inside a code span are not a list",
         lambda: "<ol" not in _lay(_LAY_FIX[12]))
    case("layout: a row with no labels is one block, otherwise unchanged",
         lambda: _lay(_LAY_FIX[13]) == f'<div class="seg">{md(_LAY_FIX[13])}</div>' and _lay("") == "")
    case("layout: hand-built HTML (not through md) is cut at the label, and only there",
         lambda: layout_body('<strong>T</strong> a. <strong>Fix:</strong> b <em>c.</em>')
         == '<div class="seg"><strong>T</strong> a. </div>'
            '<div class="seg"><strong>Fix:</strong> b <em>c.</em></div>')
    case("layout: an enumeration marker travels with the bold label it opens (r1 Claude F1)",
         lambda: '<div class="seg">(1) <strong>A:</strong> the first one. </div>'
                 '<div class="seg">(2) <strong>B:</strong> the second one.</div>' in _lay(_LAY_FIX[15]))
    real_case("layout: no real row has a block whose visible text ends in a bare marker (r1 Claude F1)",
              lambda: not any(re.search(r"\((?:[a-z]|[1-9])\)$", visible_text(b))
                              for r in _REAL_ROWS
                              for b in re.findall(r'<div class="(?:seg|prov)">(.*?)</div>', _lay(r["body"]),
                                                  re.S)))
    case("layout: a run whose item opens with or/and is a sentence, not a list (r1 Codex M1, row 378)",
         lambda: "<ol" not in _lay(_LAY_FIX[16]) and "<ol" not in _lay(_LAY_FIX[17])
         and "<ol" not in _lay(_LAY_FIX[27]))
    case("layout: a marker after a reference word (exit, step …) is not a list marker",
         lambda: "<ol" not in _lay(_LAY_FIX[18]))
    case("layout: a run with an item under three words is not a list (r1 Claude F3)",
         lambda: "<ol" not in _lay(_LAY_FIX[19]))
    case("layout: a run with an item opening on a comma is not a list",
         lambda: "<ol" not in _lay(_LAY_FIX[20]))
    case("layout: the provenance ends at its first ? as well as .",
         lambda: '<div class="prov">— filed 2026-11-01, asked why?</div>' in _lay(_LAY_FIX[21]))
    case("layout: a ⭐ glyph, a bold span or an in-element sentence end before the end means NO muted line",
         lambda: all('class="prov"' not in _lay(_LAY_FIX[k]) for k in (22, 23, 24)))
    case("layout: a provenance clause over 40 words is not muted (r1 Claude F2)",
         lambda: 'class="prov"' not in _lay(_LAY_FIX[25]))
    case("layout: a sentence end inside a code span does not end the provenance",
         lambda: '<div class="prov">— filed <code>a. b</code> here.</div>' in _lay(_LAY_FIX[26]))
    real_case("layout: no real row has a muted line over 40 words or holding ⭐/⛔ (r1 Claude F2)",
              lambda: not any(len(visible_text(p).split()) > 40 or "⭐" in p or "⛔" in p
                              for r in _REAL_ROWS
                              for p in re.findall(r'<div class="prov">(.*?)</div>', _lay(r["body"]), re.S)))
    case("layout: the same-words check refuses a block break where the source had no space (r1 Claude F4)",
         lambda: not _same_words_html(md("see (x)**Fix:** y"),
                                      '<div class="seg">see (x)</div>'
                                      '<div class="seg"><strong>Fix:</strong> y</div>')
         and not _same_words_html("abc def", '<div class="seg">ab</div><div class="seg">c def</div>')
         and _same_words_html("abc def", '<div class="seg">abc </div><div class="seg">def</div>'))
    case("layout: the same-words check refuses two words joined across an original <br> (r2 Codex 3)",
         lambda: not _same_words_html("alpha<br>beta", '<div class="seg">alphabeta</div>')
         and not _same_words_html("alpha<br>beta", "alphabeta")
         and not _same_words_html("a <em>b</em>", '<div class="seg">a b</div>')
         and _same_words_html("alpha<br>beta", '<div class="seg">alpha<br></div><div class="seg">beta</div>'))
    case("layout: the same-words check refuses a wrapper inserted inside a tag (r3 Claude F1)",
         lambda: not _same_words_html('<a href="u">x</a> y', '<a href="u<div class="seg">">x</a> y</div>')
         and _same_words_html('<a href="u">x</a> y', '<div class="seg"><a href="u">x</a> y</div>'))
    case("layout: the same-words check refuses a stray <li> and a mismatched closer (r3 Claude F2)",
         lambda: not _same_words_html("x y", '<div class="seg"><li>x y</li></div>')
         and not _same_words_html("x y", '<div class="seg">x y</li>')
         and _same_words_html("x y", '<div class="seg"><ol class="enum"><li>x y</li></ol></div>'))
    case("layout: same words, same order, over every fixture",
         lambda: all(_same_words(s) for s in _LAY_FIX))
    real_case("layout: same words, same order, over EVERY real backlog row",
              lambda: len(_REAL_ROWS) > 0 and all(_same_words(r["body"]) for r in _REAL_ROWS))
    real_case("layout: no real row renders a whitespace-only block",
              lambda: not any(re.search(r'<div class="(?:seg|prov)">\s*</div>', _lay(r["body"]))
                              for r in _REAL_ROWS))
    # explain wave 2 Task 13 (cut I): the row is SAMPLE's and the content empty, so this runs in any repository. It took
    # the first real row whose body held `**FAILS IF:**` (then replaced that body), and the real data; in a fresh
    # repository no row held it and `next` raised `StopIteration` (measured in the wave-2 world).
    case("layout: the card renders its body through layout_body",
         lambda: '<div class="seg"><strong>FAILS IF:</strong>' in card(
             dict(parse(SAMPLE.splitlines())[0], hist=None, body="**T** a. **FAILS IF:** b."), PageData()))

    # ── backlog #475 Task 3: a row links to the pages that explain it. Every case reads its own fixture rows (rows 7
    # and 9) and, for 3.4, a directory of real page files; none reads `docs/explainers/`.
    _SUBJ_TEXT = ("## Items\n\n| # | Item | Touches | Size | Bundle | Status |\n"
                  "|---|------|---------|------|--------|--------|\n"
                  "| 7 | 🟠 **Seven** — a thing | a.ts | S | A | open pending |\n"
                  "| 9 | 🟢 **Nine** — another | b.ts | S | A | open pending |\n")
    _SUBJ_CLOSED = _SUBJ_TEXT.replace("| 7 | 🟠 **Seven** — a thing | a.ts | S | A | open pending |",
                                      "| 7 | ✅ **Seven** — a thing | a.ts | S | A | done ✅ fixed |")

    def _subj_rows(text: str = _SUBJ_TEXT) -> list[dict]:
        return [dict(r, hist=None) for r in parse(text.splitlines())]

    def _subj_built(found: dict, text: str = _SUBJ_TEXT) -> tuple[list[dict], list[str], str]:
        _rs = _subj_rows(text)
        _left = attach_explainers(_rs, found)
        return _rs, _left, build(_rs, "sha", "2026-01-01 00:00", "stamp", data=_real)

    def _explained_elements(page: str) -> list[tuple[list[str], str | None, str]]:
        """Each element of class `explained`: (the tags open around it, the id of its enclosing <article>, its
        text). Read with `page_markup.page_tokens`, so a `.explained` inside <style> or prose is not an element."""
        toks, _ = page_markup.page_tokens(page)
        out: list[list] = []
        stack: list[tuple[str, dict]] = []
        open_at: int | None = None
        for t in toks:
            if t.kind == "start":
                a = dict(t.attrs)
                if open_at is None and page_markup.EXPLAINED_CLASS in (a.get("class") or "").split():
                    art = next((d.get("id") for tg, d in reversed(stack) if tg == "article"), None)
                    out.append([[tg for tg, _ in stack], art, t.start, len(page)])
                    open_at = len(stack)
                if t.tag not in page_markup.VOID:
                    stack.append((t.tag, a))
            elif t.kind == "end":
                tags = [tg for tg, _ in stack]
                if t.tag in tags:
                    del stack[len(tags) - 1 - tags[::-1].index(t.tag):]
                if open_at is not None and len(stack) <= open_at:
                    out[-1][3] = t.end
                    open_at = None
        return [(tags, art, page[s:e]) for tags, art, s, e in out]

    def _hrefs(el: str) -> list[str]:
        return re.findall(r'<a href="([^"]*)"', el)

    _ONE = {("backlog", "7"): ["a.html"]}

    def _case_3_1():
        _sample = parse(SAMPLE.splitlines())
        _left = attach_explainers(_sample, {})
        _pg = build(_sample, "sha", "2026-01-01 00:00", "stamp", data=_real)
        return (_explained_elements(_pg), EXPLAINED_RULE in _pg, ".explained" in _pg,
                [r["explained"] for r in _sample], _left) == ([], False, False, [[]] * len(_sample), [])
    real_case("3.1: with no subject page the page holds no explained element and no .explained rule", _case_3_1)

    def _case_3_2():
        _els = _explained_elements(_subj_built(_ONE)[2])
        return [(art, _hrefs(el)) for _t, art, el in _els] == [("i7", ["/a.html"])]
    real_case("3.2: a row's card links its page, and no other card holds an explained element", _case_3_2)

    def _case_3_3():
        _els = _explained_elements(_subj_built({("backlog", "7"): ["a.html"],
                                                ("backlog", "9"): ["c.html", "b.html"]})[2])
        return [(art, _hrefs(el)) for _t, art, el in _els] == [("i7", ["/a.html"]), ("i9", ["/b.html", "/c.html"])]
    real_case("3.3: two rows, two pages: row 7 links A only, row 9 links B and C in name order", _case_3_3)

    def _case_3_4():
        def _pg(subj: str, title: str) -> str:
            return (f'<!DOCTYPE html><html><head><title>{title}</title><meta name="page-type" content="topic">'
                    f'<meta name="subject" content="{subj}"></head><body><p>x</p></body></html>')
        with tempfile.TemporaryDirectory() as tmp:
            d = pathlib.Path(tmp)
            for name, subj in (("a.html", "backlog #7"), ("d.html", "PR #7"), ("e.html", "concept"),
                               ("c.html", "node:alpha")):
                (d / name).write_text(_pg(subj, name[0].upper()), encoding="utf-8")
            found, _notes = page_markup.subject_pages(d)
        _rs, _left, page = _subj_built(found)
        _els = _explained_elements(page)
        return (page.count("/a.html"), [(art, _hrefs(el)) for _t, art, el in _els],
                [p for p in ("/d.html", "/e.html", "/c.html") if p in page]) == (1, [("i7", ["/a.html"])], [])
    real_case("3.4: a PR #7 page, a concept page and a node page draw nothing; the backlog #7 page links once, in row 7",
              _case_3_4)

    def _case_3_5():
        _rs, _left, page = _subj_built(_ONE, _SUBJ_CLOSED)
        _seven = next(r for r in _rs if r["num"] == 7)
        return _seven["closed"] and [(art, _hrefs(el)) for _t, art, el in _explained_elements(page)] == [
            ("i7", ["/a.html"])]
    real_case("3.5: a closed row keeps its link", _case_3_5)

    def _case_3_6():
        _rs, left, page = _subj_built({("backlog", "999"): ["z.html"]})
        _base = _subj_built({})[2]
        return (page == _base, len(left), bool(left) and "z.html" in left[0] and "backlog #999" in left[0]) == (
            True, 1, True)
    real_case("3.6: a subject naming no row changes no card, and the returned sentence names the page and backlog #999",
              _case_3_6)

    def _case_3_7():
        # The three link rules over this page are asserted by the link checker's own suite (explain wave 2
        # Task 5c): that checker does not ship with this file, so this file does not load it.
        page = _subj_built(_ONE)[2]
        linked = page_markup.link_html(page, page_markup.REPO)
        before, after = _explained_elements(page), _explained_elements(linked)
        return len(before) == 1 and [el for *_x, el in before] == [el for *_x, el in after]
    real_case("3.7: the final link pass leaves the explained element byte-equal", _case_3_7)

    def _case_3_8():
        _els = _explained_elements(_subj_built(_ONE)[2])
        return len(_els) == 1 and "article" in _els[0][0] and "details" not in _els[0][0]
    real_case("3.8: the explained element sits on the card, not inside the folded <details> entry", _case_3_8)

    def _case_3_9():
        _rows9 = _subj_rows()
        _left = attach_explainers(_rows9, {("backlog", "7"): ["a.html"], ("PR", "7"): ["d.html"],
                                        ("concept", ""): ["e.html"]})
        _by = {r["num"]: r for r in _rows9}
        return (_by[7]["explained"], _by[9]["explained"], _left) == (["a.html"], [], [])
    case("3.9: attach_explainers is kind-aware: a PR #7 and a concept entry are neither attached nor reported",
         _case_3_9)

    def _case_3_10():
        page = _subj_built(_ONE)[2]
        _els = _explained_elements(page)
        style = page[page.index("<style>"):page.index("</style>")]
        return ([art for _t, art, _e in _els], page.count(EXPLAINED_RULE), EXPLAINED_RULE in style) == (
            ["i7"], 1, True)
    real_case("3.10: one subject page: exactly one explained element, in row 7's card, and EXPLAINED_RULE once in <style>",
              _case_3_10)

    # ⟳ backlog #475 S2 r4 — the pre-committed retreat (architecture-review-2026-12-12-page-title.md, *Stop condition*
    # (4)): no title is read. A page whose <title> says "Title X", written in the composer's own frame, is linked from
    # row 7 by its FILE NAME; the title's text appears nowhere in the explained element. Read through the real reader.
    def _case_3_11():
        with tempfile.TemporaryDirectory() as tmp:
            d = pathlib.Path(tmp)
            (d / "a.html").write_text('<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><title>Title X</title>'
                                      '<meta name="page-type" content="topic"><meta name="subject" content="backlog #7">'
                                      '</head><body><p>x</p></body></html>', encoding="utf-8")
            found, notes = page_markup.subject_pages(d)
        _els = _explained_elements(_subj_built(found)[2])
        return ([(art, _hrefs(el)) for _t, art, el in _els], [">a.html</a>" in el for *_x, el in _els],
                ["Title X" in el for *_x, el in _els], notes) == ([("i7", ["/a.html"])], [True], [False], [])
    real_case("3.11: a page whose <title> says X is linked from its row by its file name, never X", _case_3_11)

    # backlog #471 Task 3 (case 3.25): with every row pending (`EVERY_ROW`) each is read by today's rule, and
    # `state` is None; a record binding rows 1 and 3 reads row 2 strictly (an unbound row with no word is refused under
    # the strict probe, Task 5, so row 3 is bound too). The case binds its own pins.
    def _every_row_reads_today() -> tuple:
        _rs = ["| 1 | 🟡 **T** | x | S | — | OPEN ✅ x |", "| 2 | 🟡 **T** | x | S | — | open ✅ landed |",
               "| 3 | 🟡 **T** | x | S | — | BUILT |"]
        _src = ["## Items", "", "| # | Item | Touches | Size | Bundle | Status |", "|---|---|---|---|---|---|", *_rs]
        with _BS.bound_pending(_BS.EVERY_ROW):
            every = [(r["closed"], r["state"]) for r in parse(_src)]
        with _BS.bound_pending({1: _BS.row_pin(_rs[0]), 3: _BS.row_pin(_rs[2])}):
            some = [(r["closed"], r["state"]) for r in parse(_src)]
        today = [status_closed(s, "med") for s in ("OPEN ✅ x", "open ✅ landed", "BUILT")]
        return every, some, today
    case("with every row pending, each is read by today's rule",
         lambda: _every_row_reads_today() == ([(True, None), (True, None), (False, None)],
                                              [(True, None), (False, "open"), (False, None)], [True, True, False]))

    # ── backlog #471 Task 5: the page reads the status facet. Each case binds its own pending set (none, or its pins).
    _hdr5 = ["## Items", "", "| # | Item | Touches | Size | Bundle | Status |", "|---|---|---|---|---|---|"]

    def _r5(n, item, status):
        return f"| {n} | {item} | x | S | (t) | {status} |"

    def _parse5(rows5, pins=None):
        with _BS.bound_pending(pins or {}):
            return [dict(r, hist=None) for r in parse(_hdr5 + rows5)]

    def _card_states(page_):
        return [(int(n), st) for st, n in re.findall(r'<article class="item"[^>]*data-state="([^"]*)"[^>]*id="i(\d+)"',
                                                      page_)]

    def _case_5_1() -> tuple:
        rows5 = _parse5([_r5(1, "🟡 **A**", "open — first look"), _r5(2, "🟡 **B**", "parked — later on"),
                         _r5(3, "🟡 **C**", "needs-you — pick one"), _r5(4, "🟡 **D**", "done — merged it")])
        cards = [card(r, _real) for r in rows5]
        return ([re.search(r'data-state="([^"]*)"', c).group(1) for c in cards],
                [r["prose"] in c and f"{r['state']} {r['prose']}" not in c for r, c in zip(rows5, cards)])
    real_case("a card's state is the row's status word",
              lambda: _case_5_1() == (["open", "parked", "needs-you", "done"], [True] * 4))

    # Case 5.2 (the plan's harness, with the real `build` output in place of a model page). BOUND: `stateShown` is
    # executed under `node`; its one call site inside `apply` is asserted as TEXT, not executed — a call written any
    # other way, swapped arguments included, is a false red, never a false green. The explain suite's browser cases,
    # not this one, see the page run.
    def _case_5_2() -> list:
        import json as _json, shutil as _shutil
        html_ = build(_parse5([_r5(1, "🟡 **A**", "open")]), "sha", "2026-01-01 00:00", "stamp", data=_real)
        values = ("open", "parked", "needs-you", "done", "undecided-open", "undecided-closed")   # independent literal
        filters = ("open", "closed", "all")
        literal = {(f, st): (f == "all") or (f == "open") != (st in ("done", "undecided-closed"))
                   for f in filters for st in values}
        if _shutil.which("node") is None:
            return ["CANNOT RUN: node"]
        pairs = re.findall(r"/\*stateShown:begin\*/(.*?)/\*stateShown:end\*/", html_, re.S)
        if len(pairs) != 1:
            return [f"{len(pairs)} marker pairs, want 1"]
        driver = pairs[0] + "\nconsole.log(JSON.stringify(%s.map(function(p){ return stateShown(p[0], p[1]); })));" % (
            _json.dumps([[f, st] for f in filters for st in values]))
        run = subprocess.run(["node", "-e", driver], capture_output=True, text=True)
        if run.returncode != 0:
            return [f"node failed: {run.stderr.strip()[:200]}"]
        js = _json.loads(run.stdout)
        want = [literal[(f, st)] for f in filters for st in values]
        errs = []
        if js != want:
            errs.append("node differs from the literal")
        if [state_shown(f, st) for f in filters for st in values] != want:
            errs.append("state_shown differs from the literal")
        # check-fixture-variation: two literal states at one call site, so the guard sees `state` varied by name.
        if (state_shown("closed", "undecided-closed"), state_shown("closed", "parked")) != (True, False):
            errs.append("state_shown misreads a literal state")
        if html_.split("/*stateShown:end*/", 1)[1].count("stateShown(f.state, st)") != 1:
            errs.append("call site not exactly once")
        if "st === f.state" in html_:
            errs.append("old expression present")
        return errs
    real_case("the open filter shows open, parked and needs-you", lambda: _case_5_2() == [])

    # status-s2 r1 (Claude L4): the closed set is read from `_BS.CLOSED` at CALL time (Decision 1), never bound at
    # import — both the Python filter and the page's copy follow a rebinding.
    def _case_5_2b() -> tuple:
        saved = _BS.CLOSED
        _BS.CLOSED = frozenset({"done", "parked"})
        try:
            html_ = build(_parse5([_r5(1, "🟡 **A**", "open")]), "sha", "2026-01-01 00:00", "stamp", data=_real)
            js = re.search(r"/\*stateShown:begin\*/(.*?)/\*stateShown:end\*/", html_, re.S).group(1)
            return state_shown("closed", "parked"), state_shown("open", "parked"), '"parked"' in js
        finally:
            _BS.CLOSED = saved
    real_case("the state filter reads the closed set at call time", lambda: _case_5_2b() == (True, False, True))

    def _counts5(page_) -> tuple:
        fn = dict(re.findall(r'data-v="(open|closed|all)" aria-pressed="[a-z]+">\w+ <span class="fn">(\d+)</span>', page_))
        bys = re.search(r'<span id="bystatus">([^<]*)</span>', page_)
        return ({k: int(v) for k, v in fn.items()}, bys.group(1) if bys else None)

    def _case_5_3() -> tuple:
        first = _parse5([_r5(1, "🔴 **A**", "open"), _r5(2, "🔴 **B**", "open — x"), _r5(3, "🔴 **C**", "parked"),
                         _r5(4, "🔴 **D**", "needs-you — pick"), _r5(5, "🔴 **E**", "done"), _r5(6, "🔴 **F**", "done"),
                         _r5(7, "🔴 **G**", "done")])
        pend = _r5(9, "🟢 **P**", "✅ merged PR #1")
        second = _parse5([_r5(1, "🟢 **A**", "open"), _r5(3, "🟢 **C**", "parked"), _r5(4, "🟢 **D**", "parked"),
                          _r5(5, "🟢 **E**", "done"), pend], pins={9: _BS.row_pin(pend)})
        p1 = build(first, "sha", "2026-01-01 00:00", "stamp", data=_real)
        p2 = build(second, "sha", "2026-01-01 00:00", "stamp", data=_real)
        closed_list = [n for n, st in _card_states(p2) if state_shown("closed", st)]
        open_list = [n for n, st in _card_states(p2) if state_shown("open", st)]
        return _counts5(p1), _counts5(p2), closed_list, open_list
    real_case("the counts on the page are counted from the status word",
              lambda: _case_5_3() == (({"open": 4, "closed": 3, "all": 7}, "open 2, parked 1, needs-you 1, done 3; undecided 0"),
                                      ({"open": 3, "closed": 2, "all": 5}, "open 1, parked 2, needs-you 0, done 1; undecided 1"),
                                      [5, 9], [1, 3, 4]))

    def _case_5_4() -> tuple:
        r = _parse5([_r5(1, "🟡 **T**", "done — merged it")])[0]
        return r["closed"], r["sev"], re.search(r'data-state="([^"]*)"', card(r, _real)).group(1)
    real_case("the item cell no longer carries a state", lambda: _case_5_4() == (True, "med", "done"))

    def _case_5_14() -> tuple:
        pc, po = _r5(1, "🟡 **A**", "✅ merged PR #1"), _r5(2, "🟡 **B**", "OPEN — still")
        rows5 = _parse5([pc, po, _r5(3, "🟡 **C**", "open")], pins={1: _BS.row_pin(pc), 2: _BS.row_pin(po)})
        cards = [card(r, _real) for r in rows5]
        return ([re.search(r'data-state="([^"]*)"', c).group(1) for c in cards],
                ['class="undecided"' in c for c in cards])
    real_case("a pending row's card shows today's reading and says it is undecided",
              lambda: _case_5_14() == (["undecided-closed", "undecided-open", "open"], [True, True, False]))

    # ── backlog #471 Task 6: the parser reads one of four words and refuses anything else outside the pending set.
    # Each case binds its own pending set (`_parse5` binds none unless given pins); the four values below are an
    # independent literal, never `_BS.STATUSES` (a case over a set loops an independent copy).
    _four6 = ("open", "parked", "needs-you", "done")

    def _refusal6(rows6, pins=None):
        """The `ShapeError` message parsing `rows6` raises ('' when it parses). Any other exception propagates."""
        try:
            _parse5(rows6, pins)
        except ShapeError as exc:
            return str(exc)
        return ""

    def _names6(msg, num, token):
        return (f"backlog #{num}" in msg and token in msg and all(v in msg for v in _four6))

    def _case_6_1() -> list:
        rows6 = _parse5([_r5(i + 1, "🟡 **T**", f"{v} — then prose") for i, v in enumerate(_four6)])
        return [(r["state"], r["closed"], r["prose"]) for r in rows6]
    case("each of the four values is read as the row's state",
         lambda: _case_6_1() == [("open", False, "— then prose"), ("parked", False, "— then prose"),
                                 ("needs-you", False, "— then prose"), ("done", True, "— then prose")])

    case("a status word outside the four is refused, naming the row",
         lambda: [_names6(_refusal6([_r5(n, "🟡 **T**", "blocked — waiting")]), n, "blocked") for n in (4, 7)]
         == [True, True])

    _near6 = ("Open", "**done**", "done.", "needs you", "needs-you:", "closed")
    case("a near miss is refused, not repaired",
         lambda: [_names6(_refusal6([_r5(5, "🟡 **T**", f"{t} x")]), 5, t.split()[0]) for t in _near6]
         == [True] * len(_near6))

    case("a missing status word is refused",
         lambda: [_names6(_refusal6([_r5(6, "🟡 **T**", s)]), 6, want) for s, want in (("", "nothing"), ("✅", "✅"))]
         == [True, True])

    def _case_6_5() -> list:
        write = ("which is not a status word; begin the cell with one of these (open, parked, needs-you, done), then "
                 "put a space before any other text")
        said = [_refusal6([_r5(n, "🟡 **T**", s)]) for n, s in ((7, "BUILT in PR 3"), (8, ""), (9, "parked, later"))]
        return [said[0] == f"backlog #7: its Status cell starts with `BUILT`, {write}",
                said[1] == f"backlog #8: its Status cell starts with nothing, {write}",
                said[2] == f"backlog #9: its Status cell starts with `parked,`, {write}"]
    case("explain wave 4 cut 3: the refusal says what to write, for a cell in an older form, an empty one and a word with a comma",
         lambda: _case_6_5() == [True, True, True])

    case("a cell repaired as the refusal says is read",
         lambda: [r["state"] for r in _parse5([_r5(7, "🟡 **T**", "done BUILT in PR 3"), _r5(8, "🟡 **T**", "open"),
                                               _r5(9, "🟡 **T**", "parked , later")])]
         == ["done", "open", "parked"])

    case("the prose after the value does not change the state",
         lambda: [(r["state"], r["closed"]) for r in _parse5([_r5(1, "🟡 **T**", "open ✅ merged in PR 12"),
                                                              _r5(2, "🟡 **T**", "done — ⏳ still open upstream")])]
         == [("open", False), ("done", True)])

    _found6 = ["## Found during testing (x)", "", "| # | Item | Status |", "|---|---|---|"]

    def _case_6_6() -> tuple:
        with _BS.bound_pending({}):
            got = [(r["state"], r["closed"]) for r in parse(_found6 + ["| 9 | 🟡 **D** — a bug | parked x |"])]
            try:
                parse(_found6 + ["| 9 | 🟡 **D** — a bug | PARKED x |"])
                bad = ""
            except ShapeError as exc:
                bad = str(exc)
        return got, _names6(bad, 9, "PARKED")
    case("the three-column table is held to the same rule", lambda: _case_6_6() == ([("parked", False)], True))

    case("parked and needs-you are not closed",
         lambda: [r["closed"] for r in _parse5([_r5(1, "🟡 **T**", "parked x"), _r5(2, "🟡 **T**", "needs-you x")])]
         == [False, False])

    def _case_6_8() -> tuple:
        saved = _BS.STATUSES
        try:
            _BS.STATUSES = ("open", "parked", "needs-you", "done", "zz-test")
            first = [r["state"] for r in _parse5([_r5(1, "🟡 **T**", "zz-test x")])]
            second = _refusal6([_r5(2, "🟡 **T**", "blocked x")])
        finally:
            _BS.STATUSES = saved
        return first, "zz-test" in second and "backlog #2" in second
    case("the refusal follows the one vocabulary", lambda: _case_6_8() == (["zz-test"], True))

    def _kind6(src) -> str:
        try:
            with _BS.bound_pending({}):
                parse(src)
        except ShapeError:
            return "ShapeError"
        return "parsed"

    case("a fifth facet is refused three ways",
         lambda: [_kind6(src) for src in (
             ["## Items", "", "| # | Item | Touches | Size | Bundle | Status | Owner |",
              "|---|---|---|---|---|---|---|", "| 1 | 🟡 **T** | x | S | (t) | open | me |"],
             _hdr5 + [_r5(1, "🟡 **T** — y ⟦x: z⟧", "open")],
             _hdr5 + [_r5(1, "🟡 **T**", "blocked x")])] == ["ShapeError"] * 3)

    def _case_6_10() -> list:
        out = []
        for status in ("OPEN ✅ x", "open ✅ x"):
            row = _r5(1, "🟡 **T**", status)
            r = _parse5([row], pins={1: _BS.row_pin(row)})[0]
            out.append((r["closed"], r["state"]))
            try:
                r = _parse5([row])[0]
                out.append((r["state"], r["closed"]))
            except ShapeError:
                out.append("refused")
        return out
    case("a pending row is read by today's rule whatever its first token",
         lambda: _case_6_10() == [(True, None), "refused", (True, None), ("open", False)])

    def _case_6_11() -> tuple:
        import json as _json
        long_l = _r5(13, "🟡 **Y** — " + "a long fixture line " * 8, "OPEN ✅ y")
        other = _r5(13, "🟡 **X**", "open ✅ x")
        reads = []
        saved = _BS.PENDING
        try:
            for pins in ({13: _BS.row_pin(long_l)}, {}):
                _BS.PENDING = pins                       # rebound between two calls on the same text
                try:
                    reads.append([(r["state"], r["closed"]) for r in parse(_hdr5 + [long_l])])
                except ShapeError:
                    reads.append("refused")
        finally:
            _BS.PENDING = saved
        with tempfile.TemporaryDirectory() as td:
            p = pathlib.Path(td) / "record.json"
            p.write_text(_json.dumps({"pending": {"13": _BS.row_pin(long_l)}}), encoding="utf-8")
            rec = _BS.load_record(p)
            with _BS.bound_pending(rec["pending"]):
                pinned = [(r["closed"], r["state"]) for r in parse(_hdr5 + [long_l])]
                fixture = [(r["state"], r["closed"]) for r in parse(_hdr5 + [other])]
        return reads[0] != reads[1], pinned, fixture
    case("the pending set is read at each call, and a fixture row is not a pending row by its number",
         lambda: _case_6_11() == (True, [(True, None)], [("open", False)]))

    failed = 0
    # ⛔ THE FAILURE LINE IS A CONTRACT, and this suite was not keeping it. `check-plan-code`'s
    # harness attributes a kill by `startswith("[FAIL] ")` then `[7:]` then
    # `rsplit(": got ", 1)[0]`. This printed `  FAIL  <name>`, so when the file joined the mutation
    # manifest all five of its entries reported *"matched 0 red case(s) — caught by something else:
    # []"* while every one of them WAS being killed by the case it named. The empty list is the
    # tell: nothing could see the kill, which is indistinguishable from no kill at all.
    #
    # ⚠ The name stays ALONE on the `[FAIL]` line. Appending `[raised …]` to it — which this did —
    # rewrites the very string the harness extracts, so an `expect` naming the case would match
    # nothing. The exception goes on its own line, where it is for a human and for nobody else.
    # ⛔ backlog #886: the fragment `main` writes beside the page (build, then link_html) tells the Ask answerer this
    # script rebuilds the page, so an ask never reaches the composer (measured 23.6 s here) and never writes an answer
    # the next Refresh erases. From the other side: the SAME fragment unmarked still reaches it.
    def _ask_seen() -> tuple:
        _bf = page_markup.link_html(_built([]), page_markup.REPO)
        return (ask_answerer.regenerated_by(_bf), ask_answerer.composer_calls(_bf)[0],
                ask_answerer.composer_calls(_bf.replace(ask_answerer.regenerated_mark("gen-backlog-page.py"), ""))[0])
    real_case("⛔ backlog #886: an ask on the backlog-table page never reaches the composer — its fragment names "
              "gen-backlog-page.py as its generator — while the same fragment without the mark is recomposed as before",
              lambda: _ask_seen() == ("gen-backlog-page.py", 0, 1))

    # Explain wave 2, Task 5b behaviour 8: this file ships, and the status vocabulary it reads is `backlog_vocab`.
    # The old module's name, ASSEMBLED here so this case does not hold it, is in no line of this file — the import,
    # a comment or the page's text: a read through the old name is forwarded, so this case is the only one on which
    # "the reader imports the old module again" can die.
    case("the generator's text does not name the old status module",
         lambda: ("backlog" + "_status") not in pathlib.Path(__file__).read_text(encoding="utf-8")
         and _BS.__name__ in ("backlog_vocab", "__main__"))
    # explain wave 2 Task 5c: the link checker does not ship with this file, so case 3.7's rules half lives in
    # the checker's own suite and the edge runs from there to here. The name is joined at run time so this case
    # does not itself hold it.
    case("the generator's text does not name the page-link checker",
         lambda: ("check-" + "page-links") not in pathlib.Path(__file__).read_text(encoding="utf-8"))
    # explain wave 2 Task 7 (cut E), behaviour 1: the features checker does not ship with this file, so the page stops
    # naming it — in a load, a comment or a case. The name is joined at run time so this case does not hold it.
    case("explain wave 2 Task 7 behaviour 1: the generator's text does not name the features checker",
         lambda: ("check-" + "features") not in pathlib.Path(__file__).read_text(encoding="utf-8"))

    # Task 7 behaviours 2 and 4 run the generator in a world holding only the files it loads and a backlog written
    # here: no features tree and no features checker, so what the run needs is what this file needs.
    def _world_run(backlog: str) -> tuple:
        """(rc, stdout + stderr, the page's text or "") of one generator run over `backlog` in a fresh world."""
        import shutil as _sh
        here = pathlib.Path(__file__).resolve().parent
        with tempfile.TemporaryDirectory() as _td:
            root = pathlib.Path(_td)
            (root / "scripts").mkdir()
            (root / "docs").mkdir()
            # The siblings this file loads (imports, and `check-docs.py` by path for the cell split); a new load
            # makes this world fail loudly, never pass for a reason of its own.
            for name in (pathlib.Path(__file__).name, "page_chrome.py", "page_markup.py", "ask_answerer.py",
                         "backlog_vocab.py", "check-docs.py"):
                _sh.copy2(here / name, root / "scripts" / name)
            (root / "docs" / "backlog.md").write_text(backlog, encoding="utf-8")
            page = root / "out" / "page.html"
            r = subprocess.run([sys.executable, str(root / "scripts" / pathlib.Path(__file__).name),
                                "--out", str(page)], capture_output=True, text=True, cwd=root, timeout=120)
            return r.returncode, r.stdout + r.stderr, page.read_text(encoding="utf-8") if page.is_file() else ""

    _wh = ("# Backlog\n\n## Items\n\n| # | Item | Touches | Size | Bundle | Status |\n"
           "|---|---|---|---|---|---|\n")
    case("explain wave 2 Task 7 behaviour 2: an unknown `epic:` in a world with no features tree — rc 0, and the "
         "slug is drawn as plain marked text, never a link",
         lambda: (lambda w: (w[0], "Traceback" in w[1], '<b>epic </b><span class="epic-slug"' in w[2],
                             ">nope</span>" in w[2], ">nope</a>" in w[2]))(_world_run(
             _wh + "| 3 | **Lantern** fit a wick ⟦kind: task · epic: nope⟧ | wick | S | (garden) | open |\n"))
         == (0, False, True, True, False))
    case("explain wave 2 Task 7 behaviour 4: backlog parents are still judged by the generator — a row naming itself "
         "and a row naming a missing row are both refused, here and in a world with no features tree",
         lambda: (parent_errors([dict(_kr[19], parents=[("backlog", 19), ("backlog", 71), ("epic", "nope")])], None),
                  *(lambda w: (w[0], "row 5 names ITSELF as its parent" in w[1],
                               "row 6: `part of: backlog #61` names a row that does not exist" in w[1], w[2]))(
                      _world_run(_wh + "| 5 | **Kettle** boil it ⟦kind: task · part of: backlog #5⟧ | pot | S "
                                       "| (garden) | open |\n| 6 | **Teapot** warm it ⟦kind: story · part of: "
                                       "backlog #61⟧ | pot | M | (garden) | open |\n")))
         == (["row 19 names ITSELF as its parent", "row 19: `part of: backlog #71` names a row that does not exist"],
             1, True, True, ""))

    # explain wave 2 Task 8: the data file and its one loader. Behaviour 1 and 3 read the REAL file; 2 and 4-10 a
    # temporary path each, prepared by `make`. In this task the literals stay and nothing else reads the loader.
    def _loaded(make) -> tuple:
        """(outcome, message, the path) of `load_page_data` over a fresh temporary path `make(path)` prepares: the
        outcome is the raised class's name, or "PageData" with the message "" when it returns."""
        with tempfile.TemporaryDirectory() as td:
            where = pathlib.Path(td) / "backlog-page.json"
            make(where)
            try:
                got = load_page_data(where)
            except Exception as exc:                   # noqa: BLE001 - the class and message are the subject
                return type(exc).__name__, str(exc), str(where)
            return ("PageData" if isinstance(got, PageData) else type(got).__name__), "", str(where)

    def _doc_text(over: dict, drop: tuple) -> str:
        """A data file that loads, every key present and one entry each, with `over` merged in and `drop` removed."""
        doc = {"version": 1, "summaries": {"3": "s"},
               "groups": [{"title": "t", "framing": "f", "falsifier": "x", "members": [3]}],
               "answers": {"1": [["q", "a"]]}, "roots": {"r": {"label": "l", "detail": "d"}},
               "depends": {"3": ["survives", "r", "n"]}, "notes": {"GROUPS": ["a note"]}}
        doc.update(over)
        return json.dumps({k: v for k, v in doc.items() if k not in drop})

    def _scratch_path(text: str) -> pathlib.Path:
        """A file holding `text` under a temporary directory kept until the self-test process ends."""
        where = pathlib.Path(tempfile.mkdtemp(prefix="w2-t8-")) / "backlog-page.json"
        where.write_text(text, encoding="utf-8")
        return where

    def _as_written(d: PageData, doc: dict) -> tuple:
        """Each field of `d` against the same field of the parsed document `doc`, ORDER included (r1 CL-L3: dict `==`
        is blind to order, and the roots are iterated in file order): (summaries, groups, answers, roots, depends),
        True where equal. Until plan Task 10 the comparison was against the five literals; with the literals gone the
        file is the authority, so what is asserted is that the loader keeps the order the file was written in."""
        return (list(d.summaries.items()) == [(int(k), v) for k, v in doc["summaries"].items()],
                d.groups == [(g["title"], g["framing"], g["falsifier"], list(g["members"])) for g in doc["groups"]],
                list(d.answers.items()) == [(int(k), [tuple(p) for p in v]) for k, v in doc["answers"].items()],
                [(k, list(v.items())) for k, v in d.roots.items()]
                == [(k, list(v.items())) for k, v in doc["roots"].items()],
                list(d.depends.items()) == [(int(k), tuple(v)) for k, v in doc["depends"].items()])

    _doc_real = _from_real(lambda: json.loads(DATA.read_text(encoding="utf-8")))

    def _permuted(doc: dict) -> str:
        """The real file's text with these orders reversed: the `summaries` and `depends` keys, the `groups` list,
        each group's `members`, and answers row 1's three pairs. NOT permuted, because each has ONE entry and cannot
        move: the `answers` keys (one row) and the `roots` keys (one root); each root's two fields are rebuilt in
        `ROOT_FIELDS` order by the loader (r3 CL-L3: the old name claimed every order, and members were left)."""
        out = dict(doc)
        for key in ("summaries", "depends"):
            out[key] = dict(reversed(list(doc[key].items())))
        out["answers"] = {k: list(reversed(v)) for k, v in doc["answers"].items()}
        out["groups"] = [dict(g, members=list(reversed(g["members"]))) for g in reversed(doc["groups"])]
        return json.dumps(out)

    def _reversed_copy() -> PageData:
        return load_page_data(_scratch_path(_permuted(json.loads(DATA.read_text(encoding="utf-8")))))

    real_case("explain wave 2 Task 8 behaviour 1 (moved in plan Task 10, from the literals to the file): docs/backlog-page.json "
              "loads field by field in the ORDER it is written — the real file equal to its own text on all five; a copy "
              "with the summaries and depends keys, the groups list, each group's members and answers row 1's pairs "
              "reversed is unequal on those four fields, and its members differ even with the groups list put back; "
              "`roots` and the answers keys hold one entry and cannot move",
              lambda: (_as_written(load_page_data(DATA), _doc_real), _as_written(_reversed_copy(), _doc_real),
                       [g[3] for g in reversed(_reversed_copy().groups)] != [g["members"] for g in _doc_real["groups"]])
              == ((True, True, True, True, True), (False, False, False, True, False), True))
    case("explain wave 2 Task 8 behaviour 2: an absent file is an empty PageData, every field empty",
         lambda: (lambda d: (d == PageData(), d.summaries, d.groups, d.answers, d.roots, d.depends))(
             load_page_data(pathlib.Path(tempfile.gettempdir()) / "w2-t8-no-such-dir" / "backlog-page.json"))
         == (True, {}, [], {}, {}, {}))
    real_case("explain wave 2 Task 8 behaviour 3: the real file loads to the declared types — int row keys, tuples, a "
              "list of int members — and no field is empty",
              lambda: (lambda d: all(getattr(d, f) for f in ("summaries", "groups", "answers", "roots", "depends"))
                       and all(type(k) is int and type(v) is str for k, v in d.summaries.items())
                       and all(type(g) is tuple and len(g) == 4 and all(type(s) is str for s in g[:3])
                               and type(g[3]) is list and all(type(m) is int for m in g[3]) for g in d.groups)
                       and all(type(k) is int and type(v) is list and all(type(p) is tuple and len(p) == 2 for p in v)
                               for k, v in d.answers.items())
                       and all(type(v) is dict and sorted(v) == ["detail", "label"] for v in d.roots.values())
                       and all(type(k) is int and type(v) is tuple and len(v) == 3 for k, v in d.depends.items()))(
                  _from_real(lambda: load_page_data(DATA))))
    case("explain wave 2 Task 8 behaviour 4: a file that is not JSON raises PageDataError naming the file",
         lambda: (lambda o: (o[0], o[2] in o[1]))(_loaded(lambda p: p.write_text("{")))
         == ("PageDataError", True))
    case("explain wave 2 Task 8 behaviour 5: a top level that is not an object raises PageDataError",
         lambda: _loaded(lambda p: p.write_text("[]"))[0] == "PageDataError")
    case("explain wave 2 Task 8 behaviour 6: an unknown or a missing top-level key raises PageDataError naming the "
         "key — the plan's input, an extra key beside every real one, and one real key dropped (the control loads)",
         lambda: [(lambda o: (o[0], word in o[1]))(_loaded(lambda p, t=text: p.write_text(t))) for text, word in (
             ('{"version": 1, "sumaries": {}}', "sumaries"),
             (_doc_text({"extra": {}}, ()), "extra"),
             (_doc_text({}, ("notes",)), "notes"),
             (_doc_text({}, ()), ""))]
         == [("PageDataError", True), ("PageDataError", True), ("PageDataError", True), ("PageData", True)])
    case("explain wave 2 Task 8 behaviour 7: a row key that is not a decimal string raises PageDataError naming it",
         lambda: (lambda o: (o[0], "'1a'" in o[1], "summaries" in o[1]))(
             _loaded(lambda p: p.write_text(_doc_text({"summaries": {"1a": "x"}}, ()))))
         == ("PageDataError", True, True))
    case("explain wave 2 Task 8 behaviour 8: a wrong inner shape raises PageDataError each — a member \"3\", a "
         "`depends` value of length 2, a relation not in RELATIONS (the unchanged control loads)",
         lambda: [_loaded(lambda p, t=text: p.write_text(t))[0] for text in (
             _doc_text({"groups": [{"title": "t", "framing": "f", "falsifier": "x", "members": ["3"]}]}, ()),
             _doc_text({"depends": {"3": ["survives", "r"]}}, ()),
             _doc_text({"depends": {"3": ["outlives", "r", "n"]}}, ()),
             _doc_text({}, ()))]
         == ["PageDataError", "PageDataError", "PageDataError", "PageData"])
    case("explain wave 2 Task 8 behaviour 9: an unsupported version raises PageDataError naming the version",
         lambda: (lambda o: (o[0], "version" in o[1] and "2" in o[1].replace(o[2], "")))(
             _loaded(lambda p: p.write_text(_doc_text({"version": 2}, ()))))
         == ("PageDataError", True))
    case("explain wave 2 Task 8 behaviour 10: a directory at the path raises PageDataError — it is not \"absent\"",
         lambda: (lambda o: (o[0], o[2] in o[1]))(_loaded(lambda p: p.mkdir())) == ("PageDataError", True))
    # r1 fold (coordinator rulings R1-R4): duplicate keys, non-canonical row keys, an oversized key, deep nesting.
    _base = _doc_text({}, ())
    case("explain wave 2 Task 8 r1 R1: a duplicate JSON key raises PageDataError naming the file and the key — "
         "`version` 2 then 1 at the top level (it must NOT load as version 1), a row repeated inside `summaries` "
         "(the unchanged control loads)",
         lambda: [(lambda o: (o[0], o[2] in o[1], word in o[1]))(_loaded(lambda p, t=text: p.write_text(t)))
                  for text, word in (
                      (_base.replace('{"version": 1,', '{"version": 2, "version": 1,', 1), "'version'"),
                      (_base.replace('{"3": "s"}', '{"3": "s", "3": "t"}', 1), "'3'"),
                      (_base, ""))]
         == [("PageDataError", True, True), ("PageDataError", True, True), ("PageData", False, True)])
    case("explain wave 2 Task 8 r1 R2: a row key that is not canonical decimal raises PageDataError naming it — "
         "\"03\" in summaries, \"3\" and \"03\" together, \"007\" in answers, \"0\" in depends (rows start at "
         "1); the canonical \"3\" loads",
         lambda: [(lambda o: (o[0], word in o[1]))(_loaded(lambda p, t=text: p.write_text(t))) for text, word in (
             (_doc_text({"summaries": {"03": "x"}}, ()), "'03'"),
             (_doc_text({"summaries": {"3": "x", "03": "y"}}, ()), "'03'"),
             (_doc_text({"answers": {"007": [["q", "a"]]}}, ()), "'007'"),
             (_doc_text({"depends": {"0": ["survives", "r", "n"]}}, ()), "'0'"),
             (_doc_text({"summaries": {"3": "x"}}, ()), ""))]
         == [("PageDataError", True), ("PageDataError", True), ("PageDataError", True), ("PageDataError", True),
             ("PageData", True)])
    case("explain wave 2 Task 8 r1 R3: a 5,000-digit row key raises PageDataError naming the key, never a raw "
         "ValueError from int(); a 6-digit key loads and a 7-digit one is refused (the length bound)",
         lambda: [(lambda o: (o[0], word in o[1]))(_loaded(lambda p, t=text: p.write_text(t))) for text, word in (
             (_doc_text({"summaries": {"1" * 5000: "x"}}, ()), "'1111111111"),
             (_doc_text({"summaries": {"9" * 7: "x"}}, ()), "'9999999'"),
             (_doc_text({"summaries": {"9" * 6: "x"}}, ()), ""))]
         == [("PageDataError", True), ("PageDataError", True), ("PageData", True)])
    case("explain wave 2 Task 8 r1 R4: a deeply nested file raises PageDataError naming the file, never a "
         "RecursionError — 200,000 nested arrays as a summary (a shallow nesting is refused for its shape, too)",
         lambda: [(lambda o: (o[0], o[2] in o[1]))(_loaded(lambda p, t=text: p.write_text(t))) for text in (
             _base.replace('"s"', "[" * 200_000 + "]" * 200_000, 1),
             _base.replace('"s"', "[[[]]]", 1))]
         == [("PageDataError", True), ("PageDataError", True)])
    # r3 fold (coordinator rulings R1-R5): the recursion catch narrowed to the parse, one quoting helper, members held
    # to the row rule, non-UTF-8 strings refused.

    def _walk_recursing_forever() -> str:
        """The outcome of `load_page_data` over a valid file while the shape walk `_page_shape` is patched to recurse
        without end — a code bug in the walk, not deep input."""
        saved = globals()["_page_shape"]

        def forever(path, doc):
            return forever(path, doc)
        globals()["_page_shape"] = forever
        try:
            return _loaded(lambda p: p.write_text(_base))[0]
        finally:
            globals()["_page_shape"] = saved

    case("explain wave 2 Task 8 r3 R1: a RecursionError from a bug in the shape walk propagates as RecursionError, "
         "never relabelled PageDataError; deep INPUT is still a PageDataError (the catch covers the parse only)",
         lambda: (_walk_recursing_forever(),
                  _loaded(lambda p: p.write_text(_base.replace('"s"', "[" * 200_000 + "]" * 200_000, 1)))[0])
         == ("RecursionError", "PageDataError"))
    _long = "k" * 5000
    case("explain wave 2 Task 8 r3 R2: a 5,000-character key or value named in a refusal is cut to 24 characters "
         "and its length, at every raise site — a repeated key, an unknown top-level key, a `notes` name, a root's "
         "unknown field, a relation, a row key — each message under 300 characters",
         lambda: [(lambda o: (o[0], len(o[1].replace(o[2], "")) < 300, "(5000 characters)" in o[1]))(
                     _loaded(lambda p, t=text: p.write_text(t))) for text in (
             _base.replace('{"3": "s"}', '{"%s": "s", "%s": "t"}' % (_long, _long), 1),
             _doc_text({_long: {}}, ()),
             _doc_text({"notes": {_long: ["x"]}}, ()),
             _doc_text({"roots": {"r": {"label": "l", _long: "d"}}}, ()),
             _doc_text({"depends": {"3": [_long, "r", "n"]}}, ()),
             _doc_text({"summaries": {"1" * 5000: "x"}}, ()))]
         == [("PageDataError", True, True)] * 6)
    real_case("explain wave 2 Task 8 r3 R4: a group member obeys the row rule — 0, -1, 10**7, true and a repeated member "
              "are each refused naming the group and the member; 999999 loads, and the real file still loads as written",
              lambda: ([(lambda o: (o[0], "group 0" in o[1], f"member {word}" in o[1]))(_loaded(
                            lambda p, m=m: p.write_text(_doc_text(
                                {"groups": [{"title": "t", "framing": "f", "falsifier": "x", "members": [m]}]}, ()))))
                        for m, word in ((0, "0"), (-1, "-1"), (10**7, "10000000"), (True, "True"))]
                       + [(lambda o: (o[0], "group 0" in o[1], "member 3" in o[1]))(_loaded(lambda p: p.write_text(
                           _doc_text({"groups": [{"title": "t", "framing": "f", "falsifier": "x", "members": [3, 3]}]},
                                     ()))))]
                       + [_loaded(lambda p: p.write_text(_doc_text(
                           {"groups": [{"title": "t", "framing": "f", "falsifier": "x", "members": [999999]}]}, ())))[0]],
                       _as_written(load_page_data(DATA), _doc_real))
              == ([("PageDataError", True, True)] * 5 + ["PageData"], (True, True, True, True, True)))
    case("explain wave 2 Task 8 r3 R5: a string that does not encode as UTF-8 (a lone surrogate) is refused naming "
         "the field — in a summary, in a `notes` line, and as a root's key; non-ASCII text and a surrogate PAIR load",
         lambda: [(lambda o: (o[0], word in o[1]))(_loaded(lambda p, t=text: p.write_text(t))) for text, word in (
             (_doc_text({"summaries": {"3": "\ud800"}}, ()), "summaries"),
             (_doc_text({"notes": {"GROUPS": ["ok", "x\udfff"]}}, ()), "notes"),
             (_doc_text({"roots": {"\ud800": {"label": "l", "detail": "d"}}}, ()), "\\ud800"),
             (_doc_text({"summaries": {"3": "café \U0001F600"}}, ()), ""))]
         == [("PageDataError", True), ("PageDataError", True), ("PageDataError", True), ("PageData", True)])

    # ─── explain wave 2 Task 10 (cut F): the literals leave the script; `main` reads the data file ONCE ─────────────
    # Each run is `main` in-process, as `_main_end_to_end` runs it, with `DATA` pointed at a scratch path: the real
    # backlog, HOME redirected (the no-tray arm), and `attach_history` stubbed (it reads git, and git is not the
    # subject). `write` makes the data file, or leaves the path absent when it is None.
    _t10_cache: dict[str, tuple[int, str, str, str | None]] = {}

    def _main_with_data(key: str, write, own_backlog: bool = False) -> tuple[int, str, str, str | None]:
        """`own_backlog`: `BACKLOG` is `SAMPLE`, written here, so the run reaches the data file in a repository with no
        backlog of its own (explain wave 2 Task 13 r1 CL M-1: without it `main` refused on the missing backlog first,
        and a case asserting rc 2 and one line passed on THAT refusal). The real-content cases leave it False."""
        if key in _t10_cache:
            return _t10_cache[key]
        with tempfile.TemporaryDirectory() as tmp:
            data, out = pathlib.Path(tmp) / "backlog-page.json", pathlib.Path(tmp) / "page.html"
            if write is not None:
                write(data)
            saved = {k: globals()[k] for k in ("DATA", "BACKLOG", "attach_history", "_seed_retry")}
            saved_argv, saved_home = sys.argv, os.environ.get("HOME")
            saved_serve = os.environ.get("EXPLAINER_SERVE_ROOT")
            saved_repo, saved_rows = page_markup.REPO, page_markup.ROWS
            buf, err = io.StringIO(), io.StringIO()
            try:
                globals()["DATA"] = data
                if own_backlog:
                    (pathlib.Path(tmp) / "backlog.md").write_text(SAMPLE, encoding="utf-8")
                    globals()["BACKLOG"] = pathlib.Path(tmp) / "backlog.md"
                globals()["attach_history"] = lambda rows, text: None
                globals()["_seed_retry"] = lambda rc, output: ([], "")   # the no-tray arm, one compose: see `_main_end_to_end`
                sys.argv = ["gen-backlog-page.py", "--out", str(out)]
                os.environ["HOME"] = tmp
                os.environ.pop("EXPLAINER_SERVE_ROOT", None)   # r3 LOW-2: see `_main_end_to_end`
                with contextlib.redirect_stdout(buf), contextlib.redirect_stderr(err):
                    rc = main()
            finally:
                globals().update(saved)
                sys.argv = saved_argv
                page_markup.use_repo(saved_repo)
                page_markup.use_rows(saved_rows)
                if saved_home is None:
                    os.environ.pop("HOME", None)
                else:
                    os.environ["HOME"] = saved_home
                if saved_serve is None:
                    os.environ.pop("EXPLAINER_SERVE_ROOT", None)
                else:
                    os.environ["EXPLAINER_SERVE_ROOT"] = saved_serve
            _t10_cache[key] = (rc, buf.getvalue(), err.getvalue(), out.read_text() if out.exists() else None)
        return _t10_cache[key]

    def _real_text() -> str:
        """This repository's data file's text; with no data file, the stand-in's refusal naming it (r1 CL-M1)."""
        if isinstance(_real, _NoRealData):
            _real._refuse()
        return DATA.read_text(encoding="utf-8")

    def _open_num() -> int:
        """An open row of the real backlog: behaviour 3 is about a world with NO data file, so it names no row the
        data file chose (it named `_dep`, a `depends` key, and failed with the file gone for that reason alone)."""
        return next(r["num"] for r in _real_parse() if not r["closed"])

    def _grp_titles(page: str) -> list[str]:
        return re.findall(r'<section class="grp"><div class="grphead"><span class="gn">\d+</span><h3>(.*?)</h3>', page)

    real_case("explain wave 2 Task 10 behaviour 3: no data file — main exits 0 and writes a page with the backlog's rows, "
              "no group but the index of open rows, and no dependency section (no order heading, no map, no root note)",
              lambda: (lambda o: (o[0], o[3] is not None and f'id="i{_open_num()}"' in o[3],
                                  o[3] is not None and _grp_titles(o[3]) == [INDEX_TITLE],
                                  o[3] is not None and 'id="order"' not in o[3] and 'class="depmap"' not in o[3]
                                  and 'class="rootref"' not in o[3] and 'class="dep d-' not in o[3]))(
                  _main_with_data("absent", None))
              == (0, True, True, True))
    real_case("explain wave 2 Task 10 behaviour 3, the control: this repository's data file through the same run — its "
              "groups and its order section are on the page, so behaviour 3's absences are the file's, not the harness's",
              lambda: (lambda o: (o[0], len(_grp_titles(o[3] or "")), 'id="order"' in (o[3] or "")))(
                  _main_with_data("real", lambda p: p.write_text(_real_text(), encoding="utf-8")))
              == (0, len(load_page_data(DATA).groups) + 1, True))
    real_case("explain wave 2 Task 10 behaviour 4: a bad data file (a key repeated) through main is ONE refusal line naming "
              "the file, rc 2, and no page written",
              lambda: (lambda o: (o[0], len(o[2].strip().splitlines()), "backlog-page.json" in o[2], o[3]))(
                  _main_with_data("bad", lambda p: p.write_text(_real_text().replace(
                      '"version": 1', '"version": 1, "version": 1', 1))))
              == (2, 1, True, None))
    case("explain wave 2 Task 10 behaviour 4, a second defect: a file that is not JSON is the same one line naming the "
         "file and rc 2",
         lambda: (lambda o: (o[0], len(o[2].strip().splitlines()), "backlog-page.json" in o[2], o[3]))(
             _main_with_data("notjson", lambda p: p.write_text("{"), own_backlog=True))
         == (2, 1, True, None))
    # ...and the backlog the case above runs on is OBSERVED to be its own: in this repository the real backlog would
    # reach the same refusal, so without this the harness could read it again and nothing here would go red.
    case("explain wave 2 Task 13 r1 CL-M1: `_main_with_data(own_backlog=True)` builds from SAMPLE, not this "
         "repository's backlog — with no data file its page's cards are exactly SAMPLE's rows",
         lambda: (lambda o: (o[0], sorted(int(n) for n in re.findall(r'<article class="item"[^>]* id="i(\d+)">',
                                                                    o[3] or ""))))(
             _main_with_data("own-absent", None, own_backlog=True))
         == (0, sorted(r["num"] for r in parse(SAMPLE.splitlines()))))

    def _absent_notes(o: tuple[int, str, str, str | None]) -> list[str]:
        return [ln for ln in o[1].splitlines() if "backlog-page.json" in ln]

    real_case("explain wave 2 Task 10 r1 CL-M2: with no data file main still exits 0 and says so in ONE stdout line naming "
              "the file and that the page was built without its groups and dependencies; with this repository's file, no "
              "such line",
              lambda: ((lambda o: (o[0], len(_absent_notes(o)),
                                   all("built without its groups and dependencies" in ln for ln in _absent_notes(o))))(
                  _main_with_data("absent", None)), _absent_notes(_main_with_data("real", lambda p: p.write_text(
                      _real_text(), encoding="utf-8"))))
              == ((0, 1, True), []))
    real_case("explain wave 2 Task 10 r1 CL-M2: a dangling symlink at the data file's path is refused as a directory is — "
              "ONE refusal line naming the file, rc 2, and no page written; it is not an absent file",
              lambda: (lambda o: (o[0], len(o[2].strip().splitlines()), "backlog-page.json" in o[2], o[3],
                                  _absent_notes(o)))(
                  _main_with_data("dangling", lambda p: p.symlink_to(p.parent / "w2-t10-nowhere.json")))
              == (2, 1, True, None, []))

    def _import_alone() -> tuple[int, str]:
        # A tree holding ONLY this script and the modules it imports — no docs/, so no data file and no backlog.
        with tempfile.TemporaryDirectory() as tmp:
            sd = pathlib.Path(tmp) / "scripts"
            sd.mkdir()
            for f in pathlib.Path(__file__).resolve().parent.glob("*.py"):
                (sd / f.name).write_bytes(f.read_bytes())
            probe = ("import importlib.util, sys; s = importlib.util.spec_from_file_location('g', sys.argv[1]); "
                     "m = importlib.util.module_from_spec(s); s.loader.exec_module(m); "
                     "print(m.DATA.exists(), callable(m.build))")
            p = subprocess.run([sys.executable, "-c", probe, str(sd / pathlib.Path(__file__).name)],
                               capture_output=True, text=True, cwd=tmp)
            return p.returncode, (p.stdout.strip() or p.stderr.strip()[-300:])

    case("explain wave 2 Task 10 behaviour 5: importing the module in a tree with no docs/ succeeds — "
         "two other checkers import it for rules of their own",
         lambda: _import_alone() == (0, "False True"))
    case("explain wave 2 Task 10 behaviour 6: the five data literals are gone from the generator's text — no "
         "SUMMARIES, GROUPS, ANSWERS, ROOTS or DEPENDS assignment; RELATIONS (vocabulary) and INDEX_TITLE stay",
         lambda: (lambda src: ([n for n in ("SUMMARIES", "GROUPS", "ANSWERS", "ROOTS", "DEPENDS")
                                if re.search(rf"^{n}\s*(:[^=\n]*)?=", src, re.M)],
                               bool(re.search(r"^RELATIONS\s*(:[^=\n]*)?=", src, re.M)),
                               bool(re.search(r"^INDEX_TITLE\s*(:[^=\n]*)?=", src, re.M))))(
             pathlib.Path(__file__).read_text(encoding="utf-8"))
         == ([], True, True))
    case("explain wave 2 Task 10: build takes the page content as `data`, and main loads DATA exactly once",
         lambda: ("data" in inspect.signature(build).parameters,
                  inspect.getsource(main).count("load_page_data(DATA)"))
         == (True, 1))

    def _handed(d: PageData) -> tuple[bool, ...]:
        # One drifted row set (a group member closed) through every helper that used to read a literal, with `d`.
        rows_ = _drifted_rows([])
        by_ = {r["num"]: r for r in rows_}
        buf_ = io.StringIO()
        with contextlib.redirect_stdout(buf_):
            report_run(rows_, [], d)
        return (dep_rank(_dep, d) > 0, bool(dependency_svg(by_, d)), "-->" in dependency_mermaid(by_, d),
                'class="depbox' in card(by_[_dep], d), bool(drift_notes_for(rows_, [], data=d)),
                "⚠" in buf_.getvalue())

    real_case("explain wave 2 Task 10: every helper reads the content it is HANDED — with an empty PageData the "
              "dependency rank is 0, the map and its mermaid hold no edge, a card has no dependency box, and no drift note "
              "is made or printed; with this repository's data each is there",
              lambda: (_handed(_real), _handed(PageData())) == ((True,) * 6, (False,) * 6))

    # ─── explain wave 2 Task 11 (cut G): the page goes under the ONE page root, `brief-compose.py` → `served_root` ────
    # Each run is the generator as a CHILD in a fresh world (Task 7's files plus `brief-compose.py`, whose `served_root`
    # is the rule), cwd the world, HOME `<world>/home`, and `EXPLAINER_SERVE_ROOT` set to `<world>/<serve>` — or unset
    # when `serve` is None. `prep` lays out what the trigger needs. `made` lists every path the run left that was not
    # there before it (`__pycache__` aside), relative to the world — so "nothing written" and "nothing created" are
    # read off the disk, never off the child's word. Every path the child prints is rewritten `<w>/…`.
    def _root_run(serve: str | None, argv: tuple = (), prep=None, backlog: str | None = None) -> dict:
        import shutil as _sh
        here = pathlib.Path(__file__).resolve().parent
        with tempfile.TemporaryDirectory() as _td:
            root = pathlib.Path(os.path.realpath(_td))
            (root / "scripts").mkdir()
            (root / "docs").mkdir()
            (root / "home").mkdir()
            for name in (pathlib.Path(__file__).name, "page_chrome.py", "page_markup.py", "ask_answerer.py",
                         "backlog_vocab.py", "check-docs.py", "brief-compose.py"):
                _sh.copy2(here / name, root / "scripts" / name)
            (root / "docs" / "backlog.md").write_text(
                backlog if backlog is not None
                else _wh + "| 3 | **Lantern** fit a wick ⟦kind: task⟧ | wick | S | (garden) | open |\n",
                encoding="utf-8")
            if prep is not None:
                prep(root)
            before = set(root.rglob("*"))
            env = {k: v for k, v in os.environ.items() if k != "EXPLAINER_SERVE_ROOT"}
            env["HOME"] = str(root / "home")
            if serve is not None:
                env["EXPLAINER_SERVE_ROOT"] = str(root / serve)
            r = subprocess.run([sys.executable, str(root / "scripts" / pathlib.Path(__file__).name),
                                *[a.replace("<w>", str(root)) for a in argv]],
                               capture_output=True, text=True, cwd=root, env=env, timeout=120)
            made = sorted(str(q.relative_to(root)) for q in set(root.rglob("*")) - before
                          if "__pycache__" not in q.parts)
            wrote = _wrote_path(r.stdout)
            page = None if wrote is None else pathlib.Path(wrote)
            return {"rc": r.returncode, "out": r.stdout.replace(str(root), "<w>"),
                    "err": r.stderr.replace(str(root), "<w>"), "made": made,
                    "wrote": None if wrote is None else wrote.replace(str(root), "<w>"),
                    # explain wave 2 Task 12: the page the run wrote, read before the world is removed.
                    "page": page.read_text(encoding="utf-8") if page is not None and page.is_file() else None}

    def _compose_refusal(serve: str) -> str:
        """What `brief-compose.py` itself prints for EXPLAINER_SERVE_ROOT=`<w>/<serve>` (missing) in an empty world:
        the refusal the generator must give unchanged (behaviour 4 — one rule, so one message)."""
        with tempfile.TemporaryDirectory() as _td:
            root = pathlib.Path(os.path.realpath(_td))
            r = subprocess.run([sys.executable, str(pathlib.Path(__file__).resolve().with_name("brief-compose.py")),
                                "--content", str(root / "x.html"), "--slug", "x"], capture_output=True, text=True,
                               cwd=root, env={**os.environ, "HOME": str(root), "EXPLAINER_SERVE_ROOT": str(root / serve)},
                               timeout=120)
            return r.stderr.replace(str(root), "<w>").strip()

    def _file_at(rel: str):
        return lambda root: (root / rel).write_text("not a directory\n")

    def _dir_at(rel: str):
        return lambda root: (root / rel).mkdir(parents=True)

    _HOME_PAGE = "home/explainers/backlog-table.html"
    case("explain wave 2 Task 11 behaviour 1: EXPLAINER_SERVE_ROOT set — the page is written under it and nothing "
         "under <HOME>/explainers",
         lambda: (lambda w: (w["rc"], w["wrote"], w["made"]))(_root_run("pages", prep=_dir_at("pages")))
         == (0, "<w>/pages/backlog-table.html", ["pages/backlog-table.html"]))
    case("explain wave 2 Task 11 behaviour 2: EXPLAINER_SERVE_ROOT unset — the page goes where it always did, "
         "<HOME>/explainers/backlog-table.html, in a staged HOME; default_out says the same in-process",
         lambda: ((lambda w: (w["rc"], w["wrote"], w["made"]))(_root_run(None)),
                  default_out({}) == pathlib.Path.home() / "explainers" / "backlog-table.html")
         == ((0, "<w>/" + _HOME_PAGE, ["home/explainers", _HOME_PAGE]), True))
    case("explain wave 2 Task 11: default_out reads the variable it is HANDED — a set EXPLAINER_SERVE_ROOT naming a "
         "directory is the page's directory",
         lambda: (lambda d: default_out({"EXPLAINER_SERVE_ROOT": d}) == pathlib.Path(d) / "backlog-table.html")(
             tempfile.mkdtemp(prefix="w2-t11-root-")))
    case("explain wave 2 Task 11 behaviour 3: EXPLAINER_SERVE_ROOT names a FILE — served_root's refusal is the one "
         "stderr line, rc 2, nothing written anywhere",
         lambda: (lambda w: (w["rc"], len(w["err"].strip().splitlines()),
                             "EXPLAINER_SERVE_ROOT names a file, not a directory: <w>/afile" in w["err"], w["made"]))(
             _root_run("afile", prep=_file_at("afile")))
         == (2, 1, True, []))
    case("explain wave 2 Task 11 behaviour 4: EXPLAINER_SERVE_ROOT names a missing directory that is not the "
         "project's own — the very refusal brief-compose.py gives, rc 2, nothing created",
         lambda: (lambda w, said: (w["rc"], w["err"].strip() == said, "names no directory" in said, w["made"]))(
             _root_run("other-pages"), _compose_refusal("other-pages"))
         == (2, True, True, []))
    case("explain wave 2 Task 11 behaviour 4b: EXPLAINER_SERVE_ROOT names the project's own docs/explainers, not yet "
         "made — served_root's exception; the generator makes it after the page has built and writes there, rc 0; a "
         "build the generator refuses makes nothing",
         lambda: ((lambda w: (w["rc"], w["wrote"], w["made"]))(_root_run("docs/explainers")),
                  (lambda w: (w["rc"], w["made"]))(_root_run(
                      "docs/explainers", backlog=_wh + "| 5 | **Kettle** boil it ⟦kind: task · part of: backlog #5⟧ "
                                                       "| pot | S | (garden) | open |\n")))
         == ((0, "<w>/docs/explainers/backlog-table.html",
              ["docs/explainers", "docs/explainers/backlog-table.html"]), (1, [])))
    case("explain wave 2 Task 11 behaviour 5: an explicit --out wins over EXPLAINER_SERVE_ROOT and over HOME",
         lambda: (lambda w: (w["rc"], w["made"]))(_root_run("pages", ("--out", "<w>/elsewhere/p.html"),
                                                           prep=_dir_at("pages")))
         == (0, ["elsewhere", "elsewhere/p.html"]))
    case("backlog #1085: a ~ that no shell expanded is the home folder in --out: the page is written there, the run "
         "names it there, and no folder named ~ is made where the command ran",
         lambda: (lambda w: (w["rc"], w["wrote"], w["made"]))(_root_run(None, ("--out=~/y.html",)))
         == (0, "<w>/home/y.html", ["home/y.html"]))  # not-a-home-escape: a path in the case's own temporary folder
    case("explain wave 2 Task 11 behaviour 6, the generator's half: --print-out prints the path a run with no --out "
         "writes — under EXPLAINER_SERVE_ROOT when set, under <HOME>/explainers when not — and writes nothing",
         lambda: [(lambda p: (p["rc"], p["out"].strip(), p["made"]))(_root_run(s, ("--print-out",), prep=m))
                  for s, m in (("pages", _dir_at("pages")), (None, None))]
         == [(0, _root_run("pages", prep=_dir_at("pages"))["wrote"], []), (0, "<w>/" + _HOME_PAGE, [])])
    case("explain wave 2 Task 11 behaviour 6: --print-out over a refused root is the refusal and rc 2 — the hook that "
         "asks is told, never handed a path",
         lambda: (lambda w: (w["rc"], w["out"], "names a file, not a directory" in w["err"], w["made"]))(
             _root_run("afile", ("--print-out",), prep=_file_at("afile")))
         == (2, "", True, []))

    def _import_with(serve_rel: str) -> tuple[int, str]:
        """Import the module (no `main`) with EXPLAINER_SERVE_ROOT naming `<tmp>/<serve_rel>`, a FILE."""
        with tempfile.TemporaryDirectory() as tmp:
            (pathlib.Path(tmp) / serve_rel).write_text("x")
            probe = ("import importlib.util, sys; s = importlib.util.spec_from_file_location('g', sys.argv[1]); "
                     "m = importlib.util.module_from_spec(s); s.loader.exec_module(m); "
                     "print(hasattr(m, 'DEFAULT_OUT'), callable(getattr(m, 'default_out', None)))")
            p = subprocess.run([sys.executable, "-c", probe, str(pathlib.Path(__file__).resolve())],
                               capture_output=True, text=True, cwd=tmp,
                               env={**os.environ, "EXPLAINER_SERVE_ROOT": str(pathlib.Path(tmp) / serve_rel)})
            return p.returncode, (p.stdout.strip() or p.stderr.strip()[-300:])

    case("explain wave 2 Task 11 behaviour 7: importing the module with EXPLAINER_SERVE_ROOT naming a file raises "
         "nothing — the root is read when main runs; DEFAULT_OUT is gone, default_out is there",
         lambda: _import_with("a-file") == (0, "False True"))

    # ─── explain wave 2 Task 12 (cut H): a named refusal, a shipped template, and the tray on a first page ─────────────
    # The same child-in-a-fresh-world runs as Task 11 (`_root_run`); `prep` stages what each trigger needs, copied from
    # THIS tree: the shipped template beside the script, and the explain skill's seed page.
    _src_root = pathlib.Path(__file__).resolve().parent.parent
    _tpl_rel = "scripts/" + pathlib.Path(__file__).with_name("backlog-template.md").name
    _seed_rel = ".agents/skills/explain-topic/seed-page.html"

    def _staged(*rels: str):
        def prep(root):
            for rel in rels:
                (root / rel).parent.mkdir(parents=True, exist_ok=True)
                (root / rel).write_bytes((_src_root / rel).read_bytes())
        return prep

    def _then(*preps):
        return lambda root: [p(root) for p in preps]

    def _no_backlog(root):
        (root / "docs" / "backlog.md").unlink()

    def _dir_backlog(root):
        (root / "docs" / "backlog.md").unlink()
        (root / "docs" / "backlog.md").mkdir()

    def _refused(w: dict) -> tuple:
        """(rc, how many output lines name BOTH the world's backlog path and its template path, a Traceback anywhere,
        what the run left on disk)."""
        lines = (w["out"] + "\n" + w["err"]).splitlines()
        both = [ln for ln in lines if "<w>/docs/backlog.md" in ln and "<w>/" + _tpl_rel in ln]
        return w["rc"], len(both), "Traceback" in w["out"] + w["err"], w["made"]

    _tray_ids = ('id="qbox"', 'id="sendbtn"', 'id="sentnote"')

    def _tray(w: dict) -> tuple[bool, ...]:
        return tuple(w["page"] is not None and t in w["page"] for t in _tray_ids)

    case("explain wave 2 Task 12 behaviour 1: no docs/backlog.md — rc 2, ONE line naming the missing path and the "
         "shipped template, no Traceback, nothing written",
         lambda: _refused(_root_run(None, prep=_then(_no_backlog, _staged(_tpl_rel)))) == (2, 1, False, []))
    case("explain wave 2 Task 12 behaviour 2: a DIRECTORY at docs/backlog.md — the same refusal",
         lambda: _refused(_root_run("pages", prep=_then(_dir_at("pages"), _dir_backlog, _staged(_tpl_rel))))
         == (2, 1, False, []))
    case("explain wave 2 Task 12 behaviour 3: an EMPTY docs/backlog.md — the same refusal, naming the template",
         lambda: _refused(_root_run(None, prep=_staged(_tpl_rel), backlog="")) == (2, 1, False, []))
    case("explain wave 2 Task 12 behaviour 4: prose only, no table — the same refusal",
         lambda: _refused(_root_run("pages", prep=_then(_dir_at("pages"), _staged(_tpl_rel)),
                                    backlog="# Backlog\n\nNothing is filed here yet.\n")) == (2, 1, False, []))
    case("explain wave 2 Task 12 behaviour 5: a header and its separator, no rows — rc 0, and a page that says it "
         "parsed 0 rows",
         lambda: (lambda w: (w["rc"], "(0 rows, 0 open" in w["out"],
                             w["page"] is not None and "<b>Rows parsed</b> 0 " in w["page"]))(
             _root_run(None, prep=_staged(_tpl_rel), backlog=_wh))
         == (0, True, True))
    case("explain wave 2 Task 12 behaviour 6: a world whose backlog is a copy of the shipped template builds clean — "
         "rc 0, a page written, and no ⚠ line on either stream",
         lambda: (lambda w: (w["rc"], w["wrote"] is not None, "⚠" in w["out"], "⚠" in w["err"]))(
             _root_run(None, prep=_then(_staged(_tpl_rel, _seed_rel),
                                        lambda root: (root / "docs" / "backlog.md").write_bytes(
                                            (root / _tpl_rel).read_bytes()))))
         == (0, True, False, False))

    def _template_titles() -> tuple[int, list[str]]:
        """(the template's row count, the titles of its rows that this repository's docs/backlog.md holds)."""
        rows_ = parse(TEMPLATE.read_text(encoding="utf-8").splitlines())
        ours = BACKLOG.read_text(encoding="utf-8")
        return len(rows_), [r["title"] for r in rows_ if r["title"] in ours]

    real_case("explain wave 2 Task 12 behaviour 7: the template is new text, not this repository's — it has rows, and no "
              "row title of it appears in this repository's docs/backlog.md",
              lambda: (lambda n, hits: (n > 0, hits))(*_template_titles()) == (True, []))
    case("explain wave 2 Task 12 behaviour 8: a first page in a fresh world, no explainer directory — the generator "
         "re-runs the composer once with the seed page, and the page holds the tray (#qbox, #sendbtn, #sentnote)",
         lambda: (lambda w: (w["rc"], "Ask tray lifted" in w["out"], _tray(w)))(
             _root_run(None, prep=_staged(_tpl_rel, _seed_rel)))
         == (0, True, (True, True, True)))
    case("explain wave 2 Task 12 behaviour 9: the seed page is absent — the page is written trayless AND the run says "
         "so, rc 0",
         lambda: (lambda w: (w["rc"], w["wrote"], "WITHOUT the Ask tray" in w["out"], _tray(w)))(
             _root_run("pages", prep=_then(_dir_at("pages"), _staged(_tpl_rel))))
         == (0, "<w>/pages/backlog-table.html", True, (False, False, False)))

    # A stand-in composer that refuses every call, saying which call it is and the `--source` it was handed, in the
    # words of the real composer's remedy — so the generator's retry is the one under test, and a third call shows.
    _STAND_IN = ("import pathlib, sys\n"
                 "SEED_PAGE = '.agents/skills/explain-topic/seed-page.html'\n"
                 "SEED_REMEDY = f'--source {SEED_PAGE}'\n"
                 "def seed_retry(rc, output, repo):\n"
                 "    seed = repo / SEED_PAGE\n"
                 "    return (['--source', str(seed)], '') if rc and SEED_REMEDY in output and seed.is_file() else ([], '')\n"
                 "if __name__ == '__main__':\n"
                 "    log = pathlib.Path(__file__).resolve().parent.parent / 'composer.log'\n"
                 "    with log.open('a') as f:\n"
                 "        f.write(' '.join(sys.argv[1:]) + '\\n')\n"
                 "    n = len(log.read_text().splitlines())\n"
                 "    a = sys.argv[1:]\n"
                 "    src = a[a.index('--source') + 1] if '--source' in a else 'none'\n"
                 "    print(f'stand-in composer call {n}, source {src}. For a first page, re-run with\\n  '\n"
                 "          + SEED_REMEDY, file=sys.stderr)\n"
                 "    sys.exit(1)\n")

    def _stand_in(root):
        (root / "scripts" / "brief-compose.py").write_text(_STAND_IN, encoding="utf-8")

    case("explain wave 2 Task 12 behaviour 10: the seed run itself fails — a stand-in composer refusing twice; the "
         "page is written trayless, the composer's own message is shown, it was called exactly twice, rc 0",
         lambda: (lambda w: (w["rc"], w["wrote"], _tray(w),
                             "stand-in composer call 2, source <w>/" + _seed_rel in w["out"],
                             "stand-in composer call 3" in w["out"] + w["err"], "composer.log" in w["made"]))(
             _root_run(None, ("--out", "<w>/p.html"), prep=_then(_staged(_tpl_rel, _seed_rel), _stand_in)))
         == (0, "<w>/p.html", (False, False, False), True, False, True))
    case("explain wave 2 Task 12 behaviour 11: the template file itself is missing — the refusal still names the "
         "expected template path, rc 2, no Traceback",
         lambda: _refused(_root_run(None, prep=_no_backlog)) == (2, 1, False, []))
    # ─── Task 12 r1 (CX-M1 = CL-L1): a backlog that is there but cannot be read as text is a NAMED refusal ────────────
    # Each refusal is ONE line naming the world's backlog path and what is wrong with it; no Traceback; nothing made.
    def _named(w: dict, what: str) -> tuple:
        lines = (w["out"] + "\n" + w["err"]).splitlines()
        named = [ln for ln in lines if ln.startswith("REFUSED: <w>/docs/backlog.md ") and what in ln]
        return w["rc"], len(named), "Traceback" in w["out"] + w["err"], w["made"]

    def _bytes_backlog(raw: bytes):
        return lambda root: (root / "docs" / "backlog.md").write_bytes(raw)

    _bad_row = (_wh + "| 3 | **Lantern** fit a wick ⟦kind: task⟧ | wick | S | (garden) | open |\n").encode()
    _bad_row = _bad_row.replace(b"fit a wick", b"fit a \xff wick")
    case("explain wave 2 Task 12 r1 CX-M1: a docs/backlog.md that cannot be read (mode 000) — rc 2, ONE REFUSED line "
         "naming the path and that it cannot be read, no Traceback, nothing written",
         lambda: _named(_root_run(None, ("--out", "<w>/p.html"),
                                  prep=lambda root: (root / "docs" / "backlog.md").chmod(0)), "cannot be read")
         == (2, 1, False, []))
    case("explain wave 2 Task 12 r1 CX-M1: a non-UTF-8 byte inside a row, header fine — rc 2, ONE REFUSED line "
         "naming the path and that it is not UTF-8, no Traceback, nothing written",
         lambda: _named(_root_run(None, ("--out", "<w>/p.html"), prep=_bytes_backlog(_bad_row)), "is not UTF-8")
         == (2, 1, False, []))
    case("explain wave 2 Task 12 r1 CX-M1: non-UTF-8 bytes on the header line, before `| # |` — the refusal says not "
         "UTF-8, never 'holds no item table' about a file that has one",
         lambda: (lambda w: (_named(w, "is not UTF-8"), "holds no item table" in w["err"]))(
             _root_run(None, ("--out", "<w>/p.html"),
                       prep=_bytes_backlog(_wh.encode().replace(b"| # |", b"\xff\xfe| # |", 1))))
         == ((2, 1, False, []), False))

    # ─── Task 12 r1 (CL-M1): a composer that will not LOAD in-process never kills the generator ───────────────────────
    # The seed retry asks `seed_retry` of the composer, loaded in this process. A composer that raises
    # at import, or lacks that function, must leave the page trayless with the warning, rc 0 — never a top-level Traceback.
    def _composer(src: str):
        return lambda root: (root / "scripts" / "brief-compose.py").write_text(src, encoding="utf-8")

    def _trayless(w: dict) -> tuple:
        return (w["rc"], w["wrote"], "WITHOUT the Ask tray" in w["out"], _tray(w),
                bool(re.search(r"^Traceback", w["out"] + "\n" + w["err"], re.M)))

    case("explain wave 2 Task 12 r1 CL-M1: a composer that raises at IMPORT — the page is written trayless with the "
         "warning, rc 0, no top-level Traceback",
         lambda: _trayless(_root_run(None, ("--out", "<w>/p.html"),
                                     prep=_composer("raise RuntimeError('composer broken at import')\n")))
         == (0, "<w>/p.html", True, (False, False, False), False))
    case("explain wave 2 Task 12 r1 CL-M1: a composer that refuses and has NO SEED_REMEDY/SEED_PAGE — the page is "
         "written trayless with the warning, rc 0, no top-level Traceback",
         lambda: _trayless(_root_run(None, ("--out", "<w>/p.html"),
                                     prep=_composer("import sys\nif __name__ == '__main__':\n"
                                                    "    print('no tray here', file=sys.stderr)\n"
                                                    "    sys.exit(1)\n")))
         == (0, "<w>/p.html", True, (False, False, False), False))

    # A stand-in composer that answers as the real one does (copied beside it), logs each call, and fails for a reason
    # that is not the missing tray source.
    def _other_fault(root):
        (root / "scripts/brief-compose.py").rename(root / "scripts/composer-real.py")
        (root / "scripts/brief-compose.py").write_text(
            "import importlib.util, pathlib, sys\n"
            "here = pathlib.Path(__file__).resolve().parent\n"
            "spec = importlib.util.spec_from_file_location('composer_real', here / 'composer-real.py')\n"
            "real = importlib.util.module_from_spec(spec)\n"
            "spec.loader.exec_module(real)\n"
            "served_root, has_tray = real.served_root, real.has_tray\n"
            "seed_retry = getattr(real, 'seed_retry', None)\n"
            "SEED_PAGE, SEED_REMEDY = real.SEED_PAGE, real.SEED_REMEDY\n"
            "if __name__ == '__main__':\n"
            "    print('the composer has another fault', file=sys.stderr)\n"
            "    with (here.parent / 'calls').open('a') as f:\n"
            "        f.write('called\\n')\n"
            "    print('calls so far:', (here.parent / 'calls').read_text().count('called'), file=sys.stderr)\n"
            "    sys.exit(1)\n", encoding="utf-8")

    case("explain wave 3 cut K: a composer that fails without naming the seed remedy is run once, though the seed page "
         "is there, and the page is written without its tray, rc 0",
         lambda: (lambda w: (_trayless(w), "calls so far: 1" in w["out"], "calls so far: 2" in w["out"]))(
             _root_run(None, ("--out", "<w>/p.html"), prep=_then(_staged(_tpl_rel, _seed_rel), _other_fault)))
         == ((0, "<w>/p.html", True, (False, False, False), False), True, False))

    # The three trees `_seed_retry` must survive. The note is read from what the run printed.
    def _retry_note(prep) -> tuple:
        w = _root_run(None, ("--out", "<w>/p.html"), prep=prep)
        return _trayless(w), re.findall(r"^   \((no first-page retry: .*)\)$", w["out"], re.M)

    case("explain wave 3 cut K: the backlog page with no composer, one that raises on import, and one without "
         "seed_retry: each is written without its tray, rc 0, and the last two name the exception",
         lambda: [(lambda t, note: (t[0], t[2], t[4], [("would not load, or lacks seed_retry" in n, n.count("("), kind in n)
                                                       for n in note]))(*_retry_note(prep))
                  for prep, kind in ((lambda root: (root / "scripts/brief-compose.py").unlink(), "-"),
                                     (_composer("raise RuntimeError('broken at import')\n"),
                                      "(RuntimeError: broken at import)"),
                                     (_composer("import sys\nif __name__ == '__main__':\n    sys.exit(1)\n"),
                                      "(AttributeError: "))]
         == [(0, True, False, []), (0, True, False, [(True, 1, True)]), (0, True, False, [(True, 1, True)])])

    case("explain wave 2 Task 12: TEMPLATE is the file beside this script and REFUSED_NO_BACKLOG is 2",
         lambda: (TEMPLATE == pathlib.Path(__file__).with_name("backlog-template.md"), REFUSED_NO_BACKLOG)
         == (True, 2))

    # explain wave 2 Task 13 behaviour 8: the rc is computed from a COUNT. `_tally` is the one place the summary line
    # and the rc are made; this case drives it here, where nothing is NOT RUN (r1 of the plan: a tuple of names
    # reaching `suite_rc` raised `TypeError` on `() > 0`).
    def _tally_of(passed: int, ran: int) -> tuple[int, str]:
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            rc = _tally(passed, ran)
        return rc, buf.getvalue()

    case("explain wave 2 Task 13 behaviour 8: the suite's rc is computed from the NOT RUN count — 2 of 2 passed is 0 "
         "here (4 where cases were NOT RUN), 1 of 2 is 1, and the summary line keeps its `N/M passed` form",
         lambda: (_tally_of(2, 2)[0], _tally_of(1, 2)[0], _tally_of(2, 2)[1].rstrip().endswith("\n2/2 passed"))
         == ((4 if fixture_git.not_run_names() else 0), 1, True))

    # behaviour 1: in this repository every case RUNS — a real-content case NOT RUN here would hide its failure.
    case("explain wave 2 Task 13 behaviour 1: in this repository no case is NOT RUN (it holds "
         f"{fixture_git.SOURCE_MARKER}); elsewhere only the real-content cases are",
         lambda: fixture_git.not_run_names() == () if _here
         else set(fixture_git.not_run_names()) == {n for n, _, ours in cases if ours})

    ran = 0
    for name, fn, reads_ours in cases:      # not `real`: a case closes over the body's `real` (the parsed backlog)
        if reads_ours and not _here:
            fixture_git.not_run(name, f"it reads this repository's own content, and this is not this repository "
                                      f"(it holds no {fixture_git.SOURCE_MARKER})")
            continue
        ran += 1
        why = ""
        try:
            ok = bool(fn())
        except Exception as exc:                                   # noqa: BLE001 - report, not hide
            ok, why = False, repr(exc)
        if ok:
            print(f"  ok     {name}")
        else:
            print(f"  [FAIL] {name}")
            if why:
                print(f"    raised: {why}")
        failed += not ok
    return _tally(ran - failed, ran)


def _tally(passed: int, ran: int) -> int:
    """The suite's last lines and its rc (explain wave 2 Task 13): `<k> cases NOT RUN` when any were, then `N/M passed`
    over the cases that RAN; the rc is `fixture_git.suite_rc` over the COUNT `report_not_run` returns, never the names."""
    import fixture_git
    k = fixture_git.report_not_run()
    print(f"\n{passed}/{ran} passed")
    return fixture_git.suite_rc(passed, ran, k)


def _with_legend(fn):
    """Run `fn` with `| Marker | Meaning |` declared in LEGEND_SCHEMAS, then restore it. The real file
    declares no legend, so a DECLARED legend can only be exercised by declaring one here."""
    global LEGEND_SCHEMAS
    saved = LEGEND_SCHEMAS
    LEGEND_SCHEMAS = (("marker", "meaning"),)
    try:
        return fn()
    finally:
        LEGEND_SCHEMAS = saved


def _shape_of(lines: Sequence[str]) -> str:
    """The `ShapeError` text `parse` raises over `lines`, or "" when it raises none."""
    try:
        parse(lines)
    except ShapeError as e:
        return str(e)
    return ""


def _raises(fn, exc: type[BaseException]) -> bool:
    try:
        fn()
    except exc:
        return True
    except Exception:                                              # noqa: BLE001
        return False
    return False


def publish_rows(root: pathlib.Path = REPO) -> str | None:
    """Tell `page_markup` which backlog rows exist, read by THIS parser — the rows this page gives an
    `id="i<N>"` — so another page's `backlog #N` naming no row renders as marked text, never as a link
    to nothing (backlog #470 review round 1: 13 dangling links, 9 rows that never existed).

    -> None, or the warning to print when `docs/backlog.md` could not be read. Then every key links,
    missing rows included, and the page-link checker's rule 3 (links resolve) reports any that dangle:
    loud, not lost.
    """
    try:
        rows = parse((root / "docs" / "backlog.md").read_text().split("\n"))
    except Exception as exc:  # noqa: BLE001 — reported, never swallowed: the caller prints it
        page_markup.use_rows(None)
        return (f"⚠ backlog rows NOT READ ({exc.__class__.__name__}: {exc}) — every backlog key "
                "links, a missing row included")
    page_markup.use_rows(r["num"] for r in rows)
    return None


def read_backlog() -> tuple[str | None, str | None]:
    """-> (BACKLOG's text, None), or (None, ONE refusal line) when there is nothing to build from (explain wave 2 Task 12).

    The ONE reader of the backlog's bytes — `main` builds from the text returned here, so the refusal and the build can
    never decode the file two ways (Task 12 r1 CX-M1: the refusal read `errors="replace"` and `main` read strictly, so
    a bad byte passed the one and raised a traceback in the other). Two kinds of refusal, both rc `REFUSED_NO_BACKLOG`:
    - NO BACKLOG YET — absent, a directory, empty, or prose with no `| # |` header: the line names BACKLOG and
      TEMPLATE, the template's path named even when the template itself is gone, so the reader still learns where a
      backlog and its starting copy belong;
    - A BACKLOG THAT CANNOT BE READ AS TEXT — an `OSError` on open (mode 000) or bytes that are not UTF-8: the line
      names BACKLOG and what is wrong. The template is no remedy there, so it is not offered."""
    if not BACKLOG.exists():
        why = "does not exist"
    elif not BACKLOG.is_file():
        why = "is not a file"
    else:
        try:
            text = BACKLOG.read_text(encoding="utf-8")
        except UnicodeDecodeError as exc:
            return None, (f"REFUSED: {BACKLOG} is not UTF-8 text ({exc.reason}: byte 0x{exc.object[exc.start]:02x}) — "
                          "re-save it as UTF-8; nothing was written.")
        except OSError as exc:
            return None, (f"REFUSED: {BACKLOG} cannot be read ({exc.__class__.__name__}: {exc.strerror}) — fix its "
                          "permissions; nothing was written.")
        if not text.strip():
            why = "is empty"
        elif not any(ITEM_HEADER.match(ln) for ln in text.splitlines()):
            why = "holds no item table (no line starting `| # |`)"
        else:
            return text, None
    missing = "" if TEMPLATE.is_file() else " (the template is missing too — reinstall this script's component)"
    return None, (f"REFUSED: {BACKLOG} {why} — copy the shipped template {TEMPLATE} there to start a backlog{missing}; "
                  "nothing was written.")


def _seed_retry(rc: int, output: str) -> tuple[list[str], str]:
    """`brief-compose.seed_retry` for a compose that ended `rc` and printed `output`: (one retry's arguments, a note).
    ([], "") when this tree has no composer, and a note alone when it has one that will not load in this process or
    lacks the function. The guard is here, not there: a file that will not load cannot guard its own load."""
    if not (REPO / "scripts/brief-compose.py").is_file():
        return [], ""
    try:
        return _brief_compose().seed_retry(rc, output, REPO)
    except (Exception, SystemExit) as exc:                         # noqa: BLE001 - reported on the trayless path
        return [], (f"   (no first-page retry: scripts/brief-compose.py would not load, or lacks seed_retry "
                    f"({exc.__class__.__name__}: {' '.join(str(exc).split())}))")


def _compose(fragment_path: str, out: pathlib.Path, *source: str) -> subprocess.CompletedProcess:
    """One run of brief-compose.py lifting the Ask tray onto the fragment, written to `out`."""
    return subprocess.run(
        [sys.executable, str(REPO / "scripts/brief-compose.py"), "--content", fragment_path,
         "--slug", "backlog-table", "--title", "Backlog — every item, in plain sight",
         "--out", str(out), *source], capture_output=True, text=True)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", type=page_chrome.home_path, default=None,
                    help=f"where to write (default: <EXPLAINER_SERVE_ROOT, else ~/explainers>/{PAGE_NAME} — "
                         "brief-compose.py's served_root, read when this runs)")
    ap.add_argument("--print-out", action="store_true",
                    help="print the path this run would write to and exit, writing nothing (the regen hook asks "
                         "this instead of holding a copy of the rule)")
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()

    if args.self_test:
        return self_test()
    # explain wave 2 Task 11 (cut G): the page root is resolved HERE, before anything is built, so a root
    # `served_root` refuses writes nothing — its message, rc 2. `--out` wins and never asks for the root.
    try:
        out = args.out if args.out is not None else default_out()
    except SystemExit as exc:
        print(exc, file=sys.stderr)
        return 2
    if args.print_out:
        print(out)
        return 0
    # explain wave 2 Task 12 (cut H): no backlog to read is a named refusal pointing at the shipped template, decided
    # before anything is built or made — so it writes nothing and makes no directory. The text it returns is the one
    # `parse` reads below (r1 CX-M1: one reader, one decode rule).
    text, refusal = read_backlog()
    if refusal is not None:
        print(refusal, file=sys.stderr)
        return REFUSED_NO_BACKLOG
    # Every `PR #N` this page renders links to GitHub (backlog #470); no GitHub remote -> plain text.
    page_markup.use_repo(page_markup.origin_repo(REPO))

    def git(*a: str) -> str:
        return subprocess.run(["git", "-C", str(REPO), *a],
                              capture_output=True, text=True).stdout.strip()

    # A refusal here is a NORMAL outcome — filing an item causes it — so it reports as a message a
    # person can act on, not a traceback. The hook that surfaces this prints the last few lines.
    # ⚠ Declared OUTSIDE the try, and reported on BOTH exit paths below. There are two ways this
    # run can succeed — with the Ask tray and without it — and a warning printed on only one of
    # them is a warning that disappears exactly when something else has already gone wrong.
    unread: list[str] = []
    # backlog #475: the explain-page reader's notes and the subjects naming no row, ⚠ lines on BOTH exit paths too.
    explain_notes: list[str] = []

    # plan Task 10: the page's content is read ONCE, here, and handed to `build` and `report_run`. A data file that is
    # there and is not a page's content is the project's defect, not a backlog edit: ONE line naming the file and the
    # key, rc 2, and no page — never a traceback, and never a page built from half a file. An ABSENT file is an empty
    # page's content (`load_page_data`), so a project without one still gets its rows.
    # r1 CL-M2: absent is still empty (spec Q2-A, rc 0), but no longer silent — one stdout line says so below.
    data_absent = not (DATA.exists() or DATA.is_symlink())
    try:
        data = load_page_data(DATA)
    except PageDataError as exc:
        print(f"REFUSED: {' '.join(str(exc).split())} — nothing was written; the existing page is left as it was.",
              file=sys.stderr)
        return 2

    try:
        rows = parse(text.splitlines(), unread=unread)
        # A `backlog #N` naming no row is marked text, not a link to nothing (backlog #470).
        page_markup.use_rows(r["num"] for r in rows)
        # cut E (explain wave 2): `part of: backlog` parents only; an `epic:` is drawn as text and judged by the side
        # that owns the node names.
        bad_parents = parent_errors(rows, None)
        if bad_parents:
            raise ShapeError("; ".join(bad_parents))
        attach_history(rows, text)
        found, explain_notes = page_markup.subject_pages(EXPLAINERS)
        explain_notes += attach_explainers(rows, found)
        fragment = build(rows, git("rev-parse", "--short", "HEAD"),
                         git("log", "-1", "--format=%cI", "--",
                             "docs/backlog.md")[:16].replace("T", " "),
                         # plan Task 10: the stamp is Python's clock, not the `date` binary — a staged world
                         # whose PATH holds only python3, git, node and sh raised FileNotFoundError here.
                         _dt.datetime.now().astimezone().strftime("%Y-%m-%d %H:%M %Z"),
                         page_chrome.provenance(
                             _dt.datetime.now().strftime("%Y-%m-%d %H:%M"), REPO),
                         unread=unread, data=data)
        # Every key left as TEXT by whichever path rendered it becomes a link (backlog #470).
        fragment = page_markup.link_html(fragment, page_markup.REPO)
        page_chrome.assert_wired(fragment, "gen-backlog-page.py")
    except ShapeError as exc:
        print(f"REFUSED: {exc}", file=sys.stderr)
        print("Nothing was written; the existing page is left as it was.", file=sys.stderr)
        return 1

    # explain wave 2 Task 11: the root is made only HERE, after the page has built — so a refused build makes nothing,
    # and the one root `served_root` returns missing (this project's own docs/explainers) is made, then written.
    out.parent.mkdir(parents=True, exist_ok=True)
    open_n = sum(1 for r in rows if not r["closed"])
    if data_absent:
        print(f"no {DATA.relative_to(REPO) if DATA.is_relative_to(REPO) else DATA} — the page was built without its "
              "groups and dependencies (absent means empty)")

    # The Ask tray is LIFTED from a page where it already works, never retyped — `brief-compose.py`
    # owns that, and its docstring records the four rounds of shipped defects that bought the rule.
    # Writing this page directly would silently produce one without a tray; the first draft did, and
    # it took a DOM check to notice, because a missing tray looks exactly like a page that never had
    # one.
    with tempfile.NamedTemporaryFile("w", suffix=".html", delete=False) as tmp:
        tmp.write(fragment)
        frag_path = tmp.name
    seed_note = ""
    try:
        composed = _compose(frag_path, out)
        # explain wave 2 Task 12: a FIRST page has no page to lift a tray from. The composer's `seed_retry` says whether
        # this failure is that one, and with what arguments to run once more. With no retry to make the page goes
        # trayless, and says why where there is a reason. Asked only of a failed run: a composer that will not load is
        # then the trayless outcome too, never a traceback that takes the page with it.
        if composed.returncode != 0:
            source, seed_note = _seed_retry(composed.returncode, composed.stderr + composed.stdout)
            if source:
                composed = _compose(frag_path, out, *source)
                seed_note = f"   (re-run once with {' '.join(source)}; that failed too)"
    finally:
        pathlib.Path(frag_path).unlink(missing_ok=True)

    if composed.returncode != 0:
        # NOT silent, and NOT fatal. A fresh clone has no explainer to lift a tray from, and a
        # backlog view without the Ask button is still worth having — a page that cannot be written
        # at all is not. What must never happen is losing the tray without saying so.
        out.write_text(fragment)
        print(f"wrote {out}  ({len(rows)} rows, {open_n} open)")
        print("⚠  WITHOUT the Ask tray — brief-compose.py could not lift one:")
        # ⚠ THE WHOLE MESSAGE, not `.splitlines()[0]` (r2 finding R2-9). brief-compose puts its
        # headline on line 1 and the ACTIONABLE part — which tokens are missing — on line 2, so
        # printing one line told the reader a page had failed and never why. Measured 2026-09-10:
        # the tray vanished from this page and the reason was invisible for three runs.
        _msg = (composed.stderr.strip() or composed.stdout.strip() or "no output")
        for _line in _msg.splitlines():
            print("   " + _line)
        if seed_note:
            print(seed_note)
        print("   The page renders and reloads; only the ask-a-question button is missing.")
        report_run(rows, unread, data)
        report_explainers(explain_notes)
        return 0

    print(f"wrote {out}  ({len(rows)} rows, {open_n} open, Ask tray lifted)")
    # ⚠ SAME PURE FUNCTION `build` used, called again rather than threaded through its
    # return — `build` is the renderer and its signature belongs to rendering. This is a
    # second CALL SITE of one implementation, not a second implementation, which is the
    # distinction this repo keeps paying for when it gets it wrong.
    #
    # It is printed AFTER the success line on purpose: the page WAS written, and the
    # warning qualifies it rather than replacing it. `explainer-serve._regenerate`
    # collects lines starting with ⚠ into the JSON `warning`, which the Refresh button
    # renders as "rebuilt WITH A WARNING: …" — the channel already exists.
    # ⚠ THE SAME FUNCTION `build` used, called a second time — not the same RULE written twice.
    # The distinction is the whole of r3 finding H-3: the previous comment here claimed "a second
    # call cannot disagree with the one `build` made", which was true when both sides called
    # `sanitise_groups` raw and became false the moment one side post-processed it. A second CALL
    # SITE of one implementation is safe; a second implementation is what this repo keeps paying
    # for. The ⚠ prefix is the existing channel: `_regenerate` collects those lines into the
    # Refresh button's warning.
    report_run(rows, unread, data)
    report_explainers(explain_notes)
    print("     http://127.0.0.1:7391/backlog-table   (start: python3 scripts/explainer-serve.py)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
