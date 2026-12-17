#!/usr/bin/env python3
"""The owner's walkthrough page for one backlog-status ask (backlog #471, slice S2a).

WHAT IT BUILDS. One card per row the ask lists, grouped by the row's FIRST reason, each showing the row's text, why
the one-time rule could not settle it, what it reads as today, and the four values as buttons (the composer's
decision card, `brief-compose.py` §3a of `.agents/skills/shared/explainer-delivery.md`). A row whose Item needs a
severity gets a second card for it. The owner answers any subset per visit: a click lands in `questions.md` as
`Q: ANSWER: <value>` under the section `backlog #N` (or `backlog #N item`); the coordinator copies it into the ask's
`## Answer` lines as `- backlog #N: <value>[; item <glyph>]` and re-runs this script, which draws every answered card
green. `backlog_status.py --apply --ask` stays the only writer of `docs/backlog.md`.

WHAT IT READS, AND NOTHING ELSE. The ask (`--ask PATH`, a key of the migration record's `asks`), the record
(`scripts/backlog-status-migration.json`) and the working `docs/backlog.md`, all through `backlog_status`: the rows
are the record's `asks[PATH]` keys, each row's reasons and proposal come from `backlog_status.ask_entries` (the same
function `--ask --write` used), and the answers from `backlog_status.read_answers`. It REFUSES (exit 2, nothing
written) an ask the record does not hold, a listed row that has left `pending` or whose line no longer matches the
pin the ask recorded, and an ask whose answers do not read.

OUTPUT. The fragment `docs/explainers/<ask date>-walkthrough-<ask slug>.fragment.html`, composed into the page beside
it by `brief-compose.py` (type `walkthrough`, walking the ask). Re-running over an unchanged ask rewrites the same
cards. It never starts or stops the explainer server: the page is served at
`http://127.0.0.1:7391/<page file name>` by `python3 scripts/explainer-serve.py` with
`EXPLAINER_SERVE_ROOT="$PWD/docs/explainers"`.

USAGE
  python3 scripts/gen-status-ask-page.py --ask docs/asks/<date>-backlog-status-facet.md
  python3 scripts/gen-status-ask-page.py --self-test

EXIT: 0 written; 1 a self-test case failed; 2 REFUSED / CANNOT RUN (nothing written).
"""
from __future__ import annotations

import argparse
import html
import os
import pathlib
import re
import subprocess
import sys
import tempfile

SCRIPTS = pathlib.Path(__file__).resolve().parent
ROOT = SCRIPTS.parent
sys.path.insert(0, str(SCRIPTS))

import backlog_status as BS  # noqa: E402
import page_markup  # noqa: E402

# Why the rule could not settle a row, one sentence per reason, in the owner's words. Keyed by `BS.REASONS`; a reason
# with no sentence here is REFUSED at build time (`reason_text`), so a sixth reason cannot ship a blank card.
WHY: dict[str, str] = {
    "unmapped": "Its Status cell starts with a word the one-time word map does not know, or with no word at all, "
                "so the rule has no value to give it.",
    "contradicted-by-tick": "Its first word maps to open or parked, but the row carries a ✅, so today it reads "
                            "closed: the word and the tick disagree.",
    "done-word-reads-open": "Its first word maps to done, but today the row reads open (no closing ✅): the word "
                            "and today's reading disagree.",
    "needs-you-candidate": "The goal tree reads it as waiting on you, and only you may make a row needs-you.",
    "item-tick-without-severity": "Its Item cell leads with ✅ but records no single severity to take back when the "
                                  "tick is removed, so you also pick the Item's severity.",
}
ITEM_LABEL = "item"


def reason_text(reason: str, entry: dict) -> str:
    """PURE. The sentence for one reason on one row; the first word is named for `unmapped`. Raises on a reason
    `WHY` does not hold."""
    if reason not in WHY:
        raise ValueError(f"no explanation for the reason {reason!r}: add it to WHY")
    s = WHY[reason]
    if reason == "unmapped":
        fw = entry.get("first_word") or ""
        s += f" (first word: {fw!r})" if fw else " (no first word)"
    return s


