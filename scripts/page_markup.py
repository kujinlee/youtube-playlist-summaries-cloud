#!/usr/bin/env python3
"""Two jobs, ONE implementation of each: inline markdown → HTML (and links) for every page this repo
generates, and the document-Status grammar (`parse_status`, `approval`).

    python3 scripts/page_markup.py --self-test  # 341 cases

WHY THIS FILE EXISTS. Four generators — the dashboard page's (retired by dashboard-retire S3),
`gen-backlog-page.py`, `gen-goals-page.py`, `explainer-serve.py` — each rendered inline markdown
their own way, and none imported another. Measured 2026-08-30 by importing all four and running
them over the real corpora: they disagreed on 11 of 13 probe inputs, and the drift was
corrupting a live page. On `~/explainers/backlog-table.html` as it stood on disk
(built 2026-08-29 16:42) there were 10 crossed tag spans and 15 cases of markup
emitted inside a code span — `docs/backlog.md`'s own `select count(*) filter (…)`
rendered as `select count(<em>) filter …`, SQL that would fail if copied.

THE CAUSE IS THE ALGORITHM, NOT THE PATTERNS. Three of the four stacked `re.sub`
passes that are blind to each other's OUTPUT: the `*em*` pass reaches inside the
`<code>` the code-span pass just emitted. The dashboard generator's `_inline_scan` had already
been rewritten as ONE left-to-right scan for exactly this reason (PR #178, four review
rounds) and that fix was unreachable from the other three. This module is that scan,
widened to the union of what the four supported. See
`docs/superpowers/specs/2026-08-30-inline-renderer-seam-design.md`.

⚠ THE ORDER IS LOad-BEARING, not stylistic. A code span is consumed WHOLE before any
other construct is considered, which is the only reason the 39 lines across the four
corpora carrying a `*` inside backticks survive. Widening the feature set on the
stacked-pass implementations would have corrupted all 39.

IT IS ALSO THE ONE LINK FUNCTION (backlog #470). `key_link` is the only place an href to a key's
home page is built — a backlog row, a PR, a node (on any of its three views), a goal, a feature, a goal-tree thread —
and `scan` / `link_html` render every `backlog #N` and `PR #N` they meet as that link.
`scripts/check-page-links.py` is the guard: no such href built anywhere else in `scripts/`, no key
left unlinked on a built page, no internal fragment without its id. Both read a page only inside the
SUPPORTED SUBSET (`subset_problems`, review round 2): outside it `link_html` raises `OutsideSubset`.

IT IS ALSO THE ONE DOCUMENT-STATUS GRAMMAR (moved here 2026-12-09). `parse_status` reads the state a spec or
plan declares on its `**Status:**` line, and `approval` the owner's approval token at the start of that value.
⛔ WHY HERE, beside a renderer: `explainer-serve.py` shows a walkthrough page the approval state of the document it
walks, and the server ships in the `explain-wave-1` package, which is EIGHT components by the owner's decision
(backlog #821). This module is one of them; `check-goal-status.py`, where the grammar was, is not, so the shipped
server could not read a Status at all. A new module would be a ninth component. `check-goal-status.py` imports the
names back, and goal-tree and gen-goals-page read them through it: there is no second copy.

WHAT THIS IS NOT. It is a PEER of the generators, never a gate. The documented
generator → gate arrow (in the dashboard generator, now retired) governed a page importing the guard
that CHECKS it; a renderer checks nothing (and the Status grammar
only READS a declaration; `check-goal-status.py` decides whether a missing one fails), and making three generators import a
2,458-line page generator would be worse than the duplication this replaces. Nothing
here imports a generator.

The underscore in the filename is the convention, not a typo: the hyphenated
`scripts/*.py` are executables and are not importable by name, so a generator reaches its
gate through `importlib` (the retired dashboard generator did). This is a LIBRARY and is imported directly, like
`m4_base_db.py`, `m4_catalog.py` and `subject_status.py`.

⚠ THIS FILE IS **NOT** IN THE RATCHET INVENTORY, AND CANNOT BE. An earlier draft of
this docstring claimed it enrolled itself by containing the word `ratchet`, which
`check-ratchet-contract.py:55` does match. MEASURED 2026-08-30: the claim was FALSE.
The live population is built at `:395` from `(ROOT/"scripts").glob("check-*.py")` and
filtered by `GUARD_PATH_RE`, so a file not named `check-*` is never offered to the
docstring rule at all — the contract still reported 24 guards with the word present.
(`discover_ratchets:67`, which does implement the docstring rule, is now reached only
from the self-test at `:346`.)

That is the correct outcome, not a gap to route around: this is a renderer, and a
renderer is not a guard. What the module gets instead, and what actually holds it:
a `--self-test` run by a CI step, and its own `scripts/mutations/page_markup.json`, so
the self-test cannot go vacuous without `--mutate .` reporting a survivor.
"""
from __future__ import annotations

import bisect
import contextlib
import datetime
import functools
import html as _html
import os
import pathlib
import re
import stat
import string
import sys
from collections.abc import Iterable
from html.parser import HTMLParser
from typing import NamedTuple

# A URL inside prose. Trailing sentence punctuation is excluded by the final class so
# `see https://x.ee/a.` does not link the full stop.
INLINE_URL = re.compile(r"https?://[^\s<]+[^\s<.,;:)\]]")

# An HTML entity anchored at the END of a string. `scan` runs on ALREADY-ESCAPED text,
# so a trailing `;` may terminate `&amp;` rather than being the author's punctuation,
# and cutting it in half emits a `;` nobody typed.
# ⚠ `#[xX]?` is not decoration: without it this misses `&#x27;`, which is exactly what
# `html.escape` emits for an APOSTROPHE. `x` is not in `[0-9a-fA-F]`, so the hex form
# never matched while the decimal `&#39;` did — carried over from `gen-dashboard.py`,
# where that asymmetry was a round-4 High.
ENTITY_TAIL = re.compile(r"&(?:#[xX]?[0-9a-fA-F]+|[a-zA-Z][a-zA-Z0-9]*);$")

# A link target a document may navigate to. Carried over VERBATIM from
# `explainer-serve.safe_href`, whose docstring records that rendering this repo's OWN
# documents produced clickable `javascript:` hrefs with no attacker involved, and that
# the allowlist was counted against the corpus before adoption: 140 relative,
# 51 `https:`, 3 `javascript:`.
SAFE_HREF = re.compile(r"^(?:https?:|mailto:|[/#?.]|[^:]*$)", re.I)

# `[text](url)`. The target stops at the first `)` — a URL containing a literal `)` is
# not supported, which is what all four implementations already did.
LINK_AT = re.compile(r"\[([^\]]*)\]\(([^)\s]*)\)")

DEL_AT = re.compile(r"~~([^~]+)~~")

# ── KEYS AND THEIR ONE HOME PAGE (backlog #470; spec 2026-11-02 comprehensibility suite §3).
# A key written in prose, always QUALIFIED: `backlog #N` or `PR #N`. A bare `#N` is not a key —
# it could be a row, a PR or an issue, and a link that guesses which is worse than none.
KEY_REF = re.compile(r"\b(backlog|PR) #(\d+)\b")
SLUG = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*")
PAGE_NAME = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]*\.html")   # an explain page's file name (key_link "page")
GITHUB_REMOTE = re.compile(r"github\.com[:/]([A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+?)(?:\.git)?/?$")

# The repo PR links point at, or None. ⛔ None renders `PR #N` as PLAIN TEXT, never a guessed URL.
# Module state, set once by a generator's entry point (`use_repo`), because `render_inline` is
# called from hundreds of sites that have no repo to hand; a self-test that sets it restores it.
REPO: str | None = None

# The backlog rows that exist, or None (not read: every `backlog #N` links). A key naming a row that
# is not here renders as MARKED TEXT (`key_html`), never as a link to an id no page carries — the
# 13 dangling links of round 1 were citations of rows that never existed. Set once by a generator's
# entry point (`use_rows`), from the rows `gen-backlog-page.parse` reads.
ROWS: frozenset[int] | None = None

# The pages `key_link` may link to, or None: every page. Only `only_pages` sets it, for the length of a `with` block.
_PAGES: frozenset[str] | None = None


def _em_close(s: str, i: int) -> int:
    """Index of the `*` closing an emphasis opened at `i`, or -1.

    ⚠ NOT a regex, and the reason is measured. The obvious `\\*([^*\\n]+)\\*` forbids any
    asterisk in the body, which silently drops **emphasis containing bold** — real, and
    on the live backlog page: `*(i) "Unaffordable by construction" is **false**.*` in
    row #23 renders today and would have stopped. `gen-backlog-page` gets it for free by
    running its bold pass FIRST, so by the time its em regex looks there are no asterisks
    left; a single scan has no earlier pass to lean on and must do it here.

    So: walk forward, stepping OVER balanced `**…**` pairs, and stop at the first single
    `*`. A newline ends the search — emphasis does not span a line. An unbalanced `**`
    inside also ends it, which keeps `*a**b*` literal exactly as all four renderers left
    it, rather than widening the language by accident.
    """
    j = i + 1
    n = len(s)
    while j < n:
        if s[j] == "\n":
            return -1
        if s.startswith("**", j):
            end = s.find("**", j + 2)
            if end == -1:
                return -1
            j = end + 2
            continue
        if s[j] == "*":
            # A closer may not be followed by a word character or another asterisk.
            return j if j > i + 1 and not (j + 1 < n and (s[j + 1].isalnum() or s[j + 1] == "*")) else -1
        j += 1
    return -1

# Delimiters that abut a URL are the author's markup, not part of the URL.
URL_STOPPERS = ("**", "`", "~~", "*")


def escape(s: str) -> str:
    """The ONE escaping rule. `quote=True` is load-bearing, twice over.

    The autolinker writes text into an `href` attribute, so `"` must not survive; and
    `gen-goals-page.esc()` — one of the four this replaces — did not escape the
    apostrophe at all, which is the kind of gap that only shows up in an attribute.
    """
    return _html.escape(s, quote=True)


def safe_href(url: str) -> str:
    """A link target, or `#` when its scheme is not one a document may navigate to."""
    return url if SAFE_HREF.match(url) else "#"


def goal_id(slug: str) -> str:
    """The goals page's OLD element id for a card, kept as a second id (`second_ids`; the card's id is
    `node_id`). Prefixed, like `thread_id`, so a slug can never collide with the chrome's ids (`tray`, ...)."""
    return f"g-{slug}"


FEATURE_ID_PREFIX = "f-"


def feature_id(name: str) -> str:
    """The features page's element id for a node card, from its already id-safe name. Prefixed, like
    `goal_id`, so a node NAMED like a chrome control (`chrome-theme`) can never share its id — the
    chrome comes first and `getElementById` returns it (review r2 of PR #624, Codex R2-1)."""
    return f"{FEATURE_ID_PREFIX}{name}"


# The three pages a node of `docs/features.md` has a card on (goal node tree, spec §3.5). ONE node id
# on all three, so a link names the page and the node, and never a per-page id rule.
NODE_VIEWS = ("goals", "features", "goal-tree")
NODE_ID_PREFIX = "goal-"


def node_id(slug: str) -> str:
    """A node's element id on every view. ONE rule for the id a view EMITS and the fragment
    `key_link("node", …)` LINKS to, so the two cannot disagree."""
    return f"{NODE_ID_PREFIX}{slug}"


def _view(view) -> str:
    """`view` when it names one of `NODE_VIEWS`; RAISES otherwise — an omitted view included, since
    a node has a card on three pages and a guessed one is a link to the wrong page."""
    if view not in NODE_VIEWS:
        raise ValueError(f"node view must be one of {NODE_VIEWS}, got {view!r}")
    return view


@functools.lru_cache(maxsize=1)
def chrome_ids() -> frozenset[str]:
    """The element ids the page chrome emits, read from `page_chrome.chrome_bar`'s own markup with
    every control on — derived, never a hand list, so a new chrome control is covered on arrival."""
    import page_chrome
    toks, _ = page_tokens(page_chrome.chrome_bar("x", "", refresh=True, textstyle=True))
    return frozenset(v for t in toks if t.kind in ("start", "startend") for k, v in t.attrs if k == "id")


def second_ids(view: str, slug: str, was: tuple[str, ...] = ()) -> list[str]:
    """A node's OLD element ids on `view`, kept for one release beside `node_id` so an old link or a
    bookmark still lands (spec §3.5): `goal_id` on `/goals`; on `/features` the bare `<slug>` the
    spec names AND the `feature_id` the page emitted; none on `/goal-tree`; then `node_id` of each
    former (`was:`) slug. In order, without duplicates.

    The bare id is NOT returned for a slug that equals a chrome id (`chrome-theme`): the chrome comes
    first and `getElementById` returns it, the collision `feature_id`'s prefix exists to prevent. A
    node-to-node collision is not filtered here: G6 refuses every slug pair that would share an id."""
    _view(view)
    bare = [] if slug in chrome_ids() else [slug]
    old = {"goals": [goal_id(slug)], "features": bare + [feature_id(slug)], "goal-tree": []}[view]
    return list(dict.fromkeys(old + [node_id(w) for w in was]))


def thread_id(key: str) -> str:
    """The goal tree's element id for a thread key (`backlog-5`, `pr-20`). ONE rule for the id the
    tree EMITS and the fragment `key_link("thread", …)` LINKS to, so the two cannot disagree."""
    return f"t-{key}"


@contextlib.contextmanager
def only_pages(names: Iterable[str] | None):
    """Inside its `with` block a link is drawn only to these pages, each named as in its address (`goals` for `/goals`);
    None is every page. Leaving the block, by an exception too, puts back what held before it: many generators share
    this module in one process, and one's pages are not another's."""
    global _PAGES
    before, _PAGES = _PAGES, None if names is None else frozenset(names)
    try:
        yield
    finally:
        _PAGES = before


def page_absent(name: str) -> bool:
    """Whether a link to the page `name` would lead nowhere, by the `only_pages` block this runs in."""
    return _PAGES is not None and name not in _PAGES


def key_link(kind: str, key, repo: str | None = None, *, view: str | None = None) -> str | None:
    """THE ONE place an href to a key's home page is built (backlog #470). The href, or None when
    no honest link exists, its page being absent (`only_pages`) included — the caller then renders the key as plain text.

    kind: `backlog` (row number) · `PR` (number; needs `repo`) · `node` (slug; needs `view`, one of
    `NODE_VIEWS`) · `thread` (`backlog-N` / `pr-N`) · `page` (an explain page's file name, `/<name>`; never a
    fragment, never a path — backlog #475). (⟳ dashboard-retire S3: the `dashboard` kind retired
    with its page. ⟳ goal node tree Task 21, G8: the `goal` and `feature` kinds are gone — a node is ONE
    kind with a view, and its old ids live on only as `second_ids`.)
    An unknown kind RAISES: a caller with a new kind of key must add it here, not build its own.
    """
    key = str(key)
    if kind == "node":
        _view(view)
        return f"/{view}#{node_id(key)}" if SLUG.fullmatch(key) and not page_absent(view) else None
    if kind == "backlog":
        there = key.isdigit() and not missing_row(kind, key) and not page_absent("backlog-table")
        return f"/backlog-table#i{key}" if there else None
    if kind == "PR":
        return f"https://github.com/{repo}/pull/{key}" if repo and key.isdigit() else None
    if kind == "thread":
        there = re.fullmatch(r"(?:backlog|pr)-\d+", key) and not page_absent("goal-tree")
        return f"/goal-tree#{thread_id(key)}" if there else None
    if kind == "page":
        there = PAGE_NAME.fullmatch(key) and not key.endswith(".fragment.html") and not page_absent(key)
        return f"/{key}" if there else None
    raise ValueError(f"key_link: unknown key kind {kind!r}")


def missing_row(kind: str, key) -> bool:
    """A `backlog` key whose row is not in `ROWS` (False while `ROWS` is unread)."""
    return kind == "backlog" and ROWS is not None and str(key).isdigit() and int(key) not in ROWS


def key_segments(text: str, repo: str | None) -> list[tuple[str, str | None]]:
    """PURE. RAW text split into (piece, href): every `backlog #N` and `PR #N` piece carries its
    `key_link` href (None for a PR when there is no repo). Moved here from `goal-tree.segments`."""
    out, pos = [], 0
    for m in KEY_REF.finditer(text):
        out.append((text[pos:m.start()], None))
        out.append((m.group(0), key_link(m.group(1), m.group(2), repo)))
        pos = m.end()
    out.append((text[pos:], None))
    return [s for s in out if s[0]]


def link_keys(text: str, repo: str | None = None) -> str:
    """RAW text -> HTML: escaped, with every key rendered as a link to its home page."""
    out, pos = [], 0
    for m in KEY_REF.finditer(text):
        out += [escape(text[pos:m.start()]), key_html(m.group(1), m.group(2), escape(m.group(0)), repo)]
        pos = m.end()
    return "".join(out) + escape(text[pos:])


# ── READING A BUILT PAGE: ONE tokenizer (backlog #470, review round 1).
# `link_html` (which links keys) and `check-page-links.py` (which checks them) read a page through
# `page_tokens` and nothing else, so the two cannot disagree about what is TEXT. It is
# `html.parser`, never a regex: a regex over HTML was the cause of six round-1 findings — a quoted
# `>` read as a tag's end, a comment that reset the "inside an <a>" state, an id inside a script
# string read as a declaration.
#
# A text node is EXEMPT — never linked, never reported as unlinked — while any of these is open:
# already a link (`a`), literal (`code`, `kbd`, `samp`), not page prose (`script`, `style`,
# `textarea`, `title`, `template`), interactive (`button`, `select`, `option`: an `<a>` inside one
# is invalid HTML), foreign (`svg`), or an element marked `MISSING_CLASS`.
#
# ⚠ BOUNDS, stated. A key is ONE text node: `backlog <b>#7</b>` is split across two and is neither
# linked nor reported. `&#35;` and other references are DECODED first, so `backlog &#35;7` is a
# key, linked with its raw spelling kept. A link inside `<summary>` is allowed: valid HTML, and a key
# should open its home page (pressing it navigates instead of toggling the disclosure).
NO_LINK = frozenset({"a", "code", "kbd", "samp", "script", "style", "textarea", "title", "template",
                     "button", "select", "option", "svg"})
MISSING_CLASS = "key-missing"


class Tok(NamedTuple):
    kind: str                 # start · startend · end · data · comment · decl · pi · unknown_decl
    start: int                # raw offsets into the page: page[start:end] is this token, verbatim
    end: int
    tag: str = ""
    attrs: tuple = ()
    text: str = ""            # a data token's DECODED text
    exempt: bool = False      # a data token inside a `NO_LINK` / marked element
    in_a: bool = False        # a start tag opened while an `<a>` is open


# ── THE SUPPORTED SUBSET (backlog #470, review round 2). `html.parser` is not a browser's HTML5 tree
# builder: on MALFORMED markup the two disagree about what is text — a tag inside a `<textarea>`, a
# `<script/>`, an implied `</p>`, an unterminated comment. Round 2 found eight such inputs. Chasing
# browser parity case by case is the surface trap (`docs/review-method.md` §0 Q0); these pages come
# from OUR generators, so the page is required to be in a subset where the two readers AGREE, and
# anything outside it is REFUSED — `link_html` raises, `check-page-links.py` rule 0 fails the page.
#
# ⚠ "OLD 3.12" below means a 3.12 without the 2025 `html.parser` backports. MEASURED (review round 3,
# F4): 3.12.9 has all four behaviours named here (an unterminated `<script>` swallowed, tags read inside
# `<title>`/`<textarea>`, `--!>` not ending a comment, an `AssertionError` on `<![foo]>`); 3.12.12 and
# 3.14.4 have none of them. CI runs 3.12.15, which was not available to measure; it is newer than
# 3.12.12. The guards stay, because an old 3.12 still reads pages in this repo (a local `python3.12`).
#
# The subset, as `subset_problems` enforces it:
#   * every token's raw bytes are exactly that token — nothing the parser skipped (`</>`), nothing a
#     start tag swallowed (an unterminated `<script>` on old 3.12), no literal `<` in text;
#   * every non-void element is closed explicitly, in order, against one open-element stack; a void
#     element (`VOID`) has no end tag; only a void element, or one inside `<svg>`/`<math>`, self-closes;
#   * NO implied end tags: no start tag a browser would answer by closing an open element (`<div>`
#     inside a `<p>`, `<li>` inside an `<li>`, a heading inside a heading, `<td>` inside a `<td>`, ...);
#   * no start tag inside `<script>`, `<style>`, `<textarea>`, `<title>` (a browser reads those as
#     text); no element or text a browser would move out of a table, or out of a `<select>`;
#   * comments closed by `-->`; no CDATA, marked section, processing instruction, or declaration
#     other than `<!DOCTYPE html>`; no `UNSUPPORTED` element;
#   * every character reference ends with `;` — `&amp` before letters is decoded differently by a
#     browser and by `html.parser`, in text and in attribute values alike.
# ⚠ BOUNDS, stated. Not modelled, so neither refused nor emulated: HTML elements that break out of
# `<svg>`/`<math>` foreign content, the implied `<html>`/`<head>`/`<body>` wrappers (they move no
# text), and the adoption agency for an `<a>` inside an `<a>` — that is rule 1b's to report.
VOID = frozenset({"area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta", "source",
                  "track", "wbr"})
RAW_TEXT = frozenset({"script", "style"})       # verbatim to html.parser and a browser alike
RCDATA = frozenset({"textarea", "title"})       # text to a browser; old 3.12's html.parser reads tags in them
UNSUPPORTED = frozenset({"plaintext", "xmp", "noscript", "noembed", "noframes", "iframe"})
FOREIGN = frozenset({"svg", "math"})
# Every start tag the HTML Standard's "in body" insertion mode answers with "if the stack of open
# elements has a p element in button scope, then close a p element" (WHATWG HTML §13.2.6.4.7), taken
# whole rather than name by name (review round 3, F3: `li`, `dd`, `dt`, `summary`, `center`, `dir` and
# `listing` were missing, so `<p>a<li>b</li>c</p>` passed while a browser closed the `<p>`). `table`
# closes it only outside quirks mode; these pages declare `<!DOCTYPE html>`.
_P_CLOSERS = frozenset({"address", "article", "aside", "blockquote", "center", "details", "dialog", "dir",
                        "div", "dl", "fieldset", "figcaption", "figure", "footer", "header", "hgroup", "main",
                        "menu", "nav", "ol", "p", "search", "section", "summary", "ul",
                        "h1", "h2", "h3", "h4", "h5", "h6", "pre", "listing", "form", "li", "dd", "dt",
                        "plaintext", "table", "hr", "xmp"})
