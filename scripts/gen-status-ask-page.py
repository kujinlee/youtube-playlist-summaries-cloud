#!/usr/bin/env python3
"""The owner's walkthrough page for one backlog-status ask (backlog #471, slice S2a).

WHAT IT BUILDS. One card per row the ask lists, grouped by the row's FIRST reason, each showing the row's text, why
the one-time rule could not settle it, what it reads as today, and the four values as buttons (the composer's
decision card, `brief-compose.py` §3a of `.agents/skills/shared/explainer-delivery.md`). A row whose Item needs a
severity gets a second card for it. The owner answers any subset per visit: a click lands in `questions.md` as
`Q: ANSWER: <value>` under the section `backlog #N` (or `backlog #N item`, or `word map`); the coordinator APPENDS it
to the ask under `## Answers so far` (which leaves the ask open) as `- backlog #N: <value>`, `- backlog #N: item
<glyph>`, `- backlog #N: other <words>` (a ✎ Other… answer) or `- word map: <choice>`, and re-runs this script, which
draws every answered card green. The cards follow `backlog_status.row_states`: a `ready` or `waiting` row is drawn
with its controls; a row in any other state (decided, superseded, moved, gone, unlisted) is drawn in its own group
with what it reads now and no control, because an answer here no longer writes it.
`backlog_status.py --apply --ask` stays the only writer of `docs/backlog.md`.

WHAT IT READS, AND NOTHING ELSE. The ask (`--ask PATH`, a key of the migration record's `asks`), the record
(`scripts/backlog-status-migration.json`) and the working `docs/backlog.md`, all through `backlog_status`: the rows
and their states come from `backlog_status.row_states` (the function `--apply` reads), each answerable row's reasons
and proposal from `backlog_status.entry_of` (the function `--ask --write` used), and the answers from
`backlog_status.read_answers`. It REFUSES (exit 2, nothing written) only an ask the record does not hold; no row's
state is refused.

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
import json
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
    """PURE (given a pure `needs_owner`). `(entries, rows, answers)`: one entry per row `BS.row_states` returns for
    the ask, each carrying its `state` (`st`). A `ready` or `waiting` row's entry is `BS.entry_of` (its reasons and
    proposal, as `--ask --write` drew them); any other state's is drawn from the row as it reads now. It never
    raises on a row's state; an ask the record does not register is refused."""
    if ask_rel not in record["asks"]:
        raise ValueError(f"`{ask_rel}` is not a registered ask in the migration record")
    rows = {r["num"]: r for r in BS.classify_rows(backlog_text)}
    states, answers = BS.row_states(backlog_text, record, ask_rel, ask_text, BS.needs_item_fn(rows, needs_owner))
    entries = []
    for n, s in states.items():
        if s["state"] in ANSWERABLE:
            e = BS.entry_of(rows[n], needs_owner)
        else:
            e = {"num": n, "section": rows[n]["section"] if n in rows else "", "reasons": [], "first_word": "",
                 "proposed": s["reads"][0] if s["reads"] else "", "needs_item": False, "proposed_item": None}
        e["st"] = s
        entries.append(e)
    return entries, rows, answers


ANSWERABLE = ("ready", "waiting")                      # the states an answer here can still decide
CLOSED = "closed"                                     # the group of every other state, drawn without controls


def _grouped(entries: list[dict]) -> list[tuple[str, list[dict]]]:
    order = list(BS.REASONS) + ["", CLOSED]
    groups: dict[str, list[dict]] = {}
    for e in entries:
        key = (CLOSED if e["st"]["state"] not in ANSWERABLE else (e["reasons"][0] if e["reasons"] else ""))
        groups.setdefault(key, []).append(e)
    return [(r, sorted(groups[r], key=lambda e: e["num"])) for r in order if r in groups]


def _attr(s: str) -> str:
    return html.escape(s, quote=True)


def shown(answers, field: str, n: int) -> str:
    """PURE. What a card's decision element shows for row `n`'s `field` (`status` or `item`): the latest value, or
    `other: <words>` for an ✎ Other… given on THAT card (R2-CX-M1), or "" when it is unanswered."""
    value, other = ((answers.values, answers.others) if field == "status" else (answers.items, answers.item_others))
    return value[n] if n in value else (BS.OTHER + other[n] if n in other else "")


# What a card in a state an answer here no longer decides says: only what is READ (the row's token, the ask that
# decided it or lists it), never a cause.
STATE_TEXT = {
    "decided": "Decided; reads <code>{now}</code>.",
    "superseded": "Asked again in the later ask <code>{by}</code>: answer it there. The row reads <code>{now}</code>.",
    "moved": "Its line changed since this ask was written, so no answer here is written. The row reads "
             "<code>{now}</code>.",
    "gone": "The row is no longer in <code>docs/backlog.md</code>, so no answer here is written.",
    "unlisted": "This ask does not list it, so an answer line here is not written.",
}