def page_paths(ask_rel: str) -> tuple[str, str]:
    """PURE. (fragment, page) paths under docs/explainers/ for an ask `docs/asks/<YYYY-MM-DD>-<slug>.md`."""
    m = re.fullmatch(r"docs/asks/(\d{4}-\d{2}-\d{2})-([a-z0-9-]+)\.md", ask_rel)
    if not m:
        raise ValueError(f"`{ask_rel}` is not docs/asks/<YYYY-MM-DD>-<slug>.md")
    stem = f"docs/explainers/{m.group(1)}-walkthrough-{m.group(2)}"
    return stem + ".fragment.html", stem + ".html"


def gather(backlog_text: str, record: dict, ask_rel: str, ask_text: str, needs_owner):
    """PURE (given a pure `needs_owner`). `(entries, rows, answers)` for the ask: its listed rows, each pending and
    matching the pin THIS ask recorded. Raises ValueError naming the first row that fails."""
    if ask_rel not in record["asks"]:
        raise ValueError(f"`{ask_rel}` is not a registered ask in the migration record")
    listed = record["asks"][ask_rel]
    for k, pin in listed.items():
        if record["pending"].get(k) != pin:
            raise ValueError(f"backlog #{k} has left the pending set or its pin moved since this ask was written")
    entries, _pins = BS.ask_entries(backlog_text, record, needs_owner)
    entries = [e for e in entries if str(e["num"]) in listed]
    rows = {r["num"]: r for r in BS.classify_rows(backlog_text)}
    answers = BS.read_answers(ask_text)
    return entries, rows, answers


def _grouped(entries: list[dict]) -> list[tuple[str, list[dict]]]:
    order = list(BS.REASONS) + [""]
    groups: dict[str, list[dict]] = {}
    for e in entries:
        groups.setdefault(e["reasons"][0] if e["reasons"] else "", []).append(e)
    return [(r, sorted(groups[r], key=lambda e: e["num"])) for r in order if r in groups]


def _attr(s: str) -> str:
    return html.escape(s, quote=True)


def card_html(e: dict, row: dict, answers) -> str:
    """PURE. One row's card: its text, the reasons, today's reading, and one (or two) decision elements."""
    n = e["num"]
    value = answers.values.get(n, "")
    item = answers.items.get(n, "")
    reads = "closed" if e["proposed"] == "done" else "open"
    why = "".join(f"<li><b>{_attr(r)}</b> — {_attr(reason_text(r, e))}</li>" for r in e["reasons"]) or \
        "<li>No reason applies now; it is still pending, so it still needs your answer.</li>"
    body = row.get("body") or ""
    parts = [
        f'<article class="row" id="row-{n}">',
        f'<h4>backlog #{n} — {page_markup.render_inline(row.get("title") or "")}</h4>',
        f'<p class="today">Reads <b>{reads}</b> today, so it would show as <code>{_attr(e["proposed"])}</code> '
        f'if nothing changed. Section: {_attr(e["section"])}.</p>',
        f'<ul class="why">{why}</ul>',
        f'<div class="cell"><span class="lab">Status cell</span>{page_markup.render_inline(row["status"])}</div>',
    ]
    if body:
        parts.append(f'<details><summary>Item text</summary><div class="cell">'
                     f'{page_markup.render_inline(body)}</div></details>')
    parts.append(f'<p data-decision="{_attr(value)}" data-decision-label="backlog #{n}" '
                 f'data-decision-options="{_attr("|".join(BS.STATUSES))}">Which value does backlog #{n} take?</p>')
    if e["needs_item"]:
        parts.append(f'<p data-decision="{_attr(item)}" data-decision-label="backlog #{n} {ITEM_LABEL}" '
                     f'data-decision-options="{_attr("|".join(BS.ITEM_ANSWERS))}">Which severity does backlog #{n}\'s '
                     f'Item take back? Its <code>(was …)</code> records '
                     f'<code>{_attr(e["proposed_item"] or "none")}</code>.</p>')
    parts.append("</article>")
    return "\n".join(parts)


