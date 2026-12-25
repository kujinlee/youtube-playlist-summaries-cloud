#!/usr/bin/env python3
"""Which keys in a hand-written explainer fragment does the reader have to look up by hand? (backlog #476)

WHY THIS EXISTS
---------------
The comprehensibility suite spec (`docs/superpowers/specs/2026-11-02-comprehensibility-suite-design.md`
§6 rows 7-8, §8 Q7) decided that explainer pages written before it are NOT rewritten, and that a check
instead REPORTS the keys in them a reader cannot follow: a `backlog #N`, a `PR #N` or a bare `#N` that is
not a link. This is that check.

WHAT IS READ, AND WHAT IS NOT. Every `docs/explainers/*.fragment.html` and nothing else: a fragment is the
composer's input, written by an author (`page_chrome.py`'s docstring: "fragments ... are hand-authored"), and
spec §6 row 8 scopes this check to fragments. ⚠ BOUND: not every page without a fragment is generated. The
generated pages (goal tree, backlog table, features, goals) have none, but neither do the hand-written pages
from before the spec (`2026-08-*` briefs and explainers composed before fragments existed); those are NOT
read here -- they are backlog #814's scope, not this check's.

THE RULE IS NOT RESTATED HERE. What a `#N` key is, what qualifies it, how far back a qualifier may sit,
which marks are stripped before it is asked, and what an inline-code quotation is, are
`check-reference-namespace.py`'s `BARE`, `QUALIFIER`, `QUALIFIER_WINDOW`, `QUOTE_MARKS` and
`in_inline_code`, imported, never copied. This file adds only what is particular to HTML: which text a
reader sees, where a block of it ends, and which elements make a key inside them linked or quoted.

ONE STRING PER BLOCK (r1). The rule is run over the joined visible text of ONE block, so a backtick span is
judged over the whole block and a qualifier never reaches across a block boundary: a word ending the previous
cell, item, paragraph or SVG label does not qualify the key that starts the next one.

WHERE A BLOCK ENDS, AND WHAT THAT DECIDES (Phase 6, 2026-12-11:
`docs/reviews/architecture-review-2026-12-11-unlinked-keys-block-rule.md`). Three review rounds each moved one
tag across a hand-kept block list, and each move hid a key. Two rules replace the list:
  1. `INLINE` is an ALLOW-list, quoted from the HTML standard's text-level semantics (section 4.5, less `br`)
     and edits (`ins`, `del`), plus SVG's text content child elements (`tspan`, `textPath`). EVERY OTHER TAG,
     known or not, ends a block. `script`, `style` and `title` are not rendered, so they are no boundary at all.
  2. WHETHER A KEY EXISTS NEVER DEPENDS ON THAT LIST. Where a tag sits beside a `#N`, both readings are tried:
     the text before the `#` does not glue to it (`<span>open</span><span>#12</span>` and two SVG labels are
     reported), a tag after the digits may end the key (`<b>#12</b><b>th</b>`), and digits a tag cut off
     straight after the `#` are still read (`backlog #<font>123</font>`, whatever `font` is). The `#`'s own
     block, read to its end, is tried first and wins whenever it yields a key (backlog #944). Only if it yields
     none are the other ends tried, longest first: every tag joint within reach, inside the block or past it,
     and the reach limit. So `<p>#1<b>2x</b></p>` reports `#1` (the whole block `#12x` is no key; the end at
     `<b>` is), and `<td>#</td><td>1</td><td>2</td>` reports `#12`.
So the list decides only how far a QUALIFIER and a backtick span reach. A tag missing from it costs a key its
kind (`backlog #5` reported as `#5`) or reports an ordinal (`task <font>#4</font>`); it never hides a key.
  ⚠ BOUND, toward a report: a `#N` a tag separates from a word, slash or `#` is reported (`v1<b>#2</b>`), and
  a lone `#` directly followed, with no whitespace, by an element that starts with digits is read as one key
  (`<th>#</th><th>12</th>`). Neither shape is in the 44 fragments (the count was 1125 before and after that
  change; 1128 since backlog #943, which reads every key of a slash-joined list).
  ⚠ BOUND, toward a miss: an `INLINE` element the page's CSS displays as a block still carries a qualifier or
  a backtick across (`<span>next task</span> <span>#4</span>` is `task #4`, as the same words in plain text
  are), and a tag NOT in `INLINE` inside a backtick span splits the span, which can change which side of a
  backtick a later key in that block is on. No tag rule can see CSS. And a tag of `INLINE` does not end a URL
  whose query has begun: `<a href="u">https://x.com/?a</a><b>n=#12</b>` reads as one URL, so `#12` is missed.
  ⚠ BOUND, toward a wrong NUMBER (backlog #944, R4-M1): digits after the tag that ends the `#`'s block are
  dropped once a digit came before it IN that block, so `#1<font>23</font>` is reported as `#1`, not the `#123`
  a reader sees. It is still reported. The other order is worse: a table cell's key would take the next cell's digits, and two real
  rows (`<td>PR #394</td><td>8 → 12</td>`, `PR #522`) would read `PR #3948` and `PR #5226`. The check cannot
  tell `font` from `td` without a tag list, which rule 1 forbids. On 2026-12-13 no `#1<font>23` shape is in the
  44 fragments.
  ⚠ BOUND, toward a wrong NUMBER (backlog #944, the converse): a `#` that ends its block alone takes digits
  from as many following blocks as fall within `KEY_REACH`, so `<td>#</td><td>1</td><td>2</td>` is `#12`.

WHAT COUNTS AS A KEY (each reported once, with its file and line):
  * `backlog #N` and `PR #N` / `pull request #N` -- the qualifier names a namespace a page can link to;
  * a bare `#N` -- no qualifier at all, which is the reference-namespace rule's own violation.
Every key of a slash-joined list counts (`backlog #201/#202` is two backlog keys): the qualifier written once
before a list names each key of it (backlog #943, the shared `list_head`).
A `#N` another qualifier names (`Phase 6 #1`, `round #2`, `task #4`) is an ordinal or a namespace with no
page, and is not reported.

WHAT IS NOT JUDGED, BY CONSTRUCTION:
  * text inside an `<a>` WITH an `href` (it IS linked; an `<a id>` or `<a name>` is not a link), `<code>`,
    `<pre>`, `<kbd>`, `<samp>` (a quotation), and a backtick span in the block (`in_inline_code`). That
    text is MASKED, not removed: it stays in the block string, because the reader sees it, but a key any
    part of which falls inside it is not judged, and its backticks are blanked;
  * `<script>`, `<style>`, `<title>` (left out of the block entirely), comments and every attribute -- so
    a CSS colour (`--fg:#333`, `style="color:#123"`) is never read; an entity (`&#39;`) is decoded before
    it is read, so it is never a key either.
  ⚠ BOUND: an UNCLOSED element of either kind hides every key after it; that is REPORTED as its own line
  (`unclosed`), never silent. A key whose qualifier sits more than `QUALIFIER_WINDOW` characters before it
  is read as bare -- the namespace rule's own window.
  ⚠ BOUND (backlog #944, R4-L2): a reported LINE counts newlines in the decoded text of the key's own text
  segment only, so a newline written as an entity in that segment moves the line down by one per entity
  (`<p>x&#10;#12</p>` is line 2), while one in an earlier segment does not (`<p>x&#10;<b>#12</b></p>` is
  line 1). ⚠ BOUND (R4-L3): a nested `<a>` (invalid
  HTML) keeps the outer link open, so text after the inner one stays masked although a browser shows it
  unlinked. On 2026-12-13 neither is in the 44 fragments (no `&#10;`/`&#xA;`/`&NewLine;`, no `<a>` inside an
  `<a>`).
  ⚠ BOUND: a key is at most FOUR digits, because the shared `BARE` stops there and the namespace rule
  depends on it (r1 CX1-H2, declined as a bound). On 2026-12-11 the highest backlog row is 941 and the
  highest PR 739, so no key reaches five digits; a `#12345` is not reported.

⛔ IT REPORTS, IT NEVER FAILS ON A FINDING (spec §6 row 8: "report, never fail"). Exit 0 with findings
printed. Its record is the CI log.

FAILS IF (exit 2, CANNOT RUN -- "cannot run" is never a pass):
  * the explainer directory is missing, holds ZERO fragments, or a fragment cannot be read as UTF-8.

  --self-test  runs the cases below, including backlog #476's own FAILS IF.
"""
from __future__ import annotations

