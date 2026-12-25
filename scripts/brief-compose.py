#!/usr/bin/env python3
"""Compose a /brief page and give it the working Ask tray, by EXTRACTION not transcription.

WHY THIS EXISTS
---------------
`/brief` renders a status page. To be useful it needs the Ask tray that `/explain-diff` pages
already have — hover a heading or select text, ask, and the question POSTs to
`http://127.0.0.1:7391/questions`, lands in `~/explainers/questions.md`, and wakes the session
through the monitor that already watches that file.

That tray is ~6KB of JavaScript that took FOUR rounds of shipped defects to get right (see the
docstring of `explainer-serve.py`: no send affordance, a button squeezed to a sliver, an Enter
handler referencing a variable declared below it, and a dead download channel). Hand-copying it
into each new page is how those defects come back. On 2026-08-17 this project spent five plan
review rounds on exactly one thing — code hand-transcribed between documents — where 45 of 97
findings were identifiers, imports and counts that did not survive the copy.

So the tray is never retyped. It is lifted, verbatim, from a page where it is known to work.

WHAT IT DOES
------------
  1. finds a SOURCE explainer that already contains a working tray (newest by default);
  2. extracts its tray — CSS, `<div id="tray">` markup and trailing `<script>` — from the region
     this script itself delimited when it composed that page (`TRAY_BEGIN`/`TRAY_END`);
  3. splices them into the supplied content fragment, with a small variable shim so the tray's
     palette hooks resolve against whatever palette the content uses;
  4. writes the result to the page root — `EXPLAINER_SERVE_ROOT`, else ~/explainers/ — so
     `explainer-serve.py` serves it and `/latest` finds it.

FAIL LOUD, NEVER SILENT
-----------------------
If no source explainer can be found, or the one named has no tray, this EXITS NONZERO and writes
nothing. A brief that renders without its Ask tray is the failure this script exists to prevent,
and it would be invisible — the page looks fine.

USAGE
-----
    python3 scripts/brief-compose.py --content body.html --slug backlog-36 --title "Brief — #36"
    python3 scripts/brief-compose.py --self-test  # 347 cases

DECISION TAGS (backlog #603, 2026-11-11)
---------------------------------------
A fragment marks each decision it asks of the owner with `data-decision` on the element where
it is asked (empty = open; a value = the answer given). The composed page shows a yellow
`🟨 ✍ DECISION n of N` tag there (green with the answer once answered) and a counter under the
title, all derived from the marks — see `render_decisions`. `data-decision-label="D7"` makes the tag
lead with the fragment's own name for it. A mark the owner could not SEE (hidden, inert, in a
`template`/`noscript`/`select`, on a table row or a raw-text element, or in the collapsed part of a
`<details>`) is CANNOT RUN. ⚠ Nothing checks that a fragment marks EVERY decision it asks (backlog #615): an unmarked
question is invisible to the counter.

COMPOSING IS IDEMPOTENT (backlog #106, 2026-09-10)
--------------------------------------------------
Composing twice from an unchanged fragment produces a byte-identical page. It did not, and the
cost was not theoretical: every recompose added 1,515 bytes, `explainer-delivery.md` §6 requires
a recompose for EVERY answered question, and the corpus reached composition generation **872**
— `goals.html` was 95.5% duplicate bytes, ~12.4 MB dead across 44 pages. `extract_tray` carries
the account of the three accumulators and how each is closed.
"""
from __future__ import annotations

import argparse
import contextlib
import io
import datetime as _dt
import os
import pathlib
import re
from html import escape as html_escape, unescape as html_unescape
from html.parser import HTMLParser
import sys
import tempfile

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import page_chrome  # noqa: E402
import page_markup  # noqa: E402

REPO = pathlib.Path(__file__).resolve().parent.parent
# The first page in a project has no page to lift a tray from; this one ships with the skill
# (explain wave 1, plan Task 10). Every refusal about a missing tray ends with this remedy.
SEED_PAGE = ".agents/skills/explain-topic/seed-page.html"
SEED_REMEDY = f"--source {SEED_PAGE}"
# ⟳ S6 r2 (Codex H1): the seed's SOURCE, so the shipped seed is checked as a WHOLE PAGE against what the
# current composer emits for it (`seed_now`), and re-shipped by `--reship-seed`. The fixture is not shipped.
SEED_FRAGMENT = "scripts/fixtures/seed-page.fragment.html"
SEED_TITLE = "Explainer"
SEED_STAMP = "the shipped seed page (brief-compose.py --reship-seed)"


def served_root(env=os.environ) -> pathlib.Path:
    """The page root: `EXPLAINER_SERVE_ROOT` when set, else `~/explainers` — the ONE rule
    `explainer-serve.py` (its `ROOT`) and `ask_answerer.served_root` follow too, read at CALL time.

    A project's pages live in its own `docs/explainers/` (spec §8 Q4-A), so the contract runs this
    with the variable set. A set variable that names no directory is REFUSED, never created: a
    typo would otherwise scatter pages into a folder no server serves.

    ⟳ S6 r1 (Codex C2 / Claude F2): ONE exception — the variable names exactly `<cwd>/docs/explainers`,
    the contract's own value. A fresh project has no such directory, and the contract composes before
    anything else could make it, so a MISSING one is returned here and `main` creates it once the page
    has composed. Chosen over a `mkdir -p` step in the contract because it is the smaller surface: one
    rule in the one place that refuses, versus a step every reader of the contract must remember — and
    a typo (`docs/explaners`) is still refused.

    ⟳ S6 r2 (Codex M1): "exactly `<cwd>/docs/explainers`" is decided LEXICALLY, never by resolving. r1
    resolved both sides before comparing, so `project/docs -> outside` made `outside/explainers` look
    like the project's own root and compose created it. Now the path is normalised without following a
    link (`os.path.abspath`), only the project directory itself is resolved (cwd is already real), and
    each component below it — `docs`, then `docs/explainers` — is `lstat`-checked: a symlink, or a
    file, is REFUSED whether or not it exists. Nothing is created here; `main` makes the root only after
    the source is found and the page composes, so an invalid fragment or source creates nothing.

    BOUND (backlog #783 F1): these refusals guard a MISCONFIGURED project — a `docs` or `docs/explainers`
    that is a link or a file when the composer starts. A link is refused only when the variable names the
    project's own `docs/explainers` AND the composer runs from the project's top directory; run from a
    subdirectory, or with another root, it is followed. All are checked ONCE, here. They are not a boundary
    against another process changing the tree while the composer runs: a directory swapped for a link after
    this returns is followed by `main`'s `mkdir` and by its write. A second check would not close that
    (measured: a swap between the check and the write still writes outside), so there is none.
    """
    raw = (env.get("EXPLAINER_SERVE_ROOT") or "").strip()
    if not raw:
        return pathlib.Path.home() / "explainers"
    p = pathlib.Path(raw).expanduser()
    own = pathlib.Path(os.path.abspath(p))
    if (own.name == "explainers" and own.parent.name == "docs"
            and own.parent.parent.resolve() == pathlib.Path.cwd().resolve()):
        for c in (own.parent, own):
            if c.is_symlink():
                raise SystemExit(f"brief-compose: EXPLAINER_SERVE_ROOT reaches {own} through a symlink ({c}) — a "
                                 "project's pages stay inside the project; make docs/explainers a real directory.")
            if c.exists() and not c.is_dir():
                raise SystemExit(f"brief-compose: EXPLAINER_SERVE_ROOT names {own}, but {c} is a file — point "
                                 "EXPLAINER_SERVE_ROOT at the project's docs/explainers directory, or unset it.")
        if not own.exists():
            return own
    if not p.is_dir():
        what = "a file, not a directory" if p.exists() else "no directory"
        raise SystemExit(f"brief-compose: EXPLAINER_SERVE_ROOT names {what}: {p} — point "
                         "EXPLAINER_SERVE_ROOT at the project's docs/explainers directory, or unset it.")
    return p
TRAY_MARKERS = ('id="tray"', 'id="qbox"', "/questions")
# The tray script styles a status chip through these; the content page may not define them.
#
# `--rule` IS DECLARED SEPARATELY, ON `html`, AND THAT IS LOAD-BEARING (fixed 2026-08-19).
# It is the one name in this shim that a content page may ALSO define, and the shim is spliced
# AFTER the page's own CSS (see `compose`), so a plain `:root { --rule: … }` here would clobber it.
# The previous attempt to express "default unless the page set it" was `--rule: var(--rule, #d3d9e2)`
# — a custom property referring to ITSELF, which CSS makes invalid at computed-value time. It did not
# fall back; it yielded NO VALUE, so every `border: 1px solid var(--rule)` in the tray was discarded.
# MEASURED 2026-08-19 on a served page: `--rule` computed to the empty string and `#qbox` — the box
# the reader types into — had `border-top-width: 0px; border-style: none`. It had been that way on
# every page this script ever produced, and a missing hairline reads as a design choice, not a bug.
#
# Declaring it on `html` (specificity 0,0,1) instead of `:root` (0,1,0) makes it a REAL default:
# a page that defines `--rule` wins on specificity no matter the source order, and a page that does
# not gets #d3d9e2. The other names never collide, so they stay on `:root`.
# `--self-test` asserts no custom property in this shim references itself.
#
# THE SHIM WAS ALSO INCOMPLETE, which is the same defect one level out (found 2026-08-19 while
# fixing the above). Measured on a served page, the lifted tray referenced SIX names that resolved
# to nothing: `--structure`, `--structure-br`, `--structure-bg`, `--bg`, `--good`, `--defect`.
# `#tray`'s `border-top: 2px solid var(--structure)` and `#qbox`'s background were both dead. Fixing
# only `--rule` — the one I happened to look at — would have been the instance-not-class error.
# `assert_shimmed` below now makes any FUTURE unshimmed name fail the compose loudly instead.
SHIM = """
  :root { --verified: var(--good, #2f7d63); --verified-br: var(--good, #2f7d63);
          --fg3: var(--ink-faint, #7a8695); --fg2: var(--ink-soft, #4a5563);
          --fg: var(--ink, #151b23); --bg2: var(--card, #fff); }
  html { --rule: #d3d9e2; --bg: #ffffff; --good: #2f7d63; --defect: #a3323c;
         --structure: #33607a; --structure-br: #33607a; --structure-bg: #eaf0f4;
         /* The two tokens the text-style scheme SPENDS. On `html` for the same reason
            `--rule` is: specificity 0,0,1 loses to a page's own `:root` (0,1,0), and SHIM
            is concatenated AFTER the fragment, so anything declared at equal specificity
            here would silently beat every page that styles itself. MEASURED 2026-10-06:
            6 of the 21 recomposable pages declare no `--accent` and 8 declare no `--em`,
            so without this the scheme resolves to nothing on a third of them and the
            switcher becomes a control that changes an attribute nothing styles.
            `--accent` DELIBERATELY FOLLOWS `--structure` rather than naming a colour:
            `--structure` already has a light and a dark value, so accent parity is a
            consequence rather than a second thing to keep in sync. `--em` has no existing
            source and therefore needs an explicit pair -- see the dark block. */
         --accent: var(--structure, #33607a); --em: #2d4a7c;
         /* `--mono`: the tray's mode chip reads it, and a project's FIRST fragment (explain
            wave 1 Task 10, composed from the seed page) need not declare a font stack. */
         --mono: ui-monospace, Menlo, monospace; }
  /* ⛔ `--em`'s SECOND HALF IS KEYED ON THE THEME ATTRIBUTE, NOT ON THE MEDIA QUERY, and
     that placement is the whole point. Putting it in the OS-dark block made the compose
     fail immediately and correctly: a media query contributes NO specificity, so a page
     whose light palette does not declare `--em` would keep the DARK value when the reader
     toggles to light — the HALF-LIVE toggle that measured 1.03:1 on 2026-09-08. Only 13 of
     the 21 recomposable pages declare `--em` at all, so that was the common case, not the
     corner. Keyed on `[data-theme]` the two halves beat the media block in both
     directions and no page is required to declare anything. */
  :root[data-theme="light"] { --em: #2d4a7c; }
  :root[data-theme="dark"]  { --em: #9db8e8; }
  /* Older names the CIRCULATING tray still reads. They are part of its de-facto contract, not any
     one page's invention — every recent fragment has been re-declaring them privately to get past
     assert_shimmed, which is the shim under-covering rather than the pages being wrong. Aliased to
     the canonical name so there is still ONE source per concept. */
  :root { --ink-3: var(--ink-faint, #7a8695); --line: var(--rule, #d3d9e2);
          --structural: var(--structure, #33607a);
          --sans: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif; }
  /* Dark defaults for a fragment that declares NO palette. On `html` (specificity 0,0,1) so any
     fragment `:root` (0,1,0) still wins in both directions. A fragment that declares a LIGHT-only
     palette in `:root` overrides this and stays light — it asked for that; the shim only supplies
     what nobody supplied.
     ⚠ THAT IS TRUE PER TOKEN AND A TRAP PER PALETTE (backlog #105). A media query adds ZERO
     specificity, so each fragment token beats this rule unconditionally and each undeclared one
     falls through to it. Declare SOME tokens under [data-theme="light"] and the toggle goes
     half-live: declared tokens follow it, the rest stay pinned to the OS — measured 2026-09-08 at
     1.03:1 body contrast, dark on dark. A palette is declared WHOLE or NOT AT ALL; none leaves the
     page dark and readable. Enforcement is backlog #102's; compose already refuses the half-live
     toggle (PR #283). */
  @media (prefers-color-scheme: dark) {
    html { --rule: #38353f; --bg: #16151a; --card: #1d1c22; --ink: #eceaf0;
           --ink-soft: #c8c5cf; --ink-faint: #928e9c; --good: #6fcf9a; --defect: #f0937c;
           --structure: #82b4ee; --structure-br: #2b4666; --structure-bg: #131f2e; }
  }
  /* PAINT THE PAGE. Nothing did, and `--bg` above was therefore decoration: a fragment that did
     not set its own body background composed to the browser default white with black text, while
     its cards were correctly dark. MEASURED 2026-08-24.
     `:where()` contributes ZERO specificity, which is the whole reason this is safe to add — SHIM
     is concatenated AFTER the fragment's CSS, so a normal `body{…}` rule here would override every
     page that already paints itself. This one is always losable. */
  :where(html, body) { background: var(--bg); color: var(--fg); }
  /* GIVE HEADINGS A POSITIONING CONTEXT, or the heading ask-path silently dies.
     The tray appends an ABSOLUTELY positioned `.askbtn` to every heading. With no positioned
     ancestor it resolves against the initial containing block, so EVERY heading button lands on
     the same point in the top-right corner, stacked, with only the last one clickable.
     MEASURED 2026-08-27 across ~/explainers: 29 of the 33 pages carrying a tray had NO positioning
     context on headings. On one page: 10 buttons, 4 distinct positions, all 7 h2s at top:14
     left:1560 — 6 unreachable. The 3 that worked did so by accident, sitting inside an unrelated
     `position:relative` list item.
     ⚠ WHY IT SURVIVED EVERY "I drove both question paths" CHECK: those checks call
     `heading.querySelector('.askbtn').click()`, which fires the handler no matter where the button
     is painted or what is stacked on top of it. That tests the HANDLER, never the AFFORDANCE. The
     check that finds it is a hit test — `document.elementFromPoint(centre)` must return the button
     itself. The selection path was never affected: its floater is `position:fixed` with explicit
     coordinates, which is why the channel looked alive throughout.
     `:where()` keeps this at ZERO specificity, so any fragment that positions its own headings
     still wins — the shim only supplies what nobody supplied. */
  :where(h1, h2, h3, h4) { position: relative; }
"""


def referenced_vars(css: str) -> set[str]:
    """Custom properties the CSS reads with NO inline fallback — `var(--x)`, not `var(--x, y)`."""
    return {m.group(1) for m in re.finditer(r"var\(\s*(--[\w-]+)\s*\)", css)}


def declared_vars(css: str) -> set[str]:
    return {m.group(1) for m in re.finditer(r"(--[\w-]+)\s*:", css)}


class _DocScan(HTMLParser):
    """Splits a document into the CSS a browser applies and the markup it renders.

    ⛔ A PARSER, NOT REGEXES — r3 found three defects that were all the same mistake. Regexes over
    HTML claimed `<style>` text out of an ATTRIBUTE VALUE and out of a `<script>` string literal
    (neither is a stylesheet), and missed `style=background:var(--x)` because it had no quotes,
    which HTML permits. `html.parser` gets all three right for free: it treats script content as
    raw text, never parses inside an attribute value, and hands back unquoted attributes normally.
    """

    SKIP = ("style", "script", "pre", "code")

    def __init__(self) -> None:
        super().__init__(convert_charrefs=False)
        self.css: list[str] = []
        self.markup: list[str] = []
        self._depth = 0
        self._in_style = 0

    def handle_starttag(self, tag: str, attrs: list) -> None:
        if tag == "style":
            self._in_style += 1
        for key, value in attrs:
            if key and key.lower() == "style" and value:
                self.css.append(value)
        if tag in self.SKIP:
            self._depth += 1
        elif self._depth == 0:
            rendered = "".join(f' {k}="{v}"' for k, v in attrs if v is not None)
            self.markup.append(f"<{tag}{rendered}>")

    def handle_startendtag(self, tag: str, attrs: list) -> None:
        for key, value in attrs:
            if key and key.lower() == "style" and value:
                self.css.append(value)
        if self._depth == 0:
            rendered = "".join(f' {k}="{v}"' for k, v in attrs if v is not None)
            self.markup.append(f"<{tag}{rendered}>")

    def handle_endtag(self, tag: str) -> None:
        if tag == "style" and self._in_style:
            self._in_style -= 1
        if tag in self.SKIP and self._depth:
            self._depth -= 1

    def handle_data(self, data: str) -> None:
        if self._in_style:
            self.css.append(data)
        elif self._depth == 0:
            self.markup.append(data)


def _scan(document: str) -> _DocScan:
    scan = _DocScan()
    scan.feed(document)
    scan.close()
    return scan


def css_of(document: str) -> str:
    """The CSS a browser will apply: every `<style>` body, every `style=` attribute. PURE.

    ⛔ NEITHER THE WHOLE DOCUMENT NOR JUST THE HEAD — both were measured wrong. Scanning only the
    text before the first `</style>` missed a second `<style>` block and inline styles (r1 F6,
    Blocking). Scanning the whole document swept in BODY PROSE, so a page saying *"the shim supplies
    var(--card)"* was refused for a token it never uses — an explainer about backlog #102 could not
    be published (r2).
    """
    return "\n".join(_scan(document).css)


def markup_of(document: str) -> str:
    """The document's rendered markup — no `<style>`, `<script>`, `<pre>` or `<code>`. PURE.

    The complement of `css_of`. `page_chrome.has_control` is a substring test for the button's id,
    so a page that DISCUSSES the chrome — an explainer, or a code sample containing the button —
    would otherwise claim to carry a live control.
    """
    return "".join(_scan(document).markup)


# ⟳ 2026-10-19, r6 CLAUDE HIGH — THE SCANNER MOVED TO `page_chrome` AND THIS IS NOW A
# DELEGATION, not a copy. It had to move DOWN: this module imports `page_chrome`, so that is
# the only place both can reach, and `page_chrome` needs the same rule for its own CSS-reading
# predicates. Round 6's first fold added a second, NAIVE implementation there — the exact
# `re.sub(r"/\*.*?\*/", …)` this function's docstring names as defective — and it caused a
# measured fail-open on the fragment path. One rule, one place; a second implementation of one
# rule is this repository's most-measured defect, at 17 instances.
#
# ⚠ THE NAME STAYS EXPORTED HERE because nineteen call sites and several cases in this file
# use it, and renaming them buys nothing. The docstring, the three r2 defects it records and
# every case that pins its behaviour now live in `page_chrome.strip_css_comments`.
strip_css_comments = page_chrome.strip_css_comments


def css_scan_truncated(css: str) -> bool:
    """Whether scanning `css` ends INSIDE a string or a comment. PURE.

    ⛔ A SCAN THAT COULD NOT READ ITS SUBJECT HAS NOT PASSED. Found by fuzzing the scanner:
    `:root[data-theme="light"]{--a:#fff;--b:"oops}` — one unterminated string — blanks everything
    after it, so `light_palette_tokens` AND `vars_read_anywhere` both return the EMPTY set and the
    guard compares nothing with nothing and is satisfied. A trailing backslash does the same.

    The browser recovers from these differently than this scanner does, so the honest answer is not
    a verdict at all. `assert_theme_complete` turns this into CANNOT RUN rather than a quiet pass —
    the same posture the rest of this repo takes toward a check that cannot reach its subject.
    """
    i, n, brackets, in_comment = 0, len(css), 0, False
    while i < n:
        if in_comment:
            if css.startswith("*/", i):
                in_comment = False; i += 2
            else:
                i += 1
            continue
        if css.startswith("/*", i):
            in_comment = True; i += 2; continue
        ch = css[i]
        if ch == "[":
            brackets += 1; i += 1; continue
        if ch == "]":
            brackets = max(0, brackets - 1); i += 1; continue
        if ch in "\"'":
            quote = ch; i += 1; closed = False
            while i < n:
                if css[i] == "\\" and i + 1 < n:
                    i += 2; continue
                if css[i] == quote or css[i] == "\n":
                    i += 1; closed = True; break     # newline is CSS bad-string recovery
                i += 1
            if not closed:
                return True
            continue
        i += 1
    return in_comment


def strip_scheme_media(css: str) -> str:
    r"""CSS with every `@media (…prefers-color-scheme…)` block removed, at ANY nesting depth. PURE.

    ⛔ BRACE COUNTING, NOT A REGEX. The first version was
    `@media[^{]*prefers-color-scheme[^{]*\{(?:[^{}]|\{[^{}]*\})*\}`, which handles exactly one
    level of nesting. r2 (Blocking) fed it
    `@media (prefers-color-scheme: light){@supports (display:grid){:root{--x:#fff}}}` — two levels —
    and the inner `:root` survived the strip and was counted as light coverage it can never provide.
    """
    opener = re.compile(r"@media[^{]*prefers-color-scheme[^{]*\{", re.I)
    out, i, n = [], 0, len(css)
    while True:
        m = opener.search(css, i)
        if not m:
            out.append(css[i:]); return "".join(out)
        out.append(css[i:m.start()])
        j, depth = m.end(), 1
        while j < n and depth:
            ch = css[j]
            # ⚠ SKIP STRINGS. A `{` inside an attribute-selector string — `[data-x="{"]` — is
            # selector text, not a block opener. Counting it swallowed the REAL `:root[...light]`
            # declaration that followed the media block (r3 Medium).
            if ch in "\"'":
                quote = ch; j += 1
                while j < n and css[j] != quote and css[j] != "\n":
                    j += 2 if css[j] == "\\" and j + 1 < n else 1
                j += 1
                continue
            if ch == "{":
                depth += 1
            elif ch == "}":
                depth -= 1
            j += 1
        i = j


def markup_of(document: str) -> str:
    """The document's MARKUP — no `<style>`, `<script>`, `<pre>`, `<code>` or HTML comments. PURE.

    The complement of `css_of`. `page_chrome.has_control` is a substring test for the button's id,
    so a page that DISCUSSES the chrome — an explainer about it, or a code sample containing the
    button — claimed to carry a live control. Asking the question of the markup alone keeps the
    substring test honest without changing `page_chrome`, whose own reason for keying on the id is
    that the word "theme" in prose must not count.
    """
    doc = re.sub(r"<!--.*?-->", " ", document, flags=re.S)
    for tag in ("style", "script", "pre", "code"):
        doc = re.sub(rf"<{tag}[^>]*>.*?</{tag}>", " ", doc, flags=re.S | re.I)
    return doc


def shim_dark_tokens(shim: str | None = None) -> set[str]:
    """The tokens the OS-dark shim supplies, read from the shim ITSELF.

    Read, never listed. A hand-kept copy of this set is a second statement of one fact, and the
    shim is edited far more often than a guard is re-read.
    """
    # ⚠ COMMENTS FIRST. `(.*?)\}` is non-greedy, so a `}` inside a CSS comment ends the scan
    # early — measured by the r1 review: `html { /* } */ --bg:#000; --ink:#fff; }` yielded the
    # EMPTY set, and an empty required set means this guard requires nothing at all. That is a
    # fail-open reached by a harmless comment.
    # ⚠ `is None`, NOT `or` (r1 finding F10). `shim_dark_tokens("")` used to answer confidently
    # about the module's own SHIM — a green, specific, WRONG answer about a different subject. An
    # empty string is a falsy SUBJECT, not "no subject supplied"; it must reach the CANNOT-RUN path.
    src = strip_css_comments(SHIM if shim is None else shim)
    m = re.search(r"@media \(prefers-color-scheme: dark\)\s*\{\s*html\s*\{(.*?)\}", src, re.S)
    if not m:
        raise SystemExit(
            "brief-compose: CANNOT RUN — the OS-dark shim block was not found in SHIM, so the "
            "half-live-toggle check has nothing to compare against. Treat this as NOT CHECKED.")
    names = {n for n in re.findall(r"(--[\w-]+)\s*:", m.group(1))}
    if not names:
        raise SystemExit(
            "brief-compose: CANNOT RUN — the OS-dark shim block parsed to ZERO tokens, so the "
            "half-live-toggle check would require nothing of any page. Treat this as NOT CHECKED.")
    return names


def light_palette_tokens(fragment_css: str) -> set[str]:
    """Tokens a fragment declares that WIN IN LIGHT MODE.

    ⛔ SPECIFICITY IS THE WHOLE MECHANISM, so this reads two selectors, not one. The shim lives at
    `html` inside a media query — `(0,0,1)`, and a media query contributes NOTHING to specificity.
    Both `:root` `(0,1,0)` and `:root[data-theme="light"]` `(0,2,0)` therefore beat it, so a token
    declared in EITHER place is supplied in light mode and is covered.

    ⛔ A `:root` INSIDE `@media (prefers-color-scheme: …)` DOES NOT COUNT, and missing that was a
    High in the r1 review. The measured failure path is OS-dark + page-toggled-to-light: a block
    guarded by `prefers-color-scheme: light` never applies there, so counting it as covered is
    precisely the false negative this guard exists to prevent. Those blocks are removed before the
    scan rather than matched-and-skipped, because the brace arithmetic of "which `:root` is inside
    which media block" is the part a regex gets wrong.
    """
    css = strip_scheme_media(strip_css_comments(fragment_css))
    out: set[str] = set()
    for m in re.finditer(r':root(\[data-theme="light"\])?\s*\{([^}]*)\}', css):
        out |= {n for n in re.findall(r"(--[\w-]+)\s*:", m.group(2))}
    return out


# ⛔ THE DECIDABLE HALF ONLY (backlog #376, round 3 — SPLIT, per
# `docs/reviews/architecture-review-2026-10-27-em-guard.md`). Rounds 1–3 each tried to PREDICT the
# rendered page from its source — selector parsing, importance, stylesheet order, which rule wins a
# pressed theme — and each round's fix produced the next round's findings, in both directions.
# That is the CSS cascade re-implemented in Python; it is removed, not refined. What stays is
# exact from text: the measured trap was a palette block that OMITTED `--em` (bold fell back to the
# shim's light value, 1.78:1), so every canonical palette block must declare `--bg` and `--em` as
# LITERAL colours, and its `--em` must clear 4.5:1 on its own `--bg`. Whether the page READS well
# is a browser's answer: `explainer-delivery.md` §5b for every page, and backlog #387 will automate it.
#
# The palette tokens this governs: the ground the shim paints with, and what bold reads.
PALETTE_TOKENS = ("--bg", "--em")
PALETTE_GROUND, EM_TOKEN = PALETTE_TOKENS
# The floor `--em` must clear against `--bg`: WCAG AA for body-size text (4.5:1, the figure
# `page_chrome.contrast_ratio`'s docstring names).
CONTRAST_MIN = 4.5
_DARK_MEDIA = "@media(prefers-color-scheme:dark)"
# ⭐ THE CANONICAL BLOCKS — MEASURED, not chosen: every rule in the repo fragments that declares
# `--bg` or `--em`, keyed by whitespace-free (@-context, selector), over the 26 fragments on
# 2026-10-27 (re-measured after the master merge):
#     26 `:root`                                  23 `@media dark { :root:not([data-theme="light"]) }`
#     23 `:root[data-theme="dark"]`                9 `:root[data-theme="light"]`
#      3 `@media dark { :root }`
# The set is exactly those five; `:root:not([data-theme="light"])` OUTSIDE the media query is used
# by no fragment, so it is not admitted. Every `--bg`/`--em` value in them is literal `#rrggbb`
# (84 and 77 declarations, 0 `var()`), which is why rule b costs no real page anything.
CANONICAL_BLOCKS: frozenset[tuple[tuple[str, ...], str]] = frozenset({
    ((), ":root"),
    ((), ':root[data-theme="light"]'),
    ((), ':root[data-theme="dark"]'),
    ((_DARK_MEDIA,), ':root:not([data-theme="light"])'),
    ((_DARK_MEDIA,), ":root"),
})
_HEX = re.compile(r"#(?:[0-9a-fA-F]{3}|[0-9a-fA-F]{6})")
_IDENT_DECL = re.compile(r"\s*(-?-?[A-Za-z_][\w-]*)\s*:(.*)$", re.S)
_TOKEN_DECL = re.compile(r"(?<![\w-])(--(?:bg|em))\s*:")
_FORMAT_HELP = ("declare --bg and --em only in :root, :root[data-theme=\"light\"], "
                ":root[data-theme=\"dark\"], or inside @media (prefers-color-scheme: dark) "
                "as :root:not([data-theme=\"light\"]) or :root")


def _scan_to(css: str, i: int, stops: str) -> int:
    """Index of the first `stops` char at bracket depth 0 from `i`, or of the unbalanced closer
    that ends the enclosing block, or len(css). Strings are skipped whole. PURE."""
    depth, n = 0, len(css)
    while i < n:
        ch = css[i]
        if ch in "\"'":
            j = i + 1
            while j < n and css[j] != ch and css[j] != "\n":
                j += 2 if css[j] == "\\" else 1
            i = j + 1
            continue
        if depth == 0 and ch in stops:
            return i
        if ch in "([{":
            depth += 1
        elif ch in ")]}":
            if depth == 0:
                return i
            depth -= 1
        i += 1
    return n


def _split_top(text: str, sep: str) -> list[str]:
    """`text` split on `sep` at bracket depth 0 — a selector list, never `:not(a,b)`'s comma."""
    out, i = [], 0
    while True:
        j = _scan_to(text, i, sep)
        out.append(text[i:j])
        if j >= len(text) or text[j] != sep:
            return out
        i = j + 1


def _declarations(body: str) -> tuple[list[tuple[str, str]], bool]:
    """([(name, value)] at top level, in order; has nested rules). PURE.

    Each item runs to a `;` at depth 0, so a `{…}` inside a custom property's value is one
    balanced value (r1 XM2). An item that is not `ident: value`, or a NON-custom property whose
    value holds a block, is a nested rule (`&:not(…){…}`, `@media …{…}`, `a:hover{…}`).
    """
    decls: list[tuple[str, str]] = []
    nested = False
    for item in _split_top(body, ";"):
        if not item.strip():
            continue
        m = _IDENT_DECL.match(item)
        if not m or ("{" in m.group(2) and not m.group(1).startswith("--")):
            nested = True
            continue
        decls.append((m.group(1), m.group(2).strip()))
    return decls, nested


def _rules(css: str) -> list[tuple[tuple[str, ...], str, str, str]]:
    """Every qualified rule: (whitespace-free @-context, whitespace-free selector, where it is as
    written, body). Statement at-rules (`@import …;`) are skipped (r1 Cm3). PURE."""
    out: list[tuple[tuple[str, ...], str, str, str]] = []

    def walk(text: str, ctx: tuple[str, ...], shown: tuple[str, ...] = ()) -> None:
        i, n = 0, len(text)
        while i < n:
            while i < n and (text[i].isspace() or text[i] == ";"):
                i += 1
            if i >= n:
                return
            j = _scan_to(text, i, ";{")
            prelude = " ".join(text[i:j].split())
            if j >= n or text[j] != "{":
                i = j + 1                                   # a statement: `@import …;`
                continue
            end = _scan_to(text, j + 1, "")
            body = text[j + 1:end]
            i = end + 1
            if prelude.startswith("@"):
                walk(body, ctx + ("".join(prelude.split()).lower(),), shown + (prelude,))
            else:
                out.append((ctx, "".join(prelude.split()), " ".join(shown + (prelude,)), body))

    walk(strip_css_comments(css), ())
    return out


def palette_blocks(fragment_css: str) -> list[tuple[str, dict[str, str]]]:
    """The fragment's canonical palette blocks, in source order: [(where, {token: colour})].

    ⛔ THE FORMAT, AND EVERYTHING OUTSIDE IT IS REFUSED BY NAME (SystemExit), with what to write:
      a. `--bg`/`--em` may be declared ONLY in a `CANONICAL_BLOCKS` rule — compared with the
         whitespace removed, so `:root[ data-theme = "dark" ]` IS the dark block (r2 X2). Any other
         rule that declares one (another selector, a list, `:where()`, `:root .card`, `@supports`,
         `@layer`) is refused, and so is a declaration this reader cannot place at a canonical
         block's top level (a `style=` attribute, a block-valued custom property);
      b. each value is a LITERAL colour, `#rgb` or `#rrggbb` — no `var()`, no `!important`. A
         `var()` alias is resolved by the cascade, which can override it after the block (r3 X1);
      c. each canonical block declares BOTH tokens, and holds no nested rule (r1 Cm4).
    ⚠ That is all it claims. Which value the browser USES — a later block, a second stylesheet,
    the shim's pressed pair, a background painted by some other rule — is not modelled here.
    """
    blocks: list[tuple[str, dict[str, str]]] = []
    refusals: list[str] = []
    accounted = 0
    for ctx, sel, where, body in _rules(fragment_css):
        if not _TOKEN_DECL.search(body):
            continue
        decls, nested = _declarations(body)
        if (ctx, sel) not in CANONICAL_BLOCKS:
            refusals.append(f"{where}: declares a palette token outside the canonical palette "
                            f"blocks — {_FORMAT_HELP}")
            accounted += len(_TOKEN_DECL.findall(body))     # reported here, not as stray
            continue
        if nested:
            refusals.append(f"{where}: CSS nesting inside a palette block — write each palette "
                            f"as its own flat rule")
            accounted += len(_TOKEN_DECL.findall(body))
            continue
        tokens = [(n, v) for n, v in decls if n in PALETTE_TOKENS]
        accounted += len(tokens)
        for name, value in tokens:
            if not _HEX.fullmatch(value):
                refusals.append(f"{where}: `{name}: {value}` is not a literal colour — write it "
                                f"as #rgb or #rrggbb, with no var() and no !important")
        got = {n for n, _ in tokens}
        for tok in PALETTE_TOKENS:
            if tok not in got:
                refusals.append(f"{where}: does not declare {tok} — declare a literal {tok} in "
                                f"this block")
        blocks.append((where, dict(tokens)))
    stray = len(_TOKEN_DECL.findall(strip_css_comments(fragment_css))) - accounted
    if stray > 0:
        refusals.append(f"{stray} declaration(s) of --bg/--em outside any rule's top level (a "
                        f"`style=` attribute or a block-valued custom property) — {_FORMAT_HELP}")
    if refusals:
        raise SystemExit(
            "brief-compose: this page carries the text-style switcher, and its palette CSS is "
            "not in the format the --em check reads:\n  " + "\n  ".join(refusals)
            + "\n  The format is in `brief-compose.palette_blocks`' docstring.")
    return blocks


def _contrast(fg: str, bg: str) -> float:
    """`page_chrome.contrast_ratio` — ONE copy of the WCAG formula, not a third (gen-backlog-page
    has the second). Looked up on the module at call time, so the self-test can stub it."""
    return page_chrome.contrast_ratio(fg, bg)


def assert_em_in_every_palette(fragment_css: str) -> None:
    """REFUSE a page with the text-style switcher whose canonical palette block omits `--em`, gives
    `--bg`/`--em` as anything but a literal colour, or has `--em` under `CONTRAST_MIN` against
    that block's `--bg`. Backlog #376.

    Run on every page whose FINISHED document carries `#schemer`, composer-added or the
    fragment's own (r1 XM3). The format itself is `palette_blocks`.

    ⚠ IT DOES NOT CLAIM RENDERED READABILITY. Which value a pressed theme, a second stylesheet or
    the shim makes the browser use, and the background bold actually sits on, are outside it.
    Rendered readability is verified in a browser — `explainer-delivery.md` §5b for every page;
    backlog #387 will automate it.

    ⛔ THE TRAP, decided 2026-10-24 (`docs/reviews/architecture-review-2026-10-24-em-default.md`)
    and not re-litigated: whether a block is dark is the page's fact (*mechanism shared, palette
    local*), so the composer never WRITES `--em` into a block. It refuses, and names the block.
    ⚠ ZERO PALETTE BLOCKS IS A REFUSAL, NOT A PASS.
    """
    blocks = palette_blocks(fragment_css)
    if not blocks:
        raise SystemExit(
            f"brief-compose: CANNOT VERIFY the text-style switcher — no canonical palette block "
            f"declaring {PALETTE_GROUND} was found, so `--em` cannot be checked. Treat this as "
            f"NOT CHECKED: {_FORMAT_HELP}.")
    weak = []
    for where, decls in blocks:
        em, bg = decls.get(EM_TOKEN), decls.get(PALETTE_GROUND)
        if not (em and bg):         # unreachable: `palette_blocks` refuses a block missing either
            continue
        ratio = _contrast(em, bg)
        if ratio < CONTRAST_MIN:
            weak.append(f"{where}: {EM_TOKEN} {em} on {PALETTE_GROUND} {bg} is {ratio:.2f}:1, "
                        f"below {CONTRAST_MIN}:1")
    if weak:
        raise SystemExit(
            "brief-compose: this page carries the text-style switcher, and bold text is "
            "coloured by `--em`, but a palette block's `--em` is too faint on its own `--bg`:\n  "
            + "\n  ".join(weak)
            + f"\n  Declare a literal {EM_TOKEN} in that block at {CONTRAST_MIN}:1 or more "
              f"against its {PALETTE_GROUND}; the family pair is `#2d4a7c` on a light ground, "
              f"`#9db8e8` on a dark one.")


def vars_read_anywhere(css: str) -> set[str]:
    """Every custom property the CSS reads, INCLUDING those with an inline fallback. PURE.

    ⛔ NOT `referenced_vars`, and the difference is a Blocking found in the r1 review.
    `referenced_vars` deliberately ignores `var(--x, y)` because a fallback means the name resolves
    — which is the right question for `assert_shimmed`, whose job is "does this name resolve at
    all?".

    It is the WRONG question here. The shim DEFINES these tokens, so a fallback never fires:
    `var(--card, #fff)` in OS-dark mode reads the shim's DARK `--card`, not `#fff`. The page reads
    the token, the token has no light value, and the reader gets the dark colour on a light page —
    the original defect, spelled differently. Measured: with the fallback form, the composer
    accepted a page it should have refused.

    Also scans `style="…"` attributes, which reach the browser and are not CSS text anywhere else.
    """
    return {m.group(1) for m in re.finditer(r"var\(\s*(--[\w-]+)", strip_css_comments(css))}


def assert_theme_complete(fragment_css: str, live_control: bool,
                          also_read: str = "") -> None:
    """A page with a WORKING theme toggle must not have a HALF-LIVE one.

    ⛔ THE FAILURE THIS EXISTS FOR, measured 2026-09-08 in Chrome on a fork-built /brief page:
    body text `rgb(20,25,32)` on `rgb(22,21,26)` = **1.03:1**. The fragment declared a light
    palette for SOME of the shim's tokens. For the rest, the shim's DARK value stayed in force
    while the page was in light mode — because a media query has zero specificity and loses to
    any `:root`.

    ⭐ A PARTIAL PALETTE IS WORSE THAN NONE, which is why the rule is shaped this way. A page that
    declares nothing gets a fully inert toggle and stays readable — a 2026-09-05 page measured
    15.22:1 in BOTH themes, i.e. readable by accident. Declaring half is what produces 1.03:1.

    CONDITIONAL ON A LIVE CONTROL, deliberately. An unconditional rule would refuse the
    deliberately non-toggleable pages, which today correctly compose with a stamp and no button.

    ⛔ ONLY TOKENS THE PAGE ACTUALLY READS. Measured 2026-09-10, on the first live run: the goals
    page was refused for `--structure-br`, which **nothing in the repo reads** — not the page, not
    the chrome, not the tray. Demanding a light value for a token with no consumer forces a
    declaration with no observable effect, which is a guard asking to be satisfied rather than a
    guard describing a defect. The failure needs all three: the shim supplies it DARK, the page
    READS it, and no light value overrides it.
    """
    if not live_control:
        return
    if css_scan_truncated(fragment_css):
        raise SystemExit(
            "brief-compose: CANNOT RUN — this page's CSS ends inside an unterminated string or "
            "comment, so the half-live-toggle scan cannot read the rest of it and would compare an "
            "empty palette against an empty set of reads. Treat this as NOT CHECKED, and close the "
            "quote or comment.")
    read = vars_read_anywhere(fragment_css + "\n" + also_read)
    missing = sorted((shim_dark_tokens() & read) - light_palette_tokens(fragment_css))
    if missing:
        raise SystemExit(
            "brief-compose: this page has a WORKING theme toggle, but its light palette does not "
            "cover every token the OS-dark shim supplies:\n  " + ", ".join(missing)
            + "\n  In light mode those keep the shim's DARK value — a media query has no "
              "specificity, so it loses to any `:root`, and the result is a HALF-LIVE toggle."
              "\n  Measured 2026-09-08: exactly this produced body text at 1.03:1."
              "\n  Declare them in the fragment's `:root[data-theme=\"light\"]` (or `:root`), or "
              "remove the theme control so the toggle is inert and the page stays readable.")


def assert_shimmed(tray_css: str, content_css: str) -> None:
    """Every name the tray reads must resolve, or the tray renders with pieces silently missing.

    This is the guard that was absent. A `var(--x)` naming nothing is not a CSS error — the
    declaration is simply dropped, so a border or a background vanishes and the page still looks
    deliberate. Nothing could have caught it by reading; it took measuring computed styles in a
    browser. Now a tray that grows a new dependency fails the compose instead of shipping.
    """
    # ⟳ 2026-10-06: `- declared_vars(tray_css)` ADDED, and it is a false-positive fix, not a
    # loosening. The three subtractions name the three places a value can legitimately come
    # from; this one was missing, so a name the tray BOTH declares and reads was reported as
    # defined by nobody. Reached the moment the tray grew its first self-contained block (the
    # text-style scheme declares `--head`/`--prose`/`--emph` on `:root` and then spends them in
    # its own consumption rules) -- before that the tray only ever READ names, which is why the
    # omission was invisible for as long as it was.
    # ⚠ IT ADDS NO NEW BLIND SPOT. `declared_vars` is textual, so a declaration inside a
    # `@media` block that never applies counts as a declaration -- but that is equally true of
    # the two terms already subtracted, so this widens the existing weakness to a third place
    # rather than introducing a different kind. What it must NOT do is make a genuinely
    # undefined name pass, and the case below severs exactly that.
    missing = sorted(referenced_vars(tray_css) - declared_vars(SHIM)
                     - declared_vars(content_css) - declared_vars(tray_css))
    if missing:
        raise SystemExit(
            "brief-compose: the tray reads custom properties nothing defines: "
            + ", ".join(missing)
            + "\n  Each would silently drop its declaration (no error, just a missing border or"
            "\n  colour). Add a default to SHIM in this file, or define it in the content fragment."
        )


def find_source(explicit: str | None, root: pathlib.Path | None = None,
                exclude: pathlib.Path | None = None) -> pathlib.Path:
    """The newest page that actually HAS a tray. Never guesses; raises if there is none.

    `exclude` is the page about to be written. A page must never lift its tray from ITSELF:
    it is the newest file the instant it exists, so every later recompose would re-lift its
    own copy and no improvement to the tray could ever reach it again.

    ⚠ THIS IS NOT WHAT BACKLOG #106 WAS ABOUT, and saying so is the point. The row proposed
    exactly this as one of two candidate fixes for the page growing every recompose — but a
    measured control in which no page EVER lifted from itself grew at precisely the same
    +1,515 bytes/generation. The growth lived in `extract_tray`; this only stops a page
    freezing its tray at whatever version it was born with. Two defects, one symptom.

    An explicit `--source` is honoured even if it names the output: the caller stated it.

    ⚠ `root` resolves at CALL time, not at `def` time. Binding the root as the default value
    would freeze the reader's real `~/explainers` into the signature, and `--self-test` could
    then never drive `main()` against a temp directory — the wiring that passes `exclude`
    would be guarded by nothing.
    """
    root = served_root() if root is None else root
    if explicit:
        p = pathlib.Path(explicit).expanduser()
        if not p.is_file():
            raise SystemExit(f"brief-compose: --source not found: {p}")
        if not has_tray(p.read_text(encoding="utf-8")):
            raise SystemExit(f"brief-compose: --source has no Ask tray: {p}")
        return p
    if not root.is_dir():
        raise SystemExit(f"brief-compose: no explainer directory at {root}. For a project's first page, "
                         f"re-run with\n  {SEED_REMEDY}")
    skip = exclude.resolve() if exclude else None
    for p in sorted(root.glob("*.html"), key=lambda f: f.stat().st_mtime, reverse=True):
        if skip and p.resolve() == skip:
            continue
        if has_tray(p.read_text(encoding="utf-8", errors="ignore")):
            return p
    raise SystemExit(
        f"brief-compose: no page in {root} contains an Ask tray. Refusing to write a brief without "
        f"it. For a project's first page, re-run with\n  {SEED_REMEDY}"
    )


def compose_page(content: str, title: str, src_text: str, generated_at: str) -> str:
    """The ONE composer path: lift the tray from `src_text`, splice it into `content`. `main` and `seed_now`
    both call it, so a change anywhere on it — extractor included — reaches the seed check."""
    css, markup, script = extract_tray(src_text, css_of(content))
    return compose(content, title, css, markup, script, generated_at)


# A page's name starts with its date (explainer-delivery.md §1). Only such a name can be ordered by time.
DATED_NAME = re.compile(r"[0-9]{4}-[0-9]{2}-[0-9]{2}-")


def newest_tray_page(d: pathlib.Path) -> pathlib.Path | None:
    """The newest page in `d` that carries a tray, newest by NAME — a page's name carries its date, and a fresh
    checkout gives every file one mtime. Fragments are skipped, and so is a name with no date (backlog #783 F2):
    `how-to-ask.html` sorts above every date, so it was "newest" however old its tray. None when no dated page has
    a tray. Only the SEED is chosen here (`seed_now`); a compose picks its source with `find_source`, by mtime."""
    return next((q for q in sorted(d.glob("*.html"), key=lambda q: q.name, reverse=True)
                 if DATED_NAME.match(q.name) and ".fragment." not in q.name
                 and has_tray(q.read_text(encoding="utf-8", errors="ignore"))), None)


def no_seed_source(repo: pathlib.Path) -> str:
    """Why `seed_now` is None, for `--reship-seed` and `seed_problem` alike."""
    return f"no page named YYYY-MM-DD-….html in {repo / 'docs' / 'explainers'} has a tray to re-ship the seed from"


def seed_source(repo: pathlib.Path) -> tuple[pathlib.Path, str] | None:
    """The page the seed's tray is lifted from, and its text; None when there is none. A page that is not UTF-8, or that
    holds no whole tray, is refused BY NAME (backlog #918): neither error names a file, so the healthy seed fragment
    was blamed."""
    src = newest_tray_page(repo / "docs" / "explainers")
    if src is None:
        return None
    try:
        text = src.read_text(encoding="utf-8")
        extract_tray(text)
    except UnicodeDecodeError as exc:
        raise SystemExit(f"brief-compose: {src} is not UTF-8: {exc}") from None
    except SystemExit as exc:
        raise SystemExit(f"brief-compose: no tray can be lifted from {src}: {exc}") from None
    return src, text


def seed_now(repo: pathlib.Path = REPO) -> str | None:
    """The WHOLE seed page the CURRENT composer emits: the seed's fragment, title and stamp, with the tray of
    this repository's newest dated tray-bearing page. None when the repository has no such page.

    ⟳ S6 r2 (Codex H1): r1 compared `extract_tray(seed) == extract_tray(page)`, one transform applied to
    BOTH operands, so a change in that transform moved both sides together and was invisible (Codex set the
    extracted `#qbox` width 100% -> 99%; the case still passed). Now nothing is applied to the shipped seed:
    `seed_is_current` compares its BYTES to this, and every transform lives on this side only. The stamp is
    a constant, not a clock, which is what makes whole-page identity possible."""
    source = seed_source(repo)
    if source is None:
        return None
    src, src_text = source
    content = (repo / SEED_FRAGMENT).read_text(encoding="utf-8")
    try:
        return compose_page(content, SEED_TITLE, src_text, SEED_STAMP)
    except SystemExit as exc:       # the two do not fit, and either may be at fault: name the page too
        raise SystemExit(f"{exc}\n  (composed with the tray of {src})") from None


def seed_problem(repo: pathlib.Path = REPO) -> str:
    """Why the shipped seed is not exactly the page `seed_now` emits, and the remedy; "" when it is.

    A composer that REFUSES the seed, or a seed file that is missing or cannot be read, is a reason and not a raise
    (backlog #783 F2): raised, it ended the self-test before the remaining cases, and nothing printed named
    `--reship-seed`. The reason names the file, because a decoding error does not."""
    step = f"{SEED_PAGE} cannot be read"
    try:
        seed = (repo / SEED_PAGE).read_text(encoding="utf-8") if (repo / SEED_PAGE).is_file() else ""
        step = "the newest page with a tray cannot be used"
        seed_source(repo)
        step = f"the seed cannot be composed from {SEED_FRAGMENT}"
        now = seed_now(repo)
    except (SystemExit, OSError, UnicodeDecodeError) as exc:
        why = f"{step}: {exc}"
    else:
        if seed and seed == now:
            return ""
        why = (no_seed_source(repo) if now is None else
               f"{SEED_PAGE} {'is not the page the composer emits now' if seed else 'is missing or empty'}")
    return f"{why} — once any cause named here is fixed, re-run `python3 scripts/brief-compose.py --reship-seed`"


def seed_is_current(repo: pathlib.Path = REPO) -> bool:
    """The shipped seed's bytes are exactly the page `seed_now` emits. `seed_problem` says why not."""
    return not seed_problem(repo)


def has_tray(html: str) -> bool:
    return all(m in html for m in TRAY_MARKERS)


# The selectors without which what survives is not a tray: its container and its input. Used as
# the floor under scan-path subtraction — see `_selector_scan`.
# The selectors that name a part of the tray. ONE definition: `_tray_rules` selects with it and
# `_is_page_override` roots on it, and r3 L1 found those two drifting apart as separate copies.
TRAY_SELECTOR = r"#tray|\.askbtn|#qbox|#qt\b|#sentnote|#modechip"
TRAY_BEGIN = "/* ---- Ask tray, extracted verbatim ---- */"
TRAY_END = "/* ---- end Ask tray ---- */"


def _tray_rules(css: str) -> list[str]:
    """Rules whose SELECTOR names a tray part, normalised. PURE.

    ⛔ A COMMENT IS NOT A SELECTOR. `([^{}]+\\{[^{}]*\\})` counts every character before the `{`
    as the selector, so a rule was lifted for what its DOCUMENTATION said — SHIM's
    `:where(h1,h2,h3,h4){position:relative}` matched `.askbtn` from its own comment. The strip
    is applied to the selector region ONLY: `strip_css_comments` also blanks string VALUES,
    which would rewrite the tray this module copies verbatim.

    One normaliser, used for both the page being scanned and the fragment it is compared
    against, so "the same rule" means the same thing on both sides.
    """
    out = []
    for rule in re.findall(r"([^{}]+\{[^{}]*\})", css):
        selector, _, block = rule.partition("{")
        selector = re.sub(r"/\*.*?\*/", "", selector, flags=re.S).strip()
        if re.search(TRAY_SELECTOR, selector):
            out.append(selector + "{" + block)
    return out


def _is_page_override(rule: str) -> bool:
    """Is this a PAGE's override of the tray, rather than a rule OF the tray? PURE.

    ⚠ THIS IS A CLAIM ABOUT THE OVERRIDES THIS PROJECT EMITS, NOT A DEFINITION OF "override"
    (r4 M2, r5). They are DESCENDANT selectors qualifying one tray part by another —
    `#tray #qbox{…}` — because `gen-backlog-page.py:1480` needs them to be: *"a plain `#qbox`
    rule here loses the cascade; two ids win without touching the lifted code."* Shape is intent,
    for the shapes we write. `body #qbox`, `#qbox.wide` and `#tray>#qbox` would also beat a bare
    `#qbox` and are NOT recognised — all misses in the safe direction, since an unrecognised
    override is lifted rather than destroyed. Do not read this as "what an override is".

    ⛔ SO A BARE TRAY SELECTOR IS NEVER SUBTRACTED, whatever the fragment declares. r3's Blocking
    was exactly that: a fragment duplicating `.askbtn{c:3}` — the heading ask path — and the
    previous design removed it, because the guard was an all-or-nothing floor applied AFTER
    subtraction rather than a rule about what may be subtracted at all. SHIM's own comment on
    that rule: *"the tray appends an ABSOLUTELY positioned `.askbtn` to every heading… 29 of the
    33 pages carrying a tray had NO positioning context; 6 buttons unreachable."*

    ⚠ A GROUPED selector (`#tray, #qbox`) is not an override — it is one rule for several parts,
    and it contains a space for an unrelated reason.
    """
    selector = " ".join(rule.partition("{")[0].split())
    if "," in selector:
        return False
    parts = selector.split(" ")
    # ⛔ BOTH ENDS MUST NAME A TRAY PART (r4 Codex B1 / r4 Claude L1). Rooting alone was not
    # enough: `#tray .in` styles the tray's own inner wrapper and is descendant-rooted, so the
    # first version classified the ONE genuine descendant rule in the live 18-rule region as
    # subtractable. `gen-backlog-page.py:1480` says "two IDS win" — the overrides that exist
    # qualify one tray part BY ANOTHER, and `.in` is not one.
    # ⚠ NO `len(parts) >= 2` TEST — the qualifier clause below already implies it: a bare
    # selector has no `parts[1:]`, so `any()` is False. It was measured SURVIVING as a mutation
    # once the qualifier landed, which is the tell for a redundant clause rather than an
    # unguarded one. THIRD clause on this branch to stop deciding; the first two were kept and
    # marked, this one is deleted because it says nothing the next line does not.
    return (re.search(TRAY_SELECTOR, parts[0]) is not None
            and any(re.search(TRAY_SELECTOR, p) for p in parts[1:]))


def _selector_scan(style: str, fragment_css: str = "") -> str:
    """The tray rules of a page composed BEFORE `TRAY_END` existed. MIGRATION ONLY.

    ⚠ Delete this once no unmarked page is anyone's `--source`. It is a second answer to
    "what is the tray", and two answers to one question drift — it survives only because 44
    pages already on disk have no marker to read.

    Two things it must do that a plain filter does not:

      * ⛔ A COMMENT IS NOT A SELECTOR. `([^{}]+\\{[^{}]*\\})` counts every character before
        the `{` as the selector, so a rule was lifted for what its DOCUMENTATION said. The
        strip is applied to the selector region only — `strip_css_comments` also blanks
        string VALUES, which would rewrite the tray this function copies verbatim.
      * ⛔ DE-DUPLICATE, KEEPING THE **LAST** COPY. Not the first: two identical rules with
        an equal-specificity rule between them resolve to the later one, so keeping the
        first can flip the cascade. Keeping the last cannot — whichever rule was last still
        is. Without this a legacy page freezes its duplicates inside the new markers forever
        (`backlog-table.html`: 109 copies of three rules, 34,881 bytes).
    """
    keep = _tray_rules(style)
    # ⛔ A RULE THE PAGE DECLARES IS NOT PART OF THE TRAY (r1 Codex). Page-specific `#tray …`
    # overrides are DELIBERATE — `gen-backlog-page.py:1480` emits `#tray #qbox{…}` precisely
    # because a plain `#qbox` loses the cascade to the lifted tray — and a scan cannot tell them
    # from the tray's own rules by selector. Lifting them makes a page's private override part
    # of the canonical tray, inherited by every page later composed from it.
    #
    # ⚠ THIS BELONGS HERE AND NOWHERE ELSE. r1 and r2 each produced a Blocking by also applying
    # it to the MARKED region; see `extract_tray`. Here the input is a rule LIST this function
    # just built, so removing a member cannot corrupt a neighbour — the whole class of defect
    # that text removal has.
    #
    # ⛔ NEVER SUBTRACT THE TRAY AWAY ENTIRELY. A fragment CAN declare every rule the tray has:
    # the backlog #88 fixture composes from a page that IS the tray source. Subtracting then
    # leaves `css` empty and `extract_tray` refuses — the fix becoming the outage this module
    # exists to prevent. Measured: the suite went `incomplete tray in source (css=False …)`.
    # ⛔ AND A FLOOR UNDER PARTIAL SUBTRACTION (r2 M1). `subtracted or keep` guarded only the
    # endpoint where EVERYTHING is subtracted; the middle of the continuum silently yielded a
    # partial tray. MEASURED against the real `goals.html` tray with a fragment duplicating
    # three of its rules: `['.askbtn', '#tray', '#qbox']` dropped — the container, the textarea
    # and the ask button, i.e. the tray's load-bearing three — with `css` non-empty and no
    # refusal. The floor asks whether what survives is still a tray at all.
    own = set(_tray_rules(fragment_css))
    subtracted = [rule for rule in keep
                  if not (rule in own and _is_page_override(rule))]
    # ⛔ THERE IS NO `or keep` FALLBACK, and removing it was r4 M1. It defended a state
    # `_is_page_override` made unreachable — a fragment declaring EVERY tray rule now requires a
    # "tray" whose every rule is descendant-rooted and tray-qualified, i.e. not a tray. Measured
    # SURVIVING as a mutation, and measured again as never asserted: the one place it executed
    # was the no-tray fixture, where `keep` is already empty and `extract_tray` raises either
    # way. On that degenerate input, silently returning the unsubtracted set is FAIL-SILENT;
    # letting `css` go empty makes `extract_tray` refuse, which is this module's stated contract.
    keep = subtracted
    last = {rule: i for i, rule in enumerate(keep)}
    return "\n".join(rule for i, rule in enumerate(keep) if last[rule] == i)


def extract_tray(html: str, fragment_css: str = "") -> tuple[str, str, str]:
    """(css, markup, script) — verbatim. Raises if any piece is missing.

    ⭐ EXTRACTION IS IDEMPOTENT: extracting from a page this script composed returns exactly
    what was put in, so `compose(compose(x)) == compose(x)`. It was not, and backlog #106 is
    the 12.4 MB that cost. Two independent accumulators, both fixed here:

      * ⛔ A RULE WAS SELECTED BY WHAT ITS COMMENT SAID. `([^{}]+\\{[^{}]*\\})` treats every
        character before a `{` as the selector, so SHIM's `:where(h1,h2,h3,h4){…}` — whose
        preceding comment explains that the tray appends an absolutely positioned `.askbtn`
        — matched `\\.askbtn` and was lifted as tray CSS. `compose` then re-added SHIM in
        full beside the lifted copy: +1,489 bytes of pure comment per generation. The
        comment is stripped from the SELECTOR REGION only. ⚠ NOT via `strip_css_comments`,
        which also blanks string VALUES — that would rewrite the tray this function exists
        to copy verbatim. Declarations inside `{…}` are never touched.
      * ⛔ THE SCRIPT SLICE RAN TO END-OF-FILE, carrying the source's own `</body></html>`,
        which `compose` then re-closed: +17 bytes per generation. It now ends at the last
        `</script>`.

    ⚠ Both fixes converge an already-accumulated page in ONE pass — pinned by a case. A fix
    that shed one copy per recompose would need 872 of them to repair `backlog-table.html`,
    which is indistinguishable from not fixing it.
    """
    m = re.search(r"<style>(.*?)</style>", html, re.S)
    if not m:
        raise SystemExit("brief-compose: source has no <style> block")
    style = m.group(1)
    # ⚠ ONE `rfind` PER LINE, so a mutation entry can anchor on the marker it is about. As a
    # single expression the two shared an anchor, and the END entry had to pin the following
    # `if` as context — which orphaned it the moment a later edit touched that line (r2 L3).
    begin = style.rfind(TRAY_BEGIN)
    marked_end = style.rfind(TRAY_END)
    if begin >= 0 and marked_end > begin:
        # ⭐ VERBATIM. NOTHING IS APPLIED TO THIS SLICE — not a filter, not a substring removal.
        # r1 and r2 each produced a Blocking by transforming it: r1 rebuilt it from a parsed rule
        # list (dropping `#sendbtn`, flattening `@media`); r2 removed rule TEXT, which is not
        # whole-rule bounded and MANGLES rather than deletes. Measured, through the production
        # path: `.x#tray{a:1}` → `.x`, `@media (…){#tray{a:1}}` → `@media (…){}`, and worst,
        # a fragment owning `#qbox{b:2}` turned the region's `#tray #qbox{b:2}` into a dangling
        # `#tray ` — a selector with no block, which swallows every rule after it.
        # The region contains only what `compose` wrote. It needs no inference, so it gets none.
        css = style[begin + len(TRAY_BEGIN):marked_end].strip()   # the STATED boundary
    else:
        css = _selector_scan(style, fragment_css)              # pages composed before it existed
    div = re.search(r'<div id="tray".*?</div>\s*</div>', html, re.S)
    idx = html.rfind("<script>")
    end = html.rfind("</script>")
    if not css or not div or idx < 0 or end < idx:
        raise SystemExit(
            f"brief-compose: incomplete tray in source "
            f"(css={bool(css)} markup={bool(div)} script={idx >= 0 and end > idx})"
        )
    # ⛔ THE LAZY MATCH STOPS ONE `</div>` SHORT on a tray whose inner div nests another (backlog #470,
    # review round 2): `<div id="tray"><div class="in">…<div class="trow">…</div>\n</div>` ends at the
    # trow's and the inner div's closes, so every composed page left `#tray` open at `</body>`, and the
    # next compose lifted that truncated copy verbatim. Closing what the slice opened repairs a truncated
    # source and a whole one alike, in ONE pass.
    markup = div.group(0)
    markup += "</div>" * (len(re.findall(r"<div\b", markup)) - markup.count("</div>"))
    return css, markup, html[idx:end + len("</script>")]


def chrome_for(content: str, generated_at: str) -> tuple[str, str, str]:
    """(extra_css, bar_markup, extra_script) for a fragment. Backlog #76/#77.

    THREE cases, because this file COMPOSES rather than generates and the fragments
    reaching it are not alike:

    1. The fragment already carries the control — every page from a wired generator does.
       Add NOTHING. Composing a second bar onto the dashboard would be the most visible
       possible bug and the easiest to introduce.
    2. It carries both `data-theme` palettes but no control — add the full bar, minus the
       refresh button: a composed brief is a snapshot with no generator to call.
    3. It carries neither — add the STAMP ONLY. A control here would change an attribute
       the fragment does not style, which is the fail-silent `page_chrome` exists to
       prevent: a button that looks shipped and does nothing is worse than no button. The
       stamp still works, and it is the half that matters when a page might be stale.
    """
    # ⚠ `markup_of`, THE SAME AS THE OTHER CALL SITE (r3 R3-3). These two disagreed: this one asked
    # the raw document and the guard asked the markup, so a fragment whose chrome block sits inside
    # an HTML comment convinced THIS site it brought its own control (so none was added) while the
    # comment meant there was none — the page shipped with a stamp and no theme button, silently.
    # Third instance-not-class fix in this branch; one helper, both sites.
    if page_chrome.has_control(markup_of(content)):
        # ⚠ Codex High: this used to trust the button id alone, so a fragment carrying the
        # button but NO script composed to a page with one INERT control and no stamp —
        # the exact fail-silent this module exists for, reached through the composer.
        # Trust it only if it is genuinely wired, and supply a stamp if it lacks one.
        page_chrome.assert_wired(content, "brief-compose (fragment's own chrome)")
        # ⛔ THE STYLESHEET SHIPS EVEN WHEN THE MARKUP DOES NOT — r1 BLOCKING/HIGH.
        # Both returns below used to give css="". A fragment bringing its own control then
        # produced a finished page with a control and NO chrome CSS, so the bar rendered
        # wherever it fell and scrolled away: measured y=8423 of 8481. That is backlog
        # #300's own defect, shipped through the guard written to prevent it — and the
        # guard could not see it because it was only ever run on the FRAGMENT.
        # The markup is still the fragment's own; only the stylesheet is supplied.
        if 'class="chrome-when"' in content:
            return page_chrome.chrome_css(), "", ""
        return (page_chrome.chrome_css(),
                page_chrome.stamp_bar(generated_at), "")
    if page_chrome.missing_palettes(content + page_chrome.theme_control()):
        return (page_chrome.chrome_css(),
                page_chrome.stamp_bar(generated_at), "")
    # ⛔ THE ONE `textstyle=True` IN THE REPOSITORY. `chrome_bar` defaults it OFF because
    # four of its five callers are dense tabular pages the three-role scheme was never
    # tuned against; the explainer family is the prose one, and the only scope the reader
    # asked for. Reached only on this branch -- the two returns above add a STAMP ONLY,
    # so a fragment that brings its own chrome or lacks a palette gets no switcher either,
    # which is correct: both are the fail-silent this module exists to prevent.
    # ⛔ `textstyle` OFF when the fragment ALREADY carries a switcher — r1 BLOCKING, found
    # by both halves. Emitting a second `#schemer` makes one of the two inert, and the two
    # then show contradictory selected states. Measured 2 of 2 —
    # BOTH real fragments that reach this branch already carry `id="schemer"`, so every page
    # that got this feature got the collision. `assert_wired` now also refuses a duplicate
    # id outright; this keeps the composer from creating one in the first place.
    #
    # ⟳ 2026-10-19, r6 CLAUDE MEDIUM — THE REASON r1 GAVE IS NOW BACKWARDS, and it was being
    # used to cost an open decision. r1 said the composer's copy "would therefore be the DEAD
    # one" because `getElementById` returns the FIRST match and the bar was appended to the
    # END of <body>. The resting place moved under the <h1> at `de48f095`. Measured on the
    # real composed 2026-10-06 page: `<h1>` at 16327, the slot at 16388, the fragment's own
    # `id="schemer"` at 17041 — so the COMPOSER's copy is now first, i.e. the live one, and
    # the hand-authored copy would be the dead one. The refusal above is unaffected and
    # still correct; only the stated reason was stale.
    #
    # ⚠ AND THAT RE-COSTS AN OPEN OPTION, which is why the correction is not cosmetic. The
    # owner chose a runtime DOM move partly because "the composer emits the dead one" made
    # the composer-owns-the-switcher route look worse than it is. With the bar first in
    # document order that objection is gone. The route is not taken here — it is the owner's
    # call and the current fix works — but it should be re-costed, not inherited.
    own_switcher = page_chrome.has_text_control(content)
    # ⛔ AND NOT IF NOTHING WOULD CONSUME IT — r1 BLOCKING. `text_style_css()` styles ONLY
    # `.ex-body …`, and NOTHING in this repository emits that class; it is hand-authored,
    # on 2 of 20 repo fragments and 7 of 95 live pages. On a fragment without it the three
    # buttons flip an attribute, persist a choice and restyle nothing — three options, one
    # rendering, which is the fail-silent `page_chrome` exists to prevent. The composer
    # therefore DECLINES to emit a control that cannot work; `assert_wired` separately
    # refuses anyone who emits one anyway, so the rule has both a producer and a gate.
    # ⛔ ASK page_chrome, DO NOT RE-SPELL THE TEST — r2 flagged this line's substring form
    # alongside the one in `page_chrome`, which is the tell that one rule had two spellings.
    # A second implementation of one rule drifts; this repository has measured that 17 times.
    # ⟳ 2026-10-27, backlog #376: THE CONSUMER IS NO LONGER REQUIRED HERE, because `compose`
    # SUPPLIES one — it wraps the body in `TEXT_SCOPE_CLASS` whenever the bar it places carries
    # the switcher and the fragment opted in to nothing. The fail-silent above is still refused:
    # `assert_wired` checks the FINISHED document for a consumer. What the default adds is the
    # `--em` trap, which `compose` checks on the finished page — see `assert_em_in_every_palette`.
    want_switcher = not own_switcher
    return (page_chrome.chrome_css()
            + (page_chrome.text_style_css() if want_switcher or own_switcher else ""),
            page_chrome.chrome_bar("", generated_at, refresh=False,
                                   textstyle=want_switcher),
            f"<script>{page_chrome.chrome_script()}</script>")


# ── BACKLOG #603: DECISION TAGS ─────────────────────────────────────────────────────────
# The owner, 2026-11-11 06:03: "when we review a document and decisions need to be made based
# on the document contents, selection card may interfere with the workflow. Just show me
# decision points clearly as a contract document mark signature lines with yellow tag (and show
# total number of decisions and remaining number of decisions etc.)"
#
# THE MARKUP, in the fragment: any element carrying `data-decision`. No value (or an empty one)
# is an OPEN decision; a value is the ANSWER that was given, and the tag turns green with it:
#     <p data-decision>Approve D1 — the audience is a stranger?</p>
#     <p data-decision="Approved 11-11, keep the stranger">Approve D1 …?</p>
# It is the same shape as the `data-derived` claims a fragment already carries.
#
# ⛔ THE NUMBERS ARE DERIVED, NEVER TYPED. `n of N`, the total and the remaining count all come
# from ONE list — the parse below — so the counter cannot disagree with the tags it counts, and
# a fragment has nowhere to type a number. Asked of the PARSE, not a regex: a `data-decision`
# inside an attribute value or a script string is not markup and is not counted.
DECISION_ATTR = "data-decision"
# ⟳ r1 (Claude F5): a fragment that already numbers its decisions its own way ("D7", "Q1") says so
# with `data-decision-label`, and the tag LEADS with that label. Without it, "DECISION 5" on a page
# that says "D5" throughout reads as the wrong decision.
DECISION_LABEL_ATTR = "data-decision-label"
# ⟳ 2026-11-24 18:39, the owner: "user should have buttons for each available choices or [other] button for
# other opinion. Current [yes], [no] buttons may or may not applicable depends on decision choices." A mark
# may DECLARE its choices, `|`-separated, and which one the page recommends:
#     <p data-decision data-decision-options="A — accept|B — keep old file" data-decision-rec="A — accept">…</p>
# The card then offers ONE button per option (the recommended one marked ★) plus ✎ Other…, and no generic
# Yes / No; a click sends `Q: ANSWER: <option text>`. Without options the card is as before. An options list
# with fewer than two entries, an empty or duplicate entry, or a rec that is not one of them (or a rec with no
# options) is REFUSED at compose time — `_choices`. ⟳ r1 (Codex MAJOR, Claude F1): A CHOICE CANNOT CONTAIN `|`.
# The parser decodes `&#124;` before the split, so an encoded `|` would silently split one choice into two; a
# decision whose start tag encodes `|` as a character reference is therefore REFUSED, never split. ⟳ r1 (Claude
# F2): a valueless `data-decision-options` / `data-decision-rec` is PRESENT (""), not absent, so it is refused
# too. ⟳ r1 (Claude F3): with options and no `data-decision-rec`, a `.rec` line after the element (which the card
# ignores) draws a compose-time WARNING — `decision_warnings`. The validated list reaches the script on the TAG
# (`data-ex-options` / `data-ex-rec`), written only when options are declared, so an option-less decision TAG is
# unchanged and behaves as before (r3 Claude: 6 pages, 33 clicks, identical); the page's bytes still differ by the
# shared decision script, which carries the per-choice code (r2 Codex XM1). A `data-decision-rec` with no options
# is refused — the one behaviour change for an option-less card.
DECISION_OPTIONS_ATTR = "data-decision-options"
DECISION_REC_ATTR = "data-decision-rec"
# ⟳ r1 (Codex 2, Claude F6): the ids are NAMESPACED (`ex-`, like every class this script owns), and
# a fragment that already uses one is REFUSED — a namespace makes a collision unlikely, the refusal
# makes it impossible. `getElementById` returns the FIRST match, so a collision sends "next" to the
# fragment's element instead of the tag.
DECISION_ID = "ex-decision-{n}"

# ⟳ r1 (Codex 1, Claude F3): A DECISION THE OWNER CANNOT SEE MUST NOT BE COUNTED. A tag inserted as
# the marked element's first child is invisible, or not at the spot, in three ways — and each is
# REFUSED at compose time (CANNOT RUN, naming the element), never rendered as a counted, unseen tag:
#   • ON one of these, the span is dropped, foster-parented out of a table, or shown as literal text
#     (raw text), or the element has no inside (void);
_DECISION_REFUSE_ON = frozenset({
    "table", "thead", "tbody", "tfoot", "tr", "colgroup", "caption",
    "select", "option", "optgroup", "datalist",
    "textarea", "title", "xmp", "iframe", "noembed", "noframes", "plaintext",
    "script", "style", "template", "noscript", "head", "html",
    "area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta", "source",
    "track", "wbr",
})
#   • INSIDE one of these, nothing is rendered at all (template content is inert; noscript is not
#     shown with scripting on; a select shows only option text);
_DECISION_REFUSE_INSIDE = frozenset({"template", "noscript", "select", "datalist"})
#   • on or inside an element carrying one of these attributes, nothing is rendered.
_DECISION_HIDING_ATTRS = frozenset({"hidden", "inert"})
#   • ⟳ r3 (Claude F1): ON or INSIDE `<svg>`/`<math>` — foreign content, whose scope boundaries
#     (`foreignObject`, `desc`, `mi`, `mtext`, …) this scanner does not model. REFUSED rather than
#     taught more of the HTML spec: no fragment has a mark there, and a refusal tells the author
#     to move it. Both are also `_P_SCOPE` stops, so a `<p>` is never closed from inside them.
_DECISION_REFUSE_FOREIGN = frozenset({"svg", "math"})
#   • ON a `<details>`, or inside one anywhere but its (first) `<summary>`, the tag is in the part
#     that is collapsed until the reader opens it. ⟳ r2 (Codex 1, 2): r1 OPENED such a `<details>`
#     instead, and both ways it could fail were found — a quoted ` open ` in another attribute read
#     as the `open` attribute, and a named group (`name=`) shows only one of its sections on load.
#     The auto-open is REMOVED, not patched: a mark there is refused, telling the author to move it
#     outside the `<details>` or onto its `<summary>` (always shown). No fragment had one.
# ⟳ r2 (Codex 3): A START TAG THAT CLOSES AN OPEN `<p>`. HTML ends a paragraph implicitly when one
# of these opens while a `p` is "in button scope" (searching down the stack, stopped by a scope
# boundary) — so `<p hidden>x<div data-decision>` puts the div BESIDE the hidden p, not inside it.
# `table` closes a p only in no-quirks mode and is left out: keeping the p can only refuse.
_P_CLOSERS = frozenset({
    "address", "article", "aside", "blockquote", "center", "details", "dialog", "dir", "div", "dl",
    "fieldset", "figcaption", "figure", "footer", "header", "hgroup", "main", "menu", "nav", "ol",
    "p", "search", "section", "summary", "ul", "h1", "h2", "h3", "h4", "h5", "h6", "pre",
    "listing", "form", "li", "dd", "dt", "plaintext", "hr", "xmp",
})
# ⟳ r3 (Claude F1): `svg`/`math` stand in for the foreign scope boundaries inside them — stopping
# at the ROOT is a superset of stopping at `foreignObject`/`mi`/…, and keeping a p can only refuse.
_P_SCOPE = frozenset({"applet", "caption", "html", "table", "td", "th", "marquee", "object",
                      "template", "button", "svg", "math"})
# A FORMATTING element closed with the p is RE-OPENED by the browser around what follows (the
# "active formatting elements"), hidden attribute and all — so a hidden one keeps the p open here.
_FORMATTING = frozenset({"a", "b", "big", "code", "em", "font", "i", "nobr", "s", "small",
                         "strike", "strong", "tt", "u"})
_DECISION_VOID = frozenset({"area", "base", "br", "col", "embed", "hr", "img", "input", "link",
                            "meta", "source", "track", "wbr"})

# ⚠ ITS OWN TOKENS, declared the way SHIM declares its defaults: on `html` (specificity 0,0,1),
# so a page that wants other colours wins by declaring them on `:root`. The dark half is given
# BOTH ways — under the OS media query AND keyed on `[data-theme]` — for the reason SHIM's
# `--em` records: a media query has no specificity, so a toggle keyed only there goes half-live.
# A pair (ink, background, border) always comes from ONE block, so contrast never mixes halves.
# Emitted ONLY on a page that has a decision: every other page composes byte-identical to before.
# ⟳ r1 (Claude F5): `text-transform: none` — a tag inside a page's uppercase label (`.box .lbl`)
# inherited it, and the owner's recorded answer was shown rewritten in capitals.
DECISION_CSS = """
  html { --decide: #3a2c00; --decide-bg: #ffe45c; --decide-br: #c99a00;
         --decided: #14532d; --decided-bg: #d3f2dc; --decided-br: #3d9a5c; }
  @media (prefers-color-scheme: dark) {
    :root:not([data-theme="light"]) { --decide: #1d1600; --decide-bg: #e0bc2a; --decide-br: #f5d24a;
         --decided: #c9f0d5; --decided-bg: #1f4d2e; --decided-br: #4fae70; }
  }
  :root[data-theme="light"] { --decide: #3a2c00; --decide-bg: #ffe45c; --decide-br: #c99a00;
         --decided: #14532d; --decided-bg: #d3f2dc; --decided-br: #3d9a5c; }
  :root[data-theme="dark"] { --decide: #1d1600; --decide-bg: #e0bc2a; --decide-br: #f5d24a;
         --decided: #c9f0d5; --decided-bg: #1f4d2e; --decided-br: #4fae70; }
  .ex-decision { display: inline-block; margin: 0 .5em .3em 0; padding: .1em .6em;
         border: 1px solid var(--decide-br); border-radius: 4px; background: var(--decide-bg);
         color: var(--decide); font: 700 .78rem/1.5 var(--sans); letter-spacing: .03em;
         text-transform: none; vertical-align: baseline; scroll-margin-top: 4rem; }
  .ex-decision-done { border-color: var(--decided-br); background: var(--decided-bg);
         color: var(--decided); }
  .ex-decision-count { margin: .6em 0 1em; padding: .5em .8em; border: 2px solid var(--decide-br);
         border-radius: 6px; background: var(--decide-bg); color: var(--decide);
         font: 600 .92rem/1.5 var(--sans); text-transform: none; }
  .ex-decision-count.all-done { border-color: var(--decided-br); background: var(--decided-bg);
         color: var(--decided); }
  .ex-pick { display: inline-flex; gap: .35em; margin: 0 .5em .3em 0; vertical-align: baseline;
         font: 600 .78rem/1.5 var(--sans); text-transform: none; }
  .ex-pick button { font: inherit; padding: .05em .7em; border-radius: 4px; cursor: pointer;
         border: 1px solid var(--decide-br); background: transparent; color: inherit; }
  .ex-pick button:hover { background: var(--decide-bg); color: var(--decide); }
  .ex-pick button:disabled { opacity: .55; cursor: progress; }
  .ex-pick input { font: inherit; padding: .05em .4em; min-width: 16em; }
  .ex-pick .ex-pick-sent { padding: .05em .6em; border: 1px solid var(--decided-br);
         border-radius: 4px; background: var(--decided-bg); color: var(--decided); }
  .ex-pick .ex-pick-err { padding: .05em .6em; border: 1px dashed var(--decide-br); border-radius: 4px;
         background: var(--decide-bg); color: var(--decide); }
  .ex-decision-count a { color: inherit; }
"""


# ⟳ 2026-11-23 21:00, the owner: "there are so many. Can you modify the cards so that I can select yes
# or not within each cards?" — a 28-decision walkthrough answered by typing labels into the Ask box was
# the friction. Each OPEN tag gets Yes / No / Other… beside it. A click POSTs to the SAME endpoint and in
# the SAME three-line shape the Ask tray's `compose()` sends (section, quote, Q:), so the session's
# question watcher needs no change: the section line is the tag's own text, the Q: line is
# `ANSWER: yes|no|<text>`. ⚠ A click does NOT answer the decision — the session sets `data-decision`
# and recomposes (explainer-delivery §3a); until then the card says "sent" (with `change` to send again),
# remembered per browser and keyed by the decision itself, so a reload does not offer it twice and a
# renumbered page shows it on no other card. ⟳ r1 (Claude F1): the Ask answerer SKIPS such an entry
# (`ask_answerer.is_decision_answer`) — a click is never a paid question. Opened from a file (no server),
# it copies the line to the clipboard instead, as the tray does. Emitted on any page with a decision (r4).
DECISION_JS = r"""
(function(){
  var LIVE = /^https?:$/.test(location.protocol);
  var DOC = location.pathname.replace(/^\//, '') || 'latest';
  function norm(t){ return String(t || '').replace(/\s+/g, ' ').trim(); }
  function hash(t){
    for (var h = 2166136261, i = 0; i < t.length; i++) { h ^= t.charCodeAt(i); h = Math.imul(h, 16777619) >>> 0; }
    return h.toString(16);
  }
  // ⟳ r1 (Codex 3): the label is ONE line, or the three-line shape breaks.
  function labelOf(tag){ return norm(tag.textContent).replace(/^\S+\s+\S+\s+/, ''); }
  function done(tag){ return tag.classList.contains('ex-decision-done'); }
  // ⟳ r2 (Codex 2): the question is the host's text with the tag and EVERY control removed — our
  // `.ex-pick`, the tray's `.askbtn` (appended to h2/h3 AFTER this script ran) and any button — at any
  // depth, so a heading reads the same at load and at click and the quote never ends in "ask".
  function textOf(n, tag){
    if (n === tag) return '';
    if (n.nodeType === 3) return n.textContent;
    if (n.nodeType !== 1 || n.tagName === 'BUTTON' || n.classList.contains('ex-pick')
        || n.classList.contains('askbtn')) return '';
    var out = '';
    Array.prototype.forEach.call(n.childNodes, function(c){ out += textOf(c, tag); });
    return out;
  }
  function questionOf(tag){ return norm(textOf(tag.parentNode, tag)); }
  // ⟳ r1 (Codex 1, Claude F2): keyed by WHICH decision it is (page, the label without its ordinal, a
  // hash of the question), never by `ex-decision-<n>`, so a renumbered page cannot show one card's
  // answer on another. ⟳ r2 (Codex 1): the hash is of the FULL question (it was cut at 400).
  // ⟳ r4 (Codex BLOCKER): two decisions with the same label and question are REFUSED at compose time
  // (`render_decisions`), so this key is unique on a page — the occurrence suffix r2 and r3 patched is
  // gone. Computed ONCE, before anything else edits the page.
  // ⟳ r3 (Claude F1): a DONE tag's label is the open one plus `— ANSWERED: <value>`; that tail goes first,
  // so a decision has ONE key whether it is open or done — which is what lets the load forget it.
  function baseKey(tag){
    var l = labelOf(tag);
    if (done(tag)) l = l.replace(/^([\s\S]*?DECISION \d+ of \d+) — ANSWERED: [\s\S]*$/, '$1');
    return 'ex-pick:' + DOC + ':' + l.replace(/\s*(—\s*)?DECISION \d+ of \d+$/, '')
      + ':' + hash(questionOf(tag));
  }
  function key(tag){
    if (!tag.exKey) tag.exKey = baseKey(tag);
    return tag.exKey;
  }
  function load(tag){ try { return localStorage.getItem(key(tag)); } catch (e) { return null; } }
  function save(tag, v){ try { localStorage.setItem(key(tag), v); } catch (e) {} }
  function forget(tag){ try { localStorage.removeItem(key(tag)); } catch (e) {} }
  function button(text, fn){
    var b = document.createElement('button'); b.type = 'button'; b.textContent = text;
    b.addEventListener('click', fn); return b;
  }
  function busy(box, on){
    box.exBusy = on;
    Array.prototype.forEach.call(box.querySelectorAll('button, input'), function(c){ c.disabled = on; });
  }
  // ⟳ r1 (Claude F2): "sent" is not final — `change` offers the buttons again. ⟳ r3 (Claude F4): it does NOT
  // forget what was sent — that answer IS in questions.md until a new one replaces it (`save` on the next send),
  // so an abandoned `change` or a reload still shows it.
  function sent(tag, box, answer){
    box.innerHTML = '';
    var s = document.createElement('span');
    s.className = 'ex-pick-sent';
    s.textContent = '✓ sent: ' + answer + ' — the page updates when the session records it';
    box.appendChild(s);
    box.appendChild(button('change', function(){ offer(tag, box); }));
  }
  function fail(box, msg){
    var e = box.querySelector('.ex-pick-err') || document.createElement('span');
    e.className = 'ex-pick-err'; e.textContent = msg; box.appendChild(e);
  }
  function send(tag, box, answer){
    if (box.exBusy) return;                  // ⟳ r1 (Claude F6): a double click sends ONE entry
    /*EX-WALK-GATE*/
    var body = '**' + labelOf(tag) + '**\n   > ' + questionOf(tag).slice(0, 400) + '\n   Q: ANSWER: ' + answer;
    if (!LIVE){
      if (navigator.clipboard) navigator.clipboard.writeText(body).then(function(){
        sent(tag, box, answer + ' (copied — paste it into the session)'); }, function(){
        fail(box, '⚠ could not copy'); });
      else fail(box, '⚠ no server and no clipboard — type the answer in the session');
      return;
    }
    busy(box, true);
    fetch('/questions', { method: 'POST', headers: {'Content-Type': 'application/json'},
      body: JSON.stringify({ doc: DOC, text: body }) }).then(function(r){
      if (!r.ok) throw new Error('HTTP ' + r.status);
      busy(box, false); save(tag, answer); sent(tag, box, answer);
    }).catch(function(e){ busy(box, false); fail(box, '⚠ send failed (' + e.message + ')'); });
  }
  // The page's own recommendation (owner 11-23 21:08), from the next `.rec` after the tag's element and
  // before the next decision. ⟳ r1 (Codex 2, Claude F3): the bold is used only when it OPENS the
  // paragraph; otherwise the text, less a `Recommend:` / `Recommended:` lead, up to its first sentence end.
  var LEAD = /^\s*Recommend(?:ed|ation)?\b\s*:?\s*/i;
  function opening(s){
    for (var i = 0; i < s.childNodes.length; i++) {
      var n = s.childNodes[i];
      if (n.nodeType === 8) continue;
      if (n.nodeType === 3) { if (n.textContent.replace(LEAD, '').trim() === '') continue; return null; }
      return (n.nodeType === 1 && /^(B|STRONG)$/.test(n.tagName)) ? n : null;
    }
    return null;
  }
  function recOf(host){
    for (var s = host.nextElementSibling; s; s = s.nextElementSibling) {
      if (s.querySelector && s.querySelector('.ex-decision')) return '';
      if (s.classList && s.classList.contains('rec')) {
        var b = opening(s), t = b ? norm(b.textContent).replace(LEAD, '') : '';
        if (!t) {
          t = norm(s.textContent).replace(LEAD, '');
          var m = t.match(/^[\s\S]*?[.!?](?=\s|$)/);
          if (m) t = m[0];
        }
        return t.replace(/[.!?\s]+$/, '').slice(0, 200);
      }
    }
    return '';
  }
  // ⟳ 2026-11-24 (owner): a mark that DECLARES its choices gets one button per choice, the recommended one
  // marked ★, and no Yes / No — `render_decisions` validated the list and wrote it on the tag.
  function offerChoices(tag, box, opts){
    var rec = tag.getAttribute('data-ex-rec') || '';
    opts.forEach(function(o){
      box.appendChild(button((o === rec ? '★ ' : '') + o, function(){ send(tag, box, o); }));
    });
  }
  function offer(tag, box){
    box.innerHTML = '';
    var declared = tag.getAttribute('data-ex-options');
    if (declared) offerChoices(tag, box, declared.split('|'));
    else {
      var rec = recOf(box.exHost);
      if (rec) box.appendChild(button('★ Recommended: ' + (rec.length > 40 ? rec.slice(0, 40) + '…' : rec),
        function(){ send(tag, box, 'recommended (' + rec + ')'); }));
      box.appendChild(button('✔ Yes', function(){ send(tag, box, 'yes'); }));
      box.appendChild(button('✖ No', function(){ send(tag, box, 'no'); }));
    }
    box.appendChild(button('✎ Other…', function(){
      box.innerHTML = '';
      var inp = document.createElement('input'); inp.type = 'text';
      inp.placeholder = 'your answer, then Enter';
      inp.addEventListener('keydown', function(e){
        // ⟳ r1 (Claude F6): the Enter that commits an IME composition is not a send.
        if (e.key === 'Enter' && !e.isComposing && e.keyCode !== 229 && inp.value.trim())
          send(tag, box, inp.value.trim());
      });
      box.appendChild(inp);
      box.appendChild(button('Send', function(){ if (inp.value.trim()) send(tag, box, inp.value.trim()); }));
      box.appendChild(button('Cancel', function(){ offer(tag, box); }));
      inp.focus();
    }));
  }
  // ⟳ r3 (Claude F2): a decision that is done at load has its key forgotten — the session recorded it, so
  // the browser's "sent" is spent, and a later re-opening starts clean. ⟳ r4 (Codex Minor): the script is
  // emitted on an ALL-DONE page too, so this runs there. Every key is computed here, before any box exists.
  // ⟳ r5 (Claude F1, BLOCKER): THE PAGE IS THE AUTHORITY ON ITS OWN KEYS. The compose-time twin refusal
  // re-derives this script's question from the source and can disagree with the DOM (an omitted `</li>`,
  // `</td>`, `</dd>`, an entity, ...), so it is only the early warning. Here every key is counted first; a key
  // on two or more tags gets NO buttons and never reads its stored state (a done tag still forgets its key,
  // as r3 has it: the session recorded it), and each such card, open or done, shows why.
  var all = document.querySelectorAll('.ex-decision'), byKey = {};
  Array.prototype.forEach.call(all, function(tag){
    var k = key(tag); (byKey.hasOwnProperty(k) ? byKey[k] : (byKey[k] = [])).push(tag);
  });
  function twinsOf(tag){ var g = byKey[key(tag)]; return g.length > 1 ? g : null; }
  function twinMsg(g){
    var ns = g.map(function(t){ var m = /^ex-decision-(\d+)$/.exec(t.id || ''); return m ? m[1] : '?'; });
    return '⚠ decisions ' + ns.slice(0, -1).join(', ') + ' and ' + ns[ns.length - 1]
      + ' are identical (the same label and question), so this card has no buttons'
      + ' — give one a distinct data-decision-label';
  }
  Array.prototype.forEach.call(all, function(tag){
    if (done(tag)) forget(tag);
  });
  Array.prototype.forEach.call(all, function(tag){
    var twins = twinsOf(tag);
    if (done(tag) && !twins) return;
    var host = tag.parentNode;
    var box = document.createElement('span'); box.className = 'ex-pick';
    // ⟳ r1 (Claude F5): on a heading the box goes AFTER it, so the tray's heading text never reads the buttons.
    box.exHost = host;
    if (/^H[1-6]$/.test(host.tagName || '')) host.parentNode.insertBefore(box, host.nextSibling);
    else host.insertBefore(box, tag.nextSibling);
    if (twins) { fail(box, twinMsg(twins)); return; }
    var prior = load(tag);
    if (prior) sent(tag, box, prior); else offer(tag, box);
  });
})();
"""


_DETAILS_REFUSAL = ("it is in a <details> outside its <summary>, which is collapsed until the reader "
                    "opens it — move the mark outside the <details>, or onto its <summary>")


def _foreign_refusal(tag: str) -> str:
    return (f"it is on or inside a <{tag}>, foreign content whose visibility this check does not "
            f"model — move the mark outside the <{tag}>")


# comp-suite Task 9: THE SEND GATE ON A WALKTHROUGH PAGE. `compose` replaces the marker in `send` with WALK_GATE_JS
# when the fragment's type is walkthrough, and with "" otherwise, so every other page ships today's bytes. The verdict
# is the global the served page's RELOAD_JS sets from `/_approval` (explainer-serve): `open` and `unread` let a card
# send (an unread state is a WARNING, not a closure); anything else — `approved`, `obsolete` — closes the cards, and
# while no verdict has arrived the click is refused with a retry message rather than sent blind.
# ⟳ 2026-12-09 S3 r1 (Codex X-H2, X-H3; Claude CL-L4): the load's verdict is only the FIRST check. A click it lets
# through RE-READS `/_approval` before the POST, and posts only when that answer is `open` or `unread`; a failed
# re-read (no answer, an HTTP error) closes the click — so neither a failed fetch nor an approval made while the page
# is open can let an answer through. ⚠ BOUND: an approval written in the instant between the re-read's answer and
# the POST is not seen; and a server-read `unread` (the document's Status not readable) still sends, by design.
# ⟳ 2026-12-09 S3 r1 (Claude CL-L5): no verdict WALK_VERDICT_WAIT_MS after load means the server never sent one —
# the likely cause is a server started before this gate existed — so the card says to restart it (still closed).
# ⟳ 2026-12-09 S3 r2 (Claude CL2-L4): the re-read carries the page's own `?source=local`, so an asked-local page is
# judged by the working tree's document — the one its body shows.
# ⚠ BOUND: a page opened from a file (`LIVE` false) has no server and no gate; it copies to the clipboard as before.
WALK_GATE_MARKER = "/*EX-WALK-GATE*/"
WALK_VERDICT_WAIT_MS = 15000
WALK_GATE_JS = ("if (LIVE && !box.exGated) {"
                " var ap = globalThis.exApproval;"
                " if (ap !== 'open' && ap !== 'unread') {"
                " fail(box, ap !== undefined ? 'closed — the document is ' + ap"
                f" : (typeof performance === 'object' && performance.now() > {WALK_VERDICT_WAIT_MS})"
                f" ? '⚠ no approval verdict {WALK_VERDICT_WAIT_MS // 1000} s after the page loaded — the page server"
                " is probably older than this page: restart explainer-serve.py, then reload (nothing was sent)'"
                " : '⚠ checking whether the document is approved — try again in a moment'); return; }"
                " busy(box, true);"
                " fetch('/_approval?p=' + encodeURIComponent(location.pathname)"
                " + (/(?:^|[?&])source=local(?:&|$)/.test(String(location.search || '')) ? '&source=local' : ''),"
                " { cache: 'no-store' })"
                ".then(function (r) { if (!r.ok) throw new Error('HTTP ' + r.status); return r.text(); })"
                ".then(function (v) { var k = String(v).trim().split(' ')[0]; globalThis.exApproval = k;"
                " busy(box, false);"
                " if (k !== 'open' && k !== 'unread') { fail(box, 'closed — the document is ' + k); return; }"
                " box.exGated = true; try { send(tag, box, answer); } finally { box.exGated = false; } },"
                " function (e) { busy(box, false); fail(box, '⚠ could not re-read whether the document is approved ('"
                " + e.message + ') — nothing was sent; try again'); });"
                " return; }")


# ⟳ r5 (Claude F1): what JS `\s` matches, exactly — the set `norm` in DECISION_JS folds and trims. Python's
# `str.split()` differs (it folds U+001C–U+001F and U+0085, and not U+FEFF), so a twin could pass the refusal.
_JS_WS = re.compile("[\t\n\v\f\r \u00a0\u1680\u2000-\u200a\u2028\u2029\u202f\u205f\u3000\ufeff]+")


def _js_norm(text: str) -> str:
    """`norm(t)` in DECISION_JS: every JS-whitespace run is one space, trimmed. PURE."""
    return _JS_WS.sub(" ", text).strip(" ")


# ⟳ r5 (Claude F1): an element `textOf` leaves out of the question, by class (classList splits on ASCII
# whitespace) — and a <template>, whose content is not in the DOM's childNodes.
_QUESTION_SKIP_CLASSES = frozenset({"askbtn", "ex-pick"})
_QUESTION_SKIP_TAGS = frozenset({
    "button",    # `textOf` drops a BUTTON at any depth
    "template",  # a <template>'s content is not in its childNodes
})


# A character reference as HTML reads one (numeric, hex or named, `;` optional) — checked for an encoded `|`.
_CHARREF = re.compile(r"&(?:#[0-9]+|#[xX][0-9a-fA-F]+|[A-Za-z][A-Za-z0-9]*);?")


class _DecisionScan(HTMLParser):
    """Every start tag carrying `data-decision`, in document order, with its position. PURE.

    ⟳ r1: THE SAME PARSE ON EVERY INTERPRETER. Python 3.14's parser treats `textarea`/`title` (and
    `xmp`, `iframe`, `noembed`, `noframes`) as raw text; 3.12's — the CI pin — treats only `script`
    and `style` so, and reported the markup INSIDE a textarea as tags, so one fragment had a
    different N per interpreter. The list below is the browser's raw-text set, and naming it here
    makes 3.12 parse like 3.14 (3.14 checks this attribute first, so it is honoured there too).
    Text inside raw text is TEXT, like a script string: never a decision. `<plaintext>` swallows
    the rest of the document in a browser (and on 3.14), so nothing after one is a decision either.

    Each found entry is (pos, start-tag text, answer, label, refusal-or-None). An ancestor stack is
    kept from start/end tags, and a `<p>` is closed where HTML closes it implicitly (`_close_p`). Any
    OTHER element closed implicitly stays on the stack, which errs toward refusal.

    ⚠ THE BOUND, CORRECTED r3 (Claude F2) — r2 said a stale stack "can only cause a refusal, never a
    silent count", and that is FALSE. An EXPLICIT end tag pops the nearest same-named entry with no
    scope check and no re-opening of active formatting elements, so MISNESTED hidden markup is
    counted and not seen: `<p>a<b hidden>c</p><div data-decision>` (the browser re-opens the hidden
    `b`), `<div><b hidden>x</div><p data-decision>`, `<p hidden>x<object></p><div data-decision>`
    (the browser ignores that `</p>`), and an end tag crossing a table cell. Every such shape is
    hostile misnesting; no real fragment has one. Not fixed here by teaching the scanner more of
    the parser — that is the thrashing filed for a Phase 6 review (docs/backlog.md).
    """

    CDATA_CONTENT_ELEMENTS = ("script", "style", "xmp", "iframe", "noembed", "noframes",
                              "textarea", "title")

    def __init__(self) -> None:
        super().__init__(convert_charrefs=False)
        self.found: list[tuple[tuple[int, int], str, str, str, str | None]] = []
        self.ids: set[str] = set()
        # ⟳ r4: the TEXT of each marked element, in `found` order — the question its card's key hashes.
        self.texts: list[list[str]] = []
        # The raw `data-decision-options` / `data-decision-rec` of each marked element (None = absent, "" = a
        # bare attribute), and whether its start tag encodes `|` as a character reference, in `found` order —
        # validated by `_choices`.
        self.choices: list[tuple[str | None, str | None, bool]] = []
        # Whether a `.rec` element follows each marked element as a SIBLING before the next decision (r1 F3), and
        # the decision being watched for one: (its index, its parent's stack entry or None at the top level).
        self.rec_lines: list[bool] = []
        self._watch: tuple[int, list | None] | None = None
        # [tag, hides, collapsed (a non-summary child of a <details>), a <summary> already seen,
        #  the `texts` index of a marked element or None, its text is left out of a question (r5)]
        self._stack: list[list] = []
        self._plaintext = False

    def handle_starttag(self, tag: str, attrs: list) -> None:
        if self._plaintext:
            return
        if tag in _P_CLOSERS:
            self._close_p()
        names = {k for k, _ in attrs if k}
        for key, value in attrs:
            if key in ("id", "name") and value:
                self.ids.add(value)
        hides = bool(names & _DECISION_HIDING_ATTRS)
        text = self.get_starttag_text() or ""
        collapsed = False
        if self._stack and self._stack[-1][0] == "details":
            if tag == "summary" and not self._stack[-1][3]:
                self._stack[-1][3] = True
            else:
                collapsed = True
        if DECISION_ATTR in names:
            value = next((v for k, v in attrs if k == DECISION_ATTR), None)
            label = next((v for k, v in attrs if k == DECISION_LABEL_ATTR), None)
            refusal = None
            if tag in _DECISION_REFUSE_ON:
                refusal = f"it is ON a <{tag}>, where a tag is not shown at the spot"
            elif hides:
                refusal = f"its <{tag}> carries {'/'.join(sorted(names & _DECISION_HIDING_ATTRS))}"
            elif tag == "details" or collapsed:
                refusal = _DETAILS_REFUSAL
            elif tag in _DECISION_REFUSE_FOREIGN:
                refusal = _foreign_refusal(tag)
            else:
                for anc, anc_hides, anc_collapsed, *_ in self._stack:
                    if anc in _DECISION_REFUSE_FOREIGN:
                        refusal = _foreign_refusal(anc)
                        break
                    if anc in _DECISION_REFUSE_INSIDE:
                        refusal = f"it is inside a <{anc}>, which is not rendered"
                        break
                    if anc_hides:
                        refusal = f"it is inside a <{anc}> that is hidden or inert"
                        break
                    if anc_collapsed:
                        refusal = _DETAILS_REFUSAL
                        break
            self.found.append((self.getpos(), text, (value or "").strip(),
                               (label or "").strip(), refusal))
            self.texts.append([])
            self.choices.append((next(("" if v is None else v for k, v in attrs if k == DECISION_OPTIONS_ATTR), None),
                                 next(("" if v is None else v for k, v in attrs if k == DECISION_REC_ATTR), None),
                                 any("|" in html_unescape(m.group()) for m in _CHARREF.finditer(text))))
            self.rec_lines.append(False)
            self._watch = (len(self.texts) - 1, self._stack[-1] if self._stack else None)
        elif (self._watch is not None and (self._stack[-1] if self._stack else None) is self._watch[1]
              and "rec" in re.split(r"[\t\n\f\r ]+", next((v for k, v in attrs if k == "class"), None) or "")):
            self.rec_lines[self._watch[0]] = True
        mark = len(self.texts) - 1 if DECISION_ATTR in names else None
        if tag == "plaintext":
            self._plaintext = True
        elif tag not in _DECISION_VOID:
            classes = set(re.split(r"[\t\n\f\r ]+", next((v for k, v in attrs if k == "class"), None) or ""))
            skip = tag in _QUESTION_SKIP_TAGS or bool(classes & _QUESTION_SKIP_CLASSES)
            self._stack.append([tag, hides, collapsed, False, mark, skip])

    def _text(self, data: str) -> None:
        """Text reaches every open marked element with no left-out element between it and the text —
        what the card's script reads as the question (`textOf` drops a BUTTON, an `.askbtn` or `.ex-pick`
        at any depth; a <template>'s content is not a child, r5)."""
        for entry in reversed(self._stack):
            if entry[5]:
                return
            if entry[4] is not None:
                self.texts[entry[4]].append(data)

    def handle_data(self, data: str) -> None:
        self._text(data)

    def handle_entityref(self, name: str) -> None:
        self._text(html_unescape(f"&{name};"))

    def handle_charref(self, name: str) -> None:
        self._text(html_unescape(f"&#{name};"))

    def _close_p(self) -> None:
        """Close an open `<p>` the way HTML does when a `_P_CLOSERS` tag starts."""
        for i in range(len(self._stack) - 1, -1, -1):
            if self._stack[i][0] == "p":
                if any(e[0] in _FORMATTING and e[1] for e in self._stack[i + 1:]):
                    return
                self._stack = self._stack[:i]
                return
            if self._stack[i][0] in _P_SCOPE:
                return

    def handle_startendtag(self, tag: str, attrs: list) -> None:
        # A browser ignores the slash on a non-void element: `<div hidden/>` OPENS a hidden div.
        self.handle_starttag(tag, attrs)

    def handle_endtag(self, tag: str) -> None:
        for i in range(len(self._stack) - 1, -1, -1):
            if self._stack[i][0] == tag:
                del self._stack[i:]
                return


def _decision_offset(markup: str, starts: list[int], pos: tuple[int, int], text: str,
                     what: str) -> int:
    """The offset of a start tag the parser reported at `pos`, or CANNOT RUN. PURE."""
    at = starts[pos[0] - 1] + pos[1]
    if not text or markup[at:at + len(text)] != text:
        raise SystemExit(f"brief-compose: CANNOT RUN — {what} was not found where the parser "
                         "reported it; no tag was placed. Treat as NOT RENDERED.")
    return at


def _choices(n: int, total: int, text: str, line: int, options: str | None,
             rec: str | None, encoded_pipe: bool = False) -> tuple[list[str], str]:
    """A decision's declared choices, whitespace folded as the card's script reads them. PURE.

    ([], "") when none are declared. CANNOT RUN (SystemExit) for an encoded `|` in the tag (a choice cannot
    contain `|`), fewer than two, an empty or duplicate entry, a rec that is not one of them, or a rec with
    no options. A bare attribute arrives as "" and is refused like an empty one.
    """
    where = f"decision {n} of {total} ({text} at line {line})"
    tail = " No page was written; treat as NOT RENDERED."
    if options is not None and encoded_pipe:
        raise SystemExit(f"brief-compose: CANNOT RUN — {where} encodes `|` as a character reference "
                         f"(`&#124;`, `&vert;`, ...) in its start tag; a choice cannot contain `|`, which "
                         f"separates the {DECISION_OPTIONS_ATTR} — reword the choice.{tail}")
    if options is None:
        if rec is not None:
            raise SystemExit(f"brief-compose: CANNOT RUN — {where} has {DECISION_REC_ATTR} but no "
                             f"{DECISION_OPTIONS_ATTR}; there is nothing for it to recommend.{tail}")
        return [], ""
    opts = [_js_norm(o) for o in options.split("|")]
    if len(opts) < 2 or "" in opts:
        raise SystemExit(f"brief-compose: CANNOT RUN — {where} declares {DECISION_OPTIONS_ATTR}="
                         f"{options!r}: it needs at least two non-empty `|`-separated choices.{tail}")
    dups = sorted({o for o in opts if opts.count(o) > 1})
    if dups:
        raise SystemExit(f"brief-compose: CANNOT RUN — {where} lists the choice {dups[0]!r} more than "
                         f"once in {DECISION_OPTIONS_ATTR}; a click could not say which was meant.{tail}")
    want = _js_norm(rec) if rec is not None else ""
    if rec is not None and want not in opts:
        raise SystemExit(f"brief-compose: CANNOT RUN — {where} recommends {rec!r}, which is not one of "
                         f"its {DECISION_OPTIONS_ATTR} {opts!r}.{tail}")
    return opts, want


def decision_warnings(markup: str) -> list[str]:
    """Compose-time warnings about the decisions in `markup` — nothing is refused. PURE.

    ⟳ r1 (Claude F3): a decision that declares options and no `data-decision-rec`, with a `.rec` sibling after
    it, shows no ★ — the card ignores the `.rec` line, so the page's prose and its card can disagree.
    """
    scan = _DecisionScan()
    scan.feed(markup)
    scan.close()
    total = len(scan.found)
    return [f"brief-compose: WARNING — decision {n} of {total} ({text} at line {line}) declares "
            f"{DECISION_OPTIONS_ATTR}, so its card ignores the `.rec` line after it and shows no ★; name the "
            f"recommended choice with {DECISION_REC_ATTR}."
            for n, ((line, _c), text, *_r) in enumerate(scan.found, 1)
            if scan.choices[n - 1][0] is not None and scan.choices[n - 1][1] is None and scan.rec_lines[n - 1]]


def render_decisions(markup: str) -> tuple[str, int, int]:
    """Tag each `data-decision` element and put the counter under the title. PURE.

    Returns (markup, total, remaining). With no decision the markup comes back UNCHANGED.
    CANNOT RUN (SystemExit) when a decision would not be visible at its spot, or an id collides.
    """
    scan = _DecisionScan()
    scan.feed(markup)
    scan.close()
    total = len(scan.found)
    if not total:
        return markup, 0, 0
    for n, ((line, _col), text, _a, _l, refusal) in enumerate(scan.found, 1):
        if refusal:
            raise SystemExit(f"brief-compose: CANNOT RUN — decision {n} of {total} ({text} at "
                             f"line {line}) would be counted but not seen: {refusal}. Move the "
                             "mark to a visible element. No page was written; treat as NOT RENDERED.")
    taken = sorted(scan.ids & {DECISION_ID.format(n=n) for n in range(1, total + 1)})
    if taken:
        raise SystemExit(f"brief-compose: CANNOT RUN — the fragment already uses id/name "
                         f"{', '.join(taken)}, which a decision tag needs; the counter's link would "
                         "go to the fragment's element. Rename it. Treat as NOT RENDERED.")
    # ⟳ r4 (Codex BLOCKER; r2 C1, r3 F1 and r4 were all about twins): TWO IDENTICAL DECISIONS ARE REFUSED.
    # A card's sent state is keyed by its label (less the ordinal) and its full question — and so is the
    # session's reading of questions.md, which cannot tell which of two identical sections an answer is
    # for. Telling twins apart by occurrence order was patched three times and broke a fourth way (remove
    # one, and the other inherits its "sent"), so a twin is an AUTHORING ERROR, not a case to support.
    seen: dict[tuple[str, str], int] = {}
    for n, ((line, _col), text, _a, label, _r) in enumerate(scan.found, 1):
        base = (_js_norm(label), _js_norm("".join(scan.texts[n - 1])))
        if base in seen:
            m = seen[base]
            (mline, _), mtext = scan.found[m - 1][0], scan.found[m - 1][1]
            raise SystemExit(f"brief-compose: CANNOT RUN — decisions {m} and {n} of {total} ({mtext} at "
                             f"line {mline}, {text} at line {line}) are IDENTICAL — the same label and "
                             "the same question — so neither the page's sent state nor the session "
                             "reading questions.md can tell their answers apart. Give one a distinct "
                             f"{DECISION_LABEL_ATTR}. No page was written; treat as NOT RENDERED.")
        seen[base] = n
    choices = [_choices(n, total, text, line, *scan.choices[n - 1])
               for n, ((line, _col), text, _a, _l, _r) in enumerate(scan.found, 1)]
    # `getpos()` counts lines by "\n" only, so the offsets are rebuilt the same way —
    # `splitlines` would also split on characters the parser does not.
    starts = [0] + [i + 1 for i, ch in enumerate(markup) if ch == "\n"]
    edits: dict[int, str] = {}
    for n, (pos, text, answer, label, _r) in enumerate(scan.found, 1):
        at = _decision_offset(markup, starts, pos, text, f"decision {n} of {total}")
        name = f"{html_escape(label)} — DECISION {n} of {total}" if label else f"DECISION {n} of {total}"
        if answer:
            tag = (f'<span class="ex-decision ex-decision-done" id="{DECISION_ID.format(n=n)}">'
                   f"🟩 ✍ {name} — ANSWERED: {html_escape(answer)}</span>")
        else:
            opts, rec = choices[n - 1]
            extra = (f' data-ex-options="{html_escape("|".join(opts))}"' if opts else "") + (
                f' data-ex-rec="{html_escape(rec)}"' if rec else "")
            tag = (f'<span class="ex-decision ex-decision-open" id="{DECISION_ID.format(n=n)}"{extra}>'
                   f"🟨 ✍ {name}</span>")
        edits[at + len(text)] = tag
    for at in sorted(edits, reverse=True):
        markup = markup[:at] + edits[at] + markup[at:]
    open_ns = [(n, label) for n, (_, _, answer, label, _) in enumerate(scan.found, 1)
               if not answer]
    remaining = len(open_ns)
    if open_ns:
        first, first_label = open_ns[0]
        shown = f"{html_escape(first_label)} — DECISION {first}" if first_label else f"DECISION {first}"
        nxt = f' · next: <a href="#{DECISION_ID.format(n=first)}">{shown}</a>'
        counter = (f'<div class="ex-decision-count" role="status">✍ <b>{total}</b> decisions on '
                   f"this page · <b>{remaining}</b> remaining · <b>{total - remaining}</b> "
                   f"answered{nxt}</div>")
    else:
        counter = (f'<div class="ex-decision-count all-done" role="status">✍ <b>{total}</b> '
                   f"decisions on this page · <b>0</b> remaining · all answered</div>")
    return page_chrome.place_bar(markup, counter), total, remaining


COLUMN_CLASS = "ex-column"
COLUMN_CSS = f".{COLUMN_CLASS}{{max-width:860px;margin:0 auto;padding:40px 22px 120px}}\n"
_COLUMN_SELECTOR = re.compile(r"([a-z][\w-]*|\*)?((?:[.#][\w-]+)*)", re.I)
_COLUMN_WIDTH = re.compile(r"\d(?:px|ch|r?em|ex|pt|cm|in)\b|var\(")
_WINDOW_CALC = re.compile(r"^\s*calc\([^()]*(?:%|v(?:w|i))")
SMALL_SCREEN_PX = 900   # a rule for windows no wider than this says nothing about the text at a desktop's width
_VOID_TAGS = frozenset("area base br col embed hr img input link meta source track wbr".split())


def _column_parts(body: str) -> dict[str, tuple[bool, bool]]:
    """{property: (marked `!important`, helps a column)} for the two widths and the two side margins these
    declarations set. A width helps when it is a length, not a share of the window; a margin when it is `auto`. PURE."""
    parts: dict[str, tuple[bool, bool]] = {}

    def put(name: str, important: bool, helps: bool) -> None:
        if important or not parts.get(name, (False,))[0]:
            parts[name] = (important, helps)

    for name, raw in _declarations(body)[0]:
        name, value = name.lower(), raw.lower().replace("!important", " ")
        important, sides = "!important" in raw.lower(), value.split() or [""]
        if name in ("max-width", "width"):
            put(name, important, bool(_COLUMN_WIDTH.search(value)) and not _WINDOW_CALC.search(value))
        elif name == "margin":
            right = (sides[1:2] or sides[:1])[0]
            put("margin-right", important, right == "auto")
            put("margin-left", important, (sides[3:4] or [right])[0] == "auto")
        elif name == "margin-inline":
            put("margin-left", important, sides[0] == "auto")
            put("margin-right", important, sides[-1] == "auto")
        elif name in ("margin-left", "margin-right"):
            put(name, important, sides == ["auto"])
    return parts


def _selector_steps(text: str) -> tuple[list[tuple[bool, str, frozenset[str]]], bool]:
    """(the selector's elements, outermost first, as (a direct child, tag, classes and ids); was all of it read). No
    elements when it names a pseudo-element or cannot be read. PURE."""
    if re.search(r"::|:(?:before|after)\b", text):
        return [], False
    bare = re.sub(r"\[[^\]]*\]|:[\w-]+(?:\([^()]*\))?", "", text)
    steps = []
    for joint, part in re.findall(r"([\s>+~]*)([^\s>+~]+)", bare):
        m = _COLUMN_SELECTOR.fullmatch(part)
        if not m:
            return [], False
        steps.append((">" in joint, (m.group(1) or "*").lower(), frozenset(re.findall(r"[.#][\w-]+", m.group(2)))))
    return steps, bare == text and not re.search(r"[+~]", bare)


def _selects(steps: list[tuple[bool, str, frozenset[str]]], path: list[tuple[str, set[str]]]) -> bool:
    """Do these steps end at the last element of `path`, which lists it after its ancestors? PURE."""
    if not steps or not path:
        return not steps
    direct, want, needs = steps[-1]
    if want not in ("*", path[-1][0]) or not needs <= path[-1][1]:
        return False
    return any(_selects(steps[:-1], path[:n]) for n in range(len(path) - 1, max(len(path) - 2, 0) if direct else -1, -1))


def _small_or_print(ctx: tuple[str, ...]) -> bool:
    """Is a rule in these @-contexts for paper or a small screen only? PURE."""
    small = [float(n) * (1 if unit == "px" else 16) <= SMALL_SCREEN_PX
             for at in ctx for n, unit in re.findall(r"\(max-width:([\d.]+)(px|r?em)\)", at)]
    return any(small) or any("print" in at for at in ctx)


class _ColumnScan(HTMLParser):
    """How much of a fragment's text is inside an element its own rules make a column."""

    def __init__(self, rules: list) -> None:
        super().__init__(convert_charrefs=True)
        self.rules = rules
        self.total = self.inside = 0
        # The page's own two elements, then the container the composer may put round the fragment.
        self.path: list[tuple[str, set[str]]] = [("html", set())]
        page = self._is_column("")
        self.path.append(("body", set()))
        page = page or self._is_column("")
        self.path.append(("div", set()))
        self.open: list[tuple[bool, bool]] = [(page, False)] * 3

    def _is_column(self, style: str) -> bool:
        """What the browser would use for the last element of the path: the winning rule for each property."""
        won: dict[str, tuple[tuple, bool]] = {}
        found = [(rank, parts) for rank, steps, parts in self.rules if _selects(steps, self.path)]
        for rank, parts in found + [((1,), _column_parts(style))]:
            for name, (important, helps) in parts.items():
                if name not in won or (important, rank) > won[name][0]:
                    won[name] = ((important, rank), helps)
        on = {name for name, (_, helps) in won.items() if helps}
        return bool(on & {"max-width", "width"}) and {"margin-left", "margin-right"} <= on

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag in _VOID_TAGS:
            return
        got = {k: v or "" for k, v in attrs}
        self.path.append((tag, {"." + c for c in got.get("class", "").split()} | {"#" + got.get("id", "")}))
        inside, hidden = self.open[-1]
        self.open.append((inside or self._is_column(got.get("style", "")),
                          hidden or tag in ("script", "style", "title", "template")))

    def handle_endtag(self, tag: str) -> None:
        for i in range(len(self.path) - 1, 2, -1):
            if self.path[i][0] == tag:
                del self.path[i:], self.open[i:]
                return

    def handle_data(self, data: str) -> None:
        inside, hidden = self.open[-1]
        size = 0 if hidden else len("".join(data.split()))
        self.total += size
        self.inside += size if inside else 0


def has_column(content: str) -> bool:
    """Does the fragment put its text in a column of its own: at least half of it, by length? PURE.

    A column is an element that ends up, on a wide screen, with a width in a fixed unit and `auto` side margins, once its
    rules and its `style` are weighed as the browser weighs them (`!important`, then ids, classes, tags, then order).
    ⚠ WHAT IT CANNOT TELL, IT COUNTS AGAINST A COLUMN. A rule in an @-context, or with a pseudo-class, an attribute, `+`
    or `~`, may apply or not: it can take a column away and never give one. The page then gets the composer's column
    round its own: the text is a little narrower, never at the window's edge.
    ⚠ BOUND: a selector list inside `:is()`/`:not()`, a pseudo-element and a nested rule are not read.
    """
    rules = []
    for ctx, squeezed, where, body in _rules(css_of(content)):
        parts = _column_parts(body)
        if not parts or _small_or_print(ctx):
            continue
        selector = next(where[i:] for i in range(len(where)) if "".join(where[i:].split()) == squeezed)
        for one in selector.split(","):
            steps, whole = _selector_steps(one.strip())
            sure = whole and not ctx
            takes = {name: got for name, got in parts.items() if sure or not got[1]}
            if steps and takes:
                rank = (0, one.count("#"), len(re.findall(r"[.\[:]", one)), sum(t != "*" for _, t, _n in steps), len(rules))
                rules.append((rank, steps, takes))
    scan = _ColumnScan(rules)
    scan.feed(content)
    scan.close()
    return scan.inside * 2 >= scan.total


def compose(content: str, title: str, css: str, markup: str, script: str,
            generated_at: str = "") -> str:
    """Content fragment + extracted tray -> one self-contained document."""
    if "</style>" not in content:
        raise SystemExit("brief-compose: --content must contain a <style>…</style> block")
    head, body = content.split("</style>", 1)
    head = re.sub(r"<title>.*?</title>", "", head, flags=re.S)
    assert_shimmed(css, head)
    # A control is LIVE if the fragment brings its own wired one, or if the composer is about to
    # add one — which it does exactly when the palettes it needs are present. Both routes reach
    # the same reader, so both are checked; the 2026-09-08 page came through the FIRST.
    # ⛔ `content`, NOT `head` — a Blocking in the r1 review. `head` is only the text before the
    # FIRST `</style>`; a second `<style>` block and every `style="…"` attribute survive in `body`,
    # reach the browser, and were invisible to this guard.
    #
    # ⛔ THE `has_control` ARM WAS REMOVED, NOT TESTED (r1 F5, mutation M6, which survived a suite
    # of 61). It could not change an outcome: a fragment carrying its own control AND both palettes
    # already satisfies the arm below, and one carrying a control WITHOUT both palettes is refused
    # by `assert_wired` either way — the arm only changed which message arrived first, which is
    # F12. Writing a case to pin a distinction that cannot be observed would have been a case that
    # asserts nothing; deleting the arm is the honest resolution.
    #
    # ⚠ `declares_light` is the gate, not a substring: `missing_palettes` is a substring test, so a
    # page whose PROSE discusses `:root[data-theme="light"]` satisfied it (r1 F7).
    # ⚠ A DECLARED LIGHT PALETTE IS REQUIRED (r1 finding F7). `missing_palettes` is a SUBSTRING
    # test, so a page whose PROSE discusses `:root[data-theme="light"]` — an explainer about this
    # very defect — satisfied it and got refused with a message asserting it had a working toggle.
    # `page_chrome.has_control` is deliberately keyed on the button id rather than the word "theme"
    # for exactly this reason; the second arm reintroduced the problem the first arm avoids.
    # Keying on a REAL parsed light palette also states the rule's intent exactly: this is about
    # pages that declare a light palette AND can be toggled.
    # ⛔ THE `has_control` ARM IS BACK, and r1's argument for deleting it was WRONG. r2 produced
    # the counterexample I claimed could not exist: `:root[data-theme="light"]{}` — an EMPTY light
    # block. `missing_palettes` is satisfied (both selectors are present), `assert_wired` is
    # satisfied (both blocks exist), and `declares_light` is FALSE because the block declares
    # nothing. The page shipped with a real button and no light values at all.
    # ⚠ Asked of the MARKUP, not the document: `has_control` is a substring test for the button id,
    # so a page discussing the chrome would otherwise claim to carry one (r1 F7's shape).
    page_css = css_of(content)
    # ⛔ THE GATE ASKS WHETHER THE BLOCKS EXIST IN CSS — not whether they PARSE, and not whether
    # they are non-empty. Three shapes broke the earlier `declares_light` version, all found by
    # fuzzing the hand-written scanner:
    #   * an EMPTY `:root[data-theme="light"]{}` declares nothing (r2 R2-1, Blocking);
    #   * an unterminated string or a trailing backslash makes the scanner return NOTHING for the
    #     whole stylesheet, so a real palette reads as absent.
    # In each case `declares_light` was False, the guard SKIPPED — and the composer then added a
    # live control anyway, because its own `missing_palettes` test is a substring and was satisfied.
    # That is a fail-OPEN reached by one stray quote. Asking for the selector text in the CSS (not
    # in the document, which is r1 F7 — prose) survives all three.
    scoped = strip_css_comments(page_css)
    composer_adds_control = ('[data-theme="light"]' in scoped
                             and '[data-theme="dark"]' in scoped)
    live_control = page_chrome.has_control(markup_of(content)) or composer_adds_control
    # ⚠ SHIM IS PART OF THE READ CORPUS (r1 finding F3). It is appended to EVERY composed page and
    # reads tokens with no fallback of its own — `--bg` among them — so those are read by every
    # page whether or not the fragment names them. Omitting it made `--bg` required only when the
    # fragment happened to mention it.
    # ⛔ THE SCHEME CSS IS PART OF THE READ CORPUS TOO, and it was not until 2026-10-06.
    # `chrome_for` returns `chrome_css() + text_style_css()` and the whole thing is written
    # into the page's <style>, but BOTH guards were handed `chrome_css()` alone — so the
    # three-role scheme's `var(--accent)` / `var(--em)` reached every composed page while
    # nothing verified they resolve. That is the same class as F3 above (SHIM omitted from
    # the corpus), one layer newer: a block appended to every page must be read as such, or
    # its dependencies are checked on no page at all.
    # ⚠ HOW IT WAS FOUND, because it matters: NOT by review. An end-to-end compose of a
    # realistic fragment passed every assertion, and the finding came from asking which
    # STRING each guard actually receives. The guards were green about a corpus that did
    # not contain the subject.
    scheme_css = page_chrome.text_style_css()
    # BACKLOG #603: the decision tags and their counter, derived from `data-decision` in the
    # fragment. Their stylesheet joins the read corpus below like every other block this
    # function appends — a block written into the page is checked as part of the page.
    body, decisions, _remaining = render_decisions(body)
    decision_css = DECISION_CSS if decisions else ""
    assert_theme_complete(page_css, live_control,
                          css + "\n" + page_chrome.chrome_css() + "\n"
                          + scheme_css + "\n" + SHIM + "\n" + decision_css)
    chrome_css, chrome_bar, chrome_js = chrome_for(content, generated_at)
    # ⭐ BACKLOG #376 — THE SWITCHER BY DEFAULT. Its CSS styles only `.ex-body …`, which was
    # hand-authored on 5 of 89 tracked pages, so a fragment that forgot it shipped with Theme
    # alone. The composer now supplies the scope itself — asked of the BAR it is about to place,
    # not re-derived, so "the composer adds a switcher" has one answer — and only when the
    # fragment opted in to nothing, so a hand-placed scope is never nested inside a second one.
    # BACKLOG #1069: the same container carries the text column when the fragment sets none; without one the text ran
    # edge to edge and a diagram was drawn at the window's width. The two are asked separately: a fragment with its
    # own scope, or with no palettes, needs a column as much as any other.
    column_css = "" if has_column(content) else COLUMN_CSS
    scope = [COLUMN_CLASS] if column_css else []
    if page_chrome.has_text_control(chrome_bar) and not page_chrome.has_text_consumer(content):
        scope.append(page_chrome.TEXT_SCOPE_CLASS)
    if scope:
        body = f'\n<div class="{" ".join(scope)}">{body}</div>\n'
    # ⟳ 2026-10-18 — THE BAR GOES UNDER THE TITLE, NOT AT THE END. Appending it here is
    # how backlog #300 happened: on this path the bar became the last child of <body>, so
    # on a 6475px page it rendered at y=6445 — present, wired, computed-visible, and in the
    # last 30 pixels. The owner's choice is under the title AND reachable afterwards, so
    # the resting place moves and `chrome_script` pins it once the slot leaves the viewport.
    # ⚠ `place_bar` owns the rule, in `page_chrome`, because that module owns the bar; the
    # four generators place it under their own <h1> already and are unchanged.
    # ⚠ The SCRIPT stays at the end of `body`, after the bar in document order, which is
    # what it needs — it queries the slot when it runs.
    body = page_chrome.place_bar(body, chrome_bar) + "\n" + chrome_js
    # The Yes/No/Other buttons, on any page with a decision (DECISION_JS above). ⟳ r4 (Codex Minor): an
    # ALL-DONE page carries it too — it offers no buttons there, but its load forgets each done decision's
    # sent state, so a decision re-opened later does not come back showing an old "sent".
    if decisions:
        _gate = WALK_GATE_JS if page_markup.page_type(content) == "walkthrough" else ""
        body += f"\n<script>{DECISION_JS.replace(WALK_GATE_MARKER, _gate)}</script>"
    # ⭐ THE TRAY REGION IS DELIMITED AT BOTH ENDS (backlog #106). `extract_tray` reads back
    # exactly what is written between these two comments, so a recompose cannot re-lift the
    # fragment's own `#tray …` overrides — which is what `head` legitimately contains, and
    # what a selector scan could never tell apart from the tray's own rules.
    styled = (head + column_css + SHIM + "\n" + TRAY_BEGIN + "\n" + css + "\n" + TRAY_END
              + "\n" + chrome_css + "\n" + decision_css + "</style>")
    doc = (
        "<!doctype html>\n<html lang=\"en\">\n<head>\n<meta charset=\"utf-8\">\n"
        '<meta name="viewport" content="width=device-width, initial-scale=1">\n'
        f"<title>{page_markup.escape(title)}</title>\n{styled}\n</head>\n<body>\n"
        f"{body}\n{markup}\n{script}\n</body>\n</html>\n"
    )
    # ⛔ THE FINISHED DOCUMENT, NOT ONLY THE FRAGMENT — r1 BLOCKING/HIGH.
    # `assert_wired` was run at :796 on `content` and NOWHERE on what this function returns,
    # so every guarantee it makes was about an intermediate. Measured: a wired fragment with
    # no `.chrome` rule took branch 1, which adds no stylesheet, and shipped a finished page
    # with a control and no chrome CSS at all — y=8423 of 8481, backlog #300's exact defect,
    # reproduced THROUGH the guard written to prevent it. Checking the artifact that reaches
    # the reader is the only check that can be about the reader.
    # ⛔ `chrome_css`, NOT `css` — r4 BLOCKING. `css` is this function's PARAMETER and holds
    # the extracted Ask-tray CSS; `TRAY_SELECTOR` can never lift `.ex-body` into it, so
    # `text_style_css() in css` was STRUCTURALLY ALWAYS FALSE and round 3's entire consumer
    # arm was dead on every path. Measured by instrumenting the suite: 0 of 41 assert_wired
    # calls ever received True, while both suites stayed green — severing the expression to
    # the literal `False` changed nothing, which is why no case caught it. The scoped
    # stylesheet is the local assigned from `chrome_for` at the top of this function.
    #
    # ⛔ THE COMPOSER'S OWN CONTRIBUTION, AND DELIBERATELY NOTHING MORE.
    # An `or … in content` disjunct was tried here and REMOVED on r4's evidence. It bought
    # no coverage — a fragment carrying a SPACED copy of the same rules defeats an exact
    # match, which is the spelling r3's Blocking used — while reintroducing the content
    # sniff that r2 and r3 oscillated over for two rounds.
    #
    # ⚠ THE BOUND, STATED PLAINLY: only branch 3 of `chrome_for` emits the scoped
    # stylesheet, so branches 1 and 2 are OUTSIDE this guard. A switcher the composer did
    # not dress is the FRAGMENT AUTHOR'S contract, not this guard's — and that is not a
    # hypothetical: `2026-10-05-topic-why-x-not-y.fragment.html` is branch 2 with its own
    # schemer, ZERO `ex-body`, and a correct consumption layer written as bare
    # `body` / `h1,h2,h3,h4` / `b,strong`. Any content-side test for the class refuses it.
    page_chrome.assert_wired(doc, "brief-compose (the composed document)",
                             scoped_css_emitted=page_chrome.text_style_css() in chrome_css)
    # ⛔ ASKED OF THE FINISHED PAGE, NOT OF WHO ADDED THE SWITCHER — r1 XM3 = CM1. The check ran
    # only when the COMPOSER added `#schemer`; a fragment bringing its own got the same scoped CSS
    # and the same `var(--em)` and was never checked (2.06:1, reproduced by both halves). The
    # palettes are the FRAGMENT's: the shim's own `html` blocks are not a page's palette.
    if page_chrome.has_text_control(doc):
        assert_em_in_every_palette(page_css)
    return doc


# ── COMPREHENSIBILITY SUITE Task 8 (Q4-A; backlog #813 item 2): A PAGE TAKES ITS TYPE FROM ITS FRAGMENT ──────────
# The fragment is the ONE declaration (`<meta name="page-type">`, read by `page_markup.page_type`); there is no
# `--type` flag and no option by which a caller declares a fragment untyped. `compose` writes no meta: the
# declaration passes through in the fragment's head text, so a page holds exactly what its fragment holds.
# The generated types are the registry's types minus the hand-written ones — spec §5's four `REGENERABLE` keys —
# and every generator already passes its own as `--slug`, with `--out`.
GENERATED_TYPES = tuple(t for t in page_markup.PAGE_TYPES if t not in page_markup.HAND_TYPES)
TYPE_LINE = f'<meta name="{page_markup.TYPE_META}" content="topic">'
# backlog #475: a topic page declares what it explains (`page_markup.subject`, the one reader); nothing else does.
SUBJECT_LINE = f'<meta name="{page_markup.SUBJECT_META}" content="concept">'
SUBJECT_FORMS_TEXT = ", ".join(f"`{f}`" for f in page_markup.SUBJECT_FORMS)
# backlog #475 Task 2b (OPEN QUESTION 1, option C): the composer draws a topic page's subject as the body's first line.
SUBJECT_LINE_CLASS = "subject-of"


def subject_line_html(subj: tuple[str, str] | None, repo_slug: str | None) -> str:
    """PURE. The visible subject line of a topic page: `""` for no subject and for `concept` (the page is its own
    subject — there is no home to link); else ONE `<p class="subject-of">About KEY</p>`, KEY a link to the subject's
    home. The href comes ONLY from `page_markup.key_link`; when it gives None (a PR with no GitHub origin) KEY is
    plain text, never a link to nothing. The composer never reads docs/backlog.md, so `missing_row` stays False."""
    if subj is None or subj[0] == "concept":
        return ""
    kind, key = subj
    if kind == "backlog":
        text, href = f"backlog #{key}", page_markup.key_link("backlog", key)
    elif kind == "node":
        text, href = f"node:{key}", page_markup.key_link("node", key, view="goals")
    else:
        text, href = f"PR #{key}", page_markup.key_link("PR", key, repo_slug)
    inner = f'<a href="{html_escape(href)}">{html_escape(text)}</a>' if href else html_escape(text)
    return f'<p class="{SUBJECT_LINE_CLASS}">About {inner}</p>'


def with_subject_line(content: str, line: str) -> str:
    """PURE. `content` unchanged for an empty `line`; else `line` inserted right after the fragment's FIRST
    `</style>` — where `compose` splits head from body — so it is the first thing in the page's body. A fragment
    with no `</style>` is returned unchanged; `compose` refuses it."""
    head, sep, body = content.partition("</style>")
    return head + sep + line + body if line and sep else content


def compose_kind(content: str, slug: str, out: pathlib.Path | None, replaces: pathlib.Path | None,
                 repo: pathlib.Path) -> tuple[str | None, str]:
    """(kind, "") or (None, why-refused). Which compose may run — ONE rule, tried in order; the first that holds
    decides (spec §5: "FAILS IF a new page is composed with no type"):
      1. the fragment declares a type → that type (`topic` or `walkthrough`); nothing below is consulted, so no
         option can make a typed fragment fail. A walkthrough must declare `walks`, naming a file under `docs/` of
         `repo`; a topic must not declare `walks`;
      2. else `slug` is a generated type and `out` is given → `generated`, composed exactly as today;
      3. else a regular file exists at `replaces` and it declares no type → `recompose` of a legacy page. A
         replaced page that declares a type, in its head or outside it, or whose declaration is refused, is refused:
         a recompose never drops a type;
      4. else refused, naming the two types and the meta line to add.
    A declaration outside what becomes the page's head is refused under every rule (`unread_declaration`).
    THE SUBJECT (backlog #475): a refused `subject` declaration is refused under every rule. A topic must declare
    one; a walkthrough and an untyped
    fragment (rules 2-4) must not — an untyped fragment with no subject composes exactly as before.
    BOUNDS: a hand-written compose naming a generated slug with `--out` composes untyped (the wrong statement is in
    the command); any untyped compose over an existing untyped file is a recompose."""
    try:
        kind = page_markup.page_type(content)
        walked = page_markup.walks(content) if kind else None
    except ValueError as exc:
        return None, f"brief-compose: the fragment's declaration is refused — {exc}"
    try:
        subj = page_markup.subject(content)
        unread = page_markup.unread_declaration(content, content.split("</style>", 1)[0])   # `compose` splits there
    except ValueError as exc:
        return None, f"brief-compose: the fragment's subject is refused — {exc}"
    if unread:
        return None, (f"brief-compose: the {unread} must sit in the page's head: before the fragment's first "
                      "</style>, inside no other element, with every quote closed. Anywhere else no reader sees it")
    if kind == "walkthrough":
        if subj is not None:
            return None, (f"brief-compose: a walkthrough declares no {page_markup.SUBJECT_META} meta — a walkthrough's "
                          f"subject is the document it walks (its {page_markup.WALKS_META} meta)")
        if walked is None:
            return None, (f"brief-compose: a walkthrough names the document it walks — add "
                          f'<meta name="{page_markup.WALKS_META}" content="docs/…/<document>.md"> to the fragment')
        doc = repo / walked
        if not (walked.startswith("docs/") and doc.is_file() and doc.resolve().is_relative_to(repo.resolve())):
            return None, (f"brief-compose: the walkthrough walks {walked!r}, but {doc} is not a file under "
                          f"{repo / 'docs'} — fix the {page_markup.WALKS_META} meta, or compose from that project")
        return kind, ""
    if kind == "topic":
        if walked is not None:
            return None, (f"brief-compose: a topic page declares no {page_markup.WALKS_META} meta (it names "
                          f"{walked!r}) — only a walkthrough walks a document")
        if subj is None:
            return None, (f"brief-compose: a topic page declares its subject. Add one line to the fragment's head: "
                          f"{SUBJECT_LINE} — content is one of {SUBJECT_FORMS_TEXT}: `backlog #N` for a page that "
                          "explains one backlog row, `node:<slug>` for one node of docs/features.md, `PR #N` for one "
                          "pull request, `concept` for anything else")
        return kind, ""
    if subj is not None:
        return None, (f"brief-compose: this fragment declares a subject ({page_markup.SUBJECT_META} meta) and no page "
                      f"type — only a topic page declares a subject; declare the page type first ({TYPE_LINE})")
    if slug in GENERATED_TYPES and out is not None:
        return "generated", ""
    if replaces is not None and replaces.is_file():
        try:
            old = replaces.read_text(encoding="utf-8", errors="replace")
            had, unread = page_markup.page_type(old), page_markup.unread_declaration(old, old) or ""
            if had is None and unread.startswith(page_markup.TYPE_META):    # asked for first, so named first
                raise ValueError(f"no reader sees the {unread}: it is not in the page's head")
        except (OSError, ValueError) as exc:
            return None, f"brief-compose: the page this compose replaces ({replaces}) cannot be read as typed — {exc}"
        if had is None:
            return "recompose", ""
        return None, (f"brief-compose: {replaces} declares the page type {had!r} and this fragment declares none — "
                      f"a recompose never drops a type; add <meta name=\"{page_markup.TYPE_META}\" content=\"{had}\"> "
                      "to the fragment")
    return None, (f"brief-compose: this fragment declares no page type, so it would be a new hand-written page with "
                  f"no type. Add one line to the fragment's head: {TYPE_LINE} — or content=\"walkthrough\" with "
                  f'<meta name="{page_markup.WALKS_META}" content="docs/…/<document>.md">. The two hand-written '
                  f"types are {' and '.join(page_markup.HAND_TYPES)}. A topic also declares its subject: {SUBJECT_LINE} "
                  f"(one of {SUBJECT_FORMS_TEXT}).")


def main(argv: list[str]) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--content", help="HTML fragment: <title>, <style>…</style>, then body markup")
    ap.add_argument("--slug", help="short slug for the filename, e.g. backlog-36")
    ap.add_argument("--title", default="Brief", help="document title")
    ap.add_argument("--source", help="explainer to lift the tray from (default: newest with one)")
    ap.add_argument("--out", help="the file to write, and only that (default: <EXPLAINER_SERVE_ROOT, else "
                                  "~/explainers>/<date>-<type>-<slug>.html, the type the fragment declares); the "
                                  "fragment is copied beside it")
    ap.add_argument("--exclude", help="the page the tray-source search skips (default: --out). A caller that "
                                      "composes into a private file and renames it over a served page names "
                                      "that page here (backlog #847)")
    ap.add_argument("--replaces", help="the page this compose replaces (default: --out). An untyped fragment "
                                       "composes only over an existing untyped page; a caller that composes into a "
                                       "private file and renames it over a served page names that page here")
    ap.add_argument("--self-test", action="store_true")
    ap.add_argument("--reship-seed", action="store_true",
                    help=f"rewrite {SEED_PAGE} (or --out) as the page the current composer emits for the seed")
    a = ap.parse_args(argv)

    if a.self_test:
        return self_test()
    if a.reship_seed:
        doc = seed_now(REPO)
        if doc is None:
            raise SystemExit(f"brief-compose: {no_seed_source(REPO)}")
        dest = pathlib.Path(a.out).expanduser() if a.out else REPO / SEED_PAGE
        dest.write_text(doc, encoding="utf-8")
        print(f"✅  {dest}  ({len(doc)} bytes, the seed re-shipped)")
        return 0
    if not a.content or not a.slug:
        ap.error("--content and --slug are required (or use --self-test)")

    # ⚠ `out` is resolved BEFORE the source scan, because the scan needs to exclude it —
    # a page that lifts from itself pins its tray to its own copy for good (backlog #106).
    root = served_root()
    # ⚠ The fragment is read BEFORE the tray is extracted: an UNMARKED source is scanned by
    # selector, and the scan needs the fragment's own CSS to tell a page-specific `#tray …`
    # override from a real tray rule (r1 Codex). A MARKED source ignores it entirely — that
    # region is taken verbatim. ⟳ Comprehensibility suite Task 8: it is read before the source scan
    # too, because which compose may run is decided first — a refusal writes nothing.
    content = pathlib.Path(a.content).expanduser().read_text(encoding="utf-8")
    replaces = pathlib.Path(a.replaces or a.out).expanduser() if (a.replaces or a.out) else None
    repo = page_markup.walk_repo(pathlib.Path(os.path.abspath(root)), pathlib.Path.cwd())
    kind, refusal = compose_kind(content, a.slug, pathlib.Path(a.out).expanduser() if a.out else None, replaces, repo)
    if refusal:
        print(refusal, file=sys.stderr)
        return 2
    named = kind if kind in page_markup.HAND_TYPES else "brief"
    out = pathlib.Path(a.out).expanduser() if a.out else (
        root / f"{_dt.date.today():%Y-%m-%d}-{named}-{a.slug}.html"
    )
    # ⛔ backlog #847 (Phase 6): the page to skip is its OWN option. `--out` used to mean it too, and a caller that
    # pointed `--out` at a private file (goal-tree, to replace its served page by one rename) silently lost the skip.
    exclude = pathlib.Path(a.exclude).expanduser() if a.exclude else out
    src = find_source(a.source, root=root, exclude=exclude)
    src_text = src.read_text(encoding="utf-8")
    for warning in decision_warnings(content):
        print(warning, file=sys.stderr)
    # backlog #475 Task 2b: a topic page shows its subject. The line is drawn into what `compose_page` is given, never
    # into `content` — the fragment copied beside the page stays undrawn, so a recompose from it draws the line once.
    drawn = (with_subject_line(content, subject_line_html(page_markup.subject(content), page_markup.origin_repo(repo)))
             if kind == "topic" else content)
    # backlog #814 part 2: a fragment that declares itself history shows the banner first, for every kind. Drawn into
    # `drawn` like the subject line, never into `content`, so a recompose from the copied fragment draws it once.
    try:
        drawn = page_markup.with_historical_banner(drawn)
    except ValueError as exc:
        print(f"brief-compose: the fragment's historical mark is refused — {exc}", file=sys.stderr)
        return 2
    doc = compose_page(drawn, a.title, src_text,
                       page_chrome.provenance(
                           _dt.datetime.now().strftime('%Y-%m-%d %H:%M'),
                           pathlib.Path(__file__).resolve().parent.parent))

    out.parent.mkdir(parents=True, exist_ok=True)
    # ⚠ Codex Low: this wrote BEFORE the check, so a page the next lines call unusable
    # was already on disk. Check first; a bad page is not written at all.
    if has_tray(doc):
        out.write_text(doc, encoding="utf-8")

    if not has_tray(doc):                       # the check that makes the failure impossible to miss
        raise SystemExit(f"brief-compose: composed page LOST the tray — wrote nothing usable to {out}")

    # ── BACKLOG #88: THE SOURCE TRAVELS WITH THE PAGE ────────────────────────
    # MEASURED 2026-09-03: `ls ~/explainers/ | grep -iv '\.html$'` returned only
    # `questions.md` — 43 pages, ZERO fragments. The fragment lived at
    # `.claude-tmp/…/<session-uuid>/scratchpad/brief-fragment.html`, and the session
    # uuid in that path is the whole problem: the page outlives its session, the
    # source does not. So `explainer-delivery.md` §6 — answers are written INTO the
    # page — becomes unachievable the moment the building session ends, while §1 puts
    # the page outside the repo *deliberately* so it outlives that session. Two rules
    # in one file, disagreeing. Worse, every page's §5a block promises "say read my
    # questions" as the cross-session fallback, and for the WRITE half that promise
    # was unbacked — worse than no promise, because the reader cannot tell.
    # ⛔ NOT a `--from-page` mode that re-extracts content from between the tray
    # boundaries. That would make the RENDERED PAGE its own source of truth, so a
    # hand-edit to the page silently becomes canonical — the exact failure this
    # script exists to prevent (see the docstring on hand-transcribed code).
    # Copying the fragment is the whole fix: artifact and source travel together,
    # and neither is in the repo.
    frag_out = out.with_suffix("")
    frag_out = frag_out.with_name(frag_out.name + ".fragment.html")
    frag_out.write_text(content, encoding="utf-8")

    print(f"✅  {out}  ({len(doc)} bytes, tray lifted from {src.name})")
    print(f"    source: {frag_out}  (re-compose with --content that path)")
    print("    serve: python3 scripts/explainer-serve.py   then open http://127.0.0.1:7391/latest")
    return 0


def _refusal_for(fragment: str) -> str:
    """The message `compose` raises for a fragment, or "" if it composes. For `--self-test`."""
    try:
        compose(fragment, "T", "#tray{a:1}", "<div id='tray'></div>", "<script></script>")
        return ""
    except SystemExit as exc:
        return str(exc)


def _refusal_for_fn(fn) -> str:
    """The message `fn()` exits with, or "" if it returns. For `--self-test`."""
    try:
        fn()
        return ""
    except SystemExit as exc:
        return str(exc)


def _raises_exit(fn) -> bool:
    """Whether `fn()` exits rather than returning. Used by `--self-test` to pin fail-LOUD paths."""
    try:
        fn()
        return False
    except SystemExit:
        return True


def _refusal_text() -> str:
    """The message `assert_theme_complete` raises for a partial palette — used by `--self-test`.

    ⚠ Asserting the MESSAGE, not just the exit. A refusal that does not name the missing tokens
    sends the author back to diff two palettes by hand, which is the work the guard exists to do.
    """
    try:
        assert_theme_complete(
            ':root[data-theme="light"]{--ink:#111}.c{background:var(--card)}', True)
    except SystemExit as exc:
        return str(exc)
    return ""


def _report_line(name: str, ok: bool, detail: str = "") -> str:
    """The ONE line `check-plan-code.parse_fail_names` reads, as code rather than as a convention.

    ⚠ THAT NAME IS NOW TRUE. It previously said `check-plan-code.attribute`, and no such function
    existed — the parse was inline (r2 L1). It has been extracted, so a reader sent here lands on
    the real consumer, and BOTH clauses of the contract live in one place rather than being
    re-typed on this side (r2 M2: this case models the `[FAIL] ` prefix; the consumer ALSO
    truncates at the last `": got "`, which no case here could see).

    It reads a red case with `startswith("[FAIL] ")` and slices `[7:]`, so this format is a
    contract with another program. §22's *How to apply* asks for it to be pinned on the PRODUCER
    side, and that half was missing: the format was previously an inline f-string with nothing
    asserting it. A producer-side case has no false-positive class — it calls this function
    instead of pattern-matching source text, which is what defeated the abandoned pre-flight in
    `check-plan-code._self_test` (prose quoting the marker satisfied a test for the marker).

    A red case's `detail` (backlog #783 F2) is folded onto ONE line of its own below, so the name stays alone.
    """
    if ok:
        return f"  ok     {name}"
    return f"  [FAIL] {name}" + (f"\n    why: {' '.join(detail.split())}" if detail else "")


def _recorder(cases: list[tuple[str, bool, str]]):
    """The `case(name, ok, detail)` that fills `cases`; `detail` is the reason a red case prints."""
    def case(name: str, ok: bool, detail: str = "") -> None:
        cases.append((name, ok, detail))
    return case


def _print_cases(cases: list[tuple[str, bool, str]]) -> None:
    for n, ok, detail in cases:
        print(_report_line(n, ok, detail))


def self_test() -> int:
    """The suite, inside `fixture_git.isolated()`: it runs git through page_chrome.provenance() (backlog #373)."""
    import fixture_git
    with fixture_git.isolated():
        return _self_test_suite()


def _self_test_suite() -> int:
    """Run the body, and REPORT whatever it managed to decide even if it raised.

    ⛔ THE SUITE USED TO LOSE EVERY RESULT TO ONE EXCEPTION. Cases are accumulated and printed
    at the end, so anything that raised mid-body killed the printing too — no `[FAIL] <case>`
    line, which `check-plan-code`'s harness reads as "caught by something else" and cannot
    attribute. MEASURED while reviewing r1: deleting the empty-subtraction guard in
    `_selector_scan` makes the backlog #88 fixture refuse with `incomplete tray`, and the whole
    108-case run printed NOTHING. A case that DIES from its defect is weaker than one that
    REPORTS it — so the abort is now itself a named failing case.
    """
    cases: list[tuple[str, bool, str]] = []
    why = ""
    try:
        _self_test_body(cases)
    except BaseException as exc:                        # noqa: BLE001 - report, never hide
        # ⚠ THE NAME STAYS ALONE ON THE `[FAIL]` LINE. `check-plan-code` extracts the case name
        # with `[7:]`, so folding the exception into the name rewrites the very string an
        # `expect` must equal — the mistake `gen-backlog-page.py` records at its own printer.
        cases.append(("the suite runs to completion without raising", False, ""))
        why = repr(exc)
    failed = [n for n, ok, _ in cases if not ok]
    _print_cases(cases)
    if why:
        print(f"    raised: {why}")
    import fixture_git      # the ONE rule for a suite's rc (explain wave 1, plan Task 8; spec §8 Q8-A)
    not_run = fixture_git.report_not_run()
    print(f"\n{len(cases) - len(failed)}/{len(cases)} passed")
    return fixture_git.suite_rc(len(cases) - len(failed), len(cases), not_run)


def _self_test_body(cases: list[tuple[str, bool, str]]) -> None:
    case = _recorder(cases)

    good = (
        "<style>#tray{a:1}\n#qbox{b:2}\n.askbtn{c:3}\nbody{d:4}</style>"
        '<div id="tray"><div class="inner"><textarea id="qbox"></textarea></div></div>'
        "<script>fetch('/questions')</script>"
    )
    css, markup, script = extract_tray(good)
    case("extracts only tray CSS rules", "#tray{a:1}" in css and "body{d:4}" not in css)
    case("extracts the tray markup", markup.startswith('<div id="tray"'))
    _nested = good.replace('<textarea id="qbox"></textarea>',
                           '<textarea id="qbox"></textarea>\n  <div class="trow"><span></span>\n  </div>')
    _m = extract_tray(_nested)[1]
    case("a tray whose inner div nests another is extracted CLOSED, every div it opens (r2)",
         _m.endswith("</div>") and _m.count("<div") == _m.count("</div>") == 3)
    _m2 = extract_tray(_nested.replace("</div></div><script>", "</div><script>"))[1]
    case("...and a TRUNCATED source tray, as composed pages carried it, is closed in one pass",
         _m2.count("<div") == _m2.count("</div>") == 3)
    case("extracts the trailing script", "/questions" in script)

    # ⛔ THE FAILURE LINE IS A CONTRACT WITH ANOTHER PROGRAM, pinned here on the PRODUCER side
    # (r1 Claude, L2). This suite printed `❌ <name>` and so ALL EIGHT of its first manifest
    # entries reported "matched 0 red case(s) — caught by something else: []" while every one
    # WAS being killed by the case it named.
    case("the failure line is exactly what check-plan-code parses",
         _report_line("a case", False) == "  [FAIL] a case"
         and _report_line("a case", False).strip()[7:] == "a case"
         and not _report_line("a case", True).strip().startswith("[FAIL] "))

    case("backlog #783 F2 (review r1): a reason of several lines is folded onto ONE line, so a line of it that starts "
         "with the failure marker is never read as another case",
         _report_line("a case", False, "one\n  [FAIL] two\n\nthree") == "  [FAIL] a case\n    why: one [FAIL] two three")

    # ⛔ THE SUBTRACTION MUST NOT EMPTY THE TRAY (backlog #106, r1 Codex fix). A fragment CAN
    # declare every rule the tray has: the backlog #88 fixture below composes from a page that
    # IS the tray source. Measured — without the guard, `_selector_scan` returns "", the #88
    # fixture refuses with `incomplete tray (css=False)`, and the run ABORTS.
    # ⚠ IT LIVES HERE, FAR FROM THE REST OF ITS BLOCK, ON PURPOSE. Placed with its siblings at
    # the end it sat AFTER the #88 fixture, so under the very mutation it exists to catch it
    # never ran — the clause was pinned only by the generic "suite runs to completion" case.
    # A case that cannot execute under its own defect is not coverage.
    case("a fragment declaring the WHOLE tray does not subtract it away",
         _selector_scan("#tray{a:1}\n#qbox{b:2}", "#tray{a:1}\n#qbox{b:2}")
         == "#tray{a:1}\n#qbox{b:2}")
    # ⛔ AND THE FLOOR UNDER **PARTIAL** SUBTRACTION (r2 M1). The all-or-nothing guard above
    # caught only the endpoint; the middle of the continuum yielded a tray missing its container
    # and its input, with `css` non-empty and no refusal. MEASURED against the real `goals.html`
    # tray with a fragment duplicating three of its rules: `['.askbtn', '#tray', '#qbox']` gone.
    # ⚠ This case exists because a control found the floor was load-bearing for NOTHING — the
    # suite stayed green with it deleted, which is the r1 Blocking's shape exactly.
    case("subtraction that would strip the tray's structure is refused outright",
         _selector_scan("#tray{a:1}\n#qbox{b:2}\n.askbtn{c:3}", "#tray{a:1}\n#qbox{b:2}")
         == "#tray{a:1}\n#qbox{b:2}\n.askbtn{c:3}")
    # ⛔ r3 CLAUDE B1 — A FRAGMENT DUPLICATING A **BARE** TRAY RULE MUST NEVER SUBTRACT IT.
    # `.askbtn` is the heading ask path. SHIM's own comment: "the tray appends an ABSOLUTELY
    # positioned `.askbtn` to every heading… 29 of the 33 pages carrying a tray had NO
    # positioning context; 6 buttons unreachable." Subtracting it produces a page whose
    # heading buttons stack unreachably, with no error.
    # THE RULE IS NOW THE SELECTOR'S SHAPE, not a floor applied afterwards: a page override is
    # a DESCENDANT selector rooted at a tray part — `gen-backlog-page.py:1480` says so itself,
    # "two ids win without touching the lifted code" — and a bare tray selector never is.
    case("a fragment duplicating a BARE tray rule never subtracts it",
         _selector_scan("#tray{a:1}\n#qbox{b:2}\n.askbtn{c:3}", ".askbtn{c:3}")
         == "#tray{a:1}\n#qbox{b:2}\n.askbtn{c:3}")
    # ⛔ r4 CODEX B1 / r4 CLAUDE L1 — A GENUINE TRAY RULE CAN ITSELF BE DESCENDANT-ROOTED.
    # `#tray .in` styles the tray's inner wrapper (`max-width:53rem;margin:0 auto`), and it is
    # the ONE rule in the live 18-rule region the first version of this predicate classified as
    # subtractable. The halves split on severity — Codex Blocking, Claude Low — and both were
    # right: no generator emits it and no fragment on disk declares it (measured), so it is
    # latent; but the RULE was wrong, and wrong about the only rule it could damage.
    # THE QUALIFIER MUST ALSO BE A TRAY PART. `gen-backlog-page.py:1480` says "two IDS win";
    # `#tray #qbox` qualifies one tray part by another, `#tray .in` does not.
    case("a genuine tray rule that is descendant-rooted is NOT a page override",
         not _is_page_override("#tray .in{max-width:53rem;margin:0 auto}"))
    case("...so a fragment duplicating it byte-identically cannot remove it",
         "#tray .in{m:1}" in _selector_scan("#tray{a:1}\n#qbox{b:2}\n#tray .in{m:1}",
                                            "#tray .in{m:1}"))
    # ⛔ A CASE PER CLAUSE (r4 H2 + r4 Codex M1). Both halves mutated the new function clause by
    # clause and found the SAME hole: two manifest entries attacked it wholesale, pinning only
    # "bare vs descendant" and the wiring, while whitespace normalisation, the grouped-selector
    # return and the ROOT POSITION — the function's central claim — were covered by nothing.
    # ⚠ THE DIAGNOSIS IS ABOUT METHOD, NOT THIS FUNCTION: "the guard's existence is cased; its
    # content is not… four rounds, four instances. That is the default outcome of writing the
    # case from the FIX rather than from the CLAUSE."
    case("the selector is whitespace-normalised before it is split",
         _is_page_override("#tray\t#qbox{c:3}") and _is_page_override("#tray\n  #qbox{c:3}"))
    case("a GROUPED selector is one rule for several parts, not an override",
         not _is_page_override("#tray #qbox, #tray #qt{c:3}"))
    case("an override must be ROOTED at a tray part, not merely mention one",
         not _is_page_override("body #qbox{c:3}"))
    case("...while a tray part qualified by another tray part still IS an override",
         _is_page_override("#tray #qbox{c:3}")
         and _is_page_override("#tray #qbox::placeholder{c:3}"))
    case("...and that holds for every bare selector the tray styles",
         all(_selector_scan("#tray{a:1}\n#qbox{b:2}\n" + r, r).endswith(r)
             for r in ("#qt{d:4}", "#sentnote{e:5}", "#modechip{f:6}", ".askbtn:hover{g:7}")))
    case("...while a subtraction that leaves the structure intact still happens",
         _selector_scan("#tray{a:1}\n#qbox{b:2}\n#tray #qbox{c:3}", "#tray #qbox{c:3}")
         == "#tray{a:1}\n#qbox{b:2}")

    content = "<title>x</title><style>:root{--good:#0f0}</style><div>hello</div>"
    doc = compose(content, "T", css, markup, script)
    case("composed doc has a doctype", doc.startswith("<!doctype html>"))
    case("composed doc keeps the content", "hello" in doc)
    case("composed doc carries the tray", has_tray(doc))
    # ⚠ TWO MANIFEST ENTRIES HAD AN IDENTICAL KILL SET (r2 L2) — "compose stops writing the end
    # marker" and "the marked region is re-derived instead of taken verbatim". Different clauses
    # with different real failures (the marker is not WRITTEN vs it is not HONOURED), but no case
    # told them apart, which is what an identical kill set means. This one asserts the write.
    case("compose delimits the tray at BOTH ends",
         TRAY_BEGIN in doc and TRAY_END in doc
         and doc.index(TRAY_BEGIN) < doc.index(TRAY_END))
    case("composed doc has exactly one title", doc.count("<title>") == 1)
    case("shim defines --verified", "--verified" in doc)

    # ── backlog #102: the HALF-LIVE toggle ──────────────────────────────────────────────────────
    # ⛔ THE FALSIFIER THE ROW ASKED FOR, verbatim: "compose a Group-A page WITH a live theme
    # control whose fragment declares a partial light palette; if brief-compose.py writes it, the
    # gap is still open." These cases make that impossible.
    _shim_names = shim_dark_tokens()
    case("the shim's token set is read from the shim, and is not empty", len(_shim_names) >= 8)
    case("a token declared in :root[data-theme=light] counts as covered",
         "--card" in light_palette_tokens(':root[data-theme="light"]{--card:#fff}'))
    # ⚠ plain `:root` counts too — (0,1,0) also beats the shim's `html` (0,0,1). Reading only the
    # data-theme selector would refuse pages that are already correct.
    case("...and so does a token declared in an unscoped :root",
         "--card" in light_palette_tokens(":root{--card:#fff}"))
    case("a token the fragment never declares is NOT covered",
         "--card" not in light_palette_tokens(':root[data-theme="dark"]{--card:#111}'))

    # ⚠ THE FIXTURE MUST READ THE TOKENS. The rule fires only on tokens the page consumes, so a
    # fragment that declares a palette and reads nothing is correctly ignored — and a fixture like
    # that would pass while proving the guard cannot fire. This one paints with them.
    _reads = ("body{color:var(--ink);background:var(--bg)}"
              ".c{background:var(--card);border-color:var(--rule);color:var(--ink-soft)}")

    def _frag_with_control(palette: str) -> str:
        """A fragment carrying its own WIRED control — the route the 2026-09-08 page came through."""
        return ("<title>x</title><style>" + palette + _reads + "</style>"
                + page_chrome.theme_control()
                + "<script>" + page_chrome.chrome_script() + "</script>")

    # ⚠ BOTH fixtures carry a dark palette, and that is not decoration. `assert_wired` refuses a
    # control with no `:root[data-theme="dark"]` block — measured while writing these. Without the
    # dark block the PARTIAL case would still be refused, but by the WRONG rule, and it would pass
    # while proving nothing about `assert_theme_complete`. A fixture a different guard filters
    # first is not a test of this one.
    # ⟳ 2026-10-27, backlog #376: the composer now adds the text-style switcher to any fragment
    # with both palettes, and refuses one whose palette blocks leave `--em` to the shim. These
    # fixtures are about OTHER guards, so they declare it — otherwise every case below that
    # takes the add-a-control branch would be refused by THAT rule instead of its own.
    _EM_L = "--em:#2d4a7c;"
    # ⟳ r2: and an OS-dark block. The --em check now resolves every theme STATE, so a fixture
    # with no OS-dark palette is — correctly — the trap itself in OS dark (the shim's dark
    # `--bg` under its light `--em`, 2.06:1), and would be refused for that instead of its own rule.
    _dark = (':root[data-theme="dark"]{--ink:#eee;--bg:#111;--em:#9db8e8}'
             '@media (prefers-color-scheme: dark){:root:not([data-theme="light"])'
             '{--bg:#111;--em:#9db8e8}}')
    _full = (_dark + ':root[data-theme="light"]{'
             + _EM_L + "".join(f"{n}:#fff;" for n in sorted(_shim_names)) + "}")
    _partial = _dark + ':root[data-theme="light"]{--ink:#111;--bg:#fff}'

    def _composes(fragment: str) -> bool:
        try:
            compose(fragment, "T", css, markup, script)
            return True
        except SystemExit:
            return False

    # ⚠ `_doc_or_empty`, NOT a bare `compose`, wherever a case reads the composed document
    # (backlog #376): a mutation that drops the composer's `ex-body` scope makes `assert_wired`
    # refuse the finished page, and a raise would abort the suite under one generic case
    # instead of reddening the case that names the defect.
    def _doc_or_empty(fragment: str) -> str:
        try:
            return compose(fragment, "T", css, markup, script, "t")
        except SystemExit:
            return ""

    case("a live toggle with a COMPLETE light palette composes", _composes(_frag_with_control(_full)))
    case("⛔ a live toggle with a PARTIAL light palette is REFUSED",
         not _composes(_frag_with_control(_partial)))
    # ⭐ The conditional half. A partial palette is only a defect when the toggle WORKS; an inert
    # toggle stays readable (a 2026-09-05 page measured 15.22:1 in both themes, by accident).
    # ⚠ AND "NO CONTROL" IS NOT ACHIEVED BY OMITTING THE BUTTON — measured while writing this.
    # The composer ADDS a control whenever both `data-theme` palettes are present, so a fragment
    # with palettes and no button still ends up toggleable. A deliberately non-toggleable page is
    # one that declares no `data-theme` palettes at all; that is the page this rule must not break,
    # and it is the shape to test.
    case("...but a partial palette on a page that gets NO control still composes",
         _composes('<title>x</title><style>:root{--ink:#111;--bg:#fff}</style><div>hi</div>'))
    # ⭐ THE NARROWING, pinned. Measured on the first live run: the goals page was refused for
    # `--structure-br`, which NOTHING in the repo reads. A guard that demands a declaration with no
    # observable effect is asking to be satisfied, not describing a defect.
    case("a shim token the page never READS is not required",
         _composes(_frag_with_control(_dark + ':root[data-theme="light"]{'
                                      + _EM_L + "".join(f"{n}:#fff;" for n in
                                                sorted(_shim_names - {"--structure-bg"})) + "}")))
    # ── r1 ADVERSARIAL REVIEW (2026-09-10): 2 Blocking, 1 High, 1 Medium, 1 Low, all reproduced
    # before fixing and all pinned here. Every one was a way for this guard to SILENTLY NOT FIRE —
    # the direction the author's own evidence (53 cases, a control/defect pair, three live builds)
    # could not see, because all of it asked whether the guard fires CORRECTLY, never whether it
    # could fail to fire at all.
    _light = ':root[data-theme="light"]{--ink:#111;--bg:#fff}'
    _ctrl = page_chrome.theme_control() + "<script>" + page_chrome.chrome_script() + "</script>"

    def _c(inner: str, tail: str = "") -> bool:
        return _composes("<title>x</title><style>" + _dark + _light + inner + "</style>"
                         + tail + _ctrl)

    # Blocking — a fallback does not save the reader: the shim DEFINES the token, so `var(--x, y)`
    # reads the shim's DARK value and `y` never fires. `referenced_vars` is right for
    # `assert_shimmed` and wrong here; `vars_read_anywhere` is the one this rule needs.
    case("⛔ a var() WITH an inline fallback still counts as READ",
         not _c(".c{background:var(--card,#fff)}"))
    # ⛔ r3 R3-3 — the two `has_control` sites disagreed, so a fragment whose chrome block is inside
    # an HTML comment convinced `chrome_for` it already had a control while the guard saw none: the
    # page shipped with a stamp and NO theme button, silently. Both sites ask `markup_of` now.
    _commented = ('<title>x</title><style>' + _dark
                  + ':root[data-theme="light"]{'
                  + _EM_L + "".join(f"{n}:#fff;" for n in sorted(_shim_names)) + "}</style>"
                  + "<!-- " + _ctrl + " --><div>x</div>")
    case("a chrome block inside an HTML comment still gets a real control added",
         'id="chrome-theme"' in _doc_or_empty(_commented).split("</style>", 1)[-1])
    # ⛔ r3 R3-6 — bracket depth is per-rule. An unmatched `[` used to leave every later string
    # unblanked, re-enabling the prose-in-a-string false positive for the rest of the stylesheet.
    case("an unmatched [ does not disable value-string blanking for the rest of the sheet",
         vars_read_anywhere('.a{background:url(a[b.png)}.n::before{content:"var(--defect)"}') == set())

    # ── r3 ADVERSARIAL REVIEW: 2 Blocking, 1 High, 1 Medium — every one saying the same thing,
    # that a regex over HTML is not a parser. `css_of`/`markup_of` now use `html.parser`.
    _L_but = lambda s: (':root[data-theme="light"]{'
                        + _EM_L + "".join(f"{n}:#fff;" for n in sorted(_shim_names) if n != s) + "}")

    case("⛔ a newline ends a bad string, so the CSS after it is still read",
         not _composes("<title>x</title><style>" + _dark + _L_but("--structure-bg")
                       + '\n.bad{content:"unterminated\n}\n.c{background:var(--structure-bg)}'
                       + "</style><div class=\"c\">x</div>" + _ctrl))
    case("⛔ an UNQUOTED style= attribute is CSS the browser applies",
         not _composes("<title>x</title><style>" + _dark + _L_but("--structure-bg")
                       + "</style><div style=background:var(--structure-bg)>x</div>" + _ctrl))
    case("a <style> inside an ATTRIBUTE VALUE is not a stylesheet",
         _composes("<title>x</title><style>" + _dark + _L_but("--structure-bg") + "</style>"
                   + "<div data-example='<style>.c{background:var(--structure-bg)}</style>'>x</div>"
                   + _ctrl))
    case("...nor is one inside a <script> string literal",
         _composes("<title>x</title><style>" + _dark + _L_but("--structure-bg") + "</style>"
                   + '<script>const x = "<style>.c{background:var(--structure-bg)}</style>";'
                     "</script>" + _ctrl))
    case("a { inside an attribute-selector string is not a block opener",
         _composes("<title>x</title><style>" + _dark
                   + '@media (prefers-color-scheme: light){[data-x="{"]{color:red}}'
                   + ':root[data-theme="light"]{'
                   + _EM_L + "".join(f"{n}:#fff;" for n in sorted(_shim_names)) + "}"
                   + ".c{background:var(--structure-bg)}</style><div class=\"c\">x</div>" + _ctrl))

    # ⛔ r3 SELF-FUZZ of the hand-written scanner the r2 fold introduced. Each of these blanked the
    # rest of the stylesheet, so BOTH the palette and the reads came back empty and the guard
    # compared nothing with nothing and passed. A scan that could not read its subject is CANNOT
    # RUN, not a verdict.
    for _label, _tail in (
            ("an unterminated string", ':root[data-theme="light"]{--a:#fff;--b:"oops}'),
            ("a trailing backslash", ':root[data-theme="light"]{--a:#fff;--b:"x\\'),
            ("an unterminated comment", ':root[data-theme="light"]{--a:#fff} /* open')):
        case(f"⛔ {_label} is CANNOT RUN, not a quiet pass",
             not _composes("<title>x</title><style>" + _dark + _tail + "</style><div>x</div>"))
    case("...and well-formed CSS with a complete palette still composes",
         _composes("<title>x</title><style>" + _dark + ':root[data-theme="light"]{'
                   + _EM_L + "".join(f"{n}:#fff;" for n in sorted(_shim_names)) + "}</style><div>x</div>"))
    # ⚠ the gate must not depend on the palette PARSING or being non-empty — both were fail-opens.
    case("the live-control gate asks whether the blocks EXIST, not whether they parse",
         not _composes("<title>x</title><style>" + _dark
                       + ':root[data-theme="light"]{}.c{background:var(--card)}</style>'
                       + '<div class="c">x</div>' + _ctrl))

    # ⛔ r2 R2-3 residue — MEASURED: removing `SHIM` from `also_read` left the suite at 71/71,
    # because every other fixture's token is read by the CHROME too. `--good` is read by SHIM and
    # not by the chrome, so this case is the only thing standing between that argument and silence.
    case("⛔ a token read ONLY by the appended SHIM is still required",
         not _composes('<title>x</title><style>' + _dark
                       + ':root[data-theme="light"]{'
                       + _EM_L + "".join(f"{n}:#fff;" for n in sorted(_shim_names) if n != "--good") + "}"
                       + '</style><div>reads nothing of its own</div>' + _ctrl))

    # ── r2 ADVERSARIAL REVIEW: 2 Blocking, 2 High, 1 Medium. Every one was introduced BY r1's own
    # fixes, which is `portable-practices.md` §12 arriving exactly on schedule.
    _full_but = lambda skip: (':root[data-theme="light"]{'
                              + _EM_L + "".join(f"{n}:#fff;" for n in sorted(_shim_names) if n != skip) + "}")

    # Blocking — the counterexample to r1's argument for DELETING the has_control arm. An EMPTY
    # light block satisfies `missing_palettes` (the selector is present) and `assert_wired` (the
    # block exists) while declaring nothing, so the page shipped a real button and no light values.
    case("⛔ an EMPTY :root[data-theme=light]{} with a real control is refused",
         not _composes('<title>x</title><style>' + _dark
                       + ':root[data-theme="light"]{}.c{background:var(--card)}</style>'
                       + '<div class="c">x</div>' + _ctrl))
    # Blocking — the media stripper was a regex handling ONE level of nesting.
    # ⚠ THE :root SITS AFTER A SIBLING NESTED BLOCK, and that placement is the whole case (r3 R3-5).
    # With it inside the nested block, `depth += 1` -> `depth += 0` — i.e. exactly the one-level
    # regex this replaced — still passed 72/72, because any truncation removes the `:root` too. The
    # case proved the token was stripped; it did not prove DEPTH COUNTING, which is the property.
    case("⛔ a :root AFTER a nested block inside @media(scheme) is not coverage",
         not _composes('<title>x</title><style>' + _dark + _full_but("--structure-bg")
                       + "@media (prefers-color-scheme: light){@supports (display:grid)"
                         "{.a{color:red}} :root{--structure-bg:#fff}}"
                         ".c{background:var(--structure-bg)}</style>"
                       + '<div class="c">x</div>' + _ctrl))
    # High — a var() inside a CSS STRING is not a read. No browser resolves it.
    case("a var() inside a CSS string is not a use",
         _composes('<title>x</title><style>' + _dark + _full_but("--structure-bg")
                   + '.n::before{content:"var(--structure-bg)"}</style><div>x</div>' + _ctrl))
    # Medium — `/*` and `*/` inside string VALUES let the comment stripper eat a real declaration.
    case("a /* inside a CSS string does not erase the declarations after it",
         _composes('<title>x</title><style>' + _dark
                   + ':root[data-theme="light"]{--open:"/*";--structure-bg:#fff;--close:"*/";'
                   + _EM_L + "".join(f"{n}:#fff;" for n in sorted(_shim_names) if n != "--structure-bg")
                   + '}.c{background:var(--structure-bg)}</style><div class="c">x</div>' + _ctrl))
    # ⚠ and the ATTRIBUTE-SELECTOR string must survive the blanking, or light stops being
    # distinguishable from dark and every scan reads the wrong palette while looking green.
    case("blanking value strings leaves [data-theme=\"light\"] intact",
         "--y" in light_palette_tokens(':root[data-theme="light"]{--open:"/*";--y:#fff}'))

    # ⛔ r2 — THE r1 FIX OVER-CORRECTED, and this pins both edges of it. r1 F6 moved the scan from
    # `head` to the whole `content`, which swept in BODY PROSE: a page whose text merely said
    # "the shim supplies var(--x)", or that showed a CSS sample in `<pre><code>`, was refused for a
    # token it never uses — an explainer ABOUT backlog #102 could not be published. `css_of()` now
    # reads `<style>` bodies and `style=` attributes and nothing else.
    # ⚠ THE PROBE TOKEN MUST BE ONE NEITHER `SHIM` NOR THE CHROME READS, or the refusal comes from
    # `also_read` and the case proves nothing about prose. Measured: SHIM+chrome read 8 of the 11,
    # leaving --defect, --structure-bg, --structure-br. The first fixture written here used --card
    # and "failed" for that reason.
    _probe = "--defect"
    _partial_light = (':root[data-theme="light"]{'
                      + _EM_L + "".join(f"{n}:#fff;" for n in sorted(_shim_names) if n != _probe) + "}")

    def _with(tail: str) -> str:
        return ("<title>x</title><style>" + _dark + _partial_light + "</style>" + tail)

    case("prose that MENTIONS a token does not count as using it",
         _composes(_with(f"<p>the shim supplies var({_probe}) in dark mode</p>")))
    case("...nor does a CSS sample shown in a code block",
         _composes(_with(f"<pre><code>.c{{background:var({_probe})}}</code></pre>")))
    case("...but a second <style> that really uses it is still caught",
         not _composes(_with(f"<style>.c{{background:var({_probe})}}</style>")))
    case("...and so is an inline style= that really uses it",
         not _composes(_with(f'<div style="background:var({_probe})">x</div>')))

    # ⛔ r1 F7/M8 — a page that merely TALKS about the selectors is not a page that has them. This
    # is an explainer about backlog #102 itself, and it was refused with a message asserting it had
    # a working toggle. Without this case the `declares_light` gate can be deleted unnoticed.
    case("prose that MENTIONS the palette selectors is not a declared palette",
         _composes('<title>x</title><style>body{color:var(--ink);background:var(--bg)}'
                   '.c{background:var(--card)}</style>'
                   '<p>explains :root[data-theme="light"] and :root[data-theme="dark"]</p>'))

    # ⛔ r1 F2/F8 — THE `also_read` ARGUMENT WAS DEAD IN THE SUITE. Measured: replacing it with ""
    # left 60/60 passing, because every fixture's own CSS read the tokens it was testing. The
    # composer APPENDS a chrome bar that reads `--ink-soft` and `--rule`, and appends `SHIM`, which
    # reads `--bg`; a page can omit those from its light palette and never mention them itself.
    # This fixture reads NOTHING of its own, so the refusal can only come from `also_read`.
    case("⛔ a token read ONLY by the appended chrome/shim is still required",
         not _composes('<title>x</title><style>'
                       + ':root[data-theme="dark"]{--ink:#eee;--bg:#111;--ink-soft:#ccc}'
                       + ':root[data-theme="light"]{--ink:#111;--bg:#fff}'
                       + '</style><div>plain text, reads no custom property</div>'))

    # Blocking — `head` is only the text before the FIRST </style>. These reach the browser.
    case("⛔ a SECOND <style> block is seen by the guard",
         not _c("", "<style>.c{background:var(--card)}</style>"))
    case("⛔ an inline style= attribute is seen by the guard",
         not _c("", '<div style="background:var(--card)">x</div>'))
    # High — OS-dark + page-toggled-light is the measured failure path, and a block guarded by
    # `prefers-color-scheme: light` does not apply there, so it cannot count as coverage.
    case("⛔ a :root inside @media(prefers-color-scheme) does NOT cover a token",
         not _c("@media (prefers-color-scheme: light){:root{--card:#fff}}"
                ".c{background:var(--card)}"))
    # Medium — `has_control` is a substring search, so the id inside a comment claimed a live
    # toggle on a page with no button and emitted the wrong diagnosis.
    # ⚠ The property is the DIAGNOSIS, not the outcome. That page is refused anyway — by
    # `assert_wired`, correctly, because it has no dark palette — so asserting "it composes" would
    # be asserting something false. What the Medium finding was about is that the half-live guard
    # spoke FIRST and blamed a theme toggle the page does not have.
    _comment_page = ('<title>x</title><style>' + _light
                     + '/* id="chrome-theme" */.c{background:var(--card)}</style><div>no button</div>')
    case("a control id mentioned only in a CSS COMMENT does not draw the half-live diagnosis",
         "does not cover every token" not in _refusal_for(_comment_page))
    # Low — a `}` in a comment ended the shim scan early and returned the EMPTY set, which requires
    # nothing of anybody. Comments are stripped, and an empty parse is now CANNOT RUN.
    case("a brace inside a CSS comment does not truncate the shim scan",
         shim_dark_tokens("@media (prefers-color-scheme: dark) {\n html { /* } */ "
                          "--bg:#000; --ink:#fff; }\n}") == {"--bg", "--ink"})
    case("...and a shim that parses to ZERO tokens is CANNOT RUN, not a free pass",
         _raises_exit(lambda: shim_dark_tokens(
             "@media (prefers-color-scheme: dark) {\n html { }\n}")))

    case("the refusal names the tokens that are missing",
         "--card" in _refusal_text() and "1.03:1" in _refusal_text())

    # ── the shim must give a fragment that declares NOTHING a correct page in BOTH themes ───────
    # MEASURED 2026-08-24: a brief fragment that set no `body` background composed to a page with
    # `background: rgba(0,0,0,0)` and black text — the browser default white — while every card in
    # it was correctly dark. Two causes, both here: the shim declared `--bg: #ffffff` with NO dark
    # counterpart, and NOTHING ever applied `--bg` to the page. The reader saw a white page and
    # nothing errored. The three previous pages each happened to paint themselves, so the gap was
    # invisible until a fragment trusted the shim.
    case("shim declares dark defaults", "prefers-color-scheme: dark" in SHIM)
    case("shim's dark block redefines --bg", bool(
        re.search(r"prefers-color-scheme: dark.*?--bg\s*:", SHIM, re.S)))
    case("shim paints the page from --bg", bool(
        re.search(r"body[^{]*\{[^}]*background:\s*var\(--bg\)", SHIM)))
    # ⚠ SHIM is concatenated AFTER the fragment's CSS, so an ordinary `body{…}` rule here would
    # OVERRIDE every page that paints itself. `:where()` contributes zero specificity, so the
    # default is always losable — the one form that can be added without breaking existing pages.
    # ⛔ THE RULE ITSELF, NOT THE WORD — r8 CLAUDE MEDIUM (the ambient sweep). `:where(`
    # occurs FOUR times in SHIM, two of them inside SHIM's own CSS COMMENTS, so its presence
    # witnessed nothing; the conjunction's second half was doing all the work. The rule that
    # must survive is the zero-specificity paint rule over `html, body`, named whole.
    case("the paint rule is zero-specificity (:where), so a fragment still wins",
         bool(re.search(r":where\(\s*html\s*,\s*body\s*\)\s*\{[^}]*background:",
                        strip_css_comments(SHIM))))
    case("--bg is not self-referential", not re.search(r"--bg:\s*var\(\s*--bg", SHIM))

    # ── the shim must never define a custom property in terms of ITSELF ─────────────────────────
    # `--rule: var(--rule, #d3d9e2)` shipped for months. CSS makes a self-referential custom
    # property invalid at computed-value time — it does NOT fall back, it resolves to nothing — so
    # every `border: 1px solid var(--rule)` in the lifted tray was silently discarded. MEASURED
    # 2026-08-19: `#qbox` computed `border-style: none`. Nothing could have noticed, because a
    # missing hairline looks like a design choice. This case is the falsifier that was missing.
    self_refs = [m for m in re.findall(r"(--[\w-]+)\s*:\s*var\(\s*(--[\w-]+)", SHIM) if m[0] == m[1]]
    case("shim has no self-referential custom property", not self_refs)
    # `--rule` is the one name a content page may also define, and the shim is spliced AFTER the
    # page's CSS — so it must be declared at LOWER specificity to remain a default rather than an
    # override. `html` is 0,0,1; `:root` is 0,1,0.
    # ⛔ BOTH OCCURRENCES, r8 CLAUDE MEDIUM. `html { --rule:` appears twice — the light
    # block and the dark one — so severing either left the case green on the other. The
    # count is asserted, not the presence.
    case("shim declares --rule on `html`, not `:root`, in BOTH theme blocks",
         SHIM.count("html { --rule:") == 2)
    case("the :root block does not declare --rule", "--rule" not in SHIM.split("html {")[0])

    # ── headings must get a positioning context, or the heading ask-path silently dies ───────────
    # The tray appends an ABSOLUTELY positioned `.askbtn` to each heading. With no positioned
    # ancestor every one of them resolves against the initial containing block and lands on the
    # same point, stacked, with only the topmost clickable. MEASURED 2026-08-27: 29 of the 33
    # pages in ~/explainers carrying a tray had no such context; on one, 10 buttons occupied 4
    # distinct positions and 6 were unreachable.
    # It survived every "I drove both question paths" check because those call
    # `heading.querySelector('.askbtn').click()` — the HANDLER, never the AFFORDANCE. The check
    # that finds it is `document.elementFromPoint(centre) === button`.
    case("shim gives headings a positioning context", bool(
        re.search(r":where\([^)]*h2[^)]*\)\s*\{[^}]*position:\s*relative", SHIM)))
    # Must stay zero-specificity for the same reason as the paint rule: a fragment that positions
    # its own headings has to keep winning, since the shim is concatenated AFTER it.
    case("the heading rule is zero-specificity (:where)", bool(
        re.search(r":where\([^)]*h1[^)]*\)\s*\{[^}]*position:\s*relative", SHIM)))
    # …and it must actually reach the composed page, not merely exist in SHIM.
    case("composed doc carries the heading positioning rule", bool(
        re.search(r":where\([^)]*h2[^)]*\)\s*\{[^}]*position:\s*relative", doc)))
    # NOT a guard on the cascade — this one survives the self-reference mutation, so it proves only
    # that compose does not STRIP a content page's own --rule. The cascade itself is not testable
    # here (it needs a layout engine); it was verified in a real browser on 2026-08-19 by reading
    # the computed value of `--rule` and `#qbox`'s border on the served page.
    themed = "<title>x</title><style>:root{--rule:#abcdef}</style><div>hi</div>"
    case("compose preserves a content page's own --rule declaration",
         "--rule:#abcdef" in compose(themed, "T", css, markup, script))

    # ── assert_shimmed: an unresolvable var() must FAIL the compose, not ship a missing border ───
    case("referenced_vars ignores names that carry an inline fallback",
         referenced_vars("a{color:var(--x)}b{color:var(--y, #fff)}") == {"--x"})
    orphan = (
        "<style>#tray{border-top:2px solid var(--nobody-defines-this)}\n"
        "#qbox{c:3}\n.askbtn{d:4}\nbody{e:5}</style>"
        '<div id="tray"><div class="inner"><textarea id="qbox"></textarea></div></div>'
        "<script>fetch('/questions')</script>"
    )
    ocss, omk, osc = extract_tray(orphan)
    try:
        compose("<title>x</title><style>:root{--good:#0f0}</style><div>hi</div>", "T", ocss, omk, osc)
        case("compose REFUSES a tray var nothing defines", False)
    except SystemExit as e:
        case("compose REFUSES a tray var nothing defines", "--nobody-defines-this" in str(e))
    try:
        compose("<title>x</title><style>:root{--nobody-defines-this:#123}</style><div>hi</div>",
                "T", ocss, omk, osc)
        case("…unless the CONTENT page defines it", True)
    except SystemExit:
        case("…unless the CONTENT page defines it", False)
    # ⟳ 2026-10-06, the third subtraction. A name the TRAY declares and then spends is
    # defined — it was reported as defined by nobody until the term was added.
    # ⚠ ASSERTED ON `assert_shimmed` DIRECTLY, not through `compose`. The first draft of
    # this case fed a self-declaring `:root` rule through `compose`, and it FAILED — because
    # `extract_tray` lifts a fixed set of selectors and drops `:root`, so the declaration
    # never reached `tray_css` and the case was measuring extract_tray's filtering rather
    # than this rule. The real instance arrives by a different route: `text_style_css()` is
    # concatenated onto the chrome CSS directly, never lifted.
    # ⚠ `assert_shimmed` IS CALLED DIRECTLY AT EACH SITE, WITH LITERAL ARGUMENTS — not
    # through a helper. `check-fixture-variation` refused two successive drafts that routed
    # the calls through one wrapper: the guard reads the ARGUMENT EXPRESSIONS at each call
    # site, so a single `assert_shimmed(tray, content)` inside a helper is ONE value however
    # many different fixtures reach it. Varying the fixture behind a constant expression is
    # exactly the shape it exists to refuse, and it was right twice.
    try:
        assert_shimmed(":root{--own-role:#0a0}#tray{color:var(--own-role)}", "")
        case("assert_shimmed accepts a name the TRAY declares and spends", True)
    except SystemExit:
        case("assert_shimmed accepts a name the TRAY declares and spends", False)
    # THE FALSIFIER for that widening: declared-where-read must not become declared-nowhere.
    try:
        assert_shimmed("#tray{color:var(--nobody-declares-this)}", "/*no decls*/")
        case("…while a name declared NOWHERE is still refused", False)
    except SystemExit as e:
        case("…while a name declared NOWHERE is still refused",
             "--nobody-declares-this" in str(e))
    # content_css carries the resolution here — the same name, supplied by the PAGE.
    try:
        assert_shimmed("#tray{color:var(--page-supplies-this)}",
                       ":root{--page-supplies-this:#333}")
        case("…and a name only the CONTENT declares is accepted", True)
    except SystemExit:
        case("…and a name only the CONTENT declares is accepted", False)
    # ...and a content declaring something ELSE must not rescue it.
    try:
        assert_shimmed("#tray{color:var(--page-supplies-this)}",
                       ":root{--page-declares-the-wrong-one:#333}")
        case("…but a content declaring a DIFFERENT name does not rescue it", False)
    except SystemExit as e:
        case("…but a content declaring a DIFFERENT name does not rescue it",
             "--page-supplies-this" in str(e))
    # ⭐ THE REAL INSTANCE: the scheme declares its three roles and spends them in one block.
    try:
        assert_shimmed(page_chrome.text_style_css(), ":root{--ink:#111}")
        case("the text-style scheme's own three roles resolve", True)
    except SystemExit:
        case("the text-style scheme's own three roles resolve", False)
    case("…and its roles are genuinely declared, not merely referenced",
         {"--head", "--prose", "--emph"} <= declared_vars(page_chrome.text_style_css()))

    case("shim covers the names the real tray needs",
         {"--structure", "--structure-br", "--structure-bg", "--bg", "--good", "--defect"}
         <= declared_vars(SHIM))
    # ⭐ MEASURED 2026-10-06: 6 of the 21 recomposable pages declare no `--accent` and 8 no
    # `--em`, so the scheme resolves to nothing on a third of them unless the shim supplies
    # both. This is the case that makes "the switcher works on every page it ships to" a
    # measurement rather than a hope.
    case("…and the two tokens the text-style scheme SPENDS",
         set(page_chrome.TEXT_TOKENS) <= declared_vars(SHIM))

    case("has_tray rejects a page with no tray", not has_tray("<html><body>nope</body></html>"))

    try:
        extract_tray("<style>body{a:1}</style><div>no tray</div>")
        case("extract_tray raises when the tray is absent", False)
    except SystemExit:
        case("extract_tray raises when the tray is absent", True)

    try:
        compose("<div>no style block</div>", "T", css, markup, script)
        case("compose raises without a <style> block", False)
    except SystemExit:
        case("compose raises without a <style> block", True)

    with tempfile.TemporaryDirectory() as d:
        empty = pathlib.Path(d) / "explainers"
        empty.mkdir()
        try:
            find_source(None, root=empty)
            case("find_source raises on a directory with no tray page", False)
        except SystemExit:
            case("find_source raises on a directory with no tray page", True)
        try:
            find_source(None, root=pathlib.Path(d) / "missing")
            case("find_source raises on a missing directory", False)
        except SystemExit:
            case("find_source raises on a missing directory", True)

    bad = re.sub(r'<div id="tray".*?</div>\s*</div>', "", good, flags=re.S)
    try:
        extract_tray(bad)
        case("extract_tray raises when markup is missing but CSS is not", False)
    except SystemExit:
        case("extract_tray raises when markup is missing but CSS is not", True)

    # ── chrome_for: three branches, and the third is why this is a function ──────────
    # ⚠ Case 1 is the one that would be MOST visible if it broke: every wired generator's
    # page passes through here, so composing a second bar onto the dashboard is one line
    # away at all times.
    _ctl = page_chrome.theme_control()
    _pals = (f':root[data-theme="light"]{{--bg:#fff;--em:#2d4a7c}}'
             f':root[data-theme="dark"]{{--bg:#000;--em:#9db8e8}}')
    # ⚠ The fixture must be a GENUINELY wired fragment — script and all. The first
    # version of this case fed a bare button, which the tightened assert_wired now
    # refuses, and it was itself an example of the inert control being guarded against.
    _wired = (f"<style>{_pals}</style>{_ctl}"
              f'<span class="chrome-when">generated <time>t</time></span>'
              f"<script>{page_chrome.chrome_script()}</script>")
    _c1 = chrome_for(_wired, "t")
    # ⟳ 2026-10-18, r1. WAS `_c1 == ("", "", "")` — nothing at all. That conflated two
    # different things under "added": duplicate MARKUP (which is the defect — a second
    # control the script never binds) and the STYLESHEET the fragment's own control needs.
    # Returning no stylesheet is what shipped a finished page with a control and no chrome
    # CSS, measured at y=8423 of 8481. The property this case is for is UNCHANGED and is
    # now asserted exactly: no markup and no script are added, so no second control can
    # exist — while the stylesheet is supplied, because the control on the page needs it.
    # ── r4 BLOCKING: the consumer arm was DEAD on every path because the flag read
    # `compose`'s `css` PARAMETER — the Ask TRAY's css — instead of the local assigned from
    # `chrome_for` inside `compose`. 0 of 41 assert_wired calls ever saw True, and severing
    # the expression to the literal False left both suites green. `compose` derives the
    # chrome itself, so these fixtures pass the TRAY's css/markup/script like every other
    # case here; passing chrome_for's output into those slots duplicates the control and
    # measures the duplicate-id arm instead — which is how the first attempt at these cases
    # went red against correct code.
    _tok = "{--accent:#06c;--em:#c00;--fg:#111;--fg2:#444;--bg:#fff}"
    # ⟳ backlog #376 r1: the `--em` check now reads the VALUE on every page with a switcher, and
    # `#c00` on the dark fixture's `#111` is 3.21:1 — so the dark block gets the family's dark value.
    # ⟳ r2: the house format wants `--em` and `--bg` together in every palette block.
    _tok_dark = _tok.replace("--em:#c00", "--em:#9db8e8").replace("--bg:#fff", "--bg:#111")

    def _schemer_frag(consumer: str) -> str:
        """A fragment with the SWITCHER and no theme control, so `chrome_for` reaches the
        branch that emits `text_style_css()` ITSELF. The stylesheet can then only come from
        the composer, which is what makes this discriminate the right variable."""
        return ("<title>x</title><style>" + _dark + _full
                + ':root[data-theme="dark"]' + _tok_dark
                + ':root[data-theme="light"]' + _tok + ":root" + _tok
                + "body{color:var(--ink);background:var(--bg)}</style>"
                + page_chrome.text_style_control() + "<p>prose</p>" + consumer)

    case("⛔ a COMPOSER-supplied scoped stylesheet with no consumer is REFUSED",
         not _composes(_schemer_frag("")))
    case("...and the same page composes once something opts in",
         _composes(_schemer_frag('<div class="ex-body">p</div>')))

    def _own_chrome_frag(consumer: str) -> str:
        """A fragment that brings the scoped stylesheet AND its own theme control, so
        `chrome_for` takes the own-chrome branch and emits NO stylesheet. The sheet can then
        only come from the CONTENT — the half the first fix missed and a mutation exposed."""
        return ("<title>x</title><style>" + _dark + _full
                + ':root[data-theme="dark"]' + _tok_dark
                + ':root[data-theme="light"]' + _tok + ":root" + _tok
                + "body{color:var(--ink);background:var(--bg)}"
                + page_chrome.text_style_css() + page_chrome.chrome_css() + "</style>"
                + page_chrome.theme_control() + page_chrome.text_style_control()
                + '<span class="chrome-when">t</span>'
                + "<script>" + page_chrome.chrome_script() + "</script>"
                + "<p>prose</p>" + consumer)

    # ⚠ A PAIR, NOT ONE CASE — r4's point, and it is the ambient-pass shape otherwise. On its
    # own, "this composes" stays green both when the arm DELIBERATELY declines and when the
    # fixture is one the arm would never have refused anyway. The second case removes that
    # ambiguity by showing the SAME page IS refused once the caller fact is True, which
    # proves the first is green because of the caller fact alone and nothing else.
    _gap = _own_chrome_frag("")
    case("⛔ a fragment that dresses its OWN switcher composes — the composer emitted no "
         "scoped stylesheet, so this is NOT this guard's subject. A red here means someone "
         "tightened it: decide deliberately, do not 'fix' the fixture.",
         _composes(_gap))

    def _refused_when_told(page: str) -> bool:
        try:
            page_chrome.assert_wired(page, "gap-probe", scoped_css_emitted=True)
            return False
        except SystemExit:
            return True

    case("...and the SAME page IS refused once the caller says it emitted the stylesheet — "
         "so the case above is green because of the caller fact, not because the arm is dead",
         _refused_when_told(_doc_or_empty(_gap)))

    case("a fragment that ALREADY has working chrome gets no MARKUP and no SCRIPT added",
         (_c1[1], _c1[2]) == ("", ""))
    case("...but it DOES get the stylesheet its own control needs",
         _c1[0] == page_chrome.chrome_css())
    # ⟲ Codex High: the button ALONE used to satisfy this branch, composing an inert
    # control and no stamp. It is now refused rather than trusted.
    try:
        chrome_for(f"<style>{_pals}</style>{_ctl}", "t")
        case("an INERT control in a fragment is refused, not trusted", False)
    except SystemExit:
        case("an INERT control in a fragment is refused, not trusted", True)
    # ...and a wired fragment MISSING only the stamp gains one rather than losing it.
    _c1b = chrome_for(f"<style>{_pals}</style>{_ctl}"
                      f"<script>{page_chrome.chrome_script()}</script>", "t")
    case("a wired fragment with no stamp gains the stamp, not a second control",
         "chrome-when" in _c1b[1] and not page_chrome.has_control(_c1b[1]))
    _c2 = chrome_for(f"<style>{_pals}</style><p>no control</p>", "t")
    case("a fragment with both palettes gets the full bar", page_chrome.has_control(_c2[1]))
    case("...without a refresh button, since a composed brief has no generator to call",
         "chrome-refresh" not in _c2[1])
    # ⛔ THE BINDING CALL, NOT THE NAME — r8 CLAUDE MEDIUM. `chrome-theme` occurs four
    # times across this suite's strings. What must be present in the composer's script is
    # the call that BINDS the button, which is what r1 established when a script merely
    # MENTIONING the id passed this gate.
    case("...and a script that BINDS it, not one that mentions it",
         "document.getElementById('chrome-theme')" in _c2[2])
    # ⭐ The fail-silent this whole module exists to prevent, at the composer.
    _c3 = chrome_for("<style>body{color:#000}</style><p>no palettes</p>", "t")
    case("a fragment with NO data-theme palettes gets NO control", not page_chrome.has_control(_c3[1]))
    case("...but still gets the stamp, which is the half that always works",
         "chrome-when" in _c3[1])
    case("...and no dangling script for a button that is not there", _c3[2] == "")
    # ⛔ THE INVARIANT chrome_script DEPENDS ON, ACROSS ALL THREE BRANCHES: a bar that holds
    # something to PRESS is inside the slot the script observes. ⚠ And it is asserted here
    # rather than assumed because `.chrome` HAS FOUR PRODUCERS and only one of them is
    # `chrome_bar`: the two stamp-only returns above and the fragment's-own-chrome return
    # build the div by string concatenation, with no slot. That is correct only while they
    # emit no control. Measured 2026-10-18 over all 20 repo fragments: 2 composed pages
    # carry a control (both slotted), 18 are stamp-only. The day a stamp-only branch gains
    # a button, the script finds a control it cannot pin — backlog #300, from the other end.
    # ⛔ A FOURTH FIXTURE, AND ITS ABSENCE LET A MUTATION SURVIVE. `_wired` carries
    # `class="chrome-when"`, so branch 1 returns NO bar at all and its OTHER return — the
    # stamp bar for a fragment that brings its own control but no stamp — was exercised by
    # nothing. Measured 2026-10-19: reverting that return to an inline unslotted div left
    # the suite GREEN. The branch had a case; the case had no input that reached it.
    _c1b = chrome_for(f"<style>{_pals}</style>{_ctl}"
                      f"<script>{page_chrome.chrome_script()}</script>", "t")
    case("a fragment with its own control but NO stamp gets one, and it is slotted",
         f'class="{page_chrome.CHROME_SLOT_CLASS}"' in _c1b[1]
         and "chrome-when" in _c1b[1])
    for _lbl, _got in (("fragment's own chrome", _c1[1]),
                       ("own chrome, no stamp", _c1b[1]),
                       ("both palettes, full bar", _c2[1]),
                       ("no palettes, stamp only", _c3[1])):
        _holds = 'id="chrome-theme"' in _got or 'id="schemer"' in _got
        case(f"chrome_for({_lbl}): a bar with a control is inside the slot the script "
             f"observes — or it holds no control",
             (not _holds) or f'class="{page_chrome.CHROME_SLOT_CLASS}"' in _got)
        # ⟳ 2026-10-19, STRENGTHENED past the version above. r6 found a real page
        # (2026-10-05-topic-why-x-not-y) whose `.chrome` had NO slot, because the
        # stamp-only returns built the div inline. The weaker claim — "slotted IF it holds
        # a control" — was satisfied by that page and could not see it. EVERY bar this
        # function returns is now slotted, so a bar that LATER gains the switcher at
        # runtime has somewhere to be observed.
        case(f"chrome_for({_lbl}): EVERY bar it returns is slotted, control or not",
             (_got == "") or f'class="{page_chrome.CHROME_SLOT_CLASS}"' in _got)
    case("every branch renders the provenance it was given",
         all("2026-01-02 03:04" in chrome_for(f, "2026-01-02 03:04")[1]
             for f in (f"<style>{_pals}</style><p>x</p>",
                       "<style>body{color:#000}</style><p>x</p>")))

    # ── BACKLOG #376: THE TEXT-STYLE SWITCHER BY DEFAULT ─────────────────────────────
    # Every palette block a real fragment has — light default, OS-dark, both themes — each
    # declaring `PALETTE_GROUND` and `--em`, as the 2026-10-24 contract requires.
    _os_dark = ('@media (prefers-color-scheme: dark){:root:not([data-theme="light"])'
                '{--bg:#111;--em:#9db8e8}}')
    _all_blocks = ":root{--bg:#fff;" + _EM_L + "}" + _os_dark + _full

    def _sw(palette: str, body: str = "<h1>THE-TITLE</h1><p>THE-PROSE <b>b</b></p>") -> str:
        return ("<title>x</title><style>" + palette
                + "body{color:var(--ink);background:var(--bg)}</style>" + body)

    _plain = _doc_or_empty(_sw(_all_blocks))
    case("⭐ #376 FALSIFIER: a fragment with NO ex-body gets the text-style switcher, once, "
         "with all three buttons",
         _plain.count('id="schemer"') == 1
         and all(f'data-s="{v}"' in _plain for v, _ in page_chrome.TEXT_SCHEMES))
    case("...and the composer wraps the fragment's content in the class the switcher's CSS "
         "styles, so a press has something to restyle",
         page_chrome.has_text_consumer(_plain)
         and re.search(f'<div class="{COLUMN_CLASS} {page_chrome.TEXT_SCOPE_CLASS}">.*THE-TITLE.*THE-PROSE',
                       _plain, re.S) is not None)
    case("...and the text-style CSS on the page is the scoped stylesheet, keyed on that class",
         page_chrome.text_style_css() in _plain
         and f".{page_chrome.TEXT_SCOPE_CLASS} h1" in page_chrome.text_style_css())
    _opted = _doc_or_empty(_sw(_all_blocks, f'<div class="{page_chrome.TEXT_SCOPE_CLASS}">'
                                            "<h1>T</h1><p>p</p></div>"))
    case("a fragment that ALREADY opts in gets the switcher but no second scope around its own",
         _opted.count('id="schemer"') == 1
         and len(re.findall(rf'class="[^"]*{page_chrome.TEXT_SCOPE_CLASS}"', _opted)) == 1)
    # BACKLOG #1069. `_sw` styles its body with no width, so it is the fragment that sets no column.
    _COL = "{max-width:860px;margin:0 auto}"
    _IN_WRAP = '<div class="wrap"><h1>T</h1><p>prose</p></div>'

    def _columns(css: str, body: str = _IN_WRAP) -> int:
        """How many of the composer's columns the page gets: its class and its rule, counted together."""
        doc = _doc_or_empty(_sw(_all_blocks + css, body))
        n = len(re.findall(rf'<div class="{COLUMN_CLASS}[ "]', doc))
        return n if n == doc.count(COLUMN_CSS) else -1
    case("backlog #1069: a fragment that sets no column gets the composer's, once, class and rule", _columns("") == 1)
    case("backlog #1069: a fragment with its own switcher scope, or with no palettes, gets the column too",
         [f'<div class="{COLUMN_CLASS}">' in d and COLUMN_CSS in d for d in
          (_opted, _doc_or_empty("<title>x</title><style>body{color:#000}</style><p>x</p>"))] == [True, True])
    case("backlog #1069: a fragment whose text is in its own column gets no second one, however the rule names it",
         [_columns(c, b) for c, b in [
             (".wrap" + _COL, _IN_WRAP), ("div.wrap" + _COL, _IN_WRAP), (".x, .page > .wrap" + _COL, f'<div class="page">{_IN_WRAP}</div>'),
             ("#page" + _COL, '<div id="page"><h1>T</h1></div>'), ("main" + _COL, "<main><h1>T</h1></main>"),
             ("ARTICLE" + _COL, "<article><h1>T</h1></article>"), ("body" + _COL, _IN_WRAP), ("html" + _COL, _IN_WRAP),
             (".wrap{MAX-WIDTH:53rem!important;margin-inline:auto}", _IN_WRAP),
             (".wrap{max-width:70ch}.wrap{margin:2em auto 0}", _IN_WRAP),
             (".wrap{width:min(92vw,860px);margin-left:auto;margin-right:auto}", _IN_WRAP),
             ("/**/", '<div style="max-width:60ch;margin:auto"><h1>T</h1></div>')]] == [0] * 12)
    case("backlog #1069: a column that only an aside, a comment or a script is in is not the page's: the most text decides",
         [_columns(".fig" + _COL, '<h1>T</h1><p>long prose here</p><div class="fig">f</div>'),
          _columns(".fig" + _COL, '<p>f</p><div class="fig">long prose here</div>'),
          _columns(".wrap" + _COL, '<!-- <div class="wrap"> --><script>"<div class=wrap>long long</div>"</script><p>p</p>'),
          _columns(".fig" + _COL, '<br class="fig"><div class="fig">f</div><p>long prose</p>')] == [1, 0, 1, 1])
    case("backlog #1069: a rule for another element, tag and class apart, or in `@media` only, is no column",
         [_columns("main" + _COL), _columns("main.wrap" + _COL, "<main>m</main>" + _IN_WRAP), _columns(".wrap.x" + _COL),
          _columns("@media(max-width:600px){.wrap" + _COL + "}"),
          _columns("@media(min-width:1000px){.wrap" + _COL + "}")] == [1] * 5)
    _NOT = "{max-width:none}"
    _paged = [f'<div class="page">{mid}</div>' for mid in (_IN_WRAP, f"<section>{_IN_WRAP}</section>")]
    case("backlog #1069: a rule counts only where its whole selector does, and one that cannot be read whole gives no column",
         [_columns(c + _COL, b) for c, b in [
             (".missing .wrap", _IN_WRAP), (".page .wrap", _paged[1]), (".page > .wrap", _paged[1]),
             ("section > .wrap", _paged[1]), (".wrap .page", _paged[0]), (".page + .wrap", _paged[0]),
             (".wrap:hover", _IN_WRAP), (".wrap[title]", _IN_WRAP), ("body > .wrap", _IN_WRAP)]] == [1, 0, 1, 0, 1, 1, 1, 1, 1])
    case("backlog #1069: the rule that wins in the browser decides: importance, then the element's own style, ids, classes, tags, order",
         [_columns(c, b) for c, b in [
             (".wrap" + _COL + ".wrap" + _NOT, _IN_WRAP), (".wrap" + _NOT + ".wrap" + _COL, _IN_WRAP),
             ("div.wrap" + _NOT + ".wrap" + _COL, _IN_WRAP), (".wrap" + _COL + "div" + _NOT + "*{margin:0}", _IN_WRAP),
             (".wrap.a" + _COL + "#w" + _NOT, '<div class="wrap a" id="w">p</div>'),
             (".wrap{max-width:60ch!important;margin:0 auto}.wrap" + _NOT, _IN_WRAP),
             (".wrap{max-width:60ch!important;max-width:none;margin:0 auto}", _IN_WRAP),
             (".wrap" + _COL, '<div class="wrap" style="max-width:none">p</div>'),
             (".wrap" + _COL + ".wrap{width:100%}", _IN_WRAP), (".wrap" + _COL + ".wrap{margin-left:0}", _IN_WRAP)]]
         == [1, 0, 1, 0, 1, 0, 0, 1, 0, 1])
    case("backlog #1069: a rule that may apply on a wide screen can take the column away; one for paper or a small screen cannot",
         [_columns(".wrap" + _COL + c) for c in [
             "@media (min-width:1000px){.wrap" + _NOT + "}", "@media (max-width:1600px){.wrap" + _NOT + "}",
             "@media screen and (max-width: 900px){.wrap" + _NOT + "}", "@media (max-width:50em){.wrap" + _NOT + "}",
             "@media print{.wrap" + _NOT + "}", ".wrap:not(.x)" + _NOT, ".wrap::before" + _NOT, ".wrap:after" + _NOT]]
         == [1, 1, 0, 0, 0, 1, 0, 0])
    case("backlog #1069: text anywhere inside a template is not on the page",
         _columns(".wrap" + _COL, f"<template><div>{'long ' * 9}</div></template>{_IN_WRAP}") == 0)
    case("backlog #1069: half a column is none: no centring, centring up and down only, no width, or a share of the window",
         [_columns(".wrap{" + d + "}") for d in
          ("max-width:60ch", "max-width:60ch;margin:auto 0", "max-width:60ch;margin-top:auto", "margin:0 auto",
           "max-width:none;margin:0 auto", "max-width:92%;margin:0 auto", "width:90vw;margin:0 auto", "max-width:60ch;margin-left:auto",
           "max-width:60ch;margin:0 0 0 auto", "max-width:60ch;margin-inline:0 auto", "max-width:calc(100vw - 40px);margin:0 auto")]
         == [1] * 11)
    _own = _doc_or_empty(_schemer_frag(f'<div class="{page_chrome.TEXT_SCOPE_CLASS}">p</div>'))
    case("a fragment that brings its OWN switcher gets no second #schemer and no added scope",
         _own.count('id="schemer"') == 1
         and len(re.findall(rf'class="[^"]*{page_chrome.TEXT_SCOPE_CLASS}"', _own)) == 1)
    _stamp_only = _doc_or_empty("<title>x</title><style>body{color:#000}</style><p>x</p>")
    case("a fragment with NO theme palettes gets no switcher, and so no scope either",
         _stamp_only != "" and not page_chrome.has_text_consumer(_stamp_only)
         and 'id="schemer"' not in _stamp_only)
    # ⛔ THE TRAP, as decided: a palette block that leaves `--em` to the shim is REFUSED,
    # by name — never wrapped and shipped at 1.78:1, and never given a guessed value.
    _no_em_dark = (":root{--bg:#fff;" + _EM_L + "}" + _os_dark
                   + ':root[data-theme="dark"]{--ink:#eee;--bg:#111}' + _full[len(_dark):])
    _why = _refusal_for(_sw(_no_em_dark))
    case("⛔ a DARK theme block without --em is REFUSED, and the refusal names that block",
         "--em" in _why and ':root[data-theme="dark"]' in _why)
    _why_os = _refusal_for(_sw(":root{--bg:#fff;" + _EM_L + "}"
                               + '@media (prefers-color-scheme: dark){:root:not('
                               '[data-theme="light"]){--bg:#111}}' + _full))
    case("⛔ an OS-DARK @media block without --em is REFUSED too — the state the review "
         "measured at 1.78:1",
         "--em" in _why_os and "@media (prefers-color-scheme: dark)" in _why_os)
    case("...but a :root rule that is NOT a palette (the scheme's role block declares no "
         "--bg) is not asked for --em",
         _doc_or_empty(_sw(_all_blocks + "@media (min-width:1px){:root{--head:var(--accent)}}"))
         != "")
    case("⛔ theme palettes with NO block declaring the ground is CANNOT VERIFY, not a pass",
         "CANNOT VERIFY" in _refusal_for_fn(
             lambda: assert_em_in_every_palette(':root[data-theme="dark"]{--ink:#000}')))
    case("...while a complete canonical palette passes the check directly",
         _refusal_for_fn(lambda: assert_em_in_every_palette(
             ":root{--bg:#fff;--em:#2d4a7c}" + _os_dark
             + ':root[data-theme="dark"]{--bg:#000;--em:#9db8e8}')) == "")
    # ONE copy of the WCAG formula: `_contrast` asks `page_chrome.contrast_ratio`, so a stub
    # there is what it returns. A private copy of the formula here would answer 21.0 for black on
    # white whatever the stub says, so the stub returns a value no real pair can give.
    _real_ratio = page_chrome.contrast_ratio
    try:
        page_chrome.contrast_ratio = lambda fg, bg: 0.5
        # the module's `_contrast` (this body defines a local `_contrast` of its own further down)
        _asked = globals()["_contrast"]("#000000", "#ffffff")
    finally:
        page_chrome.contrast_ratio = _real_ratio
    case("the --em contrast asks page_chrome.contrast_ratio, the one copy of the formula",
         _asked == 0.5)

    # ── backlog #376 ROUND 1: every repro from both halves, each red on the code it was found in ──
    # The grammar is CLOSED: a form inside it is read exactly, a root-level form outside it that
    # declares the ground is REFUSED by name. Cases are named for the review finding they pin.
    _L_blk = _full[len(_dark):]                         # the light theme block, with --em
    _dark_no_em = ':root[data-theme="dark"]{--ink:#eee;--bg:#111}'

    def _msg(fragment: str) -> str:
        """The refusal text for a fragment, "" if it composes — ANY exception, so a mutation that
        lets a non-hex colour reach the contrast formula reddens a case instead of the run."""
        try:
            compose(fragment, "T", css, markup, script, "t")
            return ""
        except BaseException as exc:                    # noqa: BLE001 - the text is the subject
            return str(exc)

    _root_ok = ":root{--bg:#fff;" + _EM_L + "}"
    _xm1 = _msg(_sw(_root_ok + '@media (prefers-color-scheme: dark){:root:not([data-theme="light"])'
                    ',body{--bg:#111}}' + _full))
    case("⛔ r1 XM1: a palette in a selector list MIXED with `body` is refused by name, not skipped",
         "outside the canonical palette blocks" in _xm1 and ",body" in _xm1)
    case("...while `html,body{margin:0}`, a mixed list declaring no ground, is not refused",
         _msg(_sw(_all_blocks + "html,body{margin:0}")) == "")
    _xm2a = _msg(_sw(_root_ok + _os_dark + _L_blk
                     + ':root[data-theme="dark"]{--ink:#eee;--bg:#111;--tokens:{--em:#9db8e8}}'))
    case("⛔ r1 XM2: `--em` TEXT inside a block-valued custom property is refused, not read as a "
         "declaration", "block-valued custom property" in _xm2a)
    case("...and a block value BEFORE a real `--em` does not end the rule (r1 XM2, the other way)",
         _msg(_sw(_root_ok + _os_dark + _L_blk + ':root[data-theme="dark"]{--ink:#eee;--bg:#111;'
                  '--tokens:{foo:bar};--em:#9db8e8}')) == "")
    _xm3 = _msg(_sw(_root_ok + _os_dark + _L_blk + _dark_no_em,
                    page_chrome.text_style_control()
                    + f'<div class="{page_chrome.TEXT_SCOPE_CLASS}"><h1>T</h1><p>p</p></div>'))
    case("⛔ r1 XM3: a fragment bringing its OWN #schemer is checked too — a dark block without "
         "--em is refused", ':root[data-theme="dark"]: does not declare --em' in _xm3)
    _dark_with = lambda em: _root_ok + _os_dark + _L_blk + (
        ':root[data-theme="dark"]{--ink:#eee;--bg:#111;' + em + "}")
    case("⛔ r1 Xm4: the LIGHT --em in a dark block is refused on its contrast",
         "below 4.5:1" in _msg(_sw(_dark_with("--em:#2d4a7c"))))
    case("⛔ r1 Xm4: `--em:var(--x)` resolving to the block's own ground is refused",
         _msg(_sw(_dark_with("--em:var(--x);--x:#111"))) != "")
    _initial = _msg(_sw(_dark_with("--em:initial")))
    case("⛔ r1 Xm4: `--em:initial` is not a literal colour, refused naming the block",
         "`--em: initial` is not a literal colour" in _initial
         and ':root[data-theme="dark"]' in _initial)
    # ⟳ r3 SPLIT: round 2 FOLLOWED a block-local var() chain. A later rule can redefine the alias
    # after the block (r3 X1, 1.00:1), so a palette value is now a literal colour or refused.
    case("⟳ r3: a var() chain, even one that resolves inside its block, is refused — not literal",
         "`--em: var(--y)` is not a literal colour" in _msg(_sw(_dark_with("--em:var(--y);--y:#9db8e8"))))
    _cm3 = _msg(_sw('@import url("x.css");' + _root_ok + _os_dark + _L_blk + _dark_no_em))
    case("⛔ r1 Cm3: an `@import …;` before a palette is skipped, so the palette after it is read",
         ':root[data-theme="dark"]: does not declare --em' in _cm3)
    _cm4 = _msg(_sw(_all_blocks + ':root{--bg:#fbfaf7;--em:#2d4a7c;@media (prefers-color-scheme: '
                    'dark){&:not([data-theme="light"]){--bg:#000;--fg:#eee}}}'))
    case("⛔ r1 Cm4: CSS nesting inside a palette rule is refused by name, not read past",
         "CSS nesting inside a palette block" in _cm4)
    # ⟳ r2 REDESIGN: round 1 ACCEPTED the next three shapes (a split palette, a re-grounded
    # component, an `html,:root` list). The house format refuses each BY NAME — they are not
    # the canonical format, so refusing them is not a false refusal of it, and no real fragment
    # uses any of them (measured: 0 of 26).
    _split = _msg(_sw(":root{--bg:#fff}:root{" + _EM_L + "}" + _os_dark + _full))
    case("⟳ r2: a palette SPLIT over two `:root` rules is refused by name — each block declares "
         "both tokens", "does not declare --em" in _split and "does not declare --bg" in _split)
    case("⟳ r2: `:root .card{--bg}` is outside the canonical blocks, so it is refused by name",
         "outside the canonical palette blocks" in _msg(_sw(_all_blocks + ":root .card{--bg:#eee}")))
    _list = _refusal_for_fn(lambda: palette_blocks("html,:root{--bg:#fff;--em:#2d4a7c}"))
    try:
        _spaced = palette_blocks(':root[ data-theme = "dark" ]{--bg:#000;--em:#9db8e8}')
    except SystemExit:
        _spaced = []
    case("a canonical selector written with spaces is read as the canonical block itself",
         [b[-1].get("--em") for b in _spaced] == ["#9db8e8"])
    case("⟳ r2: an `html,:root` list is not a canonical block, so it is refused by name",
         "html,:root: declares a palette token outside" in _list)
    _where = _refusal_for_fn(lambda: assert_em_in_every_palette(":where(:root){--bg:#fff}"))
    case("⛔ r1 Cm5: `:where(:root)` is refused BY NAME, not reported as no palette found",
         ":where(:root): declares a palette token outside" in _where
         and "CANNOT VERIFY" not in _where)
    case("a palette inside `@layer` is refused by name — only the dark media query is a context",
         "@layer base :root[" in _msg(_sw(_all_blocks + "@layer base{" + _dark_no_em + "}")))
    case("an unquoted `html[data-theme=dark]` palette is refused by name, not silently skipped",
         "html[data-theme=dark]: declares a palette token outside"
         in _msg(_sw(_all_blocks + "html[data-theme=dark]{--bg:#111}")))

    # ── backlog #376 ROUND 2 (Codex, all four the CSS CASCADE) — each red at f88f10d0 ────────
    # The claim was narrowed to the house FORMAT; each repro is now outside it, or inside it and
    # checked exactly.
    _x1 = _msg(_sw(_all_blocks + ':root[data-theme="dark"]{--bg:#16151a;'
                   '--em:#16151a!important;--em:#9db8e8}'))
    case("⛔ r2 X1: `!important` on a palette token is refused by name (it would win at 1.00:1)",
         "`--em: #16151a!important` is not a literal colour" in _x1)
    _x1r = _msg(_sw(_all_blocks + ':root[data-theme="dark"]{--bg:#16151a;'
                    '--em:#9db8e8!important;--em:#16151a}'))
    case("...and the REVERSE order is refused as off-format (rule b), not falsely on a 1.00:1 "
         "contrast it never renders",
         "`--em: #9db8e8!important` is not a literal colour" in _x1r and "1.00:1" not in _x1r)
    _x2 = _msg(_sw(_all_blocks) + '<style>:root[ data-theme = "dark" ]'
               '{--bg:#16151a;--em:#16151a}</style>')
    case("⛔ r2 X2: whitespace inside the attribute selector does not hide a dark block — it IS "
         "the canonical block, and its 1.00:1 is refused", "1.00:1, below 4.5:1" in _x2)
    _x3 = _msg(_sw(_all_blocks) + '<style>@supports (display:grid){'
               ':root[data-theme="dark"]{--em:#16151a}}</style>')
    case("⛔ r2 X3: an `@supports` override of --em is outside the canonical blocks, refused by "
         "name", "@supports (display:grid) :root[" in _x3
         and "outside the canonical palette blocks" in _x3)
    # ⟳ r3 SPLIT — THE STATED BOUND, pinned so it cannot quietly widen or narrow. What the
    # browser paints (a body background, the shim's pressed `--em` winning a theme block) is
    # NOT this guard's subject; it is backlog #387's. These compose, and a red here means
    # someone moved rendered readability back into a text check: decide it, do not "fix" it.
    case("⟳ r3 bound: a body background is outside this guard (backlog #387), so it composes",
         _msg(_sw(_all_blocks + "body{background:#9db8e8}")) == "")
    case("⟳ r3 bound: the shim's pressed --em is not modelled (backlog #387), so a theme block "
         "that passes on its own pair composes",
         _msg(_sw(_root_ok + _os_dark + _L_blk
                  + ':root[data-theme="dark"]{--bg:#ffffff;--em:#000000}')) == "")
    case("a fragment in the canonical format, with the switcher, composes", _plain != "")

    # ── backlog #376 ROUND 3 (both halves) — each red at 201aa640 ──────────────────────────
    _alias = _msg(_sw(_all_blocks + ":root{--bg:#fff;--em:var(--x);--x:#123}:root{--x:#fff}"))
    case("⛔ r3 X1: a var() alias for --em, redefined by a LATER rule, is refused — not literal",
         "`--em: var(--x)` is not a literal colour" in _alias)
    _alias2 = _msg(_sw(_all_blocks + ":root{--bg:#fff;--em:var(--x);--x:#fff!important;--x:#123}"))
    case("⛔ r3 X1: ...and the alias whose own importance the reader dropped is refused too",
         "`--em: var(--x)` is not a literal colour" in _alias2)
    case("⛔ r3 X2: a canonical block in a SECOND <style> that really follows the shim composes "
         "(Chromium 16.15:1) — no per-state model to refuse it falsely",
         _msg(_sw(_all_blocks) + '<style>:root[data-theme="dark"]{--bg:#fff;--em:#123}</style>')
         == "")
    case("a palette token in a `style=` attribute is outside every rule, refused as stray",
         "outside any rule's top level" in _msg(_sw(_all_blocks, '<div style="--em:#000">x</div>')))
    # ⭐ EVERY REAL FRAGMENT STILL COMPOSES — the other half of the bet (no false refusal of the
    # format). Read from the repo, and an empty set is a failure, not a pass.
    # ⟳ explain wave 1, plan Task 9 (spec §8 Q7-A): split in two. The FIXTURE half writes its own fragments and
    # always runs; the REAL half keeps its name and assertion, and in a tree without this repository's pages it is
    # NOT RUN — never a pass. An existing directory with no fragment is still a FAILURE ("an empty set").
    def _compose_set(d: pathlib.Path) -> tuple[int, list[str]]:
        found = sorted(d.glob("*.fragment.html"))
        return len(found), [f.name for f in found if _msg(f.read_text(encoding="utf-8"))]

    # ⟳ S6 r1 (Codex C3 / Claude F1): the decision is "this is THIS repository" (`fixture_git.is_source_repository`),
    # never "a docs/explainers exists" — every consumer project has one now. Inside this repository an ABSENT or
    # EMPTY page set is a FAILURE; in a consumer project, whatever its own pages, the real half is NOT RUN.
    def _real_half(project: pathlib.Path) -> tuple[str, object]:
        """("not run", why) when `project` is not this repository; else ("ran", whether its docs/explainers holds
        some fragments — 20 or more — and 0 are refused)."""
        import fixture_git
        if not fixture_git.is_source_repository(project):
            return "not run", f"{project.name} is not this repository (it holds no {fixture_git.SOURCE_MARKER})"
        n, refused = _compose_set(project / "docs" / "explainers")
        return "ran", n >= 20 and refused == []

    with tempfile.TemporaryDirectory() as _fxd:
        _fx = pathlib.Path(_fxd)
        (_fx / "good").mkdir()
        (_fx / "bad").mkdir()
        (_fx / "good" / "2026-01-02-topic-invented.fragment.html").write_text(_sw(_all_blocks), encoding="utf-8")
        (_fx / "bad" / "2026-01-02-topic-refused.fragment.html").write_text(
            _sw(_all_blocks + ":root{--bg:#fff;--em:var(--x);--x:#123}:root{--x:#fff}"), encoding="utf-8")
        # Four projects: this repository (the marker) with 20 good fragments, with an EMPTY page set and with NO
        # page set; and a consumer (no marker) whose own page set would pass — it must be NOT RUN, not judged.
        import fixture_git
        for _p in ("ours", "ours-empty", "ours-absent"):
            (_fx / _p / fixture_git.SOURCE_MARKER).parent.mkdir(parents=True)
            (_fx / _p / fixture_git.SOURCE_MARKER).write_text("{}", encoding="utf-8")
        for _p in ("ours", "ours-empty", "foreign"):
            (_fx / _p / "docs" / "explainers").mkdir(parents=True, exist_ok=True)
        for _p in ("ours", "foreign"):
            for _i in range(20):
                (_fx / _p / "docs" / "explainers" / f"2026-01-{_i + 1:02d}-topic-x.fragment.html").write_text(
                    _sw(_all_blocks), encoding="utf-8")
        case("fixture (written by the suite): a canonical fragment composes and a refused one is named; in THIS "
             "repository 20 good fragments pass and an EMPTY or ABSENT page set is a failure, never a NOT RUN; a "
             "consumer project with its own passing pages is NOT RUN (explain wave 1 Task 9, S6 r1)",
             (_compose_set(_fx / "good"), _compose_set(_fx / "bad"), _real_half(_fx / "ours"),
              _real_half(_fx / "ours-empty"), _real_half(_fx / "ours-absent"), _real_half(_fx / "foreign")[0])
             == ((1, []), (1, ["2026-01-02-topic-refused.fragment.html"]), ("ran", True), ("ran", False),
                 ("ran", False), "not run"))
    _name = "every real fragment in docs/explainers/ composes — 0 refused, and there are some (26 on 2026-10-27)"
    _said, _ok = _real_half(pathlib.Path(__file__).resolve().parent.parent)
    if _said == "not run":
        import fixture_git
        fixture_git.not_run(_name, str(_ok))
    else:
        case(_name, bool(_ok))

    # ── BACKLOG #88: THE SOURCE MUST TRAVEL WITH THE PAGE ────────────────────
    # ⚠ DRIVES main() FOR REAL, and passes --out into a TEMP DIR on purpose.
    # The default root is `~/explainers` when the variable is unset, so a case that let the default
    # path apply would write into the READER'S LIVE ~/explainers/ — a self-test
    # that pollutes the artifact it is testing, which is the recorded
    # "an instrument that edits the repo corrupts its peers" defect one directory over.
    with tempfile.TemporaryDirectory() as _td:
        _d = pathlib.Path(_td)
        _frag = _d / "frag.html"
        # Comprehensibility suite Task 8: a NEW hand-written page declares its type (rule 1).
        _typed_good = '<meta name="page-type" content="topic">' + SUBJECT_LINE + good
        _frag.write_text(_typed_good, encoding="utf-8")
        _src = _d / "src.html"
        _src.write_text(good, encoding="utf-8")
        _page = _d / "2026-09-04-brief-x.html"
        _rc = main(["--content", str(_frag), "--slug", "x",
                    "--source", str(_src), "--out", str(_page)])
        _sib = _d / "2026-09-04-brief-x.fragment.html"
        case("composing writes the page", _rc == 0 and _page.is_file())
        case("...and the FRAGMENT lands beside it", _sib.is_file())
        # ⛔ THE PROPERTY, not the file's existence. The row's falsifier is that a
        # LATER session can answer in the page without hand-rebuilding the source,
        # which requires the sibling to be usable as `--content` — byte-identical
        # to what was composed from, not a re-extraction of the rendered page.
        case("...byte-identical to the fragment that built the page",
             _sib.read_text(encoding="utf-8") == _typed_good)
        # And it must actually re-compose: a fragment that no longer satisfies
        # `--content`'s contract would pass the two cases above and still be useless.
        _page2 = _d / "again.html"
        case("...and re-composing FROM the sibling produces a page with the tray",
             main(["--content", str(_sib), "--slug", "x", "--source", str(_src),
                   "--out", str(_page2)]) == 0 and has_tray(_page2.read_text(encoding="utf-8")))

    # ── BACKLOG #106: COMPOSING IS IDEMPOTENT ────────────────────────────────
    # THE ROW'S OWN FALSIFIER, verbatim: "recompose any page twice from an unchanged
    # fragment and diff the two outputs; if they differ, it is open."
    #
    # ⚠ MEASURED 2026-09-10 before the fix, under a redirected HOME: five recomposes from a
    # BYTE-IDENTICAL fragment grew the page 1,357,682 → 1,363,742 bytes — **+1,515 every
    # run, forever**. ⛔ THE CONTROL REFUTED THE ROW'S PREMISE: a chain in which no page
    # ever lifted from ITSELF grew at exactly the same +1,515/generation. Self-lift is the
    # fastest route to the next generation, not the cause — so NEITHER shape the row
    # proposed (an explicit `--source`, or excluding the output from the newest-scan) would
    # have removed a single byte.
    #
    # THE CAUSE is that `extract_tray` split rules on `([^{}]+\{[^{}]*\})`, in which every
    # character before a `{` counts as the selector — INCLUDING the preceding comment. SHIM's
    # `:where(h1,h2,h3,h4){position:relative}` is preceded by a comment that mentions
    # `.askbtn`, so the rule was lifted because of its DOCUMENTATION; `compose` then re-added
    # SHIM in full beside the lifted copy. +1,489 bytes of comment per generation, plus 17
    # for the `</body>\n</html>` pair that slicing the script to EOF carried along.
    #
    # LIVE CORPUS when this was written: 44 tray-bearing pages in ~/explainers, the worst at
    # generation 872. `goals.html` was 95.5% duplicate bytes — 1,291,862 of 1,353,043.
    _fixed_at = "2026-01-02 03:04"
    _gen1 = compose(content, "T", css, markup, script, _fixed_at)
    _c2, _m2, _s2 = extract_tray(_gen1)
    case("re-extracting a composed page returns the tray CSS unchanged", _c2 == css)
    case("...the tray markup unchanged", _m2 == markup)
    case("...and the tray script unchanged, with no </body> swept in", _s2 == script)
    # ── backlog #300's resting place, ON THE COMPOSED DOCUMENT ──────────────────────
    # ⛔ ASSERTED HERE AND NOT ONLY IN page_chrome. `place_bar` being correct proves nothing
    # about this path: the bar reached the reader at y=6445 BECAUSE of the line in `compose`
    # that appended it, and a unit-tested helper that `compose` stops calling is exactly the
    # between-two-tested-pieces gap this repository has measured three times. The subject is
    # the finished document.
    # ⚠ ITS OWN FRAGMENT, NOT `_schemer_frag`. The first version reused that helper and was
    # measured WRONG: the helper already emits `<p>prose</p>` before its `consumer`
    # argument, so `.index("<p>prose</p>")` found the copy BEFORE the title and the case
    # failed while the code was right. Unique markers, in a known order, asked of a string
    # whose order I control.
    _ordered = compose("<title>x</title><style>" + _dark + _full
                       + ':root[data-theme="dark"]' + _tok_dark
                       + ':root[data-theme="light"]' + _tok + ":root" + _tok
                       + "body{color:var(--ink);background:var(--bg)}</style>"
                       + page_chrome.text_style_control()
                       + '<div class="ex-body"><h1>THE-TITLE</h1>'
                       + "<p>THE-PROSE</p></div>",
                       "t", "#tray{a:1}\n#qbox{b:2}\n.askbtn{c:3}", "", "")
    # ⛔ `title` IS WITNESSED, NOT MERELY VARIED — r8 CODEX LOW. Dropping it from
    # `KNOWN_UNVARIED` was lexically correct (cases pass "T" and "t"), but the reviewer
    # severed the interpolation — `<title>T</title>` hard-coded — and the suite stayed GREEN:
    # no case required the REQUESTED title to reach the document. A caller asking for
    # "Quarterly review" would have got "T" with every gate passing.
    _titled = compose("<title>x</title><style>" + _dark + _full
                      + ':root[data-theme="dark"]' + _tok_dark
                      + ':root[data-theme="light"]' + _tok + ":root" + _tok
                      + "body{color:var(--ink);background:var(--bg)}</style>"
                      + page_chrome.text_style_control()
                      + '<div class="ex-body"><h1>H</h1><p>p</p></div>',
                      "Quarterly review", "#tray{a:1}\n#qbox{b:2}\n.askbtn{c:3}", "", "")
    # ⛔ `generated_at` IS WITNESSED TOO — r8 CLAUDE LOW, and it is the SAME CLASS the
    # commit above just closed for `title`, in the SAME function, which I did not sweep.
    # Severing `chrome_for(content, generated_at)` to `chrome_for(content, "")` left
    # 151/151 AND 223/223 green: the stamp a reader uses to tell a stale page from a current
    # one could have been blank on every composed page with every gate passing.
    # ⚠ I then swept every parameter of the fourteen functions this branch touched and this
    # was the ONLY survivor, which is the check I should have run when I fixed `title`.
    _stamped = compose("<title>x</title><style>" + _dark + _full
                       + ':root[data-theme="dark"]' + _tok_dark
                       + ':root[data-theme="light"]' + _tok + ":root" + _tok
                       + "body{color:var(--ink);background:var(--bg)}</style>"
                       + page_chrome.text_style_control()
                       + '<div class="ex-body"><h1>H</h1><p>p</p></div>',
                       "t", "#tray{a:1}\n#qbox{b:2}\n.askbtn{c:3}", "", "",
                       "2026-03-04 05:06")
    case("the generated-at moment reaches the composed page's stamp",
         "2026-03-04 05:06" in _stamped)
    case("...and a different moment gives a different document, so the stamp is not a "
         "constant a reader cannot trust",
         _stamped != compose("<title>x</title><style>" + _dark + _full
                             + ':root[data-theme="dark"]' + _tok_dark
                             + ':root[data-theme="light"]' + _tok + ":root" + _tok
                             + "body{color:var(--ink);background:var(--bg)}</style>"
                             + page_chrome.text_style_control()
                             + '<div class="ex-body"><h1>H</h1><p>p</p></div>',
                             "t", "#tray{a:1}\n#qbox{b:2}\n.askbtn{c:3}", "", "",
                             "2026-11-12 13:14"))
    case("the requested title reaches the document's <title>, not a placeholder",
         "<title>Quarterly review</title>" in _titled)
    # backlog #958: a title is TEXT. Read back as a browser reads a <title>: its raw text, references decoded.
    _asked958 = 'a < b & "c" &lt; &copy; </title><b>bold</b>'
    _got958 = re.findall(r"<title>(.*?)</title>",
                         compose("<title>x</title><style>:root{--nobody-defines-this:#123}</style><p>p</p>", _asked958,
                                 ocss, omk, osc), re.S)
    case("backlog #958: a title holding <, & and quotes reaches the page as text, and reads back as it was asked",
         [html_unescape(t) for t in _got958] == [_asked958] and "<" not in _got958[0], repr(_got958))
    case("...and a different request gives a different document",
         _titled != compose("<title>x</title><style>" + _dark + _full
                            + ':root[data-theme="dark"]' + _tok_dark
                            + ':root[data-theme="light"]' + _tok + ":root" + _tok
                            + "body{color:var(--ink);background:var(--bg)}</style>"
                            + page_chrome.text_style_control()
                            + '<div class="ex-body"><h1>H</h1><p>p</p></div>',
                            "Annual review", "#tray{a:1}\n#qbox{b:2}\n.askbtn{c:3}", "", ""))
    case("the composed document carries the bar UNDER the title, not at the end "
         "(backlog #300: it was the last child of <body> at y=6445 of 6475)",
         _ordered.index("THE-TITLE")
         < _ordered.index('class="chrome-slot"')
         < _ordered.index("THE-PROSE"))
    case("...exactly once, because a second copy is inert — getElementById binds the FIRST",
         _ordered.count('class="chrome-slot"') == 1
         and _ordered.count('id="chrome-theme"') == 1)
    case("...and the chrome script still follows the bar it binds",
         _ordered.index('class="chrome-slot"') < _ordered.index(page_chrome.CHROME_SCRIPT_MARK))
    case("⭐ composing twice from an unchanged fragment is BYTE-IDENTICAL",
         compose(content, "T", _c2, _m2, _s2, _fixed_at) == _gen1)

    # The precise defect: a rule selected by what its COMMENT says.
    _commented = (
        "<style>/* the tray appends an absolutely positioned .askbtn to each heading */\n"
        "h2{position:relative}\n#tray{a:1}\n#qbox{b:2}</style>"
        '<div id="tray"><div class="inner"><textarea id="qbox"></textarea></div></div>'
        "<script>fetch('/questions')</script>"
    )
    _ccss, _, _ = extract_tray(_commented)
    case("a rule is NOT lifted because its comment names a tray selector",
         "position:relative" not in _ccss)
    case("...while a rule its SELECTOR names still is",
         "#tray{a:1}" in _ccss and "#qbox{b:2}" in _ccss)

    # ⭐ AN ALREADY-ACCUMULATED PAGE MUST CLEAN UP IN ONE PASS. A fix that shed one copy per
    # recompose would need 872 recomposes to repair `backlog-table.html`, which is the same
    # as not fixing it. Fixture built the way the defect builds one: repeated commented
    # rules in the style, stacked closing pairs at the tail.
    # ⚠ THE END MARKER IS REMOVED, or this fixture would take the marker path and the case
    # would pass without ever running `_selector_scan` — green for the wrong reason, which
    # is the failure the previous branch spent a round on. A pre-#106 page has no end marker.
    _junk = ("/* the tray appends an absolutely positioned .askbtn to each heading */\n"
             ":where(h1,h2,h3,h4){position:relative}\n") * 3
    _legacy = _gen1.replace(TRAY_END, "").replace("<style>", "<style>" + _junk, 1)
    _legacy = _legacy.replace("\n</body>\n</html>\n", "\n</body>\n</html>\n" * 4)
    case("the legacy fixture really is unmarked, so the scan is what runs",
         TRAY_END not in _legacy and TRAY_BEGIN in _legacy)
    _lcss, _, _lscript = extract_tray(_legacy)
    case("a page carrying 3 generations of junk extracts the SAME css as a clean one",
         _lcss == css)
    case("...and the same script, leaving 4 stacked </body></html> pairs behind",
         _lscript == script)
    # ⭐ Convergence in ONE pass. `backlog-table.html` carried 109 copies of three rules;
    # shedding one per recompose would have needed 872 runs to repair it.
    _dup = _legacy.replace("#tray{a:1}", "#tray{a:1}\n#tray{a:1}\n#tray{a:1}", 1)
    case("...and repeated rules collapse to ONE copy in a single pass",
         extract_tray(_dup)[0] == css)
    # ⭐ WHICH copy survives is load-bearing, and a fixture of ADJACENT duplicates cannot
    # tell the two policies apart — both leave the same order. This one separates them: with
    # `.askbtn` between the copies, keeping the FIRST moves `#tray` ahead of it and reorders
    # the cascade; keeping the LAST leaves every rule where it already won.
    _order = ("<style>#tray{a:1}\n.askbtn{c:3}\n#tray{a:1}\n#qbox{b:2}</style>"
              '<div id="tray"><div class="inner"><textarea id="qbox"></textarea></div></div>'
              "<script>fetch('/questions')</script>")
    case("de-duplication keeps the LAST copy, so cascade order survives",
         extract_tray(_order)[0] == ".askbtn{c:3}\n#tray{a:1}\n#qbox{b:2}")

    # ── r1 CODEX (Medium): A PAGE-SPECIFIC OVERRIDE MUST NOT MIGRATE INTO THE TRAY ──────────
    # THE REVIEWER'S FALSIFIER, verbatim: "recompose a legacy begin-only source that contains
    # the `gen-backlog-page.py` `#tray #qbox` rules; the newly marked tray region should not
    # contain those three `#tray #qbox*` selectors, while a backlog page's own fragment should
    # still contain them outside the tray markers."
    # ⚠ Premise verified on the live corpus BEFORE acting, not taken on the reviewer's word:
    # `~/explainers/goals.html` has 867 begin markers, ZERO end markers — so it takes the scan
    # path — and 315 `#tray #qbox` occurrences.
    # Without the fix the override is lifted once and FROZEN between the new markers, then
    # inherited by every page later composed from this one: the stated boundary handed exactly
    # the pollution it exists to exclude.
    _OVERRIDE = "#tray #qbox{color:var(--ink)}"
    _frag_o = ("<title>x</title><style>:root{--good:#0f0}\n" + _OVERRIDE
               + "</style><div>hello</div>")
    _legacy_src = compose(_frag_o, "T", css + "\n" + _OVERRIDE, markup, script,
                          _fixed_at).replace(TRAY_END, "")
    case("the fixture is genuinely begin-only, so the SCAN is what runs",
         TRAY_BEGIN in _legacy_src and TRAY_END not in _legacy_src)
    _mcss, _, _ = extract_tray(_legacy_src, css_of(_frag_o))
    case("a page-specific #tray override does not migrate into the tray",
         _OVERRIDE not in _mcss)
    case("...while every genuine tray rule still does", _mcss == css)
    _migrated = compose(_frag_o, "T", _mcss, markup, script, _fixed_at)
    case("...so the marked region of the recomposed page is free of it",
         _OVERRIDE not in _migrated.split(TRAY_BEGIN, 1)[1].split(TRAY_END, 1)[0])
    case("...and the page still carries it once, from its own fragment",
         _migrated.count(_OVERRIDE) == 1)

    # ── r1 CLAUDE (B1, Blocking): THE MARKER PATH STAYS VERBATIM ────────────────────────────
    # ⛔ THE BRANCH THIS PINS RAN ZERO TIMES. The reviewer instrumented the 109-case suite:
    # `MARKER × fragment-declares-tray-rules` was executed by NO case, and reverting the
    # subtraction to the scan path only left the suite 109/109 GREEN. The rule was right and the
    # POPULATION was wrong (§21) — which is exactly how the Blocking got in unnoticed.
    #
    # The first fix rebuilt the region from `"\n".join(kept)`, discarding anything `_tray_rules`
    # does not select. MEASURED on the real tray: FOUR of eight ids/classes in the tray's own
    # markup (`sendbtn`, `closebtn`, `trow`, `in`) are outside the selector regex, and an
    # `@media` wrapper was flattened to an unconditional rule — which is worse than deleting it,
    # because it still looks correct. `#tray{a:1}\n@media (max-width:40rem){#tray{width:100%}}`
    # came back as `#tray{a:1}\n#tray{width:100%}`.
    _exotic = ("#tray{a:1}\n#sendbtn{background:#369;color:#fff}\n"
               "@media (max-width:40rem){#tray{width:100%}}\n#qbox{b:2}")
    _m1 = compose(_frag_o, "T", _exotic + "\n" + _OVERRIDE, markup, script, _fixed_at)
    _mcss1, _, _ = extract_tray(_m1, css_of(_frag_o))
    # ⭐ THE WHOLE CONTRACT IN ONE ASSERTION: byte-for-byte, with a fragment that DOES declare a
    # tray override — the exact input both Blockings needed.
    case("a marked region comes back VERBATIM even when the fragment overrides the tray",
         _mcss1 == _exotic + "\n" + _OVERRIDE)
    case("...so a tray rule outside the selector regex survives",
         "#sendbtn{background:#369;color:#fff}" in _mcss1)
    case("...and an @media wrapper is not flattened to an unconditional rule",
         "@media (max-width:40rem){#tray{width:100%}}" in _mcss1)
    _g2 = compose(_frag_o, "T", _mcss1, markup, script, _fixed_at)
    case("...and a tray carrying those rules still composes twice byte-identically",
         compose(_frag_o, "T", extract_tray(_g2, css_of(_frag_o))[0], markup, script,
                 _fixed_at) == _g2)
    # ── r1 CLAUDE (M1): THE **END** MARKER IS ALSO READ WITH `rfind`, AND NOTHING PINNED IT ──
    # The begin marker had a case AND a manifest entry; the end marker had neither, though both
    # were chosen in the same expression. A fragment quoting `TRAY_END` — a page explaining this
    # very script — puts an earlier occurrence in `head`, so `find` would return it,
    # `marked_end < begin`, and the page silently falls back to `_selector_scan` forever.
    # ⚠ THE OBVIOUS FIXTURE DOES NOT BITE: with the subtraction in place both paths agree on a
    # plain tray, so the case would pass under the mutation. It needs a tray the SCAN would
    # damage — which is what `_exotic` is for. This is the "case that passes for the wrong
    # reason" check applied before writing the case rather than after.
    _quotes_end = ("<title>x</title><style>:root{--good:#0f0}\n"
                   "/* a page quoting " + TRAY_END + " while explaining it */\n"
                   "p{color:red}</style><div>hi</div>")
    _qe1 = compose(_quotes_end, "T", _exotic, markup, script, _fixed_at)
    case("a fragment quoting the END marker does not fall back to the lossy scan",
         "#sendbtn{background:#369;color:#fff}" in extract_tray(_qe1, css_of(_quotes_end))[0])

    # ⛔ THE ACCUMULATOR THE FIRST FIX MISSED, and it was missed because the repro fragment
    # was too clean. `gen-backlog-page.py:1480` deliberately emits `#tray #qbox{…}` into its
    # OWN fragment, to win the cascade over the lifted tray without editing lifted code. A
    # selector scan cannot tell that rule from the tray's own, so it was re-lifted every
    # generation: MEASURED on `backlog-table.html`, 109 copies of each of three rules —
    # 34,881 of the 46,476 bytes that survived the first fix.
    #
    # ⭐ The boundary is now STATED by `compose` and read back, rather than inferred from
    # selectors. `_selector_scan` remains only for pages composed before the markers existed.
    _override = ("<title>x</title><style>:root{--good:#0f0}\n"
                 "#tray #qbox{color:var(--ink)}</style><div>hello</div>")
    _o1 = compose(_override, "T", css, markup, script, _fixed_at)
    _oc, _om, _os = extract_tray(_o1)
    case("a fragment's OWN #tray rule is not lifted into the tray", _oc == css)
    case("...so composing twice is byte-identical for a real fragment too",
         compose(_override, "T", _oc, _om, _os, _fixed_at) == _o1)
    case("...and the fragment keeps its override, which is the cascade it asked for",
         _o1.count("#tray #qbox{color:var(--ink)}") == 1)

    # ⚠ A FRAGMENT MAY LEGITIMATELY CONTAIN THE MARKER TEXT — an explainer page about this
    # very script does, and one is composed roughly every week. The begin marker is therefore
    # read with `rfind`: the page's prose cannot swallow the shim into the tray region.
    _talks = ("<title>x</title><style>:root{--good:#0f0}\n"
              "/* an explainer quoting " + TRAY_BEGIN + " in its own stylesheet */\n"
              "p{color:red}</style><div>hello</div>")
    case("a fragment that quotes the begin marker does not swallow the shim",
         extract_tray(compose(_talks, "T", css, markup, script, _fixed_at))[0] == css)

    # The determinism half. Growth is gone above; this is about a page pinning its tray to
    # its own copy forever, which no upgrade could ever reach.
    with tempfile.TemporaryDirectory() as _td:
        _r = pathlib.Path(_td)
        (_r / "other.html").write_text(good, encoding="utf-8")
        _self = _r / "page.html"
        _self.write_text(good, encoding="utf-8")
        os.utime(_self, (2 ** 31, 2 ** 31))          # unambiguously the newest
        case("find_source picks the newest tray page", find_source(None, root=_r) == _self)
        case("...but never the page being written", find_source(None, root=_r, exclude=_self) != _self)

        # ⭐ AND main() ACTUALLY PASSES IT. The two cases above pin `find_source`; neither
        # would notice `main` calling it without `exclude`, which is the whole wiring. The
        # two pages carry DELIBERATELY DIFFERENT trays so the output says which one was used
        # — a case that only checked the exit code would pass either way.
        _self.write_text(good.replace("#tray{a:1}", "#tray{zz:9}"), encoding="utf-8")
        os.utime(_self, (2 ** 31, 2 ** 31))
        _frag = _r / "f.html"
        _frag.write_text(content, encoding="utf-8")
        _saved = os.environ.get("EXPLAINER_SERVE_ROOT")
        os.environ["EXPLAINER_SERVE_ROOT"] = str(_r)
        try:
            # A refusal is this case's FAILURE, not the suite's: caught, so the red names the case
            # (a composer ignoring EXPLAINER_SERVE_ROOT refuses here — explain wave 1 Task 10).
            _rc = main(["--content", str(_frag), "--slug", "z", "--out", str(_self)])
        except SystemExit as _e:
            _rc = f"refused: {_e}"
        finally:
            if _saved is None:
                os.environ.pop("EXPLAINER_SERVE_ROOT", None)
            else:
                os.environ["EXPLAINER_SERVE_ROOT"] = _saved
        _written = _self.read_text(encoding="utf-8")
        case("main lifts from the OTHER page, not the one it is overwriting",
             _rc == 0 and "#tray{a:1}" in _written and "#tray{zz:9}" not in _written)
        # ⛔ backlog #847 (Phase 6, candidate (c)): `--exclude` names the page the search skips, apart from `--out`.
        # goal-tree composes into a PRIVATE directory and renames the result over its served page, so its `--out` is
        # not the page to skip. Driven with `--out` OUTSIDE the root and `--exclude` naming the newest tray page:
        # the tray must come from the OTHER page (honouring only `--out` would lift the excluded page's own tray).
        _self.write_text(good.replace("#tray{a:1}", "#tray{zz:9}"), encoding="utf-8")
        os.utime(_self, (2 ** 31, 2 ** 31))
        with tempfile.TemporaryDirectory() as _elsewhere:
            _away = pathlib.Path(_elsewhere) / "composed.html"
            os.environ["EXPLAINER_SERVE_ROOT"] = str(_r)
            try:
                _rc_x = main(["--content", str(_frag), "--slug", "goal-tree", "--out", str(_away),
                              "--exclude", str(_self)])
            except SystemExit as _e:
                _rc_x = f"refused: {_e}"
            finally:
                if _saved is None:
                    os.environ.pop("EXPLAINER_SERVE_ROOT", None)
                else:
                    os.environ["EXPLAINER_SERVE_ROOT"] = _saved
            _away_text = _away.read_text(encoding="utf-8") if _away.is_file() else ""
        case("⛔ backlog #847: --exclude is honoured when --out is elsewhere (the tray comes from the OTHER page)",
             (_rc_x, "#tray{a:1}" in _away_text, "#tray{zz:9}" in _away_text) == (0, True, False))

    # ── BACKLOG #603: DECISION TAGS, LIKE A CONTRACT'S SIGNATURE LINES ───────────────────
    # The owner, 11-11 06:03: a decision on a page under review is marked AT THE SPOT, as a
    # yellow tag, with a total/remaining counter at the top — not a selection card. The
    # fragment marks one with `data-decision` (empty = open, a value = the answer given).
    # ⚠ TWO DISTINCT INPUTS for every derived number, so no case is satisfied by a constant
    # its own fixture supplies (memory: exercise the producer at two distinct inputs).
    _d3 = ("<title>x</title><style>:root{--good:#0f0}</style>"
           "<h1>Title</h1><p>intro</p>"
           "<p data-decision>Approve D1?</p>"
           "<p data-decision=\"Yes &lt;keep&gt; it\">Approve D2?</p>"
           "<p title='<b data-decision>' data-x=1>not one</p>"
           "<script>var s = '<p data-decision>';</script>"
           "<div data-decision=\"\">Approve D3?</div>")
    _dd3 = compose(_d3, "T", css, markup, script, _fixed_at)
    _tags3 = re.findall(r'<span class="ex-decision ex-decision-(open|done)"[^>]*>([^<]*)</span>', _dd3)
    case("603: decisions are tagged n of N in document order, and only real markup counts",
         [t[1].split(" — ")[0] for t in _tags3]
         == ["🟨 ✍ DECISION 1 of 3", "🟩 ✍ DECISION 2 of 3", "🟨 ✍ DECISION 3 of 3"])
    case("603: each tag sits AT its spot — right after the marked element opens",
         "<p data-decision><span class=\"ex-decision ex-decision-open\"" in _dd3
         and "<div data-decision=\"\"><span class=\"ex-decision ex-decision-open\"" in _dd3
         and _dd3.find("DECISION 1 of 3") < _dd3.find("Approve D1?")
         < _dd3.find("DECISION 2 of 3") < _dd3.find("Approve D2?"))
    case("603: an answered decision renders green WITH its answer, escaped",
         [t[0] for t in _tags3] == ["open", "done", "open"]
         and "🟩 ✍ DECISION 2 of 3 — ANSWERED: Yes &lt;keep&gt; it" in _dd3)
    _count3 = re.search(r'<div class="ex-decision-count[^"]*"[^>]*>(.*?)</div>', _dd3, re.S)
    _d2 = ("<title>x</title><style>:root{--good:#0f0}</style>"
           "<h1>Other</h1><p data-decision=\"no\">A?</p><p data-decision=\"yes\">B?</p>")
    _dd2 = compose(_d2, "T", css, markup, script, _fixed_at)
    _count2 = re.search(r'<div class="ex-decision-count[^"]*"[^>]*>(.*?)</div>', _dd2, re.S)
    _c3 = _count3.group(1) if _count3 else ""
    _c2 = _count2.group(1) if _count2 else ""
    case("603: the counter is DERIVED — total and remaining follow the tags, at two inputs",
         "<b>3</b> decisions" in _c3 and "<b>2</b> remaining" in _c3
         and "<b>2</b> decisions" in _c2 and "<b>0</b> remaining" in _c2)
    case("603: the counter links to the FIRST open decision, and each tag is a target",
         'href="#ex-decision-1"' in _c3 and 'id="ex-decision-1"' in _dd3
         and 'id="ex-decision-3"' in _dd3 and _c2 != "" and "href=" not in _c2)
    case("603: an all-answered counter turns green, an open one stays yellow",
         'class="ex-decision-count all-done"' in _dd2
         and 'class="ex-decision-count"' in _dd3)
    case("603: the counter is at the TOP — under the title, above every decision",
         -1 < _dd3.find("</h1>") < _dd3.find("ex-decision-count\"") < _dd3.find("intro")
         < _dd3.find("DECISION 1 of 3"))
    _dcss = globals().get("DECISION_CSS", "")
    # ── THE YES / NO / OTHER BUTTONS (owner 11-23 21:00) ── emitted on any page with a decision, an
    # all-answered one included (r4), never on a page with none; the script must PARSE, and RUN: under node, against
    # a stub DOM, a click on Yes must POST the tray's three-line shape with the tag's own label.
    # comp-suite Task 9: an untyped page carries DECISION_JS with the walk-gate marker removed (9.16).
    _js_tag = f"<script>{DECISION_JS.replace(globals().get('WALK_GATE_MARKER', '/*EX-WALK-GATE*/'), '')}</script>"
    # ⟳ r4 (Codex Minor): on an ALL-DONE page too, or its forget-at-load never runs.
    case("buttons: the pick script ships with any decision, all answered included, and not with none (r4)",
         _js_tag in _dd3 and _js_tag in _dd2 and _js_tag not in doc)
    import shutil as _sh, subprocess as _sp, json as _js, tempfile as _tf
    _node = _sh.which("node")
    if not _node:
        case("buttons: CANNOT RUN — no `node` on PATH, the pick script was NOT run", False)
    else:
        _harness = r"""
const vm = require('vm'); const src = require('fs').readFileSync(process.argv[2], 'utf8');
// A small LIVE DOM (r1, Claude F4): childNodes, siblings and textContent are computed from one tree,
// so the box the script inserts IS in its paragraph and a stale-stub pass is not possible.
function txt(t){ return {nodeType: 3, parentNode: null, textContent: String(t)}; }
function sib(n, elOnly){ const p = n.parentNode; if (!p) return null; const k = p.childNodes;
  for (let i = k.indexOf(n) + 1; i < k.length; i++) if (!elOnly || k[i].nodeType === 1) return k[i];
  return null; }
function match(n, sel){ return sel[0] === '.' ? n.classList.contains(sel.slice(1)) : n.tagName === sel.toUpperCase(); }
function el(tag, cls, kids){
  const e = {nodeType: 1, tagName: tag.toUpperCase(), childNodes: [], parentNode: null, handlers: {},
    id: '', className: cls || '', disabled: false, value: '', type: '', placeholder: '', attrs: {},
    getAttribute(a){ return Object.prototype.hasOwnProperty.call(e.attrs, a) ? e.attrs[a] : null; },
    get classList(){ return {contains: c => e.className.split(/\s+/).includes(c)}; },
    get textContent(){ return e.childNodes.map(n => n.textContent).join(''); },
    set textContent(v){ e.childNodes.forEach(n => { n.parentNode = null; }); e.childNodes = []; if (v !== '') e.appendChild(txt(v)); },
    set innerHTML(v){ e.childNodes.forEach(n => { n.parentNode = null; }); e.childNodes = []; },
    get innerHTML(){ return ''; },
    get nextSibling(){ return sib(e, false); }, get nextElementSibling(){ return sib(e, true); },
    appendChild(c){ return e.insertBefore(c, null); },
    insertBefore(c, ref){ if (c.parentNode) { const k = c.parentNode.childNodes; k.splice(k.indexOf(c), 1); }
      const i = ref ? e.childNodes.indexOf(ref) : -1;
      if (i < 0) e.childNodes.push(c); else e.childNodes.splice(i, 0, c); c.parentNode = e; return c; },
    addEventListener(t, f){ e.handlers[t] = f; }, focus(){},
    querySelectorAll(sel){ const out = [], ms = sel.split(',').map(x => x.trim());
      (function walk(n){ n.childNodes.forEach(k => { if (k.nodeType === 1) { if (ms.some(m => match(k, m))) out.push(k); walk(k); } }); })(e);
      return out; },
    querySelector(sel){ return e.querySelectorAll(sel)[0] || null; }};
  (kids || []).forEach(k => e.appendChild(typeof k === 'string' ? txt(k) : k));
  return e; }
const out_missing = [];
// ⟳ 11-24: the attributes `render_decisions` wrote on its option-declaring tags, read from ITS output (argv[3]).
const composed = JSON.parse(require('fs').readFileSync(process.argv[3], 'utf8'));
function tag(label, n, attrs){ const t = el('span', 'ex-decision ex-decision-open', ['\u{1F7E8} ✍ ' + label]);
  t.id = 'ex-decision-' + n; Object.assign(t.attrs, attrs || {}); return t; }
// ⟳ r3: an ANSWERED tag, as `render_decisions` writes it: `🟩 ✍ <name> — ANSWERED: <value>`.
function doneTag(label, n, ans){ const t = el('span', 'ex-decision ex-decision-done', ['\u{1F7E9} ✍ ' + label + ' — ANSWERED: ' + ans]);
  t.id = 'ex-decision-' + n; return t; }
// ⟳ r2 (Codex 2): the tray's heading loop, as every committed tray has it ("Hover-a-heading → ask
// button": createElement('button'), className 'askbtn', textContent 'ask', h.appendChild(b)) less its
// styles and listeners. It runs AFTER the pick script, as the composed page orders them.
function trayHeadings(body){ body.querySelectorAll('h2, h3').forEach(h => {
  const b = el('button', 'askbtn'); b.type = 'button'; b.textContent = 'ask'; h.appendChild(b); }); }
// comp-suite Task 9: `script` (optional) is a COMPOSED page's own pick script, read by path; `verdict` sets the
// global the served page's RELOAD_JS writes (`exApproval`), as the server's answer arriving would.
// ⟳ 2026-12-09 S3 r1 (X-H2, X-H3, CL-L5): the gate RE-READS `/_approval` at the send. That GET is answered by
// `server(v)` — a verdict text, or 'FAIL' to reject — and by default agrees with the page's own `exApproval`; it is
// counted in `gets`, never in `posts`. `clock(ms)` sets `performance.now()`, the time since the page loaded.
function page(protocol, kids, store, status, tray, script){
  const posts = [], gets = [], body = el('body', '', kids);
  let apAnswer = null, now = 0;
  const ctx = {location: {protocol, pathname: '/page.html'}, performance: {now: () => now},
    document: {querySelectorAll: s => body.querySelectorAll(s), createElement: t => el(t)},
    localStorage: {getItem: k => (k in store ? store[k] : null), setItem: (k, v) => { store[k] = String(v); },
      removeItem: k => { delete store[k]; }},
    navigator: {}, Promise, JSON, Math,
    fetch: (u, o) => { if (String(u).indexOf('/_approval') === 0) { gets.push(u);
        const v = apAnswer === null ? ctx.exApproval + ' docs/x.md' : apAnswer;
        return v === 'FAIL' ? Promise.reject(new Error('down'))
          : Promise.resolve({ok: true, text: () => Promise.resolve(v)}); }
      posts.push({u, body: JSON.parse(o.body)});
      return Promise.resolve(status ? {ok: false, status} : {ok: true}); }};
  vm.runInNewContext(script === undefined ? src : script, ctx);
  if (tray) trayHeadings(body);
  const boxes = body.querySelectorAll('.ex-pick');
  const labels = b => b.childNodes.map(c => c.tagName === 'INPUT' ? '<input>' : c.textContent);
  const click = (b, text) => { const x = b.childNodes.find(c => c.textContent.endsWith(text)); if (x) x.handlers.click(); else out_missing.push(text); };
  return {posts, gets, body, boxes, labels, click, verdict: v => { ctx.exApproval = v; },
    server: v => { apAnswer = v; }, clock: ms => { now = ms; }, search: q => { ctx.location.search = q; }};
}
const tick = () => new Promise(r => setTimeout(r, 0));
const key = (n, ev) => (n && n.handlers.keydown) ? n.handlers.keydown(ev) : out_missing.push('keydown');
const out = {};
(async () => {
  const store = {};
  // S1 — four decisions on ONE page: bare siblings, a bold lead, a heading, two unbolded `.rec`s.
  const h3 = el('h3', '', [tag('Q1\n  choice — DECISION 3 of 4', 3), 'Head?']);
  const a = page('http:', [
    el('p', '', [tag('4.1 — DECISION 1 of 4', 1), ' Keep  it? ']),
    el('p', '', [tag('D7 — DECISION 2 of 4', 2), ' Ship\n it?']),
    el('p', 'rec', [el('b', '', ['Recommended:  new child.']), ' Because it is.']),
    h3,
    el('p', 'rec', ['Recommend: yes. It puts your four ', el('b', '', ['named']), ' features first, at 13.25 h.']),
    el('p', '', [tag('DECISION 4 of 4', 4), 'Deadline?']),
    el('p', 'rec', ['Recommend: yes, because ', el('b', '', ['the deadline']), ' matters.'])], store);
  out.s1_labels = a.boxes.map(a.labels);
  out.s1_heading_text = h3.textContent;
  out.s1_box3_parent = a.boxes[2].parentNode.tagName;
  out.s1_box3_next = h3.nextElementSibling === a.boxes[2];
  a.click(a.boxes[0], 'Yes'); out.s1_busy = a.boxes[0].childNodes.filter(c => c.tagName === 'BUTTON').map(c => c.disabled);
  a.click(a.boxes[0], 'Yes');                         // a double click
  a.click(a.boxes[2], 'Yes'); a.click(a.boxes[3], 'deadline matters');
  await tick(); await tick();
  out.s1_posts = a.posts; out.s1_after = a.labels(a.boxes[0]); out.s1_store = Object.assign({}, store);
  // S2 — the SAME browser, the page recomposed: a new decision 1 above the one answered.
  const b = page('http:', [el('p', '', [tag('DECISION 1 of 2', 1), 'Brand new?']),
                           el('p', '', [tag('4.1 — DECISION 2 of 2', 2), ' Keep  it? '])], store);
  out.s2_labels = b.boxes.map(b.labels);
  b.click(b.boxes[1], 'change');
  out.s2_changed = b.labels(b.boxes[1]); out.s2_store = Object.assign({}, store);
  // ⟳ r3 (Claude F4): `change` abandoned, then a reload — the answer sent is still shown.
  const b2 = page('http:', [el('p', '', [tag('DECISION 1 of 2', 1), 'Brand new?']),
                            el('p', '', [tag('4.1 — DECISION 2 of 2', 2), ' Keep  it? '])], store);
  out.s2_reload = b2.boxes.map(b2.labels);
  // S3 — the server says 400: nothing remembered, the buttons usable again.
  const s3store = {};
  const c = page('http:', [el('p', '', [tag('E \u2014 DECISION 1 of 1', 1), 'Fail?'])], s3store, 400);
  c.click(c.boxes[0], 'Yes'); await tick(); await tick();
  out.s3_labels = c.labels(c.boxes[0]); out.s3_disabled = c.boxes[0].childNodes.map(x => x.disabled);
  out.s3_posts = c.posts.length; out.s3_saved = Object.keys(s3store);
  // S4 — Other…: an IME Enter is not a send; Cancel comes back; Enter sends the trimmed text.
  const d = page('http:', [el('p', '', [tag('O — DECISION 1 of 1', 1), 'Other?'])], {});
  d.click(d.boxes[0], 'Other…'); out.s4_other = d.labels(d.boxes[0]);
  const inp = d.boxes[0].childNodes[0]; inp.value = 'maybe';
  key(inp, {key: 'Enter', isComposing: true, keyCode: 229}); await tick();
  out.s4_ime_posts = d.posts.length;
  d.click(d.boxes[0], 'Cancel'); out.s4_cancel = d.labels(d.boxes[0]);
  d.click(d.boxes[0], 'Other…'); const inp2 = d.boxes[0].childNodes[0]; inp2.value = '  later  ';
  key(inp2, {key: 'Enter', isComposing: false, keyCode: 13}); await tick(); await tick();
  out.s4_posts = d.posts.map(p => p.body.text);
  // S5 — opened from a file: nothing is POSTed.
  const f = page('file:', [el('p', '', [tag('X — DECISION 1 of 1', 1), 'File?'])], {});
  f.click(f.boxes[0], 'Yes'); await tick(); out.s5_posts = f.posts.length;
  // S6 (r2, Codex 1+2) — the tray runs too. Two unlabelled decisions; two whose questions differ only
  // after character 400; a heading decision. Answer the first of each, reload. (⟳ r4: decisions 1 and 2
  // were identical twins; twins are now refused at compose time, so 2 asks its own question.)
  const long = 'L' + 'x'.repeat(420);
  const s6 = () => [el('p', '', [tag('DECISION 1 of 5', 1), 'Same?']),
    el('p', '', [tag('DECISION 2 of 5', 2), 'Same too?']),
    el('p', '', [tag('DECISION 3 of 5', 3), long + 'A']),
    el('p', '', [tag('DECISION 4 of 5', 4), long + 'B']),
    el('h2', '', [tag('H — DECISION 5 of 5', 5), 'Heading q?'])];
  const s6store = {};
  const g = page('http:', s6(), s6store, 0, true);
  g.click(g.boxes[0], 'Yes'); g.click(g.boxes[2], 'Yes'); g.click(g.boxes[4], 'Yes');
  await tick(); await tick();
  out.s6_posts = g.posts.map(p => p.body.text); out.s6_keys = Object.keys(s6store);
  // The reload is a RECOMPOSE that swapped 3 and 4: only the full-question hash keeps A's answer on A.
  const s6r = s6(); [s6r[2], s6r[3]] = [s6r[3], s6r[2]];
  const g2 = page('http:', s6r, s6store, 0, true);
  out.s6_reload = g2.boxes.map(b => g2.labels(b)[0]);
  // S7 (r4, Codex BLOCKER) — a page with NO twins (twins are refused at compose time): one question under
  // two labels, and a done decision. Each card's key is its BASE key — no occurrence suffix of any kind.
  const s7 = {}, h = page('http:', [el('p', '', [tag('D9 — DECISION 1 of 3', 1), ' Ship? ']),
    el('p', '', [tag('DECISION 2 of 3', 2), 'Ship?']),
    el('p', '', [doneTag('D9 — DECISION 3 of 3', 3, 'no'), 'Later?'])], s7);
  out.s7_tag_keys = h.body.querySelectorAll('.ex-decision').map(t => t.exKey);
  h.click(h.boxes[0], 'Yes'); h.click(h.boxes[1], 'No'); await tick(); await tick();
  out.s7_store = s7;
  // S8 (r3, Claude F2) — answered, recorded (done at load), then RE-OPENED with the same label and question.
  const s8 = {}, rq = done => [el('p', '', [done ? doneTag('R — DECISION 1 of 1', 1, 'yes') : tag('R — DECISION 1 of 1', 1), 'Approve?'])];
  const m = page('http:', rq(false), s8); m.click(m.boxes[0], 'Yes'); await tick(); await tick();
  out.s8_sent = Object.keys(s8).length;
  page('http:', rq(true), s8); out.s8_after_done = Object.keys(s8).length;
  const m3 = page('http:', rq(false), s8); out.s8_reopened = m3.boxes.map(m3.labels);
  // S9 (r5, Claude F1 BLOCKER) — the omitted-`</li>` pair, as a BROWSER builds it: `<ul><li data-decision>Ship?<li>x</ul>`
  // and `<ul><li data-decision>Ship?</li></ul>`. The compose-time scan does not refuse it (case below), and to the
  // browser the two ARE one decision. Decision 1 alone was answered first, in this browser; then the twin page loads.
  const li = (n, of, q, extra) => el('ul', '', [el('li', '', [tag('DECISION ' + n + ' of ' + of, n), q])].concat(extra || []));
  const s9 = {}, one = page('http:', [li(1, 1, 'Ship?')], s9);
  one.click(one.boxes[0], 'Yes'); await tick(); await tick();
  out.s9_seeded = Object.assign({}, s9);
  const tw = page('http:', [li(1, 2, 'Ship?', [el('li', '', ['x'])]), li(2, 2, 'Ship?')], s9);
  await tick();
  out.s9_keys = tw.body.querySelectorAll('.ex-decision').map(t => t.exKey);
  out.s9_labels = tw.boxes.map(tw.labels); out.s9_posts = tw.posts.length; out.s9_store = Object.assign({}, s9);
  out.s9_buttons = tw.body.querySelectorAll('button').length;
  // S9b — an OPEN tag whose key a DONE tag shares (refused at compose time too): both cards show why, no buttons.
  const s9b = {}, od = page('http:', [el('p', '', [doneTag('DECISION 1 of 2', 1, 'yes'), 'Ship?']),
    el('p', '', [tag('DECISION 2 of 2', 2), 'Ship?'])], s9b);
  out.s9b_labels = od.boxes.map(od.labels); out.s9b_buttons = od.body.querySelectorAll('button').length;
  // S10 (r5) — the SAME shape with two DISTINCT questions still works: buttons, one POST, "sent" on that card only.
  const s10 = {}, ds = () => [li(1, 2, 'Ship?', [el('li', '', ['x'])]), li(2, 2, 'Ship now?')];
  const dp = page('http:', ds(), s10); out.s10_labels = dp.boxes.map(dp.labels);
  dp.click(dp.boxes[0], 'Yes'); await tick(); await tick(); out.s10_posts = dp.posts.length;
  const dp2 = page('http:', ds(), s10); out.s10_reload = dp2.boxes.map(dp2.labels);
  // S11 (11-24, owner) — DECLARED choices, with the attributes the composer wrote: one button per choice (★ on
  // the rec), Other…, no Yes/No, and the `.rec` beside it is NOT read. A click sends the choice's own text.
  const s11 = {}, ch = () => [el('p', '', [tag('D1 — DECISION 1 of 2', 1, composed[0]), 'Pick?']),
    el('p', 'rec', ['Recommend: yes.']),
    el('p', '', [tag('DECISION 2 of 2', 2, composed[1]), 'Which?'])];
  const cp = page('http:', ch(), s11); out.s11_labels = cp.boxes.map(cp.labels);
  cp.click(cp.boxes[0], 'file'); await tick(); await tick();
  out.s11_posts = cp.posts.map(p => p.body.text); out.s11_after = cp.labels(cp.boxes[0]);
  cp.click(cp.boxes[0], 'change'); out.s11_changed = cp.labels(cp.boxes[0]);
  cp.click(cp.boxes[1], 'Other…'); cp.click(cp.boxes[1], 'Cancel'); out.s11_cancel = cp.labels(cp.boxes[1]);
  // S12 (comp-suite Task 9) — the walk gate, through each COMPOSED page's own script: argv[4] a walkthrough's,
  // argv[5] an untyped page's, argv[6] the walkthrough's with WALK_GATE_JS cut out (the negative control).
  const rd = p => require('fs').readFileSync(p, 'utf8');
  const err = b => { const e = b.querySelector('.ex-pick-err'); return e ? e.textContent : null; };
  const wq = () => [el('p', '', [tag('W — DECISION 1 of 1', 1), 'Approve it?'])];
  if (process.argv[4]) {
    const w = page('http:', wq(), {}, 0, false, rd(process.argv[4]));
    w.click(w.boxes[0], 'Yes'); await tick(); await tick();
    out.w14_unset_posts = w.posts.length; out.w14_unset_err = err(w.boxes[0]);
    w.verdict('approved');
    w.click(w.boxes[0], 'Yes'); w.click(w.boxes[0], 'No'); w.click(w.boxes[0], 'Other…');
    const wi = w.boxes[0].childNodes[0]; wi.value = 'later';
    key(wi, {key: 'Enter', isComposing: false, keyCode: 13}); await tick(); await tick();
    out.w14_posts = w.posts.length; out.w14_err = err(w.boxes[0]);
    const v = page('http:', wq(), {}, 0, false, rd(process.argv[4]));
    v.click(v.boxes[0], 'Yes'); await tick(); await tick(); out.w15_unset = v.posts.length;
    v.verdict('open'); v.click(v.boxes[0], 'Yes'); await tick(); await tick(); out.w15_open = v.posts.length;
    v.click(v.boxes[0], 'change'); v.verdict('unread'); v.click(v.boxes[0], 'No'); await tick(); await tick();
    out.w15_unread = v.posts.length;
    // 9.18 (X-H2): the load's fetch FAILED (RELOAD_JS sets `unread`) and the server still does not answer: no post.
    const f = page('http:', wq(), {}, 0, false, rd(process.argv[4]));
    f.verdict('unread'); f.server('FAIL'); f.click(f.boxes[0], 'Yes'); await tick(); await tick();
    out.w18_posts = f.posts.length; out.w18_err = err(f.boxes[0]); out.w18_gets = f.gets.length;
    // 9.19 (X-H3): loaded `open`; the document is approved while the page is open — the click is refused; then
    // (the adjacent positive) the server says `open` again and the same click posts.
    const g = page('http:', wq(), {}, 0, false, rd(process.argv[4]));
    g.verdict('open'); g.server('approved 2026-12-09 10:00 docs/x.md'); g.click(g.boxes[0], 'Yes');
    await tick(); await tick();
    out.w19_approved = [g.posts.length, err(g.boxes[0])];
    g.verdict('open'); g.server('open docs/x.md'); g.click(g.boxes[0], 'Yes'); await tick(); await tick();
    out.w19_open = g.posts.length;
    // 9.20 (CL-L5): no verdict, 1 s after load → checking; 20 s after load → the server is likely stale. No post.
    const z = page('http:', wq(), {}, 0, false, rd(process.argv[4]));
    z.clock(1000); z.click(z.boxes[0], 'Yes'); await tick(); const z1 = err(z.boxes[0]);
    z.clock(20000); z.click(z.boxes[0], 'Yes'); await tick();
    out.w20 = [z1, err(z.boxes[0]), z.posts.length, z.gets.length];
    // 9.22 (CL2-L4): a page opened with ?source=local re-reads with `&source=local`; one without, without.
    const q = page('http:', wq(), {}, 0, false, rd(process.argv[4]));
    q.verdict('open'); q.search('?source=local'); q.click(q.boxes[0], 'Yes'); await tick(); await tick();
    q.click(q.boxes[0], 'change'); q.search(''); q.click(q.boxes[0], 'No'); await tick(); await tick();
    out.w22 = [q.gets.slice(), q.posts.length];
  }
  if (process.argv[5]) {
    const u = page('http:', wq(), {}, 0, false, rd(process.argv[5]));
    u.click(u.boxes[0], 'Yes'); await tick(); await tick(); out.w16_posts = u.posts.length;
  }
  if (process.argv[6]) {
    const x = page('http:', wq(), {}, 0, false, rd(process.argv[6]));
    x.click(x.boxes[0], 'Yes'); await tick(); await tick(); out.w17_posts = x.posts.length;
  }
})().catch(e => { out.error = String(e); }).then(() => { out.missing = out_missing; console.log(JSON.stringify(out)); });
"""
        with _tf.TemporaryDirectory() as _td:
            _src = pathlib.Path(_td) / "pick.js"; _src.write_text(DECISION_JS.replace(WALK_GATE_MARKER, ""))
            _h = pathlib.Path(_td) / "h.js"; _h.write_text(_harness)
            # The tags S11 clicks are the ones `render_decisions` writes — their attributes, unescaped, as a browser reads them.
            # A refusal here must fail the `choices:` cases, not end the whole suite (a mutation that
            # unfolds the list makes the folded rec unlisted, so `_choices` refuses this very fixture).
            try:
                _cm = render_decisions('<h1>x</h1><p data-decision data-decision-label="D1" data-decision-options='
                                       '"A — accept |  B — keep &quot;old&quot; file" data-decision-rec="A —  accept">Pick?</p>'
                                       '<p data-decision data-decision-options="x|y">Which?</p>')[0]
            except SystemExit:
                _cm = ""
            _attrs = [{k: html_unescape(v) for k, v in re.findall(r'(data-ex-[a-z]+)="([^"]*)"', m)}
                      for m in re.findall(r'<span class="ex-decision ex-decision-open"[^>]*>', _cm)]
            _cj = pathlib.Path(_td) / "composed.json"; _cj.write_text(_js.dumps(_attrs))
            # comp-suite Task 9: each fixture is COMPOSED and its ONE pick script — the `<script>` whose text starts
            # with DECISION_JS up to the marker — is what the harness runs. Zero or two such scripts is None, and
            # the cases below fail on it.
            _marker = globals().get("WALK_GATE_MARKER", "/*EX-WALK-GATE*/")
            _gate = globals().get("WALK_GATE_JS", "")
            _prefix = DECISION_JS.split(_marker)[0]

            def _one_pick(doc: str) -> str | None:
                hits = [x for x in re.findall(r"<script>(.*?)</script>", doc, re.S) if x.startswith(_prefix)]
                return hits[0] if len(hits) == 1 else None

            _q9 = "<h1>T</h1><p>intro</p><p data-decision data-decision-label=\"W\">Approve it?</p>"
            _w9 = ('<title>x</title><meta name="page-type" content="walkthrough">'
                   '<meta name="walks" content="docs/superpowers/specs/x.md">'
                   "<style>:root{--good:#0f0}</style>" + _q9)
            _s14 = _one_pick(compose(_w9, "T", css, markup, script, _fixed_at))
            # 9.16: an UNTYPED fragment through `main`, as a generated page (goal-tree) is composed today.
            _gdir = pathlib.Path(_td) / "g"; _gdir.mkdir()
            (_gdir / "frag.html").write_text("<title>x</title><style>:root{--good:#0f0}</style>" + _q9)
            (_gdir / "tray.html").write_text(good)
            try:
                with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
                    _grc = main(["--content", str(_gdir / "frag.html"), "--slug", "goal-tree",
                                 "--out", str(_gdir / "g.html"), "--source", str(_gdir / "tray.html")])
            except SystemExit as _e:
                _grc = f"refused: {_e}"
            _s16 = (_one_pick((_gdir / "g.html").read_text()) if _grc == 0 and (_gdir / "g.html").is_file()
                    else None)
            _s17 = _s14.replace(_gate, "") if (_s14 is not None and _gate) else None
            _wargs = []
            for _nm, _sx in (("w14.js", _s14), ("w16.js", _s16), ("w17.js", _s17)):
                _wp = pathlib.Path(_td) / _nm
                _wp.write_text(_sx or "")
                _wargs.append(str(_wp) if _sx is not None else "")
            _chk = _sp.run([_node, "--check", str(_src)], capture_output=True, text=True, timeout=60)
            case("buttons: the pick script parses (node --check)", _chk.returncode == 0)
            _out = _sp.run([_node, str(_h), str(_src), str(_cj)] + _wargs, capture_output=True, text=True,
                           timeout=60)
            try:
                _o = _js.loads(_out.stdout)
            except ValueError:
                _o = None
        _o = _o or {}
        _std = ["✔ Yes", "✖ No", "✎ Other…"]
        _sent1 = "✓ sent: yes — the page updates when the session records it"
        _posts1 = [x["body"]["text"] for x in _o.get("s1_posts", [])]
        case("buttons: the harness ran every click it meant to (no button it looked for was missing)",
             bool(_o) and _o.get("missing") == [] and "error" not in _o)
        case("buttons: an open card offers Yes, No and Other",
             (_o.get("s1_labels") or [None])[0] == _std)
        # r1 (Claude F4 #1): decision 1 has no `.rec`, decision 2 does — 1 must not borrow 2's.
        case("buttons: a card with no `.rec` before the NEXT decision offers no Recommended button",
             len(_o.get("s1_labels") or []) == 4 and _o["s1_labels"][0] == _std
             and _o["s1_labels"][1][0].startswith("★ Recommended"))
        # r1 (Claude F4 #2): the box IS in the paragraph's live childNodes; the quote must not read it.
        case("buttons: Yes POSTs the tray's three-line shape, labelled by THAT tag, quote without the buttons",
             [x["u"] for x in _o.get("s1_posts", [])] == ["/questions"] * 3
             and _o["s1_posts"][0]["body"] == {"doc": "page.html", "text":
                 "**4.1 — DECISION 1 of 4**\n   > Keep it?\n   Q: ANSWER: yes"})
        # r1 (Codex 3): a label with a newline is ONE section line.
        case("buttons: a multi-line label is sent as ONE section line",
             len(_posts1) == 3 and _posts1[1] == "**Q1 choice — DECISION 3 of 4**\n   > Head?\n   Q: ANSWER: yes")
        # r1 (Claude F5): on a heading the box is placed after it, never inside it.
        case("buttons: a heading decision's buttons sit AFTER the heading, outside its text",
             _o.get("s1_box3_parent") == "BODY" and "Head?" in _o.get("s1_heading_text", "")
             and not any(w in _o.get("s1_heading_text", "") for w in ("Recommended", "Yes", "Other")))
        # r2 (Codex 3): AFTER is the heading's next element sibling, not merely "outside it".
        case("buttons: a heading decision's box is the heading's NEXT element sibling (r2)",
             _o.get("s1_box3_next") is True)
        # r2 (Codex 1): the full question is hashed.
        _sent6 = "✓ sent: yes — the page updates when the session records it"
        case("buttons: a reload shows 'sent' only on the decision answered — not another unlabelled one, "
             "nor one differing only after character 400, moved (r2)",
             (_o.get("s6_reload") or [None] * 5)[:4] == [_sent6, "✔ Yes", "✔ Yes", _sent6]
             and len(_o.get("s6_keys") or []) == 3)
        # r2 (Codex 2): a heading decision's key is the same at load and at click, with the tray run.
        case("buttons: with the tray run, a heading decision is 'sent' after reload and its quote has no 'ask' (r2)",
             (_o.get("s6_reload") or [None] * 5)[4:] == [_sent6]
             and len(_o.get("s6_posts") or []) == 3
             and _o["s6_posts"][2] == "**H — DECISION 5 of 5**\n   > Heading q?\n   Q: ANSWER: yes")
        # r1 (Codex 2, Claude F3): a bold lead only when it OPENS the paragraph; else the first sentence.
        case("buttons: Recommended = an opening bold lead, else the first sentence, less a Recommend(ed): lead",
             len(_o.get("s1_labels") or []) == 4
             and _o["s1_labels"][1][0] == "★ Recommended: new child"
             and _o["s1_labels"][2][0] == "★ Recommended: yes"
             and _o["s1_labels"][3][0] == "★ Recommended: yes, because the deadline matters"
             and len(_posts1) == 3
             and _posts1[2].endswith("Q: ANSWER: recommended (yes, because the deadline matters)"))
        # r1 (Claude F6): a double click is ONE entry, and the buttons are disabled while it is in flight.
        case("buttons: a double click sends ONE entry; the buttons are disabled while it is in flight",
             _posts1.count("**4.1 — DECISION 1 of 4**\n   > Keep it?\n   Q: ANSWER: yes") == 1
             and _o.get("s1_busy") == [True, True, True])
        case("buttons: after a send the card says sent, with `change`",
             _o.get("s1_after") == ["✓ sent: yes — the page updates when the session records it", "change"])
        # r1 (Codex 1, Claude F2, Claude F4 #3): keyed by the decision, not its ordinal.
        _st1 = _o.get("s1_store") or {}
        case("buttons: the sent state is keyed by page + label + question hash, never `ex-decision-<n>`",
             len(_st1) == 3 and all(k.startswith("ex-pick:page.html:") and "ex-decision" not in k
                                    and "DECISION" not in k for k in _st1)
             and any(k.startswith("ex-pick:page.html:4.1:") for k in _st1)
             and any(k.startswith("ex-pick:page.html::") for k in _st1))       # an unlabelled tag: no ordinal
        case("buttons: a recomposed page shows 'sent' on the SAME decision, renumbered — not on the new decision 1",
             _o.get("s2_labels") == [_std, ["✓ sent: yes — the page updates when the session records it", "change"]])
        # ⟳ r3 (Claude F4): `change` no longer forgets — what was sent is in questions.md until replaced.
        case("buttons: `change` offers the buttons again and keeps the answer sent; a reload still shows it (r3)",
             _o.get("s2_changed") == _std and len(_o.get("s2_store") or {}) == 3
             and [v for k, v in _o["s2_store"].items() if k.startswith("ex-pick:page.html:4.1:")] == ["yes"]
             and _o.get("s2_reload") == [_std, [_sent1, "change"]])
        # ⟳ r4 (Codex BLOCKER): twins are refused at compose time, so a card's key is exactly its base key —
        # page, label less the ordinal, FNV-1a of the full question — computed here independently of the script.
        def _fnv(t: str) -> str:
            h, b = 2166136261, t.encode("utf-16-le")          # JS `charCodeAt` reads UTF-16 code units
            for i in range(0, len(b), 2):
                h = ((h ^ (b[i] | b[i + 1] << 8)) * 16777619) & 0xFFFFFFFF
            return format(h, "x")
        _k7 = ["ex-pick:page.html:D9:" + _fnv("Ship?"), "ex-pick:page.html::" + _fnv("Ship?"),
               "ex-pick:page.html:D9:" + _fnv("Later?")]
        case("buttons: on a page with no twins each card's key is its BASE key — label less ordinal + "
             "question hash, done tag included, no occurrence suffix (r4)",
             _o.get("s7_tag_keys") == _k7 and _o.get("s7_store") == {_k7[0]: "yes", _k7[1]: "no"})
        # r3 (Claude F2): a decision done at load has its key forgotten, so re-opening it starts clean.
        case("buttons: a decision done at load forgets its key; re-opened, it offers the buttons (r3)",
             _o.get("s8_sent") == 1 and _o.get("s8_after_done") == 0 and _o.get("s8_reopened") == [_std])
        # r1 (Claude F4 #4): a 4xx is NOT remembered, and the card stays usable.
        case("buttons: a failed send (HTTP 400) is not remembered; the buttons come back enabled",
             _o.get("s3_posts") == 1 and _o.get("s3_saved") == []
             and _o.get("s3_labels") == _std + ["⚠ send failed (HTTP 400)"]
             and _o.get("s3_disabled") == [False] * 4)
        # r1 (Claude F6): Other… has a Cancel; an IME-composing Enter is not a send.
        case("buttons: Other… offers Send and Cancel; Cancel restores the buttons",
             _o.get("s4_other") == ["<input>", "Send", "Cancel"] and _o.get("s4_cancel") == _std)
        case("buttons: an Enter that commits an IME composition sends nothing; a plain Enter sends the trimmed text",
             _o.get("s4_ime_posts") == 0
             and _o.get("s4_posts") == ["**O — DECISION 1 of 1**\n   > Other?\n   Q: ANSWER: later"])
        case("buttons: opened from a file, nothing is POSTed", _o.get("s5_posts") == 0)
        # ⟳ r5 (Claude F1, BLOCKER): the PAGE is the authority on its own keys. Two tags with one key — here the
        # omitted-`</li>` pair the compose-time scan lets through — get NO buttons, NO restored "sent" (decision 1's
        # stored answer is never read onto either), and an error line naming both and the fix.
        _dup = ("⚠ decisions 1 and 2 are identical (the same label and question), so this card has no buttons "
                f"— give one a distinct {DECISION_LABEL_ATTR}")
        case("buttons: two tags with ONE key (the omitted-</li> pair) get no buttons, no restored 'sent', and an "
             "error line naming both — the page is the authority on its own keys (r5)",
             len(_o.get("s9_seeded") or {}) == 1 and len(set(_o.get("s9_keys") or [1, 2])) == 1
             and _o.get("s9_labels") == [[_dup], [_dup]] and _o.get("s9_buttons") == 0
             and _o.get("s9_posts") == 0 and _o.get("s9_store") == _o.get("s9_seeded"))
        case("buttons: a DONE tag and an OPEN tag with one key both show the error line, and neither has buttons (r5)",
             _o.get("s9b_labels") == [[_dup], [_dup]] and _o.get("s9b_buttons") == 0)
        case("buttons: the same shape with two DISTINCT questions still offers buttons and keeps 'sent' on its own card (r5)",
             _o.get("s10_labels") == [_std, _std] and _o.get("s10_posts") == 1
             and _o.get("s10_reload") == [[_sent1, "change"], _std])
        # ⟳ 11-24 (owner): declared choices replace Yes / No; the composer's own attributes drive the card.
        _cho = ["★ A — accept", 'B — keep "old" file', "✎ Other…"]
        case("choices: the composer writes the validated, whitespace-folded list on the tag; the rec on the first only",
             _attrs == [{"data-ex-options": 'A — accept|B — keep "old" file', "data-ex-rec": "A — accept"},
                        {"data-ex-options": "x|y"}])
        case("choices: a card that declares choices offers one button per choice, ★ on the rec, Other… — and no "
             "Yes, No, or `.rec`-derived Recommended",
             _o.get("s11_labels") == [_cho, ["x", "y", "✎ Other…"]])
        case("choices: a click sends `Q: ANSWER: <the choice's text>` in the tray's three-line shape",
             _o.get("s11_posts") == ['**D1 — DECISION 1 of 2**\n   > Pick?\n   Q: ANSWER: B — keep "old" file']
             and _o.get("s11_after") == ['✓ sent: B — keep "old" file — the page updates when the session records it',
                                         "change"])
        case("choices: `change` and Other… → Cancel come back to the CHOICES, not to Yes / No",
             _o.get("s11_changed") == _cho and _o.get("s11_cancel") == ["x", "y", "✎ Other…"])
        # ── comp-suite Task 9: the send gate on a WALKTHROUGH page (`WALK_GATE_JS`, spliced at the marker) ──
        _chk9 = "⚠ checking whether the document is approved — try again in a moment"
        case("comp-suite 9.14: a walkthrough's card posts NOTHING before the verdict, and nothing once it is "
             "`approved` — every button and Other… → Enter refused; the box says checking, then closed",
             _s14 is not None and (_o.get("w14_unset_posts"), _o.get("w14_unset_err"), _o.get("w14_posts"),
                                   _o.get("w14_err"))
             == (0, _chk9, 0, "closed — the document is approved"))
        case("comp-suite 9.15: unset → 0 posts; `open` → the click posts; `change`, then `unread` → it posts again",
             (_o.get("w15_unset"), _o.get("w15_open"), _o.get("w15_unread")) == (0, 1, 2))
        # ⟳ 2026-12-09 S3 r1: the verdict is RE-READ at the send, and any failure to read it closes the card.
        case("comp-suite 9.18 (X-H2): a FAILED verdict fetch never lets a click post — loaded `unread` by the failure, "
             "the send's re-read fails too: no post, the box says nothing was sent",
             (_o.get("w18_posts"), _o.get("w18_gets"), "nothing was sent" in (_o.get("w18_err") or "")) == (0, 1, True))
        case("comp-suite 9.19 (X-H3, CL-L4): a document approved WHILE the page is open stops the next click "
             "(`closed — the document is approved`); the server saying `open` again lets the same click post",
             (_o.get("w19_approved"), _o.get("w19_open")) == ([0, "closed — the document is approved"], 1))
        case("comp-suite 9.20 (CL-L5): no verdict 1 s after load says checking; 20 s after load it says the server is "
             "probably older than the page and needs a restart — and still sends nothing",
             (_o.get("w20") or [None] * 4)[0] == _chk9 and "restart" in str((_o.get("w20") or [None] * 4)[1])
             and (_o.get("w20") or [None] * 4)[2:] == [0, 0])
        case("comp-suite 9.22 (CL2-L4): the send's re-read carries the page's `?source=local` (`&source=local`), and a "
             "page without it does not — both clicks post",
             _o.get("w22") == [["/_approval?p=%2Fpage.html&source=local", "/_approval?p=%2Fpage.html"], 2])
        case("comp-suite 9.16: an UNTYPED page (composed through main as goal-tree) carries DECISION_JS with the "
             "marker removed and no gate — a click before any verdict posts once",
             _s16 == DECISION_JS.replace(_marker, "") and _marker in DECISION_JS and _o.get("w16_posts") == 1)
        case("comp-suite 9.17 (negative control): the 9.14 script with WALK_GATE_JS cut out posts the pre-verdict click",
             _s17 is not None and _s17 != _s14 and _o.get("w17_posts") == 1)
    # ⟳ 11-24 (owner): a malformed choice list is REFUSED at compose time, naming the decision.
    def _cr(frag: str) -> str:
        try:
            render_decisions("<h1>x</h1><p>a</p>" + frag)
        except SystemExit as e:
            return str(e)
        return ""
    _bad = {"one": '<p data-decision data-decision-options="A only">Q?</p>',
            "empty": '<p data-decision data-decision-options="A| ">Q?</p>',
            "dup": '<p data-decision data-decision-options="A|B| A ">Q?</p>',
            "rec": '<p data-decision data-decision-options="A|B" data-decision-rec="C">Q?</p>',
            "orphan": '<p data-decision data-decision-rec="A">Q?</p>'}
    _why = {k: _cr(v) for k, v in _bad.items()}
    case("choices: fewer than two, an empty entry, a duplicate, a rec not listed, a rec with no options — each REFUSED",
         all("CANNOT RUN" in m and "decision 1 of 1" in m and "NOT RENDERED" in m for m in _why.values())
         and "at least two" in _why["one"] and "at least two" in _why["empty"] and "more than once" in _why["dup"]
         and "not one of" in _why["rec"] and "nothing for it to recommend" in _why["orphan"]
         and _cr('<p data-decision data-decision-options="A|B" data-decision-rec="B">Q?</p>') == "")
    # ⟳ r1 (Codex MAJOR, Claude F1): an encoded `|` is REFUSED, never split into extra choices; `&amp;` is not one.
    _pipe = {e: _cr(f'<p data-decision data-decision-options="A{e}B|C">Q?</p>') for e in ("&#124;", "&vert;", "&#x7C;")}
    case("choices: a `|` encoded as a character reference (`&#124;`, `&vert;`, `&#x7C;`) is REFUSED, not split",
         all("CANNOT RUN" in m and "cannot contain `|`" in m and "NOT RENDERED" in m for m in _pipe.values())
         and _cr('<p data-decision data-decision-options="A &amp; co|B">Q?</p>') == "")
    # ⟳ r1 (Claude F2): a bare attribute is PRESENT — it is refused, not read as absent (Yes / No, or no ★).
    _bare_o = _cr('<p data-decision data-decision-options>Q?</p>')
    _bare_r = _cr('<p data-decision data-decision-options="A|B" data-decision-rec>Q?</p>')
    _bare_x = _cr('<p data-decision data-decision-rec>Q?</p>')
    case("choices: a valueless data-decision-options or data-decision-rec is REFUSED, not treated as absent",
         "at least two" in _bare_o and "not one of" in _bare_r and "nothing for it to recommend" in _bare_x)
    # ⟳ r1 (Claude F3): options, no rec, and a `.rec` sibling after the element → a WARNING (the card ignores it).
    _rl = '<p class="rec">Recommend: A.</p>'
    _wn = decision_warnings('<h1>x</h1><p data-decision data-decision-options="A|B">Q?</p>' + _rl)
    case("choices: options with no rec and a `.rec` sibling draw ONE warning; a rec, no options, a `.rec` that is "
         "not a sibling, or one after the next decision, draw none",
         len(_wn) == 1 and "WARNING" in _wn[0] and "decision 1 of 1" in _wn[0] and DECISION_REC_ATTR in _wn[0]
         and decision_warnings('<p data-decision data-decision-options="A|B" data-decision-rec="A">Q?</p>' + _rl) == []
         and decision_warnings('<p data-decision>Q?</p>' + _rl) == []
         and decision_warnings('<div><p data-decision data-decision-options="A|B">Q?</p></div>' + _rl) == []
         and decision_warnings('<p data-decision data-decision-options="A|B">Q?</p><p data-decision>Z?</p>'
                               + _rl) == [])
    # IDENTITY: no options → the tag is exactly the pre-11-24 literal; with options, removing the four attributes
    # gives byte-for-byte the page composed without them.
    _plain = render_decisions("<h1>x</h1><p data-decision>Q?</p>")[0]
    _with = render_decisions('<h1>x</h1><p data-decision data-decision-options="A|B" data-decision-rec="A">Q?</p>')[0]
    case("choices: without options the tag is unchanged (identity); with them, only the declared attributes differ",
         '<p data-decision><span class="ex-decision ex-decision-open" id="ex-decision-1">🟨 ✍ DECISION 1 of 1</span>Q?</p>'
         in _plain and "data-ex-" not in _plain
         and re.sub(r' data-(ex-options|ex-rec|decision-options|decision-rec)="[^"]*"', "", _with) == _plain)
    # ⟳ r4 (Codex BLOCKER — the third round on twin keys): two decisions with the same label and the same
    # question are REFUSED, naming both; a distinct label, or a different question, is accepted. The
    # question is the element's TEXT as a browser reads it: entities decoded, whitespace folded, a
    # <button>'s text left out.
    def _twin(frag: str) -> str:
        try:
            render_decisions(frag)
        except SystemExit as e:
            return str(e)
        return ""
    _tw = _twin('<h1>x</h1><p data-decision>Ship &amp; tell?</p><p>mid</p>'
                '<p data-decision>Ship  &  tell?<button>ask</button></p>')
    case("decision twins: two identical decisions are REFUSED, naming both; a distinct label or question is accepted (r4)",
         "CANNOT RUN" in _tw and "decisions 1 and 2 of 2" in _tw and "IDENTICAL" in _tw
         and DECISION_LABEL_ATTR in _tw and "line 1" in _tw
         and _twin('<h1>x</h1><p data-decision>Ship?</p><p data-decision data-decision-label="D2">Ship?</p>') == ""
         and _twin('<h1>x</h1><p data-decision>Ship?</p><p data-decision>Ship now?</p>') == ""
         and _twin('<h1>x</h1><p data-decision="yes">Ship?</p><p data-decision>Ship?</p>') != "")
    # ⟳ r5 (Claude F1): the scan is the EARLY warning (the browser's duplicate check is the guarantee), and it
    # reads the question as `textOf`/`norm` do where that is cheap — JS `\s` folds U+FEFF and not U+001C; an
    # element with class `askbtn`/`ex-pick` and a <template>'s content are not in the text. Adjacent negatives:
    # a class that merely CONTAINS `askbtn`, and U+001C, are NOT folded, so those pairs are distinct.
    _r5_twins = ('<h1>x</h1><p data-decision>Ship﻿now?</p><p data-decision>Ship now?</p>',
                 '<h1>x</h1><p data-decision data-decision-label="A﻿B">Q?</p>'
                 '<p data-decision data-decision-label="A B">Q?</p>',
                 '<h1>x</h1><p data-decision>Ship?<span class="askbtn"><b>z</b></span></p><p data-decision>Ship?</p>',
                 '<h1>x</h1><p data-decision>Ship?<span class="x\tex-pick">z</span></p><p data-decision>Ship?</p>',
                 '<h1>x</h1><p data-decision>Ship?<template>z</template></p><p data-decision>Ship?</p>')
    _r5_distinct = ('<h1>x</h1><p data-decision>Ship?<span class="askbtnx">z</span></p><p data-decision>Ship?</p>',
                    '<h1>x</h1><p data-decision>Ship\x1cnow?</p><p data-decision>Ship now?</p>')
    case("decision twins r5: the scan folds U+FEFF and leaves out .askbtn/.ex-pick and <template> as the "
         "browser does, so those twins are REFUSED; a near-miss class and U+001C stay distinct",
         all("IDENTICAL" in _twin(f) for f in _r5_twins) and all(_twin(f) == "" for f in _r5_distinct))
    _err = re.search(r"\.ex-pick-err\s*\{([^}]*)\}", _dcss)
    case("buttons: the error line takes its colours from the decision tokens, no literal colour (r1 F6)",
         _err is not None and "#" not in _err.group(1) and "var(--decide)" in _err.group(1)
         and "var(--decide-bg)" in _err.group(1))
    case("603: the decision stylesheet ships only with a decision",
         _dcss.strip() != "" and _dcss.strip() in _dd3 and _dcss.strip() not in doc
         and "ex-decision" not in doc)

    def _vars_in(sel: str) -> set[str]:
        return {n for b in re.findall(re.escape(sel) + r"\s*\{([^}]*)\}", _dcss)
                for n in declared_vars(b)}

    def _value_in(sel: str, var: str) -> str:
        blk = re.search(re.escape(sel) + r"\s*\{([^}]*)\}", _dcss)
        val = blk and re.search(re.escape(var) + r":\s*([^;]+);", blk.group(1))
        return val.group(1).strip() if val else ""
    _reads = {v for v in vars_read_anywhere(_dcss) if v.startswith("--decide")}
    _dark_media = re.search(r"@media \(prefers-color-scheme: dark\)\s*\{(.*?)\}\s*\}", _dcss, re.S)
    case("603: every tag colour has a light AND a dark value, keyed on the theme both ways",
         len(_reads) >= 6
         and _reads <= _vars_in("html") and _reads <= _vars_in(':root[data-theme="light"]')
         and _reads <= _vars_in(':root[data-theme="dark"]')
         and _dark_media is not None and _reads <= declared_vars(_dark_media.group(1)))
    case("603: the light and dark tag colours actually differ, and light matches light",
         len(_reads) >= 6 and all(
             _value_in("html", v) != _value_in(':root[data-theme="dark"]', v) != ""
             and _value_in("html", v) == _value_in(':root[data-theme="light"]', v)
             for v in _reads))
    case("603: composing a decision page twice is byte-identical",
         compose(_d3, "T", css, markup, script, _fixed_at) == _dd3)

    # ── #603 ROUND 1: what the first suite left free (Codex 1-4, Claude F3-F6) ────────────
    # ⚠ Each case below was written against a mutation that SURVIVED the first suite, or a guard
    # that did not exist; the manifest names the mutation that each one kills.
    _d4 = ("<h1>F</h1><p data-decision=\"yes\">A</p><p data-decision>B</p>"
           "<p data-decision=\"no\">C</p><p data-decision=\"later\">D</p>")
    _r4 = render_decisions(_d4)
    _cnt4 = re.search(r'<div class="ex-decision-count[^"]*"[^>]*>(.*?)</div>', _r4[0], re.S)
    _c4 = _cnt4.group(1) if _cnt4 else ""
    case("603 r1: 'next' goes to the first OPEN decision, not decision 1 (1 answered, 2 open)",
         'href="#ex-decision-2"' in _c4 and ">DECISION 2</a>" in _c4
         and 'href="#ex-decision-1"' in _c3)
    case("603 r1: the answered count is total minus remaining, at two inputs",
         "<b>1</b> answered" in _c3 and _r4[1:] == (4, 1) and "<b>3</b> answered" in _c4
         and "<b>1</b> remaining" in _c4)
    _ws = render_decisions("<h1>W</h1><p data-decision=\"  \t \">W?</p><p data-decision=\" ok \">V?</p>")
    case("603 r1: a whitespace-only value is OPEN, and an answer is shown trimmed",
         _ws[1:] == (2, 1) and "🟨 ✍ DECISION 1 of 2</span>" in _ws[0]
         and "ANSWERED: ok</span>" in _ws[0])
    try:
        _off_bad = _decision_offset("<b>x</b>", [0], (1, 0), "<p>", "decision 1 of 1")
    except SystemExit as _e:
        _off_bad = str(_e)
    case("603 r1: a start tag not found where the parser put it is CANNOT RUN, not a misplaced tag",
         isinstance(_off_bad, str) and "CANNOT RUN" in _off_bad and "decision 1 of 1" in _off_bad
         and _decision_offset("ab\n<p>", [0, 3], (2, 0), "<p>", "x") == 3)

    def _refusal(frag: str) -> str:
        try:
            render_decisions(frag)
        except SystemExit as e:
            return str(e)
        return ""
    case("603 r1: a decision INSIDE an element that is not rendered is REFUSED, naming it",
         all("CANNOT RUN" in _refusal(f) and f"inside a <{t}>" in _refusal(f) for t, f in (
             ("template", "<h1>x</h1><template><p data-decision>T</p></template>"),
             ("noscript", "<h1>x</h1><noscript><div><p data-decision>N</p></div></noscript>"),
             ("datalist", "<h1>x</h1><datalist><p data-decision>L</p></datalist>")))
         and _refusal("<h1>x</h1><div><section><p data-decision>ok</p></section></div>") == ""
         and _refusal("<h1>x</h1><template>t</template><p data-decision>ok</p>") == "")
    case("603 r1: a decision on or inside a HIDDEN or INERT element is REFUSED",
         "carries hidden" in _refusal("<h1>x</h1><p hidden data-decision>H</p>")
         and "hidden or inert" in _refusal("<h1>x</h1><div hidden><ul><li data-decision>H</li></ul></div>")
         and "hidden or inert" in _refusal("<h1>x</h1><div inert><p data-decision>I</p></div>")
         and _refusal("<h1>x</h1><div hidden>gone</div><p data-decision>shown</p>") == ""
         and _refusal("<h1>x</h1><div data-hidden=\"1\"><p data-decision>shown</p></div>") == "")
    case("603 r1: a mark ON an element whose first child is not shown at the spot is REFUSED",
         all(f"ON a <{t}>" in _refusal(f) for t, f in (
             ("tr", "<h1>x</h1><table><tr data-decision><td>r</td></tr></table>"),
             ("option", "<h1>x</h1><select><option data-decision>o</option></select>"),
             ("textarea", "<h1>x</h1><textarea data-decision>t</textarea>"),
             ("img", "<h1>x</h1><img data-decision src=\"a.png\">")))
         and _refusal("<h1>x</h1><table><tr><td data-decision>cell</td></tr></table>") == "")
    _raw = ("<h1>x</h1><textarea><p data-decision>a</p></textarea><title><b data-decision></title>"
            "<xmp><i data-decision></xmp><p data-decision>real</p>")

    class _AsOn312(_DecisionScan):
        # 3.12's parser has no raw-text list of its own beyond script/style; emptying 3.14's
        # makes THIS interpreter parse the way CI's does, so the case means the same on both.
        RCDATA_CONTENT_ELEMENTS: tuple = ()
    _old = _AsOn312()
    _old.feed(_raw)
    _old.close()
    case("603 r1: markup inside textarea/title/xmp is TEXT, never a decision — the same on 3.12 and 3.14",
         render_decisions(_raw)[1:] == (1, 1) and len(_old.found) == 1
         and render_decisions("<h1>x</h1><p data-decision>a</p><plaintext><p data-decision>b")[1] == 1)
    # ⟳ r2 (Codex 1, 2): the r1 auto-open is gone; Codex's two fragments are refused, not opened.
    case("603 r2: a decision ON or in the collapsed part of a <details> is REFUSED, naming the fix",
         all("in a <details> outside its <summary>" in _refusal(f)
             and "onto its <summary>" in _refusal(f) for f in (
                 "<h1>x</h1><details><summary>S</summary><p data-decision>X</p></details>",
                 "<h1>x</h1><details data-decision><summary>T</summary></details>",
                 "<h1>x</h1><details open><div><p data-decision>Y</p></div></details>",
                 '<h1>x</h1><details title=" open "><summary>S</summary>\n  <p data-decision>X</p>\n</details>',
                 '<h1>x</h1><details name="g" open><summary>A</summary><p data-decision>1</p></details>',
                 "<h1>x</h1><details><summary>S</summary><summary data-decision>2nd</summary></details>"))
         and _refusal("<h1>x</h1><details><summary data-decision>S</summary><p>b</p></details>") == ""
         and _refusal("<h1>x</h1><details><p>b</p><summary><b data-decision>S</b></summary></details>") == ""
         and _refusal("<h1>x</h1><details><summary>S</summary></details><p data-decision>after</p>") == "")
    # ⟳ r2 (Codex 3): Codex's exact fragment — the div closes the hidden p, so it is visible.
    case("603 r2: a block start tag closes an open <p>, as HTML does — but not across a scope "
         "boundary, nor past a hidden formatting element the browser re-opens",
         _refusal("<h1>x</h1><p hidden>Hidden paragraph<div data-decision>Visible sibling</div>") == ""
         and _refusal("<h1>x</h1><p hidden>a<ul><li data-decision>v</li></ul>") == ""
         and "hidden or inert" in _refusal("<h1>x</h1><p hidden>a<span data-decision>in</span></p>")
         and "hidden or inert" in _refusal("<h1>x</h1><p hidden><button><div data-decision>b</div></button>")
         and "hidden or inert" in _refusal("<h1>x</h1><p>a<b hidden>c<div data-decision>d</div>")
         and render_decisions("<h1>x</h1><p hidden>h<div data-decision>v</div>")[1:] == (1, 1))
    # ⟳ r3 (Claude F3): the p-closure sets and the formatting check, pinned in BOTH directions.
    case("603 r3: only a HIDDEN formatting element keeps the p; li/hr/h2 close it; object is a scope stop",
         _refusal("<h1>x</h1><p hidden>a<b>c<div data-decision>d</div>") == ""
         and _refusal("<h1>x</h1><p hidden>x<li data-decision>l</li>") == ""
         and _refusal("<h1>x</h1><p hidden>x<hr><span data-decision>s</span>") == ""
         and _refusal("<h1>x</h1><p hidden>x<h2 data-decision>h</h2>") == ""
         and "hidden or inert" in _refusal("<h1>x</h1><p hidden>x<object><div data-decision>o</div>"))
    # ⟳ r3 (Claude F1): the reviewer's four SVG/MathML shapes, each counted-not-seen under r2.
    case("603 r3: a decision on or inside <svg>/<math> is REFUSED, and a hidden p stays open across them",
         all("CANNOT RUN" in _refusal(f) for f in (
             "<h1>x</h1><p hidden>x<svg><foreignObject><div data-decision>fo</div></foreignObject></svg>",
             "<h1>x</h1><p hidden>x<svg><desc><div data-decision>desc</div></desc></svg>",
             "<h1>x</h1><p hidden>x<math><mi><div data-decision>mi</div></mi></math>",
             "<h1>x</h1><p hidden>x<math><mtext><div data-decision>mt</div></mtext></math>",
             "<h1>x</h1><svg data-decision><rect/></svg>"))
         and "inside a <svg>, foreign" in _refusal(
             "<h1>x</h1><div><svg><foreignObject><p data-decision>v</p></foreignObject></svg></div>")
         and "inside a <math>, foreign" in _refusal("<h1>x</h1><math><mtext><b data-decision>m</b></mtext></math>")
         and "hidden or inert" in _refusal("<h1>x</h1><p hidden>x<svg><foreignObject><div>d</div>"
                                           "</foreignObject></svg><span data-decision>s</span>")
         and _refusal("<h1>x</h1><svg><rect/></svg><p data-decision>after</p>") == "")
    case("603 r1: a fragment id/name the tags need is REFUSED, a different one is not",
         "ex-decision-1" in _refusal("<h1>x</h1><p id=\"ex-decision-1\">I</p><p data-decision>C</p>")
         and "ex-decision-2" in _refusal("<h1>x</h1><a name=\"ex-decision-2\"></a>"
                                         "<p data-decision>C</p><p data-decision>D</p>")
         and _refusal("<h1>x</h1><p id=\"ex-decision-3\">I</p><p data-decision>C</p>"
                      "<p data-decision>D</p>") == "")
    _lab = render_decisions("<h1>x</h1><h4 data-decision data-decision-label=\"Q1\">Q?</h4>"
                            "<p data-decision=\"MIT\" data-decision-label=\"D&lt;7\">L</p>")[0]
    case("603 r1: a fragment's own label LEADS the tag and the 'next' link, escaped",
         "🟨 ✍ Q1 — DECISION 1 of 2</span>" in _lab
         and "🟩 ✍ D&lt;7 — DECISION 2 of 2 — ANSWERED: MIT</span>" in _lab
         and ">Q1 — DECISION 1</a>" in _lab)

    def _rule(sel: str) -> str:
        m = re.search(r"(?m)^\s*" + re.escape(sel) + r"\s*\{([^}]*)\}", _dcss)
        return m.group(1) if m else ""
    case("603 r1: a tag and the counter never inherit a page's uppercase (the answer is shown as written)",
         "text-transform: none" in _rule(".ex-decision")
         and "text-transform: none" in _rule(".ex-decision-count"))

    # ⟳ r2 (Codex 4): a colour this cannot FULLY evaluate is REFUSED (ValueError → ratio 0 → the
    # case goes red), never read by its first six digits. `#rrggbb00` is transparent text that the
    # r1 version passed as 10.72:1.
    def _hex_lum(c: str) -> float:
        m = re.fullmatch(r"#([0-9a-fA-F]{3,4}|[0-9a-fA-F]{6}|[0-9a-fA-F]{8})", c.strip())
        if not m:
            raise ValueError(f"not a hex colour this check can evaluate: {c!r}")
        h = m.group(1)
        h = "".join(ch * 2 for ch in h) if len(h) <= 4 else h
        if len(h) == 8 and h[6:].lower() != "ff":
            raise ValueError(f"{c!r} is not opaque: its contrast depends on what is behind it")
        lin = [v / 12.92 if v <= 0.03928 else ((v + 0.055) / 1.055) ** 2.4
               for v in (int(h[i:i + 2], 16) / 255 for i in (0, 2, 4))]
        return 0.2126 * lin[0] + 0.7152 * lin[1] + 0.0722 * lin[2]

    def _contrast(a: str, b: str) -> float:
        try:
            hi, lo = sorted((_hex_lum(a), _hex_lum(b)), reverse=True)
        except ValueError:
            return 0.0
        return (hi + 0.05) / (lo + 0.05)

    def _blk_value(body: str, var: str) -> str:
        m = re.search(re.escape(var) + r":\s*([^;]+);", body)
        return m.group(1).strip() if m else ""
    _os_dark = (re.search(r'\{\s*:root:not\(\[data-theme="light"\]\)\s*\{([^}]*)\}', _dcss)
                if _dcss else None)
    _blocks = {"light (html)": _rule("html"),
               "OS-dark": _os_dark.group(1) if _os_dark else "",
               "toggle light": _rule(':root[data-theme="light"]'),
               "toggle dark": _rule(':root[data-theme="dark"]')}
    _ratios = {(b, ink): _contrast(_blk_value(body, ink), _blk_value(body, ink + "-bg"))
               for b, body in _blocks.items() for ink in ("--decide", "--decided")}
    case("603 r1: every tag state is READABLE in every theme block — contrast >= 4.5, OS-dark included",
         len(_ratios) == 8 and all(r >= 4.5 for r in _ratios.values()))

    def _unreadable(c: str) -> bool:
        try:
            _hex_lum(c)
        except ValueError:
            return True
        return False
    case("603 r2: the contrast check REFUSES a colour it cannot fully evaluate (alpha, rgba/hsla, named, var)",
         all(_unreadable(c) for c in ("#3a2c0000", "#3a2c00fe", "#fff0", "rgba(0, 0, 0, 1)",
                                      "hsla(0, 0%, 0%, 1)", "rgb(0 0 0)", "yellow", "var(--x)", "", "#ggg"))
         and not any(_unreadable(c) for c in ("#3a2c00", "#3a2c00ff", "#fff", "#ffff"))
         and _contrast("#3a2c0000", "#ffe45c00") == 0.0)
    case("603 r1: the OS-dark half carries the DARK values, not the light ones",
         len(_reads) >= 6 and all(
             _blk_value(_blocks["OS-dark"], v) == _blk_value(_blocks["toggle dark"], v)
             != _blk_value(_blocks["light (html)"], v) for v in _reads))
    _done_reads = vars_read_anywhere(_rule(".ex-decision-done"))
    case("603 r1: an ANSWERED tag reads the green tokens, and green differs from yellow everywhere",
         _done_reads == {"--decided", "--decided-bg", "--decided-br"}
         and vars_read_anywhere(_rule(".ex-decision-count.all-done")) == _done_reads
         and all(_blk_value(body, "--decided-bg") != _blk_value(body, "--decide-bg") != ""
                 for body in _blocks.values()))

    # ── EXPLAIN WAVE 1, plan Task 10 (spec §8 Q4-A): THE PAGE ROOT IS PER PROJECT ─────────────────
    # One rule in three scripts: `EXPLAINER_SERVE_ROOT` when set, else `~/explainers`. Every case
    # below runs under a TEMPORARY HOME and root — never the reader's real `~/explainers`.
    import subprocess

    @contextlib.contextmanager
    def _env_as(**kv):
        saved = {k: os.environ.get(k) for k in kv}
        try:
            for k, v in kv.items():
                if v is None:
                    os.environ.pop(k, None)
                else:
                    os.environ[k] = v
            yield
        finally:
            for k, v in saved.items():
                if v is None:
                    os.environ.pop(k, None)
                else:
                    os.environ[k] = v

    with tempfile.TemporaryDirectory() as _td:
        _t = pathlib.Path(_td)
        _home, _root = _t / "home", _t / "root"
        (_home / "explainers").mkdir(parents=True)
        _root.mkdir()
        (_root / "a.html").write_text(good, encoding="utf-8")
        (_home / "explainers" / "b.html").write_text(good.replace("#tray{a:1}", "#tray{zz:9}"), encoding="utf-8")
        _f = _t / "f.html"
        # Comprehensibility suite Task 8 (backlog #813 item 2): these compose NEW hand-written pages, so the fragment
        # declares `topic` and the default name carries it.
        _f.write_text('<meta name="page-type" content="topic">' + SUBJECT_LINE + content, encoding="utf-8")
        _before = sorted(p.name for p in (_home / "explainers").iterdir())
        # A CHILD with HOME inside the temp dir: `Path.home()` is read in the child, so even a composer
        # that ignores the variable writes into the temp HOME, never the reader's real one.
        _rc = subprocess.run([sys.executable, str(pathlib.Path(__file__).resolve()), "--content", str(_f),
                              "--slug", "rootcase"], capture_output=True, text=True, timeout=120,
                             env={**os.environ, "HOME": str(_home), "EXPLAINER_SERVE_ROOT": str(_root)}).returncode
        _made = sorted(_root.glob("*-topic-rootcase.html"))
        case("⭐ EXPLAINER_SERVE_ROOT roots the composer: the page is written under it, its tray is lifted "
             "from it, and nothing under ~/explainers is read or written (explain wave 1 Task 10)",
             _rc == 0 and len(_made) == 1 and "#tray{a:1}" in _made[0].read_text(encoding="utf-8")
             and "#tray{zz:9}" not in _made[0].read_text(encoding="utf-8")
             and sorted(p.name for p in (_home / "explainers").iterdir()) == _before)
        with _env_as(HOME=str(_home)):
            _unset = served_root({})
            _blank = served_root({"EXPLAINER_SERVE_ROOT": "  "})
        case("...and unset (or blank) it is ~/explainers, as before (explain wave 1 Task 10)",
             _unset == _blank == _home / "explainers" and served_root({"EXPLAINER_SERVE_ROOT": str(_root)}) == _root)
        _file = _t / "a-file"
        _file.write_text("x", encoding="utf-8")
        _bad = [_refusal_for_fn(lambda p=p: served_root({"EXPLAINER_SERVE_ROOT": str(p)}))
                for p in (_t / "missing", _file)]
        case("⭐ a root naming a missing directory or a file is refused, and the sentence names the path and "
             "EXPLAINER_SERVE_ROOT (explain wave 1 Task 10)",
             all(m and "EXPLAINER_SERVE_ROOT" in m for m in _bad)
             and str(_t / "missing") in _bad[0] and str(_file) in _bad[1])
        # ⟳ S6 r1 (Codex C2 / Claude F2): a FRESH project has no docs/explainers, and the contract composes before
        # anything creates one. The project's own `<cwd>/docs/explainers` is created; any other missing root —
        # a typo one letter off included — is still refused. Driven as a CHILD whose cwd is the fresh project.
        _proj = _t / "fresh-project"
        _proj.mkdir()
        _fresh_runs, _fresh_errs = [], []
        for _r in ("docs/explainers", "docs/explaners"):
            _cp = subprocess.run([sys.executable, str(pathlib.Path(__file__).resolve()), "--content", str(_f),
                                  "--slug", "first", "--source", str(REPO / SEED_PAGE)],
                                 cwd=_proj, capture_output=True, text=True, timeout=120,
                                 env={**os.environ, "HOME": str(_home), "EXPLAINER_SERVE_ROOT": str(_proj / _r)})
            _fresh_errs.append(" ".join(_cp.stderr.splitlines()[-1:]))
            _fresh_runs.append((_cp.returncode, len(list((_proj / _r).glob("*-topic-first.html")))
                                if (_proj / _r).is_dir() else "absent", "EXPLAINER_SERVE_ROOT" in _cp.stderr))
        case("⭐ a fresh project's first compose creates <cwd>/docs/explainers and writes its page there; a root one "
             "letter off is still refused and nothing is created (explain wave 1 Task 10, S6 r1)",
             _fresh_runs == [(0, 1, False), (1, "absent", True)],
             f"--source {REPO / SEED_PAGE}: {_fresh_runs}, the last line of each run: {_fresh_errs}")
        # ⟳ S6 r2 (Codex M1): the r1 creation guard RESOLVED both paths before comparing, so `project/docs -> outside`
        # made `outside/explainers` look like the project's own root, and compose created it — even for an invalid
        # fragment, because the root was made before anything was read. Run IN-PROCESS with cwd = the project.
        @contextlib.contextmanager
        def _cwd(d):
            _old = os.getcwd()
            os.chdir(d)
            try:
                yield
            finally:
                os.chdir(_old)

        def _compose_in(proj, content_path, source=str(REPO / SEED_PAGE)):
            """main() with cwd = proj and EXPLAINER_SERVE_ROOT = proj/docs/explainers: 0, or the refusal/raise text."""
            with _cwd(proj), _env_as(HOME=str(_home), EXPLAINER_SERVE_ROOT=str(proj / "docs" / "explainers")), \
                    contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
                try:
                    return main(["--content", str(content_path), "--slug", "first"]
                                + (["--source", source] if source else []))
                except SystemExit as _e:
                    return f"refused: {_e}"
                except Exception as _e:                 # noqa: BLE001 - a raise is a FAIL, never a pass
                    return f"raised: {_e!r}"

        _bad_frag = _t / "no-style.html"
        _bad_frag.write_text("<p>no style block</p>", encoding="utf-8")
        _sym_rcs, _outs = [], []
        for _i, _frag in enumerate((_f, _bad_frag)):
            _out_d, _p = _t / f"outside-docs-{_i}", _t / f"sym-docs-{_i}"
            _out_d.mkdir()
            _p.mkdir()
            (_p / "docs").symlink_to(_out_d, target_is_directory=True)
            _sym_rcs.append(_compose_in(_p, _frag))
            _outs.append(sorted(q.name for q in _out_d.iterdir()))
        case("⭐ a page root reached through a symlinked docs/ is refused naming EXPLAINER_SERVE_ROOT, and nothing is "
             "created outside the project — for a valid fragment and an invalid one (S6 r2, Codex M1)",
             all(isinstance(r, str) and r.startswith("refused:") and "EXPLAINER_SERVE_ROOT" in r and "symlink" in r
                 for r in _sym_rcs) and _outs == [[], []])
        _exp_rcs, _exp_outs = [], []
        for _i, _make in enumerate((True, False)):        # an existing outside directory, and a dangling link
            _out_e, _p = _t / f"outside-exp-{_i}", _t / f"sym-exp-{_i}"
            if _make:
                _out_e.mkdir()
            (_p / "docs").mkdir(parents=True)
            (_p / "docs" / "explainers").symlink_to(_out_e, target_is_directory=True)
            _exp_rcs.append(_compose_in(_p, _f))
            _exp_outs.append(sorted(q.name for q in _out_e.iterdir()) if _out_e.is_dir() else "absent")
        case("⭐ a page root that is itself a symlink — to an existing directory or a dangling one — is refused naming "
             "EXPLAINER_SERVE_ROOT, and nothing is written or created there (S6 r2, Codex M1)",
             all(isinstance(r, str) and r.startswith("refused:") and "EXPLAINER_SERVE_ROOT" in r and "symlink" in r
                 for r in _exp_rcs) and _exp_outs == [[], "absent"])
        _pf = _t / "docs-is-a-file"
        _pf.mkdir()
        (_pf / "docs").write_text("x", encoding="utf-8")
        _rc_pf = _compose_in(_pf, _f)
        case("a project whose docs is a FILE is refused naming EXPLAINER_SERVE_ROOT, never a traceback (S6 r2)",
             isinstance(_rc_pf, str) and _rc_pf.startswith("refused:") and "EXPLAINER_SERVE_ROOT" in _rc_pf)
        _inv = []
        for _i, (_frag, _src) in enumerate(((_bad_frag, str(REPO / SEED_PAGE)), (_f, str(_t / "no-such-source.html")))):
            _p = _t / f"fresh-invalid-{_i}"
            _p.mkdir()
            _inv.append((_compose_in(_p, _frag, _src) != 0, sorted(q.name for q in _p.iterdir())))
        case("⭐ a fresh project's compose with an invalid fragment, or a missing --source, creates nothing — the root "
             "is made only after the page composes (S6 r2, Codex M1)",
             _inv == [(True, []), (True, [])])
        _empty = _t / "empty"
        _empty.mkdir()
        _gone = _t / "no-home"
        _msgs = [_refusal_for_fn(lambda: find_source(None, root=_empty)),
                 _refusal_for_fn(lambda: find_source(None, root=_gone / "explainers"))]
        case("⭐ an empty root with no --source is refused, and the refusal's last line gives the --source "
             "argument; so does a missing ~/explainers (explain wave 1 Task 10)",
             all(m and m.splitlines()[-1].rstrip().endswith(SEED_REMEDY) for m in _msgs))
        # backlog #783 F3: `main` makes a missing root itself, so neither run may tell the reader to create it.
        _fresh3 = _t / "fresh-no-source"
        _fresh3.mkdir()
        _msgs3 = [str(_compose_in(_fresh3, _f, None)), _msgs[1]]
        case("backlog #783 F3: a missing page root, a fresh project's or ~/explainers, is refused with the --source "
             "remedy and is never told to \"create it\"",
             all("no explainer directory at" in m and SEED_REMEDY in m and "create it" not in m for m in _msgs3))

        def _tried(fn, *args):
            """`fn(*args)`, or the text of what it raised: a raise is a red case, never the end of the suite."""
            try:
                return fn(*args)
            except (Exception, SystemExit) as _e:       # noqa: BLE001 - reported as a value no case expects
                return f"raised: {type(_e).__name__}: {_e}"     # not repr: a decoding error's holds the whole file

        def _remedy_case(repo, report):
            """The case that composes from `repo`'s shipped seed page, reported to `report`."""
            _out5 = _empty / "2026-01-02-brief-seeded.html"
            with _env_as(HOME=str(_home), EXPLAINER_SERVE_ROOT=str(_empty)), contextlib.redirect_stdout(io.StringIO()):
                _rc5 = _tried(main, ["--content", str(_f), "--slug", "seeded", "--source", str(repo / SEED_PAGE),
                                     "--out", str(_out5)])
            report("⭐ following the remedy — the same empty root, --source the seed page — composes a page that "
                   "holds id=\"qbox\" (explain wave 1 Task 10)",
                   _rc5 == 0 and _out5.is_file() and 'id="qbox"' in _out5.read_text(encoding="utf-8"),
                   f"--source {repo / SEED_PAGE}: {_rc5}")

        _remedy_case(REPO, case)
        # ⟳ S6 r2 (Codex H1): r1's operand was independent of the seed but both sides went through `extract_tray`, so an
        # extractor change moved them together. Now the shipped seed's BYTES — nothing applied — equal the WHOLE page
        # the current composer emits for the seed's fragment, title and stamp (`seed_now`). Outside this repository
        # there is no page set to lift from, so it is NOT RUN; inside it, a missing page set is a FAILURE.
        import fixture_git

        # ── backlog #787 and #783 F2: the seed check against repositories the suite WRITES, so it runs anywhere ──
        def _seed_repo(name, pages, fragment):
            """A repository with these pages (all carrying a tray) and this seed fragment (None: no fragment)."""
            _r = _t / name
            for _rel in ("docs/explainers", pathlib.Path(SEED_PAGE).parent, pathlib.Path(SEED_FRAGMENT).parent):
                (_r / _rel).mkdir(parents=True, exist_ok=True)
            for _n, _text in pages.items():
                (_r / "docs" / "explainers" / _n).write_text(_text, encoding="utf-8")
            if fragment is not None:
                (_r / SEED_FRAGMENT).write_text(fragment, encoding="utf-8")
            return _r

        _old_tray, _odd_tray = (good.replace("#tray{a:1}", "#tray{a:%d}" % n) for n in (7, 8))
        _sr = _seed_repo("seed-repo", {"2026-01-02-topic-new.html": good, "2026-01-01-topic-old.html": _old_tray},
                         content + "<p>the fixture repository's own seed fragment</p>")
        _made_seed = str(_tried(seed_now, _sr))
        (_sr / SEED_PAGE).write_text(_made_seed, encoding="utf-8")
        _cur_with = _tried(seed_is_current, _sr)
        (_sr / SEED_PAGE).write_text(_made_seed + " ", encoding="utf-8")
        _cur_drift = _tried(seed_is_current, _sr)
        (_sr / SEED_PAGE).unlink()
        case("⭐ backlog #787: the shipped seed is looked up in the repository GIVEN — a second repository's own seed is "
             "current, altered it is not, removed it is not",
             (_cur_with, _cur_drift, _tried(seed_is_current, _sr)) == (True, False, False))
        case("backlog #787: ...and so is the seed's fragment: seed_now composes the second repository's own fragment "
             "with the tray of its newest page",
             "the fixture repository's own seed fragment" in _made_seed and "#tray{a:1}" in _made_seed)
        _sr2 = _seed_repo("odd-name-repo", {"how-to-ask.html": _odd_tray, "9-ways.html": _odd_tray,  # both sort last
                                            "2026-01-01-topic-old.html": _old_tray}, content)
        _sr3 = _seed_repo("only-odd-repo", {"how-to-ask.html": _odd_tray}, content)
        _picks = [getattr(_tried(newest_tray_page, _r / "docs" / "explainers"), "name", None) for _r in (_sr, _sr2, _sr3)]
        case("⭐ backlog #783 F2: the newest tray page is picked among DATED names only, and a page with another name is "
             "never picked, even alone; composing a page (find_source) still lifts from it",
             _picks == ["2026-01-02-topic-new.html", "2026-01-01-topic-old.html", None]
             and find_source(None, root=_sr3 / "docs" / "explainers").name == "how-to-ask.html")
        _sr4 = _seed_repo("refused-repo", {"2026-01-01-topic-old.html": _old_tray}, "<p>no style block</p>")
        _sr5 = _seed_repo("no-fragment-repo", {"2026-01-01-topic-old.html": _old_tray}, None)
        for _r in (_sr3, _sr4, _sr5):
            (_r / SEED_PAGE).write_text("a shipped seed", encoding="utf-8")
        _refused = _refusal_for_fn(lambda: seed_now(_sr4))
        _lines = [_report_line("a seed case", False, str(_tried(lambda r=_r: seed_problem(r)))).splitlines()
                  for _r in (_sr, _sr3, _sr4, _sr5)]
        case("⭐ backlog #783 F2: when the composer refuses the seed, or its fragment is missing, the seed is NOT current "
             "and nothing raises",
             [_tried(seed_is_current, _r) for _r in (_sr4, _sr5)] == [False, False])
        case("⭐ backlog #783 F2: a red seed case names its cause and --reship-seed on ONE line of its own, the [FAIL] "
             "line unchanged — no seed, no dated page, a refusal, a missing fragment",
             bool(_refused) and all(len(_l) == 2 and _l[0] == "  [FAIL] a seed case" and "--reship-seed" in _l[1]
                                    and "raised:" not in _l[1] and _c in _l[1] for _l, _c in
                                    zip(_lines, (SEED_PAGE, "YYYY-MM-DD-", " ".join(_refused.split()), SEED_FRAGMENT)))
             and _report_line("a seed case", True, "unused") == "  ok     a seed case")
        _name_seed = ("⭐ the seed is current: the shipped seed's bytes equal the whole page this composer emits for "
                      "the seed's fragment with the tray of this repository's newest page (explain wave 1 Task 10, S6 r2)")
        _name_xtr = ("⭐ an extractor change the seed was not re-shipped for goes red: with extract_tray emitting #qbox "
                     "at width 99%, the shipped seed is no longer current (S6 r2, Codex H1)")
        _name_reship = "--reship-seed writes exactly the page seed_now emits (S6 r2)"

        def _shipped_cases(repo, report):
            """The three cases on `repo`'s shipped seed, reported to `report`. A seed file that is missing or cannot be
            read turns them red with the reason; it never raises, so the cases after them still run."""
            _why_seed = _tried(lambda: seed_problem(repo))
            report(_name_seed, not _why_seed, _why_seed)
            _real_extract, _real_repo = globals()["extract_tray"], globals()["REPO"]

            def _extract_99(*args, **kw):
                c, m, sc = _real_extract(*args, **kw)
                return c.replace("#qbox{width:100%", "#qbox{width:99%"), m, sc
            globals()["extract_tray"] = _extract_99
            try:
                _now99, _cur99 = _tried(seed_now, repo) or "", _tried(lambda: seed_is_current(repo))
            finally:
                globals()["extract_tray"] = _real_extract
            _shipped = _tried(lambda: (repo / SEED_PAGE).read_text(encoding="utf-8"))
            report(_name_xtr, "#qbox{width:99%" in _now99 and "#qbox{width:100%" in _shipped and _cur99 is False,
                   _why_seed)
            _reshipped = _t / "reshipped-seed.html"
            globals()["REPO"] = repo                    # the repository `--reship-seed` reads
            try:
                with contextlib.redirect_stdout(io.StringIO()):
                    _rc7 = _tried(main, ["--reship-seed", "--out", str(_reshipped)])
            finally:
                globals()["REPO"] = _real_repo
            report(_name_reship, _rc7 == 0 and _reshipped.read_text(encoding="utf-8") == seed_now(repo),
                   f"{_rc7}; {_why_seed}")

        # Backlog #783 F2, review r1 (F1, X1-M1; F2): the same four cases on repositories whose seed files are broken,
        # and on a healthy one, through the recorder and the printer the suite itself uses.
        _wide = good.replace("#qbox{b:2}", "#qbox{width:100%}")
        _sr6 = _seed_repo("broken-seed-repo", {"2026-01-01-topic-old.html": _wide}, content)
        _whole = {SEED_FRAGMENT: content.encode("utf-8"), SEED_PAGE: str(_tried(seed_now, _sr6)).encode("utf-8")}
        _ran, _printed = [], []
        for _broken, _bytes in ((None, b""), (SEED_FRAGMENT, None), (SEED_FRAGMENT, b"\xff"), (SEED_PAGE, None),
                                (SEED_PAGE, b"\xff")):
            for _rel, _b in {**_whole, **({_broken: _bytes} if _broken else {})}.items():
                (_sr6 / _rel).unlink(missing_ok=True)
                if _b is not None:
                    (_sr6 / _rel).write_bytes(_b)
            _got: list[tuple[str, bool, str]] = []
            _end = [_tried(_fn, _sr6, _recorder(_got)) for _fn in (_remedy_case, _shipped_cases)]
            _ran.append((_end, [_ok for _, _ok, _ in _got]))
            with contextlib.redirect_stdout(io.StringIO()) as _o:
                _print_cases(_got)
            _printed.append((_broken, _o.getvalue().splitlines()))
        case("⭐ backlog #783 F2 (review r1): a seed fragment or a seed page that is missing, or is not UTF-8, turns the "
             "cases that read it red and no other, and every one of them still runs",
             _ran == [([None, None], _oks) for _oks in ([True] * 4, [True, False, False, False],
                      [True, False, False, False], [False, False, False, True], [False, False, False, True])],
             str(_ran))
        case("⭐ backlog #783 F2 (review r1): the reason a red case was given is PRINTED under its [FAIL] line, naming the "
             "broken file, and a green case prints none",
             all(len([_l for _l in _ls9 if _l.startswith("  [FAIL] ")]) == (3 if _broken else 0)
                 and all(_n.startswith("    why: ") and _broken in _n for _l, _n in zip(_ls9, _ls9[1:] + [""])
                         if _l.startswith("  [FAIL] "))
                 and len(_ls9) == (7 if _broken else 4) for _broken, _ls9 in _printed))
        # Backlog #918: the newest page itself is at fault, at two names, beside a healthy older page and a whole seed: it
        # is not UTF-8, or (review r1, CL1-L4) it holds the tray's markers and no whole tray, or no <style> block.
        for _rel, _b in _whole.items():
            (_sr6 / _rel).write_bytes(_b)

        def _bad_newest(_n, _bytes):
            """The three shipped-seed cases with this newest page: (what ended them, per case: passed, its reason names
            the page, the seed fragment, the seed page, a raw decoding error). The last case's reason starts with what
            --reship-seed said, up to a "; ", and the page must be named there."""
            (_sr6 / "docs" / "explainers" / _n).write_bytes(_bytes)
            _got = []
            _end = _tried(_shipped_cases, _sr6, _recorder(_got))
            (_sr6 / "docs" / "explainers" / _n).unlink()
            return _end, [(_ok, _n in _why.partition("; ")[0], SEED_FRAGMENT in _why, SEED_PAGE in _why, "raised: Unicode" in _why)
                          for _, _ok, _why in _got]
        _names = ("2098-01-01-topic-a.html", "2099-01-01-topic-b.html")
        _bad_pages = [_bad_newest(_n, _wide.encode("utf-8") + b"\xff") for _n in _names]
        case("⭐ backlog #918: when the newest page with a tray is not UTF-8, every red seed case names THAT page and never "
             "the healthy seed fragment, and --reship-seed refuses by name instead of raising",
             _bad_pages == [(None, [(False, True, False, False, False)] * 3)] * 2, str(_bad_pages))
        _bad_trays = [_bad_newest(_n, _b.encode("utf-8")) for _n, _b in zip(_names, (
            "<style></style>" + " ".join(TRAY_MARKERS), _wide.replace("<style>", "<style media=all>")))]
        case("⭐ backlog #918 (review r1): ...and so does a newest page whose tray is incomplete, or that has no <style> "
             "block: that page is named, never the healthy seed",
             _bad_trays == [(None, [(False, True, False, False, False)] * 3)] * 2, str(_bad_trays))
        _reads = _wide.replace("#qbox{width:100%}", "#qbox{width:100%;color:var(--nobody)}")
        _unmet = [_bad_newest(_n, _reads.encode("utf-8")) for _n in _names]
        case("backlog #918 (review r1): a tray that cannot be joined to the seed's fragment, where either may be at fault, "
             "names the page as well as the fragment, and --reship-seed names the page",
             _unmet == [(None, [(False, True, True, False, False)] * 3)] * 2, str(_unmet))
        # A repository with no page set and no shipped seed: the repo parameter is READ, not a constant. Written by the
        # suite, so it runs in any project (backlog #918: it sat in the branch below and was skipped without a word).
        _bare = _t / "bare-repo"
        (_bare / "docs" / "explainers").mkdir(parents=True, exist_ok=True)
        case("a repository with no tray-bearing page has no seed: seed_now is None and the seed is not current "
             "(the repo parameter is read, S6 r5)",
             seed_now(_bare) is None and seed_is_current(_bare) is False)

        def _shipped_half(ours, repo, report, not_run):
            """The cases on the seed `repo` ships: run when it is this repository (`ours`), else each NOT RUN by name."""
            if ours:
                _shipped_cases(repo, report)
            else:
                for _n in (_name_seed, _name_xtr, _name_reship):
                    not_run(_n, f"this is not this repository (it holds no {fixture_git.SOURCE_MARKER})")

        _in_ours, _elsewhere = ([], []), ([], [])
        for _ours, (_rec, _skipped) in ((True, _in_ours), (False, _elsewhere)):
            _shipped_half(_ours, _sr6, _recorder(_rec), lambda n, why, to=_skipped: to.append(n))
        case("⭐ backlog #918: outside this repository every case on the shipped seed is NOT RUN by name — the same names "
             "that run inside it, so passed plus NOT RUN is the declared count",
             len(_in_ours[0]) > 0 and [_n for _n, _, _ in _in_ours[0]] == _elsewhere[1]
             and (_in_ours[1], _elsewhere[0]) == ([], []), str((_in_ours, _elsewhere)))
        _shipped_half(fixture_git.is_source_repository(REPO), REPO, case, fixture_git.not_run)

    # ── COMPREHENSIBILITY SUITE Task 8 (Q4-A; backlog #813 item 2): THE COMPOSER READS THE TYPE ─────────────────
    # `compose_kind`'s four rules, each driven through `main` in-process, with the served root and the cwd (the
    # repository `walks` falls back to) both inside a temporary directory — never the reader's ~/explainers.
    import page_markup as _pm
    with tempfile.TemporaryDirectory() as _td8:
        _t8 = pathlib.Path(_td8)
        _today = f"{_dt.date.today():%Y-%m-%d}"
        _tray8 = _t8 / "tray.html"
        _tray8.write_text(good, encoding="utf-8")
        _cwd8 = _t8 / "cwd-repo"
        (_cwd8 / "docs" / "superpowers" / "specs").mkdir(parents=True)
        (_cwd8 / "docs" / "superpowers" / "specs" / "x.md").write_text("# x\n", encoding="utf-8")
        _TOPIC = '<meta name="page-type" content="topic">'
        _WALKS = '<meta name="walks" content="docs/superpowers/specs/x.md">'
        _WALK = '<meta name="page-type" content="walkthrough">' + _WALKS
        _n8 = [0]

        def _dir8(stem: str = "d") -> pathlib.Path:
            _n8[0] += 1
            d = _t8 / f"{stem}{_n8[0]}"
            d.mkdir()
            return d

        def _frag8(head: str, tail: str = "") -> pathlib.Path:
            f = _dir8("frag") / "f.html"
            f.write_text(head + content + tail, encoding="utf-8")
            return f

        def _main8(argv: list[str], root: pathlib.Path, cwd: pathlib.Path = _cwd8) -> tuple[object, str]:
            """(rc or the refusal text, stderr): main() with cwd and EXPLAINER_SERVE_ROOT set, then restored."""
            err = io.StringIO()
            old_cwd, old_root = os.getcwd(), os.environ.get("EXPLAINER_SERVE_ROOT")
            os.chdir(cwd)
            os.environ["EXPLAINER_SERVE_ROOT"] = str(root)
            try:
                with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(err):
                    try:
                        rc: object = main(argv)
                    except SystemExit as _e:
                        rc = f"refused: {_e}"
            finally:
                os.chdir(old_cwd)
                if old_root is None:
                    os.environ.pop("EXPLAINER_SERVE_ROOT", None)
                else:
                    os.environ["EXPLAINER_SERVE_ROOT"] = old_root
            return rc, err.getvalue()

        def _ls(d: pathlib.Path) -> list[str]:
            return sorted(q.name for q in d.iterdir()) if d.is_dir() else []

        def _metas(text: str) -> tuple[int, int]:
            return len(_pm._meta_contents(text, _pm.TYPE_META)), len(_pm._meta_contents(text, _pm.WALKS_META))

        _src8 = ["--source", str(_tray8)]
        # 8.1 / 8.2: the default name carries the type
        _r1 = _dir8("served")
        _rc1, _ = _main8(["--content", str(_frag8(_WALK)), "--slug", "x"] + _src8, _r1)
        _p1 = _r1 / f"{_today}-walkthrough-x.html"
        case("comp-suite 8.1: a walkthrough's default name is <date>-walkthrough-<slug>.html, never -brief-",
             _rc1 == 0 and _p1.is_file() and not any("-brief-" in n for n in _ls(_r1)))
        _r2 = _dir8("served")
        _rc2, _ = _main8(["--content", str(_frag8(_TOPIC + SUBJECT_LINE)), "--slug", "x"] + _src8, _r2)
        case("comp-suite 8.2: a topic's default name is <date>-topic-<slug>.html",
             _rc2 == 0 and (_r2 / f"{_today}-topic-x.html").is_file() and not any("-brief-" in n for n in _ls(_r2)))
        # 8.3: the page carries the fragment's declaration, once
        _p1_text = _p1.read_text(encoding="utf-8") if _p1.is_file() else ""
        case("comp-suite 8.3: the composed page declares walkthrough, and walks the fragment's document",
             # the count first: page_type RAISES on a doubled declaration, which would abort the suite, not fail this
             _p1.is_file() and _metas(_p1_text) == (1, 1) and _pm.page_type(_p1_text) == "walkthrough"
             and _pm.walks(_p1_text) == "docs/superpowers/specs/x.md")
        # 8.4: a recompose of the copied fragment still holds one of each
        _again = _dir8("again") / "again.html"
        _sib1 = _r1 / f"{_today}-walkthrough-x.fragment.html"
        _rc4, _ = _main8(["--content", str(_sib1), "--slug", "x", "--out", str(_again)] + _src8, _r1)
        case("comp-suite 8.4: recomposing the copied fragment leaves exactly one page-type and one walks meta",
             _rc4 == 0 and _again.is_file() and _metas(_again.read_text(encoding="utf-8")) == (1, 1))

        def _refused8(head: str, tail: str = "", extra: list[str] | None = None) -> tuple[object, str, list[str]]:
            r = _dir8("served")
            rc, err = _main8(["--content", str(_frag8(head, tail)), "--slug", "x"] + _src8 + (extra or []), r)
            return rc, err, _ls(r)
        # 8.5 / 8.6 / 8.12: a declaration page_type refuses is refused before anything is written
        _rc5, _err5, _ls5 = _refused8(_TOPIC + '<meta name="page-type" content="walkthrough">')
        case("comp-suite 8.5: a fragment declaring two types is refused, exit 2, naming both, nothing written",
             (_rc5, "topic" in _err5 and "walkthrough" in _err5, _ls5) == (2, True, []))
        _rc6, _err6, _ls6 = _refused8('<meta name="page-type" content="brief">')
        case("comp-suite 8.6: an unknown type is refused, exit 2, naming it, nothing written",
             (_rc6, "'brief'" in _err6, _ls6) == (2, True, []))
        _rc12, _err12, _ls12 = _refused8('<meta name="page-type" content="walkthrough">' + _WALKS, _TOPIC)
        case("comp-suite 8.12: walkthrough in the head and topic after </style> is refused, both named, nothing written",
             (_rc12, "topic" in _err12 and "walkthrough" in _err12, _ls12) == (2, True, []))
        # 8.7: untyped, no generated slug, no --out
        _rc7, _err7, _ls7 = _refused8("")
        case("comp-suite 8.7: an untyped fragment with no generated slug and no --out is refused, exit 2, the message "
             "naming the meta line to add",
             (_rc7, _TOPIC in _err7, _ls7) == (2, True, []))
        # 8.8: a generated page composes as today, for each generated type (the suite's OWN literal)
        _GEN8 = ("goal-tree", "backlog-table", "features", "goals")
        case("comp-suite 8.8 (identity): the composer's generated types are PAGE_TYPES minus HAND_TYPES, and the "
             "suite's own four",
             set(GENERATED_TYPES) == set(_pm.PAGE_TYPES) - set(_pm.HAND_TYPES) == set(_GEN8))
        _untyped8 = _frag8("")
        _gen_pages, _gen_rcs = [], []
        for _slug8 in _GEN8:
            _o8 = _dir8("gen") / "page.html"
            _rc8, _ = _main8(["--content", str(_untyped8), "--slug", _slug8, "--out", str(_o8)] + _src8,
                             _dir8("served"))
            _gen_rcs.append(_rc8)
            _gen_pages.append(re.sub(r"\d{4}-\d{2}-\d{2} \d{2}:\d{2}", "",
                                     _o8.read_text(encoding="utf-8")) if _o8.is_file() else None)
        case("comp-suite 8.8: an untyped fragment with --out and each generated slug composes, the four pages are "
             "byte-equal once the build time is cut, and none holds a page-type meta",
             _gen_rcs == [0, 0, 0, 0] and None not in _gen_pages and len(set(_gen_pages)) == 1
             and _metas(_gen_pages[0] or "") == (0, 0))
        # 8.10: a walkthrough with no walks, or a walks naming a missing file
        _rc10a, _, _ls10a = _refused8('<meta name="page-type" content="walkthrough">')
        _rc10b, _, _ls10b = _refused8('<meta name="page-type" content="walkthrough">'
                                      '<meta name="walks" content="docs/superpowers/specs/missing.md">')
        case("comp-suite 8.10: a walkthrough with no walks, or one naming a missing document, is refused, exit 2 each",
             (_rc10a, _ls10a, _rc10b, _ls10b) == (2, [], 2, []))
        # 8.11: walks resolves against the served project, never the cwd
        _ra, _rb = _t8 / "repo-a", _t8 / "repo-b"
        for _rr in (_ra, _rb):
            (_rr / "docs" / "superpowers" / "specs").mkdir(parents=True)
            (_rr / "docs" / "superpowers" / "specs" / "x.md").write_text("# x\n", encoding="utf-8")
        (_rb / "docs" / "explainers").mkdir()
        _rc11a, _ = _main8(["--content", str(_frag8(_WALK)), "--slug", "x", "--out", str(_dir8("o") / "p.html")]
                           + _src8, _rb / "docs" / "explainers", cwd=_ra)
        (_rb / "docs" / "superpowers" / "specs" / "x.md").unlink()
        _o11 = _dir8("o") / "p.html"
        _rc11b, _err11 = _main8(["--content", str(_frag8(_WALK)), "--slug", "x", "--out", str(_o11)] + _src8,
                                _rb / "docs" / "explainers", cwd=_ra)
        case("comp-suite 8.11: walks resolves against the served project — composes, then refused naming that "
             "project's path once its copy is gone (the cwd's copy does not satisfy it)",
             (_rc11a, _rc11b, str(_rb / "docs" / "superpowers" / "specs" / "x.md") in _err11, _o11.exists())
             == (0, 2, True, False))
        # 8.13: a new hand-written page with --out and no type is refused; over an existing untyped page it recomposes
        _d13 = _dir8("fresh")
        _o13 = _d13 / "2026-12-09-x.html"
        _argv13 = ["--content", str(_untyped8), "--slug", "x", "--out", str(_o13)] + _src8
        _rc13a, _err13 = _main8(_argv13, _dir8("served"))
        _ls13a = _ls(_d13)
        _o13.write_text(good, encoding="utf-8")
        _rc13b, _ = _main8(_argv13, _dir8("served"))
        _t13 = _o13.read_text(encoding="utf-8")
        case("comp-suite 8.13: an untyped fragment with --out naming a new page is refused (exit 2, the meta line "
             "named, neither the page nor its fragment copy written); over an existing untyped page it recomposes",
             (_rc13a, _TOPIC in _err13, _ls13a, _rc13b, _t13 != good and has_tray(_t13))
             == (2, True, [], 0, True))
        # 8.14: a generated slug with no --out is a new hand-written page
        _r14 = _dir8("served")
        _rc14, _ = _main8(["--content", str(_untyped8), "--slug", "goals"] + _src8, _r14)
        case("comp-suite 8.14: a generated slug with no --out is refused, exit 2, nothing written",
             (_rc14, _ls(_r14)) == (2, []))
        # 8.15: --replaces names the page a private-folder compose replaces
        _legacy = _t8 / "legacy.html"
        _legacy.write_text(good, encoding="utf-8")
        _typedp = _t8 / "typed.html"
        _typedp.write_text(_TOPIC + good, encoding="utf-8")
        _missing = _t8 / "no-such-page.html"
        _res15 = []
        for _fr in (_untyped8, _frag8(_TOPIC + SUBJECT_LINE)):
            for _pg in (_missing, _legacy, _typedp):
                _priv = _dir8("private")
                _o15 = _priv / "p.html"
                _before15 = _pg.read_bytes() if _pg.is_file() else None
                _rc15, _err15 = _main8(["--content", str(_fr), "--slug", "x", "--out", str(_o15),
                                        "--replaces", str(_pg)] + _src8, _dir8("served"))
                _after15 = _pg.read_bytes() if _pg.is_file() else None
                _res15.append((_rc15, _o15.is_file(), _before15 == _after15,
                               "'topic'" in _err15 if _pg == _typedp and _rc15 else None))
        case("comp-suite 8.15: --replaces — untyped over a missing page refused, over an untyped page composed (the "
             "page untouched), over a topic page refused naming topic; a typed fragment composes all three times",
             _res15 == [(2, False, True, None), (0, True, True, None), (2, False, True, True),
                        (0, True, True, None), (0, True, True, None), (0, True, True, None)])

        # backlog #959: the replaced page's type is asked for outside its head too, and only its type: a legacy page with
        # another stray declaration is what a recompose repairs
        _res959 = []
        for _m in (_TOPIC, '<meta name="historical" content="old">'):
            _legacy.write_text(good + _m, encoding="utf-8")
            _o959 = _dir8("private") / "p.html"
            _rc959, _err959 = _main8(["--content", str(_untyped8), "--slug", "x", "--out", str(_o959),
                                      "--replaces", str(_legacy)] + _src8, _dir8("served"))
            _res959.append((_rc959, "the page-type meta ('topic')" in _err959, _o959.is_file()))
        case("backlog #959: an untyped fragment over a page that writes its page-type outside its head is refused, naming "
             "it; over one that writes only a historical mark there it recomposes",
             _res959 == [(2, True, False), (0, False, True)], str(_res959))

        # ── backlog #475 Task 2: A TOPIC FRAGMENT DECLARES ITS SUBJECT, OR DOES NOT COMPOSE ─────────────────────
        # Read through `page_markup.subject`; only the page's HEAD counts (`compose` puts everything after the
        # fragment's first `</style>` in the body).
        def _subj(value: str) -> str:
            return f'<meta name="{_pm.SUBJECT_META}" content="{value}">'

        def _head_subjects(page: pathlib.Path) -> list[str] | None:
            if not page.is_file():
                return None
            return _pm._meta_contents(page.read_text(encoding="utf-8").split("</head>", 1)[0], _pm.SUBJECT_META)

        _forms21 = ("backlog #475", "node:page-suite", "PR #12", "concept")
        _res21, _pages21 = [], {}
        for _f21 in _forms21:
            _r21 = _dir8("served")
            _rc21, _ = _main8(["--content", str(_frag8(_TOPIC + _subj(_f21))), "--slug", "x"] + _src8, _r21)
            _pages21[_f21] = (_r21, _r21 / f"{_today}-topic-x.html")
            _res21.append((_rc21, _head_subjects(_pages21[_f21][1])))
        case("backlog #475 2.1: a topic with each of the four subject forms composes, its page's head holding exactly "
             "one subject meta, equal to the fragment's",
             _res21 == [(0, [_f]) for _f in _forms21], str(_res21))
        _d22 = _dir8("fresh")
        _rc22, _err22 = _main8(["--content", str(_frag8(_TOPIC)), "--slug", "x", "--out", str(_d22 / "p.html")]
                               + _src8, _dir8("served"))
        case("backlog #475 2.2: a NEW topic page with no subject is refused, exit 2, the message holding the meta "
             "line and the four forms, the output directory unchanged",
             (_rc22, _subj("concept") in _err22, all(_f in _err22 for _f in _pm.SUBJECT_FORMS), _ls(_d22))
             == (2, True, True, []), _err22)
        _res23 = []
        for _bad23 in ("goal:x", "backlog 5"):
            _rc23, _err23, _ls23 = _refused8(_TOPIC + _subj(_bad23))
            _res23.append((_rc23, all(_f in _err23 for _f in _pm.SUBJECT_FORMS), _ls23))
        case("backlog #475 2.3: a NEW topic page with an unknown subject (goal:x; backlog 5) is refused, exit 2 each, "
             "naming the four forms, nothing written",
             _res23 == [(2, True, [])] * 2, str(_res23))
        _o24 = _dir8("legacy") / "2026-12-09-x.html"
        _o24.write_text(good, encoding="utf-8")
        _rc24, _ = _main8(["--content", str(_untyped8), "--slug", "x", "--out", str(_o24)] + _src8, _dir8("served"))
        case("backlog #475 2.4: a legacy page with no subject is NOT refused — an untyped fragment recomposed over an "
             "existing untyped page composes, exit 0, its head holding no subject meta",
             (_rc24, _head_subjects(_o24), _o24.read_text(encoding="utf-8") != good) == (0, [], True))
        _o25 = _dir8("gen") / "page.html"
        _rc25, _ = _main8(["--content", str(_untyped8), "--slug", "backlog-table", "--out", str(_o25)] + _src8,
                          _dir8("served"))
        case("backlog #475 2.5: a generated page is not asked — untyped, --slug backlog-table --out, composes, exit 0, "
             "its head holding no subject meta",
             (_rc25, _head_subjects(_o25)) == (0, []))
        _rc26, _err26, _ls26 = _refused8(_WALK + _subj("concept"))
        case("backlog #475 2.6: a walkthrough declaring a subject is refused, exit 2, naming walks, nothing written",
             (_rc26, _pm.WALKS_META in _err26 and _pm.SUBJECT_META in _err26, _ls26) == (2, True, []), _err26)
        _o27 = _dir8("legacy") / "2026-12-09-x.html"
        _o27.write_text(good, encoding="utf-8")
        _rc27, _err27 = _main8(["--content", str(_frag8(_subj("concept"))), "--slug", "x", "--out", str(_o27)]
                               + _src8, _dir8("served"))
        case("backlog #475 2.7: an untyped fragment declaring a subject is refused, exit 2, the existing page "
             "unchanged and no fragment copy written",
             (_rc27, _o27.read_text(encoding="utf-8") == good, _ls(_o27.parent)) == (2, True, [_o27.name]), _err27)
        _rc28, _err28, _ls28 = _refused8(_TOPIC + _subj("concept") + _subj("PR #3"))
        case("backlog #475 2.8: a topic declaring two subjects is refused, exit 2, naming both, nothing written",
             (_rc28, "'concept'" in _err28 and "'PR #3'" in _err28, _ls28) == (2, True, []), _err28)
        _r29, _p29 = _pages21["backlog #475"]
        _o29 = _dir8("again") / "again.html"
        _rc29, _ = _main8(["--content", str(_r29 / f"{_today}-topic-x.fragment.html"), "--slug", "x",
                           "--out", str(_o29)] + _src8, _r29)
        case("backlog #475 2.9: recomposing from the fragment copied beside a page keeps exactly one subject meta, "
             "the same",
             (_rc29, _head_subjects(_o29)) == (0, ["backlog #475"]))
        _nodocs = _dir8("nodocs")
        _r210 = _dir8("served")
        _rc210, _err210 = _main8(["--content", str(_frag8(_TOPIC + _subj("backlog #999999"))), "--slug", "x"]
                                 + _src8, _r210, cwd=_nodocs)
        case("backlog #475 2.10: the composer never opens the backlog or the node tree — a topic about backlog "
             "#999999 composes from a directory with no docs/",
             (_rc210, _head_subjects(_r210 / f"{_today}-topic-x.html")) == (0, ["backlog #999999"]), _err210)
        _d212 = _dir8("fresh")
        _rc212, _err212 = _main8(["--content", str(_frag8(_TOPIC, _subj("concept"))), "--slug", "x",
                                  "--out", str(_d212 / "p.html")] + _src8, _dir8("served"))
        case("backlog #475 2.12: a subject after the fragment's first </style> is refused, exit 2, the message "
             "holding </style>, the output directory unchanged",
             (_rc212, "</style>" in _err212, _ls(_d212)) == (2, True, []), _err212)

        # backlog #959: each of the four, written where no reader sees it (the topic beside it is complete), is refused
        _r959 = [_refused8(_TOPIC + _subj("concept") + f"<template>{_m}</template>") for _m in (
            _TOPIC, _WALKS, _subj("PR #3"), '<meta name="historical" content="old">')]
        case("backlog #959: a page-type, walks, subject or historical declaration inside a <template> is refused, "
             "exit 2, naming it, nothing written",
             [(rc, f"the {n} meta (" in err, ls) for (rc, err, ls), n in
              zip(_r959, ("page-type", "walks", "subject", "historical"))] == [(2, True, [])] * 4, str(_r959)[:300])
        # The page's head is what `compose` puts there: the fragment up to its first </style>, not the whole fragment
        _k959 = [_refused8(f"{_TOPIC}{a}<style>a{{}}</style>{b}") for a, b in (
            ("", _subj("concept")), (_subj("concept"), ""))]
        case("backlog #959: a subject straight after the fragment's first </style> is refused, naming it; the same one "
             "before it composes",
             [(rc, "the subject meta ('concept')" in err, bool(ls)) for rc, err, ls in _k959]
             == [(2, True, False), (0, False, True)], str(_k959)[:300])

        # ── backlog #475 Task 2b: THE TOPIC PAGE SHOWS ITS SUBJECT, AS A LINK TO ITS HOME ────────────────────────
        # Every call through `_try8`: a missing name is a failing case, never an aborted suite.
        def _try8(fn):
            try:
                return fn()
            except Exception as exc:  # noqa: BLE001 — reported as the case's value
                return ("raised", type(exc).__name__, str(exc))

        def _text8(page: pathlib.Path) -> str:
            return page.read_text(encoding="utf-8") if page.is_file() else ""

        def _lines8(text: str) -> list[str]:
            return re.findall(r'<p class="subject-of">.*?</p>', text, flags=re.S)

        _p2b1 = _text8(_pages21["backlog #475"][1])
        # the composer's own provenance bar (`chrome-slot`) and column lead the body; the line leads what the fragment brings
        _body2b1 = re.sub(r'^\s*<div class="chrome-slot">.*?</div></div>(?:\s*<div class="ex-column">)?', "", _p2b1.split("<body>", 1)[-1],
                          count=1, flags=re.S)
        case("backlog #475 2b.1: a row subject links to its row — one subject-of element, the body's first element "
             'after the composer\'s provenance bar, holding one <a href="/backlog-table#i475">backlog #475</a>',
             (_lines8(_p2b1), _body2b1.lstrip().startswith('<p class="subject-of">'))
             == (['<p class="subject-of">About <a href="/backlog-table#i475">backlog #475</a></p>'], True),
             str(_lines8(_p2b1)))
        _l2b2 = _lines8(_text8(_pages21["node:page-suite"][1]))
        # ⟳ r1 (R1-CL-L1): the whole element, so the visible text `node:page-suite` is held too, not only the href
        case("backlog #475 2b.2: a node subject links to its node on /goals",
             _l2b2 == ['<p class="subject-of">About <a href="/goals#goal-page-suite">node:page-suite</a></p>'],
             str(_l2b2))
        _l2b3 = _try8(lambda: subject_line_html(("PR", "12"), "o/r"))
        case("backlog #475 2b.3: a PR subject links to the PR",
             isinstance(_l2b3, str) and _l2b3.count('<a href="https://github.com/o/r/pull/12">PR #12</a>') == 1
             and len(_lines8(_l2b3)) == 1, str(_l2b3))
        _l2b4 = _try8(lambda: subject_line_html(("PR", "12"), None))
        case("backlog #475 2b.4: a PR with no GitHub origin is text, not a link",
             isinstance(_l2b4, str) and len(_lines8(_l2b4)) == 1 and "PR #12" in _l2b4 and "<a" not in _l2b4,
             str(_l2b4))
        _c2b5 = _TOPIC + _subj("concept") + content
        _drawn2b5 = _try8(lambda: compose_page(with_subject_line(_c2b5, subject_line_html(_pm.subject(_c2b5), "o/r")),
                                               "T", good, "2026-01-01 00:00"))
        case("backlog #475 2b.5: a concept page draws nothing — no subject-of anywhere, and the page equals the one "
             "composed with with_subject_line bypassed, byte for byte",
             "subject-of" not in _text8(_pages21["concept"][1]) and _pages21["concept"][1].is_file()
             and _drawn2b5 == compose_page(_c2b5, "T", good, "2026-01-01 00:00"))
        # ⟳ CI fixture-variation (PR #745): 2b.5 alone passed with_subject_line and compose_page one value each,
        # so no case could tell those parameters from constants. 2b.11 drives them at other values.
        _cp11 = lambda t, src, at: _try8(lambda: compose_page(_c2b5, t, src, at))   # noqa: E731
        _w2b11 = (_try8(lambda: with_subject_line("<style>a{}</style><p>b</p><style>c{}</style>",
                                                  '<p class="s">L</p>')),
                  _try8(lambda: with_subject_line("<p>no style element</p>", "<p>M</p>")),
                  _try8(lambda: compose_page(with_subject_line(_c2b5, ""), "Another title", _nested,
                                             "2026-02-02 02:02")),
                  _cp11("Another title", _nested, "2026-02-02 02:02"),
                  _cp11("Third title", _nested, "2026-02-02 02:02"),
                  _cp11("Another title", good, "2026-02-02 02:02"),
                  _cp11("Another title", _nested, "2026-03-03 03:03"))
        case("backlog #475 2b.11: with_subject_line puts the line right after the FIRST </style> of two, returns a "
             "fragment with no </style> unchanged, and an empty line composes the same page as no line at all; "
             "compose_page reads its title, src_text and generated_at — changing any one alone changes the page",
             _w2b11[0] == '<style>a{}</style><p class="s">L</p><p>b</p><style>c{}</style>'
             and _w2b11[1] == "<p>no style element</p>"
             and all(isinstance(_x, str) for _x in _w2b11[2:]) and _w2b11[2] == _w2b11[3]
             and "Another title" in _w2b11[3] and "Third title" in _w2b11[4] and "2026-03-03 03:03" in _w2b11[6]
             and len({_w2b11[3], _w2b11[4], _w2b11[5], _w2b11[6]}) == 4,
             str(_w2b11)[:300])
        _copy2b6 = _text8(_r29 / f"{_today}-topic-x.fragment.html")
        case("backlog #475 2b.6: the fragment copied beside the page holds no subject-of, and a recompose from that "
             "copy holds exactly one subject-of element",
             (bool(_copy2b6), "subject-of" in _copy2b6, len(_lines8(_text8(_o29))),
              _text8(_o29).count("subject-of\"")) == (True, False, 1, 1))
        _id2b7 = []
        for _k7, _lit7, _kl7 in ((("backlog", "7"), "/backlog-table#i7", _pm.key_link("backlog", "7")),
                                 (("node", "alpha"), "/goals#goal-alpha", _pm.key_link("node", "alpha", view="goals")),
                                 (("PR", "3"), "https://github.com/o/r/pull/3", _pm.key_link("PR", "3", "o/r"))):
            _h7 = re.findall(r'href="([^"]*)"', str(_try8(lambda k=_k7: subject_line_html(k, "o/r"))))
            _id2b7.append((_h7, _h7 == [_lit7] == [_kl7]))
        case("backlog #475 2b.7 (identity): each subject line's href is the suite's own literal AND key_link's value",
             all(_ok7 for _, _ok7 in _id2b7), str(_id2b7))
        _linked2b8 = _try8(lambda: _pm.link_html(_p2b1, "o/r"))
        _nested2b8 = [t for t in _pm.page_tokens(_linked2b8)[0] if t.kind == "start" and t.tag == "a" and t.in_a] \
            if isinstance(_linked2b8, str) else None
        case("backlog #475 2b.8: the final link pass leaves the subject line alone — byte-equal before and after, and "
             "no <a> inside an <a>",
             isinstance(_linked2b8, str) and len(_lines8(_p2b1)) == 1
             and _lines8(_linked2b8) == _lines8(_p2b1) and _nested2b8 == [], str(_lines8(_linked2b8)))
        # ⟳ r1 (R1-CL-L4): renamed to say what it CAN witness. It holds by construction — `compose_kind` refuses the
        # only input that could draw a line here (an untyped fragment carrying a subject, 2.7) before `main` draws —
        # so it is NOT coverage of `main`'s `kind == "topic"` condition (drawing for every kind leaves it green).
        case("backlog #475 2b.9: an untyped or a generated compose holds no subject-of element — by construction, "
             "since an untyped fragment with a subject is refused before any line is drawn",
             (_o24.is_file(), _o25.is_file(), "subject-of" in _text8(_o24), "subject-of" in _text8(_o25))
             == (True, True, False, False))
        # ⟳ r1 (R1-CL-M1): a PR subject driven END TO END through `main`. The served root is `<proj>/docs/explainers`,
        # `<proj>` a git repository whose origin is GitHub `o/r`, so `walk_repo` gives `<proj>` and `origin_repo` `o/r`;
        # the cwd (`_cwd8`) is NOT a repository, so reading the origin from the cwd instead draws no link.
        import subprocess
        _proj10 = _dir8("proj")
        _git10 = [_try8(lambda c=c: subprocess.run(["git", "-C", str(_proj10)] + c, capture_output=True,
                                                   text=True, timeout=30).returncode)
                  for c in (["init", "-q"], ["remote", "add", "origin", "https://github.com/o/r.git"])]
        _r10 = _proj10 / "docs" / "explainers"
        _r10.mkdir(parents=True)
        _rc10, _err10 = _main8(["--content", str(_frag8(_TOPIC + _subj("PR #12"))), "--slug", "x"] + _src8, _r10)
        _l10 = _lines8(_text8(_r10 / f"{_today}-topic-x.html"))
        case("backlog #475 2b.10: a PR subject composed through main links to the PR on the origin of the repository "
             "the served root is in",
             (_git10, _rc10, _l10)
             == ([0, 0], 0, ['<p class="subject-of">About <a href="https://github.com/o/r/pull/12">PR #12</a></p>']),
             f"{_git10} {_rc10} {_l10} {_err10[-300:]}")

        # ── backlog #814 part 2: A HISTORICAL FRAGMENT COMPOSES WITH ITS BANNER, DRAWN ONCE ─────────────────────────
        # `main` draws `page_markup.with_historical_banner` into what it composes, for every kind; the fragment copied
        # beside the page stays undrawn, so a recompose from it draws the banner once. Driven END TO END through `main`.
        def _banners(text: str) -> int:
            return sum(1 for _k, _a, _tg, _at, _r in _pm._events(text) if _k == "start"
                       and "historical-banner" in (dict(_at).get("class") or "").split())

        def _body_h(text: str) -> str:
            return re.sub(r'^\s*<div class="chrome-slot">.*?</div></div>(?:\s*<div class="ex-column">)?', "", text.split("<body>", 1)[-1],
                          count=1, flags=re.S).lstrip()

        _HIST = '<meta name="historical" content="a status brief of 2026-08-17">'
        _oH1 = _dir8("legacy") / "2026-08-17-brief-x.html"
        _oH1.write_text(good, encoding="utf-8")
        _rcH1, _errH1 = _main8(["--content", str(_frag8(_HIST)), "--slug", "x", "--out", str(_oH1)] + _src8,
                               _dir8("served"))
        _pH1, _copyH1 = _text8(_oH1), _text8(_oH1.parent / "2026-08-17-brief-x.fragment.html")
        case("backlog #814 H.c1: an untyped fragment declaring historical, recomposed over its legacy page, shows ONE "
             "banner for its reason as the body's first element after the provenance bar; the fragment copied beside "
             "it keeps the mark and holds no banner",
             (_rcH1, _banners(_pH1), _body_h(_pH1).startswith('<div class="historical-banner"'),
              "a status brief of 2026-08-17." in _pH1, _banners(_copyH1), _HIST in _copyH1)
             == (0, 1, True, True, 0, True), f"{_rcH1} {_banners(_pH1)} {_body_h(_pH1)[:160]!r} {_errH1[-300:]}")
        _rH2 = _dir8("served")
        _rcH2, _errH2 = _main8(["--content", str(_frag8(_TOPIC + _subj("PR #12")
                                                        + '<meta name="historical" content="an old page">')),
                                "--slug", "x"] + _src8, _rH2)
        _pH2 = _text8(_rH2 / f"{_today}-topic-x.html")
        _bH2 = _body_h(_pH2)
        case("backlog #814 H.c2: a topic page declaring historical shows the banner for ITS reason first, above its "
             "subject line; the same topic with no mark shows none",
             (_rcH2, _banners(_pH2), _bH2.startswith('<div class="historical-banner"'),
              0 <= _bH2.find("historical-banner") < _bH2.find('class="subject-of"'), "an old page." in _pH2,
              _banners(_text8(_pages21["PR #12"][1])))
             == (0, 1, True, True, True, 0), f"{_rcH2} {_bH2[:200]!r} {_errH2[-300:]}")
        _oH3 = _dir8("again") / "again.html"
        _rcH3, _ = _main8(["--content", str(_oH1.parent / "2026-08-17-brief-x.fragment.html"), "--slug", "x",
                           "--out", str(_oH3), "--replaces", str(_oH1)] + _src8, _dir8("served"))
        case("backlog #814 H.c3: recomposing from that copy shows exactly one banner — drawing is never cumulative",
             (_rcH3, _banners(_text8(_oH3))) == (0, 1))
        _rcH4, _errH4, _lsH4 = _refused8(_TOPIC + _subj("concept") + _HIST + '<meta name="historical" content="b">')
        case("backlog #814 H.c4: a fragment declaring historical twice is refused, exit 2, naming the mark and both "
             "reasons, nothing written",
             (_rcH4, "historical" in _errH4 and "'b'" in _errH4 and "2026-08-17" in _errH4, _lsH4) == (2, True, []),
             _errH4[-300:])

    # ⛔ THE FAILURE LINE IS A CONTRACT, and this suite was not keeping it. `check-plan-code`'s
    # harness attributes a kill with `startswith("[FAIL] ")` then `[7:]`. This printed
    # `  ❌  <name>`, so the moment the file joined the mutation manifest all EIGHT entries
    # reported *"matched 0 red case(s) — caught by something else: []"* while every one of them
    # WAS being killed by the case it named. The empty list is the tell: nothing could see the
    # kill, which is indistinguishable from no kill at all.
    #
    # ⚠ This is the SECOND file to pay for it in two branches — `gen-backlog-page.py` did the
    # same thing, and `portable-practices` §22 was written FROM that failure and did not prevent
    # this one. A convention catches what you read; the pre-flight in `check-plan-code._self_test`
    # catches what is there.
    # (reporting happens in `self_test`, which survives an abort in this body)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
