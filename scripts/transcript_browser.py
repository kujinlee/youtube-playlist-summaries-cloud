#!/usr/bin/env python3
"""Render the last N days of this project's Claude Code transcripts as ONE collapsible, searchable HTML page.

The explainer server serves it at `GET /transcripts`, with a bar that names when it was built and a [Refresh]
button (`POST /transcripts/refresh`, JSON `{"days": N}`, 1..30). This module owns the page, the build and the
two responses; `scripts/explainer-serve.py` only routes to them.

One section per message from the owner (typed, sent mid-turn, or a scheduled prompt), folded; inside it the
assistant's visible replies, with step banners as sub-headings, and each tool call as a one-line fold. A search
box filters sections and highlights matches. It reads `~/.claude/projects/<slug>/*.jsonl` only, where `<slug>`
is the MAIN checkout's path with every non-alphanumeric character turned into `-` (Claude Code's own rule);
`TRANSCRIPTS_PROJECTS_DIR` overrides it.

⛔ PRIVATE OUTPUT, AND THE REPOSITORY IS PUBLIC
-----------------------------------------------
The page quotes transcript text. It is written ONLY to `<repo>/.cache/transcripts/transcripts.html`, and the
build writes `.cache/transcripts/.gitignore` (`*`) before the page, so the directory ignores itself whatever the
root `.gitignore` says. Before any write it asks `git check-ignore` and REFUSES a path git would track (an
`--out` pointed at `docs/`, say). It is never registered with a page runner or a composer.

FAIL LOUD
---------
A missing transcript directory is CANNOT RUN, never an empty page. A failed refresh answers 500 and the bar of
the page still served says, in red, that the refresh FAILED and that the page below is from an earlier build.

usage:
    python3 scripts/transcript_browser.py [--days 3] [--out PATH] [--projects DIR]
    python3 scripts/transcript_browser.py --self-test  # 22 cases
"""
from __future__ import annotations

import argparse
import datetime as dt
import html
import json
import os
import pathlib
import re
import subprocess
import sys
import threading

SCRIPTS = pathlib.Path(__file__).resolve().parent
REPO = SCRIPTS.parent
MARKED = SCRIPTS / "vendor" / "marked.min.js"
OUT_REL = ".cache/transcripts/transcripts.html"
PROJECTS_ENV = "TRANSCRIPTS_PROJECTS_DIR"
DEFAULT_DAYS = 3
MAX_DAYS = 30
BUILD_WAIT = 240          # seconds a first GET waits for a build already running
GIT_TIMEOUT = 30
CAP = 1500
# Overrides for the self-tests (and nothing else): None means the default path.
CONFIG: dict[str, pathlib.Path | None] = {"out": None, "projects": None}
LOCK = threading.Lock()   # ONE build at a time
STATE: dict[str, object] = {"error": None}   # (when, message) of the last FAILED build, cleared by a good one


class CannotRun(Exception):
    """The page cannot be built: no transcript directory, no marked.js, or an output path git would track."""


def now() -> dt.datetime:
    return dt.datetime.now().astimezone()


# ── where it reads and writes ────────────────────────────────────────────────────────────────────

def _git_out(cwd: pathlib.Path, *args: str) -> tuple[int, str]:
    try:
        p = subprocess.run(["git", *args], cwd=cwd, stdin=subprocess.DEVNULL, capture_output=True, text=True,
                           timeout=GIT_TIMEOUT)
    except (OSError, subprocess.TimeoutExpired) as exc:
        return 128, str(exc)
    return p.returncode, (p.stdout or p.stderr).strip()


def projects_dir(repo: pathlib.Path = REPO) -> pathlib.Path:
    """`TRANSCRIPTS_PROJECTS_DIR`, else `~/.claude/projects/<slug of the MAIN checkout>` — a worktree's transcripts
    are the main checkout's session, so the slug is taken from `--git-common-dir`'s parent, never from `repo`."""
    env = os.environ.get(PROJECTS_ENV, "").strip()
    if env:
        return pathlib.Path(env).expanduser()
    rc, common = _git_out(repo, "rev-parse", "--path-format=absolute", "--git-common-dir")
    if rc != 0 or not os.path.isabs(common):
        raise CannotRun(f"git cannot name the main checkout of {repo} (exit {rc}: {common[:200]}); "
                        f"set {PROJECTS_ENV} to the transcript directory")
    main = pathlib.Path(common).resolve().parent
    return pathlib.Path.home() / ".claude" / "projects" / re.sub(r"[^A-Za-z0-9]", "-", str(main))


def default_out(repo: pathlib.Path = REPO) -> pathlib.Path:
    return repo / OUT_REL