import importlib.util
import sys
from bisect import bisect_right
from html.parser import HTMLParser
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SCRIPTS = Path(__file__).resolve().parent
EXPLAINERS_REL = "docs/explainers"
FRAGMENT_GLOB = "*.fragment.html"
OK, CANNOT_RUN = 0, 2

# Elements whose text is never judged: linked (`a` WITH an `href`), quoted (`code` & co.), or not prose at all.
SKIP = frozenset({"a", "code", "pre", "kbd", "samp", "script", "style", "title"})
# ...and of those, the ones whose text is not even VISIBLE prose, so it is left out of the block entirely.
# `<title>` is in SKIP because a tab title cannot hold a link: a key there is not a finding anyone can fix.
INVISIBLE = frozenset({"script", "style", "title"})
# The qualifiers that name a namespace with a page to link to. Every other QUALIFIER word is skipped.
LINKABLE = frozenset({"backlog", "pr", "pull request"})
# The elements that do NOT end a block (see WHERE A BLOCK ENDS): a qualifier and a backtick span reach across
# these and across nothing else (r1 CL1-H1, CX1-M1). QUOTED, not chosen: the HTML standard's text-level semantics
# (https://html.spec.whatwg.org/multipage/text-level-semantics.html, less `br`, which is a line break) and edits,
# then SVG 2's text content child elements. ⛔ Do not add a tag because a review found one: a tag missing here
# cannot hide a key, and the pre-committed retreat is an EMPTY list (the architecture review's stop condition).
INLINE = frozenset({
    "a", "em", "strong", "small", "s", "cite", "q", "dfn", "abbr", "ruby", "rt", "rp", "data", "time", "code",
    "var", "samp", "kbd", "sub", "sup", "i", "b", "u", "mark", "bdi", "bdo", "span", "wbr",
    "ins", "del",
    "tspan", "textpath",
})
# How far past its `#` a key can reach: four digits (the shared `BARE`) and the one character that must end them.
KEY_REACH = 5