# "Has an element in button scope" (§13.2.4.2): the scope list plus `button`. `svg`/`math` stand in for
# the foreign elements the list names (`foreignObject`, `mi`, ...): foreign content is a stated bound.
_BUTTON_SCOPE = frozenset({"applet", "caption", "html", "table", "td", "th", "marquee", "object", "template",
                           "button", "svg", "math"})
# HTML's whitespace: tab, LF, FF, CR and space ("ASCII whitespace", Infra Standard §4.6). Python's
# `str.strip()` also strips U+00A0, which a browser foster-parents out of a table like any text (r3 F3).
ASCII_WHITESPACE = " \t\n\f\r"
_HEADINGS = frozenset({"h1", "h2", "h3", "h4", "h5", "h6"})
# A table part's depth: a start tag of depth d closes any open part of depth >= d inside the same table.
_TABLE_DEPTH = {"caption": 1, "colgroup": 1, "thead": 1, "tbody": 1, "tfoot": 1, "tr": 2, "td": 3, "th": 3}
# What may sit DIRECTLY inside a table part without a browser moving it out (`tr` straight in a `table`
# and `td` straight in a `tbody` get an implied wrapper, which moves no text).
_TABLE_CHILDREN = {
    "table": frozenset({"caption", "colgroup", "thead", "tbody", "tfoot", "tr", "td", "th", "script", "template"}),
    "thead": frozenset({"tr", "td", "th", "script", "template"}),
    "tbody": frozenset({"tr", "td", "th", "script", "template"}),
    "tfoot": frozenset({"tr", "td", "th", "script", "template"}),
    "tr": frozenset({"td", "th", "script", "template"}),
}
_SELECT_CHILDREN = frozenset({"option", "optgroup", "hr", "script", "template"})
# A character reference with no `;`: `&amp` before a letter, `&#35` before a digit's end.
_BARE_REF = re.compile(r"&(?:[A-Za-z][A-Za-z0-9]*(?![A-Za-z0-9;])|#[0-9]+(?![0-9;])|#[xX][0-9a-fA-F]+(?![0-9a-fA-F;]))")


class OutsideSubset(ValueError):
    """A page outside the supported subset. `.problems` lists each construct, with its line."""

    def __init__(self, problems: list[str]):
        self.problems = problems
        super().__init__(f"the page is outside the supported HTML subset ({len(problems)} problem(s)): "
                         + "; ".join(problems[:5]))


class _Tokens(HTMLParser):
    def __init__(self, page: str):
        super().__init__(convert_charrefs=True)
        self.lines = [0] + [m.end() for m in re.finditer("\n", page)]
        self.events: list[tuple] = []

    def _at(self) -> int:
        line, col = self.getpos()
        return self.lines[line - 1] + col

    def handle_starttag(self, tag, attrs):
        self.events.append(("start", self._at(), tag, tuple(attrs), self.get_starttag_text()))

    def handle_startendtag(self, tag, attrs):
        self.events.append(("startend", self._at(), tag, tuple(attrs), self.get_starttag_text()))

    def handle_endtag(self, tag):
        self.events.append(("end", self._at(), tag, (), ""))

    def handle_data(self, data):
        self.events.append(("data", self._at(), data, (), ""))

    def handle_comment(self, data):
        self.events.append(("comment", self._at(), data, (), ""))

    def handle_decl(self, data):
        self.events.append(("decl", self._at(), data, (), ""))

    def handle_pi(self, data):
        self.events.append(("pi", self._at(), data, (), ""))

    def unknown_decl(self, data):
        self.events.append(("unknown_decl", self._at(), data, (), ""))


@functools.lru_cache(maxsize=4)
def _events(page: str) -> tuple[tuple, ...]:
    """PURE. html.parser's events over a page: (kind, raw offset, tag or text, attrs, raw start tag).
    ⚠ An old 3.12's parser RAISES `AssertionError` on a marked section (`<![foo]>`); that is a page outside
    the subset, and is raised as one — never let through as a crash, never swallowed as a pass."""
    p = _Tokens(page)
    try:
        p.feed(page)
        p.close()
    except AssertionError as exc:
        raise OutsideSubset([f"html.parser could not read the page: {exc}"]) from None
    return tuple(p.events)


def _implied_close(tag: str, stack: list[str]) -> str | None:
    """The open element a browser would close, implicitly, on meeting `<tag>` — or None."""
    def find(want, stop):
        for t in reversed(stack):
            if t in want:
                return t
            if t in stop:
                return None
        return None
    if tag in _P_CLOSERS and find({"p"}, _BUTTON_SCOPE):
        return "p"
    if tag == "li":
        return find({"li"}, {"ul", "ol", "menu", "table", "td", "th"})
    if tag in ("dt", "dd"):
        return find({"dt", "dd"}, {"dl", "table", "td", "th"})
    if tag in _HEADINGS and stack and stack[-1] in _HEADINGS:
        return stack[-1]
    if tag in ("option", "optgroup") and stack and stack[-1] == "option":
        return "option"
    if tag == "optgroup" and stack and stack[-1] == "optgroup":
        return "optgroup"
    if tag in ("button", "form"):
        return find({tag}, set())
    if tag in _TABLE_DEPTH:
        for t in reversed(stack):
            if t == "table":
                return None
            if t in _TABLE_DEPTH and _TABLE_DEPTH[t] >= _TABLE_DEPTH[tag]:
                return t
    return None


def subset_problems(page: str) -> list[str]:
    """PURE. `line N: <construct>` for everything on the page outside the supported subset; [] when it
    is inside. The ONE definition: `link_html` refuses on it and `check-page-links.py` rule 0 reports it."""
    try:
        ev = _events(page)
    except OutsideSubset as exc:
        return exc.problems
    out: list[str] = []
    nl = [m.start() for m in re.finditer("\n", page)]
    if page and (not ev or ev[0][1] != 0):
        out.append(f"line 1: {page[:ev[0][1] if ev else 40][:40]!r} was read as no token at all")
    stack: list[str] = []
    for i, (kind, at, x, _attrs, raw) in enumerate(ev):
        span = page[at:ev[i + 1][1] if i + 1 < len(ev) else len(page)]
        where = f"line {bisect.bisect_right(nl, at) + 1}"
        top = stack[-1] if stack else None
        if kind in ("start", "startend"):
            if span != raw:
                out.append(f"{where}: <{x}> is followed by bytes read as no token: {span[len(raw):][:40]!r}")
            if _BARE_REF.search(raw):
                out.append(f"{where}: <{x}> has a character reference with no `;`: "
                           f"{_BARE_REF.search(raw).group(0)!r}")
            if top in RAW_TEXT | RCDATA:
                out.append(f"{where}: <{x}> inside <{top}>, which a browser reads as text")
            if x in UNSUPPORTED:
                out.append(f"{where}: <{x}> is not a supported element")
            if top in _TABLE_CHILDREN and x not in _TABLE_CHILDREN[top]:
                out.append(f"{where}: <{x}> directly inside <{top}>, which a browser moves out of the table")
            if top == "select" and x not in _SELECT_CHILDREN:
                out.append(f"{where}: <{x}> inside <select>, which a browser drops")
            closes = _implied_close(x, stack)
            if closes:
                out.append(f"{where}: <{x}> would close the open <{closes}> (an implied end tag)")
            if kind == "startend":
                if x not in VOID and not any(t in FOREIGN for t in stack):
                    out.append(f"{where}: <{x}/> self-closes, which only a void element may")
            elif x not in VOID:
                stack.append(x)
        elif kind == "end":
            if not re.fullmatch(rf"</{re.escape(x)}\s*>", span, re.I):
                out.append(f"{where}: </{x}> is followed by bytes read as no token: {span[:40]!r}")
            if x in VOID:
                out.append(f"{where}: </{x}> ends a void element")
            elif top == x:
                stack.pop()
            else:
                out.append(f"{where}: </{x}> while " + (f"<{top}> is open" if top else "nothing is open")
                           + " — every element is closed explicitly, in order")
                if x in stack:
                    del stack[len(stack) - 1 - stack[::-1].index(x):]
        elif kind == "data":
            if top in RAW_TEXT:
                continue
            if "<" in span:
                out.append(f"{where}: a literal `<` in text: {span[span.index('<'):][:40]!r}")
            if _BARE_REF.search(span):
                out.append(f"{where}: a character reference with no `;`: {_BARE_REF.search(span).group(0)!r}")
            if top in _TABLE_CHILDREN and x.strip(ASCII_WHITESPACE):
                out.append(f"{where}: text directly inside <{top}>, which a browser moves out of the table")
        elif kind == "comment":
            # A browser also ends a comment at `--!>`, and at once on `<!-->` / `<!--->`; old 3.12's
            # html.parser does neither, and would read the text after one as comment.
            if span != f"<!--{x}-->" or "--!>" in x or x.startswith((">", "->")):
                out.append(f"{where}: a comment not closed by `-->`: {span[:40]!r}")
        elif kind == "decl":
            if not re.fullmatch(r"<!doctype\s+html\s*>", span, re.I):
                out.append(f"{where}: a declaration other than <!DOCTYPE html>: {span[:40]!r}")
        else:
            out.append(f"{where}: a {kind.replace('_', ' ')} (CDATA, a marked section or a processing "
                       f"instruction): {span[:40]!r}")
    out += [f"end of page: <{t}> is never closed" for t in reversed(stack)]
    return out


def require_subset(page: str) -> None:
    """Raise `OutsideSubset` unless the page is in the supported subset."""
    problems = subset_problems(page)
    if problems:
        raise OutsideSubset(problems)


def _marked(attrs) -> bool:
    return any(k == "class" and v and MISSING_CLASS in v.split() for k, v in attrs)


def page_tokens(page: str) -> tuple[list[Tok], list[str]]:
    """PURE. (every token of a page, in order; the elements still open at the end, outermost first).

    Each token's span runs to the next one's start, so `"".join(page[t.start:t.end])` is the page.
    ONE open-element stack: every non-void element is pushed and an end tag pops to its match, carried
    across comments, scripts and styles. On a page in the supported subset (`subset_problems`) that
    stack is the document's; outside it, this is a best effort, which is why `link_html` refuses there."""
    ev = _events(page)
    out: list[Tok] = []
    stack: list[tuple[str, bool]] = []          # (tag, whether it makes its text exempt)
    for i, (kind, start, tag_or_text, attrs, _raw) in enumerate(ev):
        end = ev[i + 1][1] if i + 1 < len(ev) else len(page)
        if kind == "data":
            out.append(Tok("data", start, end, text=tag_or_text, exempt=any(e for _, e in stack)))
            continue
        tag = tag_or_text
        in_a = any(t == "a" for t, _ in stack)
        if kind == "start":
            out.append(Tok("start", start, end, tag, attrs, in_a=in_a))
            if tag not in VOID:
                stack.append((tag, tag in NO_LINK or _marked(attrs)))
        elif kind == "end":
            out.append(Tok("end", start, end, tag))
            tags = [t for t, _ in stack]
            if tag in tags:
                del stack[len(tags) - 1 - tags[::-1].index(tag):]
        else:
            out.append(Tok(kind, start, end, tag, attrs, in_a=kind == "startend" and in_a))
    return out, [t for t, _ in stack]

def text_keys(t: Tok) -> list[re.Match]:
    """The keys a data token shows the reader, or [] for an exempt one. The ONE answer to "is this a
    key that should be a link?", for the linker and the checker alike."""
    return [] if t.kind != "data" or t.exempt else list(KEY_REF.finditer(t.text))


# One piece of raw text: a character reference (decoded on its own) or a single character.
# ⚠ A NAMED reference needs its `;` (round 2, Codex 7): with `;?` the name ran on through any letters
# after it, so `&ampbacklog` became ONE piece and every decoded character got the whole run's raw
# interval — the link swallowed the `&`. The subset refuses `&amp` with no `;` anyway (`_BARE_REF`).
_RAW_PIECE = re.compile(r"&(?:#[0-9]+;?|#[xX][0-9a-fA-F]+;?|[A-Za-z][A-Za-z0-9]*;)|[\s\S]")


def _decode_map(raw: str) -> tuple[str, list[int], list[int]]:
    """(decoded text, raw start, raw end) per decoded character."""
    text, starts, ends = [], [], []
    for m in _RAW_PIECE.finditer(raw):
        d = _html.unescape(m.group(0))
        for ch in d:
            text.append(ch)
            starts.append(m.start())
            ends.append(m.end())
    return "".join(text), starts, ends


def link_html(page: str, repo: str | None = None) -> str:
    """A BUILT page -> the same page with every key in its TEXT linked (backlog #470).

    The pass a generator runs on its whole page before writing it, so a key reaches its home page
    whichever path rendered it — `render_inline`, a bare `html.escape`, a `<pre>` of raw detail.
    What is text, and which text is exempt, is `page_tokens` / `text_keys` — the checker's answer.
    Every byte outside an inserted link is the input's own: a node is spliced, never re-serialised.
    A node whose raw text does not decode to what the parser read is left alone — the checker then
    reports its key, so the disagreement is loud.
    ⛔ A page outside the supported subset (`subset_problems`) RAISES `OutsideSubset`, never returns:
    there `html.parser` and a browser disagree about what is text, so no splice could be trusted.
    """
    require_subset(page)
    tokens, _ = page_tokens(page)
    out: list[str] = []
    pos = 0
    for t in tokens:
        keys = text_keys(t)
        if not keys:
            continue
        raw = page[t.start:t.end]
        text, starts, ends = _decode_map(raw)
        if text != t.text:
            continue
        pieces, at = [], 0
        for m in keys:
            a, b = starts[m.start()], ends[m.end() - 1]
            pieces += [raw[at:a], key_html(m.group(1), m.group(2), raw[a:b], repo)]
            at = b
        out += [page[pos:t.start], "".join(pieces), raw[at:]]
        pos = t.end
    out.append(page[pos:])
    return "".join(out)


def key_html(kind: str, key, text_html: str, repo: str | None = None) -> str:
    """A key's HTML, given its ALREADY-ESCAPED text: a link to its home page; for a backlog row that
    does not exist (`use_rows`), the text marked `MISSING_CLASS` and titled so — never a link to
    nothing; else (a PR with no repo) the text alone."""
    href = key_link(kind, key, repo)
    if href:
        return f'<a href="{escape(href)}">{text_html}</a>'
    if missing_row(kind, key):
        return f'<span class="{MISSING_CLASS}" title="no such backlog row">{text_html}</span>'
    return text_html


def origin_repo(root) -> str | None:
    """`owner/name` of the checkout's `origin` remote when it is on GitHub, else None.

    LOCAL — `git remote get-url`, no network — so a page build never waits on `gh`. A remote that
    is not GitHub, or no remote at all, is None: PR keys then stay plain text.
    """
    import subprocess
    try:
        url = subprocess.run(["git", "-C", str(root), "remote", "get-url", "origin"],
                             capture_output=True, text=True, timeout=10).stdout.strip()
    except (OSError, subprocess.SubprocessError):
        return None
    return repo_from_remote(url)


def repo_from_remote(url: str) -> str | None:
    """PURE. `owner/name` from a GitHub remote URL (https or ssh), else None."""
    m = GITHUB_REMOTE.search(url)
    return m.group(1) if m else None


def use_rows(rows) -> None:
    """Set the backlog rows that exist (an iterable of row numbers, or None). A generator's entry
    point calls it once, from the rows `gen-backlog-page.parse` reads; nothing else should."""
    global ROWS
    ROWS = None if rows is None else frozenset(int(n) for n in rows)


def render_unlinked(s: str) -> str:
    """RAW text -> inline HTML with NO links at all (no key, no bare URL, and `[x](y)` printed as
    itself): for text that is itself the body of a link, where any link would put an `<a>` in an `<a>`."""
    return scan(escape(s), False)


def use_repo(repo: str | None) -> None:
    """Set the repo every later `render_inline` links `PR #N` to. A generator's entry point calls
    it once with `origin_repo(ROOT)`; nothing else should."""
    global REPO
    REPO = repo


def trim_url_tail(url: str) -> str:
    """Strip trailing sentence punctuation from a cut URL, ENTITY-AWARE.

    One character at a time, stopping at an entity. A blunt `rstrip(".,;:)]")` severs
    `&amp;` into `&amp` and pushes a `;` the author never typed outside the link —
    measured over 66,174 inputs in `gen-dashboard`, that made the renderer WORSE than
    having no trim at all, trading a cosmetic defect for a character inserted into the
    reader's prose.
    """
    while url and url[-1] in ".,;:)]":
        if url[-1] == ";" and ENTITY_TAIL.search(url):
            break
        url = url[:-1]
    return url


def drop_cut_reference(url: str) -> str:
    """A cut URL with no half of a character reference at its end (review round 3, F1).

    `scan` reads ESCAPED text, where every `&` begins a reference that ends in `;`. `INLINE_URL`'s
    last character may not be `;`, so a URL the author closed with `"`, `'`, `>` or `&` matched up to
    the `;` of `&quot;` / `&#x27;` / `&gt;` / `&amp;` and stopped there: an href and a link text ending
    in `&quot`, which the subset refuses (`_BARE_REF`), so `link_html` raised inside every generator.
    A `&` with no `;` after it in the URL can only be such a half, so the whole reference goes back
    to the prose, and the punctuation it exposes is trimmed as any other tail is (`see "x.ee/a."`).

    Why here and not by matching URLs against the DECODED text: a decoded match would see the
    author's `"`, `'` and `>`, which `INLINE_URL` admits inside a URL today, so it would change which
    URLs exist across the corpus to fix a cut that only ever lands at the end.
    """
    while True:
        cut = trim_url_tail(re.sub(r"&[A-Za-z0-9#]*$", "", url))
        if cut == url:
            return url
        url = cut


def scan(s: str, keys: bool = True) -> str:
    """The scan itself, over ALREADY-ESCAPED text. Never call it on raw input.

    ONE left-to-right pass. A construct consumes its whole span before the next is
    considered, so a span cannot begin inside one region and end inside another — the
    property that stacked `re.sub` passes cannot have, and the whole reason this
    module exists.

    Precedence, highest first: code span → link → bold → del → em → key → bare URL. Code
    first is what makes a code span literal.

    `keys=False` is the scan of a link's OWN text, and it makes no link of any kind there: no key,
    no bare URL, no `[x](y)` (review round 3, F2 and its property). The name predates the other two.

    Unpaired delimiters print as themselves. Dropping text to make tags balance would
    trade a cosmetic defect for content loss, and content loss is the worse of the two.
    """
    out: list[str] = []
    i, n = 0, len(s)
    while i < n:
        c = s[i]

        # ── code span: literal content, nothing rewrites its insides
        if c == "`":
            close = s.find("`", i + 1)
            # `-1 > i + 1` is False, so an unclosed span needs no separate test.
            if close > i + 1:
                out.append(f"<code>{s[i + 1:close]}</code>")
                i = close + 1
                continue

        # ── link: the TEXT is rendered, the TARGET is filtered. Not inside a link's own text, where
        # `[x](y)` prints as itself (the property in `check-page-links.py`, review round 3: an
        # `<a>` in the body `render_unlinked` writes inside a generator's own `<a>`).
        if keys and c == "[":
            m = LINK_AT.match(s, i)
            if m and m.group(1) and m.group(2):
                out.append(f'<a href="{safe_href(m.group(2))}">{scan(m.group(1), False)}</a>')
                i = m.end()
                continue

        # ── bold
        if s.startswith("**", i):
            close = s.find("**", i + 2)
            body = s[i + 2:close] if close != -1 else ""
            # `body == body.strip()`: `** a **` is spacing, not emphasis. `close` is the
            # FIRST `**` after `i + 2`, so `body` can never itself contain `**`.
            if close != -1 and body and body == body.strip():
                out.append(f"<strong>{scan(body, keys)}</strong>")
                i = close + 2
                continue

        # ── strikethrough
        if s.startswith("~~", i):
            m = DEL_AT.match(s, i)
            if m and m.group(1) == m.group(1).strip():
                out.append(f"<del>{scan(m.group(1), keys)}</del>")
                i = m.end()
                continue

        # ── emphasis. The character BEFORE must not be a word character or another
        # asterisk, or `a*b*c` and the inside of `**bold**` would emphasise.
        if c == "*" and not s.startswith("**", i):
            before_ok = i == 0 or not (s[i - 1].isalnum() or s[i - 1] in "_*")
            close = _em_close(s, i) if before_ok else -1
            if close != -1:
                body = s[i + 1:close]
                if body == body.strip():
                    out.append(f"<em>{scan(body, keys)}</em>")
                    i = close + 1
                    continue

        # ── a key (`backlog #N`, `PR #N`) -> its home page, through `key_link` (backlog #470).
        # Not inside a link's own text (`keys` False there): an `<a>` inside an `<a>` is invalid.
        # A PR with no repo set stays plain text. `KEY_REF`'s leading `\b` refuses a word
        # character BEFORE (`xbacklog #4`), so no separate test is needed here.
        if keys and c in "bP":
            m = KEY_REF.match(s, i)
            if m and (key_link(m.group(1), m.group(2), REPO) or missing_row(m.group(1), m.group(2))):
                out.append(key_html(m.group(1), m.group(2), m.group(0), REPO))
                i = m.end()
                continue

        # ── bare URL, considered LAST so markup wins a tie. Not inside a link's own text either
        # (review round 3, F2): `[https://a.com/x](https://b.com)` put an `<a>` inside an `<a>`.
        m = INLINE_URL.match(s, i) if keys else None
        if m:
            url = m.group(0)
            # `[^\s<]+` will happily eat `**bold**` into the href. An author who writes
            # a delimiter hard against a URL means the markup. Re-validate after the
            # cut, because trimming can leave something that is no longer a URL at all.
            # Measured 2026-08-30 across the four corpora: of 6 URLs, 0 contain a `*` or
            # `~` of their own; all 4 that looked like it were markup abutting a URL.
            cuts = [p for p in (url.find(t) for t in URL_STOPPERS) if p != -1]
            if cuts:
                url = trim_url_tail(url[:min(cuts)])
            url = drop_cut_reference(url)
            if INLINE_URL.fullmatch(url):
                out.append(f'<a href="{url}">{url}</a>')
                i += len(url)
                continue

        out.append(c)
        i += 1
    return "".join(out)


