#!/usr/bin/env python3
"""Every explainer page with no fragment, and every fragment with no page, is OWNED or marked HISTORICAL.

    python3 scripts/check-explainer-inventory.py               # judge HEAD's pages against the inventory
    python3 scripts/check-explainer-inventory.py --stamp       # write the mark (and banner) the inventory owes
    python3 scripts/check-explainer-inventory.py --self-test   # 45 cases

Backlog #814. A composed page under `docs/explainers/` is rebuilt from the fragment beside it; a page with NO
fragment can only be hand-edited, and a fragment with NO page is an input nothing composes. Counted again at
93a816ab9 (2026-12-13) with the backlog #384 spec §1 command: 86 pages, 44 fragments; 44 pages have no fragment and 2
fragments have no page. Each of those is a question with no answerer: who owns it, and is it still true?

The answer lives in `scripts/explainer-inventory.txt`, one line per member: `<name under docs/explainers/>`, a TAB,
then `historical` or `node:<slug>` (a node of `docs/features.md`). `#` lines and blank lines are comments.

THE RULES, each a FAIL line naming the file:
  R1  every member of the population is listed — a new orphan cannot appear unowned;
  R2  every listed name is a member NOW — a page that is gone, or that gained a fragment, is not one;
  R3  each name is listed once, each line is `<name>\\t<mark>`, and a `node:` slug is a node features.md declares;
  R4  a `historical` page declares `<meta name="historical">` (`page_markup.historical`) AND shows the banner
      (`page_markup.has_historical_banner`); a `historical` fragment declares the mark (the composer draws the banner);
  R5  a `node:` entry does not declare the mark — owned and historical are two different answers;
  R6  over EVERY tracked page: a page declaring the mark shows the banner, and a banner never shows without the mark.
A listed member or a page that writes a declaration outside its head, where no reader sees it, is a FAIL line too.

THE POPULATION is read from git at `--rev` (HEAD) by check-page-types' own readers (`snapshot`, `fragment_texts`), never
re-derived: a page is a tracked regular `*.html` DIRECTLY under docs/explainers/ (the spec's command has no `-r`) that
is not `*.fragment.html`; the node slugs
are read from the WORKING features.md by gen-goals-page's tree reader, as check-page-types reads them.

`--stamp` writes, into the WORKING tree, the mark each `historical` member of the WORKING inventory lacks (after its first `</title>` tag) and, on a
page, the banner (`page_markup.with_historical_banner`: after `<body>`, else after the first `</style>`). A page is
stamped because no composer rebuilds it; that is the least invasive edit that makes the page say what it is. The reason
written is `stamp_reason(name)`. Already-stamped files are left byte for byte. It reads membership from the WORKING tree
(it is what it writes; `--rev` is not read), and computes every stamp before it writes one.

Exit: 0 clean, 1 a FAIL line, 2 CANNOT RUN (a file git cannot read, no inventory at `--rev`, an inventory listing no
name, no page directly under docs/explainers/, no node tree).
BOUNDS: it judges what HEAD tracks, not the working tree — an unstaged stamp is not seen until it is committed. It does
not judge whether a page marked historical IS stale, nor that a `node:` owner is the right one: those are decisions,
recorded in the inventory, that this only holds to their shape.
Caller: `.github/workflows/ci.yml` (the check and its `--self-test`).
"""
from __future__ import annotations

import argparse
import importlib.util
import pathlib
import re
import subprocess
import sys
import tempfile

SCRIPTS = pathlib.Path(__file__).resolve().parent
ROOT = SCRIPTS.parent
sys.path.insert(0, str(SCRIPTS))
import page_markup  # noqa: E402

INVENTORY_REL = "scripts/explainer-inventory.txt"
PAGES_REL = "docs/explainers/"
FRAGMENT_SUFFIX = ".fragment.html"
HISTORICAL, NODE = "historical", "node:"
DATED = re.compile(r"^(\d{4}-\d{2}-\d{2})-")


def _page_types():
    """check-page-types, loaded once: its readers are the ONE reading of what HEAD tracks under docs/explainers/."""
    mod = sys.modules.get("_inventory_page_types")
    if mod is None:
        spec = importlib.util.spec_from_file_location("_inventory_page_types", SCRIPTS / "check-page-types.py")
        mod = importlib.util.module_from_spec(spec)
        sys.modules[spec.name] = mod
        spec.loader.exec_module(mod)
    return mod


CannotRun = _page_types().CannotRun