def _namespace():
    """`check-reference-namespace`, loaded once: the `#N` rule it owns is asked of it, never copied."""
    name = "_unlinked_keys_reference_namespace"
    if name not in sys.modules:
        spec = importlib.util.spec_from_file_location(name, SCRIPTS / "check-reference-namespace.py")
        mod = importlib.util.module_from_spec(spec)
        sys.modules[name] = mod
        spec.loader.exec_module(mod)
    return sys.modules[name]


def key_kind(before: str) -> str | None:
    """'backlog', 'PR' or 'bare' for a `#N` preceded by `before`; None for one another word qualifies. PURE."""
    ns = _namespace()
    m = ns.QUALIFIER.search(ns.QUOTE_MARKS.sub("", before[-ns.QUALIFIER_WINDOW:]))
    if m is None:
        return "bare"
    word = m.group(1).lower()
    if word not in LINKABLE:
        return None
    return "backlog" if word == "backlog" else "PR"


# One text node of a block: (its first line, its text, whether it is judged, whether a rendered tag sits right
# before it -- always true of a block's first node).
Segment = tuple[int, str, bool, bool]


class _Blocks(HTMLParser):
    """Collects the visible text of a fragment as BLOCKS of segments. A segment inside a SKIP element is kept,
    because the reader sees it, but MASKED: it is never judged, and its backticks are blanked so a quotation
    inside `<code>` cannot open or close a backtick span outside it. An INVISIBLE element's text is left out."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.blocks: list[list[Segment]] = []
        self.current: list[Segment] = []
        self.depth: dict[str, int] = {}
        self.links: list[bool] = []  # one per open `<a>`: does it carry an href (is it a link)?
        self.joint = True  # has a rendered tag been seen since the last text node?

    def _tag(self, tag: str) -> None:
        if tag in INVISIBLE:
            return  # not rendered: the text on both sides of it is seen as one run
        self.joint = True
        if tag not in INLINE:
            self._end_block()

    def _end_block(self) -> None:
        if self.current:
            self.blocks.append(self.current)
        self.current = []

    def handle_starttag(self, tag, attrs):
        self._tag(tag)
        if tag == "a":
            self.links.append(any(name == "href" for name, _ in attrs))
            if not self.links[-1]:
                return
        if tag in SKIP:
            self.depth[tag] = self.depth.get(tag, 0) + 1

    def handle_endtag(self, tag):
        self._tag(tag)
        if tag == "a" and self.links and not self.links.pop():
            return
        if tag in SKIP and self.depth.get(tag, 0) > 0:
            self.depth[tag] -= 1

    def handle_data(self, data):
        if any(self.depth.get(tag, 0) for tag in INVISIBLE):
            return
        judged = not any(self.depth.values())
        self.current.append((self.getpos()[0], data if judged else data.replace("`", " "), judged, self.joint))
        self.joint = False

    def close(self):
        super().close()
        self._end_block()


def blocks(html: str) -> tuple[list[list[Segment]], list[str]]:
    """The fragment's blocks, and the SKIP elements left open at its end (sorted). PURE."""
    parser = _Blocks()
    parser.feed(html)
    parser.close()
    return parser.blocks, sorted(tag for tag, n in parser.depth.items() if n > 0)