def render_inline(s: str) -> str:
    """Escape, then scan. The entry point a generator calls on RAW author text.

    Two steps, deliberately on two lines: escaping and scanning are separate properties
    with separate guards, and a mutation anchor cannot name one of them while they
    share a line.
    """
    escaped = escape(s)
    return scan(escaped)


# ───────────────────────────────────────────────────────────────── page types
#
# The registry of page types (comprehensibility suite, spec §2 and §5; plan Task 7). Each type answers ONE
# question; the sentences are spec §2's question column, VERBATIM — that column is the canon, this is its copy
# in code. The four generated types are the `REGENERABLE` keys; `topic` and `walkthrough` are hand-written,
# and a hand-written page declares its type ONCE, in a `<meta name="page-type">` the composer only reads.

PAGE_TYPES: dict[str, str] = {
    "goal-tree": "What is happening under each goal, what waits on me, and what happened?",
    "backlog-table": "What work exists that is not done, and what state is each item in?",
    "features": "What can the system do, and what is open against each part?",
    "goals": "What is this name for, and what was decided about it?",
    "topic": "How does this one subject work?",
    "walkthrough": "What must I decide for this document to be approved?",
}
HAND_TYPES = ("topic", "walkthrough")
TYPE_META = "page-type"
WALKS_META = "walks"


# backlog #959: THE HEAD OF A PAGE, one token at a time, as the HTML Standard's tokenizer splits it (§13.2.5) — quotes
# included, so an unterminated one matches nothing. Two details of a VALUE are not the Standard's: its character
# references are decoded by the rule for text (`html.unescape`), and a name is trimmed with `str.strip`, so of a
# no-break space too. `html.parser` is not asked: it reads a `<meta>` inside a
# `<template>`, a `<noscript>` or an `<svg>`, and inside a `<textarea>`, a `<title>` or an open quote it answers
# differently by Python version. What does not match ENDS the head, so a construct missing here is a declaration NOT
# read, never one a browser does not have. That is the bound: do not add an element because a page could hold one.
_WS = r"[ \t\n\f\r]"
_ATTR = rf"""{_WS}+([^\s"'<>/=]+)(?:{_WS}*={_WS}*(?:"([^"]*)"|'([^']*)'|([^\s"'=<>`]+)))?"""
_ATTRS = "(?:" + _ATTR.replace("([^", "(?:[^") + ")*"
_HEAD_TOKEN = re.compile(
    rf"{_WS}+|<!doctype{_WS}+html{_WS}*>"
    r"|<!--(?!-?>)(?:(?!--!?>).)*-->"
    rf"|<(?P<text>title|style|script){_ATTRS}{_WS}*>(?:(?!</(?P=text)[ \t\n\f\r/>]|<!--).)*</(?P=text){_WS}*>"
    rf"|<(?P<tag>html|head|meta|link|base)(?P<attrs>{_ATTRS}){_WS}*/?>", re.I | re.A | re.S)


def _meta_contents(document: str, name: str) -> list[str]:
    """PURE. The `content` of every `<meta name=NAME>` in the document's HEAD: the run of `_HEAD_TOKEN`s it starts
    with (after a byte order mark). A declaration in a comment, in a script or inside another element, or after
    anything else, is not one. Of an attribute written twice the first counts, as in a browser."""
    found, at = [], document.startswith("\ufeff")
    while m := _HEAD_TOKEN.match(document, at):
        at = m.end()
        if (m["tag"] or "").lower() == "meta":
            a: dict[str, str] = {}
            for key, *value in re.findall(_ATTR, m["attrs"], re.A):
                a.setdefault(key.lower(), _html.unescape("".join(value)))
            if a.get("name", "").strip().lower() == name:
                found.append(a.get("content", ""))
    return found


def unread_declaration(document: str, head: str) -> str | None:
    """PURE. A declaration that `document` writes as a tag more often than `head`, the part of it that becomes a page's
    head, declares it; as "NAME meta (every value written)", or None. Asked by kind, in the order page-type, walks,
    subject, historical: of two, that order says which is named, not the place on the page. For the composer and the
    gates over committed pages, which must refuse a declaration no reader will see (backlog #959). RAISES ValueError on
    markup `_events` cannot read. BOUND: `_events` is html.parser's loose reading, so unlike the four readers this
    answer can differ by Python version: a declaration inside a `<title>` or a `<textarea>` may be refused, and on 3.12.9
    a raw `<style>` or `<script>` tag inside the title can hide a second declaration in the body (later 3.12 patches and
    3.14 refuse it)."""
    metas = [dict(reversed(attrs or ())) for _k, _at, tag, attrs, _raw in _events(document) if tag == "meta"]
    for name in (TYPE_META, WALKS_META, SUBJECT_META, HISTORICAL_META):
        written = [a.get("content") or "" for a in metas if (a.get("name") or "").strip().lower() == name]
        if len(written) > len(_meta_contents(head, name)):
            return f"{name} meta ({', '.join(map(repr, written))})"
    return None


def page_type(document: str) -> str | None:
    """The content of the one `<meta name="page-type">`, None when there is none. RAISES ValueError naming
    both on two declarations, and on a value not in HAND_TYPES (a generated type is never declared by hand)."""
    found = _meta_contents(document, TYPE_META)
    if len(found) > 1:
        raise ValueError(f"two {TYPE_META} declarations: {found[0]!r} and {found[1]!r}")
    if not found:
        return None
    value = found[0]
    if value not in HAND_TYPES:
        raise ValueError(f"{TYPE_META} {value!r} is not a hand-written page type (one of {', '.join(HAND_TYPES)})")
    return value


def walks(document: str) -> str | None:
    """The content of the one `<meta name="walks">`, None when there is none. Its OWN rules: RAISES ValueError
    on two declarations, and on a value that is not a repository-relative document path — empty, absolute,
    a `..` or `.` segment, a backslash or a NUL, or not ending `.md`. Never touches the file system."""
    found = _meta_contents(document, WALKS_META)
    if len(found) > 1:
        raise ValueError(f"two {WALKS_META} declarations: {found[0]!r} and {found[1]!r}")
    if not found:
        return None
    value = found[0]
    why = None
    if not value:
        why = "it is empty"
    elif value.startswith("/"):
        why = "it is absolute"
    elif "\\" in value or "\0" in value:
        why = "it contains a backslash or a NUL"
    elif any(seg in (".", "..") for seg in value.split("/")):
        why = "it has a . or .. segment"
    elif not value.endswith(".md"):
        why = "it does not end .md"
    if why:
        raise ValueError(f"{WALKS_META} {value!r} is not a repository-relative document path: {why}")
    return value


def walk_repo(served_root: pathlib.Path, fallback: pathlib.Path | None) -> pathlib.Path | None:
    """PURE, lexical, no resolve. The repository a `walks` path resolves against: `served_root.parent.parent`
    when the served root is a project's `docs/explainers` (the shape brief-compose's served-root rule
    recognises), else `fallback`.
    ⟳ 2026-12-09 comp-suite S3 r1 (Codex X-M4): `fallback` may be None — the server passes None, so a root
    outside any project answers "no repository" instead of the server's own checkout; compose passes its cwd."""
    if served_root.name == "explainers" and served_root.parent.name == "docs":
        return served_root.parent.parent
    return fallback


# ─────────────────────────────────────────────────────────── an explainer's subject (backlog #475)
#
# A topic page says what it is about in ONE `<meta name="subject">`, declared in its fragment beside the page type
# (spec 2026-12-02 §2-§4; plan 2026-12-12-explainer-subject-backlinks). `subject` is the one reader; `SUBJECT_HOME`
# the one table of which generated page links a subject back; `subject_pages` the one directory reader the home-page
# generators ask; `explained_html` the one drawer of the links they draw.

SUBJECT_META = "subject"
SUBJECT_FORMS = ("backlog #N", "node:<slug>", "PR #N", "concept")
# a subject kind -> the page type whose card links back. A kind absent here (`PR`, `concept`) gets no link: that
# absence is the whole of "they get none".
SUBJECT_HOME: dict[str, str] = {"backlog": "backlog-table", "node": "goals"}
_SUBJECT_NUMBERED = re.compile(r"(backlog|PR) #([1-9][0-9]*)")
EXPLAINED_CLASS = "explained"


def subject(document: str) -> tuple[str, str] | None:
    """PURE. The one `<meta name="subject">` as `(kind, key)` — `("backlog", "475")`, `("node", "<slug>")`,
    `("PR", "12")`, `("concept", "")` — or None when there is none. Read in the page's HEAD (`_meta_contents`), so
    one inside a comment, a script or a `<template>` is not a declaration. The content is trimmed of ASCII white space at both ends; the rest
    must be exactly one of `SUBJECT_FORMS` (case matters, no leading zero). RAISES ValueError on two declarations
    (naming both) and on any other content (naming the four forms; `goal:`/`feature:` say `node:<slug>`)."""
    found = _meta_contents(document, SUBJECT_META)
    if len(found) > 1:
        raise ValueError(f"two {SUBJECT_META} declarations: {found[0]!r} and {found[1]!r}")
    if not found:
        return None
    value = found[0].strip(ASCII_WHITESPACE)
    m = _SUBJECT_NUMBERED.fullmatch(value)
    if m:
        return (m[1], m[2])
    kind, sep, rest = value.partition(":")
    if sep and kind == "node" and SLUG.fullmatch(rest):
        return ("node", rest)
    if value == "concept":
        return ("concept", "")
    forms = ", ".join(f"`{f}`" for f in SUBJECT_FORMS)
    if sep and kind in ("goal", "feature"):
        raise ValueError(f"{SUBJECT_META} {value!r}: a node is declared `node:<slug>` (one of {forms})")
    raise ValueError(f"{SUBJECT_META} {value!r} is not one of {forms}")


def explained_html(pages) -> str:
    """PURE. "" for no page; else ONE `<div class="explained">` holding the label `Explained by` and one link per
    page NAME, its href from `key_link("page", name)` and its text the escaped file name. A page `key_link` will not
    link is drawn as text, never a link to nothing. No count.
    ⟳ backlog #475 S2 r4, the pre-committed retreat (architecture-review-2026-12-12-page-title.md, *Stop condition*
    (4)): no title is read. Three readers of a page's `<title>` each showed a title a browser does not (r1-r4), so
    every back-link shows its file name and no fourth reader is written."""
    if not pages:
        return ""
    drawn = []
    for name in pages:
        text = escape(name)
        href = key_link("page", name)
        drawn.append(f'<a href="{escape(href)}">{text}</a>' if href else f"<span>{text}</span>")
    return f'<div class="{EXPLAINED_CLASS}"><span>Explained by</span> ' + " · ".join(drawn) + "</div>"


def _pre_open_mode(path: pathlib.Path) -> int:
    """IO. The type check BEFORE any open (following links). A seam: case 1.18 replaces it to stage a page swapped
    for a FIFO after this check."""
    return path.stat().st_mode


def _open_page(path: pathlib.Path) -> int:
    """IO. Open for reading WITHOUT blocking (backlog #950): a FIFO swapped in after `_pre_open_mode` opens at once
    instead of waiting for a writer, and the caller's `fstat` then refuses it. A seam: case 1.17 records its calls."""
    return os.open(path, os.O_RDONLY | os.O_NONBLOCK)


# ⟳ backlog #475 S2 r1 (CX-M1): the most of one page `subject_pages` reads. The largest page it reads today is
# `dashboard.html`, 2,094,462 bytes (2026-12-12; the generated pages, up to 32 MB, are skipped by name before any
# open), so 16 MiB is about 8x that. A page past it is a note, never read whole into memory.
MAX_PAGE_BYTES = 16 << 20


def _read_bounded(fd: int, limit: int) -> bytes | None:
    """IO. All of `fd` when it holds at most `limit` bytes; else None, having read no more than `limit + 1` (so a
    huge or sparse file is never read whole)."""
    chunks: list[bytes] = []
    size = 0
    while size <= limit and (chunk := os.read(fd, min(1 << 20, limit + 1 - size))):
        chunks.append(chunk)
        size += len(chunk)
    return None if size > limit else b"".join(chunks)


def subject_pages(directory: pathlib.Path) -> tuple[dict[tuple[str, str], list[str]], list[str]]:
    """IO. Which explain pages in `directory` declare which subject: `{(kind, key): [page name, …]}` for
    the kinds in `SUBJECT_HOME` only, each list sorted by page name, and one NOTE per page that could not be read
    as declared — unreadable, not a regular file (never opened; or, swapped after the type check, opened and
    refused), larger than `MAX_PAGE_BYTES` (not read past it), not UTF-8, a refused `subject` or `page-type`, or a
    `subject` on a page that is not a `topic` (only a topic page declares one) — and one note per listed page whose
    file name `key_link` will not link (it is drawn as text). A declaration outside a page's head is not read and makes
    NO note, a second or an invalid one included: `check-page-types.py` refuses it once the page is committed.
    No title is read (`explained_html` says why). Reads every `*.html` directly in `directory` except a
    `*.fragment.html` and a GENERATED page, which is skipped BY NAME before it is opened (`<t>.html` for each
    generated type: no explainer, and several MB). A directory that does not exist is `({}, [])`."""
    if not directory.is_dir():
        return {}, []
    generated = {f"{t}.html" for t in PAGE_TYPES if t not in HAND_TYPES}
    found: dict[tuple[str, str], list[str]] = {}
    notes: list[str] = []
    for path in sorted(directory.glob("*.html")):
        name = path.name
        if name.endswith(".fragment.html") or name in generated:
            continue
        # ⟳ r2 (R2-CX-M1): `stat()` (following links) BEFORE any open. r1 skipped only a directory, so a FIFO named
        # `*.html` was opened and `read_bytes()` blocked forever. A dangling link or a stat error raises OSError and
        # becomes the "could not be read" note; a directory is skipped; any other non-regular file (FIFO, socket,
        # device) is a note naming it and is NEVER opened; only a regular file is read.
        # ⟳ backlog #950: a check-then-open leaves a window — a page swapped for a FIFO after the check blocked the
        # read. So the open itself cannot block (`O_NONBLOCK`), the OPEN DESCRIPTOR is `fstat`ed, and a non-regular
        # one is a note (its own: that file was opened); the descriptor is closed on every path.
        # ⟳ backlog #475 S2 r1 (CX-L1, CL-F1): the fstat path has its OWN note — that file WAS opened.
        not_regular = (f"{name}: is not a regular file (a FIFO, socket or device), so it is not opened and "
                       f"its subject is unknown")
        swapped = (f"{name}: was opened but is not a regular file (it changed after the type check), so it is not "
                   f"read and its subject is unknown")
        try:
            mode = _pre_open_mode(path)
            if stat.S_ISDIR(mode):
                continue
            if not stat.S_ISREG(mode):
                notes.append(not_regular)
                continue
            fd = _open_page(path)
            try:
                if not stat.S_ISREG(os.fstat(fd).st_mode):
                    notes.append(swapped)
                    continue
                data = _read_bounded(fd, MAX_PAGE_BYTES)
            finally:
                os.close(fd)
            if data is None:
                notes.append(f"{name}: is larger than {MAX_PAGE_BYTES} bytes, so it is not read and its subject "
                             f"is unknown")
                continue
            text = data.decode("utf-8")
        except OSError as exc:
            notes.append(f"{name}: could not be read ({exc}), so its subject is unknown")
            continue
        except UnicodeDecodeError:
            notes.append(f"{name}: is not UTF-8, so its subject is unknown")
            continue
        try:
            subj, typ = subject(text), page_type(text)
        except ValueError as exc:
            notes.append(f"{name}: {exc}")
            continue
        if subj is None:
            continue
        if typ != "topic":
            notes.append(f"{name}: declares a {SUBJECT_META} but is not a topic page (its page-type is "
                         f"{typ or 'undeclared'}); only a topic page declares a subject")
            continue
        if subj[0] in SUBJECT_HOME:
            found.setdefault(subj, []).append(name)
            # ⟳ backlog #475 S2 r1 (CL-F2): listed, but `explained_html` draws it as text — say so.
            if not key_link("page", name):
                notes.append(f"{name}: its file name is not one an explain-page link takes, so it is listed with "
                             f"no link")
    return {k: sorted(v) for k, v in found.items()}, notes


# ─────────────────────────────────────────────────────────── the document-Status grammar
#
# ⟳ 2026-12-09, land-1209b: MOVED here whole from `check-goal-status.py`, which imports every name back (the module
# docstring says why). It reads a document's text and judges nothing: whether a missing Status is a FAILURE is that
# guard's question.

# marker -> state. ORDER IS THE READING ORDER on the page's legend, cheapest claim first.
# ⚠ `⏸️` is the EMOJI PRESENTATION SEQUENCE (U+23F8 U+FE0F). A document written with the bare
# U+23F8 must parse too — they are indistinguishable to a reader and the variation selector is
# invisible in an editor, so refusing one would be a trap rather than a rule.
STATES = {
    "✅": "shipped",
    "🟠": "current",
    "⏸": "parked",
    "⛔": "obsolete",
}
# `needs-you` shares 🟠 with `current` because both are ALIVE; the word is what distinguishes them,
# and the word is required when the marker is 🟠.
ALIVE_WORDS = ("current", "needs-you")

# ⟳ 2026-12-09 S3 r4 (Claude CL4-L4): the value is what follows `**Status:**` ON THAT LINE. `[ \t]*`, never `\s*`:
# `\s*` crossed the newline, so a bare `**Status:**` took its value from the next non-blank line. Both readers
# (`parse_status`, `approval`) and goal-tree's NEEDS YOU read share THIS object, so they cannot disagree about which
# text is the value; a bare `**Status:**` is now an EMPTY value to all three (`(.*)`, so the line still matches).
STATUS_LINE = re.compile(r"^\*\*Status:\*\*[ \t]*(.*)$", re.M)
# comprehensibility-suite Task 4 (R1-CL-M5): what NEGATES a recording word written right before it — `not`/`never`,
# optionally `yet`. MOVED here verbatim from goal-tree (backlog #496 clause 1, `settled_in_prose`), which now reads
# THIS object. ⟳ 2026-12-09 S3 Phase 6: the walkthrough banner's `approval` no longer reads a negation at all (it
# reads one token at one position), so `negated` is goal-tree's rule alone.
NEGATED = re.compile(r"\b(?:not|never)(?:\s+yet)?\s*$", re.I)
# ⟳ 2026-12-09 S3 r2 (Claude CL2-L3): what else ends a negation, read by `negated` only — a contraction (`isn't`,
# `wasn't`) and a glued `un-`; and the punctuation a writer puts between the negation and the word, which becomes
# a space first (`not (yet) `, `NOT — `, `not: `). A hyphen INSIDE a word (`un-`, `well-known`) is kept.
NEGATED_MORE = re.compile(r"\b\w+n['’]t\s*$|\bun-$", re.I)
NEG_PUNCT = re.compile(r"[()\[\]—–:]|(?<!\w)-+(?!\w)")


def negated(prefix: str) -> bool:
    """PURE. Does `prefix` END in a negation (`NEGATED`), read through the Markdown emphasis wrapped around it?

    ⟳ 2026-12-09 S3 r1 (Claude CL-M2): `NEGATED` must end the text it searches, so `**not** APPROVED` and
    `not *APPROVED` — this repository bolds its negations routinely — were read as assertions. Every `*` / `_`
    run at a word's EDGE (`EMPHASIS`: an emphasis marker, never the `_` inside `snake_case`) becomes a space
    first. Read by goal-tree's `settled_in_prose`, which calls this rather than `NEGATED` directly (`approval`
    read it too until the S3 Phase 6 redesign made approval a positioned token).
    ⟳ 2026-12-09 S3 r2 (Claude CL2-L3): also a contraction or a glued `un-` (`NEGATED_MORE`), and a negation with
    brackets, a dash or a colon between it and the word (`NEG_PUNCT` becomes a space): `isn't `, `un-`,
    `not (yet) `, `NOT — `."""
    if NEGATED_MORE.search(EMPHASIS.sub(" ", prefix)):
        return True
    prefix = NEG_PUNCT.sub(" ", prefix)
    return NEGATED.search(EMPHASIS.sub(" ", prefix)) is not None


# A Markdown emphasis marker: a `*` / `_` run not BETWEEN two word characters.
EMPHASIS = re.compile(r"(?<![A-Za-z0-9])[*_]+|[*_]+(?![A-Za-z0-9])")
# The `Anchor:` slugs are NOT read here: `check-anchors.anchor_claims` is their one tokenizer (r1
# MINOR-4; backlog #731). This bounds STATUS only.
HEAD_LINES = 18


def _norm(marker: str) -> str:
    """PURE. A marker with its variation selector stripped, so ⏸️ and ⏸ are one marker."""
    return marker.replace("️", "")



def head_lines(text: str, n: int) -> list[str]:
    """The first `n` lines of a Markdown document, split where CommonMark ends a line: LF, CRLF or a lone CR.
    `str.splitlines()` also breaks at \\x0b \\x0c \\x1c-\\x1e \\x85 U+2028 U+2029, which a Markdown renderer
    does not, so a separator could end a Status value or begin a Status line no reader sees (S3 r6 CL6-L2).
    Shared by `status_line`, `approval` and goal-tree's needs-you re-read."""
    return re.split(r"\r\n|\r|\n", text, maxsplit=n)[:n]


def status_line(text: str) -> str:
    """PURE. The whole `**Status:**` line in the first `HEAD_LINES` lines, as it is written, or "" when there is none.
    `parse_status` takes its value from it, and `gen-goals-page.py` shows it where `parse_status` reads no state."""
    head = "\n".join(head_lines(text, HEAD_LINES))
    m = STATUS_LINE.search(head)
    return m.group(0) if m else ""


