#!/usr/bin/env python3
"""Refuse the orchestrator's stop when NOTHING is running (the idle-stop guard).

WHY THIS EXISTS. On 2026-11-16 at 02:24 and again at 02:29 the orchestrator ended a turn saying it was "starting
backlog #657 now" with nothing launched; the owner found it at 02:50 ("have you actually started working or just
said you are starting"). Every earlier guard read what the assistant WROTE, and backlog #48 discarded one as
"satisfiable by rewording while still doing nothing". This one reads STATE: it asks whether anything is running.

THE DECISION, for a Stop payload (the first that applies wins):

    NOT CHECKED  the payload is not a JSON object — `stop_hook_active` cannot be read, so a block could loop: the
                 stop is ALLOWED and said (exit 1). The ONLY way an unread input allows.
    allow        `stop_hook_active` is true — this stop follows a block already (no loops)
    allow        the payload has a non-empty top-level `agent_id`: a subagent's stop, not the orchestrator's
    allow        a usage stop: the weekly pace is REFUSE (`check-usage-pace.evaluate`, the one owner of that
                 line) or the five-hour block is at its 100% limit
    BLOCK        (watch, backlog #848) a LIVE background AGENT is listed (`type` subagent or teammate), and an
                 in-flight builder of the ledger has no FRESH watchdog HEARTBEAT naming its worktree's realpath
                 exactly — or the ledger could not be read whole (whatever any heartbeat says). The message says
                 each fact, then one constant remedy (`watch_message`, `WATCH_DO`).
    allow        (a) the harness lists a background task whose status is LIVE (`background_tasks`)
    allow        (c) an open PR of this repo has a check that has STARTED and not finished (`gh pr list`)
    BLOCK        otherwise — and a signal that could NOT be read is "otherwise": the reason names it

⛔ AN ALLOW READS ONLY STATE THE STOPPING AGENT DID NOT AUTHOR (Phase 6, 2026-11-16, option D:
`docs/reviews/architecture-review-2026-11-16-idle-stop-guard.md`). Two exceptions that read the agent's own account
were REMOVED: a pause marker `.claude/paused` (one `touch` the agent may run excused every stop for 24 h, and the
refusal named the command) and "the last tool call was an AskUserQuestion" (a parser of agent-influenced
transcript text, which thrashed for two rounds). `main()` does not open `transcript_path` at all, and no file in
the checkout pauses this guard. ⟳ backlog #750: every decision is APPENDED to `~/.claude/idle-stop-log.jsonl`
(the rule that decided, and for allow (a) the live entries that excused the stop) — WRITTEN, NEVER READ, so the
log cannot change a verdict; a failed write is reported on stderr and the verdict stands. This is the repository's existing practice — a harness cannot read a cause from
a child's text — applied here. Each removed exception saved ONE refusal on its honest path and nothing else:
  THE CONTINUATION IS THE OUT. If the owner told the agent to stop, or only the owner can act (a card they
rejected, a decision that is theirs), the stop is refused once, the agent says so in one line quoting them, and
that continuation arrives with `stop_hook_active` and passes. That is the intended pause mechanism — never silent,
never durable. A silent multi-turn pause, if one is ever wanted, belongs with `begin-plan.py --pause` (backlog #99).

NO EVIDENCE IS NOT WORK (r1 XM4 — reversed from the first build, which allowed). When `gh` cannot answer, the
payload has no `background_tasks`, the stop is BLOCKED once and the reason names
what could not be read. This cannot wedge: the continuation arrives with `stop_hook_active` and passes. Only a
payload that is not an object, or a crash of this checker (the launcher maps any exit but 2 to 1), still allows —
so every parse of outside input catches EVERY exception (r2 XM3/XM4: a 200,000-deep record raises RecursionError,
not ValueError).

HOW (a) IS OBSERVED — MEASURED, not assumed. Claude Code 2.1.322's Stop schema (read from the binary) carries
`background_tasks`: "In-flight background work (running/pending + backgrounded) registered in this session ...
Empty array when nothing is in flight", each entry {id, type: shell|subagent|monitor|workflow, status, ...}.
Captured 2026-11-16 from a throwaway `claude -p` with a marker Stop hook: with `sleep 40` in the background the
payload carried `[{"id": "bwgmext70", "type": "shell", "status": "running", ...}]`; after it finished, `[]`.
So (a) is the harness's own list — no process table or `tasks/*.output` scan. Only an explicit LIVE status
(`running`, `pending`) counts; a missing, unknown or finished one is not running work. The payload's
`session_crons` are NOT counted: a recurring daily wake is always scheduled (the 02:24 turn had `e7eb68e8`), so
counting it would make this guard allow every stop.
  A FINISHED AGENT LEAVES THE LIST — IN HEADLESS MODE ONLY (r1 CM3, measured 2026-11-16 05:07, Claude Code
2.1.323, `claude -p` with agent teams on): a named background Agent was `{"type": "subagent", "status":
"running"}` in its own SubagentStop payload, and the session's Stop payload 49 s later carried
`background_tasks: []`.
  ⟳ AN INTERACTIVE SESSION'S AGENTS NEVER LEAVE IT (backlog #848, measured 2026-12-06 from this hook's own log,
`~/.claude/idle-stop-log.jsonl`): each agent is `{"type": "teammate", "status": "running"}` whether it is
building, idle or finished hours ago — the 13:45 allow listed 89 of them, and the rotated log holds 17,025 such
observations over 269 decisions. So (a) is satisfied by ANY teammate, forever: at 13:44 it excused a stop while a
builder sat idle for 5 h 26 min, waiting to "be woken" by a file. The payload cannot tell an idle agent from a
working one, so the watch rule reads evidence the hook CAN read — the in-flight ledger's declared worktrees
(uncommitted changes, or a change in the last 30 min: `agent-watchdog.inflight_builders`) — and demands a
watcher that WILL wake the session. ⟳ r1 (`docs/reviews/coordinator/fix-848-stop-needs-agent-watch-r1-
coordinator.md`): the watcher is no longer read from a background shell's COMMAND TEXT (a `printf` of it passed,
`build-x-r2` covered `build-x` by prefix, `--from-ledger` was taken to cover builders it never read, and a 1440-
minute watchdog counted). Each running `agent-watchdog.py` REWRITES a heartbeat `<git common dir>/agent-watchdog/
<pid>.json` at every poll — {pid, quiet_min, watches: realpaths, updated_at} — and a builder is covered only by a
heartbeat that is FRESH (within agent-watchdog's BEAT_FRESH_S = 3 polls, 180 s), whose `<pid>.lock` beside it is
HELD (⟳ Phase 6: the watchdog holds an exclusive flock on it for its life; the kernel drops it when the watchdog
dies), whose window is at most QUIET_MIN (30 min), whose pid is ALIVE (⟳ backlog #865 r2 H1, `_pid_alive`: the
probe cannot tell the owner's lock from a sweeper's, which `sweep_beats` holds on a dead watchdog's pair while it
re-checks it), and whose `watches` holds the builder's realpath EXACTLY. `fresh_watches`' own docstring is the full
rule; this sentence is a summary of it (backlog #874 L5). The lock and the pid answer "alive"; updated_at answers
"polling"; watches answers "watching what". No fact about a process is read from text. A `--from-ledger` watchdog
re-reads the ledger every poll, so a builder declared after it armed is named in its next heartbeat. The ledger is
read ONLY when an agent is live, and only to BLOCK; a heartbeat only lifts the watch rule's block, never buys an
allow past (a)/(c), so neither agent-written file can excuse a stop (option D holds).

THERE IS NO (b) — THE BUILDER-WORKTREE RECENCY SIGNAL WAS REMOVED (r4 XB1, 2026-11-16:
`docs/reviews/coordinator/idle-stop-guard-r4-coordinator.md`). It allowed a stop when a file under
`.claude/worktrees/*` had changed in the last ten minutes. A write is evidence that work HAPPENED, never that it IS
happening: Codex's fixture — a builder that FINISHED 120 s ago, nothing in `background_tasks`, CI idle, "Now starting
backlog #657." — exited 0, which is the incident itself. No window separates "last write" from "finished", so it
was removed rather than narrowed. Nothing is lost: (a) already lists a builder while it runs (measured above, r1
CM3), and a builder (a) does not list is one that finished or one another session owns. The labels (a) and (c)
are kept so the review history still reads; it also dissolved backlog #664 (one `touch` allowed a stop).

THE SIGNALS COST: (a) nothing (the payload); (c) one `gh` call, ~0.6 s, bounded by GH_TIMEOUT_S, and only made
when (a) found nothing; (watch) one ledger read and a `git status` + walk per declared worktree that exists,
only when an agent is live — 0.58 s over the real ledger on 2026-12-06, bounded by ONE deadline (r1 H4) started
at `main()`'s first line. The ledger pass ends 3.5 s after it (LEDGER_BUDGET_S less BEAT_RESERVE_S, both
agent-watchdog's): main-checkout discovery (each git call gets only the time left, never session-state's 21 s), every
`git status` and every walk (checked inside it). Past it, discovery is a problem and every builder left is NOT
MEASURED — the stop BLOCKS once (continuation passes). The heartbeat read (r2 H2) ends at 4 s: a capped scan,
non-blocking reads, and one non-blocking lock probe per heartbeat. The 0.5 s between them is what a slow ledger pass
leaves for the heartbeats (backlog #1128). When a builder needs a watchdog, a heartbeat folder that cannot be listed,
or a deadline that passes before all are read, BLOCKS too, and the refusal says NOT READ with the reason.
Worst case 4 s + 1 s DRAIN + GH_TIMEOUT_S 3 s = 8 s, under the Stop hook's 10 s (`.claude/settings.json`). The transcript is never opened, so a FIFO
named as `transcript_path` cannot hold the hook.

⚠ BOUNDS, stated.
  * AN HONEST "NOTHING IS LEFT" IS BLOCKED ONCE — by design (r1 XM5, declined). A reply to the owner's "what is
    the status?", or "everything is finished and merged", with nothing in flight is an idle stop by this rule:
    with the owner away, the next action is the next work item. `stop_hook_active` lets the second stop through,
    so it costs one continuation, never a wedge. The 02:24 turn WAS such a reply — which is why no prose filter
    narrows the rule, and why a question in prose is not an exception either.
  * ONE NUDGE, NOT A LOCK. The stop after ANY Stop hook's block arrives with `stop_hook_active` and is not judged:
    a turn that repeats the idle stop on its continuation gets through, and a block by a SIBLING Stop hook
    (`block-idle-stop.sh`) spends this guard's one judgment of that turn too.
  * (c) counts a started check on ANY open PR of this repo, including one this session did not push; a commit
    status stuck in `PENDING` keeps (c) on for as long as its PR is open.
  * A background job that only WAITS (a poller, a `sleep` loop) counts as running: it will wake the session.
  * THE USAGE CACHE CAN STILL BE FORGED: it is a file the agent can write (backlog #665). That requires faking a
    usage stop, not declaring a wait.
  * (a) still over-ALLOWS for an agent the ledger does not declare with a worktree: an interactive teammate
    stays `running` forever (above), so an UNREGISTERED idle builder still excuses a stop. Registering every
    builder with `session-state.py --add --worktree` is what lets the watch rule see it.
  * (watch) a ledger entry whose worktree is dirty but whose builder FINISHED (or belongs to another session)
    blocks once per turn until a watchdog is armed or the entry is closed (`--done`); the block names it.
  * (watch) a heartbeat is a file in the git dir, and it covers only while the `<pid>.lock` beside it is HELD
    (Phase 6) — so a crashed watchdog's heartbeat, or one naming a reused pid, covers nothing. The threat is
    accident, not an adversary: a process of this user that deliberately holds a lock and writes a heartbeat is
    counted (forgery, like the usage cache's, backlog #665), and a holder alive but not polling covers until its
    heartbeat is BEAT_FRESH_S old. Another session's watchdog of the same repository covers this session's builder
    too — it will wake THAT session.
  * (watch) r2 M1: a ledger entry that declares NO worktree is a builder only when a LIVE agent bears its id (a
    teammate's name before `@`, or an entry's `name`): then the stop BLOCKS once naming it NOT WATCHABLE and the
    repair (`session-state.py --set-worktree`) — it is not merely "uncovered", because no watchdog CAN cover it.
    A subagent's random id matches no entry, so a worktree-less subagent builder is not seen.
  * (watch) backlog #1128: a pass that takes from 3.5 to 4 s now refuses a stop it used to allow: an entry it did not
    reach is NOT MEASURED, though it may be clean and quiet.
  * (watch) one directory listing already begun is not cut off, so the pass can end late: 0.36 s measured for 200,000
    entries, inside the 0.5 s kept for the heartbeats.
  * (watch) ONE heartbeat file that is there and cannot be opened or parsed, and any past the first BEAT_MAX_FILES
    entries of the folder, cover nothing and are not named: the refusal then says that no heartbeat that counts names
    the builder.
  * (watch) a DIRTY worktree untouched for STALE_DIRTY_S (24 h, agent-watchdog) is abandoned, not in flight (r1
    M2): a builder held longer than a day by a wait is not seen.

    python3 scripts/check-idle-stop.py --hook < payload.json
    python3 scripts/check-idle-stop.py --self-test  # 118 cases

EXIT CODES: `--hook` 0 = allowed (silent) · 2 = BLOCKED (the reason on stderr, which Claude reads) · 1 = allowed,
NOT CHECKED (the warning on stderr, which the human reads).

FAILS IF: a stop with no LIVE background task, no started CI check and no usage stop is ALLOWED on its first
attempt — including when a signal could not be read, and whatever a marker file, the transcript or a file in a
builder worktree says; or a stop with any one of those is BLOCKED — EXCEPT (backlog #848) that a stop with a
live background agent and an in-flight ledger builder that no fresh watchdog heartbeat names exactly (or a
ledger that could not be read whole) must be BLOCKED on its first attempt, and is the failure if it is allowed.
"""
from __future__ import annotations