def block_keys(block: list[Segment], after: list[Segment] = ()) -> list[str]:
    """Findings over ONE block: the shared rule asked at each `#` of the block's joined text. `after` is the
    text that follows the block, read only for the digits of a key a tag cut off. PURE."""
    ns = _namespace()
    segs = [*block, *after]
    text = "".join(seg[1] for seg in block)
    seen = text + "".join(seg[1] for seg in after)
    starts: list[int] = []
    offset = 0
    for seg in segs:
        starts.append(offset)
        offset += len(seg[1])
    joints = {start for start, seg in zip(starts, segs) if seg[3]}
    out: list[str] = []
    head_at: dict[int, int] = {}  # the end of each key, linked or not, to its list's head (`ns.list_head`)
    fragments = ns.url_fragments(text)
    at_hash = text.find("#")
    while at_hash != -1:
        here, at_hash = at_hash, text.find("#", at_hash + 1)
        # A tag before the `#` means the reader may see a gap there: what precedes it does not glue to it.
        before = "" if here in joints else text[here - 1:here]
        # Where the key may end: the block's own text, read to its end, first; it wins whenever it yields a key.
        # Only if it yields none are the other ends tried, longest first: every tag joint inside the reach (in the
        # block or past it) and the reach limit -- so a tag after the digits may still end them (`#1<b>2x`).
        own = min(len(text), here + KEY_REACH + 1)
        ends = [own] + sorted(({j for j in joints if here < j <= here + KEY_REACH}
                               | {min(len(seen), here + KEY_REACH + 1)}) - {own}, reverse=True)
        m = next(filter(None, (ns.BARE.match(before + seen[here:end], len(before)) for end in ends)), None)
        if m is None:
            continue
        # ⟳ backlog #943: a `#N` after `/` is a key only as the next key of a list (the shared `list_head`); a tag
        # before the `#` is a gap, so the key there heads its own list.
        head = here if here in joints else ns.list_head(text, here, head_at, fragments)
        if head is None:
            continue
        key = m.group(0)
        head_at[here + len(key)] = head
        first, last = bisect_right(starts, here) - 1, bisect_right(starts, here + len(key) - 1) - 1
        if not all(segs[i][2] for i in range(first, last + 1)):
            continue  # some of the key is linked or quoted
        if ns.in_inline_code(text, here):
            continue
        kind = key_kind(text[:head])
        if kind is None:
            continue
        label = key if kind == "bare" else f"{kind} {key}"
        line, seg = segs[first][0], segs[first][1]
        at = line + seg.count("\n", 0, here - starts[first])
        context = " ".join((text[:here] + key).split())[-60:]
        out.append(f"line {at}: {label} — …{context}")
    return out


def _after(found: list[list[Segment]], i: int) -> list[Segment]:
    """The text nodes that follow block `i`, as far as a key starting at its last character can reach. PURE."""
    out: list[Segment] = []
    for block in found[i + 1:]:
        for seg in block:
            out.append(seg)
            if sum(len(s[1]) for s in out) >= KEY_REACH:
                return out
    return out


def unlinked_keys(html: str) -> list[str]:
    """Findings over one fragment's HTML: `line N: <kind> #K — <context>`. PURE."""
    found, unclosed = blocks(html)
    out = [item for i, block in enumerate(found) for item in block_keys(block, _after(found, i))]
    if unclosed:
        out.append(f"unclosed <{'>, <'.join(unclosed)}>: every key after it is NOT JUDGED")
    return out