def parse_status(text: str) -> tuple[str | None, str | None]:
    """PURE. (state, None) for a well-formed declaration, else (None, why-not).

    ⛔ THIS FUNCTION IS THE GRAMMAR AND IS IMPORTED — by `explainer-serve.py` from here, by
    `check-goal-status.py` from here, and by `gen-goals-page.py` through that guard — NEVER RESTATED. A second copy of a parser is this repository's most-measured defect (17 recorded
    instances, `check-vocabulary-collisions.py`), and the page and the guard disagreeing about what
    a status IS would mean the gate passes documents the page cannot render — which is the exact
    shape of the `NO-REVIEW:` heading defect from earlier the same day, where a declaration was
    valid to a human and invisible to its parser.

    ⚠ ONLY THE FIRST `HEAD_LINES` ARE SEARCHED, for the same reason `check-anchors.py` bounds its
    own window: a status that can hide anywhere in a 900-line design document is one a reader does
    not find, and the point of this feature is a reader finding it.

    A missing line is (None, None) — ABSENT, not malformed. The caller decides whether absence is a
    failure, because that depends on whether the anchor is armed; a parser that also judged would
    be a parser whose refusal nobody can read.
    """
    m = STATUS_LINE.match(status_line(text))
    if not m:
        return None, None
    rest = m.group(1).strip()
    if not rest:
        return None, "`**Status:**` is empty — declare one of " + ", ".join(
            f"{k} {v}" for k, v in STATES.items())
    marker = _norm(rest[0])
    if marker not in STATES:
        return None, (f"`**Status:**` starts with {rest[0]!r}, which is not a status marker. "
                      f"Use one of: " + ", ".join(f"{k} {v}" for k, v in STATES.items()))
    state = STATES[marker]
    if marker == "🟠":
        # ⭐ THE WORD IS LOAD-BEARING HERE AND NOWHERE ELSE. `current` and `needs-you` share a
        # marker because both are alive; collapsing them loses the one state the page exists to
        # surface, so when the marker is ambiguous the word is required.
        words = _norm(rest[1:]).strip().lower()
        # ⛔ A WHOLE token (R1-CX-M1): no word character or hyphen may follow, or `needs-youish` reads as needs-you.
        hit = next((w for w in ALIVE_WORDS if re.match(re.escape(w) + r"(?![\w-])", words)), None)
        if hit is None:
            return None, (f"🟠 is ambiguous on its own — follow it with {' or '.join(ALIVE_WORDS)}"
                          f" ('needs-you' when a DECISION waits on the human)")
        state = hit
    return state, None


# comprehensibility-suite Task 9: the owner's approval. ⟳ 2026-12-09 S3 Phase 6 redesign: ONE strictly shaped token
# at the START of the Status value, never a sentence found in prose. Three review rounds patched a reader that had
# to decide whether free prose ASSERTS approval (negations, quotes, code spans, struck text, retraction words,
# paragraph bounds) and each patch opened the next hole; a position has no such question. ⟳ S3 r4 (Claude
# CL4-L1..L4): the token's own edges are exact too — ASCII digits, a real date and time, a stated end, a state
# word in any ASCII case (r5 X5-L1: `(?ai:` — Unicode case folding let `needſ-you` and a Kelvin-sign `parKed` in)
# (`docs/reviews/architecture-review-2026-12-09-s3-approval-reader.md`). The grammar is stated in
# full in `approval`'s docstring; `docs/process-checklists.md` (*Spec content requirements*) is the writer's rule.
_APPROVAL_HEAD = "|".join(
    re.escape(mark) + "\ufe0f?" + (f" (?ai:{'|'.join(map(re.escape, ALIVE_WORDS))}) —" if mark == "🟠"
                                    else f"(?: (?ai:{re.escape(word)}) —)?")
    for mark, word in STATES.items())
# What may follow the token: the end of the value, a space or a tab, one of `,` `;` `(` `—`, or a `.` that ends a
# sentence (the value's end, a space or a tab after it). `2026-12-03.5`, `/04`, `:00`, `-rc` and a further digit
# are therefore not a token.
_TOKEN_END = r"(?=\Z|[ \t,;(—]|\.(?:[ \t]|\Z))"
APPROVAL = re.compile(
    rf"(?:{_APPROVAL_HEAD}) "
    r"APPROVED by the owner "
    r"([0-9]{4})-([0-9]{2})-([0-9]{2})(?: ([0-9]{2}):([0-9]{2}))?"
    r"(?! \d)"   # a space and a digit (ANY script) after the date must BE the time: `… 12:345` is not a bare date
    + _TOKEN_END)


def approval(text: str) -> str | None:
    """PURE. The owner's approval date (plus ` HH:MM` when one is written), else None.

    Approval is ONE token in ONE place: the Status value BEGINS with it. The Status value is what follows
    `**Status:**`, and any spaces or tabs, ON the first line that starts with `**Status:**` in the first
    `HEAD_LINES` (`STATUS_LINE`, the same value `parse_status` reads). THE GRAMMAR, in full:

        <state> APPROVED by the owner YYYY-MM-DD[ HH:MM]<end>

        <state>  one of  ✅ | ✅ shipped — | 🟠 current — | 🟠 needs-you — | ⏸ | ⏸ parked — | ⛔ | ⛔ obsolete —
                 the marker may carry its variation selector (⏸️); the word is the marker's own in `STATES`, in
                 ANY letter case (as `parse_status` reads it), and is REQUIRED after 🟠
        date     four, two and two ASCII digits (0-9 only) that name a REAL calendar day
        time     optional; two and two ASCII digits, 00:00 to 23:59. A space and a digit (of any script) after the date
                 must be this time, complete and valid: nothing else may start with a digit there
        <end>    the end of the value; or a space or a tab; or one of , ; ( —; or a `.` followed by the end of
                 the value, a space or a tab
        every separator written as a space above is exactly ONE space (U+0020); `APPROVED by the owner` is in
        exactly that letter case

    (`✅ APPROVED by the owner 2026-11-09`, `🟠 current — APPROVED by the owner 2026-12-03 20:44 (walkthrough)`.)
    Whatever follows <end> is commentary and is NEVER read. Anything else is not approval BECAUSE IT IS NOT THE
    SHAPE — no rule here knows about negation, quotation, code spans, strikethrough or retraction words: a `not`, a
    `"`, a backtick, `~~`, emphasis, `was`, or any other text between the state and the token moves the token off
    its position; a date or time that does not exist (`2026-13-45`, `25:99`), a non-ASCII digit, and a token run
    into more text (`2026-12-03.5`, `/04`, `:00`, `12:345`) are not the token.
    RETRACTING an approval is therefore an edit of that position: the writer replaces the token
    (`🟠 current — approval WITHDRAWN by the owner 2026-12-10 (was APPROVED by the owner 2026-12-03)`).
    ⚠ BOUNDS: a retraction written AFTER an intact token (`… APPROVED by the owner 2026-12-03, since withdrawn`)
    is commentary, so the document still reads approved; the Status line is whichever line `STATUS_LINE` finds, so
    one inside a code fence or an HTML comment is read here exactly as `parse_status` reads it; and `parse_status`
    is LOOSER about the state than this grammar (it accepts `🟠current` with no space and any text after a
    non-🟠 marker), so a Status it accepts can still read not-approved here, never the reverse for 🟠."""
    m = STATUS_LINE.search("\n".join(head_lines(text, HEAD_LINES)))
    a = APPROVAL.match(m.group(1)) if m else None
    if not a:
        return None
    year, month, day, hour, minute = a.groups()
    try:
        datetime.date(int(year), int(month), int(day))
    except ValueError:
        return None   # `2026-13-45`, `2026-02-30`, year 0000: the shape of a date, and not one
    if hour is not None and not (int(hour) <= 23 and int(minute) <= 59):
        return None   # `25:99`: a written time that is not a time is not dropped, it voids the token
    return f"{year}-{month}-{day}" + (f" {hour}:{minute}" if hour is not None else "")


# ─────────────────────────────────────────────────────────── a historical page (backlog #814 part 2)
#
# A page that records how things stood when it was written — an old status brief, an archive — says so in ONE
# `<meta name="historical" content="<why>">`, and shows it as a banner at the top of its body, so a reader who lands
# on it (often through a link from a live page) cannot take it for a current answer. `historical` is the one reader;
# `historical_banner_html` the one drawer; `with_historical_banner` the one place the banner is put — brief-compose
# calls it on what it composes, and `check-explainer-inventory.py --stamp` on a page no composer builds.
# `has_historical_banner` is what the inventory check asks of a page that declares the mark.

HISTORICAL_META = "historical"
HISTORICAL_CLASS = "historical-banner"
# The banner's own colours, never the page's palette: legacy pages each declare different variables, and a
# variable a page does not declare would leave the banner unstyled (or unreadable) there. Dark text on a light amber
# box reads in either colour scheme, because the box brings its own background.
_HISTORICAL_STYLE = ("margin:0 0 1.2rem;padding:.7rem 1rem;border:2px solid #8f6410;border-radius:.4rem;"
                     "background:#fbf3dc;color:#3a2c05;font:500 15px/1.5 -apple-system,BlinkMacSystemFont,"
                     "'Segoe UI',Roboto,sans-serif")


def historical(document: str) -> str | None:
    """PURE. The content of the one `<meta name="historical">`, trimmed of ASCII white space — the reason the page
    is history — or None when there is none. Read in the page's HEAD (`_meta_contents`), so one in a comment or a
    script is not a declaration. RAISES ValueError on two declarations (naming both) and on an empty or blank one."""
    found = _meta_contents(document, HISTORICAL_META)
    if len(found) > 1:
        raise ValueError(f"two {HISTORICAL_META} declarations: {found[0]!r} and {found[1]!r}")
    if not found:
        return None
    value = found[0].strip(ASCII_WHITESPACE)
    if not value:
        raise ValueError(f"the {HISTORICAL_META} declaration is empty: its content says why the page is history "
                         "(e.g. `a status brief of 2026-08-17`)")
    return value


def historical_banner_html(reason: str) -> str:
    """PURE. ONE `<div class="historical-banner" role="note">`: HISTORICAL, the reason, and a link to where things
    stand now. The reason is escaped; the colours are the banner's own (`_HISTORICAL_STYLE`)."""
    return (f'<div class="{HISTORICAL_CLASS}" role="note" style="{_HISTORICAL_STYLE}"><strong>HISTORICAL</strong> — '
            f"{escape(reason)}. A record of its time, not a current answer. Where things stand now: "
            '<a href="/goal-tree" style="color:#5a3d00">/goal-tree</a></div>')


def has_historical_banner(document: str) -> bool:
    """PURE. Whether an element whose class list holds `HISTORICAL_CLASS` is a TAG of the document (html.parser's
    reading): the class named in a comment, a script or as text is not a banner."""
    return any(kind in ("start", "startend") and HISTORICAL_CLASS in (dict(attrs).get("class") or "").split()
               for kind, _at, _tag, attrs, _raw in _events(document))


def with_historical_banner(document: str) -> str:
    """PURE. `document` unchanged when it declares no `historical` mark, or already carries the banner (so drawing
    twice is drawing once); else the banner for ITS reason inserted where a reader sees the body begin: right after
    the `<body>` start TAG when the document has one, else right after its FIRST `</style>` (where brief-compose
    splits a fragment's head from its body, and where a page that never wrote `<body>` starts one). Nothing else in
    the document changes. RAISES ValueError when it declares the mark and has neither (and as `historical` does)."""
    reason = historical(document)
    if reason is None or has_historical_banner(document):
        return document
    at = None
    for kind, pos, tag, _attrs, raw in _events(document):
        if kind in ("start", "startend") and tag == "body":
            at = pos + len(raw)
            break
    if at is None:
        for kind, pos, tag, _attrs, _raw in _events(document):
            if kind == "end" and tag == "style":
                at = document.index(">", pos) + 1
                break
    if at is None:
        raise ValueError(f"the document declares {HISTORICAL_META} but has neither a <body> nor a </style>, so no "
                         "place is the top of its body")
    return document[:at] + historical_banner_html(reason) + document[at:]


# ───────────────────────────────────────────────────────────────── self-test

def _self_test() -> int:
    """The suite, inside `fixture_git.isolated()`: every `--self-test` runs isolated (backlog #382)."""
    import fixture_git
    with fixture_git.isolated():
        return _self_test_body()


