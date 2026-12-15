#!/usr/bin/env python3
"""The backlog `status` facet's four values, held in ONE place, and the one-time classifier (backlog #471).

    python3 scripts/backlog_status.py --self-test  # 33 cases

Plan: `docs/superpowers/plans/2026-12-13-backlog-status-facet.md`, Task 1 (slice S1).
"""
from __future__ import annotations

import argparse
import ast
import hashlib
import importlib.util
import pathlib
import re
import subprocess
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
    if value in STATUSES and value not in CLOSED and ("✅" in status or row["sev"] == "done"):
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
    module-level string constants, one per value. The bodies of functions whose names START with one of
    `suite_names` (and every def nested in them) are skipped: a self-test holds an independent literal of the four
    on purpose, and a suite lives in `_self_test`, its `_self_test_body` and any `_self_test_cases*` it splits."""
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


def _suite_names() -> tuple[str, ...]:
    """The self-test function names the walker skips (`SUITE_NAMES`)."""
    return SUITE_NAMES


# ── THE OWNER LIST AND THE ASK'S TEXT (Task 2) ──────────────────────────────────────────────────────────────────
# The owner list is the classifier's view (the rows that stay pending at the migration). The ask lists EXACTLY the
# entries it is given — Task 3's `ask_entries` chooses them, never this module's list.
ITEM_REASON = "item-tick-without-severity"
ASK_DECISION = "decision: backlog #471"
_ROW = re.compile(r"^\|\s*(\d+)\s*\|")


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
    clean = {v: 0 for v in STATUSES}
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
        m = _ROW.match(line)
        if not m:
            continue
        n = int(m.group(1))
        if n in out:
            raise ValueError(f"row {n} appears twice: line {where[n]} and line {i}")
        out[n] = line
        where[n] = i
    return out


def row_pin(line: str) -> str:
    """PURE. The first 12 hex digits of the SHA-256 of the row's line, trailing whitespace stripped."""
    return hashlib.sha256(line.rstrip().encode("utf-8")).hexdigest()[:12]


def _counts_line(c: dict, commit: str) -> str:
    clean = ", ".join(f"{v} {c['clean'][v]}" for v in STATUSES)
    owner = ", ".join(f"{r} {c['owner'][r]}" for r in REASONS)
    return (f"Measured at {commit}: {c['rows']} rows read. Settled by the rule: {clean}. "
            f"Left to you, by first reason: {owner}.")


_HEAD = "| Row | Status now | Proposed | Reasons | Item |"


