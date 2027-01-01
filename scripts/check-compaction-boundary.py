#!/usr/bin/env python3
"""Defer an AUTO compaction while work is in flight, up to a ceiling of 1.5 x W below the model's limit (backlog #440).

WHY THIS EXISTS. Auto-compaction fires when the context reaches the window W (`autoCompactWindow`), wherever the
work happens to be — in the middle of a plan, with an agent's report still owed, with a Monitor still watching CI.
The compaction study (2026-11-01) measured that a `PreCompact` hook printing `{"decision":"block"}` blocks an AUTO
compaction with no error and no retry storm: the harness simply asks again on the next call. So the hook can hold
the compaction until a boundary, as long as something bounds the wait.

THE DECISION, in this order (the first that applies wins):

    allow-manual       the trigger is not `auto` — a `/compact` is deliberate, and an always-blocking hook made
                       `/compact` unusable elsewhere
    allow-cannot-run   W, the context size or the transcript cannot be read, or a transcript record in the tail
                       does not parse (it may be the completion that would clear a signal). FAIL OPEN: a compaction
                       hook that blocks on its own error would wedge the session. The reason goes to the log.
    allow-ceiling      context >= the ceiling: min(1.5 x W, 90% of the model's context limit L). The hard bound: a
                       signal that never clears (a stale sentinel, a lost notification) delays compaction to here and
                       no further. L comes from the last row that names the model (`row_gives`; `native_limit`, backlog
                       #1118): 1M for Opus 4.7 and later, Sonnet 5 and later, Fable, Haiku 5.5, and any `claude-` id
                       ending `[1m]`. DOCUMENTED (Claude Code's model configuration page, read 2026-12-29), NOT
                       MEASURED per model. So a W of 200k on such a model holds up to 300k, the owner's decision of 2026-11-06
                       (backlog #537); taking L from W alone gave 180k and held nothing. ⚠ The first offer comes BEFORE
                       W: at W 200k the main sessions' 682 auto compactions ran at 160,429-187,920 tokens (12-29).
                       Any other id of that shape (`MODEL_RE`: older or undocumented) is 200k, so a model run at 1M
                       with no `[1m]` in its id is compacted early. An id of another shape (a cloud provider's
                       spelling, absent) keeps the older rule: the SMALLEST documented window that can
                       hold W, 200k else 1M; ⚠ at a W above 200k that is LATE if the model takes only 200k.
                       TWO kinds of row name the model (`row_gives`): a REPLY, and the harness's MODEL NOTICE (an
                       `attachment` row of type `model`, `identity.modelId`). A `/model` SWITCH is read from that notice, so
                       L is the NEW model's own. MEASURED 12-29: all 695 notices in the main thread name the model of the
                       next reply; the 1 switch on disk wrote one with the next prompt, 3.8 s before the call. ⚠ BOUND:
                       a switch with no notice before the offer is judged by the old model until the first reply; with
                       the old one 1M and the new one 200k that hold is LATE. NOT OBSERVED live.
                       A row whose model is `<synthetic>` is no call's reply and gives NOTHING: size and model stay. Of
                       the 99 on disk (12-29), 94 are the harness's own end of a quiet turn and 5 a failed call (rate
                       limit, sign-in, server); none says anything about the size or the model.
                       `CLAUDE_CODE_DISABLE_1M_CONTEXT` makes L 200k for every model. The hook
                       reads it from its OWN environment; that Claude Code passes it on to a hook is NOT MEASURED. Its
                       documented value is 1; anything but empty, 0, false, no or off counts as set (the early side).
                       A SUBAGENT's offer also keeps the older rule: its payload carries `agent_id` while
                       `transcript_path` is the PARENT's (measured 12-28, `compaction-state.py`), so the model, `ctx`
                       and signals read here are not its own. ⚠ BOUND: with a W whose older rule leaves headroom
                       (300k), a subagent's offer is still judged by its parent's size and signals, as before.
                       The margin also covers the tool results after the last usage, which `ctx` does not see.
                       When that ceiling is not above W (r3 Codex 1: a W of 180k or more under a 200k L, or of 900k or more
                       under a 1M L, has no room under 90% of L), the hook NEVER defers: every auto compaction is allowed and the log says
                       `ceiling_by: no-headroom`, so --summary's drop metric can exclude those rows. The ceiling is never
                       above 90% of L, whatever W is — flooring it at W (r2) put it at the hard limit.
    allow-idle         nothing has happened for >= 5 min — the newest assistant, user (tool results, prompts) or
                       attachment (notifications) record is that old. Idle compaction fires PreCompact with the same
                       trigger `auto` and the payload carries nothing else that tells it apart, so this is the only
                       test; idle is a boundary. ⚠ BOUND: correct only while the harness's idle compaction waits >= 5
                       min after the last activity. The documented delay is about an hour; the study's notice ("before
                       the prompt cache expired") would fire sooner on a 5-min cache TTL — NOT MEASURED (r1 Claude F5).
    block-<signals>    any mid-work signal, joined with `+` (e.g. `block-plan+agent`):
                         plan     `.claude/executing-plan` in the session's OWN checkout (the project dir only when
                                  no checkout holds the cwd), unless it is `paused:` or names a `session:` other than
                                  `CLAUDE_CODE_BRIDGE_SESSION_ID` — the fields `begin-plan.py` writes and the Stop
                                  guard honours. ⚠ That id is SHARED by a coordinator and its in-process teammates
                                  (measured: a teammate's env carries the coordinator's), so a teammate in the same
                                  checkout reads the coordinator's plan as its own; the ceiling bounds it.
                         agent    an Agent call has no completion, and is under 3 h old: a background agent with no
                                  `<task-notification>` carrying a `<status>` for its tool-use id or task id, a named
                                  teammate with no `idle_notification`/`shutdown_response` since it was spawned, a
                                  foreground agent with no tool_result yet; a `TaskStop` of its task id also ends it.
                                  Background means the result SAYS it launched — a completed foreground result also
                                  carries an `agentId:` footer (r1 Codex 1), and a report may QUOTE the phrase, so the result must BEGIN with it
                                  (r2 Claude R2-1). The 3 h lease: a lost notification held
                                  the signal for the whole tail (r1: 6 of 253 agents never closed; the longest live
                                  one was ~1.2 h)
                         monitor  a Monitor whose task has no `<status>` notification, no `TaskStop`, and whose own
                                  expiry (the "expires in Nm" its result states, else `timeout_ms`) has not passed.
                                  EXCEPT the explainer QUESTION WATCHER (`question_watcher`, backlog #537), judged by
                                  EXACT TEMPLATES: the whole command is `tail -n N -F <path>` plus one of the 5 shapes
                                  the transcripts hold (141 Monitor RECORDS = 106 distinct calls, 5 distinct commands), character for character. Only N (digits) and the
                                  path (`~` or `/...` of `[A-Za-z0-9._/-]`, ending `/explainers/questions.md`) vary.
                                  r0's regex denylist and r1's shlex allowlist were each widened by shell features they
                                  did not name (r1: `| gh run watch`, `|&`, `<(`, `&`, a newline, an escaped quote; r2:
                                  a filter's FILE argument, `2 >&1`, a brace or glob path); a template names none.
                                  It waits on the human, never ends and is re-armed every 30 min, so it held all 4
                                  `block-monitor` offers of 2026-11-06 11:00-11:07 (237,702-247,039 tokens) alone.
                                  Measured over the transcripts: 106/106 distinct watcher calls match, 0/193 other calls
                                  (counts of RECORDS, 141 and 0/215, double-count calls seen in both an assistant record and
                                  an `api-request-blob`). Only `~/explainers/...` is matched with `~`: `~/sub/explainers/
                                  questions.md` is NOT (the safe direction). The file is matched by NAME only: a symlink,
                                  a `..` segment or a FIFO at that name is exempted too (a deliberate act of naming).
                                  ⚠ BOUND: a watcher written in a NEW shape, or of another page type, is not matched
                                  and blocks up to the ceiling until its shape is added — fail-safe, the behaviour
                                  before backlog #537. A CI monitor beside the watcher still blocks.
    allow-no-signal    none of the above — the work is at a boundary.

    NOT a signal: uncommitted tracked changes. The main checkout is always dirty with generated files, so that
    signal would block until the ceiling every time.

W, READ, NEVER HARD-CODED. In precedence order: `CLAUDE_CODE_AUTO_COMPACT_WINDOW`; then the project's
`.claude/settings.local.json`, `.claude/settings.json`, and `~/.claude/settings.json`, each read as
`modelSettings[<model>].autoCompactWindow` before the top-level `autoCompactWindow`, where <model> is the one that
last row names. The first file that SETS it decides; a file that exists but does not parse, or a value
outside 100000..1000000, is CANNOT RUN (the effective value is then unknown). ⚠ This precedence is the documented
settings order, NOT MEASURED for this key; `--autocompact` on the command line cannot be seen from a hook at all.

THE LOG. One JSON line per decision in the MAIN checkout's gitignored `.claude/compaction-boundary.log`, so the cost
bound can be measured: every deferred call carries 0.1 x the extra context, and if `allow-ceiling` turns out to be
how compactions usually happen, the hook is only adding delay and should be dropped. `--summary` counts the verdicts.

CHAINED WITH THE SNAPSHOT. The `auto` PreCompact entry runs this hook, and this hook runs
`.claude/hooks/precompact-snapshot.sh` with the same payload ONLY WHEN IT ALLOWS. Two parallel hook entries would
take a snapshot on every blocked call too — each up to its 13.5 s deadline. The `manual` entry still runs the
snapshot directly. If this script dies, `.claude/hooks/compaction-boundary.sh` runs the snapshot itself.

    python3 scripts/check-compaction-boundary.py --hook < payload.json   # what the PreCompact hook runs
    python3 scripts/check-compaction-boundary.py --summary               # verdict counts from the log
    python3 scripts/check-compaction-boundary.py --self-test  # 122 cases

EVERY FILE IS OPENED NON-BLOCKING AND MUST BE A REGULAR FILE: a FIFO at the transcript or the log hung `open()`
past the hook's own bounds (r1 Codex 6), and the runner's timeout then allows the compaction with NO snapshot.

EXIT: `--hook` always exits 0 (exit 2 would BLOCK); `--summary` exits 2 when the log cannot be read (CANNOT RUN).
"""
from __future__ import annotations

