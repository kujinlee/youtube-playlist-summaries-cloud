#!/usr/bin/env python3
"""Ratchet: every page answers one declared question, and the untyped pages only get fewer (backlog #479).

WHAT IT CHECKS (comprehensibility-suite spec §5, the DECIDED clauses, and §6.2 Q4-A; plan Tasks 11 and 12)
  * REGISTRY  no two page types declare the same question (case and whitespace folded); every `REGENERABLE` key
              of the registered page runner, and every hand-written type, has a question in
              `page_markup.PAGE_TYPES`.
  * PAGES     a page is every tracked `.html` file under docs/explainers/ that is not a `.fragment.html`. Each
              declares a hand-written type (`page_markup.page_type`) or is a line of the LEGACY LIST,
              scripts/legacy-explainer-pages.txt, and never both. A line with no tracked page fails: the list is an
              inventory. A missing list is a failure, never a skip. A symbolic link or a submodule under
              docs/explainers/ fails by name: it is not followed, so a page behind it would not be seen.
  * SINCE     only with `--base`: no page ADDED since the fork point carries `-brief-` (in any letter case) in its
              name, and the list holds no line it did not hold there. Where the fork point has no list (the branch
              that creates it, or one that moves it), the lines allowed are the pages untyped AT the fork point; with
              PAGES above, that makes the list exactly those pages less the ones typed or deleted since.
  * SECTIONS  NEEDS YOU and the agenda are on no page but /goal-tree: no other page's source has a `<section>` tag
              with one of their classes (SECTION_MARKS), in a comment or a script either. Every page of
              PAGES is read, the legacy ones too, and with `--built DIR` the generated ones, DIR/<type>.html each. The
              built goal tree must hold both, or a renamed element would make this rule find nothing anywhere.
  * NUMBER    the open-row number /goal-tree draws for a node is the one /features counts for it, is a link to the
              node there, and comes from /features' own function (`gen-features-page.open_rows_by_node`).
  * SUBJECT   (backlog #475) every typed topic page declares one `<meta name="subject">` in one of
              `page_markup.SUBJECT_FORMS`, naming a row of docs/backlog.md or a node of docs/features.md that
              exists; no other page declares one (a legacy page or a walkthrough is not asked for one); a page and
              its tracked `.fragment.html` (read apart from the pages, `fragment_texts`) declare the same subject.
  * LINKED    only with `--built DIR`: each topic page about a row or node is linked, inside an element of class
              `explained`, from that subject's card on its home page (`page_markup.SUBJECT_HOME`; a card is only the
              element its generator draws one as, `CARD_ELEMENTS`, with the card's id); a card linking a
              tracked page about anything else fails. A link to a page HEAD does not track is counted, never judged,
              and the last line says how many.

"NEW" IS READ FROM THE FORK POINT, NOT FROM THE LIST. Seven walkthroughs typed by plan Task 10 keep their
`-brief-` names and, being typed, may not be in the list; a rule "`-brief-` and not listed" would refuse them.

WHAT IT READS. Pages and the list come from HEAD's tree through git, never from the directory, so an untracked or
uncommitted page is NOT judged until it is committed. The registry and the page runner are this checkout's files;
the runner is found through scripts/explainer-pages.json by the server's own `register_pages`, not a second reader.
NUMBER needs no built page: it renders this checkout's docs/features.md and docs/backlog.md with this checkout's
goal-tree.py, and compares what the markup says. `--built` pages are read as given; their age is not judged.
The base is `git merge-base HEAD <base>`, as check-sweep-growth.py takes it.

EXIT: 0 clean; 1 a problem, each named; 2 CANNOT RUN (treat this as NOT RUN): git failed, the base names no
commit or shares no history with HEAD (a shallow clone), a page or the list is not UTF-8, the registration is
absent or refused, a `--built` page is absent or is not that page, a section tag never ends or
holds `==`, the tree or the backlog did not read or holds no node or row, a drawn number cannot be read, goal-tree.py has no `read_open_rows`, or anything raised.

BOUNDS. Without `--base` the SINCE rules are not checked, nor without `--built` the SECTIONS of the generated pages
and LINKED; the last line says so. SUBJECT reads the rows and nodes from the WORKING files, as NUMBER does, so run
it on a clean tree. A topic page in a subdirectory of docs/explainers/ about a row or node can never be linked
(`key_link` builds no link to a path), so LINKED fails it. Read at the architecture review instead: two differently worded questions that overlap, a
"Must NOT show" cell of the spec with no marking element, and a second borrowed number nobody registered. That
`read_open_rows` CALLS the owner's function is read from its source, not that it returns what the call gave; a
difference is NUMBER's to see. The order of the list's lines, and a line repeated, are not judged.
A declaration (page-type, walks, subject, historical) written outside the page's head is refused; one inside a `<title>`
or a `<textarea>` may be refused on one Python version and not on another (`page_markup.unread_declaration`), and is
read on none, and on an early 3.12 patch (3.12.9) a raw `<style>` or `<script>` tag in a title can hide such a declaration
in the body. A page's fragment is asked for its subject and for such a declaration, and for nothing else;
`subject_problems` says when it is not asked.
SECTIONS knows a section by its tag and class alone: the same content under another element or class, drawn
by a script, or in a document the page embeds (an iframe's `srcdoc`, a `data:` address) is not seen. Pages are read as
UTF-8: a tag spelled through another declared charset's escapes (ISO-2022-JP), or a page a browser takes for UTF-16, is not seen.
SECTIONS is for a section copied or drawn by mistake: the pages come from our own builders and agents, and a page
built to hide one is out of scope (architecture review 2026-12-10).
`==` anywhere in a section tag, a quoted value or a script's string included, is CANNOT RUN for the whole gate, though
a browser reads it (round 3, CL3-L1): looking only outside quotes lets a marked section pass on Python 3.12.9.
Thousands of `<section` that share one `>` take time that grows with the square of their number (CL3-L2).
A DELIBERATE FALSE RED: such a tag written unescaped where a browser shows no section (a comment, a script, a
`<textarea>`, a `<template>`, an attribute's value) is refused too. What surrounds a tag is not asked, because
html.parser and a browser disagree about it (round 2, X2-H1, X2-M1). Escaped (`&lt;section`) it passes.
`--built` catches an empty or misnamed file, not a forged one: a file holding only an inert button of its page's name
(in a `<template>`, say) passes as that page (round 2, X2-M3, declined: our own page builders write these files).

Callers: two steps of .github/workflows/ci.yml. On a pull request, the gate with `--base` and without `--built` (CI
builds no pages); on every event, `--self-test`. The `--built` form has no caller: it is run by hand.

Usage:
    python3 scripts/check-page-types.py --base origin/master
    python3 scripts/check-page-types.py --base origin/master --built DIR   # DIR built FROM HEAD, never ~/explainers:
        # T=$(mktemp -d); python3 scripts/gen-backlog-page.py --out "$T/backlog-table.html";
        # python3 scripts/gen-goals-page.py --out "$T/goals.html"; python3 scripts/gen-features-page.py --out
        # "$T/features.html"; python3 scripts/goal-tree.py --page --out "$T/goal-tree.html"; then --built "$T"
    python3 scripts/check-page-types.py --self-test  # 89 cases
"""
from __future__ import annotations

import argparse
import ast
import contextlib
import functools
import html.parser
import importlib.util
import io
import json
import pathlib
import re
import shutil
import subprocess
import sys
import tempfile
from unittest import mock

SCRIPTS = pathlib.Path(__file__).resolve().parent
ROOT = SCRIPTS.parent
if str(SCRIPTS) not in sys.path:
    sys.path.insert(0, str(SCRIPTS))
import page_markup  # noqa: E402

LEGACY_REL = "scripts/legacy-explainer-pages.txt"
PAGES_REL = "docs/explainers/"
RETIRED_NAME = "-brief-"
BACKLOG_REL = "docs/backlog.md"
GOAL_TREE = "goal-tree"
# The class goal-tree.py gives the <section> of NEEDS YOU (`needs_html`) and of the agenda (`agenda_html`).
SECTION_MARKS = ("needs", "agenda")
# What every section tag in a page's source starts with. HTML's white space is these five characters and no other.
SECTION_TAG = re.compile(r"<section(?=[ \t\n\f\r/>])", re.IGNORECASE | re.ASCII)
OTHER_SPACE = re.compile(r"[^\S \t\n\f\r]")
# The number in an open-row line, in `goal-tree.open_rows_line`'s two wordings.
DRAWN_NUMBER = re.compile(r"^(0) open backlog rows on /features$|· (\d+) open on /features(?:,|$)")


class CannotRun(Exception):
    """The gate could not read what it judges. Never a pass, and never a finding."""


def _git(repo: pathlib.Path, *args: str, stdin: bytes = b"") -> bytes:
    """IO. git's stdout as BYTES. Any failure is CannotRun, so no caller can read one as an empty answer."""
    try:
        r = subprocess.run(["git", "-C", str(repo), *args], input=stdin, capture_output=True)
    except OSError as exc:
        raise CannotRun(f"git did not start ({exc})") from None
    if r.returncode != 0:
        why = r.stderr.decode("utf-8", "replace").strip()[:200] or "no message"
        raise CannotRun(f"`git {' '.join(args)}` failed, exit {r.returncode}: {why}")
    return r.stdout


def _decoded(raw: bytes, what: str) -> str:
    try:
        return raw.decode("utf-8")
    except UnicodeDecodeError as exc:
        raise CannotRun(f"{what} is not UTF-8 (byte {exc.start})") from None


def snapshot(repo: pathlib.Path, rev: str) -> "tuple[dict[str, bytes], bytes | None, list[str]]":
    """IO. What `rev` tracks, as bytes: ({page name: page}, the legacy list or None when it tracks none, the paths
    under docs/explainers/ that are no regular file). A page's name is its path under docs/explainers/, as the list
    spells it; a fragment is the composer's input, not a page. A link is never followed, so it is never a page."""
    listing = _decoded(_git(repo, "ls-tree", "-r", "-z", rev, "--", PAGES_REL, LEGACY_REL), f"a file name at {rev}")
    records = [(*meta.split(), path) for meta, _, path in (rec.partition("\t") for rec in listing.split("\0") if rec)]
    odd = [path for mode, _kind, _oid, path in records if path != LEGACY_REL and not mode.startswith("100")]
    ids = {path: oid for _mode, _kind, oid, path in records if path not in odd and (path == LEGACY_REL or
        path.lower().endswith(".html") and not path.lower().endswith(".fragment.html"))}
    raw = _git(repo, "cat-file", "--batch", stdin="".join(f"{oid}\n" for oid in ids.values()).encode("ascii"))
    blobs, at = {}, 0
    for path in ids:
        end = raw.find(b"\n", at)
        header = raw[at:end].split()
        if end < 0 or len(header) != 3 or header[1] != b"blob":
            raise CannotRun(f"{path} at {rev} is not a file git can read ({raw[at:end][:80]!r})")
        start, size = end + 1, int(header[2])
        if len(raw) < start + size:
            raise CannotRun(f"{path} at {rev} was cut short")
        blobs[path] = raw[start:start + size]
        at = start + size + 1
    listed = blobs.pop(LEGACY_REL, None)
    return {path.removeprefix(PAGES_REL): blob for path, blob in blobs.items()}, listed, odd