STYLE = """
:root{--good:#2f7a4a;--ink:#1d1f23;--ink-soft:#30343b;--ink-faint:#6a6f78;--structure:#d9d6cf;--bg:#fbfaf7;--fg:#1d1f23;--fg2:#30343b;--fg3:#6a6f78;--rule:#d9d6cf;--accent:#8a5a2b;--link:#1f5d8c;--em:#2d4a7c;--card:#ffffff;--line:#555b66;--blue:#2f6a8a;--blue-bg:#e4eff5;
 --verified:#2f7a4a;--verified-br:#9fd0ae;--cool:#2f6a8a;--hot:#b4472f;--warn:#a8770a;--defect:#b4472f}
:root[data-theme="light"]{--good:#2f7a4a;--ink:#1d1f23;--ink-soft:#30343b;--ink-faint:#6a6f78;--structure:#d9d6cf;--bg:#fbfaf7;--fg:#1d1f23;--fg2:#30343b;--fg3:#6a6f78;--rule:#d9d6cf;--accent:#8a5a2b;--link:#1f5d8c;--em:#2d4a7c;--card:#ffffff;--line:#555b66;--blue:#2f6a8a;--blue-bg:#e4eff5;
 --verified:#2f7a4a;--verified-br:#9fd0ae;--cool:#2f6a8a;--hot:#b4472f;--warn:#a8770a;--defect:#b4472f}
:root[data-theme="dark"]{--good:#7fd09a;--ink:#e8e6e1;--ink-soft:#cfccc5;--ink-faint:#9a9fa8;--structure:#33363d;--bg:#16181c;--fg:#e8e6e1;--fg2:#cfccc5;--fg3:#9a9fa8;--rule:#33363d;--accent:#cb9a68;--link:#8cbde0;--em:#9db8e8;--card:#1f2228;--line:#a5abb6;--blue:#8cc4e0;--blue-bg:#1a2c38;
 --verified:#7fd09a;--verified-br:#3d6b4c;--cool:#8cc4e0;--hot:#f08a70;--warn:#f0c45a;--defect:#f08a70}
@media (prefers-color-scheme: dark){:root:not([data-theme="light"]){--good:#7fd09a;--ink:#e8e6e1;--ink-soft:#cfccc5;--ink-faint:#9a9fa8;--structure:#33363d;--bg:#16181c;--fg:#e8e6e1;--fg2:#cfccc5;--fg3:#9a9fa8;--rule:#33363d;--accent:#cb9a68;--link:#8cbde0;--em:#9db8e8;--card:#1f2228;--line:#a5abb6;--blue:#8cc4e0;--blue-bg:#1a2c38;
 --verified:#7fd09a;--verified-br:#3d6b4c;--cool:#8cc4e0;--hot:#f08a70;--warn:#f0c45a;--defect:#f08a70}}
body{background:var(--bg);color:var(--fg);font:16px/1.55 -apple-system,BlinkMacSystemFont,"Segoe UI",sans-serif;margin:0}
main{max-width:920px;margin:0 auto;padding:24px 16px 80px}
h1{font-size:1.7rem;margin:.2em 0;line-height:1.25}
h2{font-size:1.3rem;margin-top:2.2em;border-bottom:1px solid var(--rule);padding-bottom:.25em}
h4{margin:.1em 0 .4em;font-size:1.02rem}
a{color:var(--link)}
code{font:.86em ui-monospace,Menlo,monospace;background:var(--card);border:1px solid var(--rule);border-radius:4px;padding:0 .25em;overflow-wrap:anywhere}
pre{white-space:pre-wrap;background:var(--card);border:1px solid var(--rule);border-radius:8px;padding:.7em .9em;font:.85rem ui-monospace,Menlo,monospace}
.howto{font-size:.88rem;color:var(--fg3);background:var(--card);border:1px solid var(--rule);border-radius:8px;padding:.6em .9em;margin:1em 0}
.why-group{color:var(--fg2);border-left:3px solid var(--accent);padding:.2em .8em}
article.row{background:var(--card);border:1px solid var(--rule);border-radius:10px;padding:.7em 1em;margin:1em 0}
article.row .today{margin:.2em 0;color:var(--fg2)}
article.row ul.why{margin:.3em 0 .5em;padding-left:1.2em;font-size:.92rem}
.cell{font-size:.88rem;max-height:14em;overflow:auto;border:1px solid var(--rule);border-radius:6px;padding:.4em .6em;margin:.4em 0;overflow-wrap:anywhere}
.cell .lab{display:block;font-size:.75rem;color:var(--fg3);text-transform:uppercase;letter-spacing:.04em}
table{border-collapse:collapse;font-size:.9rem;margin:.6em 0}
th,td{border:1px solid var(--rule);padding:.3em .6em;text-align:left;vertical-align:top}
figure{margin:1.2em 0;background:var(--card);border:1px solid var(--rule);border-radius:10px;padding:12px;overflow-x:auto}
figcaption{font-size:.88rem;color:var(--fg3);margin-top:.5em}
svg{display:block;width:100%;height:auto;min-width:640px}
svg text{fill:var(--fg);font:13px -apple-system,BlinkMacSystemFont,sans-serif}
svg .box{fill:var(--bg);stroke:var(--line);stroke-width:1.4}
svg .you{fill:var(--blue-bg);stroke:var(--blue);stroke-width:1.6}
svg .ar{stroke:var(--line);stroke-width:1.5;fill:none;marker-end:url(#ah)}
"""