import json
import os
import re
import select
import stat
import subprocess
import sys
import time
import importlib.util
from datetime import datetime
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
CEILING_FACTOR = 1.5
IDLE_S = 300
TAIL_BYTES = 8_000_000      # measured 2026-11-01: ~20 h of the coordinator's transcript, parsed in 0.05 s
MAX_STDIN = 1_000_000
STDIN_WAIT = 2.0
SNAPSHOT_TIMEOUT = 15
W_RANGE = (100_000, 1_000_000)
CONTEXT_LIMITS = (200_000, 1_000_000)   # the documented windows; for an id that does not parse, the smallest that holds W
NATIVE_1M_FROM = {"opus": (4, 7), "sonnet": (5, 0), "fable": (0, 0)}   # documented 2026-12-29: this version and later
NATIVE_1M_ONLY = {("haiku", (5, 5))}                                   # documented for this version alone
MODEL_RE = re.compile(r"claude-([a-z]+)-([0-9]{1,2})(?:-([0-9]{1,2}))?(?:-[0-9]{8})?")   # a date is never a minor
SUFFIX_1M_RE = re.compile(r"claude-[a-z0-9-]+\[1m\]")
ENV_NO_1M = "CLAUDE_CODE_DISABLE_1M_CONTEXT"
LIMIT_SHARE = 0.9
LAUNCHED = "Async agent launched"   # a background launch's result BEGINS so (65 of 65 measured); a report may quote it
SPAWNED = "Spawned successfully"    # a teammate spawn BEGINS so (189 of 189 measured)
AGENT_LEASE_S = 3 * 3600
ACTIVITY_TYPES = ("assistant", "user", "attachment")
LOG_NAME = "compaction-boundary.log"
ENV_W = "CLAUDE_CODE_AUTO_COMPACT_WINDOW"
END_TYPES = ("idle_notification", "shutdown_response")

NOTE_RE = re.compile(r"<task-notification>(.*?)</task-notification>", re.S)
NO_CALL = "<synthetic>"   # the model name of a row the harness wrote itself; 99 on disk 12-29: 94 end a quiet turn, 5 a failed call
MODEL_NOTICE = "model"    # the attachment type that names the model in use (695 of 695 name the next reply's, 12-29)
TEAM_RE = re.compile(r'<teammate-message teammate_id="([^"]+)"[^>]*>(.*?)</teammate-message>', re.S)
EXPIRES_RE = re.compile(r"expires in (\d+)m")
# The explainer QUESTION WATCHER (explainer-delivery.md §5), judged by EXACT TEMPLATES (r2, backlog #537). It waits on
# the human and never ends, so it is not work in flight. A template is anchored at both ends; only the path and N vary.
WATCHER_PATH = r"(?:~|/[A-Za-z0-9._/-]*)/explainers/questions\.md"   # ONE file: no glob, brace, quote, `$` or space
WATCHER_HEAD = r"tail -n ?[0-9]+ -F " + WATCHER_PATH
WATCHER_SHAPES = (   # everything after the path, VERBATIM from the transcripts: 141 Monitor records = 106 distinct calls, 5 distinct commands (r2 measurement; r3 counted by id) 
    ' 2>/dev/null | awk \'/^\\*\\*/{s=$0} /^   > /{q=substr($0,6)} /^   Q: /{printf "%s | quoted: %s | %s\\n", (s?s:"(no section)"), (q?substr(q,1,160):"(nothing highlighted)"), $0; fflush(); q=""}\'',   # S1: 136× — explainer-delivery.md §5, the canonical watcher
    " | grep --line-buffered -v '^\\s*$'",   # S2: 2× — blank lines dropped
    ' 2>&1 | awk \'/^\\*\\*/{s=$0} /^   > /{q=substr($0,6)} /^   Q: /{printf "ASK | %s | quoted: %s | %s\\n", (s?s:"(no section)"), (q?substr(q,1,160):"(nothing highlighted)"), $0; fflush(); q=""}\'',   # S3: 1× — §5 with an `ASK` prefix
    " 2>/dev/null | grep --line-buffered -E '^## 20|^\\*\\*[0-9]+ ·|^   Q:'",   # S4: 1× — grep for headings and questions
    " 2>&1 | grep -E --line-buffered 'Q:|^## |question|asked|ERROR|No such file'",   # S5: 1× — grep, with errors
)
WATCHER_TEMPLATES = tuple(re.compile(WATCHER_HEAD + re.escape(shape)) for shape in WATCHER_SHAPES)

class CannotRun(Exception):
    pass


def iso_epoch(stamp) -> float | None:
    """`2026-11-01T17:32:31.454Z` -> epoch seconds; None for anything else. PURE."""
    if not isinstance(stamp, str):
        return None
    try:
        return datetime.fromisoformat(stamp.replace("Z", "+00:00")).timestamp()
    except ValueError:
        return None


def _strings(obj, out: list[str]) -> list[str]:
    if isinstance(obj, str):
        out.append(obj)
    elif isinstance(obj, dict):
        for v in obj.values():
            _strings(v, out)
    elif isinstance(obj, list):
        for v in obj:
            _strings(v, out)
    return out


def _result_text(content) -> str:
    """A tool_result's own text: a string, or the `text` of each block. `_strings` would also yield the block's
    `"type": "text"`, which put a word BEFORE the text and defeated every anchored test of its first characters."""
    if isinstance(content, str):
        return content
    if isinstance(content, list) and all(isinstance(b, dict) and isinstance(b.get("text"), str) for b in content):
        return "\n".join(b["text"] for b in content)
    return "\n".join(_strings(content, []))


def _tag(block: str, name: str) -> str | None:
    m = re.search(rf"<{name}>(.*?)</{name}>", block, re.S)
    return m.group(1).strip() if m else None


def row_gives(d: dict) -> tuple[int | None, object]:
    """(the context size, the model) that ONE transcript row gives; None for what it does not give. PURE. The only place
    a row's kind is judged for the size and the model (#1118): a REPLY (an assistant row with a usage, whose model is not
    `NO_CALL`) gives both; the harness's MODEL NOTICE gives the model, unless that is `NO_CALL` too; every other row gives
    nothing."""
    m = d.get("message") if isinstance(d.get("message"), dict) else {}
    u, a = m.get("usage"), d.get("attachment")
    if d.get("type") == "assistant" and isinstance(u, dict) and m.get("model") != NO_CALL:
        return sum(int(u.get(k) or 0) for k in
                   ("input_tokens", "cache_read_input_tokens", "cache_creation_input_tokens")), m.get("model")
    if d.get("type") == "attachment" and isinstance(a, dict) and a.get("type") == MODEL_NOTICE:
        named = a["identity"].get("modelId") if isinstance(a.get("identity"), dict) else None
        return None, None if named == NO_CALL else named
    return None, None


def scan(lines: list[str]) -> dict:
    """Read transcript records IN ORDER into what the decision needs. PURE.

    -> {"ctx", "model", "last_at", "malformed", "agents": {tool_use_id: state}, "monitors": {tool_use_id: state}}.
    `last_at` is the newest ACTIVITY (`ACTIVITY_TYPES`); `ctx` is the last size and `model` the last non-empty name that a
    row gave (`row_gives`, #1118). `malformed` counts records
    that are not a JSON object — the caller fails open on any, since one may be the completion that clears a signal
    (r1 Codex 5; measured 0 in the coordinator's 74,195 lines, so this costs nothing in practice). `lines` holds whole
    records only: `read_tail` drops a cut first line. Completion evidence is read only from non-assistant records, so
    the model quoting a notification is not one."""
    out = {"ctx": None, "model": None, "last_at": None, "malformed": 0, "agents": {}, "monitors": {}}
    agents, monitors = out["agents"], out["monitors"]
    for line in lines:
        if not line.strip():
            continue
        try:
            d = json.loads(line)
        except ValueError:
            d = None
        if not isinstance(d, dict):
            out["malformed"] += 1
            continue
        if d.get("isSidechain"):
            continue
        at = iso_epoch(d.get("timestamp"))
        if d.get("type") in ACTIVITY_TYPES and at is not None:
            out["last_at"] = at
        m = d.get("message") if isinstance(d.get("message"), dict) else {}
        content = m.get("content")
        size, named = row_gives(d)
        if size is not None:
            out["ctx"] = size
        if isinstance(named, str) and named:   # a row that names no model keeps the last one named
            out["model"] = named
        if d.get("type") == "assistant":
            for x in content if isinstance(content, list) else []:
                if not (isinstance(x, dict) and x.get("type") == "tool_use"):
                    continue
                inp = x.get("input") if isinstance(x.get("input"), dict) else {}
                if x.get("name") == "Agent":
                    agents[x.get("id")] = {"open": True, "task": None, "name": None, "at": at}
                elif x.get("name") == "Monitor":
                    ms = inp.get("timeout_ms")
                    monitors[x.get("id")] = {"open": True, "task": None, "at": at,
                                             "watcher": question_watcher(inp.get("command")),
                                             "expires": None if at is None or not isinstance(ms, int)
                                             else at + ms / 1000}
                elif x.get("name") == "TaskStop":
                    for s in (agents, monitors):
                        for st in s.values():
                            if st["task"] is not None and st["task"] == inp.get("task_id"):
                                st["open"] = False
            continue
        if d.get("type") == "user" and isinstance(content, list):
            for x in content:
                if not (isinstance(x, dict) and x.get("type") == "tool_result"):
                    continue
                text = _result_text(x.get("content"))
                tid = x.get("tool_use_id")
                if tid in agents:
                    st = agents[tid]
                    aid = re.search(r"agentId: (\w+)", text) if text.lstrip().startswith(LAUNCHED) else None
                    team = re.search(r"Spawned successfully.*?\nname: ([\w-]+)", text, re.S) \
                        if text.lstrip().startswith(SPAWNED) else None
                    if x.get("is_error") or not (aid or team):
                        st["open"] = False           # a foreground agent: its result IS its completion
                    st["task"], st["name"] = (aid.group(1) if aid else None), (team.group(1) if team else None)
                elif tid in monitors:
                    st = monitors[tid]
                    task = re.search(r"Monitor started \(task (\w+)", text)
                    if x.get("is_error") or not task:
                        st["open"] = False
                    else:
                        st["task"] = task.group(1)
                        mins = EXPIRES_RE.search(text)
                        if mins and st["at"] is not None:
                            st["expires"] = st["at"] + int(mins.group(1)) * 60
        text = "\n".join(_strings(d, []))
        for block in NOTE_RE.findall(text):
            status = _tag(block, "status")
            if status is None:
                continue                              # a Monitor's per-event notice, not its end
            if status == "running":
                continue
            ids = {_tag(block, "tool-use-id"), _tag(block, "task-id")} - {None}
            for s in (agents, monitors):
                for k, st in s.items():
                    if k in ids or st["task"] in ids:
                        st["open"] = False
        for name, body in TEAM_RE.findall(text):
            if any(f'"{t}"' in body for t in END_TYPES):
                for st in agents.values():
                    if st["name"] == name:
                        st["open"] = False
    return out


def question_watcher(command) -> bool:
    """A Monitor command that is the explainer question watcher. PURE. The ONE place the rule lives. EXACT TEMPLATES:
    the whole command must equal `tail -n N -F <path>` followed by one of `WATCHER_SHAPES`, character for character,
    where only N (digits) and the path (`~` or `/...`, of `[A-Za-z0-9._/-]`, ending `/explainers/questions.md`) vary.
    A rule that names no shell feature cannot be widened by one: r1's token allowlist was, three ways (r2 Codex: a
    filter's FILE argument, a split or quoted redirect, a brace or glob path). ⚠ COST: a watcher written in a NEW way
    is not matched, so it blocks compaction up to the ceiling until its shape is added here. That fails SAFE — it is
    the behaviour before backlog #537."""
    return isinstance(command, str) and any(t.fullmatch(command) for t in WATCHER_TEMPLATES)