def page_texts(blobs: dict[str, bytes], rev: str) -> dict[str, str]:
    """PURE. `snapshot`'s pages as text. RAISES CannotRun on one that is not UTF-8."""
    return {name: _decoded(blob, f"{PAGES_REL}{name} at {rev}") for name, blob in blobs.items()}


def list_lines(blob: bytes, rev: str) -> list[str]:
    """PURE. The legacy list's lines, as written: a blank one, or one with a stray character, names no page, and
    `page_problems` says so."""
    text = _decoded(blob, f"{LEGACY_REL} at {rev}")
    return text.removesuffix("\n").split("\n") if text else []


def unread(text: str) -> "str | None":
    """PURE. Why a page or a fragment that writes one of the four declarations where no reader sees it is refused, or
    None. The rule, and the ValueError it RAISES, are `page_markup.unread_declaration`'s."""
    found = page_markup.unread_declaration(text, text)
    return f"not every {found} sits in the page's head, and no reader sees one anywhere else" if found else None


def declaration(text: str) -> "tuple[str | None, str | None]":
    """PURE. (the page's declared type or None, why its declaration is refused or None): `page_markup.page_type` refused
    it, or `unread` did."""
    try:
        kind, refused = page_markup.page_type(text), unread(text)
    except ValueError as exc:
        return None, str(exc)
    return (None, refused) if refused else (kind, None)


def untyped(pages: dict[str, str]) -> set[str]:
    """PURE. The pages that declare nothing. A refused declaration is not "nothing"; `page_problems` names it."""
    return {name for name, text in pages.items() if declaration(text) == (None, None)}


_SIBLINGS: dict = {}


def _sibling(name: str):
    """The script `name` beside this one, loaded once: a rule another script owns is asked of it, never copied."""
    if name not in _SIBLINGS:
        alias = "_page_types_" + name.removesuffix(".py").replace("-", "_")
        spec = importlib.util.spec_from_file_location(alias, SCRIPTS / name)
        mod = importlib.util.module_from_spec(spec)
        sys.modules[spec.name] = mod
        spec.loader.exec_module(mod)
        _SIBLINGS[name] = mod
    return _SIBLINGS[name]


def generated_types(repo: pathlib.Path) -> list[str]:
    """IO. The `REGENERABLE` keys of the runner `repo`'s registration names. The runner is parsed, never run."""
    server = _sibling("explainer-serve.py")     # `register_pages` is the ONE reader of the registration
    try:
        runner = server.register_pages(repo / "scripts")
    except server.BadRegistration as exc:
        raise CannotRun(str(exc)) from None
    if runner is None:
        raise CannotRun(f"scripts/{server.REGISTRATION} is absent, so the generated page types are unknown")
    return list(server.REGENERABLE)


def registry_problems(types: dict[str, str], hand: tuple[str, ...], generated: list[str]) -> list[str]:
    """PURE. 11.1 and 11.2: every type has a question, and no two have the same one."""
    out, asked = [], {}
    for name in [*generated, *hand]:
        if not types.get(name, "").strip():
            out.append(f"page type {name!r} declares no question in page_markup.PAGE_TYPES")
    for name, question in types.items():
        folded = " ".join(question.casefold().split())
        if folded in asked:
            out.append(f"page types {asked[folded]!r} and {name!r} declare the same question: {question.strip()!r}")
        asked.setdefault(folded, name)
    return out


def page_problems(pages: dict[str, str], listed: list[str]) -> list[str]:
    """PURE. 11.3, 11.6 and 11.7: each page is typed or listed, never both, and each line is a page."""
    out = []
    for name, text in sorted(pages.items()):
        kind, refused = declaration(text)
        if refused is not None:
            out.append(f"{PAGES_REL}{name}: {refused}")
        elif kind is None and name not in listed:
            out.append(f"{PAGES_REL}{name} declares no type: compose it from a fragment with one "
                       f'<meta name="{page_markup.TYPE_META}"> ({" or ".join(page_markup.HAND_TYPES)})')
        elif kind is not None and name in listed:
            out.append(f"{LEGACY_REL} lists {name!r}, which declares type {kind!r}: remove the line")
    for line in listed:
        if line not in pages:
            out.append(f"{LEGACY_REL} lists {line!r}, and HEAD has no tracked page of that name: remove the line")
    return out


def since_problems(added: set[str], listed: list[str], allowed: set[str]) -> list[str]:
    """PURE. 11.4 and 11.5: no page `added` since the fork point is named `-brief-`, and every listed line is one
    `allowed` there."""
    out = [f"{PAGES_REL}{name} is a new page with {RETIRED_NAME} in its name: name it for its type"
           for name in sorted(added) if RETIRED_NAME in name.rpartition("/")[2].lower()]
    out += [f"{LEGACY_REL} gained {line!r}: the list only shrinks, so a new page declares a type instead"
            for line in listed if line not in allowed]
    return out


def fork_point(repo: pathlib.Path, base: str) -> str:
    """IO. `git merge-base HEAD <base>`, so what `base` did after the fork is not read as this branch's."""
    try:
        _git(repo, "rev-parse", "--verify", "--quiet", f"{base}^{{commit}}")
    except CannotRun:
        raise CannotRun(f"--base {base!r} names no commit in this repository") from None
    return _git(repo, "merge-base", "HEAD", base).decode("ascii").strip()


def _tags(events) -> "list[tuple[str, dict]]":
    """PURE. (tag, its attributes) for each start tag of page_markup's `events`. Of an attribute written twice the
    first counts, as in a browser."""
    return [(tag, dict(reversed(attrs))) for kind, _at, tag, attrs, _raw in events if kind in ("start", "startend")]


def start_tags(text: str, what: str) -> "list[tuple[str, dict]]":
    """PURE. `_tags` of the whole page `what`, as page_markup's one reader of HTML finds them: what it takes for a
    comment, a script or a declaration holds none."""
    try:
        return _tags(page_markup._events(text))
    except page_markup.OutsideSubset as exc:
        raise CannotRun(f"{what} could not be read: {exc}") from None


def literal_sections(text: str, what: str) -> "list[tuple[str, dict]]":
    """PURE. `_tags` of every literal `<section` in the page `what`, each read as ONE tag from that point by
    page_markup's reader, whatever surrounds it. A browser opens no section without those characters, so no
    disagreement about where a comment or a declaration ends can hide one. RAISES CannotRun on a tag that is not read:
    one that never ends, or one holding `==`, which an older html.parser (3.12.9) takes for one `=`. That parser also
    takes any Unicode space for a separator, so each is first made a character that is none."""
    out, text = [], OTHER_SPACE.sub("\ufffd", text)
    for m in SECTION_TAG.finditer(text):
        reader = page_markup._Tokens("")
        reader.rawdata = text
        reader.parse_starttag(m.start())
        read = _tags(reader.events)
        if not read or "==" in reader.get_starttag_text():
            line = text.count("\n", 0, m.start()) + 1
            raise CannotRun(f"{what}, line {line}: a <section> tag that never ends, or holds '==', cannot be read "
                            "(in a value write = as &#61;; in a script's string write < as \\x3c)")
        out += read
    return out


def built_pages(where: pathlib.Path, generated: list[str]) -> dict[str, str]:
    """IO. {generated type: its page in `where`}. RAISES CannotRun on one that is absent, unreadable, or without its
    own refresh button: an empty or misnamed file holds no section either, and would pass."""
    out = {}
    for name in generated:
        path = where / f"{name}.html"
        try:
            raw = path.read_bytes()
        except OSError as exc:
            raise CannotRun(f"--built: {path} was not read ({type(exc).__name__})") from None
        out[name] = _decoded(raw, f"--built: {path}")
        if ("button", name) not in [(tag, a.get("data-page")) for tag, a in start_tags(out[name], f"--built: {path}")]:
            raise CannotRun(f"--built: {path} is not the built {name} page (it has no refresh button for {name!r})")
    return out


def section_problems(pages: dict[str, str]) -> list[str]:
    """PURE. 12.1-12.3: only the goal tree holds a <section> with a SECTION_MARKS class, and it holds both: a mark it
    no longer draws would find nothing on any page. The goal tree must HOLD them, so there a section quoted in a comment
    does not count (`start_tags`); anywhere else it does (`literal_sections`). Whole class names are compared, letter
    case apart. `pages` is keyed by generated type or by a hand-written page's path."""
    out = []
    for name, text in pages.items():
        tags = start_tags(text, name) if name == GOAL_TREE else literal_sections(text, name)
        classes = {c for tag, a in tags if tag == "section"
                   for c in re.split(r"[ \t\n\f\r]+", (a.get("class") or "").lower())}
        for mark in SECTION_MARKS:
            shown = f'<section class="{mark}">'
            if name == GOAL_TREE and mark not in classes:
                out.append(f"the built {name} page holds no {shown!r}: the section was renamed or dropped, so this gate "
                           "cannot see it on another page (SECTION_MARKS)")
            elif name != GOAL_TREE and mark in classes:
                out.append(f"{name} holds {shown!r}: only /{GOAL_TREE} shows that section (to quote the tag, even in a "
                           "comment or a script, write &lt;section)")
    return out


class _OpenRows(html.parser.HTMLParser):
    """Every `<p class="open-rows">` drawn: [id of the section it is in or None, its text, its text outside any link,
    its links]."""

    def __init__(self, page: str) -> None:
        super().__init__()
        self.lines: list[list] = []
        self._sections, self._line, self._linked = [], None, False
        self.feed(page)
        self.close()

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == "section":
            self._sections.append(a.get("id"))
        elif tag == "p" and "open-rows" in (a.get("class") or "").split():
            self._line = [self._sections[-1] if self._sections else None, "", "", []]
            self.lines.append(self._line)
        elif tag == "a" and self._line is not None:
            self._line[3].append(a.get("href"))
            self._linked = True

    def handle_endtag(self, tag):
        if tag == "section":
            self._sections.pop()
        elif tag == "p":
            self._line = None
        elif tag == "a":
            self._linked = False

    def handle_data(self, data):
        if self._line is not None:
            self._line[1] += data
            self._line[2] += "" if self._linked else data