def ensure_ignored(out: pathlib.Path) -> None:
    """Make `out`'s directory ignore itself, then REFUSE unless git agrees the path is ignored (or it is in no
    repository at all). Called before every write: the page quotes private transcripts and the repo is public."""
    out.parent.mkdir(parents=True, exist_ok=True)
    # The marker goes ONLY into this module's own directory (`.cache/transcripts`). Written anywhere else it would
    # make ANY directory ignore itself — `docs/` included — and the refusal below could never fire.
    if out.parent.parts[-2:] == pathlib.PurePath(OUT_REL).parent.parts:
        marker = out.parent / ".gitignore"
        if not marker.is_file() or marker.read_text(encoding="utf-8") != "*\n":
            marker.write_text("*\n", encoding="utf-8")
    rc, said = _git_out(out.parent, "check-ignore", "-q", out.name)
    if rc == 0:
        return
    inside, _ = _git_out(out.parent, "rev-parse", "--is-inside-work-tree")
    if rc == 1 or inside == 0:
        raise CannotRun(f"{out} is NOT git-ignored — the page quotes private transcripts and would be "
                        f"committable there; nothing was written")


def _out() -> pathlib.Path:
    return CONFIG["out"] or default_out()


def _projects() -> pathlib.Path:
    return CONFIG["projects"] or projects_dir()


def parse_days(raw: object) -> int:
    """An int 1..MAX_DAYS (or its decimal string). A bool, a float or anything else is a ValueError."""
    if isinstance(raw, bool) or not isinstance(raw, (int, str)):
        raise ValueError(f"days must be an integer 1..{MAX_DAYS}; got {raw!r}")
    if isinstance(raw, str):
        if not re.fullmatch(r"\d{1,3}", raw.strip()):
            raise ValueError(f"days must be an integer 1..{MAX_DAYS}; got {raw!r}")
        raw = int(raw.strip())
    if not 1 <= raw <= MAX_DAYS:
        raise ValueError(f"days must be an integer 1..{MAX_DAYS}; got {raw!r}")
    return raw


# ── reading the transcripts ──────────────────────────────────────────────────────────────────────

def ts(d: dict, tz) -> dt.datetime | None:
    t = d.get("timestamp")
    if not t:
        return None
    try:
        return dt.datetime.fromisoformat(t.replace("Z", "+00:00")).astimezone(tz)
    except ValueError:
        return None


def clip(s, n=CAP):
    s = s if isinstance(s, str) else json.dumps(s, indent=1, ensure_ascii=False)
    return s if len(s) <= n else s[:n] + f"\n… ({len(s) - n:,} more characters)"


def md(text):
    """Markdown source, escaped; the page renders it with marked when its section opens (raw text stays searchable)."""
    return f'<div class="mdsrc">{html.escape(text)}</div>'


def kv(inp):
    rows = []
    for k, v in inp.items():
        v = v if isinstance(v, str) else json.dumps(v, ensure_ascii=False)
        rows.append(f'<div><span class="k">{html.escape(str(k))}</span> {html.escape(clip(v, 600))}</div>')
    return "".join(rows)


def tool_view(name, inp):
    g = inp.get
    if name == "Bash":
        return f'<pre class="cmd">$ {html.escape(clip(g("command", "")))}</pre>'
    if name == "Read":
        extra = f' (lines {g("offset")}+{g("limit") or ""})' if g("offset") else ""
        return f'<div class="k">{html.escape(str(g("file_path", "")))}{html.escape(extra)}</div>'
    if name == "Edit":
        return (f'<div class="k">{html.escape(str(g("file_path", "")))}</div>'
                f'<pre class="del">{html.escape(clip(g("old_string", ""), 800))}</pre>'
                f'<pre class="add">{html.escape(clip(g("new_string", ""), 800))}</pre>')
    if name == "Write":
        return (f'<div class="k">{html.escape(str(g("file_path", "")))}</div>'
                f'<pre>{html.escape(clip(g("content", ""), 1200))}</pre>')
    if name in ("Agent", "Task"):
        return (f'<div class="k">{html.escape(str(g("description", "")))} · {html.escape(str(g("model", "")))}</div>'
                + md(clip(g("prompt", ""), 2500)))
    if name == "SendMessage":
        return f'<div class="k">to {html.escape(str(g("to", "")))}</div>' + md(clip(str(g("message", "")), 2500))
    return kv(inp)


def load(projects: pathlib.Path, days: int, at: dt.datetime) -> list[dict]:
    """Every main-thread record of the last `days` days, oldest first. A missing directory is CANNOT RUN."""
    if not projects.is_dir():
        raise CannotRun(f"no transcript directory at {projects} — set {PROJECTS_ENV} to the right one")
    tz = at.tzinfo
    since = at - dt.timedelta(days=days)
    recs = []
    for f in sorted(projects.glob("*.jsonl")):
        if dt.datetime.fromtimestamp(f.stat().st_mtime, tz) < since:
            continue
        sess = f.name[:8]
        with f.open(encoding="utf-8", errors="replace") as fh:
            for line in fh:
                # a cheap prefilter: most lines are tool results and progress records, and parsing them is the cost
                if '"user"' not in line and '"assistant"' not in line and '"queued_command"' not in line:
                    continue
                try:
                    d = json.loads(line)
                except ValueError:
                    continue
                if not isinstance(d, dict) or d.get("type") not in ("user", "assistant", "attachment"):
                    continue
                t = ts(d, tz)
                if t is None or t < since or d.get("isSidechain"):
                    continue
                d["_t"], d["_s"] = t, sess
                recs.append(d)
    recs.sort(key=lambda d: d["_t"])
    return recs