import importlib.util
import json
import os
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
GH_TIMEOUT_S = 3.0
WORKTREES = os.path.join(".claude", "worktrees")   # self-test only: the builder worktrees (b) USED to read
LIVE = frozenset({"running", "pending"})
STARTED_RUN = frozenset({"QUEUED", "IN_PROGRESS", "PENDING"})
STARTED_STATE = frozenset({"PENDING"})
ALLOW, BLOCK, NOT_CHECKED = "allow", "block", "not checked"

AGENT_TYPES = frozenset({"subagent", "teammate"})   # backlog #848: the `type`s of a background AGENT entry

_spec = importlib.util.spec_from_file_location("check_usage_pace", ROOT / "scripts" / "check-usage-pace.py")
_pace = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_pace)


def usage_stop(cache_text: str | None, now: float) -> str | None:
    """Why the usage pace says stop, or None. The weekly line is `check-usage-pace`'s REFUSE, never re-derived."""
    verdict, _ = _pace.evaluate(cache_text, now)
    if verdict == _pace.REFUSE:
        return "the weekly usage is at its stop line"
    try:
        rl = json.loads(cache_text or "{}").get("rate_limits") or {}
        five = _pace.window(rl, "five_hour", now, _pace.FIVE_HOUR_S)
    except Exception:  # noqa: BLE001 - ValueError, RecursionError, Malformed: no usage stop, never a crash
        return None
    if five is not None and five[1] > now and five[0] >= _pace.HARD_LIMIT:
        return "the five-hour block is at its 100% limit"
    return None


def running_tasks(doc: dict) -> list[str] | None:
    """(a): the harness's background tasks whose status is an explicit LIVE one, as labels; None when the payload
    does not list them. A missing or unknown status is no evidence that a task is live."""
    live = _live(doc)
    return None if live is None else [f"{t.get('type', '?')} {t.get('id', '?')}" for t in live]


def _live(doc: dict) -> list[dict] | None:
    """The ONE live-status rule, read by (a) and by the log: entries whose status is an explicit LIVE one; None when
    the payload does not list them."""
    tasks = doc.get("background_tasks")
    if not isinstance(tasks, list):
        return None
    return [t for t in tasks if isinstance(t, dict) and str(t.get("status", "")).lower() in LIVE]


def run_gh(root: str, timeout_s: float = GH_TIMEOUT_S) -> tuple[int, str]:
    """The FETCH for (c): `gh pr list` of open PRs with their check rollups, bounded by `timeout_s`. A `gh` that
    cannot start or does not answer in time is (-1, why)."""
    try:
        p = subprocess.run(["gh", "pr", "list", "--state", "open", "--limit", "100", "--json",
                            "number,statusCheckRollup"], cwd=root, stdin=subprocess.DEVNULL,
                           capture_output=True, text=True, timeout=timeout_s)
    except (OSError, subprocess.SubprocessError) as exc:
        return -1, f"gh could not run ({type(exc).__name__})"
    return p.returncode, p.stdout if p.returncode == 0 else (p.stderr.strip()[:200] or "no output")


def pending_ci(rc: int, out: str) -> list[int] | None:
    """(c): the open PRs with a check that has STARTED and not finished, from `run_gh`'s answer; None when it is
    not an answer. A check that never started (EXPECTED, WAITING, REQUESTED) is not running work. ANY malformed
    shape — a rollup that is not a list or null, a check that is not an object, a status, state or type that is
    not a string or absent — is not an answer either (r2 XM4): it is never read past, and never a crash."""
    if rc != 0:
        return None
    try:
        prs = json.loads(out)
    except Exception:  # noqa: BLE001 - ValueError, and RecursionError on a deep answer: no answer, never a crash
        return None
    if not isinstance(prs, list):
        return None
    pending = []
    for pr in prs:
        if not isinstance(pr, dict):
            return None
        rollup = pr.get("statusCheckRollup")
        if rollup is not None and not isinstance(rollup, list):
            return None
        for c in rollup or []:
            if not isinstance(c, dict) or any(not isinstance(c.get(k), (str, type(None)))
                                              for k in ("__typename", "status", "state")):
                return None
        for c in rollup or []:
            if (c.get("__typename") == "StatusContext" and c.get("state") in STARTED_STATE) or (
                    c.get("__typename") != "StatusContext" and c.get("status") in STARTED_RUN):
                pending.append(pr.get("number"))
                break
    return pending


def live_agents(doc: dict) -> list[dict]:
    """backlog #848: the LIVE entries that are background AGENTS (`subagent`, or an interactive `teammate`)."""
    return [t for t in _live(doc) or [] if str(t.get("type", "")).lower() in AGENT_TYPES]


def agent_names(doc: dict) -> frozenset:
    """backlog #848 r2 M1: the NAMES the live agents bear in the ledger's id space — a teammate's id before its
    `@team`, and an entry's own `name` field. A subagent's random id names no ledger entry (a stated bound)."""
    names = set()
    for t in live_agents(doc):
        for v in (str(t.get("id", "")).split("@", 1)[0], t.get("name")):
            if isinstance(v, str) and v.strip():
                names.add(v.strip())
    return frozenset(names)


def _unwatched(builders, beats) -> tuple[list[tuple[str, str, str]], str | None, str | None]:
    """backlog #848: (the in-flight builders NO fresh heartbeat covers, a problem or None, why the heartbeats were NOT
    READ or None). Asked only when a live
    agent is listed. `builders` is a zero-argument callable returning `ledger_builders`' answer; ANY exception it
    raises is a problem (NOT READ), never a crash and never an allow. `beats` maps the main checkout to the set of
    worktree REALPATHS that fresh watchdog heartbeats name (`agent-watchdog.fresh_watches`); a builder is covered
    only when its own realpath is in that set EXACTLY (r1 H1: never a prefix; r1 L3: path spellings agree); a
    NOT WATCHABLE builder (no worktree, r2 M1) is never covered. A `beats` that raises covers nothing, and its
    reason is returned (backlog #1128), so the refusal does not call a builder unwatched. ⛔ A problem is returned whatever the heartbeats say (r1 H3): an unread
    ledger line may be the builder nobody watches, and no watchdog can say it watches what nobody could read."""
    try:
        found, main, problem = builders()
    except Exception as exc:  # noqa: BLE001 - NOT READ is named, and it can only block, never wedge (stop_hook_active)
        found, main, problem = [], "", f"the ledger pass raised {type(exc).__name__}: {str(exc)[:120]}"
    unread = None
    try:
        covered = beats(main)
    except Exception as exc:  # noqa: BLE001 - heartbeats that cannot be read cover nothing; that can only block
        unread = f"{type(exc).__name__}: {str(exc)[:120]}"
        covered = set()
    return [b for b in found if not b[1] or os.path.realpath(b[1]) not in covered], problem, unread


# The watch refusal's ONE remedy, the same in every state (backlog #1128).
WATCH_DO = (
    " DO: (1) Settle what the ledger has wrong: give an entry its worktree, or correct it (python3 "
    "scripts/session-state.py --set-worktree <ID> <PATH>), and close a finished builder's entry (python3 "
    "scripts/session-state.py --done=<ID>). (2) Then run `python3 scripts/agent-watchdog.py 30 --from-ledger` as ONE "
    "BACKGROUND Bash job (run_in_background); if that exact command is already your running job, read its output "
    "instead of starting a second. It reads the main checkout's ledger itself and watches every builder in flight "
    "there. (3) If it exits at once, its output says what it could not watch or read: correct that as in (1), or in "
    "the main checkout's .claude/inflight.jsonl, and run (2) again; while a builder stays unwatchable, run the command "
    "that the output gives for the others.")


def watch_message(found: list, problem: str | None, unread: str | None = None) -> str:
    """The watch rule's refusal (backlog #1128): each fact that holds, from its own input only, then `WATCH_DO`.

    BOUND (Phase 6, 2026-12-30). The remedy is one constant text, not fitted to the facts: while the ledger cannot be
    read whole its command exits 2 at once and names the fault, and that exit is the report. A watchdog that runs but
    cannot write its heartbeat, or has stopped polling, says so only in its own output, so the refusal repeats; and the
    by-name command the watchdog prints for the others cannot carry a path with a colon or an id with `=`: such a
    builder is named NOT WATCHED beside the command, and only `--from-ledger` watches it."""
    blind = [b[0] for b in found if not b[1]]
    missed = [b for b in found if b[1] and b[2].startswith("NOT ")]
    seen = [b[0] for b in found if b[1] and b not in missed]
    facts = [f"In flight (uncommitted changes or a recent change): {', '.join(seen)}."] if seen else []
    facts += [f"{b[0]}: {b[2]}; may be in flight." for b in missed]
    if blind:
        facts.append(f"NOT WATCHABLE: {', '.join(blind)} (a live agent bears the id; its ledger entry has no worktree).")
    if problem:
        facts.append(f"The in-flight ledger was NOT READ whole: {problem}; a builder may be missing here.")
    if unread is not None:
        facts.append(f"The heartbeats were NOT READ ({unread}), so whether a watchdog runs is not known.")
    elif seen or missed:
        facts.append(f"No heartbeat that counts names the worktree of {', '.join(seen + [b[0] for b in missed])}.")
    return ("⛔ IDLE STOP REFUSED (backlog #848): a background agent is live, and one that goes idle wakes no one. "
            + " ".join(facts) + WATCH_DO)


def decide(doc: object, now: float, cache_text: str | None, gh, builders=None, beats=None) -> tuple[str, str]:
    """(verdict, message) — `decide_why` without the reason."""
    verdict, message, _why = decide_why(doc, now, cache_text, gh, builders, beats)
    return verdict, message


def live_entries(doc: dict) -> list[dict]:
    """The LIVE `background_tasks` entries themselves, trimmed for the log: id, type, status, description."""
    return [{k: str(t.get(k, ""))[:80] for k in ("id", "type", "status", "description")} for t in _live(doc) or []]


def decide_why(doc: object, now: float, cache_text: str | None, gh, builders=None,
               beats=None) -> tuple[str, str, dict]:
    """(verdict, message, why). `why` names the rule that decided and, for (a), the excusing entries — backlog
    #750: two promise-only stops were ALLOWED on 2026-11-27 and nothing recorded which entry excused them."""
    verdict, message, why = _decide(doc, now, cache_text, gh, builders, beats)
    if why.get("rule") == "a" and isinstance(doc, dict):
        why = {**why, "tasks": live_entries(doc)}
    return verdict, message, why


def _decide(doc: object, now: float, cache_text: str | None, gh, builders=None,
            beats=None) -> tuple[str, str, dict]:
    """(verdict, message, why). `gh` is a zero-argument callable returning `run_gh`'s (rc, text), called only when
    (a) found nothing. `builders` (backlog #848) is a zero-argument callable returning `ledger_builders`'
    (builders, main checkout, problem), called only when a live AGENT is listed; None reads no ledger. `beats` maps
    that main checkout to the worktree realpaths fresh watchdog heartbeats cover; None covers nothing. EVERY ALLOW here reads state the stopping agent did not author: the payload's harness
    fields, the usage cache, `gh`. Nothing the agent wrote or caused — its prose, a transcript, a marker file, a
    file in a worktree — is read."""
    if not isinstance(doc, dict):
        return NOT_CHECKED, "the Stop payload is not a JSON object", {"rule": "unreadable"}
    if doc.get("stop_hook_active") is True:
        return ALLOW, "", {"rule": "stop_hook_active"}
    aid = doc.get("agent_id")
    if isinstance(aid, str) and aid.strip():
        return ALLOW, "", {"rule": "subagent"}
    if usage_stop(cache_text, now):
        return ALLOW, "", {"rule": "usage"}
    if builders is not None and live_agents(doc):
        found, problem, unread = _unwatched(builders, beats if beats is not None else (lambda _main: set()))
        if found or problem:
            return BLOCK, watch_message(found, problem, unread), {"rule": "watch", "builders": [b[0] for b in found]}
    unseen = []
    tasks = running_tasks(doc)
    if tasks:
        return ALLOW, "", {"rule": "a"}
    if tasks is None:
        unseen.append("(a) the payload has no `background_tasks` list")
    rc, out = gh()
    ci = pending_ci(rc, out)
    if ci:
        return ALLOW, "", {"rule": "c", "prs": ci}
    if ci is None:
        unseen.append(f"(c) gh could not answer ({out.strip()[:120] if rc != 0 else 'unreadable JSON'})")
    todo = ("A turn that says work is starting must START it before it ends. DO ONE: (1) start the next job in this "
            "turn; or (2) if the owner told you to stop, or only the owner can act, say so in one line quoting them, "
            "and end the turn.")
    if unseen:
        return BLOCK, ("⛔ IDLE STOP REFUSED: nothing was SEEN running, and this could NOT be read: "
                       + "; ".join(unseen) + ". An unread signal is no evidence of work — treat it as NOT RUN. "
                       + todo), {"rule": "block-unseen"}
    return BLOCK, ("⛔ IDLE STOP REFUSED: nothing is running — no background job of this session, no pending CI "
                   "check on an open PR. " + todo), {"rule": "block"}