@functools.lru_cache(maxsize=4)
def _called_in(source: str, function: str) -> tuple:
    """PURE. For each top-level `def function` in `source`, the names it calls. Cached: goal-tree.py is a long parse."""
    return tuple(frozenset(getattr(n.func, "attr", getattr(n.func, "id", None))
                           for n in ast.walk(top) if isinstance(n, ast.Call))
                 for top in ast.parse(source).body if isinstance(top, ast.FunctionDef) and top.name == function)


def provenance_problems(source: str) -> list[str]:
    """PURE. 12.7 over goal-tree.py's source: `read_open_rows` calls /features' own function."""
    found = _called_in(source, "read_open_rows")
    if len(found) != 1:
        raise CannotRun(f"goal-tree.py defines read_open_rows {len(found)} times, not once")
    return [] if "open_rows_by_node" in found[0] else [
        "goal-tree.py's read_open_rows does not call gen-features-page.open_rows_by_node: /features owns the number"]


def owned_number_problems(repo: pathlib.Path) -> list[str]:
    """IO. 12.4-12.7 over `repo`'s tree and backlog: the open-row number goal-tree.py draws for each node is the
    one /features counts, and is a link to the node there. The tree is drawn twice by goal-tree's own renderer: every
    node as a section, its first open row already a thread (so the total is not merely the rows left), then every
    node on the QUIET line, where one with no row, or not counted, draws no line."""
    gt, fp = _sibling("goal-tree.py"), _sibling("gen-features-page.py")
    out = provenance_problems(pathlib.Path(gt.__file__).read_text(encoding="utf-8"))
    try:
        nodes = gt.read_tree(repo)
        owned = fp.open_rows_by_node(nodes, (repo / BACKLOG_REL).read_text(encoding="utf-8"))
    except (gt.TreeUnreadable, OSError, ValueError) as exc:
        raise CannotRun(f"the open rows /features counts were not read from {BACKLOG_REL} and the tree: {exc}") from None
    rows = gt.read_open_rows(repo, nodes)
    if "by_node" not in rows:
        raise CannotRun(f"goal-tree.py counted no open rows: {rows.get('error')}")
    counts = {slug: None if gaps is None else len(gaps) for slug, gaps in owned.items()}

    def thread(num: int) -> dict:
        return {"key": f"fix · backlog #{num}", "relation": "fix", "refs": [["backlog", num]], "state": "open",
                "what": "w", "detail": "d"}

    sections = [{"slug": n.slug, "requests": [], "threads": [thread(e["num"]) for e in (owned[n.slug] or [])[:1]]}
                for n in nodes]
    by_id = {page_markup.node_id(n.slug): n.slug for n in nodes}
    for place, goals in (("in its section", sections), ("on the QUIET line", [])):
        snap = {"at": "2026-01-01 00:00", "goals": goals, "undeclared": [], "inflight_loose": [], "cannot": []}
        drawn: dict[str, list] = {slug: [] for slug in counts}
        for section, text, outside, links in _OpenRows(
                gt.render_tree_html(snap, ids=True, nodes=nodes, open_rows=rows)).lines:
            slug, said = (by_id.get(section), text) if goals else text.partition(": ")[::2]
            if slug not in drawn:
                raise CannotRun(f"goal-tree.py draws {text!r} {place}, under no node of the tree")
            number = DRAWN_NUMBER.search(said)
            if number is None and said != fp.NO_AREA:
                raise CannotRun(f"goal-tree.py draws {text!r} for node {slug!r}, which holds no number this gate reads")
            drawn[slug].append((number and int(number[1] or number[2]), outside, links))
        for slug, count in counts.items():
            if not drawn[slug] and (goals or count):
                out.append(f"node {slug!r}: /goal-tree draws nothing {place}, and /features counts {count}")
            for number, outside, links in drawn[slug]:
                if number != count:
                    out.append(f"node {slug!r}: /goal-tree draws {number} {place}, and /features counts {count}")
                href = page_markup.key_link("node", slug, view="features")
                if number is not None and (outside.strip() or links != [href]):
                    out.append(f"node {slug!r}: the number /goal-tree draws {place} is not a link to {href}")
    return out


FRAGMENT_SUFFIX = ".fragment.html"


def fragment_texts(repo: pathlib.Path, rev: str) -> dict[str, str]:
    """IO. {page name: its tracked fragment's text} for every regular `*.fragment.html` under docs/explainers/ at
    `rev`, keyed by the page it belongs to (`x.fragment.html` -> `x.html`). RAISES CannotRun on one that is not
    UTF-8. Kept apart from `snapshot`, whose pages the SINCE and legacy rules read: a fragment is never a page there."""
    listing = _decoded(_git(repo, "ls-tree", "-r", "-z", rev, "--", PAGES_REL), f"a file name at {rev}")
    out = {}
    for rec in listing.split("\0"):
        meta, _, path = rec.partition("\t")
        if not rec or not meta.startswith("100") or not path.lower().endswith(FRAGMENT_SUFFIX):
            continue
        name = path.removeprefix(PAGES_REL)
        raw = _git(repo, "cat-file", "blob", meta.split()[2])
        out[name[:-len(FRAGMENT_SUFFIX)] + name[-len(".html"):]] = _decoded(raw, f"{path} at {rev}")
    return out


def _said(subj: "tuple[str, str] | None") -> str:
    """A subject as a page declares it: `backlog #7`, `node:x`, `PR #7`, `concept`, or `none`."""
    if subj is None:
        return "none"
    kind, key = subj
    return {"backlog": f"backlog #{key}", "PR": f"PR #{key}", "node": f"node:{key}"}.get(kind, kind)


def _subject_of(text: str) -> "tuple[str, str] | None":
    """The subject of a typed TOPIC page, or None for any other page or a refused declaration (its own rule says)."""
    kind, refused = declaration(text)
    if kind != "topic" or refused is not None:
        return None
    try:
        return page_markup.subject(text)
    except ValueError:
        return None


def subject_problems(pages: dict[str, str], fragments: dict[str, str], rows: "set[int]", nodes: "set[str]") -> list[str]:
    """PURE. 5.1-5.5 (backlog #475): a typed topic page declares one subject, in one of the forms, naming a row or
    node that exists; no other page declares one; and a page and its tracked fragment declare the same. A
    fragment with a declaration no reader sees is refused (`unread`, backlog #959). A fragment is not asked while its
    page is refused for one of its four declarations (`page_problems` names it) or for a subject that is unreadable,
    missing or not allowed there (named here), nor when it has no page."""
    out = []
    forms = ", ".join(f"`{f}`" for f in page_markup.SUBJECT_FORMS)
    for name, text in sorted(pages.items()):
        kind, refused = declaration(text)
        if refused is not None:
            continue
        where = PAGES_REL + name
        try:
            subj = page_markup.subject(text)
        except ValueError as exc:
            out.append(f"{where}: {exc}")
            continue
        if kind != "topic" and subj is not None:
            whose = f"its page-type is {kind!r}" if kind else "it declares no page-type"
            out.append(f"{where} declares {_said(subj)!r} as its subject, but {whose}: only a topic page declares a "
                       "subject" + (" (a walkthrough's subject is the document it walks)" if kind == "walkthrough" else ""))
            continue
        if kind == "topic" and subj is None:
            out.append(f'{where} is a topic page with no subject: add <meta name="{page_markup.SUBJECT_META}" '
                       f'content="…"> holding one of {forms} (`concept` when it is about no row, node or PR)')
            continue
        if subj is not None and subj[0] == "backlog" and int(subj[1]) not in rows:
            out.append(f"{where} declares subject {_said(subj)!r}, and {BACKLOG_REL} has no row {subj[1]}")
        if subj is not None and subj[0] == "node" and subj[1] not in nodes:
            out.append(f"{where} declares subject {_said(subj)!r}, and docs/features.md has no node {subj[1]!r}")
        if name in fragments:
            frag = PAGES_REL + name[:-len(".html")] + FRAGMENT_SUFFIX
            try:
                theirs, refused = page_markup.subject(fragments[name]), unread(fragments[name])
            except ValueError as exc:
                theirs, refused = None, str(exc)
            if refused:
                out.append(f"{frag}: {refused}")
                continue
            if theirs != subj:
                out.append(f"{where} declares subject {_said(subj)!r} and its fragment {frag} declares "
                           f"{_said(theirs)!r}: the page is composed from the fragment, so they must agree")
    return out


def subject_keys(repo: pathlib.Path) -> "tuple[set[int], set[str]]":
    """IO. (the row numbers of docs/backlog.md, the node slugs of docs/features.md), read from the WORKING files as
    the owned-number rule reads them, each by its owner: `gen-backlog-page.parse` and gen-goals-page's tree reader.
    RAISES CannotRun when either cannot be read or holds none."""
    try:
        text = (repo / BACKLOG_REL).read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as exc:
        raise CannotRun(f"{BACKLOG_REL} was not read ({type(exc).__name__}), so no subject row can be judged") from None
    rows = {int(r["num"]) for r in _sibling("gen-backlog-page.py").parse(text.split("\n"))}
    if not rows:
        raise CannotRun(f"{BACKLOG_REL} holds no row gen-backlog-page reads, so no subject row can be judged")
    anchors = _sibling("gen-goals-page.py")._check_anchors()
    try:
        nodes = {n.slug for n in anchors.read_tree(repo / "docs" / "features.md")}
    except (anchors.TreeUnreadable, OSError, UnicodeDecodeError) as exc:
        raise CannotRun(f"the node tree was not read ({exc}), so no subject node can be judged") from None
    return rows, nodes


def _card_id(subj: "tuple[str, str]") -> "str | None":
    """The id of the card on its home page that a subject's link back sits on: the `#` part of `key_link`'s href."""
    kind, key = subj
    href = page_markup.key_link(kind, key, view=page_markup.SUBJECT_HOME[kind] if kind == "node" else None)
    return None if href is None else href.partition("#")[2]


# The element a home page's generator draws a card as: {home: (its tags, the class it always carries)}. Any other
# element with a card's id is NO card (r1, R1-CX-H1): an element nested in row 9's card is on row 9's card.
#   gen-backlog-page.py `card`:         <article class="item" data-sev=… id="i{r['num']}">
#   gen-goals-page.py `render_goal`:    <article class="goal{quiet}" id="{cid}">  and, for a bare node,
#                                       <div class="goal bare" id="{cid}">
# The old ids `second_id_html` keeps on a node's card are `<span class="sid" id="goal-<old slug>">`: no card.
CARD_ELEMENTS: dict[str, "tuple[frozenset[str], str]"] = {
    "backlog-table": (frozenset({"article"}), "item"),
    "goals": (frozenset({"article", "div"}), "goal"),
}