def sections(recs: list[dict]) -> list[dict]:
    secs, cur, results = [], None, {}
    for d in recs:
        c = (d.get("message") or {}).get("content")
        if d.get("type") == "user" and isinstance(c, list):
            for b in c:
                if isinstance(b, dict) and b.get("type") == "tool_result":
                    r = b.get("content")
                    if isinstance(r, list):
                        r = "\n".join(x.get("text", "") for x in r if isinstance(x, dict))
                    results[b.get("tool_use_id")] = r or ""
    for d in recs:
        c = (d.get("message") or {}).get("content")
        kind = text = None
        if d.get("type") == "attachment" and (d.get("attachment") or {}).get("type") == "queued_command":
            kind, text = "mid-turn", str(d["attachment"].get("prompt", ""))
        elif d.get("type") == "user" and isinstance(c, str):
            if d.get("isCompactSummary"):
                kind, text = "compaction", "Context compacted — summary written here"
            elif d.get("isMeta"):
                if len(c) > 600 or c.startswith(("<", "Base directory", "#")):
                    continue  # skill bodies and system text, not prompts
                kind, text = "scheduled", c
            elif c.startswith("<local-command") or c.startswith("<command-"):
                continue
            elif c.startswith(("<task-notification", "Another Claude session")):
                kind, text = "event", re.sub(r"<[^>]+>", " ", c)
            else:
                kind, text = "owner", c
        if kind:
            cur = {"t": d["_t"], "kind": kind, "text": text, "sess": d["_s"], "items": []}
            secs.append(cur)
            continue
        if cur is None or d.get("type") != "assistant" or not isinstance(c, list):
            continue
        for b in c:
            if not isinstance(b, dict):
                continue
            if b.get("type") == "text" and str(b.get("text", "")).strip():
                cur["items"].append(("text", d["_t"], b["text"]))
            elif b.get("type") == "tool_use":
                inp = b.get("input") if isinstance(b.get("input"), dict) else {}
                label = inp.get("description") or inp.get("file_path") or str(inp.get("prompt", ""))[:80] or ""
                cur["items"].append(("tool", d["_t"], (str(b.get("name", "?")), label, inp,
                                                        results.get(b.get("id"), ""))))
    return secs


ICON = {"event": "⚙", "owner": "💬", "mid-turn": "💬↪", "scheduled": "⏰", "compaction": "📦"}


def render(secs: list[dict], days: int, built: dt.datetime, marked: str) -> str:
    by_day: dict[str, list[dict]] = {}
    for s in secs:
        by_day.setdefault(s["t"].strftime("%a %m-%d"), []).append(s)
    body = []
    for day in sorted(by_day, key=lambda k: by_day[k][0]["t"], reverse=True):
        ss = by_day[day]
        owner = sum(1 for s in ss if s["kind"] in ("owner", "mid-turn"))
        body.append(f'<h2 class="day">{day} <span class="muted">· {owner} from you · {len(ss)} sections</span></h2>')
        for s in reversed(ss):
            n_text = sum(1 for i in s["items"] if i[0] == "text")
            n_tool = len(s["items"]) - n_text
            title = html.escape(s["text"].strip().replace("\n", " ")[:160])
            banners = [re.sub(r"^#+ ", "", ln) for i in s["items"] if i[0] == "text"
                       for ln in i[2].split("\n") if re.match(r"^#{2,3} .*▶", ln)]
            inner = []
            if len(s["text"]) > 160:
                inner.append(f'<div class="prompt">{md(s["text"])}</div>')
            for kind, t, v in s["items"]:
                hm = t.strftime("%H:%M")
                if kind == "text":
                    inner.append(f'<div class="reply"><span class="tm">{hm}</span>{md(v)}</div>')
                else:
                    name, label, inp, res = v
                    inner.append(
                        f'<details class="tool"><summary><span class="tm">{hm}</span>🔧 <b>{html.escape(name)}</b>'
                        f' — {html.escape(str(label))}</summary>'
                        f'{tool_view(name, inp)}<div class="muted">result</div><pre>{html.escape(clip(res))}</pre>'
                        f'</details>')
            bl = "".join(f"<li>{html.escape(b)}</li>" for b in banners)
            body.append(
                f'<details class="sec {s["kind"]}"><summary><span class="tm">{s["t"].strftime("%H:%M")}</span> '
                f'{ICON[s["kind"]]} <span class="title">{title}</span> '
                f'<span class="muted">· {n_text} replies · {n_tool} tools</span></summary>'
                + (f'<ul class="steps">{bl}</ul>' if bl else "") + "\n".join(inner) + "</details>")
    meta = (f'<meta name="transcripts-built" content="{built.isoformat(timespec="seconds")}">'
            f'<meta name="transcripts-days" content="{days}">')
    lib = marked.replace("</script", "<\\/script")
    return (PAGE.replace("@@HEADMETA@@", meta, 1)
            .replace("@@META@@", f"last {days} day(s) · built {built.strftime('%m-%d %H:%M')} · {len(secs)} sections", 1)
            .replace("@@BODY@@", "\n".join(body), 1)
            .replace("__MARKED__", lib, 1))


# ── the build, and the two responses the explainer server routes to ─────────────────────────────