def signals(scanned: dict, now: float, plan_armed: bool) -> list[str]:
    """The mid-work signals present. PURE. An agent past its lease stops counting, as a Monitor past its expiry does."""
    out = ["plan"] if plan_armed else []
    if any(st["open"] and (st["at"] is None or now - st["at"] < AGENT_LEASE_S) for st in scanned["agents"].values()):
        out.append("agent")
    if any(st["open"] and not st["watcher"] and (st["expires"] is None or now < st["expires"])
           for st in scanned["monitors"].values()):
        out.append("monitor")
    return out


def window(env_value: str | None, files: list[tuple[str, str | None]], model: str | None) -> int:
    """The effective W. `files` is [(label, text-or-None-if-absent)] in precedence order. PURE; raises CannotRun."""
    def valid(v, where):
        if type(v) is not int or not W_RANGE[0] <= v <= W_RANGE[1]:
            raise CannotRun(f"{where}: autoCompactWindow {v!r} is not an integer in {W_RANGE[0]}..{W_RANGE[1]}")
        return v
    if env_value is not None:
        try:
            return valid(int(env_value), ENV_W)
        except ValueError:
            raise CannotRun(f"{ENV_W}={env_value!r} is not an integer") from None
    for label, text in files:
        if text is None:
            continue
        try:
            data = json.loads(text)
        except ValueError as exc:
            raise CannotRun(f"{label} does not parse ({exc})") from None
        if not isinstance(data, dict):
            raise CannotRun(f"{label} is not a JSON object")
        per_model = data.get("modelSettings")
        per_model = per_model.get(model) if isinstance(per_model, dict) and model else None
        if isinstance(per_model, dict) and "autoCompactWindow" in per_model:
            return valid(per_model["autoCompactWindow"], f"{label} modelSettings[{model}]")
        if "autoCompactWindow" in data:
            return valid(data["autoCompactWindow"], label)
    raise CannotRun("no autoCompactWindow is set in the environment or any settings file")


def sentinel_armed(fields: dict, session: str | None) -> bool:
    """Whether a parsed `.claude/executing-plan` is a mid-work signal. PURE. A `paused:` plan is not (r1 Claude F1:
    the live sentinel had been paused for two days); nor is one whose `session:` names another session. Either id
    unknown counts — the ceiling bounds a wrong guess, and a missed live plan is the defect this hook exists for."""
    if "paused" in fields:
        return False
    armed_in = fields.get("session")
    return not (armed_in and session and armed_in != session)


def native_limit(model, no_1m: str | None) -> int | None:
    """The context limit of `model`: 1M when documented so, 200k for any other id `MODEL_RE` parses, None for an id it
    cannot parse. PURE. `no_1m` is `ENV_NO_1M`'s value. Whole ids only: a loose match that gave 1M to a 200k model would hold it past its hard limit."""
    if (no_1m or "").strip().lower() not in ("", "0", "false", "no", "off"):
        return CONTEXT_LIMITS[0]
    if not isinstance(model, str):
        return None
    if SUFFIX_1M_RE.fullmatch(model):
        return CONTEXT_LIMITS[1]
    m = MODEL_RE.fullmatch(model)
    if not m:
        return None
    family, version = m.group(1), (int(m.group(2)), int(m.group(3) or 0))
    since = NATIVE_1M_FROM.get(family)
    return CONTEXT_LIMITS[1] if (since and version >= since) or (family, version) in NATIVE_1M_ONLY else CONTEXT_LIMITS[0]


def ceiling(w: int, native: int | None = None) -> tuple[int, int]:
    """(the ceiling, the context limit L it assumed). PURE. L is `native`, the model's own limit; when that is unknown,
    the smallest documented window holding W."""
    limit = native or min((n for n in CONTEXT_LIMITS if n >= w), default=CONTEXT_LIMITS[0])
    return min(int(CEILING_FACTOR * w), int(LIMIT_SHARE * limit)), limit   # never above 90% of L; <= W means no headroom (r3 Codex 1)


def decide(trigger, w: int | None, ctx: int | None, last_at: float | None, now: float, sigs: list[str],
           native: int | None = None) -> str:
    """The verdict. PURE. `native` is the model's own limit (`native_limit`). A None `w`, `ctx` or `last_at` means it could not be read: fail OPEN."""
    if trigger != "auto":
        return "allow-manual"
    if w is None or ctx is None or last_at is None:
        return "allow-cannot-run"
    top = ceiling(w, native)[0]
    if top <= w or ctx >= top:   # no headroom above W: never defer (r3 Codex 1)
        return "allow-ceiling"
    if now - last_at >= IDLE_S:
        return "allow-idle"
    return "block-" + "+".join(sigs) if sigs else "allow-no-signal"


def checkout_of(cwd: Path) -> Path | None:
    """The nearest ancestor of `cwd` holding `.git` — the same rule as `.claude/hooks/run-hook.sh`."""
    for p in (cwd, *cwd.parents):
        if (p / ".git").exists():
            return p
    return None


def main_checkout(checkout: Path) -> Path | None:
    """A linked worktree's `.git` FILE names `<main>/.git/worktrees/<n>`, whose `commondir` leads to `<main>/.git`.
    Read from the filesystem: no git process runs in a compaction hook."""
    g = checkout / ".git"
    if g.is_dir():
        return checkout
    try:
        gitdir = Path((read_regular(g) or "").split("gitdir:", 1)[1].strip())
        gitdir = gitdir if gitdir.is_absolute() else (checkout / gitdir)
        common = (gitdir / (read_regular(gitdir / "commondir") or "").strip()).resolve()
    except (OSError, IndexError):
        return None
    return common.parent if common.name == ".git" else None


def session_checkout(cwd: Path, project: Path | None) -> Path | None:
    """The checkout whose `.claude/` this session uses: the cwd's, when it is the project's own main checkout or a
    linked worktree of it; else the project dir. A cwd inside a NESTED repo (`.remember/` has its own `.git`) or an
    unrelated one is not the project's, so it must not hide the live plan or receive the log (r2 Claude R2-2)."""
    co = checkout_of(cwd)
    if project is None or co is None:
        return co or project
    return co if main_checkout(co) == main_checkout(project) else project


def open_regular(path: Path, flags: int = os.O_RDONLY) -> int:
    """A descriptor for `path`, opened NON-BLOCKING and refused unless it is a regular file: a FIFO with no peer
    blocks a plain `open()` past every bound this hook sets (r1 Codex 6). Raises OSError."""
    fd = os.open(path, flags | os.O_NONBLOCK | getattr(os, "O_NOCTTY", 0), 0o644)
    if not stat.S_ISREG(os.fstat(fd).st_mode):
        os.close(fd)
        raise OSError(f"{path} is not a regular file")
    return fd


def read_regular(path: Path) -> str | None:
    """The text of `path`, None when it does not exist. Raises OSError."""
    try:
        fd = open_regular(path)
    except FileNotFoundError:
        return None
    with os.fdopen(fd, "rb") as f:
        return f.read().decode("utf-8", "replace")


def read_tail(path: Path, cap: int = TAIL_BYTES) -> list[str]:
    with os.fdopen(open_regular(path), "rb") as f:
        size = f.seek(0, 2)
        f.seek(max(0, size - cap))
        data = f.read().decode("utf-8", "replace")
    lines = data.split("\n")
    return lines[1:] if size > cap else lines        # the first line of a cut tail is partial


def read_stdin(fd: int, wait: float = STDIN_WAIT, cap: int = MAX_STDIN) -> str:
    """The payload, read with a deadline and a byte cap: a stdin held open must not hang the compaction."""
    chunks, n, end = [], 0, time.monotonic() + wait
    while n <= cap:
        left = end - time.monotonic()
        if left <= 0 or not select.select([fd], [], [], left)[0]:
            raise CannotRun(f"stdin not closed within {wait}s")
        b = os.read(fd, 65536)
        if not b:
            return b"".join(chunks).decode("utf-8", "replace")
        chunks.append(b)
        n += len(b)
    raise CannotRun(f"stdin over {cap} bytes")


def evaluate(payload_text: str, env: dict, home: Path, now: float) -> tuple[str, dict]:
    """The whole decision from the payload and the world. -> (verdict, log record). Never raises."""
    rec = {"at": datetime.fromtimestamp(now).astimezone().isoformat(timespec="seconds")}
    try:
        payload = json.loads(payload_text)
        if not isinstance(payload, dict):
            raise CannotRun("the payload is not a JSON object")
        rec.update(session=payload.get("session_id"), trigger=payload.get("trigger"))
        if payload.get("cannot_run"):
            raise CannotRun(f"the payload could not be read: {payload['cannot_run']}")
        if payload.get("trigger") != "auto":
            return decide(payload.get("trigger"), None, None, None, now, []), rec
        project = Path(env["CLAUDE_PROJECT_DIR"]) if env.get("CLAUDE_PROJECT_DIR") else None
        checkout = session_checkout(_cwd(payload), project)
        if not isinstance(payload.get("transcript_path"), str) or not payload["transcript_path"]:
            raise CannotRun("the payload names no transcript_path")
        scanned = scan(read_tail(Path(payload["transcript_path"])))
        if scanned["malformed"]:
            raise CannotRun(f"{scanned['malformed']} transcript record(s) in the tail are not JSON objects")
        if scanned["ctx"] is None or scanned["last_at"] is None:
            raise CannotRun("no assistant usage in the transcript tail")
        root = project or checkout
        files = [(str(p), read_regular(p)) for p in
                 ([root / ".claude/settings.local.json", root / ".claude/settings.json"] if root else [])
                 + [home / ".claude/settings.json"]]
        w = window(env.get(ENV_W), files, scanned["model"])
        pp = _plan_progress()
        sentinel = read_regular((checkout or project) / ".claude/executing-plan") if (checkout or project) else None
        armed = sentinel is not None and sentinel_armed(pp.parse_sentinel(sentinel), pp.current_session(env))
        sigs = signals(scanned, now, armed)
        # a subagent's payload names its PARENT's transcript, so the model read there is not the one compacting
        subagent = bool(str(payload.get("agent_id") or "").strip())
        native = native_limit(None if subagent else scanned["model"], env.get(ENV_NO_1M))
        top, limit = ceiling(w, native)
        rec.update(ctx=scanned["ctx"], w=w, ceiling=top, limit=limit,
                   ceiling_by=("no-headroom" if top <= w else "1.5W" if top == int(CEILING_FACTOR * w) else "limit"),
                   idle_s=int(now - scanned["last_at"]), signals=sigs)
        return decide("auto", w, scanned["ctx"], scanned["last_at"], now, sigs, native), rec
    except Exception as exc:  # noqa: BLE001 - FAIL OPEN by design: a hook that blocks on its own error wedges the session
        rec["cannot_run"] = f"{type(exc).__name__}: {exc}"
        return "allow-cannot-run", rec


def _cwd(payload) -> Path:
    """The payload's `cwd`, or `.` when it is absent or not a string (`"cwd": 5` crashed `log_path`, r1 Claude F6)."""
    cwd = payload.get("cwd") if isinstance(payload, dict) else None
    return Path(cwd) if isinstance(cwd, str) and cwd else Path(".")