def population(pages: "dict[str, str]", fragments: "dict[str, str]") -> "dict[str, str]":
    """PURE. {member name: 'page' | 'fragment'}. `pages` is {page name: text}; `fragments` is `fragment_texts`'s
    {the page name it belongs to: text}. A page with no fragment is a member by its own name; a fragment with no page
    is a member by its file name (`x.html` -> `x.fragment.html`). Only names DIRECTLY under docs/explainers/ count:
    the backlog #384 §1 command lists that directory without `-r`, so a name with a `/` is outside the population."""
    pages, fragments = ({name for name in names if "/" not in name} for names in (pages, fragments))
    out = {name: "page" for name in pages if name not in fragments}
    out.update({name[:-len(".html")] + FRAGMENT_SUFFIX: "fragment" for name in fragments if name not in pages})
    return out


def parse_inventory(text: str) -> "tuple[dict[str, tuple[int, str]], list[str]]":
    """PURE. ({name: (line number, mark)}, problems). A line is `<name>\\t<mark>`; `#` and blank lines are skipped."""
    entries, problems = {}, []
    for n, line in enumerate(text.split("\n"), 1):
        if not line.strip() or line.startswith("#"):
            continue
        name, tab, mark = line.partition("\t")
        if not tab or not name or name != name.strip() or "\t" in mark or not (
                mark == HISTORICAL or mark.startswith(NODE) and len(mark) > len(NODE)):
            problems.append(f"{INVENTORY_REL}:{n}: {line!r} is not `<name>\\t{HISTORICAL}` or `<name>\\t{NODE}<slug>`")
            continue
        if name in entries:
            problems.append(f"{INVENTORY_REL}:{n}: {name} is listed twice (first on line {entries[name][0]})")
            continue
        entries[name] = (n, mark)
    return entries, problems


def _mark(text: str, where: str) -> "tuple[str | None, str | None]":
    """PURE. (the declared historical reason or None, why the file's declarations are refused or None): `page_markup`
    refused the mark, or the file writes a declaration where no reader sees it (`page_markup.unread_declaration`)."""
    try:
        declared, unread = page_markup.historical(text), page_markup.unread_declaration(text, text)
    except ValueError as exc:
        return None, f"{where}: its historical mark is refused — {exc}"
    return (None, f"{where}: not every {unread} sits in its head, and no reader sees one anywhere else") if unread else (
        declared, None)


def evaluate(pages: "dict[str, str]", fragments: "dict[str, str]", inventory: str, nodes: "set[str]") -> "list[str]":
    """PURE. Every rule of the docstring, R1-R6, as FAIL lines in a stable order."""
    members = population(pages, fragments)
    entries, problems = parse_inventory(inventory)
    texts = {**{n[:-len(".html")] + FRAGMENT_SUFFIX: t for n, t in fragments.items()}, **pages}
    for name in sorted(set(members) - set(entries)):
        what = "a page with no fragment" if members[name] == "page" else "a fragment with no page"
        problems.append(f"{PAGES_REL}{name} is {what} and is not in {INVENTORY_REL}: add `{name}\\t{HISTORICAL}` or "
                        f"`{name}\\t{NODE}<slug>`")
    for name, (n, mark) in sorted(entries.items()):
        if name not in members:
            why = ("is in a subdirectory, outside the population (docs/explainers/ only, backlog #384 §1) — remove "
                   "its line" if "/" in name else
                   "has a fragment now — it is composed, so its line goes" if name in pages else
                   "has a page now — remove its line" if name in texts else "is no longer tracked — remove its line")
            problems.append(f"{INVENTORY_REL}:{n}: {name} {why}")
            continue
        declared, refused = _mark(texts[name], f"{PAGES_REL}{name}")
        if refused:
            problems.append(refused)
        if mark.startswith(NODE):
            if mark[len(NODE):] not in nodes:
                problems.append(f"{INVENTORY_REL}:{n}: {mark[len(NODE):]!r} is not a node docs/features.md declares")
            if declared is not None:
                problems.append(f"{PAGES_REL}{name} is owned ({mark}) yet declares itself historical — pick one")
        elif declared is None and not refused:
            problems.append(f"{PAGES_REL}{name} is listed {HISTORICAL} but declares no "
                            f'<meta name="{page_markup.HISTORICAL_META}"> — run --stamp')
        elif members[name] == "page" and not page_markup.has_historical_banner(texts[name]):
            problems.append(f"{PAGES_REL}{name} is listed {HISTORICAL} but shows no banner — run --stamp")
    for name, text in sorted(pages.items()):
        judged = name in members and name in entries        # its mark was read above: say a refusal once
        declared, refused = _mark(text, f"{PAGES_REL}{name}")
        banner = page_markup.has_historical_banner(text)
        if refused:
            problems.extend([] if judged else [refused])
        elif declared is not None and not banner:
            problems.extend([] if judged else [f"{PAGES_REL}{name} declares itself historical but shows no banner — "
                                               "recompose it"])
        elif declared is None and banner:
            problems.append(f"{PAGES_REL}{name} shows a historical banner but declares no mark")
    return problems