def build(days: int, out: pathlib.Path | None = None, projects: pathlib.Path | None = None) -> dict:
    """Render and write the page atomically. The CALLER holds `LOCK` when it serves a route. Raises CannotRun."""
    out = out or _out()
    projects = projects or _projects()
    if not MARKED.is_file():
        raise CannotRun(f"the vendored marked.js is missing at {MARKED}")
    marked = MARKED.read_text(encoding="utf-8")
    at = now()
    secs = sections(load(projects, days, at))
    page = render(secs, days, at, marked)
    ensure_ignored(out)
    tmp = out.with_name(f".{out.name}.{os.getpid()}.tmp")
    tmp.write_text(page, encoding="utf-8")
    os.replace(tmp, out)
    return {"out": str(out), "sections": len(secs), "built": at.strftime("%m-%d %H:%M"), "days": days}


def _failed(exc: BaseException) -> str:
    msg = f"{type(exc).__name__}: {exc}" if not isinstance(exc, CannotRun) else f"CANNOT RUN — {exc}"
    STATE["error"] = (now().strftime("%m-%d %H:%M"), msg)
    return msg


BAR = """<div id="tb-bar" style="position:fixed;top:8px;right:12px;z-index:9999;display:flex;gap:6px;align-items:center;
flex-wrap:wrap;max-width:calc(100vw - 32px);background:#fffbe6;border:1px solid #d9c36a;border-radius:8px;padding:6px 10px;
font:13px system-ui;color:#333;box-shadow:0 2px 6px #0002">
<a href="/" style="color:#333">explainers</a> ·
<span>built <b>%(built)s</b> · last</span>
<input id="tb-days" type="number" min="1" max="%(max)d" value="%(days)d" style="width:3.5em"> days
<button id="tb-refresh" style="font-weight:600;cursor:pointer">Refresh</button>
<span id="tb-msg" style="color:#a33;font-weight:600">%(err)s</span></div>
<script>
document.getElementById('tb-refresh').onclick=async()=>{
  const b=document.getElementById('tb-refresh'),m=document.getElementById('tb-msg');
  b.disabled=true;b.textContent='Refreshing…';m.textContent='';
  try{const r=await fetch('/transcripts/refresh',{method:'POST',headers:{'Content-Type':'application/json'},
      body:JSON.stringify({days:Number(document.getElementById('tb-days').value)})});
    if(!r.ok){m.textContent='REFRESH FAILED: '+(await r.text());b.disabled=false;b.textContent='Refresh';return}
    location.reload();
  }catch(e){m.textContent='REFRESH FAILED: '+e;b.disabled=false;b.textContent='Refresh'}
};
</script>"""


def _error_page(msg: str) -> bytes:
    return ("<!doctype html><meta charset=utf-8><title>Transcripts</title>"
            "<body style=\"font:15px system-ui;margin:2rem;background:#fbfaf7;color:#1d1d1b\">"
            "<h1>Transcripts — no page</h1><p style=\"color:#a33;font-weight:600\">"
            + html.escape(msg) + "</p><p><a href=\"/\">explainers</a></p></body>").encode()


def page_response() -> tuple[int, bytes]:
    """GET /transcripts: the page with its bar, building it first when there is none. 500 with the reason when
    no page can be served; a page from before a FAILED refresh is served with that failure in red."""
    out = _out()
    if not out.is_file():
        if not LOCK.acquire(timeout=BUILD_WAIT):
            return 503, _error_page(f"a build has run for over {BUILD_WAIT} s — try again")
        try:
            if not out.is_file():
                build(DEFAULT_DAYS)
                STATE["error"] = None
        except Exception as exc:  # noqa: BLE001 — every failure is SAID on the page, never a blank one
            return 500, _error_page(_failed(exc))
        finally:
            LOCK.release()
    try:
        page = out.read_text(encoding="utf-8")
    except OSError as exc:
        return 500, _error_page(_failed(exc))
    m = re.search(r'name="transcripts-built" content="([^"]+)"', page)
    d = re.search(r'name="transcripts-days" content="(\d+)"', page)
    built = dt.datetime.fromisoformat(m.group(1)).strftime("%m-%d %H:%M") if m else "UNKNOWN"
    err = ""
    if STATE.get("error"):
        when, msg = STATE["error"]  # type: ignore[misc]
        err = f"REFRESH FAILED at {when}: {msg} — the page below is from {built}, NOT fresh"
    bar = BAR % {"built": html.escape(built), "days": int(d.group(1)) if d else DEFAULT_DAYS,
                 "max": MAX_DAYS, "err": html.escape(err)}
    page, n = re.subn(r"</body>", lambda _m: bar + "</body>", page, count=1)
    return 200, (page if n else page + bar).encode()


def refresh_response(payload: dict) -> tuple[int, bytes]:
    """POST /transcripts/refresh `{"days": N}`: rebuild under the lock. 400 bad days, 409 busy, 500 failed."""
    try:
        days = parse_days(payload.get("days"))
    except ValueError as exc:
        return 400, json.dumps({"ok": False, "error": str(exc)}).encode()
    if not LOCK.acquire(blocking=False):
        return 409, json.dumps({"ok": False, "error": "a build is already running — one at a time"}).encode()
    try:
        info = build(days)
        STATE["error"] = None
    except Exception as exc:  # noqa: BLE001 — said in the response AND on the page, never swallowed
        return 500, json.dumps({"ok": False, "error": _failed(exc)}).encode()
    finally:
        LOCK.release()
    return 200, json.dumps({"ok": True, **info}).encode()