def card_html(e: dict, row: dict, answers) -> str:
    """PURE. One row's card. A `ready` or `waiting` row: its text, the reasons, today's reading, and one (or two)
    decision elements. Any other state: what is READ (`STATE_TEXT`) and no decision element — an answer here no
    longer decides it."""
    n, s = e["num"], e["st"]
    if s["state"] == "decided":
        # Plain B: a decided card shows "decided; reads X" and nothing else — no ask, no later answer, no controls.
        return "\n".join([f'<article class="row" id="row-{n}">',
                          f'<h4>backlog #{n} — {page_markup.render_inline(row.get("title") or "")}</h4>',
                          f'<p class="today">{STATE_TEXT["decided"].format(now=_attr(s["reads"][0]))}</p>',
                          "</article>"])
    # An answer that is none of the four (✎ Other…) is DRAWN, as `other: <words>`, on the card it was given on, so a
    # rebuild keeps it (R1-CX-M2 / R1-CL-m2, R2-CX-M1); the latest line wins (R2-CX-H1).
    value, item = shown(answers, "status", n), shown(answers, "item", n)
    answerable = s["state"] in ANSWERABLE
    if answerable:
        reads = "closed" if e["proposed"] == "done" else "open"
        why = "".join(f"<li><b>{_attr(r)}</b> — {_attr(reason_text(r, e))}</li>" for r in e["reasons"]) or \
            "<li>No reason applies now; it is still pending, so it still needs your answer.</li>"
        today = (f'<p class="today">Reads <b>{reads}</b> today, so it would show as <code>{_attr(e["proposed"])}'
                 f'</code> if nothing changed. Section: {_attr(e["section"])}.</p>')
    else:
        # What the row reads NOW, from its current line — never an answer claimed as current (R2-CX-M3).
        now = s["reads"][0] if s["reads"] else ""
        text = STATE_TEXT[s["state"]].format(by=_attr(s["by"] or ""), now=_attr(now))
        today = f'<p class="today">{text}' + (f' Section: {_attr(e["section"])}.' if e["section"] else "") + "</p>"
        why = ""
    if n in answers.others:
        why += ("<li>Your own answer is recorded; the row stays pending until it gets one of the four values."
                "</li>")
    if n in answers.item_others:
        why += ("<li>Your own Item answer is recorded; the Item takes a severity only from one of the five on its "
                "card.</li>")
    body = row.get("body") or ""
    parts = [
        f'<article class="row" id="row-{n}">',
        f'<h4>backlog #{n} — {page_markup.render_inline(row.get("title") or "")}</h4>',
        today,
    ]
    if why:
        parts.append(f'<ul class="why">{why}</ul>')
    if row.get("status") is not None:
        parts.append(f'<div class="cell"><span class="lab">Status cell</span>'
                     f'{page_markup.render_inline(row["status"])}</div>')
    if body:
        parts.append(f'<details><summary>Item text</summary><div class="cell">'
                     f'{page_markup.render_inline(body)}</div></details>')
    if answerable:
        parts.append(f'<p data-decision="{_attr(value)}" data-decision-label="backlog #{n}" '
                     f'data-decision-options="{_attr("|".join(BS.STATUSES))}">Which value does backlog #{n} take?</p>')
        if e["needs_item"]:
            parts.append(f'<p data-decision="{_attr(item)}" data-decision-label="backlog #{n} {ITEM_LABEL}" '
                         f'data-decision-options="{_attr("|".join(BS.ITEM_ANSWERS))}">Which severity does backlog '
                         f'#{n}\'s Item take back? Its <code>(was …)</code> records '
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
.alarm{border:2px solid var(--hot);border-radius:8px;padding:.5em .9em;margin:1em 0;color:var(--fg)}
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
<text x="565" y="86" text-anchor="middle">under ## Answers so far</text>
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
    states = {e["num"]: e["st"] for e in entries}
    answered = sum(1 for s in states.values()
                   if s["state"] == "ready" or (s["state"] == "decided" and s["by"] == ask_rel))
    # A closed ask that left listed rows not decided (R2-CX-M2) — those rows reach NEEDS YOU no more, so the page
    # says so first, with the recovery: a follow-up ask. The same rows `apply` reports (`BS.closed_early`).
    left = BS.closed_early(states, answers)
    alarm = []
    if left:
        alarm.append(f'<p class="alarm">{_attr(BS.closed_early_line(ask_rel, left))}</p>')
    if answers.problems:
        # A line that cannot be read is never dropped in silence (R2 LOOSENING-CHECK): each is named here.
        alarm.append('<div class="alarm"><b>⚠ Lines not read</b> — each is ignored until a corrected line is '
                     "appended:<ul>" + "".join(f"<li>{_attr(x)}</li>" for x in answers.problems) + "</ul></div>")
    out = [
        '<meta name="page-type" content="walkthrough">',
        f'<meta name="walks" content="{_attr(ask_rel)}">',
        "<title>Backlog status: the rows waiting on your answer</title>",
        f"<style>{STYLE}</style>",
        '<main class="ex-column ex-body">',
        "<h1>Backlog status: the rows waiting on your answer</h1>",
        *alarm,
        f'<p>Built from <code>{_attr(ask_rel)}</code> and the migration record. {len(entries)} rows are listed '
        f"({n_items} also need an Item severity); {answered} already carry an answer. Answer any subset, in any "
        "visit: a row with no answer stays exactly as it is. Each answer is appended to the ask under "
        "<code>## Answers so far</code>, which keeps it open; a row needing an Item severity is applied once both "
        "halves are in, and a ✎ Other… answer is recorded on its card but never applied. To change an answer "
        "before <code>--apply</code> has written its row, append it again: the later line wins. Once that apply "
        "has written its row, the row is decided and this ask no longer writes it: change it by editing "
        "<code>docs/backlog.md</code>. To correct an answer before the apply that wrote it has merged, "
        + re.sub(r"`([^`]+)`", r"<code>\1</code>", html.escape(BS.RECOVERY_TEXT, quote=False))
        + ". The ask closes only when <code>## Answer</code> is appended, after the last "
        "row.</p>",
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
        f'<p data-decision="{_attr(answers.word_map or "")}" data-decision-label="word map" '
        'data-decision-options="answer the listed rows|change the word map first" data-decision-rec="answer the '
        'listed rows">Answer the listed rows as they stand, or change the word map first?</p>',
        "<h2>How an answer travels</h2>",
        DIAGRAM,
        "<p>No row becomes <code>needs-you</code> unless you answer it so. What a card shows as today's reading "
        "is what the row reads as now; it is never applied for you.</p>",
    ]
    for reason, group in _grouped(entries):
        title = ("Decided, or no longer answered here" if reason == CLOSED else
                 f"First reason: {reason}" if reason else "Pending, no reason now")
        out.append(f'<h2 id="reason-{_attr(reason or "none")}">{_attr(title)} ({len(group)})</h2>')
        if reason and reason != CLOSED:
            out.append(f'<p class="why-group">{_attr(WHY[reason])}</p>')
        out.extend(card_html(e, rows.get(e["num"], {}), answers) for e in group)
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


# ─────────────────────────────────────────────────────────────────────────────── property run (Phase 6)
#
# A seeded, bounded random walk over the answer protocol, ported from the Phase 6 review's harness (candidate C):
# appended answer lines (good, half, Other, unreadable), an early close, `--apply` (pending rows only: plain B), a
# hand edit of a DECIDED row, a deleted row, a follow-up ask, and a merge (the base moves).
# After every step the properties hold; a violation is one CLASS (its id plus its message with numbers masked).
#   P1 apply, the page or a follow-up raises        P2 a second apply with nothing between changes anything
#   P3 apply overwrites a hand edit, or rewrites a decided row with no new line
#   P4 one appended line (and an apply) does not put a pending row where the owner says
#   P5 a report names a later answer that does not exist, calls a row "unanswered", or names an Other wrongly
#   P6 the page does not say what a decided row READS      P8 an unlisted row's answer is not on the page
#   P9 the gate raises, or is red after every ask is applied and following its red sentences literally does not
#      green it: `BS.recover` (`BS.RECOVERY_TEXT` performed, the self-test's own function) over exactly the rows they
#      name, then `--apply` of exactly the asks they name, then `BS.DELETED_DECIDED_TEXT` if the gate says it. It
#      witnesses that the narrow recovery greens the gate; it does not witness that other rows survive (the
#      self-test case "the written recovery corrects only the named row" does)
P_ASK1 = "docs/asks/2026-01-02-backlog-status-facet.md"
P_ASK2 = "docs/asks/2026-01-03-backlog-status-facet-followup.md"
P_UNLISTED = 9
P_ROWS = {                      # independent literals: three rows whose Item needs a severity, three that do not
    1: "| 1 | ✅ **Pa** body pa | `x` | S | (tooling) | BUILT pa |",
    2: "| 2 | ✅ (was 🟡, then 🔴) **Pb** body pb | `x` | S | (tooling) | ✅ CLOSED 2026-01-01 |",
    3: "| 3 | ✅ **Pc** body pc | `x` | S | (tooling) | ✅ CLOSED 2026-01-02 |",
    4: "| 4 | 🟡 **Pd** body pd | `x` | S | (tooling) | HALF DONE, pd |",
    5: "| 5 | 🟠 **Pe** body pe | `x` | S | (tooling) | OPEN ✅ but pe |",
    6: "| 6 | 🟢 **Pf** body pf | `x` | S | (tooling) | DONE, said pf |",
}
P_HEAD = ("# Backlog\n\n## Items\n\n| # | Item | Touches | Size | Bundle | Status |\n|---|---|---|---|---|---|\n")
P_ASK_HEAD = "# ask\n\ndecision: backlog #471\n\n" + BS.PROGRESS + "\n"


def _p_world():
    text = P_HEAD + "\n".join(P_ROWS.values()) + "\n"
    pins = {str(n): BS.row_pin(line) for n, line in P_ROWS.items()}
    return text, {"build_commit": "x", "counts": {}, "pending": dict(pins), "asks": {P_ASK1: dict(pins)},
                  "decided": {}}


def _p_edit(text: str, n: int, value: str | None = None, glyph: str | None = None) -> str:
    """A HAND edit of row `n` (not the module's writer): its Status cell's first token, or its Item's leading glyph."""
    lines = text.split("\n")
    i = BS._row_index(lines)[n]
    parts = lines[i].split(" | ")
    if value is not None:
        cell = parts[-1].rsplit(" |", 1)[0]
        first, _, rest = cell.partition(" ")
        parts[-1] = (f"{value} {rest}" if first in BS.STATUSES else f"{value} {cell}") + " |"
    if glyph is not None:
        cell = parts[1]
        lead = next((g for g in BS.SEVERITY_GLYPHS + ("✅",) if cell.startswith(g)), None)
        rest = cell[len(lead):].lstrip() if lead else cell
        parts[1] = rest if glyph == "none" else f"{glyph} {rest}"
    lines[i] = " | ".join(parts)
    return "\n".join(lines)


def _p_answer(rng, n: int) -> str:
    k = rng.random()
    values, items = list(BS.STATUSES), list(BS.ITEM_ANSWERS)
    if k < .40:
        return f"- backlog #{n}: {rng.choice(values)}"
    if k < .60:
        return f"- backlog #{n}: {rng.choice(values)}; item {rng.choice(items)}"
    if k < .75:
        return f"- backlog #{n}: item {rng.choice(items)}"
    if k < .85:
        return f"- backlog #{n}: other words {rng.randint(0, 9)}"
    if k < .93:
        return f"- backlog #{n}: item other words {rng.randint(0, 9)}"
    return f"- backlog #{n}: {rng.choice(['closed', 'done; item x', ''])}"


def property_violations(seed: int, steps: int) -> list[tuple[str, str, list[str]]]:
    """PURE. One seeded walk of `steps` steps: every `(property id, what, trace)` it violates."""
    import collections
    import copy
    import random
    rng = random.Random(seed)
    text, rec = _p_world()
    keep = sorted(P_ROWS)
    no_owner = lambda row: False  # noqa: E731
    asks = {P_ASK1: P_ASK_HEAD}
    trace: list[str] = []
    viol: list[tuple[str, str, list[str]]] = []
    dirty: set[int] = set()
    fresh: collections.Counter = collections.Counter()
    base = [text, copy.deepcopy(rec)]
    pre: set[int] = set()

    def bad(pid, what):
        viol.append((pid, what, list(trace)))

    def lines_for(ask, n):
        return [x for x in ask.split("\n") if x.startswith(f"- backlog #{n}:")]

    def token(t, n):
        line = BS.row_lines(t).get(n)
        return None if line is None else BS._now(line)

    def do_apply(t, r, p):
        return BS.apply(t, r, p, asks[p])

    def gate(t=None, r=None):
        t, r = (text, rec) if t is None else (t, r)
        try:
            return [e for e in BS.pending_errors(t, r, base[0], base[1], read_ask=asks.get) if e != BS.FIRST_RECORD]
        except Exception as e:                                                  # noqa: BLE001
            bad("P9-the-gate-raises", f"{type(e).__name__}: {e}"[:110])
            return [f"left `pending` (the gate raised: {e})"]

    def check_gate():
        t0, r0 = text, rec
        try:
            for p in asks:
                t0, r0, _ = do_apply(t0, r0, p)
        except Exception:                                                       # noqa: BLE001
            return                                                              # P1 reports it
        errs = [e for e in gate(t0, r0) if "left `pending`" in e]
        if not errs:
            return
        # the written recovery, followed as the red sentences say: `BS.recover` (the ONE function the self-test also
        # calls) over exactly the rows they name, then `--apply` of exactly the asks they name — never every ask
        named = [m.groups() for e in errs
                 for m in [re.match(r"backlog #(\d+) left `pending`.*--apply --ask (\S+)\)$", e)] if m]
        try:
            t2, r2 = BS.recover(base[0], base[1], t0, r0, [k_ for k_, _p in named])
            for p in dict.fromkeys(p_ for _k, p_ in named):
                t2, r2, _ = do_apply(t2, r2, p)
            if any(BS.DELETED_DECIDED_TEXT in e for e in gate(t2, r2)):        # its own sentence, followed too
                on_file = BS.row_lines(t2)
                for k_ in [k_ for k_ in r2["decided"] if int(k_) not in on_file and k_ not in base[1]["decided"]]:
                    del r2["decided"][k_]
        except Exception as e:                                                  # noqa: BLE001
            bad("P9-the-recovery-raises", f"{type(e).__name__}: {e}"[:110])
            return
        if [e for e in gate(t2, r2) if "left `pending`" in e]:
            bad("P9-gate-red-after-apply-and-the-recovery-fails", errs[0][:100])

    def check_apply(p):
        nonlocal text, rec
        before = {n: BS.row_lines(text).get(n) for n in keep}
        try:
            new, r2, rep = do_apply(text, rec, p)
        except Exception as e:                                                  # noqa: BLE001
            bad("P1-apply-raises", f"{type(e).__name__}: {e}"[:160])
            return
        after = {n: BS.row_lines(new).get(n) for n in keep}
        # P1 (backlog #994): a row `apply` HELD BACK is an allowed outcome, never a raise — and it must be held for
        # real: its line byte-identical in the backlog text and the row still pending in the record.
        for n in BS.held_rows(rep):
            if before.get(n) != after.get(n) or str(n) not in r2["pending"]:
                bad("P1-a-held-row-was-written", f"#{n}")
        for n in keep:
            if before[n] != after[n]:
                if n in dirty:
                    bad("P3-overwrote-a-hand-edit", f"#{n}: {BS._now(before[n])} -> {BS._now(after[n])}")
                elif str(n) not in rec["pending"] and sum(v for (_q, m), v in fresh.items() if m == n) == 0:
                    bad("P3b-rewrote-with-no-new-answer-line", f"#{n}")
                fresh.update({(q, m): -v for (q, m), v in fresh.items() if m == n})
                dirty.discard(n)
        try:
            new2, r3, _rep2 = BS.apply(new, r2, p, asks[p])
            if new2 != new or r3 != r2:
                bad("P2-not-idempotent", "a second apply with nothing in between changed the backlog or the record")
        except Exception as e:                                                  # noqa: BLE001
            bad("P1-apply-raises", f"second apply {type(e).__name__}: {e}"[:160])
        for line in rep:
            m = re.match(r"backlog #(\d+): (.*)", line)
            if m and "later answer" in m.group(2) and len(lines_for(asks[p], int(m.group(1)))) < 2:
                bad("P5-names-a-later-answer-that-does-not-exist", m.group(2)[:90])
            if m and "an Other" in m.group(2):
                bad("P5-names-an-Other-as-the-answer", m.group(2)[:90])
            if "unanswered" in line:
                bad("P5-calls-a-row-unanswered", line[:90])
        text, rec = new, r2

    def check_page(p):
        try:
            entries, rows, answers = gather(text, rec, p, asks[p], no_owner)
            frag = fragment(p, entries, rows, answers)
        except Exception as e:                                                  # noqa: BLE001
            bad("P1-page-raises", f"{type(e).__name__}: {e}"[:160])
            return
        if lines_for(asks[p], P_UNLISTED) and not re.search(rf"backlog #{P_UNLISTED}\b", frag):
            bad("P8-unlisted-answer-not-on-the-page", f"#{P_UNLISTED}")
        for n in keep:
            if str(n) in rec["decided"] and token(text, n) is not None and str(n) in rec["asks"][p]:
                if f"reads <code>{token(text, n)[0]}</code>" not in frag:
                    bad("P6-page-does-not-show-what-a-decided-row-reads", f"#{n}")

    def recoverable():
        for n in keep:
            if token(text, n) is None or str(n) not in rec["pending"]:
                continue
            p = next((q for q in reversed(list(rec["asks"])) if str(n) in rec["asks"][q]), None)
            want = [v for v in BS.STATUSES if v != token(text, n)[0]][0]
            try:
                new, _r, _rep = BS.apply(text, rec, p, asks[p] + f"\n- backlog #{n}: {want}; item 🟡\n")
            except Exception as e:                                              # noqa: BLE001
                bad("P1-apply-raises", f"probe {type(e).__name__}: {e}"[:160])
                continue
            got = token(new, n)
            if got is None or got[0] != want:
                bad("P4-no-single-append-recovers-a-pending-row", f"#{n}")

    for _ in range(steps):
        k = rng.random()
        paths = list(asks)
        p = rng.choice(paths)
        if k < .42:
            n = rng.choice(keep + ([P_UNLISTED] if rng.random() < .15 else []))
            line = _p_answer(rng, n)
            asks[p] += line + "\n"
            fresh[(p, n)] += 1
            trace.append(f"append[{paths.index(p) + 1}] {line}")
        elif k < .47 and "\n## Answer\n" not in asks[p]:
            asks[p] += "\n## Answer\n"
            trace.append(f"close[{paths.index(p) + 1}]")
        elif k < .75:
            trace.append(f"apply[{paths.index(p) + 1}]")
            check_apply(p)
        elif k < .87:
            dec = [n for n in keep if str(n) in rec["decided"] and token(text, n) is not None]
            if not dec:
                continue
            n = rng.choice(dec)
            if rng.random() < .7:
                v = rng.choice([v for v in BS.STATUSES if v != token(text, n)[0]])
                text = _p_edit(text, n, value=v)
                trace.append(f"hand-edit #{n} status -> {v}")
            else:
                g = rng.choice([g for g in BS.ITEM_ANSWERS if g != token(text, n)[1]])
                text = _p_edit(text, n, glyph=g)
                trace.append(f"hand-edit #{n} item -> {g}")
            dirty.add(n)
            pre.add(n)
        elif k < .92:
            live = [n for n in keep if token(text, n) is not None]
            if not live:
                continue
            n = rng.choice(live)
            text = BS.delete_row(text, n) if hasattr(BS, "delete_row") else "\n".join(
                x for x in text.split("\n") if x != BS.row_lines(text)[n])
            trace.append(f"delete #{n}")
        elif P_ASK2 not in asks and "\n## Answer\n" in asks[P_ASK1]:
            pend = {k_: v for k_, v in rec["pending"].items() if int(k_) in BS.row_lines(text)}
            if not pend or pend != rec["pending"]:
                continue
            try:
                rec = BS.register_ask(rec, P_ASK2, pend)
            except Exception as e:                                              # noqa: BLE001
                bad("P1-followup-raises", str(e)[:120])
                continue
            asks[P_ASK2] = P_ASK_HEAD
            trace.append("followup")
        else:
            continue
        for q in asks:
            check_page(q)
        if trace and trace[-1].startswith("apply"):
            recoverable()
            if not (pre & {int(k_) for k_ in set(base[1]["pending"]) - set(rec["pending"])}):
                check_gate()
        if rng.random() < .12 and trace and trace[-1].startswith("apply") and not gate():
            base[0], base[1] = text, copy.deepcopy(rec)
            pre.clear()
            trace.append("merge")
    return viol


def property_classes(seed0: int, n: int, steps: int) -> dict:
    """PURE. `{class: (seed, what, shortest trace)}` over seeds `seed0 .. seed0 + n - 1`; a class is the property id
    plus its message with row numbers and Other words masked."""
    found: dict = {}
    for s in range(seed0, seed0 + n):
        for pid, what, tr in property_violations(s, steps):
            sig = pid + " | " + re.sub(r"#\d+", "#N", re.sub(r"words \d", "words", what))[:110]
            if sig not in found or len(tr) < len(found[sig][2]):
                found[sig] = (s, what, tr)
    return found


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
    # one), row 5 clean and NOT listed, row 6 pending with NO reason now (R1-CL-M3: such a row must not drop), row 7
    # an item row whose `(was …)` records a severity. Independent literals throughout (the code's own sets are not looped).
    head = ("# Backlog\n\n## Items\n\n| # | Item | Touches | Size | Bundle | Status |\n"
            "|---|---|---|---|---|---|\n")
    lines = {
        1: "| 1 | 🟡 **Alpha** body one | `x` | S | (tooling) | HALF DONE, rest open |",
        2: "| 2 | 🟠 **Beta** body two | `x` | S | (tooling) | OPEN ✅ but ticked |",
        3: "| 3 | ✅ **Gamma** body three | `x` | S | (tooling) | ✅ CLOSED 2026-01-01 |",
        4: "| 4 | 🟢 **Delta** body four | `x` | S | (tooling) | DONE, said the filer |",
        5: "| 5 | 🟢 **Clean** body five | `x` | S | (tooling) | OPEN, plain |",
        6: "| 6 | 🟢 **Zeta** body six | `x` | S | (tooling) | OPEN, plain too |",
        7: "| 7 | ✅ (was 🟡, then 🟠) **Eta** body seven | `x` | S | (tooling) | ✅ CLOSED 2026-01-02 |",
    }
    backlog = head + "\n".join(lines.values()) + "\n"
    pins = {str(n): BS.row_pin(lines[n]) for n in (1, 2, 3, 4, 6, 7)}
    ASK = "docs/asks/2026-01-02-backlog-status-facet.md"
    record = {"build_commit": "x", "counts": {}, "pending": dict(pins), "asks": {ASK: dict(pins)}, "decided": {}}
    no_owner = lambda row: False  # noqa: E731
    answered_text = "# q\n\n## Answer\n\n- backlog #2: done\n- backlog #3: done; item 🟡\n"

    def run(rec=record, text=backlog, ask_text="# q\n", ask=ASK):
        return gather(text, rec, ask, ask_text, no_owner)

    def card_of(frag, n):
        return frag[frag.index(f'<article class="row" id="row-{n}">'):].split("</article>")[0]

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
         ([1, 2, 3, 4, 6, 7], ["backlog #1", "backlog #2", "backlog #4", "backlog #3", "backlog #3 item",
                                "backlog #7", "backlog #7 item", "backlog #6"]))

    def _grouping():
        entries, rows, answers = run()
        return [(r, [e["num"] for e in g]) for r, g in _grouped(entries)]
    case("cards are grouped by first reason, in the rule's order", _grouping,
         [("unmapped", [1]), ("contradicted-by-tick", [2]), ("done-word-reads-open", [4]),
          ("item-tick-without-severity", [3, 7]), ("", [6])])

    # R1-CL-M3: what a card SHOWS — the row's status cell, its Item text, what it reads as today, the Item card's own
    # options and the severity its `(was …)` records — and the header's answered count. Independent literals.
    def _card_contents():
        entries, rows, answers = run(ask_text=answered_text)
        frag = fragment(ASK, entries, rows, answers)
        card = lambda n: frag[frag.index(f'<article class="row" id="row-{n}">'):].split("</article>")[0]  # noqa
        return ("HALF DONE, rest open" in card(1), "body one" in card(1) and "<details>" in card(1),
                "Reads <b>open</b> today" in card(1), "Reads <b>closed</b> today" in card(3),
                'data-decision-options="🔴|🟠|🟡|🟢|none"' in card(7), "<code>🟡</code>" in card(7),
                "2 already carry an answer" in frag, card(6).count("data-decision-label") == 1)
    case("a card shows its status cell, Item text, today's reading, the Item options and the recorded severity",
         _card_contents, (True,) * 8)

    def _answered():
        entries, rows, answers = run(ask_text=answered_text)
        frag = fragment(ASK, entries, rows, answers)
        return re.findall(r'data-decision="([^"]*)" data-decision-label="([^"]*)"', frag)
    case("an answer line in the ask draws its card answered; an unanswered card stays open", _answered,
         [("", "word map"), ("", "backlog #1"), ("done", "backlog #2"), ("", "backlog #4"), ("done", "backlog #3"),
          ("🟡", "backlog #3 item"), ("", "backlog #7"), ("", "backlog #7 item"), ("", "backlog #6")])

    # Phase 6 (plain B): a row THIS ask's apply decided is drawn "decided; reads X" from its CURRENT line, with no
    # control and no ask named; so is a row another ask decided. Neither raises.
    def _applied():
        text1 = f"# q\n\n{BS.PROGRESS}\n- backlog #2: done\n"
        t2, rec2, _rep = BS.apply(backlog, json.loads(json.dumps(record)), ASK, text1)
        entries, rows, answers = gather(t2, rec2, ASK, text1, no_owner)
        frag = fragment(ASK, entries, rows, answers)
        two = card_of(frag, 2)
        stolen = {**rec2, "decided": {**rec2["decided"], "2": "docs/asks/2026-01-09-other.md"}}
        other_frag = fragment(ASK, *gather(t2, stolen, ASK, text1, no_owner))
        other = card_of(other_frag, 2)
        return (sorted(e["num"] for e in entries), [r for r, _g in _grouped(entries)][-1],
                "Decided; reads <code>done</code>." in two and ASK not in two, "data-decision" in two,
                "Decided; reads <code>done</code>." in other and "2026-01-09-other" not in other,
                "1 already carry an answer" in frag, "0 already carry an answer" in other_frag)
    case("a row this ask's apply decided is drawn decided with no control; another ask's too, never refused",
         _applied, ([1, 2, 3, 4, 6, 7], CLOSED, True, False, True, True, True))

    # R1-CX-M2 / R1-CL-m2: the word-map answer and a ✎ Other… answer reach the page from the ask.
    def _other_and_word_map():
        text = f"# q\n\n{BS.PROGRESS}\n- word map: change the word map first\n- backlog #1: other ask me later\n"
        entries, rows, answers = run(ask_text=text)
        frag = fragment(ASK, entries, rows, answers)
        return (re.findall(r'data-decision="([^"]*)" data-decision-label="(word map|backlog #1)"', frag),
                "stays pending until it gets one of the four values" in frag)
    case("the word-map answer and an Other answer are drawn from the ask", _other_and_word_map,
         ([("change the word map first", "word map"), ("other: ask me later", "backlog #1")], True))

    # Phase 6 (gather is TOTAL): a moved line, a row that left `pending` with no ask on record, a deleted row and an
    # answer line naming a row the ask does not list are each DRAWN in their state, without a control — never raised.
    def _total():
        rec = {**record, "pending": {k: v for k, v in pins.items() if k != "2"}}
        text = (backlog.replace("HALF DONE, rest open", "HALF DONE, rest still open")
                .replace(lines[4] + "\n", ""))
        ask_text = f"# q\n\n{BS.PROGRESS}\n- backlog #5: done\n- backlog #9: open\n- backlog #2: open\n"
        entries, rows, answers = gather(text, rec, ASK, ask_text, no_owner)
        frag = fragment(ASK, entries, rows, answers)
        return ({e["num"]: e["st"]["state"] for e in entries},
                "Its line changed since this ask was written" in card_of(frag, 1),
                "Decided; reads <code>OPEN</code>." in card_of(frag, 2),
                "The row is no longer in <code>docs/backlog.md</code>" in card_of(frag, 4),
                "This ask does not list it" in card_of(frag, 5) and "This ask does not list it" in card_of(frag, 9),
                [l for l in _decisions(frag) if l != "word map"])
    case("every row state is drawn, never refused: moved, decided off the record, gone, unlisted", _total,
         ({1: "moved", 2: "decided", 3: "waiting", 4: "gone", 5: "unlisted", 6: "waiting", 7: "waiting",
           9: "unlisted"}, True, True, True, True, ["backlog #3", "backlog #3 item", "backlog #7", "backlog #7 item",
                                                    "backlog #6"]))
    case("an ask the record does not hold is refused",
         lambda: str(_try(lambda: run(ask="docs/asks/2026-01-03-other.md"))),
         "`docs/asks/2026-01-03-other.md` is not a registered ask in the migration record")

    def _only_listed():
        older = {"1": pins["1"]}
        rec = {**record, "asks": {"docs/asks/2026-01-01-old.md": older, ASK: dict(pins)}}
        entries, _r, _a = gather(backlog, rec, "docs/asks/2026-01-01-old.md", "# q\n", no_owner)
        return [e["num"] for e in entries]
    case("an older ask shows only the rows it listed", _only_listed, [1])
    # R2-CX-H1: a later line wins on the card (before the apply); a card no longer says what it changed from.
    def _later():
        text = f"# q\n\n{BS.PROGRESS}\n- backlog #1: done\n- backlog #1: open\n"
        one = card_of(fragment(ASK, *run(ask_text=text)), 1)
        return (re.findall(r'data-decision="([^"]*)" data-decision-label="backlog #1"', one), "changed from" in one)
    case("a later answer line wins on the card", _later, (["open"], False))

    # R2-CX-M1: the Item card's Other is recorded and redrawn on the Item card, apart from the status.
    def _item_other():
        text = f"# q\n\n{BS.PROGRESS}\n- backlog #3: done\n- backlog #3: item other ask the filer\n"
        three = card_of(fragment(ASK, *run(ask_text=text)), 3)
        return (re.findall(r'data-decision="([^"]*)" data-decision-label="backlog #3', three),
                "Your own Item answer is recorded" in three)
    case("an Item Other is drawn on the Item card, and the status on its own", _item_other,
         (["done", "other: ask the filer"], True))

    # R2-CX-M3, plain B: a decided row's card reads the row's CURRENT line and says NOTHING else — a later answer
    # line, a hand edit and the deciding ask are not on it (one paragraph, no list, no cell, no control).
    def _applied_states():
        text1 = f"# q\n\n{BS.PROGRESS}\n- backlog #2: done\n"
        t2, rec2, _rep = BS.apply(backlog, json.loads(json.dumps(record)), ASK, text1)
        edited = t2.replace("| done ", "| open ", 1)
        out = []
        for t, ask_text in ((t2, text1 + "- backlog #2: parked\n"), (edited, text1), (t2, text1)):
            two = card_of(fragment(ASK, *gather(t, rec2, ASK, ask_text, no_owner)), 2)
            body = two.split("</h4>", 1)[1]
            out.append((re.findall(r"which is not written|parked|<ul|<div|<details|data-decision", body),
                        re.findall(r'<p class="today">Decided; reads <code>(\w+)</code>\.</p>', body),
                        body.count("<p")))
        return out
    case("a decided row's card shows \"decided; reads X\" from the row's current line and nothing else",
         _applied_states, [([], ["done"], 1), ([], ["open"], 1), ([], ["done"], 1)])

    # R2-CX-M2: a closed ask with rows not decided says so first, with the recovery command.
    def _closed():
        frag = fragment(ASK, *run(ask_text=answered_text))
        alarm = re.findall(r'<p class="alarm">(.*?)</p>', frag)
        return (len(alarm), "backlog #1, backlog #4, backlog #6, backlog #7" in alarm[0],
                "--ask --followup docs/asks/2026-01-02-backlog-status-facet.md" in alarm[0],
                re.findall(r'<p class="alarm">', fragment(ASK, *run(ask_text="# q\n"))))
    case("a closed ask with rows left is flagged at the top with its follow-up command", _closed, (1, True, True, []))

    # R2 LOOSENING-CHECK: a line that cannot be read is named on the page, never dropped in silence.
    def _unread():
        text = f"# q\n\n{BS.PROGRESS}\n```\n- backlog #1: open\n```\n- backlog #2: closed\n"
        frag = fragment(ASK, *run(ask_text=text))
        box = frag[frag.index("Lines not read"):].split("</div>")[0]
        return (box.count("<li>"), "inside a fence" in box, re.findall(
            r'data-decision="([^"]*)" data-decision-label="backlog #[12]"', frag))
    case("an unreadable or fenced answer line is listed on the page, not read", _unread, (2, True, ["", ""]))

    # R2-CX-M2: a row recovered by a later (follow-up) ask: decided there, or still asked there.
    def _superseded():
        B = "docs/asks/2026-01-05-backlog-status-facet-followup.md"
        rec = {**record, "pending": {k: v for k, v in pins.items() if k != "1"},
               "asks": {ASK: dict(pins), B: {"1": pins["1"], "4": pins["4"]}}, "decided": {"1": B}}
        frag = fragment(ASK, *gather(backlog, rec, ASK, answered_text, no_owner))
        alarm = re.findall(r'<p class="alarm">(.*?)</p>', frag)
        return ("Decided; reads <code>" in card_of(frag, 1) and B not in card_of(frag, 1),
                f"Asked again in the later ask <code>{B}</code>" in card_of(frag, 4),
                "backlog #6, backlog #7" in alarm[0] and "backlog #4" not in alarm[0])
    case("a row a follow-up ask took over is drawn as decided or asked there, never as left", _superseded,
         (True, True, True))

    # Phase 6 property run, bounded: 200 seeded walks of 22 steps (seeds 0-199) violate no property (P1-P9 above).
    # The wide runs (seeds 1000-1599 / 22 steps, 2000-2599 / 30) call `property_classes` from outside the suite.
    case("a bounded seeded property run over the answer protocol finds no violated class",
         lambda: sorted(property_classes(0, 200, 22)), [])
    case("a short seeded property run at another seed range and walk length finds no violated class",
         lambda: sorted(property_classes(5000, 20, 30)), [])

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
         lambda: (len(re.findall(r"DECISION \d+ of 9\b", page)), len(_decisions(page))), (9, 9))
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
