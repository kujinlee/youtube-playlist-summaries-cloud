#!/usr/bin/env python3
"""The backlog `status` facet's four values, held in ONE place, and the one-time classifier (backlog #471).

    python3 scripts/backlog_status.py --self-test  # 107 cases

    python3 scripts/backlog_status.py --check [--base REF]       # the pending-set gate (Decision 10, 11)
    python3 scripts/backlog_status.py --verify --base REF         # the migration PR's count pin (Decision 8)
    python3 scripts/backlog_status.py --migrate [--write] [--base REF]
    python3 scripts/backlog_status.py --ask --write PATH          # an ask over exactly the pending rows
    python3 scripts/backlog_status.py --apply --ask PATH          # one ask's answers onto their own rows
    python3 scripts/backlog_status.py --ask --followup PATH       # a new ask for the rows a closed ask left

Plan: `docs/superpowers/plans/2026-12-13-backlog-status-facet.md`, Task 1 (slice S1) and Task 3 (slice S2).
"""
from __future__ import annotations

import argparse
import ast
import contextlib
import copy
import importlib.util
import io
import json
import os
import pathlib
import posixpath
import re
import subprocess
import sys
from typing import NamedTuple

# ONE module object (Decision 9): run as `__main__`, this module is ALSO `backlog_status`, so the
# `import backlog_status` inside `gen-backlog-page` returns this object and its `PENDING`, never a second copy.
sys.modules.setdefault("backlog_status", sys.modules[__name__])

SCRIPTS = pathlib.Path(__file__).resolve().parent

# ── THE VOCABULARY lives in `backlog_vocab.py` (explain wave 2, Task 5b) ──────────────────────────────────────────
# That file states the four values and owns the pending set; this one states neither. The five names that are ever
# rebound (`PENDING`, `STATUSES`, `CLOSED`, `ROOT`, `RECORD_PATH`) are NOT bound here: this module reads each as
# `_V.<NAME>` at call time, `backlog_status.<NAME>` is forwarded to the owner by `__getattr__` (end of this file), and
# an assignment through this module is refused (`_Forwarding`). The names nothing rebinds are taken by import: a
# rebinding of one of THOSE on `backlog_vocab` would not reach `backlog_status.<name>` (r1 CX-H2, the bound) — nothing
# in `scripts/` rebinds one; a name that comes to be rebound is moved into `REBOUND` first.
import backlog_vocab as _V  # noqa: E402
from backlog_vocab import EVERY_ROW, NEEDS_YOU, _no_repeat, bound_pending, is_pending, load_record, norm_ask_path, \
    row_pin  # noqa: E402,F401  (re-exported: `backlog_status.<name>` keeps answering)

# The names of `backlog_vocab` this module answers for, and the five of them that are rebound.
VOCAB_NAMES = ("STATUSES", "NEEDS_YOU", "CLOSED", "EVERY_ROW", "row_pin", "ROOT", "RECORD_PATH", "norm_ask_path",
               "load_record", "PENDING", "is_pending", "bound_pending")
REBOUND = ("PENDING", "STATUSES", "CLOSED", "ROOT", "RECORD_PATH")


def __getattr__(name: str):
    """`backlog_status.<NAME>` for the five rebound names: the owner's value, read at call time (contract (b))."""
    if name in REBOUND:
        return getattr(_V, name)
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")


class _Forwarding(type(sys)):
    """This module's class (contract (c)): an assignment through it to a name `backlog_vocab` owns is REFUSED, since
    a module attribute set here would shadow the owner from then on. Rebind the owner, `backlog_vocab.<NAME>`.
    A `del` through it is refused too (r1 CX-M1 / CL-L1): it would leave a from-imported name answering nothing.

    BOUND: a write straight into the module's dictionary — `vars(backlog_status)[NAME] = v`, `__dict__[...]` — goes
    round both methods, and Python offers no hook to refuse it; it shadows the owner. Nothing in `scripts/` does so."""

    def __setattr__(self, name: str, value) -> None:
        if name in VOCAB_NAMES:
            raise AttributeError(f"`{name}` belongs to backlog_vocab: assign backlog_vocab.{name}, never "
                                 f"backlog_status.{name}")
        super().__setattr__(name, value)

    def __delattr__(self, name: str) -> None:
        if name in VOCAB_NAMES:
            raise AttributeError(f"`{name}` belongs to backlog_vocab.{name}: never delete backlog_status.{name}")
        super().__delattr__(name)


# On the object the `sys.modules` alias above serves, so it holds when this file runs as `__main__` too.
sys.modules[__name__].__class__ = _Forwarding

# ── ONE-TIME: the migration's word map (Decision 2). Keys upper case; `needs-you` is nobody's mapped value —
# every needs-you row is the owner's (spec §4). Deleted with the pending set (Task 7).
WORD_MAP: dict[str, str] = {
    "OPEN": "open", "FILED": "open", "PENDING": "open", "REOPENED": "open",
    "CLOSED": "done", "DONE": "done", "FIXED": "done", "MERGED": "done", "RESOLVED": "done", "SHIPPED": "done",
    "PARKED": "parked", "DEFERRED": "parked",
}

# The owner reasons, in the fixed order `reasons` reports them.
REASONS = ("unmapped", "contradicted-by-tick", "done-word-reads-open", "needs-you-candidate",
           "item-tick-without-severity")
SEVERITY_GLYPHS = ("🔴", "🟠", "🟡", "🟢")
ITEM_ANSWERS = SEVERITY_GLYPHS + ("none",)   # the values an answer's `item` part may take (read_answers)

_SKIP = re.compile(r"\((?:was|filed)\b", re.IGNORECASE)
_WORD = re.compile(r"[A-Za-z][A-Za-z'-]*")

Row = dict


def _load(name: str):
    """A hyphenated sibling script, imported by path (as `goal-tree._sibling` loads siblings). Cached per name;
    registered in `sys.modules` while it executes, because a sibling defining a dataclass needs that."""
    if name in _LOADED:
        return _LOADED[name]
    path = SCRIPTS / f"{name}.py"
    spec = importlib.util.spec_from_file_location("_bs_" + name.replace("-", "_"), path)
    mod = importlib.util.module_from_spec(spec)
    prior = sys.modules.get(spec.name)
    sys.modules[spec.name] = mod
    try:
        spec.loader.exec_module(mod)
    finally:
        if prior is None:
            sys.modules.pop(spec.name, None)
        else:
            sys.modules[spec.name] = prior
    _LOADED[name] = mod
    return mod


_LOADED: dict = {}


def first_word(cell: str) -> str:
    """PURE. The first word of a Status cell, read past glyphs, emphasis and a leading `(was …)` / `(filed …)`
    parenthetical (skipped to its MATCHING parenthesis; an unclosed one means no word). The word is matched
    ANCHORED at the first letter-or-digit, so a cell whose first such character is a digit has no word."""
    i, n = 0, len(cell)
    while i < n:
        ch = cell[i]
        if ch == "(" and _SKIP.match(cell, i):
            d = 0
            for j in range(i, n):
                if cell[j] == "(":
                    d += 1
                elif cell[j] == ")":
                    d -= 1
                    if d == 0:
                        break
            else:
                return ""
            i = j + 1
            continue
        if ch.isalnum():
            break
        i += 1
    m = _WORD.match(cell, i)
    return m.group(0) if m else ""


def classify(cell: str) -> str | None:
    """PURE. The value the one-time rule gives a Status cell: its first token when that is EXACTLY one of
    `STATUSES`, else the word map's value for its first word, else None (unmapped — the owner's)."""
    tokens = cell.split()
    if tokens and tokens[0] in _V.STATUSES:
        return tokens[0]
    return WORD_MAP.get(first_word(cell).upper())


def reasons(row: Row, needs_owner) -> list[str]:
    """PURE (given a pure `needs_owner`). Every owner reason that applies to a row as `gen-backlog-page.parse`
    returns it, in `REASONS` order. An empty list is a CLEAN row. `needs_owner` is `goal-tree.legacy_needs_owner`,
    passed in (one rule, one place)."""
    status = row["status"]
    value = classify(status)
    out: list[str] = []
    if value is None:
        out.append("unmapped")
    if value in _V.STATUSES and value not in _V.CLOSED and ("✅" in status or row["sev"] == "done"):
        out.append("contradicted-by-tick")
    if value == "done" and not row["closed"]:
        out.append("done-word-reads-open")
    if needs_owner(row):
        out.append("needs-you-candidate")
    if row["sev"] == "done" and row["was"] not in SEVERITY_GLYPHS:
        out.append("item-tick-without-severity")
    return out


# ── case 1.2's walker: where a script would state the four values a second time ────────────────────────────
def _whole_words(s: str) -> bool:
    return all(re.search(r"(?<![\w-])" + re.escape(w) + r"(?![\w-])", s) for w in _V.STATUSES)