PAGE = """<!doctype html><html><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
@@HEADMETA@@<title>Transcript Browser</title><script>__MARKED__</script><style>
:root{--bg:#fbfaf7;--fg:#1d1d1b;--mut:#77756e;--card:#fff;--line:#e4e1d8;--acc:#b4532a;--mark:#ffe27a;--code:#f1eee6}
@media (prefers-color-scheme:dark){:root:not([data-theme=light]){--bg:#171716;--fg:#e8e6df;--mut:#9a978e;--card:#21211f;--line:#34332f;--acc:#e0875c;--mark:#6b5a12;--code:#2b2a27}}
body{background:var(--bg);color:var(--fg);font:15px/1.5 -apple-system,system-ui,sans-serif;margin:0;padding:0 16px 80px}
header{position:sticky;top:0;background:var(--bg);padding:12px 0 8px;border-bottom:1px solid var(--line);z-index:2}
h1{font-size:20px;margin:0 0 6px} .muted{color:var(--mut);font-weight:normal;font-size:13px}
input{width:100%;max-width:640px;font-size:15px;padding:7px 10px;border:1px solid var(--line);border-radius:6px;background:var(--card);color:var(--fg);box-sizing:border-box}
.bar{display:flex;gap:8px;flex-wrap:wrap;align-items:center;margin-top:6px} button{font-size:13px;padding:4px 10px;border:1px solid var(--line);background:var(--card);color:var(--fg);border-radius:5px;cursor:pointer}
label{font-size:13px;color:var(--mut)}
h2.day{font-size:16px;margin:22px 0 8px;color:var(--acc)}
details.sec{background:var(--card);border:1px solid var(--line);border-radius:8px;margin:6px 0;max-width:980px}
details.sec>summary{padding:8px 12px;cursor:pointer;list-style-position:outside}
details.sec.scheduled,details.sec.compaction,details.sec.event{opacity:.72}
details.sec[open]>summary{border-bottom:1px solid var(--line)} .title{font-weight:600}
.tm{display:inline-block;min-width:44px;color:var(--mut);font-variant-numeric:tabular-nums;font-size:13px}
.reply,.prompt{padding:8px 14px;border-bottom:1px dashed var(--line)} .prompt{background:var(--code)}
.l{white-space:pre-wrap;overflow-wrap:anywhere} .h{font-weight:700;margin-top:6px} .banner{color:var(--acc)}
code{background:var(--code);padding:0 3px;border-radius:3px;font-size:13px}
details.tool{padding:2px 14px;font-size:13px} details.tool summary{cursor:pointer;color:var(--mut)}
pre{white-space:pre-wrap;overflow-wrap:anywhere;background:var(--code);padding:6px;border-radius:5px;font-size:12px;max-height:340px;overflow:auto}
ul.steps{margin:6px 0;padding:4px 14px 4px 34px;font-size:13px;color:var(--acc)}
mark{background:var(--mark);color:inherit}
.mdsrc{white-space:pre-wrap;overflow-wrap:anywhere} .md{overflow-wrap:anywhere} .md table{border-collapse:collapse;margin:6px 0;font-size:14px;display:block;overflow-x:auto}
.md th,.md td{border:1px solid var(--line);padding:3px 8px;text-align:left;vertical-align:top} .md th{background:var(--code)}
.md h1,.md h2,.md h3{font-size:16px;margin:10px 0 4px} .md h2{color:var(--acc)} .md p{margin:6px 0} .md ul,.md ol{margin:4px 0;padding-left:22px}
.md blockquote{margin:6px 0;padding:2px 10px;border-left:3px solid var(--line);color:var(--mut)} .md pre{max-height:none}
.k{font-family:ui-monospace,monospace;font-size:12px;color:var(--mut);overflow-wrap:anywhere} pre.cmd{background:var(--code)}
pre.del{border-left:3px solid #c0392b} pre.add{border-left:3px solid #2e8b57}
</style></head><body>
<header><h1>Transcript Browser <span class="muted">@@META@@</span></h1>
<input id="q" placeholder="Search (all words must appear) — e.g. tally features" autofocus>
<div class="bar"><span id="cnt" class="muted"></span>
<label><input type="checkbox" id="mine" style="width:auto"> only sections that start with your message</label>
<button onclick="setAll(true)">Expand all</button><button onclick="setAll(false)">Collapse all</button></div></header>
<main>@@BODY@@</main>
<script>
function render(root){if(!window.marked)return;root.querySelectorAll('.mdsrc').forEach(el=>{const d=document.createElement('div');d.className='md';
 d.innerHTML=marked.parse(el.textContent,{gfm:true,breaks:true});el.replaceWith(d)})}
document.addEventListener('toggle',e=>{if(e.target.open)render(e.target)},true);
const secs=[...document.querySelectorAll('details.sec')];
function setAll(o){secs.forEach(s=>{if(s.style.display!=='none')s.open=o})}
function unmark(){document.querySelectorAll('mark').forEach(m=>m.replaceWith(m.textContent));document.normalize()}
function markIn(el,words){const w=document.createTreeWalker(el,NodeFilter.SHOW_TEXT);const ns=[];while(w.nextNode())ns.push(w.currentNode);
 const re=new RegExp('('+words.map(x=>x.replace(/[.*+?^${}()|[\\]\\\\]/g,'\\\\$&')).join('|')+')','gi');
 ns.forEach(n=>{if(!re.test(n.data))return;re.lastIndex=0;const f=document.createElement('span');f.innerHTML=n.data.replace(/[&<>]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;'}[c])).replace(re,'<mark>$1</mark>');n.replaceWith(...f.childNodes)})}
function run(){unmark();const q=document.getElementById('q').value.trim().toLowerCase();const words=q?q.split(/\\s+/):[];
 const mine=document.getElementById('mine').checked;let n=0;
 secs.forEach(s=>{const ok=(!mine||s.classList.contains('owner')||s.classList.contains('mid-turn'))&&words.every(w=>s.textContent.toLowerCase().includes(w));
  s.style.display=ok?'':'none';if(ok)n++;s.open=!!(ok&&words.length);if(ok&&words.length){render(s);markIn(s,words);s.querySelectorAll('details.tool').forEach(t=>{if(t.querySelector('mark'))t.open=true})}});
 document.querySelectorAll('h2.day').forEach(h=>{let e=h.nextElementSibling,any=false;while(e&&e.tagName==='DETAILS'){if(e.style.display!=='none')any=true;e=e.nextElementSibling}h.style.display=any?'':'none'});
 document.getElementById('cnt').textContent=words.length||mine?n+' of '+secs.length+' sections match':secs.length+' sections';}
let tm;document.getElementById('q').addEventListener('input',()=>{clearTimeout(tm);tm=setTimeout(run,250)});
document.getElementById('mine').addEventListener('change',run);run();
</script></body></html>"""