def stamp_reason(name: str) -> str:
    """PURE. The reason a stamp writes: the date a dated page carries, or that an undated one was kept as retired."""
    dated = DATED.match(name.rsplit("/", 1)[-1])
    return (f"written {dated.group(1)} and kept as it was then" if dated else
            "kept as it was when it was retired")


def stamped(text: str, reason: str, is_page: bool) -> str:
    """PURE. `text` with the historical mark after its first `</title>` end TAG (when it declares none) and, for a page,
    the banner. The end tag is read as html.parser reads it (`page_markup._events`), so a `</title>` in a comment or a
    script is not one. `historical` reads the head more strictly, so the mark is read back before it is returned: a
    second stamp finds the first mark. RAISES ValueError when there is no `</title>` tag, the mark does not read back
    (something before it ends the page's head), or the banner has nowhere to go."""
    if page_markup.historical(text) is None:
        at = next((text.index(">", pos) + 1 for kind, pos, tag, _attrs, _raw in page_markup._events(text)
                   if kind == "end" and tag == "title"), None)
        if at is None:
            raise ValueError("no </title> to put the historical mark after")
        meta = f'<meta name="{page_markup.HISTORICAL_META}" content="{page_markup.escape(reason)}">'
        text = text[:at] + meta + text[at:]
        if page_markup.historical(text) is None:
            raise ValueError("something before the first </title> ends the page's head, so no reader would find the "
                             "historical mark after it")
    return page_markup.with_historical_banner(text) if is_page else text


def gather(repo: pathlib.Path, rev: str) -> "tuple[dict[str, str], dict[str, str], str | None, set[str]]":
    """IO. (pages, fragments, the inventory's text or None when `rev` tracks none, node slugs) at `rev`. RAISES
    CannotRun on anything unread."""
    pt = _page_types()
    blobs, _legacy, _odd = pt.snapshot(repo, rev)
    pages = pt.page_texts(blobs, rev)
    fragments = pt.fragment_texts(repo, rev)
    inventory = (pt._decoded(pt._git(repo, "show", f"{rev}:{INVENTORY_REL}"), f"{INVENTORY_REL} at {rev}")
                 if pt._git(repo, "ls-tree", rev, "--", INVENTORY_REL).strip() else None)
    anchors = pt._sibling("gen-goals-page.py")._check_anchors()
    try:
        nodes = {node.slug for node in anchors.read_tree(repo / "docs" / "features.md")}
    except (anchors.TreeUnreadable, OSError, UnicodeDecodeError) as exc:
        raise CannotRun(f"the node tree was not read ({exc}), so no node: owner can be judged") from None
    return pages, fragments, inventory, nodes


def working_population(repo: pathlib.Path) -> "dict[str, str]":
    """IO. `population` over the WORKING tree's regular files directly under docs/explainers/, read by the same suffix
    rules as check-page-types' readers. --stamp writes the working tree, so it decides membership there: a fragment
    added but not committed makes its page no member. RAISES CannotRun when the directory cannot be listed."""
    try:
        names = [p.name for p in (repo / PAGES_REL).iterdir() if p.is_file() and not p.is_symlink()]
    except OSError as exc:
        raise CannotRun(f"the working {PAGES_REL} was not listed ({type(exc).__name__})") from None
    pages = {n for n in names if n.lower().endswith(".html") and not n.lower().endswith(FRAGMENT_SUFFIX)}
    fragments = {n[:-len(FRAGMENT_SUFFIX)] + n[-len(".html"):] for n in names if n.lower().endswith(FRAGMENT_SUFFIX)}
    return population(dict.fromkeys(pages, ""), dict.fromkeys(fragments, ""))


def stamp(repo: pathlib.Path) -> "list[str]":
    """IO. Stamp, in the working tree, every `historical` member the WORKING inventory lists (so a line can be stamped
    before it is committed), membership read from the WORKING tree (`working_population`). Every stamp is computed
    before ANY file is written, so a page that cannot be stamped stops the run with nothing written, and is named.
    Returns the names written. A file whose stamp would change nothing is not written."""
    members = working_population(repo)
    try:
        inventory = (repo / INVENTORY_REL).read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as exc:
        raise CannotRun(f"the working {INVENTORY_REL} was not read ({type(exc).__name__})") from None
    entries, _ = parse_inventory(inventory)
    due = []
    for name, (_n, mark) in sorted(entries.items()):
        if mark != HISTORICAL or name not in members:
            continue
        path = repo / PAGES_REL / name
        try:
            before = path.read_text(encoding="utf-8")
            after = stamped(before, stamp_reason(name), members[name] == "page")
        except (OSError, ValueError) as exc:
            raise CannotRun(f"{PAGES_REL}{name}: {exc} — nothing was written") from None
        if after != before:
            due.append((name, path, after))
    for _name, path, after in due:
        path.write_text(after, encoding="utf-8")
    return [name for name, _path, _after in due]