def _self_test_body() -> int:
    failures: list[str] = []
    passed = 0

    def case(label: str, got, want) -> None:
        """⚠ THE FAILURE LINE'S SHAPE IS A CONTRACT, not formatting.

        `check-plan-code.py:495` finds which case a mutation reddened by reading lines
        that START WITH `[FAIL] ` and splitting on the LAST `": got "`. A prettier
        multi-line format was here first and cost a full mutation run to diagnose: every
        one of the 12 mutations reported `expect matched 0 red case(s)`, which reads as
        "the guard did not fire" and is indistinguishable from a real coverage hole. The
        mutations were fine; nothing could see them land.
        """
        nonlocal passed
        if got == want:
            passed += 1
            print(f"  ok     {label}")
        else:
            failures.append(f"  [FAIL] {label}: got {got!r} want {want!r}")

    r = render_inline

    # ── escaping
    case("escape: angle brackets", r("<script>"), "&lt;script&gt;")
    case("escape: ampersand", r("a & b"), "a &amp; b")
    case("escape: double quote", r('say "hi"'), "say &quot;hi&quot;")
    case("escape: APOSTROPHE — gen-goals-page.esc() did not",
         r("it's"), "it&#x27;s")
    case("escape: full injection attempt", r('<img src=x onerror="alert(1)">'),
         "&lt;img src=x onerror=&quot;alert(1)&quot;&gt;")

    # ── bold
    case("bold", r("**x**"), "<strong>x</strong>")
    case("bold: spaced delimiters are spacing, not emphasis", r("** a **"), "** a **")
    case("bold: empty body", r("****"), "****")
    case("bold: six asterisks drop no text", r("******"), "******")
    case("bold: unclosed prints itself", r("**dangling"), "**dangling")
    case("bold: body may contain a lone asterisk", r("**a*b**"),
         "<strong>a*b</strong>")
    case("bold: two runs do not merge", r("**a** and **b**"),
         "<strong>a</strong> and <strong>b</strong>")

    # ── code spans — the property the whole algorithm exists for
    case("code", r("`x`"), "<code>x</code>")
    case("code: content is LITERAL, bold does not reach inside",
         r("`**not bold**`"), "<code>**not bold**</code>")
    case("code: a glob survives — the live backlog-page defect",
         r("`select count(*) filter (where a <> b)`"),
         "<code>select count(*) filter (where a &lt;&gt; b)</code>")
    case("code: a path glob survives", r("`supabase/migrations/*persist_summary*`"),
         "<code>supabase/migrations/*persist_summary*</code>")
    case("code: em does not reach inside", r("`a*b*c`"), "<code>a*b*c</code>")
    case("code: del does not reach inside", r("`a~~b~~c`"), "<code>a~~b~~c</code>")
    case("code: a link does not reach inside", r("`[t](/x)`"), "<code>[t](/x)</code>")
    case("code: a URL inside is not autolinked", r("`https://x.ee/a`"),
         "<code>https://x.ee/a</code>")
    case("code: unclosed backtick prints itself", r("a ` b"), "a ` b")
    case("code: empty span prints itself", r("``"), "``")

    # ── the crossing case, four rounds of PR #178 in one assertion
    case("crossing: bold opened first wins its whole span",
         r("**bold `code** tail`"), "<strong>bold `code</strong> tail`")

    # ── emphasis
    case("em", r("*x*"), "<em>x</em>")
    case("em: mid-word asterisks do not emphasise", r("a*b*c"), "a*b*c")
    case("em: spaced is not emphasis", r("* a *"), "* a *")
    case("em: unclosed prints itself", r("*dangling"), "*dangling")
    case("em: inside bold", r("**a *b* c**"),
         "<strong>a <em>b</em> c</strong>")
    # ⚠ THE FOUR BELOW COVER `_em_close`, WHICH SHIPPED UNTESTED IN ITS FIRST DRAFT.
    # Found by diffing against gen-backlog-page over the 213 strings that page actually
    # renders: row #23's `*(i) "Unaffordable by construction" is **false**.*` stopped
    # rendering. `gen-backlog` gets this free by running bold BEFORE em; a single scan
    # has to step over the `**` pair itself.
    case("em: CONTAINING bold — the row #23 regression",
         r("*(i) x is **false**.*"), "<em>(i) x is <strong>false</strong>.</em>")
    case("em: containing bold, mid-sentence", r("*a **b** c*"),
         "<em>a <strong>b</strong> c</em>")
    case("em: an UNBALANCED `**` inside ends the search, staying literal",
         r("*a**b*"), "*a**b*")
    case("em: a closer followed by a word character is not a closer",
         r("*x*y"), "*x*y")
    case("em: does not span a newline", r("*a\nb*"), "*a\nb*")

    # ── strikethrough
    case("del", r("~~gone~~"), "<del>gone</del>")
    case("del: unclosed prints itself", r("~~dangling"), "~~dangling")
    case("del: spaced is not strikethrough", r("~~ a ~~"), "~~ a ~~")

    # ── links
    case("link", r("[t](/x)"), '<a href="/x">t</a>')
    case("link: text is rendered", r("[**t**](/x)"),
         '<a href="/x"><strong>t</strong></a>')
    case("link: absolute", r("[t](https://x.ee/a)"),
         '<a href="https://x.ee/a">t</a>')
    case("link: javascript: is neutralised", r("[t](javascript:alert(1))"),
         '<a href="#">t</a>)')
    case("link: data: is neutralised", r("[t](data:text/html,x)"),
         '<a href="#">t</a>')
    case("link: JaVaScRiPt: is neutralised", r("[t](JaVaScRiPt:alert)"),
         '<a href="#">t</a>')
    case("link: empty text is not a link", r("[](/x)"), "[](/x)")
    case("link: empty target is not a link", r("[t]()"), "[t]()")
    case("link: a bare bracket prints itself", r("[t] and more"), "[t] and more")
    case("link: quote in target cannot break the attribute",
         r('[t](/a"onmouseover=x)'), '<a href="/a&quot;onmouseover=x">t</a>')

    # ── bare URLs
    case("url: autolinked", r("see https://x.ee/a for more"),
         'see <a href="https://x.ee/a">https://x.ee/a</a> for more')
    case("url: trailing full stop stays outside", r("see https://x.ee/a."),
         'see <a href="https://x.ee/a">https://x.ee/a</a>.')
    case("url: abutting bold is markup, not URL", r("https://x.ee/z**bold**"),
         '<a href="https://x.ee/z">https://x.ee/z</a><strong>bold</strong>')
    case("url: abutting code is markup, not URL", r("https://x.ee/z`c`"),
         '<a href="https://x.ee/z">https://x.ee/z</a><code>c</code>')
    case("url: abutting del is markup, not URL", r("https://x.ee/z~~d~~"),
         '<a href="https://x.ee/z">https://x.ee/z</a><del>d</del>')
    # ⚠ VERIFIED against `gen-dashboard._inline` 2026-08-30, because my first expectation
    # here was wrong and asserting it would have shipped a behaviour change disguised as
    # a refactor. Two rules interact: `trim_url_tail` PRESERVES the `&amp;` rather than
    # severing it, and `INLINE_URL.fullmatch` then REFUSES the result, because the
    # pattern's final class excludes `;`. Net effect — no link, but no mangled entity
    # either, which is the safe half of the trade. Byte-identical to the renderer this
    # replaces; the case exists to pin that, not to endorse it as ideal.
    case("url: an entity survives intact, and the URL is then not linked",
         r("https://x.ee/?a=1&**bold**"),
         "https://x.ee/?a=1&amp;<strong>bold</strong>")
    case("url: bare scheme after a cut is not a link", r("https://**b**"),
         "https://<strong>b</strong>")

    # ── safe_href directly
    case("safe_href: https", safe_href("https://x.ee"), "https://x.ee")
    case("safe_href: http", safe_href("http://x.ee"), "http://x.ee")
    case("safe_href: mailto", safe_href("mailto:a@b.c"), "mailto:a@b.c")
    case("safe_href: root-relative", safe_href("/a/b"), "/a/b")
    case("safe_href: anchor", safe_href("#s"), "#s")
    case("safe_href: query", safe_href("?q=1"), "?q=1")
    case("safe_href: dot-relative", safe_href("./a"), "./a")
    case("safe_href: bare relative", safe_href("a/b.html"), "a/b.html")
    case("safe_href: javascript", safe_href("javascript:alert(1)"), "#")
    case("safe_href: data", safe_href("data:text/html,x"), "#")
    case("safe_href: vbscript", safe_href("vbscript:x"), "#")
    case("safe_href: leading space cannot smuggle a scheme",
         safe_href("  javascript:x"), "#")
    case("safe_href: embedded tab cannot smuggle a scheme",
         safe_href("java\tscript:x"), "#")

    # ── trim_url_tail
    case("trim: sentence punctuation", trim_url_tail("https://x.ee/a."),
         "https://x.ee/a")
    case("trim: stops at a hex entity", trim_url_tail("https://x.ee/a&#x27;"),
         "https://x.ee/a&#x27;")
    case("trim: stops at a decimal entity", trim_url_tail("https://x.ee/a&#39;"),
         "https://x.ee/a&#39;")
    case("trim: stops at a named entity", trim_url_tail("https://x.ee/?a=1&amp;"),
         "https://x.ee/?a=1&amp;")
    case("trim: nothing to trim", trim_url_tail("https://x.ee/a"),
         "https://x.ee/a")


    # ── keys -> their one home page (backlog #470). Every kind, and every refusal.
    case("key_link: backlog", key_link("backlog", 5), "/backlog-table#i5")
    case("key_link: PR with a repo", key_link("PR", 20, "o/r"), "https://github.com/o/r/pull/20")
    case("key_link: a PR with NO repo is no link, never a guessed URL", key_link("PR", 20, None), None)
    case("key_link: thread", key_link("thread", "pr-20"), "/goal-tree#t-pr-20")
    case("thread_id: the id is the key, prefixed", thread_id("pr-3"), "t-pr-3")
    case("key_link: the thread link and the tree's emitted id agree",
         key_link("thread", "backlog-7").split("#", 1)[1], thread_id("backlog-7"))
    # A page that is not there gets no link, for the length of the block only.
    def _in(names, *keys) -> list:
        with only_pages(names):
            return [key_link(kind, key, view=view) for kind, key, view in keys]
    case("explain wave 3 cut M: key_link gives a backlog row its link, and None inside only_pages without the backlog page",
         [_in(None, ("backlog", 5, None), ("backlog", 12, None)), _in({"features"}, ("backlog", 5, None)),
          _in(["backlog-table"], ("backlog", 12, None)), key_link("backlog", 7)],
         [["/backlog-table#i5", "/backlog-table#i12"], [None], ["/backlog-table#i12"], "/backlog-table#i7"])
    _five = (("node", "dev-speed", "goals"), ("node", "dev-speed", "features"), ("node", "x", "goal-tree"),
             ("thread", "pr-20", None), ("page", "2026-01-01-topic-a.html", None))
    case("explain wave 3 cut M: key_link gives a node on each view, a thread and an explain page their links, and None "
         "inside only_pages for each whose page is not named",
         [_in(None, *_five), _in({"features"}, *_five), _in({"goal-tree", "2026-01-01-topic-a.html"}, *_five)],
         [["/goals#goal-dev-speed", "/features#goal-dev-speed", "/goal-tree#goal-x", "/goal-tree#t-pr-20",
           "/2026-01-01-topic-a.html"], [None, "/features#goal-dev-speed", None, None, None],
          [None, None, "/goal-tree#goal-x", "/goal-tree#t-pr-20", "/2026-01-01-topic-a.html"]])
    def _after(leave) -> list:
        with only_pages({"goals"}):
            try:
                with only_pages(set()):
                    within = page_absent("goals"), page_absent("goal-tree")
                    leave()
            except KeyError:
                pass
            return [within, (page_absent("goals"), page_absent("goal-tree"))]
    case("explain wave 3 cut M: leaving an only_pages block, by its end or by an exception, puts back what held before it",
         [_after(dict), _after(lambda: {}["x"]), page_absent("goal-tree")], [[(True, True), (False, True)]] * 2 + [False])
    def _inside(there, missing) -> tuple:
        global ROWS
        saved, ROWS = ROWS, frozenset([there])
        try:
            with only_pages(set()):
                try:
                    said = str(key_link("node", "x", view="nope"))
                except ValueError:
                    said = "raised"
                return (said, key_html("PR", 20, "PR 20", "o/r"), key_html("backlog", there, f"row {there}"),
                        key_html("backlog", missing, f"row {missing}"))
        finally:
            ROWS = saved
    case("explain wave 3 cut M: inside only_pages an unknown view still raises, a PR keeps its GitHub link, and a row whose "
         "page is absent is plain text, while a row that does not exist keeps its mark",
         _inside(5, 99), ("raised", '<a href="https://github.com/o/r/pull/20">PR 20</a>', "row 5",
                          f'<span class="{MISSING_CLASS}" title="no such backlog row">row 99</span>'))
    case("key_link: a non-numeric backlog key is no link", key_link("backlog", "5a"), None)
    case("key_link: a non-numeric PR key is no link", key_link("PR", "x", "o/r"), None)
    case("key_link: a thread key of another kind is no link", key_link("thread", "issue-3"), None)
    try:
        key_link("issue", 3)
        case("key_link: an unknown kind RAISES", "returned", "raised")
    except ValueError:
        case("key_link: an unknown kind RAISES", "raised", "raised")

    # ── ONE node kind with a view (goal node tree, spec §3.5). Two slugs, so a constant cannot pass.
    # ⟳ goal node tree Task 21 (G8): the `goal` and `feature` kinds are gone — every node link is
    # `key_link("node", …, view=…)`. Named through variables, so this case's call is not a live caller.
    _old_kinds = ("goal", "feature")

    def _kind_raises(kind) -> str:
        try:
            key_link(kind, "status-visibility")
        except ValueError as exc:
            return "raised" if "unknown key kind" in str(exc) else f"raised {exc}"
        return "returned"
    case("key_link: goal and feature are gone",
         [_kind_raises(k) for k in _old_kinds] + [key_link("node", "status-visibility", view="goals")],
         ["raised", "raised", "/goals#goal-status-visibility"])
    case("key_link: a node on each view",
         [key_link("node", s, view=v) for s in ("dev-speed", "x") for v in ("goals", "features", "goal-tree")],
         ["/goals#goal-dev-speed", "/features#goal-dev-speed", "/goal-tree#goal-dev-speed",
          "/goals#goal-x", "/features#goal-x", "/goal-tree#goal-x"])

    def _raises(fn) -> str:
        try:
            fn()
        except ValueError:
            return "raised"
        return "returned"
    case("key_link: an unknown view raises",
         [_raises(lambda: key_link("node", "dev-speed", view="backlog-table")),
          _raises(lambda: key_link("node", "dev-speed", view="goals"))], ["raised", "returned"])
    case("key_link: a node needs a view",
         [_raises(lambda: key_link("node", "dev-speed")),
          _raises(lambda: key_link("node", "dev-speed", view="features"))], ["raised", "returned"])
    case("key_link: a non-slug yields no link",
         [key_link("node", k, view="goals") for k in ("Dev Speed", 'a"b', "dev-speed")],
         [None, None, "/goals#goal-dev-speed"])
    case("second_ids: bare, f- and former slugs",
         [second_ids("features", "dev-speed", ("dev-speed-first", "harness-speed")),
          second_ids("features", "x", ("old-x", "old-x", "older-x")),
          second_ids("goals", "x", ("old-x",)), second_ids("goal-tree", "x", ("old-x",))],
         [["dev-speed", "f-dev-speed", "goal-dev-speed-first", "goal-harness-speed"],
          ["x", "f-x", "goal-old-x", "goal-older-x"], ["g-x", "goal-old-x"], ["goal-old-x"]])
    case("second_ids: no bare id on a chrome collision",
         [second_ids("features", "chrome-theme", ("was-theme",)),
          second_ids("features", "chrome-themes", ("was-theme",))],
         [["f-chrome-theme", "goal-was-theme"], ["chrome-themes", "f-chrome-themes", "goal-was-theme"]])
    # ⟳ dashboard-retire S3: the dashboard page retired, so its kind is unknown — an href to it is refused.
    # The kind is named through a variable: a literal `key_link("dashboard", …)` is exactly what K8
    # (`check-retired-references.py`) refuses, and this case is the one place that call is MEANT to fail.
    _retired_kind = "dashboard"
    try:
        key_link(_retired_kind, "2026-10-01-1")
        case("key_link: the retired dashboard kind RAISES, it builds no link to a page that is gone",
             "returned", "raised")
    except ValueError:
        case("key_link: the retired dashboard kind RAISES, it builds no link to a page that is gone",
             "raised", "raised")

    case("key_segments: both kinds, with a repo",
         key_segments("PR #20 and backlog #10", "o/r"),
         [("PR #20", "https://github.com/o/r/pull/20"), (" and ", None),
          ("backlog #10", "/backlog-table#i10")])
    case("key_segments: with no repo read, a PR ref is plain text, never a guessed URL",
         [h for _, h in key_segments("PR #20", None)], [None])
    case("key_segments: a bare #N and a lowercase pr #N are not keys",
         key_segments("see #5 and pr #6", "o/r"), [("see #5 and pr #6", None)])
    case("link_keys: escapes the text around and inside a key",
         link_keys("a<b backlog #3 & PR #4", "o/r"),
         'a&lt;b <a href="/backlog-table#i3">backlog #3</a> &amp; '
         '<a href="https://github.com/o/r/pull/4">PR #4</a>')

    case("link_keys: with NO repo, a PR key is escaped plain text", link_keys("PR #4 <", None), "PR #4 &lt;")
    case("scan: with keys switched OFF, a key stays plain text", scan("backlog #1", False), "backlog #1")
    _saved = REPO
    try:
        use_repo(None)
        case("scan: a backlog key in prose is a link", r("see backlog #12 now"),
             'see <a href="/backlog-table#i12">backlog #12</a> now')
        case("scan: with no repo, a PR key in prose stays plain text", r("in PR #9"), "in PR #9")
        use_repo("o/r")
        case("scan: with a repo, a PR key in prose is a link", r("in PR #9."),
             'in <a href="https://github.com/o/r/pull/9">PR #9</a>.')
        case("scan: a key inside a code span stays plain", r("`backlog #12`"), "<code>backlog #12</code>")
        case("scan: a key inside a link's text is not nested into a second link",
             r("[backlog #12](/x)"), '<a href="/x">backlog #12</a>')
        case("scan: a key inside bold is still a link", r("**backlog #12**"),
             '<strong><a href="/backlog-table#i12">backlog #12</a></strong>')
        case("scan: a key inside emphasis is still a link", r("*PR #3*"),
             '<em><a href="https://github.com/o/r/pull/3">PR #3</a></em>')
        case("scan: a key inside strikethrough is still a link", r("~~backlog #4~~"),
             '<del><a href="/backlog-table#i4">backlog #4</a></del>')
        case("scan: a word character before is not a key", r("xbacklog #4"), "xbacklog #4")
        case("scan: a bare #N is not a key", r("see #4"), "see #4")
    finally:
        use_repo(_saved)

    # ── link_html: the whole-page pass
    def L(pg):
        """`link_html`, with a refusal as a VALUE — a wrongly refused page is then a red case, not a crash."""
        try:
            return link_html(pg, "o/r")
        except OutsideSubset as exc:
            return f"REFUSED: {exc}"
    case("link_html: a key in plain page text is linked",
         L("<p>see backlog #5.</p>"), '<p>see <a href="/backlog-table#i5">backlog #5</a>.</p>')
    case("link_html: a PR key is linked when there is a repo",
         L("<li>PR #9</li>"), '<li><a href="https://github.com/o/r/pull/9">PR #9</a></li>')
    case("link_html: with NO repo a PR key stays plain", link_html("<li>PR #9</li>", None), "<li>PR #9</li>")
    case("link_html: a key already inside an <a> is not linked again",
         L('<a href="/x">backlog #5</a>'), '<a href="/x">backlog #5</a>')
    case("link_html: a key inside <code> stays literal", L("<code>backlog #5</code>"), "<code>backlog #5</code>")
    case("link_html: the depth closes — text AFTER an </a> is linked again",
         L('<a href="/x">y</a> backlog #5'), '<a href="/x">y</a> <a href="/backlog-table#i5">backlog #5</a>')
    case("link_html: a key in a <pre> of raw detail is linked",
         L("<pre>Branch x, backlog #7.</pre>"), '<pre>Branch x, <a href="/backlog-table#i7">backlog #7</a>.</pre>')
    case("link_html: an attribute value is not text", L('<span title="PR #3">x</span>'),
         '<span title="PR #3">x</span>')
    case("link_html: a script is verbatim, even with a `<` in it",
         L("<script>if (a<b) s = 'PR #3';</script>"), "<script>if (a<b) s = 'PR #3';</script>")
    case("link_html: a style and a comment are verbatim",
         L("<style>/* backlog #1 */</style><!-- PR #2 -->"), "<style>/* backlog #1 */</style><!-- PR #2 -->")
    case("link_html: a textarea is verbatim", L("<textarea>backlog #1</textarea>"), "<textarea>backlog #1</textarea>")
    case("link_html: text between two verbatim blocks is still linked",
         L("<style>x</style>backlog #4<script>y</script>"),
         '<style>x</style><a href="/backlog-table#i4">backlog #4</a><script>y</script>')

    # ── round 1's concrete inputs (Codex 2, 3, 6; Claude F5): the tokenizer, not a regex, reads them
    case("link_html: a quoted `>` in an attribute is not a tag's end, and the attribute is untouched",
         L('<p title="x > backlog #7">ok</p>'), '<p title="x > backlog #7">ok</p>')
    case("link_html: a comment inside an <a> keeps the <a> open — no <a> in an <a>",
         L('<a href="/x">before<!-- c -->backlog #7</a>'), '<a href="/x">before<!-- c -->backlog #7</a>')
    case("link_html: a comment inside <code> keeps it literal",
         L("<code>a<!-- c -->backlog #7</code>"), "<code>a<!-- c -->backlog #7</code>")
    case("link_html: a <style> inside an <a> keeps the <a> open",
         L('<a href="/x"><style>p{}</style>backlog #7</a>'), '<a href="/x"><style>p{}</style>backlog #7</a>')
    case("link_html: an encoded `&#35;` is a key, linked with its raw spelling kept",
         L("<p>backlog &#35;7</p>"), '<p><a href="/backlog-table#i7">backlog &#35;7</a></p>')
    case("link_html: a key split across two elements is ONE key in neither node, so not linked",
         L("<p>backlog <b>#7</b></p>"), "<p>backlog <b>#7</b></p>")
    case("link_html: text inside a <button> is not linked (an <a> there is invalid)",
         L("<button>backlog #7</button>"), "<button>backlog #7</button>")
    case("link_html: text inside an <svg> is not linked", L("<svg><text>PR #3</text></svg>"),
         "<svg><text>PR #3</text></svg>")
    case("link_html: an exempt element closes — text after it is linked again",
         L("<code>x</code> backlog #2"), '<code>x</code> <a href="/backlog-table#i2">backlog #2</a>')
    case("link_html: two keys in one node, and the text around them, kept byte for byte",
         L("<li>a &amp; backlog #1, then PR #2!</li>"),
         '<li>a &amp; <a href="/backlog-table#i1">backlog #1</a>, then '
         '<a href="https://github.com/o/r/pull/2">PR #2</a>!</li>')
    _pg = '<!doctype html><p class="a">x &amp; y</p>\n<!-- c --><script>if(a<b){}</script>'
    case("link_html: a page with no key is returned unchanged, byte for byte", L(_pg), _pg)
    case("page_tokens: the tokens partition the page exactly",
         "".join(_pg[t.start:t.end] for t in page_tokens(_pg)[0]), _pg)
    case("page_tokens: a start tag opened inside an <a> is marked",
         [t.in_a for t in page_tokens('<a href="/x"><a href="/y">z</a></a>')[0] if t.kind == "start"],
         [False, True])
    case("page_tokens: an unclosed <a> is reported open at the end, with what holds it",
         page_tokens('<p><a href="/x">y')[1], ["p", "a"])

    # ── round 2 (Codex 2-8): the SUPPORTED SUBSET. Each input is the review's own, verbatim; outside
    # the subset `link_html` RAISES and `subset_problems` names the construct — never a splice.
    def refused(pg):
        try:
            link_html(pg, "o/r")
            return "returned"
        except OutsideSubset as exc:
            return "refused" if exc.problems else "refused, naming nothing"
        except Exception as exc:                 # old 3.12's AssertionError on `<![foo]>`, let through
            return type(exc).__name__

    case("subset: Codex r2 2 — elements inside a <textarea> are refused",
         refused('<a href="#fake">go</a><textarea><b id="fake">text</b></textarea>'), "refused")
    case("subset: Codex r2 3 — a self-closed <script/> is refused",
         refused("<script/>broken (</script>"), "refused")
    case("subset: Codex r2 3 — an unterminated <script> is refused", refused("<script>broken ("), "refused")
    case("subset: Codex r2 4 — a self-closed <a/> is refused",
         refused('<a href="/x"><a/>backlog #7</a>'), "refused")
    case("subset: Codex r2 5a — a <div> that would close a marked <p> is refused",
         refused('<p class="key-missing">x<div>backlog #7</div>'), "refused")
    case("subset: Codex r2 6 — an unterminated comment is refused", refused("<!--backlog #7"), "refused")
    case("subset: Codex r2 6 — an unterminated CDATA section is refused", refused("<![CDATA[backlog #7"), "refused")
    case("subset: Codex r2 6 — <plaintext> is refused", refused("<plaintext>backlog #7"), "refused")
    case("subset: Codex r2 7 — `&amp` with no `;` before letters is refused", refused("&ampbacklog #7"), "refused")
    case("subset: Codex r2 8 — `</>` is refused", refused("</>backlog #7"), "refused")
    case("subset: Codex r2 8 — `<![foo]>` is refused, never raised as the parser's AssertionError",
         refused("<![foo]>"), "refused")
    _inner = '<span class="key-missing"><span>x</span>backlog #7</span>'
    case("page_tokens: Codex r2 5b — an UNMARKED inner element's close does not pop the marked outer one",
         (subset_problems(_inner), L(_inner)), ([], _inner))
    case("_decode_map: Codex r2 7 — a named reference with no `;` is not one piece",
         _decode_map("&ampb")[1], [0, 1, 2, 3, 4])
    case("_decode_map: `&amp;` and a numeric reference each map to their own raw interval",
         _decode_map("a&amp;b&#35;c"), ("a&b#c", [0, 1, 6, 7, 12], [1, 6, 7, 12, 13]))
    # one case per rule, each on an input only that rule refuses
    _sub = lambda pg, what: [p for p in subset_problems(pg) if what in p]
    case("subset: a page of our own shape is inside it",
         subset_problems('<!DOCTYPE html>\n<p class="a">x &amp; y<br><img src="i"/></p><!-- c -->'
                         '<svg><path d="z"/></svg><script>if(a<b){}</script>'
                         '<table><tbody><tr><td>1</td></tr></tbody></table><ul><li>a</li><li>b</li></ul>'), [])
    case("subset: a non-void element that self-closes", _sub("<p><span/></p>", "self-closes"),
         ["line 1: <span/> self-closes, which only a void element may"])
    case("subset: an end tag out of order", len(_sub("<b><i>x</b></i>", "in order")), 2)
    case("subset: an element never closed", _sub("<p>x", "never closed"), ["end of page: <p> is never closed"])
    case("subset: an end tag on a void element", len(_sub("<p>a</br></p>", "void element")), 1)
    case("subset: a literal `<` in text", len(_sub("<p>a < b</p>", "literal `<`")), 1)
    case("subset: a declaration other than the HTML doctype", len(_sub("<!DOCTYPE foo>", "declaration")), 1)
    case("subset: a processing instruction", len(_sub("<?xml x?>", "processing")), 1)
    case("subset: a comment not closed by -->, read as a comment", len(_sub("<!-- x -- >", "comment not")), 1)
    case("subset: a comment a browser ends at `--!>`, which 3.12 reads on through", refused("<!--a--!>b-->"), "refused")
    case("subset: an unsupported element", len(_sub("<noscript>x</noscript>", "not a supported")), 1)
    case("subset: a start tag inside <style>, <title> or <textarea>",
         len(_sub("<title><b>x</b></title>", "inside <title>") or _sub("<title><b>x</b></title>", "literal `<`")), 1)
    case("subset: text a browser moves out of a table", len(_sub("<table>x</table>", "out of the table")), 1)
    case("subset: an element a browser moves out of a table",
         len(_sub("<table><div></div></table>", "out of the table")), 1)
    case("subset: an element a browser drops from a <select>",
         len(_sub("<select><b>x</b></select>", "drops")), 1)
    case("subset: an implied </p>", _sub("<p>x<div>y</div></p>", "implied")[:1],
         ["line 1: <div> would close the open <p> (an implied end tag)"])
    case("subset: an implied </li>", len(_sub("<ul><li>a<li>b</li></li></ul>", "open <li>")), 1)
    case("subset: an <li> in a NESTED list closes nothing", subset_problems("<ul><li><ol><li>a</li></ol></li></ul>"), [])
    case("subset: an implied </dd>", len(_sub("<dl><dd>a<dt>b</dt></dd></dl>", "open <dd>")), 1)
    case("subset: an implied heading end", len(_sub("<h2>a<h3>b</h3></h2>", "open <h2>")), 1)
    case("subset: an implied </option>", len(_sub("<select><option>a<option>b</option></option></select>",
                                                   "open <option>")), 1)
    case("subset: an implied </button>", len(_sub("<button>a<button>b</button></button>", "open <button>")), 1)
    case("subset: an implied </td>", len(_sub("<table><tr><td>a<td>b</td></td></tr></table>", "open <td>")), 1)
    case("subset: a table NESTED in a cell closes nothing",
         subset_problems("<table><tr><td><table><tr><td>a</td></tr></table></td></tr></table>"), [])
    case("subset: bytes a start tag swallowed", len(_sub("<p></>x</p>", "<p> is followed")), 1)
    case("subset: bytes after an end tag", len(_sub("<p>x</p></>", "</p> is followed")), 1)
    case("subset: bytes before the first token", _sub("</>x", "no token at all"),
         ["line 1: '</>' was read as no token at all"])
    case("subset: a reference with no `;` in an ATTRIBUTE", len(_sub('<a href="?a=1&b=2">x</a>', "no `;`")), 1)
    case("subset: a reference with no `;` in text, numeric too", len(_sub("<p>&#35x</p>", "no `;`")), 1)
    case("subset: a reference WITH its `;` is fine", subset_problems("<p>&#35;7 &amp; &#x27;</p>"), [])

    # ── round 3 (Claude r3). Each input is the review's own, verbatim.
    # F1: a URL the author closed with a quote, `>` or `&` cut a reference in half, and the subset refused
    # the page, so every generator raised. The whole reference now stays in the prose.
    case("url: Claude r3 F1 — a URL in double quotes ends before `&quot;`", r('see "https://x.com/a" now'),
         'see &quot;<a href="https://x.com/a">https://x.com/a</a>&quot; now')
    case("url: Claude r3 F1 — a URL in quotes, apostrophes, angle brackets or before `&` is inside the subset",
         [subset_problems(f"<p>{r(x)}</p>") for x in ('see "https://x.com/a" now', "see 'https://x.com/a' now",
                                                      "see <https://x.com/a> now", "see https://x.com/a& now")],
         [[], [], [], []])
    case("url: Claude r3 F1 — the dashboard entry the review built is linked, not refused",
         refused(f'<p>{r("The page is served at \"http://127.0.0.1:7391/dashboard\" now.")}</p>'), "returned")
    case("url: a reference cut off a URL exposes punctuation, which is trimmed too", r('"https://x.ee/a."'),
         '&quot;<a href="https://x.ee/a">https://x.ee/a</a>.&quot;')
    # The class, over the escape table (the review's fix direction 2): each character `escape` rewrites,
    # hard after the URL and hard before it.
    case("url: no character `escape` rewrites can cut a reference at either end of a URL",
         [ch for ch in "&<>\"'" for x in (f"x https://a.b/c{ch} y", f"x {ch}https://a.b/c y")
          if subset_problems(f"<p>{r(x)}</p>")], [])
    # F2: a link's own text makes no link of any kind.
    case("scan: Claude r3 F2 — a URL as a link's text is not nested into a second link",
         r("[https://a.com/x](https://b.com)"), '<a href="https://b.com">https://a.com/x</a>')
    case("render_unlinked: a bare URL in a link body stays text", render_unlinked("see https://a.b/c"),
         "see https://a.b/c")
    case("render_unlinked: a markdown link in a link body prints as itself, never a second <a>",
         render_unlinked("[x](https://b.c)"), "[x](https://b.c)")
    # F3: the whole "close a p element" set, and HTML's own whitespace.
    case("subset: Claude r3 F3 — each start tag the review found closing a <p> is an implied end tag",
         [t for t in ("li", "dd", "dt", "summary", "center", "dir", "listing")
          if not _sub(f"<p>a<{t}>b</{t}>c</p>", "implied")], [])
    case("subset: Claude r3 F3 — `&nbsp;` directly inside a table is text a browser moves out",
         len(_sub("<table>&nbsp;<tr><td>x</td></tr></table>", "out of the table")), 1)
    case("subset: ASCII whitespace directly inside a table moves nothing",
         subset_problems("<table> \t\n\f\r<tr><td>x</td></tr></table>"), [])
    case("subset: a <p> outside an <object> is not in button scope, so a <div> in it closes nothing",
         subset_problems("<p>a<object><div>x</div></object></p>"), [])
    # F4: the comments' claim, measured on whatever interpreter runs this. The two guards an old 3.12
    # needs are driven below on ANY Python; this pins WHICH parser the comments say has the behaviour.
    _old_312 = not hasattr(HTMLParser, "RCDATA_CONTENT_ELEMENTS")
    try:
        HTMLParser().feed("<![foo]>x")
        _raises = False
    except AssertionError:
        _raises = True
    case("subset: Claude r3 F4 — a parser raises on `<![foo]>` exactly when it is an OLD 3.12 (no RCDATA set)",
         _raises, _old_312)
    case("subset: the line a problem is on is named",
         (subset_problems("<p>a</p>\n\n<span/>") or ["none"])[0][:7], "line 3:")
    # Two rules only an OLD 3.12's parser reaches on a real input (3.12.9, not 3.12.12: see the subset
    # comment); each is driven here on ANY Python by making the parser behave as that one does, so the
    # rule is held wherever the suite runs.
    _rc = getattr(_Tokens, "RCDATA_CONTENT_ELEMENTS", None)
    try:
        _Tokens.RCDATA_CONTENT_ELEMENTS = ()          # old 3.12: a tag inside <title> / <textarea> is a tag
        _events.cache_clear()
        case("subset: a start tag inside <title>, as 3.12's html.parser reports it",
             _sub("<title><b>x</b></title>", "inside <title>"), ["line 1: <b> inside <title>, which a browser reads as text"])
    finally:
        if _rc is None:
            del _Tokens.RCDATA_CONTENT_ELEMENTS
        else:
            _Tokens.RCDATA_CONTENT_ELEMENTS = _rc
        _events.cache_clear()

    def _assert(self, data):
        raise AssertionError("unknown status keyword 'foo' in marked section")
    _hc = _Tokens.handle_comment
    try:
        _Tokens.handle_comment = _assert                # old 3.12 raises this on `<![foo]>`
        _events.cache_clear()
        try:
            _got = subset_problems("<!-- c -->")
        except Exception as exc:
            _got = type(exc).__name__
        case("subset: an AssertionError from inside html.parser is a refusal, never a crash",
             _got, ["html.parser could not read the page: unknown status keyword 'foo' in marked section"])
    finally:
        _Tokens.handle_comment = _hc
        _events.cache_clear()
    _saved_rows = ROWS
    try:
        use_rows([1, 2])
        case("key_link: a backlog row that does not exist is no link", key_link("backlog", 3), None)
        case("key_link: a backlog row that exists is a link", key_link("backlog", 2), "/backlog-table#i2")
        case("link_html: a missing row is MARKED text, never a link to nothing",
             L("<p>backlog #3</p>"),
             f'<p><span class="{MISSING_CLASS}" title="no such backlog row">backlog #3</span></p>')
        case("scan: a missing row in prose is marked text", r("see backlog #3"),
             f'see <span class="{MISSING_CLASS}" title="no such backlog row">backlog #3</span>')
        case("link_keys: a missing row is marked text", link_keys("backlog #3"),
             f'<span class="{MISSING_CLASS}" title="no such backlog row">backlog #3</span>')
        _m = L("<p>backlog #3</p>")
        case("link_html: a marked missing row is not linked again", L(_m), _m)
    finally:
        use_rows(_saved_rows)
    case("render_unlinked: a key stays text, the rest is still markup",
         render_unlinked("**backlog #1** <x>"), "<strong>backlog #1</strong> &lt;x&gt;")
    _saved_repo = REPO
    try:
        use_repo("o/r")
        case("render_unlinked: a PR key in a link's body stays text even with a repo set",
             render_unlinked("see PR #4 & `c`"), "see PR #4 &amp; <code>c</code>")
    finally:
        use_repo(_saved_repo)

    case("repo_from_remote: https", repo_from_remote("https://github.com/o/r.git"), "o/r")
    case("repo_from_remote: ssh", repo_from_remote("git@github.com:o/r.git"), "o/r")
    case("repo_from_remote: no .git suffix", repo_from_remote("https://github.com/o/r"), "o/r")
    case("repo_from_remote: not GitHub is None", repo_from_remote("https://gitlab.com/o/r.git"), None)
    case("repo_from_remote: empty is None", repo_from_remote(""), None)

    # ── scan is idempotent-safe only on escaped input; render_inline is the raw entry
    case("scan: does not double-escape", scan(escape("a & b")), "a &amp; b")
    case("render: empty string", r(""), "")
    case("render: plain prose untouched", r("just words"), "just words")

    # ── the registry of page types (comprehensibility suite Task 7; spec §2, §5)
    case("page types: six types, each with a sentence ending in a question mark",
         (sorted(PAGE_TYPES), all(isinstance(q, str) and q.strip().endswith("?") for q in PAGE_TYPES.values())),
         (sorted(["goal-tree", "backlog-table", "features", "goals", "topic", "walkthrough"]), True))
    _folded = [" ".join(q.casefold().split()) for q in PAGE_TYPES.values()]
    case("page types: no two sentences are equal after case and whitespace are folded",
         len(set(_folded)), len(PAGE_TYPES))
    case("page types: the hand-written types are topic and walkthrough, both registered",
         (HAND_TYPES, all(t in PAGE_TYPES for t in HAND_TYPES)), (("topic", "walkthrough"), True))
    case("page types: the two meta names", (TYPE_META, WALKS_META), ("page-type", "walks"))

    def _raises(fn, arg) -> str | None:
        try:
            fn(arg)
        except ValueError as exc:
            return str(exc)
        return None

    _head = '<!doctype html><html><head>{}</head><body><p>x</p></body></html>'
    case("page_type reads one declaration",
         page_type(_head.format('<meta name="page-type" content="walkthrough">')), "walkthrough")
    case("page_type returns None for none", page_type(_head.format('<meta charset="utf-8">')), None)
    _two = _raises(page_type, _head.format('<meta name="page-type" content="topic">'
                                           '<meta name="page-type" content="walkthrough">'))
    case("page_type refuses two declarations, naming both",
         (_two is not None and "topic" in _two and "walkthrough" in _two), True)
    _unknown = _raises(page_type, _head.format('<meta name="page-type" content="goals">'))
    case("page_type refuses an unknown type (a generated type is not a hand type), naming it",
         (_unknown is not None and "goals" in _unknown), True)
    case("page_type: a declaration inside a comment is not one",
         page_type(_head.format('<!-- <meta name="page-type" content="topic"> -->')), None)
    case("page_type: a declaration inside a script is not one",
         page_type(_head.format('<script>var s = \'<meta name="page-type" content="topic">\';</script>')), None)

    case("walks reads docs/superpowers/specs/x.md",
         walks(_head.format('<meta name="walks" content="docs/superpowers/specs/x.md">')),
         "docs/superpowers/specs/x.md")
    case("walks returns None for none", walks(_head.format('<meta name="page-type" content="topic">')), None)
    _two_walks = _raises(walks, _head.format('<meta name="walks" content="docs/a.md">'
                                             '<meta name="walks" content="docs/b.md">'))
    case("walks refuses two declarations, naming both",
         (_two_walks is not None and "docs/a.md" in _two_walks and "docs/b.md" in _two_walks), True)
    for _bad in ("", "/etc/x.md", "docs/../x.md", "docs/./x.md", "docs/x.txt", "docs\\x.md", "docs/x\0.md"):
        case(f"walks refuses {_bad!r}",
             _raises(walks, _head.format(f'<meta name="walks" content="{escape(_bad)}">')) is not None, True)
    case("walks does not refuse a path against HAND_TYPES (its own rules)",
         walks(_head.format('<meta name="walks" content="docs/topic.md">')), "docs/topic.md")

    import pathlib as _pl
    case("walk_repo: <p>/docs/explainers -> <p>",
         walk_repo(_pl.Path("/w/proj/docs/explainers"), _pl.Path("/fb")), _pl.Path("/w/proj"))
    case("walk_repo: ~/explainers -> the fallback",
         walk_repo(_pl.Path("/u/me/explainers"), _pl.Path("/fb2")), _pl.Path("/fb2"))
    case("walk_repo: <p>/notdocs/explainers -> the fallback",
         walk_repo(_pl.Path("/w/proj/site/explainers"), _pl.Path("/fb")), _pl.Path("/fb"))
    # ⟳ 2026-12-09 comp-suite S3 r1 (Codex X-M4): the server passes NO fallback — a root that is not a project's
    # docs/explainers has no repository to read a walked document from, and says so rather than guessing one.
    case("walk_repo: no fallback -> None for a non-project root, the project for <p>/docs/explainers",
         (walk_repo(_pl.Path("/u/me/explainers"), None), walk_repo(_pl.Path("/w/proj/docs/explainers"), None)),
         (None, _pl.Path("/w/proj")))

    _subject_cases(case, _head)

    _historical_cases(case)

    _status_grammar_cases(case)

    for f in failures:
        print(f)
    print(f"\n{passed}/{passed + len(failures)} passed")
    return 1 if failures else 0


