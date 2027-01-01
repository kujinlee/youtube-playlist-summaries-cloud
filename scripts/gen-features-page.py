#!/usr/bin/env python3
"""Render `docs/features.md` as /features — what this system does, and what it deliberately does not.

    python3 scripts/gen-features-page.py              # -> <page root>/features.html, served at /features; the root is
                                                      #    EXPLAINER_SERVE_ROOT when set, else ~/explainers
    python3 scripts/gen-features-page.py --print-out  # that path, on stdout; builds and writes nothing
    python3 scripts/gen-features-page.py --fragment-only <path>
    python3 scripts/gen-features-page.py --self-test  # 138 cases

WHY THIS EXISTS
---------------
Asked on 2026-09-19 *"where can I find currently implemented behaviours?"*, the honest answer was
nowhere: the knowledge existed in six places at once — a spec holding the original intent, a PR body
holding one delta, review documents holding point-in-time findings, a 142-row backlog holding the
gaps, a dashboard holding what changed while you were away. Every one of those records a MOMENT.
None answers *what is true now*.

A HUB OF LINKS, NOT A SYNTHESIS — which is the property that keeps it honest
---------------------------------------------------------------------------
Everything on this page except one `for:` sentence per node is DERIVED. A second copy of a fact can
disagree with the first, and this project has measured that repeatedly; a link cannot. So:

  the tree, the prose   <- docs/features.md          (the only hand-written surface)
  known gaps            <- docs/backlog.md rows whose (area) the node claims
  decisions             <- the node's own `adrs:` line (ADR-0016)
  specs and plans       <- the `Anchor:` headers on docs/superpowers/{specs,plans}/*.md naming the
                           node's slug, read by `check-anchors.anchored_slugs` (ADR-0010)
  reviews               <- docs/reviews/** whose filename stem contains the node slug
  recent changes        <- git log subjects carrying (#N)

⚠ TWO OF THOSE SIX ARE KEYWORD MATCHES: EACH CAN MISS ONE, OR ATTACH A WRONG ONE — reviews (stem contains the
slug) and recent changes (the slug's own words appear in the subject). `gen-goals-page.py` refuses
to show a review COUNT for exactly this reason: "a number that is a lower bound of unknowable size
is worse than an empty cell". The difference here is that these are LISTED, not only counted — a reader can
see what matched and judge it — so the page shows them and says what the rule was, rather than
implying completeness. MEASURED 2026-09-19 over 286 PR subjects and 26 nodes: 11 subject matches
across 8 nodes. That sparseness is a fact about the corpus, not a bug in the match.

⚠ THE BUILD TIME IS RENDERED, AND IT IS ABOUT ONE SECTION IN PARTICULAR. `git log` is the one source
no file-watcher can see: merging a PR changes what "recent changes" should say and fires no hook,
because a merge is not a Write. Every other source is a file the regen hook watches. So the page
prints when it was built, which is the only way a reader can tell how far that one section may have
fallen behind.

⛔ REUSES THE SHIPPED BACKLOG PARSER rather than re-deriving "which row, what severity, what is it
about". `gen-backlog-page.parse` already owns that rule — including the `(was 🟡)` and `**Title**`
decoration seven rows carry — and a second implementation of one rule drifts. It is imported
lazily, so a broken sibling cannot take the rendering cases down with it.

⛔ AND ITS TAG RULE (backlog #381). A row lands under a node through `gen-backlog-page.cell_tags`
and `nearest_claim`, never by comparing the raw cell: a row may carry several `(tag)` groups and
appears under the node claiming EACH of them, and `(cloud/money)` and `(cloud / money)` are one tag.
"""
from __future__ import annotations

import argparse
import contextlib
import datetime as _dt
import fcntl
import functools
import html as html_lib
import importlib.util
import json
import os
import pathlib
import py_compile
import re
import shlex
import shutil
import subprocess
import sys
import tempfile

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import page_chrome  # noqa: E402
import page_markup  # noqa: E402
import ask_answerer  # noqa: E402  (backlog #886: the regenerated mark)

ROOT = pathlib.Path(__file__).resolve().parent.parent
DOCS = ROOT / "docs"
TEMPLATE = "scripts/features-template.md"
# What a page with the Ask tray holds: a copy of `brief-compose.TRAY_MARKERS`, which a self-test case compares. It is
# copied because an existing page is judged by it even when the composer is absent or will not load.
TRAY_MARKERS = ('id="tray"', 'id="qbox"', "/questions")