def main(argv: "list[str] | None" = None, root: pathlib.Path = ROOT) -> int:
    ap = argparse.ArgumentParser(description=(__doc__ or "").split("\n")[0])
    ap.add_argument("--rev", default="HEAD", help="the revision whose tracked pages are judged (default HEAD)")
    ap.add_argument("--stamp", action="store_true", help="write the mark and banner each historical member lacks")
    ap.add_argument("--self-test", action="store_true")
    a = ap.parse_args(argv)
    if a.self_test:
        return self_test()
    try:
        if a.stamp:
            names = stamp(root)
            for name in names:
                print(f"stamped {PAGES_REL}{name}")
            print(f"explainer inventory: stamped {len(names)} file(s); commit them, then run the check")
            return 0
        pages, fragments, inventory, nodes = gather(root, a.rev)
        if inventory is None:
            raise CannotRun(f"{a.rev} tracks no {INVENTORY_REL}, so no orphan can be judged")
        if not any("/" not in name for name in pages):
            raise CannotRun(f"{a.rev} tracks no page directly under {PAGES_REL}: the population is lost, not empty")
        if parse_inventory(inventory) == ({}, []):
            raise CannotRun(f"{INVENTORY_REL} at {a.rev} lists no name: an emptied inventory is not a clean one")
        found = evaluate(pages, fragments, inventory, nodes)
    except CannotRun as exc:
        print(f"CANNOT RUN: {exc} — treat this as NOT RUN", file=sys.stderr)
        return 2
    except (OSError, ValueError) as exc:
        print(f"CANNOT RUN: {type(exc).__name__}: {exc} — treat this as NOT RUN", file=sys.stderr)
        return 2
    members = population(pages, fragments)
    for p in found:
        print(f"FAIL: {p}")
    kinds = list(members.values())
    print(f"explainer inventory: {len(found)} problem(s) over {kinds.count('page')} page(s) with no fragment and "
          f"{kinds.count('fragment')} fragment(s) with no page, at {a.rev}")
    return 1 if found else 0


# ─── self-test ─────────────────────────────────────────────────────────────────────────────────────────────────────
def self_test() -> int:
    """The suite, inside `fixture_git.isolated()`: its end-to-end cases build git repositories."""
    import fixture_git
    with fixture_git.isolated():
        with tempfile.TemporaryDirectory() as shelf:
            try:
                return _cases(pathlib.Path(shelf))
            except Exception as exc:                        # noqa: BLE001 — reported red, by the contract's line
                print(f"  [FAIL] the suite itself: got RAISED {type(exc).__name__}: {exc} want no raise")
                return 1


