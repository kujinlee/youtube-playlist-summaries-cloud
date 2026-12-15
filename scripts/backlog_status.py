#!/usr/bin/env python3
"""The backlog `status` facet's four values, held in ONE place, and the one-time classifier (backlog #471).

    python3 scripts/backlog_status.py --self-test  # 15 cases

Plan: `docs/superpowers/plans/2026-12-13-backlog-status-facet.md`, Task 1 (slice S1).
"""
from __future__ import annotations

import argparse
import ast
import importlib.util
import pathlib
import re
import sys

SCRIPTS = pathlib.Path(__file__).resolve().parent
ROOT = SCRIPTS.parent

# ── THE VOCABULARY — stated here and nowhere else (Decision 1; case 1.2 refuses a second statement) ──────────
STATUSES: tuple[str, ...] = ("open", "parked", "needs-you", "done")
NEEDS_YOU = "needs-you"
CLOSED: frozenset[str] = frozenset({"done"})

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
    if tokens and tokens[0] in STATUSES:
        return tokens[0]
    return WORD_MAP.get(first_word(cell).upper())


def reasons(row: Row, needs_owner) -> list[str]:
    """PURE (given a pure `needs_owner`). Every owner reason that applies to a row as `gen-backlog-page.parse`
    returns it, in `REASONS` order. An empty list is a CLEAN row. `needs_owner` is `goal-tree.needs_owner`,
    passed in (one rule, one place)."""
    status = row["status"]
    value = classify(status)
    out: list[str] = []
    if value is None:
        out.append("unmapped")
    if value in ("open", "parked") and ("✅" in status or row["sev"] == "done"):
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
    return all(re.search(r"(?<![\w-])" + re.escape(w) + r"(?![\w-])", s) for w in STATUSES)


def value_statements(source: str, suite_names) -> list[str]:
    """PURE. Where `source` states the four values: a tuple, list or set literal holding all four; a dict whose
    keys or values hold all four; a string (not a docstring) holding all four as whole words; or four
    module-level string constants, one per value. The bodies of functions named in `suite_names` (and every
    def nested in them) are skipped: a self-test holds an independent literal of the four on purpose."""
    tree = ast.parse(source)
    want = set(STATUSES)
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
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) and node.name in suite_names:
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


# The self-test function names case 1.2's walker skips. ⚠ A COPY of `check-fixture-variation.SUITE_NAMES`, and
# deliberately not a load of it: this file ships in the comprehensibility plugin, and that guard is excluded from
# every package as governance ("never by an executable edge from a package entry-point",
# `docs/marketplace/components.json`), so `check-shipping-sets.py --closure` refused the load as a gap. If the
# guard learns a third spelling, add it here too; a copy that falls behind skips too little, so case 1.2 goes RED
# on the self-test that states the values, never green.
SUITE_NAMES = ("_self_test", "self_test")


def _suite_names() -> tuple[str, ...]:
    """The self-test function names the walker skips (`SUITE_NAMES`)."""
    return SUITE_NAMES


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--self-test", action="store_true")
    a = ap.parse_args(argv)
    if a.self_test:
        return _self_test()
    ap.print_help()
    return 2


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

    # An INDEPENDENT literal of the four values (this repository's rule for a case over a set: loop an
    # independent copy, never the code's own set). Case 1.2 skips this function's body for exactly that reason.
    four = ("open", "parked", "needs-you", "done")
    GB = _load("gen-backlog-page")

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
        rows = GB.parse(text, unread)
        if unread:
            raise AssertionError(f"the fixture left lines unread: {unread}")
        return rows

    case("the four values are these four, in this order",
         lambda: (STATUSES == four, CLOSED == frozenset({"done"}), NEEDS_YOU in STATUSES),
         (True, True, True))

    def _walk_cases():
        import tempfile
        real = value_statement_files(SCRIPTS, _suite_names(), skip=pathlib.Path(__file__).name)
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
         ([], ["a_tuple.py", "b_dictkeys.py", "c_dictvalues.py", "d_split.py", "e_pipes.py", "f_consts.py"],
          ["b_dictkeys.py", "c_dictvalues.py", "d_split.py", "e_pipes.py", "f_consts.py", "g_selftest_only.py"]))

    # check-fixture-variation: `classify` is also called here on literal cells, not only through `_rows`, and these
    # two take its other branch — a cell that already opens with one of the four values is that value.
    case("every mapped word maps to one of the four",
         lambda: (set(WORD_MAP.values()) <= set(four), "needs-you" not in WORD_MAP.values(),
                  [classify(c) for c in ("parked since 12-01", "needs-you")]),
         (True, True, ["parked", "needs-you"]))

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

    GT = _load("goal-tree")

    def _one(item: str, status: str, needs_owner=None) -> list[str]:
        return reasons(_rows([(7, item, status)])[0], needs_owner or GT.needs_owner)

    case("an unmapped first word is the owner's", lambda: _one("🟡 **T**", "BUILT 12-01"), ["unmapped"])

    case("an open word beside a tick is the owner's",
         lambda: [_one("🟡 **T**", "OPEN ✅ landed"), _one("✅ (was 🟡) **T**", "OPEN"), _one("🟡 **T**", "OPEN")],
         [["contradicted-by-tick"], ["contradicted-by-tick"], []])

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

    print(f"\n{ok}/{ok + fail} passed")
    if ok + fail != 15:
        print(f"  [DRIFT] the docstring declares 15 cases; the suite ran {ok + fail}")
        return 1
    return 1 if fail else 0


if __name__ == "__main__":
    sys.exit(main())