def _card_subject(home: str, tag: str, classes: "list[str]", ident: "str | None") -> "tuple[str, str] | None":
    """The subject whose card on `home` this element is, or None when it is no card: not the element its generator
    draws a card as (`CARD_ELEMENTS`), or an id that is no such card's. Read back through `_card_id`, so an id
    `key_link` would not build (`i7x`, `goal-`) is no card. BOUND: a card element whose `goal-<slug>` names no node
    is read as that node's card (no generator draws one; the message then names a node that does not exist)."""
    kind = next((k for k, h in page_markup.SUBJECT_HOME.items() if h == home), None)
    if kind is None or not ident:
        return None
    tags, mark = CARD_ELEMENTS[home]
    if tag not in tags or mark not in classes:
        return None
    key = ident.removeprefix("i") if kind == "backlog" else ident.removeprefix(page_markup.NODE_ID_PREFIX)
    return (kind, key) if key and _card_id((kind, key)) == ident else None


def _drawn_links(home: str, text: str) -> "list[tuple[tuple[str, str] | None, str]]":
    """PURE. (the subject of the innermost card around it, or None, the page name) for each page link inside an
    element of class `explained` on the built `home` page, read with `page_markup.page_tokens`. A link is a page
    link when `key_link("page", …)` builds its href: any other link there (backlog #960) is not one."""
    try:
        toks = page_markup.page_tokens(text)[0]
    except page_markup.OutsideSubset as exc:
        raise CannotRun(f"--built: {home}.html could not be read ({exc})") from None
    stack: list = []            # (tag, the card's subject or None, whether it is an `explained` element)
    out = []
    for t in toks:
        if t.kind in ("start", "startend"):
            attrs = dict(t.attrs or [])
            classes = re.split(f"[{page_markup.ASCII_WHITESPACE}]+", attrs.get("class") or "")
            card = _card_subject(home, t.tag, classes, attrs.get("id"))
            inside = any(s[2] for s in stack)
            href = attrs.get("href") or ""
            if inside and t.tag == "a" and href.startswith("/") and page_markup.key_link("page", href[1:]) == href:
                out.append((next((s[1] for s in reversed(stack) if s[1]), None), href[1:]))
            if t.kind == "start" and t.tag not in page_markup.VOID:
                stack.append((t.tag, card, page_markup.EXPLAINED_CLASS in classes))
        elif t.kind == "end":
            tags = [s[0] for s in stack]
            if t.tag in tags:
                del stack[len(tags) - 1 - tags[::-1].index(t.tag):]
    return out


def backlink_problems(pages: dict[str, str], built: dict[str, str]) -> "tuple[list[str], int]":
    """PURE. 5.6-5.10 (backlog #475): every typed topic page about a row or node is linked from that subject's card
    on its home page (`page_markup.SUBJECT_HOME`), and no card links a tracked page about anything else. Returns the
    problems and the count of drawn links to pages `pages` does not hold (counted, never judged: an uncommitted
    page has no declaration HEAD can read). Only top-level page names can be linked (`key_link`)."""
    out, untracked = [], 0
    want = {name: _subject_of(text) for name, text in pages.items()}
    seen = set()
    for home in sorted(set(page_markup.SUBJECT_HOME.values())):
        if home not in built:
            raise CannotRun(f"--built holds no {home}.html, so its links back cannot be judged")
        for card, name in _drawn_links(home, built[home]):
            if name not in pages:
                untracked += 1
                continue
            subj = want[name]
            if subj is not None and card == subj and page_markup.SUBJECT_HOME.get(subj[0]) == home:
                seen.add(name)
                continue
            where = f"{_said(card)}'s card on /{home}" if card else f"an element outside any card on /{home}"
            if subj is None or subj[0] not in page_markup.SUBJECT_HOME:
                out.append(f"{where} links {name}, a page whose subject is {_said(subj)} — only a row or node "
                           "subject is linked back")
            else:
                out.append(f"{where} links {name}, a page about another subject ({_said(subj)})")
    for name, subj in sorted(want.items()):
        if subj is not None and subj[0] in page_markup.SUBJECT_HOME and name not in seen and _card_id(subj):
            out.append(f"{_said(subj)}'s card on /{page_markup.SUBJECT_HOME[subj[0]]} does not link {name}")
    return out, untracked


def problems(repo: pathlib.Path, base: "str | None", built: "pathlib.Path | None" = None,
             said: "list[str] | None" = None) -> list[str]:
    """IO. Every problem, as one sentence each. RAISES CannotRun when something it judges could not be read.
    `base` None skips the SINCE rules, and `built` None the sections and the links back of the generated pages; the
    caller says so. Each rule group only appends: a further one is one more line here. A line to print that is no
    problem goes into `said`."""
    generated = generated_types(repo)
    out = registry_problems(page_markup.PAGE_TYPES, page_markup.HAND_TYPES, generated)
    blobs, list_blob, odd = snapshot(repo, "HEAD")
    out += [f"{path} is not a regular file (a symbolic link or a submodule): pages behind it are not read, so commit "
            "the page itself" for path in odd]
    if not blobs:
        raise CannotRun(f"HEAD tracks no page under {PAGES_REL}")
    pages = page_texts(blobs, "HEAD")
    fragments = fragment_texts(repo, "HEAD")
    listed = [] if list_blob is None else list_lines(list_blob, "HEAD")
    if list_blob is None:
        out.append(f"{LEGACY_REL} is missing from HEAD: it is the inventory of untyped pages, so without it no "
                   "untyped page can be told from a new one")
    else:
        out += page_problems(pages, listed)
    if base is not None:
        fork = fork_point(repo, base)
        there, list_there, _odd = snapshot(repo, fork)
        allowed = untyped(page_texts(there, fork)) if list_there is None else set(list_lines(list_there, fork))
        out += since_problems(set(pages) - set(there), listed, allowed)
    hand = {PAGES_REL + name: text for name, text in pages.items()}     # the legacy pages too
    site = {} if built is None else built_pages(built, generated)
    out += section_problems({**hand, **site})
    out += subject_problems(pages, fragments, *subject_keys(repo))
    if built is not None:
        linked, untracked = backlink_problems(pages, site)
        out += linked
        if untracked and said is not None:
            said.append(f"--built: {untracked} back-link(s) to a page HEAD does not track: counted, not judged (an "
                        "uncommitted page's subject is not read)")
    out += owned_number_problems(repo)
    return out


def main(argv: list[str] | None = None, root: pathlib.Path = ROOT) -> int:
    ap = argparse.ArgumentParser(description=(__doc__ or "").split("\n")[0])
    ap.add_argument("--base", help="compare with the fork point from this ref (the SINCE rules)")
    ap.add_argument("--built", type=pathlib.Path, metavar="DIR",
                    help="the directory holding the generated pages, <type>.html each (the section rule reads them)")
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args(argv)
    if args.self_test:
        return self_test()
    said: list[str] = []
    try:
        found = problems(root, args.base, args.built, said)
    except CannotRun as exc:
        print(f"CANNOT RUN: {exc} — treat this as NOT RUN", file=sys.stderr)
        return 2
    except Exception as exc:  # an uncaught crash would exit 1, the code of a real finding
        print(f"CANNOT RUN: the check raised {type(exc).__name__}: {exc} — treat this as NOT RUN", file=sys.stderr)
        return 2
    for p in found:
        print(f"FAIL: {p}")
    linked = ", the subjects and their links back" if args.built is not None else " and the subjects"
    print(f"page types: {len(found)} problem(s) in HEAD's pages, the registry, the sections, the open-row numbers"
          + linked)
    # ONE NOT CHECKED line, whichever flags are absent: the last line, unless `said` lines follow it (`--built` with
    # an untracked link back, and no `--base`).
    skipped = []
    if args.base is None:
        skipped.append(f"no --base: pages added with {RETIRED_NAME} in the name, and lines added to {LEGACY_REL}")
    if args.built is None:
        pages = ", ".join(name for name in page_markup.PAGE_TYPES if name not in page_markup.HAND_TYPES)
        skipped.append(f"no --built: whether the generated pages ({pages}) hold a section only /{GOAL_TREE} may, "
                       "and whether each row or node subject is linked back")
    if skipped:
        print("NOT CHECKED, " + "; ".join(skipped))
    for line in said:
        print(line)
    return 1 if found else 0


def self_test() -> int:
    """The suite, inside `fixture_git.isolated()`: it builds git repositories (backlog #373)."""
    import fixture_git
    with fixture_git.isolated():
        return _self_test_body()


def _self_test_body() -> int:
    with tempfile.TemporaryDirectory() as shelf:
        return _cases(shelf)