def _subject_cases(case, head: str) -> None:
    """The explainer-subject cases (backlog #475, plan 2026-12-12 Task 1: 1.1-1.15). Every call goes through
    `_try`, so a missing name or a raise that a mutation lets through is a `[FAIL]` line naming its case, never a
    crash that hides which case it was."""
    import tempfile

    def _try(fn, *args):
        try:
            return fn(*args)
        except Exception as exc:          # noqa: BLE001 — reported as the case's value, never swallowed as a pass
            return ("raised", type(exc).__name__, str(exc))

    def _subj(content: str) -> str:
        return head.format(f'<meta name="subject" content="{escape(content)}">')

    def _refused(content_or_doc: str, *, doc: bool = False):
        got = _try(lambda: subject(content_or_doc if doc else _subj(content_or_doc)))
        return got[2] if isinstance(got, tuple) and got[:2] == ("raised", "ValueError") else None

    def _names_forms(msg) -> bool:
        return msg is not None and all(f in msg for f in ("backlog #N", "node:<slug>", "PR #N", "concept"))

    # 1.1 each of the four forms is read
    case("1.1: subject reads each of the four forms",
         [_try(lambda c=c: subject(_subj(c))) for c in ("backlog #475", "node:page-suite", "PR #12", "concept")],
         [("backlog", "475"), ("node", "page-suite"), ("PR", "12"), ("concept", "")])
    # 1.2 white space at the ends is trimmed, inside is not
    case("1.2: subject trims ASCII white space at the ends", _try(lambda: subject(_subj("  backlog #5 "))),
         ("backlog", "5"))
    case("1.2: subject refuses white space inside, and none at all",
         [_refused("backlog  #5") is not None, _refused("backlog#5") is not None], [True, True])
    # ⟳ r1 (R1-CL-L3): ONLY ASCII white space is trimmed — a non-ASCII space (NBSP, U+2003) at either end is kept,
    # so the value is refused; a bare `.strip()` would trim it and accept the subject.
    case("1.2: subject trims only ASCII white space — a non-ASCII space at an end is kept, so refused",
         [_refused(c) is not None for c in ("backlog #5 ", " backlog #5", "concept ")],
         [True, True, True])
    # 1.3 the grammar is exact
    for _bad in ("Backlog #5", "backlog #05", "backlog 5", "PR 12", "node: x", "node:X", "concepts", ""):
        case(f"1.3: subject refuses {_bad!r}, naming the four forms", _names_forms(_refused(_bad)), True)
    # 1.4 the retired spellings say what replaced them
    for _bad in ("goal:x", "feature:x"):
        _msg = _refused(_bad)
        case(f"1.4: subject refuses {_bad!r}, saying a node is declared node:<slug>",
             _msg is not None and "node:<slug>" in _msg, True)
    # 1.5 two declarations are refused
    for _a, _b in (("concept", "concept"), ("backlog #5", "PR #6")):
        _msg = _refused(head.format(f'<meta name="subject" content="{_a}"><meta name="subject" content="{_b}">'),
                        doc=True)
        case(f"1.5: subject refuses two declarations ({_a!r}, {_b!r}), naming both",
             _msg is not None and f"{_a!r} and {_b!r}" in _msg, True)
    # 1.6 a declaration that is not a tag is none
    case("1.6: subject: a declaration inside a comment is none",
         _try(lambda: subject(head.format('<!-- <meta name="subject" content="concept"> -->'))), None)
    case("1.6: subject: a declaration inside a script is none",
         _try(lambda: subject(head.format('<script>var s = \'<meta name="subject" content="concept">\';</script>'))),
         None)
    # 1.7 none is none
    case("1.7: subject: a page with a page-type and no subject is None",
         _try(lambda: subject(head.format('<meta name="page-type" content="topic">'))), None)
    # 1.31-1.38 backlog #959: a declaration counts only where a browser builds it as a <meta> of the page's HEAD, and
    # the answer is the same on every Python. Each refusal sits beside the page that differs only in what is refused.
    _m959 = '<meta name="subject" content="concept">'

    def _reads(*heads: str) -> list:
        return [_try(lambda h=h: subject(head.format(h))) for h in heads]

    case("1.31: subject: a declaration inside a template, noscript, svg, textarea, iframe or title, or after a body "
         "element, is none; the same one straight in the head is read",
         _reads(*(f"<{t}>{_m959}</{t}>" for t in ("template", "noscript", "svg", "textarea", "iframe", "title")),
                f"<p>x</p>{_m959}", _m959), [None] * 7 + [("concept", "")])
    case("1.32: subject: a quote left open before the declaration swallows it, as in a browser",
         _reads(f"<meta x='>{_m959}", f'<meta x=">{_m959}', f"<meta x='>'>{_m959}", f'<meta x=">">{_m959}'),
         [None, None, ("concept", ""), ("concept", "")])
    case("1.33: subject: a title, style or script ends at the first end tag a browser ends it at",
         _reads(*(f"<{t}>a</{t} x><div></{t}>{_m959}" for t in ("title", "style", "script")),
                *(f"<{t}>a<div></{t}>{_m959}" for t in ("title", "style", "script"))),
         [None] * 3 + [("concept", "")] * 3)
    case("1.34: subject: a script holding `<!--` may run past its end tag, so nothing after it is read",
         _reads(f"<script><!--<script></script>{_m959}</script>", f"<script>a<b</script>{_m959}"),
         [None, ("concept", "")])
    case("1.35: subject: a comment ends where a browser ends it, so an element it no longer hides ends the head",
         _reads(f"<!-- a --!><div>-->{_m959}", f"<!-- a <div> -->{_m959}"), [None, ("concept", "")])
    case("1.36: subject: a comment opened as `<!-->` or `<!--->` is already closed",
         _reads(f"<!--><div>-->{_m959}", f"<!---><div>-->{_m959}", f"<!----><!-- -->{_m959}"),
         [None, None, ("concept", "")])
    case("1.37: subject: of an attribute written twice the first is read",
         _reads('<meta name="subject" content="concept" content="PR #1">',
                '<meta name="subject" name="walks" content="PR #1">'), [("concept", ""), ("PR", "1")])
    case("1.38: subject: read in any case, quoting and order, after a byte order mark, comments, links, a base, a "
         "title, styles and scripts, its character references decoded",
         [_try(lambda d=d: subject(d)) for d in (
             "\ufeff<!DOCTYPE HTML>\n<HTML LANG=en>\n<HEAD>\n<META CONTENT='PR #7' NAME=SUBJECT />",
             '<!-- c --><link rel="x" href=y><base href="/"><title>a > b & c</title><style media="print">p>q{}</style>'
             '<script src="s.js"></script><meta charset="utf-8">\n<meta\n name = "subject"\tcontent = "PR &#35;8">',
             _m959)],
         [("PR", "7"), ("PR", "8"), ("concept", "")])
    case("1.39: unread_declaration names a declaration written but not in the head, with every value; none for a "
         "complete head, nor for one in a comment",
         [_try(lambda: unread_declaration(_m959, _m959)),
          _try(lambda: unread_declaration(f"{_m959}<!-- {_m959} -->", _m959)),
          _try(lambda: unread_declaration(_m959, "")),
          _try(lambda: unread_declaration(f'{_m959}<p>x</p><meta name="Subject" content="PR #1">', _m959)),
          _try(lambda: unread_declaration('<p>x</p><meta name="walks">', ""))],
         [None, None, "subject meta ('concept')", "subject meta ('concept', 'PR #1')", "walks meta ('')"])
    _kinds959 = [f'<meta name="{n}" content="v">' for n in ("historical", "subject", "walks", "page-type")]
    case("1.40: unread_declaration answers by kind (page-type, walks, subject, historical), not by place on the page",
         [_try(lambda k=k: unread_declaration("<p>x</p>".join(_kinds959[:k]), "")) for k in (4, 3, 2, 1)],
         ["page-type meta ('v')", "walks meta ('v')", "subject meta ('v')", "historical meta ('v')"])
    case("1.41: unread_declaration: of a name written twice on one tag the first counts, as for the reader",
         [_try(lambda d=d: unread_declaration(d, d)) for d in (
             f'<meta name="subject" name="x" content="concept"><template>{_m959}</template>',
             f'<meta name="x" name="subject" content="concept"><p>x</p><meta name="x" name="subject">')],
         ["subject meta ('concept', 'concept')", None])
    case("1.42: subject: a declaration after a `<body>` tag is none",
         _try(lambda: subject(f"<title>t</title><body>{_m959}")), None)
    case("1.43: subject: a tag is named in ASCII letters, so one spelled with a letter that only folds to s or k ends "
         "the head",
         _reads(f"<\u017ftyle>a{{}}</\u017ftyle>{_m959}", f"<lin\u212a rel=x>{_m959}",
                f"<STYLE>a{{}}</STYLE>{_m959}", f"<LINK rel=x>{_m959}"), [None, None, ("concept", ""), ("concept", "")])
    # 1.8 the table names two kinds, and only two (an independent literal + the identity case)
    _home = _try(lambda: SUBJECT_HOME)
    case("1.8: SUBJECT_HOME is exactly backlog -> backlog-table and node -> goals",
         _home, {"backlog": "backlog-table", "node": "goals"})
    case("1.8: every SUBJECT_HOME value is a generated page type",
         isinstance(_home, dict) and all(v in PAGE_TYPES and v not in HAND_TYPES for v in _home.values()), True)
    case("1.8: the meta name and the four forms",
         _try(lambda: (SUBJECT_META, SUBJECT_FORMS)),
         ("subject", ("backlog #N", "node:<slug>", "PR #N", "concept")))
    # 1.9 a page name links, anything else does not
    case("1.9: key_link page: a page file name links to /<name>",
         _try(lambda: key_link("page", "2026-12-12-topic-x.html")), "/2026-12-12-topic-x.html")
    case("1.9: key_link page: a fragment, a path, a non-page or nothing does not link",
         [_try(lambda n=n: key_link("page", n)) for n in ("x.fragment.html", "../x.html", "a/b.html", "x.md", "")],
         [None] * 5)
    # 1.10 the drawer draws nothing for nothing
    case("1.10: explained_html draws nothing for no page", _try(lambda: explained_html([])), "")
    # 1.11 one link per page, its file name escaped, never a nested link. ⟳ backlog #475 S2 r4 (the retreat): a page
    # is drawn by its FILE NAME, never a title; a name `key_link` refuses is text, and its `&` and `<` are escaped.
    _drawn = _try(lambda: explained_html(["a.html", "b.html", "x & <b>.html"]))
    _ok = isinstance(_drawn, str)
    _toks = page_tokens(_drawn)[0] if _ok else []
    _anchors = [t for t in _toks if t.kind == "start" and t.tag == "a"]
    case("1.11: explained_html: one <a> per page, hrefs from key_link, in one explained element",
         ([dict(t.attrs).get("href") for t in _anchors], _ok and _drawn.count(f'class="{EXPLAINED_CLASS}"')),
         (["/a.html", "/b.html"], 1))
    case("1.11: explained_html: each page drawn by its file name, escaped; a name key_link refuses is text",
         (_ok and ">a.html</a>" in _drawn, _ok and ">b.html</a>" in _drawn,
          _ok and "<span>x &amp; &lt;b&gt;.html</span>" in _drawn, _ok and "<b>" not in _drawn), (True, True, True, True))
    case("1.11: explained_html: no <a> inside an <a>, and link_html leaves it unchanged",
         (any(t.in_a for t in _anchors), _try(lambda: link_html(_drawn)) == _drawn if _ok else False), (False, True))

    # 1.12-1.15 the reader, over a real directory
    _topic = '<meta name="page-type" content="topic">'

    def _page(title: str, metas: str) -> str:
        return f'<!doctype html><html><head><title>{title}</title>{metas}</head><body><p>x</p></body></html>'

    _made: list[pathlib.Path] = []

    def _dir(files: dict) -> pathlib.Path:
        d = pathlib.Path(tempfile.mkdtemp(prefix="subject-pages-"))
        _made.append(d)
        for name, body in files.items():
            (d / name).write_bytes(body if isinstance(body, bytes) else body.encode("utf-8"))
        return d

    _base = {
        "a.html": _page("Page A", _topic + '<meta name="subject" content="backlog #7">'),
        "a.fragment.html": _page("Page A", _topic + '<meta name="subject" content="backlog #7">'),
        "b.html": _page("Page  B\n", _topic + '<meta name="subject" content="backlog #7">'),
        "c.html": _page("Page C", _topic + '<meta name="subject" content="node:alpha">'),
        "d.html": _page("Page D", _topic + '<meta name="subject" content="PR #7">'),
        "e.html": _page("Page E", _topic + '<meta name="subject" content="concept">'),
        "f.html": _page("Page F", ""),
    }
    _want12 = ({("backlog", "7"): ["a.html", "b.html"], ("node", "alpha"): ["c.html"]}, [])
    case("1.12: subject_pages groups row and node subjects, drops PR, concept, untyped and fragments",
         _try(lambda: subject_pages(_dir(_base))), _want12)
    _bad13 = dict(_base)
    _bad13.update({
        "g.html": b"<!doctype html><title>G</title>\xff\xfe not utf-8",
        "h.html": _page("H", _topic + '<meta name="subject" content="concept"><meta name="subject" content="PR #1">'),
        "i.html": _page("I", '<meta name="page-type" content="walkthrough"><meta name="subject" content="backlog #7">'),
        "j.html": _page("J", '<meta name="subject" content="backlog #7">'),
    })
    _got13 = _try(lambda: subject_pages(_dir(_bad13)))
    _shape = isinstance(_got13, tuple) and len(_got13) == 2 and isinstance(_got13[1], list)
    case("1.13: subject_pages: four notes, each naming its page, and the readable pages still listed",
         (_shape and sorted(n.split(":", 1)[0] for n in _got13[1]), _shape and _got13[0] == _want12[0]),
         (["g.html", "h.html", "i.html", "j.html"], True))
    _why = {n.split(":", 1)[0]: n for n in _got13[1]} if _shape else {}
    case("1.13: subject_pages: each note says why",
         ("UTF-8" in _why.get("g.html", ""), "two" in _why.get("h.html", ""),
          "topic" in _why.get("i.html", ""), "topic" in _why.get("j.html", "")),
         (True, True, True, True))
    case("1.14: subject_pages: a missing directory is empty, not an error",
         _try(lambda: subject_pages(pathlib.Path(tempfile.gettempdir()) / "no-such-dir-subject-pages-475")), ({}, []))
    _gen15 = dict(_base)
    _gen15.update({
        "backlog-table.html": _page("generated", _topic + '<meta name="subject" content="backlog #7">'),
        "goals.html": _page("generated", _topic + '<meta name="subject" content="backlog #7">').encode() + b"\xff",
    })
    case("1.15: subject_pages skips a generated page by name, before opening it",
         _try(lambda: subject_pages(_dir(_gen15))), _want12)
    # ⟳ r1 (R1-CL-L2 + R1-CX-L1): a page whose READ raises OSError — a dangling `*.html` symlink, deterministic and
    # needing no chmod — is a note naming it, never a silent skip and never an abort; a directory named `*.html` is
    # still skipped (no note); the readable pages are still listed.
    _d16 = _dir(_base)
    _made16 = _try(lambda: ((_d16 / "k.html").symlink_to(_d16 / "no-such-target.html"),
                            (_d16 / "sub.html").mkdir()))
    _got16 = _try(lambda: subject_pages(_d16))
    _shape16 = isinstance(_got16, tuple) and len(_got16) == 2 and isinstance(_got16[1], list)
    case("1.16: subject_pages: a page that cannot be read (a dangling symlink) is one note naming it and saying it "
         "could not be read; a directory is skipped; the readable pages still listed",
         (_made16, _shape16 and [(n.split(":", 1)[0], "could not be read" in n) for n in _got16[1]],
          _shape16 and _got16[0] == _want12[0]),
         ((None, None), [("k.html", True)], True))
    # ⟳ r2 (R2-CX-M1): a FIFO named `*.html` is a note naming it and is NEVER opened. The read runs in a daemon thread
    # joined with a timeout, so a regression that opens the FIFO (no writer: the open blocks forever) turns this case
    # RED instead of hanging the suite; a reader left blocked is released by a non-blocking writer open + close.
    import os
    import threading
    # ⟳ backlog #950: the FIFO is now refused twice (before the open, and by `fstat` after it), so "never opened" is
    # asserted directly: every `_open_page` call is recorded, and `p.html` must not be among them.
    _d17 = _dir(_base)
    _made17 = _try(lambda: os.mkfifo(_d17 / "p.html"))
    _box17: list = []
    _opened17: list[str] = []
    _g = globals()
    _real_open = _g["_open_page"]

    def _recording_open(path):
        _opened17.append(path.name)
        return _real_open(path)
    _g["_open_page"] = _recording_open
    try:
        _t17 = threading.Thread(target=lambda: _box17.append(_try(lambda: subject_pages(_d17))), daemon=True)
        _t17.start()
        _t17.join(5)
        _hung17 = _t17.is_alive()
    finally:
        _g["_open_page"] = _real_open
    if _hung17:
        try:
            os.close(os.open(_d17 / "p.html", os.O_WRONLY | os.O_NONBLOCK))
        except OSError:
            pass
        _t17.join(5)
    _got17 = _box17[0] if _box17 and not _hung17 else None
    _shape17 = isinstance(_got17, tuple) and len(_got17) == 2 and isinstance(_got17[1], list)
    case("1.17: subject_pages: a FIFO named *.html returns promptly (bounded, never a hang) with one note naming it "
         "as not a regular file; it is never opened; the readable pages still listed",
         (_made17, _hung17, _shape17 and [(n.split(":", 1)[0], "not a regular file" in n, "not opened" in n,
                                            "was opened" in n) for n in _got17[1]],
          _shape17 and _got17[0] == _want12[0], "p.html" in _opened17, "a.html" in _opened17),
         (None, False, [("p.html", True, True, False)], True, False, True))
    # backlog #950: a page swapped for a FIFO AFTER the type check. `_pre_open_mode` is replaced to report a regular
    # file for `p.html` (the FIFO), so only the open and the `fstat` stand between the read and a hang. Bounded as
    # 1.17 is: a daemon thread, a timed join, and a non-blocking writer to release a reader left blocked.
    _d18 = _dir(_base)
    _made18 = _try(lambda: os.mkfifo(_d18 / "p.html"))
    _box18: list = []
    _real_mode = _g["_pre_open_mode"]
    _g["_pre_open_mode"] = lambda path: (stat.S_IFREG | 0o644) if path.name == "p.html" else _real_mode(path)
    _fds18: list[tuple[str, int]] = []

    def _recording_open18(path):
        fd = _real_open(path)
        _fds18.append((path.name, fd))
        return fd
    _g["_open_page"] = _recording_open18
    try:
        _t18 = threading.Thread(target=lambda: _box18.append(_try(lambda: subject_pages(_d18))), daemon=True)
        _t18.start()
        _t18.join(5)
        _hung18 = _t18.is_alive()
        if _hung18:
            try:
                os.close(os.open(_d18 / "p.html", os.O_WRONLY | os.O_NONBLOCK))
            except OSError:
                pass
            _t18.join(5)
    finally:
        _g["_pre_open_mode"] = _real_mode
        _g["_open_page"] = _real_open
    _got18 = _box18[0] if _box18 and not _hung18 else None
    _shape18 = isinstance(_got18, tuple) and len(_got18) == 2 and isinstance(_got18[1], list)
    case("1.18: subject_pages: a page swapped for a FIFO after the type check cannot block — the open does not wait "
         "and the open descriptor's fstat refuses it with a note saying it WAS opened; the readable pages still listed",
         (_made18, _hung18, _shape18 and [(n.split(":", 1)[0], "not a regular file" in n, "was opened" in n,
                                           "not opened" in n) for n in _got18[1]],
          _shape18 and _got18[0] == _want12[0]),
         (None, False, [("p.html", True, True, False)], True))

    # ⟳ backlog #475 S2 r1 (CL-F4 ii): every descriptor `_open_page` returned is closed when `subject_pages`
    # returns — the refused FIFO's included. `os.fstat` on a closed descriptor raises; the CONTROL is one this case
    # opens and leaves open, which the same probe must see as open (so a probe that sees nothing cannot pass).
    def _is_open(fd: int) -> bool:
        try:
            os.fstat(fd)
            return True
        except OSError:
            return False
    # The probe runs BEFORE the control is opened: a fresh descriptor reuses the lowest free number, which is the one
    # `subject_pages` just closed, and would read as "still open".
    _left19 = [n for n, fd in _fds18 if _is_open(fd)]
    _ctl19 = os.open(_d18 / "a.html", os.O_RDONLY)
    try:
        case("1.19: subject_pages closes every descriptor it opened, the refused one included (an open control is "
             "seen as open)",
             (sorted(n for n, _fd in _fds18), _left19, _is_open(_ctl19)),
             (["a.html", "b.html", "c.html", "d.html", "e.html", "f.html", "p.html"], [], True))
    finally:
        os.close(_ctl19)

    # ⟳ backlog #475 S2 r1 (CX-M1): a page is read only up to a cap, so a huge or sparse `*.html` cannot exhaust a
    # home-page build. The cap is written here as an INDEPENDENT literal (16 MiB), never read from the code: a page of
    # exactly the cap is read and listed (the adjacent negative), one byte over is a note naming it, and a sparse
    # 64 MiB page is a note too. No page is ever left unread in silence.
    _cap = 16 << 20

    def _sized(title: str, size: int) -> bytes:
        body = _page(title, _topic + '<meta name="subject" content="backlog #7">').encode()
        return body.replace(b"<p>x</p>", b"<p>x</p>" + b" " * (size - len(body)))
    _d20 = _dir({**_base, "big.html": _sized("Big", _cap), "over.html": _sized("Over", _cap + 1)})
    _made20 = _try(lambda: os.truncate(_d20 / "sparse.html", 64 << 20) if (_d20 / "sparse.html").touch() is None
                   else None)
    _got20 = _try(lambda: subject_pages(_d20))
    _shape20 = isinstance(_got20, tuple) and len(_got20) == 2 and isinstance(_got20[1], list)
    case("1.20: subject_pages reads a page up to 16 MiB: one of exactly 16 MiB is listed; one byte over and a sparse "
         "64 MiB page are each a note naming it as too large; the readable pages still listed",
         (_made20, _shape20 and sorted((n.split(":", 1)[0], "larger than" in n) for n in _got20[1]),
          _shape20 and _got20[0].get(("backlog", "7"))),
         (None, [("over.html", True), ("sparse.html", True)],
          ["a.html", "b.html", "big.html"]))

    # The read bound itself: `_read_bounded` reads no more than `limit + 1` bytes of a larger file (the descriptor's
    # offset says how far it read), and returns a file of exactly `limit` bytes whole.
    def _bounded(size: int, limit: int):
        f = _d20 / f"bounded-{size}.bin"
        f.write_bytes(b"")
        os.truncate(f, size)
        fd = os.open(f, os.O_RDONLY)
        try:
            got = _read_bounded(fd, limit)
            return (got if got is None else len(got)), os.lseek(fd, 0, os.SEEK_CUR)
        finally:
            os.close(fd)
    case("1.21: _read_bounded stops after limit + 1 bytes of a larger file and returns None; a file of exactly the "
         "limit is returned whole",
         (_try(_bounded, 8 << 20, 1000), _try(_bounded, 1000, 1000)), ((None, 1001), (1000, 1000)))

    # ⟳ backlog #475 S2 r1 (CL-F2): a subject page whose file name `key_link` will not link is still listed (drawn as
    # text), and is a note naming it, so the Refresh channel says why it has no link. The readable pages: no note.
    _d22 = _dir({**_base, "Upper Case.html": _page("Upper", _topic + '<meta name="subject" content="backlog #7">')})
    _got22 = _try(lambda: subject_pages(_d22))
    _shape22 = isinstance(_got22, tuple) and len(_got22) == 2 and isinstance(_got22[1], list)
    case("1.22: subject_pages: a subject page whose file name key_link will not link is listed and is one note "
         "naming it; the linkable pages have no note",
         (_shape22 and [(n.split(":", 1)[0], "no link" in n) for n in _got22[1]],
          _shape22 and _got22[0].get(("backlog", "7"))),
         ([("Upper Case.html", True)], ["Upper Case.html", "a.html", "b.html"]))
    # ⟳ backlog #475 S2 r4 — the pre-committed retreat (architecture-review-2026-12-12-page-title.md, *Stop condition*
    # (4)): NO title is read. A page whose `<title>` is in the composer's own frame ("Page A") and one whose title
    # follows a `<link>` ("Refused") are both listed and drawn by their FILE NAMES; neither title text is drawn, and
    # no note is made about a title. Rebinds Phase 6's R7 case, which noted a refused title.
    _d30 = _dir({"a.html": _page("Page A", _topic + '<meta name="subject" content="backlog #7">'),
                 "r.html": ('<!doctype html><html><head><link rel="x"><title>Refused</title>' + _topic
                            + '<meta name="subject" content="backlog #7"></head><body><p>x</p></body></html>')})
    _got30 = _try(lambda: subject_pages(_d30))
    _ok30 = isinstance(_got30, tuple) and len(_got30) == 2 and isinstance(_got30[1], list)
    _list30 = _ok30 and _got30[0].get(("backlog", "7"))
    _drawn30 = _try(lambda: explained_html(_list30)) if _list30 else ""
    case("1.30: subject_pages reads no title — a page whose <title> says X is listed and drawn by its file name, never "
         "X, and no note is made about a title",
         (_ok30 and _got30[1], _list30, isinstance(_drawn30, str) and ">a.html</a>" in _drawn30
          and ">r.html</a>" in _drawn30, isinstance(_drawn30, str) and ("Page A" in _drawn30 or "Refused" in _drawn30)),
         ([], ["a.html", "r.html"], True, False))
    # ⟳ backlog #475 S2 r2 (R2-CX-L2): the CALLER reads at most the cap + 1 bytes of a page. `_open_page` is replaced
    # to keep a dup of each descriptor it returns; a dup shares the file offset, so after `subject_pages` closes its
    # own descriptor the dup's offset says how far the page was read, however the read was done. The CONTROL: the
    # page of exactly the cap is read to its end (so a probe that sees no reads cannot pass). Cap: `_cap`, 1.20's
    # independent literal.
    _dups25: dict[str, int] = {}

    def _dup_open25(path):
        fd = _real_open(path)
        _dups25[path.name] = os.dup(fd)
        return fd
    _g["_open_page"] = _dup_open25
    try:
        _got25 = _try(lambda: subject_pages(_d20))
    finally:
        _g["_open_page"] = _real_open
    _read25 = {n: os.lseek(fd, 0, os.SEEK_CUR) for n, fd in _dups25.items()}
    for _fd25 in _dups25.values():
        os.close(_fd25)
    case("1.25: subject_pages reads no more than 16 MiB + 1 bytes of a sparse 64 MiB page (seen through a dup of its "
         "descriptor); the page of exactly 16 MiB is read to its end",
         (_read25.get("sparse.html", -1) <= _cap + 1, _read25.get("sparse.html", -1) > 0, _read25.get("big.html"),
          isinstance(_got25, tuple)),
         (True, True, _cap, True))
    import shutil
    for d in _made:
        shutil.rmtree(d, ignore_errors=True)