def fragments(root: Path) -> list[Path]:
    """The hand-written fragments under `root`, sorted. RAISES OSError if the directory is absent."""
    where = root / EXPLAINERS_REL
    if not where.is_dir():
        raise FileNotFoundError(f"{EXPLAINERS_REL}/ does not exist under {root}")
    return sorted(where.glob(FRAGMENT_GLOB))


def cannot_run(reason: str) -> int:
    print(f"CANNOT RUN — {reason} Treat this as NOT CHECKED.", file=sys.stderr)
    return CANNOT_RUN


def main(argv: list[str] | None = None, root: Path = ROOT) -> int:
    if argv:
        return cannot_run(f"unknown argument(s) {argv!r}; the only flag is --self-test.")
    try:
        paths = fragments(root)
    except OSError as exc:
        return cannot_run(f"{exc}.")
    if not paths:
        return cannot_run(f"{EXPLAINERS_REL}/ holds ZERO {FRAGMENT_GLOB} files; a zero over an empty corpus is "
                          "not a clean result.")
    total = with_keys = 0
    for path in paths:
        rel = path.relative_to(root).as_posix()
        try:
            text = path.read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError) as exc:
            return cannot_run(f"{rel} could not be read as UTF-8 ({exc}).")
        found = unlinked_keys(text)
        if found:
            with_keys += 1
            total += len(found)
            print(f"{rel}: {len(found)}")
            for item in found:
                print(f"  {item}")
    # ⛔ REPORT-ONLY BY DESIGN (spec §6 row 8): exit 0 whatever is found.
    print(f"unlinked keys: {total} in {with_keys} of {len(paths)} hand-written fragment(s) — "
          "report only, never a failure (backlog #476)")
    return OK


# ─── self-test ────────────────────────────────────────────────────────────────────────────────
def _self_test() -> int:
    """The suite, inside `fixture_git.isolated()`: every `--self-test` runs isolated (backlog #382)."""
    import fixture_git
    with fixture_git.isolated():
        return _self_test_body()