def value_statements(source: str, suite_names) -> list[str]:
    """PURE. Where `source` states the four values: a tuple, list or set literal holding all four; a dict whose
    keys or values hold all four; a string (not a docstring) holding all four as whole words; or four
    module-level string constants, one per value. The bodies of functions whose names START with one of
    `suite_names` (and every def nested in them) are skipped: a self-test holds an independent literal of the four
    on purpose, and a suite lives in `_self_test`, its `_self_test_body` and any `_self_test_cases*` it splits."""
    tree = ast.parse(source)
    want = set(_V.STATUSES)
    docs = set()
    for node in ast.walk(tree):
        if isinstance(node, (ast.Module, ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            body = node.body
            if body and isinstance(body[0], ast.Expr) and isinstance(body[0].value, ast.Constant) \
                    and isinstance(body[0].value.value, str):
                docs.add(id(body[0].value))

    def strs(nodes) -> set:
        return {e.value for e in nodes if isinstance(e, ast.Constant) and isinstance(e.value, str)}

    found: list[str] = []
    stack = [tree]
    while stack:
        node = stack.pop()
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) and node.name.startswith(tuple(suite_names)):
            continue
        line = getattr(node, "lineno", 0)
        if isinstance(node, (ast.Tuple, ast.List, ast.Set)) and want <= strs(node.elts):
            found.append(f"line {line}: a {type(node).__name__.lower()} literal")
        elif isinstance(node, ast.Dict) and (want <= strs(node.keys) or want <= strs(node.values)):
            found.append(f"line {line}: a dict")
        elif (isinstance(node, ast.Constant) and isinstance(node.value, str) and id(node) not in docs
              and _whole_words(node.value)):
            found.append(f"line {line}: a string")
        stack.extend(ast.iter_child_nodes(node))
    consts = {s.value.value for s in tree.body
              if isinstance(s, ast.Assign) and len(s.targets) == 1 and isinstance(s.targets[0], ast.Name)
              and isinstance(s.value, ast.Constant) and s.value.value in want}
    if consts == want:
        found.append("four module-level constants")
    return found


def value_statement_files(directory: pathlib.Path, suite_names, skip: str) -> list[str]:
    """The names of the `*.py` files in `directory` (but `skip`) that state the four values."""
    return [f.name for f in sorted(directory.glob("*.py"))
            if f.name != skip and value_statements(f.read_text(encoding="utf-8"), suite_names)]


# The self-test function-name PREFIXES case 1.2's walker skips (`_self_test`, `_self_test_body`,
# `_self_test_cases_768` and `self_test` all start with one). ⚠ The two spellings are a COPY of `check-fixture-variation.SUITE_NAMES`, and
# deliberately not a load of it: this file ships in the comprehensibility plugin, and that guard is excluded from
# every package as governance ("never by an executable edge from a package entry-point",
# `docs/marketplace/components.json`), so `check-shipping-sets.py --closure` refused the load as a gap. If the
# guard learns a third spelling, add it here too; a copy that falls behind skips too little, so case 1.2 goes RED
# on the self-test that states the values, never green.
SUITE_NAMES = ("_self_test", "self_test")

# Case 1.2's skip (explain wave 2, Task 5b): the ONE file that states the four values. This module is walked like any
# other script.
VOCAB_FILE = "backlog_vocab.py"


def _suite_names() -> tuple[str, ...]:
    """The self-test function names the walker skips (`SUITE_NAMES`)."""
    return SUITE_NAMES


# ── THE OWNER LIST AND THE ASK'S TEXT (Task 2) ──────────────────────────────────────────────────────────────────
# The owner list is the classifier's view (the rows that stay pending at the migration). The ask lists EXACTLY the
# entries it is given — Task 3's `ask_entries` chooses them, never this module's list.
ITEM_REASON = "item-tick-without-severity"
ASK_DECISION = "decision: backlog #471"
_ROW = re.compile(r"^\|\s*(\d+)\s*\|")
# A backlog number has at most this many digits (`gen-backlog-page.ROW_KEY`'s bound). An ANSWER LINE's leading zeros are
# not counted (a person types it: `#0000001` answers row 1); a ROW NUMBER's are, it is counted as written. For these two
# only, a longer one is never handed to this module's `int()`, which raises past 4,300 digits (backlog #995): an answer
# line carrying one is unreadable (`_ANSWER`, `_ANSWERED`), and a backlog row carrying one is refused by name
# (`_row_number`). Not bounded: the record's own keys, and a `part of: backlog #N` parent.
MAX_DIGITS = 6


def _row_number(line: str, i: int) -> int | None:
    """PURE. The number of the table row on line `i` (counted from 1), None when the line is not one. A number of more
    than `MAX_DIGITS` digits as written, leading zeros counted (an answer's are not), raises `Unread`, naming the line:
    it is a row, and no reader may drop it in silence."""
    m = _ROW.match(line)
    if not m:
        return None
    digits = m.group(1)
    if len(digits) > MAX_DIGITS:
        raise Unread(f"line {i}: its row number has {len(digits)} digits, a backlog number has at most "
                     f"{MAX_DIGITS}: {line[:70]!r}")
    return int(digits)


def _neutral(s: str) -> str:
    """A cell's text made safe inside a table cell: a pipe would split the cell, a backtick would open code."""
    return s.replace("|", "¦").replace("`", "'")


def owner_entry(row: Row, needs_owner) -> dict | None:
    """PURE. None for a row the rule settles; else the row's entry on the owner list. `proposed` is SHOWN only:
    "done" if the row reads closed today, else "open". `needs_item` is true when the item reason is ANY of the
    row's reasons, whichever is first."""
    rs = reasons(row, needs_owner)
    if not rs:
        return None
    needs_item = ITEM_REASON in rs
    was = row["was"] or ""
    return {"num": row["num"], "section": row["section"], "reasons": rs, "first_word": first_word(row["status"]),
            "proposed": "done" if row["closed"] else "open", "needs_item": needs_item,
            "proposed_item": next((g for g in was if g in SEVERITY_GLYPHS), "none") if needs_item else None,
            "status_head": _neutral(row["status"][:80])}


def owner_list(rows: list[Row], needs_owner) -> list[dict]:
    """PURE. Every row's `owner_entry`, the settled ones dropped, grouped by first reason (`REASONS` order), then
    by row number."""
    entries = [e for e in (owner_entry(r, needs_owner) for r in rows) if e is not None]
    return sorted(entries, key=lambda e: (REASONS.index(e["reasons"][0]), e["num"]))


def counts(rows: list[Row], needs_owner) -> dict:
    """PURE. `rows` read; `clean` per value for the rows the rule settles; `owner` per FIRST reason for the rest."""
    clean = {v: 0 for v in _V.STATUSES}
    owner = {r: 0 for r in REASONS}
    for row in rows:
        rs = reasons(row, needs_owner)
        if rs:
            owner[rs[0]] += 1
        else:
            clean[classify(row["status"])] += 1
    return {"rows": len(rows), "clean": clean, "owner": owner}


def row_lines(text: str) -> dict[int, str]:
    """PURE. Each table row's line, keyed by its number ALONE — never by its section, so a row moved between tables
    or under a renamed heading is the same row. A number seen twice is refused while the index is built."""
    out: dict[int, str] = {}
    where: dict[int, int] = {}
    for i, line in enumerate(text.split("\n"), 1):
        n = _row_number(line, i)
        if n is None:
            continue
        if n in out:
            raise ValueError(f"row {n} appears twice: line {where[n]} and line {i}")
        out[n] = line
        where[n] = i
    return out


def _counts_line(c: dict, commit: str) -> str:
    clean = ", ".join(f"{v} {c['clean'][v]}" for v in _V.STATUSES)
    owner = ", ".join(f"{r} {c['owner'][r]}" for r in REASONS)
    return (f"Measured at {commit}: {c['rows']} rows read. Settled by the rule: {clean}. "
            f"Left to you, by first reason: {owner}.")


_HEAD = "| Row | Status now | Proposed | Reasons | Item |"


def _table_line(e: dict) -> str:
    item = (f"item required (proposed {e['proposed_item'] or 'none'})" if e["needs_item"] else "")
    why = ", ".join(e["reasons"]) or "none now"
    # The Status cell is QUOTED, so it is drawn as inline code: a bare `#22` inside a row's own words is a quotation,
    # not a reference this ask makes (check-reference-namespace exempts inline code; S2a, 2026-12-17).
    head = f"`{e['status_head']}`" if e["status_head"] else ""
    return f"| backlog #{e['num']} | {head} | {e['proposed']} | {why} | {item} |"


def ask_text(entries: list[dict], counts: dict, commit: str) -> str:
    """PURE. The ask's text over EXACTLY `entries`: a table per first reason, a last table for an entry with no
    reason now, the two open questions on top, the measured counts, the decision, the answer grammar. No pin."""
    words = {}
    for w, v in sorted(WORD_MAP.items()):
        words.setdefault(v, []).append(w)
    the_map = "; ".join(f"{', '.join(ws)} → {v}" for v, ws in sorted(words.items()))
    out = ["# Backlog status: which value does each listed row take?", "",
           "Two of the plan's open questions come first, because the answers below rest on them.", "",
           f"1. **The word map, as applied:** {the_map}. It has already been applied to the rows it settles; "
           "changing an entry later is an ordinary edit of the rows that carry that word.",
           "2. **The Item severity that replaced a tick:** a row whose Item cell leads with ✅ loses the tick and "
           "takes back a severity — the one its `(was …)` records when there is exactly one, else the one you name.",
           "", _counts_line(counts, commit), "", ASK_DECISION, "",
           "**Decide:** how should the rows the rule could not settle be settled?",
           "- answer the listed rows, any subset, one line each [recommended]",
           "- change the word map first", "",
           "No row is needs-you unless you answer it so; a row you do not answer stays as it is.", ""]
    groups: dict[str, list[dict]] = {}
    for e in entries:
        groups.setdefault(e["reasons"][0] if e["reasons"] else "", []).append(e)
    for title, key in [(f"First reason: {r}", r) for r in REASONS] + [("pending, no reason now", "")]:
        if key not in groups:
            continue
        out += [f"### {title} ({len(groups[key])})", "", _HEAD, "|---|---|---|---|---|"]
        out += [_table_line(e) for e in groups[key]]
        out.append("")
    out += ["### How to answer", "",
            "Answers are APPENDED over as many visits as you like; nothing above them is ever edited. At the first "
            f"visit add a line that is exactly `{PROGRESS}` at the end of this file (it leaves this ask open), "
            "then one line per answer under it, each naming one listed row (or the word map):",
            "", f"    - backlog #N: <{'|'.join(_V.STATUSES)}>",
            "    - backlog #N: item <🔴|🟠|🟡|🟢|none>    (a row marked item required also needs this)",
            "    - backlog #N: <value>; item <🔴|🟠|🟡|🟢|none>    (both halves on one line)",
            "    - backlog #N: other <your own words>    (none of the four: recorded, never applied)",
            "    - backlog #N: item other <your own words>    (the Item's own Other: recorded, never applied)",
            "    - word map: <answer the listed rows|change the word map first>", "",
            "A row may get its value and its item in different visits. To change an answer before `--apply` has "
            "written its row, append a new line: the LATER line wins. Once `--apply` has written the row it is decided "
            "and this ask no longer writes it: change it by editing docs/backlog.md. To correct an answer before the "
            f"apply that wrote it has merged, {RECOVERY_TEXT}. A line that cannot be read is "
            "reported by `--apply` and on the page, never dropped: append a corrected one. `--apply` writes only the "
            "rows whose answer is complete and reports the rest as waiting. When every listed row is answered, or "
            "you say the rest stay as they are, append a line that is exactly `## Answer`: that line closes this "
            "ask. A row it leaves not decided is reported loudly, and `--ask --followup <this ask>` asks it again in "
            "a new ask. Any other line under either heading is a note.", ""]
    return "\n".join(out)


def write_ask(path, text: str) -> None:
    """Write a NEW ask. Refuses a path that exists (an ask only grows) and a text over the ask store's cap."""
    cap = _load("check-ask-store").MAX_ASK_BYTES
    data = text.encode("utf-8")
    if len(data) > cap:
        raise ValueError(f"the ask is {len(data)} bytes, over the ask store's cap of {cap}: not written")
    try:
        with open(path, "xb") as f:
            f.write(data)
    except FileExistsError:
        raise ValueError(f"{path} exists, and an ask is never overwritten: not written") from None


# ── TASK 3: THE PENDING SET, THE MIGRATION, AN ANSWER APPLIED TO ITS OWN ROW, AND THE GATE (slice S2) ──────────
# Decisions 3, 6, 8, 9, 10 and 11 of the plan. The pending set (`PENDING`, `is_pending`, `bound_pending`) and the
# record's path and loader live in `backlog_vocab.py` (explain wave 2, Task 5b).
RECORD_REL = "scripts/backlog-status-migration.json"
LANDING_REF = "origin/master"
NO_RECORD = "no migration record — the migration has not run"
FIRST_RECORD = "first record — the shrink rule does not apply"
APPENDED_ONLY = "the record's asks were reordered or rewritten: an ask is only ever appended"
NO_BASE = object()                    # `pending_errors`: no base compared (the every-run clauses only)
# One answer line, five shapes (S2a r1 + r2 folds): `<value>`, `<value>; item <glyph>`, `item <glyph>` (the Item's
# half alone, in a later visit), `other <words>` (the status card's ✎ Other…) and `item other <words>` (the Item
# card's); an Other is recorded and never applied.
_ANSWER = re.compile(rf"^- backlog #0*(\d{{1,{MAX_DIGITS}}}): (?:item other (?P<iother>\S.*?)|item (?P<only>\S+)"
                     r"|other (?P<other>\S.*?)|(?P<value>\S+)(?:; item (?P<item>\S+))?)\s*$")
# A line that LOOKS like an answer: inside a fence it is not read, and is reported (never dropped in silence).
_ANSWER_LIKE = re.compile(r"^\s*- (?:backlog\b|word map\b)")
_ANSWERED = re.compile(rf"^- backlog #0*(\d{{1,{MAX_DIGITS}}}):")
_WORD_MAP_ANSWER = re.compile(r"^- word map: (?P<v>\S.*?)\s*$")
# The heading answers collect under over several visits. It is NOT the ask store's closing line, so an ask holding
# it stays OPEN (S2a r1 fold, R1-CX-H1 / R1-CL-M2); the closing line is `check-ask-store.answer_line`, called.
PROGRESS = "## Answers so far"


class Unread(ValueError):
    """The parser left a line unread: the backlog was not read whole."""


def _parsed(text: str, unread: list[str] | None = None) -> list[Row]:
    """`gen-backlog-page.parse` over `text`. Its `ShapeError` (a row whose cells do not match its header) comes back as
    a `ValueError` with the same words, which every command here, and the walkthrough page, already reports: it was a
    traceback (backlog #990)."""
    GB = _load("gen-backlog-page")
    try:
        return GB.parse(text.split("\n"), unread)
    except GB.ShapeError as e:
        raise ValueError(str(e)) from e


def classify_rows(text: str) -> list[Row]:
    """The classifier's only reader: `gen-backlog-page.parse` with every row pending (today's rule). Raises if the
    parser leaves a line unread, or a row's number is too long to be one (`_row_number`; the parser would hand it to
    `int()`)."""
    _row_index(text.split("\n"))
    unread: list[str] = []
    with bound_pending(EVERY_ROW):
        rows = _parsed(text, unread)
    if unread:
        raise Unread(f"the parser left {len(unread)} line(s) unread, first: {unread[0]!r}")
    return rows


def _answer_span(ask_text: str) -> tuple[int, list[str], set[int]]:
    """PURE. `(start, lines, fenced)`: answers are read from line `start` on — just after the FIRST heading that is
    either `PROGRESS` (answers so far; the ask stays open) or the ask store's own closing line — `check-ask-store`'s
    `answer_line`, CALLED, never re-implemented (R1-CL-m1: a second reader of one boundary drifts) — and never from
    a line in `fenced` (`check-ask-store.fenced_lines`). `start` is `len(lines)` when the ask has neither heading."""
    CS = _load("check-ask-store")
    lines = ask_text.split("\n")
    fenced = CS.fenced_lines(ask_text)
    heads = [i for i, l in enumerate(lines) if i not in fenced and l.rstrip() == PROGRESS]
    close = CS.answer_line(ask_text)
    heads += [close] if close is not None else []
    start = min(heads) + 1 if heads else len(lines)
    return start, lines, fenced


def _answer_lines(ask_text: str) -> list[tuple[int, str]]:
    """PURE. `(index, line)` for every line that can carry an answer (`_answer_span`), outside every fence."""
    start, lines, fenced = _answer_span(ask_text)
    return [(i, lines[i]) for i in range(start, len(lines)) if i not in fenced]


def answered_rows(ask_text: str) -> set[int]:
    """PURE, never raises on an answer line: every number on a line matching `- backlog #N:` where `_answer_lines`
    reads answers."""
    return {int(m.group(1)) for m in (_ANSWERED.match(l) for _i, l in _answer_lines(ask_text)) if m}


OTHER = "other: "                                     # how an ✎ Other… answer is SHOWN: `other: <the owner's words>`


class Answers(NamedTuple):
    values: dict
    items: dict
    others: dict = {}                                 # {num: the owner's own words} — the STATUS card's ✎ Other…
    word_map: str | None = None                       # the answer to the ask's decision, `- word map: …`
    item_others: dict = {}                            # {num: words} — the ITEM card's ✎ Other… (R2-CX-M1)
    changes: dict = {}                                # {(field, key): [(line, shown), …]} a field answered 2+ ways
    problems: tuple = ()                              # lines under the heading NOT read, one sentence each
    closed: bool = False                              # the ask carries the ask store's closing line
    unread_last: dict = {}                            # {(field, num): sentence} a row's LAST line for a field unread

    def __getitem__(self, num):                       # noqa: D105 - `answers[num]` is the decision for one row
        if isinstance(num, int) and not isinstance(num, bool) and num in self.values:
            return self.values[num], self.items.get(num)
        return tuple.__getitem__(self, num)


def read_answers(ask_text: str) -> Answers:
    """PURE, and NEVER RAISES on what the owner wrote (S2a r2 fold, R2-CX-H1): the ask only grows, so a refusal over
    a line could never be cleared by appending, and would block the ask for good. The answer lines are those
    `_answer_lines` reads; of those, only lines beginning `- backlog` or `- word map` — any other line is a note.

    Each row has TWO fields, its status and its Item, each answered by a value or by `other <words>` (✎ Other…; the
    Item's is `item other <words>`), plus the ask's one `word map` field. The LATER line wins, per field: a changed
    mind is a new line, and `changes` keeps every distinct answer a field was given, in order, so the page can say
    what it changed from. A malformed `- backlog` line, a value outside `STATUSES`, an item outside the four glyphs
    and `none`, and an answer-shaped line inside a fence are NOT read: each is one sentence in `problems`, which
    `apply` reports and the page draws — never dropped in silence.

    `unread_last` (backlog #994) holds, per row and field, the unreadable `- backlog #N:` line that is the LAST line
    answering it — the fields the line names (`status`, `item`; a line too malformed to name one is `line`, cleared by
    any later readable line for the row). A later readable line for the same row and field removes it. `apply` HOLDS
    BACK such a row; this reader only records it."""
    start, lines, fenced = _answer_span(ask_text)
    latest: dict[tuple[str, object], str] = {}
    history: dict[tuple[str, object], list] = {}
    problems: list[str] = []
    unread_last: dict[tuple[str, int], str] = {}
    fix = "it is not read; append a corrected line"

    def unread(num: int, fields, sentence: str) -> None:
        for f in fields:
            unread_last[(f, num)] = sentence

    def put(field: str, key, shown: str, i: int) -> None:
        if field in ("status", "item"):
            unread_last.pop((field, key), None)
            unread_last.pop(("line", key), None)
        latest[(field, key)] = shown
        h = history.setdefault((field, key), [])
        if not h or h[-1][1] != shown:
            h.append((i + 1, shown))

    for i in range(start, len(lines)):
        line = lines[i]
        if i in fenced:
            if _ANSWER_LIKE.match(line):
                problems.append(f"line {i + 1} is inside a fence, so it is not read as an answer; append it "
                                f"outside the fence: {line!r}")
            continue
        w = _WORD_MAP_ANSWER.match(line)
        if w:
            put("word map", 0, w.group("v"), i)
            continue
        if not line.startswith("- backlog"):
            if _ANSWER_LIKE.match(line):
                problems.append(f"line {i + 1} looks like an answer but does not start `- backlog` or `- word map` "
                                f"at the line's start; {fix}: {line!r}")
            continue
        m = _ANSWER.match(line)
        if not m:
            problems.append(f"line {i + 1} is not `- backlog #N: <value>[; item <glyph>]`, `- backlog #N: item "
                            f"<glyph>`, `- backlog #N: other <words>` or `- backlog #N: item other <words>`; {fix}: "
                            f"{line!r}")
            n = _ANSWERED.match(line)
            if n:
                unread(int(n.group(1)), ("line",), f"line {i + 1} cannot be parsed: {line!r}")
            continue
        num, value, item = int(m.group(1)), m.group("value"), m.group("item") or m.group("only")
        named = [f for f, v in (("status", value), ("item", item)) if v is not None]
        if value is not None and value not in _V.STATUSES:
            problems.append(f"line {i + 1}: `{value}` is not one of {', '.join(_V.STATUSES)}; {fix}: {line!r}")
            unread(num, named, f"line {i + 1}: `{value}` is not a status word: {line!r}")
            continue
        if item is not None and item not in ITEM_ANSWERS:
            problems.append(f"line {i + 1}: item `{item}` is not one of {' '.join(SEVERITY_GLYPHS)} none; {fix}: "
                            f"{line!r}")
            unread(num, named, f"line {i + 1}: item `{item}` is not an Item glyph: {line!r}")
            continue
        status = value if value is not None else (OTHER + m.group("other") if m.group("other") else None)
        item = item if item is not None else (OTHER + m.group("iother") if m.group("iother") else None)
        for field, shown in (("status", status), ("item", item)):
            if shown is not None:
                put(field, num, shown, i)

    def pick(field: str, other: bool) -> dict:
        return {k: (v[len(OTHER):] if other else v) for (f, k), v in latest.items()
                if f == field and v.startswith(OTHER) == other}

    return Answers(pick("status", False), pick("item", False), pick("status", True),
                   latest.get(("word map", 0)), pick("item", True),
                   {k: h for k, h in history.items() if len(h) > 1}, tuple(problems),
                   _load("check-ask-store").answer_line(ask_text) is not None, unread_last)


def complete(answers: Answers, num: int, needs_item: bool) -> bool:
    """PURE. Does row `num` carry an answer `apply` can write: one of the four values, and a severity (or `none`)
    when its Item needs one? An ✎ Other… on either card is recorded, never complete."""
    return num in answers.values and (num in answers.items or not needs_item)


def _cells(line: str) -> list[tuple[int, int]]:
    """The (start, end) of each cell's raw text between unescaped pipes, by `gen-backlog-page.CELL_SPLIT`."""
    bars = [m.start() for m in _load("gen-backlog-page").CELL_SPLIT.finditer(line)]
    return [(a + 1, b) for a, b in zip(bars, bars[1:])]


def _was_end(s: str, i: int) -> int | None:
    """The index just past a `(was …)` starting at `s[i]`, its parenthesis matched; None if there is none."""
    if not s.startswith("(was", i):
        return None
    d = 0
    for j in range(i, len(s)):
        d += {"(": 1, ")": -1}.get(s[j], 0)
        if d == 0:
            return j + 1
    return None


def migrate_line(line: str, decision, answered: bool) -> str:
    """PURE. One table row's line with its decision written in. `decision` is a value or `(value, item)`. With
    `answered=False` (the migration) the Status cell gains `<value> ` unless its first token already is the value; a
    first token that is a DIFFERENT value raises. With `answered=True` (the owner's answer) the Status cell always
    gains `<value> `, whatever its first token. The Item cell follows Decision 7 in both modes. Every other byte is
    kept."""
    value, item = decision if isinstance(decision, tuple) else (decision, None)
    num = (_ROW.match(line) or [None, "?"])[1]
    cells = _cells(line)
    if len(cells) < 3:
        raise ValueError(f"backlog #{num}: not a table row: {line[:70]!r}")
    (i0, i1), (s0, s1) = cells[1], cells[-1]
    status = line[s0:s1]
    body = status.lstrip()
    lead = len(status) - len(body)
    first = (body.split() or [""])[0]
    if answered or first != value:
        if not answered and first in _V.STATUSES:
            raise ValueError(f"backlog #{num}: its Status cell already begins `{first}`, not `{value}`")
        status = status[:lead] + f"{value} " + body
    cell = line[i0:i1]
    rest = cell.lstrip()
    ilead = cell[:len(cell) - len(rest)]
    if rest.startswith("✅"):
        j = len("✅")
        k = j + len(rest[j:]) - len(rest[j:].lstrip())
        end = _was_end(rest, k)
        after = rest[end:].lstrip() if end is not None else rest[k:]
        if item is not None:
            rest = ("" if item == "none" else f"{item} ") + after
        elif end is not None and rest[k + len("(was"):end - 1].strip() in SEVERITY_GLYPHS:
            rest = f"{rest[k + len('(was'):end - 1].strip()} " + after
        else:
            raise ValueError(f"backlog #{num}: its Item cell leads with ✅ and no single-glyph (was …): "
                             "an item decision is required")
        cell = ilead + rest
    return line[:i0] + cell + line[i1:s0] + status + line[s1:]


def landed_state(show, base_ref) -> bool:
    """PURE given `show(ref)` (the record's text at `ref`, None when the ref holds none; raises when the ref cannot
    be read). Has the migration landed? Asked of the fixed `LANDING_REF` ALWAYS; `base_ref` can only add a reason."""
    if show(LANDING_REF) is not None:
        return True
    return base_ref is not None and show(base_ref) is not None


def _git_show(ref: str, rel: str, root=None) -> str | None:
    """`rel`'s text at `ref` in `root`'s repository; None when the ref holds no such file; RAISES when the ref is
    not a commit, or when git cannot read that commit's trees or the file (never "no file" for what cannot be read;
    backlog #965). Absent is what `git ls-tree` SAYS: it exits 0 and lists nothing."""
    root = str(root or _V.ROOT)
    r = subprocess.run(["git", "-C", root, "rev-parse", "--verify", "--quiet", f"{ref}^{{commit}}"],
                       capture_output=True, text=True, timeout=60)
    if r.returncode != 0:
        raise ValueError(f"cannot read `{ref}`: no such commit")
    sha = r.stdout.strip()

    def read(*args: str) -> bytes:
        g = subprocess.run(["git", "-C", root, *args], capture_output=True, timeout=60)
        if g.returncode != 0:
            raise ValueError(f"cannot read `{rel}` at `{ref}`: git {args[0]} exited {g.returncode}: "
                             f"{g.stderr.decode('utf-8', 'replace').strip()}")
        return g.stdout

    if not read("ls-tree", "--full-tree", sha, "--", rel):
        return None
    return read("show", f"{sha}:{rel}").decode("utf-8")


def git_show_record(ref: str, root=None) -> str | None:
    """The record's text at `ref`, None when that commit holds none; raises when `ref` is not a commit."""
    return _git_show(ref, RECORD_REL, root)


def _status_token(status: str) -> str:
    return (status.split() or [""])[0]


def _token_counts(text: str, pending) -> dict:
    """Per value, the rows outside `pending` whose Status cell's first token is that value; plus `pending`."""
    out = {v: 0 for v in _V.STATUSES}
    for row in classify_rows(text):
        tok = _status_token(row["status"])
        if str(row["num"]) not in pending and tok in out:
            out[tok] += 1
    out["pending"] = len(pending)
    return out


def _row_index(lines: list[str]) -> dict[int, int]:
    return {n: i for i, n in ((i, _row_number(l, i + 1)) for i, l in enumerate(lines)) if n is not None}


def migrate(text: str, record, landed: bool):
    """PURE. `(text, record)` with every clean row given its word and every other classified row left byte for byte
    in `pending` with its pin. With no record every row is classified; with one, only rows not pending whose first
    token is not a value. Refuses when `landed`: a new row then gets its word from its filer."""
    if landed:
        raise ValueError("the migration has landed: a new row gets its word from its filer")
    needs_owner = _load("goal-tree").legacy_needs_owner
    rec = copy.deepcopy(record) if record is not None else {"build_commit": None, "counts": {}, "pending": {},
                                                            "asks": {}, "decided": {}}
    pending = dict(rec["pending"])
    lines = text.split("\n")
    at = _row_index(lines)
    for row in classify_rows(text):
        key = str(row["num"])
        if record is not None and (key in pending or _status_token(row["status"]) in _V.STATUSES):
            continue
        line = lines[at[row["num"]]]
        if reasons(row, needs_owner):
            pending[key] = row_pin(line)
            continue
        lines[at[row["num"]]] = migrate_line(line, classify(row["status"]), answered=False)
    rec["pending"] = {k: pending[k] for k in sorted(pending, key=int)}
    new = "\n".join(lines)
    rec["counts"] = _token_counts(new, rec["pending"])
    return new, rec


def ask_entries(text: str, record: dict, needs_owner):
    """PURE. `(entries, pins)` for an ask over EXACTLY `record["pending"]`: each row's `owner_entry`, or an entry
    with no reason (listed under `pending, no reason now`). A pending row missing, or whose pin differs, raises."""
    rows = {r["num"]: r for r in classify_rows(text)}
    lines = row_lines(text)
    universe = sorted(int(k) for k in record["pending"])
    entries = []
    for n in universe:
        if n not in lines or row_pin(lines[n]) != record["pending"][str(n)]:
            raise ValueError(f"backlog #{n} is pending and its line is missing or differs from its pin")
        entries.append(entry_of(rows[n], needs_owner))
    return entries, {k: record["pending"][k] for k in record["pending"]}


def entry_of(row: Row, needs_owner) -> dict:
    """PURE. A pending row's entry on an ask: its `owner_entry`, or an entry with no reason (listed under `pending,
    no reason now`)."""
    return owner_entry(row, needs_owner) or {
        "num": row["num"], "section": row["section"], "reasons": [], "first_word": first_word(row["status"]),
        "proposed": "done" if row["closed"] else "open", "needs_item": False, "proposed_item": None,
        "status_head": _neutral(row["status"][:80])}


def register_ask(record: dict, path, pins: dict) -> dict:
    """PURE. The record with `pins` APPENDED as the last ask under `norm_ask_path(path)`. Refuses a path already
    registered, and a pin that differs from its row's `pending` pin."""
    p = norm_ask_path(path)
    if p in record["asks"]:
        raise ValueError(f"`{p}` is already a registered ask: an ask is only ever appended")
    for k, pin in pins.items():
        if record["pending"].get(k) != pin:
            raise ValueError(f"backlog #{k}: the ask's pin differs from its `pending` pin")
    rec = copy.deepcopy(record)
    rec["asks"][p] = dict(pins)
    return rec


NO_STATUS = ("no Status cell", "none")                # what `_now` reads from a line with too few cells


def _now(line: str) -> tuple[str, str]:
    """PURE, and never raises. `(status token, item lead)` a row's line reads now: its Status cell's first token, and
    the severity glyph its Item cell leads with (`none` when it leads with no glyph). A line with too few cells to
    hold both reads `NO_STATUS` (backlog #990)."""
    cells = _cells(line)
    if len(cells) < 3:
        return NO_STATUS
    item = line[cells[1][0]:cells[1][1]].lstrip()
    return _status_token(line[cells[-1][0]:cells[-1][1]]), next((g for g in SEVERITY_GLYPHS if item.startswith(g)),
                                                                "none")


# The one written recovery for a correction before the merge (plain B): said by the ask, the page, the gate and a
# refused `--apply --base`, from this one string. It is NARROW (S2a r5, C5-1): only the rows the gate names go back,
# so another ask's decision, an unrelated edit and the `asks` map (C5-3: an ask registered in this PR) all survive.
# `recover` below performs it; the self-test and the page's property run (P9) call that one function.
_MERGE_BASE = "$(git merge-base HEAD origin/master)"
RECOVERY_TEXT = (
    "for each row the gate names, and only those rows: replace that row's line in `docs/backlog.md` with its line "
    f"in `git show {_MERGE_BASE}:docs/backlog.md` (the PR's merge base), and in "
    "`scripts/backlog-status-migration.json` delete that row's `decided` entry and put back its `pending` entry, "
    f"pin and all, from `git show {_MERGE_BASE}:scripts/backlog-status-migration.json`, leaving `asks` and every "
    "other entry untouched — the restore replaces the row's WHOLE line, so before it copy any change to that line "
    f"other than its answer (`git diff {_MERGE_BASE} -- docs/backlog.md` shows it), and make each copied change again "
    "after the `--apply`; then run `python3 scripts/backlog_status.py --apply --ask <its ask>` again")
DELETED_DECIDED_TEXT = ("a row decided in this PR and since deleted from `docs/backlog.md` needs no word: delete its "
                        "`decided` entry in `scripts/backlog-status-migration.json` (as a deleted pending row leaves "
                        "`pending`)")


def recover(base_text: str, base_record: dict, text: str, record: dict, keys) -> tuple[str, dict]:
    """PURE. RECOVERY_TEXT performed, the `--apply` step left to the caller: `(text, record)` with each row in `keys`
    (row numbers, as strings or ints) given its line from `base_text` and moved from `decided` back to `pending` with
    its pin from `base_record`. Every other line, every other record entry and `asks` are untouched. A key the base
    does not hold as a pending row, or that is in neither text, RAISES: the gate never names such a row."""
    lines = text.split("\n")
    at = _row_index(lines)
    base_rows = row_lines(base_text)
    rec = copy.deepcopy(record)
    for k in map(str, keys):
        if k not in base_record["pending"] or int(k) not in base_rows or int(k) not in at:
            raise ValueError(f"backlog #{k}: not a base pending row with a line in both files — not recoverable")
        lines[at[int(k)]] = base_rows[int(k)]
        rec["decided"].pop(k, None)
        rec["pending"][k] = base_record["pending"][k]
    return "\n".join(lines), rec

STATES = ("unlisted", "gone", "decided", "superseded", "moved", "ready", "waiting")


def decision(answers: Answers, num: int) -> tuple[str | None, str | None]:
    """PURE. `(value | None, item | None)` an ask's answer lines give row `num`: the LATER line wins per field, and
    an ✎ Other… leaves its field undecided."""
    return answers.values.get(num), answers.items.get(num)


def needs_item_fn(rows: dict, needs_owner):
    """PURE. `needs_item(num) -> bool` over `rows` (`{num: Row}`): the row's reasons include the item reason."""
    return lambda num: num in rows and ITEM_REASON in reasons(rows[num], needs_owner)


def row_states(text: str, record: dict, ask_path: str, ask_text: str, needs_item) -> tuple[dict, Answers]:
    """PURE given `needs_item(num) -> bool`, and TOTAL: `({num: state}, answers)` for every row the ask lists and
    every row an answer line names, a row whose line has too few cells included. Two refusals are `row_lines`' own, a
    row number seen twice and one too long to be a number. The rest are the caller's, about `record`: an ask it does
    not register, and a key of an ask that is not a row number or has too many digits for `int()`. The ask's
    jurisdiction over a row ENDS when `--apply` writes it (Phase 6, `docs/reviews/architecture-review-2026-12-17-backlog-status-answer-protocol.md`). First match wins:

      unlisted    the ask does not list the row                                   never written
      gone        the row has no line in the file                                 never written
      decided     the row is not pending (this ask or another decided it)         never written
      superseded  pending, and a LATER ask lists it                               never written
      moved       pending, and its line no longer has the pin this ask recorded,  never written
                  or has too few cells to be a row (an ask lists only rows it read)
      ready       pending, pinned, a value, and an item where one is needed       WRITTEN by `apply`
      waiting     pending, pinned, anything else (nothing, a half, or an Other)   never written

    Each state carries `value`, `item` (`decision`), `other`, `item_other`, `reads` (`_now` of the row's line, or
    None), `by` (the ask that decided it, or the later ask that lists it) and `needs_item` (ready/waiting only)."""
    answers = read_answers(ask_text)
    lines = row_lines(text)
    listed = record["asks"][ask_path]
    order = list(record["asks"])
    later = order[order.index(ask_path) + 1:]
    named = set(answers.values) | set(answers.items) | set(answers.others) | set(answers.item_others)
    out: dict[int, dict] = {}
    for num in sorted({int(k) for k in listed} | named):
        key = str(num)
        value, item = decision(answers, num)
        s = {"value": value, "item": item, "other": answers.others.get(num),
             "item_other": answers.item_others.get(num), "reads": _now(lines[num]) if num in lines else None,
             "by": record["decided"].get(key), "needs_item": False}
        if key not in listed:
            s["state"] = "unlisted"
        elif num not in lines:
            s["state"] = "gone"
        elif key not in record["pending"]:
            s["state"] = "decided"
        elif any(key in record["asks"][p] for p in later):
            s["state"] = "superseded"
            s["by"] = next(p for p in reversed(later) if key in record["asks"][p])
        elif row_pin(lines[num]) != listed[key] or s["reads"] == NO_STATUS:
            s["state"] = "moved"
        else:
            s["needs_item"] = bool(needs_item(num))
            s["state"] = "ready" if value is not None and (item is not None or not s["needs_item"]) else "waiting"
        out[num] = s
    return out, answers


def report_line(num: int, s: dict) -> str:
    """PURE. One sentence for row `num` in state `s`, stating only what is READ — the state, the token the row's
    line reads, the answer lines — never a cause. "" for a waiting row with nothing to say."""
    v, st = s["value"], s["state"]
    if st == "unlisted":
        return f"backlog #{num}: not written, this ask does not list it"
    if st == "gone":
        return f"backlog #{num}: not written, the row is not in the file"
    if st == "decided":
        return f"backlog #{num}: decided; reads {s['reads'][0]}"
    if st == "superseded":
        return f"backlog #{num}: not written, asked again in {s['by']}"
    if st == "moved":
        return f"backlog #{num}: not written, its line changed since the ask"
    if st == "waiting":
        missing = [f for f, have in (("value", v is not None), ("item", s["item"] is not None or not s["needs_item"]))
                   if not have]
        words = [f"{c} other: {w}" for c, w in (("status", s["other"]), ("item", s["item_other"])) if w]
        if v is None and s["item"] is None and not words:
            return ""
        return f"backlog #{num}: waiting, no {' and no '.join(missing)} yet" + (f" ({'; '.join(words)})" if words
                                                                               else "")
    return f"backlog #{num}: {v}"


def closed_early(states: dict, answers: Answers) -> list[int]:
    """PURE. The rows a CLOSED ask leaves not decided (R2-CX-M2): its `waiting` rows. The ask store's closing rule is
    its own and is not changed; such an ask is recovered by APPENDING a new ask, the follow-up (`--ask --followup`).
    Empty while the ask is open."""
    return sorted(n for n, s in states.items() if s["state"] == "waiting") if answers.closed else []


def closed_early_line(ask_path: str, left: list[int]) -> str:
    """PURE. The one loud sentence `apply` and the page both print for a closed ask with rows left."""
    return (f"⛔ CLOSED EARLY — `{ask_path}` carries `## Answer` with {len(left)} listed row(s) not decided "
            f"(backlog #{', backlog #'.join(map(str, left))}). They are still pending and no longer reach NEEDS "
            f"YOU. Recover them with a follow-up ask: python3 scripts/backlog_status.py --ask --followup {ask_path}")


def followup_path(taken, ask_path: str, today: str) -> str:
    """PURE. A NEW ask's path for the follow-up of `ask_path`: `docs/asks/<today>-<slug>-followup[-N].md`, the
    first whose file name is not in `taken` (names already in `docs/asks/` or registered)."""
    m = re.fullmatch(r"docs/asks/[0-9]{4}-[0-9]{2}-[0-9]{2}-([a-z0-9-]+?)(?:-followup(?:-[0-9]+)?)?\.md", ask_path)
    if not m:
        raise ValueError(f"`{ask_path}` is not docs/asks/<YYYY-MM-DD>-<slug>.md")
    n = 1
    while True:
        name = f"{today}-{m.group(1)}-followup{'' if n == 1 else f'-{n}'}.md"
        if name not in taken:
            return f"docs/asks/{name}"
        n += 1


def followup_errors(entries: list[dict], record: dict, read_ask) -> list[str]:
    """PURE given `read_ask(path) -> text | None`. Why a NEW ask over `entries` (the pending rows) would ask a row
    twice: the newest ask listing it is still OPEN (answer it there, or close it), or that ask already holds a
    complete answer not yet applied (run `--apply` on it first). Both are cleared by an append or an apply, never
    blocked for good. Empty for the first ask."""
    out: list[str] = []
    order = list(record["asks"])
    texts: dict[str, str | None] = {}
    for e in entries:
        key = str(e["num"])
        newest = next((p for p in reversed(order) if key in record["asks"][p]), None)
        if newest is None:
            continue
        if newest not in texts:
            texts[newest] = read_ask(newest)
        body = texts[newest]
        if body is None:
            out.append(f"backlog #{key} is listed by `{newest}`, which cannot be read")
            continue
        answers = read_answers(body)
        if not answers.closed:
            out.append(f"backlog #{key} is listed by `{newest}`, which is still open: answer it there, or append "
                       "`## Answer` to close it first")
        elif complete(answers, e["num"], e["needs_item"]):
            out.append(f"backlog #{key} is answered in `{newest}` and not applied: run --apply --ask {newest} first")
    return out


HELD = "⛔ HELD BACK — "                               # the report line of a row `apply` held back (backlog #994)
_HELD_ROW = re.compile("^" + re.escape(HELD) + r"backlog #(\d+):")


def held_back(states: dict, answers: Answers) -> dict[int, list[str]]:
    """PURE. `{num: [sentence, …]}`: the rows `apply` HOLDS BACK (backlog #994) — a row still in this ask's
    jurisdiction (listed and pending: not `unlisted`, `gone` or `decided`) whose LAST line for its status or Item is
    unreadable (`Answers.unread_last`), each such line named, in line order. A bad line for any other row holds
    nothing: it is only reported."""
    out: dict[int, list[str]] = {}
    for (_f, num), sentence in answers.unread_last.items():
        if num in states and states[num]["state"] not in ("unlisted", "gone", "decided"):
            out.setdefault(num, [])
            if sentence not in out[num]:
                out[num].append(sentence)
    return {n: sorted(v, key=lambda x: int(x.split()[1].rstrip(":"))) for n, v in sorted(out.items())}


def held_rows(report: list[str]) -> list[int]:
    """PURE. The rows an `apply` report says were held back, in order, each once — read from `HELD` lines only."""
    return list(dict.fromkeys(int(m.group(1)) for m in map(_HELD_ROW.match, report) if m))


def apply(text: str, record: dict, ask_path, ask_text: str):
    """PURE. `(text, record, report)`: one REGISTERED ask's `ready` rows (`row_states`) written with
    `migrate_line(..., answered=True)` and moved to `decided`; no row in any other state is written — PENDING rows
    only (plain B, `docs/reviews/architecture-review-2026-12-17-backlog-status-answer-protocol.md` §"Stop condition
    and pre-agreed retreat"): a correction before the merge is RECOVERY_TEXT. A deleted pending row leaves `pending`. Every line
    `read_answers` could not read is reported first, one `report_line` per row with something to say follows, and a
    closed ask with rows left is reported LOUDLY last (`closed_early_line`).

    PER ROW, it HOLDS BACK (backlog #994) every row `held_back` names — a listed pending row whose LAST line for its
    status or Item is unreadable: that row is NOT written and stays pending, one `HELD` line per unreadable line
    says so and how to clear it (append one valid line for the row), and every other ready row is written as usual
    (`apply_main` then exits 2). An unreadable line a later valid line supersedes is only reported. An answer that
    leaves its Item half missing is NOT held: it is a partial answer, `waiting`, completed by a later visit (by
    design, the branch's partial-answer behaviour)."""
    path = norm_ask_path(ask_path)
    if path not in record["asks"]:
        raise ValueError(f"`{path}` is not a registered ask — an ask is registered by `--ask --write`, which "
                         "records its rows and pins")
    rec = copy.deepcopy(record)
    lines = text.split("\n")
    at = _row_index(lines)
    rows = {r["num"]: r for r in classify_rows(text)}
    needs_owner = _load("goal-tree").legacy_needs_owner
    states, answers = row_states(text, record, path, ask_text, needs_item_fn(rows, needs_owner))
    report: list[str] = [f"⚠ NOT READ — {p}" for p in answers.problems]
    held = held_back(states, answers)
    for key in list(rec["pending"]):
        if int(key) not in at:
            del rec["pending"][key]
            report.append(f"backlog #{key}: left the pending set, the row is not in the file")
    for num, s in states.items():
        if num in held:
            report.extend(f"{HELD}backlog #{num}: {why} — NOT applied; append one valid line for this row to clear it"
                          for why in held[num])
            continue
        if s["state"] == "ready":
            # An item where none is needed is REPORTED, never refused (an append could not remove it); `migrate_line`
            # uses it only where the Item cell leads with ✅ (the same call `pending_errors` checks).
            if s["item"] is not None and not s["needs_item"]:
                report.append(f"⚠ backlog #{num}: `item {s['item']}` was given where no Item severity is needed; it "
                              "changes the Item cell only if that cell leads with ✅")
            lines[at[num]] = migrate_line(lines[at[num]], (s["value"], s["item"]), answered=True)
            del rec["pending"][str(num)]
            rec["decided"][str(num)] = path
        line = report_line(num, s)
        if line:
            report.append(line)
    left = closed_early(states, answers)
    if left:
        report.append(closed_early_line(path, left))
    return "\n".join(lines), rec, report


def verify(base_text: str, head_text: str, record: dict) -> list[str]:
    """PURE. Decision 8's (i)-(v) over the PR that creates the record, one sentence per violation."""
    out: list[str] = []
    base, head = row_lines(base_text), row_lines(head_text)
    base_rows = classify_rows(base_text)
    closed = {r["num"]: r["closed"] for r in base_rows}
    # The pending set is EXACTLY the rows the migration's own classifier (`reasons`) gives a reason, read
    # independently of the record: a clean row in `pending`, or a reasoned row with a word, is a violation.
    needs_owner = _load("goal-tree").legacy_needs_owner
    owed = {str(r["num"]) for r in base_rows if reasons(r, needs_owner)}
    for k in sorted(owed ^ set(record["pending"]), key=int):
        why = ("pending, and the migration gives it no reason" if k in record["pending"]
               else "given a reason by the migration, and is not pending")
        out.append(f"backlog #{k} is {why}")
    # A pending row is read as pending by its NUMBER here, whatever its line: a pending line that changed is the
    # violation reported below, never a refusal from the strict parser (backlog #471 Task 5, found by the probe).
    with bound_pending({n: row_pin(head[n]) for n in map(int, record["pending"]) if n in head}):
        state = {r["num"]: r["state"] for r in _parsed(head_text)}
    for n in sorted(set(base) | set(head)):
        if n not in head or n not in base:
            out.append(f"backlog #{n} is {'added' if n in head else 'deleted'}: the creating PR adds and deletes "
                       "no row")
            continue
        if str(n) in record["pending"]:
            if head[n].rstrip() != base[n].rstrip():
                out.append(f"backlog #{n} is pending and its line differs from the base")
            continue
        word = state.get(n)
        try:
            want = migrate_line(base[n], word, answered=False) if word else None
        except ValueError:
            want = None
        if want is None or head[n].rstrip() != want.rstrip():
            out.append(f"backlog #{n} gained a word but its line is not the base line with that word written in")
        if (word == "done") != closed[n]:
            out.append(f"backlog #{n} reads `{word}` but the base reads it {'closed' if closed[n] else 'open'}")
    have = {v: 0 for v in _V.STATUSES}
    for n, w in state.items():
        if w in have:
            have[w] += 1
    have["pending"] = len(record["pending"])
    for v, c in have.items():
        if record["counts"].get(v) != c:
            out.append(f"the count of `{v}` is {c} in the file and {record['counts'].get(v)} in the record")
    return out


def _read_ask_file(path: str) -> str | None:
    f = _V.ROOT / path
    return f.read_text(encoding="utf-8") if f.is_file() else None


def pending_errors(text: str, record, base_text=NO_BASE, base_record=None, read_ask=_read_ask_file) -> list[str]:
    """PURE given `read_ask` (an ask path's text, or None). Decision 10's six clauses. `base_text` is `NO_BASE` for
    the every-run clauses alone; a base `docs/backlog.md` that cannot be read (None) RAISES; `base_record` None
    with a base means the base has no record (the `FIRST_RECORD` sentence)."""
    has_base = base_text is not NO_BASE
    if has_base and base_text is None:
        raise ValueError("the base's docs/backlog.md cannot be read: NOT CHECKED")
    if record is None:
        return ["the base has a migration record and this tree has none"] if has_base and base_record else []
    out: list[str] = []
    rows = row_lines(text)
    for key, pin in record["pending"].items():
        if int(key) not in rows:
            out.append(f"backlog #{key} is pending and no longer in the file: remove it from `pending` in this PR "
                       "— a deleted row needs no word")
        elif row_pin(rows[int(key)]) != pin:
            out.append(f"backlog #{key} is pending and its line changed: a pending row changes only by --apply of "
                       "its answer — revert the edit, or delete the row")
    for key, path in record["decided"].items():
        body = read_ask(path)
        if body is None:
            out.append(f"backlog #{key} is decided by `{path}`, which does not exist")
        elif key not in record["asks"].get(path, {}) or int(key) not in answered_rows(body):
            out.append(f"backlog #{key} is decided by `{path}`, which does not list or answer it")
    for key in sorted(set(record["pending"]) & set(record["decided"]), key=int):
        out.append(f"backlog #{key} is both pending and decided")
    if not has_base:
        return out
    if base_record is None:
        return out + [FIRST_RECORD]
    bp, hp = base_record["pending"], record["pending"]
    for key, pin in hp.items():
        if bp.get(key) != pin:
            out.append(f"backlog #{key} is pending here and not, with this pin, on the base: the pending set only "
                       "shrinks")
    ba, ha = base_record["asks"], record["asks"]
    if list(ha.items())[:len(ba)] != list(ba.items()):
        out.append(APPENDED_ONLY)
    order = list(ba) + [p for p in ha if p not in ba]
    maps = {**{p: ha[p] for p in ha}, **ba}
    base_rows = row_lines(base_text)
    departed = []
    for key in sorted(set(bp) - set(hp), key=int):
        if int(key) not in rows:
            continue
        departed.append(key)
        path = record["decided"].get(key)
        newest = next((p for p in reversed(order) if key in maps.get(p, {})), None)
        body = read_ask(path) if path else None
        answers = read_answers(body) if body is not None else Answers({}, {})
        ok = (path is not None and path == newest and maps[path].get(key) == bp[key]
              and int(key) in base_rows and row_pin(base_rows[int(key)]) == bp[key] and int(key) in answers.values)
        if ok:
            try:
                ok = rows[int(key)] == migrate_line(base_rows[int(key)], answers[int(key)], answered=True)
            except ValueError:                       # an answer its pinned line cannot take (N3): not its answer
                ok = False
        if not ok:
            # S2a r6 (R6-2): a LATER registered ask that lists the row decides it now — re-applying the old deciding
            # ask would skip the row (superseded) and leave its base line with the gate green, so the newest is named.
            later = (f", and a later ask, `{newest}`, lists this row and decides it now"
                     if path is not None and newest is not None and newest != path else "")
            out.append(f"backlog #{key} left `pending` but its line is not its answer applied to its pinned line"
                       f"{later} — {RECOVERY_TEXT} (python3 scripts/backlog_status.py --apply --ask "
                       f"{newest or path or '<its ask>'})")
    bd, hd = base_record["decided"], record["decided"]
    if any(hd.get(k) != v for k, v in bd.items()) or sorted(set(hd) - set(bd), key=int) != departed:
        # The same condition as before r5; its sentence now carries what to do for the one case the narrow recovery
        # does not reach (S2a r5 fold: the whole-file restore had masked it): a row decided in this PR, then deleted.
        out.append("the record's decided rows are not the base's plus exactly the rows that left `pending` by an "
                   "answer — " + DELETED_DECIDED_TEXT)
    return out


def fixture_collisions(text: str, record, sources: dict) -> list[str]:
    """PURE. Every source (path -> bytes) holding a pending row's line `L` (trailing white space stripped) or its
    double-quoted literal body `J` (`json.dumps(L, ensure_ascii=False)[1:-1]`), one sentence each."""
    if record is None:
        return []
    rows = row_lines(text)
    out: list[str] = []
    for key in sorted(record["pending"], key=int):
        if int(key) not in rows:
            continue
        L = rows[int(key)].rstrip()
        J = json.dumps(L, ensure_ascii=False)[1:-1]
        for path in sorted(sources):
            if L.encode("utf-8") in sources[path] or J.encode("utf-8") in sources[path]:
                out.append(f"`{path}` holds the text of pending backlog #{key}'s line: a fixture must not copy a "
                           "real pending row — change any byte of it")
    return out


def scan_sources(root: pathlib.Path) -> dict[str, bytes]:
    """Decision 11's scan scope: every file under `root/scripts/`, recursively, but the record, any `__pycache__/`
    and `scripts/vendor/`, as bytes, keyed by its repo-relative POSIX path."""
    out: dict[str, bytes] = {}
    for f in sorted((root / "scripts").rglob("*")):
        rel = f.relative_to(root).as_posix()
        if (not f.is_file() or rel == RECORD_REL or "__pycache__" in f.relative_to(root).parts
                or rel.startswith("scripts/vendor/")):
            continue
        out[rel] = f.read_bytes()
    return out


def _backlog() -> pathlib.Path:
    b = _V.ROOT / "docs/backlog.md"
    print(f"backlog: {b.resolve()}")
    return b


def _head_record():
    return load_record(_V.RECORD_PATH) if _V.RECORD_PATH.exists() else None


def _save_record(rec: dict) -> None:
    _V.RECORD_PATH.write_text(json.dumps(rec, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def check_main(base: str | None) -> int:
    """`--check [--base REF]`: Decision 10's gate, then the fixture-collision scan (Decision 11)."""
    text = _backlog().read_text(encoding="utf-8")
    record = _head_record()
    base_text, base_record = NO_BASE, None
    if base:
        b = git_show_record(base)
        base_record = json.loads(b, object_pairs_hook=_no_repeat) if b is not None else None
        base_text = _git_show(base, "docs/backlog.md")
    if record is None and base_record is None:
        print(NO_RECORD)
        return 0
    errs = pending_errors(text, record, base_text, base_record)
    if FIRST_RECORD in errs:
        print(FIRST_RECORD)
        errs.remove(FIRST_RECORD)
    errs += fixture_collisions(text, record, scan_sources(_V.ROOT))
    for e in errs:
        print(f"  ✗ {e}")
    print(f"{len(errs)} problem(s)")
    return 1 if errs else 0


def verify_main(base: str) -> int:
    """`--verify --base REF`: Decision 8's count pin, on the PR whose base has no record."""
    text = _backlog().read_text(encoding="utf-8")
    record = _head_record()
    if record is None:
        print(NO_RECORD)
        return 0
    if git_show_record(base) is not None:
        print("not a migration PR")
        return 0
    errs = verify(_git_show(base, "docs/backlog.md") or "", text, record)
    for e in errs:
        print(f"  ✗ {e}")
    print(f"{len(errs)} problem(s)")
    return 1 if errs else 0


def _reread_counts(text: str, pending) -> dict:
    """The per-value counts the page parser reads from `text` under `pending`'s pins, plus the pending count."""
    with bound_pending(pending):
        rows = _parsed(text)
    got = {v: sum(1 for r in rows if r["state"] == v) for v in _V.STATUSES}
    got["pending"] = sum(1 for r in rows if r["state"] is None)
    return got


def migrate_main(write: bool, base: str | None) -> int:
    """`--migrate [--write] [--base REF]`: classify, and with `--write` rewrite the backlog and the record, then
    re-read the file under the NEW record's pins; a count that differs restores both files."""
    b = _backlog()
    text = b.read_text(encoding="utf-8")
    record = _head_record()
    if record is not None and not base:
        print("REFUSED — a record exists: --migrate needs --base REF")
        return 2
    new, rec = migrate(text, record, landed_state(git_show_record, base))
    if not write:
        print(json.dumps(rec["counts"], ensure_ascii=False))
        return 0
    rec["build_commit"] = subprocess.run(["git", "-C", str(_V.ROOT), "rev-parse", "HEAD"], capture_output=True,
                                         text=True, check=True).stdout.strip()
    old_record = _V.RECORD_PATH.read_bytes() if _V.RECORD_PATH.exists() else None
    b.write_text(new, encoding="utf-8")
    _save_record(rec)
    got = _reread_counts(b.read_text(encoding="utf-8"), rec["pending"])
    if got != rec["counts"]:
        b.write_text(text, encoding="utf-8")
        if old_record is None:
            _V.RECORD_PATH.unlink()
        else:
            _V.RECORD_PATH.write_bytes(old_record)
        print(f"REFUSED — re-read counts {got} differ from the computed {rec['counts']}: both files restored")
        return 1
    print(json.dumps(rec["counts"], ensure_ascii=False))
    return 0


def ask_main(path: str) -> int:
    """`--ask --write PATH`: an ask over exactly the pending rows, its pins appended to the record."""
    text = _backlog().read_text(encoding="utf-8")
    record = _head_record()
    if record is None:
        print(NO_RECORD)
        return 2
    GT = _load("goal-tree")
    entries, pins = ask_entries(text, record, GT.legacy_needs_owner)
    twice = followup_errors(entries, record, _read_ask_file)
    if twice:
        print("REFUSED — a new ask would ask a row twice; nothing was written:\n  " + "\n  ".join(twice))
        return 2
    rec = register_ask(record, path, pins)
    sha = subprocess.run(["git", "-C", str(_V.ROOT), "rev-parse", "HEAD"], capture_output=True, text=True,
                         check=True).stdout.strip()
    write_ask(_V.ROOT / norm_ask_path(path), ask_text(entries, counts(classify_rows(text), GT.legacy_needs_owner), sha[:9]))
    _save_record(rec)
    print(f"{len(entries)} row(s) asked in {norm_ask_path(path)}")
    return 0


def followup_main(path: str, today: str | None = None) -> int:
    """`--ask --followup PATH`: the recovery of an ask CLOSED with rows left (R2-CX-M2) — a NEW ask, under a name
    not taken (`followup_path`), over the rows still pending; `ask_main` writes it, refusing a row asked twice."""
    import datetime
    p = norm_ask_path(path)
    record = _head_record()
    if record is None:
        print(NO_RECORD)
        return 2
    if p not in record["asks"]:
        print(f"REFUSED — `{p}` is not a registered ask")
        return 2
    text = _backlog().read_text(encoding="utf-8")
    rows = {r["num"]: r for r in classify_rows(text)}
    needs = needs_item_fn(rows, _load("goal-tree").legacy_needs_owner)
    left = closed_early(*row_states(text, record, p, (_V.ROOT / p).read_text(encoding="utf-8"), needs))
    if not left:
        print(f"REFUSED — `{p}` is open, or closed with no row left not decided: there is nothing to follow up")
        return 2
    taken = {f.name for f in (_V.ROOT / "docs/asks").iterdir()} | {posixpath.basename(k) for k in record["asks"]}
    return ask_main(followup_path(taken, p, today or datetime.date.today().isoformat()))


def apply_main(path: str) -> int:
    """`--apply --ask PATH`: one ask's ready (pending) rows written. Rows `apply` held back (backlog #994) are named
    and the call exits 2 AFTER writing the rest — "applied N row(s); held back M — NOT applied"."""
    b = _backlog()
    record = _head_record()
    if record is None:
        print(NO_RECORD)
        return 2
    new, rec, report = apply(b.read_text(encoding="utf-8"), record, path,
                             (_V.ROOT / norm_ask_path(path)).read_text(encoding="utf-8"))
    b.write_text(new, encoding="utf-8")
    _save_record(rec)
    print("\n".join(report))
    held = held_rows(report)
    if held:
        applied = len(set(rec["decided"]) - set(record["decided"]))
        print(f"⛔ --apply applied {applied} row(s); held back {len(held)} — NOT applied (backlog #"
              + ", backlog #".join(map(str, held)) + "): append one valid line for each to clear it")
        return 2
    return 0


def probe_identity() -> int:
    """`--probe-identity` (case 3.22; deleted in Task 7): is this process's module the one `backlog_status`?"""
    _backlog()
    me = sys.modules[__name__]
    GB = _load("gen-backlog-page")
    print("same module: " + ("yes" if sys.modules.get("backlog_status") is me else "no"))
    # Explain wave 2, Task 5b: the generator reads the vocabulary's owner, the object this module reads as `_V`.
    print("same module: " + ("yes" if GB._BS is sys.modules.get("backlog_vocab") is _V else "no"))
    return 0


def owner_list_main(root: pathlib.Path) -> int:
    """`--owner-list`: the counts over HEAD's `docs/backlog.md` in `root`, labelled with that commit. HEAD is
    resolved ONCE to a full commit id and the file is read from that commit (`git show <id>:./docs/backlog.md`),
    so the label and the count come from one object: the working tree is never read, and an uncommitted edit is
    not counted (Phase 6, `docs/reviews/architecture-review-2026-12-15-backlog-status-owner-list.md`). The
    repository is the one `git -C root` resolves — with no `.git` of its own, an enclosing repository's, and
    under `GIT_DIR`, that one's — and the line names the commit whose file it counted. Writes nothing. Refuses
    (rc 2, CANNOT RUN) when HEAD does not resolve, when that commit holds no `docs/backlog.md` (untracked,
    git-ignored or absent), or a backlog it cannot read WHOLE: bytes that are not UTF-8, a parse error, a line
    the parser left unread, no rows at all, or rows that do not reconcile with the file's numbered table lines
    (`row_lines`, read from the text itself, not from the parse)."""
    GT = _load("goal-tree")

    def refuse(why: str) -> int:
        print(f"CANNOT RUN — {why}. NOT CHECKED.")
        return 2

    try:
        r = subprocess.run(["git", "-C", str(root), "rev-parse", "--verify", "HEAD^{commit}"],
                           capture_output=True, text=True, timeout=60)
        if r.returncode != 0:
            return refuse(f"git rev-parse in {root} exited {r.returncode}: {r.stderr.strip()}")
        sha = r.stdout.strip()
        path = f"{sha[:9]}:docs/backlog.md"
        h = subprocess.run(["git", "-C", str(root), "show", f"{sha}:./docs/backlog.md"],
                           capture_output=True, timeout=60)
        if h.returncode != 0:
            return refuse(f"{sha[:9]} holds no docs/backlog.md (git show exited {h.returncode}: "
                          f"{h.stderr.decode('utf-8', 'replace').strip()})")
        raw = h.stdout
    except (OSError, subprocess.SubprocessError) as e:
        return refuse(str(e))
    try:
        text = raw.decode("utf-8")
    except UnicodeDecodeError as e:
        return refuse(f"{path} is not UTF-8: {e}")
    try:
        rows = classify_rows(text)
        numbered = row_lines(text)
    except Unread as e:
        return refuse(str(e))
    except ValueError as e:
        return refuse(f"{path} does not parse: {e}")
    if not rows or sorted(r_["num"] for r_ in rows) != sorted(numbered):
        return refuse(f"{path} has {len(numbered)} numbered table line(s) and the parser read {len(rows)} row(s): "
                      "the backlog was not read whole")
    print(_counts_line(counts(rows, GT.legacy_needs_owner), sha[:9]))
    return 0


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--self-test", action="store_true")
    ap.add_argument("--owner-list", action="store_true",
                    help="print the counts over HEAD's docs/backlog.md, labelled with that commit; writes nothing")
    ap.add_argument("--root", type=pathlib.Path, default=_V.ROOT,
                    help="the checkout whose HEAD's docs/backlog.md is read (default: this one)")
    ap.add_argument("--check", action="store_true",
                    help="the pending-set gate (Decision 10) and the fixture-collision scan (Decision 11)")
    ap.add_argument("--verify", action="store_true", help="the migration PR's count pin (Decision 8); needs --base")
    ap.add_argument("--migrate", action="store_true", help="classify; with --write, rewrite backlog and record")
    ap.add_argument("--write", nargs="?", const=True, default=None,
                    help="with --migrate: write; with --ask: the ask's path")
    ap.add_argument("--ask", nargs="?", const=True, default=None,
                    help="with --write PATH: write an ask over the pending rows; with --apply: the ask's path")
    ap.add_argument("--apply", action="store_true",
                    help="--apply --ask PATH: one ask's ready (pending) rows written")
    ap.add_argument("--followup", default=None,
                    help="--ask --followup PATH: a new ask over the rows a CLOSED ask left not decided")
    ap.add_argument("--base", default=None, help="the base ref (a PR's merge base)")
    ap.add_argument("--probe-identity", action="store_true", help=argparse.SUPPRESS)
    a = ap.parse_args(argv)
    if a.self_test:
        return _self_test()
    if a.owner_list:
        return owner_list_main(a.root)
    try:
        return _command(a, ap)
    except (ValueError, OSError, subprocess.SubprocessError) as e:
        # A command that cannot read what it measures FAILS, loudly: never a quiet pass (rc 2, NOT CHECKED).
        print(f"CANNOT RUN — {e}. NOT CHECKED.")
        return 2


def _command(a, ap) -> int:
    if a.probe_identity:
        return probe_identity()
    if a.check:
        return check_main(a.base)
    if a.verify:
        if not a.base:
            print("REFUSED — --verify needs --base REF")
            return 2
        return verify_main(a.base)
    if a.migrate:
        return migrate_main(a.write is True, a.base)
    if a.apply and a.base:
        print("REFUSED — --apply takes no --base: " + RECOVERY_TEXT)
        return 2
    if a.apply and isinstance(a.ask, str):
        return apply_main(a.ask)
    if a.ask is True and isinstance(a.write, str):
        return ask_main(a.write)
    if a.ask is True and isinstance(a.followup, str):
        return followup_main(a.followup)
    ap.print_help()
    return 2


def _self_test_cases_s2(case) -> None:
    """Task 3's cases (slice S2): the pending set, the migration, an answer applied to its own row, and the gate.
    No binding at entry (Decision 11): a case that needs pending rows binds its own pins."""
    import os
    import tempfile
    import fixture_git
    GB = fixture_git.setup("S2: load gen-backlog-page", lambda: _load("gen-backlog-page"), case)
    GT = fixture_git.setup("S2: load goal-tree", lambda: _load("goal-tree"), case)
    head = ["## Items", "", "| # | Item | Touches | Size | Bundle | Status |", "|---|---|---|---|---|---|"]

    def ln(n, item, status):
        return f"| {n} | {item} | x | S | — | {status} |"

    def tx(*lines):
        return "\n".join(head + list(lines)) + "\n"

    def err(fn):
        try:
            fn()
            return "no error"
        except Exception as e:                                # noqa: BLE001
            return f"{type(e).__name__}: {e}"

    def rec(pending=None, asks=None, decided=None, counts=None):
        return {"build_commit": "x", "counts": counts or {}, "pending": pending or {}, "asks": asks or {},
                "decided": decided or {}}

    def ask(*answers, above=()):
        return "\n".join(["# backlog status", "", *above, "", "## Answer", "", *answers]) + "\n"

    def status_of(line):
        return line[[m.start() for m in GB.CELL_SPLIT.finditer(line)][-2] + 1:].rsplit("|", 1)[0].strip()

    def item_of(line):
        return [c.strip() for c in GB.CELL_SPLIT.split(line)][2]

    A, B, C = "docs/asks/a.md", "docs/asks/b.md", "docs/asks/c.md"
    pin = row_pin

    # 3.1
    case("only lines after the answer heading are answers",
         lambda: read_answers(ask("- backlog #6: parked", above=("- backlog #5: done",))).values, {6: "parked"})

    # 3.2 (S2a r2 fold, R2-CX-H1): nothing the owner writes RAISES — an append can never remove a line, so a refusal
    # would block the ask for good. A repeat: the LATER line wins. A bad line: reported in `problems`, not read.
    def _refusals():
        twice = read_answers("# a\n## Answer\n- backlog #7: open\n- backlog #7: open\n- backlog #7: done\n")
        out = [(twice.values, twice.changes, twice.problems)]
        for bad in ("- backlog #8: closed", "- backlog #9: done; item 🟣", "- backlog #10 done",
                    "  - backlog #11: done"):
            got = read_answers(ask(bad))
            out.append((got.values, got.items, len(got.problems), bad in got.problems[0],
                        "append a corrected line" in got.problems[0]))
        return out

    case("a repeated answer: the later line wins; an unknown value or a malformed line is reported, never raised",
         _refusals, [({7: "done"}, {("status", 7): [(3, "open"), (5, "done")]}, ()),
                     ({}, {}, 1, True, True), ({}, {}, 1, True, True), ({}, {}, 1, True, True),
                     ({}, {}, 1, True, True)])

    # Backlog #995: a number longer than a backlog number has digits is never handed to `int()` (Python refuses to
    # convert more than 4,300 digits). On an answer line it is one more unreadable line, and the rest is applied; on a
    # backlog row it is refused by `Unread`, which names the line and its digits.
    def _long_numbers():
        huge = "9" * 5000
        r14, r15 = ln(14, "🟡 **T**", "BUILT d"), ln(15, "🟢 **U**", "OPEN u")
        p = {"14": pin(r14), "15": pin(r15)}
        body = f"# q\n\n{PROGRESS}\n- backlog #{huge}: open\n- backlog #{huge}: closed\n- backlog #14: done\n"
        got = read_answers(body)
        t, r, rep = apply(tx(r14, r15), rec(p, {A: dict(p)}), A, body)
        return (got.values, [x.split(" is not")[0] for x in got.problems], got.unread_last, answered_rows(body),
                status_of(row_lines(t)[14]), sorted(r["pending"]), sum("NOT READ" in x for x in rep),
                read_answers(ask("- backlog #999999: open")).values)

    case("an answer line naming a number of thousands of digits is reported unread, and the rest is applied",
         _long_numbers, ({14: "done"}, ["line 4", "line 5"], {}, {14}, "done BUILT d", ["15"], 2, {999999: "open"}))

    def _long_row():
        t = tx(ln(14, "🟡 **T**", "BUILT d"), ln("9" * 5000, "🟡 **T**", "BUILT d"))
        want = "Unread: line 6: its row number has 5000 digits, a backlog number has at most 6"
        return [err(fn).startswith(want) for fn in (lambda: row_lines(t), lambda: classify_rows(t),
                                                    lambda: _row_index(t.split("\n")))], list(row_lines(tx(ln(999999, "🟡 **T**", "OPEN"))))

    case("a backlog row whose number has thousands of digits is refused by name, whichever reader meets it",
         _long_row, ([True, True, True], [999999]))

    # checker-lows r1 (CX-1): an ANSWER's leading zeros are not digits of its number, so `#0000001` answers row 1 and the
    # LATER answer still wins; seven digits without a leading zero can be no row and stay unreadable. r2 (CX-1): a ROW's
    # are, so a row padded past six digits is refused by name and never reaches the parser's `int()`.
    def _padded_numbers():
        r1, r15 = ln(1, "🟡 **T**", "BUILT d"), ln(15, "🟢 **U**", "OPEN u")
        p = {"1": pin(r1), "15": pin(r15)}
        body = f"# q\n\n{PROGRESS}\n- backlog #1: open\n- backlog #0000001: done\n- backlog #0000015: opne\n"
        t, r, _rep = apply(tx(r1, r15), rec(p, {A: dict(p)}), A, body)
        long = read_answers(ask("- backlog #1000000: open"))
        refused = []
        for num in ("0000014", "0" * 4301 + "1"):
            padded = tx(ln(num, "🟡 **T**", "BUILT d"))
            want = f"Unread: line 5: its row number has {len(num)} digits, a backlog number has at most 6"
            refused.append([err(fn).startswith(want) for fn in (lambda: row_lines(padded), lambda: classify_rows(padded),
                                                                lambda: _row_index(padded.split("\n")))])
        return (status_of(row_lines(t)[1]), sorted(r["pending"]), answered_rows(body), long.values, len(long.problems),
                refused, list(row_lines(tx(ln("000014", "🟡 **T**", "BUILT d")))))

    case("an answer's number padded with zeros past six digits is its row's, and a backlog row padded so is refused by name",
         _padded_numbers, ("done BUILT d", ["15"], {1, 15}, {}, 1, [[True] * 3] * 2, [14]))

    # 3.2a (backlog #994): `--apply` HOLDS BACK, per row, a pending row this ask lists whose LAST line for its status
    # or its Item is unreadable — that row is not written and stays pending, every other ready row IS written, and
    # `main` exits 2 naming each held line. A later valid line for that row and field clears it (the ask only grows,
    # so a hold must be clearable by one append). A bad line for a row that is gone, decided or unlisted never holds.
    @contextlib.contextmanager
    def _temp_world(root, rp):
        """The repository root and the record path rebound IN THE OWNER (`_V`, explain wave 2 Task 5b) for the body,
        restored on exit: this module and the vocabulary then read one temporary repository."""
        saved = _V.ROOT, _V.RECORD_PATH
        _V.ROOT, _V.RECORD_PATH = root, rp
        try:
            yield
        finally:
            _V.ROOT, _V.RECORD_PATH = saved

    def _apply_cli(text, record, ask_text):
        """`main(["--apply", "--ask", A])` over a temp repository: `(rc, backlog after, record after, stdout)`."""
        with tempfile.TemporaryDirectory() as td:
            root = pathlib.Path(td).resolve()
            (root / "docs/asks").mkdir(parents=True)
            bl, rp = root / "docs/backlog.md", root / "record.json"
            bl.write_text(text, encoding="utf-8")
            (root / A).write_text(ask_text, encoding="utf-8")
            rp.write_text(json.dumps(record, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
            out = io.StringIO()
            with _temp_world(root, rp), contextlib.redirect_stdout(out):
                rc = main(["--apply", "--ask", A])
            return rc, bl.read_text(encoding="utf-8"), json.loads(rp.read_text(encoding="utf-8")), out.getvalue()

    # Behaviour 7 of explain wave 2 Task 5b (regression): the temporary repository is ONE world — the record this module
    # writes is the one the vocabulary reads back, and an absolute ask path inside it comes back relative to it.
    def _one_world():
        with tempfile.TemporaryDirectory() as td:
            root = pathlib.Path(td).resolve()
            rp = root / "record.json"
            written = rec({"3": "aaaaaaaaaaaa"})
            with _temp_world(root, rp):
                _save_record(written)
                return (_head_record() == written, norm_ask_path(str(root / "docs/asks/x.md")),
                        norm_ask_path(str(root / "docs/asks/sub/y.md")))

    case("the temporary repository is one world: the record read back, an absolute ask path made relative",
         _one_world, (True, "docs/asks/x.md", "docs/asks/sub/y.md"))

    r_plain, r_other, r_stacked = ln(14, "🟡 **T**", "BUILT d"), ln(15, "🟢 **U**", "OPEN u"), ln(11, "✅ **S**", "BUILT")
    r_pins = {"14": pin(r_plain), "15": pin(r_other), "11": pin(r_stacked)}
    r_text, r_rec = tx(r_plain, r_other, r_stacked), rec(dict(r_pins), {A: dict(r_pins)})
    clear = "append one valid line for this row to clear it"

    def _row(t, n):
        return row_lines(t).get(n)

    def _held_status():
        held = (f"# q\n\n{PROGRESS}\n- backlog #14: done\n- backlog #14: closed\n- backlog #15: parked\n"
                "- backlog #11: done; item 🟡\n- backlog #11:\n")
        rc, t, r, out = _apply_cli(r_text, r_rec, held)
        return (rc, _row(t, 14) == r_plain, _row(t, 11) == r_stacked, status_of(_row(t, 15)).split()[0],
                sorted(r["pending"]), sorted(r["decided"]), "line 5" in out, "line 8" in out, out.count(clear),
                "applied 1 row(s); held back 2 — NOT applied" in out)

    case("apply holds back a row whose last status line is unreadable or unparseable, and writes the other ready row",
         _held_status, (2, True, True, "parked", ["11", "14"], ["15"], True, True, 2, True))

    def _held_item():
        glyph = f"# q\n\n{PROGRESS}\n- backlog #11: done; item 🟡\n- backlog #11: item 🟣\n- backlog #14: done\n"
        cross = f"# q\n\n{PROGRESS}\n- backlog #11: done; item 🟡\n- backlog #11: closed\n- backlog #11: item 🟠\n"
        rc, t, r, out = _apply_cli(r_text, r_rec, glyph)
        t2, r2, rep2 = apply(r_text, r_rec, A, cross)
        return (rc, _row(t, 11) == r_stacked, sorted(r["decided"]), "line 5" in out and clear in out,
                _row(t2, 11) == r_stacked, "11" in r2["pending"], sum("line 5" in x and clear in x for x in rep2))

    case("apply holds back a row whose last Item line has an unknown glyph; an Item line does not clear a bad status",
         _held_item, (2, True, ["14"], True, True, True, 1))

    def _later_valid_clears():
        fixed = (f"# q\n\n{PROGRESS}\n- backlog #14: closed\n- backlog #14: done\n- backlog #15:\n- backlog #15: parked\n"
                 "- backlog #11: done; item x\n- backlog #11: done; item 🟡\n")
        rc, t, r, out = _apply_cli(r_text, r_rec, fixed)
        return (rc, sorted(r["decided"]), out.count("⚠ NOT READ"), clear in out,
                [status_of(_row(t, n)).split()[0] for n in (14, 15, 11)])

    case("an unreadable line followed by a valid line for the same row and field applies, and is still reported",
         _later_valid_clears, (0, ["11", "14", "15"], 3, False, ["done", "parked", "done"]))

    def _page_reports():
        PG = _load("gen-status-ask-page")
        body = f"# q\n\n{PROGRESS}\n- backlog #14: done\n- backlog #14: closed\n- backlog #15:\n"
        got = read_answers(body)
        entries, rows, answers = PG.gather(r_text, r_rec, A, body, lambda row: False)
        frag = PG.fragment(A, entries, rows, answers)
        return len(got.problems), "line 5" in frag and "line 6" in frag

    case("the read side and the page REPORT an unreadable last line, and never raise", _page_reports, (2, True))

    def _gone_never_holds():
        t = tx(r_plain, r_other)                                       # row 11 deleted; 15 decided; 16 never listed
        r = rec({"14": r_pins["14"], "11": r_pins["11"]}, {A: dict(r_pins)}, {"15": A})
        body = (f"# q\n\n{PROGRESS}\n- backlog #14: done\n- backlog #11: closed\n- backlog #15: closed\n"
                "- backlog #16: closed\n")
        rc, t2, r2, out = _apply_cli(t, r, body)
        return rc, status_of(_row(t2, 14)).split()[0], sorted(r2["decided"]), clear in out, out.count("⚠ NOT READ")

    case("a bad last line for a row that is gone, decided or unlisted holds nothing back",
         _gone_never_holds, (0, "done", ["14", "15"], False, 3))

    # 3.2b (S2a r1 fold, R1-CX-H1 / R1-CL-M2): answers APPENDED over three visits under the progress heading.
    def _parts():
        stacked = ln(11, "✅ **T**", "BUILT")
        p = {"11": pin(stacked)}
        r = rec(p, {A: dict(p)})
        v1 = "\n".join(["# q", "- backlog #11: parked", "", PROGRESS, "", "- backlog #11: done"]) + "\n"
        v2 = v1 + "- backlog #11: item 🟡\n"
        v3 = v2 + "- backlog #11: done; item 🟡\n"                   # a repeat that agrees is one answer
        t1, r1, rep1 = apply(tx(stacked), r, A, v1)
        t2, r2, rep2 = apply(t1, r1, A, v2)
        t3, _r3, rep3 = apply(t2, r2, A, v3)
        clash = read_answers(v2 + "- backlog #11: item 🟠\n")                 # the later line wins (R2-CX-H1)
        more = read_answers(v1 + "- backlog #12: other ask me again later\n- word map: change the word map first\n"
                            "- word map: change the word map first\n")
        return (rep1, r1["decided"], rep2, r2["decided"], rep3, t3 == t2,
                (clash.items, clash.changes, clash.problems),
                more.others, more.word_map, sorted(more.values),
                [(x[1]["decided"], x[2]) for x in [apply(tx(stacked), r, A, f"# q\n\n{PROGRESS}\n- backlog #11: item 🟡\n")]])

    case("a row's answer may arrive in parts over several visits, merged per field", _parts,
         (["backlog #11: waiting, no item yet"], {}, ["backlog #11: done"], {"11": A},
          ["backlog #11: decided; reads done"], True, ({11: "🟠"}, {("item", 11): [(7, "🟡"), (8, "🟠")]}, ()),
          {12: "ask me again later"},
          "change the word map first", [11], [({}, ["backlog #11: waiting, no value yet"])]))

    # 3.2c (R1-CL-m1): ONE closing rule — the ask store's `answer_line`, read through it, never a second copy.
    def _one_boundary():
        CS = _load("check-ask-store")
        trailing = "# q\n\n## Answer \n- backlog #6: open\n"
        fenced = "# q\n\n```\n## Answer\n- backlog #6: open\n```\n"
        progress_fence = f"# q\n\n{PROGRESS}\n\n```\n- backlog #7: open\n```\n- backlog #8: done\n"
        return ((CS.answered(trailing), read_answers(trailing).values, answered_rows(trailing)),
                (CS.answered(fenced), read_answers(fenced).values),
                (CS.answered(progress_fence), read_answers(progress_fence).values, answered_rows(progress_fence)))

    case("answers are read where the ask store closes the ask, and a progress heading leaves it open", _one_boundary,
         ((True, {6: "open"}, {6}), (False, {}), (False, {8: "done"}, {8})))

    # 3.2d (Phase 6, plain B): the ask's jurisdiction over a row ENDS when `apply` writes it. A later answer line is
    # NOT written over a decided row; a hand edit after the apply is never overwritten — `apply` decides PENDING rows
    # only. The decided report says only what the row reads. An Other as the latest answer writes nothing.
    def _later_wins():
        plain, stacked = ln(14, "🟡 **T**", "BUILT d"), ln(11, "✅ **T**", "BUILT")
        p = {"14": pin(plain), "11": pin(stacked)}
        base_r, base_t = rec(p, {A: dict(p)}), tx(plain, stacked)
        v1 = f"# q\n\n{PROGRESS}\n- backlog #14: done\n- backlog #11: done; item 🟡\n"
        t1, r1, _rep = apply(base_t, base_r, A, v1)
        v2 = v1 + "- backlog #14: open\n- backlog #11: item 🟠\n"
        t2, r2, rep2 = apply(t1, r1, A, v2)
        t3 = t1.replace("| done BUILT d |", "| parked BUILT d |").replace("**T**", "**Manual edit**")
        t4, r4, rep4 = apply(t3, r1, A, v2)
        return (t2 == t1, r2 == r1, rep2, t4 == t3, r4 == r1, rep4,
                apply(t1, r1, A, v1 + "- backlog #14: other ask me later\n")[2])

    case("a decided row is not written by a later answer line, nor over a hand edit of any cell", _later_wins,
         (True, True, ["backlog #11: decided; reads done", "backlog #14: decided; reads done"], True, True,
          ["backlog #11: decided; reads done", "backlog #14: decided; reads parked"],
          ["backlog #11: decided; reads done", "backlog #14: decided; reads done"]))

    # 3.2d3 (Phase 6, N3 + N4; plain B): the gate over a pre-merge correction. A later answer line after the apply
    # leaves the row unlike its latest answer: the gate is RED and names the written recovery (RECOVERY_TEXT), and
    # following it — `recover` (the named row's base line and pending pin back), `--apply` again — makes it green. An
    # answer its pinned line cannot take (an ✅ Item with no item given) is a red sentence, never a raise.
    def _gate_correction():
        plain = ln(14, "🟡 **T**", "BUILT d")
        p = {"14": pin(plain)}
        base_t, base_r = tx(plain), rec(p, {A: dict(p)})
        v1 = f"# q\n\n{PROGRESS}\n- backlog #14: done\n"
        t1, r1, _rep = apply(base_t, base_r, A, v1)
        v2 = v1 + "- backlog #14: open\n"
        stale = pending_errors(t1, r1, base_t, base_r, read_ask=lambda _p: v2)
        t2, r2, _rep2 = apply(*recover(base_t, base_r, t1, r1, ["14"]), A, v2)   # the recovery, then apply again
        fixed = pending_errors(t2, r2, base_t, base_r, read_ask=lambda _p: v2)
        stacked = ln(11, "✅ **T**", "BUILT")
        q = {"11": pin(stacked)}
        no_item = f"# q\n\n{PROGRESS}\n- backlog #11: done\n"
        head = tx(ln(11, "🟡 **T**", "done BUILT"))
        n3 = err(lambda: pending_errors(head, rec({}, {A: dict(q)}, {"11": A}), tx(stacked), rec(q, {A: dict(q)}),
                                        read_ask=lambda _p: no_item))
        return ([RECOVERY_TEXT in x and "--apply --ask docs/asks/a.md)" in x for x in stale], fixed,
                status_of(row_lines(t2)[14]), n3 == "no error", "not its answer applied" in str(
                    pending_errors(head, rec({}, {A: dict(q)}, {"11": A}), tx(stacked), rec(q, {A: dict(q)}),
                                   read_ask=lambda _p: no_item)))

    case("a pre-merge correction reds the gate with its written recovery, which greens it; an untakeable answer "
         "never raises", _gate_correction, ([True], [], "open BUILT d", True, True))

    # S2a r5 (C5-1, BLOCKER): the written recovery is NARROW. Two asks applied in one PR and an unrelated row edited
    # by hand; a correction appended to ask A reds the gate. Following the text — `recover` over exactly the rows the
    # red sentences name, then `--apply --ask A` — corrects A's row and keeps B's decision AND the hand edit. A
    # whole-file restore (the r4 text) loses both and leaves the gate green.
    def _recovery_keeps_others():
        r14, r15, r16 = ln(14, "🟡 **T**", "BUILT d"), ln(15, "🟡 **T**", "BUILT e"), ln(16, "🟡 **T**", "BUILT f")
        p = {"14": pin(r14), "15": pin(r15)}
        two_t, two_r = tx(r14, r15, r16), rec(p, {A: {"14": p["14"]}, B: {"15": p["15"]}})
        va, vb = f"# q\n\n{PROGRESS}\n- backlog #14: done\n", f"# q\n\n{PROGRESS}\n- backlog #15: parked\n"
        t1, r1, _ = apply(two_t, two_r, A, va)
        t1, r1, _ = apply(t1, r1, B, vb)
        hand = t1.replace("| BUILT f |", "| done BUILT f |")                    # an unrelated hand edit
        bodies = {A: va + "- backlog #14: open\n", B: vb}
        red = pending_errors(hand, r1, two_t, two_r, read_ask=bodies.get)
        named = [m.group(1) for e in red for m in [re.match(r"backlog #(\d+) left `pending`", e)] if m]
        t2, r2, _ = apply(*recover(two_t, two_r, hand, r1, named), A, bodies[A])
        rows = row_lines(t2)
        return (named, status_of(rows[14]), status_of(rows[15]), status_of(rows[16]), r2["decided"],
                pending_errors(t2, r2, two_t, two_r, read_ask=bodies.get))

    case("the written recovery corrects only the named row: another ask's decision and an unrelated edit survive",
         _recovery_keeps_others, (["14"], "open BUILT d", "parked BUILT e", "done BUILT f", {"14": A, "15": B}, []))

    # S2a r5 (C5-3): an ask registered AND applied in the same PR (the gate allows appended asks). The recovery
    # leaves `asks` alone, so `--apply` after it still finds the ask registered; restoring the base record would not.
    def _recovery_same_pr_ask():
        r14 = ln(14, "🟡 **T**", "BUILT d")
        p = {"14": pin(r14)}
        base_t, base_r = tx(r14), rec(p, {})
        va = f"# q\n\n{PROGRESS}\n- backlog #14: done\n"
        t1, reg, _ = apply(base_t, register_ask(base_r, A, p), A, va)
        v2 = va + "- backlog #14: open\n"
        red = pending_errors(t1, reg, base_t, base_r, read_ask=lambda _p: v2)
        got = err(lambda: apply(*recover(base_t, base_r, t1, reg, ["14"]), A, v2))
        t2, r2, _ = apply(*recover(base_t, base_r, t1, reg, ["14"]), A, v2) if got == "no error" else (t1, reg, [])
        return (len(red), got, status_of(row_lines(t2)[14]),
                pending_errors(t2, r2, base_t, base_r, read_ask=lambda _p: v2))

    case("the written recovery works for an ask registered and applied in the same PR", _recovery_same_pr_ask,
         (1, "no error", "open BUILT d", []))

    # S2a r6 (R6-1, BLOCKER): the recovery restores the named row's WHOLE base line, so a hand edit on that row is
    # lost by it — the red sentence says so, and says to copy the edit first and make it again after the `--apply`.
    # The world: A applied row 14 and its answer is unchanged; the ONLY reason the gate is red is a hand edit of the
    # row's Item (the unedited control is green). The clause is checked by a literal, not through the constant.
    def _recovery_names_hand_edit():
        r14 = ln(14, "🟡 **T**", "BUILT d")
        p = {"14": pin(r14)}
        base_t, base_r = tx(r14), rec(p, {A: dict(p)})
        va = f"# q\n\n{PROGRESS}\n- backlog #14: done\n"
        t1, r1, _ = apply(base_t, base_r, A, va)
        hand = t1.replace("**T**", "**important edit**")
        red = pending_errors(hand, r1, base_t, base_r, read_ask=lambda _p: va)
        clause = "git diff $(git merge-base HEAD origin/master) -- docs/backlog.md"
        return (pending_errors(t1, r1, base_t, base_r, read_ask=lambda _p: va), len(red),
                [clause in x and "WHOLE line" in x and "make each copied change again after the `--apply`" in x
                 for x in red])

    case("a hand edit on a row the gate names is the only red: the sentence says to copy it and make it again",
         _recovery_names_hand_edit, ([], 1, [True]))

    # S2a r6 (R6-2, BLOCKER): A applied row 14, and a LATER registered ask B lists 14 too. The gate's sentence names
    # B — re-applying A would skip the row (B supersedes it) and leave it at its base line with the gate green — and
    # says a later ask decides it. Following it (recover 14, apply B with an answer for 14) greens the gate with B's
    # answer on the row.
    def _recovery_names_newest():
        r14 = ln(14, "🟡 **T**", "BUILT d")
        p = {"14": pin(r14)}
        base_t, base_r = tx(r14), rec(p, {A: dict(p)})
        va, vb = f"# q\n\n{PROGRESS}\n- backlog #14: done\n", f"# q\n\n{PROGRESS}\n- backlog #14: parked\n"
        t1, r1, _ = apply(base_t, base_r, A, va)
        r1 = copy.deepcopy(r1)
        r1["asks"][B] = dict(p)                                 # B registered after A applied, listing 14
        bodies = {A: va, B: vb}
        red = pending_errors(t1, r1, base_t, base_r, read_ask=bodies.get)
        t2, r2, _ = apply(*recover(base_t, base_r, t1, r1, ["14"]), B, vb)
        return ([("--apply --ask docs/asks/b.md)" in x, "--apply --ask docs/asks/a.md" in x,
                  "a later ask, `docs/asks/b.md`, lists this row and decides it now" in x) for x in red],
                status_of(row_lines(t2)[14]), r2["decided"], pending_errors(t2, r2, base_t, base_r, read_ask=bodies.get))

    case("a row a later registered ask lists: the gate names that ask, and following it greens with its answer",
         _recovery_names_newest, ([(True, False, True)], "parked BUILT d", {"14": B}, []))

    # S2a r5 fold: a row decided in this PR and then deleted reds the gate's decided-set sentence, which the narrow
    # recovery does not reach (it names no row). The sentence says what to do; doing it greens the gate.
    def _deleted_decided():
        r14, r15 = ln(14, "🟡 **T**", "BUILT d"), ln(15, "🟡 **T**", "BUILT e")
        p = {"14": pin(r14), "15": pin(r15)}
        base_t, base_r = tx(r14, r15), rec(p, {A: dict(p)})
        va = f"# q\n\n{PROGRESS}\n- backlog #14: done\n"
        t1, r1, _ = apply(base_t, base_r, A, va)
        t1 = "\n".join(x for x in t1.split("\n") if not x.startswith("| 14 |"))
        red = pending_errors(t1, r1, base_t, base_r, read_ask=lambda _p: va)
        r2 = copy.deepcopy(r1)
        del r2["decided"]["14"]
        return ([DELETED_DECIDED_TEXT in x for x in red], pending_errors(t1, r2, base_t, base_r, read_ask=lambda _p: va))

    case("a row decided in this PR and then deleted: the gate says to drop its decided entry, which greens it",
         _deleted_decided, ([True], []))

    # Plain B: `--apply` takes no `--base`; it is REFUSED with the written recovery, rc 2, before anything is read.
    def _apply_no_base():
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            rc = main(["--apply", "--ask", "docs/asks/a.md", "--base", "origin/master"])
        return rc, buf.getvalue().strip()

    case("--apply with --base is refused with the written recovery", _apply_no_base,
         (2, "REFUSED — --apply takes no --base: " + RECOVERY_TEXT))

    # 3.2e (R2 fold, LOOSENING-CHECK 7936cb2e2728): an answer-shaped line inside a fence is not read — and is
    # REPORTED, by `read_answers` and first in `apply`'s report, never dropped in silence.
    def _fenced():
        body = f"# q\n\n{PROGRESS}\n```\n- backlog #6: open\n- word map: x\n```\n- backlog #7: done\n"
        got = read_answers(body)
        plain = ln(7, "🟡 **T**", "BUILT e")
        p = {"7": pin(plain)}
        _t, _r, rep = apply(tx(plain), rec(p, {A: dict(p)}), A, body)
        return (got.values, got.word_map, [("line 5" in x or "line 6" in x, "inside a fence" in x)
                                           for x in got.problems], rep[0].startswith("⚠ NOT READ — line 5"), rep[-1])

    case("an answer-shaped line inside a fence is reported, not read", _fenced,
         ({7: "done"}, None, [(True, True), (True, True)], True, "backlog #7: done"))

    # 3.2f (R2-CX-M1): the Item card's Other is its own field, `item other <words>`; the status field's value and
    # Other are one field (the later line wins between them).
    def _item_other():
        body = (f"# q\n\n{PROGRESS}\n- backlog #3: done\n- backlog #3: item other ask the filer\n"
                "- backlog #4: other later\n- backlog #4: open\n")
        got = read_answers(body)
        both = read_answers(f"# q\n\n{PROGRESS}\n- backlog #3: done; item 🟡\n")
        return (got.values, got.items, got.item_others, got.others, complete(got, 3, True), complete(got, 4, False),
                complete(both, 3, True))

    case("an Item card's Other is recorded against the Item, apart from the status", _item_other,
         ({3: "done", 4: "open"}, {}, {3: "ask the filer"}, {}, False, True, True))

    # 3.2g (R2-CX-M2): an ask CLOSED with rows left is reported loudly; a later ask listing a row recovers it.
    def _closed():
        r21, r22 = ln(21, "🟡 **T**", "BUILT f"), ln(22, "🟡 **T**", "BUILT g")
        p = {"21": pin(r21), "22": pin(r22)}
        r = rec(p, {A: dict(p)})
        t = tx(r21, r22)
        opened = f"# q\n\n{PROGRESS}\n- backlog #21: done\n"
        closed = opened + "## Answer\n"
        after_t, after, rep = apply(t, r, A, closed)
        no = lambda n: False  # noqa: E731
        both = rec(p, {A: dict(p), B: {"22": p["22"]}})
        return (closed_early(*row_states(t, r, A, opened, no)), closed_early(*row_states(t, r, A, closed, no)),
                closed_early(*row_states(after_t, after, A, closed, no)),
                rep[-1].startswith("⛔ CLOSED EARLY") and "--ask --followup docs/asks/a.md" in rep[-1]
                and "1 listed row(s) not decided" in rep[-1],
                closed_early(*row_states(t, both, A, closed, no)), closed_early(*row_states(t, both, B, closed, no)),
                closed_early(*row_states(t, r, A, closed, lambda n: True)))

    case("a closed ask with rows left is reported, and a later ask listing them recovers it", _closed,
         ([], [22], [22], True, [], [22], [21, 22]))

    # 3.2h (R2-CX-M2): the follow-up ask's name is never taken, and a row is never asked twice.
    def _followup():
        src = "docs/asks/2026-01-02-backlog-status-facet.md"
        names = (followup_path(set(), src, "2026-01-05"),
                 followup_path({"2026-01-05-backlog-status-facet-followup.md"}, src, "2026-01-05"),
                 followup_path(set(), "docs/asks/2026-01-05-backlog-status-facet-followup.md", "2026-01-09"))
        p = {"21": pin(ln(21, "🟡 **T**", "BUILT f")), "22": pin(ln(22, "🟡 **T**", "BUILT g"))}
        r = rec(p, {A: dict(p)})
        entries = [{"num": 21, "needs_item": False}, {"num": 22, "needs_item": False}]
        texts = {A: f"# q\n\n{PROGRESS}\n- backlog #21: done\n"}
        still_open = followup_errors(entries, r, texts.get)
        texts[A] += "## Answer\n"
        unapplied = followup_errors(entries, r, texts.get)
        after = {**r, "pending": {"22": p["22"]}, "decided": {"21": A}}
        return (names, ["still open" in x for x in still_open], unapplied,
                followup_errors([entries[1]], after, texts.get), followup_errors(entries, rec(p), texts.get),
                followup_errors(entries[:1], r, lambda _p: None))

    case("a follow-up ask takes a free name and never asks a row twice", _followup,
         (("docs/asks/2026-01-05-backlog-status-facet-followup.md",
           "docs/asks/2026-01-05-backlog-status-facet-followup-2.md",
           "docs/asks/2026-01-09-backlog-status-facet-followup.md"), [True, True],
          ["backlog #21 is answered in `docs/asks/a.md` and not applied: run --apply --ask docs/asks/a.md first"],
          [], [], ["backlog #21 is listed by `docs/asks/a.md`, which cannot be read"]))

    # 3.3
    def _reaches():
        l2, l3, l4 = ln(2, "🟡 **T**", "BUILT a"), ln(3, "🟡 **T**", "BUILT b"), ln(4, "🟡 **T**", "open fine")
        t = tx(l2, l3, l4)
        p = {"2": pin(l2), "3": pin(l3)}
        out = []
        new, r, rep = apply(t, rec(p, {A: dict(p)}), A,
                            ask("- backlog #2: open", "- backlog #3: done", "- backlog #4: done"))
        out.append((r["decided"], r["pending"], "backlog #4: not written, this ask does not list it" in rep,
                    row_lines(new)[2] == migrate_line(l2, "open", True), row_lines(new)[3] == migrate_line(l3, "done", True),
                    row_lines(new)[4] == l4))
        new, r, rep = apply(t, rec(p, {A: dict(p)}), A, ask("- backlog #2: open"))
        out.append((sorted(r["pending"]), r["decided"]))
        new, r, rep = apply(t, rec(p, {A: dict(p), B: {"3": pin(l3)}}), A, ask("- backlog #3: done"))
        out.append(("backlog #3: not written, asked again in docs/asks/b.md" in rep, sorted(r["pending"]), row_lines(new)[3] == l3))
        edited = l2.replace("BUILT a", "BUILT a!")
        new, r, rep = apply(tx(edited, l3, l4), rec({"2": pin(edited), "3": pin(l3)}, {A: dict(p)}), A,
                            ask("- backlog #2: open"))
        out.append(("backlog #2: not written, its line changed since the ask" in rep, sorted(r["pending"]), row_lines(new)[2] == edited))
        return out

    case("an answer reaches only a pending row whose newest ask lists it and whose pin matches", _reaches,
         [({"2": A, "3": A}, {}, True, True, True, True), (["3"], {"2": A}), (True, ["2", "3"], True),
          (True, ["2", "3"], True)])

    # 3.4
    def _verbatim():
        line = ln(4, "🟡 **T**", "🟡 **OPEN**  —  a \\| b in code")
        new = migrate_line(line, "open", False)
        return new == line.replace("| 🟡 **OPEN**", "| open 🟡 **OPEN**"), new != line

    case("the old cell is kept verbatim after the value", _verbatim, (True, True))

    # 3.5
    case("a cell already starting with a different value refuses",
         lambda: (lambda e: (e.startswith("ValueError"), "backlog #5" in e))(
             err(lambda: migrate_line(ln(5, "🟡 **T**", "open — x"), "done", False))), (True, True))

    # 3.6
    def _second_run():
        t = tx(ln(1, "🟡 **T**", "OPEN x"), ln(2, "🟡 **T**", "✅ FIXED"), ln(3, "🟡 **T**", "BUILT"))
        once, r = migrate(t, None, False)
        twice, _ = migrate(once, r, False)
        worded = tx(ln(1, "🟡 **T**", "open x"), ln(2, "🟡 **T**", "done ✅ y"), ln(3, "🟡 **T**", "parked z"))
        again, _ = migrate(worded, None, False)
        return twice == once, once != t, again == worded

    case("a second run touches no row that has its word", _second_run, (True, True, True))

    # 3.7
    def _item_tick():
        out = []
        for item, decision in (("✅ (was 🟡) **T**", "done"), ("🟡 **T** — fixed ✅ 12-01", "done"),
                               ("✅ **T**", ("done", "🟢")), ("✅ (was 🟡, then 🔴) **T**", ("done", "none")),
                               ("✅ **T**", "done")):
            e = err(lambda: out.append(item_of(migrate_line(ln(7, item, "✅ DONE"), decision, False))))
            if e != "no error":
                out.append(e.split(":")[0])
        return out

    case("the item tick becomes the severity it replaced", _item_tick,
         ["🟡 **T**", "🟡 **T** — fixed ✅ 12-01", "🟢 **T**", "**T**", "ValueError"])

    # 3.8
    def _clean_takes_word():
        l1, l2, l3 = ln(1, "🟡 **T**", "✅ FIXED"), ln(2, "🟡 **T**", "BUILT"), ln(3, "🟡 **T**", "OPEN ✅")
        new, r = migrate(tx(l1, l2, l3), None, False)
        rows = row_lines(new)
        return rows[1] == l1.replace("| ✅ FIXED", "| done ✅ FIXED"), rows[2] == l2, rows[3] == l3, r["pending"]

    case("a clean row takes the map's word and any other row is left byte for byte and listed", _clean_takes_word,
         (True, True, True, {"2": pin(ln(2, "🟡 **T**", "BUILT")), "3": pin(ln(3, "🟡 **T**", "OPEN ✅"))}))

    # 3.9
    def _agree():
        base = tx(ln(1, "🟡 **T**", "OPEN x"), ln(2, "🟡 **T**", "✅ FIXED"), ln(3, "🟡 **T**", "BUILT"))
        h, r = migrate(base, None, False)
        flipped = h.replace("| open OPEN x", "| done OPEN x")
        touched = h.replace("| BUILT |", "| BUILT! |")
        miscount = dict(r, counts=dict(r["counts"], open=r["counts"]["open"] + 1))
        added = h + ln(4, "🟡 **T**", "open y") + "\n"
        return (verify(base, h, r), any("backlog #1" in s for s in verify(base, flipped, r)),
                any("backlog #3" in s for s in verify(base, touched, r)),
                any("`open`" in s for s in verify(base, h, miscount)),
                any("backlog #4" in s for s in verify(base, added, r)),
                any("backlog #1" in s for s in verify(base.replace("OPEN x", "OPEN z"), h, r)))

    case("the written words agree with the base file's reading", _agree, ([], True, True, True, True, True))

    # 3.10
    def _open_set():
        t = tx(ln(1, "🟡 **T**", "OPEN x"), ln(2, "🟡 **T**", "OPEN ✅"), ln(3, "🟡 **T**", "✅ FIXED"),
               ln(4, "🟡 **T**", "BUILT"))
        before = {r_["num"] for r_ in classify_rows(t) if not r_["closed"]}
        t1, r1 = migrate(t, None, False)
        r1 = register_ask(r1, A, dict(r1["pending"]))
        t2, r2, _ = apply(t1, r1, A, ask("- backlog #2: open"))
        with bound_pending(r2["pending"]):
            after = {r_["num"] for r_ in GB.parse(t2.split("\n")) if not r_["closed"]}
        diff = before ^ after
        return diff, diff <= {int(k) for k in r2["decided"]}

    case("the open set changes only for rows the owner decided", _open_set, ({2}, True))

    # Backlog #990: a registered row whose line has too few cells still gets a state, whatever the record says of it: a
    # decided row says it reads no Status cell; a pending one is `moved` (an ask lists only rows it could read), even
    # with that very line pinned, so it is never written. The control: the same rows, whole.
    def _malformed_row():
        l5, l6, l7 = ln(5, "🟡 **T**", "done d"), ln(6, "🟡 **T**", "BUILT e"), ln(7, "🟡 **T**", "BUILT f")
        p = {"5": pin(l5), "6": pin(l6), "7": pin("| 7 | x |")}
        pend = {k: p[k] for k in ("6", "7")}
        r = rec(pend, {A: dict(p)}, {"5": A})
        body = f"# q\n\n{PROGRESS}\n- backlog #6: open\n- backlog #7: open\n"
        no = lambda n: False  # noqa: E731
        bad = row_states(tx("| 5 | done |", "| 6 | x |", "| 7 | x |"), r, A, body, no)[0]
        whole = row_states(tx(l5, l6, l7), rec({"6": pin(l6), "7": pin(l7)}, {A: {**p, "7": pin(l7)}}, {"5": A}), A,
                           body, no)[0]
        return ([bad[n]["state"] for n in (5, 6, 7)], [bad[n]["reads"] for n in (5, 6, 7)],
                [report_line(5, bad[5]), report_line(6, bad[6]), report_line(7, bad[7])], [whole[n]["state"] for n in (5, 6, 7)],
                whole[5]["reads"])

    case("a registered row whose line has too few cells still gets a state, and is never ready", _malformed_row,
         (["decided", "moved", "moved"], [("no Status cell", "none")] * 3,
          ["backlog #5: decided; reads no Status cell", "backlog #6: not written, its line changed since the ask",
           "backlog #7: not written, its line changed since the ask"], ["decided", "ready", "ready"], ("done", "🟡")))

    def _malformed_cli():
        whole, cut = ln(14, "🟡 **T**", "BUILT d"), "| 14 | x |"
        t, r = tx(cut), rec({"14": pin(whole)}, {A: {"14": pin(whole)}})
        rc, after, r2, out = _apply_cli(t, r, f"# q\n\n{PROGRESS}\n- backlog #14: done\n")
        return rc, after == t, r2 == r, out.count("CANNOT RUN — "), cut in out

    case("--apply over a backlog whose row has too few cells says CANNOT RUN and shows the row, writing nothing",
         _malformed_cli, (2, True, True, 1, True))

    # 3.11
    def _deleted():
        l2, l4 = ln(2, "🟡 **T**", "BUILT a"), ln(4, "🟡 **T**", "BUILT b")
        p = {"2": pin(l2), "4": pin(l4)}
        r = rec(p, {A: dict(p)})
        t = tx(l2)
        new, r2, rep = apply(t, r, A, ask("- backlog #2: open", "- backlog #4: done"))
        before = pending_errors(t, r, read_ask=lambda _p: None)
        return (row_lines(new)[2] == migrate_line(l2, "open", True), r2["pending"], "backlog #4: left the pending set, the row is not in the file" in rep,
                [("backlog #4" in s and "a deleted row needs no word" in s) for s in before])

    case("a deleted pending row is removed and named, never raised", _deleted, (True, {}, True, [True]))

    # 3.12
    def _item_required():
        stacked, alone = ln(11, "✅ **T**", "BUILT"), ln(12, "✅ (was 🟡, then 🔴) **T**", "✅ DONE")
        plain = ln(13, "🟡 **T**", "BUILT c")
        p = {"11": pin(stacked), "12": pin(alone), "13": pin(plain)}
        r = rec(p, {A: dict(p)})
        t = tx(stacked, alone, plain)
        # Without its item the row WAITS (a partial answer, S2a r1 fold); an item on a row that needs none refuses.
        waits = apply(t, r, A, ask("- backlog #11: done"))
        out = [(waits[1]["decided"], waits[2][0])]
        out.append(apply(t, r, A, ask("- backlog #11: done; item 🟡"))[1]["decided"])
        out.append(apply(t, r, A, ask("- backlog #12: done; item 🔴"))[1]["decided"])
        # An item where none is needed is REPORTED, never refused (an append could not remove it; R2 fold).
        extra = apply(t, r, A, ask("- backlog #13: open; item 🟡"))
        out.append((extra[1]["decided"], [l for l in extra[2] if l.startswith("⚠ backlog #13")] != [],
                    status_of(row_lines(extra[0])[13])))
        return out

    case("an item answer is required wherever a row's reasons include the item reason", _item_required,
         [({}, "backlog #11: waiting, no item yet"), {"11": A}, {"12": A}, ({"13": A}, True, "open BUILT c")])

    # 3.13
    def _shrinks():
        l2, l3 = ln(2, "🟡 **T**", "BUILT a"), ln(3, "🟡 **T**", "BUILT b")
        base = tx(l2, l3)
        p = {"2": pin(l2), "3": pin(l3)}
        br = rec(p, {A: dict(p)})
        ans = {A: ask("- backlog #3: open")}
        ra = ans.get
        out = []
        decided = tx(l2, migrate_line(l3, "open", True))
        out.append(pending_errors(decided, rec({"2": p["2"]}, {A: dict(p)}, {"3": A}), base, br, ra))
        out.append(any("backlog #3" in s for s in pending_errors(base, rec({"2": p["2"]}, {A: dict(p)}), base, br, ra)))
        l4 = ln(4, "🟡 **T**", "BUILT c")
        grown = rec(dict(p, **{"4": pin(l4)}), {A: dict(p)})
        out.append(any("backlog #4" in s for s in pending_errors(tx(l2, l3, l4), grown, base, br, ra)))
        out.append(any("backlog #2" in s for s in pending_errors(base, rec(dict(p, **{"2": "0" * 12}), {A: dict(p)}),
                                                                  base, br, ra)))
        first = pending_errors(base, br, base, None, ra)
        out.append((FIRST_RECORD in first, first != []))
        out.append(any("has none" in s for s in pending_errors(base, None, base, br, ra)))
        out.append(err(lambda: pending_errors(base, br, None, br, ra)).startswith("ValueError"))
        return out

    case("the pending set only loses rows, and only to an answer or a deletion", _shrinks,
         [[], True, True, True, (True, True), True, True])

    # 3.14
    def _decided_names_ask():
        l3 = ln(3, "🟡 **T**", "open BUILT")
        t = tx(l3)
        with_line, without = ask("- backlog #3: open"), ask("- backlog #9: open")
        return (any(A in s for s in pending_errors(t, rec({}, {A: {"3": "p"}}, {"3": A}), read_ask=lambda _p: None)),
                any("backlog #3" in s for s in pending_errors(t, rec({}, {A: {"3": "p"}}, {"3": A}),
                                                              read_ask=lambda _p: without)),
                any("backlog #3" in s for s in pending_errors(t, rec({}, {A: {"9": "p"}}, {"3": A}),
                                                              read_ask=lambda _p: with_line)),
                pending_errors(t, rec({}, {A: {"3": "p"}}, {"3": A}), read_ask=lambda _p: with_line))

    case("a decided row names an ask that answers it", _decided_names_ask, (True, True, True, []))

    # 3.15 "a record with a repeated key is refused" MOVED to `backlog_vocab.py`'s suite (explain wave 2, Task 5b).

    # 3.16
    def _rerun():
        l2 = ln(2, "🟡 **T**", "BUILT a")
        r = rec({"2": pin(l2)})
        t = tx(l2, ln(5, "🟡 **T**", "✅ FIXED"), ln(6, "🟡 **T**", "BUILT b"), ln(7, "🟡 **T**", "open ✅ landed"))
        new, r2 = migrate(t, r, False)
        rows = row_lines(new)
        landed = [err(lambda: migrate(t, r, True)), err(lambda: migrate(t, None, True))]
        return (status_of(rows[5]), sorted(r2["pending"], key=int), rows[7] == ln(7, "🟡 **T**", "open ✅ landed"),
                [("the migration has landed" in e, e.startswith("ValueError")) for e in landed])

    case("a re-run classifies only what the parser refuses, and never after landing", _rerun,
         ("done ✅ FIXED", ["2", "6"], True, [(True, True), (True, True)]))

    # 3.17
    def _departure():
        l2 = ln(2, "🟡 **T**", "BUILT a")
        base = tx(l2)
        br = rec({"2": pin(l2)}, {A: {"2": pin(l2)}})
        hr = rec({}, {A: {"2": pin(l2)}}, {"2": A})
        ra = {A: ask("- backlog #2: open")}.get
        ok = migrate_line(l2, "open", True)
        return (any("backlog #2" in s for s in pending_errors(tx(l2.replace("| BUILT a", "| done BUILT a")), hr, base,
                                                              br, ra)),
                pending_errors(tx(ok), hr, base, br, ra),
                any("backlog #2" in s for s in pending_errors(tx(ok.replace("**T**", "**T2**")), hr, base, br, ra)))

    case("a departing row's word is exactly its answer", _departure, (True, [], True))

    # 3.18
    def _frozen():
        l2 = ln(2, "🟡 **T**", "BUILT a")
        r = rec({"2": pin(l2)})
        edited = pending_errors(tx(l2.replace("BUILT a", "BUILT a, edited")), r, read_ask=lambda _p: None)
        return ([("backlog #2" in s and "changes only by --apply" in s) for s in edited],
                pending_errors(tx(ln(3, "🟡 **T**", "open x")), rec(), read_ask=lambda _p: None),
                pending_errors(tx(l2), r, read_ask=lambda _p: None))

    case("a pending row's text changes only by its answer", _frozen, ([True], [], []))

    # 3.19
    def _legacy_first_word():
        l9 = ln(9, "🟡 **T**", "open ✅ landed")
        r = rec({"9": pin(l9)}, {A: {"9": pin(l9)}})
        out = []
        for value in ("done", "open"):
            new, _, _ = apply(tx(l9), r, A, ask(f"- backlog #9: {value}"))
            with bound_pending({}):
                state = GB.parse(new.split("\n"))[0]["state"]
            out.append((status_of(row_lines(new)[9]), state))
        return out

    case("an answer is prepended even to a legacy first word", _legacy_first_word,
         [("done open ✅ landed", "done"), ("open open ✅ landed", "open")])

    # 3.20
    def _note_ignored():
        body = ask("- backlog #6: parked", "I checked these with Bob.", "Thanks")
        l6 = ln(6, "🟡 **T**", "parked BUILT")
        appended = body + "- backlog #6: parked\n"
        return (read_answers(body).values,
                pending_errors(tx(l6), rec({}, {A: {"6": "p"}}, {"6": A}), read_ask=lambda _p: appended))

    case("a note after the answer heading is ignored, and an applied ask stays valid", _note_ignored,
         ({6: "parked"}, []))

    # 3.21
    def _ask_lists_pending():
        l2, l5, l9 = ln(2, "🟡 **T**", "BUILT"), ln(5, "🟡 **T**", "✅ FIXED"), ln(9, "🟡 **T**", "open ✅ landed")
        r = rec({"2": pin(l2), "5": pin(l5)})
        entries, pins = ask_entries(tx(l2, l5, l9), r, GT.legacy_needs_owner)
        text = ask_text(entries, counts(classify_rows(tx(l2, l5, l9)), GT.legacy_needs_owner), "abc1234")
        lines = text.split("\n")
        at = next(i for i, l in enumerate(lines) if l.startswith("### pending, no reason now"))
        e = err(lambda: ask_entries(tx(l2, l5.replace("FIXED", "FIXED!"), l9), r, GT.legacy_needs_owner))
        # check-fixture-variation: a STUB predicate true for row 5 only, and a record pending row 5 alone.
        stub, _ = ask_entries(tx(l2, l5, l9), rec({"5": pin(l5)}), lambda row: row["num"] == 5)
        return ([(x["num"], x["reasons"]) for x in entries], pins == r["pending"],
                any(l.startswith("| backlog #5 |") for l in lines[at:]), (e.startswith("ValueError"), "backlog #5" in e),
                [(x["num"], x["reasons"]) for x in stub])

    case("the ask lists exactly the pending rows", _ask_lists_pending,
         ([(2, ["unmapped"]), (5, [])], True, True, (True, True), [(5, ["needs-you-candidate"])]))

    # 3.22 runs FIRST, at the top of this body: see there.

    # 3.23
    def _one_spelling():
        out = []
        for p in ("./docs/asks/x.md", str(_V.ROOT / "docs/asks/x.md"), "docs/asks/x.md", "docs\\asks\\x.md"):
            out.append(list(register_ask(rec({"2": "p"}), p, {"2": "p"})["asks"]))
        out.append(err(lambda: register_ask(rec({"2": "p"}), "/elsewhere/x.md", {"2": "p"})).startswith("ValueError"))
        return out

    case("an ask path is stored in one spelling", _one_spelling, [["docs/asks/x.md"]] * 4 + [True])

    # 3.24
    def _found_from_script():
        probe = ("import sys; sys.path.insert(0, sys.argv[1]); import backlog_status as b; "
                 "print(b.RECORD_PATH.resolve()); "
                 "print('EVERY_ROW' if b.PENDING is b.EVERY_ROW else sorted(b.PENDING.items())); "
                 "print('yes' if b.PENDING is b.EVERY_ROW else 'no')")
        status = lambda: subprocess.run(["git", "-C", str(_V.ROOT), "status", "--porcelain", "scripts/"],  # noqa: E731
                                        capture_output=True, text=True).stdout
        before = status()
        with tempfile.TemporaryDirectory() as t, tempfile.TemporaryDirectory() as d, \
                tempfile.TemporaryDirectory() as t2:
            ts, t2s = pathlib.Path(t) / "scripts", pathlib.Path(t2) / "scripts"
            for s in (ts, t2s, pathlib.Path(d) / "scripts"):
                s.mkdir()
            for s in (ts, t2s):
                (s / "backlog_status.py").write_bytes(pathlib.Path(__file__).read_bytes())
                (s / VOCAB_FILE).write_bytes((SCRIPTS / VOCAB_FILE).read_bytes())   # Task 5b: the vocabulary's owner
            mine = json.dumps(rec({"3": "aaaaaaaaaaaa"}))
            (ts / "backlog-status-migration.json").write_text(mine, encoding="utf-8")
            decoy = json.dumps(rec({"4": "bbbbbbbbbbbb"}))
            for f in (pathlib.Path(d) / "backlog-status-migration.json",
                      pathlib.Path(d) / "scripts" / "backlog-status-migration.json"):
                f.write_text(decoy, encoding="utf-8")
            outs = [subprocess.run([sys.executable, "-c", probe, str(s)], cwd=d, capture_output=True, text=True,
                                   timeout=120).stdout.split("\n") for s in (ts, t2s)]
            want = str((ts / "backlog-status-migration.json").resolve())
            return (outs[0][0] == want, outs[0][1], outs[1][1:3], status() == before)

    case("the record is found from the script, not the current directory", _found_from_script,
         (True, "[(3, 'aaaaaaaaaaaa')]", ["[]", "no"], True))

    # Explain wave 4 cut 3: the project's pending set and the classifier's are two things. A child reads both, beside a
    # copy of every script and no record.
    def _classifier_beside_no_record():
        probe = ("import sys; sys.path.insert(0, sys.argv[1]); import backlog_status as b\n"
                 "print(sorted(b.PENDING.items()) if b.PENDING is not b.EVERY_ROW else 'EVERY_ROW')\n"
                 "head = '## Items\\n\\n| # | Item | Touches | Size | Bundle | Status |\\n|---|---|---|---|---|---|\\n'\n"
                 "for row in ('| 7 | **T7** | x | S | - | BUILT in PR 3 |', '| 8 | **T8** | x | S | - | ✅ BUILT in PR 4 |'):\n"
                 "    try:\n"
                 "        print([(r['num'], r['closed']) for r in b.classify_rows(head + row)])\n"
                 "    except ValueError as e:\n"
                 "        print(type(e).__name__)\n")
        with tempfile.TemporaryDirectory() as td:
            d = pathlib.Path(td) / "scripts"
            d.mkdir()
            for f in SCRIPTS.glob("*.py"):
                (d / f.name).write_bytes(f.read_bytes())
            p = subprocess.run([sys.executable, "-c", probe, str(d)], cwd=td, capture_output=True, text=True,
                               timeout=120)
        return p.stdout.split("\n")[:-1] if p.returncode == 0 else f"rc {p.returncode}: {p.stderr[-300:]}"

    case("explain wave 4 cut 3: beside no record nothing is pending, and the classifier still reads every row",
         _classifier_beside_no_record, ["[]", "[(7, False)]", "[(8, True)]"])

    # 3.26
    def _appended_only():
        l3 = ln(3, "🟡 **T**", "BUILT b")
        p = {"3": pin(l3)}
        base = tx(l3)
        br = rec(p, {A: dict(p), B: dict(p)})
        ra = {A: ask("- backlog #3: open"), B: ask()}.get
        out = [pending_errors(base, rec(p, {A: dict(p), B: dict(p), C: dict(p)}), base, br, ra)]
        for asks in ({B: dict(p), A: dict(p)}, {A: dict(p)}, {A: dict(p), B: {"3": "x" * 12}}):
            out.append(APPENDED_ONLY in pending_errors(base, rec(p, asks), base, br, ra))
        errs = pending_errors(tx(migrate_line(l3, "open", True)), rec({}, {B: dict(p), A: dict(p)}, {"3": A}), base,
                              br, ra)
        out.append((APPENDED_ONLY in errs, any("backlog #3 left `pending`" in s for s in errs)))
        return out

    case("an ask is only ever appended, never reordered", _appended_only, [[], True, True, True, (True, True)])

    # 3.27
    def _landing():
        def show(refs):
            def s(ref):
                if refs.get(ref) == "raise":
                    raise ValueError(f"cannot read `{ref}`: no such commit")
                return refs.get(ref)
            return s
        return (landed_state(show({LANDING_REF: "{}"}), "old"), landed_state(show({}), "old"),
                landed_state(show({"old": "{}"}), "old"),
                err(lambda: landed_state(show({LANDING_REF: "raise", "old": None}), "old")).startswith("ValueError"),
                landed_state(show({"old": "{}"}), None))

    case("landing is judged against the fixed ref, whatever base is given", _landing, (True, False, True, True, False))

    # 3.28 "a record holding a non-canonical or doubled ask path is refused" MOVED to `backlog_vocab.py`'s suite
    # (explain wave 2, Task 5b).

    # 3.29
    def _unregistered():
        l2, l3 = ln(2, "🟡 **T**", "BUILT a"), ln(3, "🟡 **T**", "BUILT b")
        p = {"2": pin(l2), "3": pin(l3)}
        r, t, y = rec(p, {A: dict(p)}), tx(l2, l3), "docs/asks/y.md"
        snap = copy.deepcopy(r)
        body = ask("- backlog #2: open", "- backlog #3: done")
        e = err(lambda: apply(t, r, y, body))
        return ((e.startswith("ValueError"), "not a registered ask" in e, r == snap),
                apply(t, register_ask(r, y, dict(p)), y, body)[1]["decided"])

    case("an answer from an ask the record does not hold refuses the whole apply", _unregistered,
         ((True, True, True), {"2": "docs/asks/y.md", "3": "docs/asks/y.md"}))

    # 3.30
    def _copied_line():
        # L is ASSEMBLED, so neither it nor its literal body appears in this file (a copy of it is scanned below).
        L = "| 13 | 🟡 **T** | x | S | — | BUILT " + '"q" ' + "\\" + " z |"
        r = rec({"13": pin(L)})
        t = tx(L)
        lit = 'X = "' + L.replace("\\", "\\\\").replace('"', '\\"') + '"\n'
        near = L.replace("z |", "y |")
        srcs = {"a.py": L.encode("utf-8"), "b.py": lit.encode("utf-8"), "c.py": near.encode("utf-8")}
        named = [s for s in fixture_collisions(t, r, srcs)]
        pure = (sorted(s.split("`")[1] for s in named), all("backlog #13" in s for s in named),
                fixture_collisions(t, None, srcs),
                # check-fixture-variation: the line as the file holds it NOW is what is searched for, in each source.
                [s.split("`")[1] for s in fixture_collisions(tx(near), r, srcs)],
                fixture_collisions(t, r, {"d.py": b"no row here"}))
        with tempfile.TemporaryDirectory() as td:
            T = pathlib.Path(td).resolve()
            s = T / "scripts"
            for sub in ("fixtures", "__pycache__", "vendor"):
                (s / sub).mkdir(parents=True)
            (T / "docs").mkdir()
            for n in ("backlog_status.py", "gen-backlog-page.py", "page_chrome.py", "page_markup.py", "ask_answerer.py"):
                (s / n).write_bytes((SCRIPTS / n).read_bytes())
            # explain wave 2 Task 5b: the vocabulary's module, which the copied scripts import (a separate line so the
            # tuple above stays the one literal line check-shipping-sets' edge reader reads).
            (s / VOCAB_FILE).write_bytes((SCRIPTS / VOCAB_FILE).read_bytes())
            (T / "docs/backlog.md").write_text(t, encoding="utf-8")
            (s / "backlog-status-migration.json").write_text(json.dumps(r), encoding="utf-8")
            for f in ("x.py", "fixtures/y.txt", "__pycache__/z.pyc", "vendor/v.js"):
                (s / f).write_text(L + "\n", encoding="utf-8")
            p = subprocess.run([sys.executable, str(s / "backlog_status.py"), "--check"], cwd=td,
                               capture_output=True, text=True, timeout=120)
            out = p.stdout + p.stderr
            child = (p.returncode != 0, out.split("\n")[0] == f"backlog: {T / 'docs/backlog.md'}",
                     sorted(set(re.findall(r"`(scripts/[^`]+)` holds", out))),
                     any(w in out for w in ("Traceback", "ImportError")))
        return pure, child

    case("a script that copies a pending row's line is named", _copied_line,
         ((["a.py", "b.py"], True, [], ["c.py"], []), (True, True, ["scripts/fixtures/y.txt", "scripts/x.py"], False)))

    # 3.31
    def _real_adapter():
        with tempfile.TemporaryDirectory() as td:
            g = ["git", "-C", td, "-c", "user.name=t", "-c", "user.email=t@t"]
            run = lambda *a: subprocess.run(g + list(a), capture_output=True, check=True)   # noqa: E731
            run("init", "-q")
            (pathlib.Path(td) / "a").write_text("a\n")
            run("add", "a")
            run("commit", "-qm", "a")
            missing = err(lambda: git_show_record(LANDING_REF, td))
            run("update-ref", "refs/remotes/origin/master", "HEAD")
            absent = git_show_record(LANDING_REF, td)
            (pathlib.Path(td) / "scripts").mkdir()
            (pathlib.Path(td) / RECORD_REL).write_text('{"pending": {}}\n')
            run("add", RECORD_REL)
            run("commit", "-qm", "r")
            run("update-ref", "refs/remotes/origin/master", "HEAD")
            with tempfile.TemporaryDirectory() as bare:
                not_a_repo = err(lambda: git_show_record(LANDING_REF, bare))
            return (missing.startswith("ValueError"), absent, git_show_record(LANDING_REF, td),
                    git_show_record("HEAD~1", td), not_a_repo.startswith("ValueError"))

    case("the real landing adapter raises on a missing ref and reads an absent record as none", _real_adapter,
         (True, None, '{"pending": {}}\n', None, True))

    # Backlog #965 (1): the commit reads and an object under it does not (a corrupt or partial clone). That is not
    # "this commit holds no record", which every caller answers with "the migration has not landed". The control: the
    # same commit, whole, holds the record and no other file of that name.
    def _unreadable_object():
        def read(part, rel=RECORD_REL):
            with tempfile.TemporaryDirectory() as td:
                g = ["git", "-C", td, "-c", "user.name=t", "-c", "user.email=t@t"]
                run = lambda *a: subprocess.run(g + list(a), capture_output=True, check=True, text=True).stdout  # noqa: E731
                run("init", "-q")
                (pathlib.Path(td) / "scripts").mkdir()
                (pathlib.Path(td) / RECORD_REL).write_text('{"pending": {}}\n')
                run("add", RECORD_REL)
                run("commit", "-qm", "r")
                if part:
                    sha = run("rev-parse", part).strip()
                    (pathlib.Path(td) / ".git" / "objects" / sha[:2] / sha[2:]).unlink()
                try:
                    return _git_show("HEAD", rel, td)
                except ValueError as e:
                    return f"ValueError {'cannot read' in str(e) and rel in str(e)}"
        return ([read(p) for p in ("HEAD^{tree}", "HEAD:scripts", f"HEAD:{RECORD_REL}")],
                read(None), read(None, "scripts/other.json"))

    case("a commit whose tree or file object cannot be read raises, never reads as holding no record",
         _unreadable_object, (["ValueError True"] * 3, '{"pending": {}}\n', None))

    # 3.32 (status-s2 r1, Codex High): the first record's pending set is EXACTLY the rows the migration gives a
    # reason — a clean row smuggled into `pending`, or a reasoned row given a word, is named by `verify`.
    def _pending_is_owed():
        l1, l2, l3 = ln(1, "🟡 **T**", "OPEN x"), ln(2, "🟡 **T**", "✅ FIXED"), ln(3, "🟡 **T**", "BUILT")
        base = tx(l1, l2, l3, ln(4, "🟡 **T**", "OPEN ✅"))    # 4: a MAPPED word with a reason (not `unmapped`)
        h, r = migrate(base, None, False)
        smuggled = h.replace("| done ✅ FIXED", "| ✅ FIXED")
        rs = dict(r, pending=dict(r["pending"], **{"2": pin(l2)}),
                  counts=dict(r["counts"], done=r["counts"]["done"] - 1, pending=r["counts"]["pending"] + 1))
        worded = h.replace("| BUILT |", "| open BUILT |")
        rw = dict(r, pending={k: v for k, v in r["pending"].items() if k != "3"},
                  counts=dict(r["counts"], open=r["counts"]["open"] + 1, pending=r["counts"]["pending"] - 1))
        return (verify(base, h, r), [s for s in verify(base, smuggled, rs) if "backlog #2" in s] != [],
                [s for s in verify(base, worded, rw) if "backlog #3" in s] != [])

    case("the first record's pending set is exactly the rows the migration gives a reason", _pending_is_owed,
         ([], True, True))


def _self_test_cases_vocab(case) -> None:
    """Explain wave 2, Task 5b: the vocabulary lives in `backlog_vocab.py`, and this module answers for its names
    without binding the five that are rebound (contract (a)-(e) of the plan). Behaviours 2, 3, 3b, 4, 4b, 6, 9b, 10."""
    import tempfile
    import fixture_git
    me = sys.modules[__name__]
    V = fixture_git.setup("vocab: import backlog_vocab", lambda: importlib.import_module("backlog_vocab"), case)
    produces = ("STATUSES", "NEEDS_YOU", "CLOSED", "EVERY_ROW", "row_pin", "ROOT", "RECORD_PATH", "norm_ask_path",
                "load_record", "PENDING", "is_pending", "bound_pending")
    five = ("PENDING", "STATUSES", "CLOSED", "ROOT", "RECORD_PATH")

    @contextlib.contextmanager
    def rebound(**values):
        """The owner's names rebound to `values` for the body, restored on exit even when the body raises."""
        saved = {n: getattr(V, n) for n in values}
        try:
            for n, v in values.items():
                setattr(V, n, v)
            yield
        finally:
            for n, v in saved.items():
                setattr(V, n, v)

    # 2 — the old owner is walked like any other script: a copy of it that states the four values again is named.
    def _old_owner_walked():
        with tempfile.TemporaryDirectory() as td:
            d = pathlib.Path(td)
            (d / VOCAB_FILE).write_bytes((SCRIPTS / VOCAB_FILE).read_bytes())
            stated = 'X = ("open", "parked", "needs-you", "done")\n'
            (d / "backlog_status.py").write_text(pathlib.Path(__file__).read_text(encoding="utf-8") + stated,
                                                 encoding="utf-8")
            named = value_statement_files(d, _suite_names(), skip=VOCAB_FILE)
            (d / "backlog_status.py").write_bytes(pathlib.Path(__file__).read_bytes())
            return named, value_statement_files(d, _suite_names(), skip=VOCAB_FILE)

    case("case 1.2 walks the old owner: a copy stating the four values again is named", _old_owner_walked,
         (["backlog_status.py"], []))

    # 3 — every name of Produces is the owner's object, at rest and inside a rebinding; none of the five is bound here.
    def _reexported():
        rest = [n for n in produces if getattr(me, n) is not getattr(V, n)]
        fresh = {n: object() for n in five}
        with rebound(**fresh):
            inside = [n for n in five if getattr(me, n) is not fresh[n]]
        return rest, inside, [n for n in five if n in vars(me)]

    case("every moved name is the owner's object, at rest and inside a rebinding, and none of the five is bound "
         "here", _reexported, ([], [], []))

    # 3b — this module's own code reads the rebound value, never a snapshot taken at import.
    def _own_code_reads_owner():
        row = {"status": "parked ✅ shipped", "sev": "🟡", "closed": True, "was": "🟡"}
        before = ("contradicted-by-tick" in reasons(row, lambda r: False), classify("zz-test x"))
        with rebound(STATUSES=tuple(V.STATUSES) + ("zz-test",), CLOSED=frozenset({"done", "parked"})):
            inside = ("contradicted-by-tick" in reasons(row, lambda r: False), classify("zz-test x"))
        return before, inside

    case("a rebinding of the owner reaches this module's classify and reasons", _own_code_reads_owner,
         ((True, None), (False, "zz-test")))

    # 4 — PENDING is live under the old name, inside a binding entered in the owner and after it.
    def _pending_live():
        before = me.PENDING
        pins = {7: "aaaaaaaaaaaa"}
        with V.bound_pending(pins):
            inside, owner = me.PENDING, V.PENDING
        return inside == pins and inside is owner and inside is not before, me.PENDING is before

    case("PENDING is live under the old name, inside a binding of the owner and after it", _pending_live,
         (True, True))

    # 4b — an assignment through the old name is refused and leaves nothing behind.
    def _write_refused():
        out = []
        for n in five + ("row_pin",):
            owner = getattr(V, n)
            try:
                setattr(me, n, object())
                msg = "no error"
            except AttributeError as e:
                msg = str(e)
            out.append((f"backlog_vocab.{n}" in msg, getattr(V, n) is owner, getattr(me, n) is owner,
                        n in vars(me) and n in five))
        return out

    case("an assignment through the old name is refused, naming the owner, and shadows nothing", _write_refused,
         [(True, True, True, False)] * 6)

    # 4b (r1 CX-M1 / CL-L1) — a `del` through the old name is refused too: before the fold `del backlog_status.row_pin`
    # succeeded and the name stopped answering (the module `__getattr__` forwards only the five rebound names).
    # The twelve names are an INDEPENDENT literal here, never `VOCAB_NAMES`, so a name dropped from the guard's own
    # set is red. A `del` that does succeed is undone at the end, so later cases see the module whole.
    twelve = ("STATUSES", "NEEDS_YOU", "CLOSED", "EVERY_ROW", "row_pin", "ROOT", "RECORD_PATH", "norm_ask_path",
              "load_record", "PENDING", "is_pending", "bound_pending")

    def _del_refused():
        out, kept = [], {n: vars(me)[n] for n in twelve if n in vars(me)}
        try:
            for n in twelve:
                owner = getattr(V, n)
                try:
                    delattr(me, n)
                    msg = "no error"
                except AttributeError as e:
                    msg = str(e)
                out.append((f"backlog_vocab.{n}" in msg, getattr(V, n) is owner, getattr(me, n, None) is owner))
        finally:
            for n, v in kept.items():
                if n not in vars(me):
                    vars(me)[n] = v
        return out

    case("a del through the old name is refused, naming the owner, and every name still answers", _del_refused,
         [(True, True, True)] * 12)

    # 6 — RECORD_PATH has one binding, and it is beside the script, from another directory.
    def _one_record_path():
        probe = ("import sys; sys.path.insert(0, sys.argv[1]); import backlog_status as s, backlog_vocab as v; "
                 "print(s.RECORD_PATH == v.RECORD_PATH); print(v.RECORD_PATH)")
        with tempfile.TemporaryDirectory() as d:
            out = subprocess.run([sys.executable, "-c", probe, str(SCRIPTS)], cwd=d, capture_output=True, text=True,
                                 timeout=120).stdout.split("\n")
        return out[:2]

    case("RECORD_PATH has one binding, beside the script, read from another directory", _one_record_path,
         ["True", str(SCRIPTS / "backlog-status-migration.json")])

    # 9b — run as `__main__`, the vocabulary is the one object `import backlog_status` reaches.
    def _main_alias():
        child = ("import sys\n"
                 "P = sys.argv[1]\n"
                 "sys.path.insert(0, sys.argv[2]); sys.argv = [P]\n"
                 "g = sys.modules['__main__'].__dict__\n"
                 "g['__file__'] = P\n"
                 "try:\n"
                 "    exec(compile(open(P, encoding='utf-8').read(), P, 'exec'), g)\n"
                 "except SystemExit:\n"
                 "    pass\n"
                 "with bound_pending({7: 'aaaaaaaaaaaa'}):\n"
                 "    import backlog_status\n"
                 "    print(backlog_status.PENDING is g['PENDING'] and g['PENDING'] == {7: 'aaaaaaaaaaaa'})\n")
        with tempfile.TemporaryDirectory() as d:
            p = subprocess.run([sys.executable, "-c", child, str(SCRIPTS / VOCAB_FILE), str(SCRIPTS)], cwd=d,
                               capture_output=True, text=True, timeout=120)
        return p.stdout.strip().split("\n")[-1:]

    case("a binding entered in the vocabulary run as __main__ is what backlog_status reads", _main_alias, ["True"])

    # 10 — the vocabulary answers for itself, beside only `fixture_git.py`.
    def _answers_for_itself():
        with tempfile.TemporaryDirectory() as td:
            d = pathlib.Path(td)
            for n in (VOCAB_FILE, "fixture_git.py"):
                (d / n).write_bytes((SCRIPTS / n).read_bytes())
            p = subprocess.run([sys.executable, str(d / VOCAB_FILE), "--self-test"], cwd=td, capture_output=True,
                               text=True, timeout=240)
        lines = p.stdout.split("\n")
        named = [ln for ln in lines if ln.startswith("NOT RUN: ")]
        return p.returncode == 0 or (p.returncode == 4 and f"{len(named)} cases NOT RUN" in lines and named != [])

    case("the vocabulary's own suite passes beside only fixture_git.py", _answers_for_itself)

    # W-8 (the plan's wiring pins): a step of ci.yml runs the vocabulary's suite. The same workflow with that step's
    # `run:` made "true" and the command kept as a comment still holds the text, and is red: a substring match is not
    # the pin. Here, not in `backlog_vocab.py`, so the shipped module reads no file of this repository's CI.
    def _w8():
        cmd = "python3 scripts/backlog_vocab.py --self-test"
        step = re.compile(rf"^ *(?:- )?run: {re.escape(cmd)}$", re.M)
        wf = (SCRIPTS.parent / ".github" / "workflows" / "ci.yml").read_text(encoding="utf-8")
        off = step.sub(lambda m: m[0].replace(f"run: {cmd}", f'run: "true"  # {cmd}'), wf)
        return len(step.findall(wf)), cmd in off, len(step.findall(off))
    case("W-8: a step of ci.yml runs backlog_vocab.py --self-test; disabled with the command left in a comment, it is "
         "red", _w8, (1, True, 0))


def _self_test() -> int:
    """The suite, inside `fixture_git.isolated()`: every `--self-test` runs isolated (backlog #382)."""
    import fixture_git
    with fixture_git.isolated():
        return _self_test_body()


def _self_test_body() -> int:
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

    # 3.22 — FIRST, before any fixture is built: without one module object every parser call below raises
    # (a pending set the parser never sees), and a raise outside a case ends the suite before this case could
    # name the defect (PR #760 CI shard 1, the `sys.modules.setdefault` mutant).
    case("the CLI and the page parser share one module object",
         lambda: [l for l in subprocess.run([sys.executable, str(pathlib.Path(__file__).resolve()), "--probe-identity"],
                                            capture_output=True, text=True, timeout=120).stdout.split("\n")
                  if l.startswith("same module")],
         ["same module: yes", "same module: yes"])

    # An INDEPENDENT literal of the four values (this repository's rule for a case over a set: loop an
    # independent copy, never the code's own set). Case 1.2 skips this function's body for exactly that reason.
    four = ("open", "parked", "needs-you", "done")
    # Every fixture below is built AS A CASE (`fixture_git.setup`, backlog #977): a raise in one is the FAILED case
    # `setup: <name>`, and the cases after it still run — the ones that need it fail by name, inside themselves.
    GB = fixture_git.setup("load gen-backlog-page", lambda: _load("gen-backlog-page"), case)

    def _rows(items, found=None) -> list[dict]:
        """Rows through today's `gen-backlog-page.parse` (in S1 it has no pending set), over a fixture text with
        the six-column `## Items` table and, when `found` is given, the three-column `## Found during testing`."""
        text = ["## Items", "", "| # | Item | Touches | Size | Bundle | Status |",
                "|---|---|---|---|---|---|"]
        text += [f"| {n} | {item} | x | S | — | {status} |" for n, item, status in items]
        if found:
            text += ["", "## Found during testing", "", "| # | Item | Status |", "|---|---|---|"]
            text += [f"| {n} | {item} | {status} |" for n, item, status in found]
        unread: list[str] = []
        with bound_pending(EVERY_ROW):     # the classifier's world: legacy rows, read by today's rule (Task 5)
            rows = GB.parse(text, unread)
        if unread:
            raise AssertionError(f"the fixture left lines unread: {unread}")
        return rows

    # "the four values are these four, in this order" MOVED to `backlog_vocab.py`'s suite (explain wave 2, Task 5b).

    def _walk_cases():
        import tempfile
        # Behaviour 1 (explain wave 2, Task 5b): with nothing skipped, the one file stating them is the vocabulary.
        real = (value_statement_files(SCRIPTS, _suite_names(), skip=VOCAB_FILE),
                value_statement_files(SCRIPTS, _suite_names(), skip=""))
        forms = {
            "a_tuple.py": 'X = ("open", "parked", "needs-you", "done")\n',
            "b_dictkeys.py": 'X = {"open": 1, "parked": 2, "needs-you": 3, "done": 4}\n',
            "c_dictvalues.py": 'X = {1: "open", 2: "parked", 3: "needs-you", 4: "done"}\n',
            "d_split.py": 'X = "open parked needs-you done".split()\n',
            "e_pipes.py": 'X = "open|parked|needs-you|done"\n',
            "f_consts.py": 'A = "open"\nB = "parked"\nC = "needs-you"\nD = "done"\n',
            "g_selftest_only.py": ('def _self_test():\n    t = ("open", "parked", "needs-you", "done")\n'
                                   '    def inner():\n        return {"open": 1, "parked": 2, "needs-you": 3, "done": 4}\n'
                                   '    return t, inner\n'),
            "h_docstring_only.py": '"""The values are open, parked, needs-you and done."""\nX = 1\n',
            # Since backlog #382 a suite's body is its own top-level `_self_test_body`, and a large suite splits
            # its cases into more top-level `_self_test_cases*` functions: each is a self-test too.
            "i_selftest_body.py": 'def _self_test_body():\n    return ("open", "parked", "needs-you", "done")\n',
            "j_selftest_cases.py": ('def _self_test_cases_768():\n'
                                    '    return {"open": 2, "parked": 1, "needs-you": 0, "done": 1}\n'),
        }
        with tempfile.TemporaryDirectory() as td:
            d = pathlib.Path(td)
            for n, src in forms.items():
                (d / n).write_text(src, encoding="utf-8")
            temp = value_statement_files(d, _suite_names(), skip="")
            # check-fixture-variation: a SECOND skip list, empty, so the walker's skip is told from a constant —
            # with nothing skipped, the self-test-only file states the values too.
            unskipped = value_statement_files(d, (), skip="a_tuple.py")
        return real, sorted(temp), sorted(unskipped)

    case("no other script states the four values", _walk_cases,
         (([], ["backlog_vocab.py"]), ["a_tuple.py", "b_dictkeys.py", "c_dictvalues.py", "d_split.py", "e_pipes.py", "f_consts.py"],
          ["b_dictkeys.py", "c_dictvalues.py", "d_split.py", "e_pipes.py", "f_consts.py", "g_selftest_only.py",
           "i_selftest_body.py", "j_selftest_cases.py"]))

    # check-fixture-variation: `classify` is also called here on literal cells, not only through `_rows`, and these
    # two take its other branch — a cell that already opens with one of the four values is that value.
    # An INDEPENDENT copy of the word map (spec Decision 2), entry by entry: a word moved to another value is red.
    word_map = {"OPEN": "open", "FILED": "open", "PENDING": "open", "REOPENED": "open", "CLOSED": "done",
                "DONE": "done", "FIXED": "done", "MERGED": "done", "RESOLVED": "done", "SHIPPED": "done",
                "PARKED": "parked", "DEFERRED": "parked"}
    case("every mapped word maps to one of the four",
         lambda: (set(WORD_MAP.values()) <= set(four), "needs-you" not in WORD_MAP.values(), WORD_MAP == word_map,
                  [classify(c) for c in ("parked since 12-01", "needs-you")]),
         (True, True, True, ["parked", "needs-you"]))

    case("the first word is read past glyphs and emphasis",
         lambda: [first_word(c) for c in ("🟡 **OPEN** — x", "✅ CLOSED 2026-10-01", "*filed* 11-02")],
         ["OPEN", "CLOSED", "filed"])

    case("a leading was or filed parenthetical is skipped",
         lambda: [first_word(c) for c in ("(was OPEN) DONE — x", "🟢 (filed 11-02) **PARKED**")],
         ["DONE", "PARKED"])

    case("the skip stops at the matching parenthesis",
         lambda: [first_word(c) for c in ("(was OPEN (see PR 12) then BUILT) FIXED", "(was OPEN FIXED")],
         ["FIXED", ""])

    case("a parenthetical that is not was or filed is not skipped", lambda: first_word("(partly) DONE"), "partly")

    case("a cell with no word has none",
         lambda: [first_word(c) for c in ("", "✅", "— 2026", "✅ 2026-12-10 (branch x)")], ["", "", "", ""])

    def _both_tables():
        rows = _rows([(1, "🟡 **A**", "Open"), (2, "🟡 **B**", "fixed"), (3, "🟡 **C**", "Deferred"),
                      (4, "🟡 **D**", "BUILT"), (5, "🟡 **E**", "parked x")],
                     [(6, "🟡 **F**", "pending")])
        return [(r["section"], classify(r["status"])) for r in rows]

    case("the map is read without regard to case, in both tables", _both_tables,
         [("Items", "open"), ("Items", "done"), ("Items", "parked"), ("Items", None), ("Items", "parked"),
          ("Found during testing", "open")])

    GT = fixture_git.setup("load goal-tree", lambda: _load("goal-tree"), case)

    def _one(item: str, status: str, needs_owner=None) -> list[str]:
        return reasons(_rows([(7, item, status)])[0], needs_owner or GT.legacy_needs_owner)

    case("an unmapped first word is the owner's", lambda: _one("🟡 **T**", "BUILT 12-01"), ["unmapped"])

    case("an open word beside a tick is the owner's",
         lambda: [_one("🟡 **T**", "OPEN ✅ landed"), _one("✅ (was 🟡) **T**", "OPEN"), _one("🟡 **T**", "OPEN")],
         [["contradicted-by-tick"], ["contradicted-by-tick"], []])

    # Every value but `done` beside a tick contradicts it — `parked` and `needs-you` as much as `open`.
    case("a parked or needs-you value beside a tick is the owner's",
         lambda: [_one("🟡 **T**", "PARKED ✅ landed"), _one("✅ (was 🟡) **T**", "parked"),
                  _one("🟡 **T**", "needs-you ✅ answered"), _one("🟡 **T**", "PARKED"), _one("🟡 **T**", "needs-you x")],
         [["contradicted-by-tick"], ["contradicted-by-tick"], ["contradicted-by-tick"], [], []])

    case("a done word on a row that reads open is the owner's",
         lambda: _one("🟡 **T**", "🟢 fixed on branch, ⏳ not merged"), ["done-word-reads-open"])

    case("only an unanswered owner marker makes a candidate",
         lambda: [_one("🟡 **T**", "OPEN — NEEDS-OWNER pick A"),
                  _one("🟡 **T**", "OPEN — NEEDS-OWNER answered — the owner chose A"),
                  "needs-you-candidate" in _one("🟡 **T**", "✅ OPEN — NEEDS-OWNER pick A"),
                  # check-fixture-variation: a hand-built row and a STUB predicate, so `row` and `needs_owner` each
                  # see a second value — and the candidate is the predicate's answer, not the marker's presence.
                  reasons({"status": "OPEN — no marker", "sev": "🟡", "closed": False, "was": ""}, lambda r: True)],
         [["needs-you-candidate"], [], False, ["needs-you-candidate"]])

    case("reasons stack in a fixed order", lambda: _one("✅ **T**", "BUILT — NEEDS-OWNER pick"),
         ["unmapped", "needs-you-candidate", "item-tick-without-severity"])

    # The plan's 1.15 says "Status `DONE`, closed"; today's rule reads a Status with no ✅ as OPEN whatever the
    # Item cell says (`status_closed`), so the closed rows here say `✅ DONE` — otherwise each would ALSO carry
    # `done-word-reads-open`, which is not what this case is about.
    case("an item tick without one recorded severity is the owner's",
         lambda: [_one("✅ **T**", "✅ DONE"), _one("✅ (was 🟡, then 🔴) **T**", "✅ DONE"),
                  _one("✅ (was 🟡) **T**", "✅ DONE"), _one("🟡 **T** ✅ later", "✅ DONE")],
         [["item-tick-without-severity"], ["item-tick-without-severity"], [], []])

    # ── Task 2: the owner list and the ask's text ──────────────────────────────────────────────────────────────
    AS = fixture_git.setup("load check-ask-store", lambda: _load("check-ask-store"), case)
    clean_rows = fixture_git.setup("the clean rows", lambda: _rows(
        [(11, "🟡 **A**", "OPEN"), (12, "🟡 **B**", "DONE ✅"), (13, "🟡 **C**", "PARKED"), (14, "🟡 **D**", "open x")]),
        case)

    case("a clean row is not on the list",
         lambda: (owner_list(clean_rows, GT.legacy_needs_owner), counts(clean_rows, GT.legacy_needs_owner)["clean"]),
         ([], {"open": 2, "parked": 1, "needs-you": 0, "done": 1}))

    # One row per reason: 1.10's, 1.11's, 1.12's, 1.13's and 1.15's, with a STUB predicate true for row 4 only.
    reason_rows = fixture_git.setup("the one-row-per-reason rows", lambda: _rows(
        [(1, "🟡 **T**", "BUILT 12-01"), (2, "🟡 **T**", "OPEN ✅ landed"),
         (3, "🟡 **T**", "🟢 fixed on branch, ⏳ not merged"), (4, "🟡 **T**", "OPEN — NEEDS-OWNER pick A"),
         (5, "✅ (was 🟡, then 🔴) **T**", "✅ DONE")]), case)
    only_4 = lambda r: r["num"] == 4                                                  # noqa: E731

    case("each reason puts its row on the list",
         lambda: [(e["num"], e["reasons"][0], e["proposed"], e["proposed_item"])
                  for e in owner_list(reason_rows, only_4)],
         [(1, "unmapped", "open", None), (2, "contradicted-by-tick", "done", None),
          (3, "done-word-reads-open", "open", None), (4, "needs-you-candidate", "open", None),
          (5, "item-tick-without-severity", "done", "🟡")])

    case("the list is grouped by first reason then row number",
         lambda: [e["num"] for e in owner_list(
             _rows([(30, "🟡 **T**", "BUILT"), (10, "🟡 **T**", "OPEN ✅"), (20, "🟡 **T**", "BUILT"),
                    (5, "🟡 **T**", "OPEN ✅"), (40, "🟡 **T**", "BUILT"), (1, "🟡 **T**", "OPEN ✅"),
                    # stacked reasons (unmapped, then the item tick): grouped by the FIRST
                    (15, "✅ **T**", "BUILT")]),
             GT.legacy_needs_owner)],
         [15, 20, 30, 40, 1, 5, 10])

    def _adds_up():
        c = counts(reason_rows + clean_rows, only_4)
        # 1.14's row: three stacked reasons, counted ONCE, under the first.
        stacked = counts(_rows([(6, "✅ **T**", "BUILT — NEEDS-OWNER pick")]), GT.legacy_needs_owner)["owner"]
        return (c["rows"], sum(c["clean"].values()) + sum(c["owner"].values()),
                stacked == {"unmapped": 1, "contradicted-by-tick": 0, "done-word-reads-open": 0,
                            "needs-you-candidate": 0, "item-tick-without-severity": 0})

    case("the counts add up to the rows read", _adds_up, (9, 9, True))

    def _accepted():
        import tempfile
        text = ask_text(owner_list(reason_rows, only_4), counts(reason_rows, only_4), "abc1234")
        with tempfile.TemporaryDirectory() as td:
            write_ask(pathlib.Path(td) / "2026-12-15-backlog-status.md", text)
            asks, problems = AS.read_asks(pathlib.Path(td))
        return (len(asks), problems, AS.decision_errors(text, "needs-you"), GT.identity(text),
                AS.answer_line(text))

    case("the ask is one the ask store accepts", _accepted, (1, [], [], (471, "decision"), None))

    def _lists_exactly():
        out = []
        three = owner_list(reason_rows, only_4)[:3]
        empty = {"num": 9, "section": "Items", "reasons": [], "first_word": "OPEN", "proposed": "open",
                 "needs_item": False, "proposed_item": None, "status_head": "OPEN"}
        for entries, c, commit in ((three, counts(reason_rows, only_4), "abc1234"),
                                   (owner_list(reason_rows, only_4)[1:] + [empty],
                                    counts(reason_rows + clean_rows, GT.legacy_needs_owner), "def5678")):
            text = ask_text(entries, c, commit)
            lines = text.split("\n")
            listed = sorted(int(m.group(1)) for m in (re.match(r"\| backlog #(\d+) \|", l) for l in lines) if m)
            pending = lines[lines.index(next(l for l in lines if l.startswith("### pending, no reason now"))) + 4:] \
                if any(l.startswith("### pending, no reason now") for l in lines) else []
            out.append((any(re.search(r"pin:", l) for l in lines), listed == sorted(e["num"] for e in entries),
                        bool(pending) and pending[0].startswith("| backlog #9 |"),
                        f"Measured at {commit}: {c['rows']} rows read" in text,
                        all(f"{v} {n}" in text for v, n in c["clean"].items()),
                        all(f"{r} {n}" in text for r, n in c["owner"].items())))
        return out

    case("the ask's text holds no pin and lists every entry it is given", _lists_exactly,
         [(False, True, False, True, True, True), (False, True, True, True, True, True)])

    def _cells_hold():
        rows = _rows([(8, "🟡 **T**", "BUILT `x` ¦ y")])
        rows[0]["status"] = "BUILT `x` | y"          # a pipe no markdown table could carry, set after the parse
        text = ask_text(owner_list(rows, GT.legacy_needs_owner), counts(rows, GT.legacy_needs_owner), "abc1234")
        table = [l for l in text.split("\n") if l.startswith("|")]
        return sorted({l.count("|") for l in table}), [l.split(" | ")[1] for l in table[2:]]

    case("a status holding a pipe or a backtick cannot break the ask's table", _cells_hold,
         ([6], ["`BUILT 'x' ¦ y`"]))

    def _quoted_refs():
        CRN = _load("check-reference-namespace")
        rows = _rows([(8, "🟡 **T**", "BLOCKED on #22 / M5"), (9, "🟠 **U**", "half done at #59, rest open")])
        text = ask_text(owner_list(rows, GT.legacy_needs_owner), counts(rows, GT.legacy_needs_owner), "abc1234")
        table = [l for l in text.split("\n") if l.startswith("| backlog #")]
        return len(table), CRN.violations("docs/asks/2026-01-02-x.md", table)

    case("a row's own bare #N, quoted in the ask, is not a reference the ask makes", _quoted_refs, (2, []))

    def _no_blanket():
        text = ask_text(owner_list(reason_rows, only_4), counts(reason_rows, only_4), "abc1234")
        return (any(re.search(r"all proposed", l, re.IGNORECASE) for l in text.split("\n")),
                "each naming one listed row" in text)

    case("the ask offers no blanket answer", _no_blanket, (False, True))

    def _never_overwritten():
        import tempfile
        with tempfile.TemporaryDirectory() as td:
            p = pathlib.Path(td) / "2026-12-15-x.md"
            p.write_bytes(b"# already here\n")
            try:
                write_ask(p, "# a new question\n")
                refused = False
            except ValueError:
                refused = True
            return refused, p.read_bytes()

    case("an existing ask is never overwritten", _never_overwritten, (True, b"# already here\n"))

    def _over_cap():
        import tempfile
        cap = AS.MAX_ASK_BYTES
        with tempfile.TemporaryDirectory() as td:
            out = []
            for size in (cap + 1, cap):
                p = pathlib.Path(td) / f"2026-12-15-x{size}.md"
                try:
                    write_ask(p, "x" * size)
                    said = "written"
                except ValueError as e:
                    said = str(e)
                out.append((f"{size} bytes" in said, p.exists()))
            return out

    case("an ask over the store's cap is refused, and nothing is written", _over_cap,
         [(True, False), (False, True)])

    def _cut_to_80():
        long = "BUILT " + "y" * 194
        rows = _rows([(9, "🟡 **T**", long), (10, "🟡 **T**", "BUILT short")])
        text = ask_text(owner_list(rows, GT.legacy_needs_owner), counts(rows, GT.legacy_needs_owner), "abc1234")
        cells = {n: next(l for l in text.split("\n") if l.startswith(f"| backlog #{n} |")).split("|")[2].strip()
                 .strip("`") for n in (9, 10)}       # the cell is a code span (a quotation); its text is what is cut
        return len(long), cells[9] == long[:80], cells[10]

    case("a long status is cut to 80 characters in the ask's table", _cut_to_80, (200, True, "BUILT short"))

    def _owner_list_writes_nothing():
        import contextlib
        import hashlib as _h
        import io
        import subprocess as _sp
        import tempfile
        with tempfile.TemporaryDirectory() as td:
            root = pathlib.Path(td)
            (root / "docs").mkdir()
            b = root / "docs" / "backlog.md"
            b.write_text("## Items\n\n| # | Item | Touches | Size | Bundle | Status |\n|---|---|---|---|---|---|\n"
                         "| 1 | 🟡 **A** | x | S | — | OPEN |\n| 2 | 🟡 **B** | x | S | — | BUILT |\n",
                         encoding="utf-8")
            for args in (["init", "-q"], ["add", "-A"], ["-c", "user.name=t", "-c", "user.email=t@e", "commit",
                                                         "-qm", "x"]):
                _sp.run(["git", "-C", td, *args], check=True, capture_output=True)
            before = _h.sha256(b.read_bytes()).hexdigest()
            buf = io.StringIO()
            with contextlib.redirect_stdout(buf):
                rc = main(["--owner-list", "--root", td])
                missing = main(["--owner-list", "--root", str(root / "nowhere")])
            return before == _h.sha256(b.read_bytes()).hexdigest(), rc, missing, "2 rows read" in buf.getvalue()

    case("producing the list does not write the backlog", _owner_list_writes_nothing, (True, 0, 2, True))

    def _repo(td: str, backlog: str | None, commit: bool = True) -> str:
        import subprocess as _sp
        root = pathlib.Path(td)
        (root / "docs").mkdir(parents=True, exist_ok=True)
        if backlog is not None:
            (root / "docs" / "backlog.md").write_text(backlog, encoding="utf-8")
        if commit:
            for args in (["init", "-q"], ["add", "-A"], ["-c", "user.name=t", "-c", "user.email=t@e", "commit",
                                                         "--allow-empty", "-qm", "x"]):
                _sp.run(["git", "-C", td, *args], check=True, capture_output=True)
        return td

    def _run(root: str) -> tuple[int, str]:
        import contextlib
        import io
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            rc = main(["--owner-list", "--root", root])
        return rc, buf.getvalue()

    two = ("## Items\n\n| # | Item | Touches | Size | Bundle | Status |\n|---|---|---|---|---|---|\n"
           "| 1 | 🟡 **A** | x | S | — | OPEN |\n| 2 | 🟡 **B** | x | S | — | BUILT |\n")

    def _refuses():
        import tempfile
        import types
        out = []
        with tempfile.TemporaryDirectory() as td:
            d = pathlib.Path(td)
            texts = {"empty": "", "no table": "# Backlog\n\nNothing here yet.\n",
                     "unread": two + "| **3** | 🟡 **C** | x | S | — | OPEN |\n",
                     "short row": two + "| 3 | 🟡 **C** | x | S | OPEN |\n"}
            for name, text in texts.items():
                out.append((name,) + _run(_repo(str(d / name.replace(" ", "-")), text)))
            # Bytes that are not UTF-8, inside a row's cell, COMMITTED (the count reads the commit's file):
            # refused, never a traceback (R2-CX-L2).
            (d / "notutf8" / "docs").mkdir(parents=True)
            (d / "notutf8" / "docs" / "backlog.md").write_bytes(
                two.encode("utf-8") + "| 3 | 🟡 **C** | x | S | — | OPEN ".encode("utf-8") + b"\xff\xfe |\n")
            out.append(("not utf-8",) + _run(_repo(str(d / "notutf8"), None)))
            out.append(("no git",) + _run(_repo(str(d / "nogit"), two, commit=False)))
            # A repository with no commit yet, its backlog STAGED: `rev-parse HEAD` fails inside a real repository
            # and there is no commit to name. Staged, because without that refusal the id is empty and
            # `git show :./docs/backlog.md` reads the INDEX's file — counted, rc 0, with no commit.
            unborn = _repo(str(d / "unborn"), two, commit=False)
            import subprocess as _sp
            _sp.run(["git", "-C", unborn, "init", "-q"], check=True, capture_output=True)
            _sp.run(["git", "-C", unborn, "add", "-A"], check=True, capture_output=True)
            out.append(("no commit",) + _run(unborn))
            # A parser that DROPS a row and says nothing: the numbered lines are the independent count.
            real = _load("gen-backlog-page")
            _LOADED["gen-backlog-page"] = types.SimpleNamespace(
                parse=lambda lines, unread: real.parse(lines, unread)[:-1], ShapeError=real.ShapeError)
            try:
                out.append(("drops a row",) + _run(_repo(str(d / "drops"), two)))
            finally:
                _LOADED["gen-backlog-page"] = real
        return [(name, rc, "CANNOT RUN" in said and "NOT CHECKED" in said, "rows read" in said)
                for name, rc, said in out]

    case("the owner list refuses a backlog it cannot read whole", _refuses,
         [(n, 2, True, False) for n in ("empty", "no table", "unread", "short row", "not utf-8", "no git",
                                        "no commit", "drops a row")])

    def _commits_file():
        # Phase 6 (architecture-review-2026-12-15-backlog-status-owner-list.md): the count is the bytes of the
        # commit the line names, whatever the working tree holds. Five inputs: clean; a third row edited in,
        # unstaged; the same, staged; that row committed (the label and the count both move); and a commit that
        # lands between the command's two git calls (a stand-in `git` on PATH commits a staged fourth row once
        # `rev-parse` has answered) — the line still names the commit whose file it counted.
        import os
        import re as _re
        import shutil
        import subprocess as _sp
        import tempfile
        three = two + "| 3 | 🟡 **C** | x | S | — | OPEN |\n"
        four = three + "| 4 | 🟡 **D** | x | S | — | OPEN |\n"
        label = lambda s: (_re.search(r"Measured at (\S+?):", s) or [None, None])[1]   # noqa: E731
        out = []
        with tempfile.TemporaryDirectory() as td:
            root = _repo(str(pathlib.Path(td) / "r"), two)
            b = pathlib.Path(root) / "docs" / "backlog.md"
            git = lambda *a: _sp.run(["git", "-C", root, "-c", "user.name=t", "-c", "user.email=t@e", *a],  # noqa: E731
                                     check=True, capture_output=True, text=True).stdout.strip()
            head = lambda: git("rev-parse", "HEAD")[:9]   # noqa: E731

            def look(name: str, rows: int, want_head: str) -> None:
                rc, said = _run(root)
                out.append((name, rc, label(said) == want_head, f"{rows} rows read" in said))

            first = head()
            look("clean", 2, first)
            b.write_text(three, encoding="utf-8")
            look("edited", 2, first)
            git("add", "-A")
            look("staged", 2, first)
            git("commit", "-qm", "three")
            second = head()
            look("committed", 3, second)
            b.write_text(four, encoding="utf-8")
            git("add", "-A")
            bin_dir = pathlib.Path(td) / "bin"
            bin_dir.mkdir()
            stand_in = bin_dir / "git"
            stand_in.write_text(
                '#!/bin/sh\n"$REAL_GIT" "$@"; rc=$?\n'
                'case " $* " in *" rev-parse "*) if [ ! -e "$RACE_DONE" ]; then : > "$RACE_DONE"; '
                '"$REAL_GIT" -C "$RACE_ROOT" -c user.name=t -c user.email=t@e commit -qm race >/dev/null 2>&1; '
                'fi;; esac\nexit $rc\n', encoding="utf-8")
            stand_in.chmod(0o755)
            saved = {k: os.environ.get(k) for k in ("PATH", "REAL_GIT", "RACE_DONE", "RACE_ROOT")}
            os.environ.update(PATH=f"{bin_dir}{os.pathsep}{os.environ.get('PATH', '')}",
                              REAL_GIT=shutil.which("git") or "git", RACE_DONE=str(pathlib.Path(td) / "raced"),
                              RACE_ROOT=root)
            try:
                look("raced", 3, second)
            finally:
                for k, v in saved.items():
                    if v is None:
                        os.environ.pop(k, None)
                    else:
                        os.environ[k] = v
            out.append(("race happened", head() != second))
        return out

    case("a count is the file of the commit it names, whatever the working tree holds", _commits_file,
         [("clean", 0, True, True), ("edited", 0, True, True), ("staged", 0, True, True),
          ("committed", 0, True, True), ("raced", 0, True, True), ("race happened", True)])

    def _not_in_head():
        # R2-CX-L1: a backlog HEAD does not hold — untracked, or git-ignored, which
        # `git status --porcelain` does not list at all — is refused, and the refusal names the commit.
        import subprocess as _sp
        import tempfile
        out = []
        with tempfile.TemporaryDirectory() as td:
            for name, ignore in (("untracked", False), ("ignored", True)):
                root = pathlib.Path(td) / name
                _repo(str(root), None)
                if ignore:
                    (root / ".gitignore").write_text("docs/backlog.md\n", encoding="utf-8")
                    _sp.run(["git", "-C", str(root), "add", ".gitignore"], check=True, capture_output=True)
                    _sp.run(["git", "-C", str(root), "-c", "user.name=t", "-c", "user.email=t@e", "commit", "-qm",
                             "ignore"], check=True, capture_output=True)
                (root / "docs" / "backlog.md").write_text(two, encoding="utf-8")
                rc, said = _run(str(root))
                sha = _sp.run(["git", "-C", str(root), "rev-parse", "HEAD"], check=True, capture_output=True,
                              text=True).stdout.strip()[:9]
                out.append((name, rc, "CANNOT RUN" in said, f"{sha} holds no docs/backlog.md" in said,
                            "rows read" in said))
        return out

    case("a backlog HEAD does not hold is refused, naming the commit", _not_in_head,
         [("untracked", 2, True, True, False), ("ignored", 2, True, True, False)])

    def _item_whichever():
        rows = _rows([(21, "✅ **T**", "OPEN"), (22, "✅ **T**", "✅ DONE")])
        es = owner_list(rows, GT.legacy_needs_owner)
        text = ask_text(es, counts(rows, GT.legacy_needs_owner), "abc1234")
        lines = text.split("\n")
        return ([(e["num"], e["reasons"][0], e["needs_item"], e["proposed_item"]) for e in es],
                [("item required" in next(l for l in lines if l.startswith(f"| backlog #{n} |"))) for n in (21, 22)],
                "; item <" in text)

    case("an item answer is asked for whichever reason the item tick stacks under", _item_whichever,
         ([(21, "contradicted-by-tick", True, "none"), (22, "item-tick-without-severity", True, "none")],
          [True, True], True))

    def _keyed_by_number():
        head = "| # | Item | Touches | Size | Bundle | Status |\n|---|---|---|---|---|---|\n"
        found = "| # | Item | Status |\n|---|---|---|\n"
        line = "| 7 | 🟡 **T** | x | S | — | OPEN |"
        a = f"## Items\n\n{head}{line}\n\n## Found during testing\n\n{found}| 8 | 🟡 **U** | OPEN |\n"
        moved = f"## Items\n\n{head}| 6 | 🟡 **V** | x | S | — | OPEN |\n\n## Found during testing\n\n{found}{line}\n"
        renamed = a.replace("## Items", "## Things")
        got = [row_lines(t)[7] for t in (a, moved, renamed)]
        pins = {row_pin(row_lines(t)[7]) for t in (a, moved, renamed)}
        # Trailing whitespace is not an edit; a changed Status is.
        same, edited = row_pin(line + "  "), row_pin(line.replace("OPEN", "DONE"))
        try:
            row_lines(a.replace("| 8 | 🟡 **U** | OPEN |", "| 7 | 🟡 **U** | OPEN |"))
            twice = "not refused"
        except ValueError as e:
            twice = str(e)
        return (got == [line] * 3, len(pins), same in pins, edited in pins, "line 5" in twice and "line 11" in twice)

    case("a row is keyed by its number alone, and a repeated number is refused", _keyed_by_number,
         (True, 1, True, False, True))

    _self_test_cases_s2(case)
    _self_test_cases_vocab(case)

    print(f"\n{ok}/{ok + fail} passed")
    if ok + fail != 107:
        print(f"  [DRIFT] the docstring declares 107 cases; the suite ran {ok + fail}")
        return 1
    return 1 if fail else 0


if __name__ == "__main__":
    sys.exit(main())