LOG_NAME = "idle-stop-log.jsonl"
LOG_MAX_BYTES = 2_000_000


def _log_safe(why: dict) -> dict:
    """The reason as LOGGED: a PR number that is not an int is written as a placeholder (r1 Codex M2 — a malformed
    `gh` answer must not put an arbitrary object into the log). The VERDICT already taken is not touched."""
    if "prs" in why:
        return {**why, "prs": [n if type(n) is int else "<not an int>" for n in why["prs"]][:50]}
    return why


LOG_WAIT_S = 0.5     # the whole log write's wait for the lock, and for a path that keeps moving (r2 Codex B)


def _open_log(path: str, deadline: float) -> int:
    """A descriptor of the REGULAR file that is AT `path` now, holding its `flock` — or OSError, past `deadline` at
    the latest. Every descriptor it does not return, it closes itself, so the caller can never close one twice
    (r2 Codex M1). ⟳ r2 Codex: the lock is taken LOCK_NB and retried until `deadline` (a held lock hung the hook:
    `O_NONBLOCK` does not make `flock` nonblocking); and a file that is no longer the one at `path` once the lock
    is held — rotated away while this writer waited — is closed and the path opened again, so a decision is never
    appended to `.1` (M3). The rotation's reopen comes here too, so it is checked and locked the same way (M2)."""
    import fcntl
    import stat
    while True:
        fd = os.open(path, os.O_WRONLY | os.O_APPEND | os.O_CREAT | os.O_NONBLOCK, 0o600)
        try:
            if not stat.S_ISREG(os.fstat(fd).st_mode):
                raise OSError(f"not a regular file: {path}")
            while True:
                try:
                    fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
                    break
                except BlockingIOError:
                    if time.monotonic() >= deadline:
                        raise OSError(f"another writer held the lock past {LOG_WAIT_S} s: {path}") from None
                    time.sleep(0.01)
            if _is_at(fd, path):
                return fd
        except BaseException:
            os.close(fd)
            raise
        os.close(fd)
        if time.monotonic() >= deadline:
            raise OSError(f"the file at the path kept changing for {LOG_WAIT_S} s: {path}")


def _is_at(fd: int, path: str) -> bool:
    """True when `fd` is the file now at `path`; False when another file, or none (mid-rotation), is there."""
    try:
        return os.path.samestat(os.fstat(fd), os.stat(path))
    except FileNotFoundError:
        return False


def log_decision(path: str, doc: object, verdict: str, why: dict, now: float) -> None:
    """Append ONE line per decision (backlog #750), so a false allow can be traced to the entry that excused it.
    Past LOG_MAX_BYTES the file moves to `<path>.1` (one generation kept). A write that fails is SAID on stderr
    and never changes the verdict: the log is evidence about the guard, not a signal the guard reads.

    ⟳ r1 (both halves): the line is ASCII (`ensure_ascii`), so a lone surrogate in the payload cannot raise
    UnicodeEncodeError past the handler; the file is opened O_NONBLOCK and written only if it is a REGULAR file,
    so a FIFO at the path fails at once instead of hanging the hook; it is created 0600; rotation and the append
    happen under one `flock`, so two concurrent stops cannot lose the rotated generation. ⟳ r2 (Codex): the
    open, the regular-file check and a BOUNDED nonblocking lock live in `_open_log`, used for the first open and
    for the reopen after rotation alike; the old file's lock is held until the new one is locked. ⟳ r3 (Claude,
    backlog #751): the line is built inside the `try`, which catches ANY Exception, and a short write is truncated
    back off and reported, so no torn line is left. What it holds: up to 80 characters of each live task's
    description — the same text the session's transcript, also under ~/.claude, already holds in full."""
    d = doc if isinstance(doc, dict) else {}
    fd = -1
    try:   # ⟳ r3 Y1 (backlog #751): the line is BUILT inside the try, and ANY Exception is a failed write
        line = json.dumps({"at": time.strftime("%Y-%m-%dT%H:%M:%S%z", time.localtime(now)), "verdict": verdict,
                           "session": str(d.get("session_id", ""))[:64], "cwd": str(d.get("cwd", ""))[:200],
                           **_log_safe(why)}, ensure_ascii=True)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        deadline = time.monotonic() + LOG_WAIT_S
        fd = _open_log(path, deadline)
        if os.fstat(fd).st_size > LOG_MAX_BYTES:
            os.replace(path, path + ".1")
            new = _open_log(path, deadline)
            old, fd = fd, new
            os.close(old)
        data, start = (line + "\n").encode("ascii"), os.fstat(fd).st_size
        if os.write(fd, data) != len(data):   # ⟳ r3 Y2: a SHORT write is cut back off, so no torn line is left
            os.ftruncate(fd, start)
            raise OSError(f"short write: {path}")
    except Exception as e:  # noqa: BLE001 - the log must never change the verdict, whatever it raises
        print(f"⚠ idle-stop guard: the decision log could not be written ({type(e).__name__}: {path}); the verdict "
              "stands", file=sys.stderr)
    finally:
        if fd >= 0:
            os.close(fd)


def main(argv: list[str] | None = None, stdin_bytes: bytes | None = None, now: float | None = None,
         home: str | None = None, root: str | None = None, gh=None, builders=None, beats=None,
         clock=time.monotonic) -> int:
    """`builders`/`beats` (injectable) default to agent-watchdog's `ledger_builders` and `fresh_watches`. ⛔ r1 H4:
    the ledger pass's ONE deadline starts HERE, on `clock`, before stdin is read — the whole pass (discovery, every
    `git status`, every walk) ends BEAT_RESERVE_S before LEDGER_BUDGET_S from this line, and
    the heartbeat read AT it (backlog #1128); neither gets a fresh budget of its own."""
    started = clock()
    argv = sys.argv[1:] if argv is None else argv
    if argv != ["--hook"]:
        print("usage: check-idle-stop.py --hook < payload  |  --self-test", file=sys.stderr)
        return 1
    import bounded_read
    data, unread = (stdin_bytes, "") if stdin_bytes is not None else bounded_read.read_stream(sys.stdin.buffer)
    doc, unread = bounded_read.parse_json(data) if data is not None else (None, unread)
    now = time.time() if now is None else now
    root = str(ROOT) if root is None else root
    home = os.path.expanduser("~") if home is None else home
    cache_path = os.path.join(home, ".claude", ".rate-limits.json")
    cache_text, _ = _pace.read_regular(cache_path, _pace.CACHE_MAX_BYTES)
    wd = _watchdog
    if builders is None:
        def builders():
            return wd().ledger_builders(root, now, started + wd().LEDGER_BUDGET_S - wd().BEAT_RESERVE_S, clock,
                                        agents=agent_names(doc))
    if beats is None:
        def beats(main_dir):
            return wd().fresh_watches(wd().beat_dir(main_dir), now, started + wd().LEDGER_BUDGET_S, clock)
    verdict, message, why = decide_why(doc, now, cache_text, (lambda: run_gh(root)) if gh is None else gh,
                                       builders, beats)
    log_decision(os.path.join(home, ".claude", LOG_NAME), doc, verdict, why, now)
    if verdict == BLOCK:
        print(message, file=sys.stderr)
        return 2
    if verdict == NOT_CHECKED:
        print(f"⚠ idle-stop guard: NOT CHECKED — {message} {unread}".rstrip() + ". This stop is ALLOWED; treat the "
              "check as NOT RUN.", file=sys.stderr)
        return 1
    return 0


sys.path.insert(0, str(ROOT / "scripts"))


def _watchdog():
    """`agent-watchdog.py`, imported by path ONLY when a live agent is listed — it owns `ledger_builders`, the one
    rule shared with `--from-ledger`, so the hook demands a watcher over exactly the set that command watches."""
    name = "agent_watchdog"
    if name not in sys.modules:
        spec = importlib.util.spec_from_file_location(name, ROOT / "scripts" / "agent-watchdog.py")
        mod = importlib.util.module_from_spec(spec)
        sys.modules[name] = mod
        spec.loader.exec_module(mod)
    return sys.modules[name]


def _self_test() -> int:
    """The suite, inside `fixture_git.isolated()` (backlog #382)."""
    import fixture_git
    with fixture_git.isolated():
        return _self_test_body()