def _self_test_body() -> int:
    import contextlib
    import io
    import tempfile

    ok = fail = 0

    def case(name: str, got, want) -> None:
        nonlocal ok, fail
        if got == want:
            ok += 1
        else:
            fail += 1
            print(f"[FAIL] {name}: got {got!r}, want {want!r}")

    def labels(html: str) -> list[str]:
        return [f.split(" — ")[0] for f in unlinked_keys(html)]

    # ── backlog #476's FAILS IF: each of the three key shapes, unlinked in prose, is reported ──
    case("FAILS IF: backlog #N, PR #N and a bare #N in prose are each reported",
         labels("<p>See backlog #12,\nthen PR #34, and #56.</p>"),
         ["line 1: backlog #12", "line 2: PR #34", "line 2: #56"])
    # Two distinct inputs in ONE case: the reported number and line follow the input, not a constant.
    case("two distinct inputs report their own number and line",
         (labels("<p>backlog #7</p>"), labels("\n\n<p>backlog #908</p>")),
         (["line 1: backlog #7"], ["line 3: backlog #908"]))
    case("pull request #N is a PR key", labels("<p>pull request #9</p>"), ["line 1: PR #9"])
    case("a qualifier in a preceding element still qualifies", labels("<p>backlog <b>#5</b></p>"),
         ["line 1: backlog #5"])

    # ⟳ backlog #943: the second key of a slash-joined list was never seen. Two distinct lists in ONE case; the
    # qualifier before a list names every key of it, and a fragment after a path stays keyless.
    case("#943: every key of a slash-joined list is reported under the qualifier before it",
         (labels("<p>Close backlog #201/#202</p>"), labels("<p>see <a href=\"x\">#5</a>/#67/#890 and PR #3/#4</p>"),
          labels("<p>docs/page/#12 and issues/#3</p>")),
         (["line 1: backlog #201", "line 1: backlog #202"], ["line 1: #67", "line 1: #890", "line 1: PR #3", "line 1: PR #4"],
          []))
    # ⟳ #943 r1 (CX1-M1, CX1-M2, CL1-M1, CL1-L4): a list is anchored at a head that is itself a key -- so a URL
    # fragment list and a glued four-digit head read nothing, a four-digit head is a key, and a tag before a head
    # (the documented gap) makes it a key whose list continues.
    case("#943 r1: a list needs a key for its head, at four digits too, and a tag before the head starts a list",
         (labels("<p>https://example.com/#12/#13 and docs/#12/#13</p>"),
          labels("<p>v1#1234/#5 ##1234/#5 x#1234/#5</p>"),
          labels("<p>see #1000/#1001 and backlog #1002/#1003</p>"), labels("<p>v1<b>#2/#4</b></p>"),
          labels("<p>docs/<b>#12/#13</b></p>")),
         ([], [], ["line 1: #1000", "line 1: #1001", "line 1: backlog #1002", "line 1: backlog #1003"],
          ["line 1: #2", "line 1: #4"], ["line 1: #12", "line 1: #13"]))
    # Backlog #945: a URL's fragment after `=`, `?` or `&` anchors no list, linked or not. The linked root is the input
    # the other two readers cannot show: a linked key is not reported, and the list after it used to be.
    case("#945: a URL fragment after `=` is no key and anchors no list, inside a link too; `x = #12` still is",
         (labels('<p><a href="u">https://example.com/?q=#12</a>/#13</p>'), labels("<p>https://example.com/?q=#12/#13</p>"),
          labels('<p><a href="u">#12</a>/#13</p>'), labels("<p>x = #12/#14</p>")),
         ([], [], ["line 1: #13"], ["line 1: #12", "line 1: #14"]))
    case("CX-2: a key after a URL with no query is reported, though a tag hides the space between them",
         (labels("<p><b>https://x.com</b>=#12</p>"), labels('<p><a href="u">https://x.com</a><b>n=#13</b></p>')),
         (["line 1: #12"], ["line 1: #13"]))
    # ── adjacent negatives: the same key, one thing changed ───────────────────────────────────
    case("a key inside <a> is linked, not reported",
         labels('<p><a href="b.html#r12">backlog #12</a> and <a href="x">#3</a></p>'), [])
    case("a key inside <code> is quoted, not reported", labels("<p><code>backlog #12</code> <code>#3</code></p>"), [])
    case("a key inside <pre> is quoted, not reported", labels("<pre>PR #4</pre>"), [])
    case("a key in backticks is quoted, not reported", labels("<p>write `#39` instead</p>"), [])
    case("an HTML entity is not a key", labels("<p>it&#39;s &#8212; done</p>"), [])
    case("a hex colour in CSS or an attribute is not a key",
         labels('<style>p{color:#333}</style><p style="color:#123">x</p><svg><rect fill="#456"/></svg>'), [])
    case("a six-digit hex colour in prose is not a key", labels("<p>use #333333 here</p>"), [])
    case("a key in a script is not a key", labels("<script>let s = 'PR #4';</script>"), [])
    case("a key in a comment is not a key", labels("<!-- backlog #4 --><p>x</p>"), [])
    case("a key in the tab title is not reported, the same key in a heading is",
         labels("<title>PR #4</title><h1>PR #4</h1>"), ["line 1: PR #4"])
    case("a style block's text never qualifies the key after it",
         labels("<style>.backlog{}</style><p>a backlog <style>x{}</style>#6</p>"), ["line 1: backlog #6"])
    case("CSS text before a key does not stand in as a qualifier",
         (labels("<p><style>p{} task</style>#6</p>"), labels("<p>task<b>#6</b></p>")), (["line 1: #6"], []))
    case("an ordinal another word qualifies is not a key", labels("<p>Phase 6 #1, round #2, task #4</p>"), [])
    case("a key after a closed <a> IS reported again", labels('<p><a href="x">#1</a> then #2</p>'), ["line 1: #2"])
    case("an unclosed <a> is reported, never silent",
         unlinked_keys('<p><a href="x">open #1</p><p>#2</p>'),
         ["unclosed <a>: every key after it is NOT JUDGED"])

    # ── r1 (CX1-H1, CX1-M1, CX1-M2, CL1-H1, CL1-L1..L3): the rule is run over ONE string per BLOCK ──
    case("CX1-H1: a key split across inline elements is reported, qualified or bare",
         (labels("<p>backlog <b>#</b>123</p>"), labels("<p>#<b>123</b></p>")),
         (["line 1: backlog #123"], ["line 1: #123"]))
    case("CX1-M1: a qualifier in the previous paragraph does not suppress the key",
         labels("<p>task</p><p>#42</p>"), ["line 1: #42"])
    case("CL1-H1: a qualifier ending the previous cell, item or row does not suppress the key",
         (labels("<table><tr><td>a dashboard step</td><td>#168</td></tr></table>"),
          labels("<ul><li>Task</li><li>#5 is open</li></ul>"),
          labels("<table><tr><th>Row</th></tr>\n<tr><td>#5</td></tr></table>")),
         (["line 1: #168"], ["line 1: #5"], ["line 2: #5"]))
    case("CX1-M2: a backtick span split by an element is still a quotation",
         labels("<p>`<b>#123</b>`</p>"), [])
    case("CL1-L3: a span closed in a later text node no longer hides the key after it",
         labels("<p>`a < b` then #5</p>"), ["line 1: #5"])
    case("CL1-L1: an <a> without an href is not a link",
         labels('<p><a id="x">backlog #12</a> and <a name="y">PR #3</a></p>'),
         ["line 1: backlog #12", "line 1: PR #3"])
    case("CL1-L2: an unclosed <style>, <script> or <title> is reported, never silent",
         (unlinked_keys("<style>p{} <p>backlog #4</p>"), unlinked_keys("<script>x <p>backlog #4</p>"),
          unlinked_keys("<title>x <p>backlog #4</p>")),
         (["unclosed <style>: every key after it is NOT JUDGED"],
          ["unclosed <script>: every key after it is NOT JUDGED"],
          ["unclosed <title>: every key after it is NOT JUDGED"]))
    case("R2-M1: two SVG labels or form labels are never glued, so a key after a word is reported",
         (labels('<svg><text x="1">open</text><text x="2">#12</text></svg>'),
          labels("<svg><text>Review</text><text><tspan>#8</tspan></text></svg>"),
          labels("<label>open</label><label>#3</label>")),
         (["line 1: #12"], ["line 1: #8"], ["line 1: #3"]))
    case("R3-H1: a tspan styles part of ONE label, so a key split across it is reported",
         (labels("<svg><text>backlog #<tspan>123</tspan></text></svg>"), labels("<svg><text>#<tspan>9</tspan></text></svg>")),
         (["line 1: backlog #123"], ["line 1: #9"]))
    # ── Phase 6 (2026-12-11): whether a key EXISTS never depends on which tags are inline ──────
    case("P6: text a tag separates from the # does not glue to it, and still qualifies it",
         (labels("<p><span>open</span><span>#12</span></p>"), labels("<p><span>open</span><span>#<b>34</b></span></p>"),
          labels("<p>open#12</p>"), labels("<p><span>task</span><span>#4</span></p>"),
          labels("<p><span>PR</span><span>#4</span></p>")),
         (["line 1: #12"], ["line 1: #34"], [], [], ["line 1: PR #4"]))
    case("P6: a tag after the digits may end the key",
         (labels("<p><b>#12</b><b>th</b></p>"), labels("<p>#12th</p>"), labels("<p>#1234<b>5</b></p>")),
         (["line 1: #12"], [], ["line 1: #1234"]))
    case("P6: digits an unlisted tag cut off are still read, under the qualifier before them",
         (labels("<p>backlog #<font>123</font></p>"), labels("<p>see <tt>#</tt>45 here</p>"),
          labels("<tr><td>#12</td><td>34</td></tr>")),
         (["line 1: backlog #123"], ["line 1: #45"], ["line 1: #12"]))
    # ⟳ backlog #944 (R4-M1): the block's own reading is tried first, so a digit before a tag that ends the block
    # ends the key there. The table row is a real one (`2026-11-08-topic-ci-sweep-speed`, line 389): read the
    # other way it reports `PR #3948`. The cost is the declared bound `#1<font>23</font>` -> `#1`.
    case("R4-M1: once a digit precedes a tag that ends the block, the key ends at that tag",
         (labels("<p>#1<font>23</font></p>"), labels("<p>#<font>123</font></p>"),
          labels("<tr><td>10-24</td><td>PR #394</td><td>8 → 12</td></tr>")),
         (["line 1: #1"], ["line 1: #123"], ["line 1: PR #394"]))
    # ⟳ backlog #944 (R4-L1): of the ends a key may have past its own block, the LONGEST is tried first.
    case("R4-L1: of the ends past a tag, the longest is tried first",
         (labels("<p>#<font>1</font><font>2</font> x</p>"),
          labels("<p>backlog #<font>3</font><font>4</font><font>5</font></p>"),
          labels("<tr><td>#</td><td>1</td><td>2</td></tr>")),
         (["line 1: #12"], ["line 1: backlog #345"], ["line 1: #12"]))
    case("P6: a tag that is not in INLINE ends a block, so a qualifier before it never suppresses the key",
         (labels("<x-card>next task</x-card> <x-card>#12</x-card>"), labels("<svg><text>task</text>\n<text>#12</text></svg>"),
          labels("<p>task <font>#4</font></p>")),
         (["line 1: #12"], ["line 2: #12"], ["line 1: #4"]))
    case("P6: an INLINE tag carries the qualifier across, in SVG as in HTML",
         (labels("<svg><text>backlog <tspan>#123</tspan></text></svg>"), labels("<svg><text>task <tspan>#4</tspan></text></svg>"),
          labels("<svg><text><textPath>PR #</textPath><tspan>7</tspan></text></svg>")),
         (["line 1: backlog #123"], [], ["line 1: PR #7"]))
    case("P6: an unrendered element is no gap -- the text on both sides of it is one run",
         (labels("<p>open<style>x{}</style>#12</p>"), labels("<p>open<b></b>#12</p>")), ([], ["line 1: #12"]))
    case("a key split with its digits linked is not reported",
         (labels('<p>#<a href="x">12</a></p>'), labels('<p>#<b>12</b></p>'),
          labels('<div>#<font><a href="x">12</a></font></div>')), ([], ["line 1: #12"], []))
    case("a key whose qualifier is in an earlier node of the same block reports the key's own line",
         labels("<p>see\nthe <b>PR\n#9</b></p>"), ["line 3: PR #9"])

    def texts(parsed: tuple[list[list[Segment]], list[str]]) -> list[tuple[str, ...]]:
        return [tuple(seg[1] for seg in block) for block in parsed[0]]

    # Two distinct inputs in ONE case: the block builder's split follows the markup, not a constant.
    case("the block builder ends a block at a block tag and only there",
         (texts(blocks("<p>a<b>b</b></p>c<br>d")), texts(blocks("<td>x <a href='u'>`y`</a></td><td>z</td>"))),
         ([("a", "b"), ("c",), ("d",)], [("x ", " y "), ("z",)]))

    # ── main(): both worlds driven ────────────────────────────────────────────────────────────
    def run(files: dict[str, bytes] | None, argv: list[str] | None = None) -> tuple[int, str, str]:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            if files is not None:
                (root / EXPLAINERS_REL).mkdir(parents=True)
                for name, body in files.items():
                    (root / EXPLAINERS_REL / name).write_bytes(body)
            out, err = io.StringIO(), io.StringIO()
            with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
                rc = main(argv, root=root)
            return rc, out.getvalue(), err.getvalue()

    rc, out, _ = run({"a.fragment.html": b"<p>backlog #12 and #3</p>",
                      "b.fragment.html": b'<p><a href="x">PR #1</a></p>',
                      "c.html": b"<p>#99 in a composed page</p>"})
    case("main reports findings and still exits 0", rc, OK)
    case("main counts keys over fragments only, never a composed page",
         out.splitlines()[-1].split(" — ")[0], "unlinked keys: 2 in 1 of 2 hand-written fragment(s)")
    case("main names the fragment and the key", "docs/explainers/a.fragment.html: 2" in out and "backlog #12" in out, True)
    rc, out, err = run({"a.fragment.html": b"<p>#1</p>"}, ["--bogus"])
    case("an unknown argument is CANNOT RUN, never a silent scan", (rc, "--bogus" in err, out), (CANNOT_RUN, True, ""))
    rc, out, err = run(None)
    case("a missing explainer directory is CANNOT RUN", (rc, "CANNOT RUN" in err), (CANNOT_RUN, True))
    rc, out, err = run({"c.html": b"<p>x</p>"})
    case("zero fragments is CANNOT RUN", (rc, "ZERO" in err), (CANNOT_RUN, True))
    rc, out, err = run({"a.fragment.html": b"\xff<p>#1</p>"})
    case("a fragment that is not UTF-8 is CANNOT RUN, naming it",
         (rc, "a.fragment.html" in err), (CANNOT_RUN, True))

    print(f"\n{ok}/{ok + fail} passed")
    return 1 if fail else 0


if __name__ == "__main__":
    if "--self-test" in sys.argv:
        sys.exit(_self_test())
    sys.exit(main(sys.argv[1:]))
