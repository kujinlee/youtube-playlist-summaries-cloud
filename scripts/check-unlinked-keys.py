#!/usr/bin/env python3
"""Which keys in a hand-written explainer fragment does the reader have to look up by hand? (backlog #476)

WHY THIS EXISTS
---------------
The comprehensibility suite spec (`docs/superpowers/specs/2026-11-02-comprehensibility-suite-design.md`
§6 rows 7-8, §8 Q7) decided that explainer pages written before it are NOT rewritten, and that a check
instead REPORTS the keys in them a reader cannot follow: a `backlog #N`, a `PR #N` or a bare `#N` that is
not a link. This is that check.

WHAT IS HAND-WRITTEN. Every `docs/explainers/*.fragment.html`: a fragment is the composer's input, written
by an author (`page_chrome.py`'s docstring: "fragments ... are hand-authored"); the generated pages
(goal tree, backlog table, features, goals) are built by their generators and have no fragment.

THE RULE IS NOT RESTATED HERE. What a `#N` key is, what qualifies it, and what an inline-code quotation
is, are `check-reference-namespace.py`'s `BARE`, `QUALIFIER` and `in_inline_code`, imported, never
copied. This file adds only what is particular to HTML: the visible text, and the elements a key
inside is either linked or quoted.

WHAT COUNTS AS A KEY (each reported once, with its file and line):
  * `backlog #N` and `PR #N` / `pull request #N` -- the qualifier names a namespace a page can link to;
  * a bare `#N` -- no qualifier at all, which is the reference-namespace rule's own violation.
A `#N` another qualifier names (`Phase 6 #1`, `round #2`, `task #4`) is an ordinal or a namespace with no
page, and is not reported.

WHAT IS NOT JUDGED, BY CONSTRUCTION:
  * text inside `<a>` (it IS linked), `<code>`, `<pre>`, `<kbd>`, `<samp>` (a quotation), and a
    backtick span inside one text node (`in_inline_code`);
  * `<script>`, `<style>`, comments and every attribute -- so a CSS colour (`--fg:#333`,
    `style="color:#123"`) is never read; an entity (`&#39;`) is decoded before it is read, so it is
    never a key either.
  ⚠ BOUND: an UNCLOSED `<a>` or `<code>` hides every key after it; that is REPORTED as its own line
  (`unclosed`), never silent. A key whose qualifier sits more than 40 characters before it is read as
  bare -- the same window the namespace rule uses.

⛔ IT REPORTS, IT NEVER FAILS ON A FINDING (spec §6 row 8: "report, never fail"). Exit 0 with findings
printed. Its record is the CI log.

FAILS IF (exit 2, CANNOT RUN -- "cannot run" is never a pass):
  * the explainer directory is missing, holds ZERO fragments, or a fragment cannot be read as UTF-8.

  --self-test  runs the cases below, including backlog #476's own FAILS IF.
"""
from __future__ import annotations

import importlib.util
import re
import sys
from html.parser import HTMLParser
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SCRIPTS = Path(__file__).resolve().parent
EXPLAINERS_REL = "docs/explainers"
FRAGMENT_GLOB = "*.fragment.html"
OK, CANNOT_RUN = 0, 2

# Elements whose text is never judged: linked (`a`), quoted (`code` & co.), or not prose at all.
SKIP = frozenset({"a", "code", "pre", "kbd", "samp", "script", "style", "title"})
# ...and of those, the ones whose text is not even VISIBLE prose, so it never qualifies a later key either.
# `<title>` is in SKIP because a tab title cannot hold a link: a key there is not a finding anyone can fix.
INVISIBLE = frozenset({"script", "style", "title"})
# The qualifiers that name a namespace with a page to link to. Every other QUALIFIER word is skipped.
LINKABLE = frozenset({"backlog", "pr", "pull request"})
WINDOW = 40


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
    m = ns.QUALIFIER.search(re.sub(r"[`*_\[\]]", "", before[-WINDOW:]))
    if m is None:
        return "bare"
    word = m.group(1).lower()
    if word not in LINKABLE:
        return None
    return "backlog" if word == "backlog" else "PR"


class _Visible(HTMLParser):
    """Collects (line, text, judged, visible) per text node: inside a SKIP element it is not judged, and inside
    an INVISIBLE one it is not visible prose either."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.nodes: list[tuple[int, str, bool, bool]] = []
        self.depth: dict[str, int] = {}

    def handle_starttag(self, tag, attrs):
        if tag in SKIP:
            self.depth[tag] = self.depth.get(tag, 0) + 1

    def handle_endtag(self, tag):
        if tag in SKIP and self.depth.get(tag, 0) > 0:
            self.depth[tag] -= 1

    def handle_data(self, data):
        skipped = any(self.depth.values())
        hidden = any(self.depth.get(tag, 0) for tag in INVISIBLE)
        self.nodes.append((self.getpos()[0], data, not skipped, not hidden))


def unlinked_keys(html: str) -> list[str]:
    """Findings over one fragment's HTML: `line N: <kind> #K — <context>`. PURE."""
    ns = _namespace()
    parser = _Visible()
    parser.feed(html)
    parser.close()
    out: list[str] = []
    tail = ""  # the visible text before the current node, so `backlog <b>#5</b>` is still qualified
    for line, text, judged, visible in parser.nodes:
        if judged:
            for m in ns.BARE.finditer(text):
                if ns.in_inline_code(text, m.start()):
                    continue
                kind = key_kind(tail + text[:m.start()])
                if kind is None:
                    continue
                label = m.group(0) if kind == "bare" else f"{kind} {m.group(0)}"
                at = line + text.count("\n", 0, m.start())
                context = " ".join((tail + text[:m.end()]).split())[-60:]
                out.append(f"line {at}: {label} — …{context}")
        if visible:
            tail = (tail + text)[-WINDOW:]
    unclosed = sorted(tag for tag, n in parser.depth.items() if n > 0 and tag in {"a", "code", "pre", "kbd", "samp"})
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
         labels("<style>.backlog{}</style><p>a backlog</p><style>x{}</style>#6"), ["line 1: backlog #6"])
    case("CSS text before a key does not stand in as a qualifier",
         (labels("<style>p{} task</style>#6"), labels("<p>task</p>#6")), (["line 1: #6"], []))
    case("an ordinal another word qualifies is not a key", labels("<p>Phase 6 #1, round #2, task #4</p>"), [])
    case("a key after a closed <a> IS reported again", labels('<p><a href="x">#1</a> then #2</p>'), ["line 1: #2"])
    case("an unclosed <a> is reported, never silent",
         unlinked_keys('<p><a href="x">open #1</p><p>#2</p>'),
         ["unclosed <a>: every key after it is NOT JUDGED"])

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