def _cases(shelf: str) -> int:
    """Every case. `shelf` is the empty directory the starting repositories are built in."""
    print("check-page-types --self-test")
    cases, failures = 0, 0

    # ⚠ THE FAILURE LINE IS A CONTRACT: `check-plan-code.py` reads `[FAIL] <name>: got … want …`.
    def case(name: str, got, want) -> None:
        nonlocal cases, failures
        cases += 1
        if got == want:
            print(f"  ✓ {name}")
        else:
            failures += 1
            print(f"  [FAIL] {name}: got {got!r} want {want!r}")

    def SUBJ(value: str) -> str:
        return f'<meta name="subject" content="{value}">'

    def page(kind: str | None = None, more: str = "", subj: "str | None" = "concept") -> str:
        """A page; a TOPIC page declares `subj` too (backlog #475: every typed topic page declares one)."""
        meta = "" if kind is None else f'<meta name="page-type" content="{kind}">'
        meta += SUBJ(subj) if kind == "topic" and subj is not None else ""
        return f"<!doctype html><html><head><title>t</title>{meta}{more}</head><body>b</body></html>\n"

    def runner(*keys: str, table: str = "REGENERABLE") -> str:
        return (f"EXPLAINER_PAGE_RUNNER = True\n{table} = {({k: 'gen.py' for k in keys})!r}\n"
                "PAGE_SOURCES = {}\nREGEN_TIMEOUTS = {}\n")

    def listing(*names: str) -> str:
        return "".join(f"{n}\n" for n in names)

    # The two sides of the owned number: four nodes whose OPEN rows are written here as 2, 5 and 0 (beside closed
    # rows, so a count of lines is wrong), and one that claims no area, which /features does not count.
    FEATURES, BACKLOG = "docs/features.md", "docs/backlog.md"
    TREE = ("# F\n## PRODUCT\n### two\nfor: A.\nareas: alpha\n### five\nfor: B.\nareas: beta\n"
            "### zero\nfor: C.\nareas: gamma\n### bare\nfor: D.\n")
    OPEN, CLOSED = {1: "alpha", 2: "alpha", 4: "beta", 5: "beta", 6: "beta", 7: "beta", 8: "beta"}, {3: "alpha", 9: "gamma"}

    def backlog(opened: dict, closed: dict) -> str:
        # ⟳ backlog #471 Task 5: a closed row leads with its status word `done`, as a migrated row does.
        return ("# Backlog\n\n## Items\n\n| # | Item | Touches | Size | Bundle | Status |\n"
                "|---|------|---------|------|--------|--------|\n"
                + "".join(f"| {n} | 🟡 **r{n}** | x | S | ({area}) | {status} |\n"
                          for rows, status in ((opened, "open"), (closed, "done ✅")) for n, area in rows.items()))

    X = "docs/explainers/"
    REG = "scripts/explainer-pages.json"
    GENERATED = ("goal-tree", "backlog-table", "features", "goals")
    OLD, ARCHIVE, WALK = "2026-01-01-brief-old.html", "archive.html", "2026-01-02-brief-walk.html"
    # The real repository's shape: two legacy pages listed; a fragment, never a page; and a page typed AFTER it was
    # named `-brief-` (Task 10's seven). The runner is not called regen-pages.py, so a hard-coded name cannot find it.
    BASE = {REG: json.dumps({"runner": "a-runner.py"}), "scripts/a-runner.py": runner(*GENERATED),
            X + OLD: page(), X + ARCHIVE: page(), X + WALK: page("walkthrough"),
            X + "2026-01-02-brief-walk.fragment.html": "<p>no head</p>\n", X + "notes.md": "n\n",
            LEGACY_REL: listing(OLD, ARCHIVE), FEATURES: TREE, BACKLOG: backlog(OPEN, CLOSED)}
    # What `--built` holds: one page per generated type, each with its own refresh button. The section elements are
    # written out here, never taken from SECTION_MARKS.
    NEEDS, AGENDA = '<section class="needs none">n</section>', '<section class="agenda">a</section>'
    SITE = {name: f'<title>t</title><button data-page="{name}">r</button>' for name in GENERATED}
    SITE["goal-tree"] += NEEDS + AGENDA

    def git(root: pathlib.Path, *args: str) -> None:
        subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@t", *args], cwd=root,
                       capture_output=True, check=True)

    def commit(root: pathlib.Path, tree: dict) -> None:
        """Apply `tree` (`{path: str | bytes | Path | None}`: a Path is a symbolic link to it, None deletes) over the
        work tree and commit it."""
        for path, content in tree.items():
            p = root / path
            if content is None:
                p.unlink()
                continue
            p.parent.mkdir(parents=True, exist_ok=True)
            if isinstance(content, pathlib.Path):
                p.symlink_to(content)
                continue
            p.write_bytes(content if isinstance(content, bytes) else content.encode("utf-8"))
        git(root, "add", "-A")
        git(root, "commit", "-q", "--allow-empty", "-m", "c")

    built: list = []            # [(the tree, its repository)]: each starting tree is committed ONCE, then copied

    def started(start: dict) -> pathlib.Path:
        """The repository holding `start` on branch `base`, with `work` forked there and checked out."""
        for tree, root in built:
            if tree is start:
                return root
        root = pathlib.Path(shelf) / str(len(built))
        root.mkdir()
        git(root, "init", "-q", "--template=", "-b", "base")
        commit(root, start)
        git(root, "checkout", "-q", "-b", "work")
        built.append((start, root))
        return root

    @contextlib.contextmanager
    def world(head: dict, start: "dict | None" = None, later: "dict | None" = None):
        """A copy of `started(start)` (BASE by default), with `head` committed on `work` (checked out) and `later`
        on `base`, AFTER the fork."""
        with tempfile.TemporaryDirectory() as td:
            root = pathlib.Path(td) / "repo"
            shutil.copytree(started(BASE if start is None else start), root)
            if later is not None:
                git(root, "checkout", "-q", "base")
                commit(root, later)
                git(root, "checkout", "-q", "work")
            if head:
                commit(root, head)
            yield root

    def gate(root: pathlib.Path, *args: str) -> tuple[int, list[str], str]:
        """`main` over `root`: (rc, the FAIL lines, everything printed)."""
        out = io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(out):
            rc = main(list(args), root)
        text = out.getvalue()
        return rc, [ln for ln in text.splitlines() if ln.startswith("FAIL: ")], text

    def run(head: dict, *, base: "str | None" = "base", start: "dict | None" = None, later: "dict | None" = None,
            site: "dict | None" = None, numbers: bool = False) -> tuple[int, list[str], str]:
        """`gate` over a world; `site` is what `--built` holds (None: no flag). The owned-number rule runs only for
        `numbers`: it renders the tree twice, which every other row would pay for in every mutant."""
        with world(head, start, later) as root, tempfile.TemporaryDirectory() as td:
            for name, text in (site or {}).items():
                (pathlib.Path(td) / f"{name}.html").write_text(text, encoding="utf-8")
            stub = {} if numbers else {"owned_number_problems": lambda repo: []}
            with mock.patch.dict(globals(), stub):
                return gate(root, *([] if base is None else ["--base", base]), *([] if site is None else ["--built", td]))

    def found(result: tuple, *needles: str) -> tuple:
        """(rc, how many problems, whether one problem line holds every needle)."""
        rc, fails, _text = result
        return rc, len(fails), any(all(n in ln for n in needles) for ln in fails)

    def not_run(result: tuple, why: str) -> tuple:
        rc, fails, text = result
        return rc, fails, "treat this as NOT RUN" in text, why in text

    ONE = (1, 1, True)          # exit 1, exactly one problem, and it names what it should
    NOT_RUN = (2, [], True, True)
    NEW = "2026-02-02-topic-new.html"

    def types(**changed) -> dict:
        return {k: v for k, v in {**page_markup.PAGE_TYPES, **changed}.items() if v is not None}

    # ── the registry ──
    same = types(topic="  what CAN the system do, and what is open\tagainst each part? ")
    with mock.patch.object(page_markup, "PAGE_TYPES", same):
        case("11.1 two types with one question (case and spacing apart) fail, naming both",
             found(run({}), "features", "topic"), ONE)
    case("11.2 a REGENERABLE key with no declared question fails, naming it",
         found(run({"scripts/a-runner.py": runner(*GENERATED, "velocity")}), "velocity"), ONE)
    with mock.patch.object(page_markup, "PAGE_TYPES", types(topic=None)):
        case("11.2 a hand-written type with no declared question fails, naming it", found(run({}), "topic"), ONE)
    case("11.2 a blank question is no declaration",
         [ln.split(" declares")[0] for ln in registry_problems({"a": " ", "b": "Why?"}, ("a",), ["b"])],
         ["page type 'a'"])

    # ── the pages and the list ──
    case("11.3 an untyped page that is not in the list fails, naming it",
         found(run({X + NEW: page()}), NEW, "declares no type"), ONE)
    case("11.3 a typed new page, its fragment and a non-page file pass",
         run({X + NEW: page("topic"), X + "2026-02-02-topic-new.fragment.html": SUBJ("concept") + "<p>x</p>",
              X + "n.css": ""})[:2], (0, []))
    case("11.3 an untyped page in a subdirectory, its suffix in capitals, is a page too",
         found(run({X + "sub/P.HTML": page()}), "sub/P.HTML"), ONE)
    case("11.3 a page whose declaration page_type refuses fails with its reason, listed or not",
         (found(run({X + NEW: page("goals")}), NEW, "'goals' is not a hand-written page type"),
          found(run({X + OLD: page("topic", '<meta name="page-type" content="walkthrough">')}), OLD, "two page-type")),
         (ONE, ONE))
    away = {"docs/o/p.html": page(), "docs/o/typed.html": page("topic")}
    case("11.3 a symbolic link to a directory, to itself or to a typed page is refused by name, never followed",
         [found(run({**away, X + at: pathlib.Path(to)}), X + at, "not a regular file")
          for at, to in (("sub", "../o"), ("loop", "loop"), ("up", "."), (NEW, "../o/typed.html"))], [ONE] * 4)
    with world({}) as root, mock.patch.dict(globals(), {"owned_number_problems": lambda repo: []}):
        git(root, "update-index", "--add", "--cacheinfo", f"160000,{'1' * 40},{X}module")
        git(root, "commit", "-q", "-m", "c")
        case("11.3 a submodule under the pages is refused by name", found(gate(root), X + "module", "not a regular file"),
             ONE)
    case("11.4 a typed page added with -brief- in its name fails, naming it",
         found(run({X + "2026-02-02-brief-new.html": page("topic")}), "2026-02-02-brief-new.html", RETIRED_NAME), ONE)
    case("11.4 capitals in -BRIEF- do not hide the name",
         found(run({X + "2026-02-02-Brief-new.html": page("topic")}), "2026-02-02-Brief-new.html", RETIRED_NAME), ONE)
    grown = {X + "late.html": page(), LEGACY_REL: listing(OLD, ARCHIVE, "late.html")}
    case("11.5 a line the list did not hold at the base fails, naming it", found(run(grown), "late.html", "only shrinks"),
         ONE)
    case("11.5 a list that shrinks, its page typed, passes",
         run({X + ARCHIVE: page("topic"), LEGACY_REL: listing(OLD)})[:2], (0, []))
    case("11.5 the base is the FORK POINT: a line the base dropped after the fork is not this branch's",
         run({}, later={X + ARCHIVE: page("topic"), LEGACY_REL: listing(OLD)})[:2], (0, []))
    no_list = {k: v for k, v in BASE.items() if k != LEGACY_REL}
    case("11.5 no list at the base: the pages untyped there, less those typed or deleted since, pass",
         (run({LEGACY_REL: listing(OLD, ARCHIVE)}, start=no_list)[:2],
          run({LEGACY_REL: listing(OLD), X + ARCHIVE: page("topic")}, start=no_list)[:2],
          run({LEGACY_REL: listing(ARCHIVE), X + OLD: None}, start=no_list)[:2]), ((0, []),) * 3)
    case("11.5 no list at the base: a page that was not untyped there may not be listed",
         found(run(grown, start=no_list), "late.html", "only shrinks"), ONE)
    case("11.6 a line whose page is gone fails, naming the line", found(run({X + OLD: None}), OLD, "no tracked page"), ONE)
    case("11.7 a listed page that declares a type fails: remove the line",
         found(run({X + OLD: page("walkthrough")}), OLD, "remove the line"), ONE)
    case("11.8 a missing list fails, exit 1, naming it", found(run({LEGACY_REL: None}), LEGACY_REL, "missing"), ONE)

    # ── CANNOT RUN ──
    case("11.9 a base that names no commit is CANNOT RUN", not_run(run({}, base="origin/absent"), "origin/absent"), NOT_RUN)
    case("11.9 an EMPTY base is CANNOT RUN, never read as no base", not_run(run({}, base=""), "names no commit"), NOT_RUN)
    with world({X + "notes.md": "w\n"}, later={X + "notes.md": "b\n"}) as deep, tempfile.TemporaryDirectory() as td:
        git(pathlib.Path(td), "clone", "-q", "--depth", "1", "--no-single-branch", "-b", "work", deep.as_uri(), "c")
        case("11.9 a shallow clone that holds no merge base is CANNOT RUN",
             not_run(gate(pathlib.Path(td) / "c", "--base", "origin/base"), "merge-base"), NOT_RUN)
    case("11.10 a registered runner with no REGENERABLE is CANNOT RUN",
         not_run(run({"scripts/a-runner.py": runner(*GENERATED, table="OTHER")}), "REGENERABLE"), NOT_RUN)
    case("11.10 an absent registration is CANNOT RUN", not_run(run({REG: None}), REG), NOT_RUN)
    case("11.10 a malformed registration is CANNOT RUN", not_run(run({REG: "{"}), "cannot be read as JSON"), NOT_RUN)
    case("a page that is not UTF-8 is CANNOT RUN, naming it", not_run(run({X + NEW: b"<p>\xff"}), NEW), NOT_RUN)
    case("a list that is not UTF-8 is CANNOT RUN, naming it", not_run(run({LEGACY_REL: b"\xff\n"}), LEGACY_REL), NOT_RUN)
    case("a HEAD that tracks no page is CANNOT RUN, not a clean gate",
         not_run(run({**{k: None for k in BASE if k.startswith(X)}, LEGACY_REL: ""}), "tracks no page"), NOT_RUN)
    with tempfile.TemporaryDirectory() as td:
        bare = pathlib.Path(td)
        for path in (REG, "scripts/a-runner.py"):
            (bare / path).parent.mkdir(exist_ok=True)
            (bare / path).write_text(BASE[path], encoding="utf-8")
        case("a directory git cannot read is CANNOT RUN, though its registration reads",
             (generated_types(bare), not_run(gate(bare), "git ls-tree")), (list(GENERATED), NOT_RUN))
    with mock.patch.object(page_markup, "page_type", side_effect=RuntimeError("boom")):
        case("anything else that raises is CANNOT RUN, not the exit code of a finding",
             not_run(run({}), "RuntimeError: boom"), NOT_RUN)

    # ── the two sections ──
    case("12.1 a built page other than the goal tree holding NEEDS YOU fails, naming page and mark",
         found(run({}, site={**SITE, "features": SITE["features"] + NEEDS}), "features", '<section class="needs'), ONE)
    case("12.2 a typed hand-written page holding either section fails, with no --built, naming page and mark",
         (found(run({X + NEW: page("topic", AGENDA)}), NEW, '<section class="agenda'),
          found(run({X + WALK: page("walkthrough", NEEDS)}), WALK, '<section class="needs')), (ONE, ONE))
    case("12.2 a page on the legacy list holding either section fails too, naming page and mark",
         (found(run({X + OLD: page(None, NEEDS)}), OLD, '<section class="needs'),
          found(run({X + ARCHIVE: page(None, AGENDA)}), ARCHIVE, '<section class="agenda')), (ONE, ONE))
    spelled = ('<section id="now" class="needs">', "<section class='needs'>", '<section\nclass="needs">',
               '<SECTION CLASS="NEEDS">', "<section class=needs>", '<section class="wide\tneeds">',
               '<section class = "needs">', '<section class="&#110;eeds">', '<section class="needs"/>',
               '<section class="needs" class="other">')
    both = [*spelled, *(tag.replace("needs", "agenda").replace("NEEDS", "AGENDA").replace("&#110;eeds", "&#97;genda")
                        for tag in spelled)]
    rc, fails, _text = run({f"{X}s{i:02}.html": page("topic", tag + "n</section>") for i, tag in enumerate(both)})
    case("12.2 a section is read from its tag: any attribute order, quoting, spacing, letter case or place in the class",
         (rc, [tuple(re.findall(r'(s\d\d)\.html holds .<section class="(\w+)', ln)) for ln in fails]),
         (1, [((f"s{i:02}", "needs" if i < len(spelled) else "agenda"),) for i in range(len(both))]))
    harmless = ('<section class="needs-analysis agenda-h">', '<section class="my-needs"><section class="agendas">',
                '<section id="needs" data-class="agenda">', "<section class>", "<section>",
                '<section class="foo&nbsp;needs">', '<section class="agenda\u00a0foo">', '<sectionx class="needs" a==b>',
                '<\u017fection class="needs">',
                "<pre>&lt;section class=\"needs\"&gt; &lt;section class=\"agenda\"&gt;</pre>")
    case("12.2 a class name that only contains the mark, another attribute or element, or escaped text passes",
         run({f"{X}h{i}.html": page("topic", text) for i, text in enumerate(harmless)})[:2], (0, []))

    def refused(*texts: str) -> tuple:
        """(whether the gate over one typed page per text exits 1, [(page, mark) of each problem])."""
        rc, fails, _text = run({f"{X}c{i}.html": page("topic", text) for i, text in enumerate(texts)})
        return rc, [pair for ln in fails for pair in re.findall(r'(c\d)\.html holds .<section class="(\w+)', ln)]

    case("12.2 nothing around a section hides it: a declaration, a comment, a script or a textarea, quoted there or not",
         refused(f"<![CDATA[>{NEEDS}]]>", f"<!-- a --!>{AGENDA}<!-- b -->", f"<script>var s = '{NEEDS}';</script>",
                 f"<!-- {AGENDA} -->", f"<textarea>{NEEDS}</textarea>", f"<![foo]>{AGENDA}", "<p title='<section/class=needs>'>"),
         (1, [(f"c{i}", "agenda" if i % 2 else "needs") for i in range(7)]))
    case("12.2 a section tag is read to its end, however long and whatever its quoted values hold",
         refused(f'<section title="{"x" * 70000}" class="needs">', '<section title ="a>b" class="agenda">'),
         (1, [("c0", "needs"), ("c1", "agenda")]))
    # Python 3.12.9's html.parser takes any Unicode space for a separator in a tag; a browser takes five characters. Its
    # patterns are put back here, so the case holds on every Python.
    wide = {n: re.compile(p.pattern.replace(r"\t\n\r\f ", r"\s"), p.flags) for n, p in vars(html.parser).items()
            if n in ("attrfind_tolerant", "locatetagend")}
    with mock.patch.multiple(html.parser, **wide):
        case("12.2 a Unicode space inside a section tag separates nothing, whichever html.parser reads it",
             refused('<section a=\u00a0"b class=needs>', '<section x\u2003class="foo" class="agenda">'),
             (1, [("c0", "needs"), ("c1", "agenda")]))
    case("12.2 a section tag that never ends, or holds ==, which html.parsers read differently, is CANNOT RUN",
         [not_run(run({X + NEW: "<p>\n" + tag}), f"{X}{NEW}, line 2: ")
          for tag in ('<section class="needs', '<section a==" class=needs title="">')], [NOT_RUN] * 2)
    with mock.patch.object(page_markup, "_events", side_effect=page_markup.OutsideSubset(["boom"])):
        case("a --built page whose tags html.parser cannot read is CANNOT RUN, naming it",
             not_run(run({}, site=SITE), "goal-tree.html could not be read"), NOT_RUN)
    gt, fp = _sibling("goal-tree.py"), _sibling("gen-features-page.py")
    plan = gt.derive_agenda(dict(gt.parse_agenda("window: w\nuntil: 2026-12-25 02:00\n## g\n- x\n"), at="t", id=1, ticked=[]),
                            {"errors": {}, "backlog": {}, "prs": {}})
    item = {"kind": "decision", "text": "t", "source": "s", "ref": "r", "id": "i"}
    needs = [gt.needs_html(s) for s in ({}, {"needs": [], "needs_not_read": []}, {"needs": [item], "needs_not_read": []})]
    agenda = [gt.agenda_html(s) for s in ({}, {"agenda": None}, {"agenda": {"malformed": "m"}}, {"agenda": plan})]
    drawn = [n + a for n in needs for a in agenda]
    case("12.3 goal-tree's own needs_html and agenda_html, in every state they draw, hold both marks and pass there alone",
         ([['<section class="needs' in n for n in needs], ['<section class="agenda' in a for a in agenda]],
          len(set(drawn)), [section_problems({"goal-tree": d}) for d in drawn],
          [len(section_problems({"features": d})) for d in drawn]),
         ([[True] * 3, [True] * 4], 12, [[]] * 12, [2] * 12))
    case("12.3 a goal tree whose section element was renamed fails: its mark would find nothing on any page",
         (found(run({}, site={**SITE, "goal-tree": SITE["goal-tree"].replace("needs", "waits")}), '<section class="needs'),
          found(run({}, site={**SITE, "goal-tree": SITE["goal-tree"].replace("agenda", "plan")}), '<section class="agenda')),
         (ONE, ONE))
    case("12.3 a goal tree whose sections are only quoted in a comment does not hold them",
         [found(run({}, site={**SITE, "goal-tree": SITE["goal-tree"].replace(NEEDS + AGENDA, told)}), f'no \'<section class="{m}')
          for m, told in (("needs", f"<!-- {NEEDS} -->{AGENDA}"), ("agenda", f"{NEEDS}<!-- {AGENDA} -->"))], [ONE] * 2)
    case("--built naming no directory is CANNOT RUN, naming it",
         not_run(gate(started(BASE), "--built", str(pathlib.Path(shelf) / "absent")), "absent"), NOT_RUN)
    case("--built without one of the generated pages is CANNOT RUN, naming the page",
         not_run(run({}, site={k: v for k, v in SITE.items() if k != "goals"}), "goals.html was not read"), NOT_RUN)
    case("a file in --built that is not the page it is named for (empty, or another page) is CANNOT RUN",
         (not_run(run({}, site={**SITE, "goals": ""}), "goals.html"),
          not_run(run({}, site={**SITE, "features": SITE["goals"]}), "features.html")), (NOT_RUN, NOT_RUN))
    told = "<!-- data-page=\"goals\" --><script>'<button data-page=\"goals\">'</script>"
    case("the refresh button is read from its tag: one in a comment or a script is none, and single quotes are one",
         (not_run(run({}, site={**SITE, "goals": told}), "goals.html"),
          run({}, site={**SITE, "goals": "<button type=button data-page='goals'>r</button>"})[:2]), (NOT_RUN, (0, [])))

    # ── the owned number ──
    cached = functools.cache(gt._sibling)       # goal-tree loads gen-features-page afresh on every render

    def count(head: dict, **goal_tree) -> tuple[int, list[str], str]:
        """`main` over the owned-number rule alone, goal-tree.py's functions replaced by name. The rule reads two
        working files and no git, so its world is a plain directory; 12.4 and 11.11 run it inside the whole gate."""
        with tempfile.TemporaryDirectory() as td, mock.patch.dict(vars(gt), {"_sibling": cached, **goal_tree}), \
                mock.patch.dict(globals(), {"problems": lambda repo, base, built, said: owned_number_problems(repo)}):
            (pathlib.Path(td) / "docs").mkdir()
            for rel, text in {FEATURES: TREE, BACKLOG: backlog(OPEN, CLOSED), **head}.items():
                if text is not None:
                    (pathlib.Path(td) / rel).write_text(text, encoding="utf-8")
            return gate(pathlib.Path(td))

    def differ(result: tuple) -> tuple:
        """(rc, how many problems, [(node, the number drawn, the number /features counts)])."""
        rc, fails, _text = result
        return rc, len(fails), re.findall(r"node '(\w+)': /goal-tree draws (\w+) .*?, and /features counts (\w+)", "\n".join(fails))

    real_rows, real_line = gt.read_open_rows, gt.open_rows_line

    def before(_root, nodes):
        """goal-tree still reading BASE's backlog, whatever the world under test did to its own."""
        return real_rows(started(BASE), nodes)

    def without(n: int) -> dict:
        return {BACKLOG: backlog({k: v for k, v in OPEN.items() if k != n}, CLOSED)}

    case("12.4 the numbers agree at 2 and 5 rows; a row gone from the /features side alone fails, naming node and numbers",
         (count({})[:2], count(without(5))[:2], differ(count(without(5), read_open_rows=before)),
          differ(count(without(1), read_open_rows=before))),
         ((0, []), (0, []), (1, 2, [("five", "5", "4")] * 2), (1, 2, [("two", "2", "1")] * 2)))
    with mock.patch.dict(vars(gt), {"read_open_rows": before}):
        case("12.4 the whole gate applies the rule to the repository it judges",
             differ(run(without(5), numbers=True)), (1, 2, [("five", "5", "4")] * 2))
    case("12.4 a total that leaves out the rows already drawn as threads fails",
         differ(count({}, open_rows_line=lambda gaps, shown, *a: real_line(
             [e for e in gaps if e["num"] not in shown], shown, *a))),
         (1, 2, [("two", "1", "2"), ("five", "4", "5")]))

    def home(slug: str, view: str = "features") -> str:
        return page_markup.key_link("node", slug, view=view)

    def unlinked(result: tuple) -> tuple:
        rc, fails, _text = result
        return rc, [slug for ln in fails for slug in re.findall(r"node '(\w+)'", ln)[:1]
                    if f"not a link to {home(slug)}" in ln], len(fails)

    every = (1, ["two", "five", "zero", "two", "five"], 5)      # three sections, then the two QUIET lines
    shapes = (lambda slug, ln: ln, lambda slug, ln: f'<a href="{home(slug, "goals")}">{ln}</a>',
              lambda slug, ln: f'{ln[:1]}<a href="{home(slug)}">{ln[1:]}</a>')
    case("12.5 a number drawn with no link, linked elsewhere, or only partly inside its link fails",
         [unlinked(count({}, _open_rows_html=lambda slug, ln, shape=shape:
                         f'<p class="open-rows">{shape(slug, ln)}</p>' if ln else "")) for shape in shapes], [every] * 3)
    gamma = {BACKLOG: backlog({**OPEN, 9: "gamma"}, {3: "alpha"})}
    case("12.6 a section's zero line is compared as 0, and a QUIET node with no line is skipped only when it has no row",
         (count({})[:2], differ(count(gamma, read_open_rows=before))),
         ((0, []), (1, 2, [("zero", "0", "1"), ("zero", "nothing", "1")])))

    def zeroed(root, nodes):
        got = real_rows(root, nodes)
        return {**got, "by_node": {k: v or [] for k, v in got["by_node"].items()}}

    case("a 0 drawn for a node /features does not count fails: not counted is not zero",
         differ(count({}, read_open_rows=zeroed)), (1, 1, [("bare", "0", "None")]))
    case("a drawn line whose number cannot be read is CANNOT RUN, quoting it",
         not_run(count({}, open_rows_line=lambda *a: "some open on /features"), "some open on /features"), NOT_RUN)
    case("a drawn line under no node of the tree is CANNOT RUN",
         not_run(count({}, _open_rows_html=lambda slug, ln: '<p class="open-rows">x: 1 row</p>' if ln else "",
                       _goal_html=lambda *a, **k: ""), "no node"), NOT_RUN)
    case("a backlog or a tree that cannot be read is CANNOT RUN, and so is goal-tree's own failed count",
         (not_run(count({BACKLOG: None}), BACKLOG), not_run(count({BACKLOG: "# empty\n"}), "Items table"),
          not_run(count({FEATURES: None}), FEATURES),
          not_run(count({}, read_open_rows=lambda root, nodes: {"error": "boom"}), "boom")), (NOT_RUN,) * 4)

    # `read_open_rows` rewritten to count for itself: the same rows, so only its source can say so.
    OWN = ('''def read_open_rows(root, nodes):
    """Counts exactly what open_rows_by_node counts."""
    lines = (root / BACKLOG_REL).read_text(encoding="utf-8").splitlines()
    return {"order": ["🟡"], "by_node": {n.slug: [
        {"num": int(ln.split("|")[1]), "sev": "🟡"} for ln in lines if f"({n.areas[0]}) | open |" in ln]
        if n.areas else None for n in nodes}}
''')
    source = pathlib.Path(gt.__file__).read_text(encoding="utf-8")
    node = next(n for n in ast.parse(source).body if getattr(n, "name", "") == "read_open_rows")
    cut = source.splitlines(keepends=True)
    with tempfile.TemporaryDirectory() as td:
        own, gone = pathlib.Path(td) / "own.py", pathlib.Path(td) / "gone.py"
        own.write_text("".join([*cut[:node.lineno - 1], OWN, *cut[node.end_lineno:]]), encoding="utf-8")
        gone.write_text("".join([*cut[:node.lineno - 1], *cut[node.end_lineno:]]), encoding="utf-8")
        ns = dict(vars(gt))
        exec(OWN, ns)  # noqa: S102 - the literal above
        case("12.7 read_open_rows counting for itself fails though every number agrees",
             found(count({}, read_open_rows=ns["read_open_rows"], __file__=str(own)),
                   "read_open_rows", "does not call", "open_rows_by_node"), ONE)
        case("12.7 a goal-tree.py that defines no read_open_rows is CANNOT RUN",
             not_run(count({}, __file__=str(gone)), "read_open_rows"), NOT_RUN)
    rc, fails, text = run({})
    case("12.8 without --built the last line names every generated page NOT CHECKED, and --base alone adds nothing else",
         (rc, fails, [name in text.splitlines()[-1] for name in ("NOT CHECKED", "--built", *GENERATED, "--base")]),
         (0, [], [True] * 6 + [False]))

    # ── the subject, and its home page's link back (backlog #475) ──
    N2 = "2026-02-02-topic-two.html"
    FRAG = X + "2026-02-02-topic-new.fragment.html"
    case("5.1 a typed topic page with no subject fails, naming the page and the line to add",
         found(run({X + NEW: page("topic", subj=None)}), NEW, '<meta name="subject"', "concept"), ONE)
    case("5.2 a legacy page and a typed walkthrough with no subject are not asked",
         run({X + OLD: page(None, "<p>o</p>"), X + WALK: page("walkthrough", "<p>w</p>")})[:2], (0, []))
    case("5.3 a subject naming no row or no node fails, naming page and subject; an existing row and node pass",
         (found(run({X + NEW: page("topic", subj="backlog #99")}), NEW, "backlog #99", "no row"),
          found(run({X + NEW: page("topic", subj="node:nope")}), NEW, "node:nope", "no node"),
          run({X + NEW: page("topic", subj="backlog #7"), X + N2: page("topic", subj="node:two")})[:2]),
         (ONE, ONE, (0, [])))
    case("5.4 a refused subject fails with its reason: goal:x, two subjects, a walkthrough's, a legacy page's",
         (found(run({X + NEW: page("topic", subj="goal:x")}), NEW, "node:<slug>"),
          found(run({X + NEW: page("topic", SUBJ("PR #7"))}), NEW, "two subject"),
          found(run({X + WALK: page("walkthrough", SUBJ("concept"))}), WALK, "only a topic page declares a subject"),
          found(run({X + OLD: page(None, SUBJ("backlog #7"))}), OLD, "only a topic page declares a subject")),
         (ONE,) * 4)
    case("5.5 a page and its tracked fragment that disagree fail, naming both values; no fragment is not asked; a "
         "fragment's refused subject fails, naming the fragment",
         (found(run({X + NEW: page("topic", subj="backlog #7"), FRAG: SUBJ("concept")}), NEW, "backlog #7", "concept"),
          found(run({X + NEW: page("topic", subj="backlog #7"), FRAG: "<p>x</p>"}), NEW, "backlog #7", "none"),
          run({X + NEW: page("topic", subj="backlog #7"), FRAG: SUBJ(" backlog #7 ")})[:2],
          found(run({X + NEW: page("topic", subj="backlog #7"), FRAG: SUBJ("goal:x")}), FRAG, "node:<slug>")),
         (ONE, ONE, (0, []), ONE))
    # backlog #959: a declaration the page's head does not hold is read by nobody, so the page is refused (round 1, CL-1)
    KIND = '<meta name="page-type" content="{}">'.format
    for what, at, text, says in (
            ("a second page-type in a topic page's body", NEW, page("topic") + KIND("walkthrough"),
             "page-type meta ('topic', 'walkthrough')"),
            ("a second subject in a topic page's body", NEW, page("topic") + SUBJ("PR #9"),
             "subject meta ('concept', 'PR #9')"),
            ("a second subject in the body, in no known form", NEW, page("topic") + SUBJ("bad"),
             "subject meta ('concept', 'bad')"),
            ("a page-type in a legacy page's body", OLD, page() + KIND("topic"), "page-type meta ('topic')"),
            ("an unknown page-type in a legacy page's body", OLD, page() + KIND("nonsense"),
             "page-type meta ('nonsense')"),
            ("a subject in a legacy page's body", OLD, page() + SUBJ("concept"), "subject meta ('concept')"),
            ("a subject in a legacy page's <template>", OLD, page(None, f"<template>{SUBJ('concept')}</template>"),
             "subject meta ('concept')")):
        case(f"backlog #959: {what} is refused, once, naming the page and what was written",
             found(run({X + at: text}), at, says), ONE)
    HISTORY = '<meta name="historical" content="{}">'.format
    case("backlog #959: a page's fragment with a second declaration of any of the four kinds outside its head is refused, "
         "once, naming the fragment and what was written; one in a comment is not a second",
         ([found(run({X + NEW: page("topic"), FRAG: SUBJ("concept") + first + "<style>x{}</style><p>x</p>" + second}),
                 FRAG, says) for first, second, says in (
             (KIND("topic"), KIND("walkthrough"), "page-type meta ('topic', 'walkthrough')"),
             ('<meta name="walks" content="a.md">', '<meta name="walks" content="b.md">', "walks meta ('a.md', 'b.md')"),
             ("", SUBJ("bogus"), "subject meta ('concept', 'bogus')"),
             (HISTORY("a"), HISTORY("b"), "historical meta ('a', 'b')"))]
          + [found(run({X + at: text, X + at.replace(".html", ".fragment.html"): "<p>x</p>" + SUBJ("concept")}),
                   at.replace(".html", ".fragment.html"), "subject meta ('concept')")
             for at, text in ((WALK, page("walkthrough", "<p>w</p>")), (OLD, page(None, "<p>o</p>")))],
          run({X + NEW: page("topic"), FRAG: SUBJ("concept") + HISTORY("a") + f"<p>x</p><!-- {SUBJ('bogus')} -->"})[:2]),
         ([ONE] * 6, (0, [])))
    fresh = {X + "n.html": page("topic"), X + "n.fragment.html": page(None, SUBJ("concept"))}
    case("5.15 a fragment added since the fork is not a page, and is compared with its page",
         (run(fresh)[:2], found(run({**fresh, X + "n.fragment.html": SUBJ("PR #7")}), "n.html", "PR #7", "concept")),
         ((0, []), ONE))

    def card(at: str, *names: str, inner: str = "") -> str:
        """A home page's card `at`, as its generator draws one (`CARD_ELEMENTS`: `<article class="item">` for a row,
        `<article class="goal">` for a node), drawing its links with the generators' own drawer."""
        mark = "goal" if at.startswith(page_markup.NODE_ID_PREFIX) else "item"
        return f'<article class="{mark}" id="{at}"><p>c</p>{page_markup.explained_html(names)}{inner}</article>'

    def homes(backlog_cards: str = "", goal_cards: str = "") -> dict:
        return {**SITE, "backlog-table": SITE["backlog-table"] + backlog_cards, "goals": SITE["goals"] + goal_cards}

    on7 = {X + NEW: page("topic", subj="backlog #7")}
    case("5.6 with --built, a row's card that does not link the page about it fails; one that does passes",
         (found(run(on7, site=homes(card("i7") + card("i9"))), f"backlog #7's card on /backlog-table does not link {NEW}"),
          run(on7, site=homes(card("i9") + card("i7", NEW)))[:2]), (ONE, (0, [])))
    on_two = {X + N2: page("topic", subj="node:two")}
    case("5.7 a node's card the same: without the link it fails; with it, inside its parent's card, it passes",
         (found(run(on_two, site=homes(goal_cards=card("goal-five", inner=card("goal-two")))),
                f"node:two's card on /goals does not link {N2}"),
          run(on_two, site=homes(goal_cards=card("goal-five", inner=card("goal-two", N2))))[:2]), (ONE, (0, [])))
    case("5.8 a PR #N or concept page that a card links fails: only a row or node subject is linked back",
         (found(run({X + NEW: page("topic", subj="PR #7")}, site=homes(card("i7", NEW))), NEW,
                "a page whose subject is PR #7", "only a row or node subject is linked back"),
          found(run({X + N2: page("topic")}, site=homes(goal_cards=card("goal-two", N2))), N2,
                "a page whose subject is concept", "only a row or node subject is linked back")), (ONE, ONE))
    wrong = run(on7, site=homes(card("i7") + card("i9", NEW)))
    case("5.9 a link on the wrong card fails twice: its own card does not link it, and the other links another subject",
         (found(wrong, "backlog #7's card", "does not link"), found(wrong, "backlog #9's card", NEW, "another subject")),
         ((1, 2, True), (1, 2, True)))
    rc, fails, text = run({}, site=homes(card("i7", "untracked.html") + card("i9", "untracked.html")))
    case("5.10 a drawn link to a page HEAD does not track is counted, not failed, and the last line says so",
         (rc, fails, text.splitlines()[-1].startswith("--built: 2 back-link(s) to a page HEAD does not track")),
         (0, [], True))
    gb, gg = _sibling("gen-backlog-page.py"), _sibling("gen-goals-page.py")

    def drawn(found_: dict) -> dict:
        """The two home pages as their generators build them, `found_` attached by the generators' own function."""
        with mock.patch.object(page_markup, "ROWS", page_markup.ROWS):
            rows = gb.parse(gb.SAMPLE.splitlines())
            gb.attach_explainers(rows, found_)
            recs = [{"slug": s, "goal": f"The {s} purpose.", "parent": None, "spine": None, "adrs": [], "backlog": [],
                     "docs": [], "threads": [], "was": [], "done": None, "requests": [], "bare": False, "head": "abc",
                     "fanout": {}} for s in ("alpha", "beta")]
            gg.attach_explainers(recs, found_)
            return {"backlog-table": page_markup.link_html(gb.build(rows, "sha", "2026-01-01 00:00", "stamp",
                                                                    data=gb.load_page_data(gb.DATA)),
                                                           page_markup.REPO),
                    "goals": page_markup.link_html(gg.build(recs, "abc1234", "2026-02-02", "g"), page_markup.REPO)}

    real = {NEW: page("topic", subj="backlog #1"), N2: page("topic", subj="node:beta")}
    case("5.11 the link is found where the generators draw it, on both home pages; without it, both fail; a drawn "
         "link to a page the pages do not hold is counted",
         (backlink_problems(real, drawn({("backlog", "1"): [NEW], ("node", "beta"): [N2]})),
          len(backlink_problems(real, drawn({}))[0]),
          backlink_problems({NEW: real[NEW]}, drawn({("backlog", "1"): [NEW], ("node", "beta"): [N2]}))),
         (([], 0), 2, ([], 1)))
    rc, fails, text = run({})
    case("5.12 without --built the last line adds whether each row or node subject is linked back to NOT CHECKED",
         (rc, fails, "NOT CHECKED" in text.splitlines()[-1],
          "whether each row or node subject is linked back" in text.splitlines()[-1]), (0, [], True, True))
    case("5.13 a missing or empty backlog, or a missing or empty node tree, is CANNOT RUN",
         (not_run(run({BACKLOG: None}), BACKLOG), not_run(run({BACKLOG: "# empty\n"}), BACKLOG),
          not_run(run({FEATURES: None}), FEATURES), not_run(run({FEATURES: "# F\n"}), "declares no node")),
         (NOT_RUN,) * 4)

    prose = f'<p>see <a href="/{OLD}">o</a></p>'
    case("5.16 a page link on its subject's card but outside the `explained` element is no link back; a page link "
         "outside any `explained` element is not judged",
         (found(run(on7, site=homes(f'<article class="item" id="i7"><p><a href="/{NEW}">x</a></p></article>')),
                f"backlog #7's card on /backlog-table does not link {NEW}"),
          run({X + OLD: page(None, "<p>o</p>")}, site=homes(f'<article class="item" id="i9">{prose}</article>',
                                                             f'<div class="kids">{prose}</div>'))[:2]),
         (ONE, (0, [])))
    def nested(tag: str, attrs: str) -> tuple:
        """Row 7's id on a `tag` element nested in row 9's card, holding the link: on row 9's card, both messages."""
        got = run(on7, site=homes(f'<article class="item" id="i9"><{tag} {attrs}id="i7"><p class="explained">'
                                  f'<a href="/{NEW}">x</a></p></{tag}></article>'))
        return (found(got, f"backlog #7's card on /backlog-table does not link {NEW}"),
                found(got, f"backlog #9's card on /backlog-table links {NEW}", "another subject"))

    case("5.17 only the element a generator draws a card as is a card: a row's id nested in another row's card on "
         "another tag, or without the card's class, is on that card; an old id kept on a node's card is no card",
         ([nested(tag, attrs) for tag, attrs in (("div", ""), ("div", 'class="item" '), ("article", ""))],
          run(on_two, site=homes(goal_cards=card("goal-two", inner=f'<span class="sid" id="goal-five">'
                                                 f'{page_markup.explained_html([N2])}</span>')))[:2]),
         ([((1, 2, True), (1, 2, True))] * 3, (0, [])))
    case("5.18 an id `key_link` would not build is no card, and a void element is never open around a link",
         (found(run({X + N2: page("topic")}, site=homes(card("i7x", N2))),
                f"an element outside any card on /backlog-table links {N2}"),
          found(run(on7, site=homes(f'<article class="item" id="i7"><br class="explained"><a href="/{NEW}">x</a>'
                                    "</article>")), f"backlog #7's card on /backlog-table does not link {NEW}")),
         (ONE, ONE))

    # ── the real shape ──
    rc, fails, text = run({}, site=SITE, numbers=True)
    case("11.11 the real repository's shape passes, a page typed after it was named -brief- included",
         (rc, fails, "NOT CHECKED" in text), (0, [], False))
    rc, fails, text = run(grown, base=None)
    case("without --base the SINCE rules are NOT CHECKED, and the last line says so",
         (rc, fails, "NOT CHECKED" in text.splitlines()[-1], LEGACY_REL in text.splitlines()[-1]), (0, [], True, True))
    case("this checkout's own goal tree draws the numbers /features counts, through its function",
         owned_number_problems(ROOT), [])
    ours = generated_types(ROOT)
    case("11.11 this checkout's own registry and registered runner pass, and are the four generated types",
         (registry_problems(page_markup.PAGE_TYPES, page_markup.HAND_TYPES, ours), sorted(ours)),
         ([], sorted(GENERATED)))

    print(f"\n{cases - failures}/{cases} self-test cases passed")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