def _historical_cases(case) -> None:
    """The historical-page cases (backlog #814 part 2: H.1-H.9). Every call goes through `_try`, so a missing name or
    a raise a mutation lets through is a `[FAIL]` line naming its case, never a crash that hides which case it was."""

    def _try(fn, *args):
        try:
            return fn(*args)
        except Exception as exc:          # noqa: BLE001 — reported as the case's value, never swallowed as a pass
            return ("raised", type(exc).__name__, str(exc))

    g = globals()
    hist = lambda d: _try(lambda: g["historical"](d))                    # noqa: E731
    banner = lambda r: _try(lambda: g["historical_banner_html"](r))      # noqa: E731
    has = lambda d: _try(lambda: g["has_historical_banner"](d))          # noqa: E731
    put = lambda d: _try(lambda: g["with_historical_banner"](d))         # noqa: E731
    cls = g.get("HISTORICAL_CLASS", "MISSING")

    def _parsed(doc) -> "tuple | str":
        """(the banner elements html.parser sees as TAGS, each (tag, its class, role), and the text inside the first
        one), or a string saying why the document did not parse. ⭐ The emitted markup is PARSED, never matched."""
        if not isinstance(doc, str):
            return f"not a string: {doc!r}"
        p = _Tokens(doc)
        try:
            p.feed(doc)
            p.close()
        except Exception as exc:          # noqa: BLE001
            return f"did not parse: {exc}"
        found, depth, text = [], 0, []
        for kind, _at, tag, attrs, _raw in p.events:
            a = dict(attrs)
            if kind == "start" and cls in (a.get("class") or "").split():
                found.append((tag, a.get("class"), a.get("role")))
                depth = 1 if len(found) == 1 else depth
                continue
            if depth:
                if kind == "start" and tag not in VOID:
                    depth += 1
                elif kind == "end":
                    depth -= 1
                elif kind == "data":
                    text.append(tag)
        return found, " ".join("".join(text).split())

    def _meta(reason: str) -> str:
        return f'<meta name="historical" content="{escape(reason)}">'

    case("H.1: historical reads the one <meta name=\"historical\">'s content, trimmed; None with none; one inside a "
         "comment or a script is no declaration",
         [hist(d) for d in (f"<title>t</title>{_meta('  a status brief of 2026-08-17 ')}<p>x</p>",
                            f"<title>t</title>{_meta('a frozen archive')}",
                            "<p>no mark</p>",
                            f"<!-- {_meta('x')} --><script>var s='{_meta('y')}'</script><p>z</p>")],
         ["a status brief of 2026-08-17", "a frozen archive", None, None])
    _two, _empty = hist(_meta("a") + _meta("b")), hist(_meta("  "))
    case("H.2: two declarations, and an empty (or blank) one, are refused naming the declaration",
         (_two[:2] if isinstance(_two, tuple) else _two, "'a'" in str(_two) and "'b'" in str(_two),
          _empty[:2] if isinstance(_empty, tuple) else _empty, "historical" in str(_empty)),
         (("raised", "ValueError"), True, ("raised", "ValueError"), True))
    _b1, _b2 = banner("a status brief of 2026-08-17"), banner("an <archive> & more")
    case("H.3: the banner PARSES as exactly one element of the banner class with role note, says HISTORICAL and its "
         "reason (escaped: `<` never opens a tag), and links where things stand now",
         (_parsed(_b1), _parsed(_b2)[1] if isinstance(_parsed(_b2), tuple) else _parsed(_b2),
          isinstance(_b1, str) and '<a href="/goal-tree"' in _b1, isinstance(_b2, str) and "&lt;archive&gt;" in _b2),
         (([("div", cls, "note")], "HISTORICAL — a status brief of 2026-08-17. A record of its time, not a current "
           "answer. Where things stand now: /goal-tree"),
          "HISTORICAL — an <archive> & more. A record of its time, not a current answer. Where things stand now: "
          "/goal-tree", True, True))
    case("H.4: has_historical_banner sees an element of the class as a TAG, the class one of several; the class "
         "named in a comment, a script or as text is not a banner",
         [has(d) for d in (f'<p>a</p><div class="x {cls}">b</div>', f'<section class="{cls}"></section>',
                           f'<!-- <div class="{cls}"> --><script>"<div class={cls}>"</script><p>{cls}</p>',
                           f'<div class="{cls}-not">c</div>')],
         [True, True, False, False])
    _page = (f"<!doctype html><html><head><title>t</title>{_meta('a status brief of 2026-08-17')}<style>b{{}}</style>"
             "</head><!-- <body class=\"fake\"> --><body class=\"k\"><h1>H</h1></body></html>")
    _put = put(_page)
    _at = _put.find("<h1>") if isinstance(_put, str) else -1
    case("H.5: a page with a <body> gets the banner right after the body's start tag (a <body> in a comment is not "
         "it), and the rest of the page is byte for byte what it was",
         (isinstance(_put, str) and _put.startswith(_page[:_page.index('<body class="k">') + len('<body class="k">')]
                                                    + "<div"),
          isinstance(_put, str) and _put[_at:] == _page[_page.index("<h1>"):],
          isinstance(_put, str) and _put.replace(banner("a status brief of 2026-08-17"), "", 1) == _page,
          _parsed(_put)[0] if isinstance(_parsed(_put), tuple) else _parsed(_put)),
         (True, True, True, [("div", cls, "note")]))
    _frag = f"<title>t</title>{_meta('a frozen archive')}<style>a{{}}</style><main><p>x</p></main><style>c{{}}</style>"
    _pf = put(_frag)
    case("H.6: a document with no <body> (a fragment, or a page that never wrote one) gets it right after its FIRST "
         "</style> — where brief-compose splits head from body",
         _pf, f"<title>t</title>{_meta('a frozen archive')}<style>a{{}}</style>"
              + str(banner("a frozen archive")) + "<main><p>x</p></main><style>c{}</style>")
    case("H.7: a document that declares nothing is returned unchanged; one already carrying the banner too, so "
         "drawing twice is drawing once",
         (put("<style>a{}</style><p>x</p>"), put(_pf) == _pf, put(_put) == _put),
         ("<style>a{}</style><p>x</p>", True, True))
    _nowhere = put(f"<title>t</title>{_meta('r')}<p>x</p>")
    case("H.8: a declaring document with neither a <body> nor a </style> is refused — there is no place a reader "
         "would see the banner first",
         (_nowhere[:2] if isinstance(_nowhere, tuple) else _nowhere), ("raised", "ValueError"))
    _r1, _r2 = put(_page.replace("2026-08-17", "2026-09-01")), put(_frag.replace("a frozen archive", "an old page"))
    case("H.9: the banner drawn is the one for THIS document's own reason (two documents, two reasons)",
         (isinstance(_r1, str) and str(banner("a status brief of 2026-09-01")) in _r1 and "2026-08-17" not in _r1,
          isinstance(_r2, str) and str(banner("an old page")) in _r2 and "a frozen archive" not in _r2),
         (True, True))