def _table_line(e: dict) -> str:
    item = (f"item required (proposed {e['proposed_item'] or 'none'})" if e["needs_item"] else "")
    why = ", ".join(e["reasons"]) or "none now"
    return f"| backlog #{e['num']} | {e['status_head']} | {e['proposed']} | {why} | {item} |"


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
            "Below a line that is exactly the answer heading (`## Answer`), write at most one line per listed row:",
            "", f"    - backlog #N: <{'|'.join(STATUSES)}>",
            "    - backlog #N: <value>; item <🔴|🟠|🟡|🟢|none>    (a row marked item required takes this form)", "",
            "Any other line after the answer heading is read as a note and ignored.", ""]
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
    GB = _load("gen-backlog-page")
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
    unread: list[str] = []
    try:
        rows = GB.parse(text.split("\n"), unread)
        numbered = row_lines(text)
    except (GB.ShapeError, ValueError) as e:
        return refuse(f"{path} does not parse: {e}")
    if unread:
        return refuse(f"the parser left {len(unread)} line(s) unread, first: {unread[0]!r}")
    if not rows or sorted(r_["num"] for r_ in rows) != sorted(numbered):
        return refuse(f"{path} has {len(numbered)} numbered table line(s) and the parser read {len(rows)} row(s): "
                      "the backlog was not read whole")
    print(_counts_line(counts(rows, GT.needs_owner), sha[:9]))
    return 0


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--self-test", action="store_true")
    ap.add_argument("--owner-list", action="store_true",
                    help="print the counts over HEAD's docs/backlog.md, labelled with that commit; writes nothing")
    ap.add_argument("--root", type=pathlib.Path, default=ROOT,
                    help="the checkout whose HEAD's docs/backlog.md is read (default: this one)")
    a = ap.parse_args(argv)
    if a.self_test:
        return _self_test()
    if a.owner_list:
        return owner_list_main(a.root)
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
         lambda: (STATUSES == four, CLOSED == frozenset({"done"}), NEEDS_YOU == "needs-you", NEEDS_YOU in STATUSES),
         (True, True, True, True))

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
         ([], ["a_tuple.py", "b_dictkeys.py", "c_dictvalues.py", "d_split.py", "e_pipes.py", "f_consts.py"],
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

    GT = _load("goal-tree")

    def _one(item: str, status: str, needs_owner=None) -> list[str]:
        return reasons(_rows([(7, item, status)])[0], needs_owner or GT.needs_owner)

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
    AS = _load("check-ask-store")
    clean_rows = _rows([(11, "🟡 **A**", "OPEN"), (12, "🟡 **B**", "DONE ✅"), (13, "🟡 **C**", "PARKED"),
                        (14, "🟡 **D**", "open x")])

    case("a clean row is not on the list",
         lambda: (owner_list(clean_rows, GT.needs_owner), counts(clean_rows, GT.needs_owner)["clean"]),
         ([], {"open": 2, "parked": 1, "needs-you": 0, "done": 1}))

    # One row per reason: 1.10's, 1.11's, 1.12's, 1.13's and 1.15's, with a STUB predicate true for row 4 only.
    reason_rows = _rows([(1, "🟡 **T**", "BUILT 12-01"), (2, "🟡 **T**", "OPEN ✅ landed"),
                         (3, "🟡 **T**", "🟢 fixed on branch, ⏳ not merged"), (4, "🟡 **T**", "OPEN — NEEDS-OWNER pick A"),
                         (5, "✅ (was 🟡, then 🔴) **T**", "✅ DONE")])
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
             GT.needs_owner)],
         [15, 20, 30, 40, 1, 5, 10])

    def _adds_up():
        c = counts(reason_rows + clean_rows, only_4)
        # 1.14's row: three stacked reasons, counted ONCE, under the first.
        stacked = counts(_rows([(6, "✅ **T**", "BUILT — NEEDS-OWNER pick")]), GT.needs_owner)["owner"]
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
                                    counts(reason_rows + clean_rows, GT.needs_owner), "def5678")):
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
        text = ask_text(owner_list(rows, GT.needs_owner), counts(rows, GT.needs_owner), "abc1234")
        table = [l for l in text.split("\n") if l.startswith("|")]
        return sorted({l.count("|") for l in table}), "`" in "".join(table[2:])

    case("a status holding a pipe or a backtick cannot break the ask's table", _cells_hold, ([6], False))

    def _no_blanket():
        text = ask_text(owner_list(reason_rows, only_4), counts(reason_rows, only_4), "abc1234")
        return (any(re.search(r"all proposed", l, re.IGNORECASE) for l in text.split("\n")),
                "at most one line per listed row" in text)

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
        text = ask_text(owner_list(rows, GT.needs_owner), counts(rows, GT.needs_owner), "abc1234")
        cells = {n: next(l for l in text.split("\n") if l.startswith(f"| backlog #{n} |")).split("|")[2].strip()
                 for n in (9, 10)}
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
        es = owner_list(rows, GT.needs_owner)
        text = ask_text(es, counts(rows, GT.needs_owner), "abc1234")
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

    print(f"\n{ok}/{ok + fail} passed")
    if ok + fail != 33:
        print(f"  [DRIFT] the docstring declares 33 cases; the suite ran {ok + fail}")
        return 1
    return 1 if fail else 0


if __name__ == "__main__":
    sys.exit(main())