def _cases(shelf: pathlib.Path) -> int:
    print("check-explainer-inventory --self-test")
    ran, failures = 0, 0

    # ⚠ THE FAILURE LINE IS A CONTRACT: `check-plan-code.py` reads `[FAIL] <name>: got … want …`.
    def case(name: str, got, want) -> None:
        """`got` may be a callable: one that raises is a red case with its exception as the value, never a crash."""
        nonlocal ran, failures
        ran += 1
        if callable(got):
            try:
                got = got()
            except Exception as exc:                        # noqa: BLE001 — a raise IS the failure being reported
                got = f"RAISED {type(exc).__name__}: {exc}"
        if got == want:
            print(f"  ok     {name}")
        else:
            failures += 1
            print(f"  [FAIL] {name}: got {got!r} want {want!r}")

    def page(title: str = "t", head: str = "", body: str = "<p>b</p>") -> str:
        return f"<!doctype html><html><head><title>{title}</title>{head}</head><body>{body}</body></html>\n"

    def mark(reason: str) -> str:
        return f'<meta name="historical" content="{reason}">'

    def banners(text: str) -> int:
        return sum(1 for kind, _a, _t, attrs, _r in page_markup._events(text) if kind in ("start", "startend")
                   and page_markup.HISTORICAL_CLASS in (dict(attrs).get("class") or "").split())

    NODES = {"alpha", "beta"}
    OLD = stamped(page("old"), "written 2026-08-17 and kept as it was then", True)
    FRAG = "<title>f</title>" + mark("a review of its day") + "<p>x</p>"
    # The clean world: an orphan page stamped historical, a page-less fragment marked, a page owned by a node, and a
    # composed page (its fragment beside it) that is no member at all.
    PAGES = {"2026-08-17-brief-old.html": OLD, "owned.html": page("owned"), "composed.html": page("c")}
    FRAGS = {"composed.html": "<p>c</p>", "2026-10-15-brief-lone.html": FRAG}
    INV = ("# inventory\n\n2026-08-17-brief-old.html\thistorical\nowned.html\tnode:alpha\n"
           "2026-10-15-brief-lone.fragment.html\thistorical\n")

    def ev(pages=None, frags=None, inv=INV, nodes=NODES):
        return evaluate(PAGES if pages is None else pages, FRAGS if frags is None else frags, inv, nodes)

    case("I.1: population — a page with no fragment by its name, a fragment with no page by its file name, a "
         "composed page in neither", population(PAGES, FRAGS),
         {"2026-08-17-brief-old.html": "page", "owned.html": "page", "2026-10-15-brief-lone.fragment.html": "fragment"})
    case("I.1b: population — a second world: every page composed and no fragment alone gives no member; a page "
         "alone and a fragment alone in a subdirectory are NOT members (backlog #384 §1 lists docs/explainers/ "
         "only, without -r), while the same two names at the top are",
         [population({"a.html": page()}, {"a.html": "<p>a</p>"}),
          population({"sub/p.html": page()}, {"sub/q.html": FRAG}),
          population({"p.html": page()}, {"q.html": FRAG})],
         [{}, {}, {"p.html": "page", "q.fragment.html": "fragment"}])
    case("I.2: the clean world has no problem", ev(), [])
    case("I.3 (R1): an orphan page no line lists is named, with the line to add",
         ev(pages={**PAGES, "new.html": page()}),
         [f"docs/explainers/new.html is a page with no fragment and is not in {INVENTORY_REL}: add "
          "`new.html\\thistorical` or `new.html\\tnode:<slug>`"])
    case("I.3b (R1): a page with no fragment in a SUBDIRECTORY is no orphan — no line is asked for it",
         ev(pages={**PAGES, "sub/new.html": page()}), [])
    _r4 = ev(frags={**FRAGS, "x2.html": FRAG})
    case("I.4 (R1): an orphan fragment no line lists is named by its FILE name",
         (len(_r4), "x2.fragment.html is a fragment with no page" in _r4[0]), (1, True))
    _r5 = ev(frags={**FRAGS, "owned.html": "<p>o</p>"})
    case("I.5 (R2): a listed page that gained a fragment is no member — its line goes",
         _r5, [f"{INVENTORY_REL}:4: owned.html has a fragment now — it is composed, so its line goes"])
    _r6 = ev(inv=INV + "gone.html\thistorical\n")
    case("I.6 (R2): a listed name no longer tracked is named with its line number",
         _r6, [f"{INVENTORY_REL}:6: gone.html is no longer tracked — remove its line"])
    case("I.6c (R2): a listed name in a subdirectory is outside the population, and is told so",
         ev(pages={**PAGES, "sub/x.html": page()}, inv=INV + "sub/x.html\thistorical\n"),
         [f"{INVENTORY_REL}:6: sub/x.html is in a subdirectory, outside the population (docs/explainers/ only, "
          "backlog #384 §1) — remove its line"])
    _r6b = ev(pages={**PAGES, "2026-10-15-brief-lone.html": page()},
              inv=INV + "2026-10-15-brief-lone.html\thistorical\n")
    case("I.6b (R2): a listed fragment whose page now exists is no member — its line goes",
         [p for p in _r6b if "lone.fragment.html" in p],
         [f"{INVENTORY_REL}:5: 2026-10-15-brief-lone.fragment.html has a page now — remove its line"])
    case("I.7 (R3): a node: slug features.md does not declare is named", ev(inv=INV.replace("node:alpha", "node:gamma")),
         [f"{INVENTORY_REL}:4: 'gamma' is not a node docs/features.md declares"])
    case("I.7b (R3): the same inventory against a tree that declares that slug is clean",
         ev(inv=INV.replace("node:alpha", "node:beta"), nodes={"beta"}), [])
    _bad = ["owned.html historical", "owned.html\tstale", "owned.html\tnode:", " owned.html\thistorical",
            "owned.html\thistorical\tx"]
    case("I.8 (R3): a line that is not `<name>\\t<mark>` is refused, by line number, and does not count as a listing",
         [len(parse_inventory(b)[1]) + len(parse_inventory(b)[0]) for b in _bad] + [parse_inventory(_bad[1])[1]],
         [1] * len(_bad) + [[f"{INVENTORY_REL}:1: 'owned.html\\tstale' is not `<name>\\thistorical` or "
                              "`<name>\\tnode:<slug>`"]])
    case("I.9 (R3): a name listed twice is named, with the line it was first on",
         ev(inv=INV + "owned.html\tnode:beta\n"),
         [f"{INVENTORY_REL}:6: owned.html is listed twice (first on line 4)"])
    case("I.10 (R4): a historical page with no mark is told to stamp",
         ev(pages={**PAGES, "2026-08-17-brief-old.html": page("old")}),
         ['docs/explainers/2026-08-17-brief-old.html is listed historical but declares no '
          '<meta name="historical"> — run --stamp'])
    case("I.11 (R4): a historical page with the mark and no banner is told to stamp",
         ev(pages={**PAGES, "2026-08-17-brief-old.html": page("old", mark("r"))}),
         ["docs/explainers/2026-08-17-brief-old.html is listed historical but shows no banner — run --stamp"])
    case("I.12 (R4): a historical fragment with no mark is named; a fragment needs no banner",
         (ev(frags={**FRAGS, "2026-10-15-brief-lone.html": "<title>f</title><p>x</p>"}), banners(FRAG)),
         (['docs/explainers/2026-10-15-brief-lone.fragment.html is listed historical but declares no '
           '<meta name="historical"> — run --stamp'], 0))
    case("I.13 (R5): a node-owned page declaring itself historical is named",
         ev(pages={**PAGES, "owned.html": page("owned", mark("r"))}),
         ["docs/explainers/owned.html is owned (node:alpha) yet declares itself historical — pick one"])
    case("I.14 (R6): a composed page declaring the mark with no banner is named",
         ev(pages={**PAGES, "composed.html": page("c", mark("r"))}),
         ["docs/explainers/composed.html declares itself historical but shows no banner — recompose it"])
    case("I.15 (R6): a banner with no mark is named, on a member and off one",
         ev(pages={**PAGES, "composed.html": page("c", body=page_markup.historical_banner_html("r")),
                   "owned.html": page("o", body=page_markup.historical_banner_html("q"))}),
         ["docs/explainers/composed.html shows a historical banner but declares no mark",
          "docs/explainers/owned.html shows a historical banner but declares no mark"])
    _r16 = ev(pages={**PAGES, "2026-08-17-brief-old.html": OLD.replace("</title>", "</title>" + mark("b"), 1)})
    case("I.16: a page declaring the mark twice is named for page_markup's refusal",
         lambda: (len(_r16), "2026-08-17-brief-old.html: its historical mark is refused" in _r16[0], "'b'" in _r16[0]),
         (1, True, True))
    _r18 = [ev(pages={**PAGES, n: page("p", body="<p>b</p>" + mark("r"))}) for n in ("owned.html", "composed.html")]
    case("I.18 (backlog #959): a page declaring the mark outside its head, owned by a node or composed, is refused, once",
         [(len(r), all(s in r[0] for s in (n, "historical meta ('r')")) if r else False)
          for r, n in zip(_r18, ("owned.html", "composed.html"))], [(1, True)] * 2)
    case("I.17: a composed page stamped whole (mark and banner) is clean — R6 is no ban on composed history",
         ev(pages={**PAGES, "composed.html": stamped(page("c"), "r", True)}), [])

    # The stamp
    _s1 = stamped(page("x", body="<h1>h</h1>"), "written 2026-08-12 and kept as it was then", True)
    case("S.1: a stamped page reads its reason back, shows ONE banner as body's first element, and parses",
         (page_markup.historical(_s1), banners(_s1), _s1.split("<body>", 1)[1].startswith('<div class="historical')),
         ("written 2026-08-12 and kept as it was then", 1, True))
    case("S.2: stamping twice changes nothing", stamped(_s1, "another", True), _s1)
    case("S.3: a stamped fragment holds the mark, escaped, and no banner",
         lambda: (lambda s3: (s3, page_markup.historical(s3), banners(s3)))(
             stamped("<title>f</title><p>x</p>", "q & r", False)),
         ('<title>f</title><meta name="historical" content="q &amp; r"><p>x</p>', "q & r", 0))
    def _s4() -> tuple:
        s4 = stamped("<html><head><TITLE>t</TITLE ><style>a{}</style></head><h1>n</h1></html>", "z", True)
        return (page_markup.historical(s4), s4.split("</style>", 1)[1].startswith('<div class="historical'),
                s4.index("historical\" content") > s4.upper().index("</TITLE"))
    case("S.4: a page with no <body> gets its banner after the first </style>; the mark goes after a </TITLE >",
         _s4, ("z", True, True))
    try:
        stamped("<p>no title</p>", "z", False)
        _s5 = "no refusal"
    except Exception as exc:                                # noqa: BLE001 — any other raise is red, by its message
        _s5 = str(exc)
    case("S.5: no </title> is refused", _s5, "no </title> to put the historical mark after")
    case("S.6: stamp_reason — two dated names give their own dates; an undated one says it was retired; a path's "
         "directory is not read for a date",
         [stamp_reason(n) for n in ("2026-08-12-explanation-x.html", "2026-09-05-brief-y.html", "dashboard-archive.html",
                                    "2026-01-01-d/archive.html")],
         ["written 2026-08-12 and kept as it was then", "written 2026-09-05 and kept as it was then",
          "kept as it was when it was retired", "kept as it was when it was retired"])

    case("S.6b: stamp_reason called directly on a dated and an undated name gives each its own reason",
         (stamp_reason("2026-11-30-topic-z.html"), stamp_reason("legacy.html")),
         ("written 2026-11-30 and kept as it was then", "kept as it was when it was retired"))

    def _s7() -> list:
        out = []
        for decoy in ("<!-- draft: <title>old</title> -->", "<script>var s = '</title>';</script>"):
            text = f"<!doctype html><html><head>{decoy}<title>t</title></head><body><p>b</p></body></html>"
            for _ in range(3):
                text = stamped(text, "z", True)
            out.append((page_markup.historical(text), text.count('name="historical"'), banners(text),
                        text.index('name="historical"') > text.index("<title>t</title>")))
        return out
    case("S.7: a </title> inside a comment or a script before the real title is no title — three stamps write ONE "
         "mark, after the real </title>, and one banner", _s7, [("z", 1, 1, True)] * 2)

    def _s8() -> list:
        out = []
        for before in ("<noscript><style>a{}</style></noscript>", "<style><!-- a{} --></style>", "<object></object>",
                       '<!DOCTYPE html PUBLIC "-//W3C//DTD XHTML 1.0 Strict//EN" "x.dtd">', "<style>a{}</style>"):
            try:
                out.append(page_markup.historical(stamped(f"{before}<title>t</title><p>x</p>", "z", False)))
            except ValueError as exc:
                out.append("ends the page's head" in str(exc))
        return out
    case("S.8 (backlog #959): a mark no reader would find, after something that ends the head, is refused, saying why; "
         "after a plain <style> it is written", _s8, [True] * 4 + ["z"])

    # End to end, through `main`, over a git repository built per case
    TREE = "# F\n## PRODUCT\n### alpha\nfor: A.\n### beta\nfor: B.\n"

    def repo(tag: str, files: "dict[str, str]") -> pathlib.Path:
        root = pathlib.Path(tempfile.mkdtemp(prefix=f"{tag}-", dir=shelf))   # a fresh world per case (ADR-0014)
        for path, text in {"docs/features.md": TREE, **files}.items():
            (root / path).parent.mkdir(parents=True, exist_ok=True)
            (root / path).write_text(text, encoding="utf-8")
        for args in (["init", "-q"], ["add", "-A"], ["commit", "-qm", "w"]):
            subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@t", *args], cwd=root, check=True,
                           capture_output=True)
        return root

    def run(argv: "list[str]", root: pathlib.Path) -> "tuple[int, str, str]":
        import contextlib
        import io
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            rc = main(argv, root)
        return rc, out.getvalue(), err.getvalue()

    WORLD = {PAGES_REL + n: t for n, t in PAGES.items()}
    WORLD.update({PAGES_REL + n[:-len(".html")] + FRAGMENT_SUFFIX: t for n, t in FRAGS.items()})
    WORLD[INVENTORY_REL] = INV
    _rc1, _o1, _ = run([], repo("clean", WORLD))
    case("M.1: main on a clean repository exits 0 and counts two orphan pages and one orphan fragment",
         (_rc1, _o1.strip().splitlines()[-1]),
         (0, "explainer inventory: 0 problem(s) over 2 page(s) with no fragment and 1 fragment(s) with no page, at HEAD"))
    _rc2, _o2, _ = run([], repo("orphan", {**WORLD, PAGES_REL + "new.html": page()}))
    case("M.2: main with an unlisted orphan exits 1 with a FAIL line naming it",
         (_rc2, [ln for ln in _o2.splitlines() if ln.startswith("FAIL: ")][0][:38]),
         (1, "FAIL: docs/explainers/new.html is a pa"))
    _rc3, _o3, _e3 = run([], repo("noinv", {k: v for k, v in WORLD.items() if k != INVENTORY_REL}))
    case("M.3: no inventory at the revision is CANNOT RUN, exit 2, nothing judged",
         (_rc3, _o3, f"tracks no {INVENTORY_REL}" in _e3), (2, "", True))
    _r4 = repo("notree", WORLD)
    (_r4 / "docs/features.md").write_text("no nodes here\n", encoding="utf-8")
    case("M.4: a features.md declaring no node is CANNOT RUN, exit 2, saying the node tree was not read",
         lambda: (lambda r: (r[0], "CANNOT RUN: the node tree was not read" in r[2]))(run([], _r4)), (2, True))
    _r5 = repo("stamp", {**WORLD, PAGES_REL + "2026-08-17-brief-old.html": page("old"),
                         PAGES_REL + "2026-10-15-brief-lone.fragment.html": "<title>f</title><p>x</p>"})
    _before5 = run([], _r5)[0]
    _rc5, _o5, _ = run(["--stamp"], _r5)
    for args in (["add", "-A"], ["commit", "-qm", "s", "--allow-empty"]):
        subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@t", *args], cwd=_r5, check=True,
                       capture_output=True)
    _old5 = (_r5 / PAGES_REL / "2026-08-17-brief-old.html").read_text(encoding="utf-8")
    case("M.5: --stamp writes the two historical members and leaves the owned page alone; the check then passes",
         (_before5, _rc5, _o5.count("stamped docs/explainers/"), page_markup.historical(_old5), banners(_old5),
          (_r5 / PAGES_REL / "owned.html").read_text(encoding="utf-8") == page("owned"), run([], _r5)[0],
          run(["--stamp"], _r5)[1].strip()),
         (1, 0, 2, "written 2026-08-17 and kept as it was then", 1, True, 0,
          "explainer inventory: stamped 0 file(s); commit them, then run the check"))
    _r6 = repo("rev", WORLD)
    (_r6 / INVENTORY_REL).write_text("", encoding="utf-8")
    case("M.6: the check judges --rev, never the working tree — an emptied working inventory changes nothing",
         run([], _r6)[0], 0)
    _r7 = repo("fresh", {k: v for k, v in WORLD.items() if k != INVENTORY_REL}
               | {PAGES_REL + "2026-08-17-brief-old.html": page("old")})
    (_r7 / INVENTORY_REL).parent.mkdir(parents=True, exist_ok=True)
    (_r7 / INVENTORY_REL).write_text("2026-08-17-brief-old.html\thistorical\n", encoding="utf-8")
    _rc7, _o7, _ = run(["--stamp"], _r7)
    case("M.7: --stamp reads the WORKING inventory — a line not yet committed is stamped",
         (_rc7, _o7.splitlines()[0], page_markup.historical(
             (_r7 / PAGES_REL / "2026-08-17-brief-old.html").read_text(encoding="utf-8"))),
         (0, "stamped docs/explainers/2026-08-17-brief-old.html", "written 2026-08-17 and kept as it was then"))
    _rc8, _, _e8 = run([], pathlib.Path(tempfile.mkdtemp(prefix="norepo-", dir=shelf)))
    case("M.8: main over a fresh directory that is no git repository is CANNOT RUN, exit 2",
         (_rc8, "CANNOT RUN" in _e8), (2, True))

    _r9 = repo("nopages", {"docs/features.md": TREE, INVENTORY_REL: INV, "docs/other/x.html": page()})
    _rc9, _o9, _e9 = run([], _r9)
    case("M.9: a revision that tracks no page under docs/explainers/ is CANNOT RUN, exit 2 — a lost population is "
         "no clean one", (_rc9, _o9, "CANNOT RUN" in _e9 and "no page" in _e9), (2, "", True))
    _rc9b, _o9b, _e9b = run([], repo("bothempty", {"docs/features.md": TREE, INVENTORY_REL: "# empty\n",
                                                   "docs/other/x.html": page()}))
    case("M.9b: no page AND an empty inventory (round 1's exit-0 shape) is CANNOT RUN, exit 2, never 0 problems",
         (_rc9b, _o9b, "CANNOT RUN" in _e9b), (2, "", True))
    _r10 = repo("emptyinv", {**WORLD, INVENTORY_REL: "# nothing listed\n\n"})
    _rc10, _o10, _e10 = run([], _r10)
    case("M.10: an inventory that lists no name is CANNOT RUN, exit 2 — an emptied inventory is no clean one",
         (_rc10, _o10, "CANNOT RUN" in _e10 and "lists no name" in _e10), (2, "", True))
    _r11 = repo("wtfrag", {**WORLD, PAGES_REL + "2026-08-17-brief-old.html": page("old")})
    (_r11 / PAGES_REL / "2026-08-17-brief-old.fragment.html").write_text("<title>o</title><p>o</p>", encoding="utf-8")
    _rc11, _o11, _ = run(["--stamp"], _r11)
    case("M.11: --stamp takes membership from the WORKING tree — a page whose fragment exists only there is no "
         "member, and is not stamped",
         (_rc11, _o11.count("stamped docs/explainers/2026-08-17-brief-old"),
          (_r11 / PAGES_REL / "2026-08-17-brief-old.html").read_text(encoding="utf-8") == page("old")), (0, 0, True))
    _r12 = repo("notitle", {**WORLD, PAGES_REL + "2026-08-17-brief-old.html": page("old"),
                            PAGES_REL + "zz-late.html": "<p>no title</p>",
                            INVENTORY_REL: INV + "zz-late.html\thistorical\n"})
    _rc12, _o12, _e12 = run(["--stamp"], _r12)
    case("M.12: a member with no </title> stops --stamp BEFORE any page is written, and the error names that page",
         (_rc12, (_r12 / PAGES_REL / "2026-08-17-brief-old.html").read_text(encoding="utf-8") == page("old"),
          "docs/explainers/zz-late.html" in _e12, "CANNOT RUN" in _e12), (2, True, True, True))

    print(f"{ran - failures}/{ran} passed")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