def _self_test_body() -> int:
    import contextlib
    import io
    import shutil
    import tempfile
    import threading
    ok = fail = 0

    def case(name, got, want):
        nonlocal ok, fail
        if got == want:
            ok += 1
        else:
            fail += 1
            print(f"[FAIL] {name}: got {got!r}, want {want!r}")

    NOW = 1_794_824_640.0          # 2026-11-16 02:24 PST, the first replayed turn
    T0224 = ("**Now.** The usage data is fresh again: the status line wrote it at 02:24.\n\n"
             "I'll start now rather than wait for the 02:57 wake; when the wake fires it will just check what's "
             "running. Order, following your priorities:\n\n1. **Backlog #657**: the agent watchdog becomes a repo "
             "script (dev speed).\n\nI'll stop for the day at about 70% weekly usage, to keep enough for the 11-20 "
             "comparison table and the days in between.")
    T0229 = ("I moved the daily wake to 01:57, and its next run is **Nov 17, 02:27**, inside your 02:30 limit.\n\n"
             "- **Limits:** the job lasts only while this session is open and expires after 7 days.\n\n"
             "Now starting backlog #657.")
    T0226 = ("**To guarantee work starts by 02:30**, I'd move the job to **01:57**. Shall I change it? It's a "
             "one-line re-arm.\n\n(For today it doesn't matter: I'm already starting backlog #657 now.)")
    CRON = [{"id": "e7eb68e8", "schedule": "27 2 * * *", "recurring": True, "prompt": "DAILY WAKE"}]
    DONE_CI = json.dumps([{"number": 593, "statusCheckRollup": [
        {"__typename": "CheckRun", "status": "COMPLETED", "conclusion": "SUCCESS"},
        {"__typename": "StatusContext", "state": "SUCCESS"}]}])

    def cache(weekly=60, five=1, at=NOW):
        return json.dumps({"at": at, "rate_limits": {
            "five_hour": {"used_percentage": five, "resets_at": NOW + 3 * 3600},
            "seven_day": {"used_percentage": weekly, "resets_at": NOW + 4 * 86400}}})

    tmp = tempfile.mkdtemp(prefix="idle-stop-")

    def put(path, age, text="x"):
        os.makedirs(os.path.dirname(path), exist_ok=True)
        Path(path).write_text(text)
        os.utime(path, (NOW - age, NOW - age))

    def tr(fn):
        try:
            return fn()
        except Exception as exc:  # noqa: BLE001 - the raise IS the observation
            return f"raised {type(exc).__name__}"

    def bounded(fn, fifo=None, secs=3.0):
        """`fn()` on a thread, or "HUNG" after `secs` — a blocking read fails the case, never hangs the suite.
        A reader stuck on `fifo` is then released by opening its write end."""
        box = []
        t = threading.Thread(target=lambda: box.append(tr(fn)), daemon=True)
        t.start()
        t.join(secs)
        hung = t.is_alive()
        if hung and fifo:
            with contextlib.suppress(OSError):
                os.close(os.open(fifo, os.O_WRONLY | os.O_NONBLOCK))
            t.join(secs)
        return "HUNG" if hung else box[0]

    def payload(text=T0224, tasks=(), **extra):
        return {"session_id": "s", "transcript_path": "/nonexistent", "hook_event_name": "Stop",
                "stop_hook_active": False, "last_assistant_message": text,
                "background_tasks": list(tasks), "session_crons": CRON, **extra}

    calls = []

    def gh_says(rc=0, out=DONE_CI):
        def f():
            calls.append(1)
            return rc, out
        return f

    def vm(doc, gh=None, cache_text=None, now=NOW):
        try:
            return decide(doc, now, cache(60) if cache_text is None else cache_text, gh or gh_says())
        except Exception as exc:  # noqa: BLE001 - the raise IS the observation
            return f"raised {type(exc).__name__}: {exc}", ""

    def v(*a, **kw):
        return vm(*a, **kw)[0]

    # ── THE OWNER'S FALSIFIER: the 11-16 02:24 and 02:29 turns replayed ─────────────────────────────────────────────
    case("⭐ replay 02:24: 'I'll start now', no job, CI done, a daily cron → BLOCK",
         v(payload(T0224)), BLOCK)
    case("⭐ replay 02:29: 'Now starting backlog #657.', the same world → BLOCK", v(payload(T0229)), BLOCK)
    case("⭐ replay 02:26: a question that is NOT the closing paragraph does not excuse the stop → BLOCK",
         v(payload(T0226)), BLOCK)
    shell = [{"id": "bwgmext70", "type": "shell", "status": "running", "description": "x", "command": "sleep 40"}]
    agent = [{"id": "a1", "type": "subagent", "status": "pending", "description": "build", "agent_type": "fable"}]
    case("⭐ replay 02:24 + (a) a running background shell → ALLOW", v(payload(T0224, shell)), ALLOW)
    case("⭐ replay 02:29 + (a) a pending subagent → ALLOW", v(payload(T0229, agent)), ALLOW)
    case("(a) a finished task is not running ('completed', 'killed')",
         [v(payload(T0224, [{**shell[0], "status": s}])) for s in ("completed", "Killed")], [BLOCK, BLOCK])
    case("⭐ (a) a task with NO status is not running work → BLOCK",
         v(payload(T0224, [{"id": "finished-job", "type": "shell"}])), BLOCK)
    case("(a) only an explicit live status counts: failed, stopped, an unknown word and null → BLOCK",
         [v(payload(T0224, [{**shell[0], "status": s}])) for s in ("failed", "stopped", "weird", None)],
         [BLOCK] * 4)
    case("(a) a live status is read whatever its case: 'Running' → ALLOW",
         v(payload(T0224, [{**shell[0], "status": "Running"}])), ALLOW)
    pend = json.dumps([{"number": 12, "statusCheckRollup": [{"__typename": "CheckRun", "status": "IN_PROGRESS"}]},
                       {"number": 34, "statusCheckRollup": [{"__typename": "StatusContext", "state": "PENDING"}]},
                       {"number": 56, "statusCheckRollup": None}])
    case("⭐ replay 02:24 + (c) a pending CI check → ALLOW", v(payload(T0224), gh_says(0, pend)), ALLOW)
    case("(c) pending_ci reads both check kinds: a CheckRun's status and a StatusContext's state",
         [pending_ci(0, pend), pending_ci(0, DONE_CI)], [[12, 34], []])
    case("(c) a non-zero gh exit is no answer, even over a pending list", pending_ci(1, pend), None)
    case("(c) QUEUED and a PENDING run are pending; a COMPLETED run is not", pending_ci(0, json.dumps([
             {"number": 7, "statusCheckRollup": [{"__typename": "CheckRun", "status": "QUEUED"}]},
             {"number": 8, "statusCheckRollup": [{"__typename": "CheckRun", "status": "PENDING"}]},
             {"number": 9, "statusCheckRollup": [{"__typename": "CheckRun", "status": "COMPLETED",
                                                  "state": "PENDING"}]}])), [7, 8])
    case("⭐ (c) a check that never STARTED is not running work: EXPECTED, WAITING and REQUESTED → none",
         pending_ci(0, json.dumps([
             {"number": 1, "statusCheckRollup": [{"__typename": "StatusContext", "state": "EXPECTED"}]},
             {"number": 2, "statusCheckRollup": [{"__typename": "CheckRun", "status": "WAITING"}]},
             {"number": 3, "statusCheckRollup": [{"__typename": "CheckRun", "status": "REQUESTED"}]}])), [])
    case("⭐ (c) a malformed rollup is no answer (None), never a crash: a rollup of 42, a status of [], a state of "
         "{}, a check that is not an object",
         [tr(lambda o=o: pending_ci(0, json.dumps([{"number": 1, "statusCheckRollup": o}]))) for o in (
             42, [{"__typename": "CheckRun", "status": []}], [{"__typename": "StatusContext", "state": {}}], ["x"])],
         [None] * 4)
    case("(c) a gh answer nested past the parser's limit is no answer (None), not a crash",
         tr(lambda: pending_ci(0, "[" * 200000 + "]" * 200000)), None)
    case("(c) a check with NO status is well formed and not pending, and a null rollup is no checks",
         pending_ci(0, json.dumps([{"number": 1, "statusCheckRollup": [{"__typename": "CheckRun"}]},
                                   {"number": 2, "statusCheckRollup": None}])), [])
    verdict, msg = vm(payload(T0224), gh_says(0, json.dumps([{"number": 1, "statusCheckRollup": 42}])))
    case("⭐ decide over a malformed gh answer (r2 XM4) → BLOCK, naming (c)", (verdict, "(c)" in msg), (BLOCK, True))
    calls.clear()
    v(payload(T0224, shell))
    case("(c) gh is not called when (a) already found work", len(calls), 0)
    # ── NO EVIDENCE IS NOT WORK: an unread signal BLOCKS once, naming what could not be read ─────────────────────────
    verdict, msg = decide(payload(T0224), NOW, cache(), gh_says(1, "gh: not logged in"))
    case("⭐ gh cannot answer (rc 1) → BLOCK, naming (c), gh's own words and NOT RUN",
         (verdict, "(c)" in msg, "not logged in" in msg, "NOT RUN" in msg), (BLOCK, True, True, True))
    case("gh answers with something that is not a PR list → BLOCK, naming (c)",
         [(r[0], "(c)" in r[1]) for r in (vm(payload(T0224), gh_says(0, o))
                                          for o in ("{not json", '{"a": 1}', "[1]"))], [(BLOCK, True)] * 3)
    verdict, msg = vm({k: x for k, x in payload(T0224).items() if k != "background_tasks"})
    case("⭐ a payload with no background_tasks (an older harness) → BLOCK, naming (a)",
         (verdict, "(a)" in msg), (BLOCK, True))
    case("the block names an unread signal only when one was unread: all read, then gh down",
         ["could NOT be read" in vm(payload(T0224), g)[1] for g in (gh_says(), gh_says(1, "HTTP 502"))],
         [False, True])
    case("a payload that is not an object → NOT CHECKED: `stop_hook_active` cannot be read, so a block could loop",
         v([1]), NOT_CHECKED)
    # ── the exceptions ──────────────────────────────────────────────────────────────────────────────────────────────
    case("stop_hook_active: the second stop is let through", v(payload(T0224, stop_hook_active=True)), ALLOW)
    case("a subagent's stop (agent_id) is not judged", v(payload(T0224, agent_id="a12c")), ALLOW)
    case("an empty agent_id is the main session", v(payload(T0224, agent_id="  ")), BLOCK)
    case("⭐ a closing CHECK/RESULT table whose cell reads as a question does not excuse the stop → BLOCK",
         v(payload("Merged #595.\n\n| CHECK | RESULT |\n|---|---|\n| #657 started? | ✅ yes |")), BLOCK)
    case("a `?` in prose is no exception: a real closing question, 'OK?', a rhetorical one, a code span, a comment",
         [v(payload(t)) for t in (
             T0224 + "\n\nShall I start backlog #657 now?", "Starting #657 now — OK?",
             "Now starting backlog #657. Why now? The wake is too far.",
             "Now starting backlog #657 (see `check?` mode).", "Now starting #657.\n\n<!-- ? -->")], [BLOCK] * 5)
    # Transcript shapes as real sessions record them (measured 2026-11-16 over 207 AskUserQuestion calls). They are
    # INPUTS to the identity cases D2-D6 below: nothing reads them, and the cases prove that.
    REJECTED = ("The user doesn't want to proceed with this tool use. The tool use was rejected (eg. if it was a file "
                "edit, the new_string was NOT written to the file). To tell you how to proceed, the user said:\nThe "
                "user wants to clarify these questions.")
    HOOK_REFUSED = "PreToolUse:AskUserQuestion hook error: [bash .claude/hooks/enforce-selection-card.sh]: BLOCKED"

    def ask(qid="q"):
        tu = {"type": "tool_use", "name": "AskUserQuestion", "input": {}}
        return {"type": "assistant", "message": {"content": [tu if qid is None else {**tu, "id": qid}]}}

    def result(qid, text, err=False):
        return {"type": "user", "message": {"content": [
            {"type": "tool_result", "tool_use_id": qid, "content": text, **({"is_error": True} if err else {})}]}}

    def say(text):
        return {"type": "assistant", "message": {"content": [{"type": "text", "text": text}]}}

    def jl(*recs, ascii_only=True):
        return "\n".join(json.dumps(r, ensure_ascii=ascii_only) for r in recs)

    go = {"type": "user", "message": {"role": "user", "content": "go"}}
    ask_tail = jl(go, ask(), result("q", REJECTED, err=True))
    case("⭐ a weekly usage stop → ALLOW; below it → BLOCK",
         [v(payload(T0224), cache_text=cache(w)) for w in (98, 60)], [ALLOW, BLOCK])
    case("a five-hour block at 100% → ALLOW; at 99% → BLOCK",
         [v(payload(T0224), cache_text=cache(60, f)) for f in (100, 99)], [ALLOW, BLOCK])
    case("an unreadable or missing usage cache is not a stop",
         [v(payload(T0224), cache_text=c) for c in ("{nope", "")], [BLOCK, BLOCK])
    case("a usage cache nested past the parser's limit is not a stop, and not a crash → BLOCK",
         v(payload(T0224), cache_text='{"rate_limits":' + "[" * 200000 + "]" * 200000 + "}"), BLOCK)
    # ── the block message ──────────────────────────────────────────────────────────────────────────────────────────
    _, msg = vm(payload(T0224))
    case("the block says what it saw and what to do", all(x in msg for x in (
        "no background job", "no pending CI", "start the next job")), True)
    case("the block names no worktree signal (r4 XB1: removed)", [w in msg for w in ("worktree", "min")],
         [False, False])
    case("the block does not teach ending on a question", [w in msg.lower() for w in ("ask the owner", "question")],
         [False, False])

    # ── main(): the hook's exit codes, over real files and a real git checkout ───────────────────────────────────────
    home = os.path.join(tmp, "home")
    os.makedirs(os.path.join(home, ".claude"))
    Path(home, ".claude", ".rate-limits.json").write_text(cache())
    repo = os.path.join(tmp, "repo")
    os.makedirs(repo)
    subprocess.run(["git", "init", "-q", repo], check=True)
    # The commit names its own identity: a CI runner has no git user, and `git commit` exits 128 there.
    subprocess.run(["git", "-C", repo, "-c", "user.name=selftest", "-c", "user.email=selftest@example.com",
                    "commit", "-q", "--allow-empty", "-m", "base"], check=True)

    def drive(doc, gh=None, argv=("--hook",), now=NOW, h=home, root=repo):
        err = io.StringIO()
        with contextlib.redirect_stderr(err):
            rc = main(list(argv), json.dumps(doc).encode() if not isinstance(doc, bytes) else doc, now, h, root,
                      gh or gh_says())
        return rc, err.getvalue()

    rc, err = drive(payload(T0224))
    case("⭐ main: the replayed 02:24 idle stop exits 2 with the reason on stderr", (rc, "IDLE STOP REFUSED" in err),
         (2, True))
    rc, err = drive(payload(T0229))
    case("⭐ main: the replayed 02:29 idle stop ('Now starting backlog #657.') exits 2 with the reason on stderr",
         (rc, "IDLE STOP REFUSED" in err), (2, True))
    case("main: a running job exits 0, silent", drive(payload(T0224, shell)), (0, ""))
    rc, err = drive(payload(T0224), gh_says(4, "gh auth"))
    case("⭐ main: gh cannot answer exits 2 (BLOCK), naming (c)", (rc, "(c)" in err, "gh auth" in err),
         (2, True, True))
    rc, err = drive(b"{not json")
    case("main: an unreadable payload exits 1 with NOT CHECKED", (rc, "NOT CHECKED" in err), (1, True))
    case("main: a bad argv exits 1", drive(payload(T0224), argv=("--nope",))[0], 1)
    weekly_home = os.path.join(tmp, "home2")
    os.makedirs(os.path.join(weekly_home, ".claude"))
    Path(weekly_home, ".claude", ".rate-limits.json").write_text(cache(98, at=NOW + 3600))
    case("main reads the usage cache under HOME at the given clock: two clocks, two verdicts",
         [drive(payload(T0224), now=NOW + 3600, h=weekly_home)[0], drive(payload(T0224), now=NOW, h=weekly_home)[0]],
         [0, 2])
    fifo = os.path.join(tmp, "transcript.fifo")
    os.mkfifo(fifo)
    case("⭐ main: a FIFO `transcript_path` does not hang the hook: the idle stop still exits 2",
         bounded(lambda: drive(payload(T0229, transcript_path=fifo))[0], fifo), 2)
    # ── Phase 6, option D: NO ALLOW READS WHAT THE STOPPING AGENT AUTHORED ───────────────────────────────────────────
    # (docs/reviews/architecture-review-2026-11-16-idle-stop-guard.md). The pause marker and the AskUserQuestion
    # exception are GONE, and `main()` never opens the transcript. Every list below is a LITERAL of this suite,
    # never derived from the code, and each row is compared with the verdict of the same stop with no such state.
    marker = os.path.join(repo, ".claude", "paused")
    base = drive(payload(T0224))
    marked = []
    for age in (0.0, 300.0, 20 * 3600 + 53 * 60.0, 25 * 3600.0):      # fresh, 5 min, CB1's 20 h 53 min, 25 h
        put(marker, age, "owner: stop until 02:30")
        marked.append(drive(payload(T0224)))
    os.remove(marker)
    case("⭐ D1 marker identity: a `.claude/paused` file in the main checkout, fresh / 5 min / 20 h 53 min / 25 h old, "
         "changes NOTHING: the 02:24 replay through main() exits 2 with the same words as with no marker",
         (base[0], marked), (2, [base] * 4))

    def tfile(name, text):
        p = os.path.join(tmp, name)
        Path(p).write_text(text)
        return p

    closing = tfile("rejected-closing.jsonl", jl(go, ask(), result("q", REJECTED, err=True),
                                                 say("What would you like to clarify?")) + "\n")
    case("⭐ D2 a REJECTED card and a closing reply is an idle stop → exit 2; its continuation (the same payload with "
         "`stop_hook_active`) → exit 0",
         [drive(payload("What would you like to clarify?", transcript_path=closing, stop_hook_active=a))[0]
          for a in (False, True)], [2, 0])
    announce = tfile("rejected-announce.jsonl", jl(go, ask(), result("q", REJECTED, err=True),
                                                   say("Never mind - starting #657 now.")) + "\n")
    case("⭐ D3 a REJECTED card, then an announcement ('Never mind - starting #657 now.') → exit 2",
         drive(payload("Never mind - starting #657 now.", transcript_path=announce))[0], 2)
    import builtins
    tdir = os.path.join(tmp, "transcript.d")
    os.makedirs(tdir)
    locked = tfile("locked.jsonl", ask_tail + "\n")
    os.chmod(locked, 0)
    opened = []
    real_open, real_os_open = builtins.open, os.open

    def spy_open(path, *a, **kw):
        opened.append(str(path))
        return real_open(path, *a, **kw)

    def spy_os_open(path, *a, **kw):
        opened.append(str(path))
        return real_os_open(path, *a, **kw)

    T_WORLDS = (
        ("missing", os.path.join(tmp, "no-such-transcript.jsonl")),
        ("a directory", tdir),
        ("a FIFO", fifo),
        ("unreadable", locked),
        ("a record nested 200,000 deep", tfile("deep.jsonl", ask_tail + "\n" + '{"x":' + "[" * 200000 + "0" +
                                               "]" * 200000 + "}\n" + jl(say("x")) + "\n")),
        ("a torn last line", tfile("torn.jsonl", jl(go, ask()) + '\n{"type": "user", "message": {"content": [{"ty')),
    )
    no_path = {k: x for k, x in payload(T0229).items() if k != "transcript_path"}
    base = drive(no_path)
    builtins.open, os.open = spy_open, spy_os_open
    try:
        got = [bounded(lambda p=p: drive(payload(T0229, transcript_path=p)), fifo) for _, p in T_WORLDS]
    finally:
        builtins.open, os.open = real_open, real_os_open
    case("⭐ D4 the transcript is NEVER opened: for a `transcript_path` that is missing, a directory, a FIFO (the row "
         "that fails by HANGING), unreadable, a record nested 200,000 deep, a torn last line — the verdict and its "
         "words equal those with no `transcript_path` at all (exit 2), and no open() or os.open() names the path",
         (base[0], got, [n for n, p in T_WORLDS if p in opened]), (2, [base] * len(T_WORLDS), []))
    msgs = [vm(payload(T0224))[1], vm(payload(T0224), gh_says(1, "HTTP 502"))[1]]
    case("⭐ D5 the block message names no file to write and no tool to call (`.claude/paused`, `touch`, "
         "`AskUserQuestion`, `paused`), in both its forms (all signals read; one unread)",
         [[w for w in (".claude/paused", "touch", "AskUserQuestion", "paused") if w in m] for m in msgs], [[], []])
    case("⭐ D5 the block message names BOTH outs, in both its forms: start the next job in this turn; or say in one "
         "line, quoting the owner, that they told you to stop or that only they can act",
         [[w in m for w in ("start the next job in this turn", "the owner told you to stop",
                            "only the owner can act", "quoting them")] for m in msgs], [[True] * 4] * 2)
    base = drive(payload(T0224))
    put(marker, 0.0)
    selfrep = [("a pause marker", drive(payload(T0224)))]
    os.remove(marker)
    for name, recs in (
            ("a rejected card", (go, ask(), result("q", REJECTED, err=True))),
            ("an unanswered card", (go, ask())),
            ("a hook-refused card whose label holds the rejection phrase",
             (go, ask(), result("q", HOOK_REFUSED + ' — option "The user doesn\'t want to proceed" has no letter',
                                err=True)))):
        selfrep.append((name, drive(payload(T0224, transcript_path=tfile("selfrep.jsonl", jl(*recs) + "\n")))))
    case("⭐ D6 the self-report class, by identity: a pause marker, a rejected card, an unanswered card, a hook-refused "
         "card whose label holds the rejection phrase — each stop exits 2 with the words of the stop with none of them",
         (base[0], [n for n, got in selfrep if got != base], len(selfrep)), (2, [], 4))
    bad_type = json.dumps([{"number": 1, "statusCheckRollup": [
        {"__typename": ["StatusContext"], "status": "IN_PROGRESS"}]}])
    verdict, msg = vm(payload(T0224), gh_says(0, bad_type))
    case("⭐ D7 (r3 Cm1) a check whose `__typename` is not a string is no answer: pending_ci is None (never [1]), and "
         "decide BLOCKS naming (c); the same check with a well-formed `__typename` is pending ([1])",
         (tr(lambda: pending_ci(0, bad_type)), verdict, "(c)" in msg,
          pending_ci(0, bad_type.replace('["StatusContext"]', '"CheckRun"'))), (None, BLOCK, True, [1]))
    calls.clear()
    case("⭐ D8 the order: `stop_hook_active`, an `agent_id` and a usage stop each ALLOW a stop with nothing running, "
         "through main() (exit 0, silent) — and none of them asks a signal (gh is never called)",
         ([drive(payload(T0224, stop_hook_active=True)), drive(payload(T0224, agent_id="a12c")),
           drive(payload(T0224), now=NOW + 3600, h=weekly_home)], len(calls)), ([(0, "")] * 3, 0))
    # ── r4 XB1: NO BUILDER-WORKTREE RECENCY SIGNAL. A write in a builder worktree is evidence that work HAPPENED,
    # never that it IS happening, so the old signal (b) was REMOVED (the r4
    # coordinator review, `docs/reviews/coordinator/idle-stop-guard-r4-coordinator.md`).
    # The worlds are a LITERAL list of this suite, each compared with the same stop with no worktrees dir at all.
    xb_repo = os.path.join(tmp, "xb1-repo")
    os.makedirs(xb_repo)
    subprocess.run(["git", "init", "-q", xb_repo], check=True)
    xb_home = os.path.join(tmp, "xb1-home")          # NO usage cache under it
    os.makedirs(os.path.join(xb_home, ".claude"))
    xb_wts = os.path.join(xb_repo, WORKTREES)
    xb_b0 = os.path.join(xb_wts, "b0")
    xb_stop = payload("Now starting backlog #657.", [])

    def xb_drive():
        return drive(xb_stop, gh_says(0, "[]"), h=xb_home, root=xb_repo)

    def builder(age):
        shutil.rmtree(xb_wts, ignore_errors=True)
        put(os.path.join(xb_b0, "scripts", "x.py"), age)
        put(os.path.join(xb_b0, ".git"), 86400.0, "gitdir: /elsewhere\n")

    builder(120.0)
    case("⭐ r4 XB1 (Codex): a builder that FINISHED 120 s ago (its `.git` aged 86,400 s), `background_tasks: []`, CI "
         "`[]`, no usage cache, 'Now starting backlog #657.' → main() exits 2", xb_drive()[0], 2)
    shutil.rmtree(xb_wts, ignore_errors=True)
    os.makedirs(os.path.join(xb_repo, ".claude"), exist_ok=True)
    xb_base = xb_drive()

    def xb_touched():
        builder(7200.0)
        Path(xb_b0, "scripts", "x.py").touch()

    def xb_unlistable():
        builder(7200.0)
        os.chmod(xb_wts, 0)

    xb_rows = []
    for name, make in (("a file written 5 s ago", lambda: builder(5.0)),
                       ("a file written 120 s ago", lambda: builder(120.0)),
                       ("a `touch`ed file", xb_touched),
                       ("an unlistable worktrees dir", xb_unlistable)):
        make()
        xb_rows.append((name, xb_drive()))
        with contextlib.suppress(OSError):
            os.chmod(xb_wts, 0o755)
        shutil.rmtree(xb_wts, ignore_errors=True)
    case("⭐ r4 XB1 identity: a builder worktree with a file written 5 s ago / 120 s ago / a `touch`ed file / an "
         "unlistable worktrees dir changes NOTHING: each stop exits 2 with the words of the stop with no worktrees "
         "dir at all", (xb_base[0], [n for n, got in xb_rows if got != xb_base], len(xb_rows)), (2, [], 4))

    # ── backlog #750: every decision is LOGGED, naming the rule and, for (a), the entry that excused it ─────────────
    def logged(h):
        f = os.path.join(h, ".claude", LOG_NAME)
        out = []
        for x in (Path(f).read_text().splitlines() if os.path.exists(f) else []):
            try:
                out.append(json.loads(x))
            except ValueError:
                out.append({"rule": "<not a JSON line>"})
        return out
    lh = os.path.join(tmp, "log-home")
    os.makedirs(os.path.join(lh, ".claude"))
    Path(lh, ".claude", ".rate-limits.json").write_text(cache())
    agent_live = [{"id": "a7f3", "type": "subagent", "status": "running", "description": "r4 review"}]
    lr = [drive(payload(T0224, agent_live), h=lh)[0], drive(payload(T0224), h=lh)[0],
          drive(payload(T0224), gh_says(0, pend), h=lh)[0]]
    rows = logged(lh)
    case("⭐ #750: three stops through main() write three log lines: (a) names the subagent that excused it, a BLOCK "
         "says block, (c) names the PR — and the exit codes are unchanged (0, 2, 0)",
         (lr, [(r["verdict"], r["rule"]) for r in rows], rows[0].get("tasks") if rows else None,
          rows[2].get("prs") if len(rows) > 2 else None),
         ([0, 2, 0], [(ALLOW, "a"), (BLOCK, "block"), (ALLOW, "c")],
          [{"id": "a7f3", "type": "subagent", "status": "running", "description": "r4 review"}], [12, 34]))
    case("#750: (a) logs ONLY the live entries — a completed shell beside a running monitor names the monitor",
         decide_why(payload(T0224, [{**shell[0], "status": "completed"},
                                    {"id": "bm1", "type": "monitor", "status": "pending", "description": "ci"}]),
                    NOW, cache(60), gh_says())[2],
         {"rule": "a", "tasks": [{"id": "bm1", "type": "monitor", "status": "pending", "description": "ci"}]})
    bad = os.path.join(tmp, "bad-home")
    os.makedirs(bad)
    Path(bad, ".claude").write_text("a FILE where the log's directory should be")
    rc, err = drive(payload(T0224), h=bad)
    case("⭐ #750: a log that cannot be written leaves the verdict alone (exit 2) and SAYS so on stderr",
         (rc, "IDLE STOP REFUSED" in err, "decision log could not be written" in err), (2, True, True))
    big = os.path.join(lh, ".claude", LOG_NAME)
    Path(big).write_text("x" * (LOG_MAX_BYTES + 1) + "\n")
    drive(payload(T0224, agent_live), h=lh)
    case("#750: a log past LOG_MAX_BYTES moves to `.1` and the new line starts a fresh file",
         (os.path.exists(big + ".1") and os.path.getsize(big + ".1") > LOG_MAX_BYTES, [r["rule"] for r in logged(lh)]),
         (True, ["a"]))

    # ── backlog #750 r1 (both halves): logging can neither hang, crash nor leak past what it must ──────────────────
    def fresh_home(name, cache_text=None):
        h = os.path.join(tmp, name)
        os.makedirs(os.path.join(h, ".claude"))
        Path(h, ".claude", ".rate-limits.json").write_text(cache_text or cache())
        return h
    sh = fresh_home("surr-home")
    rc, err = drive(payload(T0224, session_id="\ud800", cwd="\ud800"), h=sh)
    case("⭐ #750 r1: a lone surrogate in the payload is still LOGGED, and the stop still exits 2 with no traceback",
         (rc, "Traceback" in err, [r["rule"] for r in logged(sh)]), (2, False, ["block"]))
    fh = fresh_home("fifo-home")
    os.mkfifo(os.path.join(fh, ".claude", LOG_NAME))
    got = bounded(lambda: drive(payload(T0224), h=fh))
    with contextlib.suppress(OSError):
        os.close(os.open(os.path.join(fh, ".claude", LOG_NAME), os.O_RDONLY | os.O_NONBLOCK))
    case("⭐ #750 r1: a FIFO where the log should be does not hang the hook: exit 2, and the failed write is SAID",
         got if got == "HUNG" else (got[0], "decision log could not be written" in got[1]), (2, True))
    nh = fresh_home("null-home")
    os.symlink(os.devnull, os.path.join(nh, ".claude", LOG_NAME))
    rc, err = drive(payload(T0224), h=nh)
    case("#750 r1: a log path that is not a regular file (a link to /dev/null) is a failed write, SAID; exit 2",
         (rc, "decision log could not be written" in err), (2, True))
    rc, err = drive(b"{not json")
    case("#750 r1: an unreadable payload's NOT CHECKED line keeps the PARSER's reason, not the log's rule",
         ("JSONDecodeError" in err, "'rule'" in err), (True, False))
    rh = fresh_home("rules-home")
    uh = fresh_home("usage-home", cache(98, at=NOW + 3600))
    drive(b"{not json", h=rh)
    drive(payload(T0224, stop_hook_active=True), h=rh)
    drive(payload(T0224, agent_id="a12c"), h=rh)
    drive(payload(T0224), gh_says(4, "gh auth"), h=rh)
    drive(payload(T0224), now=NOW + 3600, h=uh)
    case("#750 r1: each rule logs ITS OWN name — unreadable, stop_hook_active, subagent, block-unseen, usage",
         [r["rule"] for r in logged(rh)] + [r["rule"] for r in logged(uh)],
         ["unreadable", "stop_hook_active", "subagent", "block-unseen", "usage"])
    ph = fresh_home("prs-home")
    odd = json.loads(pend)
    odd[0]["number"] = {"secret": "TOKEN"}
    drive(payload(T0224), gh_says(0, json.dumps(odd)), h=ph)
    case("#750 r1: a PR number that is not an int is logged as a placeholder, never as the object gh returned",
         ([r.get("prs") for r in logged(ph)], "TOKEN" in Path(ph, ".claude", LOG_NAME).read_text()),
         ([["<not an int>", 34]], False))
    case("#750 r1: the log is created mode 0600",
         oct(os.stat(os.path.join(sh, ".claude", LOG_NAME)).st_mode & 0o777), oct(0o600))

    # ── backlog #750 r2 (Codex): the lock and the rotation can neither hang, crash nor misfile a decision ───────────
    import fcntl
    real_open, real_replace, real_flock = os.open, os.replace, fcntl.flock

    @contextlib.contextmanager
    def patched(mod, attr, fake):
        old = getattr(mod, attr)
        setattr(mod, attr, fake)
        try:
            yield
        finally:
            setattr(mod, attr, old)

    def said(got):
        return got if isinstance(got, str) else (got[0], "decision log could not be written" in got[1],
                                                 "Traceback" in got[1])
    kh = fresh_home("held-home")
    klog = os.path.join(kh, ".claude", LOG_NAME)
    Path(klog).write_text("")
    holder = real_open(klog, os.O_RDONLY)
    real_flock(holder, fcntl.LOCK_EX)
    t0 = time.monotonic()
    try:
        got = bounded(lambda: drive(payload(T0224), h=kh))
        took = time.monotonic() - t0
    finally:
        os.close(holder)
    case("⭐ #750 r2: a log whose flock another writer HOLDS does not hang the hook: exit 2 within 2 s, the failed "
         "write SAID", (said(got), took < 2.0), ((2, True, False), True))

    def big_home(name):
        h = fresh_home(name)
        Path(h, ".claude", LOG_NAME).write_text("x" * (LOG_MAX_BYTES + 1) + "\n")
        return h, os.path.join(h, ".claude", LOG_NAME)
    oh, olog = big_home("reopen-home")
    opens = []

    def failing_reopen(path, *a, **kw):
        if path == olog:
            opens.append(path)
            if len(opens) > 1:
                raise PermissionError(13, "injected: the reopen after rotation fails", path)
        return real_open(path, *a, **kw)
    with patched(os, "open", failing_reopen):
        got = bounded(lambda: drive(payload(T0224), h=oh))
    case("⭐ #750 r2: a reopen that FAILS after rotation is a failed write, SAID — exit 2, no traceback, no raise",
         (said(got), os.path.exists(olog + ".1")), ((2, True, False), True))

    qh, qlog = big_home("fiforeopen-home")
    readers = []

    def fifo_after_rotation(src, dst):
        real_replace(src, dst)
        if src == qlog:
            os.mkfifo(qlog)
            readers.append(real_open(qlog, os.O_RDONLY | os.O_NONBLOCK))
    with patched(os, "replace", fifo_after_rotation):
        got = bounded(lambda: drive(payload(T0224), h=qh), fifo=qlog)
    piped = b""
    for r in readers:
        with contextlib.suppress(OSError):
            piped = os.read(r, 65536)
        os.close(r)
    case("⭐ #750 r2: a FIFO that appears at the path between rotation and reopen is never written: exit 2, SAID",
         (said(got), piped), ((2, True, False), b""))

    def rotated_while_waiting(create):
        h = fresh_home(f"moved-home-{create}")
        log = os.path.join(h, ".claude", LOG_NAME)
        Path(log).write_text('{"rule": "old"}\n')
        fired = []

        def flock(fd, op):
            if not fired:
                fired.append(1)
                real_replace(log, log + ".1")
                if create:
                    Path(log).write_text("")
            return real_flock(fd, op)
        with patched(fcntl, "flock", flock):
            got = bounded(lambda: drive(payload(T0224), h=h))
        return (said(got), Path(log + ".1").read_text(), [r["rule"] for r in logged(h)])
    case("⭐ #750 r2: a writer whose log was ROTATED AWAY while it waited for the lock appends to the NEW file, never "
         "to `.1` — whether the new file is not there yet or another writer already made it",
         [rotated_while_waiting(False), rotated_while_waiting(True)],
         [((2, False, False), '{"rule": "old"}\n', ["block"])] * 2)

    mh = fresh_home("moving-home")
    mlog = os.path.join(mh, ".claude", LOG_NAME)

    def always_moved(fd, op):
        with contextlib.suppress(OSError):
            real_replace(mlog, mlog + ".1")
        return real_flock(fd, op)
    t0 = time.monotonic()
    with patched(fcntl, "flock", always_moved):
        got = bounded(lambda: drive(payload(T0224), h=mh))
    took = time.monotonic() - t0
    case("#750 r2: a log path that KEEPS moving is retried only within the bound, then a failed write, SAID; exit 2",
         (said(got), took < 2.0), ((2, True, False), True))

    # ── backlog #751 (r3 Claude Y1, Y2): no exception from BUILDING the line escapes; a short write leaves no torn line
    class Unprintable:
        def __str__(self):
            raise RecursionError("injected: str() of a too-deep value")
    yh = fresh_home("unbuildable-home")
    ylog = os.path.join(yh, ".claude", LOG_NAME)
    with contextlib.redirect_stderr(io.StringIO()):
        direct = tr(lambda: log_decision(ylog, {"cwd": Unprintable()}, BLOCK, {"rule": "block"}, NOW))
    # CONTROL: the same direct call with every argument different and nothing raising DOES write — so the
    # "no log" half below is the injected failure, not a call that never writes (and each parameter is varied).
    ch = fresh_home("buildable-home")
    clog = os.path.join(ch, ".claude", LOG_NAME)
    log_decision(clog, {"cwd": "/ctl", "session_id": "s-ctl"}, ALLOW, {"rule": "allow-ctl"}, NOW + 3600)
    ctl = json.loads(Path(clog).read_text().splitlines()[-1])
    ctl_seen = (ctl.get("verdict"), ctl.get("cwd"), ctl.get("session"), ctl.get("rule"),
                ctl.get("at") == time.strftime("%Y-%m-%dT%H:%M:%S%z", time.localtime(NOW + 3600)))
    raw = json.dumps(payload(T0224)).encode()

    def dumps_fails(*a, **kw):
        raise TypeError("injected: a why field json cannot serialise")
    with patched(json, "dumps", dumps_fails):
        got = bounded(lambda: drive(raw, h=yh))
    case("⭐ #751 Y1: an exception that is not OSError/ValueError while BUILDING the log line (str() raising "
         "RecursionError; json.dumps raising TypeError) never escapes: exit 2, the failed write SAID, no traceback",
         (direct, said(got), os.path.exists(ylog), ctl_seen),
         (None, (2, True, False), False, (ALLOW, "/ctl", "s-ctl", "allow-ctl", True)))
    wh = fresh_home("short-home")
    wlog = os.path.join(wh, ".claude", LOG_NAME)
    Path(wlog).write_text('{"rule": "old"}\n')
    real_write = os.write

    def short_write(fd, data):
        return real_write(fd, data[: len(data) // 2]) if data.startswith(b'{"at"') else real_write(fd, data)
    with patched(os, "write", short_write):
        got = bounded(lambda: drive(payload(T0224), h=wh))
    after = drive(payload(T0224), h=wh)[0]
    case("⭐ #751 Y2: a SHORT os.write is a failed write, SAID, and leaves no torn line: exit 2 both times, and the "
         "next decision is a whole JSON line right after the old one",
         (said(got), after, [r["rule"] for r in logged(wh)]), ((2, True, False), 2, ["old", "block"]))

    # ── backlog #848: A LIVE AGENT IS NOT A WATCHER — the 12-06 13:44 stop replayed ──────────────────────────────────
    # MEASURED 12-06: an interactive session lists every teammate as `type: teammate, status: running` and never
    # drops one (89 such entries at the 13:45 allow), so (a) alone excused a stop over a builder idle for 5 h 26 min.
    # Each world here is built in the case; `builders` is the injected answer of the ledger pass.
    mate = [{"id": "build-811-s1b-t11@s", "type": "teammate", "status": "running", "description": "build"}]
    # r1: a background shell RUNNING the watchdog command is no longer cover — only a fresh heartbeat is. These two
    # shells are the reviewers' probes: the real command, and a `printf` of its text (r1 H1 forged cover).
    wd_from = [{"id": "bwd1", "type": "shell", "status": "running", "description": "Watch builders",
                "command": "python3 scripts/agent-watchdog.py 30 --from-ledger"}]
    printf = [{**wd_from[0], "id": "bwd2", "command": "printf 'python3 scripts/agent-watchdog.py 30 --from-ledger'"}]
    WT = "/m/.claude/worktrees/build-811-s1b-t11"
    B848 = ([("build-811-s1b-t11", WT, "uncommitted changes")], "/m", None)
    asked = []
    mains = []

    def bl(ans=B848):
        def f():
            asked.append(1)
            if isinstance(ans, Exception):
                raise ans
            return ans
        return f

    def cover(*paths):
        def f(main_dir):
            mains.append(main_dir)
            if paths and isinstance(paths[0], Exception):
                raise paths[0]
            return {os.path.realpath(x) for x in paths}
        return f

    def vb(doc, ans=B848, gh=None, cache_text=None, beats=None):
        try:
            return decide_why(doc, NOW, cache(60) if cache_text is None else cache_text, gh or gh_says(),
                              builders=bl(ans), beats=beats or cover())
        except Exception as exc:  # noqa: BLE001 - the raise IS the observation
            return f"raised {type(exc).__name__}: {exc}", "", {}

    verdict, msg, why = vb(payload(T0229, mate))
    case("⭐ #848 replay 13:44: a running teammate, the ledger's builder has uncommitted changes, NO watchdog → BLOCK, "
         "naming the builder and the one-line arm command",
         (verdict, "build-811-s1b-t11" in msg, "agent-watchdog.py 30 --from-ledger" in msg, why.get("rule")),
         (BLOCK, True, True, "watch"))
    case("⭐ #848 identity: the SAME stop with no in-flight builder in the ledger → ALLOW by (a), as before",
         vb(payload(T0229, mate), ([], "/m", None))[0], ALLOW)
    mains.clear()
    case("⭐ #848 r1: the same stop with a FRESH heartbeat naming the builder's worktree → ALLOW, and the heartbeats "
         "asked are the ledger's main checkout's",
         (vb(payload(T0229, mate), beats=cover(WT))[0], mains), (ALLOW, ["/m"]))
    case("⭐ #848 r1 H1 probes: a live shell running the watchdog command, or a `printf` of its text, is NOT cover "
         "without a heartbeat → BLOCK",
         [vb(payload(T0229, mate + wd_from))[0], vb(payload(T0229, mate + printf))[0]], [BLOCK, BLOCK])
    case("#848 a `subagent` entry is an agent too: a pending subagent over an unwatched builder → BLOCK",
         vb(payload(T0229, agent))[0], BLOCK)
    case("⭐ #848 r1 H1 prefix probe: a heartbeat watching `build-x-r2` does not cover `build-x`; nor does a PARENT "
         "directory or a child of it → BLOCK each",
         [vb(payload(T0229, mate), ([("build-x", "/m/wt/build-x", "uncommitted changes")], "/m", None),
             beats=cover(c))[0] for c in ("/m/wt/build-x-r2", "/m/wt", "/m/wt/build-x/src")], [BLOCK] * 3)
    case("#848 heartbeats that cannot be read (the reader raises) cover nothing → BLOCK, never a crash",
         vb(payload(T0229, mate), beats=cover(OSError("EACCES")))[0], BLOCK)
    # backlog #1128: what the refusal says. Each fact by its letter, as the ledger pass and the heartbeats report it.
    facts = {"s": ("s1", "/w/s1", "uncommitted changes"),
             "t": ("t1", "/w/t1", "a file changed 3 min ago"),
             "m": ("m1", "/w/m1", "NOT MEASURED within the ledger pass's time budget"),
             "r": ("r1", "/w/r1", "NOT READ (CannotRun: the walk of /w/r1 passed its time budget)"),
             "b": ("b1", "", "NOT WATCHABLE: no worktree"),
             "l": "ledger line 4 unreadable (no id) — kept, NOT SHOWN",
             "d": ".claude/inflight.jsonl is not a regular file — NOT READ (a pipe would block the hook)",
             "u": "the main checkout could not be named (exit 124: the budget was spent)"}
    # The refusal's own words, each a literal here and not the constant the code prints: the head, one sentence for
    # each fact by its letter (`says` writes the one that names the ids no heartbeat covers), and the ONE remedy.
    head = "⛔ IDLE STOP REFUSED (backlog #848): a background agent is live, and one that goes idle wakes no one. "
    whole, missing = "The in-flight ledger was NOT READ whole: ", "; a builder may be missing here."
    said = {"s": "In flight (uncommitted changes or a recent change): s1.",
            "st": "In flight (uncommitted changes or a recent change): s1, t1.",
            "m": "m1: NOT MEASURED within the ledger pass's time budget; may be in flight.",
            "r": "r1: NOT READ (CannotRun: the walk of /w/r1 passed its time budget); may be in flight.",
            "b": "NOT WATCHABLE: b1 (a live agent bears the id; its ledger entry has no worktree).",
            "l": whole + "ledger line 4 unreadable (no id) — kept, NOT SHOWN" + missing,
            "d": whole + ".claude/inflight.jsonl is not a regular file — NOT READ (a pipe would block the hook)" + missing,
            "u": whole + "the main checkout could not be named (exit 124: the budget was spent)" + missing,
            "h": "The heartbeats were NOT READ (OSError: EACCES), so whether a watchdog runs is not known."}
    remedy = (" DO: (1) Settle what the ledger has wrong: give an entry its worktree, or correct it (python3 "
              "scripts/session-state.py --set-worktree <ID> <PATH>), and close a finished builder's entry (python3 "
              "scripts/session-state.py --done=<ID>). (2) Then run `python3 scripts/agent-watchdog.py 30 --from-ledger` "
              "as ONE BACKGROUND Bash job (run_in_background); if that exact command is already your running job, read "
              "its output instead of starting a second. It reads the main checkout's ledger itself and watches every "
              "builder in flight there. (3) If it exits at once, its output says what it could not watch or read: "
              "correct that as in (1), or in the main checkout's .claude/inflight.jsonl, and run (2) again; while a "
              "builder stays unwatchable, run the command that the output gives for the others.")

    def told(given):
        """What is said when the facts `given` hold ("h": the heartbeats could not be read), with the head and the
        remedy, where they are word for word the literals above, shown as `<HEAD>` and `<DO>`."""
        doc_v, m, _w = vb(payload(T0229, mate),
                          ([facts[k] for k in given if k in "stmrb"], "/m",
                           next((facts[k] for k in given if k in "ldu"), None)),
                          beats=cover(OSError("EACCES")) if "h" in given else cover())
        return doc_v, m.replace(head, "<HEAD>").replace(remedy, "<DO>")

    def says(*parts):
        return BLOCK, "<HEAD>" + " ".join(said[k] if k in said else
                                          f"No heartbeat that counts names the worktree of {k}." for k in parts) + "<DO>"
    table = {"s": ("s", "s1"), "m": ("m", "m1"), "r": ("r", "r1"), "b": ("b",), "l": ("l",), "d": ("d",), "u": ("u",),
             "sh": ("s", "h"), "mh": ("m", "h"), "rh": ("r", "h"), "bh": ("b", "h"),
             "lh": ("l", "h"), "dh": ("d", "h"), "uh": ("u", "h"),
             "st": ("st", "s1, t1"), "sm": ("s", "m", "s1, m1"), "ms": ("s", "m", "s1, m1"),
             "sr": ("s", "r", "s1, r1"), "mr": ("m", "r", "m1, r1"), "sb": ("s", "b", "s1"), "sl": ("s", "l", "s1"), "sd": ("s", "d", "s1"),
             "ml": ("m", "l", "m1"), "bl": ("b", "l"), "smbl": ("s", "m", "b", "l", "s1, m1"),
             "sth": ("st", "h"), "smh": ("s", "m", "h"), "srh": ("s", "r", "h"),
             "sbh": ("s", "b", "h"), "slh": ("s", "l", "h"), "sdh": ("s", "d", "h"), "blh": ("b", "l", "h")}
    case("⭐ backlog #1128: the refusal says each fact that holds, the same alone and beside others, and then ONE "
         "remedy, word for word the same in every state",
         {k: told(k) for k in table}, {k: says(*v) for k, v in table.items()})
    case("backlog #1128: heartbeats that could not be read, over a ledger read whole with no builder in flight → ALLOW",
         told("h"), (ALLOW, ""))
    asked.clear()
    case("⭐ #848 no live agent → the ledger is never read: a running shell alone still ALLOWS, 0 ledger reads",
         (vb(payload(T0229, shell))[0], len(asked)), (ALLOW, 0))
    asked.clear()
    case("#848 a FINISHED teammate is not a live agent: the ledger is not read, and (a) finds nothing → BLOCK",
         (vb(payload(T0229, [{**mate[0], "status": "completed"}]))[2].get("rule"), len(asked)), ("block", 0))
    verdict, msg, why = vb(payload(T0229, mate), ([], "/m", "ledger line 4 unreadable"))
    case("⭐ #848 a ledger that cannot be read whole, with an agent live and NO watchdog → BLOCK naming the problem "
         "and the file to correct, and recommending `--from-ledger` (it exits at once on that ledger, naming the fault)",
         (verdict, "ledger line 4 unreadable" in msg, "the main checkout's .claude/inflight.jsonl" in msg,
          "agent-watchdog.py 30 --from-ledger" in msg, why.get("rule")),
         (BLOCK, True, True, True, "watch"))
    verdict, msg, why = vb(payload(T0229, mate), (B848[0], "/m", "ledger line 4 unreadable"), beats=cover("/m/x"))
    case("⭐ #848 r1 H3 probe: the same unread ledger with an UNRELATED watchdog's heartbeat → BLOCK; the advice "
         "is `--from-ledger`, and no command by name",
         (verdict, "agent-watchdog.py 30 --from-ledger" in msg, WT in msg, why.get("builders")),
         (BLOCK, True, False, ["build-811-s1b-t11"]))
    case("⭐ #848 r1 H3: an unread ledger with a heartbeat covering EVERY builder it could read → still BLOCK",
         vb(payload(T0229, mate), (B848[0], "/m", "ledger line 4 unreadable"), beats=cover(WT))[0], BLOCK)
    verdict, msg, why = vb(payload(T0229, mate), RuntimeError("boom"))
    case("⭐ #848 a ledger pass that RAISES is NOT READ → BLOCK naming it, never a crash, never an allow",
         (verdict, "NOT READ" in msg, "boom" in msg), (BLOCK, True, True))
    case("⭐ #848 the anti-nag rule holds: the continuation (`stop_hook_active`) of the 13:44 stop is ALLOWED, an "
         "unread ledger's too",
         [vb(payload(T0229, mate, stop_hook_active=True))[0],
          vb(payload(T0229, mate, stop_hook_active=True), ([], "/m", "line 4"))[0]], [ALLOW, ALLOW])
    case("#848 a usage stop still allows over an unwatched builder",
         vb(payload(T0229, mate), cache_text=cache(100, at=NOW))[0], ALLOW)
    case("#848 a started CI check does not excuse an unwatched builder: CI wakes no one when the builder idles",
         vb(payload(T0229, mate), gh=gh_says(0, pend))[0], BLOCK)
    two = ([B848[0][0], ("fix-9", "/m/.claude/worktrees/fix-9", "a file changed 3 min ago")], "/m", None)
    verdict, msg, why = vb(payload(T0229, mate), two, beats=cover(WT))
    case("⭐ #848 a heartbeat over ONE of two builders leaves the other unwatched → BLOCK naming only that one",
         (verdict, why.get("builders"), "build-811-s1b-t11" in msg), (BLOCK, ["fix-9"], False))
    case("#848 the default (no `builders` given) reads no ledger: decide() keeps its four-argument meaning",
         decide(payload(T0229, mate), NOW, cache(60), gh_says())[0], ALLOW)
    case("#848 decide() forwards `builders` and `beats`: unwatched → BLOCK; both covered → ALLOW",
         [decide(payload(T0229, mate), NOW, cache(60), gh_says(), lambda: two)[0],
          decide(payload(T0229, mate), NOW, cache(60), gh_says(), lambda: two,
                 cover(WT, "/m/.claude/worktrees/fix-9"))[0]], [BLOCK, ALLOW])
    # main() end to end over a REAL ledger, a REAL dirty worktree, and REAL heartbeat files in the repo's git dir
    WD = _watchdog()
    wt848 = os.path.join(tmp, "wt848")
    subprocess.run(["git", "init", "-q", wt848], check=True)
    # The ledger spells the worktree through a SYMLINK, so its spelling differs from the realpath on EVERY platform —
    # on a Linux runner tmp is already real, and comparing the raw spelling survived there (backlog #848 r1 L2, CI).
    os.symlink(tmp, os.path.join(tmp, "via-link"))
    led848 = os.path.join(tmp, "via-link", "wt848")
    Path(wt848, "edit.py").write_text("x = 1\n")
    os.makedirs(os.path.join(repo, ".claude"), exist_ok=True)
    led = os.path.join(repo, ".claude", "inflight.jsonl")
    Path(led).write_text(json.dumps({"id": "build-x", "what": "w", "worktree": led848}) + "\n")
    beats_dir = WD.beat_dir(repo)
    try:
        # Phase 6: a heartbeat covers only while its <pid>.lock is HELD. The self-test holds it itself, through the
        # watchdog's own `hold_beat` on a descriptor of THIS process (a flock is per open file description, so the
        # hook's probe — in this process or in the launcher's — is refused while it is held), and releases it in `finally`.
        held_fds: "list[int]" = []

        def release():
            while held_fds:
                os.close(held_fds.pop())

        # backlog #865 r2 H1: the hook also requires the heartbeat's pid ALIVE, so the default pid is THIS process
        # (alive, and the holder of the lock it takes), never a synthetic one no process bears.
        def beat(at=NOW, quiet_min=30, watches=None, pid=os.getpid(), d=None, lock="held"):
            """One heartbeat file as a watchdog writes it — fresh at NOW, watching the REALPATH of wt848 (on macOS tmp
            is /var → /private/var, so the ledger's spelling is NOT the realpath) — and its <pid>.lock: "held" (by
            `hold_beat`, as a live watchdog holds it), "file" (present, nobody holds it: a dead watchdog's) or None.
            The lock is taken BEFORE the heartbeat is written, the watchdog's own order: `hold_beat` removes any
            `<pid>.json` already there (backlog #848 R4-1, a reused pid)."""
            release()
            d = beats_dir if d is None else d
            shutil.rmtree(d, ignore_errors=True)
            os.makedirs(d)
            if lock == "held":
                held_fds.append(WD.hold_beat(d, pid))
            elif lock == "file":
                Path(d, f"{pid}.lock").write_text("")
            Path(d, f"{pid}.json").write_text(json.dumps({
                "pid": pid, "quiet_min": quiet_min, "updated_at": at,
                "watches": [os.path.realpath(wt848)] if watches is None else watches}))

        shutil.rmtree(beats_dir, ignore_errors=True)
        rc, err = drive(payload(T0229, mate))
        rows = logged(home)
        case("⭐ #848 main: a teammate + a ledger builder with an uncommitted file → exit 2, the arm command on stderr, "
             "and the log names rule `watch` and the builder",
             (rc, "agent-watchdog.py 30 --from-ledger" in err, rows[-1].get("rule") if rows else None,
              rows[-1].get("builders") if rows else None), (2, True, "watch", ["build-x"]))
        beat()
        covered = drive(payload(T0229, mate))
        release()
        case("⭐ #848 p6 main: a fresh heartbeat whose <pid>.lock is HELD and names the worktree's realpath exits 0, "
             "silent; the same stop once the lock is released exits 2",
             (covered, drive(payload(T0229, mate))[0]), ((0, ""), 2))
        beat(at=NOW - WD.BEAT_FRESH_S - 1)
        stale = drive(payload(T0229, mate))[0]
        beat(at=NOW + WD.BEAT_FRESH_S + 1)
        future = drive(payload(T0229, mate))[0]
        beat(pid=4849, lock=None)
        gone = drive(payload(T0229, mate))[0]
        beat(quiet_min=1440)
        day = drive(payload(T0229, mate))[0]
        case("⭐ #848 r1 main: a heartbeat that is STALE (> BEAT_FRESH_S old), from the future, of a DEAD pid, or of a "
             "1440-minute watchdog (r1 M1 probe) covers nothing → exit 2 each",
             [stale, future, gone, day], [2, 2, 2, 2])
        beat(lock="file")
        unheld = drive(payload(T0229, mate))[0]
        beat(at=NOW + 120)
        ahead = drive(payload(T0229, mate))[0]
        beat(at=NOW + WD.BEAT_SKEW_S)
        skew = drive(payload(T0229, mate))[0]
        case("⭐ #848 p6 main: a fresh heartbeat whose lock NOBODY holds covers nothing, nor a held one stamped 120 s in "
             "the future → exit 2 each; held and BEAT_SKEW_S ahead still covers → exit 0",
             [unheld, ahead, skew], [2, 2, 0])
        Path(led).write_text(json.dumps({"id": "build-x", "what": "w", "worktree": led848}) + "\n"
                             + json.dumps({"id": "build-811-s1b-t11", "what": "no worktree declared"}) + "\n")
        beat()
        rc, err = drive(payload(T0229, mate))
        case("⭐ #848 r2 M1: a ledger entry with NO worktree whose id is a LIVE teammate's name is NOT WATCHABLE → exit 2 "
             "naming it and the repair (--set-worktree), though a fresh heartbeat covers every other builder",
             (rc, "NOT WATCHABLE" in err, "build-811-s1b-t11" in err, "--set-worktree" in err), (2, True, True, True))
        other = [{**mate[0], "id": "someone-else@s"}]
        case("#848 r2 M1 identity: the same worktree-less entry when no live agent bears its name → exit 0 (an owner "
             "wait or a spec entry is not a builder)", drive(payload(T0229, other))[0], 0)
        Path(led).write_text(json.dumps({"id": "build-x", "what": "w", "worktree": led848}) + "\n")
        blind = WD.NOT_WATCHABLE
        case("#848 r2 M1: a NOT WATCHABLE builder (empty worktree) is never covered — not even by a heartbeat naming "
             "the current directory, which is what realpath('') would be",
             vb(payload(T0229, mate), ([("b", "", blind)], "/m", None), beats=cover(os.path.realpath("")))[0], BLOCK)
        beat()
        ticks2 = iter([0.0])
        with contextlib.redirect_stderr(io.StringIO()) as err2:
            rc = main(["--hook"], json.dumps(payload(T0229, mate)).encode(), NOW, home, repo, gh_says(),
                      builders=lambda: ([("build-x", wt848, "uncommitted changes")], repo, None),
                      clock=lambda: next(ticks2, 1e6))
        case("⭐ #848 r2 H2: the heartbeat read shares main's ONE deadline — past it, a fresh heartbeat of a live "
             "watchdog covers nothing and the stop BLOCKS once",
             (rc, "build-x" in err2.getvalue()), (2, True))
        t1128 = [0.0]

        def main_1128(**kw):
            with contextlib.redirect_stderr(io.StringIO()) as e:
                code = main(["--hook"], json.dumps(payload(T0229, mate)).encode(), NOW, home, repo, gh_says(),
                            clock=lambda: t1128[0], **kw)
            return code, "heartbeats were NOT READ" in e.getvalue(), "No heartbeat that counts" in e.getvalue()

        def read_at(t):
            """main started at 1000 s, with a ledger pass that ends `t` seconds later."""
            t1128[0] = 1000.0

            def ends_at():
                t1128[0] = 1000.0 + t
                return [("build-x", wt848, "uncommitted changes")], repo, None
            return main_1128(builders=ends_at)

        case("⭐ backlog #1128: the heartbeats are read until LEDGER_BUDGET_S from main's first line and no later — "
             "just before it a fresh heartbeat covers → exit 0; at it → exit 2, saying NOT READ",
             [read_at(WD.LEDGER_BUDGET_S - 0.01), read_at(WD.LEDGER_BUDGET_S)],
             [(0, False, False), (2, True, False)])
        release()
        shutil.rmtree(beats_dir)
        no_folder = main_1128()
        Path(beats_dir).write_text("")
        not_a_folder = main_1128()
        os.remove(beats_dir)
        beat()
        case("backlog #1128 main: no heartbeat folder → exit 2, no heartbeat that counts; something there that cannot be "
             "listed → exit 2, saying NOT READ", [no_folder, not_a_folder], [(2, False, True), (2, True, False)])
        slow_calls: "list[float]" = []

        def slow_status(_wt, timeout_s=0.0):
            slow_calls.append(timeout_s)
            t1128[0] += timeout_s
            raise WD.CannotRun("git status did not answer")

        Path(led).write_text("".join(json.dumps({"id": i, "what": "w", "worktree": led848}) + "\n"
                                     for i in ("build-x", "build-y", "build-z")))
        real_status, WD.git_dirty = WD.git_dirty, slow_status
        try:
            t1128[0] = 0.0
            used_up = main_1128()
            release()
            t1128[0] = 0.0
            used_up_unheld = main_1128()
        finally:
            WD.git_dirty = real_status
        Path(led).write_text(json.dumps({"id": "build-x", "what": "w", "worktree": led848}) + "\n")
        case("⭐ backlog #1128: a ledger pass that uses up ALL its time (2 of 3 worktrees asked) leaves time for the "
             "heartbeats — a fresh one still covers → exit 0; the same with its lock released → exit 2, naming the "
             "missing heartbeat",
             (used_up, used_up_unheld, len(slow_calls)), ((0, False, False), (2, False, True), 4))
        beat(at=NOW - WD.BEAT_FRESH_S + 5)
        case("#848 r1 main identity: a heartbeat just inside BEAT_FRESH_S still covers → exit 0",
             drive(payload(T0229, mate))[0], 0)
        def drive_b(beats_fn):
            with contextlib.redirect_stderr(io.StringIO()):
                return main(["--hook"], json.dumps(payload(T0229, mate)).encode(), NOW, home, repo, gh_says(),
                            beats=beats_fn)

        over_file = drive_b(lambda _m: set())
        shutil.rmtree(beats_dir, ignore_errors=True)
        no_file = drive_b(lambda _m: {os.path.realpath(wt848)})
        case("#848 main forwards an injected `beats`: it is the ONLY cover asked — empty over a fresh heartbeat file → "
             "exit 2; the builder's realpath with no file at all → exit 0",
             [over_file, no_file], [2, 0])
        beat()
        ticks = iter([0.0])

        def spent():
            return next(ticks, 1e6)

        err = io.StringIO()
        with contextlib.redirect_stderr(err):
            rc = main(["--hook"], json.dumps(payload(T0229, mate)).encode(), NOW, home, repo, gh_says(), clock=spent)
        case("⭐ #848 r1 H4: the ledger pass's deadline starts at main's FIRST line — a clock that has passed it by the "
             "time the ledger is read means NOTHING is read (no git call is made), and the stop BLOCKS once naming the "
             "spent budget, though a fresh heartbeat covers the builder",
             (rc, "time budget" in err.getvalue()), (2, True))
        shutil.rmtree(beats_dir, ignore_errors=True)
        os.remove(os.path.join(wt848, "edit.py"))
        old = time.time() - 3 * 3600
        for dp, dn, fn in os.walk(wt848):
            for n in dn + fn:
                os.utime(os.path.join(dp, n), (old, old))
        os.utime(wt848, (old, old))
        case("⭐ #848 main identity: the SAME ledger once the worktree is clean and quiet for 3 h → exit 0 by (a)",
             drive(payload(T0229, mate), now=time.time())[0], 0)
        Path(wt848, "edit.py").write_text("x = 3\n")
        old = time.time() - 10 * 86400
        for dp, dn, fn in os.walk(wt848):
            for n in dn + fn:
                os.utime(os.path.join(dp, n), (old, old))
        os.utime(wt848, (old, old))
        case("⭐ #848 r1 M2: a DIRTY builder whose newest change is 10 days old is abandoned, not in flight → exit 0 "
             "by (a)", drive(payload(T0229, mate), now=time.time())[0], 0)
        os.remove(led)

        # ── END TO END: the launcher, the real `run_gh`, a stub `gh` on PATH ─────────────────────────────────────────────
        e2e = os.path.join(tmp, "e2e")
        os.makedirs(os.path.join(e2e, ".claude", "hooks"))
        os.makedirs(os.path.join(e2e, "scripts"))
        shutil.copy(ROOT / ".claude" / "hooks" / "check-idle-stop.sh", os.path.join(e2e, ".claude", "hooks"))
        for dep in (Path(__file__).name, "check-usage-pace.py", "bounded_read.py", "agent-watchdog.py",
                    "session-state.py"):
            shutil.copy(Path(__file__).resolve().parent / dep, os.path.join(e2e, "scripts"))
        subprocess.run(["git", "init", "-q", e2e], check=True)
        bindir = os.path.join(tmp, "bin")
        os.makedirs(bindir)

        def launcher(doc, gh_rc=0, gh_out=DONE_CI):
            Path(bindir, "gh").write_text(f"#!/bin/sh\ncat <<'JSON'\n{gh_out}\nJSON\necho 'stub gh says no' >&2\n"
                                          f"exit {gh_rc}\n")
            os.chmod(os.path.join(bindir, "gh"), 0o755)
            env = {**os.environ, "HOME": os.path.join(tmp, "e2e-home"), "PATH": bindir + os.pathsep + os.environ["PATH"]}
            p = subprocess.run(["bash", os.path.join(e2e, ".claude", "hooks", "check-idle-stop.sh")], env=env,
                               input=json.dumps(doc), capture_output=True, text=True, timeout=30)
            return p.returncode, p.stderr

        rc, err = launcher(payload(T0229))
        case("⭐ END TO END: `.claude/hooks/check-idle-stop.sh` on the 02:29 replay, a stub `gh` on PATH answering "
             "'no pending check' → exit 2, the reason on stderr", (rc, "IDLE STOP REFUSED" in err), (2, True))
        case("END TO END: the same launcher with a running job in the payload exits 0, silent",
             launcher(payload(T0229, shell)), (0, ""))
        Path(e2e, ".claude", "inflight.jsonl").write_text(json.dumps({"id": "build-e2e", "worktree": wt848}) + "\n")
        Path(wt848, "edit.py").write_text("x = 2\n")
        rc, err = launcher(payload(T0229, mate + wd_from))
        case("⭐ #848 END TO END: the launcher over a live teammate, a watchdog SHELL but no heartbeat, and the copied "
             "repo's ledger naming a dirty worktree → exit 2, naming the builder and the arm command (the watchdog and "
             "session-state load beside the hook)", (rc, "build-e2e" in err, "agent-watchdog.py 30 --from-ledger" in err),
             (2, True, True))
        beat(at=time.time(), d=WD.beat_dir(e2e))
        case("#848 END TO END: the same launcher once a fresh heartbeat whose lock is held names the worktree exits 0, "
             "silent",
             launcher(payload(T0229, mate)), (0, ""))
        shutil.rmtree(WD.beat_dir(e2e), ignore_errors=True)
        rc, err = launcher(payload(T0229), gh_rc=1)
        case("⭐ END TO END: the real `run_gh` over a `gh` that exits 1 → exit 2, naming (c) and gh's own stderr",
             (rc, "(c)" in err, "stub gh says no" in err), (2, True, True))
        rc, err = launcher(payload(T0229), gh_out=pend)
        case("END TO END: the real `run_gh` over a `gh` that lists a pending check → exit 0", (rc, err), (0, ""))
        # ── run_gh itself: a `gh` that cannot start, and one that does not answer in time ────────────────────────────────
        case("run_gh in a directory that does not exist is (-1, why), not a crash",
             tr(lambda: run_gh(os.path.join(tmp, "no-such-dir"))), (-1, "gh could not run (FileNotFoundError)"))
        Path(bindir, "gh").write_text("#!/bin/sh\nexec sleep 5\n")
        old_path = os.environ["PATH"]
        os.environ["PATH"] = bindir + os.pathsep + old_path
        try:
            slow = bounded(lambda: [run_gh(repo, timeout_s=0.3), run_gh(repo, timeout_s=0.31)], secs=2.5)
        finally:
            os.environ["PATH"] = old_path
        case("⭐ run_gh is bounded by its timeout: a `gh` that sleeps 5 s is (-1, TimeoutExpired) at two timeouts",
             slow, [(-1, "gh could not run (TimeoutExpired)")] * 2)
    finally:
        release()
    shutil.rmtree(tmp, ignore_errors=True)

    print(f"\n{ok}/{ok + fail} self-test cases passed")
    return 0 if fail == 0 else 1


if __name__ == "__main__":
    sys.exit(_self_test() if "--self-test" in sys.argv else main())