DIAGRAM = """<figure><svg viewBox="0 0 900 120" role="img" aria-label="How an answer travels">
<defs><marker id="ah" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto">
<path d="M0,0 L10,5 L0,10 z" fill="var(--line)"/></marker></defs>
<rect class="you" x="5" y="25" width="190" height="70" rx="8"/>
<text x="100" y="55" text-anchor="middle">You click a value</text><text x="100" y="75" text-anchor="middle">on a card</text>
<rect class="box" x="235" y="25" width="190" height="70" rx="8"/>
<text x="330" y="55" text-anchor="middle">questions.md gets</text><text x="330" y="75" text-anchor="middle">ANSWER: &lt;value&gt;</text>
<rect class="box" x="465" y="25" width="200" height="70" rx="8"/>
<text x="565" y="50" text-anchor="middle">the coordinator writes</text><text x="565" y="68" text-anchor="middle">- backlog #N: &lt;value&gt;</text>
<text x="565" y="86" text-anchor="middle">under the ask's ## Answer</text>
<rect class="box" x="705" y="25" width="190" height="70" rx="8"/>
<text x="800" y="55" text-anchor="middle">--apply --ask writes</text><text x="800" y="75" text-anchor="middle">that row, one PR</text>
<path class="ar" d="M195,60 L233,60"/><path class="ar" d="M425,60 L463,60"/><path class="ar" d="M665,60 L703,60"/>
</svg><figcaption>Nothing is written to the backlog by a click. Your answer reaches a row only through the ask's
answer line and <code>--apply</code>, and only while the row is still exactly the line you were shown.</figcaption></figure>"""


def fragment(ask_rel: str, entries: list[dict], rows: dict, answers) -> str:
    """PURE. The page's fragment: type declaration, style, the open questions, the flow, then the cards by reason."""
    words: dict[str, list[str]] = {}
    for w, v in BS.WORD_MAP.items():
        words.setdefault(v, []).append(w)
    word_rows = "".join(f"<tr><td><code>{_attr(v)}</code></td><td>{_attr(', '.join(sorted(ws)))}</td></tr>"
                        for v, ws in sorted(words.items()))
    n_items = sum(1 for e in entries if e["needs_item"])
    answered = sum(1 for e in entries if e["num"] in answers.values)
    out = [
        '<meta name="page-type" content="walkthrough">',
        f'<meta name="walks" content="{_attr(ask_rel)}">',
        "<title>Backlog status: the rows waiting on your answer</title>",
        f"<style>{STYLE}</style>",
        '<main class="ex-body">',
        "<h1>Backlog status: the rows waiting on your answer</h1>",
        f'<p>Built from <code>{_attr(ask_rel)}</code> and the migration record. {len(entries)} rows are listed '
        f"({n_items} also need an Item severity); {answered} already carry an answer. Answer any subset, in any "
        "visit: an unanswered row stays exactly as it is.</p>",
        '<div class="howto">Served at <code>http://127.0.0.1:7391/latest</code> (the newest page) or by this '
        "page's own file name. If that does not load, run <code>python3 scripts/explainer-serve.py</code> from the "
        "project's top directory (safe to run twice; a reboot stops it). A <code>file://</code> copy reads fine "
        "but cannot send. To ask a question instead, select text, press <b>ask</b>, type, <b>Send</b>, then say "
        "<i>read my questions</i>.</div>",
        "<h2>First, the two rules the answers rest on</h2>",
        "<p><b>1. The word map, as applied.</b> It was already applied to every row it settles; changing an entry "
        "later is an ordinary edit of the rows that carry that word.</p>",
        f"<table><tr><th>Value</th><th>First words that map to it</th></tr>{word_rows}</table>",
        "<p><b>2. The Item severity that replaced a tick.</b> A row whose Item cell leads with ✅ loses the tick "
        "and takes back a severity: the one its <code>(was …)</code> records when there is exactly one, else the "
        "one you name on the row's second card.</p>",
        '<p data-decision data-decision-label="word map" data-decision-options="answer the listed rows|change the '
        'word map first" data-decision-rec="answer the listed rows">Answer the listed rows as they stand, or change '
        "the word map first?</p>",
        "<h2>How an answer travels</h2>",
        DIAGRAM,
        "<p>No row becomes <code>needs-you</code> unless you answer it so. What a card shows as today's reading "
        "is what the row reads as now; it is never applied for you.</p>",
    ]
    for reason, group in _grouped(entries):
        title = f"First reason: {reason}" if reason else "Pending, no reason now"
        out.append(f'<h2 id="reason-{_attr(reason or "none")}">{_attr(title)} ({len(group)})</h2>')
        if reason:
            out.append(f'<p class="why-group">{_attr(WHY[reason])}</p>')
        out.extend(card_html(e, rows[e["num"]], answers) for e in group)
    out.append("</main>")
    return "\n".join(out) + "\n"