def _plan_progress():
    """`check-plan-progress.py`, by path: it owns the sentinel's grammar and the session id — never a second copy."""
    spec = importlib.util.spec_from_file_location("_plan_progress", REPO_ROOT / "scripts" / "check-plan-progress.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def log_path(payload_text: str, env: dict) -> Path | None:
    """`<main checkout>/.claude/compaction-boundary.log`, or None when no checkout can be found."""
    try:
        cwd = _cwd(json.loads(payload_text))
    except ValueError:
        cwd = Path(".")
    co = session_checkout(cwd, Path(env["CLAUDE_PROJECT_DIR"]) if env.get("CLAUDE_PROJECT_DIR") else None)
    main = main_checkout(co) if co else None
    return main / ".claude" / LOG_NAME if main else None


def hook(payload_text: str, env: dict, home: Path, now: float, snapshot: Path) -> tuple[str, Path | None]:
    """The PreCompact hook. -> (stdout, the log written or None). A block prints the decision; an allow runs the
    snapshot hook with the same payload and passes its stdout through."""
    verdict, rec = evaluate(payload_text, env, home, now)
    rec["verdict"] = verdict
    where = log_path(payload_text, env)
    try:
        if where is None:
            raise OSError("no checkout found for the log")
        fd = open_regular(where, os.O_WRONLY | os.O_APPEND | os.O_CREAT)
        try:
            os.write(fd, (json.dumps(rec) + "\n").encode())
        finally:
            os.close(fd)
    except Exception as exc:  # noqa: BLE001 - a log that cannot be written must not decide: ALLOW (r3 Codex 2)
        print(f"compaction-boundary: log NOT WRITTEN ({exc}); verdict {verdict}; allowing", file=sys.stderr)
        where = None
        verdict = "allow-log-failed" if verdict.startswith("block-") else verdict
    if verdict.startswith("block-"):
        return json.dumps({"decision": "block", "reason": (
            f"compaction deferred: mid-work ({verdict[6:]}); it runs at a boundary, after {IDLE_S // 60} min idle, "
            f"or at {rec['ceiling']} tokens of context")}), where
    try:
        r = subprocess.run(["bash", str(snapshot)], input=payload_text, capture_output=True, text=True,
                           errors="replace", timeout=SNAPSHOT_TIMEOUT)   # undecodable output ran it TWICE (r1 Codex)
        return r.stdout, where
    except (OSError, subprocess.TimeoutExpired) as exc:
        return f"precompact-snapshot: NOT CAPTURED — CANNOT RUN ({type(exc).__name__})\n", where


def summary(log_text: str) -> str:
    """Verdict counts over the log, and the share of ALLOWED auto compactions that the ceiling forced. PURE."""
    counts: dict[str, int] = {}
    for line in log_text.splitlines():
        try:
            v = json.loads(line).get("verdict")
        except (ValueError, AttributeError):
            v = "unparseable"
        counts[v] = counts.get(v, 0) + 1
    allowed = sum(n for v, n in counts.items() if v in ("allow-ceiling", "allow-idle", "allow-no-signal"))
    rows = [f"{v}: {n}" for v, n in sorted(counts.items(), key=lambda kv: str(kv[0]))]
    share = (f"ceiling forced {counts.get('allow-ceiling', 0)} of {allowed} allowed auto compactions"
             if allowed else "no auto compaction has been allowed yet")
    return "\n".join(rows + [share])


def main(argv: list[str] | None = None, env: dict | None = None, stdin_fd: int = 0, now: float | None = None,
         snapshot: Path | None = None) -> int:
    """The world is a set of defaulted parameters (ADR-0014), so a case can drive `main` over one it built."""
    argv = sys.argv[1:] if argv is None else argv
    env = dict(os.environ) if env is None else env
    if "--summary" in argv:
        where = log_path(json.dumps({"cwd": os.getcwd()}), env)
        try:
            if where is None:
                raise OSError("no checkout found")
            print(summary(where.read_text()))
        except OSError as exc:
            print(f"CANNOT RUN — the log cannot be read: {exc}")
            return 2
        return 0
    if "--hook" not in argv:
        print("usage: check-compaction-boundary.py --hook < payload.json | --summary | --self-test", file=sys.stderr)
        return 2
    try:
        payload_text = read_stdin(stdin_fd)
    except (CannotRun, OSError) as exc:
        payload_text = json.dumps({"trigger": "auto", "cannot_run": str(exc)})
    out, _ = hook(payload_text, env, Path(env.get("HOME") or Path.home()), time.time() if now is None else now,
                  snapshot or REPO_ROOT / ".claude" / "hooks" / "precompact-snapshot.sh")
    if out:
        print(out, end="" if out.endswith("\n") else "\n")
    return 0


# ── SELF-TEST ──────────────────────────────────────────────────────────────────────────────────────────────────

def _self_test() -> int:
    """The suite, inside `fixture_git.isolated()` (backlog #382): it builds `.git` trees, though it runs no git."""
    import fixture_git
    with fixture_git.isolated():
        return _self_test_body()


def _raised(exc: BaseException) -> str:
    """A case that RAISED, as the text its `[FAIL]` line carries (backlog #798). `fixture_git.raised` cuts the
    message and breaks up a `": got "` inside it, so `check-plan-code.parse_fail_names`, which reads the case
    name up to the LAST `": got "`, still reads THIS case's name whatever the message says."""
    import fixture_git
    return fixture_git.raised(exc)


def _self_test_body() -> int:
    import tempfile
    ok = fail = 0

    def case(name, got, want):
        nonlocal ok, fail
        if callable(got):
            try:
                got = got()
            except Exception as exc:  # noqa: BLE001 - a raise IS the failure, and must print its `[FAIL]`
                got = _raised(exc)
        if got == want:
            ok += 1
        else:
            fail += 1
            print(f"[FAIL] {name}: got {got!r} want {want!r}")

    # backlog #798 r1 M2: the probe drives THIS runner with a case that raises, and reads the `[FAIL]` line the
    # runner printed back by `check-plan-code.parse_fail_names`'s rule (typed in `fixture_git`, so no import edge) —
    # so the old f-string back at the runner's `except` turns this case red. The probe's case is red by
    # construction, so the counters are restored around it. Compared to True; no case name holds the delimiter.
    _counts = (ok, fail)
    _attributes = __import__("fixture_git").runner_attributes_raise(lambda n, t: case(n, t, 1))
    ok, fail = _counts
    case("a raise whose message carries the got-delimiter still parses back to its case name (backlog #798)",
         lambda: _attributes, True)

    T0 = 1_800_000_000.0

    def stamp(t):
        return datetime.fromtimestamp(t).astimezone().isoformat()

    def asst(t, ctx=200_000, model="m1", uses=()):
        return json.dumps({"type": "assistant", "timestamp": stamp(t), "message": {
            "model": model, "usage": {"input_tokens": 10, "cache_read_input_tokens": ctx - 10,
                                      "cache_creation_input_tokens": 0},
            "content": [{"type": "tool_use", "id": i, "name": n, "input": inp} for i, n, inp in uses]}})

    def result(t, tid, text, err=False):
        return json.dumps({"type": "user", "timestamp": stamp(t), "message": {"content": [
            {"type": "tool_result", "tool_use_id": tid, "is_error": err, "content": [{"type": "text", "text": text}]}]}})

    def note(t, body, kind="user"):
        rec = {"type": kind, "timestamp": stamp(t)}
        if kind == "user":
            rec["message"] = {"content": body}
        else:
            rec["attachment"] = {"type": "queued_command", "prompt": body}
        return json.dumps(rec)

    def tn(tool=None, task=None, status="completed"):
        return ("<task-notification>\n" + (f"<task-id>{task}</task-id>\n" if task else "")
                + (f"<tool-use-id>{tool}</tool-use-id>\n" if tool else "")
                + (f"<status>{status}</status>\n" if status else "") + "</task-notification>")

    ASYNC = "Async agent launched successfully.\nagentId: a1b2c3 (internal ID)\nThe agent is working"
    TEAM = "Spawned successfully.\nagent_id: abuild\nname: build-9\nThe agent is now running"
    MON = "Monitor started (task bmon1, expires in 30m unless the source ends first)"


    # ── scan / signals ──
    case("ctx is input + cache_read + cache_creation of the LAST assistant usage",
         scan([asst(T0, 111_000), asst(T0 + 1, 222_000)])["ctx"], 222_000)
    case("the model is the last assistant message's", scan([asst(T0, model="m1"), asst(T0 + 1, model="m2")])["model"], "m2")
    case("⭐ last_at is the newest ACTIVITY: a tool result after the last assistant record counts (r1 Codex 4)",
         scan([asst(T0), result(T0 + 900, "tX", "built")])["last_at"], iso_epoch(stamp(T0 + 900)))
    case("a queued notification (an attachment) is activity too",
         scan([asst(T0), note(T0 + 700, tn(task="q"), kind="attachment")])["last_at"], iso_epoch(stamp(T0 + 700)))
    case("a sidechain record is ignored", scan([asst(T0, 5), json.dumps({**json.loads(asst(T0 + 1, 9)),
                                                                        "isSidechain": True})])["ctx"], 5)
    case("⭐ a record that is not a JSON object is COUNTED, never skipped; a blank line is not one",
         (lambda r: (r["malformed"], r["ctx"]))(scan(["not json", "[1]", "", asst(T0, 7)])), (2, 7))
    tails = Path(tempfile.mkdtemp())
    (tails / "cut.jsonl").write_text('{"a": 1}\n{"b": 2}\n')
    (tails / "whole.jsonl").write_text('{"c": 3}\n')
    case("read_tail drops the cut first line of a tail, and only of a cut one",
         _try(lambda: (read_tail(tails / "cut.jsonl", 12), read_tail(tails / "whole.jsonl"))),
         (['{"b": 2}', ''], ['{"c": 3}', '']))
    A = ("tA", "Agent", {"description": "d"})
    case("⭐ an Agent with no result yet (foreground, running) is a signal", signals(scan([asst(T0, uses=[A])]), T0 + 60, False), ["agent"])
    case("a foreground Agent whose result came back is done",
         signals(scan([asst(T0, uses=[A]), result(T0, "tA", "the report")]), T0 + 60, False), [])
    case("⭐ a COMPLETED foreground result carries an agentId footer too — still done (r1 Codex 1)",
         signals(scan([asst(T0, uses=[A]), result(T0, "tA", "Review complete.\nagentId: abc123\n<usage>subagent_tokens: "
                                                    "1234\ntool_uses: 1\nduration_ms: 20000</usage>")]), T0 + 60, False), [])
    case("⭐ a completed foreground report that QUOTES the launch phrase is still done (r2 Claude R2-1)",
         [signals(scan([asst(T0, uses=[A]), result(T0, "tA", t)]), T0 + 60, False) for t in (
             "Review done. The rule keys on 'Async agent launched successfully.'\nVERDICT: CONVERGED\nagentId: abc123 (use SendMessage)",
             "Notes: 'Spawned successfully.' is the shape.\nname: x\nVERDICT: CONVERGED")],
         [[], []])
    case("⭐ an open background agent stops counting at its 3 h lease (r1 Codex 3, Claude F3)",
         [signals(scan([asst(T0, uses=[A]), result(T0, "tA", ASYNC)]), T0 + AGENT_LEASE_S + dt, False) for dt in (-1, 0)],
         [["agent"], []])
    case("an Agent whose launch failed is done", signals(scan([asst(T0, uses=[A]), result(T0, "tA", ASYNC, err=True)]), T0 + 60, False), [])
    case("⭐ a background agent with no notification is a signal",
         signals(scan([asst(T0, uses=[A]), result(T0, "tA", ASYNC)]), T0 + 60, False), ["agent"])
    case("a background agent ends by its tool-use id",
         signals(scan([asst(T0, uses=[A]), result(T0, "tA", ASYNC), note(T0 + 5, tn(tool="tA"))]), T0 + 60, False), [])
    case("a background agent ends by its task id (agentId), in a queued attachment",
         signals(scan([asst(T0, uses=[A]), result(T0, "tA", ASYNC), note(T0 + 5, tn(task="a1b2c3"), kind="attachment")]), T0 + 60, False), [])
    case("a notification for ANOTHER id does not end it",
         signals(scan([asst(T0, uses=[A]), result(T0, "tA", ASYNC), note(T0 + 5, tn(tool="tZ", task="zz"))]), T0 + 60, False), ["agent"])
    case("a notification with NO status (an event) does not end it",
         signals(scan([asst(T0, uses=[A]), result(T0, "tA", ASYNC), note(T0 + 5, tn(tool="tA", status=None))]), T0 + 60, False), ["agent"])
    case("a `running` status does not end it",
         signals(scan([asst(T0, uses=[A]), result(T0, "tA", ASYNC), note(T0 + 5, tn(tool="tA", status="running"))]), T0 + 60, False), ["agent"])
    case("the model QUOTING a notification is not one",
         signals(scan([asst(T0, uses=[A]), result(T0, "tA", ASYNC),
              json.dumps({"type": "assistant", "timestamp": stamp(T0 + 6), "message": {"content": [
                  {"type": "text", "text": tn(tool="tA")}]}})]), T0 + 60, False), ["agent"])
    idle = lambda who, typ="idle_notification": note(T0 + 9, f'<teammate-message teammate_id="{who}" color="b">'
                                                       f'{{"type":"{typ}","from":"{who}"}}</teammate-message>')
    case("⭐ a teammate with no idle notification is a signal", signals(scan([asst(T0, uses=[A]), result(T0, "tA", TEAM)]), T0 + 60, False),
         ["agent"])
    case("a teammate ends at its idle notification",
         signals(scan([asst(T0, uses=[A]), result(T0, "tA", TEAM), idle("build-9")]), T0 + 60, False), [])
    case("a teammate ends at an approved shutdown",
         signals(scan([asst(T0, uses=[A]), result(T0, "tA", TEAM), idle("build-9", "shutdown_response")]), T0 + 60, False), [])
    case("ANOTHER teammate's idle does not end it",
         signals(scan([asst(T0, uses=[A]), result(T0, "tA", TEAM), idle("build-90")]), T0 + 60, False), ["agent"])
    case("an idle notice BEFORE the spawn does not end it",
         signals(scan([idle("build-9"), asst(T0 + 10, uses=[A]), result(T0 + 10, "tA", TEAM)]), T0 + 60, False), ["agent"])
    case("a TaskStop of the agent's task id ends it",
         signals(scan([asst(T0, uses=[A]), result(T0, "tA", ASYNC), asst(T0 + 2, uses=[("tS", "TaskStop", {"task_id": "a1b2c3"})])]), T0 + 60, False),
         [])
    M = ("tM", "Monitor", {"timeout_ms": 3_600_000, "command": "x"})
    case("⭐ a started Monitor with no end is a signal", signals(scan([asst(T0, uses=[M]), result(T0, "tM", MON)]), T0 + 60, False), ["monitor"])
    case("a Monitor ends by its status notification",
         signals(scan([asst(T0, uses=[M]), result(T0, "tM", MON), note(T0 + 5, tn(tool="tM", task="bmon1"))]), T0 + 60, False), [])
    case("a Monitor ends by TaskStop of its task",
         signals(scan([asst(T0, uses=[M]), result(T0, "tM", MON), asst(T0 + 2, uses=[("tS", "TaskStop", {"task_id": "bmon1"})])]), T0 + 60, False),
         [])
    case("a Monitor past the expiry its RESULT states (30m, not timeout_ms's 60m) is over",
         signals(scan([asst(T0, uses=[M]), result(T0, "tM", MON)]), T0 + 31 * 60, False), [])
    case("a Monitor with no stated expiry runs to timeout_ms",
         signals(scan([asst(T0, uses=[M]), result(T0, "tM", "Monitor started (task bmon1)")]), T0 + 31 * 60, False), ["monitor"])
    case("a Monitor that failed to start is not running",
         signals(scan([asst(T0, uses=[M]), result(T0, "tM", "Error: bad", err=True)]), T0 + 60, False), [])
    case("the signals combine in order", signals(scan([asst(T0, uses=[A, M]), result(T0, "tM", MON)]), T0 + 60, True),
         ["plan", "agent", "monitor"])
    QW_CMD = ("tail -n 0 -F ~/explainers/questions.md 2>/dev/null | awk '/^\\*\\*/{s=$0} /^   > /{q=substr($0,6)} "
              "/^   Q: /{printf \"%s | quoted: %s | %s\\n\", (s?s:\"(no section)\"), (q?substr(q,1,160):\"(nothing "
              "highlighted)\"), $0; fflush(); q=\"\"}'")       # explainer-delivery.md §5, byte for byte
    QW = ("tQ", "Monitor", {"timeout_ms": 3_600_000, "command": QW_CMD})
    QMON = "Monitor started (task bq1, expires in 30m unless the source ends first)"

    def mon_alone(cmd):
        return signals(scan([asst(T0, uses=[("tX", "Monitor", {"timeout_ms": 3_600_000, "command": cmd})]),
                             result(T0, "tX", QMON)]), T0 + 60, False)
    case("⭐ the explainer QUESTION WATCHER alone is no signal: it waits on the human and has no end (backlog #537)",
         signals(scan([asst(T0, uses=[QW]), result(T0, "tQ", QMON)]), T0 + 60, False), [])
    case("⭐ the question watcher beside a CI monitor still gives monitor",
         signals(scan([asst(T0, uses=[QW, M]), result(T0, "tQ", QMON), result(T0, "tM", MON)]), T0 + 60, False),
         ["monitor"])
    QS2 = "tail -n0 -F ~/explainers/questions.md | grep --line-buffered -v '^\\s*$'"
    QS3 = ("tail -n 0 -F ~/explainers/questions.md 2>&1 | awk '/^\\*\\*/{s=$0} /^   > /{q=substr($0,6)} /^   Q: /{printf "
           "\"ASK | %s | quoted: %s | %s\\n\", (s?s:\"(no section)\"), (q?substr(q,1,160):\"(nothing highlighted)\"), $0; "
           "fflush(); q=\"\"}'")
    QS4 = "tail -n 0 -F ~/explainers/questions.md 2>/dev/null | grep --line-buffered -E '^## 20|^\\*\\*[0-9]+ ·|^   Q:'"
    QS5 = ("tail -n 0 -F /srv/repo/docs/explainers/questions.md 2>&1 | grep -E --line-buffered "
           "'Q:|^## |question|asked|ERROR|No such file'")
    case("⭐ the REAL watcher shapes are watchers: the 5 the transcripts hold, verbatim, then the path and N varied",
         [mon_alone(c) for c in (QW_CMD, QS2, QS3, QS4, QS5,
                                 QW_CMD.replace("~/explainers", "/srv/my-repo_2/docs.v1/explainers"),
                                 QW_CMD.replace("-n 0", "-n 25"), QS2.replace("-n0", "-n 0"))],
         [[]] * 8)
    QB = "tail -n 0 -F ~/explainers/questions.md"
    case("⭐ ADJACENT negatives — a command that merely MENTIONS questions.md still counts: a one-shot tail (no -F), "
         "a -F tail that is not the FIRST stage, work chained after the watcher, another file's name",
         [mon_alone(c) for c in ("tail -6 ~/explainers/questions.md", "tail -n 0 ~/explainers/questions.md",
                                 "gh run watch 1 && tail -F ~/explainers/questions.md",
                                 "tail -F ~/explainers/questions.md | awk '{print}'; gh run watch 1",
                                 "tail -F ~/explainers/questions.md.bak",
                                 "tail -F ~/myexplainers/questions.md",
                                 "tail -F ~/explainers/questions.md | while read l; do gh pr checks 1; done")],
         [["monitor"]] * 7)
    case("⭐ the FIRST stage must be the tail itself, with no chaining token anywhere (r1 Claude F2, `.search` for `.match`)",
         [question_watcher(c) for c in ("echo hi | tail -F ~/explainers/questions.md",
                                        "cat ~/explainers/questions.md | tail -F ~/explainers/questions.md",
                                        "less -F ~/explainers/questions.md")],
         [False] * 3)
    case("⭐ the tail follows exactly ONE file — a second path is another watcher (a CI log) riding along",
         [question_watcher(QB + s) for s in (" /tmp/ci.log", " ~/explainers/questions.md")], [False, False])
    case("⭐ R1: a later stage that is WORK, not a FILTER, is no watcher (r1 Codex R1)",
         [question_watcher(QB + s) for s in (" | gh run watch 123", " | tee /tmp/q.log", " | grep Q | xargs -n1 gh run watch",
                                             " | sh", " | awk '{print}' | bash")],
         [False] * 5)
    case("⭐ R1/F1: an operator other than `|` is no watcher — `|&`, `||`, `;`, `&&`, a background `&`, `&>`, a "
         "redirect in a later stage (r1 Codex R1, Claude F1, F2)",
         [question_watcher(QB + s) for s in (" |& gh run watch 123", " |& cat", " | cat || gh run watch 1",
                                             " | cat ; gh run watch 1", " | cat && gh run watch 1",
                                             " | cat & gh run watch 123 --exit-status", " &", " | cat &> /tmp/x",
                                             " | grep Q > /tmp/x", " 2>/dev/null >/tmp/x", " | grep \\; gh")],
         [False] * 11)
    case("⭐ R2: process substitution is no watcher (r1 Codex R2, Claude F1)",
         [question_watcher(QB + s) for s in (" | cat <(gh run watch 123)", " | cat >(gh run watch 123)",
                                             " | tee >(gh run watch 123)")],
         [False] * 3)
    case("⭐ F2: a SUBSTITUTION outside single quotes is no watcher — `$(`, a backtick, either inside double quotes, "
         "`${`, `<(` inside double quotes (r1 Claude F2)",
         [question_watcher(QB + s) for s in (" | grep $(gh run watch 1)", " | grep `gh run watch 1`",
                                             ' | grep "$(gh run watch 1)"', ' | grep "`gh run watch 1`"',
                                             ' | grep "${X:-y}"', ' | grep "<(x)"')],
         [False] * 6)
    case("⭐ R3: an ESCAPED quote opens no quoted region, and a `'` inside double quotes is literal (r1 Codex R3, Claude F1)",
         [question_watcher(QB + s) for s in (" | echo \\' ; gh run watch 123 # '", " | cat \\' ; gh run watch 123 # '",
                                             " | grep \"it's\" ; gh run watch 1 ; echo \"'\"",
                                             " | grep \\' `gh run watch 1` \\'",
                                             " | grep \"it's\" `gh run watch 1` \"'\"")],
         [False] * 5)
    case("⭐ F2: a single-quoted region ends at the NEXT quote — the greedy strip's analogue",
         [question_watcher(QB + s) for s in (" | grep 'a' `gh run watch 1` 'b'", " | grep 'a' \"$(gh run watch 1)\" 'b'")],
         [False, False])
    case("⭐ F1: a NEWLINE is a separator, so it is no watcher (r1 Codex R3, Claude F1)",
         [question_watcher(QB + s) for s in (" | cat\ngh run watch 123", "\ngh run watch 123", " | grep 'a\nb'")],
         [False] * 3)
    case("⭐ a `#` inside a word is not a comment: the `;` after `a#b` is real",
         [question_watcher(QB + s) for s in (" | grep a#b ; gh run watch 1", " | grep x #; gh run watch 1")], [False, False])
    case("an unbalanced quote is no watcher; neither is anything but a string",
         lambda: [question_watcher(QB + " | grep 'x"), question_watcher(None), question_watcher(["tail"])], [False] * 3)
    case("⭐ a NEW shape is no watcher, so it blocks up to the ceiling (the r2 BOUND, fail-safe): one character of "
         "program text, a bare tail, an extra filter, a relative path",
         [question_watcher(c) for c in (QW_CMD.replace("fflush()", "fflush( )"), "tail -F ~/explainers/questions.md",
                                        QS2 + " | cat", QW_CMD.replace("~/explainers", "explainers"),
                                        QB + " 2>/dev/null | awk '/x/{print $0 \"; |\" > \"/dev/stderr\"; fflush()}'")],
         [False] * 5)
    case("⭐ a template is anchored at the START: work before the watcher is no watcher",
         [question_watcher(p + c) for p, c in (("gh run watch 1; ", QW_CMD), ("echo hi | ", QW_CMD),
                                               ("gh run watch 1 & ", QS2), (" ", QS4))],
         [False] * 4)
    case("⭐ a template is anchored at the END: work after the watcher is no watcher, after a newline too",
         [question_watcher(c + s) for c, s in ((QW_CMD, "; gh run watch 1"), (QS2, " &"), (QS5, "\ngh run watch 1"),
                                               (QS4, "\n"), (QS3, " "))],
         [False] * 5)
    case("⭐ ADJACENT to a real shape: no -F, an N that is not digits, a directory that only ENDS in `explainers`",
         [question_watcher(c) for c in (QW_CMD.replace(" -F", ""), QS2.replace("-n0", "-n0;gh"),
                                        QW_CMD.replace("-n 0", "-n $N"),
                                        QW_CMD.replace("~/explainers", "/srv/repo/myexplainers"))],
         [False] * 4)
    case("⭐ R2-1: a filter's FILE argument reads another source — `| cat FIFO`, awk or grep given a file (r2 Codex R2-1)",
         [question_watcher(c) for c in (QB + " | cat /tmp/ci-events.fifo", QW_CMD + " /tmp/ci-events.fifo",
                                        QS4 + " /tmp/ci.log")],
         [False] * 3)
    case("⭐ R2-2: a split or quoted redirect is no watcher — bash follows a file named `2` (r2 Codex R2-2)",
         [question_watcher(c) for c in (QB + " 2 >&1", QB + " '2'>&1", QW_CMD.replace(" 2>/dev/null", " 2 >/dev/null"),
                                        QW_CMD.replace(" 2>/dev/null", " \"2\">/dev/null"))],
         [False] * 4)
    case("⭐ R2-3: brace or glob expansion turns one path into several (r2 Codex R2-3)",
         [question_watcher(QW_CMD.replace("~/explainers", p)) for p in (
             "/tmp/{questions,ci}/explainers", "/tmp/*/explainers", "/tmp/c?/explainers", "/tmp/[cq]i/explainers",
             "~/{a,b}/explainers")],
         [False] * 5)
    case("⭐ r3 F1: a SECOND file INSIDE the path position — a space, a `$IFS` word-split, a `~user` home — is no watcher "
         "(widening the path's character class must go red)",
         [question_watcher(QW_CMD.replace(a, b)) for a, b in (("~/explainers", "/tmp/ci.log /x/explainers"),
                                                              ("~/explainers", "/tmp/ci.log$IFS/explainers"),
                                                              ("~/", "~root/"))],
         [False] * 3)

    # ── the plan sentinel ──
    case("⭐ a PAUSED sentinel is not mid-work (r1 Claude F1 — the live one had been paused two days)",
         sentinel_armed({"plan": "p", "paused": "waiting on in-flight work"}, "session_1"), False)
    case("⭐ a sentinel armed in ANOTHER session is not mid-work",
         sentinel_armed({"plan": "p", "session": "session_old"}, "session_1"), False)
    case("a sentinel armed in THIS session is",
         sentinel_armed({"plan": "p", "session": "session_1"}, "session_1"), True)
    case("a session that cannot be compared counts — either side unknown",
         (sentinel_armed({"plan": "p"}, "session_1"), sentinel_armed({"plan": "p", "session": "session_1"}, None)),
         (True, True))

    # ── the ceiling ──
    case("⭐ the ceiling is 1.5W while that fits under 90% of the limit, else 90% of it (r1 Codex 2, Claude F2)",
         [ceiling(150_000), ceiling(180_000), ceiling(200_000), ceiling(300_000), ceiling(900_000), ceiling(1_000_000)],
         [(180_000, 200_000), (180_000, 200_000), (180_000, 200_000), (450_000, 1_000_000), (900_000, 1_000_000),
          (900_000, 1_000_000)])
    case("⭐ the ceiling is never above 90% of the limit — a window with no headroom does not raise it (r3 Codex 1)",
         [ceiling(w)[0] <= int(LIMIT_SHARE * ceiling(w)[1]) for w in (190_000, 200_000, 950_000, 1_000_000)], [True] * 4)
    case("⭐ FAILS IF a window with no headroom defers: W = 1M, 950k and 200k allow just below W (r3 Codex 1)",
         [decide("auto", 1_000_000, 999_999, T0, T0 + 1, ["agent"]), decide("auto", 950_000, 949_999, T0, T0 + 1, ["agent"]),
          decide("auto", 200_000, 199_999, T0, T0 + 1, ["plan"]), decide("auto", 200_000, 100_000, T0, T0 + 1, ["plan"])],
         ["allow-ceiling"] * 4)
    case("⭐ a 900k window at 999,999 tokens is past its ceiling — never deferred into the hard limit",
         decide("auto", 900_000, 999_999, T0, T0 + 1, ["plan"]), "allow-ceiling")

    # ── the limit, read from the model (backlog #1118) ──
    case("⭐ #1118: at W 200k a documented 1M model has a 300k ceiling and an older one 180k, two models in one case",
         lambda: [ceiling(200_000, native_limit(m, None)) for m in ("claude-opus-5-6", "claude-haiku-4-5-20251001")],
         [(300_000, 1_000_000), (180_000, 200_000)])
    case("⭐ #1118: the documented 1M ids, a dated one and a [1m] suffix are 1M",
         lambda: [native_limit(m, None) for m in (
             "claude-opus-4-7", "claude-opus-5", "claude-opus-4-10", "claude-sonnet-5-6", "claude-fable-5-2",
             "claude-haiku-5-5-20260901", "claude-sonnet-4-5[1m]", "claude-opus-4-6[1m]", "claude-sonnet-5",
             "claude-fable-5")], [1_000_000] * 10)
    case("⭐ #1118: an older, undocumented, malformed or absent id is NOT 1M — no loose match",
         lambda: [native_limit(m, None) for m in (
             "claude-opus-4-6", "claude-opus-4-20250514", "claude-opus-4-1-20250805", "claude-sonnet-4-5-20250929",
             "claude-sonnet-4-6", "claude-haiku-4-5", "claude-haiku-5-4", "claude-haiku-5-6", "claude-nova-5-1",
             "claude-3-7-sonnet-20250219", "claude-opus-5-6-preview", "my-claude-opus-5-6", "claude-opus-5-6\n",
             "gpt-5[1m]", "claude-opus-5-6[1m]x", "claude-Opus 5.6[1m]", "<synthetic>", "", None, 5)],
         [200_000] * 9 + [None] * 11)
    case("⭐ #1118: CLAUDE_CODE_DISABLE_1M_CONTEXT makes every model 200k, whatever W; unset, empty or a false value does not",
         lambda: ([native_limit(m, v) for m in ("claude-opus-5-6", "claude-opus-5-6[1m]", "m1", None) for v in ("1", "TRUE")],
                  [native_limit("claude-opus-5-6", v) for v in (None, "", "0", "false", "no", " Off ")],
                  ceiling(300_000, native_limit("claude-opus-5-6", "1"))),
         ([200_000] * 8, [1_000_000] * 6, (180_000, 200_000)))

    case("⭐ #1118: decide judges by the model's own limit: at W 200k and 299,999 a 1M model holds, a 200k one does not",
         lambda: [decide("auto", 200_000, 299_999, T0, T0 + 1, ["agent"], n) for n in (1_000_000, 200_000, None)],
         ["block-agent", "allow-ceiling", "allow-ceiling"])

    # ── window ──
    case("the env var decides first", _try(lambda: window("250000", [("local", '{"autoCompactWindow": 300000}')], "m1")), 250000)
    case("modelSettings for THIS model beats the same file's top level",
         _try(lambda: window(None, [("local", '{"autoCompactWindow": 300000, "modelSettings": {"m1": {"autoCompactWindow": 400000}}}')], "m1")),
         400000)
    case("another model's modelSettings does not apply",
         _try(lambda: window(None, [("u", '{"modelSettings": {"m9": {"autoCompactWindow": 400000}}, "autoCompactWindow": 200000}')], "m1")),
         200000)
    case("an absent file is skipped; the first file that sets it decides",
         _try(lambda: window(None, [("local", None), ("proj", '{"hooks": {}}'), ("user", '{"autoCompactWindow": 500000}')], "m1")), 500000)
    case("⭐ CANNOT RUN: a higher file that does not parse", _try(lambda: window(None, [("local", "{oops"), ("user", '{"autoCompactWindow": 300000}')], "m1")),
         "CannotRun")
    case("CANNOT RUN: a value out of range", _try(lambda: window(None, [("local", '{"autoCompactWindow": 5000}')], "m1")), "CannotRun")
    case("CANNOT RUN: nothing sets it", _try(lambda: window(None, [("local", "{}")], "m1")), "CannotRun")
    case("no known model reads the top-level key",
         _try(lambda: window(None, [("u", '{"modelSettings": {"m1": {"autoCompactWindow": 400000}}, "autoCompactWindow": 350000}')], None)),
         350000)
    case("CANNOT RUN: a non-integer env var", _try(lambda: window("lots", [], "m2")), "CannotRun")

    # ── decide ──
    case("allow-manual whatever the signals", decide("manual", 300_000, 100, T0, T0, ["plan"]), "allow-manual")
    case("⭐ FAILS IF a compaction runs below 1.5W, sentinel present, transcript < 5 min: it BLOCKS",
         decide("auto", 300_000, 449_999, T0, T0 + IDLE_S - 1, ["plan"]), "block-plan")
    case("⭐ FAILS IF a stale sentinel delays past the ceiling: at 1.5W it ALLOWS",
         decide("auto", 300_000, 450_000, T0 + 50, T0 + 51, ["plan", "agent"]), "allow-ceiling")
    case("⭐ FAILS IF an idle compaction is blocked: 5 min idle ALLOWS despite signals",
         decide("auto", 300_000, 280_000, T0 - 40, T0 - 40 + IDLE_S, ["plan"]), "allow-idle")
    case("no signal at a boundary allows", decide("auto", 300_000, 280_000, T0, T0 + 3, []), "allow-no-signal")
    case("an unreadable last event fails OPEN", decide("auto", 200_000, 180_000, None, T0 + 3, ["plan"]), "allow-cannot-run")
    case("iso_epoch reads a Z stamp", iso_epoch("2027-01-15T08:00:00.500Z"), 1800000000.5)
    case("iso_epoch: not a stamp is None", (iso_epoch("yesterday"), iso_epoch(None)), (None, None))

    # ── the hook end to end (a real tree: transcript, settings, sentinel, snapshot stub) ──
    def world(lines, settings='{"autoCompactWindow": 300000}', armed=True, trigger="auto", sentinel="plan: x\n"):
        d = Path(tempfile.mkdtemp(prefix="cb-")).resolve()
        (d / ".git").mkdir()
        (d / ".claude").mkdir()
        if settings is not None:
            (d / ".claude/settings.local.json").write_text(settings)
        if armed:
            (d / ".claude/executing-plan").write_text(sentinel)
        (d / "t.jsonl").write_text("\n".join(lines) + "\n")
        snap = d / "snap.sh"
        snap.write_text('cat > "$(dirname "$0")/snap.got"; echo SNAPPED\n')
        payload = json.dumps({"trigger": trigger, "transcript_path": str(d / "t.jsonl"), "cwd": str(d),
                              "session_id": "s1"})
        return d, payload, snap

    def run(lines, now, env=None, **kw):
        d, payload, snap = world(lines, **kw)
        out, where = hook(payload, {"CLAUDE_PROJECT_DIR": str(d), **(env or {})}, d / "home", now, snap)
        log = [json.loads(x) for x in (d / ".claude" / LOG_NAME).read_text().splitlines()]
        return out, log[-1], (d / "snap.got").exists(), where == d / ".claude" / LOG_NAME

    def decision(out):
        return json.loads(out).get("decision") if out.startswith("{") else out

    def run_case(lines, now, pick, **kw):
        return lambda: pick(*run(lines, now, **kw))

    case("⭐ hook: sentinel + young transcript + below ceiling prints a BLOCK decision and takes no snapshot",
         run_case([asst(T0, 270_000)], T0 + 60, lambda out, rec, snapped, _: (decision(out), rec["verdict"], snapped)),
         ("block", "block-plan", False))
    case("⭐ hook: idle allows, runs the snapshot with the payload, logs allow-idle in the main checkout",
         run_case([asst(T0, 270_000)], T0 + IDLE_S + 1, lambda out, rec, snapped, logged: (out, rec["verdict"], snapped, logged)),
         ("SNAPPED\n", "allow-idle", True, True))
    case("⭐ hook: a stale sentinel past the ceiling allows",
         run_case([asst(T0, 460_000)], T0 + 60, lambda out, rec, *_: (out, rec["verdict"], rec["ceiling"])),
         ("SNAPPED\n", "allow-ceiling", 450_000))
    case("⭐ hook: unreadable settings FAIL OPEN — allow, snapshot, CANNOT RUN logged with its reason",
         run_case([asst(T0, 270_000)], T0 + 60, lambda out, rec, snapped, _: (
             out, rec["verdict"], "does not parse" in rec.get("cannot_run", "")), settings="{not json"),
         ("SNAPPED\n", "allow-cannot-run", True))
    case("⭐ hook: a PAUSED sentinel does not block — the live shape, paused for two days",
         run_case([asst(T0, 270_000)], T0 + 60, lambda out, rec, *_: (out, rec["verdict"]),
                  sentinel="plan: .claude/plans/x.md\narmed: 2026-10-30T05:16:54-07:00\nsession: session_1\n"
                           "paused: waiting on in-flight work\npaused_unticked: 3\n", env={"CLAUDE_CODE_BRIDGE_SESSION_ID": "session_1"}),
         ("SNAPPED\n", "allow-no-signal"))
    case("⭐ hook: a sentinel from ANOTHER session does not block",
         run_case([asst(T0, 270_000)], T0 + 60, lambda out, rec, *_: rec["verdict"],
                  sentinel="plan: p\nsession: session_old\n", env={"CLAUDE_CODE_BRIDGE_SESSION_ID": "session_1"}),
         "allow-no-signal")
    case("⭐ hook: a tool result arriving NOW is not idle, though the call was 10 min ago (r1 Codex 4)",
         run_case([asst(T0, 270_000, uses=[("tB", "Bash", {})]), result(T0 + 600, "tB", "ok")], T0 + 610,
                  lambda out, rec, snapped, _: (decision(out), rec["verdict"], snapped)),
         ("block", "block-plan", False))
    case("⭐ hook: a record that does not parse FAILS OPEN, with the count (r1 Codex 5)",
         run_case([asst(T0, 270_000), "not json"], T0 + 60, lambda out, rec, *_: (out, rec["verdict"], rec.get("cannot_run"))),
         ("SNAPPED\n", "allow-cannot-run", "CannotRun: 1 transcript record(s) in the tail are not JSON objects"))
    case("hook: undecodable snapshot output is passed through, not raised (it ran the snapshot TWICE, r1 Codex)",
         lambda: (lambda d, payload, snap: (snap.write_text("printf '\\377ok'\n"),
                                            hook(payload, {"CLAUDE_PROJECT_DIR": str(d)}, d, T0 + IDLE_S + 1, snap)[0])[1])(
             *world([asst(T0, 270_000)])), "\ufffdok")
    case("hook: a manual trigger allows and logs allow-manual",
         run_case([asst(T0, 270_000)], T0 + 60, lambda out, rec, *_: (out, rec["verdict"]), trigger="manual"),
         ("SNAPPED\n", "allow-manual"))

    def in_worktree():
        d, payload, snap = world([asst(T0, 270_000)], armed=False)
        wt = d / "wt"
        (d / ".git" / "worktrees" / "w1").mkdir(parents=True)
        (d / ".git" / "worktrees" / "w1" / "commondir").write_text("../..\n")
        wt.mkdir()
        (wt / ".git").write_text(f"gitdir: {d}/.git/worktrees/w1\n")
        (wt / ".claude").mkdir()
        (wt / ".claude/executing-plan").write_text("plan: y\n")
        out, where = hook(json.dumps({**json.loads(payload), "cwd": str(wt / "sub")}), {"CLAUDE_PROJECT_DIR": str(d)},
                          d / "home", T0 + 60, snap)
        return decision(out), where == d / ".claude" / LOG_NAME
    case("hook: a plan armed in the session's WORKTREE blocks, and the log goes to the MAIN checkout",
         in_worktree, ("block", True))

    def main_plan_only():
        d, payload, snap = world([asst(T0, 270_000)])
        wt = d / "wt"
        (d / ".git" / "worktrees" / "w1").mkdir(parents=True)
        (d / ".git" / "worktrees" / "w1" / "commondir").write_text("../..\n")
        wt.mkdir()
        (wt / ".git").write_text(f"gitdir: {d}/.git/worktrees/w1\n")
        out, _ = hook(json.dumps({**json.loads(payload), "cwd": str(wt)}), {"CLAUDE_PROJECT_DIR": str(d)}, d, T0 + 60, snap)
        return out
    case("⭐ hook: the PROJECT dir's plan is not a worktree session's (r1 Claude F1 — teammates read the coordinator's)",
         main_plan_only, "SNAPPED\n")
    case("⭐ log_path: a non-string cwd falls back to `.`, never raises (r1 Claude F6)",
         lambda: log_path(json.dumps({"cwd": 5}), {}) == log_path("{}", {}), True)
    case("log_path: a cwd in no checkout falls back to the project dir's",
         (lambda d: log_path(json.dumps({"cwd": "/"}), {"CLAUDE_PROJECT_DIR": str(d)}) == d / ".claude" / LOG_NAME)(
             world([asst(T0)])[0]), True)

    def fifo(kind):
        """A FIFO with no peer where the hook opens a file; a blocking open would hang, so it runs in a thread and
        the peer is opened after 2 s to release it — the case reports `hung`, never hangs the suite."""
        import threading
        d, payload, snap = world([asst(T0, 270_000)], armed=False)
        f = d / "t.jsonl" if kind == "transcript" else d / ".claude" / LOG_NAME
        f.unlink(missing_ok=True)
        os.mkfifo(f)
        got = []
        th = threading.Thread(target=lambda: got.append(hook(payload, {"CLAUDE_PROJECT_DIR": str(d)}, d, T0 + 60, snap)),
                              daemon=True)
        th.start()
        th.join(2)
        if th.is_alive():
            os.close(os.open(f, (os.O_WRONLY if kind == "transcript" else os.O_RDONLY) | os.O_NONBLOCK))
            th.join(2)
            return "hung"
        return got[0][0], got[0][1]
    case("⭐ hook: a FIFO at the transcript is refused at once — allowed, snapshot taken (r1 Codex 6)",
         lambda: fifo("transcript")[0], "SNAPPED\n")
    def log_unwritable():
        d, payload, snap = world([asst(T0, 270_000)])
        (d / ".claude" / LOG_NAME).mkdir()   # opening a directory for writing raises OSError
        out, where = hook(payload, {"CLAUDE_PROJECT_DIR": str(d)}, d / "home", T0 + 60, snap)
        return out, where, (d / "snap.got").exists()
    case("⭐ FAILS IF a log error changes the decision: an armed plan and an unwritable log still ALLOW, one snapshot (r3 Codex 2)",
         log_unwritable, ("SNAPPED\n", None, True))
    case("⭐ hook: a FIFO at the log is refused at once — the log is NOT written, compaction still allowed",
         lambda: fifo("log"), ("SNAPPED\n", None))

    def from_home():
        d, payload, snap = world([asst(T0, 270_000)], settings=None)
        h = d / "user-home"
        (h / ".claude").mkdir(parents=True)
        (h / ".claude/settings.json").write_text('{"modelSettings": {"m1": {"autoCompactWindow": 150000}}}')
        out, where = hook(payload, {}, h, T0 + 60, snap)
        rec = json.loads((d / ".claude" / LOG_NAME).read_text())
        return out, rec["ceiling"], rec["limit"], rec["ceiling_by"]
    case("hook: with no project dir in env, W comes from the HOME settings — 150k's ceiling is the 200k limit's 180k",
         from_home, ("SNAPPED\n", 180_000, 200_000, "limit"))

    def no_headroom():
        d, payload, snap = world([asst(T0, 270_000)], settings='{"autoCompactWindow": 200000}', armed=False)
        out, where = hook(payload, {"CLAUDE_PROJECT_DIR": str(d)}, d / "home", T0 + 60, snap)
        rec = json.loads(where.read_text())
        return rec["verdict"], rec["ceiling"], rec["ceiling_by"]
    case("⭐ hook: a ceiling with no room above W is logged `no-headroom`, so --summary can exclude it (r2 Claude R2-3)",
         no_headroom, ("allow-ceiling", 180_000, "no-headroom"))

    def nested_repo():
        d, payload, snap = world([asst(T0, 270_000)])
        n = d / ".remember"
        (n / ".git").mkdir(parents=True)
        out, where = hook(json.dumps({**json.loads(payload), "cwd": str(n)}), {"CLAUDE_PROJECT_DIR": str(d)}, d / "home",
                          T0 + 60, snap)
        return decision(out), where == d / ".claude" / LOG_NAME, (n / ".claude").exists()
    case("⭐ hook: a cwd in a NESTED repo (.remember) still sees the project's plan, and the log stays out of it (r2 Claude R2-2)",
         nested_repo, ("block", True, False))

    def no_snapshot():
        d, payload, snap = world([asst(T0, 270_000)], armed=False)
        out, where = hook(payload, {"CLAUDE_PROJECT_DIR": str(d), ENV_W: "abc"}, d, T0 + 60, d / "no-such-snapshot.sh")
        return out, json.loads(where.read_text())["verdict"]
    case("hook: an ALLOW whose snapshot cannot run still prints no decision", no_snapshot, ("", "allow-cannot-run"))

    def unread_stdin():
        d, payload, snap = world([asst(T0, 270_000)])
        out, where = hook(json.dumps({"trigger": "auto", "cwd": str(d), "cannot_run": "stdin not closed within 2.0s"}),
                          {"CLAUDE_PROJECT_DIR": str(d)}, d, T0 + 61, snap)
        rec = json.loads(where.read_text())
        return out, rec["verdict"], rec["cannot_run"]
    case("hook: a payload that could not be read FAILS OPEN and logs WHY", unread_stdin,
         ("SNAPPED\n", "allow-cannot-run", "CannotRun: the payload could not be read: stdin not closed within 2.0s"))
    case("summary: an empty log says nothing was allowed", summary(""), "no auto compaction has been allowed yet")
    case("summary: counts, and the share the ceiling forced",
         summary('{"verdict": "allow-ceiling"}\n{"verdict": "block-plan"}\n{"verdict": "allow-idle"}\nx\n'),
         "allow-ceiling: 1\nallow-idle: 1\nblock-plan: 1\nunparseable: 1\nceiling forced 1 of 2 allowed auto compactions")

    d, payload, snap = world([asst(T0, 270_000)])
    rc, printed = _drive_main(payload, {"CLAUDE_PROJECT_DIR": str(d), "HOME": str(d)}, T0 + 30, snap)
    case("main --hook: reads the payload from stdin, prints the BLOCK decision, exits 0",
         (rc, decision(printed)), (0, "block"))

    def offers(rows, env=None, w=200_000, after=(), sizes=None, home=None, **extra):
        """Each (model, ctx) offered at W with an agent running, through main(): stdin, a transcript file (that row,
        then the lines of `after`) and the scratch HOME's settings. -> [(rc, the decision or the snapshot's word, verdict, ceiling, ceiling_by)];
        the logged size of each goes to `sizes`."""
        got = []
        for model, ctx in rows:
            d, payload, snap = world([asst(T0, ctx, model=model, uses=[A]), *after], settings=None, armed=False)
            (d / "home/.claude").mkdir(parents=True)
            (d / "home/.claude/settings.json").write_text(json.dumps(home or {"autoCompactWindow": w}))
            rc, out = _drive_main(json.dumps({**json.loads(payload), **extra}),
                                  {"CLAUDE_PROJECT_DIR": str(d), "HOME": str(d / "home"), **(env or {})}, T0 + 30, snap)
            rec = json.loads((d / ".claude" / LOG_NAME).read_text())
            got.append((rc, decision(out), rec["verdict"], rec["ceiling"], rec["ceiling_by"]))
            if sizes is not None:
                sizes.append(rec["ctx"])
        return got
    HELD, FORCED = (0, "block", "block-agent", 300_000, "1.5W"), (0, "SNAPPED\n", "allow-ceiling", 300_000, "1.5W")
    NO_ROOM = (0, "SNAPPED\n", "allow-ceiling", 180_000, "no-headroom")
    case("⭐ #1118 main --hook: W 200k, an agent running — a 1M model is held at 299,999 and forced at exactly 300,000; "
         "an older and an unknown model are never held",
         lambda: offers([("claude-opus-5-6", 299_999), ("claude-opus-5-6", 300_000), ("claude-haiku-4-5-20251001", 199_000),
                         ("m1", 199_000)]), [HELD, FORCED, NO_ROOM, NO_ROOM])
    case("⭐ #1118 main --hook: CLAUDE_CODE_DISABLE_1M_CONTEXT in the hook's environment holds nothing on a 1M model",
         lambda: offers([("claude-opus-5-6", 199_000)], env={ENV_NO_1M: "1"}), [NO_ROOM])
    case("⭐ #1118 main --hook: a SUBAGENT's offer (agent_id) is not judged by its parent's model; a blank agent_id is the main agent",
         lambda: offers([("claude-opus-5-6", 199_000)], agent_id="aq1") + offers([("claude-opus-5-6", 199_000)], agent_id=" ")
         + offers([("claude-opus-5-6", 199_000)], agent_type="builder"), [NO_ROOM, HELD, HELD])
    HELD_450 = (0, "block", "block-agent", 450_000, "1.5W")
    case("⭐ #1118 main --hook: W 300k — a 200k model is never held; a 1M model, and an id no rule can parse, are held to 450k",
         lambda: offers([("claude-haiku-4-5-20251001", 199_000), ("claude-opus-4-6", 199_000), ("claude-opus-5-6", 199_000),
                         ("m1", 199_000)], w=300_000), [NO_ROOM, NO_ROOM, HELD_450, HELD_450])
    CMD = "<command-name>/model</command-name>\n            <command-message>model</command-message>"
    SET = "<local-command-stdout>Set model to `Haiku 4.5` and saved as your default for new sessions</local-command-stdout>"
    SAID = note(T0 + 20, "go on")
    BIG = [("claude-opus-5-6", 250_000)]
    OLD, NEW = "claude-haiku-4-5", "claude-fable-5-2"   # a 200k model and another 1M one

    def notice(model, kind="model", **more):
        return json.dumps({"type": "attachment", "timestamp": stamp(T0 + 5), **more,
                           "attachment": {"type": kind, "identity": {"modelId": model}}})
    case("⭐ #1118 main --hook: the model is the one the LAST naming row names — a model notice after a reply, a reply after a notice",
         lambda: [offers([first], after=[*rows, SAID])[0] for first, rows in (
             (BIG[0], [notice(OLD)]), (BIG[0], [notice(NEW)]), ((OLD, 199_000), [notice(NEW)]),
             (BIG[0], [notice(OLD), asst(T0 + 6, 250_000, model=NEW)]), (BIG[0], [notice(NEW), asst(T0 + 6, 199_000, model=OLD)]))],
         [NO_ROOM, HELD, HELD, HELD, NO_ROOM])
    case("⭐ #1118 main --hook: what is no model notice names nothing — another attachment, no id, a sidechain row, the text of /model",
         lambda: [offers(BIG, after=[row, SAID])[0] for row in (
             notice(OLD, kind="queued_command"), notice(None), notice([OLD]), notice(""), notice(OLD, isSidechain=True),
             json.dumps({"type": "attachment", "timestamp": stamp(T0 + 5), "attachment": {"type": "model", "identity": OLD}}),
             note(T0 + 5, CMD), note(T0 + 5, SET), result(T0 + 5, "tB", SET))], [HELD] * 9)

    def unnamed(model, ctx=301_000):
        row = json.loads(asst(T0 + 25, ctx))
        row["message"].pop("model", None)
        row["message"].update({} if model is None else {"model": model})
        return json.dumps(row)

    def unnamed_reply():
        sizes = []
        return [offers(BIG, after=[unnamed(m)], sizes=sizes)[0] for m in (None, "", [OLD])], sizes
    case("⭐ #1118 main --hook: a reply that names no model (absent, empty, a list) gives its size and keeps the model",
         unnamed_reply, ([FORCED] * 3, [301_000] * 3))

    def not_a_call():
        sizes, mark = [], lambda **keys: json.dumps({**json.loads(asst(T0 + 25, 10, model="<synthetic>")), **keys})
        rows = (mark(isApiErrorMessage=False, closesQuietTurn=True), mark(isApiErrorMessage=True, error="rate_limit"), mark())
        own = {"modelSettings": {"claude-opus-5-6": {"autoCompactWindow": 200_000}}}
        got = [offers(BIG, after=[row, SAID], sizes=sizes)[0] for row in rows]
        got += offers([("claude-opus-5-6", 300_000)], after=[rows[0]], sizes=sizes) + offers(BIG, after=[rows[0]], sizes=sizes, home=own)
        return got, sizes
    case("⭐ #1118 main --hook: a `<synthetic>` row gives nothing, however it is marked — the size, the model and its own setting stay",
         not_a_call, ([HELD] * 3 + [FORCED, HELD], [250_000] * 3 + [300_000, 250_000]))
    case("#1124 main --hook: W 300k — a model notice naming `<synthetic>` after a 200k model's reply names nothing; one naming a 1M "
         "model is read",
         lambda: offers([(OLD, 199_000)], w=300_000, after=[notice("<synthetic>"), SAID])
         + offers([(OLD, 199_000)], w=300_000, after=[notice(NEW), SAID]), [NO_ROOM, HELD_450])

    def not_a_reply():
        sizes = []
        rows = [json.dumps({**json.loads(asst(T0 + 25, 301_000, model=OLD)), "type": t}) for t in ("user", "system", "assistant")]
        return [offers(BIG, after=[row, SAID], sizes=sizes)[0][2:] for row in rows], sizes
    case("#1124 main --hook: a row of another type that carries a usage and a model gives neither; the same row as a reply gives both",
         not_a_reply, ([HELD[2:]] * 2 + [("allow-ceiling", 180_000, "no-headroom")], [250_000] * 2 + [301_000]))

    print(f"\n{ok}/{ok + fail} self-test cases passed")
    return 0 if fail == 0 else 1


def _drive_main(payload: str, env: dict, now: float, snap: Path) -> tuple[object, str]:
    """ONE call site for main(): the payload through a real pipe, stdout captured. A raise is returned, not thrown,
    so a mutant that crashes `main` still reaches its named `[FAIL]` line."""
    import contextlib
    import io
    buf = io.StringIO()
    rfd, wfd = os.pipe()
    try:
        os.write(wfd, payload.encode())
        os.close(wfd)
        with contextlib.redirect_stdout(buf):
            return main(["--hook"], env, rfd, now, snap), buf.getvalue()
    except Exception as exc:  # noqa: BLE001 - the raise IS the observation
        return f"raised {type(exc).__name__}: {exc}", buf.getvalue()
    finally:
        os.close(rfd)


def _try(thunk, catch: type = CannotRun):
    try:
        return thunk()
    except catch as exc:
        return "CannotRun" if isinstance(exc, CannotRun) else f"raised {type(exc).__name__}: {exc}"


if __name__ == "__main__":
    sys.exit(_self_test() if "--self-test" in sys.argv else main())