def _load(stem: str):
    """Import a hyphenated sibling script. A plain `import` cannot name these files."""
    spec = importlib.util.spec_from_file_location(
        stem.replace("-", "_"), pathlib.Path(__file__).with_name(f"{stem}.py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def default_out() -> pathlib.Path:
    """Where a run with no `--out` writes: `features.html` under the page root.

    The root is `brief-compose.py`'s `served_root`, the one rule every page follows, asked when a run needs it and
    never at import. It raises `SystemExit` with its message for a root it refuses. The one root it returns missing,
    this project's own `docs/explainers`, is made by `write_page` once the page has rendered."""
    return _load("brief-compose").served_root() / "features.html"


check_features = _load("check-features")
parse_features, Node = check_features.parse_features, check_features.Node

esc = page_markup.escape
inline_md = page_markup.render_inline
inline_unlinked = page_markup.render_unlinked

PR_TAIL = re.compile(r"\(#\d+\)\s*$")

def sev_glyphs(severity: dict[str, str]) -> dict[str, str]:
    """`gen-backlog-page`'s glyph->name map, INVERTED, plus the one name it has no glyph for. PURE.

    ⛔ THIS WAS A LITERAL, AND THE COMMENT ABOVE IT SAID IT WAS DERIVED. Review round 1, and the
    finding is sharper than the defect: the two maps were identical, so there was nothing to fix —
    what the sentence did was tell the next reader asking *"is this a second copy?"* that it was
    not, and stop them looking. The drift it invited was silent, because the caller reads through
    `.get(sev, "·")` and an unknown severity degrades to a bare dot with no error.

    `parse` reports a severity by NAME (`crit`), and only the glyph belongs on this page, so the
    map has to be turned round. Inverting it in code is the difference between a claim and a fact.

    ⚠ `none` is NOT in the upstream map and cannot be: it is what `parse` returns for a row with no
    marker at all. It is therefore a default here, placed FIRST so that an upstream entry for the
    same name would win rather than be silently overridden by this file's guess.
    """
    return {"none": "·"} | {name: glyph for glyph, name in severity.items()}


def sev_order() -> list[str]:
    """The glyphs in the backlog page's own severity order (🔴 🟠 🟡 🟢 …), then the no-marker `·`.
    Read from `gen-backlog-page.SEVERITY`, never written here, for the reason `sev_glyphs` gives."""
    sev = backlog_page().SEVERITY
    return list(sev) + [sev_glyphs(sev)["none"]]

# Words that carry no identity, so a subject sharing one with a slug says nothing. `job-queue-and-
# worker-lifecycle` shares "and" with half the log.
STOPWORDS = frozenset(
    "a an the and or of on in to at by is it its not be as with for per from into".split())

CHANGE_CAP = 5      # per node. A page of subjects is not a feature map.
REVIEW_CAP = 6      # one node matches 49 review documents; the rest are counted, not listed.
GAP_CAP = 10        # open rows shown inline; the remainder are counted with a link to the table.

SECTIONS = (
    ("backlog", "Known gaps"),
    ("adr", "Decisions"),
    ("docs", "Specs &amp; plans"),
    ("reviews", "Reviews"),
    ("changes", "Recent changes · read from git at build time"),
)


# ---------------------------------------------------------------- pure derivation rules
def slug_words(slug: str) -> list[str]:
    """The parts of a slug that can identify it in prose. PURE.

    Two-character fragments and stopwords are dropped: matching on them is matching on nothing.
    """
    return [w for w in slug.split("-") if len(w) >= 3 and w not in STOPWORDS]


def subject_matches(subject: str, slug: str, words: list[str]) -> bool:
    """Whether a commit subject is plausibly ABOUT this node. PURE. It can miss one, or match a wrong one.

    Two ways in: the slug itself (hyphenated or spaced) appears, or at least two of its identifying
    words do. ⚠ TWO, not one, and it is the difference between a section and a stream: `feature-map`
    on one word matched "a feature's documents must carry an ANCHOR NAME", which is a different
    subject entirely. A slug with only one identifying word takes that word alone, and accepts the
    noise — the alternative is a rule that can never match.
    """
    low = subject.lower()
    if slug in low or slug.replace("-", " ") in low:
        return True
    if not words:
        return False
    need = 2 if len(words) >= 2 else 1
    return sum(1 for w in words if re.search(r"\b" + re.escape(w), low)) >= need


# The generated pages this one links to, by the name in their address.
OTHER_PAGES = ("backlog-table", "goals", "goal-tree")


def pages_beside(folder: pathlib.Path, names=OTHER_PAGES) -> list[str]:
    """Those of `names` that `folder` holds and the page server would serve: once every symlink is followed, an HTML
    file still inside the folder. The folder may itself be a symlink."""
    root = pathlib.Path(os.path.realpath(folder))
    real = {name: pathlib.Path(os.path.realpath(root / f"{name}.html")) for name in names}
    return [name for name, page in real.items() if page.is_file() and page.is_relative_to(root)
            and page.suffix.lower() == ".html"]


def fragment_parts(entry) -> tuple[str, str]:
    """One fragment -> (label, href). A bare string, or an entry whose href is None, is a label with no link. PURE.

    Callers build dicts; the string form exists so a caller holding only a name — a self-test, or a
    future source with nothing to link to — can render it rather than being forced to invent a URL.
    """
    if isinstance(entry, str):
        return entry, ""
    return str(entry.get("label", "")), str(entry.get("href") or "")


def absence_line(nodes: list[Node]) -> str:
    """"N declared absence(s)". PURE.

    The spec accepts knowingly that declared absences accumulate and nothing forces one to resolve;
    a CAP was rejected, because it would push people to not declare. This count is what makes the
    growth visible instead, so it is rendered whether it is 0 or 40.
    """
    n = sum(1 for x in nodes if x.state == "absent")
    return f"{n} declared absence" + ("" if n == 1 else "s")


def group_tree(nodes: list[Node]) -> list[tuple[str, Node | None, list]]:
    """[(trunk name, the trunk's own node or None, [(node, children)])] in file order. PURE.

    Recursive to any depth through `Node.parent`: a node hangs under the node its parent link names,
    and `children` has the same `(node, children)` shape all the way down. A node with no parent —
    a level-4 first under a slugless trunk — becomes a top-level entry rather than disappearing,
    because a node the page silently dropped is the one failure this whole page exists to remove.
    A trunk that carries a `slug:` is a level-2 node; it is the entry's second element, and the nodes
    under it are its children.

    ⛔ A SLUGGED TRUNK IS KEYED BY ITS NODE, NOT ITS DISPLAY TEXT (S1 r1, Codex High 1 = Claude F1).
    Keyed by the heading text, a second `## T` carrying `slug: b` overwrote the first's node `a`, which
    then had no card and no index line. Spec §2.2: the slug is the name, unique across the tree; the
    heading is display. So each level-2 node opens its OWN group.

    ⛔ AND A SLUGLESS TRUNK IS NOT MERGED BY ITS TEXT EITHER (S1 r2, Codex Medium). It is no node
    ("a trunk is a node with a slug", spec §2.2), so two `## T` sections have nothing in common but
    display text. Merged, `T a / U b / T c` rendered a, c, b. A PARENTLESS node joins the group just
    before it only when that group is the same slugless section still running; otherwise it opens a
    new one, so the page keeps file order. (Two slugless `## T` sections with no NODE-BEARING trunk
    between them stay one group — an empty `## U` in between opens no group (S1 r3, Claude F3).
    Nothing marks the boundary, neither heading carries an id, and the merge moves no node.)
    """
    trunks: list[list] = []
    slots: dict[tuple[str, str], list] = {}
    for n in nodes:
        if n.level == 2:
            entry = [n.trunk, n, []]
            trunks.append(entry)
            slots.setdefault((n.trunk, n.slug), entry[2])
            continue
        here = slots.get((n.trunk, n.parent)) if n.parent else None
        if here is None:
            if not trunks or trunks[-1][1] is not None or trunks[-1][0] != n.trunk:
                trunks.append([n.trunk, None, []])
            here = trunks[-1][2]
        kids: list = []
        here.append((n, kids))
        slots.setdefault((n.trunk, n.slug), kids)
    return [(name, tnode, entries) for name, tnode, entries in trunks]


def map_trunks(text: str) -> list[tuple[int, str]]:
    """[(line, name)] of every `## ` trunk heading of the map, in file order. PURE.

    `parse_features` returns NODES, and a trunk with no node — slugless, nothing under it — leaves
    none, so `group_tree` cannot see it (backlog #767, r1 Codex). The heading test is
    `parse_features`' own (`## ` and not `###`, after `rstrip`), so the two agree on what a trunk is."""
    out = []
    for i, raw in enumerate(text.split("\n"), 1):
        line = raw.rstrip()
        if line.startswith("## ") and not line.startswith("###"):
            out.append((i, line[3:].strip()))
    return out


def sections(nodes: list[Node], trunks=()) -> list[tuple[str, Node | None, list]]:
    """`group_tree`'s groups, plus a `(name, None, [])` for every trunk of `trunks` (`map_trunks`) that
    holds no node, at its place in the file. PURE. The page's sections and its tally rows both come
    from here, so an empty trunk has a section AND a row of 0s, and the refusal sees them agree."""
    keyed = [((t.line if t is not None else es[0][0].line), (name, t, es)) for name, t, es in group_tree(nodes)
             if t is not None or es]
    lines = [ln for ln, _ in trunks] + [float("inf")]
    for k, (ln, name) in enumerate(trunks):
        if not any(ln < n.line < lines[k + 1] for n in nodes):
            keyed.append((ln, (name, None, [])))
    return [g for _, g in sorted(keyed, key=lambda kg: kg[0])]


def by_slug(nodes: list[Node]) -> dict[str, Node]:
    """Each slug's FIRST node. PURE. (Two nodes sharing a slug are check-features' refusal.)"""
    out: dict[str, Node] = {}
    for n in nodes:
        out.setdefault(n.slug, n)
    return out


def inherits_area(node: Node, by_slug: dict[str, Node]) -> bool:
    """True when some ANCESTOR of `node` claims an area (plan C11). PURE.

    A node's own `areas:` do not count here — this is the inheritance half of "claims no area and
    inherits none" (spec §3.2). The walk stops at a repeated slug, so a malformed tree cannot loop.
    """
    seen: set[str] = set()
    p = by_slug.get(node.parent) if node.parent else None
    while p is not None and p.slug not in seen:
        if p.areas:
            return True
        seen.add(p.slug)
        p = by_slug.get(p.parent) if p.parent else None
    return False


def split_closed(entries: list) -> tuple[list, list]:
    """(open, closed) of one band's entries, in order. PURE.

    ⛔ THE ONE RULE FOR "IS THIS A GAP". The card's Known-gaps band, its heading count and the index
    line all read it, so the three cannot disagree about which rows are open (owner, 2026-11-23:
    a `built` node with 24 open rows read as finished, because nothing counted them).
    """
    closed = [e for e in entries if isinstance(e, dict) and e.get("closed")]
    return [e for e in entries if not (isinstance(e, dict) and e.get("closed"))], closed


def open_gaps(fragment: dict) -> list:
    """One node's OPEN, PRIMARY backlog rows — the rows its counts count. PURE.

    ⛔ G7 (spec §2.3): a row SHARED here (primary under another node, `"shared": <that slug>`) is
    listed in the band, marked, and adds NOTHING to this count — so the primary counts over all nodes
    sum to the distinct open rows, which `g7_refusal` holds the built page to."""
    return [e for e in split_closed(list(fragment.get("backlog") or []))[0]
            if not (isinstance(e, dict) and e.get("shared"))]


def gap_counts(gaps: list) -> dict[str, int]:
    """{glyph: n} over `gaps`. PURE. ⛔ THE ONE COUNT: a card's label and the page-top tally both read it
    (backlog #767). A plain-string fragment carries no severity and counts as `·`, the no-marker glyph."""
    counts: dict[str, int] = {}
    for e in gaps:
        g = e.get("sev", "·") if isinstance(e, dict) else "·"
        counts[g] = counts.get(g, 0) + 1
    return counts


def gap_label(gaps: list, order: list[str]) -> str:
    """`4 gaps (1🟠 2🟡 1🟢)`, `1 gap (1🟢)`, `0 gaps`. PURE.

    Severities appear in `order` (the backlog page's own severity order, `sev_order`); a glyph not
    in it is shown last rather than dropped, so a count never loses a row. A plain-string fragment
    carries no severity and counts as `·`, the backlog's no-marker glyph.
    """
    if not gaps:
        return "0 gaps"
    counts = gap_counts(gaps)
    rank = {g: i for i, g in enumerate(order)}
    parts = " ".join(f"{c}{g}" for g, c in sorted(counts.items(),
                                                   key=lambda kv: rank.get(kv[0], len(rank))))
    return f"{len(gaps)} gap{'' if len(gaps) == 1 else 's'} ({parts})"


def state_html(n: Node) -> str:
    """The state badge, shared by the card heading and its index line — one wording, one place.
    A node with no `state:` (a goal, a trunk) shows NO badge: "" (spec §3.2)."""
    if n.state is None:
        return ""
    absent = n.state == "absent"
    return (f'<span class="state {"notbuilt" if absent else "built"}">'
            f'{"not built" if absent else "built"}</span>')


NO_AREA = "claims no area — gaps not counted"


def claims_no_area(n: Node, band, nodes_by_slug: dict[str, Node]) -> bool:
    """True when `n` claims no area, inherits none, and its backlog `band` is empty — its gaps are NOT
    COUNTED, so "0" would read as "nothing open". PURE. ⛔ THE ONE PREDICATE: this page's `gaps_html` and
    `/goal-tree`'s open-row line (backlog #768 r1 CM1, via `open_rows_by_node`) both ask it."""
    return not n.areas and not inherits_area(n, nodes_by_slug) and not band


def gaps_html(n: Node, fragments: dict, order: list[str], nodes_by_slug: dict[str, Node]) -> str:
    """The open-gap count. ⛔ A node that claims no area and inherits none says so (spec §3.2): no
    backlog row can land under it by tag, so "0 gaps" would read as "nothing open" — the misreading
    the count was added to end. (An `epic:` can still place a row there; such a node shows its count.)"""
    if claims_no_area(n, (fragments.get(n.slug) or {}).get("backlog"), nodes_by_slug):
        return f'<span class="gaps none">{esc(NO_AREA)}</span>'
    gaps = open_gaps(fragments.get(n.slug) or {})
    return f'<span class="gaps{" open" if gaps else ""}">{esc(gap_label(gaps, order))}</span>'


_ID_SAFE = frozenset("abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789-")


def frag_id(name: str) -> str:
    """⛔ THE ONE ID OF A NODE: its card's `id` and its index link's fragment both read it. PURE.

    A node's name is free heading text. Any character outside `[A-Za-z0-9-]` — `_` included —
    becomes `_<hex>_`, so the map is injective, and the result is made only of characters a browser
    does not percent-encode: `location.hash` equals the link's href exactly, and the handler needs
    no decoding (which threw on a malformed escape — review r1, Codex M1 / Claude m3). The result
    carries `page_markup.node_id`'s `goal-` prefix — the SAME id the node has on every view (node-tree
    Task 18, spec §3.5) — which no chrome id does, so a node named `chrome-theme` cannot share the
    chrome button's id (review r2, Codex R2-1). The page's OLD ids are `card_second_ids`'.
    """
    return page_markup.node_id("".join(c if c in _ID_SAFE else f"_{ord(c):x}_" for c in name))


def card_second_ids(n: Node) -> list[str]:
    """The card's OLD ids (`page_markup.second_ids` on `/features`: the bare slug, `f-<slug>`, and
    `goal-<former slug>`), each carried by an empty element in the card's `<summary>` so an old link
    or bookmark still lands (spec §3.5). A heading that is not a slug had none of those ids."""
    if not page_markup.SLUG.fullmatch(n.slug):
        return []
    return page_markup.second_ids("features", n.slug, tuple(w for w in n.was if page_markup.SLUG.fullmatch(w)))


def _descendants(node: Node, by_slug: dict[str, Node]) -> list[Node]:
    """Every node whose parent chain reaches `node`. PURE; a repeated slug stops a walk."""
    out = []
    for n in by_slug.values():
        seen: set[str] = set()
        p = by_slug.get(n.parent) if n.parent else None
        while p is not None and p.slug not in seen:
            if p.slug == node.slug:
                out.append(n)
                break
            seen.add(p.slug)
            p = by_slug.get(p.parent) if p.parent else None
    return out


def _row_key(r) -> object:
    """A row's identity: its number, or — for a band entry built without one — its link."""
    return r["num"] if "num" in r else r.get("href")


def subtree_open(node: Node, matched: dict, by_slug: dict[str, Node]) -> int:
    """The DISTINCT open rows PRIMARY under `node`: its own and every descendant's. PURE.

    ⛔ G7 (spec §2.3): a shared row "adds nothing to that node's counts", so it adds nothing to a
    subtree total either. A row primary in branch A and shared into branch B counts under A's
    ancestors only; B's parent does not see it. The SHARED half is never read here. The set keeps a
    row listed primary under two nodes of one subtree (a band that forgot to mark it shared) to one
    ref — `g7_refusal` is what refuses such a page. `matched` is `match_rows`' shape
    ({slug: {"primary": [...], "shared": [...]}})."""
    under = [node] + _descendants(node, by_slug)
    return len({_row_key(r) for u in under for half in ("primary",)
                for r in (matched.get(u.slug) or {}).get(half) or []
                if isinstance(r, dict) and not r.get("closed")})


def _matched_of(fragments: dict) -> dict:
    """`match_rows`' shape, read back from the rendered bands — what `subtree_open` counts on a page."""
    return {slug: {"primary": [e for e in (f.get("backlog") or []) if isinstance(e, dict) and not e.get("shared")],
                   "shared": [e for e in (f.get("backlog") or []) if isinstance(e, dict) and e.get("shared")]}
            for slug, f in fragments.items()}


def subtree_html(n: Node, fragments: dict, nodes_by_slug: dict[str, Node]) -> str:
    """`N open in its subtree` beside a node WITH children (spec §3.2: a parent's count is the distinct
    set PRIMARY under it, `subtree_open`); "" for a leaf, whose own count already is its subtree."""
    if not any(k.parent == n.slug for k in nodes_by_slug.values()):
        return ""
    return (f'<span class="subtree">{subtree_open(n, _matched_of(fragments), nodes_by_slug)} '
            "open in its subtree</span>")


def trunk_tally(nodes: list[Node], fragments: dict, trunks=()) -> list[tuple[str, str, dict[str, int]]]:
    """[(trunk name, its section's id, {glyph: n})] — one per section of `sections`, in map order. PURE.

    ⛔ BACKLOG #767: the page states its own size. Each count is the sum over the trunk's nodes of
    `open_gaps` — the PRIMARY open rows the cards count, through `gap_counts`, the cards' own count —
    never a second parse of the backlog. A trunk with no open row is a row of 0s, not a missing row —
    and so is a trunk with no node at all, when `trunks` (`map_trunks`) names it.
    The id is `trunk_` + the name, made id-safe as `frag_id` does; an underscore no slug can carry
    keeps it off every node id, and a repeated name takes `_2`, `_3`."""
    out: list[tuple[str, str, dict[str, int]]] = []
    taken: set[str] = set()
    for trunk, tnode, entries in sections(nodes, trunks):
        under, stack = ([tnode] if tnode is not None else []), list(entries)
        while stack:
            n, kids = stack.pop(0)
            under.append(n)
            stack.extend(kids)
        base = "trunk_" + "".join(c if c in _ID_SAFE else f"_{ord(c):x}_"
                                  for c in trunk.lower().replace(" ", "-"))
        sid, k = base, 1
        while sid in taken:
            k += 1
            sid = f"{base}_{k}"
        taken.add(sid)
        out.append((trunk, sid, gap_counts([e for n in under for e in open_gaps(fragments.get(n.slug) or {})])))
    return out


def tally_columns(tally: list, order: list[str]) -> list[str]:
    """The tally's severity columns: the backlog's OPEN severities in `order` (🔴 🟠 🟡 🟢, never ✅), then
    any other glyph a count holds, so a row's total never exceeds the cells beside it."""
    sev = backlog_page().SEVERITY
    base = [g for g in order if sev.get(g, "done") != "done"]
    rank = {g: i for i, g in enumerate(order)}
    extra = {g for _, _, c in tally for g, k in c.items() if k} - set(base)
    return base + sorted(extra, key=lambda g: (rank.get(g, len(rank)), g))


NO_MARK_TITLE = ' title="no severity mark"'


def tally_html(tally: list, cols: list[str]) -> str:
    """The page-top tally: a row per trunk linking its section, a cell per severity, a Total column and
    a Total row. Read back by `rendered_tally`, which `g7_refusal` holds to the cards."""
    def tr(head: str, counts: dict[str, int], cls: str = "") -> str:
        return (f"<tr{cls}><th scope=\"row\">{head}</th>"
                + "".join(f"<td>{counts.get(g, 0)}</td>" for g in cols)
                + f'<td class="tot">{sum(counts.values())}</td></tr>')
    total: dict[str, int] = {}
    for _, _, c in tally:
        for g, k in c.items():
            total[g] = total.get(g, 0) + k
    return ('<div class="tallywrap"><table class="tally">'
            "<caption>Open backlog rows, by trunk and severity — each row counted once, under its "
            "primary node" + (" · <code>·</code> is a row with no severity mark" if "·" in cols else "")
            + "</caption>"
            '<thead><tr><th scope="col">Trunk</th>'
            + "".join(f'<th scope="col"{NO_MARK_TITLE if g == "·" else ""}>{esc(g)}</th>' for g in cols)
            + '<th scope="col">Total</th></tr></thead><tbody>'
            + "".join(tr(f'<a href="#{esc(sid)}">{esc(name)}</a>', c) for name, sid, c in tally)
            + tr("Total", total, ' class="ttot"')
            + "</tbody></table></div>")


def render_index(nodes: list[Node], fragments: dict, order: list[str]) -> str:
    """The tree index: group -> `###` -> `####`, in file order, one linked line per node. PURE.

    ⛔ EACH LINE'S GAP COUNT IS ITS OWN NODE'S PRIMARY ROWS (G7, node-tree Task 18). A row carrying
    two tags is primary under its first tag's claimant (or its `epic:`) and SHARED under the others,
    where it adds nothing, so the lines sum to the distinct open rows. A node with children also
    shows `subtree_open` — the distinct rows PRIMARY under it; a shared row adds nothing there either.
    """
    slugs = by_slug(nodes)

    def line(n: Node) -> str:
        return " ".join(p for p in (f'<a href="#{esc(frag_id(n.slug))}">{esc(n.slug)}</a>',
                                    gaps_html(n, fragments, order, slugs),
                                    subtree_html(n, fragments, slugs), state_html(n)) if p)

    def nest(entries: list) -> str:
        # One nested list on ONE line — exactly today's `####` markup, recursed.
        return "<ul>" + "".join(f"<li>{line(k)}{nest(kk) if kk else ''}</li>" for k, kk in entries) + "</ul>"

    def trunk_name(name: str, tnode: Node | None) -> str:
        if tnode is None:
            return esc(name)
        return " ".join(p for p in (f'<a href="#{esc(frag_id(tnode.slug))}">{esc(name)}</a>',
                                    gaps_html(tnode, fragments, order, slugs),
                                    subtree_html(tnode, fragments, slugs), state_html(tnode)) if p)

    out = ['<nav class="tindex" aria-label="Feature tree">',
           '<p class="ilab">Feature tree · each line counts the open gaps its node is primary for · '
           'select a line to open its card</p>']
    for trunk, tnode, entries in group_tree(nodes):
        out.append(f'<div class="igroup"><span class="iname">{trunk_name(trunk, tnode)}</span><ul>')
        for node, kids in entries:
            out.append(f"<li>{line(node)}")
            if kids:
                out.append(nest(kids))
            out.append("</li>")
        out.append("</ul></div>")
    out.append("</nav>")
    return "\n".join(out)


def index_shape(index_html: str) -> list[tuple[int, str]]:
    """[(list depth, slug)] of every index link, in document order. PURE — the self-test's reader
    of the index, through the same subset tokenizer the page is checked with."""
    depth, out = 0, []
    for t in page_markup.page_tokens(index_html)[0]:
        if t.kind == "start" and t.tag == "ul":
            depth += 1
        elif t.kind == "end" and t.tag == "ul":
            depth -= 1
        elif t.kind == "start" and t.tag == "a":
            href = dict(t.attrs).get("href") or ""
            if href.startswith("#"):
                out.append((depth, href[1:]))
    return out


# Opens the folded card a hash names. Fragment navigation scrolls TO a closed `<details>` but never
# opens it, so without this an index link lands on a one-line summary. Runs on load (a shared link)
# and on hashchange (an index click); re-clicking the CURRENT hash fires no hashchange, so index
# clicks are handled directly too. Ids come from `frag_id`, so a hash is compared and looked up
# verbatim — nothing is decoded, and a malformed escape simply names no card. A second id
# (`card_second_ids`) is an empty element whose `data-card` names the card it stands for.
OPEN_HASH_JS = """
(function () {
  function openFrom(hash) {
    var id = (hash || "").replace(/^#/, "");
    var el = id && document.getElementById(id);
    // An OLD id (bare slug, f-<slug>, a former slug) is an empty element naming its card.
    var card = el && el.tagName !== "DETAILS" && el.getAttribute && el.getAttribute("data-card");
    if (card) el = document.getElementById(card);
    if (!el || el.tagName !== "DETAILS") return;
    el.open = true;
    el.scrollIntoView({block: "start"});
  }
  window.addEventListener("hashchange", function () { openFrom(location.hash); });
  document.addEventListener("click", function (ev) {
    var a = ev.target.closest && ev.target.closest('.tindex a[href^="#"]');
    if (a && a.getAttribute("href") === location.hash) openFrom(location.hash);
  });
  openFrom(location.hash);
})();
"""


def scripts_parse(page: str) -> list[str]:
    """`node --check` over every inline `<script>`: [] when all parse. No `node` is CANNOT RUN,
    reported as a problem — never an empty list, which would read as a pass."""
    import shutil
    node = shutil.which("node")
    bodies = re.findall(r"<script>(.*?)</script>", page, re.S)
    if not node:
        return ["CANNOT RUN: no `node` on PATH — the inline scripts were NOT checked"]
    if not bodies:
        return ["no inline <script> found — nothing was checked"]
    problems = []
    with tempfile.TemporaryDirectory() as td:
        for i, b in enumerate(bodies):
            f = pathlib.Path(td) / f"s{i}.js"
            f.write_text(b)
            r = subprocess.run([node, "--check", str(f)], capture_output=True, text=True, timeout=60)
            if r.returncode != 0:
                problems.append(f"script {i}: {(r.stderr or r.stdout).strip()[:200]}")
    return problems


# The self-test's DOM stand-in for OPEN_HASH_JS (review r1: Claude M1, Codex M3). The script is RUN,
# under `node` in a fresh `vm` context per scenario, against a stub window/document/location whose
# listeners are captured and fired — so a case observes what the script DOES, not which tokens it
# contains. Each scenario: `hash` at load, `els` [[id, tagName, data-card?]], `steps` applied in order
# ({"fold": id} | {"hash": h, "fire": "hashchange"} | {"fire": "click", "href": h}).
_HASH_DRIVER = r"""
const fs = require("fs"), vm = require("vm");
const src = fs.readFileSync(process.argv[2], "utf8");
const out = {};
for (const s of JSON.parse(fs.readFileSync(process.argv[3], "utf8"))) {
  const els = {}, on = {window: {}, document: {}};
  // `els` is in document order and the FIRST element with an id wins, as `getElementById`'s does.
  for (const [id, tag, card] of s.els)
    if (!Object.prototype.hasOwnProperty.call(els, id))
      els[id] = {tagName: tag, open: false, scrolled: 0, scrollIntoView() { this.scrolled++; },
                 getAttribute: (n) => (n === "data-card" && card ? card : null)};
  const add = (where) => (t, f) => { (on[where][t] = on[where][t] || []).push(f); };
  const location = {hash: s.hash};
  const ctx = {location, window: {addEventListener: add("window")},
               document: {addEventListener: add("document"),
                          getElementById: (id) => Object.prototype.hasOwnProperty.call(els, id) ? els[id] : null}};
  let err = null;
  try {
    vm.runInNewContext(src, ctx);
    for (const st of s.steps || []) {
      if (st.fold) els[st.fold].open = false;
      if (st.hash !== undefined) location.hash = st.hash;
      if (st.fire === "hashchange") (on.window.hashchange || []).forEach((f) => f({}));
      if (st.fire === "click") {
        const a = {getAttribute: (n) => (n === "href" ? st.href : null)};
        const target = {closest: (sel) => (sel.indexOf(".tindex") !== -1 ? a : null)};
        (on.document.click || []).forEach((f) => f({target}));
      }
    }
  } catch (e) { err = String(e); }
  const ids = Object.keys(els).sort();
  out[s.name] = {err, open: ids.filter((k) => els[k].open), scrolled: ids.filter((k) => els[k].scrolled)};
}
process.stdout.write(JSON.stringify(out));
"""


def run_hash_script(js: str, scenarios: list[dict]) -> dict | str:
    """{scenario name: {err, open, scrolled}} from RUNNING `js` per scenario; a str is CANNOT RUN."""
    import json
    import shutil
    node = shutil.which("node")
    if not node:
        return "CANNOT RUN: no `node` on PATH — the hash handler was NOT run"
    with tempfile.TemporaryDirectory() as td:
        d, s, sc = (pathlib.Path(td) / n for n in ("drive.js", "page.js", "scen.json"))
        d.write_text(_HASH_DRIVER)
        s.write_text(js)
        sc.write_text(json.dumps(scenarios))
        r = subprocess.run([node, str(d), str(s), str(sc)], capture_output=True, text=True, timeout=60)
    if r.returncode != 0:
        return f"CANNOT RUN: the driver failed: {(r.stderr or r.stdout).strip()[:200]}"
    return json.loads(r.stdout)


def rendered_gap_counts(page: str, order: list[str]) -> dict[str, dict]:
    """Per card id: what its RENDERED markup says, read back from the HTML alone (review r1, Codex
    M2) — `heading` and `index` are the {glyph: n} the gap summaries print, `rows` the open rows its
    Known-gaps band lists as [(key, glyph)]. Shares no code with `open_gaps` / `gap_label`, so a
    band that drops, duplicates or miscounts a row disagrees with the summaries beside it."""
    def summary(text: str | None) -> dict | None:
        if text is None:
            return None
        if text == "claims no area — gaps not counted":
            # An area-less node can hold no row, so its sentence is an EMPTY count: a band that
            # still lists open rows under it disagrees. A literal, not `NO_AREA` — no shared code.
            return {}
        m = re.match(r"(\d+) gaps?(?: \((.*)\))?$", text)
        if not m:
            return {"unparsed": text}
        got = {g: int(c) for c, g in re.findall(r"(\d+)(\S+)", m.group(2) or "")}
        return got if sum(got.values()) == int(m.group(1)) else {"total≠parts": text}

    def glyph_of(row_html: str) -> tuple[str, str]:
        words = re.sub(r"<[^>]+>", "", row_html).split()
        return (words[0] if words else "",
                words[1] if len(words) > 1 and words[1] in order else "·")

    out: dict[str, dict] = {}
    for chunk in page.split('<details class="node')[1:]:
        cid = re.match(r'[^"]*" id="([^"]*)"', chunk).group(1)
        head = re.search(r'<summary class="nhead">.*?<span class="gaps[^"]*">([^<]*)</span>', chunk, re.S)
        band = re.search(r'<span class="blab">Known gaps</span>(.*?)(?:<div class="band">|$)', chunk, re.S)
        # A SHARED row (`frag shared`) is listed under this node and counted under its primary, so it
        # is neither an open row here nor a closed one.
        rows = [(cls, r) for cls, r in (re.findall(r'<div class="frag((?: closed| shared)*)">(.*?)</div>',
                                                   band.group(1), re.S) if band else [])
                if "shared" not in cls]
        line = re.search(rf'<a href="#{re.escape(cid)}">[^<]*</a>.*?<span class="gaps[^"]*">([^<]*)</span>',
                         page, re.S)
        out[html_lib.unescape(cid)] = {
            "heading": summary(html_lib.unescape(head.group(1)) if head else None),
            "index": summary(html_lib.unescape(line.group(1)) if line else None),
            "rows": [glyph_of(r) for closed, r in rows if not closed],
            "closed": [glyph_of(r) for closed, r in rows if closed]}
    return out


def rendered_tally(page: str) -> dict | None:
    """The page-top tally read back from the HTML alone — {"cols": [glyph], "rows": [(href, name,
    {glyph: n}, total)], "total": ({glyph: n}, total)} — or None when the page has none. Shares no code
    with `tally_html`, so a cell the writer got wrong is read as written."""
    m = re.search(r'<table class="tally">(.*?)</table>', page, re.S)
    if not m:
        return None
    cols = [html_lib.unescape(c) for c in re.findall(r'<th scope="col"[^>]*>([^<]*)</th>', m.group(1))][1:-1]
    rows, total = [], None
    for cls, tr in re.findall(r'<tr( class="ttot")?><th scope="row">(.*?)</tr>', m.group(1), re.S):
        head = re.match(r'(?:<a href="#([^"]*)">)?([^<]*)', tr)
        cells = [int(c) if c.isdigit() else c for c in re.findall(r'<td[^>]*>([^<]*)</td>', tr)]
        got = (dict(zip(cols, cells[:-1])), cells[-1] if cells else None)
        if cls:
            total = got
        else:
            rows.append((html_lib.unescape(head.group(1) or ""), html_lib.unescape(head.group(2)), *got))
    return {"cols": cols, "rows": rows, "total": total}


def tally_problems(page: str, want: int) -> list[str]:
    """What is wrong with the page's tally (backlog #767), [] when nothing. PURE.

    Every trunk row's cells and total are held to the card headings RENDERED in the section it links
    to; the Total row's cells to those headings summed over every section; its grand total to `want`,
    the distinct open rows `g7_refusal` holds the cards to. Each cell is read by exactly one clause."""
    t = rendered_tally(page)
    if t is None:
        return ["the page has no tally"]
    cards: dict[str, dict[str, int]] = {}
    for chunk in page.split('<section class="trunk"')[1:]:
        m = re.match(r' id="([^"]*)"', chunk)
        sid = html_lib.unescape(m.group(1)) if m else ""
        sums = cards.setdefault(sid, {})
        for c in rendered_gap_counts(chunk.split("</section>")[0], []).values():
            for g, k in (c["heading"] if isinstance(c["heading"], dict) else {}).items():
                sums[g] = sums.get(g, 0) + (k if isinstance(k, int) else 0)
    out = [f"section {sid or '(no id)'} has no tally row" for sid in cards if sid not in {r[0] for r in t["rows"]}]
    everything: dict[str, int] = {}
    for href, name, cells, tot in t["rows"]:
        if href not in cards:
            out.append(f"tally row {name} links to no section")
            continue
        sec = cards[href]
        out += [f"tally {name} {g} says {cells.get(g, 0)}, its cards say {sec.get(g, 0)}"
                for g in sorted(set(cells) | set(sec)) if cells.get(g, 0) != sec.get(g, 0)]
        if tot != sum(sec.values()):
            out.append(f"tally {name} total says {tot}, its cards say {sum(sec.values())}")
    for sec in cards.values():
        for g, k in sec.items():
            everything[g] = everything.get(g, 0) + k
    cells, tot = t["total"] or ({}, None)
    out += [f"tally Total {g} says {cells.get(g, 0)}, the cards say {everything.get(g, 0)}"
            for g in sorted(set(cells) | set(everything)) if cells.get(g, 0) != everything.get(g, 0)]
    if tot != want:
        out.append(f"tally Total says {tot}, the backlog has {want} distinct open rows")
    return out


def g7_refusal(page: str, rows: list[dict]) -> str | None:
    """None when the page's PRIMARY open counts — every card heading's, read back from the markup —
    sum to the distinct open rows in `rows`, and its page-top tally agrees with them (`tally_problems`,
    backlog #767); else the REFUSED line `main` prints (G7's second clause, spec §2.3: it catches two
    siblings counting one row, which no per-node check can see). PURE.

    It reads the HEADINGS only. No severity order is passed: that order classifies a band row's
    glyph, which this sum never reads, so an order here would be a parameter nothing could vary."""
    total, unread = 0, []
    for cid, c in rendered_gap_counts(page, []).items():
        h = c["heading"]
        if not isinstance(h, dict) or not all(isinstance(v, int) for v in h.values()):
            unread.append(cid)
        else:
            total += sum(h.values())
    want = len({r["num"] for r in rows if not r.get("closed")})
    tally = tally_problems(page, want)
    if not unread and total == want and not tally:
        return None
    if not unread and total == want:
        return "REFUSED — G7, the page-top tally (backlog #767): " + "; ".join(tally) + "."
    return (f"REFUSED — G7: the cards' primary open-gap counts sum to {total}, but the backlog has "
            f"{want} distinct open rows" + (f"; unreadable counts on {unread}" if unread else "")
            + ". A row is counted under ONE node (its primary); the others show it as shared.")


def row_disagreements(page: str, order: list[str], expected: dict[str, dict]) -> list[str]:
    """Card ids whose RENDERED band rows differ from `expected` (review r2, Codex R2-2), sorted.

    `expected` is {card id: {"open": [(key, glyph)], "closed": [(key, glyph)]}}, written out by the
    caller — the identities, not just the severity totals `gap_disagreements` compares, so a band
    listing `#999 🟡` where `#2 🟡` belongs disagrees. A card on one side only disagrees, and so does
    an id two cards share (the reader would keep only one of them)."""
    ids = re.findall(r'<details class="node[^"]*" id="([^"]*)"', page)
    seen = rendered_gap_counts(page, order)
    bad = {html_lib.unescape(i) for i in ids if ids.count(i) > 1}
    for cid in set(seen) | set(expected):
        got = ({"open": seen[cid]["rows"], "closed": seen[cid]["closed"]} if cid in seen else None)
        want = expected.get(cid)
        if got is None or want is None or got != {"open": list(want["open"]), "closed": list(want["closed"])}:
            bad.add(cid)
    return sorted(bad)


def gap_disagreements(page: str, order: list[str]) -> list[str]:
    """Card ids whose heading or index summary disagrees with the open rows its own band lists."""
    bad = []
    for cid, c in rendered_gap_counts(page, order).items():
        listed: dict[str, int] = {}
        for _, g in c["rows"]:
            listed[g] = listed.get(g, 0) + 1
        keys = [k for k, _ in c["rows"]]
        if c["heading"] != listed or c["index"] != listed or len(keys) != len(set(keys)):
            bad.append(cid)
    return bad


# ---------------------------------------------------------------- collection (reads the tree)
_CHECK_ANCHORS = None


def anchor_documents(docs: pathlib.Path) -> dict[str, list[dict]]:
    """node slug -> the specs and plans whose `Anchor:` header names it (ADR-0010).

    ⛔ READ BY `check-anchors.anchored_slugs`, THE ONE HEADER READER (plan choice C10). This page
    carried its own, looser header regex; a second reader of one header is a second grammar for it,
    and the two can disagree about which documents a node has. ADRs are left out: a node's decisions
    are its own `adrs:` line. Loaded lazily and once, like `backlog_page`."""
    global _CHECK_ANCHORS
    if _CHECK_ANCHORS is None:
        _CHECK_ANCHORS = _load("check-anchors")
    adr_dir = f"docs/{_CHECK_ANCHORS.ADR_SUB}/"
    return {slug: [{"label": rel.rsplit("/", 1)[1], "href": f"/src/{rel}"}
                   for rel in rels if not rel.startswith(adr_dir)]
            for slug, rels in _CHECK_ANCHORS.anchored_slugs(docs).items()}


def git_subjects(n: int = 400) -> list[str] | None:
    """The last `n` commit subjects, or None when git cannot answer.

    ⛔ None IS NOT []. None is CANNOT RUN, and the page says so rather than rendering an empty
    Recent-changes band that looks like "nothing touched this".
    """
    try:
        r = subprocess.run(["git", "log", "--format=%s", f"-n{n}"], cwd=ROOT,
                           capture_output=True, text=True, timeout=20)
    except (OSError, subprocess.SubprocessError):
        return None
    return r.stdout.splitlines() if r.returncode == 0 else None


_BACKLOG_PAGE = None


def backlog_page():
    """`gen-backlog-page` as a module — the shipped backlog parser AND its severity map.

    Loaded lazily and once. Lazily so `--self-test` stays pure and a broken sibling cannot take
    this suite down with it; once because `collect` needs two things out of it. MEASURED before
    relying on it: importing it takes 0.06s and writes nothing, under a redirected `HOME`.
    """
    global _BACKLOG_PAGE
    if _BACKLOG_PAGE is None:
        _BACKLOG_PAGE = _load("gen-backlog-page")
    return _BACKLOG_PAGE


def backlog_rows() -> list[dict]:
    """Every backlog row, parsed by the SHIPPED backlog parser. Raises on an unparseable table."""
    # backlog #471 Task 5: the file the backlog page reads (`gen-backlog-page.BACKLOG`), never a second path to it.
    return backlog_page().parse(backlog_page().BACKLOG.read_text().split("\n"))


def _claims(nodes: list[Node]) -> dict[str, str]:
    """normalised area tag -> the slug of the FIRST node claiming it (the backlog page's tag rule)."""
    bp = backlog_page()
    claims: dict[str, str] = {}
    for n in nodes:
        for a in n.areas:
            claims.setdefault(bp.normalise_tag(a), n.slug)
    return claims


def _claimants(row: dict, claims: dict[str, str]) -> list[str]:
    """The slugs that `nearest_claim` each tag the row's cell writes, in CELL ORDER, once each."""
    bp = backlog_page()
    out: list[str] = []
    for leaf in bp.cell_tags(row["bundle"])[0]:
        area = bp.nearest_claim(leaf, claims)
        if area is not None and claims[area] not in out:
            out.append(claims[area])
    return out


def primary_node(row: dict, nodes: list[Node], claims: dict[str, str] | None = None) -> str | None:
    """The ONE node a backlog row is counted under (spec §6 Q12, decided 11-23). PURE.

    Its `epic: <slug>` parent when that names a node (backlog #394), whatever its tags; else the node
    claiming its FIRST tag (nearest claim); None when no tag is claimed (`check-features` refuses
    that row). `claims` is `_claims(nodes)`, passed by a caller placing many rows."""
    slugs = {n.slug for n in nodes}
    for kind, value in row.get("parents") or []:
        if kind == "epic" and value in slugs:
            return value
    claimants = _claimants(row, _claims(nodes) if claims is None else claims)
    return claimants[0] if claimants else None


def match_rows(nodes: list[Node], rows: list[dict]) -> dict[str, dict[str, list[dict]]]:
    """PURE over the backlog page's tag rule. Each node's backlog rows, by slug, in two halves.

    `"primary"`: the rows `primary_node` counts here. `"shared"`: the rows a tag of theirs places
    here while they are primary elsewhere — shown, marked shared, and counted nowhere here (G7). So a
    row tagged `(tooling) (comprehensibility)` still appears under both nodes (backlog #381), once
    each, and is counted once. A tag no node claims lands nowhere; `check-features` is what refuses
    that, and it reads the same two functions."""
    claims = _claims(nodes)
    out: dict[str, dict[str, list[dict]]] = {n.slug: {"primary": [], "shared": []} for n in nodes}
    for r in rows:
        primary = primary_node(r, nodes, claims)
        if primary is not None:
            out[primary]["primary"].append(r)
        for slug in _claimants(r, claims):
            if slug != primary:
                out[slug]["shared"].append((r, primary))
    for half in out.values():
        half["shared"] = [dict(r, shared=p) for r, p in half["shared"]]
    return out


def backlog_band(placed: dict[str, list[dict]], glyphs: dict[str, str]) -> list[dict]:
    """One node's Known-gaps entries from its `match_rows` halves, open first then by number. A
    shared entry carries `"shared": <its primary's slug>`, so the band marks it and `open_gaps`
    leaves it out of the count. PURE."""
    rows = list(placed.get("primary") or []) + list(placed.get("shared") or [])
    return [{
        "label": f"#{r['num']} {glyphs.get(r['sev'], '·')}"
                 + (f" (was {r['was']})" if r["was"] else "")
                 + f" {r['title']}",
        "href": page_markup.key_link("backlog", r["num"]),
        "num": r["num"],
        "sev": glyphs.get(r["sev"], "·"),
        "closed": r["closed"],
        **({"shared": r["shared"]} if r.get("shared") else {}),
    } for r in sorted(rows, key=lambda r: (r["closed"], r["num"]))]


def backlog_bands(nodes: list[Node], rows: list[dict]) -> dict[str, list[dict]]:
    """Each node's Known-gaps band, by slug: `match_rows` then `backlog_band`. PURE over the backlog
    page's tag rule. ⛔ THE ONE PLACEMENT: this page's `collect` and `/goal-tree`'s per-goal open-row
    line (backlog #768, `open_rows_by_node`) both read it, so the two pages cannot place a row apart."""
    matched = match_rows(nodes, rows)
    glyphs = sev_glyphs(backlog_page().SEVERITY)
    return {n.slug: backlog_band(matched[n.slug], glyphs) for n in nodes}


def open_rows_by_node(nodes: list, backlog_text: str) -> "dict[str, list | None]":
    """{slug: the node's OPEN, PRIMARY rows} — `open_gaps` over the band `backlog_bands` builds from
    `backlog_text`, parsed by the shipped backlog parser: exactly what a card on this page counts.
    `/goal-tree` calls this (backlog #768) and never counts a second way. A node whose card says
    `NO_AREA` (`claims_no_area`) maps to None, never `[]`: not counted is not zero (r1 CM1).

    ⛔ RAISES — never a silent zero (r1 XH1/CH1) — on an unparseable table, on ANY line the parser
    refused to read (its `unread` out-parameter: a dropped open row would undercount), and on a backlog
    with no row in an `Items` table (empty, table-less or garbled text parses to `[]` without raising)."""
    unread: list[str] = []
    rows = backlog_page().parse(backlog_text.split("\n"), unread=unread)
    if unread:
        raise ValueError(f"{len(unread)} backlog line(s) the row parser could not read, first {unread[0][:60]!r}")
    if not any(r.get("section") == "Items" for r in rows):
        raise ValueError("no row read from an Items table — an empty, table-less or garbled backlog, not 0 open rows")
    bands, slugs = backlog_bands(nodes, rows), by_slug(nodes)
    return {n.slug: None if claims_no_area(n, bands[n.slug], slugs) else open_gaps({"backlog": bands[n.slug]})
            for n in nodes}


def collect(nodes: list[Node]) -> tuple[dict[str, dict], dict]:
    """(fragments keyed by node slug, notes about what could not be derived)."""
    notes: dict = {}
    docs_by_slug = anchor_documents(DOCS)

    adr_files = {p.name[:4]: p.name for p in sorted((DOCS / "adr").glob("[0-9][0-9][0-9][0-9]-*.md"))}
    bands = backlog_bands(nodes, backlog_rows())
    reviews = sorted(p for p in (DOCS / "reviews").rglob("*.md")) if (DOCS / "reviews").is_dir() else []
    subjects = git_subjects()
    notes["git"] = subjects is not None
    prs = [s for s in (subjects or []) if PR_TAIL.search(s)]
    notes["prs_read"] = len(prs)

    out: dict[str, dict] = {}
    for n in nodes:
        f: dict[str, list] = {k: [] for k, _ in SECTIONS}

        f["backlog"] = bands[n.slug]

        # A number with no file is `check-features`' refusal (`adr_problems`), not this page's.
        for num in n.adrs:
            if num in adr_files:
                f["adr"].append({"label": f"ADR-{num} · {adr_files[num][5:-3].replace('-', ' ')}",
                                 "href": f"/src/docs/adr/{adr_files[num]}"})
        f["docs"].extend(docs_by_slug.get(n.slug, []))

        hits = [p for p in reviews if n.slug in p.stem]
        f["reviews"] = [{"label": p.name, "href": f"/src/{p.relative_to(ROOT)}"} for p in hits]

        words = slug_words(n.slug)
        f["changes"] = [{"label": s} for s in prs if subject_matches(s, n.slug, words)][:CHANGE_CAP]

        out[n.slug] = f
    return out, notes


# ---------------------------------------------------------------- rendering
CSS = """
  :root{--bg:#f6f5f2;--card:#fffefb;--ink:#1a1c22;--ink-soft:#4b5060;--ink-faint:#838a9b;
        --rule:#ddd9d0;--structure:#3f4bb8;--good:#1f7a55;--defect:#b03a2b;--pending:#8f6410;
        --structure-bg:#eceef9;--good-bg:#e7f2ec;--pending-bg:#f6efdd;
        --mono:ui-monospace,SFMono-Regular,"SF Mono",Menlo,Consolas,monospace;
        --ui:-apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,sans-serif}
  @media (prefers-color-scheme:dark){:root{--bg:#14151a;--card:#1c1e25;--ink:#d5d8e0;
        --ink-soft:#b4bac9;--ink-faint:#7d8496;--rule:#2e313b;--structure:#8f9bf0;--good:#5fc394;
        --defect:#e88a76;--pending:#d9a441;--structure-bg:#1b1e33;--good-bg:#16261f;
        --pending-bg:#262013}}
  :root[data-theme="dark"]{--bg:#14151a;--card:#1c1e25;--ink:#d5d8e0;--ink-soft:#b4bac9;
        --ink-faint:#7d8496;--rule:#2e313b;--structure:#8f9bf0;--good:#5fc394;--defect:#e88a76;
        --pending:#d9a441;--structure-bg:#1b1e33;--good-bg:#16261f;--pending-bg:#262013}
  :root[data-theme="light"]{--bg:#f6f5f2;--card:#fffefb;--ink:#1a1c22;--ink-soft:#4b5060;
        --ink-faint:#838a9b;--rule:#ddd9d0;--structure:#3f4bb8;--good:#1f7a55;--defect:#b03a2b;
        --pending:#8f6410;--structure-bg:#eceef9;--good-bg:#e7f2ec;--pending-bg:#f6efdd}
  body{font-family:var(--ui);color:var(--ink);background:var(--bg);line-height:1.55;
       -webkit-font-smoothing:antialiased}
  .wrap{max-width:62rem;margin:0 auto;padding:3rem 1.5rem 5rem;display:flex;flex-direction:column;
        gap:2.2rem}
  h1,h2,h3{margin:0;line-height:1.2;text-wrap:balance}
  p{margin:0;max-width:68ch}
  code{font-family:var(--mono);font-size:.88em}
  .mast{display:flex;flex-direction:column;gap:.85rem;border-bottom:2px solid var(--ink);
        padding-bottom:1.3rem}
  .eyebrow{font-family:var(--mono);font-size:.72rem;letter-spacing:.13em;text-transform:uppercase;
           color:var(--ink-faint)}
  h1{font-size:clamp(1.8rem,4.4vw,2.6rem);font-weight:620;letter-spacing:-.022em}
  .standfirst{font-size:1.05rem;color:var(--ink-soft);max-width:62ch}
  .built{font-size:.9rem;color:var(--ink-soft);max-width:66ch;border-left:3px solid var(--pending);
         background:var(--pending-bg);padding:.6rem .9rem;border-radius:3px}
  .trunk{display:flex;flex-direction:column;gap:1rem}
  .tname{font-family:var(--mono);font-size:.78rem;letter-spacing:.14em;text-transform:uppercase;
         color:var(--ink-faint);border-bottom:1px solid var(--rule);padding-bottom:.4rem}
  .node{background:var(--card);border:1px solid var(--rule);border-left:3px solid var(--structure);
        border-radius:3px;padding:1.1rem 1.25rem;display:flex;flex-direction:column;gap:.85rem}
  .node.absent{border-left-color:var(--pending)}
  .tindex{background:var(--card);border:1px solid var(--rule);border-radius:3px;
          padding:1rem 1.25rem;display:flex;flex-direction:column;gap:.7rem}
  .ilab{font-family:var(--mono);font-size:.7rem;letter-spacing:.1em;text-transform:uppercase;
        color:var(--ink-faint)}
  .igroup{display:flex;flex-direction:column;gap:.25rem}
  .iname{font-family:var(--mono);font-size:.74rem;letter-spacing:.14em;text-transform:uppercase;
         color:var(--ink-soft);font-weight:600}
  .tindex ul{list-style:none;margin:0;padding-left:1.1rem;display:flex;flex-direction:column;
             gap:.15rem}
  .tindex ul ul{border-left:1px solid var(--rule);margin:.15rem 0 .1rem .3rem;padding-left:.9rem}
  .tindex li{font-size:.86rem;line-height:1.5;overflow-wrap:anywhere}
  .tindex li > a{font-family:var(--mono);font-weight:600;color:var(--structure);
                 text-decoration:none;margin-right:.35rem}
  .tindex li > a:hover{text-decoration:underline}
  .tindex .state{font-size:.62rem;padding:.05rem .35rem;margin-right:.35rem}
  .gaps{font-family:var(--ui);font-size:.8rem;color:var(--ink-faint);white-space:nowrap;
        font-variant-numeric:tabular-nums;letter-spacing:.14em}
  .gaps.open{color:var(--pending)}
  /* backlog #767: the gap label leads a heading at the slug's weight; the state badge follows, quiet. */
  .nhead .gaps{font-size:1.02rem;font-weight:600;letter-spacing:.04em}
  .tindex .gaps{font-size:.86rem;font-weight:600;letter-spacing:.04em;margin-right:.35rem}
  .state.built,.state.notbuilt{background:transparent;border-color:var(--rule);font-size:.62rem}
  .state.built{color:var(--ink-faint)}
  .tallywrap{max-width:100%;overflow-x:auto}
  .tally{border-collapse:collapse;background:var(--card);border:1px solid var(--rule);
         font-variant-numeric:tabular-nums;font-size:.9rem;color:var(--ink)}
  .tally caption{caption-side:top;text-align:left;font-family:var(--mono);font-size:.7rem;
                 letter-spacing:.1em;text-transform:uppercase;color:var(--ink-faint);padding-bottom:.4rem}
  .tally th,.tally td{padding:.35rem .7rem;border-bottom:1px solid var(--rule);text-align:right}
  .tally th[scope="row"],.tally thead th:first-child{text-align:left;font-family:var(--mono);
         font-size:.78rem;letter-spacing:.08em}
  .tally th[scope="row"] a{color:var(--structure);text-decoration:none}
  .tally th[scope="row"] a:hover{text-decoration:underline}
  .tally .tot,.tally .ttot th,.tally .ttot td{font-weight:650}
  .tally .ttot th,.tally .ttot td{border-top:2px solid var(--ink-soft);border-bottom:0}
  .subtree{font-family:var(--ui);font-size:.74rem;color:var(--ink-faint);white-space:nowrap;
           margin-left:.5rem;font-variant-numeric:tabular-nums}
  .frag.shared{opacity:.78}
  .shared-of{font-family:var(--ui);font-size:.74rem;color:var(--ink-faint);white-space:nowrap}
  details.node > summary{cursor:pointer;list-style:none}
  details.node > summary::-webkit-details-marker{display:none}
  /* The fold marker hangs off the SLUG, not the wrapping summary, so it wraps with the slug
     instead of standing alone on its own line at 390px (review r1 m5). */
  details.node > summary .slug::before{content:"▸";color:var(--ink-faint);font-size:.8rem;
                                       margin-right:.45rem;font-weight:400}
  details.node[open] > summary .slug::before{content:"▾"}
  details.node:not([open]){padding-top:.7rem;padding-bottom:.7rem}
  details.node{display:block}
  details.node > summary ~ *{margin-top:.85rem}
  .kids{display:flex;flex-direction:column;gap:.8rem;margin-left:1.5rem;margin-top:.8rem}
  .kids .node{border-left-width:2px}
  .nhead{display:flex;flex-wrap:wrap;align-items:baseline;gap:.6rem 1rem}
  .slug{font-family:var(--mono);font-size:1.02rem;font-weight:600;color:var(--structure)}
  .node.absent .slug{color:var(--pending)}
  .state{font-family:var(--mono);font-size:.7rem;letter-spacing:.08em;text-transform:uppercase;
         padding:.16rem .45rem;border-radius:2px;border:1px solid var(--rule);color:var(--ink-faint)}
  .state.built{color:var(--good);background:var(--good-bg);
               border-color:color-mix(in srgb,var(--good) 35%,transparent)}
  .state.notbuilt{color:var(--pending);background:var(--pending-bg);
                  border-color:color-mix(in srgb,var(--pending) 40%,transparent)}
  .meta{font-family:var(--mono);font-size:.74rem;color:var(--ink-faint);margin-left:auto}
  .purpose{font-size:.98rem;color:var(--ink-soft);max-width:66ch}
  .why{font-size:.92rem;color:var(--ink-soft);max-width:66ch;border-left:2px solid var(--pending);
       padding-left:.8rem}
  .why b{color:var(--pending)}
  .band{display:flex;flex-direction:column;gap:.35rem}
  .blab{font-family:var(--mono);font-size:.68rem;letter-spacing:.11em;text-transform:uppercase;
        color:var(--ink-faint)}
  .frag{display:flex;gap:.5rem;align-items:baseline;padding:.12rem 0;font-size:.87rem;
        color:var(--ink-soft);max-width:72ch}
  .frag a{color:var(--structure);text-decoration:underline;text-underline-offset:3px;
          text-decoration-color:color-mix(in srgb,var(--structure) 45%,transparent)}
  .frag a:hover{text-decoration-color:var(--structure)}
  details.more{border-top:1px solid var(--rule);padding-top:.3rem;margin-top:.2rem}
  details.more summary{cursor:pointer;font-family:var(--mono);font-size:.76rem;
                       color:var(--ink-faint)}
  .absent-note{font-size:.86rem;color:var(--ink-faint);font-style:italic}
  .warn{border-left:3px solid var(--defect);background:var(--card);padding:.7rem 1rem;
        font-size:.9rem;color:var(--defect);border-radius:3px}
  footer{border-top:1px solid var(--rule);padding-top:1.1rem;display:flex;flex-direction:column;
         gap:.6rem;font-size:.82rem;color:var(--ink-faint)}
  .legend{max-width:70ch}
  a{color:var(--structure)}
  :focus-visible{outline:2px solid var(--structure);outline-offset:2px}
"""


def _frag_div(e, cls: str) -> str:
    """One band line. A SHARED row (G7) is marked `frag shared` and names its primary with a link of
    its own BESIDE the row's link — never inside it, which would nest an `<a>` in an `<a>`."""
    text, href = fragment_parts(e)
    # The row text sits INSIDE the row's link, so a key in it stays text (`inline_unlinked`),
    # or the page carries an `<a>` in an `<a>` — 29 rows did (backlog #470 review round 1).
    body = f'<a href="{esc(href)}">{inline_unlinked(text)}</a>' if href else inline_md(text)
    primary = e.get("shared") if isinstance(e, dict) else None
    if primary:
        to = page_markup.key_link("node", primary, view="features")
        name = f'<a href="{esc(to)}">{esc(primary)}</a>' if to else esc(primary)
        body += f' <span class="shared-of">shared · counted under {name}</span>'
        cls += " shared"
    return f'<div class="{cls}">{body}</div>'


def render_fragments(f: dict) -> list[str]:
    """Every band of one node's fragments. An EMPTY band is omitted; a capped one says so."""
    parts: list[str] = []
    for key, label in SECTIONS:
        entries = list(f.get(key) or [])
        if not entries:
            continue
        # Known gaps: a CLOSED row is not a gap, so it is counted and collapsed rather than
        # dropped — dropping it would make a node with twenty closed rows look untouched.
        entries, closed = split_closed(entries)
        cap = GAP_CAP if key == "backlog" else REVIEW_CAP if key == "reviews" else CHANGE_CAP
        shown, extra = entries[:cap], entries[cap:]
        if not shown and not closed:
            continue
        parts.append(f'<div class="band"><span class="blab">{label}</span>')
        for e in shown:
            parts.append(_frag_div(e, "frag"))
        if extra or closed:
            bits = []
            if extra:
                bits.append(f"{len(extra)} more")
            if closed:
                bits.append(f"{len(closed)} closed")
            parts.append(f'<details class="more"><summary>{" · ".join(bits)}</summary>')
            # A closed row is MARKED as closed, so the markup alone says which listed rows are
            # gaps — the self-test reads the counts back from it (`rendered_gap_counts`).
            for e, cls in [(e, "frag") for e in extra] + [(e, "frag closed") for e in closed]:
                parts.append(_frag_div(e, cls))
            parts.append("</details>")
        parts.append("</div>")
    return parts


def xview_html(slug: str) -> str:
    """The card heading's two links to the SAME node on the other two views (spec §3.5, G8) — each built by
    `page_markup.key_link("node", …)`, the one place a node href is built; where it gives none, the view's name alone."""
    links = [("goals", page_markup.key_link("node", slug, view="goals")),
             ("goal-tree", page_markup.key_link("node", slug, view="goal-tree"))]
    return ('<span class="xviews">'
            + " ".join(f'<a class="xview" href="{esc(h)}">{esc(v)}</a>' if h else esc(v) for v, h in links) + "</span>")


def render_node(n: Node, fragments: dict, order: list[str], nodes_by_slug: dict[str, Node]) -> str:
    """One card, FOLDED: the heading (slug, state, open gaps by severity) is the `<summary>`, so a
    folded card still says whether `built` means finished. The index's links open it (OPEN_HASH_JS)."""
    absent = n.state == "absent"
    f = fragments.get(n.slug) or {}
    n_frag = sum(len(f.get(k) or []) for k, _ in SECTIONS)
    cid = frag_id(n.slug)
    # ⛔ THE OLD IDS (spec §3.5): each an EMPTY element in the summary — visible on a folded card —
    # naming its card in `data-card`, which OPEN_HASH_JS follows to open it.
    sids = "".join(f'<span class="sid" id="{esc(i)}" data-card="{esc(cid)}"></span>'
                   for i in card_second_ids(n))
    parts = [f'<details class="node{" absent" if absent else ""}" id="{esc(cid)}">',
             f'<summary class="nhead">{sids}',
             f'<span class="slug">{esc(n.slug)}</span>',
             # ⛔ BACKLOG #767: the open-gap label FIRST, at heading weight; the state badge after it,
             # de-emphasised — led by a green `built`, a page with hundreds of open rows read as finished.
             gaps_html(n, fragments, order, nodes_by_slug),
             subtree_html(n, fragments, nodes_by_slug),
             state_html(n),
             xview_html(n.slug),
             f'<span class="meta">{n_frag} fragment(s)</span>',
             "</summary>",
             f'<p class="purpose">{inline_md(n.purpose)}</p>']
    if absent:
        # ⛔ THE HALF OF THIS PAGE THAT THE FIRST DESIGN COULD NOT SHOW. A necessary feature that
        # does not exist has no spec, no backlog row and no code — so a rule requiring every node to
        # carry a fragment made its absence permanently invisible. The reason line IS the evidence.
        parts.append(f'<p class="why"><b>expected because</b> '
                     f'{inline_md(n.expected_because or "")}</p>')
        if not n_frag:
            parts.append('<span class="absent-note">No fragment defines it — that is what '
                         "<code>absent</code> means, and the line above is the whole argument "
                         "for the node.</span>")
    else:
        body = render_fragments(f)
        if body:
            parts.extend(body)
        elif n.state == "built":
            # A `built` node with nothing under it is a check-features.py failure, not a display
            # state — but the page must not render it as a blank card either.
            parts.append('<span class="absent-note">Built, but this page could derive no '
                         "fragment — check-features.py should have refused this node.</span>")
    parts.append("</details>")
    return "\n".join(parts)


def refresh_hook_installed(root: pathlib.Path) -> bool:
    """Does the project at `root` rebuild this page by hook? Its settings name the hook's script, and the script is
    there. Settings that are absent, or that nobody can read as JSON, run no hook."""
    try:
        text = (root / ".claude/settings.json").read_text(encoding="utf-8")
        json.loads(text)
    except (OSError, ValueError):
        return False
    return "regen-features-page.sh" in text and (root / ".claude/hooks/regen-features-page.sh").is_file()


def built_html(built_at: str, prs_read: int, hooked: bool) -> str:
    """The paragraph that says how old the page is. It speaks of the refresh hook only where there is one. PURE."""
    lead = f'<p class="built"><strong>Built {esc(built_at)}.</strong>'
    if not hooked:
        return (f"{lead} This page is as old as that. Build it again with\n"
                "    <code>python3 scripts/gen-features-page.py</code>.</p>")
    return f"""{lead} Five of this page's six sources are
    files, and the regen hook rebuilds it when one changes. The sixth is <code>git log</code>,
    which no file-watcher can see: merging a PR changes what <em>Recent changes</em> should say and
    fires no hook. That section — and only that one — can lag; this timestamp is how you tell.
    {esc(str(prs_read))} PR subjects were read at that moment.</p>"""


def render(nodes: list[Node], fragments: dict, built_at: str = "",
           notes: dict | None = None, problems=(), generated_at: str = "", trunks=()) -> str:
    """The whole page fragment. `built_at` defaults to NOW, and that default is the point.

    ⚠ The timestamp is not decoration. Five of the six sources are files the regen hook watches; the
    sixth is `git log`, which no file-watcher can see, so the Recent-changes band can lag commits
    made without touching a watched file. Printing when the page was built is what lets a reader
    tell. It is a parameter so a caller that needs a byte-stable page can pass one.
    """
    built_at = built_at or _dt.datetime.now().isoformat(timespec="minutes")
    notes = notes or {}
    built = sum(1 for n in nodes if n.state == "built")
    order = sev_order()
    # The index sits ABOVE the build note, so a phone's first screen carries the tree (review r1 m4).
    index_html = render_index(nodes, fragments, order)
    body: list[str] = []
    slugs = by_slug(nodes)

    def cards(entries: list) -> None:
        for node, kids in entries:
            body.append(render_node(node, fragments, order, slugs))
            if kids:
                body.append('<div class="kids">')
                cards(kids)
                body.append("</div>")

    # `trunks` (`map_trunks`) adds a trunk that holds no node: a section with no cards and a row of 0s.
    tally = trunk_tally(nodes, fragments, trunks)
    for (trunk, tnode, entries), (_, sid, _) in zip(sections(nodes, trunks), tally):
        body.append(f'<section class="trunk" id="{esc(sid)}">'
                    f'<h2 class="tname">{esc(trunk)}</h2>')
        if tnode is not None:
            body.append(render_node(tnode, fragments, order, slugs))
        cards(entries)
        body.append("</section>")

    warn = ""
    if problems:
        warn = ('<p class="warn"><b>docs/features.md does not validate</b> — '
                f'{len(problems)} problem(s), so this page may be rendering a tree its own check '
                'refuses. Run <code>python3 scripts/check-features.py</code>.</p>')
    git_note = ("" if notes.get("git", True) else
                '<p class="warn"><b>git could not be read</b>, so the Recent changes bands are '
                "EMPTY BECAUSE NOTHING WAS MEASURED — not because nothing touched these "
                "features. Treat that section as NOT RUN.</p>")

    # ⚠ The legend writes “Not built” with a capital on purpose: the self-test looks for the lower-case marker on a
    # card, and a legend carrying it too would satisfy that case with the node missing from the page.
    # ⛔ backlog #886: the head carries the mark that tells the Ask answerer this page is REBUILT on every Refresh.
    return f"""{ask_answerer.regenerated_head("Features — what this system does, and what it deliberately does not", "gen-features-page.py")}
<style>{CSS}
{page_chrome.chrome_css()}</style>
<div class="ex-column wrap">
<header class="mast">
  <div class="eyebrow">Derived from docs/features.md · nothing here is a second copy</div>
  <h1>Features</h1>
  {page_chrome.chrome_bar("features", generated_at)}
  <p class="standfirst">One folded card per node of the feature tree, indexed below.
    <strong>{len(nodes)}</strong> nodes, <strong>{built}</strong> built,
    <strong>{absence_line(nodes)}</strong>. A node says what it is <em>for</em>; everything
    beneath it — gaps, decisions, specs, reviews, changes — is derived from declarations those
    fragments already carry.</p>
  {warn}{git_note}
</header>
{tally_html(tally, tally_columns(tally, order))}
{index_html}
{built_html(built_at, notes.get("prs_read", 0), refresh_hook_installed(ROOT))}
{"".join(body)}
<footer>
  <p class="legend"><strong>Two of the six sources are keyword matches: each can miss one, or attach one that
    belongs elsewhere.</strong> A review is matched to a node by its file name, and a commit by its subject, where one
    word of the node’s slug can be enough. A commit can be matched only if it is among the most recent and its subject
    ends in “(#N)”, the form of a pull request number. Of the commits matched to a node, at most five are shown.</p>
  <p class="legend"><strong>A node marked <em>“Not built”</em> is information, not a gap in the
    page.</strong> A necessary feature that does not exist has no spec, no row and no code; a page
    that only rendered what exists could never show it. The one-line
    <code>expected-because:</code> is the only barrier to entry, and it is deliberately the only
    one.</p>
  <p class="legend">Tree: <code>docs/features.md</code> · Rendered by
    <code>scripts/gen-features-page.py</code>.</p>
</footer>
</div>
<script>{page_chrome.chrome_script()}</script>
<script>{OPEN_HASH_JS}</script>
"""


def _has_tray(html: str) -> bool:
    return all(m in html for m in TRAY_MARKERS)


def _keeps_tray(page: pathlib.Path) -> bool:
    """Is there a page at `page` that this build must not replace by one without the Ask tray? A page that cannot be
    read, or is not UTF-8, counts: only a page seen to have no tray may lose what it might have."""
    if not page.exists():
        return False
    try:
        return _has_tray(page.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError):
        return True


@contextlib.contextmanager
def _folder_locked(folder: pathlib.Path):
    """Hold the one lock under which pages are put in `folder`. The lock is on the folder itself, so it leaves no file.
    Another run's is waited for: it is held for a read and two renames. `OSError` where it cannot be taken."""
    fd = os.open(folder, os.O_RDONLY)
    try:
        fcntl.flock(fd, fcntl.LOCK_EX)
        yield
    finally:
        os.close(fd)


def _compose(content: pathlib.Path, private: pathlib.Path, page: pathlib.Path, *source: str) -> subprocess.CompletedProcess:
    """One run of brief-compose.py: the fragment `content` with the Ask tray, written to `private` and not to `page`,
    the page it is meant for, which is no source of its own tray. It runs from the caller's folder, and is handed a
    whole path for the page root, so both programs mean one place by it."""
    env = dict(os.environ)
    root = env.get("EXPLAINER_SERVE_ROOT", "").strip()
    if root:
        env["EXPLAINER_SERVE_ROOT"] = os.path.abspath(os.path.expanduser(root))
    return subprocess.run(
        [sys.executable, str(ROOT / "scripts" / "brief-compose.py"),
         "--content", str(content), "--slug", "features", "--out", str(private), "--exclude", str(page),
         "--title", "Features — what this system does, and what it deliberately does not", *source],
        env=env, capture_output=True, text=True)


def _seed_retry(rc: int, output: str) -> tuple[list[str], str]:
    """`brief-compose.seed_retry` for a compose that ended `rc` and printed `output`: (one retry's arguments, a note).
    ([], "") when this tree has no composer, and a note alone when it has one that will not load in this process or
    lacks the function. The guard is here, not there: a file that will not load cannot guard its own load."""
    if not (ROOT / "scripts/brief-compose.py").is_file():
        return [], ""
    try:
        return _load("brief-compose").seed_retry(rc, output, ROOT)
    except (Exception, SystemExit) as exc:      # noqa: BLE001 - reported with the page's own outcome
        return [], (f"   (no first-page retry: scripts/brief-compose.py would not load, or lacks seed_retry "
                    f"({exc.__class__.__name__}: {' '.join(str(exc).split())}))")


def write_page(fragment: str, out: pathlib.Path) -> tuple[str, str]:
    """Write the page at `out`: `fragment` with the Ask tray, or without it where no page there has one to lose.
    Returns (why it failed, why it has no tray); both empty when the page was written with its tray.

    ⛔ The composer never writes `out`. It writes into a private folder beside it, and only a page seen to have its tray
    is renamed over the old one, whatever the composer's exit code says. The folder is the page's own, so the rename
    stays on one disk, and it starts with a dot, so nothing takes a half-made page for a page. The fragment goes
    first: if the second rename fails, the page is the old one with its tray and the next build repairs the pair.

    Two runs may build one page at once. So the old page is read for its tray only here at the end, under the folder's
    lock, and no other run can put a page there between that read and the rename. The compose is outside the lock.

    A page that is a symlink is replaced by a file; what the link named is left as it was. A run that is killed leaves
    its dot folder behind, and no later build removes it."""
    page = pathlib.Path(os.path.abspath(out))
    private = None
    try:
        page.parent.mkdir(parents=True, exist_ok=True)
        private = pathlib.Path(tempfile.mkdtemp(prefix=".features-", dir=page.parent))
        content, built = private / ".content", private / page.name
        content.write_text(fragment, encoding="utf-8")
        ran, note = _compose(content, built, page), ""
        if ran.returncode != 0:
            source, note = _seed_retry(ran.returncode, ran.stderr + ran.stdout)
            if source:
                ran = _compose(content, built, page, *source)
                note = f"   (re-run once with {' '.join(source)}; that failed too)"
        why = ran.stderr.strip() or ran.stdout.strip() or "no output"
        if ran.returncode != 0:
            fault = f"brief-compose.py exited {ran.returncode}: {' '.join(why.split())}"
        elif not built.is_file():
            fault = "brief-compose.py exited 0 and wrote no page"
        elif not _has_tray(built.read_text(encoding="utf-8", errors="replace")):
            fault = "brief-compose.py exited 0 and wrote a page without the Ask tray"
        else:
            name = f"{page.stem}.fragment.html"
            with _folder_locked(page.parent):
                os.replace(private / name, page.with_name(name))
                os.replace(built, page)
            return "", ""
        with _folder_locked(page.parent):
            kept = _keeps_tray(page)
            if kept:
                return fault, ""
            built.write_text(fragment, encoding="utf-8")
            os.replace(built, page)
        said = why.splitlines() if ran.returncode != 0 else [fault]
        return "", "\n".join(["   " + line for line in said] + ([note] if note else []))
    except OSError as exc:
        return " ".join(str(exc).split()), ""
    finally:
        if private is not None:
            shutil.rmtree(private, ignore_errors=True)


# ---------------------------------------------------------------- self-test
# The page root cases run this generator, and the backlog generator beside it, as a CHILD in a small tree made for the
# run, so the page root, the home folder and the folder it runs from are the case's own and every file it makes is seen.
_ROOT_FILES = ("page_chrome.py", "page_markup.py", "ask_answerer.py", "backlog_vocab.py", "check-docs.py",
               "check-features.py", "check-anchors.py", "gen-backlog-page.py", "brief-compose.py")
_ROOT_TEMPLATES = ("features-template.md", "backlog-template.md")
_ROOT_SEED = ".agents/skills/explain-topic/seed-page.html"      # a page that holds the Ask tray, for the composer to lift
_ROOT_TREE = "## SITE\n### lantern\nstate: built\nfor: Lights the path.\nareas: garden\n"
_ROOT_BACKLOG = ("# Backlog\n\n## Items\n\n| # | Item | Touches | Size | Bundle | Status |\n"
                 "|---|------|---------|------|--------|--------|\n| 3 | 🟡 **wick** | x | S | (garden) | open |\n")


def _own_link(box: pathlib.Path) -> None:
    (box / "tree/docs").rename(box / "docs_real")
    (box / "tree/docs").symlink_to(box / "docs_real")


def _other_link(box: pathlib.Path) -> None:
    (box / "real").mkdir()
    (box / "lnk").symlink_to(box / "real")


# (setting, EXPLAINER_SERVE_ROOT below the box, or None for unset, the folder to run from, what to make first, and the
# answer: the page's folder, or the words of the refusal). The answers are written out, never asked of `served_root`.
_ROOT_SETTINGS = (
    ("unset", None, "tree", None, "<w>/owner/explainers/"),
    ("blank", "  ", "tree", None, "<w>/owner/explainers/"),
    ("own, present", "tree/docs/explainers", "tree", lambda b: (b / "tree/docs/explainers").mkdir(),
     "<w>/tree/docs/explainers/"),
    ("own, missing", "tree/docs/explainers", "tree", None, "<w>/tree/docs/explainers/"),
    ("own, missing, run from a subfolder", "tree/docs/explainers", "tree/scripts", None, "names no directory"),
    ("a file", "else", "tree", lambda b: (b / "else").write_text("x"), "names a file, not a directory"),
    ("elsewhere, missing", "nope", "tree", None, "names no directory"),
    ("own, docs a symlink", "tree/docs/explainers", "tree", _own_link, "through a symlink"),
    ("elsewhere, a symlink", "lnk", "tree", _other_link, "<w>/lnk/"),
)


@functools.lru_cache(maxsize=None)
def _root_bytecode() -> tuple:
    """(cache file name, its bytes) for each script a box holds, compiled once. A box is given them, so its run does not
    compile what it imports. Python checks each against its script's text, so one that a `prep` rewrites is compiled
    again."""
    here = pathlib.Path(__file__).resolve().parent
    with tempfile.TemporaryDirectory() as td:
        made = [pathlib.Path(importlib.util.cache_from_source(str(here / n))).name for n in _ROOT_FILES]
        for name, cache in zip(_ROOT_FILES, made):
            py_compile.compile(str(here / name), str(pathlib.Path(td) / cache), doraise=True,
                               invalidation_mode=py_compile.PycInvalidationMode.CHECKED_HASH)
        return tuple((cache, (pathlib.Path(td) / cache).read_bytes()) for cache in made)


def _root_run(gen: str, argv: tuple = (), serve: str | None = None, cwd: str = "tree", prep=None,
              runner: bool = False) -> dict:
    """One run of `gen` in a fresh box: its exit code, its words with the box written `<w>`, every path it made, every
    file there before it that it altered or removed, and the text of each page it made or altered. The box's own path
    holds a space, as a project's may. `runner`: as `regen-pages.py` runs it, told where the main checkout is."""
    here = pathlib.Path(__file__).resolve().parent
    with tempfile.TemporaryDirectory(prefix="a box ") as td:
        box = pathlib.Path(td).resolve()
        (box / "tree/scripts/__pycache__").mkdir(parents=True)
        (box / "tree/docs").mkdir()
        (box / "owner").mkdir()
        for name in (pathlib.Path(__file__).name, *_ROOT_FILES, *_ROOT_TEMPLATES):
            shutil.copy2(here / name, box / "tree/scripts" / name)
        for name, code in _root_bytecode():
            (box / "tree/scripts/__pycache__" / name).write_bytes(code)
        (box / "tree/docs/features.md").write_text(_ROOT_TREE)
        (box / "tree/docs/backlog.md").write_text(_ROOT_BACKLOG)
        if prep is not None:
            prep(box)
        env = {k: v for k, v in os.environ.items() if k not in ("EXPLAINER_SERVE_ROOT", "REGEN_MAIN_CHECKOUT")}
        env.update(HOME=str(box / "owner"), PYTHONDONTWRITEBYTECODE="1", **({"REGEN_MAIN_CHECKOUT": str(box)} if runner else {}))
        if serve is not None:
            # `./x` stays relative, read from `cwd`; any other name is a folder of the box.
            env["EXPLAINER_SERVE_ROOT"] = str(box / serve) if serve.strip() and serve[:2] != "./" else serve
        before = set(box.rglob("*"))
        held = {p: p.read_bytes() for p in before if os.path.isfile(p)}   # `is_file` raises in a shut folder before 3.14
        r = subprocess.run([sys.executable, str(box / "tree/scripts" / gen), *(a.replace("<w>", str(box)) for a in argv)],
                           cwd=box / cwd, env=env, capture_output=True, text=True, timeout=120)
        page = re.search(r"^wrote (/.+?)(?:  \(|$)", r.stdout, re.M)
        after = {p.relative_to(box).as_posix(): p for p in box.rglob("*.html") if p.is_file()}
        return {"rc": r.returncode, "out": r.stdout.replace(str(box), "<w>").strip(),
                "err": r.stderr.replace(str(box), "<w>").strip(),
                "made": sorted(p.relative_to(box).as_posix() for p in set(box.rglob("*")) - before),
                "changed": sorted(p.relative_to(box).as_posix() for p, b in held.items()
                                  if not p.is_file() or p.read_bytes() != b),
                "html": {rel: p.read_text(errors="replace") for rel, p in after.items() if p.read_bytes() != held.get(p)},
                "page": pathlib.Path(page.group(1)).read_text() if page else ""}


def _tray_page_in(folder: str):
    """A `prep`: put a page that holds the Ask tray in `folder` of the box."""
    def prep(box: pathlib.Path) -> None:
        (box / folder).mkdir(parents=True, exist_ok=True)
        (box / folder / "2026-01-01-topic-seed.html").write_bytes(
            (pathlib.Path(__file__).resolve().parent.parent / _ROOT_SEED).read_bytes())
    return prep


def _pages_in(folder: str, *names: str):
    """A `prep`: `folder` of the box, holding a stand-in for each page named."""
    def prep(box: pathlib.Path) -> None:
        (box / folder).mkdir(parents=True, exist_ok=True)
        for name in names:
            (box / folder / f"{name}.html").write_text("<p>a stand-in page</p>")
    return prep


def _unwired(box: pathlib.Path) -> None:
    """A `prep`: this tree's page wiring check refuses every page."""
    with (box / "tree/scripts/page_chrome.py").open("a") as f:
        f.write("\n\ndef assert_wired(*_a, **_k):\n    raise SystemExit('not wired')\n")


def _same_size_edit(box: pathlib.Path) -> None:
    """A `prep`: one message of the composer reworded, with its file's size and time as they were."""
    script = box / "tree/scripts/brief-compose.py"
    was, text = script.stat(), script.read_text()
    script.write_text(text.replace("or unset it.", "or UNSET it."))
    os.utime(script, ns=(was.st_atime_ns, was.st_mtime_ns))


def _root_faults(setting: str, answer: str, backlog: dict, features: dict) -> list[str]:
    """PURE. What is wrong with two `--print-out` runs under one setting: each must give `answer`, the two must agree
    with the file name exchanged, and neither may make anything."""
    said = {"backlog-table": backlog, "features": features}
    accepted = answer.startswith("<w>")
    bad = []
    for page, r in said.items():
        right = ((r["rc"], r["out"], r["err"]) == (0, f"{answer}{page}.html", "") if accepted else
                 r["rc"] == 2 and r["out"] == "" and answer in r["err"])
        bad += [] if right else [f"{setting}: {page} answered rc {r['rc']} {r['out']}{r['err'][-160:]}"]
        bad += [f"{setting}: {page} made {r['made']}"] if r["made"] else []
    if (features["rc"], features["out"].replace("features.html", "backlog-table.html"), features["err"]) != (
            backlog["rc"], backlog["out"], backlog["err"]):
        bad.append(f"{setting}: the two generators differ")
    return bad


def _cut_j_cases(check) -> None:
    """The features page goes under the one page root, `brief-compose.py`'s `served_root`."""
    from concurrent.futures import ThreadPoolExecutor
    me = pathlib.Path(__file__).name
    _root_bytecode()                            # compiled here, before the runs that share it
    with ThreadPoolExecutor(6) as pool:
        nine = [(name, answer, *(pool.submit(_root_run, gen, ("--print-out",), serve, cwd, prep)
                                 for gen in ("gen-backlog-page.py", me)))
                for name, serve, cwd, prep, answer in _ROOT_SETTINGS]
        under_root = pool.submit(_root_run, me, (), "pages", "tree", _tray_page_in("pages"))
        # A page built by default links only to the pages beside it, so the three it links to are there.
        beside = _pages_in("owner/explainers", *OTHER_PAGES)
        at_home = pool.submit(_root_run, me, (), None, "tree", lambda b: (_tray_page_in("owner/explainers")(b), beside(b)))
        home_named = pool.submit(_root_run, me, ("--out", "<w>/owner/explainers/features.html"), None, "tree",
                                 _tray_page_in("owner/explainers"))
        out_named = pool.submit(_root_run, me, ("--out", "<w>/else/x.html"), "pages", "tree", _tray_page_in("pages"))
        fragment = pool.submit(_root_run, me, ("--fragment-only", "<w>/y.html"), "pages", "tree", _tray_page_in("pages"))
        fragment_bad = pool.submit(_root_run, me, ("--fragment-only", "<w>/z.html"), "nope")
        own_missing = pool.submit(_root_run, me, (), "tree/docs/explainers")
        own_refused = pool.submit(_root_run, me, (), "tree/docs/explainers", "tree",
                                  lambda b: (b / "tree/docs/features.md").write_text("no nodes\n"))
        relative = pool.submit(_root_run, me, (), "./pages", "else",
                               lambda b: [_tray_page_in(d)(b) for d in ("else/pages", "tree/pages")])
        unwired = pool.submit(_root_run, me, (), "tree/docs/explainers", "tree", _unwired)
        reworded = pool.submit(_root_run, me, ("--print-out",), "nope", "tree", _same_size_edit)
        nine = [(name, answer, b.result(), f.result()) for name, answer, b, f in nine]

    r = under_root.result()
    check("explain wave 3 cut J: with EXPLAINER_SERVE_ROOT set, the page is written under it, with its tray and the "
          "tree's node, and nothing is made under the home folder",
          (r["rc"], r["out"].split("  ")[0], r["made"], 'id="qbox"' in r["page"], "Lights the path." in r["page"]),
          (0, "wrote <w>/pages/features.html", ["pages/features.fragment.html", "pages/features.html"], True, True))
    check("explain wave 3 cut J: --print-out answers as the backlog generator does in each of the nine settings of "
          "EXPLAINER_SERVE_ROOT — the path with the file name exchanged, or the same refusal — and makes nothing",
          [bad for row in nine for bad in _root_faults(*row)], [])
    good = nine[0]
    check("explain wave 3 cut J: the nine-settings comparison refuses a path from another root",
          _root_faults(good[0], good[1], good[2], {**good[2], "out": "<w>/pages/features.html"}),
          ["unset: features answered rc 0 <w>/pages/features.html", "unset: the two generators differ"])
    check("explain wave 3 cut J: the nine-settings comparison refuses a run that made a folder",
          _root_faults(good[0], good[1], good[2],
                       {**good[2], "out": "<w>/owner/explainers/features.html", "made": ["owner/explainers"]}),
          ["unset: features made ['owner/explainers']"])
    answers = {name: f for name, _answer, _b, f in nine}
    check("explain wave 3 cut J: --print-out names the page under the root when it is set, and under the home folder "
          "when it is not; nothing is made",
          [(answers[k]["rc"], answers[k]["out"], answers[k]["made"]) for k in ("own, present", "unset")],
          [(0, "<w>/tree/docs/explainers/features.html", []), (0, "<w>/owner/explainers/features.html", [])])
    check("explain wave 3 cut J: --out and --fragment-only write where they are told and nothing in the root, and "
          "--fragment-only never asks for the root, so a missing one does not stop it",
          [(x["rc"], x["made"]) for x in (out_named.result(), fragment.result(), fragment_bad.result())],
          [(0, ["else", "else/x.fragment.html", "else/x.html"]), (0, ["y.html"]), (0, ["z.html"])])
    # The page's build time is the one thing two builds may differ in.
    dateless = lambda text: re.sub(r"\d{4}-\d\d-\d\d[ T]\d\d:\d\d", "<when>", text)
    r, named = at_home.result(), home_named.result()
    check("explain wave 3 cut J: with EXPLAINER_SERVE_ROOT unset the page goes where it always did, "
          "<HOME>/explainers/features.html, and is the page a run told that path writes",
          (r["rc"], r["made"], dateless(r["page"]) == dateless(named["page"]) != ""),
          (0, ["owner/explainers/features.fragment.html", "owner/explainers/features.html"], True))
    check("explain wave 3 cut J: the project's own docs/explainers, missing, is made once the page has rendered; a "
          "build refused before that makes nothing",
          ("tree/docs/explainers" in own_missing.result()["made"], own_refused.result()["rc"],
           own_refused.result()["made"]), (True, 2, []))
    r = relative.result()
    check("explain wave 3 cut J: a relative EXPLAINER_SERVE_ROOT is the caller's folder for the composer too, so the page "
          "lands where the run says and not in the generator's own project",
          (r["rc"], r["out"].split("  ")[0], r["made"]),
          (0, "wrote pages/features.html", ["else/pages/features.fragment.html", "else/pages/features.html"]))
    r = unwired.result()
    check("explain wave 3 cut J: a page whose wiring check fails is not written, and the missing docs/explainers is not made",
          (r["rc"], r["err"], r["made"]), (1, "not wired", []))

    check("explain wave 3 cut J: a box runs a script as its case left it, though the edit kept the file's size and time",
          "or UNSET it." in reworded.result()["err"], True)

    def imported(name: str) -> str:
        """What importing this file prints when EXPLAINER_SERVE_ROOT names `name`, a file: the root is not read."""
        import os
        with tempfile.TemporaryDirectory() as td:
            (pathlib.Path(td) / name).write_text("x")
            probe = ("import importlib.util, sys; s = importlib.util.spec_from_file_location('g', sys.argv[1]); "
                     "m = importlib.util.module_from_spec(s); s.loader.exec_module(m); "
                     "print(hasattr(m, 'DEFAULT_OUT'), callable(getattr(m, 'default_out', None)))")
            p = subprocess.run([sys.executable, "-c", probe, str(pathlib.Path(__file__).resolve())], timeout=60,
                               capture_output=True, text=True,
                               env={**os.environ, "EXPLAINER_SERVE_ROOT": str(pathlib.Path(td) / name)})
            return p.stdout.strip() or p.stderr.strip()[-300:]
    check("explain wave 3 cut J: importing the generator under a root that names a file raises nothing — the root is "
          "read when it runs, and no fixed DEFAULT_OUT is left", imported("a-file"), "False True")


# The cases below put what a run needs in its box with these. A `prep` takes the box.
def _all(*preps):
    return lambda box: [prep(box) for prep in preps]


def _seed_in(box: pathlib.Path) -> None:
    """The seed page this project ships, where the composer looks for it."""
    (box / "tree" / _ROOT_SEED).parent.mkdir(parents=True)
    (box / "tree" / _ROOT_SEED).write_bytes((pathlib.Path(__file__).resolve().parent.parent / _ROOT_SEED).read_bytes())


def _page_at(rel: str, tray: bool):
    """A page a reader already has at `rel`: one the composer could lift the Ask tray from, or one without it."""
    def prep(box: pathlib.Path) -> None:
        (box / rel).parent.mkdir(parents=True, exist_ok=True)
        (box / rel).write_text((pathlib.Path(__file__).resolve().parent.parent / _ROOT_SEED).read_text() if tray else
                               "<p>the page before this run</p>")
    return prep


def _composer(end: str, without: str = ""):
    """A stand-in `brief-compose.py`: it loads, answers what the real one answers (less the name `without`), and when
    run says so and does `end`, where `out` is the file it was told to write."""
    def prep(box: pathlib.Path) -> None:
        here = box / "tree/scripts"
        (here / "brief-compose.py").rename(here / "composer-real.py")
        (here / "brief-compose.py").write_text(f"""import importlib.util, pathlib, sys
here = pathlib.Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("composer_real", here / "composer-real.py")
real = importlib.util.module_from_spec(spec)
spec.loader.exec_module(real)
for name in ("served_root", "has_tray", "seed_retry"):
    if name != {without!r} and hasattr(real, name):
        globals()[name] = getattr(real, name)
if __name__ == "__main__":
    out = pathlib.Path(sys.argv[sys.argv.index("--out") + 1])
    (here.parent / "composer-ran").write_text("yes")
    {end}
""")
    return prep


def _broken_composer(box: pathlib.Path) -> None:
    (box / "tree/scripts/brief-compose.py").write_text("raise RuntimeError('broken at import')\n")


def _no_composer(box: pathlib.Path) -> None:
    (box / "tree/scripts/brief-compose.py").unlink()


def _replace_fails(call: int):
    """The generator's `os.replace` number `call` raises; 0 is every one. It first notes the private folder's parent, and
    whether that folder is locked: another opening of it is refused the lock."""
    def prep(box: pathlib.Path) -> None:
        with (box / "tree/scripts/page_chrome.py").open("a") as f:
            f.write(f"""

import fcntl as _fcntl, os as _os, sys as _sys
if _sys.argv[0].endswith("gen-features-page.py"):
    _real, _calls = _os.replace, []
    def _replace(a, b):
        _calls.append(a)
        if {call} in (0, len(_calls)):
            _folder = _os.path.dirname(_os.path.dirname(a))
            try:
                _fcntl.flock(_os.open(_folder, _os.O_RDONLY), _fcntl.LOCK_EX | _fcntl.LOCK_NB)
                _state = "with no lock"
            except BlockingIOError:
                _state = "under its lock"
            print("replacing from", _folder, _state, file=_sys.stderr)
            raise OSError("no room for it")
        return _real(a, b)
    _os.replace = _replace
""")
    return prep


def _no_locks(box: pathlib.Path) -> None:
    """A `prep`: a file system that cannot lock."""
    with (box / "tree/scripts/page_chrome.py").open("a") as f:
        f.write("\n\nimport fcntl as _fcntl\ndef _flock(*_a):\n    raise OSError('no locks here')\n_fcntl.flock = _flock\n")


def _hook(settings: str, script: bool):
    """This project's hook settings, and whether the script they may name is there."""
    def prep(box: pathlib.Path) -> None:
        (box / "tree/.claude/hooks").mkdir(parents=True)
        (box / "tree/.claude/settings.json").write_text(settings)
        if script:
            (box / "tree/.claude/hooks/regen-features-page.sh").write_text("exit 0\n")
    return prep


_HOOK_SETTINGS = '{"hooks": {"PostToolUse": [{"hooks": [{"command": ".claude/hooks/regen-features-page.sh"}]}]}}'
# A project that shares no node name, row title or area with the shipped templates, and has other counts.
_HARBOUR_TREE = ("## HARBOUR\nslug: harbour\nfor: An invented harbour.\n\n"
                 "### pilot-desk\nstate: built\nfor: Guides a vessel in.\nareas: (piloting)\n\n"
                 "### tide-table\nstate: built\nfor: Tells when the water is high.\nareas: (tides)\n\n"
                 "### crane-yard\nstate: built\nfor: Lifts cargo.\nareas: (cranes)\n\n"
                 "### lamp-room\nstate: built\nfor: Keeps the beacons lit.\nareas: (lamps)\n")
_HARBOUR_ROWS = ("Mark the northern shoal", "Print the spring tides", "Oil the third winch", "Weigh each sling",
                 "Replace a cracked lens", "Trim the wick")
_HARBOUR_BACKLOG = ("# Backlog\n\n## Items\n\n| # | Item | Touches | Size | Bundle | Status |\n"
                    "|---|------|---------|------|--------|--------|\n" + "".join(
                        f"| {n} | 🟡 **{t}** — why | x | S | ({area}) | open |\n" for n, (t, area) in enumerate(
                            zip(_HARBOUR_ROWS, ("piloting", "tides", "cranes", "cranes", "lamps", "lamps")), 11)))
_TEMPLATE_WORDS = ("reader-site", "welcome-screen", "setup-notes", "site-pages", "onboarding",
                   "Sketch the welcome screen a new reader lands on",
                   "Write the three-step setup note for the welcome screen",
                   "Search box drops a query that holds an accented letter", "Pick a colour scheme for printed pages")
# Some node names of the project this generator was written in: none may be fixed text of a page built elsewhere.
_HOME_NODES = ("summarise-a-playlist", "browse-the-library", "dig-deeper", "corrections-in-cloud", "share-and-download",
               "cloud-sync", "job-queue-and-worker-lifecycle", "serve-path-bounding", "spend-control",
               "stable-blob-addressing", "concurrency-safety", "access-control", "dev-infrastructure", "prod-smoke",
               "automated-test-suites", "guard-and-gate-harness", "dev-speed", "token-usage", "memory-recall",
               "comprehensibility-suite", "review-decides-itself", "process-harness")


def _template_world(box: pathlib.Path) -> None:
    for name in ("features", "backlog"):
        (box / f"tree/docs/{name}.md").write_bytes((box / f"tree/scripts/{name}-template.md").read_bytes())


def _harbour_world(box: pathlib.Path) -> None:
    (box / "tree/docs/features.md").write_text(_HARBOUR_TREE)
    (box / "tree/docs/backlog.md").write_text(_HARBOUR_BACKLOG)


def _goal_files(box: pathlib.Path) -> None:
    (box / "tree/docs/goal-threads.md").write_text("")
    (box / "tree/docs/goal-tree-answers.json").write_text('{"answers": []}')


def _build_faults(setting: str, answer: str, backlog: dict, features: dict) -> list[str]:
    """PURE. What is wrong with two builds under one setting: the same exit code, page folder, refusal and folders
    made, and the folder is the one `answer` names."""
    def told(r: dict, page: str) -> tuple:
        wrote = re.search(r"^wrote (\S+)", r["out"], re.M)
        return (r["rc"], wrote.group(1).replace(f"{page}.html", "PAGE") if wrote else r["err"],
                [m.replace(f"{page}.html", "PAGE") for m in r["made"]], "WITHOUT the Ask tray" in r["out"])
    b, f = told(backlog, "backlog-table"), told(features, "features")
    right = (f[:2] == (0, f"{answer}PAGE") if answer.startswith("<w>") else f[0] == 2 and answer in f[1] and not f[2])
    return ([] if right else [f"{setting}: features ended {f}"]) + ([] if b == f else [f"{setting}: {b} is not {f}"])


def _cut_k_cases(check) -> None:
    """A first build that works, and a page with its Ask tray that is never replaced by one without."""
    from concurrent.futures import ThreadPoolExecutor
    me = pathlib.Path(__file__).name
    _root_bytecode()                            # compiled here, before the runs that share it
    F, B, FRAG = "pages/features.html", "pages/backlog-table.html", "pages/features.fragment.html"
    old = _page_at(F, True)
    sourced = _all(old, _seed_in, _page_at(B, True), _tray_page_in("pages"))
    folder = lambda b: (b / "pages").mkdir()
    to = ("--out", "<w>/pages/features.html")

    def copying(*missing: str, folder_too: bool = False) -> tuple:
        """Build without the `missing` files of docs/, or without the folder; run the command that prints, from a
        subfolder; and so on until a build prints none. (each build, each command with the box written `<w>`)"""
        runs, commands = [], []

        def world(b: pathlib.Path) -> None:
            _template_world(b)
            for name in missing:
                (b / f"tree/docs/{name}.md").unlink()
            if folder_too:
                (b / "tree/docs").rmdir()
            for command in commands:
                subprocess.run(command.replace("<w>", str(b)), shell=True, cwd=b / "tree/scripts", timeout=60,
                               capture_output=True)
        while len(runs) < 4:
            runs.append(_root_run(me, (), "pages", "tree/scripts", _all(folder, world)))
            printed = runs[-1]["err"].splitlines()[1:] if runs[-1]["rc"] == 2 else []
            if len(printed) != 1:
                break
            commands += printed
        return runs, commands

    def without(name: str, stands: bool = False):
        """A `prep`: docs/`name`.md is not there, or a folder has its place."""
        def prep(b: pathlib.Path) -> None:
            (b / f"tree/docs/{name}.md").unlink()
            if stands:
                (b / f"tree/docs/{name}.md").mkdir()
        return prep

    def no_folder(link: str = ""):
        """A `prep`: a file, or a link to `link`, has the place of the docs folder. The folder itself is moved into one
        that nobody can enter."""
        def prep(b: pathlib.Path) -> None:
            docs, shut_ = b / "tree/docs", b / "tree/shut"
            shut_.mkdir()
            docs.rename(shut_ / "docs")
            docs.symlink_to(link) if link else docs.write_text("a file\n", encoding="utf-8")
            shut_.chmod(0)
        return prep

    with ThreadPoolExecutor(8) as pool:
        run = lambda argv=(), serve="pages", cwd="tree", prep=None, gen=me, runner=False: pool.submit(  # noqa: E731
            _root_run, gen, argv, serve, cwd, prep, runner)
        in_the_way = [run(prep=_all(folder, no_folder(k)), runner=c) for k, c in (("", False), ("nowhere", False), ("shut/docs", False), ("", True))]
        in_clone = [run(prep=_all(folder, without(n)), runner=True) for n in ("features", "backlog")]
        no_file = [run(prep=_all(folder, without(n, True)), runner=c) for n, c in (("features", False), ("backlog", True))]
        shut = [run(prep=_all(folder, *preps, lambda b, at=at, mode=mode: (b / at).chmod(mode))) for at, mode, *preps in (
            ("tree/docs", 0o555, without("features")), ("tree/docs", 0o555, without("backlog")),
            ("tree", 0o555, without("features"), without("backlog"), lambda b: (b / "tree/docs").rmdir()),
            ("tree/docs", 0o000), ("tree/docs", 0o600, without("features")))]
        no_tree = pool.submit(copying, "features")
        no_docs = pool.submit(copying, "features", "backlog", folder_too=True)
        first_page = run(prep=_all(folder, _seed_in))
        bare, trayless, kept = run(prep=folder), run(prep=_page_at(F, False)), run(prep=old)
        poor = '"<p>a page without it</p>"'
        stood = [run(prep=_all(sourced, _composer(end))) for end in (
            f"out.write_text({poor}); print('it broke', file=sys.stderr); sys.exit(3)", "pass", f"out.write_text({poor})")]
        worlds = [run(prep=_all(folder, world)) for world in (_template_world, _harbour_world)]
        hooked = run(prep=_all(folder, _hook(_HOOK_SETTINGS, True)))
        checked = run(serve=None, prep=_all(_template_world, _goal_files), gen="check-features.py")
        nine = [(name, answer, *(run((), serve, cwd, prep, gen) for gen in ("gen-backlog-page.py", me)))
                for name, serve, cwd, prep, answer in _ROOT_SETTINGS]
        subfolder = run((), "./pages", "tree/scripts", _all(_page_at("tree/scripts/" + F, True),
                                                            _tray_page_in("tree/scripts/pages")))
        linked = [run(("--out", f"<w>/else/{page}.html"), "tree/docs/explainers", "tree", lambda b: (
            _other_link(b), (b / "tree/docs/explainers").symlink_to(b / "real")), gen)
            for page, gen in (("backlog-table", "gen-backlog-page.py"), ("features", me))]
        renames = [run(prep=_all(sourced, _replace_fails(1))), run(prep=_all(sourced, _replace_fails(2)))]
        unloaded = [run(to, prep=p) for p in (_no_composer, _broken_composer, _composer("sys.exit(4)", "seed_retry"))]
        unloaded_kept = [run(to, prep=_all(old, p)) for p in (_no_composer, _broken_composer)]
        tray = "".join(TRAY_MARKERS)
        arrives = run(prep=_all(folder, _composer(
            f"pathlib.Path(sys.argv[sys.argv.index('--exclude') + 1]).write_text({tray!r}); sys.exit('it broke')")))
        odd = run(to, prep=_all(folder, _no_composer, lambda b: (b / F).write_bytes(b"\xff<p>an older page</p>")))
        on_file = run(("--out", "<w>/else/x.html"), prep=lambda b: (b / "else").write_text("x"))
        lockless = run(to, prep=_all(_page_at(F, False), _no_composer, _no_locks))
        plain_rename = run(to, prep=_all(_page_at(F, False), _no_composer, _replace_fails(1)))
        at_home = [run(("--out", "~/map.html"), None, "tree", _seed_in, gen) for gen in (me, "gen-backlog-page.py")]
        at_home.append(run(("--fragment-only", "~/part.html")))
        no_home = lambda b: (b / "owner").rmdir()
        elsewhere = lambda b: (b / "else").mkdir()
        deep = [run((), "else/docs/explainers", "else", _all(elsewhere, _seed_in)),
                run((), None, "tree", _all(no_home, _seed_in)),
                run(("--out", "<w>/a/b/map.html"), None, "tree", _seed_in)]
        deep_bad = [run(("--out", "<w>/a/b/map.html"), None, "tree", p)
                    for p in (_composer("raise RuntimeError('broken when run')"), _all(_seed_in, _replace_fails(0)))]

    refused = lambda name, line: (  # noqa: E731
        2, [f"CANNOT RUN — <w>/tree/docs/{name}.md is missing. Treat this as NOT RUN.", line], [])
    cp = lambda name: f"cp -n '<w>/tree/scripts/{name}-template.md' '<w>/tree/docs/{name}.md'"  # noqa: E731
    ended = lambda runs: ([(r["rc"], r["err"].splitlines(), r["made"]) for r in runs[:-1]],  # noqa: E731
                          [(r["rc"], F in r["made"]) for r in runs[-1:]])
    check("explain wave 3 cut K: a missing docs/features.md, or a missing docs/backlog.md, is refused with the one "
          "command that copies its template; that command run, the page builds",
          (ended(no_tree.result()[0]), ended(no_docs.result()[0][1:])),     # the second: its first command has been run
          (([refused("features", cp("features"))], [(0, True)]), ([refused("backlog", cp("backlog"))], [(0, True)])))
    check("explain wave 3 cut K: with no docs folder the printed command makes it; each printed command works as printed "
          "from a subfolder of a project whose path holds a space, and the page builds", ended(no_docs.result()[0]),
          ([refused("features", f"mkdir -p '<w>/tree/docs' && {cp('features')}"), refused("backlog", cp("backlog"))],
           [(0, True)]))
    told = lambda runs: [(r["rc"], r["err"], r["made"]) for r in (x.result() for x in runs)]  # noqa: E731
    with tempfile.TemporaryDirectory(prefix="beside-") as td:
        full, few = pathlib.Path(td) / "full", pathlib.Path(td) / "few"
        for folder, held in ((full, ("features", "goals", "other")), (few, ("goals",))):
            folder.mkdir()
            for name in held:
                (folder / f"{name}.html").write_text("x")
        beside = [pages_beside(full, names=("features", "goal-tree")), pages_beside(full, names=("other", "goals")),
                  pages_beside(few, names=("other", "goals"))]
    check("explain wave 4 cut 4: the pages looked for in a folder are the ones the caller names", beside,
          [["features"], ["other", "goals"], ["goals"]])
    check("explain wave 4 cut 6: in a page runner's clone a missing docs/features.md or docs/backlog.md is refused with what to merge, and no command",
          told(in_clone), [
              (2, f"CANNOT RUN — docs/{n}.md is not on origin's branch, which this page is built from: add it there, from "
                  f"scripts/{n}-template.md, and merge that first. Treat this as NOT RUN.", []) for n in ("features", "backlog")])
    check("explain wave 4 cut 6: a folder in the place of docs/features.md or docs/backlog.md is refused as no file, and no command is given",
          told(no_file), [
              (2, f"CANNOT RUN — docs/{n}.md is there and is not a file (a folder, or a link that leads nowhere). Treat this "
                  "as NOT RUN.", []) for n in ("features", "backlog")])
    check("backlog #1136: a file or a broken link in the place of the docs folder is what the refusal names, in a page "
          "runner's clone too, and no command is given", told(in_the_way), [
              (2, "CANNOT RUN — docs is there and is not a folder (a file, or a link that cannot be followed), so "
                  "docs/features.md cannot be put there. Treat this as NOT RUN.", [])] * 4)
    check("backlog #1136: a docs folder that cannot be written, or cannot be read, is what the refusal names: no command, and "
          "no word that a file is missing where that is not known", told(shut), [
              (2, f"CANNOT RUN — {why}. Treat this as NOT RUN.", []) for why in (
                  "docs cannot be written, so docs/features.md cannot be put there",
                  "docs cannot be written, so docs/backlog.md cannot be put there",
                  "the project folder cannot be written, so docs/features.md cannot be put there",
                  *["docs cannot be read, so whether docs/features.md is there is not known"] * 2)])
    r = first_page.result()
    check("explain wave 3 cut K: the first page in an empty root is built with its tray, lifted from the seed page, and "
          "its fragment is kept beside it",
          (r["rc"], r["made"], [m in r["page"] for m in ('id="tray"', 'id="qbox"', "/questions", "Lights the path.")],
           "⚠" in r["out"]), (0, [FRAG, F], [True] * 4, False))
    warned = lambda r: (r["rc"], [ln for ln in r["out"].splitlines() if ln.startswith("⚠")], 'id="tray"' in r["page"],  # noqa: E731
                        "Lights the path." in r["page"])
    no_tray = (0, ["⚠  WITHOUT the Ask tray — brief-compose.py could not lift one:"], False, True)
    r = bare.result()
    check("explain wave 3 cut K: with no page there and no tray to lift, the page is written without one and says so",
          (warned(r), r["made"]), (no_tray, [F]))
    r = trayless.result()
    check("explain wave 3 cut K: a page without a tray is replaced by a newer one without a tray, which says so",
          (warned(r), r["made"], r["changed"]), (no_tray, [], [F]))

    # What a page that has its tray must see: exit 1, one line saying why, and nothing on disk altered or left behind.
    def held(r: dict, reason: str) -> tuple:
        lines = [ln for ln in r["err"].splitlines() if ln.startswith("FAILED — ")]
        return (r["rc"], len(lines), reason in "".join(lines), "".join(lines).endswith("; <w>/pages/features.html is kept "
                "as it was"), r["changed"], [m for m in r["made"] if m != "tree/composer-ran"], "wrote" in r["out"])
    safe = (1, 1, True, True, [], [], False)
    check("explain wave 3 cut K: a page that has its tray is kept, byte for byte, when no tray can be lifted: FAILED and "
          "why, exit 1", held(kept.result(), "brief-compose.py exited 1: brief-compose: "), safe)
    for r, name, reason in zip((f.result() for f in stood), (
            "a composer that writes a page without a tray and fails", "a composer that passes and writes nothing",
            "a composer that passes and writes a page without a tray"), (
            "brief-compose.py exited 3: it broke;", "brief-compose.py exited 0 and wrote no page;",
            "brief-compose.py exited 0 and wrote a page without the Ask tray;")):
        check(f"explain wave 3 cut K: {name} does not cost a page its tray, though the seed page and another page with "
              "a tray are there", (held(r, reason), "tree/composer-ran" in r["made"]), (safe, True))

    pages = [f.result()["page"] for f in worlds]
    words = (_TEMPLATE_WORDS, ("harbour", "pilot-desk", "tide-table", "crane-yard", "lamp-room", "piloting",
                               *_HARBOUR_ROWS))
    seen = lambda page, some: [w for w in some if re.search(rf"(?<![\w-]){re.escape(w)}(?![\w-])", page)]  # noqa: E731
    check("explain wave 3 cut K: each of two projects' pages shows every node and open row of its own, nothing of the "
          "other's, and none of the node names listed here from the project the generator was written in",
          [([w for w in words[i] if w not in seen(pages[i], words[i]) and w not in ("onboarding", "piloting")],
            seen(pages[i], words[1 - i]), seen(pages[i], _HOME_NODES)) for i in (0, 1)], [([], [], [])] * 2)
    check("backlog #1091: the page built from the untouched shipped template has one trunk, its example's: the "
          "template's own instructions are not drawn as a group of features",
          [name for _, name, *_ in (rendered_tally(pages[0]) or {"rows": []})["rows"]], ["READER SITE"])
    hooks = []
    for settings, script in ((_HOOK_SETTINGS, True), ('{"hooks": {}}', True), (_HOOK_SETTINGS, False),
                             (_HOOK_SETTINGS + "}", True), (None, True)):
        with tempfile.TemporaryDirectory() as td:
            _hook(settings or "", script)(pathlib.Path(td))
            if settings is None:
                (pathlib.Path(td) / "tree/.claude/settings.json").unlink()
            hooks.append(refresh_hook_installed(pathlib.Path(td) / "tree"))
            hooks += [refresh_hook_installed(pathlib.Path(td) / "owner")] if settings is None else []   # no folder at all
    shown = [hooked.result()["page"], pages[0]]             # a build with the hook, and one with no settings at all
    built = [" ".join(re.findall(r'<p class="built">(.*?)</p>', page, re.S)[0].split()) if page else "no page"
             for page in shown]
    whens = [re.sub(r"\d{4}-\d\d-\d\d[ T]\d\d:\d\d", "<when>", text) for text in built]
    plain = ("<strong>Built <when>.</strong> This page is as old as that. Build it again with "
             "<code>python3 scripts/gen-features-page.py</code>.")
    check("explain wave 3 cut K: the page speaks of its refresh hook only where the settings name it and its script is "
          "there; everywhere else it gives its build time and the command. No page names a checker or the self-test",
          (hooks, whens, [seen(page, ("Enforced by", "scripts/check-features.py", "the self-test")) for page in shown]),
          ([True, False, False, False, False, False],
           ["<strong>Built <when>.</strong> Five of this page's six sources are files, and the regen hook rebuilds it "
            "when one changes. The sixth is <code>git log</code>, which no file-watcher can see: merging a PR changes "
            "what <em>Recent changes</em> should say and fires no hook. That section — and only that one — can lag; this "
            "timestamp is how you tell. 0 PR subjects were read at that moment.", plain], [[]] * 2))
    r = checked.result()
    check("explain wave 3 cut K: the shipped feature map passes check-features.py beside the shipped backlog",
          (r["rc"], r["out"]), (0, "feature map: 4 nodes (3 built, 0 absent, 1 stateless); 4 backlog areas all claimed "
                                   "exactly once"))

    rows = [(name, answer, b.result(), f.result()) for name, answer, b, f in nine]
    check("explain wave 3 cut K: a build ends as the backlog generator's does in each of the nine settings of "
          "EXPLAINER_SERVE_ROOT — the same folder, exit code, refusal and folders made",
          [bad for row in rows for bad in _build_faults(*row)], [])
    name, answer, b, _f = rows[0]
    twin = {**b, "out": b["out"].replace("backlog-table", "features"),
            "made": [m.replace("backlog-table", "features") for m in b["made"]]}
    check("explain wave 3 cut K: the nine-settings build comparison accepts a true twin, and refuses a page in another "
          "folder", [len(_build_faults(name, answer, b, x)) for x in (
              twin, {**twin, "out": twin["out"].replace("owner/explainers", "pages")})], [0, 2])
    check("explain wave 3 cut K: the nine-settings build comparison refuses one folder more",
          len(_build_faults("unset", "<w>/owner/explainers/", b, {**twin, "made": ["extra", *twin["made"]]})), 1)
    r = subfolder.result()
    check("explain wave 3 cut K: a relative root, used from a subfolder that holds an older page, has that page rebuilt "
          "with its tray", (r["rc"], r["out"].split("  ")[0], r["changed"], r["made"]),
          (0, "wrote pages/features.html", ["tree/scripts/pages/features.html"],
           ["tree/scripts/pages/features.fragment.html"]))
    b, f = (x.result() for x in linked)
    check("explain wave 3 cut K: with docs/explainers a symlink and --out elsewhere, both generators write the page "
          "without its tray and exit 0", (_build_faults("linked", "<w>/else/", b, f), warned(f)), ([], no_tray))

    check("explain wave 3 cut K: a rename that fails, the fragment's or the page's, leaves the old page with its tray and "
          "no private folder: FAILED, exit 1; the private folder was in the page's own folder",
          [(held({**r, "made": [m for m in r["made"] if m != FRAG]}, "no room for it"), FRAG in r["made"],
            "replacing from <w>/pages " in r["err"]) for r in (f.result() for f in renames)],
          [(safe, False, True), (safe, True, True)])
    check("explain wave 3 cut K: every rename is made under a lock on the page's folder, the fragment's, the page's and that "
          "of a page without its tray; where no lock can be taken nothing is renamed: FAILED, exit 1",
          ([re.findall(r"^replacing from (.*)$", f.result()["err"], re.M) for f in (*renames, plain_rename)],
           held(lockless.result(), "no locks here")), ([["<w>/pages under its lock"]] * 3, safe))
    r = arrives.result()
    check("explain wave 3 cut K: a page with its tray that another run puts there during the build is kept when this build "
          "has no tray: FAILED, exit 1",
          (held({**r, "made": [m for m in r["made"] if m != F]}, "it broke;"), r["html"] == {F: tray}), (safe, True))
    check("explain wave 3 cut K: a page that is not UTF-8 was not seen to have no tray, so it is kept, byte for byte, when "
          "no tray can be lifted", held(odd.result(), "No such file or directory"), safe)
    r = on_file.result()
    check("explain wave 3 cut K: an output folder that cannot be made, a file standing there, ends in one FAILED line and "
          "exit 1", (r["rc"], len(r["err"].splitlines()), r["err"][:9], r["err"].endswith("; <w>/else/x.html was not written"),
                     r["changed"], r["made"]), (1, 1, "FAILED — ", True, [], []))
    mine, theirs, part = (f.result() for f in at_home)
    check("explain wave 3 cut K: a ~ that no shell expanded is the home folder in --out, as for the backlog generator, and "
          "in --fragment-only; the path a run names is the one it wrote",
          ((mine["rc"], mine["out"].split("  ")[0], mine["made"]), (theirs["rc"], "owner/map.html" in theirs["made"]),
           (part["rc"], part["out"], part["made"])),
          ((0, "wrote <w>/owner/map.html", ["owner/map.fragment.html", "owner/map.html"]), (0, True),
           (0, "wrote fragment <w>/owner/part.html", ["owner/part.html"])))
    notes = [re.findall(r"^   \((no first-page retry: .*)\)$", f.result()["out"], re.M) for f in unloaded]
    lead = "no first-page retry: scripts/brief-compose.py would not load, or lacks seed_retry "
    check("explain wave 3 cut K: with no composer, one that raises on import, or one without seed_retry, a first page is "
          "written without its tray, exit 0; the last two name the exception",
          ([warned(f.result()) for f in unloaded], notes[0], notes[1], [n[:len(lead) + 15] for n in notes[2]]),
          ([no_tray] * 3, [], [lead + "(RuntimeError: broken at import)"], [lead + "(AttributeError"]))
    check("explain wave 3 cut K: a page that has its tray is kept when the composer is absent, and when it raises on "
          "import: the generator reads the page itself",
          [held(f.result(), why) for f, why in zip(unloaded_kept, ("No such file or directory", "broken at import"))],
          [safe, safe])
    ends = [f.result() for f in deep]
    check("explain wave 3 cut K: an output folder missing two levels deep is made, whether the root setting, the home "
          "folder or --out names it; the fragment takes the page's own name",
          [(x["rc"], x["made"], 'id="tray"' in x["page"]) for x in ends],
          [(0, ["else/docs", "else/docs/explainers", "else/docs/explainers/features.fragment.html",
                "else/docs/explainers/features.html"], True),
           (0, ["owner", "owner/explainers", "owner/explainers/features.fragment.html", "owner/explainers/features.html"],
            True), (0, ["a", "a/b", "a/b/map.fragment.html", "a/b/map.html"], True)])
    ends = [f.result() for f in deep_bad]
    check("explain wave 3 cut K: with a new output folder, a composer that raises leaves only the page without its tray, "
          "and a rename that fails leaves nothing: the private folder goes either way",
          [(x["rc"], [m for m in x["made"] if m != "tree/composer-ran"], "is kept" in x["err"]) for x in ends],
          [(0, ["a", "a/b", "a/b/map.html"], False), (1, ["a", "a/b"], False)])

    with tempfile.TemporaryDirectory() as td:
        there = [pathlib.Path(td) / name for name in ("tray.html", "plain.html", "a-folder", "absent.html")]
        there[0].write_text("".join(TRAY_MARKERS))
        there[1].write_text("<p>no tray</p>")
        there[2].mkdir()
        loses = [_keeps_tray(page) for page in there]
    check("explain wave 3 cut K: this file's copy of the tray markers is the composer's, and a page is read as having "
          "its tray only with all of them; an output that is there and cannot be read counts as having it",
          (TRAY_MARKERS, _has_tray("".join(TRAY_MARKERS[1:])), loses),
          (_load("brief-compose").TRAY_MARKERS, False, [True, False, True, False]))


# Several builds in ONE process, as a checker that loads this script has them: after each it prints how the build ended
# and what `key_link` then answers to the calls `check-page-types.py` and `goal-tree.py` make.
_ONE_PROCESS = '''import importlib.util, json, os, pathlib, sys
here = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(here))
spec = importlib.util.spec_from_file_location("features_generator", here / "gen-features-page.py")
gen = importlib.util.module_from_spec(spec)
spec.loader.exec_module(gen)
import page_markup
box, render = here.parent.parent, gen.render
def broken(*_a, **_k):
    raise ZeroDivisionError
def build(root, *argv, using=render):
    os.environ["EXPLAINER_SERVE_ROOT"], sys.argv, gen.render = str(box / root), ["gen-features-page.py", *argv], using
    try:
        ended = gen.main()
    except ZeroDivisionError:
        ended = "raised"
    print("AFTER " + json.dumps([ended, page_markup.key_link("backlog", 1), page_markup.key_link("backlog", 4),
        page_markup.key_link("node", "site-pages", view="goal-tree"),
        page_markup.key_link("node", "setup-notes", view="features"), page_markup.key_link("page", "2026-01-01-topic-a.html")]))
build("bare")
build("bare", "--out", str(box / "out.html"))
build("bare")
build("bare", "--fragment-only", str(box / "part.html"))
build("full")
build("bare", using=broken)
'''


def _odd_pages_in(box: pathlib.Path) -> None:
    """A `prep`: in `pages`, the goal tree page by a symlink inside the folder, the backlog page by one that leaves it, and
    a folder with the goals page's name."""
    _pages_in("pages/kept", "goal-tree")(box)
    _pages_in("elsewhere", "backlog-table")(box)
    (box / "pages/goal-tree.html").symlink_to("kept/goal-tree.html")
    (box / "pages/backlog-table.html").symlink_to("../elsewhere/backlog-table.html")
    (box / "pages/goals.html").mkdir()


def _linked_root(box: pathlib.Path) -> None:
    """A `prep`: the owner's page folder is a symlink to `real`, which holds two of the three pages, and a symlink
    with the third's name to a file that is no page."""
    _pages_in("real", "goals", "backlog-table")(box)
    (box / "real/notes.bin").write_text("no page")
    (box / "real/goal-tree.html").symlink_to("notes.bin")
    (box / "owner/explainers").symlink_to("../real")


def _self_test_cut_m(check) -> None:
    """The page links only to the pages that are beside it in the page root."""
    from concurrent.futures import ThreadPoolExecutor
    me = pathlib.Path(__file__).name
    _root_bytecode()                            # compiled here, before the runs that share it
    project = lambda *preps: _all(_template_world, *preps)  # noqa: E731
    with ThreadPoolExecutor(5) as pool:
        run = lambda prep, serve="pages", gen=me: pool.submit(_root_run, gen, (), serve, "tree", prep)  # noqa: E731
        first = run(project(_pages_in("pages"), _seed_in))
        one = run(project(_odd_pages_in))
        two = run(project(_linked_root), None)
        three = run(project(_pages_in("owner/explainers", "backlog-table", "goals", "goal-tree")), None)
        together = run(project(_pages_in("bare"), _pages_in("full", "backlog-table", "goals", "goal-tree"),
                               lambda b: (b / "tree/scripts/several.py").write_text(_ONE_PROCESS)), None, "several.py")
    first, one, two, three, together = (f.result() for f in (first, one, two, three, together))
    hrefs = lambda page: re.findall(r'href="([^"]*)"', page)  # noqa: E731
    linked = lambda page: sorted({m[1] for h in hrefs(page) if (m := re.match(r"/([\w-]+)#", h))})  # noqa: E731
    told = lambda r: [ln for ln in r["out"].splitlines() if ln.startswith("not linked")]  # noqa: E731

    page = first["page"]
    heads = [" ".join(re.sub(r"<[^>]+>", "", h).split()) for h in re.findall(r'<summary class="nhead">(.*?)</summary>', page, re.S)]
    check("explain wave 3 cut M: the first page in an empty root links to none of the backlog, goals and goal tree pages; "
          "each node heading shows the words goals and goal-tree, each open row its text, and no row is called missing",
          (first["rc"], linked(page), [" goals goal-tree " in h for h in heads],
           [w for w in _TEMPLATE_WORDS[5:] if w not in page], "no such backlog row" in page),
          (0, ["features"], [True] * 4, [], False))
    check("explain wave 3 cut M: with one other page in the root, then two with the root unset, then three, exactly those are "
          "linked, and one line names the rest, a folder, a symlink that leaves the root and one to a file that is no page "
          "among them, or is not printed when there is no rest",
          [(linked(r["page"]), told(r)) for r in (first, one, two, three)],
          [(["features"], ["not linked, no such page in <w>/pages: backlog-table, goals, goal-tree"]),
           (["features", "goal-tree"], ["not linked, no such page in <w>/pages: backlog-table, goals"]),
           (["backlog-table", "features", "goals"], ["not linked, no such page in <w>/owner/explainers: goal-tree"]),
           (["backlog-table", "features", "goal-tree", "goals"], [])])
    pages = [r["page"] for r in (first, one, two, three)] + list(together["html"].values())
    check("explain wave 3 cut M: no page holds a link to nowhere, `None` or empty",
          [(len(hrefs(p)) > 5, [h for h in hrefs(p) if h in ("", "None")]) for p in pages], [(True, [])] * 8)
    nodes = ("reader-site", "welcome-screen", "setup-notes", "site-pages")
    check("explain wave 3 cut M: with the page root unset and the three pages in the owner's folder, the page's links are "
          "all of the links written out here",
          sorted(set(hrefs(three["page"]))),
          sorted(["#trunk_reader-site", "/features#goal-welcome-screen",
                  *(f"/backlog-table#i{n}" for n in (1, 2, 3, 4)),
                  *(f"{view}#goal-{n}" for view in ("", "/goals", "/goal-tree") for n in nodes)]))
    built = {name: linked(p) for name, p in together["html"].items()}
    every = ["backlog-table", "features", "goal-tree", "goals"]
    check("explain wave 3 cut M: --out and --fragment-only link to all three pages, each right after a build in the same "
          "process that linked to none", {n: built.get(n) for n in ("out.html", "part.html")},
          {"out.html": every, "part.html": every})
    after = [json.loads(ln[6:]) for ln in together["out"].splitlines() if ln.startswith("AFTER ")]
    links = ["/backlog-table#i1", "/backlog-table#i4", "/goal-tree#goal-site-pages", "/features#goal-setup-notes",
             "/2026-01-01-topic-a.html"]
    check("explain wave 3 cut M: in one process each build links by its own root, and after each, one that raised too, "
          "key_link gives every link to the other scripts that call it",
          (built.get("bare/features.html"), built.get("full/features.html"), after),
          (["features"], every, [[0, *links]] * 5 + [["raised", *links]]))


def _caught(f):
    try:
        return f()
    except Exception as e:  # noqa: BLE001 — reported as the case's observed value, never swallowed
        return f"raised {type(e).__name__}: {e}"


def _found(m, i: int) -> str:
    """Group `i` of a match, or "" when a lookup found nothing: a mutation that moves an id then reds the cases that read
    it and the run CONTINUES to the case its manifest names (an AttributeError stopped it)."""
    return m.group(i) if m else ""


@contextlib.contextmanager
def _project(root: pathlib.Path):
    """The block reads the project at `root`: its git log, its docs and its backlog. All three are put back after it."""
    page, mine = backlog_page(), globals()
    kept = ROOT, DOCS, page.BACKLOG
    mine["ROOT"], mine["DOCS"], page.BACKLOG = root, root / "docs", root / "docs" / "backlog.md"
    try:
        yield
    finally:
        mine["ROOT"], mine["DOCS"], page.BACKLOG = kept


_FILED_BACKLOG = ("# Backlog\n\n## Items\n\n| # | Item | Touches | Size | Bundle | Status |\n"
                  "|---|------|---------|------|--------|--------|\n"
                  "| 1 | 🟠 **one** | x | S | (tooling) (comprehensibility) | open |\n"
                  "| 2 | 🟡 **two** | x | S | (cloud / money) | open |\n"
                  "| 3 | 🟢 **three** | x | S | (comprehensibility) | done |\n"
                  "| 4 | 🔴 **four** | x | S | (Cloud/new), (tooling) | open |\n")


def _project_files(root: pathlib.Path, backlog: str) -> pathlib.Path:
    """`root`, now a project whose `docs` holds this backlog."""
    (root / "docs").mkdir(parents=True)
    (root / "docs" / "backlog.md").write_text(backlog)
    return root


def _band_agrees(fragment: dict, placed: dict) -> bool:
    """Whether a node's backlog band lists the rows `match_rows` placed there, and no other."""
    return (sorted(e["href"] for e in fragment["backlog"])
            == sorted(page_markup.key_link("backlog", r["num"]) for r in placed["primary"] + placed["shared"]))


def _real_tree_cases(check, root: pathlib.Path, not_run) -> None:
    """The cases whose point is this repository's own feature tree and backlog, read from the project at `root`. In any
    other project each is NOT RUN, named through `not_run`. Here, a file they cannot read fails every one of them."""
    import fixture_git
    order = sev_order()

    def read() -> tuple:
        nodes = parse_features((DOCS / "features.md").read_text())[0]
        rows, frag = backlog_rows(), collect(nodes)[0]
        index = render_index(nodes, frag, order)
        lines = {n.slug: _found(re.search(rf'href="#{frag_id(n.slug)}">(.*?)(?:</li>|<ul>)', index, re.S), 1)
                 for n in nodes}
        return nodes, rows, frag, match_rows(nodes, rows), lines

    # Every row lands under a node for each tag it writes, and every tag it is filed under on /features is one the
    # backlog page's filter lists for it, so the two pages cannot disagree about any row's tags.
    def tagged_rows(nodes, rows, frag, placed, lines) -> tuple:
        bp = backlog_page()
        areas = {bp.normalise_tag(a): n.slug for n in nodes for a in n.areas}

        def disagrees(r: dict) -> bool:
            claim = [bp.nearest_claim(t, areas) for t in bp.cell_tags(r["bundle"])[0]]
            filed = {slug for slug, v in placed.items() if r["num"] in [x["num"] for x in v["primary"] + v["shared"]]}
            return (None in claim                                    # a tag /features cannot show
                    # An `epic:` parent is the row's primary, so it is filed under its tags' claimants AND its primary.
                    or filed != ({areas[a] for a in claim} | {primary_node(r, nodes)}) - {None}
                    or not set(claim) <= set(bp.bundle_tags(r["bundle"])))  # a tag the filter lacks
        return len(rows) > 300, [r["num"] for r in rows if disagrees(r)]

    def bands(nodes, rows, frag, placed, lines) -> tuple:
        return len(nodes) > 30, [n.slug for n in nodes if not _band_agrees(frag[n.slug], placed[n.slug])]

    # A node that claims and inherits no area, and has no row placed under it by an `epic:`, carries the sentence instead
    # of a count (the rule is written out here, not asked of `claims_no_area`), and no other gap text a reader sees, whatever tag
    # it stands in, in the index line and in the heading. Each counted row's severity is the one its own Known-gaps line shows (`#N <glyph> …`). Each card of the real page, rendered whole, lists the open rows
    # its heading and index line count, and the headings add up to the backlog's own open rows, so rows lost alike from
    # the band and the count are seen: no other case gives the card renderer real row text.
    def counts(nodes, rows, frag, placed, lines) -> tuple:
        parents, page = by_slug(nodes), render(nodes, frag, built_at="2001-01-01T00:00")
        said = lambda html: re.findall(r"\d+ gaps?\b(?: \([^)]*\))?|claims no area — gaps not counted",
                                       re.sub(r"<[^>]*>", "", html))
        head = lambda n: _found(re.search(rf'id="{frag_id(n.slug)}"[^>]*>\s*<summary.*?</summary>', page, re.S), 0)
        bad = [n.slug for n in nodes
               if not said(lines[n.slug]) == said(head(n))
               == [gap_label(open_gaps(frag[n.slug]), order)
                   if n.areas or inherits_area(n, parents) or frag[n.slug]["backlog"]
                   else "claims no area — gaps not counted"]]
        sevless = [e["label"] for n in nodes for e in open_gaps(frag[n.slug]) if e["label"].split()[1] != e.get("sev")]
        return len(nodes) > 30, bad + gap_disagreements(page, order), g7_refusal(page, rows), sevless[:3]

    # `counts` derives WHICH nodes carry the sentence through `inherits_area`, the predicate under test. `no_area` asks it
    # the same of the tree alone, so no backlog row changes the answer, and compares with a literal. ⚠ A tree edit that
    # gives one of these an area, or adds another, is meant to redden it; update the literal by hand.
    def no_area(nodes, rows, frag, placed, lines) -> list:
        parents = by_slug(nodes)
        return sorted(n.slug for n in nodes if not n.areas and not inherits_area(n, parents))

    cases = (
        ("every REAL tagged row lands under a node, and only under tags the backlog filter gives it",
         tagged_rows, (True, [])),
        ("over the REAL tree, the page's backlog band lists exactly the rows match_rows places, for every node",
         bands, (True, [])),
        ("over the REAL tree, every index line's count is the card's own open-row count, by severity",
         counts, (True, [], None, [])),
        ("over the REAL tree, the nodes that claim no area are exactly these", no_area,
         ["cloud-sync", "dev-infrastructure", "platform", "product",
          "serve-path-bounding", "share-and-download", "shared-dig-deeper"]))
    if not fixture_git.is_source_repository(root):
        for name, _fn, _want in cases:
            not_run(name, "it reads the feature tree and the backlog of the repository this script comes from")
        return
    with _project(root):
        world = _caught(read)
        for name, fn, want in cases:
            check(name, world if isinstance(world, str) else fn(*world), want)


def _collect_cases(check) -> None:
    # `collect` over a project written here: four ADRs, one of them named by no node; one spec naming `probe-a`, one plan
    # naming `probe-b`; NO registry file. Three nodes, so a document attached by anything but the node's own slug lands
    # under the wrong one, and an ADR read from anywhere but `adrs:` is missed.
    tree = ("## T\n### probe-a\nstate: built\nfor: A.\n"
            "### probe-b\nstate: built\nfor: B.\nadrs: 0010, 0016\n"
            "### probe-c\nstate: built\nfor: C.\nadrs: 0003\n")
    slugs = ("probe-a", "probe-b", "probe-c")
    with tempfile.TemporaryDirectory() as tmp:
        root = _project_files(pathlib.Path(tmp) / "project", _FILED_BACKLOG)
        (root / "docs" / "features.md").write_text(tree)
        (root / "docs" / "adr").mkdir()
        for adr in ("0003-one-home", "0007-nobody-names-it", "0010-goals-have-a-page", "0016-one-tree"):
            (root / "docs" / "adr" / f"{adr}.md").write_text(f"# {adr}\n")
        for sub, slug in (("specs", "probe-a"), ("plans", "probe-b")):
            (root / "docs" / "superpowers" / sub).mkdir(parents=True)
            (root / "docs" / "superpowers" / sub / f"2026-01-01-{slug}.md").write_text(
                f"# {slug}\n\n> **Anchor:** `{slug}` — **ADR:** none\n")
        with _project(root), backlog_page()._BS.bound_pending({}):
            try:
                found = collect(parse_features(tree)[0])[0]
            except Exception as e:      # a read of the absent registry is a crash, and the case names it
                found = {"error": f"{type(e).__name__}: {e}"}
        world = sorted(p.name for p in (root / "docs").iterdir())
    check("collect: runs with no registry file", (world, sorted(found)),
          (["adr", "backlog.md", "features.md", "superpowers"], list(slugs)))
    check("collect: ADRs come from the node's adrs",
          [[e["label"] for e in found.get(s, {}).get("adr", [])] for s in slugs],
          [[], ["ADR-0010 · goals have a page", "ADR-0016 · one tree"], ["ADR-0003 · one home"]])
    check("collect: documents attach by the node's own slug",
          [found.get(s, {}).get("docs") for s in slugs],
          [[{"label": "2026-01-01-probe-a.md", "href": "/src/docs/superpowers/specs/2026-01-01-probe-a.md"}],
           [{"label": "2026-01-01-probe-b.md", "href": "/src/docs/superpowers/plans/2026-01-01-probe-b.md"}],
           []])


def _legend_cases(check) -> None:
    """The note on keyword matches says the number of commits a card shows (backlog #1089)."""
    from unittest import mock
    tree = "## T\n### beacon\nstate: built\nfor: A.\n"
    nodes, numbers = parse_features(tree)[0], "zero one two three four five six seven eight nine ten".split()

    def page(commits: int) -> tuple:
        """(the commits a card shows unfolded, of this many that match; the number the note gives)."""
        with (tempfile.TemporaryDirectory() as tmp, _project(_project_files(pathlib.Path(tmp) / "project", _FILED_BACKLOG)),
              mock.patch.dict(globals(), git_subjects=lambda: [f"Paint the beacon (#{n})" for n in range(1, commits + 1)])):
            html = render(nodes, collect(nodes)[0], built_at="2001-01-01T00:00")
        said = _found(re.search(r"at\s+most\s+(\w+)\s+are\s+shown", html), 1)
        return (len(re.findall(r'<div class="frag">Paint the beacon', html.split('<details class="more">')[0])),
                numbers.index(said) if said in numbers else f"no number: {said!r}")
    few, many = _caught(lambda: page(3)), _caught(lambda: page(9))
    check("backlog #1089: the note on keyword matches gives the number of commits a card shows: all of 3 that match, and "
          "of 9 as many as the note says", (few[0], many[0]), (3, many[1]))


def _tally(passed: int, ran: int, not_run: int) -> int:
    """The suite's last line, over the cases that ran, and its exit code."""
    import fixture_git
    print(f"\n{passed}/{ran} self-test cases passed")
    return fixture_git.suite_rc(passed, ran, not_run)


def _cut_n_cases(check) -> None:
    """The suite answers in a project that is not this repository, and says what it did not run there."""
    import io
    import fixture_git
    told, ran = [], []
    record = lambda name, got, want: ran.append((name, got == want))  # noqa: E731
    skipped = lambda name, why: told.append((name, bool(why)))  # noqa: E731

    def cases_in(root: pathlib.Path) -> tuple:
        told.clear(), ran.clear()
        end = _caught(lambda: _real_tree_cases(record, root, skipped))
        return end, list(told), list(ran)
    real = ("every REAL tagged row lands under a node, and only under tags the backlog filter gives it",
            "over the REAL tree, the page's backlog band lists exactly the rows match_rows places, for every node",
            "over the REAL tree, every index line's count is the card's own open-row count, by severity",
            "over the REAL tree, the nodes that claim no area are exactly these")
    with tempfile.TemporaryDirectory() as tmp:
        new, ours = _project_files(pathlib.Path(tmp) / "new", _FILED_BACKLOG), pathlib.Path(tmp) / "ours"
        (new / "docs" / "features.md").write_text(_ROOT_TREE)
        (ours / fixture_git.SOURCE_MARKER).parent.mkdir(parents=True)
        (ours / fixture_git.SOURCE_MARKER).write_text("{}")
        got = [cases_in(new), cases_in(ours)]
    check("explain wave 3 cut N: a case about this repository's own tree is NOT RUN, named whole, in a project with a tree "
          "of its own, and a failure in this repository when the tree is gone",
          got, [(None, [(n, True) for n in real], []), (None, [], [(n, False) for n in real])])

    adrs = "collect: ADRs come from the node's adrs"
    ran.clear()
    with tempfile.TemporaryDirectory() as tmp, _project(pathlib.Path(tmp)):
        end = _caught(lambda: _collect_cases(record))
    check("explain wave 3 cut N: the case of a node's ADRs reads the ADR folder it built, so it passes in a project whose "
          "docs hold none", (end, [ok for name, ok in ran if name == adrs]), (None, [True]))

    where = lambda: (ROOT, DOCS, backlog_page().BACKLOG)  # noqa: E731
    before, inside = where(), []

    def visit(root: pathlib.Path) -> None:
        with _project(root):
            inside.append(where())
            raise ValueError(root.name)
    with tempfile.TemporaryDirectory() as tmp:
        roots = [pathlib.Path(tmp) / "one", pathlib.Path(tmp) / "two"]
        ends = [_caught(lambda r=r: visit(r)) for r in roots]
    check("explain wave 3 cut N: a case's own project is read inside its block and nowhere else: the root, the docs and the "
          "backlog are put back after it, when the block raises too", (ends, inside, where()),
          (["raised ValueError: one", "raised ValueError: two"],
           [(r, r / "docs", r / "docs" / "backlog.md") for r in roots], before))

    def ended(*counts: int) -> tuple:
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            rc = _tally(*counts)
        return rc, out.getvalue().splitlines()[-1]
    check("explain wave 3 cut N: the suite's exit code is 0 when every case ran and passed, 4 when some were NOT RUN, 1 when "
          "one failed, 2 when none ran, and its last line counts the cases that ran",
          [ended(3, 3, 0), ended(5, 5, 2), ended(4, 5, 2), ended(0, 0, 1)],
          [(0, "3/3 self-test cases passed"), (4, "5/5 self-test cases passed"), (1, "4/5 self-test cases passed"),
           (2, "0/0 self-test cases passed")])


def self_test() -> int:
    """The suite, inside `fixture_git.isolated()`: every `--self-test` runs isolated (backlog #382)."""
    import fixture_git
    with fixture_git.isolated():
        return _self_test_body()


def _self_test_body() -> int:
    import fixture_git
    cases = failures = 0

    def check(name, got, want) -> None:
        nonlocal cases, failures
        cases += 1
        if got != want:
            failures += 1
            # ⛔ THE CANONICAL FORM. `check-plan-code.parse_fail_names` reads a red case from a line
            # STARTING `[FAIL] `, split on the last `": got "`. A prettier line makes every mutation
            # report "matched 0 red cases" while each one is killed by the case it names.
            print(f"  [FAIL] {name}: got {got!r} want {want!r}")
        else:
            print(f"  ok     {name}")

    # ⚠ BUILT HERE, from the shipped parser, rather than referenced from elsewhere — an earlier
    # draft of this brief used an undefined `nodes` (plan review r1, Medium 11).
    nodes, _ = parse_features(
        "## PLATFORM\n"
        "### wake-on-visit\nstate: built\nfor: Lets the worker sleep until a visitor needs it.\n"
        "adrs: 0001\n\n"
        "### dig-job-recovery\nstate: absent\nfor: Un-sticks a dig job whose worker slept.\n"
        "expected-because: dig inherits the same race and nothing rescues it.\n")

    html = render(nodes, {"wake-on-visit": {"backlog": ["#139 a deploy kills the summary"], "adr": []}})
    check("a node's purpose is rendered", "Lets the worker sleep" in html, True)
    check("an absent node is marked", "not built" in html, True)
    check("the absent reason is shown", "expected because" in html.lower(), True)
    check("a linked gap appears", "#139" in html, True)
    # backlog #470 review round 1: a row whose title cites a key sits inside the row's own link.
    _nest = render(nodes, {"wake-on-visit": {"backlog": [
        {"label": "#45 residue left when backlog #7 merged", "href": "/backlog-table#i45"}], "adr": []}})
    check("a key in a linked row's text is not a second <a> inside the row's link",
          ([t.start for t in page_markup.page_tokens(_nest)[0] if t.kind == "start" and t.in_a],
           "residue left when backlog #7 merged</a>" in _nest), ([], True))
    check("the absence count is shown", "1 declared absence" in html, True)
    # ⛔ DELIBERATE DEVIATION FROM THE BRIEF, AND THE MEASUREMENT THAT FORCED IT. The brief writes
    # this case as a bare `str(date.today().year) in html`. MEASURED: that case CANNOT FAIL in
    # 2026 — `page_chrome.chrome_script()` emits the JavaScript escape `\\u2026` for an ellipsis,
    # which contains the literal `2026`, and every page carrying the theme control carries that
    # script. Replacing the whole timestamp with the string "unknown" left the case green. The year
    # is still what is asserted; it is anchored to the line that renders it, so the case dies when
    # the build time does.
    check("the build time is rendered",
          f"Built {__import__('datetime').date.today().year}" in html, True)
    # ⛔ A SECOND RENDER, AND IT IS NOT DECORATION — `check-fixture-variation.py` refuses a suite
    # whose only call site passes one value for every parameter: "no case can tell that parameter
    # apart from a constant". With one call, all six of `render`'s parameters were unvaried. This
    # call varies every one of them, and it is put HERE because the nesting it introduces is
    # exactly where a node would be rendered twice: `group_tree` hangs a `####` node off the
    # preceding `###`, and an implementation that both nested it AND left it at top level would
    # satisfy the flat tree above. The brief writes this case over the flat page alone; asserting
    # both is strictly stronger and keeps the case count at seven.
    nested, _ = parse_features(
        "## PLATFORM\n"
        "### job-queue\nstate: built\nfor: Runs the work someone walked away from.\n"
        "areas: (worker)\n"
        "#### wake-on-visit\nstate: built\nfor: Lets the worker sleep until a visitor needs it.\n"
        "adrs: 0001\n")
    deep = render(nested, {}, built_at="2001-01-01T00:00", notes={"git": False, "prs_read": 0},
                  problems=["features.md:1: a problem"], generated_at="2001-01-01 00:00 · abc1234")
    check("no node is rendered twice",
          (html.count("id=\"goal-wake-on-visit\""), deep.count("id=\"goal-wake-on-visit\"")), (1, 1))
    # ⛔ S1 r1 (Codex High 1 = Claude F1): a trunk's DISPLAY text is not its identity — its slug is
    # (spec §2.2). Two `## ` sections sharing a heading, both slugged, and slugless-then-slugged: every
    # node gets exactly one card and one index line, and each slugged trunk heads its own group.
    _twin = ("## T\nslug: a\nfor: A.\n### c1\nfor: C.\n## T\nslug: b\nfor: B.\n### c2\nfor: D.\n",
             "## T\n### c1\nfor: C.\n## T\nslug: b\nfor: B.\n### c2\nfor: D.\n")
    _twin_got = []
    for _src in _twin:
        _tn = parse_features(_src)[0]
        _tp = render(_tn, {}, built_at="2001-01-01T00:00")
        _tix = render_index(_tn, {}, sev_order())
        _twin_got.append(([(_tp.count(f'id="{frag_id(n.slug)}"'), _tix.count(f'href="#{frag_id(n.slug)}"'))
                           for n in _tn],
                          [(name, t.slug if t else None, [e[0].slug for e in es]) for name, t, es in group_tree(_tn)]))
    check("two trunks sharing a display name keep every node",
          (_twin_got, group_tree([])),
          ([([(1, 1)] * 4, [("T", "a", ["c1"]), ("T", "b", ["c2"])]),
            ([(1, 1)] * 3, [("T", None, ["c1"]), ("T", "b", ["c2"])])], []))
    # ⛔ S1 r2 (Codex Medium): a SLUGLESS trunk is no node (spec §2.2, "a trunk is a node with a
    # slug"), so it has no identity to merge two `## T` sections under. Grouped by heading text, the
    # third section's `c` was pulled up beside `a`, ahead of `b`: the page left file order. Each `## `
    # section opens its own group, slugless or slugged in between, and a slugless `## T` after a slugged
    # one does not join the slugged trunk's children. CONTROL: one slugless trunk with
    # two nodes stays ONE group, so a fix that opened a group per node would also go red.
    # ⛔ S1 r3 (Claude F1): the order is READ through `index_shape`, never `str.index` on the HTML — a
    # dropped node then FAILS this case instead of raising and aborting every case after it.
    _order = ("## T\n### a\nfor: A.\n## U\n### b\nfor: B.\n## T\n### c\nfor: C.\n",
              "## T\n### a\nfor: A.\n## U\nslug: u\nfor: U.\n### b\nfor: B.\n## T\n### c\nfor: C.\n",
              "## T\nslug: t\nfor: T.\n### a\nfor: A.\n## T\n### b\nfor: B.\n",
              "## T\n### a\nfor: A.\n### b\nfor: B.\n")
    _order_got = []
    for _src in _order:
        _on = parse_features(_src)[0]
        _oix = render_index(_on, {}, sev_order())
        _deep = {frag_id(n.slug): n.slug for n in _on if n.level > 2}
        _order_got.append(([(name, t.slug if t else None, [e[0].slug for e in es])
                            for name, t, es in group_tree(_on)],
                           [_deep[f] for _, f in index_shape(_oix) if f in _deep]))
    check("slugless trunks keep file order",
          _order_got,
          [([("T", None, ["a"]), ("U", None, ["b"]), ("T", None, ["c"])], ["a", "b", "c"]),
           ([("T", None, ["a"]), ("U", "u", ["b"]), ("T", None, ["c"])], ["a", "b", "c"]),
           ([("T", "t", ["a"]), ("T", None, ["b"])], ["a", "b"]),
           ([("T", None, ["a", "b"])], ["a", "b"])])

    # ⛔ THE CASE THE REVIEW ASKED FOR COULD NOT BE WRITTEN, AND THAT IS THE PROOF THE FIX WORKED.
    # Round 1 asked for a case asserting every value of `gen-backlog-page.SEVERITY` appears as a
    # key here, going RED when a severity is added upstream and not mirrored. Under a DERIVED map
    # that case cannot ever fail — MEASURED: adding `"🟣": "epic"` upstream leaves this suite green,
    # because the new severity simply arrives. An unfalsifiable assertion is what this repo files
    # findings about, so the case asserts the DERIVATION instead, on a synthetic map. It dies on
    # all three ways the derivation can be lost: replaced by a literal, inverted the wrong way
    # round (`{glyph: name}` — the direction the old constant already had backwards), and the
    # `none` default dropped, which the caller's `.get(sev, "·")` would otherwise hide.
    check("the severity glyphs are derived from the backlog page's map, not a second copy",
          (sev_glyphs({"🟣": "epic"}), sev_glyphs({})),
          ({"none": "·", "epic": "🟣"}, {"none": "·"}))

    # ── WHICH ROWS A NODE CLAIMS (backlog #381) ─────────────────────────────────────────────────
    tagged, _ = parse_features(
        "## DEV\n"
        "### harness\nstate: built\nfor: Guards.\nareas: (tooling), (process)\n"
        "### status-pages\nstate: built\nfor: Pages.\nareas: (comprehensibility)\n"
        "### spend\nstate: built\nfor: Money.\nareas: (cloud/money)\n"
        "### cloud\nstate: built\nfor: Cloud.\nareas: (cloud)\n")
    _r = lambda num, bundle: {"num": num, "bundle": bundle, "closed": False}
    got = match_rows(tagged, [_r(1, "(tooling) (comprehensibility)"), _r(2, "(cloud / money)"),
                              _r(3, "(cloud/money)"), _r(4, "(Cloud/new), (tooling)"),
                              _r(5, "(tooling) (process)"),
                              # ⟳ Task 18: two tags of ONE node on a row primary ELSEWHERE — the
                              # shared half must list it once too, not only the primary half.
                              _r(9, "(cloud) (tooling) (process)")])
    # ⟳ node-tree Task 18: a node's rows are its primary AND its shared half — both are SHOWN there.
    _shown = lambda v: sorted(r["num"] for r in v["primary"] + v["shared"])
    nums = {k: _shown(v) for k, v in got.items()}
    # ⛔ THE FAILS-IF, features half: a two-tag row under BOTH matching features.
    check("a two-tag row appears under BOTH nodes that claim its tags",
          (1 in nums["harness"], 1 in nums["status-pages"]), (True, True))
    check("both spellings of a slashed tag land under the one node that claims it, and only there",
          (nums["spend"], 2 in nums["cloud"] or 3 in nums["cloud"]), ([2, 3], False))
    check("hierarchy and several tags together: an unclaimed leaf falls to its family's node",
          (4 in nums["cloud"], 4 in nums["harness"]), (True, True))
    check("a row is listed ONCE under a node however many of its tags that node claims",
          (nums["harness"].count(5), nums["harness"].count(9)), (1, 1))
    # ⚠ THE CALL SITE, not only the function: `collect` is what the page renders from, and a `match_rows` nobody calls
    # would leave every case above green. Row 1 carries two area tags and row 2 spells its tag another way, so matching
    # the raw cell places them elsewhere. Two node lists, the places written out beside `match_rows`' own, and the
    # comparison able to say no: a node's band is not the rows of another node.
    def _filed(ns: list[Node], frag: dict) -> tuple:
        placed = match_rows(ns, backlog_rows())
        return ([n.slug for n in ns if not _band_agrees(frag[n.slug], placed[n.slug])],
                {n.slug: sorted(e["num"] for e in frag[n.slug]["backlog"]) for n in ns},
                _band_agrees(frag["spend"], placed["cloud"]))
    with tempfile.TemporaryDirectory() as _fd, _project(_project_files(pathlib.Path(_fd), _FILED_BACKLOG)), \
            backlog_page()._BS.bound_pending({}):
        _filed_frag = _caught(lambda: collect(tagged)[0])
        _filed_got = [_caught(lambda: _filed(ns, collect(ns)[0])) for ns in (tagged, tagged[1:])]
    check("the page's backlog band lists exactly the rows match_rows places, for every node", _filed_got,
          [([], {"harness": [1, 4], "status-pages": [1, 3], "spend": [2], "cloud": [4]}, False),
           ([], {"status-pages": [1, 3], "spend": [2], "cloud": [4]}, False)])

    # ── THE TREE INDEX, THE GAP SUMMARY AND THE FOLD (owner, 2026-11-23) ──────────────────────
    # "the features page is very long and it doesn't show feature list and hierarchical relationship
    # of features" and "'explanation-on-demand' still has many open backlogs, while the feature is in
    # 'Built' state". Three answers: an index first, a gap count beside every state badge, and every
    # card folded.
    _order = sev_order()

    _g = lambda num, glyph, closed=False: {"label": f"#{num} {glyph} t", "sev": glyph,
                                            "href": f"/backlog-table#i{num}", "closed": closed}
    _frag = {"job-queue": {"backlog": [_g(1, "🟡"), _g(2, "🟢"), _g(3, "🟠"), _g(4, "🟡"),
                                       _g(5, "🔴", closed=True)]}}
    check("the gap summary counts OPEN rows by severity, in the backlog's severity order",
          (gap_label(open_gaps(_frag["job-queue"]), _order), gap_label([], _order),
           gap_label([_g(9, "🟢")], _order), gap_label(open_gaps(_frag["job-queue"]), _order[::-1]),
           # review r1 m2: a plain-string row counts as `·`; a glyph outside `order` is shown LAST
           # (a raise is caught, so a red here is a `[FAIL]` line the mutation harness can read).
           _caught(lambda: gap_label(["plain", {"sev": "🔶"}, _g(1, "🟡")], _order))),
          ("4 gaps (1🟠 2🟡 1🟢)", "0 gaps", "1 gap (1🟢)", "4 gaps (1🟢 2🟡 1🟠)", "3 gaps (1🟡 1· 1🔶)"))
    _tree = render(nested + nodes, _frag)
    _ix_at, _card_at = _tree.find('class="tindex"'), _tree.find('<details class="node')
    check("the index is rendered before the first card",
          (_ix_at != -1, _card_at != -1, -1 < _ix_at < _card_at), (True, True, True))
    _ix = render_index(nested + nodes, _frag, _order)
    check("the index lists every node in file order, a `####` nested one list deeper than its `###`",
          (index_shape(_ix), index_shape(render_index(nodes, _frag, _order))),
          ([(1, "goal-job-queue"), (2, "goal-wake-on-visit"), (1, "goal-wake-on-visit"), (1, "goal-dig-job-recovery")],
           [(1, f"goal-{n.slug}") for n in nodes]))
    # The index reads the severity order it is GIVEN, not a constant of its own.
    check("the index line orders severities as the order it is passed says",
          "4 gaps (1🟢 2🟡 1🟠)" in _found(re.search(r'href="#goal-job-queue">(.*?)(?:</li>|<ul>)',
                                                    render_index(nested + nodes, _frag, _order[::-1]),
                                                    re.S), 1), True)
    # ⛔ ONE COUNTING RULE: the index line and the card heading both read `open_gaps` — a node WITH
    # gaps (one closed row excluded) and a node WITHOUT.
    _line = lambda slug: _found(re.search(rf'href="#{frag_id(slug)}">(.*?)(?:</li>|<ul>)', _ix, re.S), 1)
    _head = lambda slug: _found(re.search(rf'id="{frag_id(slug)}"[^>]*>\s*<summary.*?</summary>', _tree, re.S), 0)
    check("a node's index line and card heading carry the same gap count, with gaps and without",
          ("4 gaps (1🟠 2🟡 1🟢)" in _line("job-queue"), "4 gaps (1🟠 2🟡 1🟢)" in _head("job-queue"),
           # ⟳ node-tree Task 4: the gapless node is `wake-on-visit`, which INHERITS job-queue's
           # area — `dig-job-recovery` claims none, so it now says "claims no area" (spec §3.2).
           "0 gaps" in _line("wake-on-visit"), "0 gaps" in _head("wake-on-visit")),
          (True, True, True, True))
    check("the index line carries the node's state, as the card says it",
          ("built" in _line("job-queue"), "not built" in _line("dig-job-recovery")), (True, True))
    _cards = re.findall(r"<details class=\"node[^\"]*\"[^>]*>", _tree)
    check("every card is a <details>, and every one is FOLDED",
          (len(_cards), [c for c in _cards if " open" in c]), (len(nested + nodes), []))
    check("every index link targets a card's id",
          sorted(set(re.findall(r'href="#([a-z0-9-]+)"', _ix)))
          == sorted(set(re.findall(r'<details class="node[^"]*" id="([a-z0-9-]+)"', _tree))), True)

    # ── ANY DEPTH, TRUNK NODES, STATELESS AND AREA-LESS NODES (node-tree plan Task 4) ───────────
    # Every case that asserts HTML also asserts it PARSES: `html.parser` reads it, and every
    # `<ul>`/`<li>`/`<div>`/`<details>` it opens is closed in order (a recursion that forgets a close
    # tag renders, and nests everything after it one level too deep).
    from html.parser import HTMLParser as _HP

    class _Balance(_HP):
        _PAIRED = {"ul", "li", "div", "nav", "section", "details", "summary"}

        def __init__(self) -> None:
            super().__init__()
            self.stack: list[str] = []
            self.bad = False

        def handle_starttag(self, tag, attrs) -> None:
            if tag in self._PAIRED:
                self.stack.append(tag)

        def handle_endtag(self, tag) -> None:
            if tag in self._PAIRED and (not self.stack or self.stack.pop() != tag):
                self.bad = True

    def _parses(markup: str) -> bool:
        p = _Balance()
        p.feed(markup)
        p.close()
        return not p.bad and not p.stack and "<ul" in markup

    # The literal is the BASE's rendering (master 561379e6) of this fixture, captured before the
    # rework: two slugless trunks, `###` and `####`, every node counted. Byte-for-byte.
    _two, _ = parse_features(
        "## PLATFORM\n### job-queue\nstate: built\nfor: Q.\nareas: (worker)\n"
        "#### wake-on-visit\nstate: absent\nfor: W.\nexpected-because: e.\n"
        "### jobs-ui\nstate: built\nfor: J.\nareas: (ui)\n"
        "## DEV\n### harness\nstate: built\nfor: H.\nareas: (tooling)\n")
    _two_ix = render_index(_two, {"job-queue": {"backlog": [_g(1, "🟡"), _g(2, "🟠")]},
                                  "harness": {"backlog": [_g(3, "🟢")]}}, _order)
    # ⟳ backlog #767: the gap label now leads each line and the state badge follows it.
    check("index: today's two levels render unchanged",
          (_two_ix, _parses(_two_ix)),
          ('<nav class="tindex" aria-label="Feature tree">\n<p class="ilab">Feature tree · each line '
           'counts the open gaps its node is primary for · select a line to open its card</p>\n'
           '<div class="igroup"><span class="iname">PLATFORM</span><ul>\n<li><a href="#goal-job-queue">'
           'job-queue</a> <span class="gaps open">2 gaps (1🟠 1🟡)</span> <span class="subtree">2 open '
           'in its subtree</span> <span class="state built">built</span>\n'
           '<ul><li><a href="#goal-wake-on-visit">wake-on-visit</a> <span class="gaps">0 gaps</span> '
           '<span class="state notbuilt">not built</span></li></ul>\n</li>\n<li><a href="#goal-jobs-ui">'
           'jobs-ui</a> <span class="gaps">0 gaps</span> <span class="state built">built</span>\n'
           '</li>\n</ul></div>\n<div class="igroup"><span class="iname">DEV</span><ul>\n<li><a href='
           '"#goal-harness">harness</a> <span class="gaps open">1 gap (1🟢)</span> '
           '<span class="state built">built</span>\n</li>\n</ul></div>\n</nav>', True))

    _five, _ = parse_features(
        "## DEEP\nslug: deep\nfor: The trunk.\n"
        "### l3\nstate: built\nfor: Three.\nareas: (worker)\n#### l4\nstate: built\nfor: Four.\n"
        "##### l5\nstate: built\nfor: Five.\n###### l6\nstate: built\nfor: Six.\n"
        "#### m4\nstate: built\nfor: Back up.\n### n3\nstate: built\nfor: Sibling.\nareas: (ui)\n")
    _five_ix, _five_page = render_index(_five, {}, _order), render(_five, {})
    check("index: five levels nest in file order",
          (index_shape(_five_ix), [_five_page.count(f'id="goal-{s}"') for s in ("l3", "l4", "l5", "l6", "m4")],
           _parses(_five_ix), _parses(_five_page)),
          ([(0, "goal-deep"), (1, "goal-l3"), (2, "goal-l4"), (3, "goal-l5"), (4, "goal-l6"), (2, "goal-m4"), (1, "goal-n3")],
           [1, 1, 1, 1, 1], True, True))

    _orph, _ = parse_features("## LOOSE\n#### orphan\nstate: built\nfor: First, and deep.\n"
                              "areas: (worker)\n### after\nstate: built\nfor: After.\nareas: (ui)\n")
    _orph_ix, _orph_page = render_index(_orph, {}, _order), render(_orph, {})
    check("index: an orphan level is kept",
          (index_shape(_orph_ix), _orph_page.count('id="goal-orphan"'), _parses(_orph_ix), _parses(_orph_page)),
          ([(1, "goal-orphan"), (1, "goal-after")], 1, True, True))

    _trk, _ = parse_features("## PRODUCT\nslug: product\nfor: What the product does.\nareas: (ui)\n"
                             "### viewer\nstate: built\nfor: Shows a summary.\n")
    _trk_ix, _trk_page = render_index(_trk, {}, _order), render(_trk, {})
    check("index: a trunk node is linked and carded",
          ('<span class="iname"><a href="#goal-product">PRODUCT</a>' in _trk_ix,
           _trk_page.count('id="goal-product"'),
           -1 < _trk_page.find('<h2 class="tname">PRODUCT</h2>') < _trk_page.find('id="goal-product"')
           < _trk_page.find('id="goal-viewer"'),
           _parses(_trk_ix), _parses(_trk_page)),
          (True, 1, True, True, True))

    # `quiet` has no fragment at all: a stateless node may be bare, and is not "should have been refused".
    _sl, _ = parse_features("## GOALS\n### speed\nfor: Faster work.\nareas: (worker)\n"
                            "### quiet\nfor: Nothing under it yet.\nareas: (ui)\n")
    _sl_frag = {"speed": {"backlog": [_g(7, "🟢")]}}
    _sl_ix, _sl_page = render_index(_sl, _sl_frag, _order), render(_sl, _sl_frag)
    _sl_head = _found(re.search(r'id="goal-speed"[^>]*>\s*<summary.*?</summary>', _sl_page, re.S), 0)
    check("index: a stateless node shows no badge",
          ('class="state' in _sl_ix, "1 gap (1🟢)" in _sl_ix, 'class="state' in _sl_head,
           "1 gap (1🟢)" in _sl_head, "Built, but" in _sl_page, _parses(_sl_ix), _parses(_sl_page)),
          (False, True, False, True, False, True, True))

    _na, _ = parse_features("## GOALS\n### recall\nstate: built\nfor: Finds the right memory.\n"
                            "adrs: 0003\n")
    _na_ix, _na_page = render_index(_na, {}, _order), render(_na, {})
    _na_head = _found(re.search(r'id="goal-recall"[^>]*>\s*<summary.*?</summary>', _na_page, re.S), 0)
    # A row an `epic:` placed on the node, closed here, turns the sentence into a count.
    _na_placed = render_index(_na, {"recall": {"backlog": [_g(8, "🟡", closed=True)]}}, _order)
    check("index: a node claiming and inheriting no area says so",
          ("claims no area — gaps not counted" in _na_ix, "0 gaps" in _na_ix,
           "claims no area — gaps not counted" in _na_head, "0 gaps" in _na_head,
           _parses(_na_ix), _parses(_na_page), re.findall(r'<span class="gaps[^"]*">([^<]*)</span>', _na_placed)),
          (True, False, True, False, True, True, ["0 gaps"]))

    _inh, _ = parse_features("## GOALS\n### parent\nstate: built\nfor: P.\nareas: (worker)\n"
                             "#### child\nstate: built\nfor: C.\n##### grandchild\nstate: built\nfor: G.\n")
    _inh_by = by_slug(_inh)
    _inh_ix = render_index(_inh, {}, _order)
    check("index: an inherited area still counts",
          (inherits_area(_inh_by["child"], _inh_by), inherits_area(_inh_by["grandchild"], _inh_by),
           inherits_area(_inh_by["parent"], _inh_by), inherits_area(_inh_by["child"], {}),
           "claims no area" in _inh_ix, _inh_ix.count("0 gaps"), _parses(_inh_ix)),
          (True, True, False, False, False, 3, True))
    # ⛔ THE HASH HANDLER, RUN (review r1: Claude M1, Codex M3). The script the PAGE carries is
    # executed against a stub DOM (`run_hash_script`); each behaviour is its own case, so removing
    # any one clause — the load call, the hashchange listener, the re-click handler, the DETAILS
    # guard, the scroll — reds the case that names it. A missing `node` is CANNOT RUN, never a pass.
    _page_js = [b for b in re.findall(r"<script>(.*?)</script>", _tree, re.S) 
                if b.strip() != page_chrome.chrome_script().strip()]
    _two = [["a", "DETAILS"], ["b", "DETAILS"]]
    _run = run_hash_script(_page_js[0] if _page_js else "", [
        {"name": "load", "hash": "#a", "els": _two},
        {"name": "change", "hash": "", "els": _two, "steps": [{"hash": "#b", "fire": "hashchange"}]},
        {"name": "reclick", "hash": "#a", "els": _two,
         "steps": [{"fold": "a"}, {"fire": "click", "href": "#a"}]},
        {"name": "notdetails", "hash": "#p", "els": [["p", "P"], ["a", "DETAILS"]]},
        {"name": "missing", "hash": "#nope", "els": _two},
        {"name": "malformed", "hash": "#%E0%A4%A", "els": _two}])
    _obs = (lambda k: _run if isinstance(_run, str) else _run.get(k))
    # ...and the stub can say NO: a script that opens nothing is observed opening nothing.
    _none = run_hash_script("void 0;", [{"name": "load", "hash": "#a", "els": _two}])
    check("the stub DOM observes a failure: a script that opens nothing leaves card a folded",
          _none if isinstance(_none, str) else _none["load"], {"err": None, "open": [], "scrolled": []})
    check("the page's hash handler, RUN: a link loaded with #a opens card a and scrolls it into view",
          _obs("load"), {"err": None, "open": ["a"], "scrolled": ["a"]})
    check("the page's hash handler, RUN: a later hash change to #b opens card b",
          _obs("change"), {"err": None, "open": ["b"], "scrolled": ["b"]})
    check("the page's hash handler, RUN: re-clicking the CURRENT hash's link reopens a re-folded card",
          _obs("reclick"), {"err": None, "open": ["a"], "scrolled": ["a"]})
    check("the page's hash handler, RUN: a hash naming a non-<details> element opens nothing",
          _obs("notdetails"), {"err": None, "open": [], "scrolled": []})
    check("the page's hash handler, RUN: a hash naming no element, or a malformed escape, throws nothing",
          (_obs("missing"), _obs("malformed")),
          ({"err": None, "open": [], "scrolled": []}, {"err": None, "open": [], "scrolled": []}))

    # ⛔ ONE ID PER NODE, SAFE FOR ANY NAME (review r1, Codex M1). A heading is free text, so a
    # name may carry `#`, `?`, `%`, a space, `&`, non-ASCII. Every index link must name its OWN card,
    # no two cards may share an id, and the handler — RUN — must open the card each link names.
    # `s p` and `s_20_p` are the collision pair an encoding that left `_` bare would merge.
    _odd_names = ["100% complete", "a#b", "q?x", "s p", "s_20_p", "a&b", "café", "a_b", "a-b"]
    _odd, _ = parse_features("## ODD\n" + "".join(
        f"### {nm}\nstate: built\nfor: Odd name.\n" for nm in _odd_names))
    _odd_page = render(_odd, {})
    _odd_ids = re.findall(r'<details class="node[^"]*" id="([^"]*)"', _odd_page)
    _odd_hrefs = re.findall(r'<a href="(#[^"]*)"', render_index(_odd, {}, _order))
    _odd_run = run_hash_script(_page_js[0] if _page_js else "", [
        {"name": h, "hash": "", "els": [[html_lib.unescape(i), "DETAILS"] for i in _odd_ids],
         "steps": [{"hash": html_lib.unescape(h), "fire": "hashchange"}]} for h in _odd_hrefs])
    # The stub sets `location.hash` verbatim; a browser percent-encodes a space, `%` or non-ASCII
    # first, so an href that matched only verbatim would still miss. Hence the character class.
    check("every node name, however odd, gets a distinct id its index link opens when RUN",
          (len(_odd_ids), len(set(_odd_ids)), len(_odd_hrefs),
           [h for h in _odd_hrefs if not re.fullmatch(r"#[A-Za-z0-9_-]+", h)],
           _odd_run if isinstance(_odd_run, str) else
           [len(_odd_run[h]["open"]) == 1 and _odd_run[h]["err"] is None for h in _odd_hrefs]),
          (len(_odd_names), len(_odd_names), len(_odd_names), [], [True] * len(_odd_names)))

    # ⛔ A CARD ID NEVER COLLIDES WITH PAGE CHROME (review r2, Codex R2-1). A node may be NAMED like
    # a chrome control; `getElementById` returns the FIRST element with an id — the chrome's, which
    # comes first — so that node's index link would open nothing. Every id on the page is read back
    # through the page tokenizer, and the handler is RUN against all of them in document order.
    _cn_names = ["chrome-theme", "schemer", "chrome-refresh", "chrome-refresh-say"]
    _cn, _ = parse_features("## CHROME\n" + "".join(
        f"### {nm}\nstate: built\nfor: Named like a chrome control.\n" for nm in _cn_names))
    _ids_of = lambda page: [(dict(t.attrs)["id"], t.tag.upper()) for t in page_markup.page_tokens(page)[0]
                            if t.kind == "start" and dict(t.attrs).get("id")]
    _cn_ids = _ids_of(render(_cn, {}))
    _cn_hrefs = re.findall(r'<a href="(#[^"]*)"', render_index(_cn, {}, _order))
    _cn_run = run_hash_script(_page_js[0] if _page_js else "", [
        {"name": h, "hash": "", "els": [list(x) for x in _cn_ids],
         "steps": [{"hash": html_lib.unescape(h), "fire": "hashchange"}]} for h in _cn_hrefs])
    _ids_only = [i for i, _ in _cn_ids]
    # The stub's first-wins rule is itself observed: a `<p>` before a `<details>` of the same id
    # opens nothing, as in a browser — without it, the duplicate above would pass the RUN half.
    _dup = run_hash_script(_page_js[0] if _page_js else "",
                           [{"name": "dup", "hash": "#a", "els": [["a", "P"], ["a", "DETAILS"]]}])
    check("a node named like a chrome control: every id on the page is unique, and its link opens its card",
          (sorted({i for i in _ids_only if _ids_only.count(i) > 1}), len(_cn_hrefs),
           _cn_run if isinstance(_cn_run, str) else
           [_cn_run[h]["open"] == [html_lib.unescape(h[1:])] for h in _cn_hrefs],
           _dup if isinstance(_dup, str) else _dup["dup"]["open"]),
          ([], len(_cn_names), [True] * len(_cn_names), []))
    # ...and the reservation itself: no id a card-less page carries (chrome, every one of them) starts
    # with the card prefix, and a feature key's cross-page link (`key_link`) names the card's own id.
    check("no chrome id carries the card-id prefix, and key_link('node') targets the card's id",
          (_caught(lambda: [i for i, _ in _ids_of(render([], {}))
                            if i.startswith(page_markup.NODE_ID_PREFIX)]),
           len(_ids_of(render([], {}))) > 0,
           [n.slug for n in tagged + nested
            if page_markup.key_link("node", n.slug, view="features") != f"/features#{frag_id(n.slug)}"]),
          ([], True, []))

    # ⛔ THE COUNTS AGAINST THE RENDERED BAND (review r1, Codex M2): a card's heading and its index
    # line must equal the OPEN rows its own Known-gaps band LISTS, read back from the page markup
    # by `rendered_gap_counts` — never from `open_gaps`/`gap_label`, the code under test. Fixture:
    # rows past GAP_CAP, closed rows, a plain-string row, and a row shared by two nodes (two tags).
    # ⟳ Review r2 (Codex R2-2): the band's rows are compared by IDENTITY — key and severity, open and
    # closed, in order — against EXPECTED SETS WRITTEN OUT BY HAND below, never derived from the
    # fixture by the code under test. Severities are literals, so the fixture does not lean on
    # `sev_order` either. 13 open rows exceed GAP_CAP (10), so #20–#22, #90 and #100 are the capped
    # ones behind "more"; #100 is the row shared by two nodes; #91, #92 and #94 are closed.
    _shared = _g(100, "🟠")
    _sev13 = ["🔴", "🟠", "🟡", "🟢", "🟠", "🟡", "🟡", "🔴", "🟢", "🟠", "🟡", "🟢", "🔴"]
    _many_rows = ([_g(10 + i, g) for i, g in enumerate(_sev13)]
                  + ["#90 a plain row", _shared, _g(91, "🔴", closed=True), _g(92, "🟢", closed=True)])
    _many = {"job-queue": {"backlog": _many_rows},
             "wake-on-visit": {"backlog": [_shared, _g(93, "🟡"), _g(94, "🟠", closed=True)]}}
    _many_nodes = nested + [n for n in nodes if n.slug != "wake-on-visit"]   # one card per id
    _many_page = render(_many_nodes, _many)
    _expected_rows = {
        "goal-job-queue": {"open": [("#10", "🔴"), ("#11", "🟠"), ("#12", "🟡"), ("#13", "🟢"),
                                 ("#14", "🟠"), ("#15", "🟡"), ("#16", "🟡"), ("#17", "🔴"),
                                 ("#18", "🟢"), ("#19", "🟠"), ("#20", "🟡"), ("#21", "🟢"),
                                 ("#22", "🔴"), ("#90", "·"), ("#100", "🟠")],
                        "closed": [("#91", "🔴"), ("#92", "🟢")]},
        "goal-wake-on-visit": {"open": [("#100", "🟠"), ("#93", "🟡")], "closed": [("#94", "🟠")]},
        "goal-dig-job-recovery": {"open": [], "closed": []}}
    # Controls: ONE row's id swapped (#11 -> #999, same severity — the totals still agree, which is
    # exactly what the old comparator could not see), and ONE closed row rendered open.
    _swapped = {**_many, "job-queue": {"backlog": [_g(999, "🟠") if isinstance(e, dict) and
                                                   e["label"].startswith("#11 ") else e
                                                   for e in _many_rows]}}
    _reopened = {**_many, "wake-on-visit": {"backlog": [_shared, _g(93, "🟡"), _g(94, "🟠")]}}
    check("every card's rendered band lists exactly the rows written out for it, by id and severity",
          (_caught(lambda: row_disagreements(_many_page, _order, _expected_rows)),
           _caught(lambda: row_disagreements(render(_many_nodes, _swapped), _order, _expected_rows)),
           gap_disagreements(render(_many_nodes, _swapped), _order),
           _caught(lambda: row_disagreements(render(_many_nodes, _reopened), _order, _expected_rows)),
           # a card the expectation does not name, or names but the page lacks, disagrees too
           _caught(lambda: row_disagreements(_many_page, _order,
                                             {k: v for k, v in _expected_rows.items()
                                              if k != "goal-dig-job-recovery"} | {"goal-gone": {"open": [], "closed": []}})),
           # ...and an id two cards share (the nested fixture renders wake-on-visit twice, alike)
           _caught(lambda: row_disagreements(render(nested + nodes, _many), _order, _expected_rows)),
           # the order is READ: under 🟠 alone, every other glyph reads `·`, so two cards disagree
           _caught(lambda: row_disagreements(_many_page, _order[1:2], _expected_rows))),
          ([], ["goal-job-queue"], [], ["goal-wake-on-visit"], ["goal-dig-job-recovery", "goal-gone"],
           ["goal-wake-on-visit"], ["goal-job-queue", "goal-wake-on-visit"]))
    check("every card's heading and index line count exactly the open rows its rendered band lists",
          (gap_disagreements(_many_page, _order),
           _caught(lambda: gap_disagreements(render(tagged, _filed_frag), _order)),
           # the comparator can say no: read under an empty order, every severity disagrees
           gap_disagreements(_many_page, []),
           # the reader itself, on a second page and a second order: a glyph outside it reads `·`
           # (read with `.get`, S1 r3 class search after Claude F1: a dropped card FAILS, never raises)
           rendered_gap_counts(_tree, _order).get("goal-job-queue", {}).get("rows"),
           rendered_gap_counts(_tree, _order[1:2]).get("goal-job-queue", {}).get("rows"),
           rendered_gap_counts(_many_page, _order).get("goal-wake-on-visit", {}).get("closed")),
          ([], [], ["goal-job-queue", "goal-wake-on-visit"],
           [("#1", "🟡"), ("#2", "🟢"), ("#3", "🟠"), ("#4", "🟡")],
           [("#1", "·"), ("#2", "·"), ("#3", "🟠"), ("#4", "·")], [("#94", "🟠")]))
    # ⛔ THE EMITTED ARTIFACT PARSES — the HTML is in the supported subset, the script is a program.
    _js = scripts_parse(_tree)
    check("the emitted page is in the supported HTML subset and every inline script parses",
          (page_markup.subset_problems(_tree), _js), ([], []))
    # ...and the parse check can say no: a script that is not a program, and a page with none.
    _bad_js = scripts_parse("<p>x</p><script>function (</script>")
    check("the script check reports a script that does not parse, and a page with no script",
          (len(_bad_js), _bad_js[0][:9] if _bad_js else "", scripts_parse("<p>x</p>")[0][:9]),
          (1, "script 0:", "no inline"))

    _collect_cases(check)
    _legend_cases(check)
    _real_tree_cases(check, ROOT, fixture_git.not_run)
    _cut_n_cases(check)

    # ── PRIMARY, SHARED, COUNTED ONCE; THE SHARED ID (node-tree Task 18; spec §2.3, §3.5, §6 Q12, G7) ──
    # One tree, five tag-claiming nodes under a trunk, so a row can be primary under a child and shared
    # under its sibling (behaviour 4), and an `epic:` can name a node none of the row's tags reach.
    _pt, _ = parse_features(
        "## DEV\nslug: dev\nfor: D.\n"
        "### alpha\nstate: built\nfor: A.\nareas: (tooling)\n"
        "#### kid\nstate: built\nfor: K.\nareas: (worker)\n"
        "#### kid2\nstate: built\nfor: K2.\nareas: (ui)\n"
        "### beta\nstate: built\nfor: B.\nareas: (process)\n"
        "### gamma\nstate: built\nfor: C.\nareas: (cloud)\n")
    _pby = by_slug(_pt)
    _pr = lambda num, bundle, parents=(), closed=False: {
        "num": num, "bundle": bundle, "parents": list(parents), "closed": closed,
        "sev": "", "title": f"row {num}", "was": ""}
    _pn = lambda row: _caught(lambda: primary_node(row, _pt))
    # The `claims` a caller passes decide: alpha's tag handed to gamma moves the row to gamma.
    _moved = {k: ("gamma" if v == "alpha" else v) for k, v in _claims(_pt).items()}
    check("primary: one tag",
          (_pn(_pr(1, "(tooling)")), _pn(_pr(7, "(worker)")),
           _caught(lambda: primary_node(_pr(1, "(tooling)"), _pt, _moved))), ("alpha", "kid", "gamma"))
    check("primary: the first tag's claimant",
          (_pn(_pr(2, "(tooling) (process)")), _pn(_pr(3, "(process), (tooling)"))), ("alpha", "beta"))
    # A `part of: backlog #N` parent is not an epic: the tags still decide.
    check("primary: epic wins over tags",
          (_pn(_pr(4, "(tooling)", [("epic", "gamma")])), _pn(_pr(5, "(cloud)", [("epic", "beta")])),
           _pn(_pr(9, "(tooling)", [("backlog", 1)]))), ("gamma", "beta", "alpha"))

    def _m(rows):
        return _caught(lambda: match_rows(_pt, rows))

    def _nums(m, slug, half):
        return _caught(lambda: [r["num"] for r in m[slug][half]])

    def _frags(rows):
        m = match_rows(_pt, rows)
        return {n.slug: {"backlog": backlog_band(m[n.slug], {"": "🟡", "none": "·"})} for n in _pt}

    def _heads(page):
        # The PRIMARY open count each card's heading prints, read back from the markup alone.
        return {cid: sum(c["heading"].values()) if isinstance(c["heading"], dict)
                and all(isinstance(v, int) for v in c["heading"].values()) else c["heading"]
                for cid, c in rendered_gap_counts(page, _order).items()}

    _sh_rows = [_pr(1, "(tooling)"), _pr(2, "(tooling) (process)")]
    _sh_m = _m(_sh_rows)
    _sh_page = _caught(lambda: render(_pt, _frags(_sh_rows)))
    _beta = _found(re.search(rf'id="{frag_id("beta")}".*?</details>', str(_sh_page), re.S), 0)
    check("G7: a shared row adds nothing to its second node",
          (_nums(_sh_m, "alpha", "primary"), _nums(_sh_m, "beta", "primary"), _nums(_sh_m, "beta", "shared"),
           _caught(lambda: len(open_gaps(_frags(_sh_rows)["beta"]))),
           _caught(lambda: _heads(_sh_page).get(frag_id("beta"))),
           'class="frag shared"' in _beta, 'href="/features#goal-alpha"' in _beta,
           # The band itself, driven directly: its glyph map and its two halves, merged by number.
           _caught(lambda: [(e["num"], e["sev"], e.get("shared")) for e in backlog_band(
               {"primary": [_pr(5, "(cloud)")], "shared": [dict(_pr(3, "(tooling)"), shared="alpha")]},
               {"": "🔴", "none": "·"})])),
          ([1, 2], [], [2], 0, 0, True, True, [(3, "🔴", "alpha"), (5, "🔴", None)]))

    # Row 2 is primary under alpha and shared under beta; row 6 primary under kid, shared under kid2;
    # row 8 is closed. A SUM over the subtree would count rows 2 and 6 twice.
    _pa_rows = [_pr(2, "(tooling) (process)"), _pr(6, "(worker) (ui)"), _pr(7, "(worker)"),
                _pr(8, "(worker)", closed=True)]
    _pa_m = _m(_pa_rows)
    _so = lambda slug: _caught(lambda: subtree_open(_pby[slug], _pa_m, _pby))
    _pa_page = _caught(lambda: render(_pt, _frags(_pa_rows)))
    # A row listed PRIMARY under two nodes of one subtree (a band that forgot to mark it shared) is one
    # ref there; `g7_refusal` is what refuses that page, but the subtree total still counts it once.
    _twice = {"kid": {"primary": [_pr(2, "(worker)")], "shared": []},
              "kid2": {"primary": [_pr(2, "(ui)"), _pr(3, "(ui)")], "shared": []}}
    check("G7: a parent counts distinct rows",
          (_so("alpha"), _so("dev"), _so("kid"),
           # Row 2 is only SHARED under beta, so it adds nothing there; a tree that knows only the
           # trunk: nothing reaches it.
           _caught(lambda: subtree_open(_pby["beta"], _sh_m, _pby)),
           _caught(lambda: subtree_open(_pt[0], _pa_m, {_pt[0].slug: _pt[0]})),
           '3 open in its subtree' in _found(re.search(rf'id="{frag_id("alpha")}"[^>]*>\s*<summary.*?</summary>',
                                                         str(_pa_page), re.S), 0),
           _caught(lambda: subtree_open(_pby["alpha"], _twice, _pby))),
          (3, 3, 2, 0, 0, True, 2))

    # C1 (r1 review): a row PRIMARY in one branch and SHARED into another adds nothing to the second
    # branch's parent. Row 10 is primary under gamma, shared under kid (alpha's child); row 11 the
    # reverse. Two inputs, so a count that reads the shared half shows alpha 1 and 2, not 0 and 1.
    _xb1 = [_pr(10, "(cloud) (worker)")]
    _xb2 = _xb1 + [_pr(11, "(worker) (cloud)")]

    def _xb_line(rows, slug):
        head = _found(re.search(rf'id="{frag_id(slug)}"[^>]*>\s*<summary.*?</summary>',
                                str(_caught(lambda: render(_pt, _frags(rows)))), re.S), 0)
        return _found(re.search(r'(\d+) open in its subtree', str(head)), 1)
    check("G7: a row shared into a subtree adds nothing to its parent",
          [(_caught(lambda rs=rs: subtree_open(_pby["alpha"], _m(rs), _pby)),
            _caught(lambda rs=rs: subtree_open(_pby["dev"], _m(rs), _pby)),
            _xb_line(rs, "alpha"),
            _caught(lambda rs=rs: g7_refusal(render(_pt, _frags(rs)), rs))) for rs in (_xb1, _xb2)],
          [(0, 1, "0", None), (1, 2, "1", None)])

    # Two fixtures differing by ONE shared row: the primary counts on the page still sum to the
    # distinct open rows. A shared row counted where it is shown makes the second sum 5, not 4.
    _sum_a = [_pr(1, "(tooling)"), _pr(6, "(worker) (ui)"), _pr(7, "(worker)")]
    _sum_b = _sum_a + [_pr(2, "(tooling) (process)")]
    _sums = [_caught(lambda rs=rs: sum(v for v in _heads(render(_pt, _frags(rs))).values()))
             for rs in (_sum_a, _sum_b)]
    check("G7: primary counts sum to the distinct open rows",
          (_sums, [_caught(lambda rs=rs: g7_refusal(render(_pt, _frags(rs)), rs))
                   for rs in (_sum_a, _sum_b)]),
          ([3, 4], [None, None]))

    # The second clause's refusal: one row PRIMARY under two siblings — a band that forgot to mark
    # it shared. The first clause cannot see it (each node counts it once); the sum can.
    def _double():
        f = _frags(_sh_rows)
        f["beta"]["backlog"] = [dict(e, shared=None) for e in f["beta"]["backlog"]]
        return render(_pt, f)
    _dbl = _caught(lambda: g7_refusal(_double(), _sh_rows))
    check("G7: a double count refuses the build",
          (str(_dbl).startswith("REFUSED — G7: the cards' primary open-gap counts sum to 3, but the backlog has 2 "),
           "3" in str(_dbl), "2" in str(_dbl),
           _caught(lambda: g7_refusal(render(_pt, _frags(_sh_rows)), _sh_rows))),
          (True, True, True, None))

    # ── THE PAGE STATES ITS OWN SIZE (backlog #767) ───────────────────────────────────────────
    # Three trunks: a slugged one with a nested node, a SLUGLESS one, and one whose only node has no
    # open row in the first fixture (it must show 0s, not nothing). Two fragment sets, so the cells
    # move between them; row 2 is primary under `pa` and SHARED under `ib`, so it counts once.
    _tt, _ = parse_features(
        "## PROD\nslug: prod\nstate: built\nfor: P.\n"
        "### pa\nstate: built\nfor: A.\nareas: (worker)\n"
        "#### pk\nstate: built\nfor: K.\nareas: (ui)\n"
        "## INFRA\n"
        "### ib\nstate: absent\nfor: B.\nexpected-because: needed.\nareas: (tooling)\n"
        "## EMPTY\nslug: empty\nfor: E.\n"
        "### ec\nstate: built\nfor: C.\nareas: (cloud)\n")
    _ta = {"pa": {"backlog": [_g(1, "🟠"), _g(2, "🟡")]},
           "pk": {"backlog": [_g(3, "🟡"), _g(4, "🔴", closed=True)]},
           "ib": {"backlog": [_g(5, "🟢"), dict(_g(2, "🟡"), shared="pa")]}}
    _tb = {**_ta, "pk": {"backlog": [_g(3, "🟡"), _g(4, "🔴", closed=True), _g(6, "🔴")]},
           "ec": {"backlog": [_g(7, "🟡")]}}
    # The backlog rows each fixture stands for: every PRIMARY entry, closed ones marked.
    _trows = lambda f: [{"num": int(e["label"].split()[0][1:]), "closed": e["closed"]}
                        for v in f.values() for e in v["backlog"] if not e.get("shared")]
    _tpage = {k: str(_caught(lambda f=f: render(_tt, f))) for k, f in (("a", _ta), ("b", _tb))}
    _c4 = ["🔴", "🟠", "🟡", "🟢"]
    _row = lambda href, name, cells, tot: (href, name, dict(zip(_c4, cells)), tot)
    check("tally: each cell sums its trunk's primary open gaps at that severity",
          [(_caught(lambda p=p: rendered_tally(p)), re.findall(r'<section class="trunk" id="([^"]*)"', p))
           for p in (_tpage["a"], _tpage["b"])],
          [({"cols": _c4,
             "rows": [_row("trunk_prod", "PROD", [0, 1, 2, 0], 3), _row("trunk_infra", "INFRA", [0, 0, 0, 1], 1),
                      _row("trunk_empty", "EMPTY", [0, 0, 0, 0], 0)],
             "total": (dict(zip(_c4, [0, 1, 2, 1])), 4)}, ["trunk_prod", "trunk_infra", "trunk_empty"]),
           ({"cols": _c4,
             "rows": [_row("trunk_prod", "PROD", [1, 1, 2, 0], 4), _row("trunk_infra", "INFRA", [0, 0, 0, 1], 1),
                      _row("trunk_empty", "EMPTY", [0, 0, 1, 0], 1)],
             "total": (dict(zip(_c4, [1, 1, 3, 1])), 6)}, ["trunk_prod", "trunk_infra", "trunk_empty"])])

    # A row outside the four severities — a plain string, `·` — gets a column of its own after them,
    # so the row total never exceeds the cells beside it. Two inputs: one unmarked row, then two.
    _tx = lambda k: {"ib": {"backlog": [_g(5, "🟢")] + ["plain"] * k}}
    check("tally: a row outside the four severities gets its own column",
          [_caught(lambda k=k: (lambda t: (t["cols"], t["rows"][1][2], t["total"]))(
              rendered_tally(render(_tt, _tx(k))))) for k in (1, 2)],
          [(_c4 + ["·"], dict(zip(_c4 + ["·"], [0, 0, 0, 1, k])), (dict(zip(_c4 + ["·"], [0, 0, 0, 1, k])), 1 + k))
           for k in (1, 2)])
    # …and the reader is told what `·` means, on its header and in the caption — only when it is shown.
    check("tally: the no-mark column says what it is",
          [(re.findall(r'<th scope="col" title="([^"]*)">·</th>', p), "is a row with no severity mark" in p)
           for p in (str(_caught(lambda: render(_tt, _tx(1)))), _tpage["a"])],
          [(["no severity mark"], True), ([], False)])

    # FAILS IF a heading or index line shows the state badge before the gap label: every summary and
    # every index line carrying a badge, read from the markup, gap label first.
    # Two slugless sections share a NAME (group_tree keeps them apart, in file order): each keeps its
    # own row and its own id, and the page still passes its own refusal. Two inputs move the counts.
    _tdup, _ = parse_features("## T\n### a\nstate: built\nfor: A.\nareas: (worker)\n"
                              "## U\n### b\nstate: built\nfor: B.\nareas: (ui)\n"
                              "## T\n### c\nstate: built\nfor: C.\nareas: (cloud)\n")
    _tdf = lambda k: {"a": {"backlog": [_g(1, "🟡")]}, "c": {"backlog": [_g(n, "🟢") for n in range(2, 2 + k)]}}
    _tdp = lambda k: str(_caught(lambda: render(_tdup, _tdf(k))))
    check("tally: two sections of one name keep two rows and two ids",
          [((lambda t: [(h, nm, tot) for h, nm, _, tot in t["rows"]] if t else t)(rendered_tally(_tdp(k))),
            re.findall(r'<section class="trunk" id="([^"]*)"', _tdp(k)),
            _caught(lambda k=k: g7_refusal(_tdp(k), [{"num": n} for n in range(1, 2 + k)])))
           for k in (1, 2)],
          [([("trunk_t", "T", 1), ("trunk_u", "U", 0), ("trunk_t_2", "T", k)], ["trunk_t", "trunk_u", "trunk_t_2"],
            None) for k in (1, 2)])

    # A `##` trunk with NO node at all is still a trunk of the map: it gets its section and a row of
    # 0s linking to it, and the page passes its own refusal. Two maps: the empty trunk between two
    # others, then last. `group_tree` alone cannot see it (it groups NODES); `map_trunks` reads it.
    _hole_src = {"mid": "## P\n### a\nstate: built\nfor: A.\nareas: (worker)\n## HOLE\n"
                        "## Q\n### b\nstate: built\nfor: B.\nareas: (ui)\n",
                 "end": "## P\n### a\nstate: built\nfor: A.\nareas: (worker)\n"
                        "## Q\n### b\nstate: built\nfor: B.\nareas: (ui)\n## HOLE\n"}
    check("map: every `##` heading is a trunk, a deeper one is not, trailing space dropped",
          [map_trunks("## A\n### a\n## B  \n"), map_trunks("#### x\n## C\n###### y")],
          [[(1, "A"), (3, "B")], [(2, "C")]])
    _hole_f = {"a": {"backlog": [_g(1, "🟡")]}, "b": {"backlog": [_g(2, "🟢")]}}
    _hole_p = {k: str(_caught(lambda src=src: render(parse_features(src)[0], _hole_f, trunks=map_trunks(src))))
               for k, src in _hole_src.items()}
    _hole_rows = [_row("trunk_p", "P", [0, 0, 1, 0], 1), _row("trunk_hole", "HOLE", [0, 0, 0, 0], 0),
                  _row("trunk_q", "Q", [0, 0, 0, 1], 1)]
    check("tally: an empty trunk keeps a row of 0s linking its section",
          [(_caught(lambda p=p: rendered_tally(p)["rows"]), re.findall(r'<section class="trunk" id="([^"]*)"', p),
            _caught(lambda p=p: g7_refusal(p, [{"num": 1}, {"num": 2}]))) for p in (_hole_p["mid"], _hole_p["end"])],
          [(_hole_rows, ["trunk_p", "trunk_hole", "trunk_q"], None),
           ([_hole_rows[0], _hole_rows[2], _hole_rows[1]], ["trunk_p", "trunk_q", "trunk_hole"], None)])

    _one_node, _ = parse_features("## T\n### one\nstate: built\nfor: O.\nareas: (worker)\n")

    def _gap_first(page):
        heads = re.findall(r'<summary class="nhead">(.*?)</summary>', page, re.S)
        lines = re.findall(r'<li>(.*?)(?=<ul>|</li>)', page, re.S)
        # A trunk's own index line (`render_index`'s trunk head) is an `iname` span, not an `<li>`.
        tops = re.findall(r'<span class="iname">(.*?)</span><ul>', page, re.S)
        return [h.index('class="gaps') < h.index('class="state') for h in heads + lines + tops if 'class="state' in h]
    check("order: the gap label comes before the state badge",
          [_gap_first(_tpage["a"]), _gap_first(str(_caught(lambda: render(_one_node, {}))))],
          [[True] * 10, [True] * 2])

    # The page's own refusal reads the tally back and holds each cell to the cards rendered in its
    # trunk's section — and the grand total to the distinct open rows. ADJACENT NEGATIVES: one cell
    # moved by ONE at ONE severity, each refused; the untouched pages pass.
    def _bump(page, row, col, by=1):
        # The tally row headed `row`: its `col`-th cell (0-based; -1 is the row's Total) moved by `by`.
        def fix(m):
            cells = re.findall(r'<td[^>]*>[^<]*</td>', m.group(2))
            n = re.search(r'>(\d+)<', cells[col]).group(1)
            cells[col] = cells[col].replace(f">{n}<", f">{int(n) + by}<")
            return m.group(1) + "".join(cells) + m.group(3)
        return re.sub(rf'(<tr[^>]*><th scope="row">(?:<a [^>]*>)?{re.escape(row)}(?:</a>)?</th>)(.*?)(</tr>)',
                      fix, page, count=1, flags=re.S)
    _tref = lambda page, rows: (lambda r: r if r is None else str(r).startswith("REFUSED"))(
        _caught(lambda: g7_refusal(page, rows)))
    _pa_, _rows_a = _tpage["a"], _trows(_ta)
    check("tally refusal: a trunk row off by one at one severity is refused",
          [_tref(_pa_, _rows_a), _tref(_tpage["b"], _trows(_tb)),
           _tref(_bump(_pa_, "PROD", 2), _rows_a),              # PROD 🟡 2 → 3
           _tref(_bump(_pa_, "EMPTY", 0), _rows_a),             # EMPTY 🔴 0 → 1: a 0 is a count too
           _tref(_bump(_pa_, "PROD", -1, -1), _rows_a)],        # PROD total 3 → 2
          [None, None, True, True, True])
    check("tally refusal: a row pointing nowhere, or a section with no row, is refused",
          [_tref(_pa_, _rows_a),
           # A row of 0s linking to no section: nothing it says is wrong but WHERE it points.
           _tref(_pa_.replace('<tr class="ttot">', '<tr><th scope="row"><a href="#trunk_gone">GONE</a></th>'
                              + "<td>0</td>" * 5 + '</tr><tr class="ttot">', 1), _rows_a),
           _tref(re.sub(r'<tr><th scope="row"><a href="#trunk_infra">.*?</tr>', "", _pa_, count=1, flags=re.S),
                 _rows_a)],
          [None, True, True])
    check("tally refusal: the total row is held to the cards and to the distinct open rows",
          [_tref(_bump(_pa_, "Total", 3), _rows_a),             # total 🟢 1 → 2
           _tref(_bump(_pa_, "Total", -1), _rows_a),            # grand total 4 → 5
           _tref(re.sub(r'<table class="tally">.*?</table>', "", _pa_, flags=re.S), _rows_a)],
          [True, True, True])

    def _elements(page):
        # [id, TAG, data-card] in document order — what `getElementById` searches.
        out = []
        for tag, attrs in re.findall(r"<([a-zA-Z][a-zA-Z0-9]*)\b([^>]*)>", page):
            i = re.search(r'\bid="([^"]*)"', attrs)
            if i:
                c = re.search(r'\bdata-card="([^"]*)"', attrs)
                out.append([html_lib.unescape(i.group(1)), tag.upper(), c.group(1) if c else None])
        return out

    def _lands(page, hashes):
        els = _elements(page)
        got = run_hash_script(OPEN_HASH_JS, [{"name": h, "hash": h, "els": els} for h in hashes])
        return got if isinstance(got, str) else [got[h]["open"] for h in hashes]

    _id_tree, _ = parse_features("## DEV\nslug: dev\nfor: D.\n"
                                 "### dev-speed\nfor: Faster.\nareas: (tooling)\nwas: dev-speed-first, harness-speed\n"
                                 "### job-queue\nstate: built\nfor: Q.\nareas: (worker)\n")
    _id_page = str(_caught(lambda: render(_id_tree, {})))
    _ide = _elements(_id_page)
    _carry = lambda i: [(t, c) for x, t, c in _ide if x == i]
    check("ids: goal-<slug> with the old ids kept",
          [(_carry(f"goal-{s}"), _carry(s), _carry(f"f-{s}")) for s in ("dev-speed", "job-queue")],
          [([("DETAILS", None)], [("SPAN", f"goal-{s}")], [("SPAN", f"goal-{s}")])
           for s in ("dev-speed", "job-queue")])
    check("ids: a former slug lands on its node",
          _lands(_id_page, ["#goal-harness-speed", "#goal-dev-speed-first", "#dev-speed", "#f-dev-speed",
                            "#goal-dev-speed", "#goal-job-queue", "#goal-nothing"]),
          [["goal-dev-speed"]] * 5 + [["goal-job-queue"], []])

    # Task 21 (spec §3.5, G8): each card's heading links the node's card on the other two views, by
    # `key_link("node", …)`. Read per card from its `<summary>`, at two slugs, and the page must parse.
    def _xview(page, slug):
        m = re.search(rf'id="goal-{slug}">\n<summary class="nhead">(.*?)</summary>', page, re.S)
        return [h for h in re.findall(r'<a [^>]*href="([^"]*)"', m.group(1) if m else "") if "#goal-" in h]
    check("links: each heading links the other two views",
          ([_xview(_id_page, s) for s in ("dev-speed", "job-queue")], page_markup.subset_problems(_id_page)),
          ([[f"/goals#goal-{s}", f"/goal-tree#goal-{s}"] for s in ("dev-speed", "job-queue")], []))

    # Behaviour 9: every id two nodes can share on this page is a pair G6 refuses. Near-miss tree:
    # nothing shared, nothing refused. Colliding tree: the page still renders, and each duplicate id
    # is named by a G6 problem over the same nodes.
    # Duplicates are read through the page TOKENIZER (`_ids_of`, above) — the one `check-page-links`'
    # rule 4 reads too, and which CI runs over the built page. Not by loading that guard here: that
    # would make this package's text reach a script no package ships (check-shipping-sets).
    def _dup_ids(page):
        ids = [i for i, _ in _ids_of(page)]
        return sorted({i for i in ids if ids.count(i) > 1})
    _near, _ = parse_features("## T\n### x\nfor: X.\n### fx\nfor: F.\n### goal-tree\nfor: G.\n"
                              "### a\nfor: A.\nwas: y\n")
    _coll, _ = parse_features("## T\n### x\nfor: X.\n### f-x\nfor: F.\n### a\nfor: A.\nwas: y\n"
                              "### goal-y\nfor: G.\n")
    _coll_page = _caught(lambda: render(_coll, {}, problems=check_features.slug_problems(_coll)))
    _g6 = check_features.slug_problems(_coll)
    check("ids: no two nodes share an id",
          (_dup_ids(str(_caught(lambda: render(_near, {})))), check_features.slug_problems(_near),
           _dup_ids(str(_coll_page)),
           [d for d in _dup_ids(str(_coll_page)) if not any(f"`{d}`" in p for p in _g6)],
           len(_g6), "does not validate" in str(_coll_page)),
          ([], [], ["f-x", "goal-y"], [], 2, True))

    # backlog #768: `/goal-tree` reads a goal's open rows through `open_rows_by_node` — the band this page's `collect`
    # builds (`backlog_bands`) put through `open_gaps`, so a CLOSED row and a row SHARED in (primary elsewhere) are
    # out, and each row keeps the severity glyph the card shows.
    _bl768 = ("# Backlog\n\n## Items\n\n| # | Item | Touches | Size | Bundle | Status |\n"
              "|---|------|---------|------|--------|--------|\n"
              "| 5 | 🟠 **five** | x | S | (alpha) | open |\n| 6 | 🟡 **six** | x | S | (alpha) | done |\n"
              "| 7 | 🟢 **seven** | x | S | (beta) (alpha) | open |\n")
    _n768, _ = parse_features("## T\n### a\nfor: A.\nareas: alpha\n### b\nfor: B.\nareas: beta\n")
    # backlog #471 Task 5: the rows carry status words, so the case binds NO pending row (`{}`) — never the real
    # record, which a fixture row's number could share.
    with backlog_page()._BS.bound_pending({}):
        _o768 = (_caught(lambda: {k: [(e["num"], e["sev"]) for e in v] for k, v in open_rows_by_node(_n768, _bl768).items()}),
                 _caught(lambda: {k: [(e["num"], e["sev"]) for e in v] for k, v in open_rows_by_node(
                     _n768[1:], _bl768 + "| 8 | 🔴 **eight** | x | S | (beta) | open |\n").items()}))
    check("backlog #768: open_rows_by_node is the card's count — closed and shared-in rows out, glyphs kept",
          _o768, ({"a": [(5, "🟠")], "b": [(7, "🟢")]}, {"b": [(7, "🟢"), (8, "🔴")]}))
    # backlog #471 Task 5: a feature's open gaps are the rows whose status word is not `done`; a PENDING row (bound by
    # the case's own pins) is counted by today's reading, so one that reads closed today is not open (R1-CL-M5).
    _bs = backlog_page()._BS
    _bl6 = ("# Backlog\n\n## Items\n\n| # | Item | Touches | Size | Bundle | Status |\n"
            "|---|------|---------|------|--------|--------|\n"
            "| 5 | 🟠 **five** | x | S | (alpha) | open |\n| 6 | 🟡 **six** | x | S | (alpha) | parked |\n"
            "| 7 | 🟢 **seven** | x | S | (alpha) | needs-you — pick |\n| 8 | 🔴 **eight** | x | S | (alpha) | done |\n")
    _pl6 = "| 9 | 🟡 **nine** | x | S | (alpha) | ✅ fixed in PR #1 |"
    with _bs.bound_pending({}):
        _o6a = _caught(lambda: [e["num"] for e in open_rows_by_node(_n768[:1], _bl6)["a"]])
    with _bs.bound_pending({9: _bs.row_pin(_pl6)}):
        _o6b = _caught(lambda: [e["num"] for e in open_rows_by_node(_n768[:1], _bl6 + _pl6 + "\n")["a"]])
    check("a feature's open gaps are the rows that are not done", (_o6a, _o6b), ([5, 6, 7], [5, 6, 7]))
    # r1 XH1/CH1: each input the parser reads as `[]` without raising, and one row it refuses, RAISES — never 0.
    _head768 = "# Backlog\n\n## Items\n\n| # | Item | Touches | Size | Bundle | Status |\n|---|------|---------|------|--------|--------|\n"
    for _what, _txt in (("an empty backlog", ""), ("a backlog with no Items table", "# Backlog\n\nnothing\n"),
                        ("a garbled backlog", "garbage\n"),
                        ("a backlog with an unread open row beside a read one", _head768 + "| ⭐5 | 🟠 **five** | x | S | (alpha) | open |\n"
                         "| 6 | 🟡 **six** | x | S | (alpha) | open |\n")):
        check(f"backlog #768 r1 XH1: {_what} RAISES in open_rows_by_node — never a silent zero",
              str(_caught(lambda: open_rows_by_node(_n768, _txt))).startswith("raised ValueError"), True)
    # r1 CM1: ONE predicate (`claims_no_area`) for the card and /goal-tree, at TWO distinct trees and backlogs: in the
    # second, `n` claims and inherits no area (its index line says NO_AREA, its count is None) while `k` inherits `a`'s.
    def _cm1(tree, frags):
        byn, ix = open_rows_by_node(tree[0], tree[1]), render_index(tree[0], frags, sev_order())
        return [(n.slug, byn[n.slug] is None,
                 NO_AREA in _found(re.search(rf'href="#{frag_id(n.slug)}">(.*?)(?:</li>|<ul>)', ix, re.S), 1))
                for n in tree[0]]
    _nk768, _ = parse_features("## T\n### a\nfor: A.\nareas: alpha\n#### k\nfor: K.\n### n\nfor: N.\n")
    _bl768b = _bl768 + "| 9 | 🔴 **nine** | x | S | (alpha) | open |\n"
    _fr768a = {s: {"backlog": b} for s, b in backlog_bands(_n768, backlog_page().parse(_bl768.split("\n"))).items()}
    _fr768b = {s: {"backlog": b} for s, b in backlog_bands(_nk768, backlog_page().parse(_bl768b.split("\n"))).items()}
    check("backlog #768 r1 CM1: a no-area node is None (not counted) in open_rows_by_node exactly where its card says "
          "NO_AREA — at two distinct trees, so neither a fixed answer nor a second rule passes",
          (_cm1((_n768, _bl768), _fr768a), _cm1((_nk768, _bl768b), _fr768b)),
          ([("a", False, False), ("b", False, False)], [("a", False, False), ("k", False, False), ("n", True, True)]))

    # ⛔ backlog #886: the fragment `main` writes beside the page (render, then link_html) tells the Ask answerer this
    # script rebuilds the page, so an ask never reaches the composer and never writes an answer the next Refresh
    # erases. From the other side: the SAME fragment unmarked still reaches it.
    _ff = page_markup.link_html(render(nodes, {}), page_markup.REPO)
    check("⛔ backlog #886: an ask on the features page never reaches the composer — its fragment names "
          "gen-features-page.py as its generator — while the same fragment without the mark is recomposed as before",
          (ask_answerer.regenerated_by(_ff), ask_answerer.composer_calls(_ff)[0],
           ask_answerer.composer_calls(_ff.replace(ask_answerer.regenerated_mark("gen-features-page.py"), ""))[0]),
          ("gen-features-page.py", 0, 1))

    _cut_j_cases(check)
    _cut_k_cases(check)
    _self_test_cut_m(check)

    return _tally(cases - failures, cases, fixture_git.report_not_run())


def _no_copy(template: str, wanted: pathlib.Path) -> str | None:
    """Why copying `template` to `wanted`, a file of docs/ that a build misses, repairs nothing, in one line; None where
    it does. The line is short: a page runner keeps the last 200 characters. The variable is
    `session-state.MAIN_CHECKOUT_ENV`, set by `regen-pages.py` alone, for a build in its own clone of origin's branch. It
    is written out here because this page is also installed without `session-state.py`."""
    name = f"docs/{wanted.name}"
    if os.path.lexists(wanted.parent) and not os.path.isdir(wanted.parent):
        return f"docs is there and is not a folder (a file, or a link that cannot be followed), so {name} cannot be put there"
    if wanted.parent.is_dir() and not os.access(wanted.parent, os.X_OK):
        return f"docs cannot be read, so whether {name} is there is not known"
    if os.path.lexists(wanted):
        return f"{name} is there and is not a file (a folder, or a link that leads nowhere)"
    if os.environ.get("REGEN_MAIN_CHECKOUT"):
        return (f"{name} is not on origin's branch, which this page is built from: add it there, from {template}, and "
                f"merge that first")
    holder = wanted.parent if wanted.parent.is_dir() else wanted.parent.parent
    if not os.access(holder, os.W_OK):
        return f"{'docs' if holder == wanted.parent else 'the project folder'} cannot be written, so {name} cannot be put there"
    return None


def _copy_command(template: str, wanted: pathlib.Path) -> str:
    """The one line that puts `template` at `wanted`, making its folder when that is missing. It works from any folder:
    the paths are whole, and quoted for the shell. A file that is at `wanted` when the line is run is kept (`-n`); the
    exit code then differs between systems."""
    made = "" if wanted.parent.is_dir() else f"mkdir -p {shlex.quote(str(wanted.parent))} && "
    return f"{made}cp -n {shlex.quote(str(ROOT / template))} {shlex.quote(str(wanted))}"


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", type=page_chrome.home_path,
                    help="write the page here (default: features.html under the page root)")
    ap.add_argument("--print-out", action="store_true",
                    help="print the path a run would write, and build nothing")
    ap.add_argument("--fragment-only", type=page_chrome.home_path,
                    help="write the bare fragment here and skip composing the tray")
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args()

    if args.self_test:
        return self_test()
    out = args.out
    if out is None and (args.print_out or not args.fragment_only):
        try:
            out = default_out()
        except SystemExit as exc:               # `served_root`'s own refusal, in its own words
            print(exc, file=sys.stderr)
            return 2
    if args.print_out:
        print(out)
        return 0
    # A link to a page nobody has built leads nowhere. What is in the page root is read here, once. A page written
    # elsewhere keeps every link: nothing says where it will be read.
    beside = args.out is None and not args.fragment_only
    there = pages_beside(out.parent) if beside else []
    with page_markup.only_pages([*there, "features"] if beside else None):
        return build(out, args.fragment_only)


def build(out: pathlib.Path | None, fragment_only: pathlib.Path | None) -> int:
    """Build the page and write it to `out`, or its bare fragment to `fragment_only`. The exit code."""
    # Every `PR #N` this page renders links to GitHub (backlog #470); no GitHub remote -> plain text.
    page_markup.use_repo(page_markup.origin_repo(ROOT))

    for p, template in ((DOCS / "features.md", TEMPLATE), (DOCS / "backlog.md", "scripts/backlog-template.md")):
        if not os.path.isfile(p):               # False, on every Python, for a file in a folder that cannot be read
            if why := _no_copy(template, p):
                print(f"CANNOT RUN — {why}. Treat this as NOT RUN.", file=sys.stderr)
                return 2
            print(f"CANNOT RUN — {p} is missing. Treat this as NOT RUN.\n{_copy_command(template, p)}",
                  file=sys.stderr)
            return 2

    map_text = (DOCS / "features.md").read_text()
    nodes, problems = parse_features(map_text)
    if not nodes:
        print("CANNOT RUN — docs/features.md declares no nodes. Treat this as NOT RUN.",
              file=sys.stderr)
        return 2
    try:
        # A `backlog #N` naming no row is marked text, not a link to nothing (backlog #470).
        page_markup.use_rows(r["num"] for r in backlog_rows())
        fragments, notes = collect(nodes)
    except Exception as e:                      # an unparseable backlog is CANNOT RUN, not empty
        print(f"CANNOT RUN — the fragments could not be derived ({e.__class__.__name__}: {e}). "
              "Treat this as NOT RUN.", file=sys.stderr)
        return 2

    if problems:
        # Loud. The page renders anyway with the banner above, because a reader looking at a broken
        # tree needs to SEE it; silence would look like a clean one.
        print(f"⚠ docs/features.md has {len(problems)} problem(s) — "
              f"run scripts/check-features.py:", file=sys.stderr)
        for p in problems:
            print(f"  ✗ {p}", file=sys.stderr)

    fragment = render(nodes, fragments, notes=notes, problems=problems, trunks=map_trunks(map_text),
                      generated_at=page_chrome.provenance(
                          _dt.datetime.now().strftime("%Y-%m-%d %H:%M"), ROOT))
    # ⛔ G7, second clause (spec §2.3), on the BUILT page: the cards' primary open counts must sum to
    # the distinct open rows the backlog parser reads. A double count refuses the build — a page whose
    # counts overstate the open work is not written, under either output.
    refusal = g7_refusal(fragment, backlog_rows())
    if refusal:
        print(refusal, file=sys.stderr)
        return 1
    # Every key left as TEXT by whichever path rendered it becomes a link (backlog #470).
    fragment = page_markup.link_html(fragment, page_markup.REPO)

    page_chrome.assert_wired(fragment, "gen-features-page.py")

    if fragment_only:
        fragment_only.write_text(fragment)
        print(f"wrote fragment {fragment_only}")
        return 0

    # The Ask tray is LIFTED by brief-compose.py, never re-implemented here — one tray, four
    # page-producing callers. The output's folder is made here too, so a refused build leaves none behind.
    failed, trayless = write_page(fragment, out)
    if failed:
        print(f"FAILED — {failed}; {out} {'is kept as it was' if os.path.exists(out) else 'was not written'}", file=sys.stderr)
        return 1

    built = sum(1 for n in nodes if n.state == "built")
    n_frag = sum(len(v) for f in fragments.values() for v in f.values())
    print(f"wrote {out}  ({len(nodes)} nodes, {built} built, "
          f"{absence_line(nodes)}, {n_frag} fragments)")
    unlinked = [name for name in OTHER_PAGES if page_markup.page_absent(name)]
    if unlinked:
        print(f"not linked, no such page in {out.parent}: {', '.join(unlinked)}")
    if trayless:
        # The refresh button shows the lines that start with this sign, so the loss is said where the page is read.
        print("⚠  WITHOUT the Ask tray — brief-compose.py could not lift one:")
        print(trayless)
        print("   The page renders and reloads; only the ask-a-question button is missing.")
    print("     http://127.0.0.1:7391/features   (start: python3 scripts/explainer-serve.py)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