def compose(frag_path: pathlib.Path, page_path: pathlib.Path, root: pathlib.Path, source: str | None = None) -> None:
    """Run brief-compose over the fragment into the page. Raises SystemExit with its output on failure."""
    cmd = [sys.executable, str(SCRIPTS / "brief-compose.py"), "--content", str(frag_path), "--slug",
           page_path.stem.split("-walkthrough-", 1)[1], "--title",
           "Backlog status: the rows waiting on your answer", "--out", str(page_path)]
    if source:
        cmd += ["--source", source]
    env = dict(os.environ, EXPLAINER_SERVE_ROOT=str(root / "docs" / "explainers"))
    r = subprocess.run(cmd, cwd=str(root), env=env, capture_output=True, text=True, timeout=240)
    if r.returncode != 0:
        raise SystemExit(f"gen-status-ask-page: brief-compose failed (rc {r.returncode}): "
                         f"{(r.stderr or r.stdout).strip()[:600]}")


def build(ask: str, root: pathlib.Path = ROOT) -> tuple[pathlib.Path, int]:
    ask_rel = BS.norm_ask_path(ask)
    record = BS.load_record(root / BS.RECORD_REL)
    ask_text = (root / ask_rel).read_text(encoding="utf-8")
    GT = BS._load("goal-tree")
    entries, rows, answers = gather((root / "docs/backlog.md").read_text(encoding="utf-8"), record, ask_rel,
                                    ask_text, GT.legacy_needs_owner)
    _frag_rel, page_rel = page_paths(ask_rel)
    with tempfile.TemporaryDirectory() as td:          # the composer copies it beside the page; a refusal writes none
        frag_path = pathlib.Path(td) / "fragment.html"
        frag_path.write_text(fragment(ask_rel, entries, rows, answers), encoding="utf-8")
        compose(frag_path, root / page_rel, root)
    return root / page_rel, len(entries)


# ─────────────────────────────────────────────────────────────────────────────── self-test

def _decisions(page: str) -> list[str]:
    """Every decision label the composed page carries, in order (the composer's tag is `<label> — DECISION`)."""
    return re.findall(r'data-decision-label="([^"]*)"', page)


def self_test() -> int:
    """The suite, inside `fixture_git.isolated()`: every `--self-test` runs isolated (backlog #382)."""
    import fixture_git
    with fixture_git.isolated():
        return _self_test_body()