def _status_grammar_cases(case) -> None:
    """The document-Status grammar's cases, moved with it from check-goal-status.py (2026-12-09)."""
    case("a shipped declaration parses", parse_status("**Status:** ✅ shipped"), ("shipped", None))
    case("an obsolete declaration parses",
         parse_status("**Status:** ⛔ obsolete — the thread, not the question"), ("obsolete", None))
    case("a parked declaration parses",
         parse_status("**Status:** ⏸️ parked behind backlog #117"), ("parked", None))
    # ⚠ THE VARIATION SELECTOR IS INVISIBLE IN AN EDITOR, so both spellings must parse or the rule
    # becomes a trap. U+23F8 bare and U+23F8+U+FE0F are the same character to a reader.
    case("...and the BARE pause marker parses identically, selector or not",
         (parse_status("**Status:** ⏸ parked")[0], parse_status("**Status:** ⏸️ parked")[0]),
         ("parked", "parked"))
    # ⛔⛔ THE CASE ABOVE PASSED FOR AN AMBIENT REASON AND A MUTATION PROVED IT. `rest[0]` is ONE
    # character, so a selector is never part of the marker — `_norm` is a no-op there and both
    # spellings parsed with it REMOVED. Where it is load-bearing is the WORD after an alive
    # marker: `🟠️ needs-you` leaves the selector glued to the front of `needs-you`, which then
    # matches nothing. This is the input that actually exercises it.
    case("⭐ a selector after the ALIVE marker is stripped, which is where _norm is load-bearing",
         parse_status("**Status:** 🟠️ needs-you — a decision waits"), ("needs-you", None))
    case("a current declaration parses", parse_status("**Status:** 🟠 current"), ("current", None))
    case("⭐ needs-you is its OWN state, not a synonym for current",
         parse_status("**Status:** 🟠 needs-you — one yes/no"), ("needs-you", None))
    # ⛔ THE DISCRIMINATING NEGATIVE. Without it this is indistinguishable from accepting any 🟠.
    case("⛔ ...so a bare 🟠 is REFUSED, because it cannot say which of the two it is",
         parse_status("**Status:** 🟠 alive and well")[1],
         "🟠 is ambiguous on its own — follow it with current or needs-you "
         "('needs-you' when a DECISION waits on the human)")
    # ⛔ comp-suite S2 R1-CX-M1: the alive word is a WHOLE token. `startswith` read `needs-youish` as needs-you (and
    # `currently` as current), so a different word landed in NEEDS YOU. The class is every ALIVE_WORDS entry.
    case("⛔ a word that only BEGINS with an alive word is refused, never read as it (R1-CX-M1)",
         [parse_status(f"**Status:** 🟠 {w}")[0]
          for w in ("needs-youish", "needs-yours", "needs-you_x", "currently", "current-ish", "current2")],
         [None] * 6)
    case("...while the whole word with punctuation or prose after it still parses (the identity half)",
         [parse_status(f"**Status:** 🟠 {w}")[0]
          for w in ("needs-you", "needs-you.", "needs-you: one", "needs-you—x", "current", "current,", "current — x")],
         ["needs-you"] * 4 + ["current"] * 3)
    case("an absent line is ABSENT, not malformed — the caller judges",
         parse_status("# T\n\nno status here"), (None, None))
    case("an empty declaration is malformed and names the vocabulary",
         "is empty" in (parse_status("**Status:**   ")[1] or ""), True)
    case("a non-marker first character is refused by its own repr",
         "starts with 'D'" in (parse_status("**Status:** DRAFT")[1] or ""), True)
    # ⚠ MEASURED: 6 vocabularies were already in use (CONVERGED/HIGH/APPROVED/DRAFT/BOTH/GATED).
    # Each must be REFUSED rather than guessed at, or the page renders a word it cannot map.
    case("...and every vocabulary already in the corpus is refused rather than guessed",
         [parse_status(f"**Status:** {w}")[0]
          for w in ("CONVERGED", "HIGH", "APPROVED", "DRAFT", "BOTH", "GATED")],
         [None] * 6)
    case("prose after the marker is free, and does not change the state",
         parse_status("**Status:** ✅ shipped — PR #303, live in CI since 2026-09-15"),
         ("shipped", None))
    # ⚠ The window is bounded for the same reason check-anchors bounds its own: a status a reader
    # cannot find is not a status.
    case("a declaration BELOW the window is not found, so it cannot hide in a long document",
         parse_status("\n" * HEAD_LINES + "**Status:** ✅ shipped"), (None, None))
    case("...and one ON the last line of the window IS found, so the bound is not off by one",
         parse_status("\n" * (HEAD_LINES - 1) + "**Status:** ✅ shipped"), ("shipped", None))
    case("the marker set is PINNED to a literal, so adding or reordering a state reddens by name",
         sorted(STATES.items()),
         sorted({"✅": "shipped", "🟠": "current", "⏸": "parked", "⛔": "obsolete"}.items()))
    case("the alive words are pinned too", ALIVE_WORDS, ("current", "needs-you"))

    # comprehensibility-suite Task 4 (R1-CL-M5): `NEGATED` lives beside `STATUS_LINE`; goal-tree's clause 1 of
    # backlog #496 reads this object (through check-goal-status).
    _neg = globals().get("NEGATED")
    case('NEGATED reads "not yet" and "never" before the word, and never a `not` far before it',
         None if _neg is None else (bool(_neg.search("it is not yet ")), bool(_neg.search("it is never ")),
                                    _neg.search("it is "), _neg.search("not the case; it is ")),
         (True, True, None, None))

    # comprehensibility-suite Task 9, ⟳ 2026-12-09 S3 Phase 6 redesign: `approval` reads ONE token at ONE position —
    # the Status value BEGINS with `<state> APPROVED by the owner YYYY-MM-DD[ HH:MM]<end>` (`approval`'s docstring). Reached through
    # globals() so a missing function is a FAIL, not a crash.
    _ap = globals().get("approval") or (lambda _t: "MISSING approval()")
    case("9.1: the token WITH a time gives the date and the time, after every state the grammar names",
         [_ap(f"# X\n\n**Status:** {h} APPROVED by the owner 2026-12-03 20:44 on the walkthrough page.\n") for h in (
             "🟠 current —", "🟠 needs-you —", "✅", "✅ shipped —", "⏸ parked —", "⏸️", "⛔ obsolete —")],
         ["2026-12-03 20:44"] * 7)
    case("9.2: the token WITHOUT a time gives the date alone — a parenthesised time is commentary, "
         "not the field",
         [_ap("# X\n\n**Status:** ✅ APPROVED by the owner 2026-11-09 (10:33, on the page).\n"),
          _ap("# X\n\n**Status:** ✅ shipped — APPROVED by the owner 2026-11-09, 10:33.\n")],
         ["2026-11-09"] * 2)
    _para = "# X\n\n**Status:** 🟠 current — drafted 12-01,\nwalked through 12-02,\n🟠 current — APPROVED by the owner 2026-12-03.\n"
    _below = ("# X\n\n**Status:** 🟠 current — drafted 12-01.\n\nA second paragraph.\n\n"
              "✅ APPROVED by the owner 2026-12-03.\n")
    case("9.3: only the Status value's START is read — the token on the paragraph's third line, or two paragraphs "
         "down, is not approval",
         (_ap(_para), _ap(_below)), (None, None))
    _tok = "**Status:** ✅ APPROVED by the owner 2026-12-03\n"
    case("9.3b: a Status line below the first HEAD_LINES is not read; the same line on the last of them is",
         (_ap("\n" * HEAD_LINES + _tok), _ap("\n" * (HEAD_LINES - 1) + _tok)), (None, "2026-12-03"))
    case("9.4: the positive control is read; the same token with NO state before it, with a bare 🟠, a word that "
         "is not the marker's, no dash, or two spaces is not the shape",
         [_ap(f"**Status:** {v} per the walkthrough.\n") for v in (
             "🟠 current — APPROVED by the owner 2026-12-03",
             "APPROVED by the owner 2026-12-03",
             "🟠 APPROVED by the owner 2026-12-03",
             "✅ current — APPROVED by the owner 2026-12-03",
             "🟠 current APPROVED by the owner 2026-12-03",
             "🟠 current —  APPROVED by the owner 2026-12-03",
             "✅  APPROVED by the owner 2026-12-03")],
         ["2026-12-03", None, None, None, None, None, None])
    case("9.4a: the token's own words are fixed — the date-first order, a lower-case `approved`, `spec approved`, "
         "a date run into a digit or a hyphenated tail are not it; the plain date beside them is",
         [_ap(f"**Status:** 🟠 current — {v}.\n") for v in (
             "APPROVED by the owner 2026-12-03",
             "APPROVED 2026-11-29 by the owner",
             "approved by the owner 2026-12-03",
             "spec approved 2026-12-03",
             "APPROVED by the owner 2026-12-031",
             "APPROVED by the owner 2026-12-03-rc")],
         ["2026-12-03", None, None, None, None, None])
    # EVERY counterexample of review rounds 1–3 (`docs/reviews/coordinator/comp-suite-s3-types-r{1,2,3}-coordinator.md`),
    # and beside them the prose forms the old reader ACCEPTED: all read not-approved for ONE reason — something other
    # than the state stands between `**Status:**` and the token. The control in the same case is the same sentence
    # at the position, so a reader that refuses everything fails it.
    _not_shape = (
        'do not write "APPROVED by the owner 2026-12-03" until review',          # r1 X-H1: a quoted example
        "do not write “APPROVED by the owner 2026-12-03” until review",
        'example: "✅ APPROVED by the owner 2026-12-03"',                         # …quoted WITH its state
        # ⟳ S3 r4 fold: a WHOLE token, state and valid end included, that is not at the start. The quoted one above
        # ends in `"`, which the exact end now refuses anyway, so it no longer told `match` from `search`.
        "formerly ✅ APPROVED by the owner 2026-12-03, since reopened.",
        "not APPROVED by the owner 2026-12-03.",                                 # r1 X-H1: negated
        "never APPROVED by the owner 2026-12-03.",
        "not yet APPROVED by the owner 2026-12-03.",
        "**not** APPROVED by the owner 2026-12-03.",                             # r1 CL-M2: emphasised negations
        "**NOT** APPROVED by the owner 2026-12-03.",
        "not *APPROVED by the owner 2026-12-03*.",
        "_not_ APPROVED by the owner 2026-12-03.",
        "will be `APPROVED by the owner 2026-12-10` once walked.",               # r1 CL-M2: a code span
        "approval WITHDRAWN (was APPROVED by the owner 2026-12-03).",            # r1 CL-M2: retracted
        "it was **APPROVED by the owner 2026-12-03**, then reopened.",
        "previously APPROVED by the owner 2026-12-03; open again.",
        "This spec was APPROVED by the owner 2026-12-03 on the walkthrough page.",   # r2 CL2-M2: `was APPROVED`
        "isn't APPROVED by the owner 2026-12-03.",                               # r2 CL2-L3
        "not (yet) APPROVED by the owner 2026-12-03.",
        "NOT — APPROVED by the owner 2026-12-03.",
        "un-APPROVED by the owner 2026-12-03.",
        "not ~~APPROVED by the owner 2026-12-03~~.",                             # r2 CL2-L3: struck text
        "~~APPROVED by the owner 2026-12-03~~ REOPENED.",
        'the 12" screen; APPROVED by the owner 2026-12-03.',                     # r2 CL2-L3: stray delimiters
        "uses ``a`b`` spans; APPROVED by the owner 2026-12-03 (see `w.html`).",
        "**APPROVED by the owner 2026-12-03** on the page.",                     # emphasis is not the shape either
        "SPEC, APPROVED by the owner 2026-12-03.",
        'approved "with your answers" (APPROVED by the owner 2026-12-03 21:22).')
    _x3h1 = '**Status:** Example: "APPROVED by the owner 2026-12-03\n\n"\n'       # r3 X3-H1: closed a paragraph later
    _x3h1b = '**Status:** 🟠 current — Example: "APPROVED by the owner 2026-12-03\n\n"\n'
    case("9.5: every r1–r3 counterexample — quoted, negated, emphasised, in a code span, struck, retracted, `was "
         "APPROVED`, and X3-H1's quote closed in the next paragraph — is not approval, because text stands between "
         "the state and the token; the token at its position is",
         ([_ap(f"**Status:** 🟠 current — {s}\n") for s in _not_shape], _ap(_x3h1), _ap(_x3h1b),
          _ap("**Status:** 🟠 current — APPROVED by the owner 2026-12-03 21:22.\n")),
         ([None] * len(_not_shape), None, None, "2026-12-03 21:22"))
    case("9.6: an approval is RETRACTED by replacing the token at its position; ⚠ a retraction written after an "
         "intact token is commentary and the document still reads approved (the stated bound)",
         [_ap("**Status:** 🟠 current — approval WITHDRAWN by the owner 2026-12-10 (was APPROVED by the owner "
              "2026-12-03).\n"),
          _ap("**Status:** 🟠 current — APPROVED by the owner 2026-12-03, since withdrawn.\n")],
         [None, "2026-12-03"])
    # ── S3 r4 (Claude CL4-L1..L4): the token's own edges. Each case carries its control (the plain token reads). ──
    _own = "**Status:** 🟠 current — APPROVED by the owner "
    case("9.7: CL4-L1 the date and the time are ASCII digits — Arabic-Indic or fullwidth digits, in the date or "
         "in the time, are not the token",
         [_ap(_own + v + "\n") for v in (
             "2026-12-03 20:44", "٢٠٢٦-١٢-٠٣", "２０２６-１２-０３", "2026-12-0٣", "2026-12-03 ٢٠:٤٤", "2026-12-03 20:4４")],
         ["2026-12-03 20:44", None, None, None, None, None])
    case("9.8: CL4-L2 the token ENDS — at the value's end, a space, a tab, `,` `;` `(` `—` or a sentence's `.`; "
         "`.5`, `/04`, `:00`, `)`, `*`, a quote or a letter run into the date or the time is not an end",
         ([_ap(_own + v + "\n") for v in (
             "2026-12-03", "2026-12-03 on the page", "2026-12-03\ton the page", "2026-12-03, by chat",
             "2026-12-03; see below", "2026-12-03(page)", "2026-12-03— page", "2026-12-03. Then built",
             "2026-12-03.", "2026-12-03 20:44.", "2026-12-03 20:44, by chat")],
          [_ap(_own + v + "\n") for v in (
              "2026-12-03.5", "2026-12-03/04", "2026-12-03:00", "2026-12-03)", "2026-12-03*", '2026-12-03"',
              "2026-12-03T20:44", "2026-12-03.x", "2026-12-03 20:44:10", "2026-12-03 20:44.5", "2026-12-03 20:44h",
              "2026-12-03\u00a0page")]),
         (["2026-12-03"] * 9 + ["2026-12-03 20:44"] * 2, [None] * 12))
    case("9.8b: CL4-L2 a space and a digit after the date must be the whole time — `12:345`, `1:30`, `12` and "
         "`3 reviewers` void the token instead of being dropped as commentary; a word there is commentary",
         [_ap(_own + v + "\n") for v in (
             "2026-12-03 12:34", "2026-12-03 walked", "2026-12-03 12:345", "2026-12-03 1:30", "2026-12-03 12",
             "2026-12-03 3 reviewers")],
         ["2026-12-03 12:34", "2026-12-03", None, None, None, None])
    case("9.9: CL4-L2 the date is a real calendar day — month 13, day 45, 30 February, a 29 February outside a "
         "leap year and year 0000 are not; 29 February 2028 is",
         [_ap(_own + v + "\n") for v in (
             "2028-02-29", "2026-13-45", "2026-12-45", "2026-00-10", "2026-02-30", "2026-02-29", "0000-01-01")],
         ["2028-02-29", None, None, None, None, None, None])
    case("9.9b: CL4-L2 the time is a real time, 00:00 to 23:59 — `25:99`, `24:00` and `12:60` void the token "
         "(the date is not read alone)",
         [_ap(_own + v + "\n") for v in (
             "2026-12-03 00:00", "2026-12-03 23:59", "2026-12-03 25:99", "2026-12-03 24:00", "2026-12-03 12:60")],
         ["2026-12-03 00:00", "2026-12-03 23:59", None, None, None])
    _cased = ("🟠 CURRENT —", "🟠 Needs-You —", "✅ SHIPPED —", "⏸ Parked —", "⛔ OBSOLETE —")
    case("9.10: CL4-L3 the state word is read in any letter case, as `parse_status` reads it — every such Status "
         "is a state to `parse_status` AND approval here; the token's own words stay case-sensitive",
         ([(parse_status(f"**Status:** {h} APPROVED by the owner 2026-12-03\n")[0],
            _ap(f"**Status:** {h} APPROVED by the owner 2026-12-03\n")) for h in _cased],
          _ap("**Status:** 🟠 CURRENT — Approved By The Owner 2026-12-03\n")),
         ([("current", "2026-12-03"), ("needs-you", "2026-12-03"), ("shipped", "2026-12-03"),
           ("parked", "2026-12-03"), ("obsolete", "2026-12-03")], None))
    # ⛔ The lookalikes are ENUMERATED independently of the code: every non-ASCII code point that Python's
    # Unicode case-insensitive match equates to an ASCII letter (today ſ, K, İ, ı), substituted for each letter it
    # stands for in every state word. A word re-spelled with ANY of them must void the token.
    _look = [(c, l) for c in re.findall("(?i)[a-z]", "".join(map(chr, range(128, 0x110000))))
             for l in string.ascii_lowercase if re.fullmatch(f"(?i:{l})", c)]   # ONE pass over every code point
    # (mark, spoofed word) — the mark travels WITH the word it spoofs, so no fold table is re-derived (r6 CL6-L1:
    # a hand-written `translate` map silently dropped `shİpped`, since `'İ'.lower()` is two code points).
    _spoof = sorted({(m, w[:k] + c + w[k + 1:]) for c, l in _look
                     for m, w in (*(("🟠", a) for a in ALIVE_WORDS), *STATES.items())
                     for k in range(len(w)) if w[k].lower() == l})
    case("9.10b: X5-L1 the state word's case is ASCII case only — a Unicode lookalike that case-folds to it (`ſ`, "
         "long s; `K`, the Kelvin sign) is not the word, so it voids the token",
         ([_ap(f"**Status:** {h} APPROVED by the owner 2026-12-03\n") for h in
           ("🟠 needs-you —", "🟠 needſ-you —", "✅ ſhipped —", "⏸ par\u212aed —")],
          len(_look) >= 4 and len({w for _, w in _spoof}) >= 6,
          [w for m, w in _spoof if _ap(f"**Status:** {m} {w} — APPROVED by the owner 2026-12-03\n") is not None]),
         (["2026-12-03", None, None, None], True, []))
    _sep = ("\x0b", "\x0c", "\x1c", "\x1d", "\x1e", "\x85", "\u2028", "\u2029")
    case("9.12: CL6-L2 a line ends where CommonMark ends one (LF, CRLF, a lone CR) — a Unicode line separator inside the "
         "Status value neither ends it nor starts a new Status line, for `approval` AND `parse_status`",
         ([_ap(f"**Status:** ✅ APPROVED by the owner 2026-12-03{x}00\n") for x in _sep],
          [_ap(f"# X\n\nIntro text{x}**Status:** ✅ APPROVED by the owner 2026-12-03\n") for x in _sep],
          [parse_status(f"# X\n\nIntro text{x}**Status:** ✅ shipped\n")[0] for x in _sep],
          _ap("**Status:** ✅ APPROVED by the owner 2026-12-03\r\n"), head_lines("a\r\nb\u2028c\rd\n", 5)),
         ([None] * 8, [None] * 8, [None] * 8, "2026-12-03", ["a", "b\u2028c", "d", ""]))
    case("9.12f: `head_lines` keeps exactly the first `n` lines — one text at two bounds, and a Status line one past "
         "the bound is outside it",
         (head_lines("one\ntwo\r\nthree\rfour", 1), head_lines("one\ntwo\r\nthree\rfour", 3),
          head_lines("# X\n\n**Status:** ✅ shipped\n", 2)),
         (["one"], ["one", "two", "three"], ["# X", ""]))
    case("backlog #1147: `status_line` is the whole Status line as it is written, one the grammar refuses too, and empty where "
         "the first `HEAD_LINES` lines hold none",
         (status_line("# X\n\n**Status:** Draft\n\ntext\n"), status_line("**Status:** ✅ shipped — PR #303\r\nmore"),
          status_line("# X\n\ntext\n"), status_line("\n" * HEAD_LINES + "**Status:** Draft")),
         ("**Status:** Draft", "**Status:** ✅ shipped — PR #303", "", ""))
    _next = "# X\n\n**Status:**\n✅ APPROVED by the owner 2026-12-03\n"
    _next2 = "# X\n\n**Status:**  \n\n🟠 current — APPROVED by the owner 2026-12-03\n"
    case("9.11: CL4-L4 the Status value is on the Status LINE — a token on the line after a bare `**Status:**` is "
         "not approval, and `parse_status` reads that Status as EMPTY (the two readers agree); spaces or a tab "
         "before the value on the line itself are read by both",
         ([(_ap(t), parse_status(t)[0], "is empty" in (parse_status(t)[1] or "")) for t in (_next, _next2)],
          [(_ap(t), parse_status(t)[0]) for t in ("**Status:**   ✅ APPROVED by the owner 2026-12-03\n",
                                                  "**Status:**\t✅ APPROVED by the owner 2026-12-03\n",
                                                  "**Status:**✅ APPROVED by the owner 2026-12-03\n")]),
         ([(None, None, True)] * 2, [("2026-12-03", "shipped")] * 3))
    # `negated` is no longer read by `approval`; it is goal-tree's `settled_in_prose` rule (backlog #496 clause 1).
    _ng = globals().get("negated") or (lambda _p: "MISSING negated()")
    case("9.4c: `negated` sees a negation through Markdown emphasis (`**not** `, `not *`, `_never_ `), and not a "
         "`not` far before",
         [_ng(p) for p in ("it is **not** ", "it is not *", "_never_ ", "it is not yet ", "not the case; it is ",
                           "it is ")],
         [True, True, True, True, False, False])
    case("9.4f: `negated` also sees a contraction, a glued `un-`, and a negation with brackets, a dash or a colon "
         "after it; a hyphen inside a word is not one",
         [_ng(p) for p in ("it isn't ", "un-", "not (yet) ", "NOT — ", "not: ", "a well-known ", "sun-")],
         [True, True, True, True, True, False, False])


def main(argv: list[str]) -> int:
    if "--self-test" in argv:
        return _self_test()
    print(__doc__)
    print("usage: python3 scripts/page_markup.py --self-test")
    print("       (this is a library; the generators import it)")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