# ── --self-test ──────────────────────────────────────────────────────────────────────────────────
# ⛔ SYNTHETIC FIXTURES ONLY. No real transcript text, and none of the owner's words, ever appear here.

def _jsonl(path: pathlib.Path, records: list[dict], mtime: dt.datetime | None = None) -> None:
    path.write_text("".join(json.dumps(r) + "\n" for r in records), encoding="utf-8")
    if mtime is not None:
        os.utime(path, (mtime.timestamp(), mtime.timestamp()))


def _iso(t: dt.datetime) -> str:
    return t.astimezone(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.000Z")


def _world(td: pathlib.Path, t0: dt.datetime) -> pathlib.Path:
    """A projects directory: one session an hour old, one five days old (its file mtime too)."""
    proj = td / "projects"
    proj.mkdir()
    m = dt.timedelta(minutes=1)
    _jsonl(proj / "aaaaaaaa-0001.jsonl", [
        {"type": "user", "timestamp": _iso(t0 - 60 * m), "message": {"content": "fixture question about widgets"}},
        {"type": "assistant", "timestamp": _iso(t0 - 59 * m), "message": {"content": [
            {"type": "text", "text": "## ▶ STEP 1 of 1 — fixture banner\nfixture reply about widgets"},
            {"type": "tool_use", "id": "tu-1", "name": "Bash",
             "input": {"command": "echo fixture-cmd", "description": "fixture command"}}]}},
        {"type": "user", "timestamp": _iso(t0 - 58 * m), "message": {"content": [
            {"type": "tool_result", "tool_use_id": "tu-1", "content": "fixture-output-line"}]}},
        {"type": "user", "timestamp": _iso(t0 - 30 * m),
         "message": {"content": "<script>alert('fixture')</script> hostile fixture"}},
        # an OLD record in a FRESH file: only the per-record cut can leave it out (the file's mtime passes)
        {"type": "user", "timestamp": _iso(t0 - dt.timedelta(days=4)), "message": {"content": "stale fixture doohickey"}},
    ])
    _jsonl(proj / "bbbbbbbb-0002.jsonl", [
        {"type": "user", "timestamp": _iso(t0 - dt.timedelta(days=5)), "message": {"content": "ancient fixture gizmo"}},
    ], mtime=t0 - dt.timedelta(days=5))
    return proj


def _git(cwd: pathlib.Path, *args: str) -> subprocess.CompletedProcess:
    return subprocess.run(["git", *args], cwd=cwd, stdin=subprocess.DEVNULL, capture_output=True, text=True,
                          timeout=GIT_TIMEOUT)


def _self_test() -> int:
    """The suite, inside `fixture_git.isolated()`: every `--self-test` runs isolated (backlog #382)."""
    import fixture_git
    with fixture_git.isolated():
        return _self_test_body()


def _self_test_body() -> int:
    import tempfile
    cases: list[tuple[str, bool]] = []

    def case(name: str, got: object, want: object) -> None:
        cases.append((name, got == want))
        print(f"  ✓ {name}" if got == want else f"  [FAIL] {name}: got {got!r} want {want!r}")

    def attempt(fn):
        try:
            return fn()
        except Exception as exc:  # noqa: BLE001 — a raising case is a red case, reported with its exception
            return f"raised {type(exc).__name__}: {exc}"

    t0 = now()
    saved = (dict(CONFIG), dict(STATE), globals()["now"], globals()["MARKED"])
    with tempfile.TemporaryDirectory() as tmp:
        td = pathlib.Path(tmp)
        proj = _world(td, t0)
        try:
            # ── the render of a fixture ──
            out = td / "repo" / OUT_REL
            (td / "repo").mkdir()
            info = attempt(lambda: build(3, out=out, projects=proj))
            page = out.read_text(encoding="utf-8") if out.is_file() else ""
            case("render: an owner section, its reply and its tool fold, and a search box",
                 ('<details class="sec owner"' in page, "fixture question about widgets" in page,
                  "fixture reply about widgets" in page, "fixture command" in page, 'id="q"' in page,
                  "fixture-output-line" in page),
                 (True, True, True, True, True, True))
            case("render: the step banner is listed as a sub-heading of its section",
                 "<li>▶ STEP 1 of 1 — fixture banner</li>" in page, True)
            case("render: the owner's text is ESCAPED — a <script> in a transcript never runs in the page",
                 ("<script>alert('fixture')</script>" in page, "&lt;script&gt;alert(" in page), (False, True))
            case("render: marked.js is inlined, so the page works offline",
                 bool(MARKED.is_file()) and MARKED.read_text(encoding="utf-8")[:200] in page, True)
            case("render: the page records the days and the time it was built",
                 (f'<meta name="transcripts-days" content="3">' in page,
                  bool(re.search(r'<meta name="transcripts-built" content="\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d', page)),
                  isinstance(info, dict) and info.get("sections")), (True, True, 2))

            # a SECOND projects directory: the page is built from the directory it is given, never a constant one
            proj2 = td / "projects2"
            proj2.mkdir()
            _jsonl(proj2 / "dddddddd-0004.jsonl", [
                {"type": "user", "timestamp": _iso(t0 - dt.timedelta(minutes=9)),
                 "message": {"content": "other-directory fixture gadget"}}])
            out2 = td / "repo2" / OUT_REL
            build(3, out=out2, projects=proj2)
            other = out2.read_text(encoding="utf-8") if out2.is_file() else ""
            case("render: a second projects directory renders ITS sessions, not the first one's",
                 ("other-directory fixture gadget" in other, "fixture question about widgets" in other), (True, False))

            # ── the days filter ──
            build(2, out=out, projects=proj)
            two = out.read_text(encoding="utf-8")
            build(7, out=out, projects=proj)
            seven = out.read_text(encoding="utf-8")
            case("days: 2 days leaves out a five-day-old session and a four-day-old record in a fresh file; 7 takes both",
                 ("ancient fixture gizmo" in two, "stale fixture doohickey" in two,
                  "fixture question about widgets" in two,
                  "ancient fixture gizmo" in seven, "stale fixture doohickey" in seven), (False, False, True, True, True))

            # ── the routes' halves: refresh rebuilds, bad days, a failure, the lock ──
            CONFIG.update(out=out, projects=proj)
            STATE["error"] = None
            t1, t2 = t0, t0 + dt.timedelta(minutes=7)
            globals()["now"] = lambda: t1
            code1, _ = refresh_response({"days": 3})
            built1 = re.search(r'name="transcripts-built" content="([^"]+)"', out.read_text(encoding="utf-8"))
            globals()["now"] = lambda: t2
            _jsonl(proj / "cccccccc-0003.jsonl", [
                {"type": "user", "timestamp": _iso(t0 - dt.timedelta(minutes=5)),
                 "message": {"content": "late fixture sprocket"}}])
            code2, body2 = refresh_response({"days": 3})
            page2 = out.read_text(encoding="utf-8")
            built2 = re.search(r'name="transcripts-built" content="([^"]+)"', page2)
            case("refresh: rebuilds — the built time moves and a new session appears",
                 (code1, code2, built1 and built1.group(1) != (built2 and built2.group(1)),
                  "late fixture sprocket" in page2, json.loads(body2).get("ok")),
                 (200, 200, True, True, True))
            gp_code, gp = page_response()
            case("GET: the bar names when the page was built, and carries the days and a Refresh button",
                 (gp_code, f"built <b>{t2.strftime('%m-%d %H:%M')}</b>" in gp.decode(),
                  'id="tb-refresh"' in gp.decode(), 'value="3"' in gp.decode()), (200, True, True, True))

            before = out.read_bytes()
            bad = [refresh_response(p)[0] for p in
                   ({"days": 0}, {"days": 31}, {"days": "abc"}, {}, {"days": True}, {"days": 2.5}, {"days": None})]
            case("refresh: days outside 1..30, or not an integer, is 400 and the page is untouched",
                 (bad, out.read_bytes() == before), ([400] * 7, True))
            case("parse_days: the bounds themselves are accepted",
                 (attempt(lambda: parse_days(1)), attempt(lambda: parse_days(30)), attempt(lambda: parse_days("4"))),
                 (1, 30, 4))

            LOCK.acquire()
            try:
                busy = attempt(lambda: refresh_response({"days": 3})[0])
            finally:
                if LOCK.locked():   # a refresh that ignored the busy lock RELEASED it; a red case, never a crash
                    LOCK.release()
            case("refresh: while a build runs, a second one is refused 409 — one build at a time", busy, 409)

            globals()["MARKED"] = td / "no-such-marked.js"
            fcode, fbody = refresh_response({"days": 3})
            gcode, gbody = page_response()
            case("failure: a failed build answers 500 and says why",
                 (fcode, "marked" in fbody.decode()), (500, True))
            case("failure: the page still served says the refresh FAILED and is from an earlier build",
                 (gcode, "REFRESH FAILED at " in gbody.decode(), "NOT fresh" in gbody.decode()), (200, True, True))
            globals()["MARKED"] = saved[3]
            refresh_response({"days": 3})
            case("failure: a good build clears the failure banner",
                 "REFRESH FAILED at " in page_response()[1].decode(), False)

            # ── a missing transcript directory is CANNOT RUN, never an empty page ──
            CONFIG.update(out=td / "fresh" / OUT_REL, projects=td / "no-such-projects")
            STATE["error"] = None
            mcode, mbody = page_response()
            case("missing transcript dir: GET is 500 CANNOT RUN naming the directory, and no page is written",
                 (mcode, "CANNOT RUN" in mbody.decode(), "no-such-projects" in mbody.decode(),
                  (td / "fresh" / OUT_REL).exists()), (500, True, True, False))
            case("missing transcript dir: a refresh is 500 CANNOT RUN too",
                 (lambda r: (r[0], "CANNOT RUN" in r[1].decode()))(refresh_response({"days": 3})), (500, True))

            # ── the output path is git-ignored, and a build leaves the tracked tree untouched ──
            g = td / "gitrepo"
            g.mkdir()
            _git(g, "init", "-q")
            (g / "tracked.txt").write_text("tracked\n")
            _git(g, "add", "tracked.txt")
            _git(g, "-c", "user.name=fixture", "-c", "user.email=fixture@example.invalid", "commit", "-qm", "init")
            status0 = _git(g, "status", "--porcelain").stdout
            gout = default_out(g)
            attempt(lambda: build(3, out=gout, projects=proj))
            ci = _git(g, "check-ignore", "-q", OUT_REL)
            case("git-ignored: the default output path is under .cache/transcripts and git check-ignore accepts it",
                 (str(gout).endswith(OUT_REL), gout.is_file(), ci.returncode), (True, True, 0))
            case("git-ignored: a build leaves `git status --porcelain` exactly as it was (no root .gitignore needed)",
                 (status0, _git(g, "status", "--porcelain").stdout), ("", ""))
            tracked = g / "docs" / "leak.html"
            case("git-ignored: an output path git would TRACK is refused, and nothing is written there",
                 (str(attempt(lambda: build(3, out=tracked, projects=proj))).startswith("raised CannotRun"),
                  tracked.exists(), (g / "docs" / ".gitignore").exists()), (True, False, False))

            # ── where the transcripts are read from ──
            os.environ[PROJECTS_ENV] = str(proj)
            env_dir = attempt(lambda: projects_dir(g))
            del os.environ[PROJECTS_ENV]
            slug_dir = attempt(lambda: projects_dir(g))
            want_slug = re.sub(r"[^A-Za-z0-9]", "-", str(g.resolve()))
            case("projects_dir: the env override wins; else ~/.claude/projects/<main checkout, non-alnum -> '-'>",
                 (env_dir, slug_dir), (proj, pathlib.Path.home() / ".claude" / "projects" / want_slug))
            # a SECOND checkout: both functions must follow the repo they are given, never a constant
            g2 = td / "other_repo.2"
            g2.mkdir()
            _git(g2, "init", "-q")
            want2 = re.sub(r"[^A-Za-z0-9]", "-", str(g2.resolve()))
            case("projects_dir / default_out: a second checkout gets its own slug and its own output path",
                 (attempt(lambda: projects_dir(g2)), default_out(g2), want2 != want_slug),
                 (pathlib.Path.home() / ".claude" / "projects" / want2, g2 / OUT_REL, True))
        finally:
            CONFIG.clear(); CONFIG.update(saved[0])
            STATE.clear(); STATE.update(saved[1])
            globals()["now"], globals()["MARKED"] = saved[2], saved[3]

    import fixture_git
    failed = sum(1 for _, ok in cases if not ok)
    not_run = fixture_git.report_not_run()
    print(f"\n{len(cases) - failed}/{len(cases)} self-test cases passed")
    return fixture_git.suite_rc(len(cases) - failed, len(cases), not_run)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--days", type=int, default=DEFAULT_DAYS)
    ap.add_argument("--out", type=pathlib.Path)
    ap.add_argument("--projects", type=pathlib.Path)
    ap.add_argument("--self-test", action="store_true")
    a = ap.parse_args(argv)
    if a.self_test:
        sys.path.insert(0, str(SCRIPTS))
        return _self_test()
    try:
        days = parse_days(a.days)
        with LOCK:
            info = build(days, out=a.out, projects=a.projects)
    except (CannotRun, ValueError) as exc:
        print(f"CANNOT RUN — {exc}", file=sys.stderr)
        return 2
    print(f"{info['out']}  {info['sections']} sections  built {info['built']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