def _self_test_body() -> int:
    ok = fail = 0

    def case(name: str, got, want: object = True) -> None:
        nonlocal ok, fail
        try:
            v = got() if callable(got) else got
        except Exception as e:  # noqa: BLE001
            v = f"raised {type(e).__name__}: {e}"
        if v == want:
            ok += 1
            print(f"  ok     {name}")
        else:
            fail += 1
            print(f"  [FAIL] {name}: got {v!r}, want {want!r}")

    # A fixture backlog: rows 1-4 pending (an unmapped one, a contradicted one, an item one, a done-word-reads-open
    # one), row 5 clean and NOT listed. Independent literals throughout (the code's own sets are not looped).
    head = ("# Backlog\n\n## Items\n\n| # | Item | Touches | Size | Bundle | Status |\n"
            "|---|---|---|---|---|---|\n")
    lines = {
        1: "| 1 | 🟡 **Alpha** body one | `x` | S | (tooling) | HALF DONE, rest open |",
        2: "| 2 | 🟠 **Beta** body two | `x` | S | (tooling) | OPEN ✅ but ticked |",
        3: "| 3 | ✅ **Gamma** body three | `x` | S | (tooling) | ✅ CLOSED 2026-01-01 |",
        4: "| 4 | 🟢 **Delta** body four | `x` | S | (tooling) | DONE, said the filer |",
        5: "| 5 | 🟢 **Clean** body five | `x` | S | (tooling) | OPEN, plain |",
    }
    backlog = head + "\n".join(lines.values()) + "\n"
    pins = {str(n): BS.row_pin(lines[n]) for n in (1, 2, 3, 4)}
    ASK = "docs/asks/2026-01-02-backlog-status-facet.md"
    record = {"build_commit": "x", "counts": {}, "pending": dict(pins), "asks": {ASK: dict(pins)}, "decided": {}}
    no_owner = lambda row: False  # noqa: E731
    answered_text = "# q\n\n## Answer\n\n- backlog #2: done\n- backlog #3: done; item 🟡\n"

    def run(rec=record, text=backlog, ask_text="# q\n", ask=ASK):
        return gather(text, rec, ask, ask_text, no_owner)

    case("every reason the rule can report has an owner sentence",
         lambda: sorted(WHY) == sorted(["unmapped", "contradicted-by-tick", "done-word-reads-open",
                                        "needs-you-candidate", "item-tick-without-severity"])
         and sorted(WHY) == sorted(BS.REASONS))
    case("a reason with no sentence is refused, never drawn blank",
         lambda: reason_text("a-sixth-reason", {}), "raised ValueError: no explanation for the reason "
         "'a-sixth-reason': add it to WHY")
    case("an unmapped row names its first word; another reason's sentence stands alone",
         lambda: (reason_text("unmapped", {"first_word": "Shelved"}).endswith(" (first word: 'Shelved')"),
                  reason_text("unmapped", {"first_word": ""}).endswith(" (no first word)"),
                  reason_text("contradicted-by-tick", {"first_word": "Shelved"}) == WHY["contradicted-by-tick"]),
         (True, True, True))

    case("a row the owner predicate flags carries that reason on its card",
         lambda: [e["reasons"] for e in gather(backlog, dict(record), ASK, "# q\n",
                                                lambda row: row["num"] == 1)[0] if e["num"] == 1],
         [["unmapped", "needs-you-candidate"]])
    case("a page for another ask with no rows walks THAT ask and draws no card",
         lambda: (lambda f: ('<meta name="walks" content="docs/asks/2026-02-03-other.md">' in f,
                             f.count('<article class="row"')))(
             fragment("docs/asks/2026-02-03-other.md", [], {}, BS.Answers({}, {}))),
         (True, 0))

    def _cards():
        entries, rows, answers = run()
        frag = fragment(ASK, entries, rows, answers)
        return (sorted(e["num"] for e in entries),
                [l for l in _decisions(frag) if l != "word map"])
    case("one card per listed row, and an Item card only where the Item needs a severity", _cards,
         ([1, 2, 3, 4], ["backlog #1", "backlog #2", "backlog #4", "backlog #3", "backlog #3 item"]))

    def _grouping():
        entries, rows, answers = run()
        return [(r, [e["num"] for e in g]) for r, g in _grouped(entries)]
    case("cards are grouped by first reason, in the rule's order", _grouping,
         [("unmapped", [1]), ("contradicted-by-tick", [2]), ("done-word-reads-open", [4]),
          ("item-tick-without-severity", [3])])

    def _answered():
        entries, rows, answers = run(ask_text=answered_text)
        frag = fragment(ASK, entries, rows, answers)
        return re.findall(r'data-decision="([^"]*)" data-decision-label="([^"]*)"', frag)
    case("an answer line in the ask draws its card answered; an unanswered card stays open", _answered,
         [("", "backlog #1"), ("done", "backlog #2"), ("", "backlog #4"), ("done", "backlog #3"),
          ("🟡", "backlog #3 item")])

    def _edited():
        return run(text=backlog.replace("HALF DONE, rest open", "HALF DONE, rest still open"))
    case("a listed row whose line moved since the ask is refused", lambda: str(_try(_edited)).startswith(
        "backlog #1 is pending and its line is missing or differs"))

    def _left():
        rec = {**record, "pending": {k: v for k, v in pins.items() if k != "2"}}
        return run(rec=rec)
    case("a listed row that has left the pending set is refused",
         lambda: str(_try(_left)), "backlog #2 has left the pending set or its pin moved since this ask was written")
    case("an ask the record does not hold is refused",
         lambda: str(_try(lambda: run(ask="docs/asks/2026-01-03-other.md"))),
         "`docs/asks/2026-01-03-other.md` is not a registered ask in the migration record")

    def _only_listed():
        older = {"1": pins["1"]}
        rec = {**record, "asks": {"docs/asks/2026-01-01-old.md": older, ASK: dict(pins)}}
        entries, _r, _a = gather(backlog, rec, "docs/asks/2026-01-01-old.md", "# q\n", no_owner)
        return [e["num"] for e in entries]
    case("an older ask shows only the rows it listed", _only_listed, [1])
    case("the page path follows the ask's date and slug",
         lambda: page_paths("docs/asks/2026-12-17-backlog-status-facet.md"),
         ("docs/explainers/2026-12-17-walkthrough-backlog-status-facet.fragment.html",
          "docs/explainers/2026-12-17-walkthrough-backlog-status-facet.html"))

    # The emitted artifact PARSES: compose the fixture into a scratch project and read the composed page back.
    def _composed():
        with tempfile.TemporaryDirectory() as td:
            t = pathlib.Path(td)
            (t / "docs/explainers").mkdir(parents=True)
            (t / "docs/asks").mkdir(parents=True)
            (t / ASK).write_text(answered_text, encoding="utf-8")
            entries, rows, answers = run(ask_text=answered_text)
            frag_rel, page_rel = page_paths(ASK)
            (t / "frag.html").write_text(fragment(ASK, entries, rows, answers), encoding="utf-8")
            compose(t / "frag.html", t / page_rel, t, source=str(ROOT / ".agents/skills/explain-topic/seed-page.html"))
            return (t / page_rel).read_text(encoding="utf-8")
    page = _try(_composed)
    page_ok = isinstance(page, str)
    case("the fixture composes into a page", page_ok or str(page), True)
    page = page if page_ok else ""
    FP = BS._load("gen-features-page")
    case("every inline script of the composed page parses (node --check)", lambda: FP.scripts_parse(page), [])
    case("the composed page's markup is well nested", lambda: page_markup.subset_problems(page), [])
    case("the composed page carries one decision tag per card, plus the word-map question",
         lambda: len(re.findall(r"DECISION \d+ of 6\b", page)) >= 6 and len(_decisions(page)) == 6)
    case("the composed page declares itself a walkthrough of the ask",
         lambda: (page_markup.page_type(page), page_markup.walks(page)), ("walkthrough", ASK))

    print(f"\n{ok}/{ok + fail} passed")
    return 1 if fail else 0


def _try(fn):
    try:
        return fn()
    except (ValueError, SystemExit) as e:
        return e


def main(argv: list[str]) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--ask", help="the ask to walk: a key of the migration record's `asks`")
    ap.add_argument("--self-test", action="store_true")
    a = ap.parse_args(argv)
    if a.self_test:
        return self_test()
    if not a.ask:
        ap.error("--ask is required (or --self-test)")
    try:
        page, n = build(a.ask)
    except (ValueError, OSError, SystemExit) as e:
        print(f"gen-status-ask-page: REFUSED — {e}. Nothing was written.", file=sys.stderr)
        return 2
    print(f"{n} card(s) in {page.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
