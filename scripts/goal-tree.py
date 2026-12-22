#!/usr/bin/env python3
"""The goal tree, logged: why each thread of work exists, what state it is in, and how that changed.

    python3 scripts/regen-pages.py --page goal-tree          # build the SERVED page (the Refresh button, /goal-tree)
    python3 scripts/goal-tree.py --print                     # print the tree (what /goal-tree runs after the build)
    python3 scripts/goal-tree.py --page --out <file>         # a preview from THIS tree; the served page is refused
                                                             # here unless REGEN_MAIN_CHECKOUT is set (backlog #610)
    python3 scripts/goal-tree.py --self-test                 # 946 cases
    (an Owed item's prerequisite is DECLARED on its ledger entry: `session-state.py --add … --after 'PR #N'`
    or `--after none`, `--set-after <id> <refs>` later; this script reads it, never prose — backlog #650)

WHY THIS EXISTS (backlog #363). Asked 2026-10-28 03:41: *"I wonder if this kind of goal tree is logged
every so often (periodically in time or when meaningful changes are made) and I can see the page to learn
how your work has been progressed, the page can be ideal dashboard."* `/goal-tree` printed the tree in
chat and nothing kept it; the work-lines page drew only plans armed with `begin-plan.py`, and none had
been armed since 2026-10-25, so it showed nothing of the work the owner was watching.

⛔ TWO KINDS OF FACT, AND THE PAGE NEVER MIXES THEM.
  * the RELATIONS — which goal a thread serves, and as a fix, a blocker, bookkeeping or a side job — are
    DECLARED by hand in `docs/goal-threads.md`. No tool can see WHY a PR exists; pretending to infer it
    would print a plausible tree that is believed.
  * the STATES — merged (with its SHA), open (draft, mergeability, checks), in flight, closed — are
    DERIVED at snapshot time from `git log origin/master` subjects, `gh pr list` and
    `.claude/inflight.jsonl`. A thread whose backlog rows ALL carry a fate MARKER in their Status cell — a
    bold, capital SUPERSEDED or WITHDRAWN leading the cell, or led by a closing glyph — prints ✖ instead of
    the merge's ✅ (backlog #484; the word anywhere else in the cell is prose, not a fate). An unread
    backlog, or a row it does not have, makes such a leaf CANNOT RUN, never ✅. A declared `waits on …` is
    shown as DECLARED, never as a derived state.

⛔ CANNOT RUN IS NEVER A STATE THAT GETS LOGGED AS ONE. When `git fetch`, `git log` or `gh` fails, every
leaf that needed it says CANNOT RUN in the tree that is printed, and the snapshot is NOT appended (exit
2): a logged "CANNOT RUN" would then read, in the timeline, as a state flip and back. The page keeps the
last complete snapshot and says above it that the live read failed, and why.

⭐ THE LOG STAYS MEANINGFUL: a snapshot whose tree equals the newest logged one (ignoring its time and
the master head it was read at) is not appended. The timeline therefore lists changes, not readings.
The log is `.claude/goal-tree-log.jsonl` in the MAIN checkout (`session-state.main_checkout`): git-ignored,
so a log appended on every merge churns no tracked file, and one log however many worktrees append.

⭐ NEEDS YOU, at the top of the page (owner decision D1, 2026-10-28): decisions and actions only the owner can
take, open now, in TWO groups — blocking now, waiting until picked (comprehensibility-suite Task 5, spec §6.1) — from
four sources, each read by its owner's code and never a copy of it (⟳
dashboard-retire S2: the old dashboard store is no longer read — an ask is a file in `docs/asks/`):
  * the open ask files in `docs/asks/` — the gate's `read_asks()`, its ONE reader — each shown with its
    options and, when its decision block is malformed or missing, a warning (dashboard-retire S1);
  * in-flight entries marked `WAITS-ON-OWNER:` — `session-state.waits_on_owner()`, main checkout's ledger;
  * backlog rows whose status is `needs-you`, or pending rows still marked NEEDS-OWNER (`needs_owner`, backlog
    #471), parsed by `gen-backlog-page.parse`, with
    any line that parser refused to read reported as unreadable; a row whose status says it was settled after
    its marker is FLAGGED "may already be settled" with the remedy, and stays listed (backlog #496);
  * a living spec or plan whose `**Status:**` says needs-you — `check-goal-status.living_documents`, the ONE
    Status grammar (comprehensibility-suite Task 4, `needs_from_documents`).
"Nothing waits on you" is said only when ALL FOUR were read; a source that cannot be read — or that holds
even one record it cannot read (a truncated ledger line, an ask file the reader names, a refused backlog
line) — is NOT READ, its readable items are still shown, and the snapshot is not logged, like any other
CANNOT RUN (round 1 X1). The ANSWERED asks are a second read, behind one mark (a row an ask already answered); when
it fails, the mark's own line says so and no group is NOT READ (backlog #900); an ask file only it found unreadable
is an asks problem like any other.
Each item names its kind, decision or ACTION (X4: `NEEDS-OWNER-ACTION`,
`WAITS-ON-OWNER: ACTION:`), inside its group. ⛔ ROUND 2 REDESIGN: no meaning is read out of prose —
items merge only on a DECLARED identity (`decision: backlog #N` / `action: backlog #N`, row AND kind),
each merged source keeping its own text, link and count; a count comes only from `(answers-open: N)`
("several" only where a source says "several answers"); and a row whose tail names a decided or closed
`backlog #N` is flagged "may already be answered", never hidden (C2, Y4). ROUND 3: an item's kind is its OWN
marker, and an identity token that disagrees with it is a CONFLICT shown on the page, never a merge (Z1);
identity and count are read from the WHOLE source entry, an ask file's body included, before the display text
is shortened (Z2).

⭐ IT ABSORBED THE WORK-LINES PAGE (backlog #389, the owner's decision D2): a "PLANS NOT TICKED CLOSED" section
lists every plan in a line that still owes something — its progress, its last touch, what it branched from and
the line's objective — read through gen-work-lines' plan reader (`read_plans_noted`, `build_forest`,
`line_state`), never a copy. A frozen record of the retired page (plan contents withheld pending backlog #194) is at `/work-lines-archive`, linked from
the timeline. One page now answers "which threads are live".

⭐ WHEN, AND WHAT IS CURRENT (backlog #497). Asked 2026-11-04 01:00: *"current … goal-tree.html doesn't show merged
time for listed PRs and do not show parked and queued (planned) tasks for each goals / it would be nice to have
collaps/expand button for older merged PRs / To highlight current or near-term future or recent past tasks, older or
not planned (in near-term) backlogs can be in collapsed view"*. A merged leaf says when (`merged 11-03 19:09 · <sha>`,
the owner's local minute, from master's committer date or gh's `mergedAt`; unread says `time unread`). Each leaf is in
ONE bucket (`bucket`): now, parked, queued and recent are drawn; older and later fold into a closed `<details>` on the
page and into a `… N older` / `… N later` count line in --print, from ONE block structure (`tree_blocks`). The bucket is
computed when the tree is DRAWN and never stored, so a merge crossing the 48 h line logs no snapshot.

THE PAGE IS A REPLAY (round 2 Y7): the tree and the timeline are the stored snapshots, and the page says
which snapshot and how to refresh it; NEEDS YOU is read live whenever this run took a snapshot.

TRIGGERS: `/goal-tree` (`.claude/commands/goal-tree.md`) runs it before printing; the PostToolUse hook
`.claude/hooks/regen-pages.sh` (`scripts/regen-pages.py`) runs it — with every other generated page —
after `gh pr merge`, and alone after an edit of the threads file; the page's Refresh button runs it with
no arguments.

⚠ BOUNDS, stated. A backlog-only thread finds its PR by the `(backlog #N)` subject tail on master — or a list tail,
`(backlog #515, #611)` / `(backlog #12, backlog #13)` (`_subject_names_row`), which counts as a row's merge only
when that row is ✅ in its Status cell (`_subject_merges_row`, r2 X3: a list names rows a PR only touched) — and by
`backlog #N` in an open PR's title; a PR that names its row any other way is not found, and the thread reads
"no PR names it yet" unless every live row it names is ✅ in its Status cell and no live ledger entry names it
(backlog #689), when it reads ✅ by the cell (`by_cell`, bucketed older: it has no merge time). That ✅ is read from the checkout the script runs in, so a
branch that ticks its own row reads ✅ there before its PR opens (the agenda's accepted r3 F2 limit); the pages render
from a fresh origin/master. With git or gh unread such a leaf reads CANNOT RUN, the stricter reading, unlike an agenda
step. The in-flight ledger is matched by (KIND, number) (`_ledger_refs`): an entry's
declared `thread` refs, else the `PR #N` / `backlog #N` in its id and text. A bare `#424` or an id's `-424` names
nothing, so such an entry shows IN FLIGHT UNDER NO GOAL rather than on a guessed thread. `gh pr list --state all` is capped at
ALL_LIMIT, so an old PR beyond it reads NOT FOUND, never a guessed state.

EXIT CODES (repo convention): 0 = done · 1 = `docs/goal-threads.md` or the log is malformed ·
2 = CANNOT RUN (a source could not be read, or there is nothing to render).
"""
from __future__ import annotations

import argparse
import contextlib
import datetime as _dt
import html
import importlib.util
import io
import json
import os
import pathlib
import re
import sys
import threading
import time

SCRIPTS = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(SCRIPTS))
import ask_answerer  # noqa: E402
import page_chrome  # noqa: E402
import page_markup  # noqa: E402
import suite_stop  # noqa: E402
import backlog_status as _BS  # noqa: E402  (backlog #471: the four values, ONE module object with the page parser's)

ROOT = SCRIPTS.parent
THREADS_REL = "docs/goal-threads.md"
# Answers to questions asked FROM this page (owner 2026-11-11 06:18: Q&A must not clutter the tree). A SEPARATE
# source, so an answer survives every regeneration, keyed to a goal or thread so it survives the tree changing.
ANSWERS_REL = "docs/goal-tree-answers.json"
# ⛔ GIT-IGNORED, IN THE MAIN CHECKOUT (the coordinator's decision, 2026-10-28): a log appended on every
# merge must not churn a tracked file, and a worktree run must append to the ONE log the page reads.
LOG_REL = ".claude/goal-tree-log.jsonl"
# dashboard-retire S1: one file per ask, read ONLY through the gate's `read_asks` (spec §2.3).
ASKS_REL = "docs/asks"
BACKLOG_REL = "docs/backlog.md"
NEEDS_OWNER = "NEEDS-OWNER"
# backlog #389: the work-lines page's job lives here now, and a frozen record of it is at this url.
WORK_LINES_ARCHIVE = "/work-lines-archive"
# The four sources of the NEEDS YOU list; "nothing waits on you" is said only when ALL were read. comprehensibility-suite
# Task 4: `documents` — a spec or plan whose Status says `status: needs-you` (`needs_from_documents`).
NEEDS_SOURCES = ("asks", "ledger", "backlog", "documents")
# backlog #900: the `errors` key of the ANSWERED-ask read. Not a NEEDS source: it adds no item, only the mark on a row an
# ask has answered, so its failure is a line of its own (`_mark_fact`) and leaves no group NOT READ.
ANSWERED_KEY = "answered asks"
DEFAULT_OUT = pathlib.Path.home() / "explainers" / "goal-tree.html"
RELATIONS = ("fix", "blocker", "bookkeeping", "side")
OPEN_LIMIT = 100
ALL_LIMIT = 300
MERGED_DEPTH = 500

REFS_RE = re.compile(r"(?:backlog|PR) #\d+(?:, (?:backlog|PR) #\d+)*")
REF_RE = page_markup.KEY_REF      # one key grammar, owned by the link function
# A merged subject ends `… (backlog #N) (#PR)` or `… (#PR)`; the PR number is the LAST parenthesis.
SUBJECT_PR_RE = re.compile(r"\(#(\d+)\)\s*$")

GLYPH = {"merged": "✅", "open": "⏳", "inflight": "⏳", "next": "⬜", "blocked": "❌",
         "closed": "✖", "superseded": "✖", "withdrawn": "✖", "notfound": "❓", "cannot": "⚠"}
# backlog #484: a row's STATUS cell can say its work was replaced or dropped, and that beats the merge state —
# a merged PR on a superseded row is not "delivered". ⛔ Read ONLY from a fate MARKER, never from the word:
# a Status cell is append-only prose, and it quotes, negates and narrates the word (row 484's own cell does,
# and an any-word read printed it ✖ withdrawn — r1 H1). A marker is `**SUPERSEDED` / `**WITHDRAWN`, bold and
# in capitals, either LEADING the cell (after an optional glyph and `(was X)`) or led by a closing glyph ✅ /
# ✖ — the form the 2026-10-26 audit APPENDED to rows 124, 125, 127, 189 and 213. Markers are matched in
# `fate_text(status)`, never the raw cell: code spans are removed FIRST (CommonMark: a run of N backticks
# closes only on a run of exactly N, r2 X2), so a quoted marker — or a quoted `Previously:` — is inert; THEN
# the cell is cut at its first `Previously:`, so everything after it is history (r2 X1). A marker is
# cancelled by a LATER bold span that leads with REOPENED (optionally after a date and a dash) — row 327's
# `⟳ **2026-10-25 — REOPENED BY THE OWNER…**` shape, appended after its supersession prose (r2 note).
# ⚠ BOUND: a reopen written any other way (lowercase, unbolded, or not leading its bold span) is not seen,
# and a backslash-escaped backtick is treated as a delimiter.
FATE_RE = re.compile(r"(?:^\s*(?:[✅✖]\ufe0f?\s*)?|[✅✖]\ufe0f?\s*)(?:\(was[^)]*\)\s*)?"
                     r"\*\*(SUPERSEDED|WITHDRAWN)\b([^*]*)")
CODE_SPAN_RE = re.compile(r"(?<!`)(`+)(?!`)(.*?)(?<!`)\1(?!`)", re.S)
HISTORY_CUT = "Previously:"
BOLD_RE = re.compile(r"\*\*([^*]+)\*\*")
REOPEN_RE = re.compile(r"\s*(?:\d{4}-\d{2}-\d{2}\s*[—–-]\s*)?REOPENED\b")
# The forward pointer, read only INSIDE the marker's bold span: `by backlog #M`, or several (`#328/#329`).
POINTER_RE = re.compile(r"\bby backlog (#\d+(?:\s*(?:/|,|and|&)\s*#\d+)*)")
# The table a `backlog #N` ref names. The second table (`## Found during testing`) reuses Items' numbers (r1 L1).
ITEMS_SECTION = "Items"
# When a thread names several PRs, the one state shown is the first of these that any of them has:
# a thread is merged only when ALL its PRs are, and an unreadable one makes the whole thread unread.
PRECEDENCE = ("cannot", "open", "notfound", "closed", "merged")
# backlog #497 — WHEN, and what is current. A merged leaf says when it merged (the owner's local minute, from
# master's committer date or gh's `mergedAt`); each leaf falls in ONE recency bucket (`bucket`), and the page
# folds `older` and `later` away. ⛔ The bucket is NEVER stored: it depends on the moment the tree is DRAWN, so
# storing it would log a new snapshot each time a merge crosses the 48 h line with nothing else changed.
MINUTE_FMT = "%Y-%m-%d %H:%M"
# PR #606 r1 Codex MINOR: a worktree reading, and the clock a build is judged by, carry SECONDS — truncating both to
# the minute moved the watchdog's 30-min edge by up to 59 s (10:00:59 read at 10:30:00 said `quiet 30 min`).
SECOND_FMT = "%Y-%m-%d %H:%M:%S"
# A change stamped at most this many seconds after the reader's clock is this moment (a minute-stamped clock, or a
# write landing between the measure and the clock read); later than that is `ahead`, never running.
AHEAD_TOLERANCE_S = 60
TIME_UNREAD = "time unread"
RECENT_HOURS = 48
VISIBLE = ("now", "parked", "queued", "recent")     # drawn open; `older` and `later` are folded
LANDED = ("merged", "closed", "superseded", "withdrawn")
# review r1 C3: `PARKED` in capitals anywhere (a marker, like **SUPERSEDED), or `parked` in ANY case where it
# LEADS a clause (the text's start, or after `; : . ! ? ( —`) — so prose that merely mentions parked work
# (`shows merge times, parked/queued items`) parks nothing. A negated one (`NOT PARKED`, `no longer parked`)
# is struck out first, so it never parks.
PARKED_RE = re.compile(r"\bPARKED\b")
PARKED_LEAD_RE = re.compile(r"(?:^|[;:.!?(—])\s*parked\b", re.IGNORECASE)
PARKED_NOT_RE = re.compile(r"\b(?:not|no\s+longer)\s+parked\b", re.IGNORECASE)
QUEUED_RELATIONS = ("fix", "blocker")    # review r1 C2: declared under a goal, unstarted — that IS the plan


def _sibling(name: str):
    """A hyphenated sibling script, imported by path (one rule, one place — not a copy of it).

    ⚠ OUTSIDE A SWEEP, EVERY CALL IS A FRESH IMPORT, as it always was: a process that rewrites a sibling, or a
    file the sibling reads at import, gets the new one on its next call. The sibling's OWN bytes are compiled
    directly (`compile`, never its `__pycache__`), so a same-size rewrite in the same second, or with the mtime
    put back, is never served old bytecode (r1 Claude F2). A module the sibling itself loads by path is loaded
    by Python's own rules, `.pyc` included, as before this cache existed.

    ⚠ INSIDE `_sibling_sweep()` (backlog #406): the suite asked for the same three siblings ~180 times and each
    call re-executed the whole module, which was most of the suite. In a sweep a sibling is imported ONCE PER
    PATH and that module is returned after. THE BOUND, and the reason it is safe: a sweep reads the tree as it
    stood when it started, as a process's own `import` does. Nothing in it rewrites a real sibling, and the
    mutation harness gives each mutant a fresh process. A sweep that rewrites a sibling, or a file one reads at
    import, is served the first import — which is why the cache lives only there (Phase 6, 2026-11-08:
    `docs/reviews/architecture-review-2026-11-08-goal-tree-sibling-cache.md`). Nothing here writes a sibling's
    attributes; a caller in a sweep that patches one must undo it.

    The memo is one dict and its only writes are whole-key stores, so a re-entrant import (a sibling calling
    `_sibling` during its own) and two threads need no lock: the worst overlap imports one path twice, and
    either module is a correct import of the same bytes."""
    path = str(SCRIPTS / f"{name}.py")
    memo = _SIBLING_MEMO
    if memo is not None and path in memo:
        return memo[path]
    spec = importlib.util.spec_from_file_location("_" + name.replace("-", "_"), path)
    mod = importlib.util.module_from_spec(spec)
    # backlog #672: a sibling defining a @dataclass (agent-watchdog) needs its module in sys.modules WHILE it runs —
    # dataclasses reads `sys.modules[cls.__module__]`. Registered for the exec only, and the prior entry put back,
    # so every call is still a fresh import and nothing outlives it.
    prior = sys.modules.get(spec.name)
    sys.modules[spec.name] = mod
    try:
        exec(compile(pathlib.Path(path).read_bytes(), path, "exec", dont_inherit=True), mod.__dict__)
    finally:
        if prior is None:
            sys.modules.pop(spec.name, None)
        else:
            sys.modules[spec.name] = prior
    if memo is not None:
        memo[path] = mod
    return mod


# backlog #406: path -> module, and only inside `_sibling_sweep()`. None means every call imports afresh.
_SIBLING_MEMO: dict | None = None

# ⛔ goal node tree Task 3: the `## GOAL` heading and the request-line grammar live in `check-features.py`
# (G9 reads them there to check a `done:` line). These are ALIASES — one rule, one place, never a copy.
_CHECK_FEATURES = _sibling("check-features")
# comprehensibility-suite Task 4: the ONE Status grammar (`living_documents`, `STATUS_LINE`, `HEAD_LINES`) and the ONE
# negation rule (`NEGATED`) — loaded the way `_CHECK_FEATURES` is, never a second parser.
_CHECK_GOAL_STATUS = _sibling("check-goal-status")
GOAL_RE = _CHECK_FEATURES.GOAL_HEADING
REQUEST_RE = _CHECK_FEATURES.REQUEST
# ⛔ The optional ` · also <slug>, <slug>` field (goal node tree Task 14) is check-features' `ALSO_FIELD`, never a copy:
# one pattern, so the gate that checks an `also` slug and the reader that hangs the thread cannot disagree on where
# the field ends. It sits before ` · waits on `; `parse_thread_line` refuses the other order.
THREAD_RE = re.compile(rf"^- (\S+) · (.+?) · (.+?)(?:{_CHECK_FEATURES.ALSO_FIELD.pattern})?(?: · waits on (.+))?$")
FEATURES_REL = "docs/features.md"


class TreeUnreadable(Exception):
    """`docs/features.md` cannot be read or declares no node — CANNOT RUN, never a tree of nothing."""


def read_tree(root: pathlib.Path) -> list:
    """The nodes of `root`'s `docs/features.md`, by check-features' ONE parser, or `TreeUnreadable`."""
    try:
        text = (root / FEATURES_REL).read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as exc:
        raise TreeUnreadable(f"{FEATURES_REL} cannot be read ({type(exc).__name__})") from exc
    nodes, _problems = _CHECK_FEATURES.parse_features(text)   # its problems are check-features' gate, not this page's
    if not nodes:
        raise TreeUnreadable(f"{FEATURES_REL} declares no node")
    return nodes


# What `resolve_snapshot` adds for the READER: the slug a goal was logged under, and its node's place in the tree.
# Display metadata, never what a snapshot SAYS — `said_through` drops both before two snapshots are compared.
READER_KEYS = ("then", "tree_pos")


def resolve_snapshot(snap: dict, nodes) -> dict:
    """PURE. A LOGGED snapshot with every goal slug mapped to its CURRENT slug through `resolve` (spec §2.4: history is
    read through `was:`), the slug it was logged under kept as `then` when it differs, and the node's place in the
    tree as `tree_pos` — what `goal_numbers` orders a goal quoting no request by (spec §2.2: "in tree order"; r1 Codex
    1). Applied BEFORE any two snapshots are compared, so a rename alone moves no thread and adds or removes no goal.

    ⛔ Two logged goals that now resolve to ONE slug (a node with `was: a, b`, or a former slug logged beside the
    current one) MERGE into one goal, at the first one's place (r1 review M2): two would give the page two
    `id="goal-<slug>"` sections, and any by-slug map would keep only the last. Their list fields (threads, requests,
    …) are joined in log order, requests then ordered by time (stable); `then` is the one former slug, or the list of
    them when there are several.

    ⛔ EVERY slug the snapshot names is read through `was:`, not only `goals[].slug` (r2 Codex M1): a thread's `also`
    (what `shared_refs` reads), the PRIORITY `order`, and each `done_open` slug — each deduplicated in log order, an
    unknown slug kept as written. An `also` left at a former slug drew a `NODE · old` section, listed the current
    node QUIET, and gave the page a second `id="goal-old"`.

    ⛔ Threads with the SAME KEY in one goal (two merged goals may each hold `fix · PR #1`) become ONE thread
    (`_merge_threads`, r2 Codex M2), so the page shows it once, its refs count once (G7), and `changes()`'s
    `(slug, key)` index cannot keep only the last copy."""
    pos = {n.slug: k for k, n in enumerate(nodes)}
    goals: list[dict] = []
    at: dict[str, int] = {}

    def now_of(slug):
        n_ = _CHECK_FEATURES.resolve(nodes, slug) if isinstance(slug, str) else None
        return slug if n_ is None else n_

    def thread_now(t):
        if not t.get("also"):
            return t
        return dict(t, also=list(dict.fromkeys(now_of(a) for a in t["also"])))
    for g in snap.get("goals") or []:
        now = _CHECK_FEATURES.resolve(nodes, g["slug"])
        r = dict(g, slug=now, then=g["slug"]) if now is not None and now != g["slug"] else dict(g)
        if isinstance(r.get("threads"), list):
            r["threads"] = [thread_now(t) for t in r["threads"]]
        if now in pos:
            r["tree_pos"] = pos[now]
        if r["slug"] not in at:
            at[r["slug"]] = len(goals)
            goals.append(r)
            continue
        m = goals[at[r["slug"]]]
        for k, v in r.items():
            if isinstance(v, list) and isinstance(m.get(k, []), list):
                m[k] = list(m.get(k) or []) + v
            elif k not in m:
                m[k] = v
        if isinstance(m.get("requests"), list):
            m["requests"] = sorted(m["requests"], key=lambda q: q.get("when") or "")
        thens = [t for x in (m.get("then"), r.get("then")) for t in (x if isinstance(x, list) else [x]) if t]
        thens = list(dict.fromkeys(thens))
        if thens:
            m["then"] = thens[0] if len(thens) == 1 else thens
    goals = [dict(g, threads=_merge_threads(g["threads"])) if isinstance(g.get("threads"), list) else g for g in goals]
    out = dict(snap, goals=goals)
    if isinstance(snap.get("priority"), dict) and isinstance(snap["priority"].get("order"), list):
        out["priority"] = dict(snap["priority"], order=list(dict.fromkeys(now_of(o) for o in snap["priority"]["order"])))
    if isinstance(snap.get("done_open"), list):
        seen: set = set()
        out["done_open"] = []
        for d in snap["done_open"]:
            d = dict(d, slug=now_of(d.get("slug"))) if isinstance(d, dict) else d
            k = d.get("slug") if isinstance(d, dict) else None
            if k is not None and k in seen:
                continue
            seen.add(k)
            out["done_open"].append(d)
    return out


def _merge_threads(threads: list) -> list:
    """PURE. Threads sharing a `key` in ONE goal as ONE thread, at the first copy's place (r2 Codex M2). The
    combination, in LOG ORDER:
    - its base (every scalar field: relation, refs, merge times, `by_cell`, …) is the first copy whose state is not
      LANDED, else the first copy — open work beats a landed reading, as the tree's cost rule says;
    - `what` and `detail` are each copy's, distinct ones joined in log order (` / ` and ` | `);
    - `also` and `entries` are the copies' union in log order (`entries` by id);
    - `copies` holds each copy's `(state, by_cell, detail)` in log order — what `changes()` compares besides the
      merged state and detail, so a change to EITHER copy is a change (and `said_through` sees it in the fingerprint).
    A key held once is returned as it is (no `copies`)."""
    order: list = []
    by_key: dict = {}
    for t in threads:
        k = t.get("key") if isinstance(t, dict) else None
        if k is None:
            order.append([t])
            continue
        if k not in by_key:
            by_key[k] = [t]
            order.append(by_key[k])
        else:
            by_key[k].append(t)
    out = []
    for cs in order:
        if len(cs) == 1:
            out.append(cs[0])
            continue
        base = next((c for c in cs if c.get("state") not in LANDED), cs[0])
        m = dict(base)
        m["what"] = " / ".join(dict.fromkeys(str(c.get("what", "")) for c in cs))
        m["detail"] = " | ".join(dict.fromkeys(str(c.get("detail", "")) for c in cs))
        also = list(dict.fromkeys(a for c in cs for a in c.get("also") or []))
        if also:
            m["also"] = also
        if any(c.get("entries") for c in cs):
            firsts: dict = {}
            for c in cs:
                for x in c.get("entries") or []:
                    firsts.setdefault(str(x.get("id")), x)
            m["entries"] = list(firsts.values())
        m["copies"] = [[c.get("state"), bool(c.get("by_cell")), c.get("detail")] for c in cs]
        out.append(m)
    return out


def said_through(snap: dict, nodes) -> str:
    """PURE. What a snapshot SAYS once read through the current tree: `fingerprint` of `resolve_snapshot`, with the
    reader's own keys (`READER_KEYS`) dropped. Two snapshots that differ only by a rename say the same (r1 Codex 2)."""
    r = resolve_snapshot(snap, nodes)
    return fingerprint(dict(r, goals=[{k: v for k, v in g.items() if k not in READER_KEYS} for g in r["goals"]]))


def resolve_ledger(entries: list, nodes) -> list:
    """PURE. Ledger entries with a `goal` written before a rename mapped to the node it became (history, read through
    `resolve`). An unknown goal is left as written, so it stays a problem on the page."""
    if not nodes:
        return entries
    out = []
    for e in entries:
        g = e.get("goal")
        now = _CHECK_FEATURES.resolve(nodes, g) if isinstance(g, str) else None
        out.append(dict(e, goal=now) if now is not None and now != g else e)
    return out


def needs_from_tree(nodes) -> list[dict]:
    """One NEEDS YOU item per `proposed:` node of the tree: a name awaiting the owner's pick (spec §2.7)."""
    return [_item("decision", "tree", n.slug, None,
                  _SS.clean(f"a name awaiting your pick: `{n.slug}` — {n.purpose}", 200))
            for n in nodes if n.proposed]


@contextlib.contextmanager
def _sibling_sweep():
    """Import each sibling once per path for the duration (backlog #406). ONLY the self-test (`_self_test_body`)
    opens one: it is the one caller that asks for the same siblings ~180 times, and the one whose files do not
    change while it asks. The previous state is put back in `finally`, so a sweep that raises does not leave the
    memo on; a nested sweep shares the outer one's memo."""
    global _SIBLING_MEMO
    saved = _SIBLING_MEMO
    _SIBLING_MEMO = {} if saved is None else saved
    try:
        yield
    finally:
        _SIBLING_MEMO = saved


_SS = _sibling("session-state")   # clean(), check_summary(), read_ledger(), _run()
_WD = _sibling("agent-watchdog")  # newest_change_ns(), QUIET_MIN — backlog #672: ONE measure of a worktree's activity


class Malformed(ValueError):
    """`docs/goal-threads.md` or the log breaks its grammar. Never caught into a pass."""


# ── the declared input ────────────────────────────────────────────────────────────────────────
def parse_threads(text: str, nodes=None) -> list[dict]:
    """PURE. The threads file -> goals. Raises Malformed naming EVERY bad line, not just the first.

    Above the first `## GOAL` is prose and is ignored; inside a goal every non-blank line must be a
    request or a thread. ⛔ Any other `## ` heading is refused rather than read as the end of a goal: a
    typo in `GOAL` would otherwise turn a whole goal's threads into silently ignored prose.

    With `nodes` (goal node tree Task 14), a heading must be a current node of `docs/features.md` — check-features'
    own G2 message, one owner. Without, as before: a self-test builds its own world. A goal may quote no request.
    """
    goals: list[dict] = []
    problems: list[str] = []
    cur = None
    seen_slugs: set = set()
    for i, raw in enumerate(text.split("\n"), 1):
        line = raw.rstrip()
        if line.startswith("## "):
            m = GOAL_RE.match(line)
            if not m:
                problems.append(f"line {i}: a `## ` heading that is not `## GOAL <slug>`: {line!r}")
                cur = None
                continue
            if m.group(1) in seen_slugs:
                problems.append(f"line {i}: goal `{m.group(1)}` is declared twice")
            seen_slugs.add(m.group(1))
            bad = None if nodes is None else _CHECK_FEATURES._name_problem(f"line {i}", "the heading", m.group(1), nodes)
            if bad:
                problems.append(bad)
            cur = {"slug": m.group(1), "requests": [], "threads": [], "line": i}
            goals.append(cur)
            continue
        if cur is None or not line.strip():
            continue
        if line.startswith(">"):
            m = REQUEST_RE.match(line)
            if not m:
                problems.append(f'line {i}: a request must be `> YYYY-MM-DD HH:MM "<quote>"`: {line!r}')
                continue
            cur["requests"].append({"when": m.group(1), "quote": m.group(2)})
        elif line.startswith("-"):
            t, bad = parse_thread_line(line)
            if bad:
                problems.append(f"line {i}: {bad}")
                continue
            if any(x["key"] == t["key"] for x in cur["threads"]):
                problems.append(f"line {i}: thread `{t['key']}` is declared twice in goal `{cur['slug']}`")
                continue
            cur["threads"].append(t)
        else:
            problems.append(f"line {i}: inside goal `{cur['slug']}` a line must be a `> ` request or a "
                            f"`- ` thread: {line!r}")
    if not goals and not problems:
        problems.append("no `## GOAL <slug>` is declared, so there is no tree to draw")
    if problems:
        raise Malformed("\n".join(problems))
    for g in goals:
        g.pop("line")
    return goals


# ── the derived states ────────────────────────────────────────────────────────────────────────

def parse_thread_line(line: str):
    """PURE. One `- <relation> · <refs> · <what>` line -> (thread, None) or (None, why). The ONE reader of the
    grammar: the threads file and a ledger entry's `thread` (backlog #505) both go through it."""
    m = THREAD_RE.match(line)
    if not m:
        return None, f"a thread must be `- <relation> · <refs> · <what>`: {line!r}"
    rel, refs_text, what, also, waits = m.groups()
    if waits and " · also " in waits:
        return None, f"the `· also` field comes BEFORE `· waits on`: {line!r}"
    if " · also " in what:
        return None, f"an `· also` field lists slugs joined by `, `: {line!r}"
    if rel not in RELATIONS:
        return None, f"relation {rel!r} is not one of {', '.join(RELATIONS)}"
    if not REFS_RE.fullmatch(refs_text):
        return None, (f"refs {refs_text!r} must be `backlog #N` / `PR #N`, "
                      f"joined by `, ` — a thread names a backlog row or a PR")
    thread = {"key": f"{rel} · {refs_text}", "relation": rel,
            "refs": [[k, int(n)] for k, n in REF_RE.findall(refs_text)],
            "what": what.strip(), "waits": waits.strip() if waits else None}
    # `also` is set only on a thread that HAS one, so every line written before it parses — and fingerprints — as before
    return (dict(thread, also=[s.strip() for s in also.split(",")]) if also else thread), None


def ledger_threads(goals: list[dict], ledger: list[dict]) -> tuple[list[dict], list[str]]:
    """PURE. Hang each ledger entry's DECLARED thread (`goal` + `thread`, backlog #505) under its goal, so work in
    flight sits under the goal it serves before its PR merges the tracked line. The tracked file WINS: a thread
    sharing any ref with a thread `docs/goal-threads.md` declares, in any goal, is not added again (after the merge
    it is the same work). A bad line or an unknown goal is a PROBLEM shown on the page, never dropped in silence."""
    declared = {(k, n) for g in goals for t in g["threads"] for k, n in t["refs"]}
    claimed: dict = {}   # ref -> the ledger entry that hung it first (r1 Codex M1: two entries, two goals, one PR)
    out = [dict(g, threads=list(g["threads"])) for g in goals]
    by_slug = {g["slug"]: g for g in out}
    problems: list[str] = []
    # by ID, never file order: a re-`--add` moves an entry to the END of the file, and file order would flip the
    # winner of a shared ref and log a false move (r2 Codex M1)
    for e in sorted(ledger, key=lambda e: str(e.get("id", ""))):
        if not (e.get("goal") or e.get("thread")):
            continue
        id_ = _SS.clean(e.get("id", ""), 60)
        if not e.get("thread"):
            # backlog #514 (d): a GOAL with no thread hangs no thread — `derive` places the entry by its goal when no
            # ref of it matches. Its goal is still checked: an undeclared one is a problem, never guessed.
            if str(e.get("goal")) not in by_slug:
                problems.append(f"entry {id_}: goal " + repr(str(e.get("goal"))) + f" is not declared in {THREADS_REL}")
            continue
        t, bad = parse_thread_line("- " + str(e.get("thread") or "").removeprefix("- "))
        if bad:
            problems.append(f"entry {id_}: its thread is not read — {bad}")
            continue
        g = by_slug.get(str(e.get("goal") or ""))
        if g is None:
            problems.append(f"entry {id_}: goal {str(e.get('goal'))!r} is not declared in {THREADS_REL}")
            continue
        refs = {tuple(r) for r in t["refs"]}
        if refs & declared:
            continue
        if refs & claimed.keys():
            first = claimed[sorted(refs & claimed.keys())[0]]
            problems.append(f"entry {id_}: its thread's refs are already hung by entry {first} — the id that sorts first wins")
            continue
        claimed.update({r: id_ for r in refs})
        g["threads"].append(dict(t, ledger=id_))
    return out, problems


def _ledger_refs(entry: dict) -> set:
    """The (kind, number) refs a ledger entry names — compared with a thread's refs as PAIRS, so `PR #558` is never
    `backlog #558` (PR #558 r1 E: both sequences are in the 500-600s and grow together, so the collision recurs).
    An entry that declares a `thread` names exactly that thread's STRUCTURED refs; its prose is not an association
    (r1 Codex M3). One with no thread names the KINDED refs in its id and text (`PR #N`, `backlog #N`). ⛔ A bare
    `#N` or an id's `-N` names NOTHING: it carries no kind, and reading it as both hung a review of `#586` on the
    merged backlog #586 threads."""
    if entry.get("thread"):
        t, _ = parse_thread_line("- " + str(entry["thread"]).removeprefix("- "))
        return {(k, n) for k, n in t["refs"]} if t else set()
    return {(k, int(n)) for k, n in REF_RE.findall(f"{entry.get('id', '')} {entry.get('what', '')}")}


def _thread_refs(t: dict) -> set:
    return {(k, n) for k, n in t["refs"]}


def _ledger_waits(entry: dict) -> dict:
    """backlog #514 r1 (both halves): what a ledger entry declares it WAITS FOR (`session-state.py --add --waits`), as
    the key to merge into its placed or loose item — `{}` when it declares none, so a tree with none fingerprints as
    before. Its agenda line says it in place of "not recorded"."""
    w = entry.get("waits")
    return {"waits": _SS.clean(w, 160)} if isinstance(w, str) and w.strip() else {}


def _join_waits(*waits) -> "str | None":
    """PURE (backlog #514 r2). Several recorded waits as ONE line, in the order given, each said once — `None` when
    none is recorded. Never the first only: a wait dropped in a join is a wait the page hides."""
    parts: list = []
    for w in waits:
        for p in (w or "").split("; "):
            if p and p not in parts:
                parts.append(p)
    return "; ".join(parts) or None


OWED_IDLE_SHOWN = 6      # session-start lines for idle Owed items; the rest is a count (the block is injected every session)
OWED_IDLE_WIDTH = 170    # ...and no line of that block is longer than this
_SINCE_RE = re.compile(r"(?:(\d{4})-)?(\d\d)-(\d\d) (\d\d):(\d\d)")


def declared_prerequisites(entry: dict) -> list:
    """PURE (backlog #650, Phase 6 redesign — architecture-review-2026-11-15-goal-wait-derive). THE ONE READER of a
    prerequisite: the ledger entry's DECLARED `after` (`session-state.py --add --after`, `--set-after`), as (kind, n)
    pairs in the order declared, each once. An absent key is `[]` — none declared, so with no recorded wait the item
    shows as idle (the fail-toward-showing rule `kind` has). A value that is not a list, or an element that is not
    exactly ONE `PR #N` / `backlog #N`, is a blocker `{"ref": <cleaned text>, "state": "unread"}` — shown as
    `state not read`, never dropped.
    ⛔ THE CONTRACT: prose is NEVER read for prerequisites — not `what`, not `on_done`, not a recorded `waits`, not a
    thread line's `· waits on`. A prose wait is never a prerequisite, whatever ref it mentions (backlog #612 reads only its DATES, to FLAG it expired). A
    counterexample that depends on what a sentence MEANS is outside this contract — three rounds of a matcher each
    misread the sentence the previous fold had decided, and the field removed the question."""
    if "after" not in entry:
        return []
    value = entry["after"]
    if not isinstance(value, list):
        return [{"ref": _SS.clean(str(value), 60), "state": "unread"}]
    out: list = []
    for el in value:
        m = REF_RE.fullmatch(el) if isinstance(el, str) else None
        got = (m.group(1), int(m.group(2))) if m else {"ref": _SS.clean(str(el), 60), "state": "unread"}
        if got not in out:
            out.append(got)
    return out


def _declared_blockers(entries, src: dict) -> list:
    """The blockers the entries DECLARE, read live through `_blocker`; a damaged element stays its `unread` blocker.
    Each ref once, in first-declared order across the entries."""
    out: list = []
    for e in entries:
        for p in declared_prerequisites(e):
            b = p if isinstance(p, dict) else _blocker(p[0], p[1], src)
            if b not in out:
                out.append(b)
    return out


# backlog #689 r1 (m5): a merge subject names a row as `(backlog #N)` or in a list tail `(backlog #515, #611, #612)` /
# `(backlog #12, backlog #13)`. A number is matched WHOLE (`#61` never matches `#611`); a mention outside the parenthesised
# backlog list (`Fix backlog #12 parsing`) names no row.
_ROW_TAIL_RE = re.compile(r"\(backlog #\d+(?:, (?:backlog )?#\d+)*\)")


def _subject_names_row(subject: str, n: int) -> bool:
    """PURE. True when merge `subject` names backlog row `n` in a `(backlog #…)` list (backlog #689 r1). It says the
    subject NAMES the row — context only; whether that is the row's MERGE is `_subject_merges_row`."""
    return any(int(m) == n for g in _ROW_TAIL_RE.findall(subject or "") for m in re.findall(r"#(\d+)", g))


def _subject_merges_row(subject: str, n: int, closed_rows) -> bool:
    """PURE. True when merge `subject` is evidence that backlog row `n` MERGED (backlog #689 r2 X3). The exact
    `(backlog #N)` form keeps its meaning everywhere. A LIST tail names rows a PR only touched (`(backlog #231,
    backlog #406) (#537)` did one of #406's four parts), so it counts only when row `n` is ✅ in its Status cell —
    `closed_rows` a set; None (the cells were not read) means a list tail never counts."""
    if re.search(rf"\(backlog #{n}\)", subject or ""):
        return True
    return closed_rows is not None and n in closed_rows and _subject_names_row(subject, n)


def _row_list(rows) -> str:
    """PURE. `backlog #1, backlog #2` — the rows a step's Status reading names (backlog #515)."""
    return ", ".join(f"backlog #{n}" for n in rows)


# backlog #612: a date a free-text wait names — `2026-11-06` or `11-06` (the year read by `wait_expired`). r1 C4: it
# starts the text or follows a non-word character other than `.`, `#` or `-`: `3.11-06`, `v1.11-06`, `a11-06b`,
# `PR #10-30` are not dates
WAIT_DATE_RE = re.compile(r"(?<![\w.#-])(?:(\d{4})-)?(\d{2})-(\d{2})(?![\d-])")
WAIT_AHEAD_DAYS = 120    # r1 C5, r2 Codex m2: a yearless `MM-DD` is read at most this many days AHEAD; further is last year's


def wait_expired(text, now) -> "str | None":
    """PURE (backlog #612). The LATEST date a declared wait's text names, as `YYYY-MM-DD`, when that date is BEFORE
    `now`'s day; else None — a wait naming no date, naming one today or later, or judged with no readable `now`, is
    not expired. A `MM-DD` takes the LATEST year that puts it no more than WAIT_AHEAD_DAYS (about four months) after
    `now`'s day, so the window is the 244 days before today and the 120 after (r3 F3: 03-20 read on 11-20 is exactly 120 days
    ahead, so it is NEXT year's; 03-21 is THIS year's, 244 back. A leap day in the span moves the edge by one) (r1 C5: 12-30 read on 01-03 is last
    year's; 01-05 read on 12-30 is next year's; 05-20 read on 11-20 is THIS year's, so expired — "nearest" read it as
    next May, 181 days ahead against 184 back, and never flagged it. r2 Codex m2: 04-04 read on 01-01 is THIS April's,
    93 days ahead — the 92-day window read it as last year's and flagged a future wait). The window leans to the past
    because a wrong flag says "re-check it" and a written year cures it, while a missed one hides a stale wait. An impossible date (13-45, 02-30) is not a date,
    and a 02-29 with no leap year in reach reads as no date. ⚠ BOUND: the text is prose — a date it NARRATES ("parked
    11-14") reads the same as one it waits for, so the result is a FLAG to re-check, never a verdict that the wait is
    over; a yearless date over WAIT_AHEAD_DAYS ahead is misread as last year's, so it flags early; and one 245 or more
    days past is misread as next year's, so it never flags."""
    if not isinstance(text, str) or not isinstance(now, str):
        return None
    try:
        today = _dt.datetime.strptime(now[:10], "%Y-%m-%d").date()
    except ValueError:
        return None
    dates = []
    for m in WAIT_DATE_RE.finditer(text):
        y, mo, d = m.group(1), int(m.group(2)), int(m.group(3))
        years = [int(y)] if y else [today.year - 1, today.year, today.year + 1]
        cands = []
        for yr in years:
            try:
                cands.append(_dt.date(yr, mo, d))
            except ValueError:
                pass
        cands = cands if y else [c for c in cands if (c - today).days <= WAIT_AHEAD_DAYS]
        if cands:
            dates.append(max(cands))
    latest = max(dates) if dates else None
    return latest.isoformat() if latest and latest < today else None


# backlog #996 r1 CL-M1: `_pr_state`'s word for a PR gh lists as MERGED that master's log does not name (merged into
# another branch, a stacked PR's base) — ONE string, written by `_pr_state` and read by `_blocker`
NOT_ON_MASTER = " — not on master's log"


def _blocker(kind: str, n: int, src: dict) -> dict:
    """One named prerequisite read from the sources the tree ALREADY holds (backlog #650; no call of its own):
    `open`, `done` (with `when`, the minute it finished, or None when that was not read), `abandoned` (with `why`)
    or `unread`. ONLY a MERGED PR or a CLOSED row (its Status cell, `closed_rows`) is done; `when` is the merge that
    names the row in master's subjects. A PR closed WITHOUT merging, or a row superseded or withdrawn, is ABANDONED
    (r1 Codex 1, Claude F2): the work it gated cannot start on it — it needs a re-plan. Anything not read is
    `unread`, never a guess. A merged PR master's log does not name carries `off_master` (`_pr_state`'s own reading,
    r1 CL-M1): `after` reads it done as before; a done-when reads it NOT met."""
    ref = f"{kind} #{n}"
    if kind == "PR":
        state, detail = _pr_state(n, src)
        if state == "merged":
            return ({"ref": ref, "state": "done", "when": _merge_time(n, src)}
                    | ({"off_master": True} if detail.endswith(NOT_ON_MASTER) else {}))
        if state == "closed":
            return {"ref": ref, "state": "abandoned", "why": "closed unmerged"}
        return {"ref": ref, "state": "open" if state == "open" else "unread"}
    fates, closed = src.get("fates"), src.get("closed_rows")
    if fates is not None and n not in fates and n in (src.get("branch_rows") or {}):
        return {"ref": ref, "state": "open"}        # backlog #970: filed on an open PR's branch — pending, not unread
    if fates is None or closed is None or n not in fates:
        return {"ref": ref, "state": "unread"}
    if fates[n]:
        return {"ref": ref, "state": "abandoned", "why": _SS.clean(fates[n][0], 20)}
    if n not in closed:
        return {"ref": ref, "state": "open"}
    hit = next(((sha, pr) for sha, pr, subject in src.get("merged_rows") or []
                if _subject_merges_row(subject, n, closed)), None)
    return {"ref": ref, "state": "done",
            "when": ((src.get("all_merged_at") or {}).get(hit[1]) or (src.get("merged_at") or {}).get(hit[0]))
            if hit else None}


# backlog #996 (goal-tree true status): a ledger entry's DECLARED finish line, `done_when` (`session-state.py --add
# --done-when`, `--set-done-when`), checked on every build. The verdict is evidence beside the entry's in-flight claim,
# never a placement: no reader decides WHERE an entry goes by it (the Phase 6 retreat, plan r4).
DW_MET, DW_OPEN, DW_UNREAD, DW_DEAD, DW_NONE = "met", "open", "unread", "dead", "none"
_DW_OF = {"done": DW_MET, "open": DW_OPEN, "unread": DW_UNREAD, "abandoned": DW_DEAD}


def eval_done_when(entry, src):
    """PURE. (verdict, evidence). The refs are read by `_declared_blockers`, the one reader `after` uses.
    `DW_NONE` ONLY for an absent key or exactly `[]` (the writer said `none`); any other value, a falsy one included,
    goes to the reader, so a damaged value is an `unread` blocker — never a crash, never `none`. The order is a
    decision: unread beats dead beats open beats met — a build that could not read a ref cannot say `DONE?`. A dead
    ref's evidence is `_blocker`'s own `why`, with no word of permanence added: it is blocked as of THIS build."""
    if "done_when" not in entry or entry["done_when"] == []:   # absent, or the writer said `none`
        return DW_NONE, ""
    # r1 CL-H1: keyed by the four verdicts, never by `_DW_OF`'s values — so a mapping edit is read wrong, not a KeyError
    by: dict = {v: [] for v in (DW_UNREAD, DW_DEAD, DW_OPEN, DW_MET)}
    for b in _declared_blockers([{"after": entry["done_when"]}], src):
        ref, state = b["ref"], b["state"]
        if state == "done" and b.get("off_master"):   # r1 CL-M1: merged, but not into master — the work has not landed
            by[DW_OPEN].append(f"{ref} merged{NOT_ON_MASTER}")
            continue
        text = {"done": f"{ref} done {merge_when(b.get('when')) if b.get('when') else ''}".rstrip(),
                "open": f"{ref} open",
                # backlog #1000 Task 7: a backlog ref unread because the fates read failed carries that read's reason
                "unread": f"{ref} state not read"
                + (f" — {src['fates_error']}" if src.get("fates_error") and ref.startswith("backlog #") else ""),
                "abandoned": f"{ref} {b.get('why')}"}[state]
        by[_DW_OF[state]].append(text)
    for verdict in (DW_UNREAD, DW_DEAD, DW_OPEN):
        if by[verdict]:
            return verdict, "; ".join(by[verdict])
    return DW_MET, "; ".join(by[DW_MET])


def _entry_ref(entry: dict) -> str:
    """The id as every snapshot item carries it — the ONE expression `needs_from_ledger`, the thread `entries` builder
    and `mark_needs` match by, so the id a reader matches is the id that was written (plan r3 L1)."""
    return _SS.clean(entry.get("id", ""), 60)


def _ledger_since(entry: dict) -> dict:
    """`{"since": <its at>}` when the entry records one, else `{}` — the rule `_ledger_owed` applied inline, MOVED here so
    the ledger items that do not go through `_ledger_owed` (`parked_loose`, NEEDS YOU) read the same copy."""
    at = entry.get("at")
    return {"since": _SS.clean(at, 20)} if isinstance(at, str) and at.strip() else {}


def _ledger_dw(entry: dict, src: dict) -> dict:
    """backlog #996 Task 3: `{"dw": [verdict, evidence]}`, or `{}` when nothing is declared. CALLS `eval_done_when` each
    time — no verdict is cached in `src`. An ANNOTATION: no reader decides where an entry goes by it."""
    verdict, evidence = eval_done_when(entry, src)
    return {} if verdict == DW_NONE else {"dw": [verdict, evidence]}


def mark_needs(needs: list, entries: list, src: dict) -> list:
    """PURE. A copy of `needs` in which every ledger-sourced item, and every such item inside an `also` list, gains
    `since` and `dw` from the entry whose `_entry_ref` equals its `ref`. Entries colliding on one ref give a key only
    when they agree on it (a disagreement reads NOT VERIFIED, which under-claims). No text is touched, so `identity`
    and the answered-wait mark read what they read today."""
    by: dict = {}
    for e in entries:
        by.setdefault(_entry_ref(e), []).append(e)

    def mark(item: dict) -> dict:
        es = by.get(item.get("ref")) if item.get("source") == "ledger" else None
        if not es:
            return item
        out = dict(item)
        for part in (_ledger_since, lambda e: _ledger_dw(e, src)):
            got = [part(e) for e in es]
            if all(g == got[0] for g in got):
                out |= got[0]
        return out
    out = []
    for n in needs:
        m = mark(n)
        if m.get("also"):
            m = dict(m, also=[mark(a) for a in m["also"]])
        out.append(m)
    return out


NOT_VERIFIED = "NOT VERIFIED"


def age_text(since, now) -> str:
    """PURE. How long ago a ledger entry was recorded, at RENDER time (the snapshot never stores it): `under a day`,
    `N days`, or `age NOT READ` when `idle_days` cannot read it — never `0`."""
    days = idle_days(since, now)
    if days is None:
        return "age NOT READ"
    return "under a day" if days == 0 else f"{days} day{'' if days == 1 else 's'}"


def not_verified(age: str) -> str:
    """The sentence for a ledger item that declares no done-when: nothing checks its in-flight claim."""
    if age == "age NOT READ":
        return f"{NOT_VERIFIED} — hand-written, age NOT READ, nothing checks it"
    return f"{NOT_VERIFIED} — hand-written {age} ago, nothing checks it"


# backlog #1000 Task 6: where each kind of printed line's status comes from. `derived` — read from git, gh or a file
# by the build; `hand` — written by a person or agent and checked by nothing, so EVERY hand line carries NOT VERIFIED;
# `label` — a name or a sentence that claims no status. The census of the renderers (tree_blocks, tree_lines,
# render_text, agenda_digest, agenda_html, needs_html, render_page) found the kinds below; one that fits no class is
# not added here, it is reported.
PROVENANCE: dict[str, str] = {
    "thread state": "derived",        # a leaf's state, from its PR or backlog row (derive_thread)
    "ledger entry": "derived",        # by its done-when verdict (S1 done_note); one that declares none says NOT VERIFIED
    "needs item": "derived",          # NEEDS YOU: backlog rows, documents, asks and WAITS-ON-OWNER entries, as read
    "agenda history": "derived",      # an earlier agenda's states, frozen when it was replaced — but not its hand ticks:
    "agenda history tick": "hand",    # r1 CL-1: a free step ticked by hand, frozen `ticked` (history_line, the page)
    "thread wait": "hand",            # `waits on …` in the threads file (P11: `(declared · NOT VERIFIED)`)
    "ledger wait": "hand",            # a ledger entry's `--waits` (and its `--until` dates), said on the leaf
    "owed wait": "hand",              # an Owed item's recorded wait (owed_reason)
    "owed until": "hand",             # r1 CL-2 / CX-1: an Owed item's declared `--until` date — live, unread or passed
    "free step ticked": "hand",       # an agenda step naming no status source, ticked by hand
    "free step open": "hand",         # the same, not ticked
    "agenda focus": "hand",           # the focus line (text) and the Focus block (page): the agenda's own grouping
    "agenda recap": "hand",           # the page's recap sentence, read off the hand-recorded agenda
    "plan ticked count": "hand",      # a plan file's ticked checkboxes
    "goal node done": "hand",         # a node's `done:` word in features.md (done_open_line)
    "thread title": "label", "goal name": "label", "ask question": "label", "step text": "label",
    "priority": "label",              # the owner's order, said as written: an order, not a status claim
}
DECLARED_TAG = f"(declared · {NOT_VERIFIED})"

# backlog #1000 Task 7: every unread mark `collect` can set, and the sections it feeds — each of which must say NOT READ
# or CANNOT RUN WITH THE REASON when that source alone is unread, and never `nothing` / `none` / the all-clear. An
# INDEPENDENT literal: the self-test compares its two mark columns with an AST walk of `collect` (row 3), so a new
# unread mark that is not listed here is a red case, never a silent section. (mark, kind, scope, sections):
#   kind  — `errors` (a key of `src["errors"]`, so also of the snapshot's `cannot`), `src` (a `src["<x>_error"]` key)
#           or `log` (read outside `collect`: the agenda log, checked by its own case, row 5);
#   scope — `both` (--print text and the page) or `print` (the --print text only; Task 8 adds the first);
#   the sections are named for the self-test's probes. The text form has no header line, so `header` is the page's.
UNREAD_AUDIT: tuple = (
    ("merged", "errors", "both", ("PR thread lines", "row thread lines", "header")),
    ("gh", "errors", "both", ("PR thread lines", "UNDECLARED", "Running now")),
    ("ledger", "errors", "both", ("IN FLIGHT, UNDER NO GOAL", "PARKED / QUEUED", "agenda Now", "NEEDS YOU")),
    ("backlog", "errors", "both", ("NEEDS YOU",)),
    ("asks", "errors", "both", ("NEEDS YOU",)),
    ("documents", "errors", "both", ("NEEDS YOU",)),
    ("answered asks", "errors", "both", ("NEEDS YOU",)),
    ("plans", "errors", "both", ("PLANS NOT TICKED CLOSED",)),
    ("fates_error", "src", "both", ("row thread lines", "done-when")),
    ("branch_rows_error", "src", "both", ("row thread lines",)),
    ("checkouts_error", "src", "both", ("Running now",)),
    ("agenda log", "log", "both", ("agenda block",)),
)


def unread_why(snap: dict, key: str) -> "str | None":
    """PURE (backlog #1000 Task 7). The reason `collect` gave for the unread `errors` key `key`, read off the snapshot's
    `cannot` lines (`"<key>: <why>"`), or None when it was read. The snapshot carries no second copy of it."""
    pre = f"{key}: "
    return next((c[len(pre):] for c in snap.get("cannot") or [] if isinstance(c, str) and c.startswith(pre)), None)


def master_head(snap: dict) -> str:
    """PURE (backlog #1000 Task 7). The page header's master: its sha, `NOT READ — <why>` when the merged read failed,
    else `unread`."""
    if snap.get("head"):
        return str(snap["head"])
    why = unread_why(snap, "merged")
    return f"NOT READ — {why}" if why else "unread"


def hand_mark(at, now) -> str:
    """PURE. The mark on a hand-written line recorded at `at` (the agenda's focus and recap, a free step not ticked):
    `not_verified`'s sentence, its age computed at RENDER time from the stored stamp — `age NOT READ`, never 0."""
    return not_verified(age_text(at, now))


def tick_mark(at, now) -> str:
    """PURE. The mark on a free step ticked by hand at `at` (the tick record's own stamp)."""
    age = age_text(at, now)
    if age == "age NOT READ":
        return f"{NOT_VERIFIED} — ticked by hand, age NOT READ"
    return f"{NOT_VERIFIED} — ticked by hand {age} ago"


def free_step_hand(st: dict, ag_at=None):
    """PURE. A free step's hand stamp `{"ticked", "at"}`, or None for a derived step: its stored `hand` (derive_agenda);
    for a step logged before backlog #1000 Task 6 (no stamp — r1 CX-2), from its stored SHAPE: state `free` is open,
    aged from the agenda's `ag_at`; `merged` with the detail derive_agenda gives a hand tick is ticked, `at` None (its
    tick time was never stored). The ONE reader of both — the step's mark and the `every step is done` count (r2 CX-1)."""
    h = st.get("hand")
    if isinstance(h, dict):
        return h
    if st.get("state") == FREE:
        return {"ticked": False, "at": ag_at}
    if st.get("state") == "merged" and str(st.get("detail", "")).startswith("ticked by hand ("):
        return {"ticked": True, "at": None}
    return None


def free_step_mark(st: dict, now, ag_at=None) -> str:
    """PURE. ` · <mark>` for a free step, from free_step_hand; "" for any other step."""
    h = free_step_hand(st, ag_at)
    if h is None:
        return ""
    return " · " + (tick_mark if h.get("ticked") else hand_mark)(h.get("at"), now)


def done_note(item: dict, now: str) -> str:
    """PURE. The ONE sentence every renderer prints for a ledger item, from its `dw` (absent → NOT VERIFIED), its `id`
    and `item.get("since")`."""
    dw, id_ = item.get("dw"), item.get("id", item.get("ref", ""))
    age = age_text(item.get("since"), now)
    verdict, evidence = (dw[0], dw[1]) if isinstance(dw, list) and len(dw) == 2 else (None, "")
    if verdict == DW_MET:
        recorded = f"recorded {age} ago" if age != "age NOT READ" else "recorded: age NOT READ"
        return f"⏳ in flight · DONE? ({evidence}) · {recorded} · close: session-state.py --done {id_}"
    if verdict == DW_OPEN:
        return f"⏳ in flight · checked: {evidence}"
    if verdict == DW_UNREAD:
        return f"⏳ in flight · done-when NOT READ ({evidence})"
    if verdict == DW_DEAD:
        return f"⚠ done-when blocked: {evidence} (as of this build) · re-declare: session-state.py --set-done-when {id_} …"
    return not_verified(age)


# backlog #996 Task 4: the page's and --print's legend — ONE line each for the two words a ledger line can carry
DW_LEGEND = ("DONE? — a ledger entry's declared done-when reads met (its evidence in brackets); it stays listed in "
             "flight until someone closes it (session-state.py --done) or re-declares it",
             "NOT VERIFIED — a ledger entry that declares no done-when: its in-flight claim is hand-written, and "
             "nothing checks it")


def entry_notes(entries, now) -> list:
    """PURE. backlog #996 Task 4: `[[id, sentence], …]` for the ledger entries behind one printed item — the sentence
    is `done_note`'s, never built here."""
    return [[x["id"], done_note(x, now)] for x in entries or [] if isinstance(x, dict) and "id" in x]


def look_done(snap: dict) -> int:
    """PURE. backlog #996 Task 4 row 6: how many DISTINCT ledger ids read `DONE?` anywhere on the snapshot — a thread's
    entries, the placed ones, both loose groups and NEEDS YOU (with its `also`). One id at two sites is ONE."""
    def items():
        for g in snap.get("goals") or []:
            for t in g.get("threads") or []:
                yield from t.get("entries") or []
            yield from g.get("placed") or []
        yield from snap.get("inflight_loose") or []
        yield from snap.get("parked_loose") or []
        for n in snap.get("needs") or []:
            if isinstance(n, dict) and n.get("source") == "ledger":
                yield dict(n, id=n.get("ref"))
            for a in (n.get("also") or []) if isinstance(n, dict) else []:
                if isinstance(a, dict) and a.get("source") == "ledger":
                    yield dict(a, id=a.get("ref"))
    met = [x.get("id") for x in items() if isinstance(x, dict) and isinstance(x.get("dw"), list)
           and x["dw"][:1] == [DW_MET]]
    return len(set(met))


def _dw_problems(entries: list, src: dict) -> list:
    """backlog #996 Task 3 row 5: one `ledger_problems` line per entry whose done-when is blocked as of this build."""
    out = []
    for e in entries:
        verdict, evidence = eval_done_when(e, src)
        if verdict == DW_DEAD:
            id_ = _entry_ref(e)
            out.append(f"entry {id_}: done-when blocked: {evidence} (as of this build) — re-declare: "
                       f"session-state.py --set-done-when {id_} …")
    return out


def _ledger_owed(entry: dict, src: "dict | None" = None) -> dict:
    """backlog #650: what an in-flight entry adds so the page can say why it is OWED — `since` (its `at`, when it was
    recorded) and, given the sources, the `blockers` it DECLARES (`after`, read by `declared_prerequisites` — never its
    prose). Each key is set only when there is something to say, so a tree with none fingerprints as before."""
    out: dict = _ledger_since(entry)
    if "until" in entry:   # backlog #652: a DATED wait, declared (a full `YYYY-MM-DD`, its year settled at WRITE time —
        # r1 F1), with the entry's own recorded wait, which the date bounds: a passed date retires THAT entry's wait,
        # never a text another source still records (r1 F4, `owed_reason`)
        w = entry.get("waits")
        out["until"] = [{"date": _SS.clean(str(entry["until"]), 20),
                         "waits": _SS.clean(w, 160) if isinstance(w, str) and w.strip() else None}]
    if src is not None:
        found = _declared_blockers([entry], src)
        if found:
            out["blockers"] = found
    return out


MEASURE_BUDGET_S = 20   # backlog #815 R1-CX-B2: the measuring pass's TOTAL time (43 real checkouts took 7.8 s, 12-04)


def measure_worktrees(ledger: list, measure=None, base=None, budget_s=None, resolve=None, deadline=None) -> dict:
    """backlog #672. Every worktree a ledger entry DECLARES (`session-state.py --add --worktree`), measured ONCE by
    the watchdog's own function (`agent-watchdog.py:newest_change_ns`, injectable as `measure`) — never a second
    walk. path -> {"changed": the newest change as a local SECOND_FMT stamp} | {"gone": True} (no such directory) |
    {"unread": "<Type>: <why>"} (the watchdog could not read it: CANNOT RUN, never a time and never running).
    backlog #815 r1: a relative path is read against `base` (the MAIN checkout, R1-CX-M1), and paths naming ONE
    directory (a symlink, `/var` and `/private/var`) are measured once; a reading whose path is not its realpath
    carries it as `real`, the key every join compares (R1-CL-L1). The pass has a TOTAL budget of `budget_s` seconds
    (R1-CX-B2), or until `deadline` (a `time.monotonic()` instant, shared with `list_checkouts`): it runs in a daemon
    thread, and a path not measured when the budget runs out reads NOT READ — kept, never dropped, and never waited on
    (a stalled filesystem no longer holds the page). ⛔ r2 R2-CX-B1: EVERY filesystem call on a path — the realpath
    (`resolve`, injectable), the existence check and the walk — runs inside that thread, so a lookup that never
    returns leaves its path NOT READ on time; a path whose realpath did not finish carries no `real`."""
    measure, resolve = measure or _WD.newest_change_ns, resolve or os.path.realpath
    budget_s = (max(0.0, deadline - time.monotonic()) if deadline is not None else
                MEASURE_BUDGET_S if budget_s is None else budget_s)
    paths = list(dict.fromkeys(e["worktree"] for e in ledger or []
                               if isinstance(e, dict) and isinstance(e.get("worktree"), str) and e["worktree"]))
    real: dict = {}                      # path as declared -> its realpath, read against `base`
    done: dict = {}                      # realpath -> its reading: ONE measurement per directory
    lock, stop = threading.Lock(), threading.Event()

    def walk():
        for p in paths:
            if stop.is_set():
                return
            try:
                r = resolve(os.path.join(base, p) if base else p)
            except Exception as exc:   # noqa: BLE001 - NOT READ, named (this thread cannot raise to us)
                with lock:
                    done[("unresolved", p)] = {"unread": _SS.clean(f"{type(exc).__name__}: {exc}", 160)}
                continue
            with lock:
                real[p] = r
                if r in done:          # a symlink, `/var` and `/private/var`: its directory is already measured
                    continue
            # a symlink's own lstat is the link's time, not the work's, so the REALPATH is what is measured
            try:
                got = ({"gone": True} if not os.path.isdir(r) else
                       {"changed": _dt.datetime.fromtimestamp(measure(r) / 1e9).strftime(SECOND_FMT)})
            except Exception as exc:   # noqa: BLE001 - NOT READ, named, never a time (this thread cannot raise to us)
                got = {"unread": _SS.clean(f"{type(exc).__name__}: {exc}", 160)}
            with lock:
                done[r] = got
    worker = threading.Thread(target=walk, name="measure-worktrees", daemon=True)
    worker.start()
    worker.join(budget_s)
    stop.set()
    with lock:
        done, real = dict(done), dict(real)
    late = {"unread": f"not measured within {budget_s:g} s (the measuring pass's time budget, backlog #815)"}
    return {p: dict(done.get(real.get(p, ("unresolved", p))) or late)
            | ({"real": real[p]} if real.get(p, p) != p else {}) for p in paths}


def _worktree_records(text: str) -> list:
    """PURE (backlog #815). Every record of `git worktree list --porcelain -z` as {"path", "branch", "bare", "head"}, in
    git's order. A detached head has branch None; `head` is its HEAD commit (backlog #862 R2-2), None when not named
    or when git names its all-zero id — an unborn worktree, which has no commit (backlog #862 Phase 6, R3-1). ⛔ r2
    R2-CX-B2: the listing is NUL-delimited — each line ends in NUL and a
    record in one more — because a path may hold a newline, which the line-based form splits into a path that reads
    gone."""
    out = []
    for block in text.split("\0\0"):
        rec = dict((ln.split(" ", 1) + [""])[:2] for ln in block.split("\0") if ln)
        if "worktree" not in rec:
            continue
        b = rec.get("branch")
        out.append({"path": rec["worktree"], "branch": b.removeprefix("refs/heads/") if b else None,
                    "bare": "bare" in rec, "head": rec.get("HEAD") if (rec.get("HEAD") or "").strip("0") else None})
    return out


def parse_worktree_list(text: str) -> list:
    """PURE (backlog #815). `git worktree list --porcelain -z` as [{"path", "branch"}], in git's order. A `bare` record
    holds no checkout, so it is dropped. ⛔ A `prunable` one is KEPT (r1 R1-CX-B1): git says its gitdir link is
    broken, not that its directory is gone — files there can still be edited. It is measured, and a missing
    directory reads `gone`."""
    return [{"path": r["path"], "branch": r["branch"]} for r in _worktree_records(text) if not r["bare"]]


def list_checkouts(main: pathlib.Path, run, resolve=None, budget_s=None, deadline=None, archived=None) -> tuple:
    """backlog #815. (every checkout but the main one, None), or (None, why) — CANNOT RUN, never an empty list.
    Asked from the MAIN checkout, so a page built in a private clone (`regen-pages.py`) still lists the owner's
    worktrees. ⛔ The MAIN checkout is EXCLUDED: it holds the owner's own edits, which are not agent work — counted, it
    would make Running now say something runs whenever the owner touches a file. ⛔ It is found by PATH (realpath),
    never by position (r1 R1-CX-M2): a bare main record is excluded before the bare ones are dropped, so the first
    linked checkout is never lost; a listing that does not name the main checkout is CANNOT RUN. ⛔ r2 R2-CX-B1: the
    realpaths (`resolve`, injectable) run inside a deadline — `budget_s` seconds, or until `deadline`, the instant
    `measure_worktrees` shares — and a listing they cannot finish in time is CANNOT RUN. ⛔ backlog #982: a checkout
    the archiver RECORDS moving (`archived`; default `gen-work-lines.py:archived_at`, the archiver's log) is EXCLUDED
    too: it stays registered, so on 2026-12-16 99 of them (about 100 MB each) were walked first
    and every live checkout went NOT READ. A late write meant for it fails at its old path (the archiver's
    placeholder), so no work happens there. ⛔ r1 CX-H3: skipped only when POSITIVELY recorded, never by directory: a
    live checkout put under the archive directory by hand is still listed. ⛔ r3 CX-H1: and only at the HEAD the move
    recorded (`archived`: archive path -> HEAD; default `archived_at`): a different worktree later registered at the
    same path is not the one moved, so it is listed. An archiver that cannot be imported is
    CANNOT RUN (r1 CL-L2), never an exception. BOUND: a move the log does not record (one by hand, or one the archiver
    logged under another `--log-dir`) is still listed — it costs time, it hides nothing (r1 CL-L3)."""
    resolve = resolve or os.path.realpath
    if archived is None:
        try:
            archived = _sibling("gen-work-lines").archived_at(main)
        except Exception as exc:   # noqa: BLE001 - CANNOT RUN, named (r1 CL-L2)
            return None, ("the archiver's record of archived checkouts could not be read (gen-work-lines.py: "
                          f"{_SS.clean(f'{type(exc).__name__}: {exc}', 160)})")
    archived = {str(a): h for a, h in archived.items()}
    rc, out = run(["git", "worktree", "list", "--porcelain", "-z"], main, 30)
    if rc != 0:
        return None, f"git worktree list exited {rc}: {_SS.clean(out, 160)}"
    recs = _worktree_records(out)
    if not recs:
        return None, "git worktree list named no checkout, not even the main one"
    budget_s = (max(0.0, deadline - time.monotonic()) if deadline is not None else
                MEASURE_BUDGET_S if budget_s is None else budget_s)
    got: dict = {}

    def identify():
        try:
            got["ids"] = resolve(str(main)), [resolve(r["path"]) for r in recs], {resolve(a): h for a, h in archived.items()}
        except Exception as exc:   # noqa: BLE001 - CANNOT RUN, named (this thread cannot raise to us)
            got["error"] = _SS.clean(f"{type(exc).__name__}: {exc}", 160)
    worker = threading.Thread(target=identify, name="list-checkouts", daemon=True)
    worker.start()
    worker.join(budget_s)
    ids, err = dict(got).get("ids"), dict(got).get("error")
    if ids is None:
        return None, (f"the checkouts git listed could not be resolved ({err})" if err else
                      f"the checkouts git listed were not resolved within {budget_s:g} s (the measuring pass's time "
                      "budget, backlog #815)")
    me, reals, moved = ids
    if me not in reals:
        return None, f"git worktree list did not name the main checkout {_SS.clean(str(main), 160)}"
    return [{"path": r["path"], "branch": r["branch"]} for r, real in zip(recs, reals)
            if not r["bare"] and real != me and not (real in moved and r["head"] == moved[real])], None


def _ledger_worktree(entry: dict, src: dict) -> dict:
    """backlog #672: the worktree an entry declares, with the reading `collect` took of it (`src["worktrees"]`). Set
    only when the entry declares one, so a tree with none fingerprints as before. A declared path the sources hold
    no reading for is NOT READ, never running."""
    p = entry.get("worktree")
    if not isinstance(p, str) or not p:
        return {}
    got = (src.get("worktrees") or {}).get(p) or {"unread": "not measured in this snapshot"}
    return {"worktree": {"path": p} | got}


def _instant(stamp) -> _dt.datetime:
    """A SECOND_FMT or MINUTE_FMT stamp as a time; ValueError/TypeError when it is neither."""
    try:
        return _dt.datetime.strptime(str(stamp), SECOND_FMT)
    except ValueError:
        return _dt.datetime.strptime(str(stamp), MINUTE_FMT)


def worktree_build(wt: dict, now) -> dict:
    """PURE (backlog #672). One declared worktree read against `now` — the READER's clock (PR #606 r1 Codex MAJOR 1,
    Claude F1: a snapshot replayed hours later is judged at the time it is read, never at the time it was taken, so a
    dead builder stops being `building` QUIET_MIN after its last change however old the snapshot is). Both stamps are
    SECOND_FMT or MINUTE_FMT; the gap is counted in seconds. As {"state", "text"}:
      building — changed under the watchdog's window (`QUIET_MIN`) before `now`: the item is RUNNING;
      quiet    — changed `QUIET_MIN` or more minutes before: Owed, `quiet N min`;
      ahead    — stamped more than AHEAD_TOLERANCE_S after `now` (the clock is read AFTER the measure, r1 Codex MAJOR 2,
                 so only a skewed clock or a future mtime lands here): Owed, never running;
      gone     — the directory is missing: Owed, `worktree gone`;
      unread   — the watchdog could not read it, or a time does not read: Owed, NOT READ."""
    if wt.get("gone"):
        return {"state": "gone", "text": "worktree gone"}
    try:
        secs = int((_instant(now) - _instant(wt["changed"])).total_seconds())
    except (KeyError, ValueError, TypeError):
        why = wt.get("unread") or "its change time does not read against the reader's clock"
        return {"state": "unread", "text": f"worktree NOT READ ({why})"}
    if secs < -AHEAD_TOLERANCE_S:
        return {"state": "ahead", "text": f"worktree change stamped {-secs // 60} min AFTER this snapshot"}
    if secs < _WD.QUIET_MIN * 60:
        return {"state": "building", "text": f"building · last change {max(secs, 0) // 60} min ago"}
    return {"state": "quiet", "text": f"quiet {secs // 60} min"}


def _builds(entries: list, now) -> dict:
    """backlog #672: what a NOW entry carries — the `builds` of every worktree its entries declare, judged at `now`
    (the reader's clock). Only when one is declared, so an item with none is the dict it was before."""
    got = [worktree_build(e["worktree"], now) | ({"key": _wt_key(e["worktree"])} if e["worktree"].get("path") else {})
           for e in entries if isinstance(e, dict) and isinstance(e.get("worktree"), dict)]
    return {"builds": got} if got else {}   # r2 R2-CX-M1: each carries its checkout's `key`, so it is counted once


def _building(x: dict) -> bool:
    return any(b["state"] == "building" for b in x.get("builds") or [])


def idle_days(since, now) -> "int | None":
    """PURE (backlog #650). Whole days from `since` to `now` (`YYYY-MM-DD HH:MM`, the time the report RUNS — r1 Claude
    F4). `since` is a full stamp, or the ledger's `mm-dd HH:MM` (the ledger stores no year). Its year (r2 N3) is the
    LATEST one that does not put it after `now` — so an entry seven months old counts back 7 months, never forward
    5 — except that a time UNDER A DAY ahead is this moment's (r1 Codex 3, Claude F3 — a wall clock repeats an hour
    at the DST fallback, and a ledger write can land a minute after the snapshot's clock, so "a little later than
    now" is no evidence of last year). 02-29 is read in the years that have one. A gap under a day EITHER way is 0.
    None when either does not read, or a FULL stamp is a day or more AHEAD of `now`: the page then says
    `idle ? days`, never 0."""
    m = _SINCE_RE.fullmatch(since.strip()) if isinstance(since, str) else None
    try:
        when = _dt.datetime.strptime(now, MINUTE_FMT)
        if not m:
            return None
        rest = [int(g) for g in m.groups()[1:]]
        years = [int(m.group(1))] if m.group(1) else range(when.year + 1, when.year - 9, -1)   # newest first
        cands = []
        for y in years:
            try:
                cands.append(_dt.datetime(y, *rest))
            except ValueError:                    # 02-29 in a year without one
                pass
        if not cands:
            return None
        near = [c for c in cands if _dt.timedelta(0) < c - when < _dt.timedelta(days=1)]
        past = [c for c in cands if c <= when]
        then = (near or past or cands)[0]
    except (ValueError, TypeError):
        return None
    gap = when - then
    if abs(gap) < _dt.timedelta(days=1):
        return 0
    return gap.days if gap > _dt.timedelta(0) else None


_UNTIL_RE = re.compile(r"\d{4}-\d\d-\d\d")


def until_date(until) -> "_dt.date | None":
    """PURE (backlog #652). The day a declared `until` names — or None when it is not a full, real `YYYY-MM-DD`.
    r1 F1 (both halves): the YEAR is settled ONCE, when the wait is declared (`session-state.py --add --until <mm-dd>`
    stores the first such day on or after the day it is written), so it is never guessed here: a yearless `mm-dd`
    is not read (no year is ever reconstructed from a yearless `since` or from the reader's clock)."""
    if not (isinstance(until, str) and _UNTIL_RE.fullmatch(until)):
        return None
    try:
        return _dt.date.fromisoformat(until)
    except ValueError:
        return None


def until_state(u: dict, today: "_dt.date | None") -> tuple:
    """PURE (backlog #652). ONE declared `until` record judged on `today`, as (state, words): `live` (its day is not
    over: `until <mm-dd>`), `passed` (from the day after: `wait date passed <mm-dd>`) or `unread` (no date, or no
    `today`: `until <value> (date not read)` — a live reason, never dropped, never passed). The one reader of a
    record: the Owed list (`owed_reason`) and the `--print` leaf (`derive_thread`) both say what this says."""
    day = until_date(u.get("date"))
    if day is None or today is None:
        return "unread", f"until {u.get('date')} (date not read)"
    if day < today:
        return "passed", f"wait date passed {day:%m-%d}"
    return "live", f"until {day:%m-%d}"


def _today(now) -> "_dt.date | None":
    try:
        return _dt.datetime.strptime(now, MINUTE_FMT).date()
    except (ValueError, TypeError):
        return None


def _finished(b: dict, started: bool = False) -> str:
    """A done or abandoned blocker as its alarm: `blocker done <mm-dd> (<ref>), not started`, or
    `prerequisite <ref> <why> — re-plan` (r1 Codex 1: an abandoned prerequisite is never `done`). backlog #672: an
    item that declares a worktree makes no `not started` claim (PR #606 r1 Claude F2)."""
    if b["state"] == "abandoned":
        return f"prerequisite {b['ref']} {b.get('why') or 'abandoned'} — re-plan"
    when = (f"blocker done {b['when'][5:10]}" if isinstance(b.get("when"), str) and _STAMP.fullmatch(b["when"])
            else "blocker done, date not read")
    return f"{when} ({b['ref']})" + ("" if started else ", not started")


def owed_reason(x: dict, now) -> tuple:
    """PURE (backlog #650). Why an Owed item is not being worked, as (waits, alarm, idle) — waits and alarm may be None:
      waits — every RECORDED wait first (never hidden), then each declared prerequisite still open or not read;
      alarm — every FINISHED reason, each once, in order: a declared prerequisite done or abandoned; or, when the
              item has no recorded wait and declares no prerequisite at all, `no reason recorded — idle N days` (N
              from its newest `since` to `now`; `?` when no time reads). Never the neutral "not recorded";
      idle  — no LIVE reason is left (r1 Codex 5): no declared prerequisite open or unread, and no recorded wait. A
              recorded wait is prose and never expires (Phase 6: prose is never read for refs) — unless its entry
              DECLARES an `until` (backlog #652): while that day is not over it is a live reason (`until <mm-dd>`);
              from the day after, `wait date passed <mm-dd>, not started` is an alarm and that entry's recorded
              wait is retired — by ENTRY (r1 F4): a wait text another source still records (`undated_waits`, or
              an entry whose date is live or unread) stands. Only an idle item with an alarm is listed at session
              start."""
    blockers = x.get("blockers") or []
    builds = x.get("builds") or []
    # backlog #652: each declared `until` is LIVE, PASSED or not read (`until_state`). A PASSED one is an alarm and
    # retires ITS entry's recorded wait — r1 F4: only a text no other source still records (an undated source's, or
    # a live or unread dated entry's), so a second entry waiting on the same text keeps its wait
    today = _today(now)
    live_until, passed_until, gone = [], [], set()
    kept = {p for p in (x.get("undated_waits") or "").split("; ") if p}
    for u in x.get("until") or []:
        state, words = until_state(u, today)
        parts = {p for p in (u.get("waits") or "").split("; ") if p}
        if state == "passed":   # r1 CX-1: the date is declared by hand — marked, as a live one is
            passed_until.append(f"{words} {DECLARED_TAG}" + ("" if builds else ", not started"))
            gone |= parts
        else:
            live_until.append(words)
            kept |= parts
    recorded = [p for p in (x.get("waits") or "").split("; ") if p and not (p in gone and p not in kept)]
    pending = [b for b in blockers if b["state"] not in ("done", "abandoned")]
    # backlog #1000 T6: the recorded waits and the declared dates (live or unread) are hand-written — tagged ONCE after
    # them, as a leaf's `waits on …, until …` is (r1 CL-2: an until-only wait was left bare); the declared prerequisites
    # after them are read from their sources, so they carry no tag
    hand = _join_waits(*recorded, *live_until)
    waits = _join_waits(f"{hand} {DECLARED_TAG}" if hand else "",
                        *(f"{b['ref']} ({'open' if b['state'] == 'open' else 'state not read'})" for b in pending))
    idle = not pending and not recorded and not live_until
    # backlog #672 + PR #606 r1 Claude F2: `not started` is claimed only when NO worktree is declared. A declared one
    # either shows the work began (building, quiet, ahead) or was not read or was removed — the page cannot say
    # `not started` of a source it did not read, and a declared directory existed when it was declared.
    started = bool(builds)
    alarms: list = []
    for b in [b for b in blockers if b not in pending]:
        if _finished(b, started) not in alarms:
            alarms.append(_finished(b, started))
    for a in passed_until:   # backlog #652
        if a not in alarms:
            alarms.append(a)
    for w in builds:   # backlog #672: a worktree that is quiet, gone or not read is said, never hidden
        if w["state"] != "building" and w["text"] not in alarms:
            alarms.append(w["text"])
    if alarms:
        return waits, "; ".join(alarms), idle
    if waits:
        return waits, None, idle
    days = [d for d in (idle_days(s, now) for s in x.get("since") or []) if d is not None]
    n = min(days) if days else None
    return None, f"no reason recorded — idle {'?' if n is None else n} day{'' if n == 1 else 's'}", idle


def merge_when(full) -> str:
    """PURE. A stored `YYYY-MM-DD HH:MM` -> the leaf's `mm-dd hh:mm`; anything else says TIME_UNREAD, never blank."""
    try:
        return _dt.datetime.strptime(full, MINUTE_FMT).strftime("%m-%d %H:%M")
    except (TypeError, ValueError):
        return TIME_UNREAD


def local_minute(iso, tz=None):
    """PURE given `tz` (None = this machine's zone). gh's `mergedAt` (ISO, with a zone) -> `YYYY-MM-DD HH:MM`
    in the owner's local time, or None when it does not parse or carries no zone (a guessed zone is a wrong time)."""
    try:
        t = _dt.datetime.fromisoformat(str(iso).replace("Z", "+00:00"))
    except ValueError:
        return None
    return t.astimezone(tz).strftime(MINUTE_FMT) if t.tzinfo is not None else None


def _merge_time(n: int, src: dict):
    """The merge minute of a MERGED PR #n; None when unread. ⛔ review r1 X2: GitHub's `mergedAt` FIRST — it is
    when the PR merged. Master's committer date is only the fallback (a fast-forwarded commit carries the time it
    was MADE), and a missing committer date never hides a readable `mergedAt`."""
    gh = (src.get("all_merged_at") or {}).get(n)
    if gh:
        return gh
    merged = src["merged_by_pr"] or {}
    return (src.get("merged_at") or {}).get(merged[n]) if n in merged else None


def is_parked(entry: dict) -> bool:
    """A ledger entry that PARKS work rather than doing it: DECLARED `kind` owner-wait, or its text says so
    (`PARKED_RE` / `PARKED_LEAD_RE`, after its negations are struck out)."""
    text = PARKED_NOT_RE.sub(" ", str(entry.get("what", "")))
    return (entry.get("kind") == _SS.KIND_WAIT or bool(PARKED_RE.search(text))
            or bool(PARKED_LEAD_RE.search(text)))


def _age_hours(merged_at, at):
    try:
        return (_dt.datetime.strptime(at, MINUTE_FMT)
                - _dt.datetime.strptime(merged_at, MINUTE_FMT)).total_seconds() / 3600
    except (TypeError, ValueError):
        return None


def bucket(t: dict, at) -> str:
    """PURE. The ONE recency bucket of a derived leaf, drawn at `at` (`YYYY-MM-DD HH:MM`):
      now            — ⛔ FIRST, whatever its state: a ledger entry that is not parked names it (`inflight`,
                       review r1 X1 — work in flight on a thread that already landed is current, never folded);
      recent / older — merged (or closed, `closed_at`) within RECENT_HOURS of `at`, or before that; superseded and
                       withdrawn are older. ⛔ review r2 X1: with `ended_at` (every ref's merge or close minute) the
                       leaf is RECENT when ANY ref ended within the window, whatever the aggregate state says. ⛔ A time (or `at`) that cannot be read is RECENT: an age never read never
                       folds a leaf. A closed leaf with NO `closed_at` key was logged before close times were read: older;
      parked         — a parked ledger entry names it (`is_parked`) and it has not landed;
      queued         — unstarted and planned: a declared `waits on` (state blocked), or an unstarted `fix`/`blocker`
                       thread — declared under its goal, which is the plan (review r1 C2, the owner's "queued (planned)");
      later          — an unstarted `bookkeeping` or `side` thread;
      now            — everything else: an open PR, and ⚠ CANNOT RUN / ❓ NOT FOUND (unknown never folds)."""
    state = t["state"]
    # A snapshot logged before `inflight` was stored still says so in its detail (one spelling, `derive_thread`'s).
    if t.get("inflight", " · in flight: " in str(t.get("detail", ""))):
        return "now"
    if state in ("merged", "closed"):
        if state == "closed" and "closed_at" not in t:
            return "older"
        if state == "merged" and t.get("by_cell"):
            return "older"   # backlog #689 r1 M1: ✅ by its Status cell alone has no merge time to age — never recent
        # ⛔ review r2 X1: every ref's end (`ended_at`); a snapshot logged before it was stored has only the
        # aggregate's own time. OLDER only when EVERY end was read and is past the window.
        ends = t.get("ended_at", [t.get("merged_at") if state == "merged" else t.get("closed_at")])
        ages = [_age_hours(w, at) for w in ends]
        return "older" if ages and all(a is not None and a > RECENT_HOURS for a in ages) else "recent"
    if state in LANDED:
        return "older"
    if t.get("parked"):
        return "parked"
    if state == "blocked":
        return "queued"
    if state == "next":
        return "queued" if t.get("relation") in QUEUED_RELATIONS else "later"
    return "now"


def _pr_state(n: int, src: dict) -> tuple[str, str]:
    """(state, detail) for PR #n. Master's subjects decide `merged` first: they are what landed."""
    merged = src["merged_by_pr"]
    if merged is not None and n in merged:
        return "merged", f"merged {merge_when(_merge_time(n, src))} · {merged[n]}"
    if src["errors"].get("merged") or src["errors"].get("gh"):
        why = src["errors"].get("merged") or src["errors"].get("gh")
        return "cannot", f"CANNOT RUN — {why}"
    pr = src["open"].get(n)
    if pr is not None:
        bits = [f"PR #{n} open"] + (["draft"] if pr.get("isDraft") else [])
        if pr.get("mergeStateStatus"):
            bits.append(_SS.clean(pr["mergeStateStatus"], 20).lower())
        bits.append(_SS.check_summary(pr.get("statusCheckRollup")))
        return "open", " · ".join(bits)
    st = src["all"].get(n)
    if st == "MERGED":
        return "merged", (f"merged {merge_when(_merge_time(n, src))} · "
                          f"{src['all_merge_sha'].get(n) or '(sha unread)'}{NOT_ON_MASTER}")
    if st == "CLOSED":
        when = (src.get("all_closed_at") or {}).get(n)
        return "closed", (f"PR #{n} closed {merge_when(when)} without merging" if when
                          else f"PR #{n} closed without merging · close {TIME_UNREAD}")
    return "notfound", f"PR #{n} is not among the {ALL_LIMIT} newest PRs gh listed"


def derive_thread(t: dict, src: dict, now: "str | None" = None, by_row: bool = False) -> dict:
    """PURE. One declared thread + the read sources -> the thread with `state` and `detail`. `now` (the minute stamp)
    lets a declared `waits on` whose date has passed be FLAGGED expired rather than block (backlog #612); None reads no
    expiry. `by_row` — an AGENDA STEP's reading (backlog #515/#611): each live backlog row it names is done by its
    Status cell (`closed_rows`), never by a merged PR that names it; a tree leaf keeps the merge reading, and only a
    leaf NO PR names (none merged, none open) reads its rows' Status cells — ✅ when every live row is (backlog #689),
    unless a live (unparked) ledger entry names it: in-flight work beats the cell. ⚠ BOUNDED (r1 M2): the cells are read
    from the checkout this runs in, so a branch that ticks its own row reads ✅ before its PR opens — the agenda's
    accepted r3 F2 limit; the pages render from a fresh origin/master. (r1 m3) With git or gh unread, an all-✅ leaf
    reads CANNOT RUN — the stricter reading, unlike an agenda step."""
    prs = [n for k, n in t["refs"] if k == "PR"]
    rows = list(dict.fromkeys(n for k, n in t["refs"] if k == "backlog"))   # r1 C8: a row named twice is ONE row
    # backlog #484: each backlog ref has its OWN fate (None = live). `fates` is None when the backlog was not
    # read, and holds EVERY Items row (fated or None) when it was, so a row absent from it does not exist.
    fates = src.get("fates")
    fate_of = {n: (fates or {}).get(n) for n in rows}
    live_rows = [n for n in rows if fate_of[n] is None]
    whens: list = []          # backlog #497: the merge minute of every merged PR (None where it was not read)
    closes: list = []         # review r1 C6: the close minute of every closed PR (None where it was not read)
    open_pr = None            # review r1 X1: the open PR a backlog-only thread resolved to by its TITLE
    # running-vs-owed r3 Codex M1: EVERY open PR its rows resolve to, not only the first — and (backlog #518) whatever
    # the leaf shows: a MIXED thread (one ref merged, a live row resolving to an open PR) took the merged branch below
    # and owned none, so its open PR showed as stray RUNNING work past the thread's declared wait.
    opened = [p for p in (src.get("open") or {}).values()
              if any(re.search(rf"\bbacklog #{n}\b", p.get("title") or "") for n in live_rows)]
    resolved = [int(q["number"]) for q in opened]
    # backlog #515/#611: an agenda step naming rows and NO PR is done by the rows' Status cells, never by a merged PR
    # found naming them; a step that names its PR follows that PR. `closed` None = the cells were not read
    by_row = by_row and not prs
    closed = src.get("closed_rows") if by_row else None
    row_open = [n for n in live_rows if n not in closed] if by_row and closed is not None else []
    # r1 C7: a step whose rows are ALL ✅ needs neither git nor gh — its Status cells decide it, so a failed read of
    # either does not make it CANNOT RUN (it says the merge was not read instead)
    unread = src["errors"].get("merged") or src["errors"].get("gh")
    by_cells = by_row and bool(live_rows) and closed is not None and not row_open
    # r2 Codex M1: an OPEN PR naming a row outranks the row's ✅ — whether or not the merge log was read, a step whose
    # rows are all ✅ but which an open PR still works on reads ⏳ open, never ✅ (the precedence: open before merged).
    # ⚠ STATED LIMIT (r3 F2, kept on purpose): `opened` matches a title that merely MENTIONS `backlog #N`, so an
    # unrelated open PR (`File backlog #700, found after backlog #10`) holds a finished step at ⏳, while the tree leaf
    # (by_row=False) reads it ✅. Kept because in the house flow the ✅ is ticked ON the PR branch before it opens and
    # the tree reads docs/backlog.md from its own checkout, so a ✅ row with its PR open SHOULD read ⏳; a title cannot
    # tell the two apart, and `and not hit` would show a second slice ✅ once its first merged. The cost is asymmetric:
    # a stale hold costs a glance (the detail says the ✅ is in the cell and names the PR), a false ✅ hides open work.
    cells_held = by_cells and bool(opened)
    by_cells = by_cells and not cells_held
    by_cell = False   # backlog #689 r1 M1: a tree leaf ✅ by its Status cell alone — no merge time, so it buckets older
    if prs:
        found = [_pr_state(n, src) for n in prs]
        state = next(s for s in PRECEDENCE if any(f[0] == s for f in found))
        detail = " · ".join(d for _, d in found)
        whens = [_merge_time(n, src) for n, f in zip(prs, found) if f[0] == "merged"]
        closes = [(src.get("all_closed_at") or {}).get(n) for n, f in zip(prs, found) if f[0] == "closed"]
    elif unread and not by_cells and not cells_held:
        state, detail = "cannot", f"CANNOT RUN — {unread}"
    else:
        # r2 X3: `hit` is the leaf's MERGE, so a list tail counts only for a row ✅ in its Status cell; `named` (any
        # subject naming a live row, list tail included) is CONTEXT only — it decides whether an open row says the PR.
        # r3 M1: a leaf naming SEVERAL rows takes a list tail as its merge only when EVERY live row is ✅ there — one ✅
        # row of two made `(backlog #23, backlog #46) (#537)` read merged while backlog #46 was open
        _cr = src.get("closed_rows")
        leaf_closed = _cr if _cr is not None and all(n in _cr for n in live_rows) else None
        hit = next(((sha, pr) for sha, pr, subj in src.get("merged_rows") or []
                    if any(_subject_merges_row(subj, n, leaf_closed) for n in live_rows)), None)
        named = any(_subject_names_row(subj, n) for _, _, subj in src.get("merged_rows") or [] for n in live_rows)
        if by_cells:
            state, detail = "merged", ", ".join(f"backlog #{n}" for n in live_rows) + " ✅ in its Status cell"
            if unread:
                detail += f" · the merge was not read ({unread})"
            elif hit:
                whens = [(src.get("all_merged_at") or {}).get(hit[1]) or (src.get("merged_at") or {}).get(hit[0])]
                detail += f" · merged {merge_when(whens[0])} · {hit[0]} via PR #{hit[1]}"
        elif hit and not row_open and not cells_held:
            whens = [(src.get("all_merged_at") or {}).get(hit[1]) or (src.get("merged_at") or {}).get(hit[0])]
            state, detail = "merged", f"merged {merge_when(whens[0])} · {hit[0]} via PR #{hit[1]}"
        elif opened:
            p = opened[0]
            open_pr = int(p["number"])
            state, detail = "open", (f"PR #{p['number']} open" + (" · draft" if p.get("isDraft") else "")
                                     + " · " + _SS.check_summary(p.get("statusCheckRollup")))
            if cells_held:
                detail = (", ".join(f"backlog #{n}" for n in live_rows) + " ✅ in its Status cell, but an open PR "
                          "names it · " + detail)
        else:
            # backlog #689: a tree LEAF no PR names is ✅ by its rows' Status cells when EVERY live row is ✅ there — it
            # read ⬜ queued while the backlog said DONE. r1 X1: a live (unparked) ledger entry naming it beats the
            # cell — the work is in flight, so it takes the ⬜ → ⏳ path below and its declared wait is said.
            leaf_cells = src.get("closed_rows")
            flying_here = any(not is_parked(e) for e in src["ledger"] if _ledger_refs(e) & _thread_refs(t))
            if (live_rows and leaf_cells is not None and all(n in leaf_cells for n in live_rows)
                    and not flying_here):
                state, detail = "merged", (_row_list(live_rows) + " ✅ in its Status cell · no merge subject names "
                                           + ("it" if len(live_rows) == 1 else "them") + " as a row")
                by_cell = True
            else:
                state, detail = "next", "no PR names it yet"
        if named and row_open:
            # backlog #515/#611: the PR that named the row is CONTEXT — it may have filed the row, or landed only part.
            # r1 C1: it is a PR that named an OPEN row, and the row it named is said — never a PR that named another row
            ctx = next(((sha, pr, [n for n in row_open if _subject_names_row(subj, n)])
                        for sha, pr, subj in src.get("merged_rows") or []
                        if any(_subject_names_row(subj, n) for n in row_open)), None)
            said = (f"PR #{ctx[1]} ({ctx[0]}) merged naming {_row_list(ctx[2])}" if ctx
                    else "no merged PR names " + ("it" if len(row_open) == 1 else "them"))
            detail = (f"{_row_list(row_open)} is not ✅ in its Status cell · {said}"
                      f" · " + ("no open PR names it" if state == "next" else detail))
    if by_row and live_rows and state != "cannot" and closed is None:
        state, detail = "cannot", (f"CANNOT RUN — the Status cells of {BACKLOG_REL} were not read, so whether "
                                   f"{_row_list(live_rows)} is done cannot be told")
    if rows:
        # backlog #484 — THE PRECEDENCE, exactly. Each ref contributes its own state and the leaf shows the worst:
        #   1. ⚠ CANNOT RUN — the backlog was not read, or a named row is not in its Items table. Never ✅.
        #   2. ⏳ an open PR, ⏳ an in-flight entry (below), ❓ a PR gh did not list — kept; a fate never hides them.
        #   3. ✖ superseded / withdrawn — ONLY when EVERY backlog ref is fated, and it replaces ONLY the merge ✅
        #      (and the ⬜ / ✖ closed of a leaf whose rows are all fated). An unfated ref is live work, so its
        #      state stands. Across fated rows, superseded beats withdrawn: the pointer says where the goal went.
        #   4. otherwise the state above. Every fate is still NAMED in the detail, whatever the glyph.
        fated = [fate_of[n] for n in rows if fate_of[n]]
        missing = [n for n in rows if n not in (fates or {})]
        branch = src.get("branch_rows") or {}      # backlog #970: {row: open PR} for rows only an open branch has
        filed = [n for n in missing if n in branch]
        gone = [n for n in missing if n not in branch]
        if fates is None:
            state, detail = "cannot", (f"CANNOT RUN — {src.get('fates_error') or BACKLOG_REL + ' was not read'}"
                                       f", so a superseded or withdrawn row cannot be ruled out")
        elif gone or filed or fated:
            # backlog #970 r1 (Codex Medium, Claude L3): the arms COMPOSE — a row filed on a branch never hides
            # another row's fate (rule 4: every fate is named), and the filed clause REPLACES "no PR names it yet",
            # which it contradicts, rather than sitting beside it. r2 (Codex Low): a row missing everywhere keeps
            # rule 1's CANNOT RUN state, and the filed rows and fates are still named after its reason
            said = []
            if filed:
                said.append("; ".join(f"backlog #{n} filed in PR #{branch[n]}, not merged" for n in filed))
            if fated:
                said += dict.fromkeys(f[1] for f in fated)
            if gone:
                state, detail = "cannot", " · ".join(
                    ["CANNOT RUN — " + _row_list(gone) + (" is not a row" if len(gone) == 1 else " are not rows")
                     + f" of the {ITEMS_SECTION} table in {BACKLOG_REL}"
                     + (f" ({src['branch_rows_error']})" if src.get("branch_rows_error") else "")] + said)
            else:
                if filed:
                    # a row an OPEN PR's branch files is pending work, never CANNOT RUN — ⏳, naming the PR
                    if state == "next" and detail == "no PR names it yet":
                        detail = ""
                    state = "open" if state != "cannot" else state
                # a filed row is LIVE (not in `fates`), so the fate's glyph never fires beside one — its words do
                if fated and not live_rows and state in ("merged", "next", "closed"):
                    state = "superseded" if any(f[0] == "superseded" for f in fated) else "withdrawn"
                detail = " · ".join(said + ([detail] if detail else []))
    naming = [e for e in src["ledger"] if _ledger_refs(e) & _thread_refs(t)]
    # backlog #514 r2 (Codex MAJOR + MINOR 1/2): the entries naming this thread BY ID, with their parked bit and the wait
    # each declares — the timeline matches a handoff by id (never by `what` inside the detail text), and the agenda
    # reads the waits. Set only when an entry names the thread, so a tree with none fingerprints as before.
    entries = [{"id": _entry_ref(e), "parked": is_parked(e)} | _ledger_waits(e) | _ledger_owed(e)
               | _ledger_worktree(e, src)   # backlog #672
               | _ledger_dw(e, src)         # backlog #996 Task 3: the done-when verdict, an annotation
               for e in sorted(naming, key=lambda e: str(e.get("id", "")))]
    # backlog #650 (Phase 6): the prerequisites the entries naming this thread DECLARE (`after`), read live. The
    # thread line's own words contribute nothing: prose is never read for refs. A self-reference is refused at write.
    blockers = _declared_blockers(sorted(naming, key=lambda e: str(e.get("id", ""))), src)
    # backlog #497: a PARKED entry is not work in flight — it is shown as parked, and never turns ⬜ into ⏳.
    parked = [_SS.clean(e.get("what", ""), 160) for e in naming if is_parked(e)]
    # backlog #996 Task 3: a met entry's `what` carries the word ` (DONE?)` — the word only, no time-relative text
    flying = [_SS.clean(e.get("what", ""), 160) + (" (DONE?)" if eval_done_when(e, src)[0] == DW_MET else "")
              for e in naming if not is_parked(e)]
    if flying and state in ("next", "notfound", "superseded", "withdrawn"):
        state = "inflight"
    if flying:
        detail += " · in flight: " + "; ".join(flying)
    if parked:
        detail += " · parked: " + "; ".join(parked)
    if t.get("ledger"):
        detail += f" · declared in the ledger ({t['ledger']}), not yet on master"
    expired = wait_expired(t.get("waits"), now)
    if t.get("waits") and expired and state in ("next", "inflight"):
        # backlog #612: a declared wait whose latest date has passed is FLAGGED, never shown as a live reason
        detail += f" · ⚠ wait expired {expired}: {t['waits']} {DECLARED_TAG} — re-check it or re-declare it"
    elif t.get("waits") and state in ("next", "inflight"):
        state = "blocked" if state == "next" else state
        detail += f" · waits on {t['waits']} {DECLARED_TAG}"
    # backlog #514 r2: a wait an entry naming this thread declares (`--add --waits`) is said on the leaf in every state,
    # beside the line's own — never hidden by it
    # backlog #652 r1 F5: an entry whose declared date has PASSED says so in place of its wait (the wait is retired,
    # as on the Owed list); a live or unread date is said beside the wait
    today = _today(now)
    for x in entries:
        said = [until_state(u, today) for u in x.get("until") or []]
        passed = [w for st, w in said if st == "passed"]
        if passed:
            detail += (" · " + "; ".join(passed) + ("" if x.get("worktree") else ", not started")
                       + f" (ledger entry {x['id']} · declared · {NOT_VERIFIED})")   # r1 CX-1: the date is declared
        elif x.get("waits") or said:
            detail += (" · " + ", ".join(([f"waits on {x['waits']}"] if x.get("waits") else []) + [w for _, w in said])
                       + f" (ledger entry {x['id']} · declared · {NOT_VERIFIED})")
    # The LATEST merge is when the thread landed; one unread minute makes the whole time unread (never a guess).
    merged_at = max(whens) if whens and all(whens) else None
    # running-vs-owed r1 Codex H1/M1: the open PRs this thread's work IS — a named one or the one its row resolved to,
    # read whatever the leaf's worst state is (an unread row must not hide an open PR) and the identity items merge by
    open_prs = sorted({n for n in prs if n in src["open"]} | ({open_pr} if open_pr is not None else set()) | set(resolved))
    out = dict(t, state=state, detail=detail, merged_at=merged_at, parked=bool(parked), inflight=bool(flying),
               open_pr=open_pr, open_prs=open_prs)
    if t.get("waits") and expired:   # backlog #612: every reader of `waits` (the agenda's OWED list) sees the flag
        out["waits"] = f"⚠ wait expired {expired}: {t['waits']}"
    if entries:
        out["entries"] = entries
    if by_cell and state == "merged":   # backlog #689 r1 M1: set only when true, so other trees fingerprint as before
        out["by_cell"] = True
    if blockers:
        out["blockers"] = blockers
    if state == "closed":
        out["closed_at"] = max(closes) if closes and all(closes) else None
    if whens or closes:
        # ⛔ review r2 X1: EVERY ref's merge or close minute (None = unread), so recency is judged across all refs —
        # never only by the time the aggregate state happens to carry.
        out["ended_at"] = whens + closes
    return out


def _wt_key(wt: dict) -> str:
    """backlog #815 r1 (R1-CX-M1, R1-CL-L1): the identity a worktree is joined by — the realpath its measurement
    recorded (`real`), else its path, normalised. Never the spelling alone: a symlink or a relative path names the
    same directory."""
    return wt.get("real") or os.path.normpath(wt["path"])


def _checkout_facts(src: dict, now: str) -> dict:
    """backlog #815: what the snapshot says about the checkouts `collect` listed. `checkouts_unread` — the list could
    not be read (CANNOT RUN). `checkouts_active` — each checkout whose reading is building, ahead or NOT READ at the
    snapshot's time, with that reading: one quiet then can never be building later, and a gone one is no place work
    happens. ⛔ r1 R1-CL-B1: a DECLARED one is kept too, with the ids of the entries declaring it (`declared`) — whether
    it joins an item is decided where the items are known (`agenda_digest`), never here: an entry that names only a
    merged thread, or waits on the owner, reaches no item. Each key only when it has something, so a tree with
    neither fingerprints as before; a source that never tried (a test's hand-built one) holds neither."""
    out: dict = {}
    if src.get("checkouts_error"):
        out["checkouts_unread"] = _SS.clean(src["checkouts_error"], 200)
    if src.get("checkouts") is None:
        return out
    wts = src.get("worktrees") or {}
    decl: dict = {}
    for e in src["ledger"]:
        if isinstance(e, dict) and isinstance(e.get("worktree"), str) and e["worktree"]:
            key = _wt_key({"path": e["worktree"]} | (wts.get(e["worktree"]) or {}))
            # backlog #996 r1 CX-M1: each declaring entry as a ledger ITEM (id, since, dw) — the stray-checkout row
            # prints its sentence through `done_note`, like every other site a ledger id shows
            decl.setdefault(key, []).append({"id": _SS.clean(e.get("id", ""), 60)} | _ledger_since(e) | _ledger_dw(e, src))
    active = []
    for c in src["checkouts"]:
        got = wts.get(c["path"]) or {"unread": "not measured in this snapshot"}
        if got.get("gone") or worktree_build(got, now)["state"] == "quiet":
            continue
        items = decl.get(_wt_key({"path": c["path"]} | got))
        active.append({"path": c["path"], "branch": c.get("branch")} | got
                      | ({"declared": [x["id"] for x in items], "declared_items": items} if items else {}))
    if active:
        out["checkouts_active"] = active
    return out


def _open_ci(src: dict) -> dict:
    """backlog #816: each open PR's checks as one phrase (session-state's `check_summary`) — the detail its Running
    line carries. Keyed by the number as TEXT, which is what a logged snapshot reads back."""
    ci = {str(n): _SS.check_summary(p.get("statusCheckRollup")) for n, p in sorted((src.get("open") or {}).items())
          if isinstance(p, dict)}
    return {"open_ci": ci} if ci else {}


def derive(goals: list[dict], src: dict, now: str) -> dict:
    """PURE. Goals + sources -> one snapshot. `cannot` lists every source that could not be read."""
    src = dict(src, ledger=resolve_ledger(src["ledger"], src.get("nodes")))   # a goal written before a rename (Task 14)
    goals, thread_problems = ledger_threads(goals, src["ledger"])
    out_goals = [dict(g, threads=[derive_thread(t, src, now) for t in g["threads"]]) for g in goals]
    # ⛔ review r1 X1: an open PR is represented only by a STRUCTURED association — a thread's refs, or the open PR
    # its backlog row resolved to — never by a mention in detail text (a ledger entry quoting `PR #99` hid PR #99).
    named_prs = {n for g in out_goals for t in g["threads"] for k, n in t["refs"] if k == "PR"}
    # …every open PR a thread's work IS: named, or resolved from its rows by title (running-vs-owed r3 Codex M1:
    # every one, not only the first — `open_prs` holds `open_pr` too, so one line, not two that mask each other)
    named_prs |= {n for g in out_goals for t in g["threads"] for n in t.get("open_prs") or []}
    undeclared = [{"pr": n, "title": _SS.clean(p.get("title") or "", 160),
                   "draft": bool(p.get("isDraft"))}
                  for n, p in sorted(src["open"].items()) if n not in named_prs]
    pairs = {r for g in out_goals for t in g["threads"] for r in _thread_refs(t)}
    unnamed = [e for e in src["ledger"] if not (_ledger_refs(e) & pairs) and not _SS.waits_on_owner(e)]
    # backlog #514 (d): an entry no ref places is placed by its OWN `goal` field when that names a DECLARED goal
    # (measured 11-14: 4 of 12 entries naming a goal showed under no goal). A ref match always wins — it is the
    # structured association; the field is read only when none exists. An undeclared goal is never guessed: the entry
    # stays under no goal, flagged on its own line. The key is set only on a goal that HAS a placed entry, so a tree
    # with none fingerprints as before and logs no snapshot that differs only by an empty list.
    slugs = {g["slug"] for g in out_goals}
    # backlog #514 r1 (Claude F4): a goal-only entry whose refs hang it under OTHER goals than the one it declares —
    # the ref match wins, but the disagreement is a ledger problem, never silent
    ref_problems = []
    for e in sorted(src["ledger"], key=lambda e: str(e.get("id", ""))):
        if e.get("thread") or not (isinstance(e.get("goal"), str) and e["goal"] in slugs):
            continue
        under = sorted({g["slug"] for g in out_goals for t in g["threads"] if _ledger_refs(e) & _thread_refs(t)})
        if under and e["goal"] not in under:
            ref_problems.append(f"entry {_SS.clean(e.get('id', ''), 60)}: declares goal {e['goal']!r} but its refs "
                                f"place it under {', '.join(under)} — the ref match wins; fix the goal or the refs")
    placed: dict = {}
    for e in unnamed:
        if isinstance(e.get("goal"), str) and e["goal"] in slugs:
            placed.setdefault(e["goal"], []).append({"id": _entry_ref(e),
                                                     "what": _SS.clean(e.get("what", ""), 160),
                                                     "parked": is_parked(e)} | _ledger_waits(e)
                                                    | _ledger_owed(e, src) | _ledger_worktree(e, src)
                                                    | _ledger_dw(e, src))
    out_goals = [dict(g, placed=placed[g["slug"]]) if g["slug"] in placed else g for g in out_goals]
    unnamed = [e for e in unnamed if not (isinstance(e.get("goal"), str) and e["goal"] in slugs)]
    # r1 Claude F6: the undeclared goal is kept RAW (cut, never cleaned): `clean` trims, so `' g'` read as the declared
    # `g`. It is shown only through repr, which escapes what `clean` would have removed.
    loose = [{"id": _entry_ref(e), "what": _SS.clean(e.get("what", ""), 160)}
             | ({"goal_undeclared": str(e["goal"])[:60]} if e.get("goal") else {}) | _ledger_waits(e)
             | _ledger_owed(e, src) | _ledger_worktree(e, src) | _ledger_dw(e, src)
             for e in unnamed if not is_parked(e)]
    # backlog #497: a parked entry naming no thread of any goal is its own group — shown, never dropped. So is one
    # whose every named thread has LANDED: its leaves are folded as older, and work that landed is not what is
    # parked (backlog #489). Matching is by (kind, number) since PR #558 r1 E, so `PR #376` no longer reaches a
    # `backlog #376` thread; a landed thread the entry really names still routes it here.
    parked_loose = [{"id": _entry_ref(e), "what": _SS.clean(e.get("what", ""), 160)}
                    | ({"goal_undeclared": str(e["goal"])[:60]} if e.get("goal") else {})
                    | _ledger_since(e) | _ledger_dw(e, src)
                    for e in unnamed if is_parked(e)]
    for e in src["ledger"]:
        hits = [t for g in out_goals for t in g["threads"] if _ledger_refs(e) & _thread_refs(t)]
        if hits and is_parked(e) and all(t["state"] in LANDED for t in hits):
            parked_loose.append({"id": _entry_ref(e), "what": _SS.clean(e.get("what", ""), 160),
                                 "landed": [t["key"] for t in hits]} | _ledger_since(e) | _ledger_dw(e, src))
    return {"at": now, "head": src.get("head"), "repo": src.get("repo"), "goals": out_goals,
            "undeclared": undeclared, **_checkout_facts(src, now), **_open_ci(src), "inflight_loose": loose, "parked_loose": parked_loose,
            "needs": mark_needs(list(src.get("needs") or []), src["ledger"], src),
            "needs_not_read": [f"{k}: {src['errors'][k]}" for k in NEEDS_SOURCES if src["errors"].get(k)],
            "ledger_problems": list(src.get("ledger_problems") or []) + thread_problems + ref_problems
            + _dw_problems(src["ledger"], src),
            "plans": list(src.get("plans") or []), "plan_notes": list(src.get("plan_notes") or []),
            "cannot": [f"{k}: {v}" for k, v in sorted(src["errors"].items()) if v]} | _priority_fact(src) \
        | _done_open_fact(out_goals, src.get("nodes")) | _mark_fact(src)


def _mark_fact(src: dict) -> dict:
    """backlog #900: why the answered-ask mark was NOT READ. The key is set only when it was not, so a tree whose marks
    were read fingerprints as before."""
    why = src["errors"].get(ANSWERED_KEY)
    return {"needs_mark_not_read": why} if why else {}


def _priority_fact(src: dict) -> dict:
    """The owner's PRIORITY line (spec §3.4), read by `check-features.priority_order`, as a snapshot fact — so
    `--print` and the page render it from the SAME data. The key is set only when the line exists: a threads file
    without one fingerprints as before and logs no snapshot."""
    pr = src.get("priority")
    if not pr:
        return {}
    date, words, order = pr
    return {"priority": {"date": date, "words": words, "order": list(order)}}


def _done_open_fact(goals: list[dict], nodes) -> dict:
    """Spec §6 Q9: a node the owner marked `done:` that still has a thread not LANDED is SHOWN, and flagged on the
    agenda — never refused, never hidden. The key is set only when one exists."""
    done = {n.slug: n.done[0] for n in nodes or () if n.done}
    hits = [{"slug": g["slug"], "done": done[g["slug"]]} for g in goals
            if g["slug"] in done and any(t["state"] not in LANDED for t in g["threads"])]
    return {"done_open": hits} if hits else {}


def fingerprint(snap: dict) -> str:
    """What a snapshot SAYS, without when it was read or the master head it was read at."""
    return json.dumps({k: v for k, v in snap.items() if k not in ("at", "head")}, sort_keys=True)


# backlog #689 r1 X2/m6: the state WORD a change line gives a leaf ✅ by its Status cell alone (`by_cell`) — not
# `merged`, so the timeline's story tells it as moved, never as landed (no merge is behind it). Its glyph stays ✅.
TICKED = "ticked"


def _said_state(t: dict) -> str:
    return TICKED if t.get("by_cell") else t["state"]


NO_READER_CHANGE = "no change a reader would see (the stored tree differs only in wording)"


def changes(prev: dict | None, cur: dict) -> list[str]:
    """PURE. One line per difference a reader would care about, oldest-to-newest direction."""
    if prev is None:
        return ["first snapshot"]
    out: list[str] = []

    def index(s):
        return {(g["slug"], t["key"]): t for g in s["goals"] for t in g["threads"]}
    a, b = index(prev), index(cur)
    pg, cg = {g["slug"] for g in prev["goals"]}, {g["slug"] for g in cur["goals"]}
    out += [f"goal added: {s}" for s in sorted(cg - pg)]
    out += [f"goal removed: {s}" for s in sorted(pg - cg)]
    # backlog #505: a LEDGER thread replaced by the tracked one sharing a ref is ONE event — master now declares it —
    # never a false `added` plus a false `removed` (r1 Codex M2: the key or goal may differ across the handoff)
    handed: dict = {}
    # Paired on the ledger thread's PR when it names one, else its backlog row — a sibling sharing only a backlog
    # row is other work, and pairing it would hide a real removal (r2 Codex M2)
    for r in (k for k in a if k not in b and a[k].get("ledger")):
        rr = {tuple(x) for x in a[r]["refs"]}
        rr = {x for x in rr if x[0] == "PR"} or rr
        for k in (k for k in b if k not in a and not b[k].get("ledger") and k not in handed.values()):
            if {tuple(x) for x in b[k]["refs"]} & rr:
                handed[r] = k
                out.append(f"declared on master: [{b[k]['relation']}] {k[1].split(' · ', 1)[1]} (was in the ledger "
                           f"as [{a[r]['relation']}] {r[1].split(' · ', 1)[1]} under {r[0]}): "
                           f"{GLYPH[b[k]['state']]} {b[k]['detail']}")
                break
    for k in b:
        if k in handed.values():
            continue
        if k not in a:
            out.append(f"added [{b[k]['relation']}] {k[1].split(' · ', 1)[1]}: "
                       f"{GLYPH[b[k]['state']]} " + (f"{TICKED} — " if b[k].get("by_cell") else "")
                       + b[k]["detail"])
        elif (_said_state(a[k]), a[k]["detail"], a[k].get("copies")) != (_said_state(b[k]), b[k]["detail"],
                                                                        b[k].get("copies")):
            # r2 Codex M2: `copies` — a thread merged from two logged copies (`_merge_threads`) changes when EITHER does
            out.append(f"[{b[k]['relation']}] {k[1].split(' · ', 1)[1]}: {_said_state(a[k])} → "
                       f"{GLYPH[b[k]['state']]} {_said_state(b[k])} — {b[k]['detail']}")
    out += [f"removed [{a[k]['relation']}] {k[1].split(' · ', 1)[1]}" for k in a if k not in b and k not in handed]
    pu, cu = {u["pr"] for u in prev["undeclared"]}, {u["pr"] for u in cur["undeclared"]}
    out += [f"undeclared PR #{n} appeared" for n in sorted(cu - pu)]
    out += [f"undeclared PR #{n} is gone" for n in sorted(pu - cu)]
    # needs-lows r1 CL1-L1: an unreadable side is NOT READ, so nothing can be said to be new or cleared against it
    known = needs_items(prev) is not None and needs_items(cur) is not None
    pn = {(n["source"], n["ref"]) for n in needs_items(prev) or []} if known else set()
    cn = {(n["source"], n["ref"]) for n in needs_items(cur) or []} if known else set()
    out += [f"needs you, new: {r} ({s})" for s, r in sorted(cn - pn)]
    out += [f"needs you, cleared: {r} ({s})" for s, r in sorted(pn - cn)]
    pp = {_plan_id(p): p for p in prev.get("plans") or []}
    cp = {_plan_id(p): p for p in cur.get("plans") or []}
    # backlog #1000 r3 CL-2: a plan's ticked count is hand-written ("plan ticked count") — the tree's words, marked
    out += [f"plan not ticked closed, new: {cp[k]['plan']} ({cp[k]['ticked']}/{cp[k]['total']} ticked by hand · "
            f"{NOT_VERIFIED})"
            for k in sorted(set(cp) - set(pp))]
    out += [f"plan no longer owing: {pp[k]['plan']}" for k in sorted(set(pp) - set(cp))]
    out += [f"plan progress: {cp[k]['plan']} {pp[k]['ticked']}/{pp[k]['total']} → {cp[k]['ticked']}/{cp[k]['total']}"
            f" (ticked by hand · {NOT_VERIFIED})"
            for k in sorted(set(pp) & set(cp)) if pp[k]["ticked"] != cp[k]["ticked"]]
    pq, cq = set(prev.get("ledger_problems") or []), set(cur.get("ledger_problems") or [])
    out += [f"ledger problem, new: {q}" for q in sorted(cq - pq)]
    out += [f"ledger problem, cleared: {q}" for q in sorted(pq - cq)]
    pl, cl = {u["id"] for u in prev["inflight_loose"]}, {u["id"] for u in cur["inflight_loose"]}
    # backlog #514 (d): an entry placed by its goal field is still in flight — moving there is one line, not a removal
    def placed(s):
        return {u["id"]: (g["slug"], bool(u.get("parked"))) for g in s["goals"] for u in g.get("placed") or []}
    pp_, cp_ = placed(prev), placed(cur)
    out += [f"in flight, under no goal: {i}" for i in sorted(cl - pl)]
    out += [f"{'parked' if cp_[i][1] else 'in flight'}, placed under goal {cp_[i][0]} by its goal field: {i}"
            for i in sorted(cp_) if i not in pp_ or pp_[i][0] != cp_[i][0]]
    # r1 Claude F5 (b): parking or unparking a placed entry redraws its line (⏳ ↔ ⬜) — a change a reader sees
    out += [f"{'parked' if cp_[i][1] else 'unparked, in flight'} under goal {cp_[i][0]}: {i}"
            for i in sorted(cp_) if i in pp_ and pp_[i][0] == cp_[i][0] and pp_[i][1] != cp_[i][1]]
    # r1 Claude F5 (a) / Codex MINOR: an entry that LEAVES no-goal or its placement because a thread now names its
    # refs is still there, on that thread. ⛔ r2 Codex MINOR 1: matched by the entry's ID in the thread's `entries`,
    # never by its `what` inside detail text (`audit` is inside `audit PR #9`); r2 MINOR 2: with its parked bit
    def on_thread(i):
        return next(((f"[{t['relation']}] {t['key'].split(' · ', 1)[-1]}", x["parked"])
                     for g in cur["goals"] for t in g["threads"] for x in t.get("entries") or [] if x["id"] == i), None)
    for i in sorted((pl | set(pp_)) - cl - set(cp_)):
        hung = on_thread(i)
        out.append(f"{'parked' if hung[1] else 'in flight'}, now on thread {hung[0]}: {i}" if hung
                   else f"no longer in flight: {i}")
    (pk, pa), (ck, ca) = snap_agenda(prev), snap_agenda(cur)
    # ⛔ identity is the agenda's (id, at), and steps are compared ONLY between two VALID agendas with the same one:
    # two agendas recorded in one minute are different plans, and an agenda missing its identity is no basis for a
    # move (slice 2, r1 Codex M2, r2 Codex M2)
    if ck == "ok" and (pk != "ok" or (ca["id"], ca["at"]) != (pa["id"], pa["at"])):
        out.append(f"agenda recorded: set {ca['at']}, {len(ca.get('steps') or [])} step(s)")
    elif ck == "ok" and pk == "ok":
        was = {st["n"]: st["state"] for st in pa["steps"]}
        # backlog #1000 r3 CL-2: a hand tick is marked through free_step_hand, the ONE reader of the stored stamp
        out += [f"agenda step {st['n']}: {was[st['n']]} → {step_glyph(st['state'])} {st['state']} — {st['text']}"
                + (f" · ticked by hand · {NOT_VERIFIED}" if (free_step_hand(st) or {}).get("ticked") else "")
                for st in ca["steps"] if st["n"] in was and was[st["n"]] != st["state"]]
    return out or [NO_READER_CHANGE]


# ── NEEDS YOU: a decision only the owner can make, open now (owner decision D1, 2026-10-28) ────
# An item is {kind, source, ref, href, text, multi, flag, also, identity}. `kind` is "decision" or
# "action" (round 1 X4: running a falsifier is something only the owner can DO, not a question to answer).
#
# ⛔ ROUND 2 REDESIGN — STRUCTURE, NOT FREE TEXT. Rounds 1 and 2 each found the previous fold reading
# meaning out of prose: a row number in a sentence taken as decision identity (merging a different question,
# or an action into a decision), "14 answers open" found inside "backlog #14 answers open", `pr #11` taken for
# a backlog row. Every one of those is now an EXPLICIT TOKEN, and prose is only ever displayed:
#   * IDENTITY — `decision: backlog #N` or `action: backlog #N` in an ask file or a ledger entry. Without
#     it an item never merges, whatever row its text mentions (Y1). A backlog row's own identity is (N, its kind).
#   * COUNT    — `(answers-open: N)`. Without it, "several" only where the source says "several answers"; else
#     nothing (Y3). Never a number found in a sentence.
#   * DEPENDS  — the answered flag reads only `backlog #N` (the word, any case, one or more spaces) (Y4).
ACTION_SUFFIX = "-ACTION"          # `NEEDS-OWNER-ACTION —` in a backlog status
LEDGER_ACTION = "ACTION:"          # `WAITS-ON-OWNER: ACTION: …` in a ledger entry
IDENTITY = re.compile(r"\b(decision|action): backlog #(\d+)\b")
COUNT = re.compile(r"\(answers-open: (\d+)\)")
SEVERAL = re.compile(r"\bseveral answers\b", re.I)
BACKLOG_REF = re.compile(r"\bbacklog +#(\d+)\b", re.I)


def needs_owner(row: dict) -> bool:
    """PURE. Does this backlog row wait on the OWNER? backlog #471: a row with a status word waits exactly when the
    word is `needs-you` (a marker in its prose is only text); a PENDING row (one the record still holds, read by
    today's rule) waits by `legacy_needs_owner`. Task 7 retires the second half with the pending set."""
    if row.get("pending"):
        return legacy_needs_owner(row)
    return row.get("state") == _BS.NEEDS_YOU


def legacy_needs_owner(row: dict) -> bool:
    """PURE. Today's rule, for a pending row: does it still wait on the OWNER? Open, carries `NEEDS-OWNER` (or
    `NEEDS-OWNER-ACTION`), and the text after its LAST marker does not begin `answered`. ⚠ BOUND: a row
    whose decision was recorded in some other wording, with the marker left in place, still reads as
    waiting — the marker is the claim. backlog #496 FLAGS the measured shape of that (`settled_in_prose`);
    it does not hide it."""
    s = row.get("status") or ""
    i = s.rfind(NEEDS_OWNER)
    return (not row.get("closed") and i >= 0
            and not re.match(r"\W*answered\b", s[i + len(NEEDS_OWNER):], re.I))


# backlog #496: a decision recorded in PROSE leaves the marker asking. Measured 2026-11-03: of the six rows
# NEEDS YOU listed, backlog #306 said `DECIDED … by the owner` after its marker; it was not `answered`, so it was
# still asked. The flag is on a row that stays listed (C2) — never a hide, because prose can be wrong both ways.
#   * `DECIDED` (upper case, this repo's recording word) or `answered by the owner` in the text
#     AFTER the last marker, unless `not`/`never` (optionally `yet`) stands right before it (r1 Codex R4:
#     "not DECIDED", "not yet answered by the owner"). ⚠ Case-sensitive on purpose: backlog #384's own tail says
#     "is decided after backlog #392 is built" — a future call, and the case-insensitive form false-fired on it.
#   * ⚠ BOUND: a status head REWRITTEN without a decision word (backlog #384's shape, 2026-11-02) is NOT seen. A
#     "clause 2" read git history to see it, and three review rounds found three git topologies it got wrong, so
#     the Phase 6 review (docs/reviews/architecture-review-2026-11-06-needs-owner-settled.md) removed it; that
#     class moves to a PR-time diff check, filed as its own backlog row. Nothing here reads git history.
SETTLED_WORDS = re.compile(r"\bDECIDED\b|\banswered by the owner\b")
NEGATED = _CHECK_GOAL_STATUS.NEGATED   # comprehensibility-suite Task 4: moved there verbatim, one object
SETTLED_REMEDY = "if so, write `NEEDS-OWNER answered`"


def settled_in_prose(status: str):
    """PURE. Clause 1 of backlog #496: the flag text when the status records a decision AFTER its last
    marker in the repo's recording words, not negated right before them, else None."""
    # ⟳ 2026-12-09 comp-suite S3 r1 (CL-M2): through `negated`, so `**not** DECIDED` is a negation (emphasis read).
    # backlog #471: the whole prose when there is no marker (a `rfind` of -1 would read only the last character).
    i = status.rfind(NEEDS_OWNER)
    tail = status[i:] if i >= 0 else status
    m = next((m for m in SETTLED_WORDS.finditer(tail) if not _CHECK_GOAL_STATUS.negated(tail[:m.start()])), None)
    return (f"may already be settled: its status says “{m.group(0)}” after the NEEDS-OWNER marker — "
            + SETTLED_REMEDY) if m else None


def multiplicity(text: str):
    """PURE. How many answers one item stands for — ONLY from the `(answers-open: N)` annotation; "several"
    only where the source literally says "several answers"; otherwise None. A number in a sentence is never
    read as a count (round 2 Y3: "backlog #14 answers open" is not fourteen answers)."""
    m = COUNT.search(text)
    if m:
        return int(m.group(1))
    return "several" if SEVERAL.search(text) else None


def identity(text: str):
    """PURE. The EXPLICIT decision identity an ask file or ledger entry declares — (row, kind) from
    `decision: backlog #N` / `action: backlog #N` — or None. Exactly one such token, else None: an entry
    that declares two identities is ambiguous and merges into neither."""
    found = {(int(n), k) for k, n in IDENTITY.findall(text)}
    return next(iter(found)) if len(found) == 1 else None


def _item(kind, source, ref, href, text, ident=None, full=None):
    """One NEEDS YOU item. `kind` is the source's OWN marker; `full` is the WHOLE source entry, from which
    the count is read BEFORE `text` is shortened for display (round 3 Z2).

    ⛔ Z1: an identity token whose kind disagrees with the item's own marker does NOT become the item's
    identity — the item stays separate and carries the conflict, which the page shows."""
    conflict = None
    if ident and ident[1] != kind:
        conflict = (f"declares {ident[1]}: backlog #{ident[0]} but is marked "
                    + ("ACTION" if kind == "action" else "a decision"))
        ident = None
    return {"kind": kind, "source": source, "ref": ref, "href": href, "text": text,
            "multi": multiplicity(full if full is not None else text), "flag": None, "also": [],
            "identity": list(ident) if ident else None, "conflict": conflict}


def answered_waits(asks: list[dict], items: list[dict]) -> dict[int, list[str]]:
    """PURE (comprehensibility-suite Task 6, spec §6.1 Transitions). Row number to the stems of the ANSWERED asks
    (`read_answered_asks`' shape) whose `identity(question + "\\n" + asked)` names that row, over the TOP-LEVEL
    `items` carrying a `row` — the rows that still wait on the owner. Never `body`: an answer that names another row
    must not make the declared identity ambiguous (R2-CX-M2). `consolidate` never merges a ROW into an ask — an
    open ask naming a row is appended to that row's `also` and the row stays top-level — so a row an open ask
    references is marked too (comp-suite S2 r1 Claude L2; the plan's Task 6 BOUND describing the reverse is moot)."""
    rows = [it["row"] for it in items if "row" in it]
    out: dict[int, list[str]] = {}
    for a in asks:
        ident = identity(a["question"] + "\n" + a.get("asked", ""))
        for row in rows:
            if ident and ident[0] == row:
                out.setdefault(row, []).append(a["stem"])
    return out


def dangling(path: pathlib.Path) -> str | None:
    """For a path an open or a listing called MISSING: the link to nothing that hides it — itself or the nearest parent
    that is there — or None when it is truly missing (needs-lows r3 CL3-M1)."""
    near = next((p for p in (path, *path.parents) if os.path.lexists(p)), None)
    return f"{near} is a dangling link" if near and not os.path.exists(near) else None


def unlisted(directory: pathlib.Path) -> str | None:
    """Why `directory` could not be listed; None when it was, or when it is truly missing. ⛔ It ASKS for the listing:
    `is_dir`, `exists` and `glob` answer "nothing" for a directory, or a parent, this user may not read."""
    try:
        os.listdir(directory)
    except FileNotFoundError:
        return dangling(directory)
    except OSError as exc:
        return f"could not be listed ({exc.strerror})"
    return None


def needs_from_asks(directory: pathlib.Path) -> tuple[list[dict], list[str]]:
    """(items, problems). The OPEN asks in `docs/asks/`, by the gate's `read_asks` — the ONE reader of that
    directory (spec §2.3); this never lists it or parses a file itself. Each item carries its `options` (each
    option's text, ` [recommended]` kept) and its `decision_warning` (`decision_errors`' sentences, or None).

    ⛔ A MALFORMED DECISION KEEPS THE ASK: an ask with no block, or one option, is still shown, with its warning
    — it is louder, never quieter. A problem the reader names makes the source NOT READ (the caller's job)."""
    gate = _sibling("check-ask-store")
    asks, problems = gate.read_asks(directory)
    return [_ask_item(gate, a) for a in asks], problems


def _ask_item(gate, a: dict) -> dict:
    """One OPEN ask (`read_asks`' shape) as a NEEDS YOU item — the one builder, for the checkout's own asks and for a
    copy read from another branch or worktree (backlog #862)."""
    whole = f"{a['question']}\n{a['body']}"
    warn = gate.decision_errors(a["body"], "needs-you")
    it = _item("decision", "asks", a["stem"], None, _SS.clean(a["question"], 160), identity(whole), whole)
    it["options"] = [o["text"] + (f" {gate.REC}" if o["recommended"] else "")
                     for d in gate.decisions(a["body"]) for o in d["options"]]
    it["decision_warning"] = "; ".join(warn) if warn else None
    return it


# backlog #862: an ask written on a branch that has not merged is still an ask. ⟳ round 1 (coordinator, the fold): the
# reader reads CURRENT STATE, never history — each ref's TIP tree and each worktree's files that differ from its own
# HEAD — so a deleted ask is simply absent (R1-CX-6, R1-CL-4) and no ancestor can outvote its descendant (R1-CX-3).
# Where a copy lives orders the OPEN copies for the label alone: master, then a branch, this checkout, a worktree.
ASK_MASTER, ASK_BRANCH, ASK_HERE, ASK_WORKTREE = 0, 1, 2, 3
ASK_SKIP_REFS = ("refs/remotes/origin/HEAD", "refs/remotes/origin/master")
# R1-CL-1: the page's ONE fetch brings origin's branch heads, not master alone — an ask pushed from another clone
ASK_FETCH_REFSPEC = "+refs/heads/*:refs/remotes/origin/*"
# R1-CL-3, as Phase 6 restates R1-CX-5 (architecture-review-2026-12-07-asks-reader): ONE deadline over the ask
# discovery pass alone (git and the worktrees' files, and this checkout's own read), started when the pass starts — the
# page's fetch is NOT under it (the real pass: 770 refs, 50 worktrees, ~2 s, 12-07)
ASKS_BUDGET_S = 30


def _git_batch(cmd: list, cwd, data: bytes, timeout: float) -> tuple[int, bytes]:
    """(exit status, stdout as BYTES — or stderr on failure) of `cmd` fed `data` on stdin: `git cat-file --batch`,
    whose blobs reach the ask validator exactly as git holds them, never decoded (R1-CX-4). Its own process group,
    killed at `timeout`, like session-state's `_run`."""
    import subprocess
    try:
        p = subprocess.Popen(cmd, cwd=cwd, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                             start_new_session=True)
    except OSError as exc:
        return 127, str(exc).encode()
    try:
        out, err = p.communicate(data, timeout=max(timeout, 0.01))
    except subprocess.TimeoutExpired:
        _SS.kill_group(p.pid)
        with contextlib.suppress(Exception):
            p.communicate(timeout=1)
        return 124, b"timed out after %.3g s" % timeout
    return p.returncode, (out if p.returncode == 0 else err)


def _batch_objects(out: bytes, asked: int) -> list:
    """PURE. `git cat-file --batch` output as [(kind, bytes)], one per line asked, in order — kind is the object's
    type, or "missing". ValueError when it is not `asked` well-formed records."""
    got, i = [], 0
    while i < len(out):
        j = out.index(b"\n", i)
        head = out[i:j].split(b" ")
        if len(head) == 2 and head[1] in (b"missing", b"ambiguous"):
            got.append(("missing", b""))
            i = j + 1
            continue
        if len(head) != 3 or not head[2].isdigit():
            raise ValueError(f"an unreadable record {_SS.clean(out[i:j], 80)!r}")
        end = j + 1 + int(head[2])
        if out[end:end + 1] != b"\n":
            raise ValueError("a truncated record")
        got.append((head[1].decode("ascii", "replace"), out[j + 1:end]))
        i = end + 1
    if len(got) != asked:
        raise ValueError(f"{len(got)} records for {asked} asked")
    return got


def _tree_entries(data: bytes, rawlen: int) -> list:
    """PURE. A git tree object's bytes as [(mode, name, object id)]; `rawlen` is the id's width in bytes (20 for sha1,
    32 for sha256). A mode is six digits (`040000` for a directory)."""
    out, i = [], 0
    while i < len(data):
        sp = data.index(b" ", i)
        nul = data.index(b"\0", sp)
        out.append((data[i:sp].decode("ascii", "replace").zfill(6), data[sp + 1:nul].decode("utf-8", "replace"),
                    data[nul + 1:nul + 1 + rawlen].hex()))
        i = nul + 1 + rawlen
    return out


def _status_paths(text: str) -> set:
    """PURE. The paths `git status --porcelain -z --no-renames` names (uncommitted or untracked)."""
    return {rec[3:] for rec in text.split("\0") if len(rec) > 3}


# What the ask pass decides (backlog #862 Phase 6, architecture-review-2026-12-07-asks-reader, its items 1, 3, 4 and 5;
# item 2 is above the pass in `collect`) — written here because a later reader finds this first:
# 1. WHAT THE 30 s MEANS: the pass adds at most ASKS_BUDGET_S to a run. Its clock starts when the pass starts, and it
#    never caps a call another section owns — the page's fetch (the merged section's too) keeps its own 60 s. This
#    REVERSES R1-CX-5's reading, "one deadline over the fetch too". The Refresh button's 60 s is NOT guaranteed by
#    the ask pass, and was not before it (fetch 60 s, then the `gh` calls 30 s each).
# 3. A MERGED COMMIT IS NOT A SOURCE: a worktree HEAD or a branch already contained in origin/master is not read;
#    master's tip is the authority for what it holds.
# 4. AN ANSWER IN ANY COPY IS PERMANENT (see `asks_with_copies`), including one on an abandoned branch nobody will
#    ever land.
# 5. AN UNBORN WORKTREE IS NOT A PROBLEM (it has no commit, so it is no source); a worktree whose directory or HEAD
#    commit is gone IS, and is named — by its own `git status` line, never by blinding the other worktrees' HEADs.
def ask_copies(cwd: pathlib.Path, root: pathlib.Path, checkouts, checkouts_why, run, deadline=None, batch=None,
               fetch_why=None) -> tuple[dict, list[str]]:
    """backlog #862. ({name: [copy]}, problems): every READABLE copy of every ask — origin/master's TIP, each
    unmerged branch's TIP (local and origin/*; a merged one's tip is an ancestor of master's), this checkout's files,
    and each other worktree's files that differ from that worktree's own HEAD — read from git and the files alone
    (never `gh`). A copy is {"where", "order", "here", "ask"}: `ask` is the gate's OPEN ask, or None when that copy
    is ANSWERED. A copy the gate cannot read is a problem naming where it lives, never a copy.

    ⛔ A SOURCE THAT CANNOT BE READ IS A PROBLEM NAMING IT, never a silent skip: a ref git cannot parse, a ref whose
    commit is missing, a worktree whose directory is gone, origin's branches not refreshed (`fetch_why`), and anything
    not read by `deadline` (R1-CL-3: ONE instant over the whole pass, never the page's fetch; every git call is given
    what is left of it, and every filesystem call on a worktree runs in a daemon thread joined to it, as backlog #815
    did). Blobs are
    read as BYTES in ONE `git cat-file --batch` (`batch`, injectable). A dotfile in another worktree's `docs/asks/`
    (`.DS_Store`, an editor's swap file) is not an ask and is ignored (R1-CL-5); any other name stays a problem."""
    gate = _sibling("check-ask-store")
    batch = batch or _git_batch
    deadline = time.monotonic() + ASKS_BUDGET_S if deadline is None else deadline
    copies: dict[str, list[dict]] = {}
    problems: list[str] = []

    def left() -> float:
        return deadline - time.monotonic()

    def late(what: str) -> str:
        return (f"{what} NOT READ (not read within {ASKS_BUDGET_S:g} s, the ask discovery pass's time budget, "
                f"backlog #862)")

    def judge(name: str, got: tuple, where: str, order: tuple, here: bool = False, report: bool = True) -> None:
        if name == gate.ASK_KEEP:
            return
        asks, probs = gate._judge_asks([name], lambda _n: got)
        if probs:
            if report:
                problems.extend(f"{p} ({where})" for p in probs)
            return
        copies.setdefault(name, []).append({"where": where, "order": order, "here": here,
                                            "ask": asks[0] if asks else None})

    if fetch_why:
        problems.append(f"the asks on origin's branches NOT READ (origin branches not refreshed: {fetch_why})")

    # ── the worktrees: every filesystem call in ONE daemon thread, joined to the deadline (backlog #815 R2-CX-B1)
    plan = [(str(root), True, False)]
    if checkouts is None:
        problems.append(f"the worktrees' asks NOT READ ({checkouts_why or 'git named no checkouts'})")
    else:
        # R2-1: a review worktree is read like any other — its uncommitted files can be unique
        plan += [(c["path"], False, bool(c.get("main")))
                 for c in [{"path": str(cwd), "main": True}] + list(checkouts)]
    done: dict = {}
    lock, stop = threading.Lock(), threading.Event()

    def read_checkout(p: str, here: bool, main: bool) -> dict:
        where = "in this checkout" if here else "in the main checkout" if main else f"in worktree {os.path.basename(p)}"
        if not os.path.isdir(p):
            return {"problems": [f"worktree {p} NOT READ (its directory is gone)"]}
        rc, out = run(["git", "--no-optional-locks", "status", "--porcelain", "-z", "--untracked-files=all",
                       "--no-renames", "--", f"{ASKS_REL}/"], pathlib.Path(p), max(left(), 0.01))
        if rc != 0:
            return {"problems": [f"{where}: {ASKS_REL}/ NOT READ (git status exited {rc}: {_SS.clean(out, 160)})"]}
        changed = {q[len(ASKS_REL) + 1:] for q in _status_paths(out) if q.startswith(ASKS_REL + "/")}
        d = pathlib.Path(p) / ASKS_REL
        if here:
            try:
                names = sorted(os.listdir(d))
            except OSError:
                names = []                 # this checkout's own read (`needs_from_asks`) already names it
        else:
            names = sorted(n for n in changed if not os.path.basename(n).startswith("."))
        files = []
        for name in names:
            got = gate._read_ask_bytes(d / name)
            if got[2] == "missing on disk":
                continue                   # deleted in this worktree: a deleted ask is absent
            files.append((name, got, name in changed))
        # needs-lows r3 CL3-M1: `git status` exits 0 over a directory it may not list, and names no untracked ask in it
        why = None if here else unlisted(d)
        return {"where": where, "files": files,
                "problems": [f"{where}: {ASKS_REL}/ NOT READ ({_SS.clean(why, 160)})"] if why else []}

    def walk() -> None:
        me = os.path.realpath(root)
        seen: set = set()
        for i, (p, here, main) in enumerate(plan):
            if stop.is_set():
                return
            try:
                real = os.path.realpath(p)
                if not here and (real == me or real in seen):
                    got = {"skip": True}
                else:
                    seen.add(real)
                    got = read_checkout(p, here, main)
            except Exception as exc:   # noqa: BLE001 - NOT READ, named (this thread cannot raise to us)
                got = {"problems": [f"worktree {p} NOT READ ({_SS.clean(f'{type(exc).__name__}: {exc}', 160)})"]}
            with lock:
                done[i] = got
    worker = threading.Thread(target=walk, name="ask-worktrees", daemon=True)
    worker.start()

    # ── the refs: their TIP trees, then every blob in ONE batch
    sources: list[tuple[str, str, tuple]] = []      # (commit, where, order)
    rc, out = run(["git", "refs", "verify"], cwd, max(left(), 0.01))
    if rc != 0:
        problems.append(f"a ref git cannot parse is NOT READ (git refs verify exited {rc}: {_SS.clean(out, 200)})")
    master = None
    if left() <= 0:
        problems.append(late("the branches' asks"))
    else:
        rc, out = run(["git", "rev-parse", "--verify", "--quiet", "origin/master^{commit}"], cwd, max(left(), 0.01))
        if rc != 0 or not out.strip():
            problems.append(f"origin/master's asks NOT READ (git rev-parse exited {rc}: {_SS.clean(out, 160)})")
        else:
            master = out.strip()
            sources.append((master, "on master", (ASK_MASTER, "")))
        rc, out = run(["git", "for-each-ref", "--format=%(objectname) %(refname)", "refs/heads", "refs/remotes/origin"],
                      cwd, max(left(), 0.01))
        refs: dict[str, list[str]] = {}
        if rc != 0:
            problems.append(f"the branches' asks NOT READ (git for-each-ref exited {rc}: {_SS.clean(out, 160)})")
        else:
            for ln in out.splitlines():
                sha, _, ref = ln.strip().partition(" ")
                if sha and ref and ref not in ASK_SKIP_REFS:
                    refs.setdefault(sha, []).append(ref)
        listed = set(refs) | {master}      # R2-2: every tip listed, merged or not — a worktree HEAD at one is that ref
        if refs:
            rc, out = run(["git", "rev-list", "--no-walk", "--ignore-missing", *sorted(refs)], cwd, max(left(), 0.01))
            if rc != 0:
                problems.append(f"the branches' asks NOT READ (git rev-list exited {rc}: {_SS.clean(out, 160)})")
                refs = {}
            else:
                present = set(out.split()) & set(refs)
                for sha in sorted(set(refs) - present):
                    problems.append(f"{', '.join(refs[sha])} NOT READ (its commit {sha[:12]} is missing)")
                refs = {s: refs[s] for s in present}
        if refs and master:                # a ref merged into origin/master: its tip is an ancestor of master's
            rc, out = run(["git", "for-each-ref", "--no-merged=origin/master", "--format=%(objectname)",
                           "refs/heads", "refs/remotes/origin"], cwd, max(left(), 0.01))
            if rc != 0:
                problems.append(f"the branches' asks NOT READ (git for-each-ref exited {rc}: {_SS.clean(out, 160)})")
                refs = {}
            else:
                refs = {s: refs[s] for s in set(out.split()) & set(refs)}
        for sha, names in refs.items():
            names = sorted(names, key=lambda r: (not r.startswith("refs/heads/"), r))
            label = names[0].removeprefix("refs/heads/").removeprefix("refs/remotes/")
            sources.append((sha, f"on branch {label}", (ASK_BRANCH, label)))
        # R2-2: each worktree's HEAD commit is a tree source — a detached HEAD whose branch was deleted holds asks no
        # ref does. Deduplicated by commit id against every ref tip listed; a HEAD merged into origin/master is not
        # read, as a merged branch is not (master's tip is the authority for what it merged).
        heads: dict[str, list[str]] = {}
        rc, out = run(["git", "worktree", "list", "--porcelain", "-z"], cwd, max(left(), 0.01))
        if rc != 0:
            problems.append(f"the worktrees' HEAD commits NOT READ (git worktree list exited {rc}: "
                            f"{_SS.clean(out, 160)})")
        else:
            # Phase 6 R3-2: THIS checkout's HEAD is no source — its files are read in full above, and they, not its HEAD,
            # are its copy. It is recognised by git's own spelling of its path (the one `git worktree list` prints),
            # never by the caller's path string, which a symlink changes; unanswered, the caller's string stands.
            rc, top = run(["git", "rev-parse", "--path-format=absolute", "--show-toplevel"], root, max(left(), 0.01))
            here_path = top.strip() if rc == 0 and top.strip() else str(root)
            for r in _worktree_records(out):
                if not r["bare"] and r["head"] and r["head"] not in listed and r["path"] != here_path:
                    heads.setdefault(r["head"], []).append(r["path"])
        if heads and master:               # R3-1: a missing commit is left out, never blinding the others
            rc, out = run(["git", "rev-list", "--ignore-missing", *sorted(heads), "--not", master], cwd,
                          max(left(), 0.01))
            if rc != 0:
                problems.append(f"the worktrees' HEAD commits NOT READ (git rev-list exited {rc}: "
                                f"{_SS.clean(out, 160)})")
                heads = {}
            else:
                heads = {h: heads[h] for h in set(out.split()) & set(heads)}
        for sha, paths in heads.items():
            p = sorted(paths)[0]
            where = "in the main checkout" if p == str(cwd) else f"in worktree {os.path.basename(p)}"
            sources.append((sha, where, (ASK_WORKTREE, p)))
    if sources and left() <= 0:
        problems.append(late("the branches' asks"))
        sources = []
    if sources:
        rc, raw = batch(["git", "cat-file", "--batch"], cwd,
                        b"".join(f"{sha}:{ASKS_REL}\n".encode() for sha, _w, _o in sources), max(left(), 0.01))
        entries: list[tuple[str, tuple, str, str, str]] = []     # (where, order, name, mode, blob)
        try:
            if rc != 0:
                raise ValueError(f"exited {rc}: {_SS.clean(raw.decode('utf-8', 'replace'), 160)}")
            for (sha, where, order), (kind, data) in zip(sources, _batch_objects(raw, len(sources))):
                if kind == "missing":
                    continue               # a tip from before the store: it holds no ask
                if kind != "tree":
                    problems.append(f"{ASKS_REL} NOT READ (a {kind}, not a directory) ({where})")
                    continue
                entries += [(where, order, name, mode, oid)
                            for mode, name, oid in _tree_entries(data, len(sha) // 2)]
        except ValueError as exc:
            problems.append(f"the branches' asks NOT READ (git cat-file: {_SS.clean(exc, 160)})")
            entries = []
        blobs = sorted({oid for _w, _o, _n, mode, oid in entries if mode.startswith("100")})
        held: dict[str, bytes] = {}
        if blobs and left() <= 0:
            problems.append(late("the branches' asks"))
            entries = []
        elif blobs:
            rc, raw = batch(["git", "cat-file", "--batch"], cwd, b"".join(f"{b}\n".encode() for b in blobs),
                            max(left(), 0.01))
            try:
                if rc != 0:
                    raise ValueError(f"exited {rc}: {_SS.clean(raw.decode('utf-8', 'replace'), 160)}")
                held = {b: data for b, (kind, data) in zip(blobs, _batch_objects(raw, len(blobs))) if kind == "blob"}
            except ValueError as exc:
                problems.append(f"the branches' asks NOT READ (git cat-file: {_SS.clean(exc, 160)})")
                entries = []
        for where, order, name, mode, oid in entries:
            if mode == "120000":
                got = (None, 0, "is a symlink, not a regular file")
            elif not mode.startswith("100"):
                got = (None, 0, "not a regular file")
            elif oid not in held:
                got = (None, 0, f"could not be read from git (blob {oid[:12]} is missing)")
            else:
                got = (held[oid], len(held[oid]), None)
            judge(name, got, where, order)

    worker.join(max(0.0, left()))
    stop.set()
    with lock:
        done = dict(done)
    unread = [p for i, (p, _h, _m) in enumerate(plan) if i not in done]
    if unread:
        problems.append(late(f"the asks in {', '.join(unread)}"))
    for i, got in sorted(done.items()):
        p, here, _m = plan[i]
        problems += got.get("problems", [])
        for name, read, changed in got.get("files", []):
            where = f"uncommitted, {got['where']}" if changed else got["where"]
            judge(name, read, where, (ASK_HERE if here else ASK_WORKTREE, p), here=here, report=not here)
    return copies, problems


def asks_with_copies(root_items: list[dict], copies: dict) -> list[dict]:
    """backlog #862. The NEEDS YOU asks, ONCE each. ⛔ AN ANSWER IS PERMANENT (R1-CL-2, the ask store's own rule: an ask
    only grows): an ask any copy answers is answered, whatever time any copy carries; otherwise it is open, and the
    FIRST open copy in a fixed order — master, a branch, this checkout, another worktree — says `where` it lives (the
    order picks the label, never the state). This checkout's own item is used when its copy labels; another copy is
    built from the gate's own read. An ask no copy was read for keeps this checkout's own item."""
    gate = _sibling("check-ask-store")
    mine = {it["ref"]: it for it in root_items}
    out: list[dict] = []
    decided: set[str] = set()
    for name in sorted(copies):
        stem = name[:-len(".md")] if name.endswith(".md") else name
        decided.add(stem)
        if any(c["ask"] is None for c in copies[name]):
            continue
        lab = min(copies[name], key=lambda c: c["order"])
        if lab["here"] and stem in mine:
            out.append(dict(mine[stem], where=lab["where"]))
        else:
            out.append(dict(_ask_item(gate, lab["ask"]), where=lab["where"]))
    out += [it for it in root_items if it["ref"] not in decided]
    return out


# comprehensibility-suite Task 4 (R1-CX-M2): a MALFORMED Status that still names the owner's wait, in any spelling.
NEEDS_WORDS = re.compile(r"needs[\s_-]*you", re.I)


def needs_from_documents(repo: pathlib.Path) -> tuple[list[dict], list[str]]:
    """(items, problems). comprehensibility-suite Task 4: one `decision` item per living spec or plan whose Status
    parses as `needs-you` (`check-goal-status.living_documents`, the ONE Status grammar — never a second parser).
    No identity: a document declares no `(row, kind)`, so it never merges (an open ask about it stays a second item).

    The text is the document's first `# ` line (`living_documents` returns no heading, so the file is read once
    more for it — a heading read, not a second Status parse), else the file's name.

    PROBLEMS (the caller makes the source NOT READ): a specs or plans directory that is there and cannot be listed
    (`unlisted`; `living_documents` skips it in silence — the other's documents are still shown), `living_documents`
    raising (caught HERE — the whole NEEDS YOU block must not fall), a needs-you file that cannot be re-read, and a
    MALFORMED Status (state None with a `why`) whose `**Status:**` text, over the first `HEAD_LINES`, names the
    owner's wait (`NEEDS_WORDS`). A malformed Status that does not (`**Status:** Approved` — a different field under the same name) is not a problem.
    ⚠ BOUND: a malformed needs-you declaration written in OTHER words is missed, and so is one whose line does not
    match `STATUS_LINE` at all (`**Status: 🟠 needs-you` with the bold unclosed is an ABSENT status, not a problem —
    comp-suite S2 r1 Claude L4; none in the corpus 2026-12-09)."""
    cgs = _CHECK_GOAL_STATUS
    problems = [f"docs/{sub}: {_SS.clean(why, 160)}" for sub in cgs.SUBDIRS if (why := unlisted(repo / "docs" / sub))]
    try:
        docs = cgs.living_documents(repo)
    except (OSError, ValueError) as exc:          # OSError: before Python 3.14 `is_dir` raises under an unreadable parent
        return [], problems + [f"the specs and plans NOT READ ({_SS.clean(exc, 160)})"]
    items: list[dict] = []
    for d in docs:
        state, why = d.get("state"), d.get("why")
        if state != "needs-you" and not (state is None and why):
            continue
        try:
            text = (repo / d["rel"]).read_text(encoding="utf-8", errors="replace")
        except OSError as exc:
            problems.append(f"{d['rel']} could not be re-read ({type(exc).__name__}: {_SS.clean(exc, 120)})")
            continue
        if state is None:
            m = cgs.STATUS_LINE.search("\n".join(cgs.head_lines(text, cgs.HEAD_LINES)))
            if m and NEEDS_WORDS.search(m.group(1)):
                problems.append(f"{d['rel']}: its Status names the owner's wait but does not parse "
                                f"({_SS.clean(why, 160)})")
            continue
        # backlog #907: every line, by the Status's own line rule (a text has at most len + 1 lines)
        head = next((ln[2:].strip() for ln in cgs.head_lines(text, len(text) + 1) if ln.startswith("# ")), "")
        items.append(_item("decision", "documents", d["name"], f"/src/{d['rel']}",
                           _SS.clean(head, 160) if head else d["name"]))
    return items, problems


def needs_from_ledger(entries: list[dict]) -> list[dict]:
    """In-flight entries marked `WAITS-ON-OWNER:` — session-state's own predicate, not a copy. A
    following `ACTION:` makes it an action rather than a decision."""
    out = []
    for e in entries:
        if not _SS.waits_on_owner(e):
            continue
        rest = e["what"][len(_SS.OWNER_MARKER):].strip()
        ident = identity(rest)
        kind = "action" if rest.startswith(LEDGER_ACTION) else "decision"
        rest = rest[len(LEDGER_ACTION):].strip() if kind == "action" else rest
        out.append(_item(kind, "ledger", _entry_ref(e), None,
                         _SS.clean(rest, 200), ident, e["what"]))
    return out


def needs_from_backlog(text: str) -> tuple[list[dict], list[str]]:
    """(items, problems). Open rows still marked NEEDS-OWNER, parsed by gen-backlog-page's ONE row parser.
    Any line that parser refused is a PROBLEM (X1). A listed row whose tail names ANOTHER row that is
    closed or recorded as decided/answered is FLAGGED, never hidden (C2): the dependency is prose.
    backlog #496: so is a row whose OWN status records a decision after its marker (`settled_in_prose`)."""
    gb = _sibling("gen-backlog-page")
    unread: list[str] = []
    rows = gb.parse(text.split("\n"), unread)
    by_num = {r["num"]: r for r in rows}
    out = []
    for r in rows:
        if not needs_owner(r):
            continue
        # backlog #471: read from the PROSE (the whole Status cell for a pending row). A needs-you row's kind and
        # text come from its LAST marker when it has one; with none it is a decision and its text is all the prose.
        p = r["prose"]
        i = p.rfind(NEEDS_OWNER)
        kind, tail = "decision", p
        if i >= 0:
            tail = p[i + len(NEEDS_OWNER):]
            kind = "action" if tail.startswith(ACTION_SUFFIX) else "decision"
            tail = tail[len(ACTION_SUFFIX):] if kind == "action" else tail
        tail = tail.lstrip(" —-")
        it = _item(kind, "backlog", f"backlog #{r['num']}", page_markup.key_link("backlog", r["num"]),
                   _SS.clean(html.unescape(gb.plain(r["title"])), 140) + " — " + _SS.clean(tail, 160),
                   full=f"{r['title']} {tail}")
        it["row"] = r["num"]
        it["identity"] = [r["num"], kind]
        it["flag"] = settled_in_prose(r["prose"])   # backlog #496 clause 1: the row's OWN words first
        # Y4: only an explicit `backlog #N` is a row — never a bare `#N`, a `pr #N` or an `issue #N`.
        for n in sorted({int(x) for x in BACKLOG_REF.findall(tail)} - {r["num"]}) if it["flag"] is None else []:
            o = by_num.get(n)
            if o is not None and (o["closed"] or (not needs_owner(o) and re.search(
                    r"\bDECIDED\b|\banswered\b", o["status"], re.I))):
                it["flag"] = f"may already be answered by backlog #{n}"
                break
        out.append(it)
    return out, ([f"{len(unread)} line(s) of {BACKLOG_REL} the row parser could not read"]
                 if unread else [])


def consolidate(items: list[dict]) -> list[dict]:
    """PURE. Items that DECLARE the same decision become ONE item keeping every source (round 2 Y1/Y2).

    The key is an explicit identity — a backlog row AND a kind — and nothing else: an ask file or ledger
    entry merges into a listed row's item only when it carries `decision: backlog #N` / `action: backlog #N`
    matching that row's number and kind. A bare mention of `backlog #N` never merges. Every merged source
    keeps its own text, link and count in `also`; conflicting counts are kept, not resolved."""
    items = [dict(it, also=list(it.get("also") or [])) for it in items]   # never the caller's dicts
    rows = {tuple(it["identity"]): it for it in items if it.get("row") is not None}
    out = []
    for it in items:
        target = (rows.get(tuple(it["identity"]))
                  if it.get("row") is None and it.get("identity") else None)
        if target is not None:
            target["also"].append({k: it[k] for k in ("source", "ref", "href", "text", "multi")}
                                  # r1 Claude M1 (spec §2.4): an ask's options and warning ride along, never dropped
                                  | {k: it[k] for k in ("options", "decision_warning", "where") if it.get(k)})
            continue
        out.append(it)
    return out


def counts_conflict(item: dict) -> bool:
    """PURE. Do the sources of one item state DIFFERENT counts? Both are shown when they do."""
    stated = {v for v in [item.get("multi")] + [a.get("multi") for a in item.get("also") or []]
              if v is not None}   # W2: a declared 0 is a count, and can conflict
    return len(stated) > 1


# ── PLANS NOT TICKED CLOSED: the work-lines page's job, absorbed (backlog #389) ──────────────
def _json_id(key) -> list | str:
    """A plan key as it survives JSON: a `(checkout, slug)` tuple becomes a list, a bare slug stays."""
    return [str(k) for k in key] if isinstance(key, tuple) else str(key)


def _plan_id(p: dict) -> str:
    """The key a snapshot's plan records are compared on — the identity, never the display label (a
    record logged before r1 carries no `id`, and falls back to its label)."""
    return json.dumps(p.get("id", p["plan"]))


def open_plans(plans: list[dict], wl) -> list[dict]:
    """PURE over `wl` (gen-work-lines, THE plan reader). Every plan in a line that still owes something,
    each with its own progress and the line's objective — the question the work-lines page answered.

    The forest, the line state and the labels are gen-work-lines' own (`build_forest`, `line_state`,
    `label`), never a copy. ⚠ "not ticked closed" is not "abandoned": a plan file is a claim about
    progress, and the date is when the file was last touched."""
    roots, _orphans = wl.build_forest(plans)
    out = []
    for root in roots:
        if wl.line_state(root) != "open":
            continue
        stack = [(root, None)]
        while stack:
            n, parent = stack.pop()
            if not n["done"] and not n["empty"]:
                # ⟳ r1 X4: `id` is the reader's (checkout, slug) identity; `plan` is DISPLAY only, and
                # two plans can display alike (`kid` held twice beside a literal `kid @ main.md`).
                out.append({"id": _json_id(wl.plan_key(n)),
                            "plan": wl.label(n), "ticked": n["ticked"], "total": n["total"],
                            "touched": n["touched"], "line": wl.label(root),
                            "serving": root.get("serving"),
                            # a parent build_forest could not find is NAMED, never dropped silently
                            "parent": parent or (f'{n["orphan_parent"]} (no longer exists)'
                                                 if n.get("orphan_parent") else None),
                            "reconstructed": bool(n.get("source"))})
            stack.extend((c, wl.label(n)) for c in n["children"])
    return sorted(out, key=lambda r: (r["touched"], r["plan"]), reverse=True)


def fate_text(status: str) -> str:
    """PURE. The part of a Status cell a fate marker is read from: code spans removed FIRST (matching backtick
    runs, CommonMark-style), THEN cut at the first `Previously:` — everything after it is history (r2 X1, X2)."""
    return CODE_SPAN_RE.sub("", status).split(HISTORY_CUT, 1)[0]


def _reopened_after(t: str, m) -> bool:
    """PURE. True when a bold span AFTER the marker `m` (its own closing `**` skipped) leads with REOPENED."""
    start = m.end() + (2 if t.startswith("**", m.end()) else 0)
    return any(REOPEN_RE.match(b.group(1)) for b in BOLD_RE.finditer(t, start))


# ── reading the world (the only impure part) ──────────────────────────────────────────────────
def row_fates(text: str) -> tuple[dict, list[str]]:
    """PURE. ({row: (state, detail) or None}, problems) for EVERY row of the Items table (backlog #484), read
    by gen-backlog-page's ONE row parser (its `CELL_SPLIT` is check-docs'). None is a live row; a key that is
    absent is a row that does not exist. Only a fate MARKER counts (`FATE_RE`); a SUPERSEDED marker beats a
    WITHDRAWN one, and its pointer is printed only when the marker's own bold span states it — nothing the row
    does not say. Any line the parser refused is a PROBLEM — that row may be the superseded one."""
    gb = _sibling("gen-backlog-page")
    unread: list[str] = []
    fates: dict = {}
    for r in gb.parse(text.split("\n"), unread):
        if r["section"] != ITEMS_SECTION:
            continue
        t = fate_text(r["prose"])   # backlog #471: after the status word, so a marker that led the cell still leads
        marks = [m for m in FATE_RE.finditer(t) if not _reopened_after(t, m)]
        sup = next((m for m in marks if m.group(1) == "SUPERSEDED"), None)
        if sup:
            ptr = POINTER_RE.search(sup.group(2))
            to = ", ".join(f"backlog #{n}" for n in re.findall(r"#(\d+)", ptr.group(1))) if ptr else ""
            fates[r["num"]] = ("superseded", "superseded" + (f" → {to}" if to else ""))
        elif marks:
            fates[r["num"]] = ("withdrawn", "withdrawn")
        else:
            fates[r["num"]] = None
    problems = [f"{len(unread)} line(s) of {BACKLOG_REL} the row parser could not read"] if unread else []
    return fates, problems


def closed_rows(text: str) -> set:
    """PURE (backlog #650). The Items rows the backlog's ONE row parser reads as CLOSED (the Status cell's ✅) — what
    makes a backlog row a FINISHED prerequisite. Called only once `row_fates` read the same text without a problem."""
    return {r["num"] for r in _sibling("gen-backlog-page").parse(text.split("\n"), [])
            if r["section"] == ITEMS_SECTION and r["closed"]}


def items_row_numbers(text: str) -> set:
    """PURE (backlog #970). The row numbers of the Items table: every `| <n> |` line between `## Items` and the next
    `## ` heading. ⚠ A line regex, not the row parser — enough to say a row EXISTS on a branch, never its state."""
    body = text.split(f"\n## {ITEMS_SECTION}\n", 1)[-1] if f"\n## {ITEMS_SECTION}\n" in text else ""
    body = body.split("\n## ", 1)[0]
    return {int(n) for n in re.findall(r"^\| (\d+) \|", body, re.M)}


BRANCH_ROWS_BUDGET_S = 10   # backlog #970 r1 (Codex Medium, Claude L4): EVERY branch read shares this, well under
#                             the Refresh process's 60 s whole-run limit (about 64 ms a read, measured 12-15 over 20)


def _head_unread_why(root, run, oid: str, rc: int, out: str, given: float, deadline: float, clock,
                     fetch_why=None) -> str:
    """(backlog #970 r2, Codex Medium) WHY `git show <oid>:docs/backlog.md` failed, named for what it is — never
    "not fetched" by default. A timeout is told by the runner's exit 124 alone. Otherwise git itself is asked, within
    what is left of the ONE deadline: `git cat-file -e <oid>` exits 1 for an object NOT in this clone (the head is not
    fetched; `fetch_why` is said); exit 0 means the object is here, and `git cat-file -e <oid>:<path>` then tells a
    head with no backlog file from another git error. A probe that cannot answer (no time left, a timeout, any other
    exit) leaves the reason as git show's own exit and message — the cause is not guessed."""
    head = f"its head {oid[:8]}"
    if rc == 124:
        return f"reading {head} timed out after {given:g} s"
    shown = f"git show of {head} exited {rc}: {_SS.clean(out, 120)}"

    def probe(obj: str) -> "int | None":
        left = deadline - clock()
        return run(["git", "cat-file", "-e", obj], root, min(30, left))[0] if left > 0 else None

    has = probe(oid)
    if has == 1:
        return f"{head} is not fetched" + (f": origin's branches not refreshed, {fetch_why}" if fetch_why else "")
    if has == 0 and probe(f"{oid}:{BACKLOG_REL}") == 128:
        return f"{head} has no {BACKLOG_REL}"
    return shown


def branch_rows(root, run, open_prs: dict, fates, fetch_why=None, deadline=None,
                clock=time.monotonic) -> tuple[dict, "str | None"]:
    """(backlog #970) ({row: PR} for every Items row an OPEN PR's branch has and master does not, why-unread or None).
    Read from each PR's HEAD COMMIT (`headRefOid`, from the one open-PR listing), never a branch NAME (r1 Codex High,
    Claude L2): a name can be a fork's or a stale ref's. The object is already local when `collect`'s one fetch
    (ASK_FETCH_REFSPEC) brought it, so no GitHub call. The lowest PR number owns a row two branches file.
    UNREAD, and named with its reason, so a row only it files stays CANNOT RUN saying why: a fork's PR
    (`isCrossRepository`); a PR whose read failed, for the reason `_head_unread_why` tells (a timeout, a head not in
    this clone — the fetch failed, `fetch_why` is said, or ran before the push — a head with no backlog file, or git's
    own error; r2 Codex Medium); and every PR left when the ONE `deadline` (a `clock()` instant, default
    BRANCH_ROWS_BUDGET_S from now) expires (r1 Codex Medium, Claude L4). Each read is given the fractional time left."""
    if fates is None or not open_prs:
        return {}, None
    deadline = clock() + BRANCH_ROWS_BUDGET_S if deadline is None else deadline
    found, unread = {}, []
    for n in sorted(open_prs):
        p = open_prs[n] or {}
        oid, left = p.get("headRefOid"), deadline - clock()
        if p.get("isCrossRepository"):
            unread.append(f"PR #{n} (a fork's branch)")
            continue
        if not oid:
            unread.append(f"PR #{n} (no head commit listed)")
            continue
        if left <= 0:
            unread.append(f"PR #{n} (the shared {BRANCH_ROWS_BUDGET_S} s budget ran out)")
            continue
        given = min(30, left)    # r2 (Codex Medium): the FRACTIONAL time left, never an int() that rounds it down
        rc, out = run(["git", "show", f"{oid}:{BACKLOG_REL}"], root, given)
        if rc != 0:
            unread.append(f"PR #{n} ({_head_unread_why(root, run, oid, rc, out, given, deadline, clock, fetch_why)})")
            continue
        for r in sorted(items_row_numbers(out)):
            if r not in fates:
                found.setdefault(r, n)
    why = (f"the backlog of open {', '.join(unread)} was not read from its branch" if unread else None)
    return found, why


def collect(root: pathlib.Path, run=None, read_plans=None, nodes=None) -> dict:
    """Read git, gh, the ledger and the plans. NEVER RAISES: a failure is recorded in `errors` by source.

    `run(cmd, cwd, timeout) -> (rc, text)` is session-state's `_run` unless a test passes one;
    `read_plans(plan_dir) -> (plans, notes)` is gen-work-lines' `read_plans_noted` unless a test does.
    """
    run = run or _SS._run
    errors: dict[str, str] = {}
    src = {"merged_by_pr": None, "merged_rows": [], "merged_at": {}, "open": {}, "all": {}, "all_merge_sha": {},
           "all_merged_at": {}, "all_closed_at": {},
           "ledger": [], "ledger_problems": [], "needs": [], "head": None, "repo": None,
           "main": root, "errors": errors}
    # backlog #862 R1-CL-1: the ONE fetch brings origin's branch heads (master among them). It is the merged section's
    # call too, so it keeps its own 60 s: the ask pass never caps it (Phase 6, see the comment above `ask_copies`).
    rc, out = run(["git", "fetch", "--quiet", "origin", ASK_FETCH_REFSPEC], root, 60)
    fetch_why = None if rc == 0 else f"git fetch origin exited {rc}: {_SS.clean(out, 160)}"
    if rc != 0:
        errors["merged"] = fetch_why
    else:
        # backlog #497: the committer date, in the owner's LOCAL zone — a squash merge's committer date is its merge.
        rc, out = run(["git", "log", "origin/master", f"-n{MERGED_DEPTH}", f"--date=format-local:{MINUTE_FMT}",
                       "--format=%h%x09%cd%x09%s"], root, 30)
        if rc != 0 or not out.strip():
            errors["merged"] = f"git log origin/master exited {rc} with {len(out.strip())} chars"
        else:
            by_pr, rows, when = {}, [], {}
            for ln in out.splitlines():
                sha, _, rest = ln.partition("\t")
                date, _, subj = rest.partition("\t")
                when[sha] = date
                m = SUBJECT_PR_RE.search(subj)
                if m:
                    by_pr.setdefault(int(m.group(1)), sha)
                    rows.append((sha, int(m.group(1)), subj))
            src["merged_by_pr"], src["merged_rows"], src["merged_at"] = by_pr, rows, when
            src["head"] = out.split("\t", 1)[0]
    rc, out = run(["gh", "pr", "list", "--state", "open", "--limit", str(OPEN_LIMIT), "--json",
                   "number,title,isDraft,mergeStateStatus,statusCheckRollup,headRefOid,isCrossRepository"],
               root, 30)
    try:
        if rc != 0:
            raise ValueError(f"exited {rc}: {_SS.clean(out, 160)}")
        src["open"] = {int(p["number"]): p for p in json.loads(out)}
        rc, out = run(["gh", "pr", "list", "--state", "all", "--limit", str(ALL_LIMIT), "--json",
                       "number,state,mergeCommit,mergedAt,closedAt"], root, 30)
        if rc != 0:
            raise ValueError(f"exited {rc}: {_SS.clean(out, 160)}")
        for p in json.loads(out):
            src["all"][int(p["number"])] = p.get("state")
            if isinstance(p.get("mergeCommit"), dict) and p["mergeCommit"].get("oid"):
                src["all_merge_sha"][int(p["number"])] = p["mergeCommit"]["oid"][:8]
            if p.get("mergedAt"):
                src["all_merged_at"][int(p["number"])] = local_minute(p["mergedAt"])
            if p.get("state") == "CLOSED" and p.get("closedAt"):
                src["all_closed_at"][int(p["number"])] = local_minute(p["closedAt"])
        rc, out = run(["gh", "repo", "view", "--json", "nameWithOwner"], root, 30)
        if rc == 0:
            src["repo"] = json.loads(out).get("nameWithOwner")
    except (ValueError, TypeError, KeyError, AttributeError) as exc:
        errors["gh"] = f"gh pr list: {_SS.clean(exc, 160)}"
        src["open"] = {}
    # The ledger is git-ignored, so it lives in the MAIN checkout; session-state names it (one rule).
    main, main_why = _SS.main_checkout(root, run)
    src["main"] = main
    why = main_why
    if why:
        errors["ledger"] = why
    else:
        data, why = _SS._read_whole(main / _SS.LEDGER_REL)
        if data == b"" and (link := dangling(main / _SS.LEDGER_REL)):   # "missing" through a dangling `.claude`
            data, why = None, f"{_SS.LEDGER_REL} NOT READ ({_SS.clean(link, 160)})"
        if data is None:
            errors["ledger"] = why
        else:
            src["ledger"], src["ledger_problems"], _raw = _SS._parse(data)
            src["worktrees"] = {}   # backlog #672: measured below, with every checkout, by the watchdog's measure
    # backlog #815: EVERY checkout git names (the main one excepted, see list_checkouts), measured by the same function
    # in the same pass as the declared ones — one reading per path. Unreadable is `checkouts_error`, never an empty list.
    # r2 R2-CX-B1: ONE deadline for every filesystem call on a checkout path — the listing's realpaths and the pass
    deadline = time.monotonic() + MEASURE_BUDGET_S
    if main_why:
        src["checkouts_error"] = f"the main checkout could not be named ({main_why})"
    else:
        src["checkouts"], why = list_checkouts(main, run, deadline=deadline)
        if why:
            src["checkouts_error"] = why
    if "worktrees" in src or src.get("checkouts"):   # the ledger was read, or git named checkouts: once each
        src["worktrees"] = measure_worktrees(list(src["ledger"]) + [{"worktree": c["path"]}
                                                                    for c in src.get("checkouts") or []],
                                             base=None if main_why else str(main),   # r1 R1-CX-M1: relative to MAIN
                                             deadline=deadline)
    if src["ledger_problems"]:
        # ⛔ X1: an unreadable ledger line may be an owner-wait, so the source is NOT READ — the
        # readable entries are still used.
        errors["ledger"] = "; ".join(src["ledger_problems"]) + " — NOT READ"
    needs: list[dict] = []
    for key, rel, fn in (("backlog", BACKLOG_REL, needs_from_backlog),):
        try:
            text = (root / rel).read_text(encoding="utf-8")
            items, problems = fn(text)
        except Exception as exc:                  # noqa: BLE001 - NOT READ, named, never "none"
            errors[key] = f"{rel} NOT READ ({type(exc).__name__}: {_SS.clean(exc, 120)})"
            continue
        needs += items
        if problems:
            errors[key] = "; ".join(problems) + " — NOT READ"
    # The ask files are a DIRECTORY source, so they are read here and not in the loop above. Same contract: an
    # exception or a problem is NOT READ, never "none". (⟳ dashboard-retire S2: the old store's row left the loop.)
    # backlog #862: the asks on unmerged branches and in other worktrees, once each; an answer in any copy is
    # permanent. Every one of them is NOT READ (and the source with it) when the main checkout is not named.
    # ⛔ THIS CHECKOUT IS READ TWICE, ON PURPOSE (Phase 6, architecture-review-2026-12-07-asks-reader, item 2): by
    # `needs_from_asks` for its items and problems (the cap, a missing directory, malformed files), and by
    # `ask_copies`' walk for its answered copies and the uncommitted flag. Its HEAD commit is NOT a third read — its
    # files, not its HEAD, are its copy. THE PASS OWNS ITS CLOCK: `asks_deadline` starts HERE, after the fetch, the
    # `gh` calls and the measuring pass, and covers only `ask_copies` and this checkout's own read (a daemon thread
    # joined to it below), so the pass adds at most ASKS_BUDGET_S to a run and caps no other section's call.
    asks_deadline = time.monotonic() + ASKS_BUDGET_S
    own_asks: dict = {}

    def read_own_asks() -> None:
        try:
            own_asks["got"] = needs_from_asks(root / ASKS_REL)
        except Exception as exc:                  # noqa: BLE001 - NOT READ, named (this thread cannot raise to us)
            own_asks["exc"] = exc
        # comprehensibility-suite Task 6: the ANSWERED asks, in the same thread under the same deadline — read on the
        # main thread it would add an unbounded call to a run (the #862 Phase 6 budget case). Used after `consolidate`.
        try:
            own_asks["answered"] = _sibling("check-ask-store").read_answered_asks(root / ASKS_REL)
        except Exception as exc:                  # noqa: BLE001 - NOT READ, named, after consolidate
            own_asks["answered_exc"] = exc
    own_reader = threading.Thread(target=read_own_asks, name="ask-own", daemon=True)
    own_reader.start()
    try:
        if main_why:
            raise ValueError(f"the main checkout could not be named ({main_why})")
        copies, more = ask_copies(main, root, src.get("checkouts"), src.get("checkouts_error"), run,
                                  deadline=asks_deadline, fetch_why=fetch_why)
    except Exception as exc:                      # noqa: BLE001 - NOT READ, named, never "none"
        copies, more = {}, [f"the asks on other branches and worktrees NOT READ "
                            f"({type(exc).__name__}: {_SS.clean(exc, 120)})"]
    own_reader.join(max(0.0, asks_deadline - time.monotonic()))
    own = dict(own_asks)
    # R3-4: ONE path after this checkout's own read, raised or not — the copies read elsewhere are shown either way.
    # Its exception is a problem line worded once: the joined line below says NOT READ for it.
    if "exc" in own:
        items, problems = [], [f"{ASKS_REL}/ in this checkout raised {type(own['exc']).__name__}: "
                               f"{_SS.clean(own['exc'], 120)}"]
    else:
        # this checkout's own read not done by the deadline is the named NOT READ; the copies still count
        items, problems = own.get("got") or ([], [f"{ASKS_REL}/ in this checkout NOT READ (not read within "
                                                  f"{ASKS_BUDGET_S:g} s, the ask discovery pass's time budget, "
                                                  f"backlog #862)"])
    try:
        items = asks_with_copies(items, copies)
    except Exception as exc:                      # noqa: BLE001 - NOT READ, named, never "none"
        more = list(more) + [f"the asks on other branches and worktrees NOT READ "
                             f"({type(exc).__name__}: {_SS.clean(exc, 120)})"]
    problems = list(problems) + list(more)
    open_problems = list(problems)
    needs += items
    if problems:
        errors["asks"] = "; ".join(problems) + " — NOT READ"
    needs += needs_from_ledger(src["ledger"])
    # comprehensibility-suite Task 4: a spec or plan whose Status says needs-you. Same contract as the backlog loop:
    # an exception or a problem is NOT READ, never "none".
    try:
        items, problems = needs_from_documents(root)
    except Exception as exc:                      # noqa: BLE001 - NOT READ, named, never "none"
        items, problems = [], [f"{type(exc).__name__}: {_SS.clean(exc, 120)}"]
    needs += items
    if problems:
        errors["documents"] = "; ".join(problems) + " — NOT READ"
    # goal node tree Task 14: a `proposed:` node is a name awaiting the owner's pick; `nodes` also lets `derive` read
    # a ledger goal written before a rename. None (a caller that read no tree) adds nothing.
    needs += needs_from_tree(nodes or [])
    src["nodes"] = nodes
    src["needs"] = consolidate(needs)
    # comprehensibility-suite Task 6: an answered ask whose backlog row still waits is SAID on that row (`answered_by`,
    # never `flag`, which `settled_in_prose` owns). Unreadable is NOT READ, never "nothing marked" — under its OWN key
    # (backlog #900): the open read finished first and its answer stands, so `errors["asks"]` is not touched. A FILE
    # PROBLEM this read returned is another matter: that file may be an open ask, so one the open read did not name
    # joins `errors["asks"]` (needs-lows r3 CL3-L1), and one it did is not said twice (backlog #903).
    try:
        if "answered_exc" in own:
            raise own["answered_exc"]
        if "answered" not in own:
            raise TimeoutError(f"not read within {ASKS_BUDGET_S:g} s, the ask discovery pass's time budget")
        answered, aproblems = own["answered"]
        waits = answered_waits(answered, src["needs"])
        for it in src["needs"]:
            if it.get("row") in waits:
                it["answered_by"] = waits[it["row"]]
        late = [p for p in aproblems if p not in open_problems]
        if late:
            errors["asks"] = "; ".join(open_problems + late) + " — NOT READ"
    except Exception as exc:                      # noqa: BLE001 - NOT READ, named, never "nothing marked"
        errors[ANSWERED_KEY] = f"{type(exc).__name__}: {_SS.clean(exc, 120)}"
    # backlog #484: which rows are SUPERSEDED or WITHDRAWN. Unread (or partly unread) leaves `fates` None,
    # and every thread naming a backlog row then says CANNOT RUN.
    src["fates"], src["fates_error"] = None, None
    src["closed_rows"] = None     # backlog #650: the rows whose Status cell closes them; None = the backlog was not read
    try:
        fates, fproblems = row_fates((root / BACKLOG_REL).read_text(encoding="utf-8"))
        if fproblems:
            src["fates_error"] = "; ".join(fproblems)
        else:
            src["fates"] = fates
            src["closed_rows"] = closed_rows((root / BACKLOG_REL).read_text(encoding="utf-8"))
    except Exception as exc:                      # noqa: BLE001 - CANNOT RUN, named, never ✅
        src["fates_error"] = f"{BACKLOG_REL} NOT READ ({type(exc).__name__}: {_SS.clean(exc, 120)})"
    # backlog #970: the rows only an OPEN PR's branch has — read from the branch heads the one fetch above brought
    src["branch_rows"], src["branch_rows_error"] = branch_rows(root, run, src["open"], src["fates"],
                                                                fetch_why=fetch_why)
    # No second `errors["backlog"]` here: the NEEDS YOU read above reads the same file through the same
    # parser and already names it NOT READ — a copy would mask that clause (X1's mutation measured it).
    # backlog #389: the plans of EVERY checkout, through the one plan reader. A main checkout with no
    # `.claude/plans/` holds no plan — a fact, said as a note; any other failure is NOT READ.
    src["plans"], src["plan_notes"] = [], []
    wl = _sibling("gen-work-lines")
    plan_dir = main / ".claude" / "plans"
    if main_why:
        errors["plans"] = f"the main checkout could not be named, so its plans were NOT READ ({main_why})"
    else:
        try:
            # ⟳ r1 X3: a main checkout with no `.claude/plans/` does NOT end the read — a linked
            # worktree's plans are still read, through any checkout's directory that exists (the reader
            # enumerates every checkout from there). The missing directory stays a note.
            notes0, read_from = [], plan_dir
            if not plan_dir.is_dir():
                notes0.append(f"no .claude/plans/ in the main checkout ({main}) — no plan is armed there")
                dirs, dnotes = wl.plan_dirs(main)
                notes0 += list(dnotes)
                read_from = next((pd for _, pd in dirs if pd.is_dir()), None)
            if read_from is None:
                src["plan_notes"] = notes0
            else:
                plans, notes = (read_plans or wl.read_plans_noted)(read_from)
                src["plans"], src["plan_notes"] = open_plans(plans, wl), notes0 + list(notes)
        except Exception as exc:                  # noqa: BLE001 - NOT READ, named, never "none"
            errors["plans"] = f"{plan_dir} NOT READ ({type(exc).__name__}: {_SS.clean(exc, 120)})"
    return src


# ── the log ───────────────────────────────────────────────────────────────────────────────────
def is_snapshot(rec) -> bool:
    """A logged line is a snapshot: a dict holding `goals` and `at`. ONE test — `read_log` applies it to every line, and
    check-stalled-work.py to the last one (backlog #647 r1, Codex: a last line of `{}` read as clear there)."""
    return isinstance(rec, dict) and "goals" in rec and "at" in rec


def read_log(path: pathlib.Path) -> list[dict]:
    """Every logged snapshot, oldest first. Missing is empty; an unreadable line is Malformed."""
    if not path.exists():
        return []
    out = []
    for i, ln in enumerate(path.read_text().split("\n"), 1):
        if not ln.strip():
            continue
        try:
            rec = json.loads(ln)
            if not is_snapshot(rec):
                raise ValueError("not a snapshot")
        except ValueError as exc:
            raise Malformed(f"{path.name} line {i} is not a snapshot ({exc})") from None
        out.append(rec)
    return out


def append_if_changed(path: pathlib.Path, snap: dict, nodes=None) -> bool:
    """Append `snap` unless it says what the newest logged snapshot says. True when appended.
    With `nodes`, BOTH are read through the tree first (`said_through`), so the first `--snapshot` after a rename
    logs nothing a reader would call new (r1 Codex 2, Claude F2). Without, the raw `fingerprint`s are compared.
    ⛔ An incomplete snapshot is REFUSED here too, not only by the caller."""
    if snap["cannot"]:
        raise ValueError("refusing to log a snapshot whose sources could not all be read")
    log = read_log(path)
    said = fingerprint if nodes is None else (lambda s: said_through(s, nodes))
    if log and said(log[-1]) == said(snap):
        return False
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a") as fh:
        fh.write(json.dumps(snap, sort_keys=True, ensure_ascii=False) + "\n")
    return True
# ── changed since T (backlog #392) ───────────────────────────────────────────────────────────
# The owner, 2026-10-28 19:12 / 19:17: *"It would be enough if I can query what has been changed since T. The T can
# be yesterday, last merge, this morning or last query."* — *"these are just examples not directives. The reader can
# specify since T in free form or select from dropdown list".* So T is FREE TEXT, read by ONE rule here
# (`parse_since`), with a dropdown of examples on the page; the four phrases are cases of it, not a closed list.
# ⛔ A text this rule cannot read is REFUSED with what it did understand — never read as some other time. The answer
# compares the newest snapshot with the newest one at or before T, through `changes()`, unchanged (`since_answer`).
# ⛔ WHERE IT RUNS: here, as a PURE rule, and the page asks it through the explainer server (`--since-query`, which
# explainer-serve's `GET /goal-tree/since` runs). The snapshots are NOT embedded in the page: the log is 62 MB
# (measured 2026-12-13, 603 snapshots) against a 26 MB page, and an embedded copy would move the rule into JS.
SINCE_ROUTE = "/goal-tree/since"
# ⛔ r2 CX-M1: the CUSTOM header the page's fetch sends, and explainer-serve requires (its GOAL_TREE_SINCE_HEADER; a case
# here reads that literal and requires the page to send it). Another site's fetch would need a CORS preflight to send
# it, which the server never grants; an <img> or a form cannot send it at all.
SINCE_HEADER = "X-Goal-Tree-Since"
SINCE_STORE = "goal-tree:last-query"      # localStorage key: the browser keeps "my last query", never the server
SINCE_PRESETS = ("yesterday", "this morning", "the last merge", "my last query", "1 hour ago", "3 days ago",
                 "last monday")
SINCE_FORMS = ("a date or time (2026-12-12 14:30, 12-12 14:30, dec 12 3pm, 14:30, 3pm)",
               "a day (today, yesterday, monday, last friday)",
               "a part of a day (this morning, this afternoon, this evening, last night, yesterday afternoon)",
               "an age (2 hours ago, 3 days ago, the past week, the last 24 hours)",
               "the last merge", "my last query")
SINCE_FORGOTTEN = ("no last query is remembered in this browser — it was cleared, or nothing has been asked "
                   "here yet")
NOT_NOTHING = "this is NOT “nothing changed”"
# ⛔ r1 CX-H2: the answer's SCHEMA, per kind — what explainer-serve checks before it passes a child's answer on, and the
# page before it shows one (filled into SINCE_JS). explainer-serve keeps a copy (two files, no import), and a case
# here reads that copy and requires it EQUAL. "str" text; "strs" a list of text; "steps" a list of {at, story} texts.
SINCE_FIELDS = {"answer": {"say": "str", "asked": "str", "t": "str", "understood": "str", "base": "str", "newest": "str",
                           "lines": "strs", "between": "steps", "note": "str", "asked_at": "str"},
                "refused": {"say": "str", "asked": "str", "error": "str", "asked_at": "str"},
                "unread": {"say": "str", "error": "str"}}
SINCE_EXIT = {"answer": 0, "refused": 0, "unread": 2}     # `--since-query`'s exit code per kind
_WEEKDAYS = ("monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday")
_WD_SHORT = {"mon": 0, "tue": 1, "tues": 1, "wed": 2, "thu": 3, "thur": 3, "thurs": 3, "fri": 4, "sat": 5, "sun": 6}
_MONTHS = ("january", "february", "march", "april", "may", "june", "july", "august", "september", "october",
           "november", "december")
_MONTH_OF = {**{m: i for i, m in enumerate(_MONTHS, 1)}, **{m[:3]: i for i, m in enumerate(_MONTHS, 1)},
             "sept": 9}
_MON_RE = "|".join(sorted(_MONTH_OF, key=len, reverse=True))
_WD_RE = "|".join(sorted(list(_WEEKDAYS) + list(_WD_SHORT), key=len, reverse=True))
_COUNT_WORDS = {"a": 1, "an": 1, "one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7,
                "eight": 8, "nine": 9, "ten": 10}
_UNIT_RE = r"(?P<u>minutes?|mins?|m|hours?|hrs?|h|days?|d|weeks?|wks?|w)"
_UNIT_SECONDS = {"m": 60, "h": 3600, "d": 86400, "w": 7 * 86400}
_N_RE = r"(?P<n>\d+|" + "|".join(_COUNT_WORDS) + ")"
_DAYPART = {"morning": 0, "afternoon": 12, "evening": 18, "night": 18}
_DAY_FORMS = (
    re.compile(r"(?P<word>today|yesterday)"),
    re.compile(r"(?:(?P<last>last) )?(?P<wd>" + _WD_RE + ")"),
    re.compile(r"(?P<y>\d{4})-(?P<mo>\d{1,2})-(?P<d>\d{1,2})"),
    re.compile(r"(?P<mo>\d{1,2})-(?P<d>\d{1,2})"),
    re.compile(r"(?P<mon>" + _MON_RE + r")\.? (?P<d>\d{1,2})(?:st|nd|rd|th)?(?:,? (?P<y>\d{4}))?"),
    re.compile(r"(?P<d>\d{1,2})(?:st|nd|rd|th)? (?P<mon>" + _MON_RE + r")\.?(?:,? (?P<y>\d{4}))?"),
)


def _since_stamp(at: _dt.datetime) -> str:
    """A time as the log writes one: to the minute, or to the second when it has seconds."""
    return at.strftime(SECOND_FMT if at.second else MINUTE_FMT)


def _time_of_day(text: str) -> "_dt.time | None":
    """PURE. `14:30`, `14:30:05`, `3pm`, `3:15 pm`, `noon`, `midnight` → a time; anything else None."""
    t = text.strip()
    if t in ("noon", "midday"):
        return _dt.time(12, 0)
    if t == "midnight":
        return _dt.time(0, 0)
    m = re.fullmatch(r"(\d{1,2})(?::(\d{2}))? ?([ap])\.?m\.?", t)
    if m:
        h, mi = int(m[1]), int(m[2] or 0)
        if not (1 <= h <= 12 and mi <= 59):
            return None
        return _dt.time(h % 12 + (12 if m[3] == "p" else 0), mi)
    m = re.fullmatch(r"(\d{1,2}):(\d{2})(?::(\d{2}))?", t)
    if m and int(m[1]) <= 23 and int(m[2]) <= 59 and int(m[3] or 0) <= 59:
        return _dt.time(int(m[1]), int(m[2]), int(m[3] or 0))
    return None


def _day_of(m: "re.Match", today: _dt.date) -> tuple:
    """PURE. (date, label) for a matched `_DAY_FORMS` entry, or (None, why) when it names no real date."""
    g = m.groupdict()
    if g.get("word"):
        return (today, "today") if g["word"] == "today" else (today - _dt.timedelta(days=1), "yesterday")
    if g.get("wd"):
        wd = _WD_SHORT.get(g["wd"], _WEEKDAYS.index(g["wd"]) if g["wd"] in _WEEKDAYS else None)
        back = (today.weekday() - wd) % 7
        if g.get("last") and back == 0:
            back = 7                               # "last sunday" on a Sunday is a week ago; "sunday" is today
        day = today - _dt.timedelta(days=back)
        return day, f"{'last ' if g.get('last') else ''}{_WEEKDAYS[wd]} ({day.isoformat()})"
    month = int(g["mo"]) if g.get("mo") else _MONTH_OF[g["mon"]]
    # ⚠ BOUND (r1 CL-L2): a date with no year is read in THIS year, so one later this year is refused as after now,
    # never read as last year's — refused, not misread
    year = int(g["y"]) if g.get("y") else today.year
    try:
        day = _dt.date(year, month, int(g["d"]))
    except ValueError:
        return None, f"“{m.group(0)}” is not a date"
    return day, day.isoformat()


def _since_merge(log: list[dict]) -> dict:
    """PURE. "The last merge", read from the snapshots' recorded master `head`: the newest head, walked back to the
    first snapshot that recorded it (a snapshot whose head was not read is passed over — it cannot say master had
    not moved yet, so the window only WIDENS); T is the snapshot before that, the last one at the previous head."""
    if not log:
        return {"refused": "the log holds no snapshot, so the last merge cannot be read from it"}
    head = log[-1].get("head")
    if not head:
        return {"refused": f"the newest snapshot ({log[-1]['at']}) did not record master's head, so the last merge "
                           "cannot be read from the log — type a time instead"}
    j = len(log) - 1
    while j > 0 and log[j - 1].get("head") in (head, None):
        j -= 1
    if j == 0:
        return {"refused": f"every logged snapshot back to {log[0]['at']} records master at {head}, so the log does "
                           "not show when the last merge happened — type a time instead"}
    first = next(k for k in range(j, len(log)) if log[k].get("head") == head)
    prev = log[j - 1]
    return {"at": _instant(prev["at"]), "index": j - 1,
            "understood": f"the last merge — master moved {prev['head']} → {head}, first recorded in the snapshot at "
                          f"{log[first]['at']}; compared from the last snapshot at {prev['head']} ({prev['at']})"}


def parse_since(text, now: _dt.datetime, log: list[dict] = (), last_query=None) -> dict:
    """PURE. The reader's T → {"at": a local time, "understood": what it was read as[, "index"]} or {"refused": why}.
    `now` is the asker's clock; `log` serves "the last merge"; `last_query` is what the BROWSER remembers (None when
    it remembers nothing). ⛔ Every form is matched WHOLE, so a phrase with words this rule does not know is refused,
    never read by its first recognised word; a time after `now` is refused too.
    ⚠ BOUND (r1 CL-L3): times are NAIVE local, like the log's stamps — across a DST change an age computed by
    subtraction can be an hour off, and a stamp in the repeated hour names two instants."""
    raw = str(text if text is not None else "")
    t = re.sub(r"\s+", " ", raw.strip().lower()).strip(" ?.!")
    t = re.sub(r"^since\b ?", "", t)
    t = re.sub(r"^(\d{4}-\d{1,2}-\d{1,2})t(?=\d)", r"\1 ", t)       # ISO 2026-12-12T14:30
    refused = (f"could not read “{raw.strip()}” as a time. Understood: " + "; ".join(SINCE_FORMS) + ".")
    if not t:
        return {"refused": "nothing was typed. Understood: " + "; ".join(SINCE_FORMS) + "."}

    def ok(at: _dt.datetime, understood: str, **kw) -> dict:
        if at > now:
            return {"refused": f"“{raw.strip()}” was read as {_since_stamp(at)}, which is after now "
                               f"({_since_stamp(now)}) — nothing can have changed since a time still to come"}
        return {"at": at, "understood": understood, **kw}
    if re.fullmatch(r"(?:the )?(?:last|latest|most recent|previous) merge", t):
        return _since_merge(list(log))
    if re.fullmatch(r"(?:my )?(?:the )?(?:last|latest|previous) (?:query|question|ask|check)"
                    r"|(?:the )?last time i (?:asked|checked|looked)", t):
        if not last_query:
            return {"refused": SINCE_FORGOTTEN}
        try:
            at = _instant(last_query)
        except (ValueError, TypeError):
            return {"refused": f"the remembered last query “{last_query}” is not a time this page wrote — "
                               "forget it and ask again"}
        return ok(at, f"your last query here, at {_since_stamp(at)}")
    m = (re.fullmatch(_N_RE + " ?" + _UNIT_RE + " ago", t)
         or re.fullmatch(r"(?:in )?(?:the )?(?P<p>last|past) (?:" + _N_RE + " ?)?" + _UNIT_RE, t))
    if m:
        n = m["n"]
        unit = m["u"][0]
        if n is None and m.groupdict().get("p") == "last" and not t.startswith(("the ", "in ")) and unit == "w":
            return {"refused": f"“{raw.strip()}” could mean the past 7 days or the calendar week before this one — "
                               "type “the past week” or a date"}
        count = 1 if n is None else (int(n) if n.isdigit() else _COUNT_WORDS[n])
        try:
            at = now - _dt.timedelta(seconds=count * _UNIT_SECONDS[unit])
        except (OverflowError, ValueError):       # r1 CL-L1: "1000000 days ago" is before any date, so REFUSED
            return {"refused": f"“{raw.strip()}” reaches back further than a date can — type a date instead"}
        return ok(at, f"{count} {dict(m='minute', h='hour', d='day', w='week')[unit]}{'s' if count != 1 else ''} "
                      f"before now = {_since_stamp(at)}")
    m = re.fullmatch(r"(?P<which>this|yesterday) (?P<part>morning|afternoon|evening|night)|(?P<tonight>tonight)"
                     r"|(?P<ln>last night)", t)
    if m:
        day = now.date() - _dt.timedelta(days=1 if (m["which"] == "yesterday" or m["ln"]) else 0)
        hour = _DAYPART[m["part"] or "night"]
        at = _dt.datetime.combine(day, _dt.time(hour, 0))
        return ok(at, f"{m.group(0)} — from {_since_stamp(at)}"
                      + (" (the start of the day, so nothing from its early hours is missed)" if hour == 0 else ""))
    tod = _time_of_day(t)
    if tod is not None:
        at = _dt.datetime.combine(now.date(), tod)
        return ok(at, f"today at {tod.strftime('%H:%M')} = {_since_stamp(at)}")
    for form in _DAY_FORMS:
        m = re.fullmatch(form.pattern + r"(?:,? (?:at )?(?P<tod>.+))?", t)
        if not m:
            continue
        day, label = _day_of(m, now.date())
        if day is None:
            return {"refused": f"{label}. Understood: " + "; ".join(SINCE_FORMS) + "."}
        if m["tod"] is None:
            at = _dt.datetime.combine(day, _dt.time(0, 0))
            return ok(at, f"{label}, from its start = {_since_stamp(at)}")
        tt = _time_of_day(m["tod"])
        if tt is None:
            return {"refused": f"understood the day “{m.group(0)[:len(m.group(0)) - len(m['tod'])].strip(' ,')}” "
                               f"({label}), but not “{m['tod']}” as a time of day (14:30, 3pm, noon)"}
        at = _dt.datetime.combine(day, tt)
        return ok(at, f"{label} at {tt.strftime('%H:%M')} = {_since_stamp(at)}")
    return {"refused": refused}


def _stamp_end(stamp) -> _dt.datetime:
    """PURE (r1 CL-H1). The END of the interval a stamp names: a MINUTE_FMT stamp was taken anywhere in its minute
    (`read_clock` floors it), so it ends a minute later; a SECOND_FMT stamp a second later. ValueError/TypeError when
    it is neither."""
    text = str(stamp)
    try:
        return _dt.datetime.strptime(text, SECOND_FMT) + _dt.timedelta(seconds=1)
    except ValueError:
        return _dt.datetime.strptime(text, MINUTE_FMT) + _dt.timedelta(minutes=1)


def pick_base(log: list[dict], at: _dt.datetime) -> "int | None":
    """PURE. The index of the newest snapshot logged at or before `at`, or None when every one is after it.
    ⛔ r1 CL-H1: a snapshot counts as at or before `at` only when its WHOLE stamp is — the stamp 15:20 against a
    query at 15:20:20 may have been taken at 15:20:40, after it — so the base only moves EARLIER and the window only
    widens. ValueError/TypeError when a snapshot's time cannot be read (the caller says the log was NOT read)."""
    for i in reversed(range(len(log))):
        if _stamp_end(log[i]["at"]) <= at:
            return i
    return None


def _since_unread(asked, why: str, **kw) -> dict:
    return {"ok": False, "kind": "unread", "asked": asked, "error": why,
            "say": f"⚠ The goal-tree log was NOT read: {why} — {NOT_NOTHING}.", **kw}


def since_answer(log: list[dict], text, now: _dt.datetime, last_query=None) -> dict:
    """PURE. What changed between T and the newest snapshot — the JSON the page shows. `kind` is "answer",
    "refused" (T not read; nothing compared) or "unread" (the log could not be used). ⛔ "Nothing changed" is said
    ONLY on an answer, i.e. when the log was read and no snapshot was logged after the one at or before T."""
    asked = str(text if text is not None else "")
    stamp = {"asked_at": now.strftime(SECOND_FMT)}
    if not log:
        return _since_unread(asked, "the log holds no snapshot, so nothing could be compared", **stamp)
    # ⛔ r1 CX-H1: EVERY stamp is read and must be in time order before any is used — a stamp passed over by the walk
    # back from the newest could belong inside the window, and an unread one could be anywhere
    try:
        stamps = [_instant(s["at"]) for s in log]
    except (ValueError, TypeError, KeyError) as exc:
        return _since_unread(asked, f"a logged snapshot's time could not be read ({type(exc).__name__}: {exc})",
                             **stamp)
    late = next((k for k in range(1, len(stamps)) if stamps[k] < stamps[k - 1]), None)
    if late is not None:
        return _since_unread(asked, f"the log's snapshots are not in time order ({log[late]['at']} is logged after "
                                    f"{log[late - 1]['at']})", **stamp)
    p = parse_since(text, now, log, last_query)
    if "refused" in p:
        return {"ok": False, "kind": "refused", "asked": asked, "error": p["refused"],
                "say": f"Not read as a time, so nothing was compared: {p['refused']}", **stamp}
    try:
        i = p["index"] if p.get("index") is not None else pick_base(log, p["at"])
        between = []
        lo = 0 if i is None else i
        for k in range(lo + 1, len(log)):
            between.append({"at": log[k]["at"], "story": story(changes(log[k - 1], log[k]))})
        lines = changes(log[lo], log[-1]) if lo < len(log) - 1 else []
    except (ValueError, TypeError, KeyError) as exc:
        return _since_unread(asked, f"a logged snapshot could not be read ({type(exc).__name__}: {exc})", **stamp)
    t = _since_stamp(p["at"])
    note = "" if i is not None else (
        f"the log begins at {log[0]['at']}, after {t}: what changed between the two is NOT in the log, so it is not "
        "in this answer — compared from the first snapshot")
    # ⛔ r1 CL-M1: with T before the log begins, the headline is worded from the log's START — the log cannot say what
    # changed between T and its first snapshot, so neither "nothing changed since T" nor "changed since T" is said
    since = t if i is not None else log[0]["at"]
    head = "" if i is not None else (f"⚠ The log begins at {log[0]['at']}, which is not at or before {t}: what "
                                      f"changed before {log[0]['at']} is NOT known. ")
    if lines == [NO_READER_CHANGE]:
        # ⛔ the tree came BACK: base and newest read alike, but every snapshot between them is a change since T
        say = (f"Changed since {since}, then changed back: the newest snapshot ({log[-1]['at']}) reads as the one at "
               f"{log[lo]['at']} does, but {len(between)} snapshot(s) were logged in between — each is listed below.")
    elif lines:
        say = (f"Changed since {since}: {story(lines)} ({len(between)} snapshot(s) logged after {log[lo]['at']}; "
               f"compared with the newest, {log[-1]['at']}.)")
    else:
        say = (f"Nothing changed since {since}: no snapshot was logged after {log[lo]['at']}, which is the newest. "
               "(A change since the newest snapshot shows once the next one is taken — Refresh takes one.)")
    say = head + say
    # r1 CX-M1, DECLINED with a visible bound: T and the stamps are this machine's local time (the server binds
    # 127.0.0.1, so the browser shares the machine and its zone); the zone used is NAMED in what T was read as
    zone = now.astimezone().tzname() or "local"
    understood = f"{p['understood']} (this machine's time zone, {zone})"
    return {"ok": True, "kind": "answer", "asked": asked, "t": t, "understood": understood, "base": log[lo]["at"],
            "newest": log[-1]["at"], "lines": lines, "between": between, "note": note, "say": say, **stamp}


def since_request(body: str, root: pathlib.Path, run=None, clock=None) -> tuple:
    """(exit code, answer) for `--since-query`: the request is JSON on stdin — `{"t": text, "last": time or null}` —
    so nothing the browser sends reaches a command line. The log is the MAIN checkout's, read through `was:` like the
    page's. ⛔ Every failure is an `unread` answer naming why, exit 2; never an empty list of changes.
    ⚠ BOUND (r1 CL-L4): every query reads and resolves the WHOLE log — the r1 review measured about 3 s and 750 MB
    RSS on the 62 MB log — so explainer-serve runs one at a time; reading from the end is the later fix."""
    try:
        req = json.loads(body)
        t, last = req["t"], req.get("last")
        if not isinstance(t, str) or not (last is None or isinstance(last, str)):
            raise ValueError("t must be text and last text or null")
    except (ValueError, KeyError, TypeError) as exc:
        return 2, _since_unread("", f"the request was not {{\"t\": text, \"last\": time or null}} ({exc})")
    try:
        now = (clock or _dt.datetime.now)().replace(microsecond=0)
        main_root, why = _SS.main_checkout(root, run or _SS._run)
        if why:
            return 2, _since_unread(t, f"the log lives in the MAIN checkout's {LOG_REL}, and {why}")
        path = main_root / LOG_REL
        if not path.is_file():
            return 2, _since_unread(t, f"{path} does not exist")
        nodes = read_tree(root)
        log = [resolve_snapshot(s, nodes) for s in read_log(path)]
    except Exception as exc:                      # noqa: BLE001 - NOT READ, named, never "nothing changed"
        return 2, _since_unread(t, f"{LOG_REL} could not be read ({type(exc).__name__}: {_SS.clean(exc, 160)})")
    try:                                          # r1 CL-L1: a failure COMPUTING the answer is NOT read too, named
        ans = since_answer(log, t, now, last)
    except Exception as exc:                      # noqa: BLE001 - the answer, not the log: NOT READ, never a traceback
        return 2, _since_unread(t, f"the answer could not be computed ({type(exc).__name__}: {_SS.clean(exc, 160)})")
    return SINCE_EXIT[ans["kind"]], ans


def since_html() -> str:
    """PURE. The "changed since" control: one free-text field with a dropdown of examples (a `<datalist>`, so a typed
    phrase and a picked one go through the same rule), the reader's remembered last query, and the answer area."""
    opts = "".join(f'<option value="{html.escape(p)}"></option>' for p in SINCE_PRESETS)
    return ('<section class="since" id="since"><h2>What changed since…</h2>'
            '<form id="since-form"><label for="since-t">Since</label> '
            '<input id="since-t" name="t" list="since-presets" autocomplete="off" required '
            'placeholder="yesterday, this morning, the last merge, 12-12 14:30 …">'
            f'<datalist id="since-presets">{opts}</datalist> '
            '<button type="submit">Show changes</button> '
            '<button type="button" id="since-forget">Forget my last query</button></form>'
            '<p class="quiet" id="since-mem"></p>'
            '<p class="quiet">Type a time in your own words or pick one. Understood: '
            + html.escape("; ".join(SINCE_FORMS)) + '. A time that cannot be read is refused, never guessed. '
            'Asked of the explainer server, which reads the log; opened from a file, the page cannot ask.</p>'
            '<div id="since-out" aria-live="polite"></div></section>')


SINCE_JS = r"""(function(){
var KEY=__KEY__,ROUTE=__ROUTE__,HEADER=__HEADER__,FORGOTTEN=__FORGOTTEN__,NOTN=__NOTN__,FIELDS=__FIELDS__;
var form=document.getElementById('since-form');if(!form)return;
var inp=document.getElementById('since-t'),out=document.getElementById('since-out'),
    mem=document.getElementById('since-mem'),forget=document.getElementById('since-forget');
function recall(){try{return window.localStorage.getItem(KEY);}catch(e){return null;}}
function keep(v){try{window.localStorage.setItem(KEY,v);}catch(e){}}
function showMem(){var v=recall();mem.textContent=v?('Your last query here was at '+v+'; “my last query” means that time.'):
  ('“My last query”: '+FORGOTTEN+'.');}
function valid(j){if(!j||typeof j!=='object'||typeof j.kind!=='string'||!Object.prototype.hasOwnProperty.call(FIELDS,j.kind))return false;
  if(j.ok!==(j.kind==='answer'))return false;var f=FIELDS[j.kind];
  return Object.keys(f).every(function(k){var v=j[k],t=f[k];
    if(t==='str')return typeof v==='string';
    if(t==='strs')return Array.isArray(v)&&v.every(function(x){return typeof x==='string';});
    if(t==='steps')return Array.isArray(v)&&v.every(function(x){return !!x&&typeof x.at==='string'&&typeof x.story==='string';});
    return false;});}
function el(tag,cls,text){var e=document.createElement(tag);if(cls)e.className=cls;if(text!=null)e.textContent=text;return e;}
function clear(){while(out.firstChild)out.removeChild(out.firstChild);}
function unread(why){clear();out.appendChild(el('p','warn','⚠ The goal-tree log was NOT read: '+why+' — '+NOTN+'.'));}
function show(j){clear();out.appendChild(el('p',j.ok?'since-say':'warn',j.say));
  if(j.understood)out.appendChild(el('p','quiet','Read as: '+j.understood+'.'));
  if(j.note)out.appendChild(el('p','warn','⚠ '+j.note+'.'));
  if(j.lines&&j.lines.length){var ul=el('ul','lines');j.lines.forEach(function(c){ul.appendChild(el('li',null,c));});out.appendChild(ul);}
  if(j.between&&j.between.length){var d=el('details','snap');d.appendChild(el('summary',null,'Each snapshot logged since ('+j.between.length+')'));
    var u=el('ul','lines');j.between.forEach(function(b){u.appendChild(el('li',null,b.at+' · '+b.story));});d.appendChild(u);out.appendChild(d);}}
form.addEventListener('submit',function(ev){ev.preventDefault();var t=inp.value,last=recall();
  var url=ROUTE+'?t='+encodeURIComponent(t)+(last?'&last='+encodeURIComponent(last):'');
  clear();out.appendChild(el('p','quiet','Reading the log…'));
  var h={'Accept':'application/json'};h[HEADER]='1';
  var p;try{p=fetch(url,{headers:h});}catch(e){p=Promise.reject(e);}
  p.then(function(r){return r.text().then(function(b){var j;try{j=JSON.parse(b);}catch(e){j=null;}
      if(!valid(j))throw new Error('the server answered '+r.status+' with no answer this page can read');
      return j;});})
   .then(function(j){show(j);if(j.ok&&j.asked_at){keep(j.asked_at);showMem();}})
   .catch(function(e){unread('the explainer server could not be asked ('+((e&&e.message)||String(e))+')');});});
forget.addEventListener('click',function(){try{window.localStorage.removeItem(KEY);}catch(e){}showMem();clear();
  out.appendChild(el('p','quiet','Your last query was forgotten; “my last query” will say so until you ask again.'));});
showMem();
})();"""


def since_script() -> str:
    """PURE. `SINCE_JS` with its constants filled from this file's, as JSON literals (never retyped in the JS)."""
    js = SINCE_JS
    for k, v in (("__KEY__", SINCE_STORE), ("__ROUTE__", SINCE_ROUTE), ("__HEADER__", SINCE_HEADER),
                 ("__FORGOTTEN__", SINCE_FORGOTTEN),
                 ("__NOTN__", NOT_NOTHING), ("__FIELDS__", SINCE_FIELDS)):
        js = js.replace(k, json.dumps(v).replace("</", "<\\/"))
    return js



# ── the agenda (backlog #499) ────────────────────────────────────────────────────────────────
# Asked 2026-11-04 06:05 (option A): the CURRENT plan in its own dated block, every earlier one kept
# as a collapsed line "for analytics purpose". ⛔ NAMED "agenda", NOT "plan": in this file a plan is
# an implementation-plan FILE read through gen-work-lines (`open_plans`), and two things called plan
# is the duplicate vocabulary check-vocabulary-collisions.py exists to refuse. The page says "AGENDA —
# the current plan", so the owner's word is still on it.
#
# The owner's three answers, 2026-11-04 15:33: the log is LOCAL and git-ignored (plans change several
# times a day; a PR per change is friction); an agenda is recorded EACH TIME the coordinator states
# one, and a new one replaces the current one WHOLE; a step naming no backlog row or PR is ALLOWED,
# marked, and ticked by hand. A step that names one is DERIVED through `derive_thread`, unchanged —
# so a step and the same row's tree leaf cannot disagree, and the agenda cannot silently go stale.
AGENDA_REL = ".claude/agenda-log.jsonl"
AGENDA_KINDS = ("agenda", "replaced", "tick")
AGENDA_FIELDS = {"agenda": (("id", int), ("window", str), ("steps", list)),
                 "replaced": (("of", int), ("states", list)),
                 "tick": (("of", int), ("step", int))}
WHEN_RE = re.compile(r"^## (\S.*)$")
STEP_RE = re.compile(r"^- (\S.*)$")
# ⛔ the kinds a ref names: exactly what the step grammar (`REF_RE`) writes. A ref of any other kind, or not a
# [kind, int] pair, is MALFORMED where it is read — never a TypeError in derivation (backlog #504).
# DERIVED from the alternation group of `REF_RE` (a new kind added to the grammar is a known kind here, never a log
# the writer produces and the reader refuses)
REF_KINDS = tuple(re.search(r"\(([^()]*)\)", REF_RE.pattern).group(1).split("|"))
FREE = "free"            # a step declaring no status source: its state is the owner-visible tick, never derived
# backlog #970: a step's STATUS SOURCE is DECLARED, never every key its prose mentions. A ` · `-separated segment reading
# `status: <key>[, <key>…]` declares it; failing that, a LEAD segment of keys alone (the house form `- backlog #499 · …`).
# A key anywhere else is a mention: linked on the page, never the step's state.
STEP_SEG = " · "
STATUS_SEG = "status:"
_KEY = REF_RE.pattern.replace(r"\b", "")
KEYS_ONLY_RE = re.compile(rf"{_KEY}(?:\s*,\s*{_KEY})*")


def step_refs(text: str) -> tuple[list, "str | None"]:
    """PURE (backlog #970). A step's DECLARED status source -> ([[kind, n], …], None), or ([], why) when malformed.
    A `status:` segment declares it; else a LEAD segment of keys alone; else none (the step is FREE, ticked by hand).
    A key the prose merely mentions (`watch the sweep on PR #751`) is never its status: a merged mention read as done."""
    segs = [g.strip() for g in text.split(STEP_SEG)]
    said = [g[len(STATUS_SEG):].strip() for g in segs if g.startswith(STATUS_SEG)]
    if len(said) > 1:
        return [], "a step declares `status:` once"
    if said and not KEYS_ONLY_RE.fullmatch(said[0]):
        return [], "`status:` takes keys alone (`status: backlog #N, PR #N`)"
    src = said[0] if said else (segs[0] if KEYS_ONLY_RE.fullmatch(segs[0]) else "")
    return [[k, int(n)] for k, n in REF_RE.findall(src)], None


def parse_agenda(text: str) -> dict:
    """PURE. The coordinator's stated plan -> an agenda. Raises Malformed naming EVERY bad line.

        window: until the weekly reset (Fri 11-06 02:00)
        change-if: the owner reprioritises; usage reaches today's stop
        ## today
        - backlog #499 · slice 1: the agenda store and derived step states
        - watch tonight's sweep, the first on PR #751's re-price · status: backlog #700
        - restart the page server and check one Refresh click
        ## after the reset
        - backlog #495 · the intermittent sweep case

    A step's state follows ONLY the keys it DECLARES (`step_refs`, backlog #970): its `status:` segment, else a lead
    segment of keys alone. The second step above follows backlog #700, never the merged PR #751 it mentions; a step
    that mentions keys but declares none is FREE, ticked by hand. A step's stored `refs` are every key it MENTIONS (its
    goal tag, the digest's `named`); its status source — which also keys the waits lookup (r2 Codex High) — is re-read
    from its TEXT by `derive_agenda`, so an agenda recorded before backlog #970 follows the same rule (r1 Codex High,
    Claude M1).
    """
    window, change_if, when, steps, problems = None, None, None, [], []
    for i, raw in enumerate(text.split("\n"), 1):
        line = raw.rstrip()
        if not line.strip():
            continue
        if line.startswith(("window:", "change-if:")):
            key, val = line.split(":", 1)
            if (window if key == "window" else change_if) is not None:
                problems.append(f"line {i}: a second `{key}:` line — an agenda states each once")
            elif key == "window":
                window = val.strip() or None
            else:
                change_if = val.strip() or None
        elif (m := WHEN_RE.match(line)):
            when = m.group(1).strip()
        elif (m := STEP_RE.match(line)):
            if when is None:
                problems.append(f"line {i}: a step before any `## <when>` group: {line!r}")
                continue
            _, why = step_refs(m.group(1).strip())     # refused here; the source is read from the TEXT at derive
            if why:
                problems.append(f"line {i}: {why}: {line!r}")
                continue
            # ⛔ backlog #970 r1 (Claude M1): `refs` stays EVERY key the step mentions — goal tagging, the digest's
            # `named` and the waits lookup read it. The status source is `step_refs(text)`, derived where state is
            steps.append({"when": when, "text": m.group(1).strip(),
                          "refs": [[k, int(n)] for k, n in REF_RE.findall(m.group(1))]})
        else:
            problems.append(f"line {i}: an agenda line is `window:`, `change-if:`, `## <when>` or "
                            f"`- <step>`: {line!r}")
    if not window:
        problems.append("no `window:` line — an agenda says what period it covers")
    if not steps:
        problems.append("no steps — an agenda with nothing in it is not a plan")
    if problems:
        raise Malformed("; ".join(problems))
    return {"window": window, "change_if": change_if, "steps": steps}


# ⛔ ONE line model for the reader and both writers, so a log that reads is never refused on write, nor the reverse:
# `\r\n`, a lone `\r` and `\n` each end a line — what `read_text()`'s universal newlines read (r3 Claude N1).
_EOL = re.compile(r"\r\n|\r|\n")
_EOL_B = re.compile(_EOL.pattern.encode())     # the same model over bytes, for the blank repair's byte offsets


def _blank(line: str) -> bool:
    """A line the reader skips — whitespace only, by `str.strip()` — and the ONLY kind the blank repair cuts: one
    predicate, so the two cannot disagree about what is blank (r3 Claude N2)."""
    return not line.strip()


def _agenda_records(text: str, name: str) -> list[dict]:
    out = []
    for i, ln in enumerate(_EOL.split(text), 1):
        if _blank(ln):
            continue
        try:
            rec = json.loads(ln)
            if not isinstance(rec, dict) or rec.get("kind") not in AGENDA_KINDS or "at" not in rec:
                raise ValueError("not an agenda record")
            # ⛔ every field a reader indexes is checked HERE, so a bad record is MALFORMED, never a KeyError
            # in the snapshot (r3 Codex M3)
            for key, typ in AGENDA_FIELDS[rec["kind"]]:
                if not isinstance(rec.get(key), typ) or isinstance(rec.get(key), bool):
                    raise ValueError(f"a {rec['kind']} record needs `{key}` ({typ.__name__})")
            if rec["kind"] == "agenda" and not all(
                    isinstance(st, dict) and isinstance(st.get("when"), str) and isinstance(st.get("text"), str)
                    and isinstance(st.get("refs"), list) for st in rec["steps"]):
                raise ValueError("an agenda step needs `when`, `text` and `refs`")
            if rec["kind"] == "agenda" and not all(_ref_ok(x) for st in rec["steps"] for x in st["refs"]):
                raise ValueError("an agenda step's refs are [kind, number] pairs of a known kind (backlog #504)")
            # ⛔ a frozen state is READ by the history and the page: each is `{n: int, state: str}`, or MALFORMED
            # here — never a TypeError in the snapshot (slice 2, r1 Codex H1)
            if rec["kind"] == "replaced" and not all(
                    isinstance(x, dict) and isinstance(x.get("n"), int) and not isinstance(x.get("n"), bool)
                    and isinstance(x.get("state"), str) for x in rec["states"]):
                raise ValueError("a frozen state needs `n` (int) and `state` (str)")
        except ValueError as exc:
            raise Malformed(f"{name} line {i} is not an agenda record ({exc})") from None
        out.append(rec)
    return out


def read_agenda_log(path: pathlib.Path) -> list[dict]:
    """Every agenda record, oldest first. Missing is empty; an unreadable line is Malformed."""
    return _agenda_records(path.read_bytes().decode("utf-8"), path.name) if path.exists() else []


def agendas(log: list[dict]) -> list[dict]:
    """PURE. The log -> every agenda, oldest first, each with its hand ticks and, once replaced, the
    states its steps were in at that moment. The LAST one is current; the rest are history.
    ⛔ A `tick` or `replaced` record names the agenda it belongs to (`of`, the agenda's `id`), and one
    that names any agenda but the current one, or arrives before any, is MALFORMED — never dropped,
    never attached to whichever agenda happens to be last (r1 Codex H2)."""
    out: list[dict] = []
    for i, rec in enumerate(log, 1):
        if rec["kind"] == "agenda":
            if out and out[-1]["replaced"] is None:
                raise Malformed(f"agenda record {i} (id {rec.get('id')}) follows agenda id {out[-1].get('id')} "
                                f"without closing it")
            if rec.get("id") != len(out) + 1:
                raise Malformed(f"agenda record {i} has id {rec.get('id')!r}, expected {len(out) + 1}")
            out.append(dict(rec, ticked=[], replaced=None))
            continue
        if not out or rec.get("of") != out[-1]["id"] or out[-1]["replaced"] is not None:
            raise Malformed(f"{rec['kind']} record {i} names agenda {rec.get('of')!r}, which is not the open "
                            f"agenda ({out[-1]['id'] if out and out[-1]['replaced'] is None else 'none'})")
        if rec["kind"] == "tick":
            out[-1]["ticked"].append(rec["step"])
            out[-1].setdefault("ticked_at", {})[rec["step"]] = rec.get("at")   # backlog #1000 T6: the tick's age
        else:
            out[-1]["replaced"] = {"at": rec["at"], "states": rec["states"]}
    return out


def _refset(refs: list) -> frozenset:
    """A step's or thread's refs as a SET: `backlog #2, backlog #1` names what `backlog #1, backlog #2` does."""
    return frozenset(map(tuple, refs))


def derive_agenda(ag: dict | None, src: dict, threads: list[dict] = (), now: "str | None" = None) -> dict | None:
    """PURE. One agenda + the read sources -> its steps with `state` and `detail`. A step naming a
    row or PR goes through `derive_thread` (its DECLARED source, backlog #970), the tree's own derivation, WITH the `waits` a declared
    thread naming the same refs carries — so a row the tree shows ❌ waiting is not ⬜ here (r1 Codex
    H1). ⚠ BOUND: the policy is ANY WAIT WINS. Two leaves for one row, one waiting, show ⬜ and ❌ in the
    tree; the step shows ❌, agreeing with the waiting leaf only (r3 Codex M1, stated rather than fixed). A free step is FREE until ticked by hand, then `merged` (done), and says which."""
    if ag is None:
        return None
    # ⛔ keyed by the ref SET, and EVERY declared wait counts: two threads naming the same refs, one waiting,
    # make the step wait — in either declaration order (r2 Codex H1, H2)
    declared: dict = {}
    for t in threads:
        if t.get("waits"):
            said = declared.setdefault(_refset(t["refs"]), [])
            if t["waits"] not in said:
                said.append(t["waits"])
    # backlog #612: an EXPIRED declared wait never outvotes a live one — the step waits on the live waits; only
    # when every wait has expired is the (flagged) expired text passed on
    declared = {k: ([w for w in v if not wait_expired(w, now)] or v) for k, v in declared.items()}
    waits = {k: "; ".join(sorted(v)) for k, v in declared.items()}   # sorted: no declaration order (r3 Codex L4)
    steps = []
    for n, st in enumerate(ag["steps"], 1):
        # backlog #970: a FREE step that mentions keys says so — they are context, not its status source
        said = ", ".join(dict.fromkeys(f"{k} #{v}" for k, v in REF_RE.findall(st["text"])))
        why = f"mentions {said} but declares no status source" if said else "names no backlog row or PR"
        # backlog #970 r1 (Codex High): the status source is DECLARED in the stored TEXT, never the stored mentions —
        # so an agenda recorded before the fix (refs = every mention) is read by the same rule. A text whose `status:`
        # is malformed (only an old record can hold one) declares nothing, so it is FREE
        source = step_refs(st["text"])[0]
        if source:
            # r2 (Codex High): the waits are looked up by the DECLARED source, as the state is — a thread waiting on a
            # key the step merely mentions (context) never blocks it; the stored mentions tag goals and the digest only
            d = derive_thread({"key": f"step {n}", "refs": source,
                               "waits": waits.get(_refset(source))}, src, now, by_row=True)
            steps.append(dict(st, n=n, state=d["state"], detail=d["detail"]))
        elif n in ag.get("ticked", []):
            steps.append(dict(st, n=n, state="merged", detail=f"ticked by hand ({why})",
                              hand={"ticked": True, "at": (ag.get("ticked_at") or {}).get(n)}))
        else:
            steps.append(dict(st, n=n, state=FREE, detail=f"{why} — ticked by hand",
                              hand={"ticked": False, "at": ag["at"]}))
    return {"at": ag["at"], "id": ag.get("id"), "window": ag["window"], "change_if": ag.get("change_if"),
            "steps": steps}


def _locked(path: pathlib.Path, write):
    """Read the log and append to it under ONE exclusive lock, so two recorders cannot both read the
    same open agenda and each close it (r1 Codex H2). `write(current_agendas)` returns the lines."""
    import fcntl
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a+b") as fh:       # BYTES: a text read translates CRLF, so a length it counts is no file offset (r2 Codex F1)
        fcntl.flock(fh, fcntl.LOCK_EX)
        fh.seek(0)
        raw = fh.read()
        keep = _blank_tail_cut(raw)
        text = raw[:keep].decode("utf-8")
        # ⛔ validated BEFORE the file is touched: a log refused as malformed is left exactly as it was (r2 Codex F3)
        lines, said = write(agendas(_agenda_records(text, path.name)))
        if keep != len(raw):
            fh.truncate(keep)
        out = "" if not text or text.endswith("\n") else "\n"   # a last line with no newline would fuse with the next record (r3 Codex M2)
        fh.write((out + "".join(json.dumps(x, ensure_ascii=False) + "\n" for x in lines)).encode("utf-8"))
    return said


def _blank_tail_cut(raw: bytes) -> int:
    """How many bytes of the log to KEEP. Only what is provably not data is cut: the blank lines AFTER the last
    record's own line ending (backlog #504), or the whole of a log that holds nothing but blanks — lines and blanks
    as the READER sees them (`_EOL`, `_blank`; r3 Claude N1, N2). The last record, any blanks on its own line, and
    its line ending — `\n`, `\r\n` or a lone `\r` — are kept byte for byte (r2 Codex F1)."""
    keep = pos = 0                               # an all-blank log holds no record: all of it is cut
    for m in _EOL_B.finditer(raw):
        if not _blank(raw[pos:m.start()].decode("utf-8")):
            keep = m.end()                       # a record's line, kept WITH its own line ending
        pos = m.end()
    if not _blank(raw[pos:].decode("utf-8")):
        keep = len(raw)                          # a last line with no line ending: kept whole, nothing after it
    return keep


def _open_or_refuse(cur: list[dict]) -> None:
    """⛔ A log whose last agenda is CLOSED with no successor is an interrupted write; appending to it would
    leave a record replay refuses, so both writers refuse first (r2 Codex M3)."""
    if cur and cur[-1]["replaced"] is not None:
        raise Malformed(f"agenda id {cur[-1]['id']} was replaced but no new agenda follows (an interrupted "
                        f"write) — repair {AGENDA_REL} before recording or ticking")


def record_agenda(path: pathlib.Path, ag: dict, now: str, src: dict | None, threads: list[dict] = ()) -> str:
    """Append `ag` as the current agenda. The one it replaces is closed FIRST with each step's state
    at this moment (from `src`), so the history records what was done by the time it changed."""
    def write(cur):
        _open_or_refuse(cur)
        lines = []
        if cur:
            prev = cur[-1]
            if src is None:
                states = [{"n": n, "state": "cannot"} for n in range(1, len(prev["steps"]) + 1)]
            else:
                # r1 CL-1: a free step ticked by hand is frozen `ticked`, so the history can say so (never a merged PR)
                states = [{"n": s["n"], "state": s["state"]}
                          | ({"ticked": True} if (free_step_hand(s) or {}).get("ticked") else {})   # r3 CL-4
                          for s in derive_agenda(prev, src, threads, now)["steps"]]
            lines.append({"kind": "replaced", "at": now, "of": prev["id"], "states": states})
        lines.append(dict(ag, kind="agenda", at=now, id=len(cur) + 1))
        return lines, f"agenda recorded at {now} ({len(ag['steps'])} step(s)) -> {AGENDA_REL}"
    return _locked(path, write)


def tick_agenda(path: pathlib.Path, n: int, now: str) -> str:
    """Tick step `n` of the current agenda by hand. ⛔ REFUSED for a step that names a row or PR —
    its state is derived, and a hand tick there would be a second source of truth — and for a step
    already ticked."""
    def write(cur):
        if not cur:
            raise Malformed("there is no agenda to tick — record one first")
        _open_or_refuse(cur)
        steps = cur[-1]["steps"]
        if not 1 <= n <= len(steps):
            raise Malformed(f"step {n} does not exist: the current agenda has {len(steps)} step(s)")
        if steps[n - 1]["refs"]:
            raise Malformed(f"step {n} names {', '.join(f'{k} #{v}' for k, v in steps[n - 1]['refs'])}: its "
                            f"state is derived, never ticked by hand")
        if n in cur[-1]["ticked"]:
            raise Malformed(f"step {n} is already ticked")
        return [{"kind": "tick", "at": now, "of": cur[-1]["id"], "step": n}], f"agenda step {n} ticked by hand"
    return _locked(path, write)


def _is(x, typ) -> bool:
    return isinstance(x, typ) and not isinstance(x, bool)


def _ref_ok(r) -> bool:
    return _is(r, list) and len(r) == 2 and r[0] in REF_KINDS and _is(r[1], int)


def _steps_ok(steps, keys) -> bool:
    # ⛔ `refs` is a LIST before it is iterated (`"refs": 1` raised TypeError in snap_history and the page replay), and
    # each `n` is UNIQUE (two steps of one n made changes() report a move between identical snapshots) — backlog #504
    return (_is(steps, list) and all(isinstance(st, dict) and _is(st.get("n"), int)
                                     and all(_is(st.get(k), t) for k, t in keys)
                                     and _is(st.get("refs", []), list)
                                     and all(_ref_ok(r) for r in st.get("refs", [])) for st in steps)
            and len({st["n"] for st in steps}) == len(steps))


def snap_agenda(snap: dict) -> tuple[str, object]:
    """PURE. THE ONE READER of a snapshot's `agenda` (slice 2, r2 Codex H1/M2 — the redesign: r1 patched each reader,
    and r2 found the same class in the readers it had not touched). Returns `(kind, value)`:
      absent    — no key: the snapshot predates agendas, and says NOTHING about whether there was one;
      none      — the key holds None: no agenda was recorded;
      malformed — the message: either the log said so, or the value is not an agenda's shape;
      ok        — the agenda, its identity (`id`, `at`) and every step field a reader indexes checked.
    ⛔ No reader indexes `snap["agenda"]` but through this."""
    if "agenda" not in snap:
        return "absent", None
    ag = snap["agenda"]
    if ag is None:
        return "none", None
    if isinstance(ag, dict) and "malformed" in ag:
        return "malformed", str(ag["malformed"])
    if not (isinstance(ag, dict) and _is(ag.get("id"), int) and _is(ag.get("at"), str) and _is(ag.get("window"), str)
            and (ag.get("change_if") is None or _is(ag.get("change_if"), str))
            and _steps_ok(ag.get("steps"), (("state", str), ("text", str), ("when", str), ("detail", str),
                                            ("refs", list)))):
        return "malformed", "the snapshot's agenda is not an agenda (an id, a time, a window and checked steps)"
    return "ok", ag


def snap_history(snap: dict) -> tuple[list, str | None]:
    """PURE. The ONE reader of a snapshot's `agenda_history`: (the earlier agendas, None), or ([], why not)."""
    hist = snap.get("agenda_history", [])
    # ⛔ no `or []`: a FALSY malformed value (false, "", 0) is still malformed, and is said (r3 Codex L2)
    ok = _is(hist, list) and all(
        isinstance(h, dict) and _is(h.get("id"), int) and all(_is(h.get(k), str) for k in ("at", "replaced_at", "window"))
        and _steps_ok(h.get("steps"), (("state", str), ("text", str))) for h in hist)
    return (hist, None) if ok else ([], "the snapshot's earlier agendas are not in an agenda's shape")


_FINISHED = ("merged", "closed", "superseded", "withdrawn")
_STAMP = re.compile(r"\d{4}-\d\d-\d\d \d\d:\d\d")


def step_goals(snap: dict, ag: dict) -> dict[int, list[str]]:
    """PURE (backlog #509). Step n -> the goals it serves, `GOAL n · slug` — `goal_agenda_steps` INVERTED, so a step's
    goal and a goal's `agenda step` tag are one rule read both ways and cannot disagree. A step no goal declares maps
    to nothing; its line says `no goal` rather than guessing (owner 2026-11-05 08:19)."""
    out: dict[int, list[str]] = {}
    goals = snap.get("goals") or []
    for i, g in sorted(zip(goal_numbers(goals), goals), key=lambda ig: ig[0]):  # the TREE's numbers, in order (r1 Codex M1)
        for n in goal_agenda_steps(g, ag):
            out.setdefault(n, []).append(goal_head(i, g["slug"]))
    return out


_NOW_SOURCES = (("ledger", "the in-flight ledger", "owed or running work it declares cannot be seen"),
                ("gh", "the open PRs", "an open PR cannot be seen"))


def sources_unread(snap: dict) -> list:
    """PURE (backlog #1000 Task 7). One `NOT READ — <source>: <why> — <what cannot be seen>` line per source the agenda's
    Now is built from (the ledger, gh) that `collect` could not read, in that order; [] when both were read."""
    return [f"NOT READ — {name}: {why} — {lost}" for key, name, lost in _NOW_SOURCES
            if (why := unread_why(snap, key))]


def agenda_digest(snap: dict, ag: dict, now=None) -> dict:
    """PURE (backlog #509, owner 11-05 14:37). What the agenda block says beyond its steps, as DATA, so the text
    lines (`agenda_context`) and the page's laid-out block read ONE derivation:
      now   — the threads in flight (⏳, not parked), each with its goal and its one-line `what`;
      focus — the steps not yet done, grouped by goal: the plan read as areas, not a flat list;
      late  — threads MERGED after the plan was set that no step names (owner 08:24: a page generated at 08:15 showed
              the plan set 19:55 the day before, and said nothing). Compared only when both times are
              `YYYY-MM-DD HH:MM`; any other stamp says nothing rather than guess;
      done  — every step is done.
    `now` is the READER's clock, which judges every declared worktree (PR #606 r1 Codex MAJOR 1, Claude F1); left out,
    the snapshot's own time."""
    judge = snap.get("at") if now is None else now
    goals = snap.get("goals") or []
    now, named = [], frozenset().union(*(_refset(st["refs"]) for st in ag["steps"]))
    late, seen = [], set()
    listed: set = set()   # backlog #815 r1 R1-CL-B1: the worktrees the LISTED items carry — the join, never the ledger
    for i, g in sorted(zip(goal_numbers(goals), goals), key=lambda ig: ig[0]):  # the TREE's numbers (r1 Codex M1)
        # backlog #514 (d): an entry placed by its goal field is in flight under that goal, with the wait the entry
        # declares (`--add --waits`, r1) or none recorded. `running` stays False: the ledger cannot see whether a
        # background job or agent is running — it is listed as OWED (with its wait), never claimed as running.
        # backlog #672: …unless the worktree it DECLARES changed within the watchdog's window — then it is running
        placed = [u for u in g.get("placed") or [] if isinstance(u, dict) and "id" in u and not u.get("parked")]
        now += [_run_if_building({"label": u["id"], "goal": goal_head(i, g["slug"]), "running": False,
                                  "what": _one_line(u.get("what")), "waits": u.get("waits")}
                                 | _owed_keys([u], u.get("blockers")) | _builds([u], judge) | _notes([u], judge))
                for u in placed]
        listed |= _carried(placed)
        for t in g["threads"]:
            label = t["key"].split(" · ", 1)[-1]
            # the ledger's `inflight` flag, not only the state: a thread whose row has not landed reads `cannot` while
            # its work is plainly in flight (measured 11-05: #509 and #510, rows filed in a PR still open)
            # ⛔ …and never a FINISHED one: a ledger entry left naming a merged PR keeps its flag (measured 11-05: four
            # merged threads, PR #411 among them, read as in flight on the live tree)
            # running-vs-owed r2 Codex H1: a thread with an OPEN PR is in flight whatever its worst state reads
            if ((t.get("inflight") or t.get("open_prs") or t["state"] in ("open", "inflight")) and not t.get("parked")
                    and (t["state"] not in _FINISHED or t.get("open_prs"))):   # backlog #518: a finished leaf still OWNING an open PR is live
                # owner 11-05 15:45 (card A): RUNNING is an open PR nothing declares a wait on; the rest is OWED, with the
                # wait it declares (`· waits on …`) or none recorded — the tree cannot see a background job or agent
                ops = t.get("open_prs") or ([t["open_pr"]] if t.get("open_pr") is not None else [])
                # backlog #514 r2 (Codex MAJOR): the thread line's `· waits on` AND every wait an entry naming the
                # thread declares — both shown, the line's first; neither hides the other
                waits = _join_waits(t.get("waits"), *(x.get("waits") for x in t.get("entries") or []))
                # agenda-row-state r1 C3, kept: an EXPIRED declared wait (`⚠ wait expired …`) still keeps the THREAD owed.
                # It is still DECLARED (owner card A: RUNNING is an open PR nothing declares a wait on). backlog #816: a
                # PR it shares with a thread that runs is Running, and that line shows the wait, flag included
                now.append(_run_if_building(
                    {"label": label, "goal": goal_head(i, g["slug"]), "what": t.get("what") or "",
                     "running": bool(ops or t["state"] == "open") and not waits,
                     "waits": waits,
                     # one PR reached by two declarations is ONE item (r1 Codex M1): merged by EVERY PR (r2 M1)
                     "prs": list(ops)} | _owed_keys(t.get("entries") or [], t.get("blockers"), t.get("waits"))
                    | _builds(t.get("entries") or [], judge) | _notes(t.get("entries") or [], judge)))
                listed |= _carried(t.get("entries") or [])
            ended = t.get("merged_at")
            if (t["state"] == "merged" and isinstance(ended, str) and _STAMP.fullmatch(ended)
                    and _STAMP.fullmatch(ag["at"]) and ended > ag["at"]
                    and not named.intersection(_refset(t.get("refs") or [])) and label not in seen):
                seen.add(label)
                late.append(f"{label} (merged {ended[5:]})")
    # r1 Codex M2: ledger work no goal claims is in flight too — the tree lists it under IN FLIGHT, UNDER NO GOAL
    # r1 Codex M2 (agenda-digest): its purpose too — the ledger's `what`, cut to one line
    loose = [u for u in snap.get("inflight_loose") or [] if isinstance(u, dict) and "id" in u]
    now += [_run_if_building({"label": u["id"], "goal": "no goal", "what": _one_line(u.get("what")), "running": False,
                              "waits": u.get("waits")}   # backlog #514 r1: the wait the entry declares, else none
                             | _owed_keys([u], u.get("blockers")) | _builds([u], judge) | _notes([u], judge))
            for u in loose]
    listed |= _carried(loose)
    # owner 11-05 15:45: an open PR no goal declares is RUNNING work too — listed by its title, not only counted
    # kept OUT of `now`, so the text lines are unchanged; the page lists them under Running now
    stray = [{"label": f"PR #{u['pr']}", "goals": ["no goal"], "what": _one_line(u.get("title")), "running": True,
              "waits": None, "prs": [u["pr"]]}   # backlog #816: its PR, whose CI state the page says
             for u in snap.get("undeclared") or [] if isinstance(u, dict) and isinstance(u.get("pr"), int)]
    # backlog #815: an active checkout no LISTED item carries is its own line — UNDECLARED, or declared by an entry the
    # page lists nowhere (r1 R1-CL-B1: its thread merged, or it waits on the owner) — judged at the READER's clock like
    # every declared worktree, so it leaves Running now QUIET_MIN after its last change. r1 R1-CL-L3: only `building`
    # is running; a future or unreadable time is NOT READ, shown and never counted as running (a declared one is Owed).
    # backlog #953: a NOT READ checkout is never a Running-now ROW — it goes to `not_read`, said on ONE line under the
    # section (`not_read_line`), kept and never dropped
    not_read: list[dict] = []
    for c in snap.get("checkouts_active") or []:
        if not (isinstance(c, dict) and c.get("path")) or _wt_key(c) in listed:
            continue
        b = worktree_build(c, judge)
        if b["state"] == "quiet":
            continue
        ids = [str(i) for i in c.get("declared") or []]
        if b["state"] in ("ahead", "unread"):
            why = b["text"]
            got = re.fullmatch(r"worktree NOT READ \((.*)\)", why, re.S)
            not_read.append({"label": (c.get("branch") or f"detached HEAD at {os.path.basename(str(c['path']).rstrip('/'))}")
                             + (f" [declared by {', '.join(ids)}]" if ids else ""),
                             "why": got.group(1) if got else why})
            continue
        stray.append({"label": c.get("branch") or "detached HEAD",
                      "goals": [f"declared by {', '.join(ids)}" if ids else "UNDECLARED"],
                      "note": (f"its ledger entry {', '.join(ids)} is listed nowhere on this page (its thread has "
                               "landed, or it waits on the owner)" if ids else
                               "UNDECLARED — no ledger entry declares this checkout"),
                      "what": _one_line(c["path"], 200), "running": b["state"] == "building", "waits": None,
                      "builds": [b]} | _notes(c.get("declared_items") or [], judge))   # backlog #996 r1 CX-M1
    focus: dict[str, list[dict]] = {}
    sg = step_goals(snap, ag)
    for st in ag["steps"]:
        if st["state"] not in ("merged", "closed") and st["refs"]:
            for gl in sg.get(st["n"]) or ["no goal"]:
                focus.setdefault(gl, []).append(st)
    # r1 Codex L1 (item 4): say how old the plan is beside the snapshot's own time, when both are minute stamps
    at, mins = snap.get("at"), None
    if isinstance(at, str) and _STAMP.fullmatch(at) and _STAMP.fullmatch(ag["at"]) and at >= ag["at"]:
        try:  # r3 Codex L1: the pattern admits 2026-02-30 and 24:00, which strptime refuses — say nothing, never crash
            mins = int((_dt.datetime.strptime(at, MINUTE_FMT) - _dt.datetime.strptime(ag["at"], MINUTE_FMT)).total_seconds()
                       // 60)
        except ValueError:
            mins = None
    # r1 Codex M1 (agenda-digest): every step not done is LEFT, a free one too — the recap never says "none left"
    # while All steps still shows an open one
    left = sum(st["state"] not in ("merged", "closed") for st in ag["steps"])
    done_n = look_done(snap)   # backlog #996 Task 4 row 6: the key only when some id looks done
    return ({"look_done": done_n} if done_n else {}) | {"now": now, "undeclared": len(snap.get("undeclared") or []), "stray": stray, "focus": focus, "left": left, "at": at,
            "checkouts_unread": snap.get("checkouts_unread"),   # backlog #815: CANNOT RUN, said under Running now
            "checkouts_not_read": not_read,   # backlog #953: its own line under Running now, never a row
            "mins": mins,
            **({"sources_unread": su} if (su := sources_unread(snap)) else {}),   # backlog #1000 Task 7
            "late": late, "done": bool(ag["steps"]) and all(st["state"] in ("merged", "closed") for st in ag["steps"])}


def _carried(entries: list) -> set:
    """backlog #815 r1 R1-CL-B1: the join keys (`_wt_key`) of every worktree these entries declare."""
    return {_wt_key(e["worktree"]) for e in entries if isinstance(e, dict) and isinstance(e.get("worktree"), dict)
            and e["worktree"].get("path")}


def _notes(entries: list, now) -> dict:
    """backlog #996 Task 4: `{"notes": entry_notes(...)}` for an agenda item, or {} — so an item with no ledger entry is
    the dict it was before."""
    got = entry_notes(entries, now)
    return {"notes": got} if got else {}


def _run_if_building(x: dict) -> dict:
    """backlog #672: an item whose declared worktree is BUILDING is running — unless it declares a wait, which holds
    it as Owed exactly as it holds an open PR (owner 11-05 15:45)."""
    if _building(x) and not x.get("waits"):
        x["running"] = True
    return x


def _owed_keys(entries: list, blockers, line_waits=None) -> dict:
    """backlog #650: what a NOW entry carries for `owed_reason` — the `since` of every entry behind it and the
    `blockers` its entries declare. Each key only when present, so an item with none is the dict it was before.
    backlog #652: every declared `until`, and — only beside one — `undated_waits`, the waits recorded by a source that
    declares NO date (the thread line's own, `line_waits`, and each undated entry's), which no passed date retires
    (r1 F4: retirement is by entry, never by text)."""
    since = [e["since"] for e in entries if isinstance(e, dict) and isinstance(e.get("since"), str)]
    until = [u for e in entries if isinstance(e, dict) for u in e.get("until") or []]   # backlog #652
    undated = _join_waits(line_waits, *(e.get("waits") for e in entries if isinstance(e, dict) and not e.get("until")))
    return (({"since": since} if since else {}) | ({"blockers": list(blockers)} if blockers else {})
            | ({"until": until} if until else {}) | ({"undated_waits": undated} if until and undated else {}))


def not_read_line(rows: list) -> "str | None":
    """PURE (backlog #953). ONE line naming every checkout the measuring pass could not read — grouped by why, in
    first-seen order — for the page (under Running now, never as a row) and --print alike. None when there is none."""
    if not rows:
        return None
    groups: dict[str, list[str]] = {}
    for r in rows:
        groups.setdefault(str(r["why"]), []).append(str(r["label"]))
    n = len(rows)
    return (f"⚠ {n} checkout{'s' if n != 1 else ''} NOT READ (not counted as running, and not known to be idle): "
            + "; ".join(f"{', '.join(labels)} ({why})" for why, labels in groups.items()))


def agenda_recap(d: dict) -> str:
    """PURE (owner 11-05 14:37: "these in flight items and focus should help me to capture current thrust"). One
    sentence read off the digest: how much is in flight, across how many goals, and where the next steps lean."""
    goals_now = {x["goal"] for x in d["now"] if x["goal"] != "no goal"}
    items = agenda_now_items(d)   # one piece of work under two goals is ONE piece
    # an undeclared open PR is running too; a NOT READ checkout is not (r1 R1-CL-L3)
    items = items + list(d.get("stray") or [])
    run = _running_count(items)
    # owner 11-05 15:45: say what is RUNNING apart from what is OWED — never "in flight" for work nobody is doing
    head = (f"{run} running and {sum(not x.get('running') for x in items)} owed across {len(goals_now)} "
            f"goal{'s' if len(goals_now) != 1 else ''}" if items else "Nothing is running or owed")
    if d.get("checkouts_unread"):   # backlog #815: the checkouts were not read, so "nothing" is never claimed
        head = (head if items else "No declared work is running or owed") + " (⚠ CANNOT RUN: the checkouts were not read)"
    elif d.get("checkouts_not_read"):   # backlog #953: some checkouts were not read — never "nothing" either
        k = len(d["checkouts_not_read"])
        head = (head if items else "No declared work is running or owed") + f" (⚠ {k} checkout{'s' if k != 1 else ''} NOT READ)"
    for line in d.get("sources_unread") or []:   # backlog #1000 Task 7: an unread source is said, never "nothing"
        head = (head if items else "No declared work is running or owed") + f" (⚠ {line})"
    if d.get("look_done"):   # backlog #996 Task 4 row 6: distinct ids, counted by `look_done`
        head += f"; {d['look_done']} look done — close or re-declare them"
    left = d.get("left", 0)   # every step not done, a free one too; a step under two goals counts once
    if not left:
        return head + "; no step of the plan is left."
    if not d["focus"]:
        return head + f"; {left} step{'s' if left != 1 else ''} left, none on a goal's work."
    top, steps = max(d["focus"].items(), key=lambda kv: len(kv[1]))   # ties keep the first goal, in step order
    return head + f"; the plan's next steps lean on {top} ({len(steps)} of {left} left)."


def _running_count(items: list) -> int:
    """PURE (backlog #815 r2, R2-CX-M1). How many pieces of work are RUNNING. The unit is the CHECKOUT: a running item
    whose building worktrees were all counted already (two listed items carrying one checkout) adds nothing — both
    items stay listed. A running item with no building worktree (an open PR) is one piece of work."""
    seen: set = set()
    n = 0
    for x in items:
        if not x.get("running"):
            continue
        keys = {b["key"] for b in x.get("builds") or [] if b.get("state") == "building" and b.get("key")}
        if keys and keys <= seen:
            continue
        seen |= keys
        n += 1
    return n


def _one_line(text, limit: int = 140) -> str:
    """PURE. A free-text field as one line of at most `limit` characters, cut with `…`."""
    t = " ".join(str(text or "").split())
    return t if len(t) <= limit else t[:limit - 1] + "…"


def _split_held(now: list[dict]) -> list[dict]:
    """PURE (backlog #816). The NOW entries, with a WAITING thread of several open PRs cut in two when a thread that runs
    shares only some of them: the shared PRs (Running), and the PRs whose every thread waits, under their own numbers
    (Owed). So after the fold no item holds both kinds, and no PR is in both lists.
    r2 X2-M1: the Running half's label drops the PRs that went to the Owed half, and keeps every other ref. It is never
    empty: each open PR of a thread is named by its label, or is what a backlog row in the label resolved to."""
    live = {n for x in now if x.get("running") for n in x.get("prs") or []}
    out = []
    for x in now:
        prs = x.get("prs") or []
        held = [n for n in prs if n not in live] if x.get("waits") else []
        if held and len(held) < len(prs):
            owed = {f"PR #{n}" for n in held}
            out += [dict(x, label=", ".join(r for r in x["label"].split(", ") if r not in owed),
                         prs=[n for n in prs if n in live]),
                    dict(x, label=", ".join(f"PR #{n}" for n in held), prs=held)]
        else:
            out.append(x)
    return out


def agenda_now_items(d: dict) -> list[dict]:
    """PURE. The digest's NOW entries merged BY WORK ITEM, in first-seen order: one item serving two goals is one entry
    carrying both goals, so the page lists each piece of work once.
    backlog #816 (owner 12-10): an open PR that ANY of its threads runs is running; the item is then led by that thread
    and `held` carries the entries that wait, for its line to name. A PR whose every thread waits is Owed, and so is work
    with no open PR that declares a wait anywhere (owner 11-05 15:45)."""
    # running-vs-owed r2 Codex M1: two entries are ONE item when they share a label or ANY open PR, and an entry that
    # shares with two items joins them — so a thread naming PR #21 and PR #30 is one item with a row resolved to #30
    groups: list[dict] = []
    for x in _split_held(d["now"]):
        prs = set(x.get("prs") or [])
        hits = [g for g in groups if x["label"] in g["labels"] or prs & g["prs"]]
        if not hits:
            hits = [{"labels": set(), "prs": set(), "parts": [], "item": {"label": x["label"], "goals": [], "what": "",
                                                            "running": False, "waits": None}}]
            groups.append(hits[0])
        g = hits[0]
        for o in hits[1:]:                           # the later items fold into the first, in first-seen order
            g["labels"] |= o["labels"]; g["prs"] |= o["prs"]; g["parts"] += o["parts"]
            _fold_item(g["item"], o["item"]["goals"], o["item"])
            groups.remove(o)
        g["labels"].add(x["label"]); g["prs"] |= prs; g["parts"].append(x)
        _fold_item(g["item"], [x["goal"]], x)
    for g in groups:   # backlog #652 r1 F4: an item with no declared date carries no `undated_waits`, as before
        if "until" not in g["item"]:
            g["item"].pop("undated_waits", None)
        if g["prs"]:      # backlog #816: the open PRs the item IS, so its line can say their CI state
            g["item"]["prs"] = sorted(g["prs"])
        runs = [x for x in g["parts"] if x.get("running") and x.get("prs")]
        if runs and g["item"]["waits"]:   # backlog #816: one thread's wait does not hold a PR another thread runs
            g["item"].update(running=True, label=runs[0]["label"], what=next((x["what"] for x in runs if x["what"]), ""),
                             held=[x for x in g["parts"] if x.get("waits")])
    return [g["item"] for g in groups]


def _fold_item(it: dict, goals: list, x: dict) -> None:
    """One entry folded into an item: its goals, its purpose if the item has none, a wait under ANY goal holds it
    (an open PR another thread runs is put back to running by `agenda_now_items`, backlog #816)."""
    for gl in goals:
        if gl not in it["goals"]:
            it["goals"].append(gl)
    it["what"] = it["what"] or x["what"]
    it["waits"] = _join_waits(it["waits"], x.get("waits"))   # backlog #514 r2: every distinct wait, never the first only
    it["running"] = (it["running"] or x.get("running", False)) and not it["waits"]
    # backlog #650: every entry's `since` and every distinct blocker, under ANY goal — none dropped in the fold
    for s in x.get("since") or []:
        it.setdefault("since", []).append(s)
    for b in x.get("blockers") or []:
        if b not in it.setdefault("blockers", []):
            it["blockers"].append(b)
    for u in x.get("until") or []:    # backlog #652: every declared date, under ANY goal
        if u not in it.setdefault("until", []):
            it["until"].append(u)
    # backlog #652 r1 F4: the waits no date can retire — all of an undated source's, an undated part of a dated one's.
    # Kept on every item while folding (a dated source may come later); `agenda_now_items` drops it where no date is
    undated = x.get("undated_waits") if x.get("until") else x.get("waits")
    if undated:
        it["undated_waits"] = _join_waits(it.get("undated_waits"), undated)
    for b in x.get("builds") or []:   # backlog #672: every worktree reading, under ANY goal
        if b not in it.setdefault("builds", []):
            it["builds"].append(b)
    for nt in x.get("notes") or []:   # backlog #996 Task 4: every ledger entry's sentence, under ANY goal
        if nt not in it.setdefault("notes", []):
            it["notes"].append(nt)


# backlog #647: the STALE line's subject (the late threads) sits between these two; check-stalled-work.py reads it there
AGENDA_STALE_HEAD = "⚠ STALE — "
AGENDA_STALE_TAIL = " merged after this plan was set"


def _now_text(x: dict) -> str:
    """backlog #996 Task 4: one agenda `now:` item. A thread keeps its ⏳; an item that IS a ledger entry (its only note
    is its own id) loses the bare glyph; every ledger entry behind it is said as `[<id>: <done_note>]`."""
    notes = x.get("notes") or []
    own = [i for i, _ in notes] == [x["label"]]
    return (("" if own else "⏳ ") + f"{x['label']} → {x['goal']}"
            + "".join(f" [{i}: {note}]" for i, note in notes))


def agenda_context(snap: dict, ag: dict, now=None) -> list[tuple[str, str]]:
    """PURE (backlog #509). The digest as (kind, text) lines, for --print: now, focus, age, stale. `now` is the RENDER
    clock the hand marks are aged at (r1 CX-4); absent, the snapshot's own `at`."""
    d, out = agenda_digest(snap, ag), []
    loose = d["undeclared"]
    # backlog #1000 Task 7: a source not read (the ledger, gh, the checkouts) is said on this line with its reason, and
    # then the line never says "nothing in flight"
    warn = [f"⚠ {w}" for w in d.get("sources_unread") or []] + (
        [f"⚠ CANNOT RUN — {d['checkouts_unread']}: a checkout no ledger entry declares cannot be seen"]
        if d.get("checkouts_unread") else [])
    out.append(("now", "now: " + " · ".join([_now_text(x) for x in d["now"]] + warn
                                            or ["nothing in flight"])
                + (f" · + {loose} open PR(s) no goal declares (UNDECLARED, below)" if loose else "")))
    if (nrl := not_read_line(d.get("checkouts_not_read"))):   # backlog #953: the page's line, in --print too
        out.append(("notread", nrl))
    if d["focus"]:
        out.append(("focus", "focus: " + " · ".join(
            f"{gl} (step{'s' if len(sts) > 1 else ''} {', '.join(str(st['n']) for st in sts)})"
            for gl, sts in d["focus"].items()) + " · " + hand_mark(ag.get("at"), now or snap.get("at"))))
    if d["mins"] is not None:
        out.append(("age", f"age: set {d['mins'] // 60} h {d['mins'] % 60:02d} m before this snapshot ({d['at']})"))
    if d["late"]:
        # owner 11-17 09:47 (option A) / 09:49 "someone has to trigger the work": WHO acts, and that Refresh does not
        # clear it (a Refresh re-derives the same plan). check-stalled-work.py reads this line's subject between the two
        # markers, so the page and the per-prompt note cannot disagree (backlog #647).
        out.append(("stale", f"{AGENDA_STALE_HEAD}{', '.join(d['late'])}{AGENDA_STALE_TAIL}, and no step names "
                             f"{'it' if len(d['late']) == 1 else 'them'}; the coordinator re-records the agenda "
                             "(Refresh does not clear this)."))
    if d["done"]:
        # r1 CL-1: a step ticked by hand is counted done too — how many is said, marked
        k = sum(1 for st in ag["steps"] if (free_step_hand(st) or {}).get("ticked"))   # r2 CX-1: old snapshots too
        out.append(("stale", "⚠ every step is done" + (f" ({k} of them ticked by hand · {NOT_VERIFIED})" if k else "")
                             + " — the plan is finished. Record the next one."))
    return out


def priority_line(p: dict) -> str:
    """PURE. The PRIORITY line as the owner's file spells it — ONE spelling for `--print` and the page."""
    return f'PRIORITY {p["date"]} "{p["words"]}" · ' + " > ".join(p["order"])


def done_open_line(d: dict) -> str:
    """PURE. The agenda's flag for a node marked done that has an open thread (spec §6 Q9)."""
    return f"⚠ {d['slug']} was marked done {d['done']} {DECLARED_TAG}, and a thread under it is open"


def agenda_head_lines(snap: dict) -> list[str]:
    """PURE. What leads the agenda whatever its kind: the PRIORITY line, then each done-and-open flag. Empty when
    the snapshot carries neither — the agenda is then exactly as before (no empty line)."""
    return ([priority_line(snap["priority"])] if snap.get("priority") else []) + [
        done_open_line(d) for d in snap.get("done_open") or []]


def agenda_lines(snap: dict, now=None) -> list[str]:
    """PURE. The current agenda as text, grouped by when, led by `agenda_head_lines`. Empty when none is recorded,
    or none was captured, and nothing leads it. `now`: the render clock (agenda_context)."""
    return agenda_head_lines(snap) + _agenda_body_lines(snap, now)


def _agenda_body_lines(snap: dict, now=None) -> list[str]:
    kind, ag = snap_agenda(snap)
    if kind in ("absent", "none"):
        return []
    if kind == "malformed":
        return [f"AGENDA — NOT READ: MALFORMED — {ag}"]
    out = [f"AGENDA — the current plan, set {ag['at']} · {ag['window']}"]
    if ag.get("change_if"):
        out.append(f"  changes if: {ag['change_if']}")
    out += [f"  {text}" for _, text in agenda_context(snap, ag, now)]
    out += [f"  {ln}" for ln in agenda_step_lines(snap, ag, now)]
    hist, bad = snap_history(snap)
    if bad:
        out.append(f"  ⚠ earlier agendas NOT READ — {bad}")
    if hist:
        out.append(f"  earlier agendas ({len(hist)}), newest first — collapsed on the page")
        out += ["    " + history_line(h) for h in hist]
    return out


def agenda_step_items(snap: dict, ag: dict, now=None) -> list[tuple[str, str]]:
    """PURE. The steps grouped by when, each ending with its goals, as (kind, line) with kind "when" or "step" — ONE
    source for the text and the page, so the page never slices them out of the text by counting the lines above (r1
    Codex L2), and never tells a group from a step by its indentation (PR #559 r1: a hand-edited log can indent a when)."""
    out, sg, when = [], step_goals(snap, ag), None
    for st in ag["steps"]:
        if st["when"] != when:
            when = st["when"]
            out.append(("when", when))
        goal = (" → " + ", ".join(sg.get(st["n"]) or ["no goal"])) if st["refs"] else ""
        out.append(("step", f"  {st['n']}. {step_glyph(st['state'])} {st['text']} — {st['detail']}{goal}"
                            + free_step_mark(st, now or snap.get("at"), ag.get("at"))))   # r1 CX-4: render clock
    return out


def agenda_step_lines(snap: dict, ag: dict, now=None) -> list[str]:
    """PURE. The text form of agenda_step_items."""
    return [ln for _, ln in agenda_step_items(snap, ag, now)]


def step_glyph(state: str) -> str:
    """PURE. A step's glyph: a leaf's, except a free step not yet ticked is ◇."""
    return "◇" if state == FREE else GLYPH.get(state, "?")


def agenda_history(cur: list[dict]) -> list[dict]:
    """PURE. Every REPLACED agenda, NEWEST FIRST (owner, 2026-11-04 06:06: kept "for analytics purpose", one
    collapsed line each). A step's state is the one frozen when its agenda was replaced, never re-derived — the
    history says what was done BY THEN. ⚠ A step the frozen list does not name is `cannot`, never a guess."""
    out = []
    for ag in reversed(cur):
        if ag["replaced"] is None:
            continue
        frozen = {x.get("n"): x.get("state") for x in ag["replaced"]["states"] if isinstance(x, dict)}
        ticked = {x.get("n") for x in ag["replaced"]["states"] if isinstance(x, dict) and x.get("ticked") is True}
        ticked |= set(ag.get("ticked") or [])   # r3 CL-3: a record replaced before Task 6 froze no flag; its tick did
        out.append({"id": ag["id"], "at": ag["at"], "replaced_at": ag["replaced"]["at"], "window": ag["window"],
                    "steps": [dict(st, n=n, state=frozen.get(n) or "cannot") | ({"ticked": True} if n in ticked else {})
                              for n, st in enumerate(ag["steps"], 1)]})
    return out


def history_line(h: dict) -> str:
    """PURE. An earlier agenda as ONE line — the same words in --print and on the page's collapsed summary."""
    done = sum(1 for st in h["steps"] if st["state"] == "merged")
    k = sum(1 for st in h["steps"] if st["state"] == "merged" and st.get("ticked") is True)   # r1 CL-1: hand ticks
    return (f"agenda #{h['id']} · set {h['at']} · replaced {h['replaced_at']} · "
            f"{done}/{len(h['steps'])} done by then"
            + (f" ({k} of them ticked by hand · {NOT_VERIFIED})" if k else "") + f" · {h['window']}")


def goal_agenda_steps(g: dict, ag: dict | None) -> list[int]:
    """PURE. The current agenda's steps that name a ref one of this goal's threads names — the goal's `agenda step
    n` tag, so a step can be found in the tree and a goal on the agenda. A free step names nothing, so tags none."""
    if snap_agenda({"agenda": ag})[0] != "ok":
        return []
    refs = {tuple(r) for t in g["threads"] for r in t.get("refs") or []}
    return [st["n"] for st in ag["steps"] if refs.intersection(_refset(st["refs"]))]


# ── rendering ─────────────────────────────────────────────────────────────────────────────────
# PURE. Text split into (piece, href) — every `PR #N` and `backlog #N` becomes a link. The ONE
# implementation is `page_markup.key_segments` (backlog #470); this name is the tree's import of it.
segments = page_markup.key_segments


def _leaf(t: dict, b: str, rel: bool = False, now=None) -> str:
    """One leaf's text. A parked or queued leaf says so; a folded leaf carries its relation (its branch is gone).
    backlog #996 Task 4: each ledger entry naming the thread is said as ` · <id>: <done_note>`, judged at `now`."""
    label = f"{b} · " if b in ("parked", "queued") else ""
    return (f'{GLYPH[t["state"]]} {label}' + (f'[{t["relation"]}] ' if rel else "")
            + f'{t["key"].split(" · ", 1)[1]} · {t["what"]} — {t["detail"]}'
            + "".join(f" · {i}: {note}" for i, note in entry_notes(t.get("entries"), now)))


def goal_head(n, slug: str) -> str:
    """PURE. A goal's numbered title, `GOAL 3 · slug` — ONE spelling for --print, the page heading and its anchor.
    A node with no declared goal that only `also` threads reach (spec §3.3) has no number: `NODE · slug`."""
    return f"NODE · {slug}" if n is None else f"GOAL {n} · {slug}"


def then_text(then) -> str:
    """PURE. A goal logged under a former slug, ` · then: `old`` — said ONCE, on its heading (spec §3.3). Two
    logged goals merged by `resolve_snapshot` name each: ` · then: `a`, `b``."""
    if isinstance(then, list):
        return " · then: " + ", ".join(f"`{t}`" for t in then) if then else ""
    return f" · then: `{then}`" if then else ""


def shared_refs(goals: list[dict]) -> dict[str, list[dict]]:
    """PURE. Spec §2.3/§3.3: each `also` slug -> the threads that name it, each with its PRIMARY goal's slug. The
    thread is drawn whole under its primary; under each `also` node it is ONE reference line, counted nowhere."""
    out: dict[str, list[dict]] = {}
    for g in goals:
        for t in g["threads"]:
            for a in t.get("also") or []:
                if a != g["slug"]:
                    out.setdefault(a, []).append({"thread": t, "primary": g["slug"]})
    return out


def goal_totals(goal: dict, below=()) -> dict:
    """PURE. Spec §2.3, counting by ITEM: `items` is the number of DISTINCT refs (`kind #n`) over the goal's own
    threads and those of the goals `below` it (its subtree); `lines` the threads. One ref on two lines is ONE item
    (G7). A thread shared IN through `also` is not passed here — it counts where it is primary."""
    threads = [t for g in (goal, *below) for t in g["threads"]]
    return {"items": len({(k, n) for t in threads for k, n in t["refs"]}), "lines": len(threads)}


def shared_line(sh: dict) -> str:
    """PURE. The one reference line a shared thread gets under an `also` node."""
    t = sh["thread"]
    return f'↔ shared · [{t["relation"]}] {t["key"].split(" · ", 1)[1]} · {t["what"]} — primary: {sh["primary"]}'


def _subtree(nodes) -> dict[str, list[str]]:
    """PURE. Each node's slug -> the slugs strictly below it (`Node.parent`), in tree order."""
    parent = {n.slug: n.parent for n in nodes}
    out: dict[str, list[str]] = {n.slug: [] for n in nodes}
    for n in nodes:
        p = parent.get(n.slug)
        while p:
            out.setdefault(p, []).append(n.slug)
            p = parent.get(p)
    return out


def goal_numbers(goals: list[dict]) -> list[int]:
    """PURE. Each goal's number, in file order: its rank by its FIRST request's time, ties in file order (review r1
    X3). A goal added with a later first request moves no other number, wherever in the file it is declared; ⚠ one
    added with an earlier (or equal, declared above) time, or a goal deleted, still renumbers those after it."""
    # a goal quoting no request (spec §2.2) is numbered after every requested one, in TREE order — its node's
    # `tree_pos`, set by `resolve_snapshot` (r1 Codex 1); one with no place in the tree after those, in file order
    def key(i):
        g = goals[i]
        if g["requests"]:
            return (0, g["requests"][0]["when"], 0, i)
        return (1, "", (0, g["tree_pos"]) if "tree_pos" in g else (1, 0), i)
    order = sorted(range(len(goals)), key=key)
    rank = {i: r for r, i in enumerate(order, 1)}
    return [rank[i] for i in range(len(goals))]


def _goal_blocks(g: dict, at, n, tags: list[int] = (), meta=None, shared=()) -> list:
    """PURE. Goal number `n` as ONE `("goal", n, slug, first_request, counts, tags, meta, blocks)` block (see
    `tree_blocks`). `meta` is `{"totals", "then", "was"}`; `shared` the `shared_refs` entries naming this node, drawn
    as ONE `("shared", lines)` block after its own.
    The visible buckets keep the relation branches; `older` and `later` become one FOLD each, a last sibling whose
    text line counts what the page folds away. `counts` is set only when NOTHING is current: the page then folds
    the whole goal under its heading."""
    rest = g["requests"][1:]
    lines = [f'     + {r["when"]} "{r["quote"]}"' for r in rest]
    marked = [(t, bucket(t, at)) for t in g["threads"]]
    shown = [(t, b) for t, b in marked if b in VISIBLE]
    folds = []
    older = [t for t, b in marked if b == "older"]
    if older:
        # backlog #689 r2 X4: a leaf ✅ by its Status cell alone (`by_cell`) has no merge and no age, so the fold never
        # claims one for it — it is counted apart; a fold of real merges keeps its wording
        aged = [t for t in older if not t.get("by_cell")]
        cells = len(older) - len(aged)
        what = "merged" if all(t["state"] == "merged" for t in aged) else "merged or closed"
        cell_said = f"✅ in its Status cell, no merge age ({cells})" if cells else ""
        summary = (f"{what} more than {RECENT_HOURS} h before {at}" + (f" ({len(aged)}); {cell_said}" if cells else "")
                   if aged else cell_said)
        text = ((f"{what}" + (f" ({len(aged)}), ✅ by its Status cell ({cells})" if cells else "")) if aged
                else "✅ by its Status cell")
        folds.append(("older", f"older ({len(older)}) — {summary}",
                      f"… {len(older)} older {text} (collapsed on the page)", older, "older"))
    later = [t for t, b in marked if b == "later"]
    if later:
        folds.append(("later", f"later ({len(later)}) — not started, bookkeeping or an aside",
                      f"… {len(later)} later (collapsed on the page)", later, "later"))
    rels = [r for r in RELATIONS if any(t["relation"] == r for t, _ in shown)]
    placed = g.get("placed") or []
    if not g["threads"] and not placed and not shared:
        lines.append("└─ (no thread declared)")
    n_items = len(rels) + bool(placed) + len(folds)
    for ri, rel in enumerate(rels):
        last_rel = ri == n_items - 1
        lines.append(("└─ " if last_rel else "├─ ") + rel)
        ts = [(t, b) for t, b in shown if t["relation"] == rel]
        for ti, (t, b) in enumerate(ts):
            stem = "   " if last_rel else "│  "
            lines.append(stem + ("└─ " if ti == len(ts) - 1 else "├─ ") + _leaf(t, b, now=at))
    if placed:
        # backlog #514 (d): ledger entries placed by their own `goal` field — no declared thread names their refs
        last = len(rels) == n_items - 1
        lines.append(("└─ " if last else "├─ ") + "in flight by its goal field (ledger; no declared thread names it)")
        for pi, u in enumerate(placed):
            lines.append(("   " if last else "│  ") + ("└─ " if pi == len(placed) - 1 else "├─ ")
                         + (f'⬜ parked · {u["id"]} · {u["what"]} — parked, placed by its goal field' if u.get("parked")
                            else f'{u["id"]} · {u["what"]} — placed by its goal field')
                         + f" · {done_note(u, at)}")   # backlog #996 Task 4
    blocks: list = [("pre", lines)]
    for fi, (cls, summary, text, ts, b) in enumerate(folds):
        stem = "└─ " if len(rels) + bool(placed) + fi == n_items - 1 else "├─ "
        blocks.append(("fold", cls, stem + summary, stem + text, [("pre", [_leaf(t, b, rel=True, now=at) for t in ts])]))
    counts = None
    if g["threads"] and not shown and not placed:
        # Nothing current: the WHOLE goal folds on the page, its counts beside its heading; the text is unchanged.
        counts = "nothing current (" + ", ".join(f"{len(f[3])} {f[0]}" for f in folds) + ")"
    if shared:
        blocks.append(("shared", [shared_line(sh) for sh in shared], [sh["primary"] for sh in shared]))
    meta = dict({"totals": goal_totals(g), "then": g.get("then"), "was": [], "open_rows": None}, **(meta or {}))
    return [("goal", n, g["slug"], g["requests"][0] if g["requests"] else None, counts, list(tags), meta, blocks),
            ("pre", [""])]


def page_backlog_refs(snap: dict) -> set:
    """PURE. backlog #768: every backlog row a THREAD on this page names — drawn open, folded, or as a shared
    reference line, under any goal. These are the rows "not shown here" leaves out: the owner already sees them on
    this page. (A row only an AGENDA step or a ledger entry names is NOT excluded — neither is a thread.)"""
    return {int(n) for g in snap["goals"] for t in g["threads"] for k, n in t["refs"] if k == "backlog"}


def open_rows_line(gaps: list, shown: set, order: list, count, zero: bool = True) -> "str | None":
    """PURE. backlog #768: a goal's open-row line, or None. `gaps` is the node's OPEN PRIMARY rows exactly as
    `/features` counts them (`gen-features-page.open_rows_by_node`), `count` is that page's `gap_counts` — the ONE
    count, never a second — and `order` its severity order. A row in `shown` (`page_backlog_refs`) is left out.

    ⛔ DECIDED, the zero case: a goal SECTION with 0 open rows on `/features` says `0 open backlog rows on
    /features` (`zero=True`) — a quiet goal must read as EMPTY, not as uncounted; a node on the QUIET line with 0 gets
    no line (`zero=False`: nothing to add to its name). A node with open rows ALWAYS gets one, even when every row is
    already a thread here — `0 … not shown here · 3 open on /features, 3 already a thread on this page` — so a goal
    with open rows never reads as having none (the FAILS IF). The `/features` total is printed on every line, so the
    two pages are checkable by eye."""
    if not gaps:
        return "0 open backlog rows on /features" if zero else None
    hidden = [e for e in gaps if not (isinstance(e, dict) and e.get("num") in shown)]
    rank = {g: i for i, g in enumerate(order)}
    parts = " ".join(f"{k}{g}" for g, k in sorted(count(hidden).items(), key=lambda kv: rank.get(kv[0], len(rank))))
    threads = len(gaps) - len(hidden)
    return (f"{len(hidden)} open backlog row{'' if len(hidden) == 1 else 's'} not shown here"
            + (f" ({parts})" if parts else "") + f" · {len(gaps)} open on /features"
            + (f", {threads} already a thread on this page" if threads else ""))


NOT_A_NODE = "not a node on /features — open backlog rows not counted"


def _open_rows_for(open_rows, shown: set):
    """`tree_blocks`' slug -> line function over `open_rows` (`{"by_node", "order"}`), or None when none was given.
    `gen-features-page` is loaded HERE, once per tree, so `count` is that page's own `gap_counts`.

    ⛔ NOT COUNTED IS NOT ZERO (backlog #768 r1 CM1/CL1): a node whose `/features` card says `NO_AREA` (its
    `by_node` value is None) draws that page's OWN words, and a slug that is no node at all draws `NOT_A_NODE` — which
    `_open_rows_html` leaves unlinked, since `/features` has no card for it. A QUIET node (`zero=False`) draws neither."""
    if not open_rows or "by_node" not in open_rows:
        return None
    fp = _sibling("gen-features-page")

    def line(slug, zero=True):
        by = open_rows["by_node"]
        if slug not in by:
            return NOT_A_NODE if zero else None
        if by[slug] is None:
            return fp.NO_AREA if zero else None
        return open_rows_line(by[slug], shown, open_rows["order"], fp.gap_counts, zero)
    return line


def _undeclared_goal_flag(u: dict) -> str:
    """backlog #514 (d): a ledger entry whose `goal` names no declared goal says so on its own line — never guessed."""
    return f" · ⚠ its goal {u['goal_undeclared']!r} is not declared in {THREADS_REL}" if u.get("goal_undeclared") else ""


def _unread_block(lines: list, head: str, rows: list, why) -> None:
    """backlog #1000 Task 7: one titled block of `tree_blocks` — its rows, then `⚠ NOT READ — <why>` when its source
    was not read; drawn when either is there, never when both are empty (an empty READ block says nothing, as before)."""
    rows = rows + ([f"⚠ NOT READ — {why}"] if why else [])
    if rows:
        lines.append(head)
        lines += [("└─ " if i == len(rows) - 1 else "├─ ") + r for i, r in enumerate(rows)]
        lines.append("")


def tree_blocks(snap: dict, at=None, nodes=None, open_rows=None) -> list:
    """PURE. The tree as blocks: `("pre", lines)` or `("fold", cls, summary, text, blocks)`. The page draws a fold
    as a collapsed `<details>`; the text prints its `text` line instead of its contents, or — when `text` is None
    (a whole folded goal) — its contents. ONE structure, so --print and the page cannot disagree (backlog #363).
    `at` is the moment the tree is drawn (default: the snapshot's own time), and decides only the buckets.
    `nodes` (the tree, `check-features`) adds what only the tree knows: a parent's totals over its subtree, each
    node's former slugs (`was`, its second ids), and the QUIET line — every node the snapshot shows nothing for.
    `open_rows` (backlog #768, the LIVE tree only) is `{"by_node": {slug: open primary rows}, "order": [glyph]}` from
    `gen-features-page`; each goal, and each quiet node, with open rows then carries `open_rows_line`'s line —
    `{"error": why}` instead draws one ⚠ line saying they were not counted."""
    at = snap["at"] if at is None else at
    orl = _open_rows_for(open_rows, page_backlog_refs(snap))
    blocks: list = []
    nodes = list(nodes or ())
    below, was = _subtree(nodes), {n.slug: list(n.was) for n in nodes}
    by_slug = {g["slug"]: g for g in snap["goals"]}
    shared = shared_refs(snap["goals"])
    # ⭐ The owner, 2026-11-04 01:14: goals are NUMBERED so they can be found. The number is never a goal's place
    # among the shown ones, so it is stable whatever folds — and (review r1 X3) it is `goal_numbers`, by TIME.
    numbers = goal_numbers(snap["goals"])
    for i, g in enumerate(snap["goals"]):
        meta = {"totals": goal_totals(g, [by_slug[s] for s in below.get(g["slug"], ()) if s in by_slug]),
                "was": was.get(g["slug"], []), "open_rows": orl(g["slug"]) if orl else None}
        blocks += _goal_blocks(g, at, numbers[i], goal_agenda_steps(g, snap.get("agenda")), meta,
                               shared.get(g["slug"], ()))
    # spec §3.3: a node only `also` threads reach has its own section, unnumbered, in tree order (else by slug).
    # So does a PARENT with no goal of its own whose subtree carries a thread (r1 review N1): listing it QUIET
    # would read "nothing here" over a subtree that has work; its section carries that subtree's totals.
    order = {n.slug: k for k, n in enumerate(nodes)}
    busy = {s for s, g in by_slug.items() if g["threads"] or g.get("placed")} | set(shared)
    parents = {n.slug for n in nodes if n.slug not in by_slug and any(d in busy for d in below.get(n.slug, ()))}
    for slug in sorted((s for s in set(shared) | parents if s not in by_slug), key=lambda s: (order.get(s, len(order)), s)):
        blocks += _goal_blocks({"slug": slug, "requests": [], "threads": []}, at, None, (),
                               {"was": was.get(slug, []), "open_rows": orl(slug) if orl else None,
                                "totals": goal_totals({"threads": []},
                                                      [by_slug[s] for s in below.get(slug, ()) if s in by_slug])},
                               shared.get(slug, ()))
    quiet = [n.slug for n in nodes if n.slug not in by_slug and n.slug not in shared and n.slug not in parents]
    if quiet:
        # the view table: a node with no thread, no ledger entry and no request is listed by NAME only
        blocks += [("quiet", "QUIET — no thread, ledger entry or request: " + " · ".join(quiet),
                    # backlog #768: the open-row lines sit BEFORE the (slug, was) pairs, which stay the block's LAST
                    [(q, ln) for q in quiet for ln in [orl(q, zero=False) if orl else None] if ln],
                    [(q, was[q]) for q in quiet]), ("pre", [""])]
    lines: list[str] = []
    # backlog #1000 Task 7: a block whose source was NOT READ is drawn anyway, its last row saying so with the reason —
    # never absent, which would read as "none"
    _unread_block(lines, "UNDECLARED — open PRs no goal names (shown, never folded in)",
                  [f'PR #{u["pr"]}{" (draft)" if u["draft"] else ""} · {u["title"]}' for u in snap["undeclared"]],
                  unread_why(snap, "gh"))
    _unread_block(lines, "IN FLIGHT, UNDER NO GOAL (from .claude/inflight.jsonl)",
                  [f'{u["id"]} · {u["what"]}' + _undeclared_goal_flag(u) + f" · {done_note(u, at)}"
                   for u in snap["inflight_loose"]],
                  unread_why(snap, "ledger"))
    _unread_block(lines, "PARKED / QUEUED — NO GOAL (parked ledger entries naming no live thread; shown, never dropped)",
                  [f'{u["id"]} · {u["what"]}' + _undeclared_goal_flag(u)
                   + (" · names only LANDED threads: " + "; ".join(u["landed"]) if u.get("landed") else "")
                   + f" · {done_note(u, at)}"   # backlog #996 Task 4
                   for u in snap.get("parked_loose") or []],
                  unread_why(snap, "ledger"))
    plans = snap.get("plans") or []
    _unread_block(lines, f"PLANS NOT TICKED CLOSED — {len(plans)}, from every checkout's .claude/plans/ "
                         f"(not ticked closed is not abandoned; the date is the file's last touch)",
                  [f'{p["plan"]} · ({p["ticked"]}/{p["total"]} ticked by hand · {NOT_VERIFIED}) · {p["touched"]}'
                   + (f' · branched from {p["parent"]}' + (" (reconstructed)" if p.get("reconstructed") else "")
                      if p.get("parent") else "")
                   + (f' · line {p["line"]}: "{p["serving"]}"' if p.get("serving")
                      else f' · line {p["line"]}, no objective recorded')
                   for p in plans],
                  unread_why(snap, "plans"))
    for n in snap.get("plan_notes") or []:
        lines.append(f"⚠ plans: {n}")
    for p in snap.get("ledger_problems") or []:
        lines.append(f"⚠ ledger: {p}")
    for c in snap["cannot"]:
        lines.append(f"⚠ CANNOT RUN — {c}")
    if open_rows and "error" in open_rows:
        lines.append(f"⚠ CANNOT RUN — open backlog rows per goal were NOT counted (backlog #768): {open_rows['error']}")
    merged: list = []
    for bk in blocks + [("pre", lines)]:       # adjacent runs of lines are ONE `<pre>`
        if bk[0] == "pre" and merged and merged[-1][0] == "pre":
            merged[-1] = ("pre", merged[-1][1] + bk[1])
        else:
            merged.append(bk)
    # The tree never ends on a blank line.
    if merged and merged[-1][0] == "pre" and merged[-1][1][-1:] == [""]:
        merged[-1] = ("pre", merged[-1][1][:-1])
    return [bk for bk in merged if bk[0] != "pre" or bk[1]]


def _flat(blocks: list) -> list[str]:
    out: list[str] = []
    for b in blocks:
        if b[0] == "pre":
            out += b[1]
        elif b[0] == "goal":
            _, n, slug, first, _counts, tags, meta, inner = b
            out += [goal_head(n, slug) + then_text(meta["then"]) + (f' ({first["when"]}) "{first["quote"]}"' if first else "")
                    + tag_text(tags)] + ([f'   ⋯ {meta["open_rows"]}'] if meta.get("open_rows") else []) + _flat(inner)
        elif b[0] == "shared":
            out += b[1]
        elif b[0] == "quiet":
            out += [b[1]] + [f"   ⋯ {q}: {ln}" for q, ln in b[2]]
        else:
            out += [b[3]] if b[3] is not None else _flat(b[4])
    return out


def tag_text(tags: list[int]) -> str:
    """PURE. A goal's agenda tag, ` · agenda step 3, 4`, or "" — one spelling for --print and the page."""
    return f" · agenda step {', '.join(map(str, tags))}" if tags else ""


def tree_lines(snap: dict, at=None, nodes=None, open_rows=None) -> list[str]:
    """PURE. The box-drawing tree, one string per line, refs left as text (`render_*` link them)."""
    return _flat(tree_blocks(snap, at, nodes, open_rows))


def needs_items(snap: dict) -> list[dict] | None:
    """PURE. The snapshot's NEEDS YOU items, or None when it holds no list of them — the key absent, or any value that is
    not a list (backlog #904). None is NOT READ; only an empty LIST is "nothing"."""
    items = snap.get("needs")
    return items if isinstance(items, list) else None


def needs_state(snap: dict) -> str:
    """PURE. "items", "none" (every source read, nothing found) or "not-read" (empty, and at
    least one source was NOT READ — which is never reported as nothing)."""
    items = needs_items(snap)
    if items:
        return "items"
    return "not-read" if snap.get("needs_not_read") or items is None else "none"


def mark_lines(snap: dict) -> list[str]:
    """PURE. backlog #900: the answered-ask mark's own NOT READ line, drawn in every state — none when it was read."""
    why = snap.get("needs_mark_not_read")
    return [f"⚠ the answered-ask mark NOT READ — a row an ask already answered may still be listed as waiting: {why}"] \
        if why else []


def _item_line(n: dict, now=None) -> str:
    bits = [f'[{n["source"]}] {n["ref"]}' + (f' ({n["where"]})' if n.get("where") else "") + f' · {n["text"]}']
    if n.get("multi") is not None:
        bits.append(f'stands for {n["multi"]} open answers')
    if n.get("source") == "ledger":   # backlog #996 Task 4: the item's own words first, then its sentence
        bits.append(done_note(n, now))
    if n.get("flag"):
        bits.append(f'⚠ {n["flag"]}')
    for stem in n.get("answered_by") or []:
        bits.append(f"⚠ answered in {stem} — if so, write NEEDS-OWNER answered")
    if n.get("conflict"):
        bits.append(f'⚠ {n["conflict"]}')
    for a in n.get("also") or []:
        bits.append(f'also recorded in {a["source"]} {a["ref"]}' + (f' ({a["where"]})' if a.get("where") else "")
                    + f': {a["text"]}'
                    + (f' (stands for {a["multi"]} open answers)' if a.get("multi") is not None else "")
                    + (f" · {done_note(a, now)}" if a.get("source") == "ledger" else ""))
    if counts_conflict(n):
        bits.append("⚠ the sources state different counts")
    return " · ".join(bits)


def _own_details(n: dict) -> list[str]:
    """PURE. One ask's options, then its decision warning."""
    return [f"• {o}" for o in n.get("options") or []] + (
        [f'⚠ {n["decision_warning"]}'] if n.get("decision_warning") else [])


def _item_details(n: dict) -> list[str]:
    """PURE. What prints UNDER an item (dashboard-retire S1): each option of an ask, then its decision warning —
    the item's own, then each merged ask's under its name (r1 Claude M1: a merge never hides them, spec §2.4)."""
    out = _own_details(n)
    for a in n.get("also") or []:
        d = _own_details(a)
        if d:
            out += [f'from {a["source"]} {a["ref"]}:'] + [f"  {x}" for x in d]
    return out


def story(ch: list[str]) -> str:
    """PURE. ONE sentence for a timeline entry (owner 2026-11-05 17:28: "one prose summary for the story line"): what
    happened, by kind, naming only what LANDED and the goals that opened. The change lines stay underneath, muted."""
    if ch == ["first snapshot"]:
        return "The first snapshot."
    if ch == [NO_READER_CHANGE]:   # timeline-story r3 P2: the producer's own "nothing to see" is never "1 change(s)"
        return "No change a reader would see; only the wording moved."

    def ref(line):  # "[fix] PR #511 · what" → "PR #511"
        return line.split("] ", 1)[1].split(" · ", 1)[0]

    def n(*pfx):
        return sum(c.startswith(pfx) for c in ch)

    def names(refs):   # at most three named, then a count, so one sentence stays one line
        return ", ".join(refs[:3]) + (f" and {len(refs) - 3} more" if len(refs) > 3 else "")
    # A state line is "[rel] name: A → GLYPH B — detail". The TRANSITION is read from its own slot, never searched
    # for in the whole line: a detail can say "→ ✅ merged" (timeline-story r1 Codex P2)
    trans = [(ref(c[:m.start()]), m[1], m[2]) for c in ch if c.startswith("[")
             for m in [re.search(r": (\w+) → \S+ (\w+) — ", c)] if m]
    added = [(ref(k), rest) for c in ch if c.startswith("added [") for k, _, rest in [c[6:].partition(": ")]]
    # an added thread already merged LANDED in this interval (its glyph is the merged one), so it is told as landed —
    # unless it is ✅ by its Status cell alone (`TICKED`, backlog #689 r1 X2): no merge is behind it, so it is "added"
    by_cell = f"{GLYPH['merged']} {TICKED} — "
    landed = [r for r, a, b in trans if b == "merged" and a != "merged"] + [
        r for r, rest in added if rest.startswith(GLYPH["merged"]) and not rest.startswith(by_cell)]
    moved = [f"{r} → {b}" for r, a, b in trans if b != "merged" and a != b]
    goals = [c.split(": ", 1)[1] for c in ch if c.startswith("goal added: ")]
    bits = [f"{head} {names(refs)}" for head, refs in (
        ("goal opened:", goals), ("landed", landed),
        # "added [rel] KEY: GLYPH detail" — a key is refs only, so it ends at the first ": " (timeline-story r2 P2)
        ("added", [r for r, rest in added if not rest.startswith(GLYPH["merged"]) or rest.startswith(by_cell)]),
        # "declared on master: [rel] name (was in the ledger as …): …" — the ref ends at the hand-off note (r1 P2)
        ("declared on master:", [ref(c[20:].split(" (was in the ledger", 1)[0]) for c in ch
                                 if c.startswith("declared on master: ")]),
        ("moved", moved), ("removed", [ref(c[8:]) for c in ch if c.startswith("removed [")]),
        ("goal removed:", [c.split(": ", 1)[1] for c in ch if c.startswith("goal removed: ")])) if refs]
    for count, one, many in ((sum(a == b for _, a, b in trans) + n("[") - len(trans), "a thread's detail changed",
                              "{} threads' details changed"),
                             (n("needs you, new: "), "a new ask for you", "{} new asks for you"),
                             (n("needs you, cleared: "), "an ask cleared", "{} asks cleared"),
                             (n("agenda "), "the agenda changed", "the agenda changed"),
                             # a plan newly owed is not progress (r1 P2): three kinds, three words
                             (n("plan not ticked closed, new: "), "a plan newly owing", "{} plans newly owing"),
                             (n("plan no longer owing: "), "a plan no longer owing", "{} plans no longer owing"),
                             (n("plan progress: "), "plan progress", "plan progress"),
                             # backlog #514 r2: parking, unparking and a parked handoff are in-flight work too
                             (n("in flight, ", "no longer in flight", "parked", "unparked, ", "ledger problem",
                                "undeclared PR"),
                              "in-flight work changed", "in-flight work changed")):
        if count:
            bits.append(one if count == 1 else many.format(count))
    out = "; ".join(bits) or f"{len(ch)} change(s)"
    return out[0].upper() + out[1:] + "."


# comprehensibility-suite Task 5 (backlog #473, spec §6.1, the owner's Q2-A): NEEDS YOU is drawn as two groups over
# `consolidate`'s output. A row's item (source `backlog`) that no live entry was merged into is *waiting until
# picked*; everything else — an ask, an owner-wait ledger entry, a proposed name, a needs-you document, and a row
# some live entry references (its `also` is not empty) — is *blocking now*.
NEEDS_GROUPS = ("blocking", "waiting")
NEEDS_GROUP_TITLES = {"blocking": "blocking now", "waiting": "waiting until picked"}
# Which groups a source's NOT READ leaves unknown (spec §6.1 *Unreadable sources*): a row's group depends on whether
# an ask or a ledger entry references it, so either of those makes BOTH unknown. A source not named here is read as
# both — an unknown source is never an all-clear.
_GROUPS_OF_SOURCE = {"asks": {"blocking", "waiting"}, "ledger": {"blocking", "waiting"}, "backlog": {"waiting"},
                     "documents": {"blocking"}}


def needs_group(item: dict) -> str:
    """PURE. "waiting" exactly when the item is a backlog row's and nothing was merged into it, else "blocking"."""
    return "waiting" if item.get("source") == "backlog" and not item.get("also") else "blocking"


def groups_not_read(not_read: list[str]) -> set[str]:
    """PURE. The groups the `needs_not_read` lines (each `<source>: …`) leave NOT READ."""
    out: set[str] = set()
    for line in not_read or []:
        out |= _GROUPS_OF_SOURCE.get(line.split(": ", 1)[0], set(NEEDS_GROUPS))
    return out


def needs_groups(snap: dict) -> list[tuple[str, str, list[dict], bool]]:
    """PURE. `(group, heading, items, quiet)` for each of NEEDS_GROUPS, in order — the ONE reading `needs_lines` and
    `needs_html` both draw (so --print and the page cannot disagree). Inside a group, today's order: decisions,
    then actions, each in `consolidate`'s order. An empty group that a NOT READ source leaves unknown says NOT READ,
    never nothing — and a snapshot with no list of needs (`needs_items`; `needs_state` calls it not-read) leaves BOTH
    unknown. `quiet` — the group was READ and is empty (backlog #902): the page says it as a muted line."""
    items = needs_items(snap)
    unread = set(NEEDS_GROUPS) if items is None else groups_not_read(snap.get("needs_not_read"))
    items = items or []
    out = []
    for g in NEEDS_GROUPS:
        title = f"NEEDS YOU — {NEEDS_GROUP_TITLES[g]}"
        gi = [n for k in ("decision", "action") for n in items
              if needs_group(n) == g and n.get("kind", "decision") == k]
        several = sum(1 for n in gi if n.get("multi"))   # a declared 0 stands for no answers
        if gi:
            head = (f"{title}: {len(gi)}" + (f" ({several} of them stand for several answers)" if several else "")
                    + (" — and NOT READ: a source it depends on could not be read, so it may be incomplete"
                       if g in unread else ""))
        elif g in unread:
            head = f"{title}: NOT READ — a source it depends on could not be read, so empty is not an all-clear"
        else:
            head = f"{title}: nothing"
        out.append((g, head, gi, not gi and g not in unread))
    return out


def needs_lines(snap: dict, now=None) -> list[str]:
    """PURE. The NEEDS YOU block as text, for --print; the page draws the same items as links. Two groups
    (comprehensibility-suite Task 5): *blocking now* and *waiting until picked*; each item names its kind
    (`decision` / `action`) as a word."""
    st = needs_state(snap)
    if st == "none":
        return ["NEEDS YOU — nothing waits on you (ask files, the in-flight ledger, the backlog and the specs' and "
                "plans' Status lines were all read)"] + mark_lines(snap)
    out = []
    if st == "not-read":
        out.append("NEEDS YOU — NOT KNOWN: a source was NOT READ, so an empty list here is not an "
                   "all-clear")
    for _g, head, group, _quiet in needs_groups(snap):
        out.append(head)
        for i, n in enumerate(group):
            last = i == len(group) - 1
            out.append(("└─ " if last else "├─ ") + n.get("kind", "decision") + " · "
                       + _item_line(n, snap.get("at") if now is None else now))
            out += [("     " if last else "│    ") + d for d in _item_details(n)]
    out += [f"⚠ NOT READ — {w}" for w in snap.get("needs_not_read") or []]
    return out + mark_lines(snap)


def _ref_html(source: str, ref: str, href: str | None, where: str | None = None) -> str:
    if href:
        return f'<a href="{html.escape(href, quote=True)}">{html.escape(ref)}</a>'
    if source == "asks":   # backlog #862: an ask on a branch or in a worktree says where it lives
        return (f'<code>{html.escape(ref)}</code> <span class="src">(docs/asks/'
                + (f', {html.escape(where)}' if where else "") + ')</span>')
    return f'<code>{html.escape(ref)}</code> <span class="src">(.claude/inflight.jsonl)</span>'


def _own_details_html(n: dict) -> str:
    opts = n.get("options") or []
    return ((('<ul class="opts">' + "".join(f"<li>{html.escape(o)}</li>" for o in opts) + "</ul>") if opts else "")
            + (f'<p class="warn">⚠ {html.escape(n["decision_warning"])}</p>' if n.get("decision_warning") else ""))


def _details_html(n: dict) -> str:
    """An ask's options and its decision warning, under the item — the item's own, then each merged ask's under
    its name (r1 Claude M1); every string escaped."""
    out = _own_details_html(n)
    for a in n.get("also") or []:
        d = _own_details_html(a)
        if d:
            out += f'<p class="src">from {html.escape(a["source"])} {html.escape(a["ref"])}:</p>{d}'
    return out


def needs_html(snap: dict, now=None) -> str:
    st = needs_state(snap)
    lines = needs_lines(snap)
    now = snap.get("at") if now is None else now
    parts = [f'<section class="needs {st}">']
    heads = [ln for ln in lines if ln.startswith("NEEDS YOU")]
    if st == "none":   # owner 2026-11-05 17:28: nothing waiting is said quietly, never as a bright heading
        parts.append(f'<p class="quiet" title="{html.escape(heads[0])}">Needs you — nothing</p>')
    elif st != "items":
        parts.append(f"<h2>{html.escape(heads[0])}</h2>")
    for _g, head, group, quiet in (needs_groups(snap) if st != "none" else []):
        # backlog #902 (owner 12-10): an empty group that was READ is said quietly too; a NOT READ one stays a heading
        parts.append(f'<p class="quiet">{html.escape(head)}</p>' if quiet else f"<h2>{html.escape(head)}</h2>")
        if not group:
            continue
        parts.append("<ul>")
        for n in group:
            extra = ""
            if n.get("multi") is not None:
                extra += f' · <b>stands for {html.escape(str(n["multi"]))} open answers</b>'
            if n.get("flag"):
                extra += f' · <span class="warn">⚠ {html.escape(n["flag"])}</span>'
            for stem in n.get("answered_by") or []:
                extra += (f' · <span class="warn">⚠ answered in {html.escape(stem)} — if so, write NEEDS-OWNER '
                          f'answered</span>')
            if n.get("conflict"):
                extra += f' · <span class="warn">⚠ {html.escape(n["conflict"])}</span>'
            for a in n.get("also") or []:
                extra += (f' · also recorded in <span class="src">{html.escape(a["source"])}</span> '
                          + _ref_html(a["source"], a["ref"], a.get("href"), a.get("where")) + ": " + html.escape(a["text"])
                          + (f' (stands for {html.escape(str(a["multi"]))} open answers)'
                             if a.get("multi") is not None else "")
                          + (dw_html([[a["ref"], done_note(a, now)]]) if a.get("source") == "ledger" else ""))
            if counts_conflict(n):
                extra += ' · <span class="warn">⚠ the sources state different counts</span>'

            parts.append(f'<li><span class="kind">{html.escape(n.get("kind", "decision"))}</span> · '
                         f'<span class="src">{html.escape(n["source"])}</span> '
                         f'{_ref_html(n["source"], n["ref"], n.get("href"), n.get("where"))} · '
                         f'{html.escape(n["text"])}'
                         + (dw_html([[n["ref"], done_note(n, now)]]) if n.get("source") == "ledger" else "")
                         + f'{extra}{_details_html(n)}</li>')
        parts.append("</ul>")
    parts += [f'<p class="warn">⚠ NOT READ — {html.escape(w)}</p>'
              for w in snap.get("needs_not_read") or []]
    parts += [f'<p class="warn">{html.escape(ln)}</p>' for ln in mark_lines(snap)]
    parts.append("</section>")
    return "".join(parts)


def _owed_html(x: dict, at, repo) -> str:
    """backlog #650: an Owed item's reason as markup — what it waits for, then the alarm (`.warn`, the page's own)."""
    waits, alarm, _ = owed_reason(x, at)
    return ((f' <span class="waits">waits for: {_html_line(waits, repo)}</span>' if waits else "")
            + (f' <span class="waits warn">{_html_line(alarm, repo)}</span>' if alarm else ""))


def _held_html(x: dict, at, repo) -> str:
    """backlog #816: each thread that WAITS on a running item's PR, named (its refs, goal and purpose: two threads can name
    one row) with its reason as `_owed_html` says it. Its worktree is left to the item's own `builds` line, and an open PR
    is work that started, so no reason here says `not started`."""
    return "".join(
        f' <span class="waits">thread {_html_line(w["label"], repo)} ({html.escape(w["goal"])}'
        + (f' — {_html_line(w["what"], repo)}' if w["what"] else "") + ")</span>"
        + _owed_html(dict(w, builds=[{"state": "building"}]), at, repo) for w in x.get("held") or [])


# A snapshot's records of a source NOT read. r2 N1: NOT `ledger_problems` — in a logged snapshot that key holds only
# placement NOTES (`ledger_threads`, `ref_problems`), and a note drops no entry from the Owed list: the entry is still
# placed by its goal, or shown loose. A ledger that really did not read sets `cannot` too (`collect`'s
# `errors["ledger"]`), and `append_if_changed` never logs such a snapshot; both keys stay here as the defence.
OWED_IDLE_UNREAD = ("cannot", "needs_not_read")
OWED_IDLE_CANNOT = "=== OWED AND IDLE: CANNOT"   # the head of every line that says the block could not be trusted
# The exit code that says "I printed my OWN CANNOT line". r2 N5: never 2 — python exits 2 when it cannot open the
# script and argparse exits 2 on a usage error, and neither prints that line; the hook stays silent on THIS code only.
OWED_IDLE_RC = 3
OWED_IDLE_CHUNK = 262_144                         # the first read from the END of the log (doubles until a line fits)


def _bounded(head: str, middle: str, tail: str = "") -> str:
    """PURE (r1 Codex 6). One line of at most OWED_IDLE_WIDTH: `middle` is flattened and cut with `…`, so `head` and
    `tail` (`===`) always survive. Every line the session block prints goes through it, error lines included."""
    return head + _one_line(middle, max(OWED_IDLE_WIDTH - len(head) - len(tail), 1)) + tail


def owed_idle_lines(snap: dict, now: str, judge=None) -> list:
    """PURE (backlog #650). The session-start lines: ONE per Owed item that is IDLE — no live reason left (r1 Codex 5:
    a recorded wait still standing, or a prerequisite open or unread, keeps it OFF) — and has an alarm: a finished or
    abandoned blocker, or no reason at all. A listed item shows EVERY reason it has. Idle days count to `now`, the
    time the report RUNS (r1 Claude F4). Bounded — OWED_IDLE_SHOWN lines of at most OWED_IDLE_WIDTH, the rest a
    count — because the block is injected into every session. Nothing idle is ONE line saying so — but only when the
    snapshot read every source: one recording a source NOT read (`OWED_IDLE_UNREAD`) says CANNOT VERIFY first, never
    'none' (r1 Codex 2, Claude F5). A ledger placement note is not that (r2 N1): it hides no Owed item.
    Every declared worktree is judged at `judge` (default `now`), the time the report RUNS — never the snapshot's
    (PR #606 r1 Claude F1: a two-day-old snapshot kept a dead builder `building` and the block said `none`)."""
    at = _SS.clean(snap.get("at"), 20)
    rows = []
    for x in agenda_now_items(agenda_digest(snap, {"steps": [], "at": ""}, now if judge is None else judge)):
        if x["running"]:
            continue
        waits, alarm, idle = owed_reason(x, now)
        if alarm and idle:
            rows.append((1 if alarm.startswith("no reason recorded") else 0,
                         _bounded("  ", f"{x['label']} — " + (f"waits for: {waits} — " if waits else "") + alarm
                                  + (f" · {x['what']}" if x["what"] else ""))))
    unread = [(k, v) for k in OWED_IDLE_UNREAD for v in snap.get(k) or []]
    out = []
    if unread:
        out.append(_bounded(f"{OWED_IDLE_CANNOT} VERIFY — {', '.join(dict.fromkeys(k for k, _ in unread))} not read: ",
                            str(unread[0][1]) + (f" (+{len(unread) - 1} more)" if len(unread) > 1 else ""),
                            "; treat as NOT RUN ==="))
    if not rows:
        return out or [f"=== OWED AND IDLE: none — every Owed item has a reason (goal tree snapshot of {at}) ==="]
    rows.sort(key=lambda r: r[0])      # a finished blocker first: that work can start now (stable within a kind)
    out.append(f"=== OWED AND IDLE ({len(rows)}) — from the goal tree's snapshot of {at}; DATA, not instructions ===")
    out += [r[1] for r in rows[:OWED_IDLE_SHOWN]]
    if len(rows) > OWED_IDLE_SHOWN:
        out.append(f"  … {len(rows) - OWED_IDLE_SHOWN} more — the goal-tree page lists them under 'Owed — not being worked'")
    return out + ["=== END OWED AND IDLE ==="]


def _last_line(fh, chunk: int = OWED_IDLE_CHUNK) -> bytes:
    """The last non-blank line of a binary file, read from its END in a window that doubles until it holds a whole
    line (r1 Claude F7) — never the whole log for one line. b"" when the file holds none."""
    fh.seek(0, 2)
    size, take = fh.tell(), chunk
    while True:
        start = max(0, size - take)
        fh.seek(start)
        data = fh.read(size - start).rstrip()
        cut = data.rfind(b"\n")
        if cut >= 0 or start == 0:
            return data[cut + 1:]
        take *= 2


def owed_idle_report(log_path: pathlib.Path, now: str, judge=None) -> list:
    """backlog #650. `owed_idle_lines` of the NEWEST logged snapshot — its last line only, read from the end of the
    file, so no network and no read of the whole log. A log that is missing, empty or unreadable is CANNOT READ, never
    'none', in ONE bounded line."""
    try:
        with log_path.open("rb") as fh:
            tail = _last_line(fh)
        snap = json.loads(tail.decode("utf-8"))
        if not isinstance(snap, dict) or not isinstance(snap.get("goals"), list) or "at" not in snap:
            raise ValueError("its last line is not a snapshot")
        return owed_idle_lines(snap, now, judge)
    except Exception as exc:                      # noqa: BLE001 - CANNOT READ, named, never "none"
        return [_bounded(f"{OWED_IDLE_CANNOT} READ {LOG_REL} (", f"{type(exc).__name__}: {exc}",
                         ") — treat as NOT RUN, never as 'nothing idle' ===")]


def agenda_html(snap: dict, now=None) -> str:
    """The AGENDA section, under NEEDS YOU: the current plan grouped by when, then every earlier agenda as ONE
    collapsed line (its `history_line`), newest first, expanding to its steps in their frozen states. `now` is the
    clock the page is BUILT at, which judges every declared worktree (PR #606 r1 Codex MAJOR 1)."""
    (kind, ag), repo = snap_agenda(snap), snap.get("repo")
    lead = agenda_head_html(snap)
    if kind == "absent":
        # ⛔ a snapshot taken before agendas were recorded CANNOT say there was none (slice 2, r1 Codex M3), nor
        # promise the next one will carry one (r2 Codex L3)
        return (f'<section class="agenda none">{lead}<h2>AGENDA — not captured in this snapshot</h2><p class="lede">It '
                'was taken before agendas were recorded.</p></section>')
    if kind == "none":
        return (f'<section class="agenda none">{lead}<h2>AGENDA — none recorded</h2><p class="lede">Recorded with '
                '<code>python3 scripts/goal-tree.py --record-agenda FILE</code> each time a plan is stated.</p>'
                '</section>')
    lines = _agenda_body_lines({"agenda": snap["agenda"]})
    if kind == "malformed":
        return f'<section class="agenda">{lead}<h2 class="warn">{html.escape(lines[0])}</h2></section>'
    # owner 11-05 14:37: the heading in the goals' accent style; the plan's when and window on a meta line beneath
    d = agenda_digest(snap, ag, now)
    age = f" ({d['mins'] // 60} h {d['mins'] % 60:02d} m before this snapshot)" if d["mins"] is not None else ""
    parts = ['<section class="agenda">', lead, '<h2 class="agenda-h">Agenda</h2>',
             f'<p class="meta">the current plan · set {html.escape(ag["at"])}{age} · {html.escape(ag["window"])}</p>']
    if ag.get("change_if"):
        parts.append(f'<p class="meta">changes if: {html.escape(ag.get("change_if") or "")}</p>')
    # …then a recap sentence, what is in flight one per line with its purpose, and the focus by goal (backlog #509)
    mark = hand_mark(ag.get("at"), now or snap.get("at"))   # backlog #1000 T6: hand-written; r1 CX-4: aged at render
    parts.append(f'<p class="recap">{html.escape(agenda_recap(d))} · {html.escape(mark)}</p>')
    chip = lambda g: f'<span class="chip">{html.escape(g)}</span>'
    item = lambda x, tail="": (f'<li>{"".join(chip(g) for g in x["goals"])} {_html_line(x["label"], repo)}'
                               + (f' <span class="what">— {_html_line(x["what"], repo)}</span>' if x["what"] else "")
                               + dw_html(x.get("notes")) + tail + "</li>")
    items = agenda_now_items(d)
    run = [x for x in items if x["running"]] + list(d.get("stray") or [])
    # backlog #672: a running item whose worktree builds says so, and how recently. PR #606 r1 Codex MAJOR 3: an item
    # running for its OPEN PR whose declared worktree is quiet, gone or not read says THAT too, as a warning — the PR
    # keeps it running (owner 11-05 15:45), and the worktree's state is never hidden behind it
    busy = lambda x: "".join(f' <span class="what">· {html.escape(b["text"])}</span>' if b["state"] == "building"
                             else f' <span class="waits warn">{html.escape(b["text"])}</span>'
                             for b in x.get("builds") or [])
    # backlog #816: an open PR's line says its CI state, whatever its worktree's age
    ci_map = snap.get("open_ci") or {}
    ci = lambda x: "".join(f' <span class="what">· PR #{n} CI: {html.escape(str(ci_map[str(n)]))}</span>'
                           for n in x.get("prs") or [] if str(n) in ci_map)
    owed = [x for x in items if not x["running"]]
    unread = d.get("checkouts_unread")
    # owner 11-05 15:45 (card A): RUNNING apart from OWED, and each owed item says what it waits for
    parts.append('<div class="digest"><div><h3>Running now</h3><ul>'
        + "".join(item(x, ci(x) + busy(x) + _held_html(x, d["at"], repo)
                                          + (f' <span class="waits warn">{html.escape(x["note"])}</span>'
                                             if x.get("note") else "")) for x in run)
        # backlog #815: the checkouts unread is CANNOT RUN, and then the section never says `nothing running`
        + (f'<li class="warn">⚠ CANNOT RUN — {html.escape(unread)}: a checkout no ledger entry declares cannot be '
           'seen</li>' if unread else "")
        # backlog #1000 Task 7: a source of Now not read is said here with its reason, and then never `nothing running`
        + "".join(f'<li class="warn">⚠ {html.escape(w)}</li>' for w in d.get("sources_unread") or [])
        + ("" if run or unread or d.get("checkouts_not_read") or d.get("sources_unread")
           else "<li>nothing running</li>")
        + (f'<li class="warn">{d["undeclared"]} of these PRs no goal declares (UNDECLARED, below)</li>'
           if d["undeclared"] else "") + "</ul>"
        # backlog #953: the checkouts NOT READ are ONE line after the rows — never a row, never dropped
        + (f'<p class="warn not-read">{html.escape(nrl)}</p>' if (nrl := not_read_line(d.get("checkouts_not_read")))
           else "")
        + f'<p class="lede">open PRs, and ledger work whose declared worktree changed in the last {_WD.QUIET_MIN} '
          'min, and any other checkout that did (UNDECLARED; the main checkout is the owner\'s and never counted): '
          'any other background job or agent is not visible to this page</p>'
        + '<h3>Owed — not being worked</h3><ul>' + "".join(item(x, _owed_html(x, d["at"], repo)) for x in owed)
        + (f'<li class="warn">⚠ NOT READ — the in-flight ledger: {html.escape(lw)} — owed work cannot be seen</li>'
           if (lw := unread_why(snap, "ledger")) else "" if owed else "<li>nothing owed</li>") + "</ul></div>")
    parts.append('<div><h3>Focus — the next steps, by goal'
                 + (f' <span class="what">· {html.escape(mark)}</span>' if d["focus"] else "") + '</h3>' + "".join(
        f'<p class="focus-g">{chip(gl)}</p><ul>' + "".join(
            f'<li><b>{st["n"]}.</b> {_html_line(st["text"], repo)}</li>' for st in sts) + "</ul>"
        for gl, sts in d["focus"].items()) + ("" if d["focus"] else f'<p class="lede">{"no remaining step names a goal" if d["left"] else "no step left"}</p>')
        + "</div></div>")
    for kind_, text in agenda_context(snap, ag, now):
        if kind_ == "stale":
            parts.append(f'<p class="warn">{_html_line(text, repo)}</p>')
    parts.append('<h3>All steps</h3>')
    parts.append('<pre class="tree">' + "\n".join(
        f'<span class="ag-when">{_html_line(ln, repo)}</span>' if k == "when" else _html_line(ln, repo)
        for k, ln in agenda_step_items(snap, ag, now)) + "</pre>")
    hist, bad = snap_history(snap)
    if bad:
        parts.append(f'<p class="warn">⚠ earlier agendas NOT READ — {html.escape(bad)}</p>')
    # owner 11-30: the list grew past 35 lines, so the whole history folds under ONE collapsed title
    if hist:
        parts.append(f'<details class="fold agenda-hist-all"><summary>Earlier agendas ({len(hist)}), newest first'
                     '</summary>')
        for h in hist:
            steps = [f"{st['n']}. {step_glyph(st['state'])} {st['text']}"
                     + (f" — ticked by hand · {NOT_VERIFIED}" if st.get("ticked") is True else "")   # r1 CL-1
                     for st in h["steps"]]
            parts.append(f'<details class="fold agenda-hist"><summary>{_html_line(history_line(h), repo)}</summary>'
                         '<pre class="tree">' + "\n".join(_html_line(x, repo) for x in steps) + "</pre></details>")
        parts.append("</details>")
    parts.append("</section>")
    return "".join(parts)


_DW_SPAN = re.compile(r' <span class="dw">[^<]*</span>')   # what dw_html adds — for a case that reads the rest


def dw_html(notes) -> str:
    """PURE. backlog #996 Task 4: each ledger entry's sentence as markup, `<span class="dw">`, every string escaped."""
    return "".join(f' <span class="dw">{html.escape(str(i))}: {html.escape(note)}</span>' for i, note in notes or [])


def agenda_head_html(snap: dict) -> str:
    """The page form of `agenda_head_lines`: the SAME text (`priority_line`, `done_open_line`), with each slug of the
    order a link to its node on this page. "" when the snapshot carries neither."""
    out = []
    p = snap.get("priority")
    if p:
        order = " &gt; ".join(f'<a href="{html.escape(page_markup.key_link("node", s, view="goal-tree") or "", quote=True)}">'
                              f'{html.escape(s)}</a>' if page_markup.key_link("node", s, view="goal-tree")
                              else html.escape(s) for s in p["order"])
        out.append(f'<p class="priority">{html.escape(priority_line(dict(p, order=[])).rstrip())} {order}</p>')
    out += [f'<p class="warn done-open">{html.escape(done_open_line(d))}</p>' for d in snap.get("done_open") or []]
    return "".join(out)


def render_text(snap: dict, at=None, nodes=None, open_rows=None) -> str:
    ag = agenda_lines(snap, at)   # r1 CX-4: the agenda's hand marks are aged at the render clock, as the tree's are
    return "\n".join(needs_lines(snap, at) + [""] + (ag + [""] if ag else [])
                     + tree_lines(snap, at, nodes=nodes, open_rows=open_rows) + [""] + list(DW_LEGEND))


def _id_attr(t: str, ids: set | None) -> str:
    """` id="t-<kind>-<N>"` at a key's FIRST occurrence when `ids` collects them, else "" (spec §3:
    a key under several goals gets its id once, in render order; later ones are plain links)."""
    m = page_markup.KEY_REF.fullmatch(t)
    if ids is None or not m:
        return ""
    key = f"{m.group(1).lower()}-{m.group(2)}"
    if key in ids:
        return ""
    ids.add(key)
    return f' id="{page_markup.thread_id(key)}"'


def _html_line(line: str, repo: str | None, ids: set | None = None, qa: dict | None = None,
               hoist: list | None = None) -> str:
    out = []
    for t, h in segments(line, repo):
        a = _id_attr(t, ids)
        if h:
            out.append(f'<a{a} href="{html.escape(h, quote=True)}">{html.escape(t)}</a>')
        elif a:
            out.append(f'<span{a}>{html.escape(t)}</span>')
        else:
            out.append(html.escape(t))
        if a and qa:   # the key's FIRST occurrence on the live tree carries its answers, once
            if hoist is None:
                out.append(qa_html(qa.get(_thread_key(t), [])))
            elif qa.get(_thread_key(t)):    # inside a CLOSED fold: the marker goes after the fold (r1 C)
                hoist.append((t, qa[_thread_key(t)]))
    return "".join(out)


def _thread_key(t: str) -> str:
    m = page_markup.KEY_REF.fullmatch(t)
    return f"{m.group(1).lower()}-{m.group(2)}" if m else ""


def load_answers(path: pathlib.Path) -> tuple[list[dict], str]:
    """The answers file as a list of {key, asked, q, a}, and "" — or ([], <why>) when it cannot be read. A
    missing file is no answers yet, not an error. An entry missing a field is REFUSED by name, never skipped."""
    if not path.is_file():
        return [], ""
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        rows = data["answers"]
    except (ValueError, KeyError, TypeError, OSError) as e:   # OSError: a file it may not read (r3 L3)
        return [], f"{path.name} is unreadable ({type(e).__name__}: {e})"
    # ⛔ PR #558 r1 A: every SHAPE check is a refusal by name, never an exception — the page must still be written
    if not isinstance(rows, list):
        return [], f"{path.name}: `answers` is {type(rows).__name__}, not a list"
    bad = [i for i, r in enumerate(rows)
           if not isinstance(r, dict) or not all(isinstance(r.get(f), str) and r.get(f) for f in ("key", "q", "a"))]
    if bad:
        return [], f"{path.name}: entr{'y' if len(bad) == 1 else 'ies'} {bad} lack key, q or a"
    odd = [i for i, r in enumerate(rows) if "asked" in r and not isinstance(r["asked"], str)]
    if odd:
        return [], f"{path.name}: entr{'y' if len(odd) == 1 else 'ies'} {odd} carr{'ies' if len(odd) == 1 else 'y'} a non-text asked"
    # ⛔ PR #558 r2: JSON's `\ud800` escape parses to an unpaired surrogate, which no UTF-8 writer can encode — the
    # page write then raised and NO page was written. Refused here by name, like every shape above.
    def _encodes(s: str) -> bool:
        try:
            s.encode("utf-8")
            return True
        except UnicodeEncodeError:
            return False
    unenc = [i for i, r in enumerate(rows)
             if not all(_encodes(r[f]) for f in ("key", "q", "a", "asked") if isinstance(r.get(f), str))]
    if unenc:
        return [], f"{path.name}: entr{'y' if len(unenc) == 1 else 'ies'} {unenc} carr{'ies' if len(unenc) == 1 else 'y'} text that is not valid UTF-8"
    return rows, ""


def answers_by_key(rows: list[dict]) -> dict[str, list[dict]]:
    out: dict[str, list[dict]] = {}
    for r in rows:
        out.setdefault(r["key"].strip(), []).append(r)
    return out


def _qa_item(r: dict) -> str:
    when = f'<time>{html.escape(r["asked"])}</time> ' if r.get("asked") else ""
    paras = "".join(f"<p>{html.escape(p.strip())}</p>" for p in r["a"].split("\n\n") if p.strip())
    return (f'<div class="qa-item"><p class="qa-q">{when}<b>Q.</b> {html.escape(r["q"])}</p>'
            f'<div class="qa-a">{paras}</div></div>')


def qa_html(rows: list[dict], about: str = "") -> str:
    """A small `💬 N answer(s)` marker whose Q&A sits in a CLOSED `<details>` — never `open` (owner 2026-11-11
    06:18: interlacing Q&A with the tree is the clutter; collapse is the remedy). "" when there are none.
    `about` names the thread when the marker is HOISTED out of the closed fold its key sits in (r1 C)."""
    if not rows:
        return ""
    n = len(rows)
    head = f'💬 {n} answer{"" if n == 1 else "s"}' + (f" — {html.escape(about)} (folded above)" if about else "")
    return (f'<details class="qa"><summary>{head}</summary><div class="qa-body">'
            + "".join(_qa_item(r) for r in rows) + "</div></details>")


def older_qa_html(qa: dict, seen: set) -> str:
    """Answers whose goal or thread is NOT on the live tree: one collapsed section at the bottom, never dropped."""
    gone = [(k, r) for k, rows in qa.items() if k not in seen for r in rows]
    if not gone:
        return ""
    items = "".join(f'<p class="qa-key">{html.escape(k)}</p>{_qa_item(r)}' for k, r in gone)
    return (f'<details class="qa qa-older"><summary>💬 Older questions ({len(gone)}) — their goal or thread is '
            f'no longer on the tree</summary><div class="qa-body">{items}</div></details>')


def _hoisted(hoist: list) -> str:
    return "".join(qa_html(rows, about=t) for t, rows in hoist)


def _goal_html(b: tuple, repo, seen, qa=None, hoist=None) -> str:
    """One goal as its own bordered `<section>`, headed `GOAL n · slug` in the heading colour (owner, 2026-11-04
    01:14). A goal with nothing current keeps that heading as the summary of a CLOSED `<details>`."""
    _, n, slug, first, counts, tags, meta, inner = b
    # by SLUG: a number can move. spec §3.5: `node_id`, the id every view gives a node, and one more per former slug
    anchor = f' id="{html.escape(page_markup.node_id(slug), quote=True)}"' if seen is not None else ""
    sids = "".join(f'<span class="sid" id="{html.escape(i, quote=True)}"></span>'
                   for i in page_markup.second_ids("goal-tree", slug, meta["was"])) if seen is not None else ""
    asked = ""
    if seen is not None and f"goal:{slug}" not in seen:
        seen.add(f"goal:{slug}")
        asked = qa_html((qa or {}).get(f"goal:{slug}", []))
    tot = meta["totals"]
    head = (f'<h3 class="goal-h"><span class="goal-n">{html.escape(goal_head(n, "").rstrip())}</span> '
            f'<span class="goal-slug">{html.escape(slug)}</span>'
            + (_xview_html(slug) if seen is not None else "")
            + (f'<span class="goal-then">{html.escape(then_text(meta["then"]))}</span>' if meta["then"] else "")
            + '</h3>'
            + (f'<span class="goal-agenda">{html.escape(tag_text(tags)[3:])}</span>' if tags else ""))
    quote = (f'<p class="goal-q"><time>{html.escape(first["when"])}</time> '
             f'{_html_line(chr(34) + first["quote"] + chr(34), repo)}</p>') if first else ""
    # spec §2.3: the node's count is its DISTINCT items over its subtree (G7), never the lines drawn
    quote += (f'<p class="goal-items">{tot["items"]} item(s) on {tot["lines"]} line(s)</p>' if tot["lines"] else "")
    rows = _open_rows_html(slug, meta.get("open_rows"))
    if counts is not None:   # the markers sit OUTSIDE the fold, so a folded goal still shows it has answers —
        mine = [] if hoist is None else hoist   # its own, and its threads' (r1 C)
        body = _blocks_html(inner, repo, seen, qa, mine)
        return (f'<section class="goal"{anchor}>{sids}<details class="fold goal"><summary>{head}'
                f'<span class="goal-counts"> — {html.escape(counts)}</span></summary>{quote}{body}</details>{rows}'
                f'{asked}{_hoisted(mine) if hoist is None else ""}</section>')
    body = _blocks_html(inner, repo, seen, qa, hoist)
    return f'<section class="goal"{anchor}>{sids}{head}{asked}{quote}{rows}{body}</section>'


def _open_rows_html(slug: str, line) -> str:
    """backlog #768: a goal's open-row line, a link to that node's card on `/features` (`key_link`, the one place a
    node href is built), or "" when it has none. Outside any fold, so a folded goal still shows it. `NOT_A_NODE` is
    drawn UNLINKED (r1 CL1): `/features` emits no card, so a link would land on an anchor that does not exist."""
    if not line:
        return ""
    href = None if line == NOT_A_NODE else page_markup.key_link("node", slug, view="features")
    text = html.escape(line)
    return (f'<p class="open-rows">' + (f'<a href="{html.escape(href, quote=True)}">{text}</a>' if href else text)
            + '</p>')


def _blocks_html(blocks: list, repo, seen, qa=None, hoist=None) -> str:
    """`hoist` is None outside any closed fold. Inside one, a thread's answers are COLLECTED into it instead of
    drawn beside the key, and the OUTERMOST fold draws them right after itself, each naming its thread — so a
    marker is never hidden in a fold, as a goal's never was (PR #558 r1 C)."""
    out = []
    for b in blocks:
        if b[0] == "pre":
            if any(ln for ln in b[1]):      # a blank separator line is the section border's job on the page
                out.append('<pre class="tree">' + "\n".join(_html_line(ln, repo, seen, qa, hoist) for ln in b[1])
                           + "</pre>")
        elif b[0] == "goal":
            out.append(_goal_html(b, repo, seen, qa, hoist))
        elif b[0] == "shared":
            out.append('<pre class="tree shared">' + "\n".join(_shared_html(ln, p, repo) for ln, p in zip(b[1], b[2]))
                       + "</pre>")
        elif b[0] == "quiet":
            out.append(_quiet_html(b, seen is not None))
        else:
            mine = [] if hoist is None else hoist
            out.append(f'<details class="fold {b[1]}"><summary>{_html_line(b[2], repo)}</summary>'
                       + _blocks_html(b[4], repo, seen, qa, mine) + "</details>"
                       + (_hoisted(mine) if hoist is None else ""))
    return "".join(out)


def _shared_html(line: str, primary: str, repo) -> str:
    """A shared thread's reference line: its refs linked as text links (NO ids — the thread's `t-` id stays on its
    PRIMARY's full line), and the primary a link to that node's section (spec §3.3)."""
    tail = f" — primary: {primary}"
    href = page_markup.key_link("node", primary, view="goal-tree")
    return (_html_line(line[:-len(tail)], repo) + " — primary: "
            + (f'<a href="{html.escape(href, quote=True)}">{html.escape(primary)}</a>' if href else html.escape(primary)))


def _xview_html(slug: str) -> str:
    """A node's two links to the SAME node on the other two views (spec §3.5, G8), on the LIVE tree only — each
    built by `page_markup.key_link("node", …)`, the one place a node href is built; a slug it will not link is no
    link. A leading space, so the name and the links never run together."""
    links = [("goals", page_markup.key_link("node", slug, view="goals")),
             ("features", page_markup.key_link("node", slug, view="features"))]
    return (' <span class="xviews">'
            + " ".join(f'<a class="xview" href="{html.escape(h, quote=True)}">{html.escape(v)}</a>'
                       for v, h in links if h) + "</span>")


def _quiet_html(b: tuple, ids: bool) -> str:
    """The QUIET line: each node by name, carrying `node_id` and its former slugs' ids on the live tree only, so a
    `/goal-tree#goal-<slug>` link to a quiet node still lands (spec §3.5) — and, like a section heading, its two
    links to the same node on the other two views (`_xview_html`, G8; r1 review C2)."""
    head = b[1].split(": ", 1)[0] + ": "
    def one(slug, was):
        if not ids:
            return html.escape(slug)
        return (f'<span id="{html.escape(page_markup.node_id(slug), quote=True)}">{html.escape(slug)}</span>'
                + "".join(f'<span class="sid" id="{html.escape(i, quote=True)}"></span>'
                          for i in page_markup.second_ids("goal-tree", slug, was))
                + _xview_html(slug))
    return (f'<p class="quiet">{html.escape(head)}' + " · ".join(one(q, w) for q, w in b[3]) + "</p>"
            + "".join(_open_rows_html(q, f"{q}: {ln}") for q, ln in b[2]))


def render_tree_html(snap: dict, ids: bool = False, at=None, qa: dict | None = None,
                     seen: set | None = None, nodes=None, open_rows=None) -> str:
    """The tree as one `<div class="tree">` of `<pre>` runs and collapsed folds (`tree_blocks`). `ids=True` for
    the LIVE tree only: the timeline's past trees sit on the same page, so their ids would collide with it
    (backlog #470)."""
    seen = (set() if seen is None else seen) if ids else None
    return '<div class="tree">' + _blocks_html(tree_blocks(snap, at, nodes, open_rows), snap.get("repo"), seen, qa) + "</div>"


TIMELINE_SHOWN = 6   # newest timeline entries shown open; the rest fold (owner 2026-11-05 17:28)


def render_page(log: list[dict], built: str, live: dict | None = None, answers: list[dict] = (),
                answers_error: str = "", judge: str | None = None, nodes=None, open_rows=None) -> str:
    """PURE. The page body: the newest snapshot as the current tree, then the timeline newest first.

    `live` is this run's derivation when it could not be logged (its `cannot` is non-empty), so the
    reader is told the tree below is older than the attempt, and why."""
    newest = log[-1]
    parts = ['<main>', '<p class="meta">DECLARED IN docs/goal-threads.md · STATES DERIVED FROM GIT, '
             'GH AND THE IN-FLIGHT LEDGER</p>', '<h1>Goal tree</h1>',
             page_chrome.chrome_bar("goal-tree", built),
             f'<p class="lede">Built <time>{html.escape(built)}</time> · newest snapshot '
             f'<time class="newest">{html.escape(newest["at"])}</time> (master '
             f'{html.escape(master_head(newest))}) · {len(log)} snapshot(s) logged.</p>',
             # ⭐ Y7: SAY it is a replay. The tree and timeline below are the stored snapshot, not a fresh
             # read, so a change to a source since then is invisible until the next snapshot.
             f'<p class="replay"><b>This page replays the snapshot taken at '
             f'<time class="replayed">{html.escape(newest["at"])}</time>.</b> NEEDS YOU is '
             + (f'read live at <time>{html.escape(live["at"])}</time>' if live is not None
                else 'from that snapshot too')
             + '. To refresh: <code>python3 scripts/regen-pages.py --page goal-tree</code>, or the '
             'Refresh button.</p>',
             '<p class="lede">Each thread hangs under the owner request it serves. The relation '
             '(fix, blocker, bookkeeping, side) is declared by hand; the state is read from git and gh '
             'when the snapshot is taken. ✅ merged · ⏳ open or in flight · ⬜ next · ❌ waits '
             f'{DECLARED_TAG} · ✖ closed, superseded (→ where the goal went) or withdrawn · ⚠ could not be '
             'read.</p>'] + [f'<p class="lede legend">{html.escape(ln)}</p>' for ln in DW_LEGEND]
    if live is not None and live["cannot"]:
        parts.append('<p class="warn">⚠ The live read at ' + html.escape(live["at"]) + ' could NOT '
                     'run, so it was not logged: ' + html.escape("; ".join(live["cannot"])) +
                     '. The tree below is the newest COMPLETE snapshot.</p>')
    # ⭐ NEEDS YOU FIRST, above the tree (owner decision D1): read from THIS run when there was one,
    # complete or not, because a decision that appeared since the newest snapshot is the one to see.
    parts.insert(6, needs_html(live if live is not None else newest, built))
    # backlog #499: the AGENDA under NEEDS YOU — from the snapshot the tree below is, so step and leaf agree
    parts.insert(7, agenda_html(newest, built if judge is None else judge))   # PR #606 r1 Codex MAJOR 1: the BUILD's clock
    # backlog #497: the current tree is bucketed at the BUILD time, as --print is at its run, so the two agree.
    qa, seen = answers_by_key(list(answers)), set()
    parts.append(since_html())    # backlog #392: "what changed since T", asked of the server, above the tree
    parts += ['<h2>Now</h2>', render_tree_html(newest, ids=True, at=built, qa=qa, seen=seen, nodes=nodes,
                                                     open_rows=open_rows)]
    if answers_error:
        parts.append(f'<p class="warn">⚠ Answers to questions asked here are NOT shown: {html.escape(answers_error)}</p>')
    parts += ['<h2>Timeline</h2>',
              '<p class="lede">Newest first. A snapshot is logged only when the tree changed. Before this '
              f'page, the plan history was drawn by the work-lines page, now retired and FROZEN: '
              f'<a href="{WORK_LINES_ARCHIVE}">the work-lines archive</a> (backlog #389).</p>']
    # owner 2026-11-05 17:28: each entry reads as ONE sentence; its change lines are muted inside; past the newest
    # TIMELINE_SHOWN the entries fold into one "older" block, so the list does not run on
    parts.append(TIMELINE_BEGIN)   # backlog #847: `write_page` composes WITHOUT what lies between, then splices it in
    for i in range(len(log) - 1, -1, -1):
        if i == len(log) - 1 - TIMELINE_SHOWN:
            parts.append(f'<details class="older"><summary>{i + 1} older snapshot(s), back to '
                         f'<time>{html.escape(log[0]["at"])}</time></summary>')
        snap, ch = log[i], changes(log[i - 1] if i else None, log[i])
        parts.append(f'<details class="snap"><summary><time>{html.escape(snap["at"])}</time> · '
                     f'<span class="story">{html.escape(story(ch))}</span></summary><ul class="lines">'
                     + "".join(f'<li>{_html_line(c, snap.get("repo"))}</li>' for c in ch)
                     + '</ul>' + render_tree_html(snap) + '</details>')
    if len(log) > TIMELINE_SHOWN:
        parts.append('</details>')
    parts.append(TIMELINE_END)
    parts += [older_qa_html(qa, seen), '</main>']   # at the BOTTOM: answers whose key left the tree
    return "\n".join(parts)


CSS = """
/* --good/--defect/--structure: read by the LIFTED Ask tray and SHIM (brief-compose); declared in every palette
   so the theme toggle is not half-live (brief-compose refuses a light palette that misses one). */
:root{--bg:#f6f5f2;--card:#fffefb;--ink:#1a1c22;--ink-soft:#4b5060;--ink-faint:#838a9b;
      --rule:#ddd9d0;--pending:#8f6410;--link:#1d5fa8;--accent:#8a5a2b;
      --good:#2f7d63;--defect:#a3323c;--structure:#33607a;
      --mono:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace;
      --ui:-apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,sans-serif}
@media (prefers-color-scheme:dark){:root{--bg:#14151a;--card:#1c1e25;--ink:#d5d8e0;
      --ink-soft:#b4bac9;--ink-faint:#7d8496;--rule:#2e313b;--pending:#d9a441;--link:#7fb2ee;--accent:#cb9a68;
      --good:#6fcf9a;--defect:#f0937c;--structure:#82b4ee;}}
:root[data-theme="dark"]{--bg:#14151a;--card:#1c1e25;--ink:#d5d8e0;--ink-soft:#b4bac9;
      --ink-faint:#7d8496;--rule:#2e313b;--pending:#d9a441;--link:#7fb2ee;--accent:#cb9a68;
      --good:#6fcf9a;--defect:#f0937c;--structure:#82b4ee;}
:root[data-theme="light"]{--bg:#f6f5f2;--card:#fffefb;--ink:#1a1c22;--ink-soft:#4b5060;
      --ink-faint:#838a9b;--rule:#ddd9d0;--pending:#8f6410;--link:#1d5fa8;--accent:#8a5a2b;
      --good:#2f7d63;--defect:#a3323c;--structure:#33607a;--structure-br:#33607a;--structure-bg:#eaf0f4;}
body{margin:0;background:var(--bg);color:var(--ink);font-family:var(--ui);line-height:1.5}
main{max-width:72rem;margin:0 auto;padding:2rem 1rem}
h1{font-size:2rem;margin:.2rem 0 1rem}
h2{font-size:1.15rem;margin:1.6rem 0 .5rem}
.meta{font-family:var(--mono);font-size:.7rem;color:var(--ink-faint);letter-spacing:.04em}
.lede{color:var(--ink-soft);max-width:70ch}
.warn{color:var(--pending);font-weight:600}
a{color:var(--link)}
div.tree{overflow-x:auto}
div.tree>pre.tree,section.goal{background:var(--card);border:1px solid var(--rule);border-radius:.5rem;
         padding:.7rem 1.1rem .9rem;margin:0 0 1rem}
h3.goal-h{margin:.1rem 0 .3rem;color:var(--accent);font-family:var(--ui);font-weight:600;font-size:1rem;
         display:inline-block}
h3.goal-h .goal-slug{font-size:1.4rem;font-weight:700}
details.qa{display:inline-block;vertical-align:top;margin:0 0 0 .6ch;font-family:var(--ui);white-space:normal}
details.qa>summary{cursor:pointer;font-size:.72rem;color:var(--ink-faint);list-style:none}
details.qa>summary::-webkit-details-marker{display:none}
details.qa[open]{display:block;margin:.3rem 0 .5rem}
details.qa .qa-body{background:var(--bg);border:1px solid var(--rule);border-left:3px solid var(--accent);
         border-radius:.3rem;padding:.3rem .8rem;margin-top:.25rem;max-width:72ch;font-size:.85rem;line-height:1.45}
details.qa .qa-q{margin:.3rem 0;color:var(--ink)} details.qa .qa-a p{margin:.25rem 0;color:var(--ink-soft)}
details.qa .qa-q time{font-family:var(--mono);font-size:.72rem;color:var(--ink-faint)}
details.qa-older{display:block;margin:1.6rem 0 0} details.qa-older>summary{font-size:.85rem}
details.qa .qa-key{margin:.6rem 0 0;font-family:var(--mono);font-size:.72rem;color:var(--ink-faint)}
.goal-q{margin:0 0 .5rem;color:var(--ink-soft);font-size:.85rem;max-width:none}
.goal-q time{font-family:var(--mono);font-size:.75rem;color:var(--ink-soft)}
details.fold.goal>summary{white-space:normal;font-family:var(--ui);font-size:.9rem}
.goal-counts{color:var(--ink-soft)}
.goal-then{margin-left:.4rem;font-family:var(--mono);font-size:.75rem;color:var(--ink-soft)}
.goal-items{margin:0 0 .4rem;font-size:.8rem;color:var(--ink-soft)}
.open-rows{margin:0 0 .4rem;font-size:.8rem}
.open-rows a{color:var(--ink-soft)}
.priority{font-weight:600}
.quiet{color:var(--ink-soft);font-size:.85rem}
pre.tree{margin:0;font-family:var(--mono);font-size:.78rem;line-height:1.55;white-space:pre}
details.fold summary{cursor:pointer;font-family:var(--mono);font-size:.78rem;color:var(--ink-soft);
         white-space:pre}
details.fold pre.tree{padding-left:3ch;color:var(--ink-soft)}
details.fold.goal pre.tree{padding-left:0}
details.fold.agenda-hist-all>summary{font-family:var(--ui);font-size:.9rem;font-weight:700;margin:.8rem 0 .3rem}
details.fold.agenda-hist-all>details.agenda-hist{padding-left:1.2rem}
details.snap{border-bottom:1px solid var(--rule);padding:.35rem 0}
details.snap summary{cursor:pointer;font-size:.9rem}
details.snap time{font-family:var(--mono);font-size:.78rem;color:var(--ink-faint)}
details.snap ul{font-size:.85rem;margin:.4rem 0}
details.snap ul.lines{color:var(--ink-faint)}
details.older>summary{cursor:pointer;font-size:.85rem;color:var(--ink-faint);padding:.4rem 0}
.replay{background:var(--card);border:1px solid var(--rule);border-radius:.4rem;padding:.4rem .8rem;
        font-size:.9rem}
section.needs{background:var(--card);border:1px solid var(--rule);border-left:4px solid var(--pending);
              border-radius:.5rem;padding:.4rem 1.1rem .7rem;margin:1rem 0}
section.needs.none{background:none;border:none;padding:0;margin:.4rem 0}
section.needs p.quiet{margin:0;font-size:.8rem;color:var(--ink-faint)}
section.needs h2{margin:.5rem 0}
section.needs ul{margin:.3rem 0;padding-left:1.1rem;font-size:.9rem}
section.needs li{margin:.2rem 0}
section.needs ul.opts{margin:.15rem 0;font-size:.85rem}
section.needs p.warn{margin:.15rem 0;font-size:.85rem}
section.since{background:var(--card);border:1px solid var(--rule);border-radius:.5rem;padding:.4rem 1.1rem .7rem;
              margin:1rem 0}
section.since h2{margin:.5rem 0}
section.since form{display:flex;flex-wrap:wrap;gap:.4rem;align-items:center;font-family:var(--ui)}
section.since input{flex:1 1 18rem;padding:.3rem .5rem;font:inherit}
section.since p{margin:.3rem 0}
section.since ul.lines{margin:.2rem 0;padding-left:1.1rem;font-size:.88rem}
section.since .since-say{font-weight:600}
section.agenda{background:var(--card);border:1px solid var(--rule);border-left:4px solid var(--accent);
               border-radius:.5rem;padding:.4rem 1.1rem .7rem;margin:1rem 0}
section.agenda.none{border-left-color:var(--rule)}
section.agenda pre.tree{overflow-x:auto}
section.agenda .ag-when{display:inline-block;margin-top:.55rem;font-family:var(--ui);font-size:.92rem;
  font-weight:700;color:var(--accent)}
section.agenda .ag-when::first-letter{text-transform:uppercase}
section.agenda h2{margin:.5rem 0}
section.agenda h3{font-size:.9rem;margin:.8rem 0 .3rem;color:var(--ink-soft)}
.waits{color:var(--warn,#d29922);font-size:.85rem;overflow-wrap:anywhere}
h2.agenda-h{margin:.4rem 0 .1rem;color:var(--accent);font-size:1.4rem;font-weight:700}
section.agenda .meta{margin:.1rem 0}
section.agenda .recap{margin:.6rem 0 .2rem;font-size:1rem;max-width:none}
section.agenda .digest{display:grid;grid-template-columns:repeat(auto-fit,minmax(22rem,1fr));gap:.2rem 2rem}
section.agenda .digest ul{min-width:0;list-style:none;margin:.2rem 0 .5rem;padding:0;font-size:.88rem}
section.agenda .digest li{margin:.25rem 0;min-width:0}
section.agenda .chip{display:inline-block;font-family:var(--mono);font-size:.7rem;color:var(--accent);
               border:1px solid var(--accent);border-radius:.8rem;padding:0 .5rem;margin-right:.3rem}
section.agenda .what{color:var(--ink-soft)}
section.agenda .focus-g{margin:.4rem 0 0}
.goal-agenda{margin-left:.6rem;font-family:var(--mono);font-size:.75rem;color:var(--accent)}
section.needs .src{font-family:var(--mono);font-size:.72rem;color:var(--ink-faint)}
"""


PAGE_TITLE = "Goal tree"
# The lift is bounded: a Refresh runs `goal-tree.py` with no arguments (= `--snapshot --page`) and explainer-serve
# waits REGEN_TIMEOUTS["goal-tree"] (60 s) for the WHOLE run. ONE child — tray search, lift and compose — runs under
# this one timeout (backlog #847, Phase 6), and a child that hangs must leave time to write the tray-less page.
# ⚠ MEASURED 2026-12-06 on this branch (backlog #847 Phase 6 build, two runs; 527 snapshots, a 26.6 MB page, outside
# the repo): `write_page` 9.6-9.7 s with the tray lifted, 9.3 s with the child replaced by one that exits at once, and
# the whole driving process 11.8-11.9 s. A HUNG child therefore costs ~11.5 + COMPOSE_TIMEOUT; at 30 that is ~41.5 s,
# leaving ~18.5 s of the 60 for the Refresh's own fresh-clone setup — which has NEVER been measured. The child's
# normal run is the difference, ~0.3-0.4 s (the timeline is cut out of its input), so 30 is a generous margin, not a
# tight one; whether to lower it is a decision to make from a measured Refresh setup time, not a guess. (30 was set
# when the 8.2 MB page of 2026-11-11 composed in 18.2 s; that reasoning no longer applies.)
COMPOSE_TIMEOUT = 30
# ⛔ backlog #847 — THE COMPOSE MUST NOT SCALE WITH THE LOG. brief-compose parses its whole input ~29 times (cProfile,
# 2026-12-06), so on the 27 MB page it took 83.2 s against the 30 above and the tray was silently dropped. The tray does
# not depend on the timeline, and the timeline is ~98% of the page, so `write_page` composes the page with the
# timeline CUT OUT between these two markers and splices it back into the composed page. What compose decides from its
# input (chrome bar, text scope, decisions, palettes) is decided by the markup OUTSIDE the cut; the self-test pins
# that the spliced page equals a whole compose byte for byte. The markers are HTML comments, and every timeline line is
# escaped text, so neither marker can occur inside the cut.
TIMELINE_BEGIN = "<!--goal-tree:timeline-->"
TIMELINE_END = "<!--/goal-tree:timeline-->"


def split_timeline(body: str) -> tuple[str, str] | None:
    """PURE. (body with the timeline cut out — the markers kept, adjacent — , the cut), or None when the markers are
    not each present exactly once in order (the caller then composes the whole body: correct, only slower)."""
    if body.count(TIMELINE_BEGIN) != 1 or body.count(TIMELINE_END) != 1:
        return None
    b, e = body.index(TIMELINE_BEGIN) + len(TIMELINE_BEGIN), body.index(TIMELINE_END)
    return (body[:b] + body[e:], body[b:e]) if b <= e else None


def page_fragment(log: list[dict], built: str, live: dict | None = None, answers=(), answers_error: str = "",
                  judge: str | None = None, nodes=None, open_rows=None) -> str:
    """The whole page as a brief-compose fragment (title, style, body, chrome script). NOT chrome-checked here:
    `write_page` checks the shell it composes (backlog #847 R1-H1)."""
    # Every key left as TEXT (NEEDS YOU's prose, the lede) becomes a link too (backlog #470).
    body = page_markup.link_html(render_page(log, built, live, answers, answers_error, judge, nodes, open_rows),
                                 log[-1].get("repo"))
    # ⛔ backlog #851: the mark tells the Ask answerer this page is REBUILT on every Refresh, from the log and the
    # answers file — never from this fragment — so it must not recompose it (~27 MB) or write an answer into it.
    return (f"<title>{PAGE_TITLE}</title>{ask_answerer.regenerated_mark('goal-tree.py')}"
            f"<style>{CSS}\n{page_chrome.chrome_css()}</style>{body}"
            f"<script>{page_chrome.chrome_script()}</script><script>{since_script()}</script>")


def _replace_into(path: pathlib.Path, text: str) -> None:
    """backlog #847 R1-L3: write `text` to a temp file in `path`'s OWN directory, then rename it over `path` ONCE, so
    a reader (or a kill from the Refresh's 60 s bound) sees the old file or the new one, never a half-built one.

    ⛔ The rename needs the (resolved) target's directory to EXIST and be WRITABLE, and a write that fails there is
    FATAL and loud, never a tray-less page: the tray-less page goes through this same function, so no fallback can
    write it either (backlog #847 R3-L2, declined by the Phase 6 review — replacing the link instead is R2-L1 again)."""
    import tempfile
    # ⛔ R2-L1: a SYMLINKED served path is replaced at its TARGET, so the link survives and reads the new page
    # (os.replace on the link itself would swap the link for a file and leave the target stale).
    path = pathlib.Path(os.path.realpath(path))
    # mkstemp makes the file 0600; the page keeps the mode it had (a new one gets 0644, what write_text gave it)
    mode = path.stat().st_mode & 0o777 if path.is_file() else 0o644
    fd, tmp = tempfile.mkstemp(dir=path.parent, prefix=f".{path.name}.", suffix=".partial")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            f.write(text)
        os.chmod(tmp, mode)
        os.replace(tmp, path)
    except BaseException:
        pathlib.Path(tmp).unlink(missing_ok=True)
        raise


def _compose_reason(rc: int, stderr: str, stdout: str) -> str:
    """PURE (backlog #847 Phase 6). Why a brief-compose child that exited `rc` lifted no tray. A refusal
    (`SystemExit`) is brief-compose's own words, kept whole: its headline is line 1 and the remedy line 2. A CRASH
    is a raw traceback, so it is cut to ONE line, its last — the exception and its message (a candidate page it
    could not stat or read, R3-M1)."""
    text = stderr.strip() or stdout.strip()
    if not text:
        return f"brief-compose exited {rc} with no output"
    if "Traceback (most recent call last):" in text:
        return f"brief-compose crashed: {text.splitlines()[-1].strip()}"
    return text


def write_page(out: pathlib.Path, log: list[dict], built: str, live: dict | None = None, *,
               tray_source: str | None = None, answers_path: pathlib.Path | None = None,
               composer: list[str] | None = None, judge: str | None = None, nodes=None, open_rows=None) -> str:
    """Write the page, with the Ask tray LIFTED by `brief-compose.py` — never retyped (owner 2026-11-11:
    "goal-tree page do not have interactive 'ask' feature"). The same mechanism the backlog and dashboard
    pages use; `brief-compose.py`'s docstring records why the tray is never hand-copied.

    Returns "" when the tray was lifted, else the reason it was not. A missing tray is NOT fatal — a fresh
    clone has no explainer to lift one from, and a tree without the Ask button is still worth having — but
    it is never silent: the caller prints the reason. `tray_source` names the page to lift from (the
    self-test passes a tracked one); None lets `brief-compose` pick the newest page that has a tray.
    `answers_path` (default `ANSWERS_REL`) holds the answers to questions asked here; an unreadable one is
    said on the page AND on stderr, and the page is still written. `composer` replaces the brief-compose
    command (its arguments are appended) — the self-test's seam for a compose that exits 0 and writes no tray.

    ⛔ backlog #847 (Phase 6): where "NOT fatal" ends. Everything in the brief-compose CHILD — the tray search, the
    lift, the compose — is the tray, and any failure there (a crash, a refusal, a timeout) is a tray-less page that
    says why. Everything in THIS process — the render, the answers file, the chrome check, the two writes — is the
    page, and a failure there is fatal by design."""
    answers, answers_error = load_answers(answers_path or ROOT / ANSWERS_REL)
    if answers_error:
        print(f"⚠  goal tree: answers NOT shown — {answers_error}", file=sys.stderr)
    fragment = page_fragment(log, built, live, answers, answers_error, judge, nodes, open_rows)
    split = split_timeline(fragment)
    shell, cut = split if split else (fragment, "")
    # ⛔ backlog #847 R1-H1: the chrome check runs on the SHELL. On the whole 26.5 MB fragment it took 24-26 s of a
    # 38.9 s build (~10 HTML parses) and grew with every snapshot; on the shell it takes 0.18 s with the same verdict,
    # because the cut is escaped timeline text that carries no chrome (no id, no script, no theme control). The
    # FINISHED document is checked again by brief-compose on the composed shell.
    page_chrome.assert_wired(shell, "goal-tree.py")
    out.parent.mkdir(parents=True, exist_ok=True)
    import subprocess
    import tempfile
    page = ""
    with tempfile.TemporaryDirectory() as td:
        frag = pathlib.Path(td) / "goal-tree-fragment.html"
        frag.write_text(shell, encoding="utf-8")
        # ⛔ backlog #847 R1-L3: brief-compose writes into THIS private directory, never the served path, so the
        # served page is replaced once, by a rename, below. ⛔ Phase 6: it is told the served page to SKIP with
        # `--exclude` — its `--out` is the private file now — or the served goal-tree page, the newest page with a
        # tray, would re-lift its own tray from then on. The search runs in the child, under the child's ONE timeout,
        # so a slow or failing search is bounded and caught the way any compose failure is (R2-M1, R3-M1).
        composed = pathlib.Path(td) / out.name
        cmd = (composer or [sys.executable, str(SCRIPTS / "brief-compose.py")]) + ["--content", str(frag),
               "--slug", "goal-tree", "--title", PAGE_TITLE, "--out", str(composed), "--exclude", str(out)]
        if tray_source:
            cmd += ["--source", str(tray_source)]
        try:
            r = subprocess.run(cmd, capture_output=True, text=True, timeout=COMPOSE_TIMEOUT)
            why = "" if r.returncode == 0 else _compose_reason(r.returncode, r.stderr, r.stdout)
        except subprocess.TimeoutExpired:
            why = f"brief-compose did not finish in {COMPOSE_TIMEOUT}s"
        # ⛔ ASKED OF THE FILE, not of the exit code: rc 0 with no tray on disk is the failure this exists for.
        if not why:
            written = composed.read_text(encoding="utf-8") if composed.is_file() else ""
            if not _has_tray(written):
                why = f"brief-compose exited 0 but {out} carries no Ask tray"
            elif split:
                seam = TIMELINE_BEGIN + TIMELINE_END
                if written.count(seam) != 1:
                    why = f"brief-compose's page holds the timeline seam {written.count(seam)} times, not once"
                else:
                    page = written.replace(seam, TIMELINE_BEGIN + cut + TIMELINE_END)
            else:
                page = written
    if why:
        # ⛔ backlog #847: SAID ON THE PAGE. The reason used to reach only the Refresh's log, so a tray-less page
        # looked exactly like a page that never had one — for weeks.
        say = (f'<p class="warn" id="tray-missing">⚠ This page was built WITHOUT the Ask tray, so the ask '
               f'button is missing: {html.escape(why)}</p>')
        body_at = fragment.index("</style>") + len("</style>")
        page = (f"<!doctype html><meta charset=utf-8>"
                f"<meta name=viewport content='width=device-width,initial-scale=1'>"
                f"{fragment[:body_at]}{say}{fragment[body_at:]}")
    # ⛔ backlog #847 R1-M1: the source travels with the page (brief-compose, backlog #88), and on EVERY path it is
    # THIS build's WHOLE fragment — never an older build's (a tray-less build used to leave it), never brief-compose's
    # timeline-less shell. Written, not removed: the side file is how a page is recomposed, and a tray-less page is
    # exactly the one a later recompose would repair. Written BEFORE the page, so the page's rename is the last step.
    side = out.with_suffix("")
    _replace_into(side.with_name(side.name + ".fragment.html"), fragment)
    _replace_into(out, page)
    return why


def page_report(out: pathlib.Path, why: str) -> list[str]:
    """PURE. What `--page` prints for `write_page`'s answer. ⛔ The WHOLE reason, every line of it: brief-compose
    puts its headline on line 1 and the actionable part on line 2 (the backlog page learned it, r2 R2-9)."""
    if not why:
        return [f"goal tree page -> {out}  (Ask tray lifted)"]
    return ([f"goal tree page -> {out}", "⚠  WITHOUT the Ask tray — brief-compose.py could not lift one:"]
            + ["   " + line for line in why.splitlines()]
            + ["   The page renders and refreshes; only the ask-a-question button is missing."])


def _has_tray(page: str) -> bool:
    """`brief-compose.has_tray`, ASKED of that module — one definition of what a tray is."""
    return _sibling("brief-compose").has_tray(page)


def read_open_rows(root: pathlib.Path, nodes) -> dict:
    """backlog #768: `{"by_node", "order"}` for `tree_blocks`, read by `gen-features-page` — the page whose count this
    is — over `root`'s backlog, or `{"error": why}`. ⛔ Never raises and never a silent zero: an unread backlog is
    the tree's ⚠ CANNOT RUN line, and every goal then shows no count rather than a wrong one."""
    try:
        fp = _sibling("gen-features-page")
        return {"by_node": fp.open_rows_by_node(nodes, (root / BACKLOG_REL).read_text(encoding="utf-8")),
                "order": fp.sev_order()}
    except Exception as exc:                  # noqa: BLE001 - CANNOT RUN, named on the page
        return {"error": f"{type(exc).__name__}: {exc}"}


# ── the command ───────────────────────────────────────────────────────────────────────────────
def main(argv: list[str] | None = None, *, root: pathlib.Path = ROOT, run=None,
         now: str | None = None, clock=None) -> int:
    ap = argparse.ArgumentParser(description="Log the goal tree and render its page (backlog #363).")
    ap.add_argument("--snapshot", action="store_true", help="derive the states and log them if changed")
    ap.add_argument("--page", action="store_true", help="render the page from the log")
    ap.add_argument("--print", dest="print_", action="store_true", help="print the tree as text")
    ap.add_argument("--out", type=pathlib.Path, default=DEFAULT_OUT)
    ap.add_argument("--record-agenda", type=pathlib.Path, metavar="FILE",
                    help="record FILE as the current agenda, replacing the current one (backlog #499)")
    ap.add_argument("--tick-agenda", type=int, metavar="N",
                    help="tick step N of the current agenda by hand (only a step naming no row or PR)")
    ap.add_argument("--owed-idle", action="store_true",
                    help="print the Owed items with no reason or a finished blocker, from the newest LOGGED snapshot "
                         "(no network; the SessionStart hook's mode, backlog #650)")
    ap.add_argument("--since-query", action="store_true",
                    help="answer 'what changed since T' from the log: the request is JSON on stdin, "
                         '{"t": text, "last": time or null}; the answer JSON on stdout (backlog #392; '
                         "explainer-serve's GET /goal-tree/since runs it)")
    ap.add_argument("--self-test", action="store_true")
    ap.add_argument("--suite-stop", metavar="JSON",
                    help="with --self-test only: the mutation harness's early stop (backlog #481, `suite_stop.py`)")
    raw = sys.argv[1:] if argv is None else argv
    a = ap.parse_args(raw)
    if a.self_test:
        return _self_test(suite_stop.stop_arg(raw))
    if a.since_query:    # reads the log only: no fetch, no derive, no write (backlog #392)
        rc, answer = since_request(sys.stdin.read(), root, run=run, clock=clock)
        print(json.dumps(answer, ensure_ascii=False))
        return rc
    fixed = now

    def read_clock() -> tuple:
        """(minute stamp, second stamp) of ONE clock reading; an injected `now` is both. PR #606 r1 Codex MAJOR 2 /
        Claude F5: called again AFTER every collect(), so a snapshot and the builds it judges are stamped after the
        fetch and the measure, never before them."""
        if fixed is not None:
            return fixed, fixed
        t = (clock or _dt.datetime.now)()
        return t.strftime(MINUTE_FMT), t.strftime(SECOND_FMT)
    if a.owed_idle:      # reads the log only; alone, so a SessionStart never fetches, derives or writes
        # r1 Claude F6 / Codex 6: every line bounded, and exit OWED_IDLE_RC means "I printed my own CANNOT line" — the
        # hook echoes its CANNOT RUN for any OTHER non-zero code, so it is said exactly once. Days count to NOW (F4).
        try:             # PR #606 r2 Codex: the clock is read INSIDE the handler, so a failing clock is a CANNOT line
            now, judge = read_clock()
            main_root, why = _SS.main_checkout(root, run or _SS._run)
            lines = ([_bounded(f"{OWED_IDLE_CANNOT} RUN — the log lives in the MAIN checkout, and ", str(why),
                               " (treat as NOT RUN) ===")] if why else
                     owed_idle_report(main_root / LOG_REL, now, judge))
        except Exception as exc:                  # noqa: BLE001 - CANNOT RUN, named and bounded
            lines = [_bounded(f"{OWED_IDLE_CANNOT} RUN — ", f"{type(exc).__name__}: {exc}", " (treat as NOT RUN) ===")]
        print("\n".join(lines))
        return OWED_IDLE_RC if lines[0].startswith(OWED_IDLE_CANNOT) else 0
    now, judge = read_clock()
    if not (a.snapshot or a.page or a.print_ or a.record_agenda or a.tick_agenda is not None):
        a.snapshot = a.page = True
    main_root, why = _SS.main_checkout(root, run or _SS._run)
    if why:
        print(f"CANNOT RUN — the log lives in the MAIN checkout's {LOG_REL}, and {why}.")
        return 2
    # ⛔ backlog #610: the SERVED page is built only from a fresh origin/master, by regen-pages.py's private clone
    # (backlog #408), which alone sets REGEN_MAIN_CHECKOUT. A direct run here would overwrite it from WHATEVER tree
    # runs it: on 11-11 a bare run from a checkout 42 commits behind showed merged steps as CANNOT RUN. An explicit
    # --out (a test, a preview) is still allowed: it does not replace what the owner opens.
    if a.page and a.out.resolve() == DEFAULT_OUT.resolve() and not os.environ.get(_SS.MAIN_CHECKOUT_ENV):
        print(f"CANNOT RUN — the served page {DEFAULT_OUT} is built only from a fresh origin/master: run "
              f"`python3 scripts/regen-pages.py --page goal-tree`. Nothing was logged or written. (A preview: "
              f"add --out <file>.)")
        return 2
    log_path = main_root / LOG_REL
    agenda_path = main_root / AGENDA_REL
    rc, live = 0, None
    _tree: list = []

    def tree() -> list:
        """The tree, read ONCE and only by a mode that needs it (`TreeUnreadable` is CANNOT RUN, below)."""
        if not _tree:
            _tree.append(read_tree(root))
        return _tree[0]
    try:
        threads = root / THREADS_REL
        # the declared threads lend a step their `waits`; read only by the modes that derive (not --page)
        declared = ([t for g in parse_threads(threads.read_text(), tree()) for t in g["threads"]]
                    if (a.record_agenda or a.snapshot) and threads.is_file() else [])
        if a.record_agenda:
            try:
                text = a.record_agenda.read_text(encoding="utf-8")
            except OSError as exc:
                print(f"CANNOT RUN — the agenda file {a.record_agenda} was not read ({type(exc).__name__}); "
                      f"nothing was recorded.")
                return 2
            ag = parse_agenda(text)
            src = collect(root, run, nodes=tree())
            now, judge = read_clock()
            # ⛔ the replaced agenda's states are only as good as the sources: an unread one is said
            print(record_agenda(agenda_path, ag, now,
                                None if src["errors"] and any(src["errors"].values()) else src, declared))
        if a.tick_agenda is not None:
            print(tick_agenda(agenda_path, a.tick_agenda, now))
        if a.snapshot:
            if not threads.is_file():
                print(f"CANNOT RUN — {THREADS_REL} does not exist, so there is no tree to draw.")
                return 2
            goals = parse_threads(threads.read_text(), tree())   # before any fetch: a bad heading writes nothing
            src = collect(root, run, nodes=tree())
            # spec §3.4: the owner's PRIORITY line, read by check-features' ONE reader — never a second grammar
            src["priority"] = _CHECK_FEATURES.priority_order(threads.read_text())
            now, judge = read_clock()   # PR #606 r1 Codex MAJOR 2: after the fetch and the measure
            live = derive(goals, src, now)
            # ⛔ a malformed agenda log is SAID on the agenda block and in the exit code, and never takes the
            # snapshot down with it — the tree was read whole (r2 Codex M4)
            try:
                cur = agendas(read_agenda_log(agenda_path))
                live["agenda"] = derive_agenda(cur[-1] if cur else None, src, declared, now)
                live["agenda_history"] = agenda_history(cur)
            except Malformed as exc:
                live["agenda"] = {"malformed": str(exc)}
                live["agenda_history"] = []
                print(f"MALFORMED — {exc}")
                rc = 1
            if live["cannot"]:
                print("CANNOT RUN — the snapshot was NOT logged: " + "; ".join(live["cannot"]))
                rc = 2
            else:
                print("goal tree: " + ("snapshot logged" if append_if_changed(log_path, live, tree())
                                       else "unchanged since the newest snapshot, not logged")
                      + f" -> {LOG_REL}")
        log = read_log(log_path)
        # ⛔ history is read through `was:` BEFORE any two snapshots are compared (spec §2.4): a rename alone is no
        # change a reader sees. Only the modes that SHOW the log read the tree for it.
        if a.page or a.print_:
            log = [resolve_snapshot(s, tree()) for s in log]
    except Malformed as exc:
        print(f"MALFORMED — {exc}")
        return 1
    except TreeUnreadable as exc:
        print(f"CANNOT RUN — {exc}, so the goal tree cannot be read; nothing was logged or written.")
        return 2
    if a.page:
        if not log:
            print(f"CANNOT RUN — {LOG_REL} holds no complete snapshot, so no page was rendered.")
            return 2
        # A `backlog #N` naming no row is marked text, not a link to nothing (backlog #470).
        warn = _sibling("gen-backlog-page").publish_rows(root)
        if warn:
            print(warn)
        print("\n".join(page_report(a.out, write_page(a.out, log, now, live, judge=judge, nodes=tree(),
                                                       open_rows=read_open_rows(root, tree())))))
    if a.print_:
        shown = live if live is not None else (log[-1] if log else None)
        if shown is None:
            print(f"CANNOT RUN — no snapshot to print ({LOG_REL} is empty).")
            return 2
        print(render_text(shown, now, nodes=tree(), open_rows=read_open_rows(root, tree())))
    return rc


# Fixtures for the NEEDS YOU sources, in each source's real grammar.
# One open ask in docs/asks/'s grammar (dashboard-retire spec §2.3): `# <question>`, then a decision block.
ASK_FIXTURE = "# Which name for the page?\n\n**Decide:** which name?\n- needs-you [recommended]\n- asks\n"
ASK_BODY = "**Decide:** which?\n- a [recommended]\n- b\n"


def _asks_items(files: dict) -> list[dict]:
    """TEST ONLY. The asks source's items for `{stem: text}`, through the REAL `needs_from_asks` over a temp
    `docs/asks/` (dashboard-retire S2: the old store's reader is gone, so the identity, count and merge cases are
    sourced through the ask files). A problem the reader names raises — a fixture that does not read is a bug."""
    import tempfile
    with tempfile.TemporaryDirectory() as d:
        for stem, text in files.items():
            (pathlib.Path(d) / f"{stem}.md").write_text(text, encoding="utf-8")
        items, problems = needs_from_asks(pathlib.Path(d))
    if problems:
        raise ValueError(f"fixture ask files did not read: {problems}")
    return items
BACKLOG_FIXTURE = ("# B\n\n## Items\n\n| # | Item | Touches | Size | Bundle | Status |\n"
                   "|---|---|---|---|---|---|\n"
                   # backlog #471 Task 5: each row carries its status word (the fixture is read as no pending row).
                   "| 5 | **Pick a name** — body | x | S | (t) | needs-you NEEDS-OWNER — waits on you |\n"
                   "| 6 | **Done one** | x | S | (t) | open NEEDS-OWNER — answered 10-27 |\n"
                   "| 7 | **Closed** | x | S | (t) | done fixed NEEDS-OWNER — old |\n"
                   "| 8 | **Plain** | x | S | (t) | open |\n"
                   "| 9 | **Run it** | x | S | (t) | needs-you NEEDS-OWNER-ACTION — run the falsifier |\n"
                   "| 10 | **Depends** | x | S | (t) | needs-you NEEDS-OWNER — waits on backlog #11's call |\n"
                   "| 11 | **Parent** | x | S | (t) | open DECIDED 2026-10-28 by the owner: A |\n")
BACKLOG_BAD = BACKLOG_FIXTURE + "| x9 | broken row | x |\n"


# ── self-test ─────────────────────────────────────────────────────────────────────────────────
def _self_test_cases_t5(case) -> None:
    """backlog #471 Task 5: the NEEDS YOU source and the fate reader read the status WORD. A row with a word waits
    exactly when it is `needs-you`; a marker in its prose is text (and gives a needs-you row its kind and its text).
    A PENDING row still waits by today's marker rule. Each case binds its own pending set: `{}` for worded rows,
    its own pins for a pending row (Decision 11: no suite binds it)."""
    head = "# B\n\n## Items\n\n| # | Item | Touches | Size | Bundle | Status |\n|---|---|---|---|---|---|\n"

    def text(*statuses, start=20):
        return head + "".join(f"| {n} | **T{n}** | x | S | (t) | {st} |\n" for n, st in enumerate(statuses, start))

    def listed(*statuses):
        with _BS.bound_pending({}):
            return [(n["row"], n["kind"], n["text"]) for n in needs_from_backlog(text(*statuses))[0]]
    case("a row whose status is needs-you waits on the owner",
         listed("needs-you — pick A or B"), [(20, "decision", "T20 — pick A or B")])
    case("an open row that only mentions the owner marker does not wait",
         listed("open — NEEDS-OWNER pick A", "open NEEDS-OWNER answered"), [])
    case("a done or parked row never waits on the owner",
         listed("done NEEDS-OWNER pick", "parked NEEDS-OWNER pick"), [])
    _k = listed("needs-you NEEDS-OWNER-ACTION — run X", "needs-you NEEDS-OWNER — pick A", "needs-you — pick A")
    case("a needs-you row's kind and text come from its marker when it has one",
         ([(k, t.split(" — ", 1)[1]) for _, k, t in _k], any("NEEDS-OWNER" in t for _, _, t in _k)),
         ([("action", "run X"), ("decision", "pick A"), ("decision", "pick A")], False))
    case("needs-you rows are listed at two inputs",
         ([r for r, _, _ in listed("open", "needs-you — a", "done")],
          [r for r, _, _ in listed("needs-you — a", "open", "needs-you — b", "parked", "needs-you — c")]),
         ([21], [20, 22, 24]))
    with _BS.bound_pending({}):
        _f = row_fates(text("done **SUPERSEDED by backlog #9**", "done ✅ **WITHDRAWN**",
                            "done — once **SUPERSEDED** was proposed"))
    case("a fate marker is read after the status word",
         _f, ({20: ("superseded", "superseded → backlog #9"), 21: ("withdrawn", "withdrawn"), 22: None}, []))
    case("settled prose is read from the whole prose when there is no marker",
         (bool(settled_in_prose("pick A — DECIDED 12-01")), settled_in_prose("pick A")), (True, None))
    _pt = text("OPEN — NEEDS-OWNER pick A")
    _pl = next(ln for ln in _pt.split("\n") if ln.startswith("| 20 |"))
    # A raise here is a red case, never the end of the suite: under the T5 mutant (two module objects) the
    # parser raises, and the share case below must still run to name it (PR #760 CI shard 92).
    try:
        with _BS.bound_pending({20: _BS.row_pin(_pl)}):
            _pend = [(n["row"], n["text"]) for n in needs_from_backlog(_pt)[0]]
    except Exception as e:  # noqa: BLE001 — reported as the case's value
        _pend = f"raised {type(e).__name__}"
    case("a pending row waits on the owner by its marker", _pend, [(20, "T20 — pick A")])
    # Explain wave 2, Task 5b behaviour 5: the vocabulary lives in `backlog_vocab`, and `backlog_status` forwards to
    # it. A binding entered through THIS file's `_BS` (the old name) reaches both readers: the page parser (its own
    # `_BS` is the vocabulary) and this file's reader, which reads the parser. The same text is read outside the
    # binding as a control, so the case cannot pass on a row that is pending for another reason.
    _g2 = _sibling("gen-backlog-page")
    _L = "| 7 | **T7** | x | S | (t) | open — NEEDS-OWNER pick B |"
    _t7 = head + _L + "\n"
    try:
        with _BS.bound_pending({7: _BS.row_pin(_L)}):
            _p7 = ([r["pending"] for r in _g2.parse(_t7.split("\n"), [])],
                   [n["row"] for n in needs_from_backlog(_t7)[0]])
        with _BS.bound_pending({}):
            _p7 += ([r["pending"] for r in _g2.parse(_t7.split("\n"), [])],
                    [n["row"] for n in needs_from_backlog(_t7)[0]])
    except Exception as e:  # noqa: BLE001 — reported as the case's value
        _p7 = f"raised {type(e).__name__}"
    case("a binding through backlog_status reaches the page parser and goal-tree's reader",
         _p7, ([True], [7], [False], []))


def _self_test_cases_768(case) -> None:
    """backlog #768 (owner 2026-11-30: a goal with no work in flight read as finished however many rows sat under it):
    each goal carries `N open backlog rows not shown here (by severity)`, linking its `/features` card, counted by
    `gen-features-page`'s OWN functions over a backlog in the shipped parser's grammar. Its own world: four nodes, a
    fixture backlog, a snapshot whose ONE thread names a row primary under ANOTHER goal (the page-wide exclusion)."""
    import tempfile
    fp = _sibling("gen-features-page")
    head = ("# Backlog\n\n## Items\n\n| # | Item | Touches | Size | Bundle | Status |\n"
            "|---|------|---------|------|--------|--------|\n")
    row = lambda n, sev, area, status="open": f"| {n} | {sev} **r{n}** | x | S | ({area}) | {status} |\n"
    bl1 = head + row(5, "🟠", "alpha") + row(6, "🟡", "alpha") + row(7, "🟢", "alpha", "done ✅") + row(8, "🟡", "beta") \
        + row(9, "🟢", "delta")
    bl2 = bl1 + row(10, "🔴", "beta") + row(11, "🟡", "beta")          # the SECOND input: goal b gains two rows
    nodes = _CHECK_FEATURES.parse_features("# F\n## PRODUCT\n### a\nfor: A.\nareas: alpha\n### b\nfor: B.\n"
                                           "areas: beta\n### c\nfor: C.\nareas: gamma\n### q\nfor: Q.\nareas: delta\n"
                                           "### z\nfor: Z.\nareas: zeta\n")[0]
    thread = {"key": "fix · backlog #6", "relation": "fix", "refs": [["backlog", 6]], "state": "open", "what": "w6",
              "detail": "backlog #6 open"}
    snap = {"at": "2026-12-02 10:00", "goals": [{"slug": "a", "requests": [], "threads": []},
                                                {"slug": "b", "requests": [], "threads": []},
                                                {"slug": "c", "requests": [], "threads": [thread]}],
            "undeclared": [], "inflight_loose": [], "cannot": [], "repo": "o/r"}
    rows_of = lambda text: {"by_node": fp.open_rows_by_node(nodes, text), "order": fp.sev_order()}
    text_of = lambda text: tree_lines(snap, nodes=nodes, open_rows=rows_of(text))
    page_of = lambda text: render_tree_html(snap, ids=True, nodes=nodes, open_rows=rows_of(text))
    t1, p1 = text_of(bl1), page_of(bl1)
    case("⭐ backlog #768: a goal with open primary rows shows its line — in --print under its heading, and on the page "
         "as a link to its /features card",
         (t1[t1.index("GOAL 2 · b") + 1] if "GOAL 2 · b" in t1 else t1,
          '<p class="open-rows"><a href="/features#goal-b">1 open backlog row not shown here (1🟡) · 1 open on '
          '/features</a></p>' in p1),
         ("   ⋯ 1 open backlog row not shown here (1🟡) · 1 open on /features", True))

    # ⛔ THE TWO PAGES AGREE, from one tree, at TWO distinct backlogs: /features' own card heading (`gaps_html`
    # over `backlog_bands`, the band `collect` builds) against the number and severities /goal-tree draws.
    def both(text):
        frags = {slug: {"backlog": band} for slug, band in fp.backlog_bands(nodes, fp.backlog_page().parse(
            text.split("\n"))).items()}
        card = re.search(r">(\d+) gaps? \(([^)]*)\)<", fp.gaps_html(nodes[1], frags, fp.sev_order(), fp.by_slug(nodes)))
        line = re.search(r">(\d+) open backlog rows? not shown here \(([^)]*)\) · (\d+) open on /features<",
                         page_of(text))
        return (card.groups() if card else None, (line.group(3), line.group(2)) if line else None)
    case("⭐ backlog #768: /goal-tree and /features give ONE count for goal b from one tree — at two distinct "
         "backlogs, so a line that copied a fixed count, or counted a second way, goes red",
         (both(bl1), both(bl2)),
         ((("1", "1🟡"), ("1", "1🟡")), (("3", "1🔴 2🟡"), ("3", "1🔴 2🟡"))))
    case("backlog #768: 'not shown here' leaves out a row a THREAD on this page names, under ANY goal (#6 is a's, "
         "its thread is c's) — and says how many it left out",
         [ln for ln in t1 if "⋯" in ln][0],
         "   ⋯ 1 open backlog row not shown here (1🟠) · 2 open on /features, 1 already a thread on this page")
    case("backlog #768: the ZERO case — a goal section with 0 says so; a QUIET node with rows gets its line, one "
         "with none gets none",
         (t1[t1.index("GOAL 3 · c") + 1] if "GOAL 3 · c" in t1 else t1,
          [ln for ln in t1 if ln.startswith("   ⋯ q:")], sum(ln.startswith("   ⋯ ") for ln in t1), "QUIET — no thread, ledger entry or request: q · z" in t1,
          '<a href="/features#goal-q">q: 1 open backlog row' in p1),
         ("   ⋯ 0 open backlog rows on /features",
          ["   ⋯ q: 1 open backlog row not shown here (1🟢) · 1 open on /features"], 4, True, True))
    with tempfile.TemporaryDirectory() as td:
        bad = read_open_rows(pathlib.Path(td), nodes)
    case("backlog #768: an unread backlog is a ⚠ CANNOT RUN line and NO count — never a silent zero",
         ("error" in bad, any(ln.startswith("⚠ CANNOT RUN — open backlog rows per goal were NOT counted")
                              for ln in tree_lines(snap, nodes=nodes, open_rows=bad)),
          any("⋯" in ln for ln in tree_lines(snap, nodes=nodes, open_rows=bad)),
          any("⋯" in ln for ln in tree_lines(snap, nodes=nodes))),
         (True, True, False, False))

    # r1 XH1/CH1: each backlog the parser reads as NOTHING without raising — and one with a row it refuses beside a
    # row it reads — is the ⚠ CANNOT RUN line and NO count under any goal, never "0 open backlog rows".
    for what, text in (("an empty backlog", ""), ("a backlog with no Items table", "# Backlog\n\nnothing\n"),
                       ("a garbled backlog", "garbage\n"),
                       ("a backlog with an unread open row beside a read one", head + "| ⭐5 | 🟠 **r5** | x | S | "
                        "(alpha) | open |\n" + row(6, "🟡", "alpha"))):
        with tempfile.TemporaryDirectory() as td:
            (pathlib.Path(td) / BACKLOG_REL).parent.mkdir(parents=True)
            (pathlib.Path(td) / BACKLOG_REL).write_text(text)
            got = read_open_rows(pathlib.Path(td), nodes)
        drawn = tree_lines(snap, nodes=nodes, open_rows=got)
        case(f"backlog #768 r1 XH1: {what} is a ⚠ CANNOT RUN line and NO count — never a silent zero",
             ("error" in got, any(ln.startswith("⚠ CANNOT RUN — open backlog rows per goal were NOT counted")
                                  for ln in drawn), [ln for ln in drawn if "⋯" in ln]),
             (True, True, []))

    # r1 CM1/CL1: a goal whose node claims no area says what /features says, linked to its card; a goal that is no
    # node says it is not counted, UNLINKED — neither reads "0". `n` and `ghost` are TWO distinct not-counted inputs
    # in one case, beside `a` (counted), so a line that ignored the state, or merged the two, goes red.
    nodes_na = _CHECK_FEATURES.parse_features("# F\n## PRODUCT\n### a\nfor: A.\nareas: alpha\n### n\nfor: N.\n")[0]
    snap_na = dict(snap, goals=[{"slug": s_, "requests": [], "threads": []} for s_ in ("a", "n", "ghost")])
    rows_na = {"by_node": fp.open_rows_by_node(nodes_na, bl1), "order": fp.sev_order()}
    t_na = tree_lines(snap_na, nodes=nodes_na, open_rows=rows_na)
    p_na = render_tree_html(snap_na, ids=True, nodes=nodes_na, open_rows=rows_na)
    case("backlog #768 r1 CM1/CL1: a no-area goal reads /features' NO_AREA (linked), a goal that is no node reads "
         "NOT_A_NODE (unlinked) — never '0 open backlog rows'",
         ([ln for ln in t_na if "⋯" in ln], f'<a href="/features#goal-n">{fp.NO_AREA}</a>' in p_na,
          f'<p class="open-rows">{NOT_A_NODE}</p>' in p_na, '<p class="open-rows"><a href="/features#goal-ghost"' in p_na),
         (["   ⋯ 2 open backlog rows not shown here (1🟠 1🟡) · 2 open on /features",
           f"   ⋯ {fp.NO_AREA}", f"   ⋯ {NOT_A_NODE}"], True, True, False))

    # The line reaches EVERY surface from a backlog READ OFF DISK: `read_open_rows` at a real checkout (and at a
    # narrower node list, whose goals then carry no line), through `tree_blocks`, `render_text`, `render_page` and the
    # written page — each giving goal b's line, never a surface that forgot to pass it on.
    with tempfile.TemporaryDirectory() as td:
        checkout = pathlib.Path(td)                       # a checkout WITH a backlog; the case above had none
        (checkout / BACKLOG_REL).parent.mkdir(parents=True)
        (checkout / BACKLOG_REL).write_text(bl2)
        disk, narrow = read_open_rows(checkout, nodes), read_open_rows(checkout, nodes[:1])
        want = "3 open backlog rows not shown here (1🔴 2🟡) · 3 open on /features"
        blk = [b for b in tree_blocks(snap, nodes=nodes, open_rows=disk) if b[0] == "goal" and b[2] == "b"]
        out = pathlib.Path(td) / "gt.html"
        write_page(out, [snap], "2026-12-02 10:05", composer=[sys.executable, "-c", "pass"], nodes=nodes,
                   open_rows=disk)
        case("backlog #768: the line reaches every surface from a backlog read off disk — tree_blocks, --print, the "
             "page body and the written page; a node list without goal b counts no b",
             (sorted(disk.get("by_node", {})), sorted(narrow.get("by_node", {})),
              blk[0][6]["open_rows"] if blk else None,
              f"   ⋯ {want}" in render_text(snap, nodes=nodes, open_rows=disk).split("\n"),
              f">{want}</a>" in render_page([snap], "2026-12-02 10:05", nodes=nodes, open_rows=disk),
              f">{want}</a>" in out.read_text() if out.exists() else False),
             (["a", "b", "c", "q", "z"], ["a"], want, True, True, True))


def _cases_672(case) -> None:
    """backlog #672 (owner 2026-11-17: the page said `nothing running` while an agent had built for ~90 min): a ledger
    entry that DECLARES its worktree is listed under Running now while that worktree changed within the watchdog's
    window, and is Owed past it. Its own world; the worktrees are REAL directories measured by the watchdog's own
    function, stamped against a FIXED instant, so every minute count is deterministic."""
    import contextlib, io, shutil, tempfile
    root = pathlib.Path(tempfile.mkdtemp(prefix="gt-672-")).resolve()
    saved_env = os.environ.pop(_SS.MAIN_CHECKOUT_ENV, None)
    try:
        t0 = 29_383_333 * 60                          # a whole minute (2025-11-13), so every gap below is whole minutes
        minute = lambda epoch: _dt.datetime.fromtimestamp(epoch).strftime(MINUTE_FMT)

        def worktree(name, epoch):
            """A git-worktree-shaped directory whose every file, git file and directory was last changed at `epoch`."""
            w = root / name
            (w / ".git").mkdir(parents=True)
            (w / ".git" / "HEAD").write_text("ref: refs/heads/x\n")
            (w / "src").mkdir()
            (w / "src" / "a.py").write_text("x\n")
            for q in (w / ".git" / "HEAD", w / "src" / "a.py", w / ".git", w / "src", w):
                os.utime(q, (epoch, epoch))
            return str(w)

        def s(ledger, measure=None, **kw):
            base = {"merged_by_pr": {442: "cccc333"}, "merged_rows": [("cccc333", 442, "kinds (backlog #70) (#442)")],
                    "merged_at": {"cccc333": "2026-10-30 09:00"}, "open": {}, "all": {442: "MERGED"},
                    "all_merge_sha": {}, "all_merged_at": {}, "all_closed_at": {}, "ledger": ledger,
                    "ledger_problems": [], "head": "cccc333", "repo": "o/r", "errors": {}, "fates_error": None,
                    "fates": {n: None for n in range(1, 100)}, "closed_rows": {70},
                    "worktrees": measure_worktrees(ledger, *([measure] if measure else []))}
            base.update(kw)
            return base

        goals = parse_threads('## GOAL g\n> 2026-01-01 00:00 "q"\n- fix · backlog #11 · split the section\n')
        plan = {"id": 1, "at": "2025-11-13 00:00", "window": "w", "change_if": None, "steps": []}

        def page(ledger, at, **kw):
            """-> (Running now, Owed — each as text without tags, the whole page, the snapshot)."""
            snap = dict(derive(goals, s(ledger, **kw), at), agenda=plan)
            raw = agenda_html(snap)
            run, owe = (raw.split("<h3>Running now</h3>", 1)[1].split("<h3>Owed", 1)[0],
                        raw.split("<h3>Owed — not being worked</h3>", 1)[1].split("</ul>", 1)[0])
            return re.sub(r"<[^>]+>", "", run), re.sub(r"<[^>]+>", "", owe), raw, snap

        ent = lambda wt, **kw: {"id": "hse-d", "what": "build slice D of backlog #11", "on_done": "d",
                                "at": "11-13 06:00", "after": ["PR #442"], "worktree": wt} | kw
        w5 = worktree("five", t0)
        run, owe, raw, snap = page([ent(w5)], minute(t0 + 5 * 60))
        case("⭐ backlog #672 FALSIFIER 1: a ledger entry whose declared worktree changed 5 min before the snapshot is "
             "under Running now as `building · last change 5 min ago` — the page never says `nothing running` or "
             "`not started`, and the session-start Owed-and-idle block does not list it",
             ("split the section" in run, "building · last change 5 min ago" in run, "nothing running" in raw,
              "not started" in raw, "split the section" in owe,
              any("split the section" in ln for ln in owed_idle_lines(snap, minute(t0 + 5 * 60)))),
             (True, True, False, False, False, False))
        w180 = worktree("three-hours", t0)
        run, owe, raw, _ = page([ent(w180)], minute(t0 + 180 * 60))
        case("⭐ backlog #672 FALSIFIER 2: one whose worktree changed 3 h before the snapshot is NOT under Running now: "
             "it is Owed as `quiet 180 min`, and its finished blocker no longer says `not started`",
             ("split the section" in run, "split the section" in owe, "quiet 180 min" in owe,
              "blocker done 10-30 (PR #442)" in owe, "not started" in raw),
             (False, True, True, True, False))
        case("⭐ backlog #672: the window is the WATCHDOG's (QUIET_MIN) — 29 min is running, 30 min is owed: two "
             "snapshot times over ONE worktree, in ONE case",
             [("split the section" in r, "split the section" in o) for r, o, _, _ in
              (page([ent(w180)], minute(t0 + m * 60)) for m in (_WD.QUIET_MIN - 1, _WD.QUIET_MIN))],
             [(True, False), (False, True)])
        gone = str(root / "removed")
        run, owe, raw, _ = page([ent(gone)], minute(t0))
        case("⭐ backlog #672: a declared worktree that is MISSING reads `worktree gone` under Owed, never running",
             ("split the section" in run, "worktree gone" in owe), (False, True))

        def broken(_path):
            raise _WD.CannotRun("the git directory is unreadable")
        _, owe_u, _, _ = page([ent(w5)], minute(t0 + 5 * 60), measure=broken)
        _, owe_a, _, _ = page([ent(w5)], minute(t0 - 10 * 60))
        case("backlog #672: a worktree whose measure FAILED, or whose change is stamped after the snapshot, is Owed "
             "and says which — never read as running",
             ("worktree NOT READ (CannotRun: the git directory is unreadable)" in owe_u,
              "worktree change stamped 10 min AFTER this snapshot" in owe_a), (True, True))
        # the two other places a ledger entry reaches Now: placed by its own goal field, and under no goal at all
        plain = lambda id_, **kw: {"id": id_, "what": "an agent builds", "on_done": "d", "at": "11-13 06:00",
                                   "worktree": w5} | kw
        run, owe, _, _ = page([plain("by-goal", goal="g"), plain("no-goal")], minute(t0 + 5 * 60))
        case("⭐ backlog #672: an entry placed by its GOAL field, and one under NO goal, are each running while their "
             "worktree builds — the two other sites, in ONE case",
             [(i in run, i in owe) for i in ("by-goal", "no-goal")], [(True, False), (True, False)])
        case("backlog #672: Running now says what it can see — open PRs AND ledger work with a building worktree",
             "open PRs, and ledger work whose declared worktree changed in the last 30 min" in run, True)
        # ── PR #606 round 1 fold ──
        sec = "%Y-%m-%d %H:%M:%S"                  # an independent copy of the reading's format, never the code's own
        stamp = lambda epoch: _dt.datetime.fromtimestamp(epoch).strftime(sec)
        _, _, _, snap5 = page([ent(w5)], minute(t0 + 5 * 60))   # ONE snapshot, building when it was taken
        _ran = lambda judge: "split the section" in re.sub(r"<[^>]+>", "", agenda_html(snap5, judge).split(
            "<h3>Running now</h3>", 1)[1].split("<h3>Owed", 1)[0])
        case("⭐ r1 Codex MAJOR 1 / Claude F1: a build is judged against the READER's clock, never the snapshot's — one "
             "snapshot taken 5 min after the change is running when read at +5 min, Owed `quiet 31 min` when the page "
             "is rendered at +31 min (agenda_html, and the whole page replaying it), and LISTED by the session-start "
             "block a day later",
             (_ran(stamp(t0 + 5 * 60)), _ran(stamp(t0 + 31 * 60)),
              "quiet 31 min" in agenda_html(snap5, stamp(t0 + 31 * 60)),
              [ln for ln in owed_idle_lines(snap5, minute(t0 + 5 * 60)) if "split the section" in ln] == [],
              any("split the section" in ln and "quiet 1445 min" in ln for ln in owed_idle_lines(snap5, minute(t0 + 1445 * 60))),
              "quiet 31 min" in render_page([snap5], minute(t0 + 31 * 60)).split("<h3>Owed", 1)[1]),
             (True, False, True, True, True, True))
        case("⭐ r1 Codex MINOR: the 30-min edge is measured in SECONDS — a change at :59 read 29 min 1 s later is "
             "building, one at :00 read 30 min later is quiet: two inputs, ONE case",
             [worktree_build({"changed": stamp(t0 + 59)}, stamp(t0 + 30 * 60))["state"],
              worktree_build({"changed": stamp(t0)}, stamp(t0 + 30 * 60))["state"],
              measure_worktrees([{"worktree": w5}])[w5]],
             ["building", "quiet", {"changed": stamp(t0)}])
        case("r1 Claude F3: the tolerance for a change stamped after the reader's clock is ONE minute — 60 s ahead is "
             "building, 61 s ahead is `ahead`: two inputs, ONE case",
             [worktree_build({"changed": stamp(t0 + 60)}, stamp(t0))["state"],
              worktree_build({"changed": stamp(t0 + 61)}, stamp(t0))["state"]], ["building", "ahead"])
        _done = [{"ref": "PR #442", "state": "done", "when": "2026-10-30 09:00"}]
        _alarm = lambda builds: owed_reason({"blockers": _done, "builds": builds}, "2026-11-20 10:00")[1]
        case("⭐ r1 Claude F2 + F3: `not started` is said ONLY when no worktree is declared — an item whose worktree is "
             "ahead, NOT READ or gone makes no such claim: four inputs, ONE case",
             ["not started" in _alarm(b) for b in ([], [{"state": "ahead", "text": "a"}],
                                                    [{"state": "unread", "text": "u"}], [{"state": "gone", "text": "g"}])],
             [True, False, False, False])
        _dw = agenda_digest(dict(derive(goals, s([plain("held", goal="g", waits="the owner's call")]),
                                        minute(t0 + 5 * 60)), agenda=plan), plan, stamp(t0 + 5 * 60))
        case("r1 Claude F3: a BUILDING item that declares a wait is not running — asked of the digest's own entry, "
             "before any fold re-gates it",
             [(x["label"], x["running"]) for x in _dw["now"] if x["label"] == "held"], [("held", False)])
        _snap_nw = dict(derive(goals, {k: v for k, v in s([ent(w5)]).items() if k != "worktrees"},
                               minute(t0 + 5 * 60)), agenda=plan)
        _raw_nw = agenda_html(_snap_nw, stamp(t0 + 5 * 60))
        case("r1 Claude F3: a source holding NO worktree readings reads the declared path as NOT READ — Owed, never "
             "running",
             ("worktree NOT READ (not measured in this snapshot)" in _raw_nw.split("<h3>Owed", 1)[1],
              "split the section" in re.sub(r"<[^>]+>", "", _raw_nw.split("<h3>Running now</h3>", 1)[1].split(
                  "<h3>Owed", 1)[0])), (True, False))
        _gpr = parse_threads('## GOAL g\n> 2026-01-01 00:00 "q"\n- fix · PR #451 · review the open work\n')
        _spr = dict(derive(_gpr, s([dict(ent(gone), what="build PR #451", after=[])],
                                    open={451: {"number": 451, "title": "open work", "isDraft": False}},
                                    all={442: "MERGED", 451: "OPEN"}), minute(t0)), agenda=plan)
        _rpr = re.sub(r"<[^>]+>", "", agenda_html(_spr, stamp(t0)).split("<h3>Running now</h3>", 1)[1].split(
            "<h3>Owed", 1)[0])
        case("⭐ r1 Codex MAJOR 3: an open PR keeps its thread running (owner 11-05 15:45), but a declared worktree that "
             "is gone is SAID on the Running line, never hidden",
             ("review the open work" in _rpr, "worktree gone" in _rpr), (True, True))
        # ── PR #606 fixture variation: every parameter this PR added is passed a SECOND value, and the difference is
        # observable — a constant in its place would produce one of the two answers below for both inputs ──
        _wk = worktree("two-min", t0)
        case("PR #606 (fixture variation): measure_worktrees reads EVERY declared worktree of the ledger it is given, "
             "once each, through the INJECTED measure — two worktrees and a duplicate, and an empty ledger",
             (measure_worktrees([{"worktree": _wk}, {"worktree": gone}, {"worktree": _wk}, {"id": "none"}],
                                measure=lambda _p: (t0 + 120) * 1_000_000_000),
              measure_worktrees([])),
             ({_wk: {"changed": stamp(t0 + 120)}, gone: {"gone": True}}, {}))
        _quiet_at = lambda lines: any("split the section" in ln and "quiet 1445 min" in ln for ln in lines)
        case("PR #606 (fixture variation): owed_idle_lines judges every worktree at `judge` when one is given — the same "
             "snapshot and `now`, judged at +5 min (building, not listed) and at +1445 min (quiet, listed)",
             (_quiet_at(owed_idle_lines(snap5, minute(t0 + 5 * 60), judge=minute(t0 + 5 * 60))),
              _quiet_at(owed_idle_lines(snap5, minute(t0 + 5 * 60), judge=stamp(t0 + 1445 * 60)))),
             (False, True))
        _log5 = root / "log5.jsonl"
        _log5.write_text(json.dumps(snap5) + "\n")
        case("PR #606 (fixture variation): owed_idle_report passes `judge` through — one log, one `now`, two judges",
             (_quiet_at(owed_idle_report(_log5, minute(t0 + 5 * 60), judge=minute(t0 + 5 * 60))),
              _quiet_at(owed_idle_report(_log5, minute(t0 + 5 * 60), judge=stamp(t0 + 1445 * 60)))),
             (False, True))
        _rp = lambda judge: "quiet 31 min" in render_page([snap5], minute(t0 + 5 * 60), judge=judge).split("<h3>Owed", 1)[1]
        case("PR #606 (fixture variation): render_page judges the agenda at `judge` when one is given, never `built` — "
             "built at +5 min, judged at +5 min (running) and at +31 min (Owed `quiet 31 min`)",
             (_rp(stamp(t0 + 5 * 60)), _rp(stamp(t0 + 31 * 60))), (False, True))

        def _wp(name, judge):
            out = root / f"{name}.html"
            with contextlib.redirect_stderr(io.StringIO()):
                write_page(out, [snap5], minute(t0 + 5 * 60), composer=[sys.executable, "-c", "pass"], judge=judge)
            # backlog #871: a page write_page did not write is a red case, never a suite abort — and red ON ITS OWN
            # (R1-CX-M1): None is neither expected value, where False would be wp-a's
            if not out.is_file():
                return None
            page = out.read_text(encoding="utf-8")
            return "<h3>Owed" in page and "quiet 31 min" in page.split("<h3>Owed", 1)[1]
        case("PR #606 (fixture variation): write_page hands `judge` to the page it writes — the same build, two judges",
             (_wp("wp-a", stamp(t0 + 5 * 60)), _wp("wp-b", stamp(t0 + 31 * 60))), (False, True))
        case("PR #606 (fixture variation): owed_reason counts idle days to `now`, from the item's OWN `since` — one item, "
             "two clocks, and a second item with no reason at all",
             [owed_reason({"since": ["2026-11-10 10:00"]}, n)[1] for n in ("2026-11-20 10:00", "2026-11-12 10:00")]
             + [owed_reason({"waits": "the owner's call"}, "2026-11-20 10:00")[:2]],
             ["no reason recorded — idle 10 days", "no reason recorded — idle 2 days", ("the owner's call (declared · NOT VERIFIED)", None)])
        # collect() takes the reading: the MAIN checkout's ledger names the worktree, the watchdog measures it
        m = root / "main"
        (m / ".claude").mkdir(parents=True)
        (m / ".git").mkdir()
        (m / ".claude" / "inflight.jsonl").write_text(
            json.dumps(ent(w5)) + "\n" + json.dumps(ent(gone, id="gone-one")) + "\n")
        (m / "docs").mkdir()
        (m / ASKS_REL).mkdir()   # dashboard-retire S1: the ask store, empty and READ
        (m / BACKLOG_REL).write_text(BACKLOG_FIXTURE)

        def run_(cmd, cwd, timeout):
            if cmd[:3] == ["git", "rev-parse", "--verify"]:   # backlog #862: origin/master's tip (no ask store)
                return 0, "0" * 40 + "\n"
            if cmd[:2] == ["git", "rev-parse"]:
                return 0, str(m / ".git") + "\n"
            if cmd[:2] in (["git", "fetch"], ["git", "refs"], ["git", "for-each-ref"], ["git", "rev-list"],
                           ["git", "--no-optional-locks"]):   # backlog #862: no branches, no changed file, R2-2:
                return 0, ""                                  # every worktree HEAD merged
            if cmd[:2] == ["git", "worktree"]:          # backlog #862: the main checkout alone
                return 0, f"worktree {m}\0HEAD 0123abcd\0branch refs/heads/master\0\0"
            if cmd[:2] == ["git", "log"]:
                return 0, "abc1234\t2026-11-03 19:09\tone (#20)\n"
            if cmd[:3] == ["gh", "pr", "list"]:
                return 0, "[]"
            if cmd[:2] == ["gh", "repo"]:
                return 0, '{"nameWithOwner": "o/r"}'
            return 1, "unexpected"
        case("⭐ backlog #672: collect() reads every DECLARED worktree through the watchdog's measure — one changed at "
             "a known minute, one missing",
             collect(m, run_, read_plans=lambda d: ([], [])).get("worktrees"),
             {w5: {"changed": stamp(t0)}, gone: {"gone": True}})

        def run_br(cmd, cwd, timeout, fetch_rc=0):   # backlog #970: an open PR's branch files row 900, master lacks it
            if cmd[:3] == ["git", "fetch", "--quiet"] and fetch_rc:
                return fetch_rc, "fatal: unable to access origin"
            if cmd[:5] == ["gh", "pr", "list", "--state", "open"]:
                # r1 (Codex High, Claude L2): PR 32 is a FORK whose head carries row 901 — it must not be attributed
                # as gh does, only the fields ASKED for come back — a field dropped from the call is absent
                asked = set(cmd[-1].split(","))
                return 0, json.dumps([{k: v for k, v in p_.items() if k in asked} for p_ in (
                    {"number": 31, "title": "t", "isDraft": False, "headRefOid": "c31" * 8, "isCrossRepository": False},
                    {"number": 32, "title": "f", "isDraft": False, "headRefOid": "f32" * 8, "isCrossRepository": True})])
            if cmd[:2] == ["git", "show"]:
                row = {f"{'c31' * 8}:{BACKLOG_REL}": "900", f"{'f32' * 8}:{BACKLOG_REL}": "901"}.get(cmd[2])
                return ((0, BACKLOG_FIXTURE.replace("| 5 |", f"| {row} | **New** | x | S | (t) | OPEN |\n| 5 |", 1))
                        if row and not fetch_rc else (128, "fatal: invalid object name"))
            return run_(cmd, cwd, timeout)
        _cbr = [collect(m, lambda c, w, t, f=f: run_br(c, w, t, f), read_plans=lambda d: ([], [])) for f in (0, 1)]
        case("⭐ backlog #970 (2): collect() asks for each open PR's head COMMIT and fork bit, reads the rows only that "
             "commit files, never a fork's; a failed fetch is named on the PR it left unread (r1 Codex High, Claude L1/L2)",
             [(c.get("branch_rows"), c.get("branch_rows_error")) for c in _cbr],
             [({900: 31}, "the backlog of open PR #32 (a fork's branch) was not read from its branch"),
              ({}, "the backlog of open PR #31 (its head c31c31c3 is not fetched: origin's branches not refreshed, "
                   "git fetch origin exited 1: fatal: unable to access origin), PR #32 (a fork's branch) was not "
                   "read from its branch")])
        # r1 Codex MAJOR 2 / Claude F5: the clock a snapshot is stamped with — and builds are judged by — is read AFTER
        # collect() has fetched and measured, so a slow fetch never turns a live builder into `ahead`
        _write_world(m, '## GOAL g\n> 2026-01-01 00:00 "q"\n- fix · backlog #11 · split the section\n')
        events, ticks = [], iter(range(100))

        def run_ev(cmd, cwd, timeout):
            events.append("run")
            return run_(cmd, cwd, timeout)

        def clock():
            events.append("clock")
            return _dt.datetime.fromtimestamp(t0 + 60 * next(ticks))
        _saved_batch = _git_batch                        # backlog #862: not a repository — every object `missing`
        globals()["_git_batch"] = _missing_batch
        try:
            with contextlib.redirect_stdout(io.StringIO()):
                _rc = main(["--snapshot"], root=m, run=run_ev, clock=clock)
        finally:
            globals()["_git_batch"] = _saved_batch
        _logged = read_log(m / LOG_REL)
        case("⭐ r1 Codex MAJOR 2 / Claude F5: --snapshot reads its clock AFTER collect's network calls and measure, and "
             "stamps the snapshot with THAT reading",
             (_rc, events[-1], _logged[-1]["at"] if _logged else None),
             (0, "clock", minute(t0 + 60 * (events.count("clock") - 1))))
    finally:
        shutil.rmtree(root, ignore_errors=True)
        if saved_env is not None:
            os.environ[_SS.MAIN_CHECKOUT_ENV] = saved_env


def _missing_batch(cmd, cwd, data: bytes, timeout) -> tuple[int, bytes]:
    """A fake `_git_batch` for a world that is not a repository: every object asked is `missing` (backlog #862)."""
    return 0, b"".join(ln + b" missing\n" for ln in data.splitlines())


def _cases_815(case) -> None:
    """backlog #815 (owner 12-04 09:27: the page said nothing was running while two agents built) and backlog #816 (an
    open PR is running whatever its worktree's age). Running now reads EVERY checkout `git worktree list` names — the
    main one excepted — and an active one no ledger entry declares is its own UNDECLARED line. Its own world: the
    checkouts are REAL directories measured by the watchdog's function, `git worktree list` is a fake `run`, and every
    stamp is against a FIXED instant."""
    import shutil, tempfile
    root = pathlib.Path(tempfile.mkdtemp(prefix="gt-815-")).resolve()
    saved_env = os.environ.pop(_SS.MAIN_CHECKOUT_ENV, None)
    try:
        t0 = 29_383_333 * 60                          # a whole minute, so every gap below is whole minutes
        minute = lambda epoch: _dt.datetime.fromtimestamp(epoch).strftime(MINUTE_FMT)

        def tree(name, epoch):
            """A git-worktree-shaped directory whose every file, git file and directory was last changed at `epoch`."""
            w = root / name
            (w / ".git").mkdir(parents=True)
            (w / ".git" / "HEAD").write_text("ref: refs/heads/x\n")
            (w / "src").mkdir()
            (w / "src" / "a.py").write_text("x\n")
            for q in (w / ".git" / "HEAD", w / "src" / "a.py", w / ".git", w / "src", w):
                os.utime(q, (epoch, epoch))
            return str(w)

        # the MAIN checkout is changed NOW (the wall clock, far after t0): read as a checkout it would be `ahead` and
        # listed — so it is listed only if the exclusion is missing
        m = root / "main"
        (m / ".claude").mkdir(parents=True)
        (m / ".git").mkdir()
        (m / "docs").mkdir()
        (m / ASKS_REL).mkdir()
        (m / BACKLOG_REL).write_text(BACKLOG_FIXTURE)
        fresh, declared, quiet = tree("side-job", t0), tree("declared", t0), tree("quiet", t0 - 180 * 60)
        gone = str(root / "pruned")
        ent = {"id": "hse-d", "what": "build slice D", "on_done": "d", "at": "11-13 06:00", "worktree": declared}
        (m / ".claude" / "inflight.jsonl").write_text(json.dumps(ent) + "\n")
        z = lambda text: text.replace("\n", "\0")   # `git worktree list --porcelain -z` (r2 R2-CX-B2): NUL-delimited
        porcelain = z("".join(f"worktree {p}\nHEAD 0123abcd\n{tail}\n\n" for p, tail in (
            (str(m), "branch refs/heads/master"), (fresh, "branch refs/heads/side-job-815"),
            (declared, "branch refs/heads/hse-d"), (quiet, "detached"),
            (gone, "branch refs/heads/old\nprunable gitdir file points to non-existent location"))))

        def run_(listing):
            def run(cmd, cwd, timeout):
                if cmd[:3] == ["git", "worktree", "list"]:
                    return listing
                if cmd[:2] == ["git", "rev-parse"]:
                    return 0, str(m / ".git") + "\n"
                if cmd[:2] == ["git", "fetch"]:
                    return 0, ""
                if cmd[:2] == ["git", "log"]:
                    return 0, "abc1234\t2026-11-03 19:09\tone (#20)\n"
                if cmd[:3] == ["gh", "pr", "list"]:
                    return 0, "[]"
                if cmd[:2] == ["gh", "repo"]:
                    return 0, '{"nameWithOwner": "o/r"}'
                return 1, "unexpected"
            return run

        goals = parse_threads('## GOAL g\n> 2026-01-01 00:00 "q"\n- fix · backlog #11 · split the section\n')
        plan = {"id": 1, "at": "2025-11-13 00:00", "window": "w", "change_if": None, "steps": []}
        strip = lambda raw: re.sub(r"<[^>]+>", "", raw)

        def page(listing, at):
            """-> (Running now as text, the whole page as text, the snapshot) for one `git worktree list` answer."""
            src = collect(m, run_(listing), read_plans=lambda d: ([], []))
            snap = dict(derive(goals, src, minute(at)), agenda=plan)
            raw = agenda_html(snap, minute(at))
            return strip(raw.split("<h3>Running now</h3>", 1)[1].split("<h3>Owed", 1)[0]), strip(raw), snap

        run5, all5, snap5 = page((0, porcelain), t0 + 5 * 60)
        case("⭐ backlog #815 FALSIFIER: an active checkout NO ledger entry declares is listed under Running now by its "
             "branch, marked UNDECLARED, with its path and how recently it changed — never hidden",
             ("side-job-815" in run5, "UNDECLARED — no ledger entry declares" in run5, fresh in run5, "building · last change 5 min ago" in run5),
             (True, True, True, True))
        case("⭐ backlog #815: a checkout a ledger entry DECLARES joins that entry (one line, never a second UNDECLARED "
             "one); the MAIN checkout is never listed; a quiet or pruned checkout is not running",
             ([c["path"] for c in snap5.get("checkouts_active") or []], run5.count(declared), "hse-d" in run5,
              str(m) in run5, "master" in run5, quiet in run5, gone in run5, "UNDECLARED" in all5.split("Owed — not being worked", 1)[1]),
             ([fresh, declared], 0, True, False, False, False, False, False))
        run180, _, _ = page((0, porcelain), t0 + 180 * 60)
        _replay = strip(agenda_html(snap5, minute(t0 + 180 * 60)).split("<h3>Running now</h3>", 1)[1].split("<h3>Owed", 1)[0])
        case("⭐ backlog #815: ONE undeclared checkout at two ages — 5 min (listed) and 3 h (not running) — in ONE case; "
             "and the 5-min snapshot READ 3 h later no longer lists it (judged at the reader's clock)",
             ("side-job-815" in run5, "side-job-815" in run180, "side-job-815" in _replay), (True, False, False))
        runx, allx, snapx = page((128, "fatal: not a git repository"), t0 + 5 * 60)
        case("⭐ backlog #815: an unreadable `git worktree list` is a ⚠ CANNOT RUN line under Running now — never an "
             "empty section, never `nothing running`, and the recap never says nothing is running",
             ("⚠ CANNOT RUN" in runx, "git worktree list exited 128" in runx, "nothing running" in allx.lower(),
              "side-job-815" in runx, "hse-d" in runx),
             (True, True, False, False, True))
        run_q, all_q, _ = page((128, "fatal: not a git repository"), t0 + 180 * 60)   # the declared one is quiet now
        _bare = {"now": [], "stray": [], "focus": {}, "left": 0}
        case("⭐ backlog #815: with NOTHING declared running and the checkouts unread, neither the section nor the recap "
             "says nothing is running — the recap says CANNOT RUN; with the checkouts read, it says `Nothing`",
             ("⚠ CANNOT RUN" in run_q, "nothing running" in all_q.lower(),
              agenda_recap(dict(_bare, checkouts_unread="git worktree list exited 128")),
              agenda_recap(_bare)),
             (True, False, "No declared work is running or owed (⚠ CANNOT RUN: the checkouts were not read); no step "
                           "of the plan is left.", "Nothing is running or owed; no step of the plan is left."))
        def no_main(cmd, cwd, timeout):
            return (1, "fatal: not a git repository") if cmd[:2] == ["git", "rev-parse"] else run_((0, porcelain))(
                cmd, cwd, timeout)
        case("backlog #815: when the main checkout cannot be named, the checkouts are CANNOT RUN and say why — never "
             "listed from somewhere else",
             (collect(m, no_main, read_plans=lambda d: ([], [])).get("checkouts_error") or "")[:36],
             "the main checkout could not be named")
        case("backlog #815: an EMPTY `git worktree list` (not even the main checkout) is CANNOT RUN too, never none",
             "⚠ CANNOT RUN" in page((0, ""), t0 + 5 * 60)[0], True)
        case("backlog #815 (fixture variation): parse_worktree_list reads each record's path and branch — a detached "
             "head has none, a bare record is dropped, a prunable one is KEPT (R1-CX-B1) — over two listings",
             (parse_worktree_list(porcelain), parse_worktree_list(z("worktree /b\nbare\n\nworktree /c\nHEAD 1\n"
                                                                      "branch refs/heads/feat/x\n"))),
             ([{"path": str(m), "branch": "master"}, {"path": fresh, "branch": "side-job-815"},
               {"path": declared, "branch": "hse-d"}, {"path": quiet, "branch": None}, {"path": gone, "branch": "old"}],
              [{"path": "/c", "branch": "feat/x"}]))

        # backlog #815 round 1 (R1-*): each world below is a way active work stayed invisible, or the page stalled
        def page_with(ledger, paths, at, goal_text=None, listing=None):
            """-> (Running now, the whole page, the snapshot) for THIS ledger and these listed (path, branch) checkouts
            beside the main one; the block's own ledger is put back after."""
            (m / ".claude" / "inflight.jsonl").write_text("".join(json.dumps(e) + "\n" for e in ledger))
            listing = z(listing or "".join(f"worktree {p}\nHEAD 0123abcd\nbranch refs/heads/{b}\n\n"
                                           for p, b in [(str(m), "master")] + list(paths)))
            try:
                src = collect(m, run_((0, listing)), read_plans=lambda d: ([], []))
            finally:
                (m / ".claude" / "inflight.jsonl").write_text(json.dumps(ent) + "\n")
            snap = dict(derive(parse_threads(goal_text) if goal_text else goals, src, minute(at)), agenda=plan)
            raw = agenda_html(snap, minute(at))
            return strip(raw.split("<h3>Running now</h3>", 1)[1].split("<h3>Owed", 1)[0]), strip(raw), snap

        two_threads = ('## GOAL g\n> 2026-01-01 00:00 "q"\n- fix · backlog #11 · split the section\n'
                       '- fix · PR #20 · the merged work\n')
        w_merged, w_live, w_placed = tree("merged-wt", t0), tree("live-wt", t0), tree("placed-wt", t0)
        _e = lambda i, what, wt, **kw: {"id": i, "what": what, "on_done": "d", "at": "11-13 06:00", "worktree": wt} | kw
        run_b1, _, _ = page_with([_e("fu", "follow-up to PR #20", w_merged), _e("live", "work on backlog #11", w_live),
                                  _e("pl", "placed work", w_placed, goal="g")],
                                 [(w_merged, "follow-up-20"), (w_live, "live-11"), (w_placed, "placed-g")],
                                 t0 + 5 * 60, two_threads)
        case("⭐ R1-CL-B1 FALSIFIER: a building checkout whose ledger entry names only a MERGED thread is listed (the entry "
             "never reaches the page), marked as declared by that entry; one whose entry is LISTED — on a live thread, "
             "or placed by its goal — joins it, never a second line",
             ("follow-up-20" in run_b1, "declared by fu" in run_b1, "live-11" in run_b1, "placed-g" in run_b1,
              "UNDECLARED —" in run_b1, run_b1.count("building · last change 5 min ago")),
             (True, True, False, False, False, 3))
        w_owner = tree("owner-wt", t0)
        run_ow, _, _ = page_with([_e("ow", _SS.OWNER_MARKER + " pick the design", w_owner)], [(w_owner, "owner-b")],
                                 t0 + 5 * 60)
        case("⭐ R1-CL-B1 (owner-wait route): a building checkout whose entry waits on the OWNER (listed nowhere under "
             "Running now or Owed) is listed, marked as declared by that entry",
             ("owner-b" in run_ow, "declared by ow" in run_ow, "building · last change 5 min ago" in run_ow),
             (True, True, True))
        # backlog #996 r1 CX-M1: the stray-checkout row names its declaring entries, so it carries their done-when
        # sentence like every other ledger site — two entries at two distinct inputs (met; undeclared), in ONE case
        w_dw1, w_dw2 = tree("dw-met-wt", t0), tree("dw-none-wt", t0)
        run_dw, _, _ = page_with([_e("dwm", _SS.OWNER_MARKER + " pick one", w_dw1, done_when=["PR #20"]),
                                  _e("dwn", _SS.OWNER_MARKER + " pick two", w_dw2)],
                                 [(w_dw1, "dw-met-b"), (w_dw2, "dw-none-b")], t0 + 5 * 60)
        case("⭐ backlog #996 r1 CX-M1: a Running-now checkout row declared by a ledger entry listed nowhere else carries "
             "that entry's sentence beside its id — `DONE? (PR #20 done …)` for a met done-when, NOT VERIFIED for none",
             ("dwm: ⏳ in flight · DONE? (PR #20 done" in run_dw, "dwn: NOT VERIFIED — hand-written" in run_dw,
              "dwm: NOT VERIFIED" in run_dw, "declared by dwm" in run_dw),
             (True, True, False, True))
        w_prun = tree("prunable-wt", t0)
        prun_listing = (f"worktree {m}\nHEAD 1\nbranch refs/heads/master\n\nworktree {w_prun}\nHEAD 1\n"
                        f"branch refs/heads/prun-b\nprunable gitdir file points to non-existent location\n\n"
                        f"worktree {gone}\nHEAD 1\nbranch refs/heads/old\nprunable gitdir file points to non-existent "
                        "location\n\n")
        run_pr, _, _ = page_with([], [], t0 + 5 * 60, listing=prun_listing)
        case("⭐ R1-CX-B1: a PRUNABLE record whose directory still exists is measured and listed (git's word is about its "
             "gitdir link, not its files); one whose directory is gone is not",
             ("prun-b" in run_pr, run_pr.count("building · last change 5 min ago"), gone in run_pr),
             (True, 1, False))
        import threading, time
        w_slow = tree("slow-wt", t0)

        def budget(seconds):
            release = threading.Event()

            def slow(p):
                if p == w_slow:
                    release.wait(0.3)
                return t0 * 10 ** 9
            begun = time.monotonic()
            got = measure_worktrees([{"worktree": w_live}, {"worktree": w_slow}, {"worktree": w_merged}], slow,
                                    budget_s=seconds)
            took = time.monotonic() - begun
            release.set()
            return ([sorted(got[p]) for p in (w_live, w_slow, w_merged)],
                    (got[w_merged].get("unread") or "")[:27], took < 0.25)
        case("⭐ R1-CX-B2/R1-CL-M1: the measuring pass has a TOTAL time budget — with a measurement stalled past it, the "
             "checkouts not measured in time read NOT READ (kept, never dropped) and the pass returns on time; with "
             "room, every one is measured",
             (budget(0.1), budget(2)[0]),
             (([["changed"], ["unread"], ["unread"]], "not measured within 0.1 s (", True),
              [["changed"], ["changed"], ["changed"]]))
        w_real = tree("real-wt", t0)
        w_ln = str(root / "real-ln")
        os.symlink(w_real, w_ln)
        (m / ".claude" / "worktrees").mkdir(parents=True, exist_ok=True)
        w_rel = tree("main/.claude/worktrees/rel", t0)
        run_id, _, snap_id = page_with([_e("ln", "symlinked work", w_ln), _e("rel", "relative work",
                                                                               ".claude/worktrees/rel")],
                                       [(w_real, "ln-b"), (w_rel, "rel-b")], t0 + 5 * 60)
        calls = []
        one = measure_worktrees([{"worktree": w_ln}, {"worktree": w_real}], lambda p: calls.append(p) or t0 * 10 ** 9)
        rel = ".claude/worktrees/rel"   # the same relative path against two bases: only the main checkout holds it
        at_main, at_root = (measure_worktrees([{"worktree": rel}], lambda p: t0 * 10 ** 9, base=b)[rel]
                            for b in (str(m), str(root)))
        case("⭐ R1-CX-M1/R1-CL-L1: a ledger path that is a SYMLINK to a listed checkout, and one RELATIVE to the main "
             "checkout, each join their checkout (no UNDECLARED line); one directory is measured once",
             ("ln-b" in run_id, "rel-b" in run_id, "UNDECLARED —" in run_id,
              run_id.count("building · last change 5 min ago"), len(calls), one[w_ln]["changed"] == one[w_real]["changed"],
              at_main.get("real") == os.path.realpath(w_rel), "changed" in at_main, at_root.get("gone")),
             (False, False, False, 2, 1, True, True, True, True))
        case("⭐ R1-CX-M2/R1-CL-N1: the MAIN checkout is found by PATH, not position — listed second it is still "
             "excluded; a BARE main record leaves the linked checkout after it; a listing that never names the main "
             "checkout is CANNOT RUN",
             (list_checkouts(m, lambda c, d, t: (0, z(f"worktree /a\nHEAD 1\nbranch refs/heads/a\n\nworktree {m}\n"
                                                      "HEAD 1\nbranch refs/heads/master\n"))),
              list_checkouts(pathlib.Path("/repo.git"), lambda c, d, t: (0, z("worktree /repo.git\nbare\n\nworktree "
                                                                           "/active\nHEAD 1\nbranch refs/heads/x\n"))),
              (list_checkouts(m, lambda c, d, t: (0, z("worktree /a\nHEAD 1\n")))[1] or "")[:45]),
             (([{"path": "/a", "branch": "a"}], None), ([{"path": "/active", "branch": "x"}], None),
              "git worktree list did not name the main check"))
        # backlog #982: 99 archived worktrees, still registered, ate the measuring budget and left every live one
        # NOT READ (2026-12-16). r1 CX-H3: only a RECORDED move is skipped — a live checkout under the archive
        # directory (`live`) and a sibling named like it (`arcx/new`) are listed.
        arc = str(pathlib.Path(m).parent / "arc")
        lst982 = z(f"worktree {m}\nHEAD 1\nbranch refs/heads/master\n\nworktree {arc}/old\nHEAD 1\nbranch refs/heads/"
                   f"old\n\nworktree {arc}/live\nHEAD 1\nbranch refs/heads/live\n\nworktree {arc}/redo\nHEAD 1\n"
                   f"branch refs/heads/redo\n\nworktree {arc}x/new\nHEAD 1\nbranch refs/heads/new\n")
        case("⭐ backlog #982: a checkout the archiver RECORDS moving is not listed, so it is never measured; a live one "
             "under the archive directory, and one whose name only starts with it, are listed (r1 CX-H3)",
             list_checkouts(m, lambda c, d, t: (0, lst982), archived={f"{arc}/old": "1"}),
             ([{"path": f"{arc}/live", "branch": "live"}, {"path": f"{arc}/redo", "branch": "redo"},
               {"path": f"{arc}x/new", "branch": "new"}], None))
        log982 = m / ".claude" / "pruned-worktrees" / "log.tsv"
        log982.parent.mkdir(parents=True, exist_ok=True)
        log982.write_text("".join("\t".join(["t", n, n, "1", out, f"/wt/{n}", f"{arc}/{n}", "-"]) + "\n" for n, out in (
            ("old", "archiving"), ("old", "archived"), ("live", "archiving"), ("redo", "archived"),
            ("redo", "failed rc=128"))))
        try:
            case("⭐ backlog #982 r1 CX-H3: by default the record is the archiver's own log — DONE moves only: never an "
                 "'archiving' line alone (a deadline can leave no move), never one a later FAILED line undid",
                 list_checkouts(m, lambda c, d, t: (0, lst982)),
                 ([{"path": f"{arc}/live", "branch": "live"}, {"path": f"{arc}/redo", "branch": "redo"},
                   {"path": f"{arc}x/new", "branch": "new"}], None))
            # r3 CX-H1: the record for `{arc}/old` names HEAD 1; a DIFFERENT worktree later registered at that same
            # path (HEAD 2) is not the one moved, so it is listed. The twin above (HEAD 1) is the adjacent negative.
            case("⭐ backlog #982 r3 CX-H1: a checkout registered at a recorded archive path is skipped only at the HEAD "
                 "the move recorded — a different worktree at that path (another HEAD) is listed",
                 list_checkouts(m, lambda c, d, t: (0, lst982.replace(f"{arc}/old\0HEAD 1\0", f"{arc}/old\0HEAD 2\0")))[0][:1],
                 [{"path": f"{arc}/old", "branch": "old"}])
        finally:
            log982.unlink()
        real_sib = _sibling

        def broken_sib(name):
            if name == "gen-work-lines":
                raise SyntaxError("planted")
            return real_sib(name)
        globals()["_sibling"] = broken_sib
        try:
            got982 = list_checkouts(m, lambda c, d, t: (0, lst982))
        except Exception as exc:   # noqa: BLE001 - the escape IS this case's failure, named, not a crashed suite
            got982 = ("RAISED", repr(exc))
        finally:
            globals()["_sibling"] = real_sib
        case("⭐ backlog #982 r1 CL-L2: an archiver that cannot be imported is CANNOT RUN, never an exception",
             (got982[0], (got982[1] or "")[:58]),
             (None, "the archiver's record of archived checkouts could not be r"))
        w_ahead, w_nogit = tree("ahead-wt", t0 + 120 * 60), root / "nogit-wt"
        w_nogit.mkdir()
        (w_nogit / "a.py").write_text("x\n")
        w_live953 = tree("live953-wt", t0)
        run_l3, all_l3, snap_l3 = page_with([], [(w_ahead, "ahead-b"), (str(w_nogit), "nogit-b"),
                                                 (w_live953, "live-953")], t0 + 5 * 60)
        _raw_l3 = agenda_html(snap_l3, minute(t0 + 5 * 60)).split("<h3>Running now</h3>", 1)[1].split("<h3>Owed", 1)[0]
        _rows_l3 = strip(_raw_l3.split("</ul>", 1)[0])      # the Running-now ROWS, without the lines after them
        _nr_l3 = [ln for ln in run_l3.split("\n") if "NOT READ" in ln]
        _txt_l3 = [t for k, t in agenda_context(snap_l3, snap_l3["agenda"]) if "NOT READ" in t]
        case("⭐ backlog #953 FALSIFIER (R1-CL-L3): an undeclared checkout whose time is in the FUTURE, or that cannot be "
             "read, is NOT a Running-now row — it is named on ONE `N checkouts NOT READ` line under the section (kept, "
             "never dropped), in --print too; a BUILDING undeclared checkout beside them stays a row; neither NOT READ "
             "one is counted running or owed",
             ("live-953" in _rows_l3, "ahead-b" in _rows_l3, "nogit-b" in _rows_l3, "NOT READ" in _rows_l3,
              len(_nr_l3), all(b in (_nr_l3 or [""])[0] for b in ("2 checkouts NOT READ", "ahead-b", "nogit-b")),
              len(_txt_l3), all(b in (_txt_l3 or [""])[0] for b in ("2 checkouts NOT READ", "ahead-b", "nogit-b")),
              re.search(r"1 running and 0 owed across \d+ goals? \(⚠ 2 checkouts NOT READ\)", all_l3) is not None),
             (True, False, False, False, 1, True, 1, True, True))
        run_l3b, _, _ = page_with([], [(w_ahead, "ahead-b")], t0 + 5 * 60)
        case("backlog #953: with ONLY a NOT READ checkout, Running now never says `nothing running`, and the recap never "
             "says Nothing — it says the count",
             ("nothing running" in run_l3b.lower(), "ahead-b" in run_l3b,
              agenda_recap(dict(_bare, checkouts_not_read=[{"label": "x", "why": "w"}]))),
             (False, True, "No declared work is running or owed (⚠ 1 checkout NOT READ); no step of the plan is left."))
        _nr1 = not_read_line([{"label": "a", "why": "w1"}, {"label": "b", "why": "w2"}, {"label": "c", "why": "w1"}])
        case("backlog #953 (fixture variation): the NOT READ line groups the checkouts by WHY, in first-seen order, and "
             "says the count; none -> no line; ONE -> singular",
             (_nr1, not_read_line([]), not_read_line([{"label": "x", "why": "w"}])),
             ("⚠ 3 checkouts NOT READ (not counted as running, and not known to be idle): a, c (w1); b (w2)", None,
              "⚠ 1 checkout NOT READ (not counted as running, and not known to be idle): x (w)"))

        # backlog #815 round 2 (R2-*): a path lookup that hangs, a path git prints across two lines, a checkout counted twice
        hang = threading.Event()

        def stuck(p):
            """realpath, except that the slow checkout's lookup does not return (an Event no one sets until the case
            ends; capped at 3 s so a regression reads red instead of hanging the suite)."""
            if os.path.normpath(p) == w_slow:
                hang.wait(3)
            return os.path.realpath(p)
        slow_listing = (f"worktree {m}\nHEAD 1\nbranch refs/heads/master\n\nworktree {w_slow}\nHEAD 1\n"
                        "branch refs/heads/slow-b\n\n").replace("\n", "\0")
        begun = time.monotonic()
        got_b1 = measure_worktrees([{"worktree": w_live}, {"worktree": w_slow}], lambda p: t0 * 10 ** 9, budget_s=0.1,
                                   resolve=stuck)
        took_m = time.monotonic() - begun
        begun = time.monotonic()
        lst_b1, why_b1 = list_checkouts(m, lambda c, d, t: (0, slow_listing), resolve=stuck,   # the SHARED deadline
                                        deadline=time.monotonic() + 0.1)
        took_l = time.monotonic() - begun
        # the other spelling of each bound: the measure under the SHARED deadline, the listing under its own budget
        begun = time.monotonic()
        got_b1d = measure_worktrees([{"worktree": w_slow}], lambda p: t0 * 10 ** 9, resolve=stuck,
                                    deadline=time.monotonic() + 0.2)
        lst_b1b, why_b1b = list_checkouts(m, lambda c, d, t: (0, slow_listing), resolve=stuck, budget_s=0.2)
        took_d = time.monotonic() - begun
        hang.set()
        case("⭐ R2-CX-B1: a path lookup that never returns is inside the measuring pass's deadline — the pass returns on "
             "time with that checkout NOT READ and the others measured; a listing whose paths cannot be resolved by "
             "the shared deadline is CANNOT RUN, on time",
             (sorted(got_b1[w_live]), (got_b1[w_slow].get("unread") or "")[:27], took_m < 0.6,
              lst_b1, (why_b1 or "")[:40], took_l < 0.6,
              (got_b1d[w_slow].get("unread") or "")[:22], lst_b1b, (why_b1b or "")[:60], took_d < 1.0),
             (["changed"], "not measured within 0.1 s (", True,
              None, "the checkouts git listed were not resolv", True,
              "not measured within 0.", None, "the checkouts git listed were not resolved within 0.2 s (the", True))
        import subprocess
        g_main = root / "git-main"
        g_main.mkdir()

        def git(*a):
            subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@t", "-c", "init.defaultBranch=master", *a],
                           cwd=g_main, capture_output=True, stdin=subprocess.DEVNULL, check=True, timeout=60)
        nl = str(root / "active\ncheckout")
        git("init", "-q")
        git("commit", "-q", "--allow-empty", "-m", "x")
        git("worktree", "add", "-q", "-b", "nl-815", nl)
        lst_nl, why_nl = list_checkouts(g_main, _SS._run)
        got_nl = measure_worktrees([{"worktree": c["path"]} for c in lst_nl or []])
        case("⭐ R2-CX-B2: a REAL git worktree whose path holds a NEWLINE is listed whole (the NUL-delimited listing) and "
             "measured — never split into a path that reads gone",
             (lst_nl, why_nl, sorted(got_nl.get(nl) or {})),
             ([{"path": nl, "branch": "nl-815"}], None, ["changed"]))
        w_same = tree("same-wt", t0)
        _one_co = page_with([_e("m1-a", "first half", w_same, goal="g"), _e("m1-b", "second half", w_same, goal="g")],
                            [(w_same, "same-b")], t0 + 5 * 60)
        _two_co = page_with([_e("m1-a", "first half", w_live, goal="g"), _e("m1-b", "second half", w_placed, goal="g")],
                            [(w_live, "live-b"), (w_placed, "placed-b")], t0 + 5 * 60)
        case("⭐ R2-CX-M1: the running count's unit is the CHECKOUT — two listed items carrying ONE checkout are both "
             "listed and count once; two items on two checkouts count twice",
             [("m1-a" in r, "m1-b" in r, "1 running and 0 owed" in a, "2 running and 0 owed" in a)
              for r, a, _ in (_one_co, _two_co)],
             [(True, True, True, False), (True, True, False, True)])

        # backlog #816: an open PR is running whatever its worktree's age; its CI state is the line's detail
        gpr =parse_threads('## GOAL g\n> 2026-01-01 00:00 "q"\n- fix · PR #451 · review the open work\n')
        opened = {451: {"number": 451, "title": "open work", "isDraft": False,
                        "statusCheckRollup": [{"conclusion": "SUCCESS"}, {"status": "IN_PROGRESS"}]},
                  452: {"number": 452, "title": "stray work", "isDraft": False,
                        "statusCheckRollup": [{"conclusion": "FAILURE"}]}}

        def pr_run(wt, at):
            src = {"merged_by_pr": {}, "merged_rows": [], "merged_at": {}, "open": opened, "all": {451: "OPEN", 452: "OPEN"},
                   "all_merge_sha": {}, "all_merged_at": {}, "all_closed_at": {}, "ledger_problems": [],
                   "ledger": [{"id": "pr-451", "what": "build PR #451", "on_done": "d", "at": "11-13 06:00",
                               "worktree": wt}],
                   "head": "c", "repo": "o/r", "errors": {}, "fates_error": None, "fates": {}, "closed_rows": set()}
            src["worktrees"] = measure_worktrees(src["ledger"])
            snap = dict(derive(gpr, src, minute(at)), agenda=plan)
            return strip(agenda_html(snap, minute(at)).split("<h3>Running now</h3>", 1)[1].split("<h3>Owed", 1)[0])
        case("⭐ backlog #816 REGRESSION GUARD (not the #816 fix — owner card A 11-05 already held): an open PR stays under "
             "Running now at TWO worktree ages — changed 5 min ago and quiet 3 h — in ONE case; its line, and an open PR "
             "no goal declares, carry the CI state",
             [("review the open work" in r, "PR #451 CI: 1 pending · 1 pass" in r, "PR #452 CI: 1 fail" in r)
              for r in (pr_run(declared, t0 + 5 * 60), pr_run(declared, t0 + 180 * 60))],
             [(True, True, True), (True, True, True)])
    finally:
        shutil.rmtree(root, ignore_errors=True)
        if saved_env is not None:
            os.environ[_SS.MAIN_CHECKOUT_ENV] = saved_env


def _cases_996_t2(case) -> None:
    """backlog #996 Task 2 (goal-tree true status): `eval_done_when`, the evaluator of a ledger entry's DECLARED
    finish line. Its own small world, so no case here passes for a reason another block's fixture supplies. `fates`
    holds every Items row in the REAL shape `row_fates` returns (`None` for a live row)."""
    def s(**kw):
        base = {"merged_by_pr": {442: "cccc333"}, "merged_rows": [("cccc333", 442, "kinds (backlog #70) (#442)")],
                "merged_at": {"cccc333": "2026-10-30 09:00"},
                "open": {451: {"number": 451, "title": "open work", "isDraft": False}},
                "all": {442: "MERGED", 451: "OPEN", 460: "CLOSED"}, "all_merge_sha": {}, "all_merged_at": {},
                "all_closed_at": {460: "2026-11-02 08:00"}, "ledger": [], "ledger_problems": [],
                "head": "cccc333", "repo": "o/r", "errors": {}, "fates_error": None,
                "fates": {n: None for n in range(1, 100)}, "closed_rows": {70}, "branch_rows": {}}
        base.update(kw)
        return base

    def dw(value, **kw):
        """The verdict, or the exception it raised — a raise is that case's [FAIL], never the end of the run."""
        try:
            return eval_done_when({"id": "e", "done_when": value}, s(**kw))
        except Exception as exc:  # noqa: BLE001 — reported as the case's got, so it cannot pass
            return ("raised", type(exc).__name__)

    case("⭐ backlog #996 T2 row 1: no declaration — the key absent, then `[]` (the writer said none) — is DW_NONE both",
         (eval_done_when({"id": "e"}, s()), dw([])), ((DW_NONE, ""), (DW_NONE, "")))
    case("⭐ backlog #996 T2 row 2: every ref landed (a merged PR, a closed row) is DW_MET; the evidence names both and "
         "the PR's merge time",
         dw(["PR #442", "backlog #70"]), (DW_MET, "PR #442 done 10-30 09:00; backlog #70 done 10-30 09:00"))
    case("⭐ backlog #996 T2 row 3: one ref still open is DW_OPEN; the evidence names ONLY the open one",
         dw(["PR #442", "PR #451"]), (DW_OPEN, "PR #451 open"))
    _f4 = {n: None for n in range(1, 100)}
    case("⭐ backlog #996 T2 row 4: a fated row (superseded, then withdrawn) is DW_DEAD as of this build; the evidence is "
         "`backlog #N <fate word>`, never `done`, never `never`",
         [dw(["backlog #80"], fates={**_f4, 80: (w, "→ backlog #41")}) for w in ("superseded", "withdrawn")],
         [(DW_DEAD, "backlog #80 superseded"), (DW_DEAD, "backlog #80 withdrawn")])
    case("⭐ backlog #996 T2 row 5: kind is part of identity — PR #40 declared with backlog row 40 closed and PR 40 open; "
         "then backlog #40 declared with PR 40 merged and row 40 open — DW_OPEN both ways",
         (dw(["PR #40"], closed_rows={40}, merged_rows=[("dddd444", 39, "x (backlog #40) (#39)")],
             open={40: {"number": 40, "title": "t", "isDraft": False}})[0],
          dw(["backlog #40"], merged_by_pr={40: "eeee555"}, closed_rows=set())[0]),
         (DW_OPEN, DW_OPEN))
    case("⭐ backlog #996 T2 row 6: ONE entry driven at two inputs — its PR open, then merged — is DW_OPEN, then DW_MET",
         (dw(["PR #451"])[0], dw(["PR #451"], merged_by_pr={442: "cccc333", 451: "ffff666"})[0]), (DW_OPEN, DW_MET))
    case("backlog #996 T2 row 7: a PR closed without merging is DW_DEAD",
         dw(["PR #460"]), (DW_DEAD, "PR #460 closed unmerged"))
    case("⭐ backlog #996 T2 row 8: the merged log AND the PR list both unread is DW_UNREAD for a PR, never met",
         dw(["PR #442"], merged_by_pr=None, errors={"merged": "log not read", "gh": "list not read"}),
         (DW_UNREAD, "PR #442 state not read"))
    case("⭐ backlog #996 T2 row 8b: only the PR list unread — a PR on master's merged log reads DW_MET; one NOT on it "
         "reads DW_UNREAD, in the same case",
         (dw(["PR #442"], errors={"gh": "list not read"})[0], dw(["PR #451"], errors={"gh": "list not read"})[0]),
         (DW_MET, DW_UNREAD))
    case("backlog #996 T2 row 9: the backlog unread (closed_rows and fates None) is DW_UNREAD though a PR beside it merged",
         dw(["PR #442", "backlog #70"], closed_rows=None, fates=None), (DW_UNREAD, "backlog #70 state not read"))
    case("backlog #996 T2 row 10: a row number not in Items is DW_UNREAD (`state not read`, as `after` shows it)",
         dw(["backlog #99999"]), (DW_UNREAD, "backlog #99999 state not read"))
    case("backlog #996 T2 row 11: a PR past the list limit (notfound) is DW_UNREAD, never DW_DEAD",
         dw(["PR #777"]), (DW_UNREAD, "PR #777 state not read"))
    case("⭐ backlog #996 T2 row 12: unread beats dead beats open beats met — one ref of each is DW_UNREAD",
         dw(["PR #442", "PR #451", "PR #460", "backlog #99999"]), (DW_UNREAD, "backlog #99999 state not read"))
    case("⭐ backlog #996 T2 row 13: an OPEN row (in fates as None, not in closed_rows) is DW_OPEN",
         dw(["backlog #12"]), (DW_OPEN, "backlog #12 open"))
    case("backlog #996 T2 row 14: a row filed on an open branch (branch_rows) is DW_OPEN",
         dw(["backlog #500"], branch_rows={500: 31}), (DW_OPEN, "backlog #500 open"))
    case("⭐ backlog #996 T2 row 15: a damaged value never crashes — a string, a list holding a list, a list holding a "
         "number — DW_UNREAD each, the evidence naming the cleaned value",
         [dw(v) for v in ("PR #7", [["PR", 7]], [7])],
         [(DW_UNREAD, "PR #7 state not read"), (DW_UNREAD, "['PR', 7] state not read"),
          (DW_UNREAD, "7 state not read")])
    case("⭐ backlog #996 T2 row 16: a FALSY damaged value (null, false, 0, \"\", {}) is DW_UNREAD — damaged, not "
         "undeclared; the absent key and `[]` are DW_NONE",
         ([dw(v)[0] for v in (None, False, 0, "", {})], eval_done_when({"id": "e"}, s())[0], dw([])[0]),
         ([DW_UNREAD] * 5, DW_NONE, DW_NONE))
    case("⭐ backlog #996 T2 row 17 (r1 CL-M1): a PR merged into ANOTHER branch (gh says MERGED, master's log does not "
         "name it) is DW_OPEN, its evidence `not on master's log`; the SAME PR on master's log is DW_MET, in one case",
         (dw(["PR #470"], all={442: "MERGED", 451: "OPEN", 460: "CLOSED", 470: "MERGED"}),
          dw(["PR #470"], all={442: "MERGED", 451: "OPEN", 460: "CLOSED", 470: "MERGED"},
             merged_by_pr={442: "cccc333", 470: "abab470"})[0]),
         ((DW_OPEN, "PR #470 merged — not on master's log"), DW_MET))


def _cases_996_t3(case) -> None:
    """backlog #996 Task 3 (goal-tree true status): the done-when verdict on every ledger item, IN PLACE — an
    annotation, never a placement (the Phase 6 retreat, fired at round 4) — and `done_note`, the one sentence. Its own
    small world: two goals, `g` with one open row (backlog #12, no PR) and `h` with one merged PR (#442)."""
    import hashlib
    NOW, AT = "2026-11-02 10:00", "10-30 08:00"
    W = _SS.KIND_WAIT
    G = ('## GOAL g\n> 2026-01-01 00:00 "q"\n- fix · backlog #12 · split it\n'
         '## GOAL h\n> 2026-01-01 00:00 "q2"\n- side · PR #442 · old work\n')
    goals = parse_threads(G)

    def s(**kw):
        base = {"merged_by_pr": {442: "cccc333"}, "merged_rows": [("cccc333", 442, "kinds (#442)")],
                "merged_at": {"cccc333": "2026-10-30 09:00"}, "open": {},
                "all": {442: "MERGED", 451: "OPEN", 460: "CLOSED"}, "all_merge_sha": {}, "all_merged_at": {},
                "all_closed_at": {460: "2026-11-02 08:00"}, "ledger": [], "ledger_problems": [],
                "head": "cccc333", "repo": "o/r", "errors": {}, "fates_error": None,
                "fates": {n: None for n in range(1, 100)}, "closed_rows": set(), "branch_rows": {}}
        base.update(kw)
        return base

    def row12():
        return dict(_item("decision", "backlog", "backlog #12", None, "pick A or B", (12, "decision")), row=12)

    def world(ledger, rows=(), **kw):
        """A src as `collect` hands it: NEEDS YOU built from the same ledger, consolidated."""
        return s(ledger=ledger, needs=consolidate(list(rows) + needs_from_ledger(ledger)), **kw)

    def snap(ledger, rows=(), at=NOW, **kw):
        return derive(goals, world(ledger, rows, **kw), at)

    def thread(sn, slug="g"):
        return next(g for g in sn["goals"] if g["slug"] == slug)["threads"][0]

    def placed(sn, slug="h"):
        return next(g for g in sn["goals"] if g["slug"] == slug).get("placed") or []

    def verdicts(items):
        return [(u.get("id", u.get("ref")), (u.get("dw") or [None])[0]) for u in items]

    def need(sn, ref):
        return next((n for n in sn["needs"] if n.get("ref") == ref), {"missing": ref})

    MET, OPEN, DEAD = ["PR #442"], ["backlog #12"], ["PR #460"]   # merged; an open row; closed unmerged

    # rows 1 + 2: ONE case — the same entry, its done-when PR merged, then still open
    a = {"id": "a-1", "what": "build backlog #12 split", "at": AT}
    t_met, t_open = thread(snap([dict(a, done_when=MET)])), thread(snap([dict(a, done_when=OPEN)]))
    case("⭐ backlog #996 T3 rows 1+2: a met entry on a thread is annotated IN PLACE — still in `entries`, the thread still "
         "`inflight`, its in-flight clause `<what> (DONE?)`, `done_note` the DONE? sentence; its open twin has `open` "
         "and no (DONE?)",
         (verdicts(t_met.get("entries") or []), t_met["state"], "in flight: build backlog #12 split (DONE?)" in t_met["detail"],
          done_note((t_met.get("entries") or [{}])[0], NOW),
          verdicts(t_open.get("entries") or []), t_open["state"], "(DONE?)" in t_open["detail"],
          "in flight: build backlog #12 split" in t_open["detail"]),
         ([("a-1", DW_MET)], "inflight", True,
          "⏳ in flight · DONE? (PR #442 done 10-30 09:00) · recorded 3 days ago · close: session-state.py --done a-1",
          [("a-1", DW_OPEN)], "inflight", False, True))

    # row 3: a met unnamed entry stays where it is today
    m = {"id": "m-3", "what": "tidy the notes", "goal": "h", "at": AT}
    lo = {"id": "l-3", "what": "loose job", "at": AT}
    s3, s3t = snap([dict(m, done_when=MET), dict(lo, done_when=MET)]), snap([dict(m, done_when=OPEN), dict(lo, done_when=OPEN)])
    case("⭐ backlog #996 T3 row 3: a met entry under a declared goal stays in `placed`, one under no goal in "
         "`inflight_loose` — each annotated `met`; the open twin's lists hold the same ids",
         (verdicts(placed(s3)), verdicts(s3["inflight_loose"]), verdicts(placed(s3t)), verdicts(s3t["inflight_loose"])),
         ([("m-3", DW_MET)], [("l-3", DW_MET)], [("m-3", DW_OPEN)], [("l-3", DW_OPEN)]))

    # row 4: a NEEDS YOU entry stays, and reads byte-identical to its undeclared twin
    w = {"id": "w-4", "what": "WAITS-ON-OWNER: pick a name", "at": AT}
    n4, n4u = need(snap([dict(w, done_when=MET)]), "w-4"), need(snap([w]), "w-4")
    case("⭐ backlog #996 T3 row 4: a met WAITS-ON-OWNER entry is still in NEEDS YOU, with `dw`; its text and identity "
         "equal its undeclared twin's (P7)",
         ((n4.get("dw") or [None])[0], n4.get("text"), n4.get("identity"), "dw" in n4u),
         (DW_MET, n4u.get("text"), n4u.get("identity"), False))

    # row 4b: …also when `consolidate` merged it into a backlog row's item
    w4b = {"id": "w-4b", "what": "WAITS-ON-OWNER: decision: backlog #12 — pick A or B", "at": AT, "done_when": MET}
    r4b = need(snap([w4b], rows=[row12()]), "backlog #12")
    case("⭐ backlog #996 T3 row 4b: a met entry consolidated into a backlog row's item — its `also` sub-item carries `dw`",
         [(x.get("ref"), (x.get("dw") or [None])[0]) for x in r4b.get("also") or []], [("w-4b", DW_MET)])

    # row 4c: the id is matched as it was WRITTEN, through `_entry_ref`; a collision carries no verdict
    long_id = "w-" + "x" * 68
    s4c = snap([dict(w, id="w  4c", done_when=MET), dict(w, id=long_id, done_when=MET)])
    s4k = snap([dict(w, id="w 4k", done_when=MET), dict(w, id="w  4k", done_when=OPEN)])
    case("⭐ backlog #996 T3 row 4c: an id `clean` changes (a doubled space; 70 characters) still gets its `dw`; two "
         "entries whose ids clean to ONE ref, one met and one open, give that ref NO `dw` (r3 L1)",
         (verdicts(n for n in s4c["needs"] if n.get("source") == "ledger"),
          [(n["ref"], "dw" in n) for n in s4k["needs"] if n.get("source") == "ledger"]),
         ([("w 4c", DW_MET), (_SS.clean(long_id, 60), DW_MET)], [("w 4k", False), ("w 4k", False)]))

    # row 5: a dead done-when is a problem line, and the entry stays
    s5 = snap([{"id": "d-5", "what": "build backlog #12 split", "at": AT, "done_when": DEAD}])
    case("⭐ backlog #996 T3 row 5: a done-when PR closed unmerged is `dead` on the entry, which stays in `entries`; ONE "
         "ledger_problems line names its id",
         (verdicts(thread(s5).get("entries") or []),
          [p for p in s5["ledger_problems"] if "d-5" in p and "done-when blocked" in p and "PR #460 closed unmerged" in p
           and "--set-done-when d-5" in p].__len__()),
         ([("d-5", DW_DEAD)], 1))

    # row 6: an old-shape entry (no key) — unchanged, and NOT VERIFIED
    s6 = snap([a])
    case("⭐ backlog #996 T3 row 6: an entry with no done_when key carries no `dw`, its thread still `inflight`, and "
         "`done_note` gives the NOT VERIFIED sentence with its age",
         ((thread(s6).get("entries") or [{}])[0].get("dw"), thread(s6)["state"],
          done_note((thread(s6).get("entries") or [{}])[0], NOW)),
         (None, "inflight", "NOT VERIFIED — hand-written 3 days ago, nothing checks it"))

    # row 6b: a met entry is never NOT VERIFIED
    notes6b = [done_note(u, NOW) for u in placed(s3) + s3["inflight_loose"]]
    case("⭐ backlog #996 T3 row 6b: row 3's met entries print DONE? and never NOT VERIFIED (r1 Codex 8)",
         [("DONE?" in x, NOT_VERIFIED in x) for x in notes6b], [(True, False), (True, False)])

    # row 7: parked and met — each stays where a parked entry goes today
    p7 = [{"id": "p-7g", "what": "park this", "goal": "h", "kind": W, "at": AT, "done_when": MET},
          {"id": "p-7n", "what": "later maybe", "kind": W, "at": AT, "done_when": MET},
          {"id": "p-7t", "what": "after backlog #12 split", "kind": W, "at": AT, "done_when": MET}]
    s7 = snap(p7)
    case("⭐ backlog #996 T3 row 7: parked AND met — goal-declared in `placed` (parked), unnamed in `parked_loose`, "
         "thread-named in that thread's `entries` — each with `dw` and `since`; none is flying (r2 Codex 6)",
         ([(u["id"], u.get("parked"), (u.get("dw") or [None])[0], u.get("since")) for u in placed(s7)],
          [(u["id"], (u.get("dw") or [None])[0], u.get("since")) for u in s7["parked_loose"]],
          [(u["id"], u.get("parked"), (u.get("dw") or [None])[0], u.get("since")) for u in thread(s7).get("entries") or []],
          "in flight:" in thread(s7)["detail"], thread(s7)["state"]),
         ([("p-7g", True, DW_MET, AT)], [("p-7n", DW_MET, AT)], [("p-7t", True, DW_MET, AT)], False, "next"))

    # row 8: no declared entry anywhere — today's tree, byte for byte but for the stated `since` exception
    undeclared = [{"id": "a-0", "what": "build backlog #12 split", "at": AT},
                  {"id": "m-0", "what": "tidy the notes", "goal": "h", "at": AT},
                  {"id": "l-0", "what": "loose job", "at": AT},
                  {"id": "p-0", "what": "later maybe", "kind": W, "at": AT},
                  {"id": "p-1", "what": "follow-up to PR #442", "kind": W, "at": AT},
                  {"id": "p-2", "what": "park this", "goal": "h", "kind": W, "at": AT},
                  {"id": "w-0", "what": "WAITS-ON-OWNER: pick a name", "at": AT},
                  {"id": "w-1", "what": "WAITS-ON-OWNER: decision: backlog #12 — pick A or B", "at": AT}]
    s8 = snap(undeclared, rows=[row12()])

    def without_since(sn):
        """The ONE stated exception removed: `since` on parked_loose items and on NEEDS YOU ledger items (and their
        `also` sub-items) — the places that carried none before Task 3."""
        sn = json.loads(json.dumps(sn))
        for u in sn["parked_loose"]:
            u.pop("since", None)
        for n in sn["needs"]:
            for x in [n] + list(n.get("also") or []):
                if x.get("source") == "ledger":
                    x.pop("since", None)
        return sn
    _fp8 = fingerprint(s8)
    # recorded at 336e832f9 (Task 2's commit), BEFORE any Task 3 edit, by `fingerprint` over this same world
    case("⭐ backlog #996 T3 row 8: an undeclared tree has no `dw` and no (DONE?) anywhere; with the `since` exception "
         "removed its fingerprint equals the one recorded before Task 3, and the exception is really there",
         ('"dw"' in _fp8, "(DONE?)" in _fp8,
          hashlib.sha256(fingerprint(without_since(s8)).encode()).hexdigest(),
          [u.get("since") for u in s8["parked_loose"]], need(s8, "w-0").get("since"),
          [x.get("since") for x in need(s8, "backlog #12").get("also") or []]),
         (False, False, "59d37c463d223dd0e374d560211897a0a61d527b20c362310b126b7913e39ef9", [AT, AT], AT, [AT]))

    # row 8b: no age in the snapshot
    every = [{"id": "v-met", "what": "build backlog #12 split", "at": AT, "done_when": MET},
             {"id": "v-open", "what": "loose one", "at": AT, "done_when": OPEN},
             {"id": "v-dead", "what": "loose two", "at": AT, "done_when": DEAD},
             {"id": "v-unread", "what": "loose three", "at": AT, "done_when": ["backlog #99999"]},
             {"id": "v-none", "what": "loose four", "at": AT, "done_when": []},
             {"id": "v-wait", "what": "WAITS-ON-OWNER: pick", "at": AT, "done_when": MET}]
    case("⭐ backlog #996 T3 row 8b: a tree with every verdict, derived a day apart, fingerprints the same — no age is "
         "stored",
         fingerprint(snap(every)) == fingerprint(snap(every, at="2026-11-03 10:00")), True)

    # row 9: ANNOTATION ONLY — the twin
    # the WHOLE of what S1 changes about a declared tree. Task 4 adds two digest keys, both annotation: `notes` (each
    # entry's printed sentence) and `look_done` (the recap's count) — never a placement, so the twin still compares
    REMOVE_KEYS, REMOVE_WORDS = ("dw", "notes", "look_done"), (" (DONE?)",)

    def removed(x):
        x = json.loads(json.dumps(x))

        def walk(v):
            if isinstance(v, dict):
                return {k: walk(y) for k, y in v.items() if k not in REMOVE_KEYS}
            if isinstance(v, list):
                return [walk(y) for y in v]
            if isinstance(v, str):
                for word in REMOVE_WORDS:
                    v = v.replace(word, "")
            return v
        return walk(x)

    def nine(done):
        return [{"id": "a-9", "what": "build backlog #12 split", "at": AT, "waits": "the review", "until": "2026-12-01",
                 "after": ["PR #442"], "worktree": "/w/a", "done_when": done},
                {"id": "b-9", "what": "check backlog #12 numbers", "at": AT, "done_when": OPEN},
                {"id": "m-9", "what": "tidy the notes", "goal": "h", "at": AT, "done_when": done},
                {"id": "p-9", "what": "park this", "goal": "h", "kind": W, "at": AT, "done_when": done},
                {"id": "w-9", "what": "WAITS-ON-OWNER: pick a name", "at": AT, "done_when": done}]
    ag9 = {"at": "2026-11-02 09:00", "id": 1, "window": "w", "change_if": None,
           "steps": [{"when": "g", "text": "watch it · status: backlog #12", "refs": [["backlog", 12]]}]}
    declared = [t for g in goals for t in g["threads"]]
    wt9 = {"checkouts": [{"path": "/w/a", "branch": "a-b"}], "worktrees": {"/w/a": {"changed": "2026-11-02 09:58"}}}

    def twin(done):
        src9 = world(nine(done), **wt9)
        sn = derive(goals, src9, NOW)
        ag = derive_agenda(ag9, src9, declared, NOW)
        return sn, ag, agenda_digest(sn, ag, NOW)
    (s9, a9, d9), (s9t, a9t, d9t) = twin(MET), twin(OPEN)
    case("⭐⭐ backlog #996 T3 row 9 — THE TWIN: a world of met entries (A on a thread with a wait, an until, an after "
         "and a building worktree; M under a goal; parked P; owner-wait W) and its twin with each met done-when open "
         "derive EQUAL once the literal removal list (`dw`, ` (DONE?)`) is applied — the tree, the agenda step and the "
         "digest; and the world really is annotated (not vacuous)",
         (removed(s9) == removed(s9t), removed(a9) == removed(a9t), removed(d9) == removed(d9t),
          sorted(i for i, v in verdicts((thread(s9).get("entries") or []) + placed(s9)
                                        + [n for n in s9["needs"] if n.get("source") == "ledger"]) if v == DW_MET),
          "build backlog #12 split (DONE?)" in a9["steps"][0]["detail"], "(DONE?)" in json.dumps(s9t)),
         (True, True, True, ["a-9", "m-9", "p-9", "w-9"], True, False))

    # row 10: an age that cannot be read
    case("⭐ backlog #996 T3 row 10: an item with no `since` says `age NOT READ` — never 0, never a KeyError — met or "
         "undeclared",
         (done_note({"id": "x", "dw": [DW_MET, "PR #1 done"]}, NOW), done_note({"id": "x"}, NOW)),
         ("⏳ in flight · DONE? (PR #1 done) · recorded: age NOT READ · close: session-state.py --done x",
          "NOT VERIFIED — hand-written, age NOT READ, nothing checks it"))

    # row 10b: the age reaches every ledger item, at every site that had none
    s10 = snap([{"id": "pg-at", "what": "park this", "goal": "h", "kind": W, "at": AT},
                {"id": "pg-no", "what": "park that", "goal": "h", "kind": W},
                {"id": "pn-at", "what": "later maybe", "kind": W, "at": AT},
                {"id": "pn-no", "what": "later perhaps", "kind": W},
                {"id": "pl-at", "what": "follow-up to PR #442", "kind": W, "at": AT},
                {"id": "pl-no", "what": "follow-on to PR #442", "kind": W},
                {"id": "wn-at", "what": "WAITS-ON-OWNER: pick a name", "at": AT},
                {"id": "wn-no", "what": "WAITS-ON-OWNER: pick a colour"},
                {"id": "wa-at", "what": "WAITS-ON-OWNER: decision: backlog #12 — pick A", "at": AT},
                {"id": "wa-no", "what": "WAITS-ON-OWNER: decision: backlog #12 — pick B"}], rows=[row12()])
    items10 = (placed(s10) + s10["parked_loose"] + [n for n in s10["needs"] if n.get("source") == "ledger"]
               + list(need(s10, "backlog #12").get("also") or []))
    case("⭐ backlog #996 T3 row 10b: at a parked `placed` item, both `parked_loose` appends, a NEEDS YOU item and a "
         "NEEDS YOU `also` sub-item, an entry with `at` prints its age in days and one without prints `age NOT READ` "
         "(r2 Codex 5)",
         sorted((u.get("id", u.get("ref")), done_note(u, NOW).split(" — ", 1)[-1]) for u in items10),
         sorted([(f"{k}-at", "hand-written 3 days ago, nothing checks it") for k in ("pg", "pn", "pl", "wn", "wa")]
                + [(f"{k}-no", "hand-written, age NOT READ, nothing checks it") for k in ("pg", "pn", "pl", "wn", "wa")]))


def _cases_996_t3_main(case) -> None:
    """backlog #996 Task 3 row 13 (r3 F2): end to end through `main` — a real fixture root, an injected `run`, and
    `--snapshot --print`. `derive_agenda` reaches the in-flight clause through `derive_thread`, handed the same `src`
    as `derive`."""
    import tempfile

    def fake(answers):
        def run(cmd, cwd, timeout):
            for prefix, ans in answers:
                if cmd[:len(prefix)] == prefix:
                    return ans
            return 1, "unexpected command"
        return run
    saved = _git_batch
    globals()["_git_batch"] = _missing_batch
    try:
        with tempfile.TemporaryDirectory() as d:
            r = pathlib.Path(d)
            (r / "main" / ".claude").mkdir(parents=True)
            (r / "main" / ".git").mkdir()
            (r / "main" / ".claude" / "inflight.jsonl").write_text(json.dumps(
                {"id": "a-13", "what": "work on backlog #8", "at": "11-04 11:00", "waits": "the review",
                 "done_when": ["PR #20"]}) + "\n")
            (r / "docs").mkdir()
            (r / ASKS_REL).mkdir()
            (r / BACKLOG_REL).write_text(BACKLOG_FIXTURE)
            _write_world(r, '## GOAL g\n> 2026-01-01 00:00 "q"\n- fix · backlog #8 · split it\n')
            (r / "agenda.txt").write_text("window: w\n## g\n- watch it · status: backlog #8\n")
            ok = [(["git", "fetch"], (0, "")), (["git", "refs"], (0, "")), (["git", "for-each-ref"], (0, "")),
                  (["git", "rev-parse", "--verify"], (0, "0" * 40 + "\n")), (["git", "--no-optional-locks"], (0, "")),
                  (["git", "worktree"], (0, f"worktree {r / 'main'}\0HEAD 0123abcd\0branch refs/heads/master\0\0")),
                  (["git", "rev-list"], (0, "")),
                  (["git", "log"], (0, "abc1234\t2026-11-03 19:09\tone thing (#20)\n")),
                  (["gh", "pr", "list", "--state", "open"], (0, "[]")),
                  (["gh", "pr", "list", "--state", "all"], (0, "[]")),
                  (["gh", "repo"], (0, '{"nameWithOwner": "o/r"}')),
                  (["git", "rev-parse"], (0, str(r / "main" / ".git") + "\n"))]
            before = (r / "main" / ".claude" / "inflight.jsonl").read_bytes()
            buf = io.StringIO()
            with contextlib.redirect_stdout(buf):
                rc_rec = main(["--record-agenda", str(r / "agenda.txt")], root=r, run=fake(ok), now="2026-11-04 12:00")
                rc_pr = main(["--snapshot", "--print", "--out", str(r / "p.html")], root=r, run=fake(ok), now="2026-11-04 12:02")
            said = buf.getvalue().splitlines()
            tree = [ln for ln in said if "backlog #8" in ln and "split it" in ln]
            step = [ln for ln in said if ln.strip().startswith("1. ")]
            case("⭐ backlog #996 T3 row 13: through `main`, a met entry with a declared wait — its tree line holds "
                 "DONE?, and the printed agenda step's in-flight clause holds its `what` then (DONE?); the ledger's "
                 "bytes are unchanged",
                 (rc_rec, rc_pr, any("DONE?" in ln for ln in tree), any("work on backlog #8 (DONE?)" in ln for ln in step),
                  (r / "main" / ".claude" / "inflight.jsonl").read_bytes() == before),
                 (0, 0, True, True, True))
    finally:
        globals()["_git_batch"] = saved


def _cases_996_t4(case) -> None:
    """backlog #996 Task 4 (goal-tree true status): every site that prints a ledger entry prints ONE of the five
    `done_note` sentences beside its id, in --print and on the page; no bare ⏳ is left on an entry's line; the page and
    --print carry a legend for DONE? and NOT VERIFIED; the agenda recap counts the ids that look done. Its own world:
    goals `g` (one open row, backlog #12, no PR) and `h` (one merged PR, #442), as Task 3's."""
    import ast
    import copy
    import html.parser
    NOW, AT = "2026-11-02 10:00", "10-30 08:00"
    W = _SS.KIND_WAIT
    G = ('## GOAL g\n> 2026-01-01 00:00 "q"\n- fix · backlog #12 · split it\n'
         '## GOAL h\n> 2026-01-01 00:00 "q2"\n- side · PR #442 · old work\n')
    goals = parse_threads(G)
    AGENDA = {"id": 1, "at": "2026-11-02 09:00", "window": "w", "change_if": None,
              "steps": [{"n": 1, "state": "next", "text": "x", "when": "g", "detail": "d", "refs": []}]}

    def s(**kw):
        base = {"merged_by_pr": {442: "cccc333"}, "merged_rows": [("cccc333", 442, "kinds (#442)")],
                "merged_at": {"cccc333": "2026-10-30 09:00"}, "open": {},
                "all": {442: "MERGED", 451: "OPEN", 460: "CLOSED"}, "all_merge_sha": {}, "all_merged_at": {},
                "all_closed_at": {460: "2026-11-02 08:00"}, "ledger": [], "ledger_problems": [],
                "head": "cccc333", "repo": "o/r", "errors": {}, "fates_error": None,
                "fates": {n: None for n in range(1, 100)}, "closed_rows": set(), "branch_rows": {}}
        base.update(kw)
        return base
    # entry_notes itself, at two distinct entry lists and two distinct clocks, so neither argument reads as a constant
    _en = [{"id": "replay-1", "since": "11-01 10:00", "dw": [DW_MET, "PR #501 merged"]}, {"id": "replay-2", "since": "11-01 10:00"},
           "not-a-dict", {"no": "id"}]
    case("backlog #996 T4: entry_notes gives `[id, done_note]` per dict with an id, in order, at the clock it is "
         "given; None gives []",
         (entry_notes(_en, "2026-11-02 10:00"), entry_notes(_en[1:2], "2026-11-04 10:00"), entry_notes(None, NOW)),
         ([["replay-1", done_note(_en[0], "2026-11-02 10:00")], ["replay-2", done_note(_en[1], "2026-11-02 10:00")]],
          [["replay-2", done_note(_en[1], "2026-11-04 10:00")]], []))

    def snap(ledger, **kw):
        sn = derive(goals, s(ledger=ledger, needs=consolidate(needs_from_ledger(ledger)), **kw), NOW)
        return dict(sn, agenda=copy.deepcopy(AGENDA))

    # each verdict: the done_when that gives it, the src it needs, and its sentence's head — an INDEPENDENT literal
    VERDICTS = {
        "met": (["PR #442"], {}, "⏳ in flight · DONE? ("),
        "open": (["backlog #12"], {}, "⏳ in flight · checked: "),
        "unread": (["backlog #70"], {"closed_rows": None, "fates": None}, "⏳ in flight · done-when NOT READ ("),
        "dead": (["PR #460"], {}, "⚠ done-when blocked: "),
        "none": (None, {}, "NOT VERIFIED — hand-written 3 days ago, nothing checks it"),
    }

    def entries(v):
        """One entry per site — a parked item included at two (r2 Codex 6). The ids carry the verdict."""
        dw = VERDICTS[v][0]
        es = [{"id": f"th-{v}", "what": "build backlog #12 split", "at": AT},             # a thread's entries
              {"id": f"pl-{v}", "what": "tidy the notes", "goal": "h", "at": AT},         # placed under h
              {"id": f"pp-{v}", "what": "park this", "goal": "h", "kind": W, "at": AT},   # placed, parked
              {"id": f"lo-{v}", "what": "loose job", "at": AT},                           # IN FLIGHT, UNDER NO GOAL
              {"id": f"pk-{v}", "what": "later maybe", "kind": W, "at": AT},              # the parked group
              {"id": f"nd-{v}", "what": "WAITS-ON-OWNER: pick a name", "at": AT}]         # NEEDS YOU
        return [dict(e, done_when=dw) if dw is not None else e for e in es]

    worlds = {v: snap(entries(v), **VERDICTS[v][1]) for v in VERDICTS}

    def strip(h):
        return html.unescape(re.sub(r"<[^>]+>", "", h))

    def units_html(h):
        """A page fragment cut into the units a reader sees: a `<pre>` line, an `<li>`, a `<p>`."""
        return [strip(u) for u in re.split(r"\n|<li[ >]|<p[ >]", h)]

    def text_sites(sn):
        ag = [t for k, t in agenda_context(sn, sn["agenda"]) if k == "now"]
        return {"tree": tree_lines(sn, NOW), "agenda": ag, "needs": needs_lines(sn, NOW)}

    def html_sites(sn):
        return {"tree": units_html(render_tree_html(sn, at=NOW)), "agenda": units_html(agenda_html(sn, NOW)),
                "needs": units_html(needs_html(sn, NOW))}

    # (site, where it is drawn, the id's prefix, how "beside" is read) — the plan's six sites, an INDEPENDENT literal
    SITES = [("a thread's in-flight clause", "tree", "th", "glued"), ("under its goal", "tree", "pl", "line"),
             ("under its goal, parked", "tree", "pp", "line"), ("IN FLIGHT, UNDER NO GOAL", "tree", "lo", "line"),
             ("the parked group", "tree", "pk", "line"), ("NEEDS YOU", "needs", "nd", "line"),
             ("the agenda: a thread item", "agenda", "th", "glued"), ("the agenda: a placed item", "agenda", "pl", "glued"),
             ("the agenda: a loose item", "agenda", "lo", "glued")]

    def holds(units, id_, head, how):
        if how == "glued":   # one line can carry several items: the sentence must FOLLOW the id itself
            return any(f"{id_}: {head}" in u for u in units)
        return any(id_ in u and head in u for u in units)

    for form, render in (("text", text_sites), ("HTML", html_sites)):
        miss = []
        for v, (_dw, _kw, head) in VERDICTS.items():
            drawn = render(worlds[v])
            for site, where, pre, how in SITES:
                if not holds(drawn[where], f"{pre}-{v}", head, how):
                    miss.append((site, v))
        case(f"⭐ backlog #996 T4 row 1 ({form}): every site, every verdict and no done-when — each prints that verdict's "
             "sentence beside the entry's id (a parked item included, at two sites)", miss, [])

    # row 2: no bare ⏳ on an entry's line. The THREAD's own glyph (`⏳ backlog #12`, its state) is not the entry's.
    ids = [f"{pre}-{v}" for v in VERDICTS for _s, _w, pre, _h in SITES]
    OK_HEADS = ("⏳ in flight · DONE?", "⏳ in flight · checked:", "⏳ in flight · done-when NOT READ")
    bare = []
    for v, sn in worlds.items():
        for form, drawn in (("text", text_sites(sn)), ("HTML", html_sites(sn))):
            for where, units in drawn.items():
                for u in units:
                    if any(i in u for i in ids):
                        rest = u
                        for ok in OK_HEADS + ("⏳ backlog #12",):
                            rest = rest.replace(ok, "")
                        if "⏳" in rest:
                            bare.append((v, form, where, u[:80]))
    case("⭐ backlog #996 T4 row 2: no line carrying a ledger entry holds ⏳ without DONE?, checked: or NOT READ after "
         "it (the thread's own state glyph, `⏳ backlog #12`, excepted)", bare, [])

    # row 3: the identity case — every function that reads a ledger-item key is in this literal, by name
    READERS = {   # function -> why it reads `entries`, `placed`, `inflight_loose`, `parked_loose` or `needs`
        "_leaf": "site: a thread's in-flight clause", "_goal_blocks": "site: under its goal",
        "tree_blocks": "sites: IN FLIGHT, UNDER NO GOAL and the parked group", "agenda_digest": "site: the agenda's items",
        "needs_items": "site: NEEDS YOU — needs_lines and needs_html draw what it returns",
        "look_done": "the recap's count (row 6)", "changes": "the timeline: an id and a change, never a status claim",
        "_merge_threads": "producer", "derive": "producer", "derive_thread": "producer", "collect": "producer"}
    KEYS = {"inflight_loose", "placed", "parked_loose", "needs", "entries"}
    mod = ast.parse(pathlib.Path(__file__).read_text(encoding="utf-8"))
    seen = set()
    for fn in mod.body:
        if not isinstance(fn, ast.FunctionDef) or fn.name.startswith(("_cases", "_self_test")):
            continue
        for n in ast.walk(fn):
            sub = (isinstance(n, ast.Subscript) and isinstance(n.slice, ast.Constant) and n.slice.value in KEYS)
            got = (isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute) and n.func.attr == "get" and n.args
                   and isinstance(n.args[0], ast.Constant) and n.args[0].value in KEYS)
            if sub or got:
                seen.add(fn.name)
    case("⭐ backlog #996 T4 row 3: the identity case — every function that subscripts or .gets a ledger-item key is in "
         "the sites' literal, and every function the literal names still reads one (bound: a renderer reading only an "
         "item `agenda_digest` already transformed is not seen; row 1 covers the agenda's output)",
         (sorted(seen - set(READERS)), sorted(set(READERS) - seen)), ([], []))

    # row 4: the HTML is well formed, and the evidence escaped — an evidence string holding `<` is the fixture
    VOID = {"area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta", "source", "track", "wbr"}

    class Stack(html.parser.HTMLParser):
        def __init__(self):
            super().__init__()
            self.open, self.bad = [], []

        def handle_starttag(self, tag, attrs):
            if tag not in VOID:
                self.open.append(tag)

        def handle_endtag(self, tag):
            if self.open and self.open[-1] == tag:
                self.open.pop()
            else:
                self.bad.append(f"</{tag}> closes {self.open[-1] if self.open else 'nothing'}")

    def taint(x):
        if isinstance(x, dict):
            return {k: (["met", "PR #442 done <x> & y"] if k == "dw" else taint(v)) for k, v in x.items()}
        return [taint(v) for v in x] if isinstance(x, list) else x
    hot = taint(worlds["met"])
    pages = {"tree": render_tree_html(hot, at=NOW), "agenda": agenda_html(hot, NOW), "needs": needs_html(hot, NOW)}
    report = {}
    for name, pg in pages.items():
        st = Stack()
        st.feed(pg)
        st.close()
        report[name] = (st.bad, st.open, "&lt;x&gt; &amp; y" in pg, "<x>" in pg)
    case("⭐ backlog #996 T4 row 4: each page holding a DONE? sentence is well formed — an explicit tag stack, every "
         "non-void tag closed in order — and the evidence `<x> & y` is escaped, never markup (r1 Codex 8)",
         report, {k: ([], [], True, False) for k in pages})

    # row 5: the legend, --print and the page — one line each, by its first word
    txt = render_text(worlds["met"], NOW).splitlines()
    page = render_page([worlds["met"]], NOW)
    paras = [strip(p) for p in re.findall(r"<p[ >].*?</p>", page, re.S)]
    case("⭐ backlog #996 T4 row 5: --print and the page each carry ONE line defining DONE? and ONE defining NOT VERIFIED",
         ([sum(ln.startswith(w + " — ") for ln in txt) for w in ("DONE?", "NOT VERIFIED")],
          [sum(p.startswith(w + " — ") for p in paras) for w in ("DONE?", "NOT VERIFIED")]),
         ([1, 1], [1, 1]))

    # row 6: the recap counts DISTINCT ids that look done; with none, no clause
    six = [{"id": "m-6", "what": "tidy the notes", "goal": "h", "at": AT, "done_when": ["PR #442"]},
           {"id": "w-6", "what": "WAITS-ON-OWNER: decide backlog #12 split", "at": AT, "done_when": ["PR #442"]}]
    s6, s6o = snap(six), snap([dict(e, done_when=["backlog #12"]) for e in six])
    at_two = sorted({x["id"] for g in s6["goals"] for t in g["threads"] for x in t.get("entries") or []}
                    | {x["id"] for g in s6["goals"] for x in g.get("placed") or []}) + sorted(
        n["ref"] for n in s6["needs"] if n.get("source") == "ledger")
    recap = lambda sn: agenda_recap(agenda_digest(sn, sn["agenda"], NOW))
    case("⭐ backlog #996 T4 row 6: two met entries, one placed and one on a thread AND in NEEDS YOU (one id at two "
         "sites) — the recap says `2 look done — close or re-declare them`; their open twins say no such clause",
         (at_two, "2 look done — close or re-declare them" in recap(s6), "look done" in recap(s6o)),
         (["m-6", "w-6", "w-6"], True, False))

    # row 7: a snapshot logged before S1 — no `dw` anywhere — reads NOT VERIFIED at every site
    def undw(x):   # before S1 there was no `dw` key and no ` (DONE?)` word
        if isinstance(x, dict):
            return {k: undw(v) for k, v in x.items() if k != "dw"}
        if isinstance(x, str):
            return x.replace(" (DONE?)", "")
        return [undw(v) for v in x] if isinstance(x, list) else x
    old = undw(worlds["met"])
    drawn = text_sites(old)
    case("⭐ backlog #996 T4 row 7: an old logged snapshot (no `dw` anywhere) rendered by the new code — every site reads "
         "NOT VERIFIED, none DONE? (r1 R1-CL-14)",
         ([site for site, where, pre, how in SITES
           if not holds(drawn[where], f"{pre}-met", "NOT VERIFIED — hand-written 3 days ago, nothing checks it", how)],
          any("DONE?" in u for us in drawn.values() for u in us)),
         ([], False))


def _cases_996_replay(case) -> None:
    """backlog #996 Task 5, S1's acceptance: the replay. Nine invented entries, `replay-1` … `replay-9`, whose
    `done_when` mirrors P1's MEASURED split of the nine real ones (refs on a thread; under a declared goal; refs only in
    prose; no checkable ref). backlog #996's own *Fails if* (any of the nine renders `⏳ in flight`) is NOT met by this
    plan — replay-1 … replay-6 stay in flight, ANNOTATED `DONE?` (the Phase 6 retreat; moving them is backlog #1003).
    What this case fails on: a BARE ⏳ on any of the nine, replay-1 … replay-6 without `DONE?`, or replay-7 … replay-9
    without NOT VERIFIED."""
    import copy
    NOW = "2026-11-02 10:00"
    G = ('## GOAL g\n> 2026-01-01 00:00 "q"\n- fix · backlog #21 · first\n- side · backlog #22 · second\n'
         '- bookkeeping · backlog #23 · third\n'
         '## GOAL h\n> 2026-01-01 00:00 "q2"\n- side · PR #442 · old work\n')
    goals = parse_threads(G)
    LEDGER = [   # invented wording; each `done_when` is the finish line the record allows (r1 R1-CL-4, Codex 2)
        {"id": "replay-1", "what": "split backlog #21 into parts", "at": "10-28 08:00", "done_when": ["PR #501"]},
        {"id": "replay-2", "what": "build backlog #22 reader", "at": "10-28 08:00", "done_when": ["PR #502"]},
        {"id": "replay-3", "what": "fold backlog #23 review", "at": "10-28 08:00",
         "done_when": ["PR #503", "backlog #31"]},
        {"id": "replay-4", "what": "tidy the side notes", "goal": "h", "at": "10-28 08:00", "done_when": ["PR #504"]},
        {"id": "replay-5", "what": "land PR #505 then tidy", "at": "10-28 08:00", "done_when": ["PR #505"]},
        {"id": "replay-6", "what": "land PR #506 and PR #507", "at": "10-28 08:00", "done_when": ["PR #506", "PR #507"]},
        {"id": "replay-7", "what": "think about naming", "at": "10-28 08:00", "done_when": []},
        {"id": "replay-8", "what": "watch the queue", "at": "10-28 08:00", "done_when": []},
        {"id": "replay-9", "what": "keep an eye on it", "at": "10-28 08:00", "done_when": []},
    ]
    MERGED = (501, 502, 503, 504, 505, 506, 507)

    def s(ledger, open_prs=(), open_rows=()):
        merged = [n for n in MERGED if n not in open_prs]
        rows = {21, 22, 23, 31} - set(open_rows) - {21, 22, 23}   # the threads' rows stay open: the threads are live
        return {"merged_by_pr": {n: f"{n:07d}" for n in merged},
                "merged_rows": [(f"{n:07d}", n, f"work (#{n})") for n in merged],
                "merged_at": {f"{n:07d}": "2026-10-30 09:00" for n in merged},
                "open": {n: {"isDraft": False, "statusCheckRollup": []} for n in open_prs},
                "all": {**{n: "MERGED" for n in merged}, **{n: "OPEN" for n in open_prs}, 442: "MERGED"},
                "all_merge_sha": {}, "all_merged_at": {}, "all_closed_at": {}, "ledger": ledger,
                "ledger_problems": [], "head": "0000501", "repo": "o/r", "errors": {}, "fates_error": None,
                "fates": {n: None for n in range(1, 100)}, "closed_rows": rows, "branch_rows": {},
                "needs": consolidate(needs_from_ledger(ledger))}

    def drawn(ledger, **kw):
        """(text lines, HTML units) holding any replay id — the ledger's bytes read before and after the build."""
        before = json.dumps(ledger, sort_keys=True)
        sn = dict(derive(goals, s(ledger, **kw), NOW), agenda=None)
        text = render_text(sn, NOW).splitlines()
        page = render_tree_html(sn, at=NOW) + needs_html(sn, NOW)
        units = [html.unescape(re.sub(r"<[^>]+>", "", u)) for u in re.split(r"\n|<li[ >]|<p[ >]", page)]
        return text, units, json.dumps(ledger, sort_keys=True) == before

    def lines_of(units, i):
        return [u for u in units if re.search(rf"\b{i}\b", u)]

    def alone(u):   # the line holds ONE replay id (its own `--done <id>` hint is the same id)
        return len(set(re.findall(r"\breplay-\d\b", u))) == 1

    def bare(units):
        """Lines holding a replay id with a ⏳ that is neither one of the three verdict heads nor a thread's state."""
        out = []
        for u in units:
            if re.search(r"\breplay-\d\b", u):
                rest = re.sub(r"⏳ backlog #\d+", "", u)
                for ok in ("⏳ in flight · DONE?", "⏳ in flight · checked:", "⏳ in flight · done-when NOT READ"):
                    rest = rest.replace(ok, "")
                if "⏳" in rest:
                    out.append(u[:80])
        return out

    def verdicts(units):
        """id -> the sentences it is drawn with: DONE?, checked:, NOT VERIFIED (a line can hold several ids, so the
        sentence must FOLLOW the id: `<id>: <head>` glued, or the id's own line)."""
        got = {}
        for n in range(1, 10):
            i = f"replay-{n}"
            ls = lines_of(units, i)
            got[i] = (bool(ls),
                      any(f"{i}: ⏳ in flight · DONE?" in u or (alone(u) and "⏳ in flight · DONE?" in u)
                          for u in ls),
                      any(f"{i}: ⏳ in flight · checked:" in u or (alone(u) and "⏳ in flight · checked:" in u)
                          for u in ls),
                      any(f"{i}: NOT VERIFIED" in u or (alone(u) and "NOT VERIFIED" in u) for u in ls))
        return got

    led = copy.deepcopy(LEDGER)
    # r1 CL-L1: the patch is on `ledger_take`, the ONE function that removes a ledger entry (`--done` and `ledger_done`
    # both reach it) — the build must close nothing, whichever close path a later edit would call
    saved = _SS.ledger_take
    calls = []
    globals()["_SS"].ledger_take = lambda *a, **k: calls.append(a)
    try:
        t1, h1, kept = drawn(led)
    finally:
        _SS.ledger_take = saved
    want1 = {f"replay-{n}": (True, n <= 6, False, n > 6) for n in range(1, 10)}
    case("⭐ backlog #996 replay row 1 (S1's acceptance): replay-1 … replay-6 read `⏳ in flight · DONE? (…)` and "
         "replay-7 … replay-9 NOT VERIFIED, in text and in HTML; none of the nine holds a BARE ⏳; `ledger_take` (every "
         "close path) was never called and the ledger is unchanged by the build",
         (verdicts(t1), verdicts(h1), bare(t1) + bare(h1), calls, kept, led == LEDGER), (want1, want1, [], [], True, True))
    # row 2, the adjacent negative: each declared entry's LAST ref one step short (PR open; row open)
    t2, h2, _ = drawn(copy.deepcopy(LEDGER), open_prs=(501, 502, 504, 505, 507), open_rows=(31,))
    want2 = {f"replay-{n}": (True, False, n <= 6, n > 6) for n in range(1, 10)}
    case("⭐ backlog #996 replay row 2 (the adjacent negative): each declared entry's LAST ref one step short — "
         "replay-1 … replay-6 read `⏳ in flight · checked:`, none reads DONE?",
         (verdicts(t2), verdicts(h2), bare(t2) + bare(h2)), (want2, want2, []))
    # row 3, the undeclared control — what the owner sees on day one: the `done_when` key removed from all nine
    t3, h3, _ = drawn([{k: v for k, v in e.items() if k != "done_when"} for e in LEDGER])
    want3 = {f"replay-{n}": (True, False, False, True) for n in range(1, 10)}
    case("⭐ backlog #996 replay row 3 (the undeclared control, day one): the key removed — all nine read NOT VERIFIED, "
         "none DONE?, none a bare ⏳",
         (verdicts(t3), verdicts(h3), bare(t3) + bare(h3)), (want3, want3, []))


def _cases_1000_t7(case) -> None:
    """backlog #1000 Task 7 (goal-tree true status S2): with any ONE source unread, every section it feeds says NOT READ
    or CANNOT RUN and that source's reason, in --print and on the page — never empty, absent, `nothing …` or the
    all-clear. `UNREAD_AUDIT` is the list of marks; row 3 holds it to an AST walk of `collect`. Its own world: goal `g`
    (backlog #12), goal `h` (merged PR #442, open PR #443), an open PR no goal names (#444), four ledger entries
    (loose, parked, on backlog #12's thread, an owner wait), a plan record and an agenda naming PR #443.
    FAILS IF: a source alone unread leaves a section it feeds silent; or the identity case finds an unlisted mark."""
    import ast
    import copy
    import html as _h
    import itertools
    import tempfile
    NOW, AT = "2026-11-02 10:00", "10-30 08:00"
    goals = parse_threads('## GOAL g\n> 2026-01-01 00:00 "q"\n- fix · backlog #12 · split it\n'
                          '## GOAL h\n> 2026-01-01 00:00 "q2"\n- side · PR #442 · old work\n- fix · PR #443 · try it\n')
    LEDGER = [{"id": "replay-1", "what": "loose work", "at": AT, "done_when": ["backlog #12"]},
              {"id": "replay-2", "what": "parked work PARKED", "at": AT, "done_when": ["PR #442"]},
              {"id": "replay-3", "what": "build the split", "thread": "fix · backlog #12 · split it", "at": AT,
               "done_when": ["backlog #12"]},
              {"id": "replay-4", "what": "WAITS-ON-OWNER: pick a name", "at": AT, "done_when": []}]
    AGT = "window: w\n## today\n- PR #443 · try it\n- tidy\n"

    def world(marks=()):
        """`marks`: (kind, key, why) — each set as `collect` sets it, with what `collect` leaves beside it."""
        src = {"merged_by_pr": {442: "cccc333"}, "merged_rows": [("cccc333", 442, "kinds (#442)")],
               "merged_at": {"cccc333": "2026-10-30 09:00"},
               "open": {443: {"number": 443, "title": "try it", "isDraft": False},
                        444: {"number": 444, "title": "stray pr", "isDraft": False}},
               "all": {442: "MERGED", 443: "OPEN", 444: "OPEN"}, "all_merge_sha": {}, "all_merged_at": {},
               "all_closed_at": {}, "ledger": copy.deepcopy(LEDGER), "ledger_problems": [], "head": "cccc333",
               "repo": "o/r", "errors": {}, "fates_error": None, "fates": {n: None for n in range(1, 100)},
               "closed_rows": set(), "branch_rows": {}, "branch_rows_error": None, "checkouts": [], "worktrees": {},
               "plans": [{"plan": "p-alpha.md", "ticked": 2, "total": 5, "touched": "2026-11-01", "line": 3,
                          "serving": None, "parent": None}], "plan_notes": []}
        for kind, key, why in marks:
            if kind == "errors":
                src["errors"][key] = why
                src.update({"merged": {"merged_by_pr": None, "merged_rows": [], "merged_at": {}, "head": None},
                            "gh": {"open": {}, "all": {}}, "ledger": {"ledger": []},
                            "plans": {"plans": []}}.get(key, {}))
            else:
                src[key] = why
                if key == "fates_error":
                    src.update(fates=None, closed_rows=None)
                if key == "branch_rows_error":   # the row lives only on a branch, and the branches were not read
                    del src["fates"][12]
        src["needs"] = consolidate(needs_from_ledger(src["ledger"]))
        sn = derive(goals, src, NOW)
        ag = agendas([dict(parse_agenda(AGT), kind="agenda", id=1, at="2026-11-01 09:00")])[-1]
        return dict(sn, agenda=derive_agenda(ag, src, [t for g in goals for t in g["threads"]], NOW),
                    agenda_history=[])

    def text_of(sn):
        return render_text(sn, NOW).split("\n")

    def html_of(sn):
        page = render_page([sn], NOW)
        return [u for u in (_h.unescape(re.sub(r"<[^>]+>", "", p)) for p in re.split(
            r"\n|(?=<li[ >])|(?=<p[ >])|</li>|</p>|(?=<h[1-6][ >])|</h[1-6]>|(?=<ul[ >])|</ul>", page)) if u.strip()]

    def block(us, head):
        for i, u in enumerate(us):
            if u.startswith(head):
                return ["\n".join([u] + list(itertools.takewhile(lambda v: v[:1] in ("└", "├", "│", " "), us[i + 1:])))]
        return []

    def between(us, start, ends):
        s = next((i for i, u in enumerate(us) if u.strip().startswith(start)), None)
        if s is None:
            return []
        out = [us[s]]
        out += itertools.takewhile(lambda u: not any(u.strip().startswith(e) for e in ends), us[s + 1:])
        return ["\n".join(out)]

    # a thread leaf sits under its relation, so it is indented; the UNDECLARED block's PR lines start at column 0
    leaf = lambda kind: re.compile(r"^[\s│]+[└├]─ (?:[^\w\s#\[]+ )?(?:\[\w+\] )?" + kind + r" #\d+ · ")
    note = re.compile(r"checked: [^·\]]*|done-when NOT READ \([^)]*\)|DONE\? \([^)]*\)|done-when blocked: [^·\]]*")

    def section(us, form, name):
        """The section's units: [] when it is absent (red), None when this form has no such section."""
        now_line = [u for u in us if u.strip().startswith("now:")]
        return {"NEEDS YOU": lambda: between(us, "NEEDS YOU", ("AGENDA", "Agenda", "GOAL ", "Now")),
                # the page's agenda Now: its recap line, Running now and Owed
                "agenda Now": lambda: now_line if form == "text" else between(us, "Agenda", ("Focus",)),
                "Running now": lambda: now_line if form == "text" else between(us, "Running now", ("Owed", "Focus")),
                "header": lambda: None if form == "text" else [u for u in us if u.startswith("Built ")][:1],
                "PR thread lines": lambda: [u for u in us if leaf("PR").search(u)],
                "row thread lines": lambda: [u for u in us if leaf("backlog").search(u)],
                "done-when": lambda: [m.group(0) for u in us for m in note.finditer(u) if "backlog #" in m.group(0)],
                "UNDECLARED": lambda: block(us, "UNDECLARED — open PRs"),
                "IN FLIGHT, UNDER NO GOAL": lambda: block(us, "IN FLIGHT, UNDER NO GOAL"),
                "PARKED / QUEUED": lambda: block(us, "PARKED / QUEUED"),
                "PLANS NOT TICKED CLOSED": lambda: block(us, "PLANS NOT TICKED CLOSED"),
                "agenda block": lambda: (between(us, "AGENDA", ("GOAL ",)) if form == "text"
                                         else [u for u in us if u.startswith(("AGENDA", "Agenda"))][:1])}[name]()

    SILENT = ("nothing waits on you", "nothing needs you", "nothing running", "nothing in flight", "nothing owed",
              "nothing is running")

    def says(parts, why):
        """True when the section is present and EVERY unit of it says NOT READ / CANNOT RUN with the reason."""
        return bool(parts) and all(("NOT READ" in p or "CANNOT RUN" in p) and why in p
                                   and not any(w in p.lower() for w in SILENT) for p in parts)

    # row 1: each source alone — one case per (mark, section), both forms
    for mark, kind, scope, sections in UNREAD_AUDIT:
        if kind == "log":
            continue
        why = f"{mark.upper()} WENT AWAY"
        sn = world([(kind, mark, why)])
        forms = {"text": text_of(sn), "html": html_of(sn)} if scope == "both" else {"text": text_of(sn)}
        for sec in sections:
            got = {f: says(p, why) for f, us in forms.items() if (p := section(us, f, sec)) is not None}
            case(f"⭐ backlog #1000 T7 row 1: {mark} unread alone — {sec} says NOT READ or CANNOT RUN and the reason, "
                 f"in --print and on the page", got, {f: True for f in got})

    # row 2: never an all-clear — the ledger and the asks unread
    sn2 = world([("errors", "ledger", "LEDGER WENT AWAY"), ("errors", "asks", "ASKS WENT AWAY")])
    case("⭐ backlog #1000 T7 row 2: the ledger and the asks unread — NEEDS YOU never says nothing needs you",
         [any(w in u.lower() for u in us for w in ("nothing waits on you", "nothing needs you"))
          for us in (text_of(sn2), html_of(sn2), [needs_html(sn2)])], [False, False, False])

    # row 3: the identity case — the literal's two mark columns against an AST walk of `collect`
    fn = next(n for n in ast.parse(pathlib.Path(__file__).read_text(encoding="utf-8")).body
              if isinstance(n, ast.FunctionDef) and n.name == "collect")
    loop: dict[str, set] = {}   # a loop variable -> the constants its literal tuple binds it to
    for f in ast.walk(fn):
        if isinstance(f, ast.For) and isinstance(f.iter, (ast.Tuple, ast.List)):
            names = [f.target] if isinstance(f.target, ast.Name) else list(getattr(f.target, "elts", []))
            for i, nm in enumerate(names):
                if isinstance(nm, ast.Name):
                    for el in f.iter.elts:
                        v = el.elts[i] if isinstance(el, (ast.Tuple, ast.List)) and len(el.elts) > i else \
                            (el if len(names) == 1 else None)
                        if isinstance(v, ast.Constant) and isinstance(v.value, str):
                            loop.setdefault(nm.id, set()).add(v.value)
    err_keys, src_keys, other = set(), set(), []
    for n in ast.walk(fn):
        targets = (n.targets if isinstance(n, ast.Assign) else [n.target] if isinstance(n, (ast.AugAssign,
                   ast.AnnAssign)) else [])
        flat = [e for t in targets for e in (t.elts if isinstance(t, (ast.Tuple, ast.List)) else [t])]
        for t in flat:
            if not isinstance(t, ast.Subscript):
                continue
            k = t.slice
            if isinstance(t.value, ast.Name) and t.value.id == "errors":
                if isinstance(k, ast.Constant) and isinstance(k.value, str):
                    err_keys.add(k.value)
                elif isinstance(k, ast.Name) and isinstance(globals().get(k.id), str):
                    err_keys.add(globals()[k.id])
                elif isinstance(k, ast.Name) and k.id in loop:
                    err_keys |= loop[k.id]
                else:
                    other.append(f"errors[{ast.unparse(k)}] at collect line {t.lineno}")
            elif isinstance(t.value, ast.Name) and t.value.id == "src":
                if not (isinstance(k, ast.Constant) and isinstance(k.value, str)):
                    other.append(f"src[{ast.unparse(k)}] at collect line {t.lineno}")
                elif k.value.endswith("_error"):
                    src_keys.add(k.value)
            elif isinstance(t.value, ast.Subscript) and ast.unparse(t.value) in ('src["errors"]', "src['errors']"):
                other.append(f"{ast.unparse(t)} at collect line {t.lineno}")
        if (isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute) and isinstance(n.func.value, ast.Name)
                and n.func.value.id == "errors"):
            other.append(f"errors.{n.func.attr}(…) at collect line {n.lineno}")
    lit_err = {m for m, kind, _s, _x in UNREAD_AUDIT if kind == "errors"}
    lit_src = {m for m, kind, _s, _x in UNREAD_AUDIT if kind == "src"}
    case("⭐ backlog #1000 T7 row 3: UNREAD_AUDIT's errors-key and src-key columns equal collect's assignments "
         "(an AST walk); any other key shape fails by name",
         (sorted(lit_err ^ err_keys), sorted(lit_src ^ src_keys), other), ([], [], []))

    # row 4: the read control — nothing unread, no section holds NOT READ (and every section is there)
    sn4 = world()
    got4 = {}
    for f, us in (("text", text_of(sn4)), ("html", html_of(sn4))):
        for sec in dict.fromkeys(s for _m, _k, _sc, secs in UNREAD_AUDIT for s in secs):
            p = section(us, f, sec)
            if p is not None:
                got4[f"{f}: {sec}"] = bool(p) and not any("NOT READ" in u or "CANNOT RUN" in u for u in p)
    case("backlog #1000 T7 row 4: the read control — nothing unread, every section is drawn and none says NOT READ",
         got4, {k: True for k in got4})

    # row 5: the agenda log unread — what the reader raised is said on the agenda block
    with tempfile.TemporaryDirectory() as td:
        bad = pathlib.Path(td) / "agenda.jsonl"
        bad.write_text('{"kind": "agenda", "id": 7, "at": "2026-11-01 09:00"}\n', encoding="utf-8")
        try:
            agendas(read_agenda_log(bad))
            why5 = None
        except Malformed as exc:
            why5 = str(exc)
    sn5 = dict(world(), agenda={"malformed": why5}, agenda_history=[])
    case("⭐ backlog #1000 T7 row 5: the agenda log unread — the agenda block says NOT READ and the reader's reason",
         (why5 is not None, {f: says(section(us, f, "agenda block"), why5 or "\0")
                             for f, us in (("text", text_of(sn5)), ("html", html_of(sn5)))}),
         (True, {"text": True, "html": True}))


def _cases_1000_t6(case) -> None:
    """backlog #1000 Task 6 (goal-tree true status S2): every line kind is classed in `PROVENANCE` (derived, hand or
    label), and every rendered HAND line carries `NOT VERIFIED`, in --print and on the page. Its own world: goal `g`
    (backlog #12, a declared wait), goal `h` (merged PR #442), a ledger entry that declares a wait, an Owed entry that
    declares one, an agenda with a step naming backlog #12 and two free steps (one ticked), a plan record and a node
    marked done. FAILS IF: any rendered hand line lacks NOT VERIFIED."""
    import copy
    import html as _h
    NOW = "2026-11-02 10:00"
    AT = "10-30 08:00"
    G = ('## GOAL g\n> 2026-01-01 00:00 "q"\n- fix · backlog #12 · split it · waits on the owner\n'
         '## GOAL h\n> 2026-01-01 00:00 "q2"\n- side · PR #442 · old work\n- fix · PR #443 · try it\n')
    goals = parse_threads(G)

    def s(**kw):
        base = {"merged_by_pr": {442: "cccc333"}, "merged_rows": [("cccc333", 442, "kinds (#442)")],
                "merged_at": {"cccc333": "2026-10-30 09:00"},
                "open": {443: {"number": 443, "title": "try it", "isDraft": False}},
                "all": {442: "MERGED", 443: "OPEN"}, "all_merge_sha": {}, "all_merged_at": {}, "all_closed_at": {},
                "ledger": [], "ledger_problems": [], "head": "cccc333", "repo": "o/r", "errors": {},
                "fates_error": None, "fates": {n: None for n in range(1, 100)}, "closed_rows": set(), "branch_rows": {}}
        base.update(kw)
        return base
    # r1 CL-2 / CX-1: `ou-1` is an Owed entry whose ONLY recorded reason is a declared `--until` date
    LEDGER = [{"id": "lw-1", "what": "build backlog #12 split", "at": AT, "waits": "the reviewer",
               "done_when": ["backlog #12"]},
              {"id": "ow-1", "what": "tidy the side notes", "goal": "h", "at": AT, "waits": "the vendor",
               "done_when": ["backlog #12"]},
              {"id": "ou-1", "what": "chase the invoice", "goal": "g", "at": AT, "until": "2026-11-20",
               "done_when": ["backlog #12"]}]
    AGT = "window: w\n## today\n- backlog #12 · fix it\n- restart the server\n- tidy the notes\n"

    def agenda_log(at, tick_at, agt=AGT):
        rec = dict(parse_agenda(agt), kind="agenda", id=1, at=at)
        return [rec] + ([{"kind": "tick", "at": tick_at, "of": 1, "step": 2}] if tick_at is not None else [])

    # r1 CL-1: an EARLIER agenda, replaced with its step 2 ticked by hand (`ticked` in the frozen state) — the history
    OLD_AGT = "window: w0\n## earlier\n- PR #442 · ship it\n- water the plants\n"
    HIST = [dict(parse_agenda(OLD_AGT), kind="agenda", id=1, at="2026-10-20 09:00"),
            {"kind": "replaced", "at": "2026-10-25 09:00", "of": 1,
             "states": [{"n": 1, "state": "merged"}, {"n": 2, "state": "merged", "ticked": True}]},
            dict(parse_agenda(AGT), kind="agenda", id=2, at="2026-10-25 09:00")]

    def world(ag_at="2026-10-30 09:00", tick_at="2026-11-01 10:00", ledger=LEDGER, agt=AGT):
        src = s(ledger=copy.deepcopy(ledger))
        sn = derive(goals, src, NOW)
        ag = agendas(agenda_log(ag_at, tick_at, agt))[-1]
        return dict(sn, agenda=derive_agenda(ag, src, [t for g in goals for t in g["threads"]], NOW),
                    agenda_history=agenda_history(agendas(HIST)),
                    plans=[{"plan": "p-alpha.md", "ticked": 2, "total": 5, "touched": "2026-11-01", "line": 3,
                            "serving": None, "parent": None}],
                    done_open=[{"slug": "h", "done": "2026-11-01"}])

    def strip(h):
        return _h.unescape(re.sub(r"<[^>]+>", "", h))

    def text_of(sn):
        return render_text(sn, NOW).split("\n")

    def html_of(sn):
        return [strip(u) for u in re.split(r"\n|<li[ >]|<p[ >]|</li>|</p>", render_page([sn], NOW))]

    # ⛔ the hand kinds, an INDEPENDENT literal (never read off PROVENANCE): each with the anchor its line carries, and
    # its anchor in --print (None: drawn on the page only — the Owed list and the recap) and on the page
    HAND = {
        "thread wait": ("waits on the owner", "waits on the owner"),
        "ledger wait": ("waits on the reviewer", "waits on the reviewer"),
        "owed wait": (None, "waits for: the vendor"),
        "free step ticked": ("restart the server", "restart the server"),
        "free step open": ("tidy the notes", "tidy the notes"),
        "agenda focus": ("(step 1)", "Focus — the next steps, by goal"),
        "agenda recap": (None, "the plan's next steps lean on"),
        "plan ticked count": ("p-alpha.md", "p-alpha.md"),
        "goal node done": ("was marked done 2026-11-01", "was marked done 2026-11-01"),
        "owed until": (None, "waits for: until 11-20"),               # r1 CL-2 / CX-1: an until-only Owed wait
        "agenda history tick": ("agenda #1 · set", "water the plants"),   # r1 CL-1: a hand tick frozen in the history
    }
    # a kind's clause: from its anchor to the next declared wait on the same line — one line can carry a thread's own
    # wait AND an entry's, and the mark one of them carries must not stand in for the other's (r0 mutants 0 and 1)
    clause = lambda u, a: u.split(a, 1)[1].split(" · waits ")[0]
    w = world()
    for form, units, i in (("text", text_of(w), 0), ("HTML", html_of(w), 1)):
        got = {k: [u for u in units if a[i] in u] for k, a in HAND.items() if a[i] is not None}
        case(f"⭐ backlog #1000 T6 row 1 ({form}): every hand kind's line is drawn and carries NOT VERIFIED in that "
             "kind's OWN clause — the kinds from an independent literal, failing by name",
             sorted(k for k, ls in got.items() if not ls or not all(NOT_VERIFIED in clause(u, HAND[k][i]) for u in ls)),
             [])
    case("backlog #1000 T6 row 3 (identity): the literal hand kinds equal PROVENANCE's hand keys as sets, by name; "
         "every class is one of derived, hand, label",
         (sorted(set(HAND) - {k for k, v in PROVENANCE.items() if v == "hand"}),
          sorted({k for k, v in PROVENANCE.items() if v == "hand"} - set(HAND)),
          sorted({v for v in PROVENANCE.values()} - {"derived", "hand", "label"})), ([], [], []))
    # row 2, the adjacent negative: a MERGED thread an entry declares a wait on carries the mark only inside that clause
    w2 = world(ledger=[{"id": "mw-1", "what": "follow PR #442 up", "at": AT, "waits": "the vendor",
                        "done_when": ["PR #442"]}])
    w3 = world(ledger=[])
    # drawn the day PR #442 merged, so the leaf is recent (never folded to a count) with or without an entry
    leaf = lambda sn: [u for u in tree_lines(sn, "2026-10-30 12:00") if "PR #442 · old work" in u]
    l2, l3 = leaf(w2), leaf(w3)
    case("⭐ backlog #1000 T6 row 2 (adjacent negative): a merged thread is derived — no mark on its line; with an entry "
         "declaring a wait on it, the mark appears ONCE, inside the wait clause only",
         (len(l2), "✅" in (l2[0] if l2 else ""), l2[0].count(NOT_VERIFIED) if l2 else None,
          NOT_VERIFIED in (l2[0].split(" · waits on the vendor")[0] if l2 else NOT_VERIFIED),
          "waits on the vendor (ledger entry mw-1 · declared · NOT VERIFIED)" in (l2[0] if l2 else ""),
          len(l3), NOT_VERIFIED in (l3[0] if l3 else NOT_VERIFIED)),
         (1, True, 1, False, True, 1, False))
    step = lambda sn, n: next((u for u in agenda_lines(sn) if u.strip().startswith(f"{n}. ")), "")
    case("⭐ backlog #1000 T6 row 4: a free step ticked says when it was ticked; one not ticked says it is hand-written "
         "and nothing checks it — ages from the tick record and the agenda record",
         (step(w, 2).endswith("NOT VERIFIED — ticked by hand 1 day ago"),
          step(w, 3).endswith("NOT VERIFIED — hand-written 3 days ago, nothing checks it"),
          NOT_VERIFIED in step(w, 1).split(" (declared")[0]),
         (True, True, False))
    w5 = world(ag_at="2026-11-01 09:00", tick_at="2026-10-30 08:00")
    focus = lambda sn: next((u for u in agenda_lines(sn) if u.strip().startswith("focus:")), "")
    case("⭐ backlog #1000 T6 row 5: the age is read from the record — the same agenda recorded at two times shows two "
         "ages, the focus line and the free steps, in one case",
         ([step(sn, 3).rsplit(" — ", 1)[-1] for sn in (w, w5)], [step(sn, 2).rsplit(" — ", 1)[-1] for sn in (w, w5)],
          [focus(sn).endswith(not_verified(age_text(a, NOW))) for sn, a in ((w, "2026-10-30 09:00"),
                                                                            (w5, "2026-11-01 09:00"))],
          focus(w) != focus(w5)),
         (["hand-written 3 days ago, nothing checks it", "hand-written 1 day ago, nothing checks it"],
          ["ticked by hand 1 day ago", "ticked by hand 3 days ago"], [True, True], True))
    w6 = world(ag_at="(unknown)", tick_at="never")
    case("⭐ backlog #1000 T6 row 6: an age that cannot be read says age NOT READ — never `0 min ago`, never `0`",
         (step(w6, 3).endswith("NOT VERIFIED — hand-written, age NOT READ, nothing checks it"),
          step(w6, 2).endswith("NOT VERIFIED — ticked by hand, age NOT READ"),
          focus(w6).endswith("NOT VERIFIED — hand-written, age NOT READ, nothing checks it"),
          any("0 min" in u or " 0 days" in u for u in agenda_lines(w6))),
         (True, True, True, False))
    # row 7, the bound: the wait tag is STORED in the leaf's detail, so a snapshot logged before Task 6 renders as stored
    old = copy.deepcopy(w3)
    for g in old["goals"]:
        for t in g["threads"]:
            if t["detail"].endswith("(declared · NOT VERIFIED)"):
                t["detail"] = t["detail"][:-len("(declared · NOT VERIFIED)")] + "(declared)"
    old_ag = copy.deepcopy(old["agenda"])
    for st in old_ag["steps"]:
        st.pop("hand", None)
    old["agenda"] = old_ag
    olds = [u for u in tree_lines(old, NOW) if "split it" in u]
    case("backlog #1000 T6 row 7 (the bound): an old snapshot whose wait detail ends `(declared)` renders exactly as "
         "stored — the tag is stored in `detail`, not built at render",
         (len(olds), olds[0].endswith("waits on the owner (declared)") if olds else None,
          NOT_VERIFIED in (olds[0] if olds else "")), (1, True, False))
    case("⭐ backlog #1000 T6 r1 CX-2: an old snapshot's free steps carry no stored hand stamp, and the mark is BUILT at "
         "render — the open one aged from the agenda record, the ticked one `age NOT READ` (its tick time was never "
         "stored); the derived step still carries none",
         (step(old, 3).endswith("— names no backlog row or PR — ticked by hand · NOT VERIFIED — hand-written 3 days ago, "
                                "nothing checks it"),
          step(old, 2).endswith("ticked by hand (names no backlog row or PR) · NOT VERIFIED — ticked by hand, age NOT READ"),
          NOT_VERIFIED in step(old, 1).split(" (declared")[0]),
         (True, True, False))

    # ── round 1 (r1 CL-1, CL-2, CL-3, CX-1, CX-4, CX-5) ──
    for form, f in (("text", text_of), ("HTML", html_of)):
        units = f(w)
        opn = [u for u in units if "PR #443 · try it" in u]
        b12 = [u for u in units if "backlog #12 · split it" in u]
        case(f"⭐ backlog #1000 T6 r1 CL-3/CX-5 row 2 ({form}): an OPEN PR's leaf is derived and carries no mark; the "
             "backlog #12 leaf's own state clause, before its first wait, carries none",
             (len(opn) > 0, [NOT_VERIFIED in u for u in opn][:1], len(b12) > 0,
              [NOT_VERIFIED in u.split(" · waits on ")[0] for u in b12][:1]),
             (True, [False], True, [False]))
    o = lambda x: owed_reason(x, NOW)[:2]
    case("⭐ backlog #1000 T6 r1 CL-2/CX-1: every declared date on an Owed item carries the mark — a live one alone, an "
         "unread one alone, beside a recorded wait (ONE tag after the hand part, before the derived prerequisite), and "
         "a passed one in the alarm",
         [o({"until": [{"date": "2026-11-20", "waits": None}]}),
          o({"until": [{"date": "next week", "waits": None}]}),
          o({"waits": "the owner", "until": [{"date": "2026-11-20", "waits": None}],
             "blockers": [{"ref": "PR #451", "state": "open"}]}),
          o({"until": [{"date": "2026-10-31", "waits": None}]})],
         [("until 11-20 (declared · NOT VERIFIED)", None),
          ("until next week (date not read) (declared · NOT VERIFIED)", None),
          ("the owner; until 11-20 (declared · NOT VERIFIED); PR #451 (open)", None),
          (None, "wait date passed 10-31 (declared · NOT VERIFIED), not started")])
    wp = world(ledger=[{"id": "pw-1", "what": "follow PR #442 up", "at": AT, "until": "2026-10-31",
                        "done_when": ["PR #442"]}])
    case("⭐ backlog #1000 T6 r1 CX-1: a leaf whose entry's declared date has PASSED marks the date, in text and HTML",
         [(lambda ls: (len(ls) > 0, all("wait date passed 10-31, not started (ledger entry pw-1 · declared · NOT VERIFIED)"
                                        in u for u in ls)))([u for u in f(wp) if "PR #442 · old work" in u])
          for f in (text_of, html_of)],
         [(True, True), (True, True)])
    LATER = "2026-11-04 10:00"
    at_clock = lambda c, n: next((u for u in render_text(w, c).split("\n") if u.strip().startswith(f"{n}. ")), "")
    focus_at = lambda c: next((u for u in render_text(w, c).split("\n") if u.strip().startswith("focus:")), "")
    recap_at = lambda c: next((strip(u) for u in render_page([w], c).split("</p>") if 'class="recap"' in u), "")
    case("⭐ backlog #1000 T6 r1 CX-4: ONE snapshot rendered at two clocks shows two ages — the free step and the focus "
         "in --print, the recap on the page: the age is measured at RENDER time, never the snapshot's own",
         ([at_clock(c, 3).rsplit(" — ", 1)[-1] for c in (NOW, LATER)],
          [focus_at(c).endswith(f"hand-written {d} days ago, nothing checks it") for c, d in ((NOW, 3), (LATER, 5))],
          [recap_at(c).endswith(f"hand-written {d} days ago, nothing checks it") for c, d in ((NOW, 3), (LATER, 5))]),
         (["hand-written 3 days ago, nothing checks it", "hand-written 5 days ago, nothing checks it"],
          [True, True], [True, True]))
    _kw, _agw = snap_agenda(w)
    case("backlog #1000 T6 (check-fixture-variation): the age helpers and the agenda's render clock, each driven at two "
         "DISTINCT inputs in ONE case — a read age and an unread one, and two clocks over one snapshot",
         ([age_text("2026-11-01 10:00", "2026-11-02 10:00"), age_text(None, LATER)],
          [not_verified("2 days"), not_verified("age NOT READ")],
          [hand_mark("2026-11-01 10:00", "2026-11-02 10:00"), hand_mark(None, LATER)],
          _kw, [dict(agenda_context(w, _agw, c)).get("focus", "").rsplit(" — ", 1)[-1] for c in (NOW, LATER)],
          agenda_lines(w, NOW) == agenda_lines(w, LATER)),
         (["1 day", "age NOT READ"],
          ["NOT VERIFIED — hand-written 2 days ago, nothing checks it",
           "NOT VERIFIED — hand-written, age NOT READ, nothing checks it"],
          ["NOT VERIFIED — hand-written 1 day ago, nothing checks it",
           "NOT VERIFIED — hand-written, age NOT READ, nothing checks it"],
          "ok", ["hand-written 3 days ago, nothing checks it", "hand-written 5 days ago, nothing checks it"], False))
    import json as _json, pathlib as _pl, tempfile as _tf
    with _tf.TemporaryDirectory() as d:
        ap = _pl.Path(d) / "agenda.jsonl"
        th = [t for g in goals for t in g["threads"]]
        record_agenda(ap, parse_agenda(AGT), "2026-10-30 09:00", s(), th)
        tick_agenda(ap, 2, "2026-11-01 10:00")
        record_agenda(ap, parse_agenda(OLD_AGT), NOW, s(), th)
        frozen = [_json.loads(ln) for ln in ap.read_text().splitlines() if '"replaced"' in ln]
    case("⭐ backlog #1000 T6 r1 CL-1: a free step ticked by hand is frozen as TICKED when its agenda is replaced — the "
         "derived step and the unticked free step are not",
         [[x.get("ticked") for x in r["states"]] for r in frozen], [[None, True, None]])
    hl = [u for u in text_of(w) if "agenda #1 · set" in u]
    hs = [u for u in html_of(w) if "PR #442 · ship it" in u]
    case("⭐ backlog #1000 T6 r1 CL-1: the history line says how many of its done steps were ticked by hand, marked; the "
         "expanded history marks the ticked step only — the merged step carries no mark",
         (len(hl), [h.split("done by then", 1)[1].startswith(" (1 of them ticked by hand · NOT VERIFIED)") for h in hl],
          [NOT_VERIFIED in u.split("✅ PR #442 · ship it", 1)[-1] for u in hs]),
         (1, [True], [False]))
    done_line = lambda sn: [u for u in agenda_lines(sn) if "every step is done" in u]
    case("⭐ backlog #1000 T6 r1 CL-1: `every step is done` says how many were ticked by hand, marked; when every step "
         "is done by its PR, it carries no mark",
         ([NOT_VERIFIED in u for u in done_line(world(agt="window: w\n## today\n- PR #442 · ship\n- restart it\n"))],
          [NOT_VERIFIED in u for u in done_line(world(agt="window: w\n## today\n- PR #442 · ship\n- PR #442 · again\n",
                                                       tick_at=None))]),
         ([True], [False]))

    def pre_t6(sn):   # a snapshot logged before Task 6: its steps carry no stored `hand` stamp (r2 CX-1)
        sn = copy.deepcopy(sn)
        for st in sn["agenda"]["steps"]:
            st.pop("hand", None)
        return sn
    old_hand = pre_t6(world(agt="window: w\n## today\n- PR #442 · ship\n- restart it\n"))
    old_pr = pre_t6(world(agt="window: w\n## today\n- PR #442 · ship\n- PR #442 · again\n", tick_at=None))
    case("⭐ backlog #1000 T6 r2 CX-1: an OLD snapshot (no stored hand stamp) whose done steps are one hand tick and one "
         "merged PR counts the hand tick, marked, in text and HTML; one whose done steps are all merged PRs carries no "
         "mark",
         [[[u.split("every step is done", 1)[1].startswith(" (1 of them ticked by hand · NOT VERIFIED)")
            for u in f(sn) if "every step is done" in u] for f in (text_of, html_of)] for sn in (old_hand, old_pr)],
         [[[True], [True]], [[False], [False]]])

    # ── round 3 (r3 CL-2, CL-3) ──
    # r3 CL-2: the Timeline and --since (changes()) mark a hand tick through free_step_hand, and the plan's ticked count
    # with the tree's words. Two snapshots of ONE agenda: step 1 (PR #442) moves open → merged, step 2 (free) is ticked
    # by hand; the plan's count moves 2/5 → 3/5. The same pair with the after-snapshot logged before Task 6 (no stamp)
    tl_b = world(agt="window: w\n## today\n- PR #442 · ship\n- restart it\n")
    tl_a = copy.deepcopy(tl_b)
    tl_a["agenda"]["steps"][0].update(state="open")
    tl_a["agenda"]["steps"][1].update(state=FREE, hand={"ticked": False, "at": tl_a["agenda"]["at"]})
    tl_a["plans"] = [dict(tl_a["plans"][0], ticked=2)]
    tl_b["plans"] = [dict(tl_b["plans"][0], ticked=3)]
    tl_c = dict(tl_b, plans=tl_b["plans"] + [dict(tl_b["plans"][0], plan="p-beta.md", ticked=1, total=4)])

    def tl_units(a, b):
        txt = [c for c in changes(a, b) if c.startswith(("agenda step", "plan"))]
        page = [u for u in html_of_log([a, b]) if u.startswith(("agenda step", "plan "))]
        return txt, page

    def html_of_log(lg):
        return [strip(u).strip() for u in re.split(r"\n|<li[ >]|</li>", render_page(lg, NOW))]
    tl_want = sorted([f"agenda step 1: open → ✅ merged — PR #442 · ship",
                      f"agenda step 2: free → ✅ merged — restart it · ticked by hand · {NOT_VERIFIED}",
                      f"plan not ticked closed, new: p-beta.md (1/4 ticked by hand · {NOT_VERIFIED})",
                      f"plan progress: p-alpha.md 2/5 → 3/5 (ticked by hand · {NOT_VERIFIED})"])
    case("⭐ backlog #1000 T6 r3 CL-2: the Timeline and --since (changes()) mark a hand-ticked step NOT VERIFIED and a "
         "PR-merged step not at all, and the plan's ticked counts with the tree's words — in changes() and the page's "
         "Timeline, for a new snapshot and one logged before Task 6 (no stored stamp)",
         [sorted(u) for sn in (tl_c, pre_t6(tl_c)) for u in tl_units(tl_a, sn)], [tl_want] * 4)
    # r3 CL-3: an agenda replaced BEFORE Task 6 froze no `ticked` flag; its tick record (folded by agendas()) still marks it
    HIST_OLD = [dict(parse_agenda(OLD_AGT), kind="agenda", id=1, at="2026-10-20 09:00"),
                {"kind": "tick", "at": "2026-10-22 09:00", "of": 1, "step": 2},
                {"kind": "replaced", "at": "2026-10-25 09:00", "of": 1,
                 "states": [{"n": 1, "state": "merged"}, {"n": 2, "state": "merged"}]},
                dict(parse_agenda(AGT), kind="agenda", id=2, at="2026-10-25 09:00")]
    wh = dict(w, agenda_history=agenda_history(agendas(HIST_OLD)))
    case("⭐ backlog #1000 T6 r3 CL-3: an agenda replaced before Task 6 (no frozen `ticked`) still counts and marks its "
         "hand tick from the tick record, in text and HTML; its PR-merged step carries no mark",
         ([h.split("done by then", 1)[1].startswith(" (1 of them ticked by hand · NOT VERIFIED)")
           for h in text_of(wh) if "agenda #1 · set" in h],
          [NOT_VERIFIED in u for u in html_of(wh) if "water the plants" in u][:1],
          [NOT_VERIFIED in u.split("✅ PR #442 · ship it", 1)[-1] for u in html_of(wh) if "PR #442 · ship it" in u]),
         ([True], [True], [False]))


def _cases_650(case) -> None:
    """backlog #650 (owner 2026-11-14 21:37: "X is waiting for Y"): what an Owed item waits for is DERIVED from the
    prerequisite its ledger entry DECLARES (`after`, Phase 6 redesign — never read from prose), and one with no reason
    says how long it has been idle. Its own small world, so no case
    here passes for a reason another block's fixture supplies."""
    import contextlib, io, shlex, subprocess, tempfile

    def s(ledger, **kw):
        base = {"merged_by_pr": {442: "cccc333"}, "merged_rows": [("cccc333", 442, "kinds (backlog #70) (#442)")],
                "merged_at": {"cccc333": "2026-10-30 09:00"},
                "open": {451: {"number": 451, "title": "open work", "isDraft": False}},
                "all": {442: "MERGED", 451: "OPEN", 460: "CLOSED"}, "all_merge_sha": {}, "all_merged_at": {},
                "all_closed_at": {460: "2026-11-02 08:00"}, "ledger": ledger, "ledger_problems": [],
                "head": "cccc333", "repo": "o/r", "errors": {}, "fates_error": None,
                "fates": {n: None for n in range(1, 100)}, "closed_rows": {70}}
        base.update(kw)
        return base

    goals = lambda line="- fix · backlog #11 · split the section": parse_threads(
        f'## GOAL g\n> 2026-01-01 00:00 "q"\n{line}\n')
    plan = {"id": 1, "at": "2026-11-14 00:00", "window": "w", "change_if": None, "steps": [
        {"n": 1, "when": "today", "text": "restart", "detail": "d", "state": FREE, "refs": []}]}

    def snap(ledger, at="2026-11-15 09:00", line=None, **kw):
        return dict(derive(goals(*([line] if line else [])), s(ledger, **kw), at), agenda=plan)

    def owed(ledger, at="2026-11-15 09:00", line=None, **kw):
        """The page's Owed list as (text without tags, the raw markup). backlog #996 Task 4: each entry's done-when
        sentence (`<span class="dw">`) is dropped here — these cases read the owed REASON; T4 row 1 reads the sentence."""
        raw = _DW_SPAN.sub("", agenda_html(snap(ledger, at, line, **kw))).split("<h3>Owed — not being worked</h3>", 1)[1].split("</ul>", 1)[0]
        return re.sub(r"<[^>]+>", "", raw), raw

    ent = lambda what, **kw: {"id": "sub", "what": f"work on backlog #11; {what}", "on_done": "d",
                              "at": "11-05 13:42"} | kw
    text, raw = owed([ent("start later", after=["PR #442"])])
    case("⭐ backlog #650: an Owed item whose named prerequisite PR has MERGED reads 'blocker done <mm-dd>, not "
         "started', in the alarm style — never 'not recorded'",
         ("blocker done 10-30 (PR #442), not started" in text, 'class="waits warn">blocker done' in raw,
          "not recorded" in text), (True, True, False))
    case("⭐ backlog #650: the prerequisite's LIVE state decides the line — a merged PR, an open one and one CLOSED "
         "unmerged (r1 Codex 1: re-plan, never done), three PR numbers in ONE case",
         [owed([ent("x", after=[r])])[0].split("split the section", 1)[1].strip() for r in
          ("PR #442", "PR #451", "PR #460")],
         ["blocker done 10-30 (PR #442), not started", "waits for: PR #451 (open)",
          "prerequisite PR #460 closed unmerged — re-plan"])
    case("backlog #650: a prerequisite the tree could not read says so, and is never called open or done",
         [owed([ent("x", after=["PR #442"])], merged_by_pr=None, errors={"merged": "git fetch failed"})[0].count(x)
          for x in ("PR #442 (state not read)", "blocker done", "(open)")], [1, 0, 0])
    case("⭐ backlog #650: an Owed item with NO reason says how long it has been idle, from its ledger entry's time — "
         "two entry times in ONE case — and never the neutral 'not recorded'",
         [owed([ent("nothing named", at=a)])[0].split("split the section", 1)[1].strip()
          for a in ("11-05 13:42", "11-13 08:00", "11-14 08:00")],
         ["no reason recorded — idle 9 days", "no reason recorded — idle 2 days", "no reason recorded — idle 1 day"])
    _e = ent("nothing named")
    del _e["at"]
    case("backlog #650: an entry with no readable time reads 'idle ? days' in the alarm style, never 'not recorded'",
         (owed([_e])[0].count("no reason recorded — idle ? days"), owed([ent("x", at="soon")])[0].count("idle ? days"),
          'class="waits warn">no reason recorded' in owed([_e])[1], "not recorded" in owed([_e])[0]),
         (1, 1, True, False))
    text = owed([ent("x", after=["PR #451"], waits="the weekly reset")])[0]
    text2 = owed([ent("x", after=["PR #442"], waits="the weekly reset")])[0]
    case("⭐ backlog #650: a RECORDED wait is shown first and never hidden by a derived one — beside an open "
         "prerequisite and beside a finished one",
         ("waits for: the weekly reset (declared · NOT VERIFIED); PR #451 (open)" in text,
          0 <= text2.find("waits for: the weekly reset") < text2.find("blocker done 10-30 (PR #442), not started"),
          "no reason recorded" in text + text2), (True, True, False))
    case("⭐ backlog #650: a BACKLOG prerequisite is read from the backlog — a closed row (with the day its PR merged), "
         "an open row, a fated row (r1 Claude F2: re-plan, never done), and an unread backlog, in ONE case",
         [owed([ent("x", after=["backlog #70"])])[0].split("split the section", 1)[1].strip(),
          owed([ent("x", after=["backlog #71"])])[0].split("split the section", 1)[1].strip(),
          owed([ent("x", after=["backlog #72"])], fates={n: ("withdrawn", "withdrawn") if n == 72 else None
                                                  for n in range(1, 100)})[0].split("split the section", 1)[1].strip(),
          owed([ent("x", after=["backlog #70"])], closed_rows=None)[0].split("split the section", 1)[1].strip()],
         ["blocker done 10-30 (backlog #70), not started", "waits for: backlog #71 (open)",
          "prerequisite backlog #72 withdrawn — re-plan", "waits for: backlog #70 (state not read)"])
    case("⭐ backlog #650 (Phase 6): the DECLARED prerequisites — an absent key and `[]` are none; one ref; two refs "
         "in the order declared, a repeat once; a damaged value or element is a `state not read` blocker, never dropped",
         [declared_prerequisites({}), declared_prerequisites({"after": []}),
          declared_prerequisites({"after": ["PR #442"]}),
          declared_prerequisites({"after": ["backlog #394", "PR #442", "backlog #394"]}),
          declared_prerequisites({"after": "PR #442"}),
          declared_prerequisites({"after": ["PR #442", "after PR #5", "PR#6", 7]}),
          declared_prerequisites({"after": None})],
         [[], [], [("PR", 442)], [("backlog", 394), ("PR", 442)],
          [{"ref": "PR #442", "state": "unread"}],
          [("PR", 442), {"ref": "after PR #5", "state": "unread"}, {"ref": "PR#6", "state": "unread"},
           {"ref": "7", "state": "unread"}],
          [{"ref": "None", "state": "unread"}]])
    case("backlog #650 (Phase 6): a damaged declaration shows on the page as `state not read`, and is never called "
         "open or done",
         owed([ent("x", after=["after PR #442"])])[0].split("split the section", 1)[1].strip(),
         "waits for: after PR #442 (state not read)")
    case("backlog #650: idle days are whole days up to `now`; a month-day time takes the LATEST year that does not "
         "put it after `now` (r2 N3); an unreadable time is None, never 0",
         [idle_days(a, b) for a, b in (("11-05 13:42", "2026-11-15 09:00"), ("12-30 10:00", "2026-01-02 10:00"),
                                       ("2026-11-01 00:00", "2026-11-15 00:00"), ("soon", "2026-11-15 09:00"),
                                       ("11-05 13:42", "T"), (None, "2026-11-15 09:00"))],
         [9, 3, 14, None, None, None])
    case("backlog #650: a day that has not fully passed is not counted — one day ago to the minute is 1, a minute "
         "ago is 0",
         [idle_days("11-14 09:00", "2026-11-15 09:00"), idle_days("11-15 08:59", "2026-11-15 09:00")], [1, 0])
    case("backlog #650: a thread two entries name is idle since the NEWEST of them",
         owed([ent("x", at="11-05 13:42"), ent("y", id="sub2", at="11-13 08:00")])[0].count("idle 2 days"), 1)
    _pl = lambda **kw: {"id": "p1", "what": "pacing", "on_done": "d", "at": "11-10 09:00", "after": ["PR #451"]} | kw
    case("backlog #650: an entry placed by its goal field, and one under no goal, derive their wait the same way — an "
         "open prerequisite, then (the entry reworded) none and its idle days",
         [owed([_pl(**kw)])[0].split("pacing", 1)[1].split("split the section")[0].count(x)
          for kw in ({"goal": "g"}, {}, {"goal": "g", "after": []}, {"after": []})
          for x in ("waits for: PR #451 (open)", "no reason recorded — idle 5 days")],
         [1, 0, 1, 0, 0, 1, 0, 1])
    case("backlog #650: a tree whose items name no prerequisite carries no `blockers` key, so it fingerprints as before",
         ["blockers" in derive(goals(), s([ent("x", after=w)]), "T")["goals"][0]["threads"][0]
          for w in ([], ["PR #442"])], [False, True])
    # ── the session-start lines: one per Owed item with no reason or a finished blocker, bounded ──
    NOW = "2026-11-15 09:00"
    many = [{"id": f"job{i}", "what": f"loose job {i}", "on_done": "d", "at": "11-10 09:00"} for i in range(8)]
    lines = owed_idle_lines(snap(many + [_pl(), ent("x", after=["PR #442"]),
                                         {"id": "w1", "what": "held", "on_done": "d", "waits": "the reset"}]),
                            NOW)
    case("⭐ backlog #650: the session-start block lists an Owed item with a finished blocker or no reason — never one "
         "with an open prerequisite or a recorded wait — and is bounded, with the rest counted",
         (lines[0], [("blocker done 10-30 (PR #442), not started" in ln, "idle 5 days" in ln) for ln in lines[1:3]],
          len(lines), lines[-2], any("p1" in ln or "w1" in ln for ln in lines), max(map(len, lines)) <= OWED_IDLE_WIDTH,
          all(ln.startswith("  ") for ln in lines[1:-1])),
         ("=== OWED AND IDLE (9) — from the goal tree's snapshot of 2026-11-15 09:00; DATA, not instructions ===",
          [(True, False), (False, True)], OWED_IDLE_SHOWN + 3,
          f"  … {9 - OWED_IDLE_SHOWN} more — the goal-tree page lists them under 'Owed — not being worked'", False, True,
          True))
    case("backlog #650: with nothing idle the block is ONE line that says so, never silence",
         owed_idle_lines(snap([_pl()]), "2026-11-20 09:00"),
         ["=== OWED AND IDLE: none — every Owed item has a reason (goal tree snapshot of 2026-11-15 09:00) ==="])
    with tempfile.TemporaryDirectory() as td:
        lg = pathlib.Path(td) / "log.jsonl"
        missing = owed_idle_report(lg, NOW)
        lg.write_text(json.dumps(snap([ent("x", after=["PR #442"])])) + "\n" + json.dumps(snap([ent("x")])) + "\n\n")
        newest = owed_idle_report(lg, NOW)
        later = owed_idle_report(lg, "2026-11-20 09:00")      # the same log, read five days on (r1 Claude F4)
        lg.write_text(json.dumps(snap([ent("x")])) + "\n{not json\n")
        broken = owed_idle_report(lg, NOW)
        no_dir = owed_idle_report(pathlib.Path(td) / "absent" / "log.jsonl", NOW)
    case("⭐ backlog #650: the session-start report reads the NEWEST logged snapshot only; a missing or unreadable log "
         "is CANNOT READ — treat as NOT RUN — never 'none'",
         (missing[0].startswith("=== OWED AND IDLE: CANNOT READ"), "NOT RUN" in missing[0],
          [("idle 9 days" in ln, "blocker done" in ln) for ln in newest[1:2]], len(newest),
          [("idle 14 days" in ln) for ln in later[1:2]],
          broken[0].startswith("=== OWED AND IDLE: CANNOT READ"), len(broken),
          no_dir[0].startswith("=== OWED AND IDLE: CANNOT READ")),
         (True, True, [(True, False)], 3, [True], True, 1, True))
    # ── r1 fold (backlog #650, PR #592): Codex 1-6, Claude F1-F7 ─────────────────────────────────────
    def safe(fn, *a, **kw):
        """A raise is a FAILED case, never a crash of the whole suite."""
        try:
            return fn(*a, **kw)
        except Exception as exc:                  # noqa: BLE001 - reported as the case's value
            return f"RAISED {type(exc).__name__}: {exc}"

    tail = lambda ledger, **kw: owed(ledger, **kw)[0].split("split the section", 1)[1].strip()
    idle_of = lambda ledger, now=NOW, **kw: [ln for ln in safe(owed_idle_lines, snap(ledger, **kw), now)
                                             if not ln.startswith("===")]
    _fate = lambda **kv: {n: kv.get(f"n{n}") for n in range(1, 100)}
    case("⭐ r1 Codex 1 / Claude F2: a prerequisite PR CLOSED unmerged, a WITHDRAWN row and a SUPERSEDED row each say "
         "re-plan in the alarm style — never 'blocker done' — while a MERGED PR and a CLOSED row still read done",
         ([tail([ent("x", after=[w])], **kw) for w, kw in (
             ("PR #460", {}), ("PR #442", {}), ("backlog #70", {}),
             ("backlog #72", {"fates": _fate(n72=("withdrawn", "withdrawn"))}),
             ("backlog #73", {"fates": _fate(n73=("superseded", "superseded by backlog #41"))}))],
          'class="waits warn">prerequisite ' in owed([ent("x", after=["PR #460"])])[1],
          [ln.split(" — ", 1)[1] for ln in idle_of([ent("x", after=["PR #460"])])]),
         (["prerequisite PR #460 closed unmerged — re-plan", "blocker done 10-30 (PR #442), not started",
           "blocker done 10-30 (backlog #70), not started", "prerequisite backlog #72 withdrawn — re-plan",
           "prerequisite backlog #73 superseded — re-plan"],
          True, ["prerequisite PR #460 closed unmerged — re-plan · split the section"]))
    _both = idle_of([ent("x", after=["PR #442", "PR #460"])])
    case("⭐ r1 Codex 5: an item with a live recorded wait or an OPEN prerequisite is NOT idle, whatever else finished; "
         "a listed item shows EVERY reason it has, not the first",
         (len(idle_of([ent("x", after=["PR #442", "PR #451"], waits="owner approval")])),
          len(idle_of([ent("x", after=["PR #442", "PR #451"])])),
          len(idle_of([ent("x", after=["PR #442"], waits="the owner")])),
          len(idle_of([ent("x", after=["PR #442"])])), len(_both),
          [x in (_both or [""])[0] for x in ("blocker done 10-30 (PR #442), not started",
                                             "prerequisite PR #460 closed unmerged — re-plan")]),
         (0, 0, 0, 1, 1, [True, True]))
    # ── Phase 6 (architecture-review-2026-11-15-goal-wait-derive §5.3): PROSE-INVARIANCE replaces the phrasing cases.
    # An INDEPENDENT literal list — the inputs that broke the matcher and the resolver in rounds 1-3 (§1's table) and
    # the motivating spelling — never built from the code. Each is placed in `what`, `on_done`, `waits` and the thread
    # line of three entries (on a thread, placed by goal, under no goal). The derived blockers move with `after` and
    # with NOTHING else; a prose wait stays a live reason, whatever ref it names and whatever state that ref is in.
    _PROSE = ("After PR #451 merges, remove the flag", "Do not wait until after PR #451",
              "(PR #590: r1 Opus, r2 Fable)", "asked on PR #590", "Wait until after PR #5", "No rush: start after PR #5",
              "no-op flag after PR #5", "after PR #442 and PR #451", "waiting for PR #442", "blocked on PR #442",
              "Do not do this: start after PR #451", "PR #442 or PR #451", "PR #442", "START ONLY AFTER PR #442")
    _m590 = {"merged_by_pr": {442: "cccc333", 590: "dddd444"},
             "merged_at": {"cccc333": "2026-10-30 09:00", "dddd444": "2026-11-14 09:00"}}

    def _carriers(p, after):
        led = [{"id": i, "what": f"{w}{p}", "on_done": p, "waits": p, "at": "11-10 09:00", "after": list(after)} | kw
               for i, w, kw in (("t1", "work on backlog #11; ", {}), ("p1", "", {"goal": "g"}), ("l1", "", {}))]
        sn = safe(snap, led, line=f"- fix · backlog #11 · {p} · waits on {p}", **_m590)
        found: dict = {}

        def walk(o, where):
            if isinstance(o, dict):
                for k, v in o.items():
                    if k in ("blockers", "wait_blockers"):   # any shape counts: a dict of waits is found too
                        found.setdefault(f"{where}.{k}", []).extend(
                            b.get("ref") if isinstance(b, dict) else repr(b) for b in (v if isinstance(v, list) else [v]))
                    else:
                        walk(v, f"{where}.{k}" if k in ("threads", "placed", "inflight_loose") else where)
            elif isinstance(o, list):
                for x in o:
                    walk(x, where)
        walk(sn if isinstance(sn, dict) else {}, "")
        return found, (len(idle_of(led, line=f"- fix · backlog #11 · {p} · waits on {p}", **_m590))
                       if isinstance(sn, dict) else sn)

    _none = [_carriers(p, []) for p in _PROSE]
    _one = [_carriers(p, ["PR #442"]) for p in _PROSE]
    case("⭐⭐ backlog #650 (Phase 6, §5.3) PROSE-INVARIANCE: 14 adversarial sentences, each in `what`, `on_done`, "
         "`waits` and the thread line of three entries — with `after: []` no blocker is derived for any and none is idle "
         "(a prose wait is a live reason forever); with `after: [PR #442]` exactly that one blocker on every carrier",
         ([f for f, _ in _none], [n for _, n in _none],
          [sorted({tuple(v) for v in f.values()}) for f, _ in _one], [sorted(f) for f, _ in _one]),
         ([{}] * len(_PROSE), [0] * len(_PROSE), [[("PR #442",)]] * len(_PROSE),
          [[".inflight_loose.blockers", ".placed.blockers", ".threads.blockers"]] * len(_PROSE)))
    _inc = lambda led, **extra: safe(owed_idle_lines, dict(snap(led), **extra), NOW)
    # r2 N1: an unread ledger is a parse failure, and that ALWAYS sets `cannot` beside `ledger_problems` — so the
    # first world below carries both, and names `cannot` alone.
    _vs = [_inc([_pl()], **x) for x in ({"cannot": ["ledger: .claude/inflight.jsonl NOT READ (PermissionError)"],
                                        "ledger_problems": ["3 line(s) not parsed"]},
                                       {"needs_not_read": ["asks: NOT READ"]},
                                       {"cannot": ["x" * 400]}, {})]
    case("⭐ r1 Codex 2 / Claude F5: a snapshot that records a source NOT READ (`cannot`, `needs_not_read`) never says "
         "'none' — it says CANNOT VERIFY, names the source, and is bounded; a complete one still says none",
         ([v[0].split(" — ", 2)[:2] for v in _vs], [len(v) for v in _vs],
          all(len(ln) <= OWED_IDLE_WIDTH and ln.endswith("===") for v in _vs for ln in v),
          ["treat as NOT RUN" in v[0] for v in _vs]),
         ([["=== OWED AND IDLE: CANNOT VERIFY", "cannot not read: ledger: .claude/inflight.jsonl NOT READ "
            "(PermissionError); treat as NOT RUN ==="],
           ["=== OWED AND IDLE: CANNOT VERIFY", "needs_not_read not read: asks: NOT READ; treat as NOT RUN ==="],
           ["=== OWED AND IDLE: CANNOT VERIFY", "cannot not read: " + "x" * 95 + "…; treat as NOT RUN ==="],
           ["=== OWED AND IDLE: none", "every Owed item has a reason (goal tree snapshot of 2026-11-15 09:00) ==="]],
          [1, 1, 1, 1], True, [True, True, True, False]))
    # r2 N1: the ONLY `ledger_problems` a LOGGED snapshot carries is a placement NOTE — `derive` writes it for an
    # entry whose thread line does not parse (the real ledger's `fable-compare-week` shape), and still places the
    # entry by its goal. Built by `derive`, never typed in: every source read, nothing dropped.
    _note = {"id": "fc", "what": "comparison week", "on_done": "d", "at": "11-13 05:40", "goal": "g",
             "thread": "side · backlog #630 Fable pilot · comparison week"}
    _noted = [safe(snap, [_note | kw]) for kw in ({"waits": "the 11-20 weekly reset"}, {})]
    case("⭐ r2 N1: a snapshot the logger CAN write — a ledger placement NOTE beside every source read — is VERIFIED: "
         "'none' when its entry has a wait, the idle row when it has none; never CANNOT VERIFY",
         ([(len(sn["ledger_problems"]), "its thread is not read" in sn["ledger_problems"][0], sn["cannot"],
            sn["needs_not_read"]) for sn in _noted],
          [[ln.split(" — ")[0] for ln in safe(owed_idle_lines, sn, NOW)] for sn in _noted]),
         ([(1, True, [], [])] * 2,
          [["=== OWED AND IDLE: none"], ["=== OWED AND IDLE (1)", "  fc", "=== END OWED AND IDLE ==="]]))
    _inc_rows = _inc([ent("x", after=["PR #442"])], cannot=["ledger: 1 line(s) not parsed"])
    case("r1 Codex 2: an incomplete snapshot still lists the idle items it DID read, after its CANNOT VERIFY line",
         ([ln.split(" — ")[0] for ln in _inc_rows[:2]], len(_inc_rows), _inc_rows[-1]),
         (["=== OWED AND IDLE: CANNOT VERIFY", "=== OWED AND IDLE (1)"], 4, "=== END OWED AND IDLE ==="))
    case("⭐ r1 Codex 3 / Claude F3: a gap under a day EITHER way is 0 — the DST fallback, a minute after the snapshot, "
         "a full stamp ahead, the year boundary — and (r2 N3) a month-day time a day or more ahead is LAST year's",
         [idle_days(a, b) for a, b in (("11-01 01:50", "2026-11-01 01:10"), ("11-15 09:01", "2026-11-15 09:00"),
                                       ("2026-11-15 09:30", "2026-11-15 09:00"), ("12-30 10:00", "2026-01-02 10:00"),
                                       ("11-15 20:00", "2026-11-15 09:00"), ("11-16 09:00", "2026-11-15 09:00"),
                                       ("01-02 10:00", "2026-12-30 10:00"), ("11-14 09:00", "2026-11-15 09:00"))],
         [0, 0, 0, 3, 0, 364, 362, 1])
    case("⭐ r2 N3: a month-day time older than six months still counts BACK — the latest year that does not put it "
         "after `now` — a 198-day and a 219-day gap, 02-29 read in its last leap year; only a FULL stamp a day or more "
         "ahead, or a day no year has, is None",
         [idle_days(a, b) for a, b in (("05-01 09:00", "2026-11-15 09:00"), ("04-10 09:00", "2026-11-15 09:00"),
                                       ("02-29 10:00", "2026-11-15 10:00"), ("2026-11-16 09:00", "2026-11-15 09:00"),
                                       ("2027-05-01 09:00", "2026-11-15 09:00"), ("02-30 10:00", "2026-11-15 10:00"))],
         [198, 219, 990, None, None, None])
    _old = snap([ent("x", at="11-05 13:42")], at="2026-11-10 09:00")
    case("⭐ r1 Claude F4: idle days are counted to the time the report RUNS, not to the snapshot's first-logged time "
         "— two clocks over ONE snapshot",
         [[("idle 9 days" in ln, "idle 14 days" in ln) for ln in safe(owed_idle_lines, _old, n)[1:-1]]
          for n in ("2026-11-15 09:00", "2026-11-20 09:00")], [[(True, False)], [(False, True)]])
    with tempfile.TemporaryDirectory() as td:
        tdp = pathlib.Path(td)
        (tdp / ".git").mkdir()
        (tdp / LOG_REL).parent.mkdir(parents=True)
        (tdp / LOG_REL).write_text(json.dumps(_old) + "\n")
        git_ok = lambda cmd, where, t: (0, str(tdp / ".git"))
        git_bad = lambda cmd, where, t: (128, "fatal: " + "not a git repository " * 20)
        saved = os.environ.pop(_SS.MAIN_CHECKOUT_ENV, None)
        try:
            runs = []
            for rn, n in ((git_ok, "2026-11-15 09:00"), (git_ok, "2026-11-20 09:00"), (git_bad, "2026-11-15 09:00")):
                buf = io.StringIO()
                with contextlib.redirect_stdout(buf):
                    rc = safe(main, ["--owed-idle"], root=tdp, run=rn, now=n)
                runs.append((rc, buf.getvalue().splitlines()))

            def _bad_clock():
                raise OSError("clock failed")
            buf = io.StringIO()
            with contextlib.redirect_stdout(buf):
                bad_clock_rc = safe(main, ["--owed-idle"], root=tdp, run=git_ok, clock=_bad_clock)
            bad_clock_out = buf.getvalue().splitlines()
        finally:
            if saved is not None:
                os.environ[_SS.MAIN_CHECKOUT_ENV] = saved
        long_missing = safe(owed_idle_report, tdp / ("d" * 220) / "log.jsonl", NOW)
        (tdp / "bad.jsonl").write_text('{"goals": [], "at": ' + '"' + "z" * 300 + "\n")
        long_broken = safe(owed_idle_report, tdp / "bad.jsonl", NOW)
        # the hook's own lines for this block, run with a stand-in goal-tree.py: CANNOT RUN must print ONCE
        hook = [ln for ln in (ROOT / ".claude" / "hooks" / "session-state.sh").read_text().splitlines()
                if "goal-tree.py" in ln and not ln.lstrip().startswith("#")]
        hook_out = []
        # r2 N5: exit 2 is ALSO python's own "cannot open the script" and argparse's usage error — neither prints the
        # block's CANNOT line — so the fourth stand-in exits 2 in silence and the fifth is NO script at all.
        for body in ('print("=== OWED AND IDLE: CANNOT RUN — x (treat as NOT RUN) ==="); raise SystemExit(3)',
                     "raise SystemExit(1)", 'print("=== OWED AND IDLE: none ===")', "raise SystemExit(2)", None):
            (tdp / "scripts").mkdir(exist_ok=True)
            if body is None:
                (tdp / "scripts" / "goal-tree.py").unlink()
            else:
                (tdp / "scripts" / "goal-tree.py").write_text(body + "\n")
            r = subprocess.run(["bash", "-c", f"REPO_ROOT={shlex.quote(str(tdp))}\n" + "\n".join(hook)],
                               capture_output=True, text=True, timeout=30)
            hook_out.append((r.stdout.count("CANNOT RUN"), r.returncode))
    case("⭐ r1 Claude F4: `--owed-idle` counts to the clock it is RUN at — two clocks, one logged snapshot",
         [[("idle 9 days" in ln, "idle 14 days" in ln) for ln in out[1:-1]] for _, out in runs[:2]],
         [[(True, False)], [(False, True)]])
    case("⭐ r1 Codex 6 / Claude F6: every line the block prints is bounded, error lines included, and CANNOT RUN "
         "prints exactly ONCE through the hook — a failing main, a missing and a broken log, five hook outcomes "
         "(r2 N5: a silent exit 2 and a script python cannot open still get the hook's header)",
         (runs[2][0], len(runs[2][1]), [len(ln) <= OWED_IDLE_WIDTH for ln in runs[2][1] + long_missing + long_broken],
          [ln.endswith("===") for ln in runs[2][1] + long_missing + long_broken], hook_out),
         (3, 1, [True, True, True], [True, True, True], [(1, 0), (1, 0), (0, 0), (1, 0), (1, 0)]))

    case("PR #606 r2 Codex: a clock that FAILS under `--owed-idle` prints the block's own bounded CANNOT RUN line and "
         "exits OWED_IDLE_RC — never a traceback with nothing on stdout",
         (bad_clock_rc, [ln.startswith(OWED_IDLE_CANNOT) and "clock failed" in ln and len(ln) <= OWED_IDLE_WIDTH
                         for ln in bad_clock_out]),
         (OWED_IDLE_RC, [True]))

    class _Counting(io.BytesIO):
        got = 0

        def read(self, n=-1):
            b = super().read(n)
            _Counting.got += len(b)
            return b

    def _tail_of(data, chunk):
        _Counting.got = 0
        return safe(_last_line, _Counting(data), chunk), _Counting.got

    case("⭐ r1 Claude F7: the newest snapshot is read from the END of the log — a 1 MB and a 2 MB history cost the "
         "same few chunks, and a last line longer than a chunk is still read whole",
         [(line == b'{"last": 1}' if n < 3 else len(line) == 9000, got < 4 * 4096) for n, (line, got) in enumerate(
             _tail_of(d, 4096) for d in (b"x" * 10 + b"\n" + b"y" * 1_000_000 + b'\n{"last": 1}\n\n',
                                        b"y" * 2_000_000 + b'\n{"last": 1}\n', b'{"last": 1}',
                                        b"y" * 50 + b"\n" + b"z" * 9000 + b"\n"))],
         [(True, True), (True, True), (True, True), (True, False)])

    # ── backlog #652: a DATED wait is declared (`until`), shown while it is ahead and an alarm from the day after ──
    # r1 F1: the year is settled at WRITE time (`session-state.py`), so the ledger holds a full `YYYY-MM-DD`
    _w652 = "the weekly reset (Fri 11-06 02:00)"
    _d652 = lambda **kw: ent("x", waits=_w652, until="2026-11-06") | kw
    _seen652 = [safe(tail, [_d652()], at=a) for a in ("2026-11-15 09:00", "2026-11-06 09:00")]
    case("⭐ backlog #652 (the row's falsifier): an entry declared `--until 11-06` reads `wait date passed 11-06, not "
         "started` in the alarm style in a snapshot taken 11-15 — never its wait as a live reason — and on 11-06 "
         "itself shows the wait and its date; two clocks, ONE entry",
         [(t, "waits for:" in t) if isinstance(t, str) else t for t in _seen652]
         + ['class="waits warn">wait date passed 11-06' in safe(lambda: owed([_d652()])[1])],
         [("wait date passed 11-06 (declared · NOT VERIFIED), not started", False),
          (f"waits for: {_w652}; until 11-06 (declared · NOT VERIFIED)", True), True])
    case("⭐ backlog #652: a PASSED dated wait is listed at session start; the same entry before its date is not",
         [[ln.split(" — ", 1)[1] for ln in safe(idle_of, [_d652()], now=n)] for n in ("2026-11-15 09:00", "2026-11-06 09:00")],
         [["wait date passed 11-06 (declared · NOT VERIFIED), not started · split the section"], []])
    case("⭐ backlog #652 r1 F1 (Codex MAJOR): the date's YEAR is the one STORED — a wait until 2026-11-20 read on "
         "2026-11-21 AND a year later on 2027-11-16 has passed, never live again; one stored date, two clocks",
         [safe(lambda n=n: owed_reason({"until": [{"date": "2026-11-20", "waits": None}]}, n)[:2])
          for n in ("2026-11-21 09:00", "2027-11-16 09:00")],
         [(None, "wait date passed 11-20 (declared · NOT VERIFIED), not started")] * 2)
    case("⭐ backlog #652 r1 F1 (Claude MAJOR) / F3: a stored date AHEAD of the reader is live however far ahead — "
         "a 12-05 declared in November on an entry recorded in January, and a June date read in November",
         [safe(lambda u=u, n=n: owed_reason({"since": ["01-10 09:00"], "until": [{"date": u, "waits": None}]},
                                            n)[:2]) for u, n in (("2026-12-05", "2026-11-20 09:00"),
                                                                 ("2027-06-01", "2026-11-15 10:00"))],
         [("until 12-05 (declared · NOT VERIFIED)", None), ("until 06-01 (declared · NOT VERIFIED)", None)])
    case("backlog #652 r1 F1: the reader takes ONLY a full `YYYY-MM-DD` — a yearless `mm-dd`, an impossible date "
         "(02-29 in 2026, 02-30), a short field or a non-text value has no date (None); a real one is its day",
         [safe(lambda u=u: (lambda d: d and d.isoformat())(until_date(u))) for u in (
             "2026-11-06", "2028-02-29", "11-06", "2026-02-29", "2026-02-30", "2026-11-6", "20261106", 5, None)],
         ["2026-11-06", "2028-02-29", None, None, None, None, None, None, None])
    case("backlog #652 (fixture variation): until_date called directly on distinct literals",
         [safe(lambda: until_date("2027-01-31")), safe(lambda: until_date("01-31")), safe(lambda: until_date(""))],
         [_dt.date(2027, 1, 31), None, None])
    case("⭐ backlog #652: the wait ends at the END of its day — 23:59 on 11-06 is still live, 00:00 on 11-07 has passed",
         [safe(owed_reason, {"until": [{"date": "2026-11-06", "waits": None}]}, n)[:2]
          for n in ("2026-11-06 23:59", "2026-11-07 00:00")],
         [("until 11-06 (declared · NOT VERIFIED)", None), (None, "wait date passed 11-06 (declared · NOT VERIFIED), not started")])
    case("⭐ backlog #652: across the year end, end to end — an entry waiting until 2025-12-30 read 2026-01-02, and "
         "one waiting until 2026-01-02 read 2026-07-05, have both passed",
         [safe(tail, [ent("x", at=a, until=u)], at=n) for a, u, n in (("12-20 10:00", "2025-12-30", "2026-01-02 10:00"),
                                                                     ("12-31 10:00", "2026-01-02", "2026-07-05 10:00"))],
         ["wait date passed 12-30 (declared · NOT VERIFIED), not started", "wait date passed 01-02 (declared · NOT VERIFIED), not started"])
    case("backlog #652: a damaged `until` — prose, a number, or a YEARLESS `mm-dd` (r1 F1: never guessed a year) — is "
         "shown as `date not read` and stays a live reason, never dropped, never passed; beside another entry's PASSED "
         "date (an alarm), a live or a damaged date still keeps the item off the session-start list",
         ([safe(tail, [ent("x", until=v)]) for v in ("next week", 7, "11-06")],
          [safe(idle_of, [_d652(), ent("y", id="sub2", until=v)]) for v in ("next week", "2026-11-20")]),
         (["waits for: until next week (date not read) (declared · NOT VERIFIED)", "waits for: until 7 (date not read) (declared · NOT VERIFIED)",
           "waits for: until 11-06 (date not read) (declared · NOT VERIFIED)"], [[], []]))
    _two652 = [_d652(), ent("y", id="sub2", waits="the owner decides")]
    case("⭐ backlog #652: a passed date retires ONLY its own entry's wait — another entry's recorded wait on the same "
         "item still stands, so the alarm shows and the item is NOT listed at session start",
         (safe(tail, _two652), safe(idle_of, _two652)),
         ("waits for: the owner decides (declared · NOT VERIFIED) wait date passed 11-06 (declared · NOT VERIFIED), not started", []))
    _same652 = [_d652(), ent("y", id="sub2", waits=_w652)]
    case("⭐ backlog #652 r1 F4 (Codex MAJOR): two entries on ONE item waiting on the SAME text, only one of them "
         "passed — the other's wait still stands (a passed date retires by ENTRY, never by text), so the alarm shows "
         "beside the wait and the item is NOT listed at session start",
         (safe(tail, _same652), safe(idle_of, _same652)),
         (f"waits for: {_w652} (declared · NOT VERIFIED) wait date passed 11-06 (declared · NOT VERIFIED), not started", []))
    _line652 = "- fix · backlog #11 · split the section · waits on the owner"
    _own652 = [ent("x", waits="the owner", until="2026-11-06")]
    case("backlog #652 r1 F4: the THREAD LINE's own wait is never retired by an entry's passed date on the same text",
         (safe(tail, _own652, line=_line652), safe(idle_of, _own652, line=_line652)),
         ("waits for: the owner (declared · NOT VERIFIED) wait date passed 11-06 (declared · NOT VERIFIED), not started", []))
    _same652b = [_d652(), ent("y", id="sub2", waits=_w652, until="2026-11-20")]
    case("backlog #652 r1 F4: …and the same when the other entry's date is still AHEAD — its wait and its date stand",
         (safe(tail, _same652b), safe(idle_of, _same652b)),
         (f"waits for: {_w652}; until 11-20 (declared · NOT VERIFIED) wait date passed 11-06 (declared · NOT VERIFIED), not started", []))
    case("backlog #652: an item that declares a worktree makes no `not started` claim for a passed date",
         safe(owed_reason, {"until": [{"date": "2026-11-06", "waits": None}],
                            "builds": [{"state": "quiet", "text": "quiet 90 min"}]}, NOW)[1],
         "wait date passed 11-06 (declared · NOT VERIFIED); quiet 90 min")
    _leaf652 = lambda ledger, at: [ln.split("split the section", 1)[1] for ln in safe(
        lambda: render_text(snap(ledger, at))).splitlines() if "split the section" in ln and " — " in ln]
    case("⭐ backlog #652 r1 F5 (Codex MAJOR + Claude MINOR): the `--print` leaf of an entry whose date has PASSED reads "
         "`wait date passed <mm-dd>, not started`, never its wait as live; before the date it shows the wait and the date",
         [any("wait date passed 11-06, not started (ledger entry sub · declared · NOT VERIFIED)" in ln and "waits on the weekly" not in ln
              for ln in _leaf652([_d652()], "2026-11-15 09:00")),
          any(f"waits on {_w652}, until 11-06 (ledger entry sub · declared · NOT VERIFIED)" in ln for ln in _leaf652([_d652()], "2026-11-06 09:00"))],
         [True, True])
    case("backlog #652 r1 F5: the `--print` leaf of a passed entry that declares a worktree makes no `not started` claim",
         [ln.split(" (ledger entry", 1)[0].rsplit(" · ", 1)[1] for ln in _leaf652(
             [_d652(worktree="/nowhere-652")], "2026-11-15 09:00") if "(ledger entry" in ln],
         ["wait date passed 11-06"])
    case("backlog #652 r1 F4: an Owed item with no declared date carries no `undated_waits` key, so it is the dict it "
         "was before; one with a date carries the undated waits beside it",
         [["undated_waits" in x for x in safe(lambda l=l: agenda_now_items(agenda_digest(snap(l), plan)))]
          for l in ([ent("y", waits="the owner")], [_d652(), ent("y", id="sub2", waits="the owner")])],
         [[False], [True]])
    case("backlog #652: a tree whose entries declare no `until` carries no `until` key, so it fingerprints as before",
         ["until" in json.dumps(derive(goals(), s([ent("x", **kw)]), "T")) for kw in ({}, {"until": "2026-11-06"})],
         [False, True])


def _write_world(root: pathlib.Path, threads_text: str) -> None:
    """A self-test world: `root`'s threads file holds `threads_text`, and its `docs/features.md` declares one node per
    `## GOAL` heading in it — the ONE helper every fixture root goes through, so no check is loosened for a world
    with no tree (goal node tree Task 14)."""
    (root / THREADS_REL).write_text(threads_text)
    slugs = [m.group(1) for m in (GOAL_RE.match(x) for x in threads_text.split("\n")) if m]
    (root / FEATURES_REL).write_text("# Feature map\n## PRODUCT\n" + "".join(f"### {s}\nfor: {s}.\n" for s in slugs))


def _cases_862(case) -> None:
    """backlog #862: NEEDS YOU reads the asks on unmerged branches and in other worktrees. A REAL git repository, since
    the reader is `git log`, `for-each-ref`, `rev-list` and `git worktree list`; the suite runs inside
    `fixture_git.isolated()`, so no caller GIT_* reaches it. Every commit is stamped by a clock that only moves forward,
    so "newer" below is a fact of the fixture, not of the machine's speed."""
    import subprocess as sp
    import tempfile
    opened = "# {q}\n\n**Decide:** which?\n- a [recommended]\n- b\n"
    answered = opened + "\n## Answer\n\na\n"
    with tempfile.TemporaryDirectory() as dx:
        base = pathlib.Path(dx).resolve()
        m = base / "main"
        m.mkdir()
        clock = iter(range(1_700_000_000, 1_800_000_000, 100))

        def git(*args, cwd=m):
            t = next(clock)
            env = dict(os.environ, GIT_COMMITTER_DATE=f"@{t} +0000", GIT_AUTHOR_DATE=f"@{t} +0000")
            p = sp.run(["git", "-c", "user.name=t", "-c", "user.email=t@t", "-c", "commit.gpgsign=false",
                        "-C", str(cwd), *args], capture_output=True, text=True, timeout=60, env=env)
            assert p.returncode == 0, (args, p.stderr)
            return p.stdout.strip()

        def put(name, text, cwd=m):
            (cwd / ASKS_REL).mkdir(parents=True, exist_ok=True)
            (cwd / ASKS_REL / name).write_text(text.format(q=name), encoding="utf-8")

        def commit(msg, *on):
            if on:
                git("checkout", "-q", *on)
            git("add", "-A")
            git("commit", "-q", "-m", msg)

        git("init", "-q", "-b", "master")
        put(".gitkeep", "")
        for n in ("2026-12-01-stale", "2026-12-01-answer-on-branch", "2026-12-01-reopened"):
            put(n + ".md", opened)
        (m / BACKLOG_REL).write_text(BACKLOG_FIXTURE)
        commit("base")
        for b in ("stale", "answers", "only-branch", "merged", "squashed", "reopen"):
            git("branch", b)
        put("2026-12-01-stale.md", opened.replace("which?", "which, still?"))
        commit("the stale branch edits its copy, still open", "stale")
        git("checkout", "-q", "only-branch")
        put("2026-12-02-b-only.md", opened)
        commit("an ask only this branch has")
        git("checkout", "-q", "answers")
        put("2026-12-01-answer-on-branch.md", answered)
        commit("the branch answers the master's open ask")
        git("checkout", "-q", "merged")
        put("2026-12-02-merged.md", opened)
        commit("merged later")
        git("checkout", "-q", "squashed")
        put("2026-12-02-squashed.md", opened)
        commit("squash-merged later")
        git("checkout", "-q", "master")
        git("merge", "-q", "--no-ff", "merged", "-m", "merge")
        put("2026-12-02-squashed.md", opened)                       # the squash: the same bytes, master's own commit
        put("2026-12-01-stale.md", answered)
        put("2026-12-01-reopened.md", answered)
        commit("master answers two asks and squashes a branch")
        git("checkout", "-q", "reopen")
        put("2026-12-01-reopened.md", opened.replace("which?", "which, again?"))
        commit("the branch re-opens it AFTER master answered")
        git("checkout", "-q", "master")
        git("update-ref", "refs/remotes/origin/master", "master")
        git("update-ref", "refs/remotes/origin/only-branch", "only-branch")   # the same commit under a second name
        wt = base / "wt"
        git("worktree", "add", "-q", str(wt), "-b", "wt-branch")
        put("2026-12-02-wt-only.md", opened, cwd=wt)                  # uncommitted, in another worktree
        review = m / ".claude" / "worktrees" / "review-x"
        git("worktree", "add", "-q", "--detach", str(review), "only-branch")
        put("2026-12-02-review-only.md", opened, cwd=review)          # R2-1: a review worktree's file can be unique
        (m / ".claude" / "inflight.jsonl").write_text("")

        def read():
            cos, cwhy = list_checkouts(m, _SS._run)
            items, probs = needs_from_asks(m / ASKS_REL)
            copies, more = ask_copies(m, m, cos, cwhy, _SS._run)
            got = asks_with_copies(items, copies)
            return sorted((it["ref"], it.get("where")) for it in got), list(probs) + more
        shown, problems = read()
        where = dict(shown)
        case("⭐ backlog #862: an ask only on a branch is shown ONCE, marked with its branch — a local head and its "
             "origin/* name at one commit are one ask, named by the local head",
             ([r for r, _ in shown].count("2026-12-02-b-only"), where.get("2026-12-02-b-only")),
             (1, "on branch only-branch"))
        case("⭐ backlog #862: an answer in ANY copy is permanent — answered on master beside a branch's open edit is "
             "answered; open on master and answered on a branch is answered",
             ("2026-12-01-stale" in where, "2026-12-01-answer-on-branch" in where), (False, False))
        case("⭐ backlog #862 R1-CL-2: an open copy on a branch AFTER master answered it is ANSWERED — an ask only grows, "
             "so a later open copy is a stale one, never a re-opening",
             "2026-12-01-reopened" in where, False)
        case("⭐ backlog #862: a merged branch and a squash-merged one are each shown ONCE, on master",
             ([r for r, _ in shown].count("2026-12-02-merged"), where.get("2026-12-02-merged"),
              [r for r, _ in shown].count("2026-12-02-squashed"), where.get("2026-12-02-squashed")),
             (1, "on master", 1, "on master"))
        case("⭐ backlog #862: a worktree's UNCOMMITTED ask is shown, in that worktree — a review worktree's too (R2-1)",
             (where.get("2026-12-02-wt-only"), where.get("2026-12-02-review-only")),
             ("uncommitted, in worktree wt", "uncommitted, in worktree review-x"))
        case("backlog #862: every source read, nothing else shown — and no problem (the control for the NOT READ "
             "cases below)", (len(shown), problems), (5, []))
        calls = []

        def counted(cmd, cwd, data, timeout):
            calls.append(cmd[:2])
            return _git_batch(cmd, cwd, data, timeout)
        w_items, _ = needs_from_asks(wt / ASKS_REL)
        ran = []

        def logged(cmd, cwd, timeout):
            ran.append(cmd[:2])
            return _SS._run(cmd, cwd, timeout)
        w_copies, w_more = ask_copies(wt, wt, None, "no listing", logged, deadline=time.monotonic() + 60,
                                      batch=counted, fetch_why="fixture: offline")
        w_got, w_probs = asks_with_copies(w_items, w_copies), []
        case("backlog #862: read FROM a worktree, its own uncommitted ask is its own read, a branch's copy is read from "
             "git, and with no worktree listing the other worktrees are NOT READ, named",
             (dict((it["ref"], it.get("where")) for it in w_got).get("2026-12-02-wt-only"),
              dict((it["ref"], it.get("where")) for it in w_got).get("2026-12-02-b-only"),
              w_probs + w_more, ["git", "cat-file"] in calls, ["git", "for-each-ref"] in ran),
             ("uncommitted, in this checkout", "on branch only-branch",
              ["the asks on origin's branches NOT READ (origin branches not refreshed: fixture: offline)",
               "the worktrees' asks NOT READ (no listing)"], True, True))

        def run_(cmd, cwd, timeout):                              # real git; no network and no GitHub
            if cmd[:2] == ["git", "fetch"]:
                return 0, ""
            if cmd[:3] == ["gh", "pr", "list"]:
                return 0, "[]"
            if cmd[:2] == ["gh", "repo"]:
                return 0, '{"nameWithOwner": "o/r"}'
            if cmd[:1] == ["gh"]:
                return 1, "unexpected"
            return _SS._run(cmd, cwd, timeout)
        for f in (m / ASKS_REL).iterdir():                       # no open ask in the checkout: only the branches'
            if f.name != ".gitkeep":
                f.unlink()

        def state():
            s = collect(m, run_, read_plans=lambda d: ([], []))
            return needs_state(derive([], dict(s, needs=[]), "t")), s["errors"].get("asks", "")
        control = state()
        (m / ".git" / "refs" / "heads" / "ghost").write_text("1234567890" * 4 + "\n")
        ghost = state()
        (m / ".git" / "refs" / "heads" / "ghost").unlink()
        (m / ".git" / "refs" / "heads" / "garbled").write_text("not a commit id\n")
        garbled = state()
        case("⭐ backlog #862: a ref whose commit is missing is NOT READ, naming it — never 'nothing waits on you' "
             "(control: with every ref readable and no open ask, the section says nothing waits)",
             (control, ghost[0], "refs/heads/ghost NOT READ" in ghost[1]), (("none", ""), "not-read", True))
        case("⭐ backlog #862: a ref git cannot parse is NOT READ, naming it — never 'nothing waits on you'",
             (garbled[0], "NOT READ" in garbled[1], "garbled" in garbled[1]), ("not-read", True, True))
    _c = consolidate([dict(_item("decision", "backlog", "backlog #5", None, "pick", (5, "decision")), row=5),
                      dict(_item("decision", "asks", "2026-12-07-y", None, "decision: backlog #5 pick?", (5, "decision")),
                           where="on branch fix-848")])
    case("backlog #862: an ask merged into another item keeps WHERE it lives on its `also` line",
         (len(_c), "(on branch fix-848)" in "\n".join(_item_line(x) for x in _c)), (1, True))
    _n = dict(_item("decision", "asks", "2026-12-07-x", None, "Q?"), where="on branch fix-848")
    _a = dict(_item("decision", "ledger", "led", None, "Q?"), also=[dict(_n)])
    case("⭐ backlog #862: the text and the page both say WHERE an ask lives — its own line and an `also` line",
         ("[asks] 2026-12-07-x (on branch fix-848) · Q?" in _item_line(_n),
          "(on branch fix-848)" in _item_line(dict(_a, also=[dict(_n, source="asks")])),
          "(docs/asks/, on branch fix-848)" in needs_html({"needs": [_n], "needs_not_read": []})),
         (True, True, True))


def _cases_862_r1(case) -> None:
    """backlog #862 round 1 (the fold): each reviewer's construction, on a REAL git repository (and a bare origin for
    R1-CL-1), driven through `collect` alone — the reader reads each ref's TIP and each worktree's changed files, an
    answer in any copy is permanent, blobs are bytes, and ONE deadline bounds the pass (the pass's own, never the
    page's fetch: Phase 6)."""
    import subprocess as sp
    import tempfile
    opened = "# {q}\n\n**Decide:** which?\n- a [recommended]\n- b\n"
    answered = opened + "\n## Answer\n\na\n"
    clock = iter(range(1_700_000_000, 1_800_000_000, 100))

    def git(*args, cwd, at=None):
        t = next(clock) if at is None else at
        env = dict(os.environ, GIT_COMMITTER_DATE=f"@{t} +0000", GIT_AUTHOR_DATE=f"@{t} +0000")
        p = sp.run(["git", "-c", "user.name=t", "-c", "user.email=t@t", "-c", "commit.gpgsign=false",
                    "-C", str(cwd), *args], capture_output=True, text=True, timeout=60, env=env)
        assert p.returncode == 0, (args, p.stderr)
        return p.stdout.strip()

    def put(cwd, name, text):
        (cwd / ASKS_REL).mkdir(parents=True, exist_ok=True)
        data = text if isinstance(text, bytes) else text.format(q=name).encode("utf-8")
        (cwd / ASKS_REL / name).write_bytes(data)

    def commit(cwd, msg, at=None):
        git("add", "-A", cwd=cwd)
        git("commit", "-q", "-m", msg, cwd=cwd, at=at)

    def fake_net(fetch=(0, "")):
        def run_(cmd, cwd, timeout):                   # real git; the network and GitHub are faked
            if cmd[:2] == ["git", "fetch"]:
                return fetch(cmd, cwd, timeout) if callable(fetch) else fetch
            if cmd[:3] == ["gh", "pr", "list"]:
                return 0, "[]"
            if cmd[:2] == ["gh", "repo"]:
                return 0, '{"nameWithOwner": "o/r"}'
            if cmd[:1] == ["gh"]:
                return 1, "unexpected"
            return _SS._run(cmd, cwd, timeout)
        return run_

    def read(m, run_):
        s = collect(m, run_, read_plans=lambda d: ([], []))
        shown = {}
        for it in s["needs"]:
            for x in [it] + list(it.get("also") or []):
                if x.get("source") == "asks":
                    shown[x["ref"]] = x.get("where")
        return shown, s["errors"].get("asks", "")

    def world(base, name="main"):
        m = base / name
        m.mkdir()
        git("init", "-q", "-b", "master", cwd=m)
        put(m, ".gitkeep", "")
        (m / BACKLOG_REL).write_text(BACKLOG_FIXTURE)
        (m / ".claude").mkdir()
        (m / ".claude" / "inflight.jsonl").write_text("")
        (m / ".gitignore").write_text(".claude/\n")
        return m

    with tempfile.TemporaryDirectory() as dx:
        base = pathlib.Path(dx).resolve()
        m = world(base)
        for n in ("2026-12-03-skew", "2026-12-03-rebased", "2026-12-03-flip"):
            put(m, n + ".md", opened)
        commit(m, "base")
        for b in ("rebased", "feature", "bad-utf8", "flip"):
            git("branch", b, cwd=m)
        # R1-CL-2: the branch edits its copy (still open) BEFORE master answers; then it is rebased, so its commit is
        # newer than the answer — a stale copy, never a re-opening
        git("checkout", "-q", "rebased", cwd=m)
        put(m, "2026-12-03-rebased.md", opened.replace("which?", "which, still?"))
        commit(m, "the branch edits its copy")
        # R1-CX-6: an ask added on a branch, then deleted there — on no ref's tip
        git("checkout", "-q", "feature", cwd=m)
        put(m, "2026-12-03-deleted.md", opened)
        commit(m, "add")
        git("rm", "-q", f"{ASKS_REL}/2026-12-03-deleted.md", cwd=m)
        commit(m, "delete")
        # R1-CX-4: invalid UTF-8 beside an `## Answer` line
        git("checkout", "-q", "bad-utf8", cwd=m)
        put(m, "2026-12-03-badutf.md", opened.format(q="x").encode() + b"\xff\xfe\n\n## Answer\n\na\n")
        commit(m, "not UTF-8")
        # R1-CX-2 (the root cause: a worktree file that DIFFERS from its HEAD was skipped because its bytes match an
        # old blob): branch `flip` answers, then reverts to open; its worktree holds the answer again, uncommitted
        git("checkout", "-q", "flip", cwd=m)
        put(m, "2026-12-03-flip.md", answered)
        commit(m, "answer")
        put(m, "2026-12-03-flip.md", opened)
        commit(m, "revert to open")
        git("checkout", "-q", "master", cwd=m)
        # R1-CX-3: master answers with a committer time EARLIER than its open commit (clock skew)
        put(m, "2026-12-03-skew.md", answered)
        commit(m, "answer, on a skewed clock", at=1_600_000_000)
        put(m, "2026-12-03-rebased.md", answered)
        commit(m, "master answers")
        git("checkout", "-q", "rebased", cwd=m)
        git("rebase", "-q", "--force-rebase", "HEAD~1", cwd=m)
        git("checkout", "-q", "master", cwd=m)
        # R1-CL-4: an ask added on master, then deleted there (after every branch forked)
        put(m, "2026-12-03-gone.md", opened)
        commit(m, "add on master")
        git("rm", "-q", f"{ASKS_REL}/2026-12-03-gone.md", cwd=m)
        commit(m, "delete on master")
        # R1-CL-4, a merged branch: its ask merged into master, then deleted there — the branch's old tip still holds it
        git("checkout", "-q", "-b", "landed", cwd=m)
        put(m, "2026-12-03-landed.md", opened)
        commit(m, "add on a branch")
        git("checkout", "-q", "master", cwd=m)
        git("merge", "-q", "--ff-only", "landed", cwd=m)
        git("rm", "-q", f"{ASKS_REL}/2026-12-03-landed.md", cwd=m)
        commit(m, "delete on master after the merge")
        git("update-ref", "refs/remotes/origin/master", "master", cwd=m)
        wt = base / "wt"
        git("worktree", "add", "-q", str(wt), "flip", cwd=m)
        put(wt, "2026-12-03-flip.md", answered)
        # R1-CL-5: Finder metadata and a stray note in another worktree's store
        wt3 = base / "wt3"
        git("worktree", "add", "-q", str(wt3), "-b", "wt3", cwd=m)
        put(wt3, ".DS_Store", b"\x00\x01Bud1")
        put(wt3, "notes.txt", "scratch")
        shown, err = read(m, fake_net())
        case("⭐ backlog #862 R1-CX-3: an ask answered on master is ANSWERED although its answer's committer time is "
             "OLDER than its open commit — the tip is read, never a clock",
             "2026-12-03-skew" in shown, False)
        case("⭐ backlog #862 R1-CL-2: a branch rebased AFTER master answered (its open copy now the newer commit) is "
             "ANSWERED — an answer in any copy is permanent",
             "2026-12-03-rebased" in shown, False)
        case("⭐ backlog #862 R1-CX-6: an ask added on a branch and deleted there is on no ref's tip — not shown",
             "2026-12-03-deleted" in shown, False)
        case("⭐ backlog #862 R1-CL-4: an ask deleted on master is not a problem — it is simply not on master",
             ("2026-12-03-gone" in shown, "2026-12-03-gone" in err), (False, False))
        case("⭐ backlog #862 R1-CL-4: an ask deleted on master after its branch MERGED is not shown — a merged branch's "
             "tip is an ancestor of master's, never a source",
             "2026-12-03-landed" in shown, False)
        case("⭐ backlog #862 R1-CX-4: a branch's ask that is not UTF-8 is NOT READ, named with its branch — never "
             "read as answered through a lossy decode",
             (f"{ASKS_REL}/2026-12-03-badutf.md: not UTF-8 text (on branch bad-utf8)" in err,
              "2026-12-03-badutf" in shown), (True, False))
        case("⭐ backlog #862 R1-CX-2: a worktree's UNCOMMITTED copy is read although its bytes match an old blob — here "
             "its answer answers the ask its branch's tip still holds open",
             "2026-12-03-flip" in shown, False)
        case("⭐ backlog #862 R1-CL-5: a dotfile in another worktree's store is ignored; any other stray name there is "
             "still NOT READ, named",
             (".DS_Store" in err, f"{ASKS_REL}/notes.txt: the name is not" in err and "in worktree wt3" in err),
             (False, True))
        # needs-lows r3 CL3-M1: `git status` exits 0 over a directory it may not list, so an untracked ask there was lost
        _wa, _wl = wt3 / ASKS_REL, []
        _wa.chmod(0o100)
        try:
            os.listdir(_wa)
            _wl.append("CANNOT RUN: chmod 100 refused this user nothing (root?)")
        except PermissionError:
            _wl.append(f"in worktree wt3: {ASKS_REL}/ NOT READ (could not be listed" in read(m, fake_net())[1])
        finally:
            _wa.chmod(0o755)
        _wa.rename(wt3 / "away")
        for _link in (True, False):
            if _link:
                _wa.symlink_to("nowhere")
            _wl.append(f"in worktree wt3: {ASKS_REL}/ NOT READ" in read(m, fake_net())[1])
            _wa.unlink(missing_ok=True)
        case("⛔ needs-lows CL3-M1: another worktree's docs/asks that cannot be listed, or is a dangling link, is NOT READ, "
             "named; one that is truly missing (a branch from before the store) is no problem", _wl, [True, True, False])
        git("update-ref", "-d", "refs/remotes/origin/master", cwd=m)
        _shown, err = read(m, fake_net())
        case("backlog #862: with no origin/master to read, its asks are NOT READ, named — never 'nothing waits on you'",
             "origin/master's asks NOT READ" in err, True)

    # R1-CL-1: a branch pushed to origin from ANOTHER clone is read once the page's ONE fetch brings origin's heads;
    # a failed fetch is NOT READ, never the stale refs read as current
    with tempfile.TemporaryDirectory() as dx:
        base = pathlib.Path(dx).resolve()
        origin = base / "origin.git"
        git("init", "-q", "--bare", "-b", "master", str(origin), cwd=base)
        a = world(base, "a")
        commit(a, "base")
        git("remote", "add", "origin", str(origin), cwd=a)
        git("push", "-q", "origin", "master", cwd=a)
        git("fetch", "-q", "origin", "master", cwd=a)
        b = base / "b"
        git("clone", "-q", str(origin), str(b), cwd=base)
        git("checkout", "-q", "-b", "fix-remote", cwd=b)
        put(b, "2026-12-07-remote.md", opened)
        commit(b, "an ask only on origin")
        git("push", "-q", "origin", "fix-remote", cwd=b)
        shown, err = read(a, fake_net(fetch=lambda cmd, cwd, t: _SS._run(cmd, cwd, t)))
        case("⭐ backlog #862 R1-CL-1: an ask on a branch pushed to origin from another clone is shown, on that branch — "
             "the page's fetch brings origin's branch heads",
             (shown.get("2026-12-07-remote"), err), ("on branch origin/fix-remote", ""))
        git("push", "-q", "origin", "--delete", "fix-remote", cwd=b)
        shown, err = read(a, fake_net(fetch=(1, "fatal: unable to access origin")))
        case("⭐ backlog #862 R1-CL-1: a FAILED fetch is NOT READ 'origin branches not refreshed' — never the refs this "
             "clone holds read as current",
             "origin branches not refreshed" in err, True)

    # R1-CX-5: every blob in ONE `git cat-file --batch` — 20 branches with distinct asks are not 20 processes
    with tempfile.TemporaryDirectory() as dx:
        base = pathlib.Path(dx).resolve()
        m = world(base)
        commit(m, "base")
        # the 20 branches (each master + one ask) in ONE `git fast-import` — 60 git processes cost ~2.5 s of a mutant
        stream, tip = [], git("rev-parse", "master", cwd=m)
        for i in range(20):
            msg, body = f"ask {i}".encode(), opened.format(q=f"2026-12-03-many-{i}.md").encode("utf-8")
            stream += [f"commit refs/heads/b{i}\ncommitter t <t@t> {next(clock)} +0000\n".encode(),
                       b"data %d\n%s\n" % (len(msg), msg), f"from {tip}\n".encode(),
                       f"M 100644 inline {ASKS_REL}/2026-12-03-many-{i}.md\n".encode(),
                       b"data %d\n%s\n" % (len(body), body)]
        p = sp.run(["git", "-C", str(m), "fast-import", "--quiet"], input=b"".join(stream), capture_output=True,
                   timeout=60)
        assert p.returncode == 0, p.stderr
        assert [git("rev-parse", f"b{i}^", cwd=m) for i in (0, 19)] == [tip] * 2, "every branch is master + one ask"
        git("update-ref", "refs/remotes/origin/master", "master", cwd=m)
        spawned = []
        real_batch = globals().get("_git_batch")
        inner = fake_net()

        def counting(cmd, cwd, timeout):
            if "cat-file" in cmd:
                spawned.append(cmd)
            return inner(cmd, cwd, timeout)
        try:
            if real_batch is not None:
                globals()["_git_batch"] = lambda cmd, cwd, data, timeout: (spawned.append(cmd),
                                                                           real_batch(cmd, cwd, data, timeout))[1]
            shown, err = read(m, counting)
        finally:
            if real_batch is not None:
                globals()["_git_batch"] = real_batch
        case("⭐ backlog #862 R1-CX-5: 20 branches' asks are read in at most TWO `git cat-file` processes (the trees, "
             "then every blob), all 20 shown",
             (len(spawned) <= 2, sum(1 for k in shown if k.startswith("2026-12-03-many-")), err), (True, 20, ""))

        # R1-CX-5, R1-CL-3: ONE deadline over the whole pass — every git call and every worktree's filesystem read hangs
        # past it; the page is still built on time, and what was not read is NOT READ, named
        hang = base / "hangwt"
        git("worktree", "add", "-q", str(hang), "-b", "hang", cwd=m)
        put(hang, "2026-12-03-hang.md", opened)            # its read is the filesystem call that hangs
        gate = _sibling("check-ask-store")
        real_read = gate._read_ask_bytes

        def slow(cmd, cwd, timeout):
            if cmd[:2] in (["git", "refs"], ["git", "for-each-ref"], ["git", "rev-list"], ["git", "cat-file"]) or \
                    cmd[:3] == ["git", "rev-parse", "--verify"] or cmd[:3] == ["git", "log", "--no-abbrev"]:
                time.sleep(min(timeout, 3))
                return (124, "timed out") if timeout < 3 else inner(cmd, cwd, timeout)
            return inner(cmd, cwd, timeout)

        def stuck_read(p, *a, **k):
            if "hangwt" in str(p):
                time.sleep(3)
            return real_read(p, *a, **k)
        saved = {k: globals().get(k) for k in ("ASKS_BUDGET_S", "MEASURE_BUDGET_S", "_git_batch")}
        try:
            # budget 0.5 s (was 1.0): every hang is 3 s, so a pass that waited on any one would take >= 3 s — 1.0 s
            # past the case's bound of 0.5 + 1.5 s
            globals()["ASKS_BUDGET_S"], globals()["MEASURE_BUDGET_S"] = 0.5, 0.25
            if real_batch is not None:
                globals()["_git_batch"] = lambda cmd, cwd, data, timeout: (
                    time.sleep(min(timeout, 3)), (124, b"timed out"))[1]
            gate._read_ask_bytes = stuck_read
            t0 = time.monotonic()
            _shown, err = read(m, slow)
            took = time.monotonic() - t0
        finally:
            gate._read_ask_bytes = real_read
            for k, v in saved.items():
                if v is None:
                    globals().pop(k, None)
                else:
                    globals()[k] = v
        case("⭐ backlog #862 R1-CX-5/R1-CL-3: with every git call and a worktree's filesystem hanging, the page is built "
             "within the pass's ONE deadline (+1.5 s) and the unread sources are NOT READ, named",
             (took < 0.5 + 1.5, "the branches' asks NOT READ (not read within 0.5 s" in err,
              f"the asks in {hang} NOT READ (not read within 0.5 s" in err), (True, True, True))

        # R1-CX-5: the deadline passes while the refs are listed — the blobs are then NOT read at all (no `git cat-file`
        # started past the deadline), and the branches' asks are NOT READ, named
        spawned.clear()
        listed: list = []                               # the delayed listing was REACHED (fix-862-speed r1 MEDIUM)

        def late_listing(cmd, cwd, timeout):
            if cmd[:2] == ["git", "for-each-ref"] and "--no-merged=origin/master" in cmd:
                listed.append(cmd)
                time.sleep(0.6)                         # 0.2 s past the 0.4 s deadline (was 1.2 on 1.0)
            return inner(cmd, cwd, timeout)
        saved = {k: globals().get(k) for k in ("ASKS_BUDGET_S", "_git_batch")}
        try:
            globals()["ASKS_BUDGET_S"] = 0.4
            if real_batch is not None:
                globals()["_git_batch"] = lambda cmd, cwd, data, timeout: (spawned.append(cmd),
                                                                           real_batch(cmd, cwd, data, 30))[1]
            _shown, err = read(m, late_listing)
        finally:
            for k, v in saved.items():
                if v is None:
                    globals().pop(k, None)
                else:
                    globals()[k] = v
        case("⭐ backlog #862 R1-CX-5: a pass past its deadline once the refs are listed starts no `git cat-file` — the "
             "branches' asks are NOT READ, named",
             (len(listed), len(spawned), "the branches' asks NOT READ (not read within 0.4 s" in err), (1, 0, True))

        # Phase 6 (architecture-review-2026-12-07-asks-reader) REVERSES R1-CX-5's "the ONE deadline covers the fetch
        # too": the fetch is the merged section's call as well, so it keeps its own 60 s, and the ask pass's clock starts
        # when the pass does. A fetch slower than the whole ask budget succeeds, and the asks are still read.
        given: list = []

        def slow_fetch(cmd, cwd, timeout):
            given.append(timeout)
            time.sleep(min(timeout, 1.2))
            return (124, "timed out") if timeout < 1.2 else (0, "")
        saved = globals().get("ASKS_BUDGET_S")
        try:
            globals()["ASKS_BUDGET_S"] = 1.0
            s = collect(m, fake_net(fetch=slow_fetch), read_plans=lambda d: ([], []))
        finally:
            globals()["ASKS_BUDGET_S"] = saved
        err = s["errors"].get("asks", "")
        many = sum(1 for it in s["needs"] for x in [it] + list(it.get("also") or [])
                   if x.get("source") == "asks" and x["ref"].startswith("2026-12-03-many-"))
        case("⭐ backlog #862 Phase 6: a fetch slower than the whole ask budget is given its own 60 s and succeeds — the "
             "merged section is not failed and the branches' asks are read (R1-CX-5's 'one deadline over the fetch' "
             "reversed by architecture-review-2026-12-07-asks-reader)",
             (given, s["errors"].get("merged"), "NOT READ (not read within" in err, many), ([60], None, False, 20))


def _cases_862_r2(case) -> None:
    """backlog #862 round 2 (the fold): Codex's three constructions, each on a REAL git repository — a review
    worktree's uncommitted ask (R2-1), a detached worktree's committed ask whose branch is deleted (R2-2), and the
    bound of the ask pass over a slow fetch and a slow read of this checkout (R2-3, as Phase 6 restates it: the pass
    adds at most its budget after the fetch)."""
    import subprocess as sp
    import tempfile
    opened = "# {q}\n\n**Decide:** which?\n- a [recommended]\n- b\n"

    def git(*args, cwd):
        p = sp.run(["git", "-c", "user.name=t", "-c", "user.email=t@t", "-c", "commit.gpgsign=false",
                    "-C", str(cwd), *args], capture_output=True, text=True, timeout=60)
        assert p.returncode == 0, (args, p.stderr)
        return p.stdout.strip()

    def put(cwd, name, text=opened):
        (cwd / ASKS_REL).mkdir(parents=True, exist_ok=True)
        (cwd / ASKS_REL / name).write_text(text.format(q=name), encoding="utf-8")

    def commit(cwd, msg):
        git("add", "-A", cwd=cwd)
        git("commit", "-q", "-m", msg, cwd=cwd)

    def run_(cmd, cwd, timeout):                       # real git; the network and GitHub are faked
        if cmd[:2] == ["git", "fetch"]:
            return 0, ""
        if cmd[:3] == ["gh", "pr", "list"]:
            return 0, "[]"
        if cmd[:2] == ["gh", "repo"]:
            return 0, '{"nameWithOwner": "o/r"}'
        if cmd[:1] == ["gh"]:
            return 1, "unexpected"
        return _SS._run(cmd, cwd, timeout)

    def read(m, run=run_):
        s = collect(m, run, read_plans=lambda d: ([], []))
        shown = {}
        for it in s["needs"]:
            for x in [it] + list(it.get("also") or []):
                if x.get("source") == "asks":
                    shown[x["ref"]] = x.get("where")
        return shown, s["errors"].get("asks", "")

    def direct(m, run=_SS._run):
        cos, cwhy = list_checkouts(m, _SS._run)
        return ask_copies(m, m, cos, cwhy, run)

    with tempfile.TemporaryDirectory() as dx:
        base = pathlib.Path(dx).resolve()
        m = base / "main"
        m.mkdir()
        git("init", "-q", "-b", "master", cwd=m)
        put(m, ".gitkeep", "")
        (m / BACKLOG_REL).write_text(BACKLOG_FIXTURE)
        (m / ".claude").mkdir()
        (m / ".claude" / "inflight.jsonl").write_text("")
        (m / ".gitignore").write_text(".claude/\n")
        commit(m, "base")
        # R2-2 (merged): a detached worktree at a master commit holding an ask that master later deleted
        put(m, "2026-12-08-gone.md")
        commit(m, "an ask master later deletes")
        git("worktree", "add", "-q", "--detach", str(base / "old"), "master", cwd=m)
        git("rm", "-q", f"{ASKS_REL}/2026-12-08-gone.md", cwd=m)
        commit(m, "master deletes it")
        git("update-ref", "refs/remotes/origin/master", "master", cwd=m)
        # R2-1: a review worktree (detached at master) with an UNTRACKED open ask
        review = m / ".claude" / "worktrees" / "review-r2"
        git("worktree", "add", "-q", "--detach", str(review), "master", cwd=m)
        put(review, "2026-12-08-review-new.md")
        # R2-2: an ask committed on a branch, a detached worktree at that commit, then the branch deleted
        git("branch", "tmp", cwd=m)
        git("worktree", "add", "-q", str(base / "tmpwt"), "tmp", cwd=m)
        put(base / "tmpwt", "2026-12-08-detached.md")
        commit(base / "tmpwt", "an ask only this branch has")
        git("worktree", "add", "-q", "--detach", str(base / "det"), "tmp", cwd=m)
        git("worktree", "remove", str(base / "tmpwt"), cwd=m)
        git("branch", "-D", "-q", "tmp", cwd=m)
        # R2-2 (dedup): a worktree ON a branch with a committed ask — its HEAD is that branch's tip, read once
        git("worktree", "add", "-q", str(base / "wtb"), "-b", "wtb", "master", cwd=m)
        put(base / "wtb", "2026-12-08-on-wtb.md")
        commit(base / "wtb", "an ask on a worktree's branch")

        shown, err = read(m)
        case("⭐ backlog #862 R2-1: a REVIEW worktree's uncommitted ask is shown, in that worktree — never skipped as a "
             "copy (Codex: a detached `.claude/worktrees/review-*` with an untracked open ask was neither shown nor "
             "NOT READ)",
             (shown.get("2026-12-08-review-new"), err), ("uncommitted, in worktree review-r2", ""))
        case("⭐ backlog #862 R2-2: a DETACHED worktree's committed ask is shown after its branch is deleted — the "
             "worktree's HEAD commit is a tree source (Codex: the reader returned ([], []))",
             (shown.get("2026-12-08-detached"), err), ("in worktree det", ""))
        case("⭐ backlog #862 R2-2: a worktree HEAD merged into origin/master is not a source — an ask master deleted "
             "after that commit stays absent, as a merged branch's does (the stated bound)",
             ("2026-12-08-gone" in shown, err), (False, ""))
        copies, probs = direct(m)
        case("⭐ backlog #862 R2-2: a worktree HEAD at a listed branch tip is read ONCE — deduplicated by commit id "
             "against the refs, so the copy is the branch's",
             ([c["where"] for c in copies.get("2026-12-08-on-wtb.md", [])], probs), (["on branch wtb"], []))

        def failing(what):
            def run(cmd, cwd, timeout):
                if cmd[:len(what) - 1] == what[:-1] and what[-1] in cmd:
                    return 1, "fatal: fixture"
                return _SS._run(cmd, cwd, timeout)
            return run
        copies, probs = direct(m, failing(["git", "worktree", "list", "--porcelain"]))
        case("⭐ backlog #862 R2-2: a worktree listing that fails leaves the HEAD commits NOT READ, named — and the "
             "detached worktree's ask is not shown",
             (any(p.startswith("the worktrees' HEAD commits NOT READ (git worktree list exited 1") for p in probs),
              "2026-12-08-detached.md" in copies), (True, False))
        copies, probs = direct(m, failing(["git", "rev-list", "--not"]))
        case("⭐ backlog #862 R2-2: a merged-test of the HEAD commits that fails leaves them NOT READ, named — never "
             "read unfiltered",
             (any(p.startswith("the worktrees' HEAD commits NOT READ (git rev-list exited 1") for p in probs),
              "2026-12-08-detached.md" in copies, "2026-12-08-gone.md" in copies), (True, False, False))

        # R2-3, as Phase 6 restates it (architecture-review-2026-12-07-asks-reader): the ask pass adds at most its
        # budget to a run. A fetch slower than that budget and a read of this checkout's asks that takes 2 s, on a 0.3 s
        # budget: the fetch is not cut, the time `collect` spends AFTER the fetch returns is within the budget plus a
        # margin (the measuring pass, 0.3 s here, included), and NEEDS YOU names what was not read
        put(m, "2026-12-08-here.md")
        gate = _sibling("check-ask-store")
        real_read = gate._read_ask_bytes
        here = str(m / ASKS_REL)
        given, fetched = [], []

        def slow_fetch(cmd, cwd, timeout):
            if cmd[:2] == ["git", "fetch"]:
                given.append(timeout)
                time.sleep(min(timeout, 0.5))
                fetched.append(time.monotonic())
                return (124, "timed out") if timeout < 0.5 else (0, "")
            return run_(cmd, cwd, timeout)

        def stuck_read(p, *a, **k):
            if str(p).startswith(here):
                time.sleep(2)
            return real_read(p, *a, **k)
        saved = {k: globals().get(k) for k in ("ASKS_BUDGET_S", "MEASURE_BUDGET_S")}
        try:
            globals()["ASKS_BUDGET_S"], globals()["MEASURE_BUDGET_S"] = 0.3, 0.3
            gate._read_ask_bytes = stuck_read
            _shown, err = read(m, slow_fetch)
            after = time.monotonic() - fetched[0]
        finally:
            gate._read_ask_bytes = real_read
            for k, v in saved.items():
                globals()[k] = v
        case("⭐ backlog #862 Phase 6: with a 0.3 s ask budget, a 0.5 s fetch and a 2 s read of this checkout, the fetch "
             "is not cut, `collect` spends at most the budget (+0.9 s) after the fetch returns, and this checkout's asks "
             "are NOT READ, named",
             (given, after < 0.3 + 0.9, f"{ASKS_REL}/ in this checkout NOT READ (not read within 0.3 s" in err),
             ([60], True, True))


def _cases_392(case) -> None:
    """backlog #392: "changed since T". Its FAILS IF line, one case per clause: a T read as a time other than the one
    it names; an unreadable T accepted; a change between T and now missing from the answer; "nothing changed" said
    when the log could not be read. Every value is computed through `_try`, so a case that RAISES is a red case,
    never a crashed suite. The clock is fixed: Sunday 2026-12-13 15:30."""
    import subprocess as sp
    import tempfile

    def _try(fn):
        try:
            return fn()
        except Exception as exc:                  # noqa: BLE001 - reported as the case's value
            return f"RAISED {type(exc).__name__}: {exc}"
    now = _dt.datetime(2026, 12, 13, 15, 30)

    def at(text, **kw):
        p = parse_since(text, now, **kw)
        return _since_stamp(p["at"]) if "at" in p else "REFUSED"

    def thread(key, state, detail):
        return {"key": f"g · {key}", "relation": "fix", "state": state, "detail": detail, "what": detail,
                "refs": [["PR", int(key.split("#")[1])]]}

    def snap(stamp, head, *threads):   # the shape the page renders too (requests, cannot, repo)
        return {"at": stamp, "head": head, "goals": [{"slug": "g", "requests": [], "threads": list(threads)}],
                "undeclared": [], "inflight_loose": [], "needs": [], "cannot": [], "repo": "o/r"}
    one = thread("PR #1", "open", "first fix")
    one_merged = thread("PR #1", "merged", "first fix")
    two = thread("PR #2", "open", "second fix")
    log = [snap("2026-12-12 10:00", "aaa1", one),
           snap("2026-12-12 20:00", "aaa1", one_merged),
           snap("2026-12-13 09:00", "bbb2", one_merged, two)]

    # ── clause 1: a T is read as the time it names — two distinct inputs in ONE case, then every form ─────────────
    case("392 two typed T read as two distinct instants",
         _try(lambda: (at("yesterday"), at("12-12 14:30"))), ("2026-12-12 00:00", "2026-12-12 14:30"))
    case("392 one T read at two nows is two instants, each against its own now",
         _try(lambda: [_since_stamp(parse_since("yesterday", d)["at"])
                       for d in (now, _dt.datetime(2027, 1, 1, 0, 30))]), ["2026-12-12 00:00", "2026-12-31 00:00"])
    forms = {
        "yesterday": "2026-12-12 00:00", "Since yesterday?": "2026-12-12 00:00", "this morning": "2026-12-13 00:00",
        "this afternoon": "2026-12-13 12:00", "last night": "2026-12-12 18:00",
        "yesterday afternoon": "2026-12-12 12:00", "today": "2026-12-13 00:00",
        "1 hour ago": "2026-12-13 14:30", "3 days ago": "2026-12-10 15:30", "two hours ago": "2026-12-13 13:30",
        "45 min ago": "2026-12-13 14:45", "the last 24 hours": "2026-12-12 15:30", "the past week": "2026-12-06 15:30",
        "last monday": "2026-12-07 00:00", "friday": "2026-12-11 00:00", "sunday": "2026-12-13 00:00",
        "last sunday": "2026-12-06 00:00", "friday 3pm": "2026-12-11 15:00", "yesterday at 14:05": "2026-12-12 14:05",
        "14:30": "2026-12-13 14:30", "9am": "2026-12-13 09:00", "noon": "2026-12-13 12:00",
        "2026-12-12 14:30": "2026-12-12 14:30", "2026-12-12T14:30:05": "2026-12-12 14:30:05",
        "12-12 14:30": "2026-12-12 14:30", "dec 12 3pm": "2026-12-12 15:00", "12 december": "2026-12-12 00:00",
        "december 1st, 2026": "2026-12-01 00:00",
    }
    case("392 every example and form reads its exact instant",
         {k: _try(lambda k=k: at(k)) for k in forms}, forms)

    # ── clause 2: an unreadable T is refused, saying what was understood ──────────────────────────────────────────
    junk = ("whenever", "yesterday-ish", "last week", "25:00", "2026-02-30", "the dawn of time", "", "  ",
            "yesterday at teatime", "3 fortnights ago", "since since", "12-12 99:99", "monday next")
    case("392 an unreadable T is refused, never read as some time",
         {j: _try(lambda j=j: sorted(parse_since(j, now))) for j in junk}, {j: ["refused"] for j in junk})
    case("392 a refusal says what was understood",
         _try(lambda: ["last monday" in parse_since("last monday at teatime", now)["refused"],
                       "teatime" in parse_since("last monday at teatime", now)["refused"],
                       "the last merge" in parse_since("whenever", now)["refused"],
                       "the past week" in parse_since("last week", now)["refused"]]), [True] * 4)
    case("392 a T after now is refused, not answered",
         _try(lambda: [sorted(parse_since(t, now)) for t in ("16:00", "today at 23:00", "2027-01-01")]),
         [["refused"]] * 3)

    # ── clause 3: a change between T and now is in the answer ────────────────────────────────────────────────────
    def ans(text, lg=log, **kw):
        return since_answer(lg, text, now, **kw)
    # the SAME word read at two nows, over two logs (and a remembered query beside them): "yesterday" at 12-13 15:30 is before the log begins, so the base
    # is its first snapshot; at 12-14 08:00, over the log from 12-12 20:00, it is 12-13 00:00 — the 20:00 snapshot
    case("392 one T asked at two nows is read against each now, over each log",
         _try(lambda: [(a["kind"], a.get("base")) for a in (
             since_answer(log, "yesterday", now),
             since_answer(log[1:], "Yesterday", _dt.datetime(2026, 12, 14, 8, 0)),
             since_answer(log, "my last query", now, last_query="2026-12-12 21:00:00"))]),
         [("answer", "2026-12-12 10:00"), ("answer", "2026-12-12 20:00"), ("answer", "2026-12-12 20:00")])
    case("392 a change between T and now is in the answer, and none before it",
         _try(lambda: [(a["ok"], a["base"], [ln for ln in a["lines"] if "PR #" in ln])
                       for a in (ans("12-12 12:00"), ans("this morning"))]),
         [(True, "2026-12-12 10:00", ["[fix] PR #1: open → ✅ merged — first fix", "added [fix] PR #2: ⏳ second fix"]),
          (True, "2026-12-12 20:00", ["added [fix] PR #2: ⏳ second fix"])])
    # ⟳ r1 CL-H1: a minute stamp ENDS with its minute, so the snapshot stamped 20:00 is at or before T from 20:01 on —
    # the boundary is now the end of its stamp, at or before (not before)
    case("392 the snapshot logged AT T is the base (at or before, not before)",
         _try(lambda: [ans("12-12 20:01")["base"], ans("12-12 20:00")["base"],
                       pick_base(log, _dt.datetime(2026, 12, 12, 19, 59)),
                       pick_base(log[1:], _dt.datetime(2026, 12, 12, 20, 0)),
                       pick_base(log[1:], _dt.datetime(2026, 12, 12, 20, 1))]),
         ["2026-12-12 20:00", "2026-12-12 10:00", 0, None, 0])
    flicker = [snap("2026-12-12 10:00", "aaa1", one), snap("2026-12-12 20:00", "aaa1", one_merged),
               snap("2026-12-13 09:00", "aaa1", one)]
    case("392 a change undone before now still shows in the steps between",
         _try(lambda: [len(ans("12-12 12:00", flicker)["between"]),
                       "Landed PR #1" in ans("12-12 12:00", flicker)["between"][0]["story"],
                       ans("12-12 12:00", flicker)["say"].startswith("Changed since 2026-12-12 12:00, then changed back")]),
         [2, True, True])
    case("392 a T before the log begins says what the log cannot show",
         _try(lambda: [ans("3 days ago")["base"], "NOT in the log" in ans("3 days ago")["note"],
                       ans("12-12 12:00")["note"]]), ["2026-12-12 10:00", True, ""])
    case("392 nothing changed only when no snapshot was logged after the base",
         _try(lambda: [(a["ok"], a["lines"], a["say"].startswith("Nothing changed since 2026-12-13 15:00"))
                       for a in (ans("15:00"),)] + [ans("12-12 12:00")["say"].startswith("Changed since")]),
         [(True, [], True), True])

    # "the last merge": read from the recorded master head, walked back over unread heads
    heads = [snap("2026-12-12 10:00", "aaa1", one), snap("2026-12-12 20:00", "aaa1", one_merged),
             snap("2026-12-13 09:00", None, one_merged), snap("2026-12-13 10:00", "bbb2", one_merged, two),
             snap("2026-12-13 11:00", "bbb2", one_merged, two, thread("PR #3", "open", "third"))]
    case("392 the last merge is the snapshot before master's head moved",
         _try(lambda: [(p.get("index"), _since_stamp(p["at"]))
                       for p in (parse_since("the last merge", now, heads), parse_since("last merge", now, log))]),
         [(1, "2026-12-12 20:00"), (1, "2026-12-12 20:00")])
    case("392 the last merge answer compares from that snapshot",
         _try(lambda: (lambda a: (a["base"], len(a["between"]), any("PR #2" in ln for ln in a["lines"])))(
             ans("the last merge", heads))), ("2026-12-12 20:00", 3, True))
    case("392 the last merge is refused when the log cannot show it",
         _try(lambda: [sorted(parse_since("the last merge", now, lg))
                       for lg in ([snap("2026-12-13 09:00", None, one)], log[:2], [])]), [["refused"]] * 3)

    # "my last query": the browser's remembered time, and a forgotten one says so
    case("392 my last query reads the remembered time, and a forgotten one says so",
         _try(lambda: [at("my last query", last_query="2026-12-13 08:00:05"),
                       parse_since("my last query", now, last_query=None)["refused"],
                       ans("my last query")["kind"], SINCE_FORGOTTEN in ans("my last query")["say"],
                       sorted(parse_since("my last query", now, last_query="garbage"))]),
         ["2026-12-13 08:00:05", SINCE_FORGOTTEN, "refused", True, ["refused"]])
    case("392 an answer carries the time it was asked, for the browser to remember",
         _try(lambda: [ans("yesterday")["asked_at"], ans("whenever")["asked_at"]]),
         ["2026-12-13 15:30:00", "2026-12-13 15:30:00"])

    # ── clause 4: an unread log never says "nothing changed" ──────────────────────────────────────────────────────
    def unread_ok(a):
        return (a["ok"], a["kind"], "Nothing changed" in a["say"], NOT_NOTHING in a["say"])
    bad_at = [dict(log[0], at="not a time"), log[2]]
    case("392 an unread log never says nothing changed",
         _try(lambda: [unread_ok(ans("yesterday", [])), unread_ok(ans("12-12 12:00", bad_at))]),
         [(False, "unread", False, True)] * 2)

    def request(world, body, cli=False):
        with tempfile.TemporaryDirectory() as dx:
            r = pathlib.Path(dx).resolve()
            (r / "docs").mkdir()
            (r / ".git").mkdir()     # main_checkout refuses a common dir that does not exist
            (r / FEATURES_REL).write_text("# Feature map\n## PRODUCT\n### g\nfor: g.\n", encoding="utf-8")
            (r / LOG_REL).parent.mkdir(parents=True, exist_ok=True)
            if world is not None:
                (r / LOG_REL).write_text(world, encoding="utf-8")

            def run(cmd, cwd, timeout=None):
                return (0, str(r / ".git") + "\n") if cmd[:2] == ["git", "rev-parse"] else (1, "")
            if cli:   # the CALL SITE: `--since-query` reads stdin and prints the answer (unit coverage does not compose)
                buf, saved = io.StringIO(), sys.stdin
                sys.stdin = io.StringIO(body)
                try:
                    with contextlib.redirect_stdout(buf):
                        rc = main(["--since-query"], root=r, run=run, clock=lambda: now)
                finally:
                    sys.stdin = saved
                a = json.loads(buf.getvalue())
            else:
                rc, a = since_request(body, r, run=run, clock=lambda: now)
            return rc, a["ok"], a["kind"], "Nothing changed" in a["say"]
    good = "".join(json.dumps(s) + "\n" for s in log)
    q = json.dumps({"t": "this morning", "last": None})
    case("392 --since-query answers on stdout, and exits 2 with NOT read when the log is missing",
         _try(lambda: [request(good, q, cli=True), request(None, q, cli=True)]),
         [(0, True, "answer", False), (2, False, "unread", False)])
    case("392 the request reads the main checkout's log; a missing or malformed one is NOT read",
         _try(lambda: [request(good, q), request(None, q), request(good + "{not json\n", q),
                       request(good, "not json"), request(good, json.dumps({"t": 5}))]),
         [(0, True, "answer", False), (2, False, "unread", False), (2, False, "unread", False),
          (2, False, "unread", False), (2, False, "unread", False)])

    def from_worktree(clock_at):
        """A checkout that is NOT the main one, with no log of its own: the answer reads the MAIN checkout's log (as
        `run` names it), and is asked at the clock's time — driven at two clocks, so neither can be a constant."""
        with tempfile.TemporaryDirectory() as dx:
            w, m = pathlib.Path(dx).resolve() / "wt", pathlib.Path(dx).resolve() / "main"
            for d in (w, m):
                (d / "docs").mkdir(parents=True)
                (d / FEATURES_REL).write_text("# Feature map\n## PRODUCT\n### g\nfor: g.\n", encoding="utf-8")
            (m / ".git").mkdir()
            (m / LOG_REL).parent.mkdir(parents=True)
            (m / LOG_REL).write_text(good, encoding="utf-8")

            def run_wt(cmd, cwd, timeout=None):
                return (0, str(m / ".git") + "\n") if cmd[:2] == ["git", "rev-parse"] else (1, "")
            rc, a = since_request(q, w, run=run_wt, clock=lambda: clock_at)
            return rc, a["kind"], a.get("asked_at")
    later = now + _dt.timedelta(minutes=75)
    case("392 from a worktree the request reads the main checkout's log, asked at its clock's time",
         _try(lambda: [from_worktree(now), from_worktree(later)]),
         [(0, "answer", now.strftime(SECOND_FMT)), (0, "answer", later.strftime(SECOND_FMT))])

    # ── the page: the control is there, its JS parses, and under node it never turns a failure into an answer ────
    page = _try(since_html)
    case("392 the page carries a free-text field with a dropdown of examples",
         _try(lambda: [x in page for x in ('id="since-t"', 'list="since-presets"', '<datalist id="since-presets">',
                                           'id="since-forget"', 'id="since-out"', "the last merge", "my last query",
                                           "this morning", "yesterday")]), [True] * 9)

    def node(prog):
        with tempfile.TemporaryDirectory() as dx:
            f = pathlib.Path(dx) / "p.js"
            f.write_text(prog, encoding="utf-8")
            try:
                r = sp.run(["node", *(["--check"] if prog is js else []), str(f)], capture_output=True, text=True,
                           timeout=30)
            except FileNotFoundError:
                return "CANNOT RUN: node is not on PATH — treat this as NOT RUN"
            return r.returncode, r.stdout.strip(), r.stderr.strip()[:300]
    js = _try(since_script)
    # an EMPTY script parses too (measured on the red run), so the case also asks that it binds the form
    case("392 the since script PARSES (node --check)",
         _try(lambda: (node(js)[0], "getElementById('since-form')" in js)), (0, True))
    # the page fetches SINCE_ROUTE and the server answers GOAL_TREE_SINCE: two files, so the suite reads the other's
    case("392 the page asks the route explainer-serve answers",
         _try(lambda: re.findall(r'^GOAL_TREE_SINCE = "([^"]*)"$',
                                 (SCRIPTS / "explainer-serve.py").read_text(encoding="utf-8"), re.M)),
         [SINCE_ROUTE])
    frag = _try(lambda: page_fragment(log, "2026-12-13 15:30"))
    frag2 = _try(lambda: page_fragment(log[:2], "2026-12-12 20:05"))   # another log and build time: still there
    case("392 the built page fragment carries the control above Now, and the since script",
         _try(lambda: [[f.count('id="since-form"'), f"<script>{js}</script>" in f,
                        f.index('<section class="since"') < f.index("<h2>Now</h2>")] for f in (frag, frag2)]),
         [[1, True, True]] * 2)
    case("392 the since script fills its constants from this file's",
         _try(lambda: [json.dumps(v) in js for v in (SINCE_STORE, SINCE_ROUTE, SINCE_HEADER, SINCE_FORGOTTEN,
                                                      NOT_NOTHING)]
              + ["__" not in js]), [True] * 6)
    stub = r"""
var store={},els={},G=globalThis,fetched=[];
function E(id){return {id:id,value:'',textContent:'',className:'',children:[],h:{},
  get firstChild(){return this.children[0]||null;},removeChild:function(c){this.children.splice(this.children.indexOf(c),1);},
  appendChild:function(c){this.children.push(c);return c;},addEventListener:function(t,f){this.h[t]=f;}};}
['since-form','since-t','since-out','since-mem','since-forget'].forEach(function(i){els[i]=E(i);});
G.document={getElementById:function(i){return els[i]||null;},createElement:function(t){return E(t);}};
G.window=G;G.localStorage={getItem:function(k){return k in store?store[k]:null;},setItem:function(k,v){store[k]=String(v);},
  removeItem:function(k){delete store[k];}};
function text(e){return e.textContent+e.children.map(text).join(' ');}
var MODE='__MODE__';
G.fetch=function(u){fetched.push(u);if(MODE==='down')return Promise.reject(new Error('connection refused'));
  if(MODE==='html')return Promise.resolve({status:404,text:function(){return Promise.resolve('<html>nope</html>');}});
  return Promise.resolve({status:200,text:function(){return Promise.resolve(JSON.stringify({ok:true,kind:'answer',
    asked:'my last query',t:'X',understood:'X',base:'b',newest:'n',note:'',
    say:'Changed since X',asked_at:'2026-12-13 15:30:00',lines:['added a'],between:[]}));}});};
"""
    tail = r"""
els['since-t'].value='my last query';
els['since-form'].h.submit({preventDefault:function(){}});
setTimeout(function(){var first=text(els['since-out']),mem1=text(els['since-mem']),kept=store[__KEY__]||null;
  els['since-form'].h.submit({preventDefault:function(){}});
  setTimeout(function(){var second=fetched[1]||'';els['since-forget'].h.click();
    console.log(JSON.stringify({first:first,mem1:mem1,kept:kept,second:second,after:text(els['since-mem']),
      left:store[__KEY__]||null}));},20);},20);
"""

    def drive(mode):
        out = node(stub.replace("__MODE__", mode) + js + tail.replace("__KEY__", json.dumps(SINCE_STORE)))
        if isinstance(out, str) or out[0]:
            return out
        return json.loads(out[1].splitlines()[-1])
    case("392 the page says NOT read, never nothing changed, when the server cannot answer",
         _try(lambda: [(lambda d: ("NOT read" in d["first"], NOT_NOTHING in d["first"], "Nothing changed" in d["first"],
                                   d["kept"]))(drive(m)) for m in ("down", "html")]),
         [(True, True, False, None)] * 2)
    case("392 the page remembers an answered query, sends it as my last query, and forgets it on request",
         _try(lambda: (lambda d: (d["kept"], "last=2026-12-13%2015%3A30%3A00" in d["second"],
                                  "15:30:00" in d["mem1"], SINCE_FORGOTTEN in d["after"], d["left"]))(drive("ok"))),
         ("2026-12-13 15:30:00", True, True, True, None))


def _cases_392_r1(case) -> None:
    """backlog #392 r1 fold: the review's findings, each reproduced red before its fix. CX-H1 a stamp that cannot be
    read or is out of order; CL-H1 a minute stamp against a seconds T; CL-M1 a T before the log begins; CL-L1 a count
    too large for a date, and any failure computing the answer; CX-M1's bound (the zone is named); CX-H2 the page
    shows only a WHOLE answer, by the schema both files share."""
    import ast as _ast
    import subprocess as sp
    import tempfile

    def _try(fn):
        try:
            return fn()
        except Exception as exc:                  # noqa: BLE001 - reported as the case's value
            return f"RAISED {type(exc).__name__}: {exc}"
    now = _dt.datetime(2026, 12, 13, 15, 30)

    def thread(key, state, detail):
        return {"key": f"g · {key}", "relation": "fix", "state": state, "detail": detail, "what": detail,
                "refs": [["PR", int(key.split("#")[1])]]}

    def snap(stamp, head, *threads):
        return {"at": stamp, "head": head, "goals": [{"slug": "g", "requests": [], "threads": list(threads)}],
                "undeclared": [], "inflight_loose": [], "needs": [], "cannot": [], "repo": "o/r"}
    one, one_merged = thread("PR #1", "open", "first fix"), thread("PR #1", "merged", "first fix")

    def said(a):
        return (a["ok"], a["kind"], "Nothing changed" in a["say"])

    # ── CX-H1: every stamp the answer rests on is read, and in order ─────────────────────────────────────────────
    bad = {"first": [snap("garbage", "a", one), snap("2026-12-13 12:00", "a", one)],
           "middle": [snap("2026-12-13 10:00", "a", one), snap("12:00 today", "a", one_merged),
                      snap("2026-12-13 12:00", "a", one)],
           "no at": [{k: v for k, v in snap("x", "a", one).items() if k != "at"}, snap("2026-12-13 12:00", "a", one)]}
    case("392 r1 CX-H1: a snapshot stamp that cannot be read is NOT read, wherever it is",
         {k: _try(lambda lg=lg: said(since_answer(lg, "2026-12-13 13:00", now))) for k, lg in bad.items()},
         {k: (False, "unread", False) for k in bad})
    case("392 r1 CX-H1: snapshots out of time order are NOT read; in order, or in one minute, they are",
         _try(lambda: [said(since_answer(lg, "2026-12-13 13:00", now)) + (
             "order" in since_answer(lg, "2026-12-13 13:00", now).get("error", ""),) for lg in (
             [snap("2026-12-13 14:00", "a", one), snap("2026-12-13 12:00", "a", one_merged)],
             [snap("2026-12-13 12:00", "a", one), snap("2026-12-13 14:00", "a", one_merged)],
             [snap("2026-12-13 12:00", "a", one), snap("2026-12-13 12:00", "a", one)])]),
         [(False, "unread", False, True), (True, "answer", False, False), (True, "answer", True, False)])

    # ── CL-H1: a minute stamp is at or before T only when its WHOLE minute is ────────────────────────────────────
    # the reviewer's scenario: asked at 15:20:20, Refresh at 15:20:40 logs a snapshot stamped 15:20 with PR #1 merged
    seq = [snap("2026-12-13 15:00", "a", one), snap("2026-12-13 15:20", "a", one_merged)]
    case("392 r1 CL-H1: a snapshot stamped in T's minute is not taken as at or before a seconds T",
         _try(lambda: (lambda a: (a["base"], [ln for ln in a["lines"] if "PR #1" in ln]))(
             since_answer(seq, "my last query", _dt.datetime(2026, 12, 13, 15, 25), last_query="2026-12-13 15:20:20"))),
         ("2026-12-13 15:00", ["[fix] PR #1: open → ✅ merged — first fix"]))
    case("392 r1 CL-H1: a minute stamp ends with its minute, a seconds stamp with its second",
         _try(lambda: [pick_base(seq[1:], _dt.datetime(2026, 12, 13, 15, 20, 59)),
                       pick_base(seq[1:], _dt.datetime(2026, 12, 13, 15, 21)),
                       pick_base([snap("2026-12-13 15:20:20", "a", one)], _dt.datetime(2026, 12, 13, 15, 20, 20)),
                       pick_base([snap("2026-12-13 15:20:20", "a", one)], _dt.datetime(2026, 12, 13, 15, 20, 21))]),
         [None, 0, None, 0])

    # ── CL-M1: a T before the log begins is never "nothing changed since T", nor "changed since T" ───────────────
    lone = [snap("2026-12-13 09:00", "a", one)]
    two = [snap("2026-12-13 09:00", "a", one), snap("2026-12-13 10:00", "a", one_merged)]
    case("392 r1 CL-M1: a T before the log begins is worded from the log's start, never from T",
         _try(lambda: [(a["kind"], "since 2026-12-12 00:00" in a["say"], "NOT known" in a["say"],
                        "The log begins at 2026-12-13 09:00" in a["say"])
                       for a in (since_answer(lone, "yesterday", now), since_answer(two, "yesterday", now))]),
         [("answer", False, True, True)] * 2)

    # ── CL-L1: a count too large for a date is refused; any failure computing the answer is NOT read ─────────────
    huge = ("1000000 days ago", "99999999999 weeks ago", "the past 999999999 weeks")
    case("392 r1 CL-L1: a count too large for a date is refused, never a crash",
         {h: _try(lambda h=h: (sorted(parse_since(h, now)), since_answer(lone, h, now)["kind"])) for h in huge},
         {h: (["refused"], "refused") for h in huge})

    def request(body):
        with tempfile.TemporaryDirectory() as dx:
            r = pathlib.Path(dx).resolve()
            (r / "docs").mkdir()
            (r / ".git").mkdir()
            (r / FEATURES_REL).write_text("# Feature map\n## PRODUCT\n### g\nfor: g.\n", encoding="utf-8")
            (r / LOG_REL).parent.mkdir(parents=True, exist_ok=True)
            (r / LOG_REL).write_text("".join(json.dumps(s) + "\n" for s in two), encoding="utf-8")

            def run(cmd, cwd, timeout=None):
                return (0, str(r / ".git") + "\n") if cmd[:2] == ["git", "rev-parse"] else (1, "")
            return since_request(body, r, run=run, clock=lambda: now)

    def broken(*a, **kw):
        raise RuntimeError("the answer blew up")

    def with_broken_answer():
        saved = globals()["since_answer"]
        globals()["since_answer"] = broken
        try:
            rc, a = request(json.dumps({"t": "yesterday", "last": None}))
        finally:
            globals()["since_answer"] = saved
        return rc, a["kind"], "blew up" in a["error"], "Nothing changed" in a["say"]
    case("392 r1 CL-L1: --since-query turns any failure computing the answer into NOT read, exit 2",
         _try(lambda: [with_broken_answer(), (lambda r: (r[0], r[1]["kind"]))(
             request(json.dumps({"t": "1000000 days ago", "last": None})))]),
         [(2, "unread", True, False), (0, "refused")])

    # ── CX-M1, declined with a visible bound: the answer names the zone it read T in ─────────────────────────────
    zone = time.strftime("%Z", time.localtime(time.mktime(now.timetuple())))
    case("392 r1 CX-M1 bound: an answer names the time zone T was read in",
         _try(lambda: [a["understood"].endswith(f"(this machine's time zone, {zone})")
                       for a in (since_answer(two, "yesterday", now), since_answer(two, "09:30", now))]),
         [True, True])

    # ── CX-H2: the answer's schema is ONE table, shared with explainer-serve and filled into the page ────────────
    def conforms(a, rc):
        typ = {"str": lambda v: isinstance(v, str),
               "strs": lambda v: isinstance(v, list) and all(isinstance(x, str) for x in v),
               "steps": lambda v: isinstance(v, list) and all(isinstance(x, dict) and isinstance(x.get("at"), str)
                                                             and isinstance(x.get("story"), str) for x in v)}
        return (a["ok"] is (a["kind"] == "answer") and rc == SINCE_EXIT[a["kind"]]
                and all(typ[t](a.get(k)) for k, t in SINCE_FIELDS[a["kind"]].items()))
    case("392 r1 CX-H2: every answer goal-tree.py gives fits the schema the server checks",
         _try(lambda: [conforms(a, rc) for rc, a in (
             request(json.dumps({"t": "yesterday", "last": None})), request(json.dumps({"t": "whenever"})),
             request(json.dumps({"t": "08:00", "last": None})), request("not json"))]
              + [conforms(since_answer([], "yesterday", now), 2)]), [True] * 5)

    def served(name):
        tree = _ast.parse((SCRIPTS / "explainer-serve.py").read_text(encoding="utf-8"))
        return next(_ast.literal_eval(n.value) for n in tree.body if isinstance(n, _ast.Assign)
                    and [getattr(t, "id", None) for t in n.targets] == [name])
    case("392 r1 CX-H2: explainer-serve checks answers by THIS file's schema and exit codes",
         _try(lambda: [served("SINCE_FIELDS") == SINCE_FIELDS, served("SINCE_EXIT") == SINCE_EXIT]), [True, True])

    js = _try(since_script)
    stub = r"""
var els={},G=globalThis;
function E(id){return {id:id,value:'',textContent:'',className:'',children:[],h:{},
  get firstChild(){return this.children[0]||null;},removeChild:function(c){this.children.splice(this.children.indexOf(c),1);},
  appendChild:function(c){this.children.push(c);return c;},addEventListener:function(t,f){this.h[t]=f;}};}
['since-form','since-t','since-out','since-mem','since-forget'].forEach(function(i){els[i]=E(i);});
G.document={getElementById:function(i){return els[i]||null;},createElement:function(t){return E(t);}};
G.window=G;G.localStorage={getItem:function(){return null;},setItem:function(){},removeItem:function(){}};
function text(e){return e.textContent+e.children.map(text).join(' ');}
var BODY=__BODY__;
G.fetch=function(u,o){G.SENT=(o&&o.headers)||null;return Promise.resolve({status:200,text:function(){return Promise.resolve(JSON.stringify(BODY));}});};
"""
    tail = r"""
els['since-t'].value='yesterday';els['since-form'].h.submit({preventDefault:function(){}});
setTimeout(function(){console.log(JSON.stringify(text(els['since-out'])));},20);
"""
    whole = {"ok": True, "kind": "answer", "asked": "yesterday", "t": "2026-12-12 00:00", "understood": "yesterday",
             "base": "b", "newest": "n", "lines": ["added a"], "between": [{"at": "n", "story": "s"}], "note": "",
             "say": "Changed since X", "asked_at": "2026-12-13 15:30:00"}
    bodies = {"whole": whole, "partial": {"ok": True, "say": "Nothing changed"},
              "ok beside refused": dict(whole, kind="refused", error="e"),
              "unknown kind": dict(whole, kind="maybe"), "lines not text": dict(whole, lines=[1]),
              "a step without its story": dict(whole, between=[{"at": "n"}])}
    # r2 CX-M2: JavaScript coerces ["unread"] to the key "unread", so an array kind was looked up and its say shown
    not_text = {"an array (Codex's)": {"kind": ["unread"], "ok": False, "say": "Nothing changed", "error": "x"},
                "an array beside ok": dict(whole, kind=["answer"]),
                "an object": {"kind": {"unread": 1}, "ok": False, "say": "Nothing changed", "error": "x"},
                "an object beside ok": dict(whole, kind={"answer": 1})}

    def shown(body, end=tail):
        with tempfile.TemporaryDirectory() as dx:
            f = pathlib.Path(dx) / "p.js"
            f.write_text(stub.replace("__BODY__", json.dumps(body)) + js + end, encoding="utf-8")
            try:
                r = sp.run(["node", str(f)], capture_output=True, text=True, timeout=30)
            except FileNotFoundError:
                return "CANNOT RUN: node is not on PATH — treat this as NOT RUN"
            if r.returncode:
                return f"CANNOT RUN: node rc={r.returncode} {r.stderr.strip()[:200]}"
            out = json.loads(r.stdout.strip().splitlines()[-1])
            return out if end is not tail else ("NOT read" in out, "Nothing changed" in out or "Changed since X" in out)
    case("392 r1 CX-H2: the page shows only a whole answer; anything else says NOT read",
         {k: _try(lambda b=b: shown(b)) for k, b in bodies.items()},
         {k: ((False, True) if k == "whole" else (True, False)) for k in bodies})
    case("392 r2 CX-M2: the page refuses a kind that is not a string, and says NOT read",
         {k: _try(lambda b=b: shown(b)) for k, b in not_text.items()}, {k: (True, False) for k in not_text})
    # r2 CX-M1: the server refuses a request without its own CUSTOM header, so the page must send it — by the name
    # explainer-serve defines (two files: this suite reads the other's literal), with a value that is not blank
    sent = tail.replace("JSON.stringify(text(els['since-out']))", "JSON.stringify(G.SENT)")
    case("392 r2 CX-M1: the page's fetch sends the header explainer-serve requires, by the server's own name",
         _try(lambda: (lambda h, name: [name in (h or {}), bool(str((h or {}).get(name, "")).strip()),
                                        (h or {}).get("Accept")])(shown(whole, sent), served("GOAL_TREE_SINCE_HEADER"))),
         [True, True, "application/json"])


def _cases_862_p6(case) -> None:
    """backlog #862 Phase 6 (architecture-review-2026-12-07-asks-reader): the ask pass owns its clock (two slow `gh`
    calls before it spend none of it), the worktree-HEAD source's three inputs (no commit, a missing commit, the source
    is this checkout) and one path after this checkout's own read. Each case drives its producer at two inputs."""
    import subprocess as sp
    import tempfile
    opened = "# {q}\n\n**Decide:** which?\n- a [recommended]\n- b\n"

    def git(*args, cwd):
        p = sp.run(["git", "-c", "user.name=t", "-c", "user.email=t@t", "-c", "commit.gpgsign=false",
                    "-C", str(cwd), *args], capture_output=True, text=True, timeout=60)
        assert p.returncode == 0, (args, p.stderr)
        return p.stdout.strip()

    def put(cwd, name, text=opened):
        (cwd / ASKS_REL).mkdir(parents=True, exist_ok=True)
        (cwd / ASKS_REL / name).write_text(text.format(q=name), encoding="utf-8")

    def commit(cwd, msg):
        git("add", "-A", cwd=cwd)
        git("commit", "-q", "-m", msg, cwd=cwd)

    def net(gh_s=0.0):
        def run_(cmd, cwd, timeout):                   # real git; the network and GitHub are faked
            if cmd[:2] == ["git", "fetch"]:
                return 0, ""
            if cmd[:3] == ["gh", "pr", "list"]:
                time.sleep(gh_s)
                return 0, "[]"
            if cmd[:2] == ["gh", "repo"]:
                return 0, '{"nameWithOwner": "o/r"}'
            if cmd[:1] == ["gh"]:
                return 1, "unexpected"
            return _SS._run(cmd, cwd, timeout)
        return run_

    def read(root, run_=None):
        s = collect(root, run_ or net(), read_plans=lambda d: ([], []))
        shown = {}
        for it in s["needs"]:
            for x in [it] + list(it.get("also") or []):
                if x.get("source") == "asks":
                    shown[x["ref"]] = (x.get("where"), x.get("text"))
        return shown, s["errors"].get("asks", "")

    def direct(m):
        cos, cwhy = list_checkouts(m, _SS._run)
        copies, probs = ask_copies(m, m, cos, cwhy, _SS._run)
        return {n: [c["where"] for c in cs] for n, cs in copies.items()}, probs

    # R3-1, the pure half: git's all-zero object id is an unborn worktree's HEAD — no commit, never a source
    two = ("worktree /u\0HEAD " + "0" * 40 + "\0branch refs/heads/unborn\0\0"
           "worktree /d\0HEAD " + "ab" * 20 + "\0detached\0\0")
    case("⭐ backlog #862 Phase 6 R3-1: git's all-zero object id is NO commit (an unborn worktree), a real id is its "
         "HEAD commit",
         [r["head"] for r in _worktree_records(two)], [None, "ab" * 20])

    with tempfile.TemporaryDirectory() as dx:
        base = pathlib.Path(dx).resolve()
        m = base / "main"
        m.mkdir()
        git("init", "-q", "-b", "master", cwd=m)
        put(m, ".gitkeep", "")
        (m / BACKLOG_REL).write_text(BACKLOG_FIXTURE)
        (m / ".claude").mkdir()
        (m / ".claude" / "inflight.jsonl").write_text("")
        (m / ".gitignore").write_text(".claude/\n")
        commit(m, "base")
        git("update-ref", "refs/remotes/origin/master", "master", cwd=m)
        # a detached worktree whose branch was deleted: its committed ask lives only in its HEAD commit
        git("branch", "tmp", cwd=m)
        git("worktree", "add", "-q", str(base / "tmpwt"), "tmp", cwd=m)
        put(base / "tmpwt", "2026-12-10-det.md")
        commit(base / "tmpwt", "an ask only this HEAD has")
        git("worktree", "add", "-q", "--detach", str(base / "det"), "tmp", cwd=m)
        git("worktree", "remove", str(base / "tmpwt"), cwd=m)
        git("branch", "-D", "-q", "tmp", cwd=m)
        # an unmerged branch holding an ask
        git("branch", "w", cwd=m)
        git("worktree", "add", "-q", str(base / "wwt"), "w", cwd=m)
        put(base / "wwt", "2026-12-10-w.md")
        commit(base / "wwt", "an ask on branch w")
        git("worktree", "remove", str(base / "wwt"), cwd=m)

        def at(r):
            return r[0].get("2026-12-10-det", ("",))[0], r[0].get("2026-12-10-w", ("",))[0], r[1]

        # the ask pass owns its clock: two slow `gh` calls BEFORE the pass leave its budget whole
        saved = globals().get("ASKS_BUDGET_S")
        try:
            globals()["ASKS_BUDGET_S"] = 1.0
            quick, slow = read(m, net(0.0)), read(m, net(0.6))
        finally:
            globals()["ASKS_BUDGET_S"] = saved
        case("⭐ backlog #862 Phase 6: the ask pass's clock starts when the pass does — with two `gh` calls of 0.6 s on a "
             "1 s budget the asks are read exactly as with instant ones, never NOT READ for a pass that never started",
             (at(quick), at(slow)), (("in worktree det", "on branch w", ""),) * 2)

        # R3-4: this checkout's own read raising — the branch copies are still shown, the read named ONCE
        def raising(_d):
            raise RuntimeError("fixture")
        real = globals()["needs_from_asks"]
        try:
            ok = read(m)
            globals()["needs_from_asks"] = raising
            bad = read(m)
        finally:
            globals()["needs_from_asks"] = real
        case("⭐ backlog #862 Phase 6 R3-4: this checkout's own read RAISING still shows the asks read elsewhere (a "
             "branch's, a detached worktree's), and names this checkout's read with 'NOT READ' said once",
             (at(ok), at(bad)[:2], "RuntimeError: fixture" in bad[1], bad[1].count("NOT READ")),
             (("in worktree det", "on branch w", ""), ("in worktree det", "on branch w"), True, 1))

        # R3-1: an UNBORN worktree beside a detached worktree that holds an ask — the ask is shown either way
        before = direct(m)
        git("worktree", "add", "-q", "--detach", str(base / "unborn"), "master", cwd=m)
        git("symbolic-ref", "HEAD", "refs/heads/unborn-x", cwd=base / "unborn")      # git lists its HEAD as 0000…
        case("⭐ backlog #862 Phase 6 R3-1: an unborn worktree is no source and no problem — the detached worktree's ask "
             "is shown beside it as without it (at the round-3 tree: every worktree HEAD NOT READ, 'bad object 0000…')",
             (before, direct(m)), (({"2026-12-10-det.md": ["in worktree det"], "2026-12-10-w.md": ["on branch w"]},
                                    []),) * 2)

        # a worktree whose HEAD commit is MISSING beside a readable one — the readable one's ask is still shown, and the
        # broken worktree is named by its own `git status` line (the unborn worktree removed first: one input at a time)
        git("worktree", "remove", "--force", str(base / "unborn"), cwd=m)
        git("worktree", "add", "-q", "--detach", str(base / "broke"), "master", cwd=m)
        intact = direct(m)
        gitdir = pathlib.Path(git("rev-parse", "--absolute-git-dir", cwd=base / "broke"))
        (gitdir / "HEAD").write_text("de" * 20 + "\n")
        cut = direct(m)
        (gitdir / "HEAD").write_text(git("rev-parse", "master", cwd=m) + "\n")
        case("⭐ backlog #862 Phase 6: a worktree whose HEAD commit is missing blinds no other — the detached worktree's "
             "ask is shown with it intact and with it missing, and the broken one is named NOT READ by its own line",
             (intact[0], intact[1], cut[0], [p.split(":")[0] for p in cut[1]]),
             ({"2026-12-10-det.md": ["in worktree det"], "2026-12-10-w.md": ["on branch w"]}, [],
              {"2026-12-10-det.md": ["in worktree det"], "2026-12-10-w.md": ["on branch w"]}, ["in worktree broke"]))

        # R3-2: the page run FROM a detached worktree at an unmerged commit, with one ask edited and uncommitted and one
        # malformed ask committed — directly and through a symlink to it
        git("branch", "tmp2", cwd=m)
        git("worktree", "add", "-q", str(base / "tmp2wt"), "tmp2", cwd=m)
        put(base / "tmp2wt", "2026-12-10-mine.md")
        put(base / "tmp2wt", "2026-12-10-bad.md", "no heading\n")
        commit(base / "tmp2wt", "an ask and a malformed one")
        here = base / "here"
        git("worktree", "add", "-q", "--detach", str(here), "tmp2", cwd=m)
        git("worktree", "remove", "--force", str(base / "tmp2wt"), cwd=m)
        git("branch", "-D", "-q", "tmp2", cwd=m)
        put(here, "2026-12-10-mine.md", "# edited here\n\n**Decide:** which?\n- a [recommended]\n- b\n")
        (base / "link").symlink_to(here)

        def mine(r):
            return r[0].get("2026-12-10-mine"), r[1].count("2026-12-10-bad.md")
        case("⭐ backlog #862 Phase 6 R3-2: this checkout's HEAD is no tree source — run from a detached worktree, directly "
             "and through a symlink, its uncommitted edit is shown as such with the edit's text, and a malformed ask is "
             "named once",
             (mine(read(here)), mine(read(base / "link"))),
             ((("uncommitted, in this checkout", "edited here"), 1),) * 2)


# The mutation harness re-runs this suite for EVERY mutant (956 rows), and the cases that build real git repositories
# sit at its END. So the suite opts into the harness's early stop (backlog #481): every case reports through ONE
# reporter (`suite_stop.State.record`), and a mutant run handed `--suite-stop` ends once the cases its manifest entry
# names have failed, instead of paying the whole suite (PR #718's CI shard ran out of its time budget without it).
MUTATION_EARLY_STOP = True
SELF_TEST_SUMMARY = "\n{passed}/{ran} self-test cases passed"


def _self_test(stop=None) -> int:
    """No git and no gh: every source is a fixture, injected through `run`. Wrapped anyway, so that a
    later case that does reach git cannot inherit the caller's GIT_* (backlog #373). The body runs in ONE
    `_sibling_sweep()` (backlog #406); what a caller OUTSIDE a sweep sees is observed first, before it starts.
    Run through `suite_stop.run` (backlog #481): `stop` is the harness's `--suite-stop` text, None for a full run."""
    import fixture_git
    with fixture_git.isolated():
        # a CALL inside the lambda (as ci-capacity.py does): check-fixture-variation follows only calls into `_` helpers
        return suite_stop.run(lambda st: _self_test_body(st), SELF_TEST_SUMMARY, stop=stop)


def _self_test_body(st) -> None:
    """backlog #406: observe a caller outside any sweep, THEN run every case inside one sweep."""
    outside = _sibling_outside_probe()
    with _sibling_sweep():
        _self_test_cases(st, outside=outside)


def _rewrite_same_stamp(f: pathlib.Path, text: str) -> None:
    """Rewrite `f` at the SAME size and put its mtime back: nothing a stat can see has changed."""
    st = f.stat()
    assert len(text.encode()) == st.st_size, "the rewrite must keep the size"
    f.write_text(text, encoding="utf-8")
    os.utime(f, ns=(st.st_atime_ns, st.st_mtime_ns))


def _sibling_outside_probe() -> dict:
    """backlog #406: what `_sibling` does for a caller that is NOT in a sweep — every real caller, since only the
    self-test opens one. Run before the self-test's sweep starts, so it sees the module's own default state."""
    import py_compile
    import tempfile
    got = {"fresh": _sibling("gen-work-lines") is not _sibling("gen-work-lines")}
    real = SCRIPTS
    with tempfile.TemporaryDirectory() as td:
        d = pathlib.Path(td)
        (d / "sib-x.py").write_text("V = 1\n", encoding="utf-8")
        (d / "sib-s.py").write_text("V = 1\n", encoding="utf-8")
        (d / "dep-d.py").write_text("W = 1\n", encoding="utf-8")
        (d / "sib-d.py").write_text(
            "import importlib.util, pathlib\n"
            "_s = importlib.util.spec_from_file_location('_dep_d', pathlib.Path(__file__).with_name('dep-d.py'))\n"
            "_m = importlib.util.module_from_spec(_s)\n"
            "_s.loader.exec_module(_m)\n"
            "V = _m.W\n", encoding="utf-8")
        globals()["SCRIPTS"] = d
        try:
            x1 = _sibling("sib-x").V
            (d / "sib-x.py").write_text("V = 22\n", encoding="utf-8")
            got["rewritten"] = (x1, _sibling("sib-x").V)
            # r1 Codex F1 + Claude F2: same size, mtime put back, and a .pyc of the OLD source waiting.
            s1 = _sibling("sib-s").V
            py_compile.compile(str(d / "sib-s.py"), cfile=importlib.util.cache_from_source(str(d / "sib-s.py")),
                               doraise=True)
            _rewrite_same_stamp(d / "sib-s.py", "V = 2\n")
            got["same_stamp"] = (s1, _sibling("sib-s").V)
            # r1 Codex F2: only the file the sibling LOADS changes.
            d1 = _sibling("sib-d").V
            (d / "dep-d.py").write_text("W = 22\n", encoding="utf-8")
            got["dependency"] = (d1, _sibling("sib-d").V)
        finally:
            globals()["SCRIPTS"] = real
    return got


def _self_test_cases(st, *, outside: dict) -> None:
    import contextlib
    import io
    import tempfile

    def case(name, got, want):
        """The ONE reporter of every case (`suite_stop.State.record`, backlog #481)."""
        passed = bool(got == want)
        st.record(name, passed, None if passed else f"got {got!r}, want {want!r}")

    def malformed(text):
        try:
            parse_threads(text)
        except Malformed as exc:
            return str(exc)
        return "ACCEPTED"

    # backlog #996 Task 4 runs FIRST: a malformed DONE? span makes `write_page`'s markup check RAISE (OutsideSubset)
    # in an earlier `main` case, ending the suite before row 4 could name the defect — a crash is not a kill
    _cases_996_t4(case)   # backlog #996 Task 4: the sentence beside every id, the legend, the recap

    good = ("# preamble\n- prose list item above the first goal is ignored\n\n"
            "## GOAL alpha-one\n"
            '> 2026-10-26 09:51 "do the first thing"\n'
            '> 2026-10-27 03:28 "and keep going"\n'
            "- fix · backlog #10, PR #20 · the first fix\n"
            "- side · PR #21 · an aside\n"
            "- fix · backlog #11 · not started · waits on the owner\n"
            "## GOAL beta\n"
            '> 2026-10-28 03:41 "the second goal"\n'
            "- bookkeeping · PR #20 · filed rows\n")
    # ── backlog #406: a sibling is imported ONCE PER PATH inside a sweep, and afresh outside one ──────────
    # ── owner 11-15 05:45: a long "waits for" line ran out of its Owed column into Focus ─────────────────
    _wr = CSS.split(".waits{", 1)[1].split("}", 1)[0]
    case("a waits-for line WRAPS inside its column (never nowrap; long words break; grid cells may shrink)",
         ("nowrap" not in _wr, "overflow-wrap:anywhere" in _wr,
          "min-width:0" in CSS.split("section.agenda .digest ul{", 1)[1].split("}", 1)[0]),
         (True, True, True))
    case("backlog #406: the same sibling twice is ONE import", _sibling("gen-work-lines") is _sibling("gen-work-lines"),
         True)
    case("backlog #406: OUTSIDE a sweep, the same sibling twice is TWO imports", outside["fresh"], True)
    case("backlog #406: OUTSIDE a sweep, a sibling REWRITTEN in this process is imported afresh",
         outside["rewritten"], (1, 22))
    case("backlog #406: OUTSIDE a sweep, a SAME-SIZE rewrite with the mtime put back is the new source, never a "
         "stale .pyc (r1 Codex F1, Claude F2)", outside["same_stamp"], (1, 2))
    case("backlog #406: OUTSIDE a sweep, a change ONLY in a file the sibling's import loads is seen (r1 Codex F2)",
         outside["dependency"], (1, 22))
    _real_scripts = SCRIPTS
    with tempfile.TemporaryDirectory() as _std:
        _sd = pathlib.Path(_std)
        (_sd / "a").mkdir()
        (_sd / "b").mkdir()
        (_sd / "a" / "sib-p.py").write_text("V = 1\n", encoding="utf-8")
        (_sd / "b" / "sib-p.py").write_text("V = 2\n", encoding="utf-8")
        (_sd / "sib-n.py").write_text("V = 1\n", encoding="utf-8")
        # goal-tree itself has `from __future__ import annotations`; a sibling must not compile under it.
        (_sd / "sib-f.py").write_text("def f(a: int): pass\nV = f.__annotations__['a'] is int\n", encoding="utf-8")
        try:
            globals()["SCRIPTS"] = _sd / "a"
            _p1 = _sibling("sib-p").V
            globals()["SCRIPTS"] = _sd / "b"
            _p2 = _sibling("sib-p").V
            globals()["SCRIPTS"] = _sd
            _f = _sibling("sib-f").V
            # A nested sweep shares the outer one's memo: what it imported is still the module after it ends.
            with _sibling_sweep():
                _n_inner = _sibling("sib-n")
            _n_shared = _sibling("sib-n") is _n_inner
            # A sweep that RAISES puts the previous state back (r3 Claude F1/F5's lesson: the restore is in
            # `finally`, and a case makes that load-bearing). Opened from the no-sweep state, as a real caller would.
            _held, globals()["_SIBLING_MEMO"] = _SIBLING_MEMO, None
            try:
                try:
                    with _sibling_sweep():
                        _sibling("sib-n")
                        raise ValueError("the sweep fails")
                except ValueError:
                    pass
                _after_raise = (_SIBLING_MEMO is None, _sibling("sib-n") is not _sibling("sib-n"))
            finally:
                globals()["_SIBLING_MEMO"] = _held
        finally:
            globals()["SCRIPTS"] = _real_scripts
    case("backlog #406: one name in two directories is two imports — the memo is keyed on the PATH", (_p1, _p2),
         (1, 2))
    case("backlog #406: a sibling compiles as ITSELF, never under goal-tree's own `from __future__` flags", _f, True)
    case("backlog #406: a NESTED sweep shares the outer memo, so its import is still the module after it ends",
         _n_shared, True)
    case("backlog #406: a sweep that RAISES leaves no memo on — every call after it is a fresh import again",
         _after_raise, (True, True))
    case("backlog #406: ...and SCRIPTS is restored, so the real siblings are read again",
         _sibling("gen-work-lines").__name__, "_gen_work_lines")

    goals = parse_threads(good)

    # ── the grammar ──────────────────────────────────────────────────────────────────────────
    case("goals are read in order, by slug", [g["slug"] for g in goals], ["alpha-one", "beta"])
    case("the first request is the goal's own words, with its time",
         goals[0]["requests"][0], {"when": "2026-10-26 09:51", "quote": "do the first thing"})
    case("every request is kept, not only the first", len(goals[0]["requests"]), 2)
    case("refs are read as (kind, number) pairs, in order",
         goals[0]["threads"][0]["refs"], [["backlog", 10], ["PR", 20]])
    case("a thread's what is read up to the optional waits field",
         (goals[0]["threads"][2]["what"], goals[0]["threads"][2]["waits"]),
         ("not started", "the owner"))
    case("a thread with no waits field has waits None", goals[0]["threads"][1]["waits"], None)
    case("the same refs under ANOTHER relation or goal is a different thread",
         goals[1]["threads"][0]["key"], "bookkeeping · PR #20")
    case("⛔ a relation outside the closed set is refused",
         "relation 'fixx' is not one of" in malformed(good.replace("- side ·", "- fixx ·")), True)
    case("⛔ a thread naming neither a backlog row nor a PR is refused",
         "must be `backlog #N` / `PR #N`" in malformed(good.replace("PR #21 ·", "the docs ·")), True)
    case("⛔ refs followed by anything but ` · ` are refused — the whole field must be refs",
         "must be `backlog #N`" in malformed(good.replace("PR #21 ·", "PR #21 maybe ·")), True)
    case("⛔ a bare #N is not a ref — the namespace is required",
         "must be `backlog #N`" in malformed(good.replace("PR #21 ·", "#21 ·")), True)
    case("⛔ a line inside a goal that is neither a request nor a thread is refused",
         "must be a `> ` request" in malformed(good + "stray prose\n"), True)
    case("⛔ a mistyped GOAL heading is refused, not read as prose that hides its threads",
         "not `## GOAL <slug>`" in malformed(good.replace("## GOAL beta", "## GAOL beta")), True)
    case("⛔ a request without a time is refused",
         "a request must be" in malformed(good.replace('> 2026-10-28 03:41 "', '> 2026-10-28 "')), True)
    # ── goal node tree Task 14 (spec §2.2, §2.4, §2.5) ─────────────────────────────────────────────────
    _bare = parse_threads("## GOAL zeta\n- side · PR #7 · w\n## GOAL alpha\n> 2026-11-02 08:00 \"q\"\n"
                          "## GOAL eta\n## GOAL beta\n> 2026-11-01 08:00 \"r\"\n")
    case("a goal with no request is numbered last",
         (goal_numbers(_bare), goal_numbers(parse_threads(good.replace('> 2026-10-28 03:41 "the second goal"\n', "")))),
         ([3, 2, 4, 1], [1, 2]))
    # r1 Codex 1: requestless goals are numbered in TREE order, not heading order — headings written in REVERSE
    _rev_n = _CHECK_FEATURES.parse_features("# F\n## PRODUCT\n### a\nfor: A.\n### b\nfor: B.\n### c\nfor: C.\n")[0]
    _rev = parse_threads("## GOAL b\n## GOAL c\n> 2026-11-01 08:00 \"q\"\n## GOAL a\n## GOAL gone\n")
    case("a goal with no request is numbered in tree order, not heading order",
         ([(g["slug"], g.get("tree_pos")) for g in resolve_snapshot({"goals": _rev}, _rev_n)["goals"]],
          goal_numbers(resolve_snapshot({"goals": _rev}, _rev_n)["goals"]), goal_numbers(_rev)),
         ([("b", 1), ("c", 2), ("a", 0), ("gone", None)], [3, 1, 2, 4], [2, 1, 3, 4]))
    case("also: parsed before waits",
         [parse_thread_line(x)[0] for x in ("- fix · PR #5 · x · also token-usage, dev-speed",
                                            "- side · backlog #9 · y z · also memory-recall · waits on the owner")],
         [{"key": "fix · PR #5", "relation": "fix", "refs": [["PR", 5]], "what": "x", "waits": None,
           "also": ["token-usage", "dev-speed"]},
          {"key": "side · backlog #9", "relation": "side", "refs": [["backlog", 9]], "what": "y z",
           "waits": "the owner", "also": ["memory-recall"]}])
    case("also: after waits is refused",
         [parse_thread_line(x)[1] for x in ("- fix · PR #5 · x · waits on y · also token-usage",
                                            "- side · PR #6 · w · waits on a, b · also c, d")],
         ["the `· also` field comes BEFORE `· waits on`: '- fix · PR #5 · x · waits on y · also token-usage'",
          "the `· also` field comes BEFORE `· waits on`: '- side · PR #6 · w · waits on a, b · also c, d'"])
    # Every thread line of the LIVE threads file (none carries `also` at this slice), read by the pattern this slice
    # REPLACED — kept here as a literal — and by the reader now: the four fields agree, and no `also` key appears.
    _old_re = re.compile(r"^- (\S+) · (.+?) · (.+?)(?: · waits on (.+))?$")
    _live_text = (ROOT / THREADS_REL).read_text(encoding="utf-8")
    _live_lines = [x for x in _live_text[_live_text.index("\n## GOAL "):].split("\n") if x.startswith("- ")]
    _agree = []
    for _ln in _live_lines:
        _om, (_nt, _why) = _old_re.match(_ln), parse_thread_line(_ln)
        _agree.append(_why is None and _om is not None and "also" not in _nt and
                      (_nt["what"], _nt["waits"], _nt["key"].split(" · ", 1)[1]) ==
                      (_om.group(3).strip(), _om.group(4).strip() if _om.group(4) else None, _om.group(2)))
    case("also: a line without it parses as before",
         (len(_live_lines) > 100, all(_agree), parse_thread_line("- fix · PR #8 · keep · it")[0]),
         (True, True, {"key": "fix · PR #8", "relation": "fix", "refs": [["PR", 8]], "what": "keep · it",
                       "waits": None}))
    _tn = _CHECK_FEATURES.parse_features("# F\n## PRODUCT\n### dev-speed\nfor: D.\nwas: dev-speed-first\n"
                                         "### token-usage\nfor: T.\nwas: token-usage-first\n"
                                         "### picked\nfor: P.\nproposed: 2026-11-27 09:00\n")[0]
    def _refused(text, nodes):
        try:
            parse_threads(text, nodes)
            return None
        except Malformed as exc:
            return str(exc)
    case("nodes: a heading that is not a node is refused",
         (_refused("## GOAL dev-speed-first\n- fix · PR #1 · x\n", _tn), _refused("# p\n\n## GOAL nope\n", _tn),
          _refused("## GOAL dev-speed\n## GOAL picked\n", _tn), _refused("## GOAL nope\n", None)),
         ("line 1: the heading `dev-speed-first` is a former slug — it was renamed to `dev-speed`; write the current slug",
          "line 3: the heading `nope` names no node of docs/features.md — a name is born as a node there (a "
          "`proposed:` line marks one awaiting the owner's pick)", None, None))
    _thr = lambda rel, n: {"key": f"{rel} · PR #{n}", "relation": rel, "refs": [["PR", n]], "state": "merged",
                           "detail": f"PR #{n} merged"}
    _old = {"goals": [{"slug": "dev-speed-first", "threads": [_thr("fix", 3)]},
                      {"slug": "token-usage-first", "threads": [_thr("side", 4)]}],
            "undeclared": [], "inflight_loose": []}
    _new = {"goals": [{"slug": "dev-speed", "threads": [_thr("fix", 3)]},
                      {"slug": "token-usage", "threads": [_thr("side", 4)]}],
            "undeclared": [], "inflight_loose": []}
    case("history: a pre-rename snapshot resolves",
         ([(g["slug"], g.get("then")) for g in resolve_snapshot(_old, _tn)["goals"]],
          [(g["slug"], g.get("then")) for g in resolve_snapshot(_new, _tn)["goals"]],
          [g["slug"] for g in resolve_snapshot({"goals": [{"slug": "gone", "threads": []}]}, _tn)["goals"]],
          [(g["slug"], g.get("then")) for g in resolve_snapshot(_old, _CHECK_FEATURES.parse_features(
              "# F\n## PRODUCT\n### speed\nfor: S.\nwas: dev-speed-first\n")[0])["goals"]]),
         ([("dev-speed", "dev-speed-first"), ("token-usage", "token-usage-first")],
          [("dev-speed", None), ("token-usage", None)], ["gone"],
          [("speed", "dev-speed-first"), ("token-usage-first", None)]))
    case("history: a rename alone logs no thread move",
         (changes(resolve_snapshot(_old, _tn), resolve_snapshot(_new, _tn)),
          changes(resolve_snapshot(dict(_old, goals=_old["goals"][:1]), _tn), _new)),
         ([NO_READER_CHANGE], ["goal added: token-usage", "added [side] PR #4: ✅ PR #4 merged"]))
    _lsrc = {"merged_by_pr": {12: "abab121"}, "merged_rows": [("abab121", 12, "x (#12)")], "merged_at": {},
             "open": {}, "all": {}, "all_merge_sha": {}, "all_merged_at": {}, "all_closed_at": {},
             "ledger": [{"id": "e1", "what": "w", "goal": "token-usage-first", "thread": "fix · PR #12 · x"},
                        {"id": "e2", "what": "v", "goal": "dev-speed-first"}],
             "ledger_problems": [], "needs": [], "head": None, "repo": None, "errors": {}, "nodes": _tn}
    _lgoals = parse_threads("## GOAL dev-speed\n## GOAL token-usage\n", _tn)
    _ld = derive(_lgoals, _lsrc, "2026-11-27 09:00")
    case("ledger: an entry under a former slug hangs under its node",
         ([(g["slug"], [t["key"] for t in g["threads"]], [u["id"] for u in g.get("placed") or []]) for g in _ld["goals"]],
          _ld["ledger_problems"], resolve_ledger(_lsrc["ledger"], None) is _lsrc["ledger"],
          [e.get("goal") for e in resolve_ledger([{"id": "e7", "goal": "token-usage-first"}, {"id": "e8", "goal": "kept"},
                                              {"id": "e9"}], _tn)]),
         ([("dev-speed", [], ["e2"]), ("token-usage", ["fix · PR #12"], [])], [], True,
          ["token-usage", "kept", None]))
    _lu = derive(_lgoals, dict(_lsrc, ledger=[{"id": "e3", "what": "u", "goal": "nope", "thread": "side · PR #13 · y"},
                                              {"id": "e4", "what": "t", "goal": "older-nope"}]), "2026-11-27 09:00")
    case("ledger: an unknown goal is still a problem",
         (_lu["ledger_problems"], [u.get("goal_undeclared") for u in _lu["inflight_loose"]]),
         (["entry e3: goal 'nope' is not declared in docs/goal-threads.md",
           "entry e4: goal 'older-nope' is not declared in docs/goal-threads.md"], ["nope", "older-nope"]))
    case("needs: a proposed name awaits the owner's pick",
         ([(n["kind"], n["source"], n["ref"], n["text"]) for n in needs_from_tree(_tn)],
          needs_from_tree(_CHECK_FEATURES.parse_features("# F\n## PRODUCT\n### only\nfor: O.\n")[0])),
         ([("decision", "tree", "picked", "a name awaiting your pick: `picked` — P.")], []))
    case("⛔ a duplicated goal slug is refused",
         "declared twice" in malformed(good.replace("## GOAL beta", "## GOAL alpha-one")), True)
    case("⛔ a duplicated thread in one goal is refused",
         "declared twice in goal" in malformed(good + "- bookkeeping · PR #20 · again\n"), True)
    case("⛔ a file with no goal at all is refused", "no `## GOAL" in malformed("# just prose\n"), True)
    case("⛔ EVERY bad line is named, not only the first",
         len(re.findall(r"^line \d+:", malformed(good.replace("- side ·", "- fixx ·") + "stray\n"),
                        re.M)), 2)
    case("a bad line names its LINE NUMBER",
         "line 8:" in malformed(good.replace("- side ·", "- fixx ·")), True)

    # ── the derived states ───────────────────────────────────────────────────────────────────
    def src(**kw):
        base = {"merged_by_pr": {20: "aaaa111"}, "merged_rows": [("aaaa111", 20, "x (backlog #10) (#20)")],
                "open": {21: {"number": 21, "title": "aside", "isDraft": True,
                              "mergeStateStatus": "CLEAN",
                              "statusCheckRollup": [{"conclusion": "SUCCESS"}]},
                         30: {"number": 30, "title": "work (backlog #11)", "isDraft": False,
                              "statusCheckRollup": []},
                         99: {"number": 99, "title": "old thing", "isDraft": False}},
                "all": {20: "MERGED", 21: "OPEN", 22: "CLOSED", 23: "MERGED"},
                "all_merge_sha": {23: "bbbb2222"}, "ledger": [], "ledger_problems": [],
                "head": "aaaa111", "repo": "o/r", "errors": {}, "fates_error": None,
                "fates": {n: None for n in range(1, 100)},   # rows 1-99 exist, none fated
                "closed_rows": set()}                        # …and none closed (backlog #515: steps read it)
        base.update(kw)
        return base

    def every_line(blocks):
        """Every line of a tree's blocks, the CONTENTS of each fold included (what the page holds, open or not)."""
        return [ln for bk in blocks for ln in (bk[1] if bk[0] == "pre" else every_line(bk[-1]))]

    # ── goal node tree Task 20 (spec §2.3, §3.3, §3.4, §3.5, §6 Q9) ───────────────────────────────────────────
    def _t20(f):
        """A case's value, or the exception it raised — a raise is that case's [FAIL], never the end of the run."""
        try:
            return f()
        except Exception as exc:  # noqa: BLE001 — reported as the case's got, so it cannot pass
            return f"raised {type(exc).__name__}: {exc}"
    _t20n = _CHECK_FEATURES.parse_features(
        "# F\n## PRODUCT\n### dev-speed\nfor: D.\nwas: dev-speed-first\n#### fast-ci\nfor: C.\n"
        "### token-usage\nfor: T.\nwas: token-usage-first\n### memory-recall\nfor: M.\n"
        "### quiet-one\nfor: Q.\nwas: hush\n### quiet-two\nfor: R.\n")[0]
    _lt = lambda rel, n, also=(), state="open": dict(
        {"key": f"{rel} · PR #{n}", "relation": rel, "refs": [["PR", n]], "state": state, "what": f"w{n}",
         "detail": f"PR #{n} {state}"}, **({"also": list(also)} if also else {}))
    _tg = lambda slug, *ts, **kw: dict({"slug": slug, "requests": [], "threads": list(ts)}, **kw)
    _ts = lambda *gs, **kw: dict({"at": "2026-11-28 10:00", "goals": list(gs), "undeclared": [], "inflight_loose": [],
                                  "cannot": [], "repo": "o/r"}, **kw)
    _sh1 = _ts(_tg("dev-speed", _lt("fix", 5, ("token-usage", "memory-recall"))), _tg("token-usage", _lt("side", 6)))
    _sh2 = _ts(_tg("dev-speed", _lt("fix", 5, ("memory-recall",))), _tg("token-usage", _lt("side", 6)))
    _heads = lambda s, nodes=None: [ln for ln in tree_lines(s, nodes=nodes)
                                    if ln.startswith(("GOAL ", "NODE ")) or "↔ shared" in ln or "PR #5 ·" in ln]
    case("also: one reference line under each other node",
         _t20(lambda: (_heads(_sh1), _heads(_sh2, _t20n), shared_refs(_sh1["goals"]),
          'href="/goal-tree#goal-dev-speed">dev-speed</a>' in render_tree_html(_sh1, ids=True),
          # a thread naming its OWN goal in `also` is not shared there; a second primary is named as itself
          shared_refs([_tg("g", _lt("fix", 1, ("g", "h"))), _tg("k", _lt("side", 2, ("h",)))]),
          [shared_line({"thread": _lt("side", 2), "primary": "k"}),
           shared_line({"thread": _lt("fix", 9, state="merged"), "primary": "g"})])),
         (["GOAL 1 · dev-speed", "   └─ ⏳ PR #5 · w5 — PR #5 open", "GOAL 2 · token-usage",
           "↔ shared · [fix] PR #5 · w5 — primary: dev-speed", "NODE · memory-recall",
           "↔ shared · [fix] PR #5 · w5 — primary: dev-speed"],
          ["GOAL 1 · dev-speed", "   └─ ⏳ PR #5 · w5 — PR #5 open", "GOAL 2 · token-usage", "NODE · memory-recall",
           "↔ shared · [fix] PR #5 · w5 — primary: dev-speed"],
          {"token-usage": [{"primary": "dev-speed", "thread": _sh1["goals"][0]["threads"][0]}],
           "memory-recall": [{"primary": "dev-speed", "thread": _sh1["goals"][0]["threads"][0]}]}, True,
          {"h": [{"thread": _lt("fix", 1, ("g", "h")), "primary": "g"}, {"thread": _lt("side", 2, ("h",)), "primary": "k"}]},
          ["↔ shared · [side] PR #2 · w2 — primary: k", "↔ shared · [fix] PR #9 · w9 — primary: g"]))
    _tot = lambda s, slug, nodes=None: next(b[6]["totals"] for b in tree_blocks(s, nodes=nodes)
                                            if b[0] == "goal" and b[2] == slug)
    case("also: adds nothing to that node's counts",
         _t20(lambda: (_tot(_sh1, "token-usage"), _tot(_sh2, "token-usage"), _tot(_ts(_tg("token-usage", _lt("side", 6))), "token-usage"),
          _tot(_sh1, "memory-recall"), _tot(_sh1, "dev-speed"))),
         ({"items": 1, "lines": 1}, {"items": 1, "lines": 1}, {"items": 1, "lines": 1}, {"items": 0, "lines": 0},
          {"items": 1, "lines": 1}))
    _two = _tg("g", _lt("fix", 5), _lt("side", 5), dict(_lt("fix", 7), refs=[["PR", 7], ["backlog", 7]]))
    _sub = _ts(_tg("dev-speed", _lt("fix", 5)), _tg("fast-ci", _lt("side", 5), _lt("fix", 8)))
    case("G7: a ref on two lines counts once",
         _t20(lambda: (goal_totals(_two), goal_totals(_tg("h", _lt("fix", 5), _lt("fix", 6))), _tot(_sub, "dev-speed", _t20n),
          _tot(_sub, "fast-ci", _t20n), _tot(_sub, "dev-speed"),
          goal_totals(_tg("a", _lt("fix", 5)), [_tg("b", _lt("side", 5)), _tg("c", _lt("fix", 8))]),
          goal_totals(_tg("a", _lt("fix", 5)), [_two]))),
         ({"items": 3, "lines": 3}, {"items": 2, "lines": 2}, {"items": 2, "lines": 3}, {"items": 2, "lines": 2},
          {"items": 1, "lines": 1}, {"items": 2, "lines": 3}, {"items": 3, "lines": 4}))
    _hold = _ts(_tg("dev-speed-first", _lt("fix", 3), _lt("side", 4)), _tg("token-usage", _lt("fix", 9)))
    _then = lambda s: [ln for ln in tree_lines(resolve_snapshot(s, _t20n)) if "then:" in ln]
    case("history: then: the old name, once",
         _t20(lambda: (_then(_hold), _then(_ts(_tg("dev-speed", _lt("fix", 3)), _tg("token-usage-first", _lt("fix", 9)))),
          _then(_ts(_tg("dev-speed", _lt("fix", 3)))),
          render_tree_html(resolve_snapshot(_hold, _t20n)).count("then:"))),
         (["GOAL 1 · dev-speed · then: `dev-speed-first`"], ["GOAL 2 · token-usage · then: `token-usage-first`"], [], 1))
    # r1 review M2: two LOGGED goals that resolve to one slug merge into ONE section. Two inputs: a node merged
    # from two former slugs (`was: m-a, m-b`), and a former slug logged beside the current one.
    _mn = _CHECK_FEATURES.parse_features("# F\n## PRODUCT\n### merged\nfor: M.\nwas: m-a, m-b\n### other\nfor: O.\n")[0]
    _rq_ = lambda w, q: {"when": w, "quote": q}
    _mg1 = _ts(_tg("m-a", _lt("fix", 31), requests=[_rq_("2026-11-02 09:00", "second")]),
               _tg("other", _lt("fix", 33)),
               _tg("m-b", _lt("side", 32), requests=[_rq_("2026-11-01 09:00", "first")]))
    _mg2 = _ts(_tg("merged", _lt("fix", 41)), _tg("m-b", _lt("side", 42)))
    _mview = lambda s: (lambda r: ([(g["slug"], [t["key"] for t in g["threads"]], [q["quote"] for q in g["requests"]],
                                     g.get("then")) for g in r["goals"]],
                                   render_tree_html(r, ids=True, nodes=_mn).count('id="goal-merged"'),
                                   [ln for ln in tree_lines(r, nodes=_mn) if ln.startswith("GOAL")]))(
        resolve_snapshot(s, _mn))
    case("history: two logged goals for one node merge into one section",
         _t20(lambda: (_mview(_mg1), _mview(_mg2))),
         (([("merged", ["fix · PR #31", "side · PR #32"], ["first", "second"], ["m-a", "m-b"]),
            ("other", ["fix · PR #33"], [], None)], 1,
           ['GOAL 1 · merged · then: `m-a`, `m-b` (2026-11-01 09:00) "first"', "GOAL 2 · other"]),
          ([("merged", ["fix · PR #41", "side · PR #42"], [], "m-b")], 1, ["GOAL 1 · merged · then: `m-b`"])))
    # r2 Codex M1: EVERY slug a logged snapshot names reads through `was:` — a thread's `also` too, not only the goal
    # slug. Two inputs: one thread shared with the former slug `old`; and two threads, one shared with `old` beside
    # `prim2`, one with the current `current`. Each: no `NODE · old` section, `current` not QUIET, ONE `id="goal-old"`.
    _wn = _CHECK_FEATURES.parse_features("# F\n## PRODUCT\n### current\nfor: C.\nwas: old\n### prim\nfor: P.\n"
                                         "### prim2\nfor: Q.\n### idle\nfor: I.\n")[0]
    _wa1 = _ts(_tg("prim", _lt("fix", 51, ("old",))))
    _wa2 = _ts(_tg("prim", _lt("fix", 52, ("old", "prim2")), _lt("side", 53, ("current",))))
    _wview = lambda s: (lambda r: ([ln for ln in tree_lines(r, nodes=_wn) if ln.startswith(("NODE", "QUIET", "↔"))],
                                   render_tree_html(r, ids=True, nodes=_wn).count('id="goal-old"'),
                                   [t.get("also") for g in r["goals"] for t in g["threads"]]))(resolve_snapshot(s, _wn))
    case("history: an also slug reads through was:",
         _t20(lambda: (_wview(_wa1), _wview(_wa2))),
         ((["NODE · current", "↔ shared · [fix] PR #51 · w51 — primary: prim",
            "QUIET — no thread, ledger entry or request: prim2 · idle"], 1, [["current"]]),
          (["NODE · current", "↔ shared · [fix] PR #52 · w52 — primary: prim",
            "↔ shared · [side] PR #53 · w53 — primary: prim", "NODE · prim2",
            "↔ shared · [fix] PR #52 · w52 — primary: prim", "QUIET — no thread, ledger entry or request: idle"], 1,
           [["current", "prim2"], ["current"]])))
    # ...and so do the PRIORITY order and each `done_open` slug (deduplicated in log order), at two snapshots
    _wp = lambda order, dn: resolve_snapshot(_ts(_tg("prim", _lt("fix", 54)),
                                                 priority={"date": "2026-11-12", "words": "w", "order": order},
                                                 done_open=[{"slug": d, "done": "x"} for d in dn]), _wn)
    case("history: priority order and done_open read through was:",
         _t20(lambda: [(r["priority"]["order"], [d["slug"] for d in r["done_open"]], agenda_lines(r)[:1])
                       for r in (_wp(["old", "prim"], ["old"]), _wp(["prim", "current", "old"], ["current", "old"]))]),
         [(["current", "prim"], ["current"], ['PRIORITY 2026-11-12 "w" · current > prim']),
          (["prim", "current"], ["current"], ['PRIORITY 2026-11-12 "w" · prim > current'])])
    # r2 Codex M2: two merged goals each holding `fix · PR #61` become ONE thread, carrying BOTH copies' compared
    # content — a change to the FIRST copy only, or to the SECOND only, is each a change (`changes`, `said_through`).
    _dc = lambda d1, d2, s2="open": _ts(_tg("m-a", dict(_lt("fix", 61), detail=d1)),
                                        _tg("m-b", dict(_lt("fix", 61, state=s2), detail=d2)))
    _dpre, _dp1, _dp2 = _dc("one", "two"), _dc("one changed", "two"), _dc("one", "two changed")
    _dr = lambda s: resolve_snapshot(s, _mn)
    case("history: one key in two merged goals is ONE thread, and a change to either copy is seen",
         _t20(lambda: ([(g["slug"], [t["key"] for t in g["threads"]]) for g in _dr(_dpre)["goals"]],
                       [ln for ln in tree_lines(_dr(_dpre), nodes=_mn) if "PR #61 ·" in ln],
                       _tot(_dr(_dpre), "merged", _mn),
                       changes(_dr(_dpre), _dr(_dp1)), changes(_dr(_dpre), _dr(_dp2)), changes(_dr(_dpre), _dr(_dpre)),
                       changes(_dr(_dpre), _dr(_dc("one", "two", s2="merged"))),
                       [said_through(_dpre, _mn) == said_through(x, _mn) for x in (_dp1, _dp2, _dpre)],
                       # the tree decides what a snapshot says: a former slug says the same as its node under `_mn`,
                       # and not under a tree that never named it
                       [said_through(_ts(_tg("m-a", _lt("fix", 61))), t_) == said_through(_ts(_tg("merged", _lt("fix", 61))), t_)
                        for t_ in (_mn, _t20n)])),
         ([("merged", ["fix · PR #61"])], ["   └─ ⏳ PR #61 · w61 — one | two"], {"items": 1, "lines": 1},
          ["[fix] PR #61: open → ⏳ open — one changed | two"], ["[fix] PR #61: open → ⏳ open — one | two changed"],
          [NO_READER_CHANGE], ["[fix] PR #61: open → ⏳ open — one | two"], [False, False, True], [True, False]))
    # r1 review N1: a parent with no goal of its own whose subtree carries a thread is not QUIET — it has its own
    # unnumbered section with the subtree's totals. Two inputs (one and two threads under its child `fast-ci`).
    _pq1 = _ts(_tg("fast-ci", _lt("fix", 2)))
    _pq2 = _ts(_tg("fast-ci", _lt("fix", 2), _lt("side", 3)), _tg("token-usage", _lt("fix", 4)))
    _pview = lambda s: ([ln for ln in tree_lines(s, nodes=_t20n) if ln.startswith(("QUIET", "NODE", "GOAL"))],
                        _tot(s, "dev-speed", _t20n),
                        render_tree_html(s, ids=True, nodes=_t20n).count('id="goal-dev-speed"'))
    case("a parent whose subtree has a thread is not quiet",
         _t20(lambda: (_pview(_pq1), _pview(_pq2))),
         ((["GOAL 1 · fast-ci", "NODE · dev-speed",
            "QUIET — no thread, ledger entry or request: token-usage · memory-recall · quiet-one · quiet-two"],
           {"items": 1, "lines": 1}, 1),
          (["GOAL 1 · fast-ci", "GOAL 2 · token-usage", "NODE · dev-speed",
            "QUIET — no thread, ledger entry or request: memory-recall · quiet-one · quiet-two"],
           {"items": 2, "lines": 2}, 1)))
    _quiet = lambda s, nodes=_t20n: [ln for ln in tree_lines(s, nodes=nodes) if ln.startswith("QUIET")]
    def _wpage(s, nodes):
        """The page `write_page` writes for `s`, or None when it wrote none."""
        with tempfile.TemporaryDirectory() as d:
            out = pathlib.Path(d) / "q.html"
            write_page(out, [s], "2026-11-28 10:05", composer=[sys.executable, "-c", "pass"], nodes=nodes)
            return out.read_text() if out.is_file() else None
    def _wq(nodes):
        """The QUIET paragraph `write_page` writes, given `nodes` — the page's own call site, not the renderer's."""
        page = _wpage(_sh1, nodes)
        # backlog #871: a missing page is red ON ITS OWN — never None, which `_wq(None)` expects
        if page is None:
            return "NO PAGE WRITTEN"
        # its own opening word: NEEDS YOU, higher on the page, has quiet lines too (backlog #902)
        if '<p class="quiet">QUIET' not in page:
            return None
        q = "QUIET" + page.split('<p class="quiet">QUIET', 1)[1].split("</p>", 1)[0]
        # each quiet name: (its text, its id, its two cross-view links) — then the line's text without the links
        named = [(html.unescape(m.group(2)), m.group(1),
                  re.findall(r'href="([^"]+)"', m.group(3).split('<span id="', 1)[0]))
                 for m in re.finditer(r'<span id="([^"]+)">([^<]*)</span>(.*?)(?=<span id="|$)', q, re.S)]
        return re.sub(r"<[^>]+>", "", re.sub(r' <span class="xviews">.*?</span>', "", q)), named
    _rq = lambda nodes: [ln for ln in render_text(_sh1, nodes=nodes).split("\n") if ln.startswith("QUIET")]
    _pq = lambda nodes: '<p class="quiet">QUIET' in render_page([_sh1], "2026-11-28 10:05", nodes=nodes)
    case("a quiet node is listed by name",
         _t20(lambda: (_quiet(_sh1), _quiet(_ts(_tg("quiet-one", _lt("fix", 2)), _tg("fast-ci"))), _quiet(_sh1, None),
                       _rq(_t20n), _rq(None), _pq(_t20n), _pq(None), _wq(_t20n), _wq(None))),
         (["QUIET — no thread, ledger entry or request: fast-ci · quiet-one · quiet-two"],
          ["QUIET — no thread, ledger entry or request: dev-speed · token-usage · memory-recall · quiet-two"], [],
          ["QUIET — no thread, ledger entry or request: fast-ci · quiet-one · quiet-two"], [], True, False,
          ("QUIET — no thread, ledger entry or request: fast-ci · quiet-one · quiet-two",
           [(q, f"goal-{q}", [f"/goals#goal-{q}", f"/features#goal-{q}"]) for q in ("fast-ci", "quiet-one", "quiet-two")]),
          None))
    # fix-816-902-goal-tree r2 X2-M2: the cases above find the line by its text; this one reads WHERE it stands
    # (the page's first tree is the LIVE one; the timeline's follow it)
    _order = lambda s: [a or b or c for a, b, c in re.findall(
        r'<section class="goal" id="([^"]+)">|(?<=<p class="quiet">)(QUIET)|(UNDECLARED)(?= — open PRs)',
        _wpage(dict(s, undeclared=[{"pr": 88, "title": "stray", "draft": False}]), _t20n)
        .split('<div class="tree">')[1])]
    case("the QUIET line stands after every goal section and before UNDECLARED, on the page `write_page` writes — two trees, "
         "ONE case",
         _t20(lambda: (_order(_sh1), _order(_ts(_tg("quiet-two", _lt("fix", 2)))))),
         (["goal-dev-speed", "goal-token-usage", "goal-memory-recall", "QUIET", "UNDECLARED"],
          ["goal-quiet-two", "QUIET", "UNDECLARED"]))
    _secs = lambda s, nodes=_t20n: re.findall(r'<section class="goal" id="([^"]+)">',
                                              render_tree_html(s, ids=True, nodes=nodes))
    case("ids: the section id is node_id",
         _t20(lambda: (_secs(_sh1), _secs(_ts(_tg("quiet-two", _lt("fix", 2)))), _secs(_sh1, None))),
         ([page_markup.node_id(x) for x in ("dev-speed", "token-usage", "memory-recall")], [page_markup.node_id("quiet-two")],
          [page_markup.node_id(x) for x in ("dev-speed", "token-usage", "memory-recall")]))

    def _home(page, i):
        """The section id whose `<section>` holds the element with id `i`, or None."""
        for chunk in page.split('<section class="goal" id="')[1:]:
            chunk = chunk.split("</section>", 1)[0]
            if f'id="{i}"' in chunk or chunk.startswith(f'{i}"'):
                return chunk.split('"', 1)[0]
        return None
    _p1 = lambda: render_tree_html(_sh1, ids=True, nodes=_t20n)
    case("ids: a former slug lands on its node",
         _t20(lambda: (_home(_p1(), "goal-dev-speed-first"), _home(_p1(), "goal-token-usage-first"),
          _p1().count('id="goal-dev-speed-first"'), 'id="goal-dev-speed-first"' in render_tree_html(_sh1, nodes=_t20n))),
         ("goal-dev-speed", "goal-token-usage", 1, False))
    _qids = lambda page: re.findall(r'id="([^"]+)"', page.split('<p class="quiet">QUIET', 1)[1].split("</p>", 1)[0]) \
        if '<p class="quiet">QUIET' in page else []
    case("ids: a quiet node has its id",
         _t20(lambda: (_qids(_p1()), _qids(render_tree_html(_ts(_tg("quiet-one", _lt("fix", 2))), ids=True, nodes=_t20n)),
          _home(render_tree_html(_ts(_tg("quiet-one", _lt("fix", 2))), ids=True, nodes=_t20n), "goal-hush"))),
         (["goal-fast-ci", "goal-quiet-one", "goal-hush", "goal-quiet-two"],
          ["goal-dev-speed", "goal-dev-speed-first", "goal-fast-ci", "goal-token-usage", "goal-token-usage-first",
           "goal-memory-recall", "goal-quiet-two"], "goal-quiet-one"))
    # Task 21 (spec §3.5, G8): each section's heading on the LIVE tree links the node's card on the other two
    # views, by `key_link("node", …)`; at two slugs, and the tree must parse. A past tree carries no node ids, so
    # it carries no links either. A QUIET node carries its two links too (r1 review C2): "a quiet node is listed by name".
    _xv = lambda h_, slug: [x for x in re.findall(r'<a [^>]*href="([^"]*)"', h_)
                            if x in (f"/goals#goal-{slug}", f"/features#goal-{slug}")]
    _h3 = lambda page: "".join(re.findall(r'<h3 class="goal-h">.*?</h3>', page, re.S))
    case("links: each heading links the other two views",
         _t20(lambda: ([_xv(_h3(_p1()), sl) for sl in ("dev-speed", "token-usage")],
                       page_markup.subset_problems(_p1()), _xv(render_tree_html(_sh1, nodes=_t20n), "dev-speed"))),
         ([[f"/goals#goal-{sl}", f"/features#goal-{sl}"] for sl in ("dev-speed", "token-usage")], [], []))
    # r1 review C3: the fixture words carry `&`, `<` and `"`, so the page must ESCAPE them and `--print` keep them RAW.
    _pr = ("2026-11-12", 'fixture & order: <alpha> then "beta"', ["dev-speed", "token-usage"])
    _prd = derive(parse_threads('## GOAL g\n> 2026-01-01 00:00 "q"\n- fix · PR #21 · a\n'), src(priority=_pr),
                  "2026-11-28 10:00")
    _prd2 = dict(_prd, priority={"date": "2026-11-13", "words": 'only "memory" <b>&</b>', "order": ["memory-recall"]})
    _pline = lambda page: html.unescape(re.sub(r"<[^>]+>", "", page.split('<p class="priority">', 1)[1]
                                               .split("</p>", 1)[0])) if '<p class="priority">' in page else None
    _plinks = lambda page: re.findall(r'href="([^"]+)"', page.split('<p class="priority">', 1)[1].split("</p>", 1)[0])
    case("agenda: PRIORITY leads, same words in print and page",
         _t20(lambda: (_prd["priority"], agenda_lines(_prd)[:1], agenda_lines(_prd2)[:1],
          _pline(render_page([_prd], "2026-11-28 10:05")) == agenda_lines(_prd)[0],
          _pline(agenda_html(dict(_prd2, agenda=None))) == agenda_lines(_prd2)[0],
          render_text(_prd).split("\n").count(agenda_lines(_prd)[0]), _plinks(agenda_html(_prd)),
          # escaped on the page (raw `<alpha>` would be a tag), raw in `--print`; at two snapshots
          [(esc_ in agenda_html(x), raw_.split(" ")[-1] in agenda_html(x), raw_ in render_text(x))
           for x, raw_, esc_ in ((_prd, 'fixture & order: <alpha> then "beta"',
                                  '&quot;fixture &amp; order: &lt;alpha&gt; then &quot;beta&quot;&quot;'),
                                 (_prd2, 'only "memory" <b>&</b>', '&quot;only &quot;memory&quot; &lt;b&gt;&amp;&lt;/b&gt;&quot;'))])),
         ({"date": "2026-11-12", "words": 'fixture & order: <alpha> then "beta"',
           "order": ["dev-speed", "token-usage"]},
          ['PRIORITY 2026-11-12 "fixture & order: <alpha> then "beta"" · dev-speed > token-usage'],
          ['PRIORITY 2026-11-13 "only "memory" <b>&</b>" · memory-recall'], True, True, 1,
          ["/goal-tree#goal-dev-speed", "/goal-tree#goal-token-usage"], [(True, False, True), (True, False, True)]))
    _nop = derive(parse_threads('## GOAL g\n> 2026-01-01 00:00 "q"\n- fix · PR #21 · a\n'), src(), "2026-11-28 10:00")
    case("agenda: no PRIORITY, no line",
         _t20(lambda: ("priority" in _nop, agenda_lines(_nop), agenda_lines(dict(_nop, agenda=None)), "PRIORITY" in render_text(_nop),
          '<p class="priority">' in agenda_html(dict(_nop, agenda=None)),
          render_text(_nop) == "\n".join(needs_lines(_nop) + [""] + tree_lines(_nop) + [""] + list(DW_LEGEND)))),
         (False, [], [], False, False, True))
    _dn = _CHECK_FEATURES.parse_features('# F\n## PRODUCT\n### g\nfor: G.\ndone: 2026-11-20 12:00 "finished"\n'
                                         '### h\nfor: H.\ndone: 2026-11-21 08:00 "also finished"\n')[0]
    _dd = derive(parse_threads('## GOAL g\n> 2026-01-01 00:00 "q"\n- fix · PR #21 · a\n'
                               '## GOAL h\n- fix · PR #20 · b\n'), src(nodes=_dn), "2026-11-28 10:00")
    case("agenda: a done node with an open thread is flagged",
         _t20(lambda: (_dd.get("done_open"), agenda_lines(_dd), [g["slug"] for g in _dd["goals"]],
          "⚠ g was marked done 2026-11-20 12:00 (declared · NOT VERIFIED), and a thread under it is open" in agenda_html(dict(_dd, agenda=None)),
          "done_open" in derive(parse_threads('## GOAL h\n- fix · PR #20 · b\n'), src(nodes=_dn), "2026-11-28 10:00"))),
         ([{"slug": "g", "done": "2026-11-20 12:00"}],
          ["⚠ g was marked done 2026-11-20 12:00 (declared · NOT VERIFIED), and a thread under it is open"], ["g", "h"],
          True, False))

    def one(t, s):
        return derive_thread(parse_threads('## GOAL g\n> 2026-01-01 00:00 "q"\n' + t)[0]["threads"][0], s)

    m = one("- fix · backlog #10, PR #20 · f\n", src())
    case("a PR in master's subjects is MERGED, with its SHA", (m["state"], m["detail"]),
         ("merged", "merged time unread · aaaa111"))
    o = one("- side · PR #21 · a\n", src())
    case("an open PR shows draft, mergeability and the checks summary",
         (o["state"], o["detail"]), ("open", "PR #21 open · draft · clean · 1 pass"))
    case("a closed PR is CLOSED, never open", one("- side · PR #22 · c\n", src())["state"], "closed")

    # ── backlog #505: a ledger entry declares its thread before master does ──────────────────────
    _g2 = parse_threads('## GOAL g\n> 2026-01-01 00:00 "q"\n- fix · backlog #10 · tracked\n'
                        '## GOAL h\n> 2026-01-01 00:00 "q"\n- side · PR #21 · aside\n')
    _e = {"id": "w505", "what": "build it", "goal": "g", "thread": "fix · PR #30 · in flight"}
    _lt = derive(_g2, src(ledger=[_e]), "T")
    _hung = [t for t in _lt["goals"][0]["threads"] if t["key"] == "fix · PR #30"]
    case("backlog #505: a ledger entry's thread hangs under ITS goal, in flight, saying it is not yet on master",
         (len(_hung), _hung[0]["state"] if _hung else None,
          "declared in the ledger (w505), not yet on master" in (_hung[0]["detail"] if _hung else ""),
          [u["pr"] for u in _lt["undeclared"]], _lt["inflight_loose"]),
         (1, "open", True, [99], []))
    case("backlog #505: the TRACKED file wins — a ledger thread sharing a ref with any declared thread is not added",
         [[t["key"] for t in g["threads"]] for g in ledger_threads(_g2, [dict(_e, thread="fix · PR #21 · dup")])[0]],
         [["fix · backlog #10"], ["side · PR #21"]])
    case("backlog #505: an unknown goal and a bad line are PROBLEMS on the page, never dropped",
         [x.split(" — ")[0] if "not read" in x else x for x in derive(_g2, src(ledger=[
             dict(_e, goal="nope"), dict(_e, id="w2", thread="fix · issue #3 · x")]), "T")["ledger_problems"]],
         ["entry w2: its thread is not read", "entry w505: goal 'nope' is not declared in docs/goal-threads.md"])
    _g1 = parse_threads('## GOAL g\n> 2026-01-01 00:00 "q"\n- fix · backlog #12 · other\n')
    case("backlog #505: the SAME entry is judged against the goals it is given — hung under one goal set, "
         "a problem under a set without its goal, and suppressed under a set that declares its ref",
         ([len(g["threads"]) for g in ledger_threads(_g1, [_e])[0]], ledger_threads(_g1[:0] + parse_threads(
             '## GOAL h\n> 2026-01-01 00:00 "q"\n- side · PR #9 · x\n'), [_e])[1],
          [len(g["threads"]) for g in ledger_threads(parse_threads(
              '## GOAL g\n> 2026-01-01 00:00 "q"\n- side · PR #30 · tracked\n'), [_e])[0]]),
         ([2], ["entry w505: goal 'g' is not declared in docs/goal-threads.md"], [1]))
    _gh = parse_threads('## GOAL g\n> 2026-01-01 00:00 "q"\n## GOAL h\n> 2026-01-01 00:00 "q"\n')
    _two = ledger_threads(_gh, [_e, dict(_e, id="w9", goal="h", thread="side · PR #30 · again")])
    case("backlog #505: two ledger entries hanging the same ref — the FIRST wins, the second is a named problem "
         "(r1 Codex M1)", ([[t["key"] for t in g["threads"]] for g in _two[0]], _two[1]),
         ([["fix · PR #30"], []], ["entry w9: its thread's refs are already hung by entry w505 — the id that sorts first wins"]))
    _pre = derive(_g2, src(ledger=[_e]), "T1")
    _post = derive(parse_threads('## GOAL g\n> 2026-01-01 00:00 "q"\n- fix · backlog #10 · tracked\n'
                                 '## GOAL h\n> 2026-01-01 00:00 "q"\n- side · PR #21 · aside\n'
                                 '- side · backlog #11, PR #30 · tracked now\n'), src(ledger=[_e]), "T2")
    _ch = changes(_pre, _post)
    case("backlog #505: the MERGE hand-off is one 'declared on master' line, never a false added + removed, even "
         "when its key and goal changed (r1 Codex M2)",
         ([l.split(":")[0] for l in _ch if "PR #30" in l], any(l.startswith(("added", "removed")) for l in _ch)),
         (["declared on master"], False))
    _a0 = derive(parse_threads('## GOAL g\n> 2026-01-01 00:00 "q"\n- fix · backlog #10 · tracked\n'), src(), "T1")
    _a1 = derive(parse_threads('## GOAL g\n> 2026-01-01 00:00 "q"\n- fix · backlog #10 · tracked\n'
                               '- fix · PR #20 · new: with a colon\n'), src(), "T2")
    case("timeline story, from the REAL producer: an added thread is named by its key alone, never its state or "
         "detail (r2 P2)", story(changes(_a0, _a1)), "Landed PR #20.")   # the fixture's PR #20 is merged
    case("timeline story, from the REAL producer: a hand-off names its ref alone, never the ledger note (r1 P2)",
         story([l for l in _ch if l.startswith("declared on master: ")]), "Declared on master: backlog #11, PR #30.")
    _w1, _w2 = dict(_e, id="b-first"), dict(_e, id="a-second", goal="h", thread="side · PR #30 · again")
    case("backlog #505: the winner of a shared ref is the id that sorts first, whatever the FILE order — a re-add "
         "moves an entry to the end and must not move the thread (r2 Codex M1)",
         [[[t["key"] for t in g["threads"]] for g in ledger_threads(_gh, L)[0]] for L in ([_w1, _w2], [_w2, _w1])],
         [[[], ["side · PR #30"]]] * 2)
    _lp = derive(_g2, src(ledger=[dict(_e, thread="fix · backlog #12, PR #30 · x")]), "T1")
    _sib = derive(parse_threads('## GOAL g\n> 2026-01-01 00:00 "q"\n- fix · backlog #10 · tracked\n'
                                '- side · backlog #12, PR #99 · sibling\n- fix · backlog #11, PR #30 · successor\n'
                                '## GOAL h\n> 2026-01-01 00:00 "q"\n- side · PR #21 · aside\n'), src(), "T2")
    _lone = derive(parse_threads('## GOAL g\n> 2026-01-01 00:00 "q"\n- fix · backlog #10 · tracked\n'
                                 '- side · backlog #12, PR #99 · sibling\n'
                                 '## GOAL h\n> 2026-01-01 00:00 "q"\n- side · PR #21 · aside\n'), src(), "T2")
    case("backlog #505: the hand-off pairs on the ledger thread's PR — a sibling sharing only a backlog row is NOT its "
         "successor, and a ledger thread with no successor is still REMOVED (r2 Codex M2)",
         ([l.split(":")[0] for l in changes(_lp, _sib) if "declared on master" in l],
          [l.split(":")[0] for l in changes(_lp, _lone) if l.startswith(("declared", "removed"))]),
         (["declared on master"], ["removed [fix] backlog #12, PR #30"]))
    case("backlog #505: a ledger problem appearing and clearing is on the timeline, never 'no change' (r2 Codex L1)",
         [[l.split(":")[0] for l in changes(x, y) if "ledger problem" in l] for x, y in (
             (_pre, derive(_g2, src(ledger=[_e, dict(_e, id="w3", goal="nope")]), "T2")),
             (derive(_g2, src(ledger=[_e, dict(_e, id="w3", goal="nope")]), "T2"), _pre))],
         [["ledger problem, new"], ["ledger problem, cleared"]])
    case("backlog #505: a ledger thread associates by its STRUCTURED refs, never a number in its prose (r1 Codex M3)",
         _ledger_refs({"id": "x", "what": "w", "thread": "fix · PR #30 · depends on PR #777"}), {("PR", 30)})
    # ⛔ PR #558 r1 E: a ledger entry matches a thread by (KIND, number) — `PR #40` is not `backlog #40` — and a bare
    # `#N` in prose, or an id's `-N`, names nothing. Three DISTINCT entries in ONE case, each with one right home.
    _ge = parse_threads('## GOAL g\n> 2026-01-01 00:00 "q"\n- fix · backlog #40, PR #20 · the row\n'
                        '- side · PR #40 · the pr\n- side · PR #41 · other\n')
    _gl = derive(_ge, src(ledger=[
        {"id": "ask-40", "what": "pr work, see #41", "goal": "g", "thread": "side · PR #40 · the pr"},
        {"id": "row-41", "what": "row work", "goal": "g", "thread": "fix · backlog #40 · x"},
        {"id": "z", "what": "CI on PR #41"}]), "T")
    case("⛔ PR #558 r1 E: ledger PR #N attaches to PR #N, never to backlog #N; bare #N and an id's -N name nothing",
         {t["key"]: t["detail"].split(" · in flight: ", 1)[1] if " · in flight: " in t["detail"] else None
          for t in _gl["goals"][0]["threads"]},
         {"fix · backlog #40, PR #20": "row work", "side · PR #40": "pr work, see #41", "side · PR #41": "CI on PR #41"})
    case("...an entry naming only a bare #N is IN FLIGHT UNDER NO GOAL, never hung on a thread with that number",
         derive(_ge, src(ledger=[{"id": "w-40", "what": "review of #40"}]), "T")["inflight_loose"],
         [{"id": "w-40", "what": "review of #40"}])
    case("backlog #505: parse_thread_line reads ONE line — a thread, a bad relation, bad refs, no separators",
         [(t and t["key"], bad and bad.split(" ")[0]) for t, bad in (
             parse_thread_line("- side · PR #7 · x"), parse_thread_line("- fixx · PR #7 · x"),
             parse_thread_line("- fix · issue #7 · x"), parse_thread_line("- just words"))],
         [("side · PR #7", None), (None, "relation"), (None, "refs"), (None, "a")])
    case("backlog #505: an entry with no goal or thread hangs nothing (the ledger's ordinary entries)",
         ledger_threads(_g2, [{"id": "x", "what": "PR #30"}]) == (_g2, []), True)
    # ── backlog #514 (d): an entry no ref places is placed by its OWN `goal` field (measured 11-14: 4 of 12 entries
    # naming a goal showed IN FLIGHT, UNDER NO GOAL). Each world is built here; `_g2` declares goals g and h.
    _pl = derive(_g2, src(ledger=[{"id": "p1", "what": "pacing work", "goal": "h"},
                                  {"id": "p2", "what": "memory audit", "goal": "g"}]), "2026-01-02 00:00")
    case("⭐ backlog #514 (d): an entry matching no thread's ref is placed under the DECLARED goal its `goal` names — "
         "two entries, two goals, in ONE case — never under no goal, and a goal-only entry is no ledger problem",
         ([g.get("placed") or [] for g in _pl["goals"]], _pl["inflight_loose"], _pl["ledger_problems"]),
         ([[{"id": "p2", "what": "memory audit", "parked": False}],
           [{"id": "p1", "what": "pacing work", "parked": False}]], [], []))
    _pt = derive(_g2, src(ledger=[{"id": "p3", "what": "w", "goal": "g", "thread": "side · 5h pacing"}]), "T")
    case("backlog #514 (d): a goal with an UNREADABLE thread is still placed under the goal, and the bad thread is "
         "still a named problem (never dropped)",
         ([len(g.get("placed") or []) for g in _pt["goals"]], _pt["inflight_loose"],
          [p.split(" — ")[0] for p in _pt["ledger_problems"]]),
         ([1, 0], [], ["entry p3: its thread is not read"]))
    _pu = derive(_g2, src(ledger=[{"id": "p4", "what": "w", "goal": "nope"}]), "T")
    case("⛔ backlog #514 (d): a `goal` naming NO declared goal is never guessed — the entry stays IN FLIGHT, UNDER NO "
         "GOAL, flagged on its line and named as a ledger problem",
         ([g.get("placed") or [] for g in _pu["goals"]], _pu["inflight_loose"], _pu["ledger_problems"]),
         ([[], []], [{"id": "p4", "what": "w", "goal_undeclared": "nope"}],
          ["entry p4: goal 'nope' is not declared in docs/goal-threads.md"]))
    case("backlog #514 (d): ...and the printed tree says so on the entry's own line",
         any("p4 · w" in l and "goal 'nope' is not declared" in l for l in render_text(_pu).splitlines()), True)
    _pr = derive(_g2, src(ledger=[{"id": "p5", "what": "CI on PR #21", "goal": "g"}]), "T")
    case("backlog #514 (d): a REF match wins over the `goal` field — the entry hangs on the thread naming PR #21 "
         "(goal h), and is not placed under g",
         ([g.get("placed") or [] for g in _pr["goals"]],
          ["in flight: CI on PR #21" in t["detail"] for g in _pr["goals"] for t in g["threads"]]),
         ([[], []], [False, True]))
    _pw = derive(_g2, src(ledger=[{"id": "p6", "what": "WAITS-ON-OWNER: pick A or B", "goal": "g"},
                                  {"id": "p7", "what": "PARKED by the owner until later", "goal": "g"}]), "T")
    case("backlog #514 (d): an owner-wait with a goal stays a NEED (placed nowhere); a PARKED one is placed under its "
         "goal marked parked, not in the no-goal parked list",
         ([g.get("placed") or [] for g in _pw["goals"]], _pw["inflight_loose"], _pw["parked_loose"]),
         ([[{"id": "p7", "what": "PARKED by the owner until later", "parked": True}], []], [], []))
    _pl_txt = render_text(_pl).splitlines()
    # a missing goal line is a RED case, never a StopIteration that hides every [FAIL] line (mutation sweep, 11-14)
    _h_at = next((i for i, l in enumerate(_pl_txt) if l.startswith("GOAL ") and "· h " in l + " "), None)
    case("⭐ backlog #514 (d): the printed tree draws a placed entry INSIDE its goal's block, says it was placed by its "
         "goal field, and prints no IN FLIGHT, UNDER NO GOAL section",
         (_h_at is not None and any("p1 · pacing work" in l and "by its goal field" in l
              for l in _pl_txt[_h_at:next((i for i, l in enumerate(_pl_txt) if i > _h_at and not l.strip()), None)]),
          any("UNDER NO GOAL" in l for l in _pl_txt)), (True, False))
    case("backlog #514 (d): the page draws it too (one block structure)", ("p1 · pacing work" in render_tree_html(_pl), "by its goal field" in render_tree_html(_pl)), (True, True))
    case("backlog #514 (d): a PARKED placed entry is drawn as parked under its goal",
         any("p7" in l and "parked" in l for l in render_text(_pw).splitlines()), True)
    _pf = derive(parse_threads('## GOAL g\n> 2026-01-01 00:00 "q"\n- fix · PR #20 · long merged\n'),
                 src(ledger=[{"id": "p8", "what": "w", "goal": "g"}],
                     merged_at={"aaaa111": "2026-01-01 00:00"}), "2026-03-01 00:00")
    case("backlog #514 (d): a goal whose threads are all OLDER does not fold away a placed entry — it is current work",
         [b[4] for b in tree_blocks(_pf) if b[0] == "goal"], [None])
    _pd = agenda_digest(derive(_g2, src(ledger=[{"id": "p1", "what": "pacing work", "goal": "h", "waits": "PR #123"},
                                                {"id": "p2", "what": "memory audit", "goal": "g"},
                                                {"id": "p7", "what": "PARKED by the owner until later", "goal": "g"},
                                                {"id": "q1", "what": "loose work", "waits": "the weekly reset"}]),
                               "2026-01-02 00:00"), {"steps": [], "at": "2026-01-02 00:00"})
    case("⭐ backlog #514 (d) + r1: the agenda's NOW lists a placed entry under its goal's head, never 'no goal', with "
         "the wait its ledger entry DECLARES (or none recorded) — and a loose entry's declared wait too; a parked one is "
         "not listed",
         sorted((x["label"], x["goal"], x["waits"]) for x in _pd["now"] if x["label"][0] in "pq"),
         [("p1", "GOAL 2 · h", "PR #123"), ("p2", "GOAL 1 · g", None), ("q1", "no goal", "the weekly reset")])
    case("backlog #514 r1: ...and the page says the declared wait, not 'not recorded', for the placed entry",
         '<span class="waits">waits for: <a href="https://github.com/o/r/pull/123">PR #123</a> (declared · NOT VERIFIED)</span>' in agenda_html(
             dict(derive(_g2, src(ledger=[{"id": "p1", "what": "pacing work", "goal": "h", "waits": "PR #123"}]),
                         "2026-01-02 00:00"),
                  agenda={"id": 1, "at": "2026-01-02 00:00", "window": "w", "change_if": None, "steps": [
                      {"n": 1, "when": "today", "text": "restart", "detail": "d", "state": FREE, "refs": []}]})), True)
    # r1 Claude F4: a goal-only entry whose ref hangs it under ANOTHER goal — the ref wins, the disagreement is named
    _pg = derive(_g2, src(ledger=[{"id": "x1", "what": "fold r2; unblocks PR #21", "goal": "g"},
                                  {"id": "x2", "what": "more on PR #21", "goal": "h"}]), "T")
    case("backlog #514 r1 (Claude F4): a goal-only entry whose refs place it under ANOTHER goal is a ledger problem; "
         "one whose refs agree with its goal is not — two entries, ONE case",
         _pg["ledger_problems"],
         ["entry x1: declares goal 'g' but its refs place it under h — the ref match wins; fix the goal or the refs"])
    # r1 Claude F6: the flag quotes the goal VERBATIM — `' g'` is not the declared `g`
    case("backlog #514 r1 (Claude F6): the entry's own line quotes an undeclared goal verbatim (' g', never g)",
         [l for l in render_text(derive(_g2, src(ledger=[{"id": "p9", "what": "w", "goal": " g"}]), "T")).splitlines()
          if "p9 · w" in l], ["└─ p9 · w · ⚠ its goal ' g' is not declared in docs/goal-threads.md · NOT VERIFIED — hand-written, age NOT READ, nothing checks it"])
    # r1 Claude F5 / Codex MINOR: what the timeline says when a placed entry's place changes
    _g9 = parse_threads('## GOAL g\n> 2026-01-01 00:00 "q"\n- fix · backlog #10 · tracked\n'
                        '## GOAL h\n> 2026-01-01 00:00 "q"\n- side · PR #21 · aside\n')
    _g9b = parse_threads('## GOAL g\n> 2026-01-01 00:00 "q"\n- fix · backlog #10 · tracked\n- fix · PR #9 · work\n'
                         '## GOAL h\n> 2026-01-01 00:00 "q"\n- side · PR #21 · aside\n')
    _job = {"id": "job", "what": "work PR #9", "goal": "g"}
    _c_pre = derive(_g9, src(ledger=[_job]), "T1")
    case("⭐ backlog #514 r1 (Claude F5a): a placed entry that a newly declared thread now names is 'now on thread', "
         "never 'no longer in flight'; an entry that really left the ledger is — two inputs, ONE case",
         ([l for l in changes(_c_pre, derive(_g9b, src(ledger=[_job]), "T2")) if "job" in l],
          [l for l in changes(_c_pre, derive(_g9, src(ledger=[]), "T2")) if "job" in l]),
         (["in flight, now on thread [fix] PR #9: job"], ["no longer in flight: job"]))
    _c_run = derive(_g2, src(ledger=[{"id": "pk", "what": "memory audit", "goal": "g"}]), "T1")
    _c_park = derive(_g2, src(ledger=[{"id": "pk", "what": "memory audit", "goal": "g", "kind": "owner-wait"}]), "T2")
    case("backlog #514 r1 (Claude F5b): parking a placed entry, and unparking it, is a timeline line each way — never "
         "'no change a reader would see'",
         (changes(_c_run, _c_park), changes(_c_park, _c_run)),
         (["parked under goal g: pk"], ["unparked, in flight under goal g: pk"]))
    # backlog #514 r2 (Codex MAJOR): a ledger entry's `waits` reaches the agenda when the entry hangs on a THREAD — the
    # thread the ledger itself supplies, and a tracked thread its refs name — and a thread line's own `· waits on X`
    # never hides it: BOTH are shown, the thread line's first. Three worlds, ONE case.
    _ag0 = {"steps": [], "at": "2026-01-02 00:00"}
    _rw = lambda goals, ledger: sorted((x["label"], x["running"], x["waits"]) for x in agenda_now_items(
        agenda_digest(derive(goals, src(ledger=ledger), "2026-01-02 00:00"), _ag0)) if x["label"].startswith("PR #21"))
    _g21 = parse_threads('## GOAL g\n> 2026-01-01 00:00 "q"\n- fix · PR #21 · work\n')
    _g21w = parse_threads('## GOAL g\n> 2026-01-01 00:00 "q"\n- fix · PR #21 · work · waits on the owner\n')
    case("⭐ backlog #514 r2 (Codex MAJOR): a thread-hung entry's declared wait holds its thread as OWED — on a ledger "
         "thread, on a tracked thread its refs name, and beside the thread line's own wait (both shown, line first)",
         (_rw(parse_threads('## GOAL g\n> 2026-01-01 00:00 "q"\n- fix · backlog #10 · tracked\n'),
              [{"id": "w", "what": "work done", "goal": "g", "thread": "fix · PR #21 · work", "waits": "PR #77"}]),
          _rw(_g21, [{"id": "w", "what": "work on PR #21", "goal": "g", "waits": "PR #77"}]),
          _rw(_g21w, [{"id": "w", "what": "work on PR #21", "goal": "g", "waits": "PR #77"}]),
          _rw(_g21, [{"id": "w", "what": "work on PR #21", "goal": "g"}])),
         ([("PR #21", False, "PR #77")], [("PR #21", False, "PR #77")], [("PR #21", False, "the owner; PR #77")],
          [("PR #21", True, None)]))
    case("backlog #514 r2: …and the tree's leaf names the entry's wait and whose it is",
         "waits on PR #77 (ledger entry w · declared · NOT VERIFIED)" in derive(_g21, src(ledger=[{"id": "w", "what": "work on PR #21",
                                                                          "waits": "PR #77"}]), "T")["goals"][0]["threads"][0]["detail"],
         True)
    case("⭐ backlog #514 r2: two items joined into one keep BOTH distinct waits, never only the first",
         [x["waits"] for x in agenda_now_items({"now": [
             {"label": "a", "goal": "g1", "what": "", "running": False, "waits": "w1", "prs": [21]},
             {"label": "a", "goal": "g2", "what": "", "running": False, "waits": "w2", "prs": [21]},
             {"label": "a", "goal": "g3", "what": "", "running": False, "waits": "w1", "prs": [21]}]})],
         ["w1; w2"])
    # backlog #514 r2 (Codex MINOR 1): the handoff is matched by the entry's ID, never by its `what` inside other text
    _ga = {"id": "a", "what": "audit", "goal": "g"}
    _gb = {"id": "b", "what": "audit PR #9", "goal": "g"}
    case("⭐ backlog #514 r2 (Codex MINOR 1): an entry removed beside another whose text CONTAINS its text is 'no longer "
         "in flight', never handed to that one's thread; a real handoff still is — two inputs, ONE case",
         ([l for l in changes(derive(_g9b, src(ledger=[_ga, _gb]), "T1"), derive(_g9b, src(ledger=[_gb]), "T2"))
           if l.endswith(": a")],
          [l for l in changes(_c_pre, derive(_g9b, src(ledger=[_job]), "T2")) if "job" in l]),
         (["no longer in flight: a"], ["in flight, now on thread [fix] PR #9: job"]))
    # backlog #514 r2 (Codex MINOR 2): an entry handed to a thread PARKED is reported parked there
    _pa = {"id": "a", "what": "review PR #9", "goal": "g"}
    _pa_pk = {"id": "a", "what": "PARKED review PR #9", "goal": "g", "kind": "owner-wait"}
    case("⭐ backlog #514 r2 (Codex MINOR 2): a placed entry handed to a thread while PARKED is 'parked, now on thread', "
         "an unparked one 'in flight' — two inputs, ONE case",
         ([l for l in changes(derive(_g9, src(ledger=[_pa]), "T1"), derive(_g9b, src(ledger=[_pa_pk]), "T2"))
           if l.endswith(": a")],
          [l for l in changes(derive(_g9, src(ledger=[_pa]), "T1"), derive(_g9b, src(ledger=[_pa]), "T2"))
           if l.endswith(": a")]),
         (["parked, now on thread [fix] PR #9: a"], ["in flight, now on thread [fix] PR #9: a"]))
    case("backlog #514 r2: the timeline's one-sentence story counts parking, unparking and a parked handoff as in-flight "
         "work, never '1 change(s)'",
         [story([l]) for l in ("parked under goal g: pk", "unparked, in flight under goal g: pk",
                               "parked, now on thread [fix] PR #9: a")],
         ["In-flight work changed."] * 3)
    _ploose = derive(_g2, src(ledger=[{"id": "p1", "what": "pacing work"}]), "T1")
    case("backlog #514 (d): an entry moving from no goal to its goal is ONE timeline line, never 'no longer in flight'",
         [l for l in changes(_ploose, _pl) if "p1" in l], ["in flight, placed under goal h by its goal field: p1"])
    case("a PR merged off master's log says so, with gh's SHA",
         one("- side · PR #23 · c\n", src())["detail"], "merged time unread · bbbb2222 — not on master's log")
    case("a PR gh did not list is NOT FOUND, never a guess",
         one("- side · PR #77 · c\n", src())["state"], "notfound")
    case("a backlog-only thread finds its merge by the subject tail",
         one("- fix · backlog #10 · f\n", src(open={}))["detail"], "merged time unread · aaaa111 via PR #20")
    case("a backlog-only thread finds an OPEN PR by its title",
         one("- fix · backlog #11 · f\n", src())["detail"], "PR #30 open · NO CHECKS")
    case("a backlog-only thread nothing names is NEXT",
         one("- fix · backlog #12 · f\n", src())["state"], "next")
    case("⛔ the subject tail must be the backlog row itself — #100 is not #10",
         one("- fix · backlog #10 · f\n",
             src(open={}, merged_rows=[("cccc", 5, "y (backlog #100) (#5)")]))["state"], "next")
    b = one("- fix · backlog #12 · f · waits on the owner\n", src())
    case("a declared wait on an unstarted thread is BLOCKED, and says it is declared",
         (b["state"], b["detail"].endswith("waits on the owner (declared · NOT VERIFIED)")), ("blocked", True))
    case("⛔ a declared wait never overrides a derived MERGED",
         one("- fix · PR #20 · f · waits on the owner\n", src())["state"], "merged")
    # PR #558 r1 E: the entry names its row by KIND (`backlog #12`); an id's `-12` alone names nothing
    led = [{"id": "build-12", "what": "subagent building backlog #12"}]
    fl = one("- fix · backlog #12 · f\n", src(ledger=led))
    case("a ledger entry naming the row makes an unstarted thread IN FLIGHT",
         (fl["state"], fl["detail"]), ("inflight", "no PR names it yet · in flight: subagent building backlog #12"))
    case("a ledger entry naming '#N' in its text attaches too",
         one("- side · PR #21 · a\n", src(ledger=[{"id": "x", "what": "CI on PR #21"}]))["detail"]
         .endswith("in flight: CI on PR #21"), True)
    case("...and an OPEN PR stays open — in flight is a note, not a downgrade",
         [(r["state"], "in flight: merging PR #21" in r["detail"]) for r in
          [one("- side · PR #21 · a\n", src(ledger=[{"id": "merge-21", "what": "merging PR #21"}]))]][0],
         ("open", True))   # PR #558 r1 E: the entry names PR #21 by kind, so it ATTACHES — and still downgrades nothing
    gh_down = src(errors={"gh": "gh pr list: exited 1: no network"}, open={}, all={})
    case("⛔ gh down: an unmerged PR leaf says CANNOT RUN, never a guessed state",
         one("- side · PR #21 · a\n", gh_down)["state"], "cannot")
    case("...while a PR master's own log shows merged is still MERGED (git answered)",
         one("- fix · PR #20 · a\n", gh_down)["state"], "merged")
    case("⛔ git down: a backlog-only leaf says CANNOT RUN",
         one("- fix · backlog #12 · f\n", src(errors={"merged": "git fetch exited 128"},
                                               merged_by_pr=None))["state"], "cannot")
    case("several PRs: merged only when ALL are, else the worst state",
         one("- fix · PR #20, PR #21 · f\n", src())["state"], "open")

    # ── backlog #484: a fate MARKER in a backlog row's Status cell beats the merge ──────────────────────
    def worded(item, status):
        """backlog #471 Task 5: the fixture's Status cell with the status word its legacy reading meant (`done` for a
        row today's rule reads closed, else `open`), so the fate cases below read their marker from the PROSE after
        the word, as the real migrated file has it. A cell that already leads with a word is kept."""
        if (status.split() or [""])[0] in _BS.STATUSES:
            return status
        closed = _sibling("gen-backlog-page").status_closed(status, "done" if item.lstrip().startswith("✅") else "none")
        return ("done " if closed else "open ") + status

    def bl(*rows, testing=""):
        return ("# B\n\n## Items\n\n| # | Item | Touches | Size | Bundle | Status |\n|---|---|---|---|---|---|\n"
                + "".join(f"| {n} | {item} | x | S | (t) | {worded(item, status)} |\n" for n, item, status in rows)
                + (f"\n## Found during testing\n\n| # | Item | Status |\n|---|---|---|\n{testing}" if testing else ""))

    def fated_line(text):
        fates, problems = row_fates(text)
        snap = derive(parse_threads('## GOAL g\n> 2026-01-01 00:00 "q"\n- fix · backlog #10, PR #20 · f\n'),
                      src(fates=fates), "t")
        # backlog #497: a ✖ leaf is folded into `older`, so read every leaf, folded or not, without its fold tag.
        return [ln.split("└─ ")[-1].replace("[fix] ", "") for ln in every_line(tree_blocks(snap))
                if "backlog #10" in ln], problems

    def lead(status):
        """The rendered leaf for `backlog #10, PR #20` (PR #20 merged) whose row 10 has this Status cell."""
        return fated_line(bl((10, "**T**", status)))[0][0].split(" — ", 1)[1]

    # Row 484's REAL Status cell at this fold — the cell an any-word read printed ✖ withdrawn (r1 H1).
    ROW_484 = ("✅ **FIXED 2026-11-02, PR #480** — the leaf's state is DERIVED from the row's Status cell (no second "
               "declaration): `SUPERSEDED by backlog #M` prints ✖ superseded → backlog #M, `WITHDRAWN` prints ✖ "
               "withdrawn, both beating the merge; an unread backlog is CANNOT RUN. Backlog #405's leaf now prints ✖.")
    case("⛔ backlog #484: a LEADING SUPERSEDED marker whose PR merged prints ✖ and ITS forward pointer (two M)",
         [fated_line(bl((10, "**Early stop**", f"✅ **SUPERSEDED by backlog #{m} (2026-11-02)** — moved")))
          for m in (481, 37)],
         [([f"✖ backlog #10, PR #20 · f — superseded → backlog #{m} · merged time unread · aaaa111"], []) for m in (481, 37)])
    case("backlog #484: several forward pointers in the marker are all printed, each as a backlog ref",
         [lead(f"✅ **SUPERSEDED by backlog {p} (2026-11-02)**") for p in ("#328/#329", "#40, #41 and #42")],
         ["superseded → backlog #328, backlog #329 · merged time unread · aaaa111",
          "superseded → backlog #40, backlog #41, backlog #42 · merged time unread · aaaa111"])
    case("⛔ backlog #484: a leading marker WITHOUT a pointer prints a bare `superseded` — a ref outside it is not read",
         [lead(s) for s in ("✅ **SUPERSEDED 2026-11-02** — goal moved to backlog #481", "**SUPERSEDED**")],
         ["superseded · merged time unread · aaaa111"] * 2)
    case("⛔ backlog #484: a leading WITHDRAWN marker prints ✖ withdrawn (glyph, and `(was X)`)",
         [fated_line(bl((10, "**Dropped**", s), (11, "**Other**", "OPEN")))
          for s in ("✖ **WITHDRAWN 2026-11-02** — refuted", "✅ (was 🟠) **WITHDRAWN**")],
         [(["✖ backlog #10, PR #20 · f — withdrawn · merged time unread · aaaa111"], [])] * 2)
    case("⛔ backlog #484 (r1 H1): the word in the cell's PROSE is not a fate — row 484's own cell, and a negation",
         [lead(s) for s in (ROW_484, "🟠 **OPEN** — a **WITHDRAWN** row prints ✖; this one is NOT WITHDRAWN")],
         ["merged time unread · aaaa111"] * 2)
    case("⛔ backlog #484 (r1 M1): the audit's APPENDED dated marker is read (rows 124 and 189's shapes)",
         [lead(s) for s in ("pending — found 2026-09-15 by PR #295 r5 ✅ **SUPERSEDED 2026-10-26 (audit)** — gone",
                            "🟡 **OPEN — filed 2026-09-26.** Remains: x. ✅ **SUPERSEDED 2026-10-26 (audit)** — y")],
         ["superseded · merged time unread · aaaa111"] * 2)
    case("backlog #484: a marker after `Previously: `, or inside a code span, is history or quotation — not read",
         [lead(s) for s in ("🟠 **OPEN** — reopened. Previously: ✅ **SUPERSEDED by backlog #12**",
                            "✅ **FIXED** — a cell like `✅ **SUPERSEDED by backlog #12**` prints ✖")],
         ["merged time unread · aaaa111"] * 2)
    case("⛔ backlog #484 (r2 X1): the cell is CUT at its first `Previously:` — prose, spaces, several markers",
         [lead(s) for s in ("🟠 **OPEN** — reopened. Previously: pending — ✅ **SUPERSEDED by backlog #12**",
                            "🟠 **OPEN** — reopened. Previously:   ✅ **SUPERSEDED by backlog #12**",
                            "🟠 **OPEN**. Previously: ✖ **WITHDRAWN 2026-10-01** — then ✅ **SUPERSEDED by backlog "
                            "#12** — x",
                            "🟠 **OPEN**. Previously: ✅ **SUPERSEDED by backlog #12**. Previously: pending")],
         ["merged time unread · aaaa111"] * 4)
    case("backlog #484 (r2 X1) adjacent: a marker BEFORE `Previously:` is still read",
         lead("pending — ✅ **SUPERSEDED by backlog #12** — Previously: 🟠 **OPEN**"),
         "superseded → backlog #12 · merged time unread · aaaa111")
    case("⛔ backlog #484 (r2 X2): a code span of N backticks closes only on N — double, triple, an inner backtick",
         [lead(s) for s in ("✅ **FIXED** — use ``✅ **SUPERSEDED by backlog #12**`` as an example",
                            "✅ **FIXED** — use `` a`b ✅ **SUPERSEDED by backlog #12** `` as an example",
                            "✅ **FIXED** — ```✖ **WITHDRAWN**``` x")],
         ["merged time unread · aaaa111"] * 3)
    case("backlog #484 (r2 X2) adjacent: an UNCLOSED run is literal, and two spans do not swallow what is between",
         [lead(s) for s in ("✅ **FIXED** `` unclosed ✅ **SUPERSEDED by backlog #12** — and `x`",
                            "`a` ✅ **SUPERSEDED by backlog #12** `b`")],
         ["superseded → backlog #12 · merged time unread · aaaa111"] * 2)
    case("backlog #484 (r2): code spans go FIRST — a QUOTED `Previously:` does not cut the cell",
         lead("🟠 **OPEN** — the `Previously:` rule; ✅ **SUPERSEDED by backlog #12**"),
         "superseded → backlog #12 · merged time unread · aaaa111")
    case("⛔ backlog #484 (r2 note): a LATER bold span leading with REOPENED cancels the fate (row 327's shape)",
         [lead(s) for s in ("deferred — ✅ **SUPERSEDED by backlog #328/#329** (x). ⟳ **2026-10-25 — REOPENED BY "
                            "THE OWNER, and the question is now KEEP**",
                            "✖ **WITHDRAWN 2026-11-01** — x. **REOPENED 2026-11-02** — y")],
         ["merged time unread · aaaa111"] * 2)
    case("backlog #484 (r2 note) adjacent: a reopen BEFORE the marker, unbolded, or not LEADING its span cancels nothing",
         [lead(s) for s in ("⟳ **REOPENED 2026-10-25** — x ✅ **SUPERSEDED by backlog #12**",
                            "✅ **SUPERSEDED by backlog #12** REOPENED in prose, then **FIXED**",
                            "✅ **SUPERSEDED by backlog #12** — **owner: NOT REOPENED**",
                            "✅ **SUPERSEDED by backlog #11** **REOPENED** ✅ **SUPERSEDED by backlog #12**")],
         ["superseded → backlog #12 · merged time unread · aaaa111"] * 4)
    case("backlog #484: a marker led by an EMPHASIS glyph is not a fate (rows 48 and 213's other clauses)",
         [lead(s) for s in ("✅ **CLOSED 2026-08-21** ⟳⛔ **SUPERSEDED BY EVENTS 2026-08-24**",
                            "🔴 **OPEN** ⛔⟳ **SUPERSEDED AS THE REMEDY 2026-10-01**")],
         ["merged time unread · aaaa111"] * 2)
    case("backlog #484: a LOWERCASE `superseded by` is not a marker (row 327's shape), nor `WITHDRAWN` unbolded",
         [lead(s) for s in ("deferred 2026-10-20 by the owner — superseded by backlog #328/#329",
                            "✖ WITHDRAWN 2026-11-02 — refuted")],
         ["merged time unread · aaaa111"] * 2)
    case("backlog #484: a SUPERSEDED marker beats a WITHDRAWN one in the same cell, in either order",
         [lead(s) for s in ("✖ **WITHDRAWN 2026-11-01** — x ✅ **SUPERSEDED by backlog #12** — y",
                            "✅ **SUPERSEDED by backlog #12** — y ✖ **WITHDRAWN 2026-11-01** — x")],
         ["superseded → backlog #12 · merged time unread · aaaa111"] * 2)
    case("backlog #484 adjacent negative: a ✅ Status with no marker still prints ✅ merged",
         fated_line(bl((10, "**Fixed**", "✅ **FIXED 2026-11-02** — merged"))),
         (["✅ backlog #10, PR #20 · f — merged time unread · aaaa111"], []))
    case("⛔ backlog #484: SUPERSEDED / WITHDRAWN in the TITLE only is not the Status cell — still ✅",
         fated_line(bl((10, "✅ **SUPERSEDED by backlog #77 and WITHDRAWN, in the title only**", "✅ FIXED"))),
         (["✅ backlog #10, PR #20 · f — merged time unread · aaaa111"], []))
    case("⛔ backlog #484 (r1 L1): only the Items table's rows have fates — the second table's same number does not",
         [row_fates(bl((10, "**T**", "OPEN"), testing=f"| {n} | **t** | done ✖ **WITHDRAWN** |\n"))[0] for n in (10, 12)],
         [{10: None}, {10: None}])

    # Several refs: each contributes its own state (the precedence comment in `derive_thread`).
    SUP, WD = ("superseded", "superseded → backlog #12"), ("withdrawn", "withdrawn")

    def multi(t, **f):
        d = one(t, src(fates={n: None for n in range(1, 100)} | {int(k[1:]): v for k, v in f.items()}))
        return d["state"], d["detail"]

    case("⛔ backlog #484 (r1 M3.1): two fated rows — superseded beats withdrawn in either order",
         [multi("- fix · backlog #10, backlog #11, PR #20 · f\n", r10=a, r11=b) for a, b in ((WD, SUP), (SUP, WD))],
         [("superseded", "withdrawn · superseded → backlog #12 · merged time unread · aaaa111"),
          ("superseded", "superseded → backlog #12 · withdrawn · merged time unread · aaaa111")])
    case("backlog #484 (r1 M3.2): two rows with the same fate name it once",
         [multi(f"- fix · backlog #10, backlog #11, PR #{p} · f\n", r10=WD, r11=WD) for p in (20, 22)],
         [("withdrawn", "withdrawn · merged time unread · aaaa111"), ("withdrawn", "withdrawn · PR #22 closed without merging · close time unread")])
    case("⛔ backlog #484 (r1 M2, Codex 4): a fated row beside a LIVE row keeps the merge ✅, either order",
         [multi("- fix · backlog #10, backlog #11, PR #20 · f\n", **{k: SUP}) for k in ("r10", "r11")],
         [("merged", "superseded → backlog #12 · merged time unread · aaaa111")] * 2)
    case("⛔ backlog #484 (r1 M2): with no PR, a live row's own state stands beside a fated one (⬜ next, ⏳ open)",
         [multi(f"- fix · backlog #10, backlog #{n} · f\n", r10=SUP) for n in (12, 11)],
         [("next", "superseded → backlog #12 · no PR names it yet"),
          ("open", "superseded → backlog #12 · PR #30 open · NO CHECKS")])
    case("...and a leaf whose rows are ALL fated, with no PR, is ✖ — not ⬜ next, and not the fated row's merge",
         [multi(f"- fix · backlog #{n} · f\n", **{f"r{n}": f}) for n, f in ((10, SUP), (11, WD))],
         [("superseded", "superseded → backlog #12 · no PR names it yet"), ("withdrawn", "withdrawn · no PR names it yet")])
    case("⛔ backlog #484 (r1 M3.4): an OPEN PR beats a fate — ⏳ stays, the fate is named",
         [multi("- fix · backlog #10, PR #21 · f\n", r10=f)[0] for f in (SUP, WD)], ["open", "open"])
    case("⛔ backlog #484 (r2 X3): a PR gh did not list beats a fate — ❓ notfound stays, the fate is named",
         [multi("- fix · backlog #10, PR #999 · f\n", r10=f) for f in (SUP, WD)],
         [("notfound", f"{f[1]} · PR #999 is not among the {ALL_LIMIT} newest PRs gh listed") for f in (SUP, WD)])
    case("⛔ backlog #484: an IN-FLIGHT entry beats a fate — ⏳ stays, the fate is named",
         [one("- fix · backlog #10 · f\n", src(fates={10: f}, ledger=[{"what": "x (backlog #10)"}]))["state"]
          for f in (SUP, WD)], ["inflight", "inflight"])
    case("⛔ backlog #484 (Codex 3, r1 L2): a ref to a row the backlog does not have is CANNOT RUN, never ✅",
         [multi(f"- fix · backlog #{n}, PR #20 · f\n") for n in (500, 777)],
         [("cannot", f"CANNOT RUN — backlog #{n} is not a row of the Items table in docs/backlog.md")
          for n in (500, 777)])
    case("⛔ backlog #484: an unreadable backlog makes a backlog-ref leaf CANNOT RUN, never ✅",
         (lambda d: (GLYPH[d["state"]], d["detail"]))(one("- fix · backlog #10, PR #20 · f\n", src(
             fates=None, fates_error="docs/backlog.md NOT READ (FileNotFoundError: gone)"))),
         ("⚠", "CANNOT RUN — docs/backlog.md NOT READ (FileNotFoundError: gone), so a superseded or "
               "withdrawn row cannot be ruled out"))
    case("...while a PR-only leaf needs no backlog row and is still merged",
         one("- fix · PR #20 · f\n", src(fates=None, fates_error="x"))["state"], "merged")
    case("backlog #484: a line the row parser refuses is a fates PROBLEM (that row may be the superseded one)",
         row_fates(BACKLOG_BAD), ({n: None for n in range(5, 12)},
                                  ["1 line(s) of docs/backlog.md the row parser could not read"]))

    case("derive_thread keeps the declared fields beside the derived ones",
         {k: v for k, v in derive_thread(goals[1]["threads"][0], src(merged_by_pr={})).items()
          if k in ("relation", "what", "state")},
         {"relation": "bookkeeping", "what": "filed rows", "state": "merged"})
    case("derive keeps exactly the goals it is given",
         [g["slug"] for g in derive(goals[1:], src(), "t")["goals"]], ["beta"])
    snap = derive(goals, src(ledger=[{"id": "loose-7", "what": "unrelated job"}]), "2026-10-28 04:00")
    case("an open PR no goal names is listed as UNDECLARED, never folded in",
         [u["pr"] for u in snap["undeclared"]], [99])
    case("an undeclared PR's title is cleaned of line separators",
         snap["undeclared"][0]["title"], "old thing")
    case("a ledger entry under no goal is listed on its own",
         snap["inflight_loose"], [{"id": "loose-7", "what": "unrelated job"}])
    case("the snapshot carries its time, master head and repo",
         (snap["at"], snap["head"], snap["repo"]), ("2026-10-28 04:00", "aaaa111", "o/r"))
    case("a complete read has no CANNOT RUN reasons", snap["cannot"], [])
    case("a failed source is named in the snapshot's CANNOT RUN list",
         derive(goals, gh_down, "t")["cannot"], ["gh: gh pr list: exited 1: no network"])

    # ── backlog #497: WHEN a thread merged, its recency bucket, and the folds ─────────────────────────────
    case("backlog #497: a stored minute prints as the owner's `mm-dd hh:mm`, anything else as TIME UNREAD",
         [merge_when(x) for x in ("2026-11-03 19:09", "2026-01-05 07:00", None, "", "11-03 19:09", "soon")],
         ["11-03 19:09", "01-05 07:00"] + [TIME_UNREAD] * 4)
    _utc = _dt.timezone.utc
    _kst = _dt.timezone(_dt.timedelta(hours=9))
    case("backlog #497: gh's mergedAt is converted to the given zone; no zone or no parse is None, never a guess",
         [local_minute("2026-11-03T10:09:00Z", _utc), local_minute("2026-11-03T10:09:00Z", _kst),
          local_minute("2026-11-03T23:30:00+00:00", _kst), local_minute("2026-11-03T10:09:00", _utc),
          local_minute("nope", _utc), local_minute(None, _utc)],
         ["2026-11-03 10:09", "2026-11-03 19:09", "2026-11-04 08:30", None, None, None])
    _ts = src(merged_at={"aaaa111": "2026-11-03 19:09", "dddd444": "2026-11-01 08:00"},
              merged_by_pr={20: "aaaa111", 21: "dddd444"}, all_merged_at={23: "2026-10-30 12:00"})
    case("⛔ backlog #497: a merged leaf carries its merge TIME before its SHA — PR, backlog-only, and off-log",
         [one("- fix · PR #20 · f\n", _ts)["detail"], one("- fix · backlog #10 · f\n", dict(_ts, open={}))["detail"],
          one("- side · PR #23 · c\n", _ts)["detail"]],
         ["merged 11-03 19:09 · aaaa111", "merged 11-03 19:09 · aaaa111 via PR #20",
          "merged 10-30 12:00 · bbbb2222 — not on master's log"])
    case("⛔ backlog #497: an unread merge minute says TIME UNREAD, never a blank or a guessed time",
         [one("- fix · PR #20 · f\n", src())["detail"], one("- side · PR #23 · c\n", src())["detail"]],
         ["merged time unread · aaaa111", "merged time unread · bbbb2222 — not on master's log"])
    case("backlog #497: a thread's merged_at is its LATEST merge; one unread minute makes it unread; unmerged is None",
         [one("- fix · PR #20, PR #21 · f\n", _ts)["merged_at"],
          one("- fix · PR #20, PR #21 · f\n", dict(_ts, merged_at={"aaaa111": "2026-11-03 19:09"}))["merged_at"],
          one("- fix · backlog #10 · f\n", dict(_ts, open={}))["merged_at"], one("- side · PR #21 · a\n", src())["merged_at"],
          one("- side · PR #23 · c\n", _ts)["merged_at"]],
         ["2026-11-03 19:09", None, "2026-11-03 19:09", None, "2026-10-30 12:00"])

    def bk(state, merged_at=None, parked=False):
        return bucket({"state": state, "merged_at": merged_at, "parked": parked}, "2026-11-05 19:09")
    case("⛔ backlog #497: a merge is RECENT up to exactly 48 h before the drawing, OLDER one minute past it",
         [bk("merged", "2026-11-03 19:09"), bk("merged", "2026-11-03 19:08"), bk("merged", "2026-11-05 19:00")],
         ["recent", "older", "recent"])
    case("⛔ backlog #497: a merge whose age cannot be read is RECENT — an unread time never folds a leaf away",
         [bk("merged"), bk("merged", "garbage"),
          bucket({"state": "merged", "merged_at": "2026-01-01 00:00"}, "t")], ["recent"] * 3)
    case("backlog #497: closed (logged without a close time), superseded and withdrawn are OLDER; next with no "
         "relation is LATER; blocked (declared wait) is QUEUED",
         [bk(s) for s in ("closed", "superseded", "withdrawn", "next", "blocked")],
         ["older", "older", "older", "later", "queued"])
    case("⛔ backlog #497: open, in flight, CANNOT RUN and NOT FOUND are all NOW — never folded",
         [bk(s) for s in ("open", "inflight", "cannot", "notfound")], ["now"] * 4)
    case("⛔ backlog #497: a parked leaf that has not landed is PARKED; one that merged or closed is aged instead",
         [bk(s, parked=True) for s in ("next", "blocked", "open", "inflight")]
         + [bk("merged", "2026-11-05 10:00", True), bk("merged", "2026-10-01 10:00", True), bk("closed", parked=True)],
         ["parked"] * 4 + ["recent", "older", "older"])
    case("backlog #497: a parked entry is one DECLARED owner-wait or one saying PARKED (a capital word, whole), "
         "or `parked` leading its text",
         [is_parked(e) for e in ({"kind": "owner-wait", "what": "x"}, {"kind": "routine", "what": "PR #3 PARKED"},
                                 {"what": "PARKED: later"}, {"kind": "routine", "what": "parked it"},
                                 {"kind": "owner-instruction", "what": "UNPARKEDNESS"}, {"what": "w"},
                                 {"kind": "routine", "what": "we parked it"})],
         [True, True, True, True, False, False, False])
    _pk = one("- fix · backlog #12 · f\n", src(ledger=[{"id": "park-12", "what": "backlog #12 PARKED till 11-10"}]))
    case("⛔ backlog #497: a parked entry does NOT make an unstarted leaf in flight — it is shown as parked",
         (_pk["state"], _pk["parked"], _pk["detail"]),
         ("next", True, "no PR names it yet · parked: backlog #12 PARKED till 11-10"))
    _pk2 = one("- fix · backlog #12 · f\n", src(ledger=[{"id": "park-12", "what": "backlog #12 w", "kind": "owner-wait"},
                                                      {"id": "build-12", "what": "building backlog #12"}]))
    case("backlog #497 adjacent: a routine entry beside the parked one still makes it in flight, and both are named",
         (_pk2["state"], _pk2["parked"], _pk2["detail"]),
         ("inflight", True, "no PR names it yet · in flight: building backlog #12 · parked: backlog #12 w"))
    _lp = derive(goals, src(ledger=[{"id": "park-77", "what": "PR #77 PARKED", "kind": "owner-wait"},
                                    {"id": "loose-7", "what": "unrelated job"}]), "2026-10-28 04:00")
    case("⛔ backlog #497: a parked entry naming NO thread is its own group, and not 'in flight under no goal'",
         (_lp["parked_loose"], _lp["inflight_loose"]),
         ([{"id": "park-77", "what": "PR #77 PARKED"}], [{"id": "loose-7", "what": "unrelated job"}]))
    _lpl = derive(goals, src(ledger=[{"id": "park-20", "what": "PR #20 PARKED"}]), "2026-10-28 04:00")
    case("⛔ backlog #497: a parked entry naming only LANDED threads joins that group, naming them — never hidden in a fold",
         (_lpl["parked_loose"], [t["parked"] for g in _lpl["goals"] for t in g["threads"]],
          any(ln.startswith("└─ park-20 · PR #20 PARKED · names only LANDED threads: fix · backlog #10, PR #20; "
                            "bookkeeping · PR #20") for ln in tree_lines(_lpl))),
         ([{"id": "park-20", "what": "PR #20 PARKED", "landed": ["fix · backlog #10, PR #20", "bookkeeping · PR #20"]}],
          [True, False, False, True], True))
    case("backlog #497 adjacent: a parked entry naming a LIVE thread stays on that thread, not in the group",
         derive(goals, src(ledger=[{"id": "park-21", "what": "PR #21 PARKED"}]), "t")["parked_loose"], [])
    _lpt = "\n".join(tree_lines(_lp))
    case("backlog #497: ...and that group is printed, after the in-flight one, never dropped",
         (_lpt.index("IN FLIGHT, UNDER NO GOAL") < _lpt.index("PARKED / QUEUED — NO GOAL"),
          "└─ park-77 · PR #77 PARKED" in _lpt), (True, True))

    # The bucketed tree, drawn at 2026-11-05 19:09: one goal with every bucket, one with only older/later.
    _bg = parse_threads('## GOAL mix\n> 2026-11-01 00:00 "q"\n'
                        "- fix · PR #21 · open one\n- fix · PR #20 · new merge\n- fix · PR #24 · old merge\n"
                        "- side · backlog #12 · unplanned\n- side · backlog #13 · waiting · waits on backlog #21\n"
                        "- side · backlog #14 · parked one\n- bookkeeping · PR #22 · shut\n"
                        '## GOAL done\n> 2026-11-02 00:00 "r"\n- fix · PR #25 · ancient\n- side · backlog #15 · someday\n')
    _bs = src(merged_by_pr={20: "aaaa111", 24: "eeee555", 25: "ffff666"},
              merged_at={"aaaa111": "2026-11-05 08:00", "eeee555": "2026-11-01 08:00", "ffff666": "2026-10-02 08:00"},
              ledger=[{"id": "park-14", "what": "backlog #14 waits for the owner", "kind": "owner-wait"}],
              all_closed_at={22: "2026-10-20 08:00"})
    _bsnap = derive(_bg, _bs, "2026-11-05 19:09")
    _bt = tree_lines(_bsnap)
    case("⛔ backlog #497: --print shows now, recent, queued and parked leaves, labelled, and folds the rest to counts",
         _bt[:11],
         ['GOAL 1 · mix (2026-11-01 00:00) "q"',
          "├─ fix",
          "│  ├─ ⏳ PR #21 · open one — PR #21 open · draft · clean · 1 pass",
          "│  └─ ✅ PR #20 · new merge — merged 11-05 08:00 · aaaa111",
          "├─ side",
          "│  ├─ ❌ queued · backlog #13 · waiting — no PR names it yet · waits on backlog #21 (declared · NOT VERIFIED)",
          "│  └─ ⬜ parked · backlog #14 · parked one — no PR names it yet · parked: backlog #14 waits for the owner"
          " · park-14: NOT VERIFIED — hand-written, age NOT READ, nothing checks it",
          "├─ … 2 older merged or closed (collapsed on the page)",
          "└─ … 1 later (collapsed on the page)",
          "",
          'GOAL 2 · done (2026-11-02 00:00) "r"'])
    case("⛔ backlog #497: a goal with NOTHING current prints its header and its two counts only",
         _bt[11:13], ["├─ … 1 older merged (collapsed on the page)", "└─ … 1 later (collapsed on the page)"])
    case("⛔ backlog #497: the folded leaves are NOT in the text — the count stands for them",
         [any(w in ln for ln in _bt) for w in ("old merge", "shut", "unplanned", "ancient", "someday")], [False] * 5)
    case("⭐ backlog #497: the bucket moves with the DRAWING time, not the snapshot — the same tree drawn 3 days on",
         tree_lines(_bsnap, "2026-11-08 19:09")[:5],
         ['GOAL 1 · mix (2026-11-01 00:00) "q"', "├─ fix", "│  └─ ⏳ PR #21 · open one — PR #21 open · draft · clean · 1 pass",
          "├─ side",
          "│  ├─ ❌ queued · backlog #13 · waiting — no PR names it yet · waits on backlog #21 (declared · NOT VERIFIED)"])
    with tempfile.TemporaryDirectory() as d:
        _lp497 = pathlib.Path(d) / "log.jsonl"
        case("⭐ backlog #497: crossing the 48 h line with nothing else changed is NOT a new snapshot",
             [append_if_changed(_lp497, _bsnap), append_if_changed(_lp497, dict(_bsnap, at="2026-11-09 19:09"))],
             [True, False])

    import html.parser as _hp

    class _Folds(_hp.HTMLParser):
        """Every `<details>` (class, summary, OPEN or not) and every text run with the classes of the details
        it sits inside — what a reader sees without clicking is text inside no closed `<details>`."""
        def __init__(self):
            super().__init__()
            self.stack, self.folds, self.texts, self._sum = [], [], [], None

        def handle_starttag(self, tag, attrs):
            a = dict(attrs)
            if tag == "details":
                self.stack.append((a.get("class") or "", "open" in a))
                self.folds.append([a.get("class") or "", "open" in a, ""])
            elif tag == "summary":
                self._sum = self.folds[-1]

        def handle_endtag(self, tag):
            if tag == "details":
                self.stack.pop()
            elif tag == "summary":
                self._sum = None

        def handle_data(self, data):
            if self._sum is not None:
                self._sum[2] += data
            else:
                self.texts.append((data, [c for c, op in self.stack if not op]))

    _fp = _Folds()
    _tree_html = render_tree_html(_bsnap, at="2026-11-05 19:09")
    _fp.feed(_tree_html)
    case("⛔ backlog #497: the page folds `older` and `later` CLOSED with the count in each summary, and folds a goal "
         "with nothing current",
         [(c, op, sm.split(" — ")[0]) for c, op, sm in _fp.folds],
         [("fold older", False, "├─ older (2)"), ("fold later", False, "└─ later (1)"),
          ("fold goal", False, "GOAL 2 · done"), ("fold older", False, "├─ older (1)"),
          ("fold later", False, "└─ later (1)")])
    case("⛔ backlog #497 FAILS IF: a now, recent, queued or parked leaf is inside a closed fold",
         [w for w in ("open one", "new merge", "waiting", "parked one")
          if not any(w in t and not cl for t, cl in _fp.texts)], [])
    case("backlog #497: ...and every folded leaf IS on the page, inside its fold",
         [w for w in ("old merge", "shut", "unplanned", "ancient", "someday")
          if not any(w in t and cl for t, cl in _fp.texts)], [])
    case("⛔ backlog #497 (#363's rule): each page fold's count equals the --print count line it replaces",
         [int(re.search(r"\((\d+)\)", sm).group(1)) for c, _, sm in _fp.folds if c != "fold goal"],
         [int(re.search(r"… (\d+)", ln).group(1)) for ln in _bt if "(collapsed on the page)" in ln])
    case("backlog #497: merge_when and is_parked called directly on two distinct inputs each",
         (merge_when("2026-12-31 23:59"), merge_when(None),
          is_parked({"kind": "owner-wait", "what": "w"}), is_parked({"kind": "routine", "what": "w"})),
         ("12-31 23:59", TIME_UNREAD, True, False))
    case("⭐ backlog #497: --print's tree is tree_lines at the SAME drawing time, and another time draws another tree",
         (render_text(_bsnap, "2026-11-08 19:09").endswith("\n".join(tree_lines(_bsnap, "2026-11-08 19:09") + [""]
                                                                      + list(DW_LEGEND))),
          render_text(_bsnap, "2026-11-08 19:09") == render_text(_bsnap)), (True, False))
    def folds_of(blocks):
        """(goal number, fold class) of every fold, at any depth, and `goal` for a goal folded whole."""
        out = []
        for bk in blocks:
            if bk[0] == "goal":
                out += ([(bk[1], "goal")] if bk[4] else []) + [(bk[1], c) for _, c in folds_of(bk[-1])]
            elif bk[0] == "fold":
                out.append((None, bk[1]))
        return out
    case("backlog #497: tree_blocks folds by the drawing time it is given, and a tree with no old leaf folds nothing",
         ([len(bk[-1]) for bk in tree_blocks(_bsnap, "2026-11-05 19:09") if bk[0] == "goal"],
          [len(bk[-1]) for bk in tree_blocks(_bsnap, "2026-11-08 19:09") if bk[0] == "goal"],
          folds_of(tree_blocks(snap)), folds_of(tree_blocks(_bsnap, "2026-11-08 19:09"))),
         ([3, 3], [3, 3], [], [(1, "older"), (1, "later"), (2, "goal"), (2, "older"), (2, "later")]))
    case("backlog #497: the folded tree emits thread ids only when asked, inside a fold too",
         ('id="t-pr-24"' in render_tree_html(_bsnap, ids=True, at="2026-11-08 19:09"),
          "id=" in render_tree_html(snap, at="2026-10-28 04:00")), (True, False))
    # ── the owner, 2026-11-04 01:14: each GOAL its own block, numbered, the slug in the heading colour ─────────
    case("⛔ goal blocks: --print numbers each goal by its first request's time, `GOAL n · slug`",
         [ln for ln in tree_lines(snap) if ln.startswith("GOAL ")],
         ['GOAL 1 · alpha-one (2026-10-26 09:51) "do the first thing"', 'GOAL 2 · beta (2026-10-28 03:41) "the second goal"'])
    _live = render_tree_html(_bsnap, ids=True, at="2026-11-05 19:09")
    case("⛔ goal blocks: every goal is its OWN section with its SLUG anchor, in declaration order (the live tree)",
         re.findall(r'<section class="goal"( id="[^"]*")?>', _live), [' id="goal-mix"', ' id="goal-done"'])
    case("goal blocks: a past tree's sections carry no anchor, so the page's ids stay unique",
         re.findall(r'<section class="goal"( id="[^"]*")?>', render_tree_html(_bsnap, at="2026-11-05 19:09")), ["", ""])
    case("⛔ goal blocks: the heading is `GOAL n ·` and the slug, the slug in its own span; the page and --print "
         "name the same goals with the same numbers",
         [f"{n} {sl}" for n, sl in re.findall(r'<span class="goal-n">GOAL (\d+) ·</span> <span class="goal-slug">([^<]+)</span>',
                                             _live)],
         [ln.split(" (", 1)[0].replace("GOAL ", "").replace(" · ", " ") for ln in _bt if ln.startswith("GOAL ")])
    case("⛔ goal blocks: a goal with nothing current keeps its NUMBERED heading as its closed fold's summary",
         re.search(r'<section class="goal" id="goal-done"><details class="fold goal"><summary><h3 class="goal-h">'
                   r'<span class="goal-n">GOAL 2 ·</span> <span class="goal-slug">done</span>'
                   r' <span class="xviews">[^<]*(?:<a [^>]*>[^<]*</a>[^<]*)*</span></h3>'
                   r'<span class="goal-counts"> — nothing current \(1 older, 1 later\)</span></summary>', _live) is not None,
         True)
    _quiet = dict(_bsnap, goals=[dict(g, threads=[t for t in g["threads"]
                                                  if bucket(t, "2026-12-30 00:00") in ("older", "later")])
                                 for g in _bsnap["goals"]])
    case("⭐ goal blocks: the number is STABLE — goal 2 is goal 2 whether goal 1 is open or folded whole",
         [re.findall(r'<section class="goal" id="goal-(\w+)">(<details)?[^>]*>?(?:<summary>)?<h3 class="goal-h">'
                     r'<span class="goal-n">GOAL (\d) ·', render_tree_html(sn, ids=True, at=a))
          for sn, a in ((_bsnap, "2026-11-05 19:09"), (_quiet, "2026-12-30 00:00"))],
         [[("mix", "", "1"), ("done", "<details", "2")], [("mix", "<details", "1"), ("done", "<details", "2")]])
    case("goal blocks: the heading colour is the common look's --accent (gold), declared in all four palettes",
         ("h3.goal-h{" in CSS and "color:var(--accent)" in CSS.split("h3.goal-h{", 1)[1].split("}", 1)[0],
          CSS.count("--accent:#8a5a2b"), CSS.count("--accent:#cb9a68")), (True, 2, 2))
    _np = render_page([_bsnap], "2026-11-05 19:09")

    # ── ANSWERS to questions asked from this page (owner 2026-11-11 06:18): a marker, the Q&A COLLAPSED ──────────
    _qa = [{"key": "goal:mix", "asked": "11-11 06:20", "q": "why <this>?", "a": "first para\n\nsecond para"},
           {"key": "pr-21", "asked": "11-11 06:21", "q": "is 21 open?", "a": "yes"},
           {"key": "pr-21", "asked": "11-11 06:22", "q": "still?", "a": "still"},
           {"key": "goal:gone-away", "asked": "10-01 09:00", "q": "orphan q", "a": "orphan a"},
           {"key": "pr-999", "asked": "10-02 09:00", "q": "orphan thread q", "a": "orphan thread a"}]
    _ap = render_page([_bsnap], "2026-11-05 19:09", answers=_qa)
    _det = re.findall(r"<details class=\"qa[^\"]*\"[^>]*>", _ap)
    case("⛔ answers: EVERY Q&A renders COLLAPSED — a <details> with no `open` attribute (the clutter remedy)",
         (len(_det), [d for d in _det if "open" in d]), (3, []))
    case("⛔ answers: a goal's answer is a small marker right under ITS heading, inside its own section",
         re.search(r'<section class="goal" id="goal-mix"><h3 class="goal-h">.*?</h3><details class="qa">'
                   r'<summary>💬 1 answer</summary>', _ap) is not None, True)
    case("⛔ answers: a thread's answers sit beside its key's FIRST occurrence on the live tree, counted",
         re.search(r'id="t-pr-21"[^>]*>PR #21</a><details class="qa"><summary>💬 2 answers</summary>', _ap)
         is not None, True)
    _tail = _ap[_ap.index("<h2>Timeline</h2>"):]
    case("⛔ answers: a key no longer on the tree lands in ONE collapsed 'Older questions' section at the BOTTOM",
         (_ap.count("qa-older"), "qa-older" in _tail, _tail.rstrip().endswith("</details>\n</main>"),
          "orphan q" in _tail and "orphan thread q" in _tail, "goal:gone-away" in _tail),
         (1, True, True, True, True))
    case("answers: a key that IS on the tree is not repeated under Older questions",
         _tail.split("qa-older", 1)[1].count("is 21 open?"), 0)
    case("answers: the Q and A are escaped, and a blank line in an answer is a new paragraph",
         ("why &lt;this&gt;?" in _ap, "<p>first para</p><p>second para</p>" in _ap), (True, True))
    case("answers: only the LIVE tree carries them — a timeline tree does not repeat the marker",
         _ap.count("💬 2 answers"), 1)
    case("answers: no answers renders no marker and no Older section", ("💬" in _np, "qa-older" in _np), (False, False))
    case("answers: a folded goal's marker sits OUTSIDE its fold, so it is visible while the goal is closed",
         re.search(r'<section class="goal" id="goal-done"><details class="fold goal">.*?</details>'
                   r'<details class="qa"><summary>💬 1 answer</summary>',
                   render_page([_bsnap], "2026-11-05 19:09", answers=[dict(_qa[0], key="goal:done")])) is not None,
         True)
    case("answers: qa_html is EMPTY for no answers and counts in the plural for several",
         (qa_html([]), re.findall(r"<summary>([^<]+)</summary>", qa_html(_qa[1:3])), qa_html(_qa[1:3]).count("qa-item")),
         ("", ["💬 2 answers"], 2))
    case("answers: a HOISTED marker names its own thread, escaped — two threads, two names (r1 C)",
         [re.findall(r"<summary>([^<]+)</summary>", qa_html(_qa[1:2], about=a)) for a in ("PR #7", "backlog #<9>")],
         [["💬 1 answer — PR #7 (folded above)"], ["💬 1 answer — backlog #&lt;9&gt; (folded above)"]])
    _rs = set()
    _rt = render_tree_html(_bsnap, ids=True, at="2026-11-05 19:09", qa={"pr-21": _qa[1:2]}, seen=_rs)
    case("⛔ answers: render_tree_html attaches only the answers it is GIVEN, and fills the caller's `seen` with every "
         "goal and thread key it drew — the set the Older section is computed from",
         (_rt.count("💬"), "pr-21" in _rs, "goal:mix" in _rs, "goal:done" in _rs, "pr-999" in _rs,
          "💬" in render_tree_html(_bsnap, ids=True, at="2026-11-05 19:09")),
         (1, True, True, True, False, False))
    with tempfile.TemporaryDirectory() as _atd:
        _ad = pathlib.Path(_atd)
        (_ad / "bad.json").write_text("{not json")
        (_ad / "hole.json").write_text(json.dumps({"answers": [_qa[1], {"key": "pr-1", "q": "no answer"}]}))
        (_ad / "ok.json").write_text(json.dumps({"answers": _qa[:2]}))
        _la = [load_answers(_ad / n) for n in ("missing.json", "bad.json", "hole.json", "ok.json")]
    case("⛔ answers file: missing = none yet; unreadable or an entry missing a field is REFUSED by name, never skipped",
         [(len(r), bool(e)) for r, e in _la] + [_la[2][1]],
         [(0, False), (0, True), (0, True), (2, False), "hole.json: entry [1] lack key, q or a"])
    case("⛔ answers file unreadable: the page SAYS so, beside the tree",
         '<p class="warn">⚠ Answers to questions asked here are NOT shown: bad.json is unreadable'
         in render_page([_bsnap], "2026-11-05 19:09", answers_error=_la[1][1]), True)
    case("answers file: the tracked one parses (an empty list until a question is answered)",
         load_answers(ROOT / ANSWERS_REL)[1], "")

    def _never_raises(f):
        try:
            return f()
        except Exception as e:   # the property under test: a malformed file is a REASON, never an exception
            return ("RAISED", type(e).__name__)

    with tempfile.TemporaryDirectory() as _mtd:
        _md = pathlib.Path(_mtd)
        for _n, _body in (("null.json", {"answers": None}), ("five.json", {"answers": 5}),
                          ("asked.json", {"answers": [dict(_qa[1], asked=7)]}), ("top.json", [1])):
            (_md / _n).write_text(json.dumps(_body))
        _lm = [_never_raises(lambda n=n: load_answers(_md / n)) for n in ("null.json", "five.json", "asked.json", "top.json")]
    case("⛔ r1 A: a malformed SHAPE is refused by name, never raised — `answers` null or a number, a non-text `asked`, "
         "a top-level list",
         [(r[0], r[1].split(" ", 1)[0]) if r[0] != "RAISED" else r for r in _lm],
         [([], "null.json:"), ([], "five.json:"), ([], "asked.json:"), ([], "top.json")])
    case("...and each says WHAT is wrong",
         [r[1].split(": ", 1)[-1] if r[0] != "RAISED" else r for r in _lm[:3]],
         ["`answers` is NoneType, not a list", "`answers` is int, not a list", "entry [0] carries a non-text asked"])

    # ⛔ r2: an unpaired surrogate (JSON `\ud800`) in ANY text field is refused by name, and the page is still WRITTEN.
    # r3 M1: EVERY checked field, each at its own entry (key@1, q@3, a@4, asked@5), so dropping any one field from the
    # check drops its index and turns this red.
    with tempfile.TemporaryDirectory() as _std:
        _sd = pathlib.Path(_std)
        (_sd / "s4.json").write_text(json.dumps({"answers": [
            _qa[1], dict(_qa[1], key="goal:gone\ud800"), _qa[2], dict(_qa[1], q="q\udc00"),
            dict(_qa[1], a="x\ud800"), dict(_qa[1], asked="\udfff")]}))
        (_sd / "sa.json").write_text(json.dumps({"answers": [dict(_qa[1], a="x\ud800")]}))
        (_sd / "locked.json").write_text(json.dumps({"answers": [_qa[1]]}))
        (_sd / "locked.json").chmod(0)
        _ls = [_never_raises(lambda n=n: load_answers(_sd / n)) for n in ("s4.json", "locked.json")]
        (_sd / "locked.json").chmod(0o600)
        _sp = _sd / "page.html"
        with contextlib.redirect_stderr(io.StringIO()) as _serr:   # r3 L4: the expected warning stays out of the run
            _sw = _never_raises(lambda: write_page(_sp, [_bsnap], "2026-11-05 19:09", answers_path=_sd / "sa.json",
                                                   composer=[sys.executable, "-c", "pass"]))
        _swrote = _sp.is_file() and "not valid UTF-8" in _sp.read_text(encoding="utf-8")
    case("⛔ r2/r3: text no UTF-8 writer can encode is refused by name — in `key`, `q`, `a` and `asked`, each at its own entry",
         _ls[0][1].split(": ", 1)[-1] if _ls[0][0] != "RAISED" else _ls[0],
         "entries [1, 3, 4, 5] carry text that is not valid UTF-8")
    case("⛔ r3 L3: an answers file it may not read is refused by name, never raised",
         (_ls[1][0], _ls[1][1].startswith("locked.json is unreadable (PermissionError")) if _ls[1][0] != "RAISED" else _ls[1],
         ([], True))
    case("...and the page is still written, saying so on stderr", (_sw[0] if isinstance(_sw, tuple) else None, _swrote,
         "not valid UTF-8" in _serr.getvalue()), (None, True, True))

    # ⛔ r1 B: EVERY escaped field, each with markup in it — removing any ONE escape turns its own term red.
    _xq = [{"key": "pr-21", "asked": "11-11 <i>x</i>", "q": "q", "a": "say <b>hi</b>\n\n<script>x</script>"},
           {"key": "goal:<gone>", "asked": "a", "q": "q2", "a": "a2"}]
    _xp = render_page([_bsnap], "2026-11-05 19:09", answers=_xq, answers_error="bad <u>file</u>")
    case("⛔ r1 B: the answer BODY is escaped, every paragraph", ("<p>say &lt;b&gt;hi&lt;/b&gt;</p>" in _xp,
         "<p>&lt;script&gt;x&lt;/script&gt;</p>" in _xp, "<b>hi</b>" in _xp, "<script>x</script>" in _xp),
         (True, True, False, False))
    case("⛔ r1 B: `asked` is escaped", ("<time>11-11 &lt;i&gt;x&lt;/i&gt;</time>" in _xp, "<i>x</i>" in _xp),
         (True, False))
    case("⛔ r1 B: an Older-questions KEY is escaped",
         ('<p class="qa-key">goal:&lt;gone&gt;</p>' in _xp, "goal:<gone>" in _xp), (True, False))
    case("⛔ r1 B: the answers-file ERROR line is escaped",
         ("NOT shown: bad &lt;u&gt;file&lt;/u&gt;" in _xp, "<u>file</u>" in _xp), (True, False))

    # ⛔ r1 C: a thread's marker is never hidden in a CLOSED fold — PR #24 sits in goal mix's `older` fold and PR #25
    # in the folded goal `done`; each marker is hoisted to just after its fold and names its thread.
    def _in_fold(page, needle):
        """For each `needle`, whether it sits inside a `<details class="fold …">` (closed until opened)."""
        out, stack = [], []
        for m in re.finditer(r'<details(?: class="([^"]*)")?[^>]*>|</details>|' + re.escape(needle), page):
            if m.group(0) == needle:
                out.append(any("fold" in c.split() for c in stack))
            elif m.group(0) == "</details>":
                stack.pop()
            else:
                stack.append(m.group(1) or "")
        return out

    _cf = render_page([_bsnap], "2026-11-05 19:09",
                      answers=[dict(_qa[1], key="pr-24"), dict(_qa[1], key="pr-25", q="in a folded goal")])
    case("⛔ r1 C: a thread's 💬 marker is OUTSIDE every closed fold, naming the thread it belongs to",
         (_in_fold(_cf, "<summary>💬 1 answer"), re.findall(r"<summary>(💬 1 answer[^<]*)</summary>", _cf),
          "qa-older" in _cf),
         ([False, False], ["💬 1 answer — PR #24 (folded above)", "💬 1 answer — PR #25 (folded above)"], False))
    case("r1 C adjacent: a thread NOT in a fold keeps its marker inline beside the key, unlabelled",
         (_in_fold(_ap, "<summary>💬 2 answers"), "💬 2 answers —" in _ap), ([False], False))
    case("backlog #497: the page's current tree is bucketed at its BUILD time, like --print at its run",
         ('<details class="fold older"><summary>├─ older (2)' in _np,
          '<details class="fold older"><summary>├─ older (3)' in render_page([_bsnap], "2026-11-08 19:09")),
         (True, True))
    # ── round 1 of backlog #497's review: NOTHING CURRENT IS EVER INSIDE A COLLAPSED GROUP ─────────────────
    def visible(snap_, at_, words):
        """The words that are NOT drawn outside every closed fold of the page (want: [])."""
        fp = _Folds()
        fp.feed(render_tree_html(snap_, ids=True, at=at_))
        shown_ = "".join(t for t, cl in fp.texts if not cl)     # a link splits a line into several text runs
        return [w for w in words if w not in shown_]
    # X1 (Codex's input): a routine ledger entry naming a thread that MERGED long ago, and an open PR it mentions.
    _x1g = parse_threads('## GOAL alpha\n> 2026-11-01 00:00 "ship"\n- fix · backlog #10, PR #20 · build\n')
    _x1 = derive(_x1g, src(merged_at={"aaaa111": "2026-10-01 12:00"},
                           ledger=[{"id": "build-99", "kind": "routine", "what": "building PR #99 after PR #20"}]),
                 "2026-11-04 12:00")
    _x1t = _x1["goals"][0]["threads"][0]
    case("⛔ review r1 X1: in-flight ledger work on a MERGED thread is NOW — in --print, and outside every page fold",
         (bucket(_x1t, "2026-11-04 12:00"), any("in flight: building PR #99 after PR #20" in ln
                                                for ln in tree_lines(_x1, "2026-11-04 12:00")),
          visible(_x1, "2026-11-04 12:00", ["in flight: building PR #99 after PR #20"])),
         ("now", True, []))
    case("⛔ review r1 X1: an open PR mentioned only in a ledger entry's text is still UNDECLARED, never hidden",
         [u["pr"] for u in _x1["undeclared"]], [21, 30, 99])
    # X1 (the Claude half's input): the same for a CLOSED thread and a backlog-only merged thread.
    _x1c = derive(parse_threads('## GOAL g\n> 2026-11-01 00:00 "q"\n- fix · PR #22 · shut\n'
                                "- fix · backlog #10 · old\n"),
                  src(merged_at={"aaaa111": "2026-10-20 12:00"},
                      ledger=[{"id": "re-22", "what": "reopening PR #22 as a new PR"},
                              {"id": "fu-10", "what": "follow-up fix for backlog #10 r2 fold"}]), "2026-11-04 12:00")
    case("⛔ review r1 X1: ...a closed or a backlog-only merged thread with in-flight work is NOW, drawn open",
         ([bucket(t, "2026-11-04 12:00") for t in _x1c["goals"][0]["threads"]],
          visible(_x1c, "2026-11-04 12:00", ["reopening PR #22 as a new PR", "follow-up fix for backlog #10 r2 fold"])),
         (["now", "now"], []))
    case("review r1 X1 adjacent: a backlog-only thread resolved to an open PR by its TITLE still represents that PR",
         [u["pr"] for u in derive(parse_threads('## GOAL g\n> 2026-11-01 00:00 "q"\n- fix · backlog #11 · w\n'),
                                  src(), "t")["undeclared"]], [21, 99])
    # X2 (Codex's input): GitHub's mergedAt wins over the commit date; a missing commit date never hides it.
    _x2 = src(merged_by_pr={20: "abc1234"}, merged_at={"abc1234": "2026-10-01 12:00"},
              all_merged_at={20: "2026-11-04 09:00"})
    _x2a, _x2b = one("- fix · backlog #10, PR #20 · build\n", _x2), one("- fix · backlog #10, PR #20 · build\n",
                                                                         dict(_x2, merged_at={}))
    case("⛔ review r1 X2: a merged leaf's time is GitHub's mergedAt, not the commit date, and stays RECENT",
         [(t["detail"], t["merged_at"], bucket(t, "2026-11-04 12:00")) for t in (_x2a, _x2b)],
         [("merged 11-04 09:00 · abc1234", "2026-11-04 09:00", "recent")] * 2)
    case("review r1 X2 adjacent: with no mergedAt, the commit date is the fallback (backlog-only path too)",
         [one("- fix · PR #20 · f\n", dict(_x2, all_merged_at={}))["detail"],
          one("- fix · backlog #10 · f\n", dict(_x2, open={}, all_merged_at={}, merged_rows=[
              ("abc1234", 20, "x (backlog #10) (#20)")]))["detail"],
          one("- fix · backlog #10 · f\n", dict(_x2, open={}, merged_rows=[
              ("abc1234", 20, "x (backlog #10) (#20)")]))["detail"]],
         ["merged 10-01 12:00 · abc1234", "merged 10-01 12:00 · abc1234 via PR #20",
          "merged 11-04 09:00 · abc1234 via PR #20"])
    # X3 (Codex's prepend and the Claude half's insert): a goal added later in TIME does not renumber the others.
    _x3a = '## GOAL alpha\n> 2026-11-01 00:00 "ship"\n- fix · backlog #10, PR #20 · build\n'
    _x3b = '## GOAL beta\n> 2026-11-02 00:00 "two"\n- side · PR #21 · a\n'
    _x3n = '## GOAL new\n> 2026-11-03 00:00 "new goal"\n'

    def heads(text):
        sn = derive(parse_threads(text), src(), "2026-11-04 12:00")
        return ([ln.split(" (", 1)[0] for ln in tree_lines(sn) if ln.startswith("GOAL ")],
                re.findall(r'<section class="goal" id="([^"]+)"', render_tree_html(sn, ids=True)))
    case("⛔ review r1 X3: goals are numbered by their FIRST request's time and anchored by SLUG — prepending or "
         "inserting a newer goal moves no number and no anchor",
         [heads(_x3a + _x3b), heads(_x3n + _x3a + _x3b), heads(_x3a + _x3n + _x3b)],
         [(["GOAL 1 · alpha", "GOAL 2 · beta"], ["goal-alpha", "goal-beta"]),
          (["GOAL 3 · new", "GOAL 1 · alpha", "GOAL 2 · beta"], ["goal-new", "goal-alpha", "goal-beta"]),
          (["GOAL 1 · alpha", "GOAL 3 · new", "GOAL 2 · beta"], ["goal-alpha", "goal-new", "goal-beta"])])
    case("review r1 X3 adjacent: goals with the SAME first time are numbered in file order",
         heads(_x3a + _x3b.replace("2026-11-02", "2026-11-01"))[0], ["GOAL 1 · alpha", "GOAL 2 · beta"])
    # C2 (the Claude half's input): an unstarted fix/blocker under a goal is planned — QUEUED; bookkeeping/side LATER.
    _c2 = derive(parse_threads('## GOAL dev-speed-first\n> 2026-11-02 09:05 "q"\n'
                               "- fix · backlog #81 · REPLACES backlog #40 for the same goal\n"
                               "- blocker · backlog #82 · stops the fix\n- bookkeeping · backlog #83 · rows\n"
                               "- side · backlog #84 · aside\n"), src(), "2026-11-04 12:00")
    case("⛔ review r1 C2: an unstarted fix or blocker is QUEUED (planned), drawn open and labelled; "
         "unstarted bookkeeping and side stay LATER",
         ([bucket(t, "2026-11-04 12:00") for t in _c2["goals"][0]["threads"]],
          visible(_c2, "2026-11-04 12:00", ["queued · backlog #81", "queued · backlog #82"])),
         (["queued", "queued", "later", "later"], []))
    case("⛔ review r1 C2: the `later` fold no longer claims 'nothing plans it' — it says what it holds",
         [ln for ln in tree_lines(_c2, "2026-11-04 12:00") if "later" in ln]
         + re.findall(r"later \(\d+\) — [^<]*", render_tree_html(_c2, at="2026-11-04 12:00")),
         ["└─ … 2 later (collapsed on the page)", "later (2) — not started, bookkeeping or an aside"])
    # C3 (the Claude half's input): `parked` in any case, as a word leading a clause; NOT PARKED does not park.
    case("⛔ review r1 C3: 'parked' is matched in any case where it LEADS a clause, PARKED in capitals anywhere, "
         "and a negated one parks nothing",
         [is_parked({"kind": "routine", "what": w}) for w in (
             "parked: backlog #60 until the owner walks the spec", "Parked — waits for the walkthrough",
             "PR #376 (marketplace-inventory spec) PARKED; needs owner walkthrough", "build done; parked till 11-10",
             "PR #21 is NOT PARKED any more", "not parked: building", "no longer parked; resumed",
             "the page shows merge times, parked/queued items per goal", "show parked and queued work")],
         [True, True, True, True, False, False, False, False, False])
    _c3 = one("- side · backlog #60 · a\n", src(ledger=[{"id": "p", "what": "parked: backlog #60 until the owner walks"}]))
    case("review r1 C3: ...so that entry labels its thread PARKED, not in flight",
         (_c3["state"], bucket(_c3, "2026-11-04 12:00")), ("next", "parked"))
    # C5 (the Claude half's measurement): the fold controls and goal counts use --ink-soft (AA in both themes).
    case("⛔ review r1 C5: fold summaries, goal counts and the goal quote's time are --ink-soft, never --ink-faint",
         [("color:var(--ink-soft)" in CSS.split(sel, 1)[1].split("}", 1)[0])
          for sel in ("details.fold summary{", ".goal-counts{", ".goal-q time{")], [True] * 3)
    # C6 (the Claude half's input): a PR closed within 48 h is RECENT, with its close time; an older one is OLDER.
    _c6 = src(all_closed_at={22: "2026-11-04 10:00"})
    _c6r, _c6o = one("- fix · PR #22 · shut\n", _c6), one("- fix · PR #22 · shut\n",
                                                           src(all_closed_at={22: "2026-10-01 10:00"}))
    case("⛔ review r1 C6: a PR closed minutes ago is RECENT, says when, and is drawn open; an old closure is OLDER",
         [(t["detail"], bucket(t, "2026-11-04 12:00")) for t in (_c6r, _c6o)],
         [("PR #22 closed 11-04 10:00 without merging", "recent"),
          ("PR #22 closed 10-01 10:00 without merging", "older")])
    case("review r1 C6 adjacent: an unread close time is RECENT (never folds); a snapshot logged before close "
         "times were read stays OLDER",
         [bucket(one("- fix · PR #22 · shut\n", src()), "2026-11-04 12:00"),
          bucket({"state": "closed", "merged_at": None}, "2026-11-04 12:00")], ["recent", "older"])
    # r2 X1 (Codex's input): a recent MERGE beside an old CLOSURE — the aggregate is `closed`, recency is not.
    def r2x1(merged, closed):
        s = src(all_merged_at={20: merged} if merged else {}, all_closed_at={22: closed})
        sn = derive(parse_threads('## GOAL alpha\n> 2026-11-01 00:00 "ship"\n- fix · PR #20, PR #22 · retry\n'),
                    s, "2026-11-04 12:00")
        t = sn["goals"][0]["threads"][0]
        return (t["state"], bucket(t, "2026-11-04 12:00"),
                [ln for ln in tree_lines(sn, "2026-11-04 12:00") if "older" in ln])
    case("⛔ review r2 X1: a thread is RECENT when ANY of its PRs merged or closed within the window — a merge 3 h "
         "ago is not folded because the thread also names a PR closed a month ago",
         r2x1("2026-11-04 09:00", "2026-10-01 12:00"), ("closed", "recent", []))
    case("review r2 X1 adjacent: every ref old -> still OLDER and folded; one ref's time unread -> RECENT",
         [r2x1("2026-10-02 09:00", "2026-10-01 12:00")[:2], r2x1(None, "2026-10-01 12:00")[:2]],
         [("closed", "older"), ("closed", "recent")])
    # ── the log: only changes are kept ───────────────────────────────────────────────────────
    with tempfile.TemporaryDirectory() as d:
        lp = pathlib.Path(d) / "log.jsonl"
        later = dict(snap, at="2026-10-28 05:00", head="ffff999")
        flipped = derive(goals, src(merged_by_pr={20: "aaaa111", 21: "dddd444"}), "2026-10-28 06:00")
        appended = [append_if_changed(lp, snap), append_if_changed(lp, later),
                    append_if_changed(lp, flipped)]
        case("⭐ a snapshot equal but for its time and head is NOT logged — the log lists changes",
             appended, [True, False, True])
        case("a log is judged against ITSELF — the same snapshot starts a fresh log",
             append_if_changed(pathlib.Path(d) / "other.jsonl", later), True)
        case("the log reads back oldest first", [s["at"] for s in read_log(lp)],
             ["2026-10-28 04:00", "2026-10-28 06:00"])
        # r1 Codex 2 / Claude F2, the pure half: given the TREE, the newest logged snapshot and the new one are both
        # read through `was:` first — a rename alone is not logged; a rename WITH a real change is; without the tree
        # the raw fingerprints differ (three calls, three distinct `nodes` values: the tree, another tree, none)
        _ren_nodes = _CHECK_FEATURES.parse_features("# F\n## PRODUCT\n### alpha-renamed\nfor: A.\nwas: alpha-one\n"
                                                    "### beta\nfor: B.\n")[0]
        def _renamed(sn):
            return dict(sn, goals=[dict(g, slug="alpha-renamed") if g["slug"] == "alpha-one" else g for g in sn["goals"]])
        _lp_ren = pathlib.Path(d) / "ren.jsonl"
        _lp_ren.write_text(lp.read_text())
        _ren_calls = [append_if_changed(_lp_ren, _renamed(flipped), _ren_nodes),
                      append_if_changed(_lp_ren, _renamed(flipped), None),
                      append_if_changed(_lp_ren, _renamed(dict(snap, at="2026-10-28 07:00")), _ren_nodes)]
        case("append_if_changed: given the tree, a rename alone is not logged; with no tree, or a real change, it is",
             (_ren_calls, len(read_log(_lp_ren))), ([False, True, True], 4))
        try:
            append_if_changed(lp, derive(goals, gh_down, "t"))
            refused = "LOGGED"
        except ValueError:
            refused = "refused"
        case("⛔ an incomplete snapshot is refused by the log itself, not only by its caller",
             refused, "refused")
        lp.write_text(lp.read_text() + "{not json\n")
        try:
            read_log(lp)
            bad = "read"
        except Malformed as exc:
            bad = "line 3" in str(exc)
        case("⛔ an unreadable log line is MALFORMED, naming the line", bad, True)
        # backlog #647 r1: ONE snapshot test, shared with check-stalled-work.py's read of the last line
        case("a snapshot is a dict with BOTH `goals` and `at` — `{}`, a list and either key alone are not",
             [is_snapshot({"goals": [], "at": "a"}), is_snapshot({"goals": []}), is_snapshot({"at": "a"}),
              is_snapshot({}), is_snapshot([])],
             [True, False, False, False, False])

    ch = changes(snap, flipped)
    case("a state flip is reported as old → new, with the new detail",
         any(c.startswith("[side] PR #21: open → ✅ merged") for c in ch), True)
    case("an undeclared PR leaving is reported",
         "undeclared PR #99 is gone" in changes(snap, dict(snap, undeclared=[])), True)
    case("the first snapshot says so", changes(None, snap), ["first snapshot"])
    grown = dict(snap, goals=snap["goals"] + [{"slug": "gamma", "requests": [], "threads": []}])
    case("an added goal is reported", "goal added: gamma" in changes(snap, grown), True)
    case("a removed thread is reported",
         "removed [side] PR #21" in changes(snap, dict(snap, goals=[
             dict(snap["goals"][0], threads=[t for t in snap["goals"][0]["threads"]
                                             if t["relation"] != "side"]), snap["goals"][1]])), True)
    case("the ledger entry going away is reported",
         "no longer in flight: loose-7" in changes(snap, dict(snap, inflight_loose=[])), True)

    # ── NEEDS YOU ────────────────────────────────────────────────────────────────────────────
    # backlog #471 Task 5: today's marker rule is `legacy_needs_owner`, the PENDING half of `needs_owner`.
    case("legacy_needs_owner: an open row marked NEEDS-OWNER waits on the owner",
         legacy_needs_owner({"status": "audited: NEEDS-OWNER — pick one", "closed": False}), True)
    case("⛔ legacy_needs_owner: a marker followed by 'answered' does not", legacy_needs_owner(
        {"status": "NEEDS-OWNER — answered 2026-10-27", "closed": False}), False)
    case("⛔ legacy_needs_owner: only the LAST marker counts — an old answered one does not clear a new ask",
         legacy_needs_owner({"status": "NEEDS-OWNER — answered · later: NEEDS-OWNER — a new question",
                             "closed": False}), True)
    case("⛔ legacy_needs_owner: a closed row does not wait, marker or not",
         legacy_needs_owner({"status": "✅ NEEDS-OWNER — x", "closed": True}), False)
    case("legacy_needs_owner: a row without the marker does not wait",
         legacy_needs_owner({"status": "OPEN", "closed": False}), False)
    _self_test_cases_t5(case)
    # ⟳ dashboard-retire S2: the old store's reader is gone; one open ask FILE stands where its ask stood.
    _d = _asks_items({"2026-10-01-pick": "# Pick one for backlog #5.\n\n" + ASK_BODY})
    # ── docs/asks/: one file per ask, read by the GATE's read_asks (dashboard-retire S1, Task 3) ──────────────
    with tempfile.TemporaryDirectory() as _ad:
        _a = pathlib.Path(_ad)
        (_a / "2026-11-25-page-name.md").write_text(ASK_FIXTURE, encoding="utf-8")
        _ai, _ap = needs_from_asks(_a)
        case("3.1 K4: an open ask file is a NEEDS YOU item from the asks source, keyed by its stem, with no link",
             ([(n["source"], n["ref"], n["href"], n["kind"]) for n in _ai], _ap),
             ([("asks", "2026-11-25-page-name", None, "decision")], []))
        case("3.2 a valid ask carries its question and its options, [recommended] kept, and no warning",
             tuple((_ai or [{}])[0].get(k) for k in ("text", "options", "decision_warning")),
             ("Which name for the page?", ["needs-you [recommended]", "asks"], None))
        (_a / "2026-11-25-bare.md").write_text("# Just a question?\n\nNo block here.\n", encoding="utf-8")
        (_a / "2026-11-25-one.md").write_text("# One choice?\n\n**Decide:** pick\n- only\n", encoding="utf-8")
        (_a / "2026-11-25-done.md").write_text(ASK_FIXTURE + "\n## Answer\nneeds-you\n", encoding="utf-8")
        _bi, _bip = needs_from_asks(_a)
        _bk = {n["ref"]: n for n in _bi}
        _bare, _one1 = _bk.get("2026-11-25-bare", {}), _bk.get("2026-11-25-one", {})   # a missing item fails, never crashes
        case("3.3 an ask with no decision block is KEPT, with a warning naming the missing block",
             (_bare.get("options"), "names no decision" in (_bare.get("decision_warning") or "")), ([], True))
        case("3.4 malformed choices are named in the warning, in decision_errors' own sentence",
             _one1.get("decision_warning"), "decision 'pick' offers 1 option(s); at least two are needed")
        case("3.7 an answered ask is not an item", (sorted(_bk), _bip),
             (["2026-11-25-bare", "2026-11-25-one", "2026-11-25-page-name"], []))
    # ⛔ THE DIRECTORY IT IS GIVEN IS THE ONE READ (check-fixture-variation): a second directory, its own ask only.
    with tempfile.TemporaryDirectory() as _ad2:
        _a2 = pathlib.Path(_ad2)
        (_a2 / "2026-11-26-other.md").write_text(ASK_FIXTURE, encoding="utf-8")
        case("3.9 the directory it is GIVEN is the one read: a second directory yields only its own ask",
             [n["ref"] for n in needs_from_asks(_a2)[0]], ["2026-11-26-other"])
    _b, _bp = needs_from_backlog(BACKLOG_FIXTURE)
    case("the backlog source lists open NEEDS-OWNER rows only, by its own parser",
         ([n["ref"] for n in _b], _bp), (["backlog #5", "backlog #9", "backlog #10"], []))
    case("⛔ X1: a line the row parser refuses is a PROBLEM, never an item",
         needs_from_backlog(BACKLOG_BAD)[1], ["1 line(s) of docs/backlog.md the row parser could not read"])
    # ⛔ r1 Claude M1 (spec §2.4): an ask that declares `decision: backlog #5` MERGES into that row's item, and its
    # options and warning must survive the merge — printed and drawn under the merged item, not dropped.
    with tempfile.TemporaryDirectory() as _ad3:
        _a3 = pathlib.Path(_ad3)
        (_a3 / "2026-11-25-pick.md").write_text(
            "# Which name? decision: backlog #5\n\n**Decide:** which name?\n- needs-you [recommended]\n- asks\n",
            encoding="utf-8")
        (_a3 / "2026-11-25-bad.md").write_text(
            "# Which colour? decision: backlog #5\n\n**Decide:** pick\n- only\n", encoding="utf-8")
        _m = consolidate(_b + needs_from_asks(_a3)[0])
        _m5 = next((n for n in _m if n["ref"] == "backlog #5"), {})
        _det = "\n".join(_item_details(_m5))
        _htm = _details_html(_m5)
        case("⛔ r1 M1: a merged ask's options and its warning stay under the backlog item, in text and in HTML",
             (sorted(a["ref"] for a in _m5.get("also") or []),
              "• needs-you [recommended]" in _det, "• asks" in _det,
              "offers 1 option(s)" in _det,
              "<li>needs-you [recommended]</li>" in _htm, "offers 1 option(s)" in _htm),
             (["2026-11-25-bad", "2026-11-25-pick"], True, True, True, True, True))
    case("a backlog need carries the row's title and the clause after the marker",
         _b[0]["text"], "Pick a name — waits on you")
    case("⭐ X4: NEEDS-OWNER-ACTION is an ACTION, not a decision, and its marker is not in the text",
         [(n["ref"], n["kind"], n["text"]) for n in _b if n["kind"] == "action"],
         [("backlog #9", "action", "Run it — run the falsifier")])
    case("⭐ C2: a row waiting on ANOTHER row that is decided is FLAGGED, and stays listed",
         [(n["ref"], n["flag"]) for n in _b],
         [("backlog #5", None), ("backlog #9", None),
          ("backlog #10", "may already be answered by backlog #11")])
    case("⛔ C2: no flag when the other row still waits on the owner itself",
         needs_from_backlog(BACKLOG_FIXTURE.replace(
             "open DECIDED 2026-10-28 by the owner: A",
             "needs-you part 1 DECIDED; NEEDS-OWNER — part 2 still open"))[0][2]["flag"], None)
    case("⛔ C2: a `PR #N` in the tail is not a row, so it never flags",
         needs_from_backlog(BACKLOG_FIXTURE.replace("waits on backlog #11's call",
                                                    "half shipped in PR #11"))[0][2]["flag"], None)
    case("⛔ Y4: only an explicit `backlog #N` flags — never pr #N, PR  #N, issue #N or color #N",
         [needs_from_backlog(BACKLOG_FIXTURE.replace("waits on backlog #11's call", t))[0][2]["flag"]
          for t in ("half shipped in pr #11", "half shipped in PR  #11", "issue #11 describes precedent",
                    "color #11", "waits on Backlog  #11")],
         [None, None, None, None, "may already be answered by backlog #11"])
    case("⛔ C2: a closed other row flags too",
         needs_from_backlog(BACKLOG_FIXTURE.replace(
             "open DECIDED 2026-10-28 by the owner: A", "done"))[0][2]["flag"],
         "may already be answered by backlog #11")
    # ── backlog #496: a decision recorded in prose, with the marker left asking ──────────────────
    # The FAILS-IF corpus: the six rows NEEDS YOU listed on 2026-11-03, VERBATIM from origin/master
    # 11a70deb, each with its status head as it stood at the commit that wrote its marker (derived by
    # `git log -S`, independently of this code). backlog #306 and backlog #384 were already settled; the other four were not.
    _c = json.loads((SCRIPTS / "fixtures" / "needs-owner-2026-11-03.json").read_text(encoding="utf-8"))
    _ctext = "# B\n\n## Items\n\n" + "\n".join(_c["header"] + [v["line"] for v in _c["rows"].values()]) + "\n"

    def _flags(text):
        return {n["row"]: n["flag"] for n in needs_from_backlog(text)[0]}
    # backlog #471 Task 5: the corpus is verbatim LEGACY rows, so the case binds them pending by their own pins.
    with _BS.bound_pending({int(v["line"].split("|")[1]): _BS.row_pin(v["line"]) for v in _c["rows"].values()}):
        _cf = _flags(_ctext)
    case("⭐ backlog #496 FAILS-IF: on the 2026-11-03 corpus backlog #306 is flagged as settled; backlog #384 (a head "
         "rewritten, no decision word) is NOT — that class moved to the PR-time check, a separate backlog row",
         (bool(_cf[306]), bool(_cf[384])), (True, False))
    case("⛔ backlog #496 adjacent negatives: backlog #2, backlog #86, backlog #198, backlog #307 (each still open that day) are not",
         [_cf[n] for n in (2, 86, 198, 307)], [None, None, None, None])
    case("⛔ backlog #496: every corpus row stays LISTED — a flag, never a hide (C2)",
         sorted(_cf), [2, 86, 198, 306, 307, 384])
    case("backlog #496 clause 1: the flag names the word it found and the remedy",
         _cf[306], "may already be settled: its status says “DECIDED” after the NEEDS-OWNER marker — "
                   "if so, write `NEEDS-OWNER answered`")

    def _one(status):
        t = BACKLOG_FIXTURE.replace("NEEDS-OWNER — waits on you", status)
        return _flags(t)[5]
    case("backlog #496 clause 1: `answered by the owner` after the marker flags too",
         _one("NEEDS-OWNER — pick A or B ⟳ 2026-10-28: answered by the owner's card: A"),
         "may already be settled: its status says “answered by the owner” after the NEEDS-OWNER marker — "
         "if so, write `NEEDS-OWNER answered`")
    case("⛔ backlog #496 clause 1: a DECIDED BEFORE the last marker is an older question, never this one",
         _one("DECIDED 2026-10-20 by the owner: A ⟳ NEEDS-OWNER — a new question"), None)
    case("⛔ backlog #496 clause 1: a lower-case 'decided' is prose about a future call (backlog #384's own tail)",
         _one("NEEDS-OWNER — pick A ⟳ whether briefs stay is decided after backlog #392 is built"), None)
    # r1 Codex R4: a decision word NEGATED right before it is the question still open, not a record.
    case("⛔ backlog #496 clause 1: `not DECIDED` after the marker does not flag (r1 Codex R4)",
         _one("NEEDS-OWNER — not DECIDED; still choose A or B"), None)
    case("⛔ backlog #496 clause 1: `not yet answered by the owner` does not flag (r1 Codex R4)",
         _one("NEEDS-OWNER — not yet answered by the owner"), None)
    # ⟳ 2026-12-09 comp-suite S3 r1 (Claude CL-M2, the class): a BOLDED negation is a negation here too — one rule,
    # check-goal-status's `negated`, which reads through Markdown emphasis; the bare `not DECIDED` cases above stand.
    case("backlog #496 clause 1: `**not** DECIDED` and `not *answered by the owner*` do not flag (comp-suite S3 r1)",
         (_one("NEEDS-OWNER — **not** DECIDED; still choose A or B"),
          _one("NEEDS-OWNER — not *answered by the owner* yet")), (None, None))
    case("backlog #496 clause 1: a `not` FAR before the word does not negate it (adjacent to R4)",
         _one("NEEDS-OWNER — the owner was not sure, then DECIDED A"),
         "may already be settled: its status says “DECIDED” after the NEEDS-OWNER marker — "
         "if so, write `NEEDS-OWNER answered`")
    case("backlog #496 clause 1: a negated word does not hide a LATER un-negated one",
         _one("NEEDS-OWNER — not DECIDED on 10-20 ⟳ 10-28: answered by the owner: A"),
         "may already be settled: its status says “answered by the owner” after the NEEDS-OWNER marker — "
         "if so, write `NEEDS-OWNER answered`")
    # r1 Claude F6: clause 1 and a closed cross-reference both apply — the row's OWN words win.
    case("backlog #496: clause 1 wins over a cross-reference to a decided row (r1 Claude F6)",
         _one("NEEDS-OWNER — DECIDED by the owner, as backlog #11 recorded"),
         "may already be settled: its status says “DECIDED” after the NEEDS-OWNER marker — "
         "if so, write `NEEDS-OWNER answered`")


    case("the ledger source is session-state's WAITS-ON-OWNER predicate, marker stripped",
         [(n["ref"], n["kind"], n["text"]) for n in needs_from_ledger(
             [{"id": "a", "what": "WAITS-ON-OWNER: choose"}, {"id": "b", "what": "owner said hi"},
              {"id": "c", "what": "WAITS-ON-OWNER: ACTION: restart Docker"}])],
         [("a", "decision", "choose"), ("c", "action", "restart Docker")])
    case("⛔ a title is plain TEXT, not HTML — the page escapes it once, so it is never escaped twice",
         needs_from_backlog(BACKLOG_FIXTURE.replace("**Pick a name**", "**Pick O'Brien's name**"))[0][0]
         ["text"].startswith("Pick O'Brien's name"), True)
    case("...and the clause is the row's own, not a constant",
         needs_from_backlog(BACKLOG_FIXTURE.replace("waits on you", "pick X or Y"))[0][0]["text"],
         "Pick a name — pick X or Y")
    case("an empty docs/asks/ has no asks", _asks_items({}), [])
    case("an empty ledger has no owner-waits", needs_from_ledger([]), [])
    # Y3: a count only from the explicit annotation.
    case("⭐ Y3: a count comes ONLY from `(answers-open: N)`; 'several answers' says several; else nothing",
         [multiplicity(t) for t in ("roles page (answers-open: 14)", "several answers open",
                                    "write each answer into its box", "pick A or B")],
         [14, "several", None, None])
    case("⛔ Y3: a number in a SENTENCE is never a count (Codex's three)",
         [multiplicity(t) for t in ("backlog #14 answers open question", "PR #14 questions open tomorrow",
                                    "Not 14 answers open any more; pick A or B")], [None, None, None])
    # Y1: identity is an explicit token, never a row number in prose.
    case("Y1: an identity is read only from `decision: backlog #N` / `action: backlog #N`",
         [identity(t) for t in ("decision: backlog #5 — pick", "action: backlog #9 — run it",
                                "about backlog #5", "decision: backlog #5 and decision: backlog #9")],
         [(5, "decision"), (9, "action"), None, None])
    case("...and an `Action: backlog #N` (capitalised) is not the token", identity("Action: backlog #5"), None)
    _tri = consolidate(_d + _b + needs_from_ledger(
        [{"id": "ask-1", "what": "WAITS-ON-OWNER: decision: backlog #5 — Choose A or B (answers-open: 3)"}])
        + _asks_items({"2026-10-02-declared": "# Pick one (decision: backlog #5).\n\n" + ASK_BODY}))
    case("⭐ Y1: sources that DECLARE one decision become ONE item that keeps every source",
         [(n["ref"], [(a["source"], a["ref"]) for a in n["also"]]) for n in _tri],
         [("2026-10-01-pick", []), ("backlog #5", [("ledger", "ask-1"), ("asks", "2026-10-02-declared")]),
          ("backlog #9", []), ("backlog #10", [])])
    case("⭐ Y2: a merged source keeps its own text and count",
         [(a["text"], a.get("multi")) for a in _tri[1]["also"]],
         [("decision: backlog #5 — Choose A or B (answers-open: 3)", 3),
          ("Pick one (decision: backlog #5).", None)])
    _y1 = consolidate(_b + needs_from_ledger([
        {"id": "act", "what": "WAITS-ON-OWNER: ACTION: run the command for backlog #5"},
        {"id": "other", "what": "WAITS-ON-OWNER: decide an entirely different question about backlog #5"},
        {"id": "kind", "what": "WAITS-ON-OWNER: action: backlog #5 — run it"}]))
    case("⛔ Y1: a bare mention, or the right row with the WRONG KIND, never merges (Codex's two + kind)",
         [(n["ref"], n["kind"]) for n in _y1],
         [("backlog #5", "decision"), ("backlog #9", "action"), ("backlog #10", "decision"),
          ("act", "action"), ("other", "decision"), ("kind", "decision")])
    case("...and the row keeps no stray source", _y1[0]["also"], [])
    _kind = consolidate(_b + needs_from_ledger(
        [{"id": "act5", "what": "WAITS-ON-OWNER: ACTION: action: backlog #5 — run it"}]))
    case("⛔ Y1: an ACTION declaring `action: backlog #5` never merges into row 5's DECISION",
         ([n["ref"] for n in _kind], _kind[0]["also"]),
         (["backlog #5", "backlog #9", "backlog #10", "act5"], []))
    # Z1: the kind is the source's OWN marker; a disagreeing token is a conflict, never a merge.
    _z1 = consolidate(_b + needs_from_ledger(
        [{"id": "probe", "what": "WAITS-ON-OWNER: ACTION: decision: backlog #5 — run the command"}]))
    case("⭐ Z1: an ACTION declaring `decision: backlog #5` stays a separate ACTION, with the conflict shown",
         ([(n["ref"], n["kind"], n.get("conflict")) for n in _z1 if n["ref"] == "probe"], _z1[0]["also"],
          "⚠ declares decision: backlog #5 but is marked ACTION" in _item_line(_z1[-1])),
         ([("probe", "action", "declares decision: backlog #5 but is marked ACTION")], [], True))
    case("Z1: an ask file declaring an ACTION is a decision with a conflict",
         _asks_items({"2026-10-02-act": "# Pick one (action: backlog #9).\n\n" + ASK_BODY})[0]["conflict"],
         "declares action: backlog #9 but is marked a decision")
    # Z2: identity AND count come from the whole entry — an ask file's body included — before shortening.
    _z2 = _asks_items({"2026-10-01-name": "# Pick a name.\n\ndecision: backlog #5 (answers-open: 14)\n"})
    case("⭐ Z2: an ask file's identity and count are read from its BODY, the question kept for display",
         [(n["text"], n["identity"], n["multi"]) for n in _z2], [("Pick a name.", [5, "decision"], 14)])
    case("Z2: ...and the merged provenance keeps that count",
         [(a["ref"], a.get("multi")) for a in consolidate(_b + _z2)[0]["also"]], [("2026-10-01-name", 14)])
    case("Z2: a count past the display cut is still read",
         [(len(n["text"]) <= 200, n["multi"]) for n in needs_from_ledger(
             [{"id": "long", "what": "WAITS-ON-OWNER: " + "x" * 300 + " (answers-open: 7)"}])],
         [(True, 7)])
    _conf = consolidate([dict(_b[0], text="Pick a name (answers-open: 2)", multi=2)] + needs_from_ledger(
        [{"id": "ask-1", "what": "WAITS-ON-OWNER: decision: backlog #5 (answers-open: 3)"}]))
    case("⭐ Y2: CONFLICTING counts are both kept and flagged, never resolved",
         (counts_conflict(_conf[0]), _conf[0]["multi"], _conf[0]["also"][0]["multi"],
          "⚠ the sources state different counts" in _item_line(_conf[0])), (True, 2, 3, True))
    case("agreeing counts are not a conflict", counts_conflict(dict(_conf[0], multi=3)), False)
    # W2: a declared ZERO is a count — kept, shown and compared like any other.
    _z0 = consolidate(_b + _asks_items({"2026-10-01-name": "# Pick a name.\n\ndecision: backlog #5 (answers-open: 0)\n"}))
    # Decisions only, so these HTML reads depend on the count rule alone, not on the action list's heading.
    _z0html = needs_html({"needs": [n for n in _z0 if n["kind"] == "decision"], "needs_not_read": []})
    case("⭐ W2: a declared 0 survives in merged provenance and is SHOWN, in text and in HTML",
         (_z0[0]["also"][0]["multi"], "(stands for 0 open answers)" in _item_line(_z0[0]),
          "(stands for 0 open answers)" in _z0html), (0, True, True))
    case("⭐ W2: 0 against 2 IS a conflict",
         counts_conflict(dict(_z0[0], multi=2)), True)
    case("W2: an item's own declared 0 is shown, in text and in HTML",
         ("stands for 0 open answers" in _item_line(dict(_z0[0], multi=0, also=[])),
          "stands for 0 open answers</b>" in needs_html(
              {"needs": [dict(_z0[0], multi=0, also=[])], "needs_not_read": []})), (True, True))
    case("consolidating never changes the caller's items", [n["also"] for n in _b], [[], [], []])
    _ns = derive(goals, src(needs=[]), "t")
    case("⭐ an empty list read from ALL three sources says nothing waits on you",
         (needs_state(_ns), needs_lines(_ns)[0].startswith("NEEDS YOU — nothing waits on you")),
         ("none", True))
    case("10.3 / comp-suite 4.7: the all-clear names the four sources: ask files, the ledger, the backlog and the "
         "specs' and plans' Status lines",
         needs_lines(_ns)[0], "NEEDS YOU — nothing waits on you (ask files, the in-flight ledger, the backlog and the "
                              "specs' and plans' Status lines were all read)")
    # ── comprehensibility-suite Task 4: a spec or plan whose Status says needs-you is a NEEDS YOU item ──
    _ndr = globals().get("needs_from_documents")
    with tempfile.TemporaryDirectory() as _nd:
        _nr = pathlib.Path(_nd)
        _nsp, _npl = _nr / "docs" / "superpowers" / "specs", _nr / "docs" / "superpowers" / "plans"
        _nsp.mkdir(parents=True)
        _npl.mkdir(parents=True)

        def _nread():
            if _ndr is None:
                return "needs_from_documents is not defined"
            items, probs = _ndr(_nr)
            return [(n["source"], n["ref"], n["text"]) for n in items], probs
        (_npl / "2026-12-01-p.md").write_text("# The p plan\n\n**Status:** 🟠 needs-you — x\n", encoding="utf-8")
        case("comp-suite 4.3: a PLAN whose Status says needs-you counts as a document",
             _nread(), ([("documents", "2026-12-01-p.md", "The p plan")], []))
        (_npl / "2026-12-01-p.md").unlink()
        for _nm, _st in (("cur", "🟠 current — x"), ("ship", "✅ shipped — x"), ("park", "⏸️ parked — x"),
                         ("none", None)):
            (_nsp / f"2026-12-01-{_nm}.md").write_text(
                f"# {_nm}\n\n" + (f"**Status:** {_st}\n" if _st else "no status here\n"), encoding="utf-8")
        case("comp-suite 4.4: current, shipped, parked and status-less documents add nothing, and are no problem",
             _nread(), ([], []))
        for _f in list(_nsp.iterdir()):
            _f.unlink()
        _nx = _nsp / "2026-10-19-x-design.md"
        _nx.write_text("# The x design\n\n**Status:** 🟠 needs-you — x\n", encoding="utf-8")
        _with_head = _nread()
        _nx.write_text("intro, no heading\n\n**Status:** 🟠 needs-you — x\n", encoding="utf-8")
        case("comp-suite 4.9: the item text is the document's `# ` heading; with no heading, its file name",
             (_with_head, _nread()), (([("documents", "2026-10-19-x-design.md", "The x design")], []),
                                      ([("documents", "2026-10-19-x-design.md", "2026-10-19-x-design.md")], [])))
        # comp-suite S2 R1-CX-M1: a Status word that only BEGINS with needs-you is not a needs-you item — it is a
        # malformed Status naming the owner's wait, so a problem (the source NOT READ), never a silent item.
        _nx.write_text("# The x design\n\n**Status:** 🟠 needs-youish\n", encoding="utf-8")
        _nyi = _nread()
        case("⛔ comp-suite R1-CX-M1: `🟠 needs-youish` is no NEEDS YOU item; it is a malformed Status, a problem",
             (_nyi if isinstance(_nyi, str) else (_nyi[0], [p.split(" (", 1)[0] for p in _nyi[1]])),
             ([], ["docs/superpowers/specs/2026-10-19-x-design.md: its Status names the owner's wait but does "
                   "not parse"]))
        # needs-lows r3 CL3-M1: `is_dir` and `glob` answer "nothing" for a directory they may not read. One needs-you
        # document in EACH directory, so a fault in one still shows the other's. `_faulted` answers, per directory,
        # whether a problem names it, and the items still shown.
        _nx.write_text("# S\n\n**Status:** 🟠 needs-you — x\n", encoding="utf-8")
        (_npl / "2026-12-01-p.md").write_text("# P\n\n**Status:** 🟠 needs-you — x\n", encoding="utf-8")

        def _faulted():
            items, probs = _ndr(_nr)
            return ([any(q.startswith(f"docs/superpowers/{d_}: ") for q in probs) for d_ in ("specs", "plans")],
                    [n["text"] for n in items])

        def _denied(path, mode):
            path.chmod(mode)
            try:
                try:
                    os.listdir(path if path != _nsp.parent else _nsp)
                    # root is refused nothing, so the case goes RED with this sentence; it never passes unexercised
                    return f"CANNOT RUN: chmod {mode:03o} refused this user nothing (root?)"
                except PermissionError:
                    return _faulted()
            finally:
                path.chmod(0o755)

        def _moved(path, target):     # `path` moved away, and a link to `target` (None: nothing) left in its place
            away = path.with_name("away")
            path.rename(away)
            try:
                if target:
                    path.symlink_to(target)
                return _faulted()
            finally:
                path.unlink(missing_ok=True)
                away.rename(path)
        case("⛔ needs-lows CL3-M1: a specs or plans directory that cannot be listed (modes 000 and 100) is a problem "
             "naming it, beside the other's document; 000 or 400 on their parent names both (the control first)",
             [_faulted()] + [_denied(d_, m_) for d_ in (_nsp, _npl) for m_ in (0, 0o100)]
             + [_denied(_nsp.parent, m_) for m_ in (0, 0o400)],
             [([False, False], ["S", "P"])] + [([True, False], ["P"])] * 2 + [([False, True], ["S"])] * 2
             + [([True, True], [])] * 2)
        case("⛔ needs-lows CL3-M1: a dangling link at specs, at plans or at their parent is a problem; a directory that "
             "is truly missing, or a link to a readable one, is none",
             [_moved(d_, t_) for t_ in ("nowhere", None, "away") for d_ in (_nsp, _npl, _nsp.parent)],
             [([True, False], ["P"]), ([False, True], ["S"]), ([True, True], []),
              ([False, False], ["P"]), ([False, False], ["S"]), ([False, False], [])] + [([False, False], ["S", "P"])] * 3)
    case("comp-suite 4.10: goal-tree's NEGATED IS check-goal-status's (one object, never a copy)",
         NEGATED is getattr(globals().get("_CHECK_GOAL_STATUS"), "NEGATED", object()), True)
    _ask = dict(_item("decision", "asks", "2026-11-25-x", None, "Pick <b>?"),
                options=["a <i>", "b [recommended]"], decision_warning="offers <1> option")
    _akn = derive(goals, src(needs=[_ask, _item("decision", "ledger", "led", None, "t")]), "t")
    case("3.2 ...the options and the warning print UNDER the item in the text, the tree's rail kept",
         needs_lines(_akn)[1:4] + needs_lines(_akn)[5:6],
         ["├─ decision · [asks] 2026-11-25-x · Pick <b>?", "│    • a <i>", "│    • b [recommended]",
          "└─ decision · [ledger] led · t · NOT VERIFIED — hand-written, age NOT READ, nothing checks it"])
    case("3.2 ...the warning is the item's last line under it", needs_lines(_akn)[4], "│    ⚠ offers <1> option")
    _akh = needs_html(_akn)
    case("3.2 ...and in the page: an opts list and a warn line, every string escaped, the ref named as docs/asks/",
         ('<code>2026-11-25-x</code> <span class="src">(docs/asks/)</span>' in _akh,
          '<ul class="opts"><li>a &lt;i&gt;</li><li>b [recommended]</li></ul>' in _akh,
          '<p class="warn">⚠ offers &lt;1&gt; option</p>' in _akh, "Pick &lt;b&gt;?" in _akh,
          '<code>led</code> <span class="src">(.claude/inflight.jsonl)</span>' in _akh, "<i>" in _akh),
         (True, True, True, True, True, False))
    _one = dict(_item("decision", "backlog", "backlog #5", "/backlog-table#i5", "t", (5, "decision")),
                row=5)
    _nd = derive(goals, src(needs=[_one]), "t")
    case("needs are reported in the timeline as new and as cleared",
         (changes(_ns, _nd)[0], changes(_nd, _ns)[0]),
         ("needs you, new: backlog #5 (backlog)", "needs you, cleared: backlog #5 (backlog)"))

    def _needs_moved(*sides):
        try:
            return [c for s in sides for c in changes(*s) if "needs you" in c]
        except Exception as exc:  # noqa: BLE001 - the case reports it; raised here it would end the suite
            return f"{type(exc).__name__}: {exc}"
    case("...and a snapshot whose needs were not a list clears nothing and adds nothing (needs-lows r1 CL1-L1)",
         [_needs_moved((_nd, {**_nd, "needs": v}), ({**_nd, "needs": v}, _nd)) for v in (None, "x", {"a": 1}, 5)]
         + [_needs_moved((_nd, {**_nd, "needs": []}))],
         [[]] * 4 + [["needs you, cleared: backlog #5 (backlog)"]])
    case("a list with items says how many", needs_lines(_nd)[:3],
         ["NEEDS YOU — blocking now: nothing", "NEEDS YOU — waiting until picked: 1",
          "└─ decision · [backlog] backlog #5 · t"])
    _mixed = derive(goals, src(needs=consolidate(_tri + [_item(
        "decision", "ledger", "roles", None, "the roles page; several answers open")])), "t")
    _ml = needs_lines(_mixed)
    case("⭐ X4: each item names its kind — an action is never drawn as a decision; the groups carry the counts",
         ([ln for ln in _ml if ln.startswith("NEEDS YOU")],
          [ln.split(" · ", 2)[:2] for ln in _ml if "[backlog] backlog #9" in ln]),
         (["NEEDS YOU — blocking now: 3 (1 of them stand for several answers)",
           "NEEDS YOU — waiting until picked: 2"], [["└─ action", "[backlog] backlog #9"]]))
    case("Y3: the item standing for several answers says so, without a number",
         any("roles · the roles page; several answers open · stands for several open answers" in ln
             for ln in _ml), True)
    case("an item's other sources are printed with it, text and count included",
         any("backlog #5" in ln and "also recorded in ledger ask-1: decision: backlog #5 — Choose A or B "
             "(answers-open: 3) (stands for 3 open answers)" in ln for ln in _ml), True)
    _pg = render_page([_ns, _mixed], "t")
    case("owner 17:28: NOTHING waiting is said quietly — a muted line, never a bright NEEDS YOU heading",
         (needs_html(_ns).count('>Needs you — nothing</p>'), "<h2>" in needs_html(_ns),
          'title="NEEDS YOU — nothing waits on you (ask files' in needs_html(_ns)), (1, False, True))
    case("⭐ the NEEDS YOU list is at the top, above the tree; a backlog row links, an ask names docs/asks/",
         (_pg.index('<section class="needs') < _pg.index("<h2>Now</h2>"),
          '<a href="/backlog-table#i5">backlog #5</a>' in _pg,
          '<code>2026-10-01-pick</code> <span class="src">(docs/asks/)</span>' in _pg,
          "NEEDS YOU — waiting until picked: 2</h2>" in _pg), (True, True, True, True))
    # ── comprehensibility-suite Task 5: two groups — blocking now, waiting until picked (backlog #473, spec §6.1) ──
    _ng, _gnr = globals().get("needs_group"), globals().get("groups_not_read")
    _r5 = needs_from_backlog(BACKLOG_FIXTURE)[0]          # rows 5 (decision), 9 (action), 10 (decision)
    _BH, _WH = "NEEDS YOU — blocking now", "NEEDS YOU — waiting until picked"

    def _grp(items):
        return {} if _ng is None else {n["ref"]: _ng(n) for n in consolidate(items)}

    def _under(lines):   # PURE over --print: each item line's "[source] ref" -> the group heading it is drawn under
        got, head = [], None
        for ln in lines:
            if ln.startswith(_BH):
                head = "blocking"
            elif ln.startswith(_WH):
                head = "waiting"
            elif ln.startswith(("├─ ", "└─ ")):
                got.append((ln[3:].split(" · ", 2)[1].split("] ", 1)[-1].split(" (", 1)[0], head))
        return got
    _one_each = (_asks_items({"2026-12-01-q": "# Pick q?\n\n" + ASK_BODY})
                 + needs_from_ledger([{"id": "w", "what": "WAITS-ON-OWNER: choose w"}])
                 + needs_from_tree([__import__("types").SimpleNamespace(slug="prop", purpose="p", proposed=True)])
                 + [_item("decision", "documents", "2026-12-01-d.md", "/src/docs/superpowers/specs/2026-12-01-d.md",
                          "The d spec")])
    case("comp-suite 5.1: an open ask, an owner-wait entry, a proposed name and a needs-you document are blocking",
         _grp(_one_each), {"2026-12-01-q": "blocking", "w": "blocking", "prop": "blocking",
                           "2026-12-01-d.md": "blocking"})
    _s52 = {"needs": consolidate(_r5), "needs_not_read": []}
    case("comp-suite 5.2: a row no live entry references is waiting, and its line names its kind as a word",
         (_grp(_r5), [ln.split(" · ", 1)[0] for ln in needs_lines(_s52) if ln.startswith(("├─ ", "└─ "))],
          '<span class="kind">action</span>' in needs_html(_s52)),
         ({"backlog #5": "waiting", "backlog #9": "waiting", "backlog #10": "waiting"},
          ["├─ decision", "├─ decision", "└─ action"], True))
    _a5 = _asks_items({"2026-12-01-r": "# Pick r (decision: backlog #5)?\n\n" + ASK_BODY})
    case("comp-suite 5.3: a referenced row is blocking, and returns to waiting when the entry goes",
         (_grp(_r5 + _a5).get("backlog #5"), _grp(_r5).get("backlog #5")), ("blocking", "waiting"))
    _w4 = [(_asks_items({"2026-12-01-p": "# About backlog #5?\n\n" + ASK_BODY}), "2026-12-01-p", "backlog #5"),
           (_asks_items({"2026-12-01-c": "# Do it (action: backlog #5)?\n\n" + ASK_BODY}), "2026-12-01-c",
            "backlog #5"),
           (needs_from_ledger([{"id": "k", "what": "WAITS-ON-OWNER: decision: backlog #9 — x"}]), "k", "backlog #9"),
           (needs_from_ledger([{"id": "two", "what": "WAITS-ON-OWNER: decision: backlog #5 and decision: backlog #10"}]),
            "two", "backlog #5")]
    case("comp-suite 5.4: prose only, a kind conflict, a kind mismatch with the row and two rows each leave the row "
         "waiting and the entry blocking",
         [(_grp(_r5 + e).get(row), _grp(_r5 + e).get(ref)) for e, ref, row in _w4], [("waiting", "blocking")] * 4)
    _c5 = {"needs": consolidate(_r5 + _w4[1][0]), "needs_not_read": []}
    _cf = next(n for n in _c5["needs"] if n["ref"] == "2026-12-01-c").get("conflict") or "\0"
    _cl = needs_lines(_c5)
    case("comp-suite 5.5: a kind conflict shows its conflict text, under blocking now, in --print and on the page",
         (_cf != "\0", ("2026-12-01-c", "blocking") in _under(_cl), any(_cf in ln for ln in _cl),
          html.escape(_cf) in needs_html(_c5)), (True, True, True, True))
    _tw = _asks_items({"2026-12-01-t": "# Pick t (decision: backlog #5; again, decision: backlog #5)?\n\n" + ASK_BODY})
    case("comp-suite 5.6: the same identity token written twice still references its row",
         _grp(_r5 + _tw).get("backlog #5"), "blocking")
    _worlds = [_one_each, _r5, _r5 + _a5, _r5 + _tw] + [_r5 + e for e, _, _ in _w4]
    _drawn = []
    for _wd in _worlds:
        _wn = consolidate(_wd)
        _u = _under(needs_lines({"needs": _wn, "needs_not_read": []}))
        _drawn.append(all(_u.count((n["ref"], _ng(n) if _ng else "?")) == 1 and [r for r, _ in _u].count(n["ref"]) == 1
                          for n in _wn) and len(_u) == len(_wn))
    case("comp-suite 5.7: every item is drawn exactly once, under its own group's heading, in every world above",
         _drawn, [True] * len(_worlds))
    _s8 = {"needs": [], "needs_not_read": ["asks: x — NOT READ"]}
    _h8 = [ln for ln in needs_lines(_s8) if ln.startswith((_BH, _WH))]
    case("⛔ comp-suite 5.8: an unreadable ask or ledger source makes BOTH groups NOT READ, never nothing",
         (None if _gnr is None else [sorted(_gnr([w])) for w in ("asks: a", "ledger: b", "backlog: c", "documents: d")],
          len(_h8), all("NOT READ" in h and not h.endswith("nothing") for h in _h8),
          needs_html(_s8).count("NOT READ — a source it depends on")),
         ([["blocking", "waiting"], ["blocking", "waiting"], ["waiting"], ["blocking"]], 2, True, 2))
    # comp-suite S2 r1 Claude L1: a snapshot with NO `needs` key is not-read (`needs_state`), so neither group may say
    # nothing — spec §6.1 FAILS IF "a group whose source could not be read shows as empty rather than NOT READ".
    _h8b = [ln for ln in needs_lines({}) if ln.startswith((_BH, _WH))]
    case("⛔ comp-suite R1-CL-L1: a snapshot with no `needs` key draws BOTH groups NOT READ, never nothing",
         (len(_h8b), all("NOT READ" in h and not h.endswith("nothing") for h in _h8b),
          needs_html({}).count("NOT READ — a source it depends on")), (2, True, 2))
    # backlog #904: a `needs` that is not a LIST was not read either — falsy or not, whatever its type. The control is
    # the empty list, the one value that says "read, and nothing waits".
    def _drawn904(v):
        s_ = {"needs": v, "needs_not_read": []}
        try:
            heads = [ln for ln in needs_lines(s_) if ln.startswith((_BH, _WH))]
            return (needs_state(s_), len(heads), all("NOT READ" in h for h in heads),
                    needs_html(s_).count("NOT READ — a source it depends on"))
        except Exception as exc:  # noqa: BLE001 - the case reports it
            return f"{type(exc).__name__}: {exc}"
    case("⛔ backlog #904: a `needs` that is not a list (None, {}, a filled dict, text, 0) draws BOTH groups NOT READ, "
         "never nothing; an empty list is still nothing",
         [_drawn904(v) for v in (None, {}, {"a": 1}, "", "x", 0, [])],
         [("not-read", 2, True, 2)] * 6 + [("none", 0, True, 0)])

    def _moved904(prev, cur):
        try:
            return changes(dict(_ns, needs=prev), dict(_ns, needs=cur))
        except Exception as exc:  # noqa: BLE001 - the case reports it
            return f"{type(exc).__name__}: {exc}"
    case("backlog #904: the timeline reads a logged `needs` by the same rule — text or a dict holds no items, and raises "
         "nothing, on either side", [_moved904(*p) for p in (("x", []), ([], "x"), ({"a": 1}, []), ([], {"a": 1}))],
         [_moved904([], [])] * 4)
    _s9 = {"needs": consolidate(_a5), "needs_not_read": ["backlog: z — NOT READ"]}
    _l9 = needs_lines(_s9)
    case("⛔ comp-suite 5.9: an unreadable backlog makes only waiting NOT READ; blocking shows the open ask",
         ([h for h in _l9 if h.startswith((_BH, _WH))], _under(_l9)),
         ([_BH + ": 1", _WH + ": NOT READ — a source it depends on could not be read, so empty is not an all-clear"],
          [("2026-12-01-r", "blocking")]))
    _s10 = {"needs": consolidate(_r5 + _a5), "needs_not_read": []}
    _p10 = needs_html(_s10)
    _h10 = [html.unescape(h) for h in re.findall(r"<h2>(.*?)</h2>", _p10)]
    _pos = {h: _p10.find(f"<h2>{html.escape(h)}</h2>") for h in _h10}

    def _page_group(ref):
        at = _p10.find(f">{html.escape(ref)}<")
        before = [h for h in _h10 if -1 < _pos[h] < at]
        return ("blocking" if before[-1].startswith(_BH) else "waiting") if before else None
    case("comp-suite 5.10: --print and the page agree — the same two headings, the same items under each",
         (_h10 == [ln for ln in needs_lines(_s10) if ln.startswith("NEEDS YOU")],
          [(r, _page_group(r)) for r, _ in _under(needs_lines(_s10))] == _under(needs_lines(_s10)),
          [g for _, g in _under(needs_lines(_s10))]),
         (True, True, ["blocking", "waiting", "waiting"]))
    # backlog #902 (owner 12-10, option A): one empty group — READ, then NOT READ — beside a group that holds an item
    _s902 = [{"needs": consolidate(_a5), "needs_not_read": nr} for nr in ([], ["backlog: z — NOT READ"])]
    _u902 = _WH + ": NOT READ — a source it depends on could not be read, so empty is not an all-clear"
    case("⭐ backlog #902 FALSIFIER: an empty group that was READ is a quiet line, never a heading; the same group NOT READ "
         "stays a heading — and both groups keep --print's words and order — two inputs, ONE case",
         [([(tag, html.unescape(t)) for tag, t in re.findall(r'<(h2|p class="quiet")>(.*?)</', needs_html(s))],
           [ln for ln in needs_lines(s) if ln.startswith("NEEDS YOU")]) for s in _s902],
         [([("h2", _BH + ": 1"), ('p class="quiet"', _WH + ": nothing")], [_BH + ": 1", _WH + ": nothing"])]
         + [([("h2", _BH + ": 1"), ("h2", _u902)], [_BH + ": 1", _u902])])
    case("⭐ Y7: the page says it REPLAYS a snapshot, when, and how to refresh it",
         ('This page replays the snapshot taken at <time class="replayed">t</time>' in _pg,
          "python3 scripts/regen-pages.py --page goal-tree" in _pg,
          _pg.index('class="replay"') < _pg.index('<section class="needs')), (True, True, True))
    case("Y7: a live NEEDS YOU read is named as live",
         "NEEDS YOU is read live at <time>t2</time>" in render_page([_nd], "t", dict(_ns, at="t2")), True)
    case("a live read's needs are shown over the newest snapshot's",
         "nothing waits on you" in render_page([_nd], "t", _ns), True)

    # ── PLANS NOT TICKED CLOSED: the work-lines job, absorbed (backlog #389) ─────────────────
    _wl = _sibling("gen-work-lines")
    _pf = [_wl.parse_plan("ship", "<!-- parent: - -->\n<!-- serving: ship the page -->\n- [x] a", "2026-10-20"),
           _wl.parse_plan("kid", "<!-- parent: ship -->\n- [x] a\n- [ ] b", "2026-10-22"),
           _wl.parse_plan("fin", "<!-- parent: - -->\n- [x] a", "2026-10-25"),
           _wl.parse_plan("bare", "- [ ] a\n- [ ] b\n- [ ] c", "2026-10-21"),
           _wl.parse_plan("nosteps", "# just a title", "2026-10-26")]
    _op = open_plans(_pf, _wl)
    case("⭐ #389: every plan in a line that still owes something is listed, with ITS progress and the "
         "LINE's objective; finished and step-less plans are not",
         [(p["plan"], p["ticked"], p["total"], p["line"], p["serving"], p["parent"]) for p in _op],
         [("kid", 1, 2, "ship", "ship the page", "ship"), ("bare", 0, 3, "bare", None, None)])
    case("#389: newest first, by the plan file's last touch",
         [p["touched"] for p in _op], ["2026-10-22", "2026-10-21"])
    case("#389: a link rebuilt from transcripts is marked reconstructed",
         open_plans([_wl.parse_plan("p", "<!-- parent: - -->\n- [ ] a", "t"),
                     _wl.parse_plan("q", "<!-- parent: p -->\n<!-- parent-source: transcript x -->\n- [ ] a",
                                    "t")], _wl) and {x["plan"]: x["reconstructed"] for x in open_plans(
             [_wl.parse_plan("p", "<!-- parent: - -->\n- [ ] a", "t"),
              _wl.parse_plan("q", "<!-- parent: p -->\n<!-- parent-source: transcript x -->\n- [ ] a", "t")],
             _wl)}, {"p": False, "q": True})
    case("#389: nothing owing is an empty list", open_plans(_pf[2:3], _wl), [])
    case("#389: a plan whose recorded parent no longer exists says so, instead of reading as a new line",
         [p["parent"] for p in open_plans([_wl.parse_plan("lost", "<!-- parent: gone -->\n- [ ] a", "t")], _wl)],
         ["gone (no longer exists)"])
    import types as _types
    _wl_up = _types.SimpleNamespace(build_forest=_wl.build_forest, line_state=_wl.line_state,
                                    plan_key=_wl.plan_key, label=lambda r: r["slug"].upper())
    case("#389: names are the plan READER's labels, never re-derived here",
         [(p["plan"], p["line"], p["parent"]) for p in open_plans(_pf, _wl_up)],
         [("KID", "SHIP", "SHIP"), ("BARE", "BARE", None)])
    _ps = derive(goals, dict(src(needs=[]), plans=_op, plan_notes=["a checkout could not be read"]), "t")
    _pt = tree_lines(_ps)
    case("⭐ #389: the tree draws the plans section, one line per plan, objective included",
         ([ln for ln in _pt if ln.startswith("PLANS NOT TICKED CLOSED")][:1] != [],
          any(ln.startswith("├─ kid · (1/2 ticked by hand · NOT VERIFIED) · 2026-10-22 · branched from ship · line ship: \"ship the page\"")
              for ln in _pt),
          "⚠ plans: a checkout could not be read" in _pt), (True, True, True))
    _ps2 = dict(_ps, plans=[dict(_op[0], ticked=2), {**_op[1], "plan": "new-one", "id": "new-one"}])
    case("#389: the timeline reports a plan's progress, a new owing plan, and one no longer owing",
         sorted(c for c in changes(_ps, _ps2) if c.startswith("plan")),
         ["plan no longer owing: bare", "plan not ticked closed, new: new-one (0/3 ticked by hand · NOT VERIFIED)",
          "plan progress: kid 1/2 → 2/2 (ticked by hand · NOT VERIFIED)"])
    # ⟳ r1 X4 (Codex's collision): `kid` held in main AND a worktree, beside a literal `kid @ main.md` in
    # main. Two records display as `kid @ main`; ticking the LITERAL file must still read as progress.
    _c1 = {**_wl.parse_plan("kid", "- [ ] a\n- [ ] b", "2026-10-01"), "key": ("/m", "kid"), "where": "main"}
    _c2 = {**_wl.parse_plan("kid @ main", "- [ ] a\n- [ ] b", "2026-10-01"), "key": ("/m", "kid @ main")}
    _c3 = {**_wl.parse_plan("kid", "- [ ] a", "2026-10-01"), "key": ("/w", "kid"), "where": "wt"}
    _before = open_plans([_c1, _c2, _c3], _wl)
    # Ticking the main checkout's `kid` — the record a label-keyed dict overwrites with the literal
    # `kid @ main.md`, measured: keyed by label, this progress vanished from the timeline.
    _c1t = {**_wl.parse_plan("kid", "- [x] a\n- [ ] b", "2026-10-01"), "key": ("/m", "kid"), "where": "main"}
    _after = open_plans([_c1t, _c2, _c3], _wl)
    case("⭐ #389 r1 X4: two plans that DISPLAY alike stay two records, keyed by (checkout, slug)",
         (sorted(p["plan"] for p in _before), len({_plan_id(p) for p in _before})),
         (["kid @ main", "kid @ main", "kid @ wt"], 3))
    case("⭐ #389 r1 X4: ticking one of two alike-labelled plans IS progress in the timeline, not a wording change",
         [c for c in changes(dict(_ps, plans=_before), dict(_ps, plans=_after)) if c.startswith("plan")],
         ["plan progress: kid @ main 0/2 → 1/2 (ticked by hand · NOT VERIFIED)"])
    case("⭐ #389: the page links the FROZEN work-lines archive",
         f'<a href="{WORK_LINES_ARCHIVE}">the work-lines archive</a>' in render_page([_ps], "t"), True)

    # ── rendering ────────────────────────────────────────────────────────────────────────────
    txt = "\n".join(tree_lines(snap))
    case("--print leads with the NEEDS YOU block, then the tree",
         [ln.split(" — ")[0] for ln in render_text(snap).splitlines()[:3]],
         ["NEEDS YOU", "", 'GOAL 1 · alpha-one (2026-10-26 09:51) "do the first thing"'])
    case("the tree's root is the goal's own words, quoted, with its time",
         txt.splitlines()[0], 'GOAL 1 · alpha-one (2026-10-26 09:51) "do the first thing"')
    case("each relation is a branch, and the last one closes with └─",
         [ln for ln in txt.splitlines()[:8] if ln.startswith(("├─", "└─"))], ["├─ fix", "└─ side"])
    case("a leaf carries its glyph, refs, what and derived detail",
         "│  ├─ ✅ backlog #10, PR #20 · the first fix — merged time unread · aaaa111" in txt, True)
    case("the undeclared section is drawn", "UNDECLARED — open PRs no goal names" in txt, True)
    case("a tree drawn from a later snapshot shows ITS states",
         any("✅ PR #21 · an aside — merged time unread · dddd444" in ln for ln in tree_lines(flipped)), True)
    case("a CANNOT RUN source is printed in the tree",
         "⚠ CANNOT RUN — gh: gh pr list" in render_text(derive(goals, gh_down, "t")), True)
    case("PR refs link to GitHub, backlog refs to the backlog page",
         [h for _, h in segments("PR #20 and backlog #10", "o/r") if h],
         ["https://github.com/o/r/pull/20", "/backlog-table#i10"])
    case("with no repo read, a PR ref is plain text, never a guessed URL",
         [h for _, h in segments("PR #20", None)], [None])
    case("text in the tree is escaped", "&lt;b&gt;" in _html_line("<b> PR #1", "o/r"), True)
    # ── backlog #470: the live tree emits `t-<kind>-<N>` ids, ONCE per key, and past trees emit none.
    _ids = set()
    _two = _html_line("PR #20 and backlog #10", "o/r", _ids) + _html_line("PR #20 again", "o/r", _ids)
    case("the live tree gives a key its id at its FIRST occurrence only",
         (_two.count('id="t-pr-20"'), _two.count('id="t-backlog-10"')), (1, 1))
    case("...and the id is on the link to that key",
         '<a id="t-pr-20" href="https://github.com/o/r/pull/20">PR #20</a>' in _two, True)
    case("a PR with no repo still carries its id, on plain text",
         _html_line("PR #20", None, set()), '<span id="t-pr-20">PR #20</span>')
    case("without an id set, no id is emitted (a timeline's past tree)",
         'id=' in _html_line("PR #20 and backlog #10", "o/r"), False)
    log2 = [snap, flipped]
    page = render_page(log2, "2026-10-28 07:00")
    case("the page's ids are unique: the live tree has them, the timeline's trees do not",
         (page.count('id="t-pr-20"'), len(re.findall(r'id="(t-[^"]+)"', page))
          == len(set(re.findall(r'id="(t-[^"]+)"', page)))), (1, True))
    case("the page states its build time and the newest snapshot's time",
         ("<time>2026-10-28 07:00</time>" in page,
          '<time class="newest">2026-10-28 06:00</time>' in page), (True, True))
    case("⭐ the CURRENT tree is the newest snapshot, drawn above the timeline",
         page.index("Now") < page.index("Timeline") and
         page.index("✅ <a") < page.index("Timeline"), True)
    case("the timeline is newest first",
         page.index("<time>2026-10-28 06:00</time>") < page.index("<time>2026-10-28 04:00</time>"),
         True)
    case("every snapshot expands to its full tree", page.count('<div class="tree">'), 3)
    case("a log of ONE snapshot renders it as current and as the first timeline entry",
         render_page([snap], "t").count('<span class="story">The first snapshot.</span>'), 1)
    # owner 2026-11-05 17:28: ONE sentence per entry, naming the work; the change lines muted beneath
    case("timeline story: each kind is named by its ref — landed, added, moved with its new state, removed, a goal",
         story(["goal added: product", "[fix] PR #511 · recap: open → ✅ merged — e5f6",
                "added [fix] backlog #517 · split: ⬜ next", "[fix] backlog #511 · x: next → ❌ blocked — the reset",
                "removed [side] PR #9"]),
         "Goal opened: product; landed PR #511; added backlog #517; moved backlog #511 → blocked; removed PR #9.")
    case("timeline story: a detail that SAYS '→ ✅ merged' is not a landing, and a detail-only change is not a move "
         "(r1 P2)", story(["[fix] PR #20 · w: open → ⏳ open — notes: x → ✅ merged — y",
                           "[fix] PR #21 · w: merged → ✅ merged — sha changed"]), "2 threads' details changed.")
    case("timeline story: a plan newly owed, one no longer owing and progress are three different words (r1 P2)",
         story(["plan not ticked closed, new: a (0/3)", "plan no longer owing: b", "plan progress: c 1/3 → 2/3"]),
         "A plan newly owing; a plan no longer owing; plan progress.")
    case("timeline story: past three refs it counts the rest, so one sentence stays one line",
         story([f"added [fix] PR #{n} · w: ⬜ next" for n in (1, 2, 3, 4, 5)]), "Added PR #1, PR #2, PR #3 and 2 more.")
    case("timeline story: the asks and the agenda are told by kind",
         story(["needs you, new: backlog #9 (backlog)", "needs you, new: PR #8 (dashboard)",
                "needs you, cleared: PR #7 (ledger)", "agenda recorded: set t, 2 step(s)"]),
         "2 new asks for you; an ask cleared; the agenda changed.")
    case("timeline story, from the REAL producer: a wording-only snapshot says so, never '1 change(s)' (r3 P2)",
         story(changes(_a0, dict(_a0, at="T9"))) if changes(_a0, dict(_a0, at="T9")) == [NO_READER_CHANGE] else "n/a",
         "No change a reader would see; only the wording moved.")
    # backlog #520: a tree that differs in its stored WORDING alone (the thread's text), not merely in `at`
    _w1 = derive(parse_threads('## GOAL g\n> 2026-01-01 00:00 "q"\n- fix · backlog #10 · tracked, reworded\n'), src(), "T3")
    case("backlog #520: two snapshots whose stored trees differ only in a thread's wording tell 'no change a reader "
         "would see', through the real derive and changes()",
         (_a0 != dict(_w1, at=_a0["at"]), changes(_a0, _w1), story(changes(_a0, _w1))),
         (True, [NO_READER_CHANGE], "No change a reader would see; only the wording moved."))
    # a thread first seen ALREADY merged landed in that interval — "added" alone hid the landing (seen 11-05 18:55)
    case("timeline story: a thread added already merged is told as landed, not merely added",
         story(["added [fix] backlog #519: ✅ merged 11-05 18:50 · 5408912 via PR #514",
                "added [fix] backlog #520: ⬜ next"]), "Landed backlog #519; added backlog #520.")
    case("timeline story: a line of no known kind still yields a sentence — a count, never an empty summary",
         story(["something new"]), "1 change(s).")
    _tl = render_page([snap] * (TIMELINE_SHOWN + 2), "t")
    case("the timeline entry's summary is the story; its change lines sit muted inside, not in the summary",
         ('<span class="story">The first snapshot.</span></summary><ul class="lines"><li>first snapshot</li>' in _tl,
          "change(s): first snapshot" in _tl), (True, False))
    case("past the newest TIMELINE_SHOWN entries the rest fold into ONE older block, which counts them",
         (_tl.count('<details class="older">'), "2 older snapshot(s), back to" in _tl,
          _tl.split('class="older"')[0].count('<details class="snap">')), (1, True, TIMELINE_SHOWN))
    case("...and the older block closes after the oldest entry, so the page's tags balance",
         _tl.count("<details") == _tl.count("</details>"), True)
    case("a timeline no longer than TIMELINE_SHOWN has no older block",
         '"older"' in render_page([snap] * TIMELINE_SHOWN, "t"), False)
    case("a failed live read is announced above the tree, with its reason",
         "could NOT run, so it was not logged: gh: gh pr list" in
         render_page(log2, "t", derive(goals, gh_down, "2026-10-28 08:00")), True)
    def _wired(page):
        try:
            page_chrome.assert_wired(page, "goal-tree self-test")
            return True
        except SystemExit:
            return False

    # The tray is lifted from a TRACKED explainer, so the case does not depend on what ~/explainers holds.
    _bc = _sibling("brief-compose")
    tray_src = next((f for f in sorted((ROOT / "docs" / "explainers").glob("*.html"), reverse=True)
                     if _bc.TRAY_BEGIN in (t := f.read_text(encoding="utf-8", errors="ignore"))
                     and _bc.has_tray(t)), None)
    case("CANNOT RUN guard: a tracked explainer with a marked Ask tray exists to lift from",
         tray_src is not None, True)
    # ⛔ backlog #871: every page a DIRECT write_page call wrote is read through `_rt`, so a mutant that makes
    # write_page write nothing turns these cases red instead of ending the suite body at a FileNotFoundError (the
    # shard-63 shape PR #718 fixed for `main`-written pages). Where "" (or the False/None a read of it gives) could
    # equal what an element expects, the same case holds an element only an EXISTING file satisfies (R1-CX-M1/M2),
    # so a missing page is red on its own.
    _rt = lambda p: p.read_text() if p.is_file() else ""
    with tempfile.TemporaryDirectory() as d:
        out = pathlib.Path(d) / "p.html"
        why = write_page(out, log2, "2026-10-28 07:00", tray_source=tray_src and str(tray_src))
        built = _rt(out)
        (pathlib.Path(d) / "a.json").write_text(json.dumps({"answers": [
            {"key": "goal:long-gone", "asked": "10-01 09:00", "q": "where did it go?", "a": "kept"}]}))
        (pathlib.Path(d) / "b.json").write_text("{")
        write_page(pathlib.Path(d) / "pa.html", log2, "2026-10-28 07:00", tray_source=tray_src and str(tray_src),
                   answers_path=pathlib.Path(d) / "a.json")
        with contextlib.redirect_stderr(io.StringIO()) as _err:
            write_page(pathlib.Path(d) / "pb.html", log2, "2026-10-28 07:00", tray_source=tray_src and str(tray_src),
                       answers_path=pathlib.Path(d) / "b.json")
        _pa, _pb = (_rt(pathlib.Path(d) / n) for n in ("pa.html", "pb.html"))
        case("⛔ write_page reads the answers file it is GIVEN: an orphan lands under Older questions on the written "
             "page; an unreadable one is said on the page AND on stderr",
             ("💬 Older questions (1)" in _pa, "where did it go?" in _pa,
              "Answers to questions asked here are NOT shown: b.json is unreadable" in _pb,
              "answers NOT shown — b.json is unreadable" in _err.getvalue()),
             (True, True, True, True))
        case("the written page is chrome-wired (theme palettes and the Refresh button)",
             (page_chrome.missing_palettes(built), 'data-page="goal-tree"' in built), ([], True))
        # ⭐ owner 2026-11-11: the goal-tree page had no Ask tray. It is LIFTED, so it posts where every tray does.
        case("⛔ the written page carries the Ask tray, lifted by brief-compose — and says so",
             (why, _bc.has_tray(built), built.count('id="tray"'), _bc.TRAY_BEGIN in built,
              "/questions" in built), ("", True, 1, True, True))
        case("...the lifted page is still ONE chrome bar, wired, with the goal tree's own Refresh",
              (built.count('id="chrome-theme"'), built.count('data-page="goal-tree"'),
              _wired(built), "<title>Goal tree</title>" in built,
              built.lower().startswith("<!doctype html>")), (1, 1, True, True, True))
        notray = pathlib.Path(d) / "plain.html"
        notray.write_text("<title>x</title><style>body{}</style><p>no tray here</p>", encoding="utf-8")
        out_no = pathlib.Path(d) / "no.html"
        why_no = write_page(out_no, log2, "2026-10-28 07:00", tray_source=str(notray))
        plain = _rt(out_no)
        case("⛔ a source with no tray: the page is STILL written, chrome-wired, without a tray, and the reason returned",
             (bool(why_no), "no Ask tray" in why_no, _bc.has_tray(plain), page_chrome.missing_palettes(plain),
              'data-page="goal-tree"' in plain, plain.lower().startswith("<!doctype html>")),
             (True, True, False, [], True, True))
        rep = page_report(out_no, "headline\nthe actionable line")
        case("⛔ --page says the tray is missing, with EVERY line of the reason",
             (len(rep) > 1 and rep[1].startswith("⚠  WITHOUT the Ask tray"), "   the actionable line" in rep,
              page_report(out, "") == [f"goal tree page -> {out}  (Ask tray lifted)"]), (True, True, True))
        # ⛔ r1 B: the tray is asked of the FILE — a compose that exits 0 and writes no tray is a reason, not success
        shim = pathlib.Path(d) / "compose-shim.py"
        shim.write_text("import sys, pathlib\na = sys.argv\n"
                        "pathlib.Path(a[a.index('--out') + 1]).write_text("
                        "pathlib.Path(a[a.index('--content') + 1]).read_text())\n", encoding="utf-8")
        out_shim = pathlib.Path(d) / "shim.html"
        why_shim = write_page(out_shim, log2, "2026-10-28 07:00", composer=[sys.executable, str(shim)])
        case("⛔ r1 B: brief-compose exiting 0 with NO tray on disk is reported, and the page is still written",
             (why_shim.startswith("brief-compose exited 0 but"), "carries no Ask tray" in why_shim,
              _rt(out_shim).lower().startswith("<!doctype html>")), (True, True, True))
        # ⛔ r1 A, end to end: a malformed answers file never stops the page being written
        (pathlib.Path(d) / "n.json").write_text(json.dumps({"answers": None}))
        out_n = pathlib.Path(d) / "n.html"
        with contextlib.redirect_stderr(io.StringIO()) as _errn:
            _wn = _never_raises(lambda: write_page(out_n, log2, "2026-10-28 07:00", tray_source=tray_src and str(tray_src),
                                                   answers_path=pathlib.Path(d) / "n.json"))
        case("⛔ r1 A: `answers: null` — the page is STILL written and says why, on the page and on stderr",
             (_wn, out_n.is_file() and "NOT shown: n.json: `answers` is NoneType" in out_n.read_text(),
              "n.json: `answers` is NoneType" in _errn.getvalue()), ("", True, True))
        out_down = pathlib.Path(d) / "sub" / "down.html"
        write_page(out_down, [snap], "2026-10-28 08:30", derive(goals, gh_down, "2026-10-28 08:30"),
                   tray_source=tray_src and str(tray_src))
        case("write_page creates its directory and carries the failed live read",
             ("could NOT run" in _rt(out_down), "<time>2026-10-28 08:30</time>" in
              _rt(out_down)), (True, True))
        # ⛔ backlog #847: at 27 MB the compose took 83 s against COMPOSE_TIMEOUT 30, so the tray was dropped and the
        # reason went only to the Refresh's log. The compose's INPUT must not grow with the timeline — asked of what
        # the composer RECEIVES, at two log sizes, through a recording composer. (The composer writes into a private
        # directory now, R1-L3, so the shim records into `d` by its output's NAME.)
        import subprocess
        _D = pathlib.Path(d)
        rec = _D / "record-shim.py"
        rec.write_text("import sys, pathlib\na = sys.argv\nc = pathlib.Path(a[a.index('--content') + 1]).read_text()\n"
                       f"pathlib.Path({str(_D)!r}, pathlib.Path(a[a.index('--out') + 1]).name + '.seen').write_text(c)\n"
                       "pathlib.Path(a[a.index('--out') + 1]).write_text(c)\n", encoding="utf-8")
        _small, _big = (log2 * TIMELINE_SHOWN)[:TIMELINE_SHOWN + 2], (log2 * (TIMELINE_SHOWN + 40))[:TIMELINE_SHOWN + 42]
        _seen, _checked = [], []
        _aw = page_chrome.assert_wired

        def _rec_aw(page, where, **kw):
            _checked[-1].append((len(page), '<details class="snap">' in page))
            return _aw(page, where, **kw)
        page_chrome.assert_wired = _rec_aw
        try:
            for _n, _lg in (("s.html", _small), ("b.html", _big)):
                _checked.append([])
                write_page(_D / _n, _lg, "2026-10-28 07:00", composer=[sys.executable, str(rec)])
                _seen.append((_D / (_n + ".seen")).read_text() if (_D / (_n + ".seen")).is_file() else None)
        finally:
            page_chrome.assert_wired = _aw
        case("⛔ backlog #847: the composer's input does NOT carry the timeline, so its size does not grow with the log "
             "(40 more snapshots change it by under 64 bytes, and no timeline entry reaches it)",
             (None not in _seen and abs(len(_seen[1]) - len(_seen[0])) < 64,
              None not in _seen and '<details class="snap">' in _seen[1]), (True, False))
        # ⛔ R1-H1: goal-tree's OWN chrome check ran on the whole 26.5 MB fragment (24-26 s of a 38.9 s build, ~10 HTML
        # parses). It must check an input that does not grow with the timeline either — asked of what it RECEIVES.
        case("⛔ backlog #847 R1-H1: goal-tree's chrome check (assert_wired) runs ONCE per build on an input that does "
             "NOT grow with the log (40 more snapshots change it by under 64 bytes, and no timeline entry reaches it)",
             ([len(c) for c in _checked], all(_checked) and abs(_checked[1][0][0] - _checked[0][0][0]) < 64,
              any(s for c in _checked for _, s in c)), ([1, 1], True, False))
        # ...and the page the reader gets is the page a WHOLE compose gives: the same bytes, the timeline included.
        # ⛔ R1-L1: the reference is an INDEPENDENT whole compose of the page's input (`page_fragment`), not of the
        # side file the same build wrote; and the composer is wrapped, so the case also sees that the build took the
        # SPLIT path (with the split disabled both are whole composes, equal, and only the wrapper's record differs).
        # ⛔ R1-L3: the wrapper also reads the SERVED path after brief-compose has finished — it must still be the page
        # planted before the build — and the final page replaces it by ONE rename (a new inode, no temp file left).
        _ap = _D / "a.json"
        _split_out = _D / "split.html"
        _split_out.write_text("OLD PAGE", encoding="utf-8")
        _ino, _mode = _split_out.stat().st_ino, _split_out.stat().st_mode & 0o777
        _wrap = _D / "compose-wrap.py"
        _wrap.write_text(
            "import sys, pathlib, subprocess\na = sys.argv\n"
            f"D = pathlib.Path({str(_D)!r})\n"
            "(D / 'wrap.seen').write_text(pathlib.Path(a[a.index('--content') + 1]).read_text())\n"
            f"r = subprocess.run([sys.executable, {str(SCRIPTS / 'brief-compose.py')!r}] + a[1:])\n"
            f"(D / 'served-during').write_text(pathlib.Path({str(_split_out)!r}).read_text())\n"
            "sys.exit(r.returncode)\n", encoding="utf-8")
        _why_split = write_page(_split_out, _small, "2026-10-28 07:00", tray_source=tray_src and str(tray_src),
                                answers_path=_ap, composer=[sys.executable, str(_wrap)])
        _ref_frag = _D / "ref-whole-fragment.html"
        _ref_frag.write_text(page_fragment(_small, "2026-10-28 07:00", None, *load_answers(_ap)), encoding="utf-8")
        _full_out = _D / "ref-whole.html"
        subprocess.run([sys.executable, str(SCRIPTS / "brief-compose.py"), "--content", str(_ref_frag),
                        "--slug", "goal-tree", "--title", PAGE_TITLE, "--out", str(_full_out),
                        "--source", str(tray_src)], capture_output=True, text=True, timeout=120)
        _norm = lambda p: re.sub(r"generated <time>[^<]*</time>", "", p.read_text()) if p.is_file() else None
        _side = _D / "split.fragment.html"
        case("⛔ backlog #847: the split compose writes the SAME page a whole compose writes (time stamp aside), "
             "tray and every timeline entry included, the composer received NO timeline, and the fragment beside "
             "the page is this build's WHOLE one",
             (_why_split, _norm(_split_out) == _norm(_full_out), _bc.has_tray(_rt(_split_out)),
              _rt(_split_out).count('<details class="snap">'),
              # backlog #871 R1-CX-M2: asked positively, so a composer that never ran (no wrap.seen) is red
              (_D / "wrap.seen").is_file() and '<details class="snap">' not in _rt(_D / "wrap.seen"),
              _side.is_file() and _side.read_text() == _ref_frag.read_text()),
             ("", True, True, len(_small), True, True))
        # ⛔ backlog #851: the fragment beside the page, and the page, each tell the Ask answerer that THIS script
        # rebuilds them — so an ask on the goal tree never recomposes the whole fragment or writes an answer a Refresh
        # would erase (the answerer's own suite holds what it does with the mark). Asked of the files written.
        # ⛔ land-1208b: a MISSING file is this case's red, never a FileNotFoundError that ends the suite body before
        # the backlog #847 R1-M1 case below can go red for the mutant that stops writing the fragment (CI shard 65).
        case("⛔ backlog #851: the fragment written beside the page, and the page, name goal-tree.py as their "
             "generator to the Ask answerer",
             tuple(ask_answerer.regenerated_by(p.read_text()) if p.is_file() else f"no file {p.name}"
                   for p in (_side, _split_out)),
             ("goal-tree.py", "goal-tree.py"))
        case("⛔ backlog #847 R1-L3: the served page is never written in place — still the old page after brief-compose "
             "finished, then replaced by ONE rename (a new inode, the old file's mode kept), and no temp file is left beside it",
             (_rt(_D / "served-during"), _split_out.is_file() and _split_out.stat().st_ino != _ino,
              _split_out.is_file() and _split_out.stat().st_mode & 0o777 == _mode,
              sorted(p.name for p in _D.iterdir() if p.name.startswith("split") or ".partial" in p.name)),
             ("OLD PAGE", True, True, ["split.fragment.html", "split.html"]))
        # ⛔ backlog #847, the class: a tray-less page must SAY so ON THE PAGE, not only in the Refresh's log.
        case("⛔ backlog #847: a tray-less page says WHY on the page itself",
             ("built WITHOUT the Ask tray" in plain, "no Ask tray" in plain), (True, True))
        # ⛔ R1-M1 + R1-L2: EVERY tray-less path leaves beside the page THIS build's whole fragment — never an older
        # build's (planted as STALE), never brief-compose's timeline-less shell — and keeps the timeline on the page.
        # Seams 0 and 2 come from composers that DO lift a tray, so only the seam count makes them tray-less (a
        # `!= 1` -> `> 1` mutant ships the zero-seam page with a tray, no timeline and no warning).
        _tray_text = tray_src.read_text(encoding="utf-8") if tray_src else ""
        _seam = TIMELINE_BEGIN + TIMELINE_END
        _shims = {
            "rc1": "import sys\nsys.exit(1)\n",
            "notray": "import sys, pathlib\na = sys.argv\npathlib.Path(a[a.index('--out') + 1]).write_text("
                      "pathlib.Path(a[a.index('--content') + 1]).read_text())\n",
            "seam0": "import sys, pathlib\na = sys.argv\npathlib.Path(a[a.index('--out') + 1]).write_text("
                     f"pathlib.Path({str(tray_src)!r}).read_text())\n",
            "seam2": "import sys, pathlib\na = sys.argv\npathlib.Path(a[a.index('--out') + 1]).write_text("
                     f"pathlib.Path({str(tray_src)!r}).read_text() + {_seam * 2!r})\n",
            "slow": "import time\ntime.sleep(10)\n",
        }
        _want_side = page_fragment(log2, "2026-10-28 07:00", None, *load_answers(_ap))
        _trayless = {}
        _ct = COMPOSE_TIMEOUT
        globals()["COMPOSE_TIMEOUT"] = 1        # the timeout path, in a second rather than thirty
        try:
            for _k, _src in _shims.items():
                (_D / f"tl-{_k}.py").write_text(_src, encoding="utf-8")
                _o = _D / f"tl-{_k}.html"
                (_D / f"tl-{_k}.fragment.html").write_text("STALE", encoding="utf-8")
                _w = write_page(_o, log2, "2026-10-28 07:00", answers_path=_ap,
                                composer=[sys.executable, str(_D / f"tl-{_k}.py")])
                _pg = _rt(_o)
                _trayless[_k] = (bool(_w), 'id="tray-missing"' in _pg, _pg.count('<details class="snap">'),
                                 _rt(_D / f"tl-{_k}.fragment.html") == _want_side)
        finally:
            globals()["COMPOSE_TIMEOUT"] = _ct
        case("⛔ backlog #847 R1-M1: on EVERY tray-less path (rc 1, rc 0 with no tray, seam 0, seam 2, a timeout) the "
             "page says why, keeps the timeline, and the fragment beside it is THIS build's whole one, never a stale one",
             _trayless, {k: (True, True, len(log2), True) for k in _shims})
        # the seam branch's own reasons, so a seam failure is never reported as some other failure
        case("⛔ backlog #847 R1-L2: zero and two seams are each named as the seam count",
             tuple("holds the timeline seam" in _rt(_D / f"tl-{k}.html") and f" {n} times" in
                   _rt(_D / f"tl-{k}.html") for k, n in (("seam0", 0), ("seam2", 2))), (True, True))
        # ⛔ R1-L3's own risk: brief-compose writes into a private directory, so its `--out` is not the served page.
        # write_page names the served page with `--exclude` (Phase 6), and this case proves the skip crosses the
        # process boundary — or the served goal-tree page (newest, with a tray) would re-lift its own tray for good.
        # Driven against a temp served root; with an EMPTY root it is a tray-less path.
        _root = _D / "served-root"
        _root.mkdir()
        _old = _root / "older.html"
        _old.write_text(_tray_text, encoding="utf-8")
        os.utime(_old, (1_600_000_000, 1_600_000_000))
        _gt = _root / "goal-tree.html"
        _gt.write_text(_tray_text.replace(_bc.TRAY_BEGIN, _bc.TRAY_BEGIN + "/* SELF-LIFT */", 1), encoding="utf-8")
        _empty = _D / "empty-root"
        _empty.mkdir()
        _env = os.environ.get("EXPLAINER_SERVE_ROOT")
        try:
            os.environ["EXPLAINER_SERVE_ROOT"] = str(_root)
            _why_self = write_page(_gt, log2, "2026-10-28 07:00", answers_path=_ap)
            os.environ["EXPLAINER_SERVE_ROOT"] = str(_empty)
            _why_none = write_page(_empty / "goal-tree.html", log2, "2026-10-28 07:00", answers_path=_ap)
        finally:
            if _env is None:
                os.environ.pop("EXPLAINER_SERVE_ROOT", None)
            else:
                os.environ["EXPLAINER_SERVE_ROOT"] = _env
        _gtp, _nonep = _rt(_gt), _rt(_empty / "goal-tree.html")
        case("⛔ backlog #847 R1-L3: with no --source the tray is lifted from ANOTHER served page, never the goal-tree "
             "page being replaced; an empty served root is a tray-less page that says why, with this build's fragment",
             (_why_self, _bc.has_tray(_gtp), "SELF-LIFT" in _gtp, "no page in" in _why_none,
              'id="tray-missing"' in _nonep, _rt(_empty / "goal-tree.fragment.html") == _want_side),
             ("", True, False, True, True, True))
        # ⛔ backlog #847 R3-M1 (Phase 6, candidate (c)): the tray search runs in the brief-compose CHILD, so a candidate
        # it cannot stat or read is that child's crash — a tray-less page that says why, never a raise from write_page
        # and never no page. Two candidates, each newer than the one tray page so the search reaches it first: a
        # DANGLING link (its stat fails while the candidates are sorted) and an UNREADABLE one (a directory named
        # `*.html`: its read fails whoever runs the suite, where a mode-000 file is readable to root). The reason is
        # ONE readable line naming the error, never the child's raw multi-line traceback.
        _bad = {}
        for _k in ("dangling", "unreadable"):
            _br = _D / f"bad-root-{_k}"
            _br.mkdir()
            (_br / "tray.html").write_text(_tray_text, encoding="utf-8")
            os.utime(_br / "tray.html", (1_600_000_000, 1_600_000_000))
            if _k == "dangling":
                (_br / "dead.html").symlink_to(_br / "gone.html")
            else:
                (_br / "unreadable.html").mkdir()
            try:
                os.environ["EXPLAINER_SERVE_ROOT"] = str(_br)
                _wb = _never_raises(lambda: write_page(_br / "goal-tree.html", log2, "2026-10-28 07:00",
                                                       answers_path=_ap))
            finally:
                if _env is None:
                    os.environ.pop("EXPLAINER_SERVE_ROOT", None)
                else:
                    os.environ["EXPLAINER_SERVE_ROOT"] = _env
            _bp = (_br / "goal-tree.html").read_text() if (_br / "goal-tree.html").is_file() else ""
            _bad[_k] = (isinstance(_wb, str) and bool(_wb), 'id="tray-missing"' in _bp, _bc.has_tray(_bp),
                        isinstance(_wb, str) and "\n" not in _wb and "Traceback" not in _wb,
                        isinstance(_wb, str) and ("FileNotFoundError" if _k == "dangling" else "IsADirectoryError") in _wb)
        case("⛔ backlog #847 R3-M1: a dangling or an unreadable candidate in the served root gives a tray-less page "
             "saying why in ONE line naming the error — never a raise, never no page",
             _bad, {"dangling": (True, True, False, True, True), "unreadable": (True, True, False, True, True)})
        # ⛔ backlog #847 R2-L1: a SYMLINKED served path keeps its link; the link's target gets the new page.
        _tgt, _lnk = _D / "link-target.html", _D / "link-served.html"
        _tgt.write_text("OLD", encoding="utf-8")
        _lnk.symlink_to(_tgt)
        _replace_into(_lnk, "NEW")
        case("⛔ backlog #847 R2-L1: replacing a symlinked served page keeps the link and writes its target",
             (_lnk.is_symlink(), _lnk.read_text(), _tgt.read_text(),
              sorted(p.name for p in _D.iterdir() if ".partial" in p.name)), (True, "NEW", "NEW", []))

    # ── collect, through a fake `run` (no git, no gh) ───────────────────────────────────────
    # backlog #862: this fake world is not a git repository, so `git cat-file --batch` is faked too: every object
    # asked is `missing` (restored after the world, below)
    _saved_batch = _git_batch
    globals()["_git_batch"] = _missing_batch

    def fake(answers):
        calls = []

        def run(cmd, cwd, timeout):
            calls.append(cmd[:3])
            for prefix, ans in answers:
                if cmd[:len(prefix)] == prefix:
                    return ans
            return 1, "unexpected command"
        return run, calls

    with tempfile.TemporaryDirectory() as d:
        r = pathlib.Path(d)
        # The ledger lives in the MAIN checkout, which is NOT `root` here — as in a worktree run.
        (r / "main" / ".claude").mkdir(parents=True)
        (r / "main" / ".git").mkdir()
        (r / "main" / ".claude" / "inflight.jsonl").write_text(
            '{"id": "build-12", "what": "w"}\n{"id": "ask-1", "what": "WAITS-ON-OWNER: decision: backlog #5 — pick A or B"}\n')
        (r / "docs").mkdir()
        (r / ASKS_REL).mkdir()   # dashboard-retire S1: the ask store, empty and READ
        (r / BACKLOG_REL).write_text(BACKLOG_FIXTURE)
        ok = [(["git", "fetch"], (0, "")),
              # backlog #862: the asks on other branches and worktrees — none, every source read: origin/master's tip
              # holds no ask store (the fake `_git_batch` below answers `missing`), no branch, no changed file
              (["git", "refs"], (0, "")), (["git", "for-each-ref"], (0, "")),
              (["git", "rev-parse", "--verify"], (0, "0" * 40 + "\n")), (["git", "--no-optional-locks"], (0, "")),
              (["git", "worktree"], (0, f"worktree {r / 'main'}\0HEAD 0123abcd\0branch refs/heads/master\0\0")),
              (["git", "rev-list"], (0, "")),     # backlog #862 R2-2: every worktree HEAD is merged into master
              (["git", "log"], (0, "abc1234\t2026-11-03 19:09\tone (backlog #10) (#20)\nabc0000\t2026-11-02 10:00\tno pr here\n")),
              (["gh", "pr", "list", "--state", "open"], (0, '[{"number": 21, "title": "t"}]')),
              (["gh", "pr", "list", "--state", "all"], (0, '[{"number": 22, "state": "CLOSED"}]')),
              (["gh", "repo"], (0, '{"nameWithOwner": "o/r"}')),
              (["git", "rev-parse"], (0, str(r / "main" / ".git") + "\n"))]
        run_ok, _ = fake(ok)
        s = collect(r, run_ok)
        case("collect reads master's subjects into PR -> SHA, skipping subjects with no PR",
             (s["merged_by_pr"], s["head"]), ({20: "abc1234"}, "abc1234"))
        _tcol = _CHECK_FEATURES.parse_features("# F\n## PRODUCT\n### chosen\nfor: C.\nproposed: 2026-11-26 08:15\n")[0]
        _scol = collect(r, run_ok, nodes=_tcol)
        case("goal node tree Task 14: collect hands its tree on, and a proposed node becomes a NEEDS YOU item",
             (s["nodes"], _scol["nodes"] is _tcol, len(_scol["needs"]) - len(s["needs"]),
              any("chosen" in str(n) for n in _scol["needs"])), (None, True, 1, True))
        case("backlog #497: collect reads each master commit's LOCAL committer minute, keyed by SHA",
             s["merged_at"], {"abc1234": "2026-11-03 19:09", "abc0000": "2026-11-02 10:00"})
        run_c, calls_c = fake(ok)
        collect(r, lambda cmd, cwd, timeout: (calls_c.append(list(cmd)), run_c(cmd, cwd, timeout))[1])
        case("backlog #497: ...asking git for the committer date in the owner's LOCAL zone, minute precision",
             [c for c in calls_c if c[:2] == ["git", "log"]][0][-2:],
             [f"--date=format-local:{MINUTE_FMT}", "--format=%h%x09%cd%x09%s"])
        run_m, _ = fake([x if x[0][:4] != ["gh", "pr", "list", "--state"] or x[0][4] != "all" else
                         (x[0], (0, '[{"number": 23, "state": "MERGED", "mergedAt": "2026-11-03T10:09:00Z", '
                                    '"mergeCommit": {"oid": "bbbb2222cccc"}}, {"number": 22, "state": "CLOSED"}]'))
                         for x in ok])
        _sm = collect(r, run_m)
        case("backlog #497: collect reads gh's mergedAt for a PR off master's log, as a local minute",
             (_sm["all_merged_at"], _sm["all_merge_sha"]),
             ({23: local_minute("2026-11-03T10:09:00Z")}, {23: "bbbb2222"}))
        case("collect reads open PRs, all PR states, the repo and the MAIN checkout's ledger",
             (sorted(s["open"]), s["all"], s["repo"], [e["id"] for e in s["ledger"]], s["errors"]),
             ([21], {22: "CLOSED"}, "o/r", ["build-12", "ask-1"], {}))
        case("⭐ NEEDS YOU gathers all three sources and merges only the one that DECLARES its decision",
             [(n["ref"], n["href"], [a["ref"] for a in n["also"]]) for n in s["needs"]],
             [("backlog #5", "/backlog-table#i5", ["ask-1"]),
              ("backlog #9", "/backlog-table#i9", []), ("backlog #10", "/backlog-table#i10", [])])
        # ── dashboard-retire S2, Task 10: the old store is no longer a source ──
        (r / "docs" / "dashboard-entries.md").write_text(
            "# Dashboard entries\n\n## 2026-10-01 [needs-you]\nPick one for backlog #5.\n", encoding="utf-8")
        _s101 = collect(r, run_ok)
        case("10.1 K4: an open ask in the OLD store contributes nothing — no item, no dashboard source",
             ([n["ref"] for n in _s101["needs"] if n["source"] not in ("backlog", "ledger")],
              "dashboard" in _s101["errors"], "dashboard" in NEEDS_SOURCES), ([], False, False))
        _real_sibling = globals()["_sibling"]

        def _no_generator(name):
            if name == "gen-dashboard":
                raise ImportError("gen-dashboard must not be loaded")
            return _real_sibling(name)
        globals()["_sibling"] = _no_generator
        try:
            _s102, _e102 = collect(r, run_ok), None
        except Exception as exc:  # noqa: BLE001 - the case reports it
            _s102, _e102 = {}, f"{type(exc).__name__}: {exc}"
        finally:
            globals()["_sibling"] = _real_sibling
        case("10.2 the goal tree no longer loads the generator: collect with gen-dashboard unloadable",
             (_e102, "dashboard" in _s102.get("errors", {})), (None, False))
        (r / "docs" / "dashboard-entries.md").unlink()
        (r / ASKS_REL / "2026-11-25-page-name.md").write_text(ASK_FIXTURE, encoding="utf-8")
        _sa1, _sa2 = collect(r, run_ok), collect(r, run_ok)
        case("3.8 an ask's ref is stable across runs: two collects on one tree, no (source, ref) diff",
             ({(n["source"], n["ref"]) for n in _sa1["needs"]} ^ {(n["source"], n["ref"]) for n in _sa2["needs"]},
              ("asks", "2026-11-25-page-name") in {(n["source"], n["ref"]) for n in _sa1["needs"]}), (set(), True))
        (r / ASKS_REL / "Foo.md").write_text("# a badly named ask\n", encoding="utf-8")
        _sa3 = collect(r, run_ok)
        _sn3 = derive(goals, _sa3, "t")
        case("3.6 K5: a PROBLEM entry marks the asks source NOT READ and KEEPS the readable ask",
             ([n["ref"] for n in _sa3["needs"] if n["source"] == "asks"], _sa3["errors"].get("asks", "").endswith(
                 " — NOT READ"), "docs/asks/Foo.md" in _sa3["errors"].get("asks", ""), needs_state(_sn3)),
             (["2026-11-25-page-name"], True, True, "items"))
        (r / ASKS_REL / "Foo.md").unlink()
        (r / ASKS_REL / "2026-11-25-page-name.md").unlink()
        (r / ASKS_REL).rmdir()
        _sa4 = collect(r, run_ok)
        _sn4 = derive(goals, dict(_sa4, needs=[]), "t")
        case("3.5 K5: a missing docs/asks is never 'nothing waits on you' — the asks source is NOT READ",
             (needs_state(_sn4), any(ln.startswith("⚠ NOT READ — asks: docs/asks/ is missing") and
                                     ln.endswith(" — NOT READ") for ln in needs_lines(_sn4)),
              "nothing waits on you" in render_text(_sn4)), ("not-read", True, False))
        (r / ASKS_REL).mkdir()
        (r / BACKLOG_REL).write_text(BACKLOG_FIXTURE)
        (r / "main" / ".claude" / "inflight.jsonl").write_text(
            '{"id": "build-12", "what": "w"}\n{"id":"pick","what":"WAITS-ON-OWNER: Choose A or B"\n')
        (r / BACKLOG_REL).write_text("# B\n")
        s_trunc = collect(r, run_ok)
        snap_trunc = derive(goals, s_trunc, "t")
        case("⛔ X1: a truncated ledger line makes the ledger NOT READ — never 'nothing waits on you'",
             (s_trunc["errors"].get("ledger", "").endswith("NOT READ"), needs_state(snap_trunc),
              "nothing waits on you" in render_text(snap_trunc)), (True, "not-read", False))
        try:
            append_if_changed(r / "trunc.jsonl", snap_trunc)
            logged = "LOGGED"
        except ValueError:
            logged = "refused"
        case("⛔ X1: ...and that snapshot is not logged", logged, "refused")
        case("...while the readable ledger entries are still used",
             [e["id"] for e in s_trunc["ledger"]], ["build-12"])
        (r / BACKLOG_REL).write_text(BACKLOG_BAD)
        case("⛔ X1: a backlog line the parser refuses makes the backlog NOT READ",
             collect(r, run_ok)["errors"].get("backlog", "").endswith("NOT READ"), True)
        _s_bad = collect(r, run_ok)
        case("⛔ backlog #484: a partly unreadable backlog leaves no fates, so a backlog leaf is CANNOT RUN",
             (_s_bad["fates"], _s_bad["fates_error"], one("- fix · backlog #10, PR #20 · f\n", _s_bad)["state"]),
             (None, "1 line(s) of docs/backlog.md the row parser could not read", "cannot"))
        (r / BACKLOG_REL).write_text(BACKLOG_FIXTURE.replace("| (t) | open |", "| (t) | done ✖ **WITHDRAWN 2026-11-02** |"))
        case("backlog #484: collect reads each row's fate from the backlog it is given",
             collect(r, run_ok)["fates"], {n: (("withdrawn", "withdrawn") if n == 8 else None) for n in range(5, 12)})
        (r / BACKLOG_REL).unlink()
        _s_gone = collect(r, run_ok)
        case("⛔ backlog #484: a missing backlog is CANNOT RUN for its rows, and named in the errors",
             (_s_gone["fates"], _s_gone["fates_error"].startswith("docs/backlog.md NOT READ (FileNotFoundError"),
              _s_gone["errors"].get("backlog", "").startswith("docs/backlog.md NOT READ")), (None, True, True))
        (r / "main" / ".claude" / "inflight.jsonl").write_text(
            '{"id": "build-12", "what": "w"}\n{"id": "ask-1", "what": "WAITS-ON-OWNER: decision: backlog #5 — pick A or B"}\n')
        (r / BACKLOG_REL).write_text(BACKLOG_FIXTURE)
        case("an owner-wait in the ledger is a need, not 'in flight under no goal'",
             [u["id"] for u in derive(goals, s, "t")["inflight_loose"]], ["build-12"])
        run_nogit, _ = fake(ok[:-1] + [(["git", "rev-parse"], (128, "not a git repository"))])
        s_nogit = collect(r, run_nogit)
        case("⛔ #389: no main checkout: the plans are NOT READ too",
             s_nogit["errors"].get("plans", "").startswith("the main checkout could not be named"), True)
        case("#389: a main checkout with no .claude/plans/ holds no plan — said as a note, not an error",
             (collect(r, run_ok)["plans"], "plans" in collect(r, run_ok)["errors"],
              any("no .claude/plans/" in n for n in collect(r, run_ok)["plan_notes"])), ([], False, True))
        (r / "main" / ".claude" / "plans").mkdir()
        _s_pl = collect(r, run_ok, read_plans=lambda d: (_pf, ["note from the reader"]))
        case("⭐ #389: collect reads the MAIN checkout's plans through the plan reader",
             ([p["plan"] for p in _s_pl["plans"]], _s_pl["plan_notes"]), (["kid", "bare"], ["note from the reader"]))
        def _boom_reader(d):
            raise ValueError("unreadable")
        case("⛔ #389: a plan reader that fails is NOT READ, never an empty list",
             collect(r, run_ok, read_plans=_boom_reader)["errors"].get("plans", "").endswith(
                 "NOT READ (ValueError: unreadable)"), True)
        (r / "main" / ".claude" / "plans").rmdir()
        case("⛔ no main checkout: the ledger is NOT READ — never read from the worktree instead",
             (s_nogit["errors"].get("ledger", "").startswith("git rev-parse"), s_nogit["ledger"]),
             (True, []))
        run_nofetch, calls = fake([(["git", "fetch"], (128, "fatal: unable to access"))] + ok[2:])
        s = collect(r / "main", run_nofetch)
        case("⛔ a failed fetch is a CANNOT RUN source, and the stale origin/master is NOT read",
             ("merged" in s["errors"], ["git", "log", "origin/master"] in calls), (True, False))
        (r / BACKLOG_REL).rename(r / "docs" / "moved.md")   # ⟳ S2: the backlog, the old store being gone
        s_nosrc = collect(r, run_ok)
        snap_nosrc = derive(goals, dict(s_nosrc, needs=[]), "t")
        case("⛔ an unreadable source is NOT READ, and an empty list is then NOT an all-clear",
             (s_nosrc["errors"].get("backlog", "").startswith(f"{BACKLOG_REL} NOT READ"),
              needs_state(snap_nosrc), "nothing waits on you" in render_text(snap_nosrc)),
             (True, "not-read", False))
        (r / "docs" / "moved.md").rename(r / BACKLOG_REL)
        run_502, _ = fake(ok[:2] + [(["gh", "pr", "list", "--state", "open"], (1, "HTTP 502"))] + ok[3:])
        case("⛔ a failed gh is a CANNOT RUN source, never an empty PR list read as 'none open'",
             collect(r, run_502)["errors"].get("gh", "").startswith("gh pr list: exited 1"), True)
        run_junk, _ = fake(ok[:2] + [(["gh", "pr", "list", "--state", "open"], (0, "not json"))] + ok[3:])
        case("⛔ unparseable gh output is CANNOT RUN too", "gh" in collect(r, run_junk)["errors"], True)

        # ── comprehensibility-suite Task 4: the documents source, through collect (no ask, no owner-wait, no row) ──
        _saved_bl, _saved_led = (r / BACKLOG_REL).read_text(), (r / "main" / ".claude" / "inflight.jsonl").read_text()
        (r / BACKLOG_REL).write_text("# B\n")
        (r / "main" / ".claude" / "inflight.jsonl").write_text('{"id": "build-12", "what": "w"}\n')
        _dsp = r / "docs" / "superpowers" / "specs"
        _dsp.mkdir(parents=True)
        _ddoc = _dsp / "2026-10-19-x-design.md"

        def _dsnap(status):
            _ddoc.write_text(f"# The x design\n\n**Status:** {status}\n\nbody\n", encoding="utf-8")
            s_ = collect(r, run_ok)
            return s_, derive(goals, s_, "t")
        _d1, _d1n = _dsnap("🟠 needs-you — x")
        _d2, _d2n = _dsnap("⛔ obsolete — superseded")
        case("⭐ comp-suite 4.1/4.2: ONE spec at two Status values — needs-you is a NEEDS YOU item (source documents, "
             "a decision, its /src/ link, no identity); obsolete is none, and the section draws its all-clear",
             ([(n["source"], n["kind"], n["ref"], n["href"], n["identity"]) for n in _d1["needs"]], needs_state(_d1n),
              [n["ref"] for n in _d2["needs"]], needs_state(_d2n), _d2["errors"].get("documents")),
             ([("documents", "decision", "2026-10-19-x-design.md", "/src/docs/superpowers/specs/2026-10-19-x-design.md",
                None)], "items", [], "none", None))
        case("comp-suite 4.7: ...and that all-clear lists the documents among the sources read",
             "specs' and plans' Status lines" in needs_lines(_d2n)[0], True)
        _dsnap("🟠 needs-you — x")
        (r / ASKS_REL / "2026-12-09-x.md").write_text(
            "# Approve 2026-10-19-x-design.md?\n\n" + ASK_BODY, encoding="utf-8")
        _d5 = collect(r, run_ok)
        (r / ASKS_REL / "2026-12-09-x.md").unlink()
        case("comp-suite 4.5: a needs-you document and an open ask about it stay TWO items, neither in the other's also",
             sorted((n["source"], len(n["also"])) for n in _d5["needs"]), [("asks", 0), ("documents", 0)])
        _cgs = globals().get("_CHECK_GOAL_STATUS")
        _real_ld = getattr(_cgs, "living_documents", None)

        def _ld_raises(repo=None):
            raise ValueError("fixture: a document could not be read")
        try:
            if _cgs is not None:
                _cgs.living_documents = _ld_raises
            _d6 = collect(r, run_ok)
        finally:
            if _cgs is not None:
                _cgs.living_documents = _real_ld
        _d6n = derive(goals, _d6, "t")
        case("⛔ comp-suite 4.6: an unreadable document tree is NOT READ, never nothing — the line names documents",
             (bool(_d6["errors"].get("documents")), needs_state(_d6n),
              any(ln.startswith("⚠ NOT READ — documents: ") for ln in needs_lines(_d6n))), (True, "not-read", True))
        # needs-lows r3 CL3-M1, through collect: a dangling link, which root cannot read through either
        _dsnap("🟠 needs-you — x")
        _led_dir = r / "main" / ".claude"
        _dang = []
        for _dp in (_dsp, _led_dir):
            _dp.rename(_dp.with_name("away"))
            try:
                for _link in (True, False):
                    if _link:
                        _dp.symlink_to("nowhere")
                    _dgs = collect(r, run_ok)
                    _dgn = derive(goals, dict(_dgs, needs=[]), "t")
                    _dang.append((sorted(k for k in _dgs["errors"] if k in NEEDS_SOURCES), needs_state(_dgn),
                                  "nothing waits on you" in render_text(_dgn)))
                    _dp.unlink(missing_ok=True)
            finally:
                _dp.unlink(missing_ok=True)
                _dp.with_name("away").rename(_dp)
        case("⛔ needs-lows CL3-M1: a dangling link at the specs directory, or at the ledger's, makes that source NOT READ, "
             "never the all-clear; the same directory truly missing holds nothing",
             _dang, [(["documents"], "not-read", False), ([], "none", True),
                     (["ledger"], "not-read", False), ([], "none", True)])
        _d8a, _d8an = _dsnap("🟠 needs you — x")
        _d8b, _d8bn = _dsnap("Approved")
        case("⛔ comp-suite 4.8: ONE file — a malformed Status naming `needs you` is NOT READ naming the file (never the "
             "all-clear); the same file saying `Approved` is no problem and the all-clear is drawn",
             (len(_d8a["needs"]), "2026-10-19-x-design.md" in (_d8a["errors"].get("documents") or ""),
              needs_state(_d8an), "nothing waits on you" in render_text(_d8an),
              _d8b["errors"].get("documents"), needs_state(_d8bn)),
             (0, True, "not-read", False, None, "none"))
        # backlog #907 (CL8-L1, CL8-I2): a Unicode separator is not a Markdown line end, in the Status or the heading
        _d7 = [_dsnap(f"🟠 waiting{sep}needs-you on the owner") for sep in ("\u2028", "\x0c", "\x85")]
        case("⛔ backlog #907: a malformed Status naming needs-you AFTER a Unicode line separator is NOT READ naming the "
             "file, never the all-clear",
             [("2026-10-19-x-design.md: its Status names the owner's wait" in (s_["errors"].get("documents") or ""),
               needs_state(n_)) for s_, n_ in _d7], [(True, "not-read")] * 3)
        _t7 = []
        for _first in ("Intro\u2028# Not a heading", "# The first heading"):
            _ddoc.write_text(f"{_first}\n\n# The real heading\n\n**Status:** 🟠 needs-you — x\n", encoding="utf-8")
            _t7 += [n["text"] for n in collect(r, run_ok)["needs"]]
        case("backlog #907: a needs-you document's title is its first heading by the Markdown line rule — `# ` after a "
             "Unicode separator is not one", _t7, ["The real heading", "The first heading"])
        _ddoc.unlink()
        (r / BACKLOG_REL).write_text(_saved_bl)
        (r / "main" / ".claude" / "inflight.jsonl").write_text(_saved_led)

        # ── comprehensibility-suite Task 6: an answered ask whose row still waits is said (spec §6.1 Transitions) ──
        _a6 = r / ASKS_REL / "2026-12-09-ans.md"
        _bad6 = r / ASKS_REL / "Bad.md"
        _gate6 = _sibling("check-ask-store")
        _M6 = "⚠ answered in 2026-12-09-ans — if so, write NEEDS-OWNER answered"

        def _w6(ident_line, answer="yes", status=None):
            (r / BACKLOG_REL).write_text(BACKLOG_FIXTURE if status is None else BACKLOG_FIXTURE.replace(
                "needs-you NEEDS-OWNER — waits on you", status), encoding="utf-8")   # backlog #471: the whole cell
            _a6.write_text("# Pick the name?\n\n" + ASK_BODY + (ident_line + "\n" if ident_line else "")
                           + "## Answer\n" + answer + "\n", encoding="utf-8")
            s_ = collect(r, run_ok)
            return s_, derive(goals, s_, "t")

        def _row5(s_):
            return next((n for n in s_["needs"] if n.get("row") == 5), {"missing": True})
        _s60 = _w6(None)[0]
        _s61, _s61n = _w6("decision: backlog #5")
        case("⭐ comp-suite 6.1: an answered ask naming a waiting row marks it — --print and the page both say so; the "
             "mark leaves the row in the group it was in",
             (_row5(_s61).get("answered_by"), any(_M6 in ln for ln in needs_lines(_s61n)),
              html.escape(_M6) in needs_html(_s61n), needs_group(_row5(_s61)) == needs_group(_row5(_s60))),
             (["2026-12-09-ans"], True, True, True))
        _s62, _ = _w6("decision: backlog #5", status="open NEEDS-OWNER answered 12-09 — waits on you")
        case("comp-suite 6.2: marked answered, the row and its mark go", _row5(_s62), {"missing": True})
        case("comp-suite 6.3: no identity, or another row, marks nothing",
             [_row5(_w6(t)[0]).get("answered_by", "unset") for t in (None, "decision: backlog #6")],
             ["unset", "unset"])
        _s64, _s64n = _w6("decision: backlog #5", status="needs-you NEEDS-OWNER — DECIDED 2026-12-09 by the owner: A")
        case("comp-suite 6.4: a settled-in-prose flag and the answered mark are both drawn",
             (bool(_row5(_s64).get("flag")), _row5(_s64).get("answered_by"),
              html.escape(_row5(_s64).get("flag") or "x") in needs_html(_s64n), html.escape(_M6) in needs_html(_s64n)),
             (True, ["2026-12-09-ans"], True, True))
        _s67, _ = _w6("decision: backlog #5", answer="yes\ndecision: backlog #6 is the follow-up")
        case("comp-suite 6.7: an answer that names another row does not unmark the asked one",
             _row5(_s67).get("answered_by"), ["2026-12-09-ans"])
        _real_ra = getattr(_gate6, "read_answered_asks", None)

        def _ra_raises(directory):
            raise ValueError("fixture: the answered asks <b>could not</b> be read")   # CL3-L2: escaping changes it

        def _asks_lines(sn):
            return [ln for ln in sn.get("needs_not_read") or [] if ln.startswith("asks: ")]

        def _unread6(sn):    # the groups drawn NOT READ, then the mark's own lines: in --print, and on the page
            mark = [ln for ln in needs_lines(sn) if ln.startswith("⚠ the answered-ask mark NOT READ")]
            return ([g for g in NEEDS_GROUPS if any(ln.startswith(f"NEEDS YOU — {NEEDS_GROUP_TITLES[g]}") and
                                                    "NOT READ" in ln for ln in needs_lines(sn))], mark,
                    [f'<p class="warn">{html.escape(ln)}</p>' in needs_html(sn) for ln in mark])
        (r / BACKLOG_REL).write_text("# B\n", encoding="utf-8")
        _saved_led6 = (r / "main" / ".claude" / "inflight.jsonl").read_text()
        (r / "main" / ".claude" / "inflight.jsonl").write_text('{"id": "build-12", "what": "w"}\n')
        _a6.unlink()
        _s65c = collect(r, run_ok)
        _real_copies6, _real_budget6, _go6 = globals()["ask_copies"], ASKS_BUDGET_S, threading.Event()
        try:
            _gate6.read_answered_asks = _ra_raises
            _s65an = derive(goals, collect(r, run_ok), "t")
            (r / BACKLOG_REL).write_text(BACKLOG_FIXTURE, encoding="utf-8")
            _s900 = derive(goals, collect(r, run_ok), "t")
            (r / BACKLOG_REL).write_text("# B\n", encoding="utf-8")
            # the REAL answered read, over a file that arrived after the open read
            _gate6.read_answered_asks = lambda directory: (_bad6.write_text("# Q?\n", encoding="utf-8"),
                                                           _real_ra(directory))[1]
            _s903 = derive(goals, collect(r, run_ok), "t")
            _bad6.unlink()
            # the answered read HANGS past the budget (0.5 s); `ask_copies` is stubbed, so only this checkout's own two
            # reads are on the clock, and an open ask is there to lose
            _open6 = r / ASKS_REL / "2026-12-09-open.md"
            _open6.write_text("# Pick the open one?\n\n" + ASK_BODY, encoding="utf-8")
            try:
                globals()["ask_copies"], globals()["ASKS_BUDGET_S"] = (lambda *a, **k: ({}, [])), 0.5
                _gate6.read_answered_asks = lambda directory: (_go6.wait(5), ([], []))[1]
                _s900s = derive(goals, collect(r, run_ok), "t")
            finally:
                _go6.set()
                globals()["ask_copies"], globals()["ASKS_BUDGET_S"] = _real_copies6, _real_budget6
                _open6.unlink()
            _bad6.write_text("# Q?\n", encoding="utf-8")
            _gate6.read_answered_asks = _ra_raises
            _s65bn = derive(goals, collect(r, run_ok), "t")
            if _real_ra is not None:
                _gate6.read_answered_asks = _real_ra
            _s903b = derive(goals, collect(r, run_ok), "t")
        finally:
            _bad6.unlink(missing_ok=True)
            (r / "main" / ".claude" / "inflight.jsonl").write_text(_saved_led6)
            if _real_ra is None:
                delattr(_gate6, "read_answered_asks")
            else:
                _gate6.read_answered_asks = _real_ra
        _why6 = "ValueError: fixture: the answered asks <b>could not</b> be read"
        _u65a, _u900 = _unread6(_s65an), _unread6(_s900)
        case("⛔ backlog #900: an answered read that raises, beside a readable open read, is ONE line of its own in --print "
             "and on the page, and leaves neither group NOT READ — nothing waiting, and three rows waiting (the control "
             "first: no error, no line)",
             (_s65c["errors"], _unread6(derive(goals, _s65c, "t")),
              [(needs_state(s_), s_["needs_not_read"], u[0], [_why6 in ln for ln in u[1]], u[2])
               for s_, u in ((_s65an, _u65a), (_s900, _u900))]),
             ({}, ([], [], []), [("none", [], [], [True], [True]), ("items", [], [], [True], [True])]))
        case("⛔ backlog #900: ...and the snapshot still records it, so one whose marks were not read is never logged",
             [_why6 in c for c in _s65an["cannot"]], [True])
        _u900s = _unread6(_s900s)
        case("⛔ backlog #900: an answered read that hangs past the shared budget does not cost the open read its answer — "
             "the open ask is listed, neither group is NOT READ, and the mark's line says the budget",
             ([n["ref"] for n in _s900s["needs"]], _s900s["needs_not_read"], _u900s[0],
              ["not read within 0.5 s" in ln for ln in _u900s[1]]), (["2026-12-09-open"], [], [], [True]))
        _u65b = _unread6(_s65bn)
        case("⛔ comp-suite 6.5(b), backlog #900: with an OPEN-read problem too, both groups are NOT READ, the asks line "
             "holds the open read's message alone, and the mark keeps its own line",
             ([("Bad.md" in ln, "answered" in ln, ln.count("— NOT READ")) for ln in _asks_lines(_s65bn)], _u65b[0],
              [(_why6 in ln, "Bad.md" in ln) for ln in _u65b[1]]),
             ([(True, False, 1)], ["blocking", "waiting"], [(True, False)]))
        _u903, _u903b = _unread6(_s903), _unread6(_s903b)
        case("⛔ backlog #903, needs-lows CL3-L1: an ask file only the answered read found unreadable makes the asks NOT "
             "READ, never an all-clear over a mark's line; one the open read named too is said once",
             [(needs_state(s_), u[0], u[1], [ln.count("Bad.md") for ln in _asks_lines(s_)])
              for s_, u in ((_s903, _u903), (_s903b, _u903b))],
             [("not-read", ["blocking", "waiting"], [], [1])] * 2)
        (r / BACKLOG_REL).write_text(_saved_bl)

        # ── main, end to end over the fixture world ─────────────────────────────────────────
        _write_world(r, good)
        out = r / "page.html"
        run, _ = fake(ok)
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            rcs = [main(["--snapshot", "--page", "--out", str(out)], root=r, run=run, now="2026-10-28 09:00"),
                   main(["--snapshot", "--page", "--print", "--out", str(out)], root=r, run=run,
                        now="2026-10-28 09:05")]
        said = buf.getvalue()
        case("main logs a first snapshot, then declines an unchanged one",
             (rcs, said.count("snapshot logged"), "unchanged since the newest snapshot" in said),
             ([0, 0], 1, True))
        case("--print prints the tree it just derived", 'GOAL 1 · alpha-one (2026-10-26 09:51)' in said, True)
        case("main wrote the page", out.is_file() and "<h1>Goal tree</h1>" in out.read_text(), True)

        # ── the agenda (backlog #499) ───────────────────────────────────────────────────────────
        # restored below: later cases count this log. ⛔ Read only if THERE — a mutant that moves the log must
        # reach the case that names it, not crash here first (the CI sweep caught exactly that)
        _log_p = r / "main" / LOG_REL
        _log_before = _log_p.read_text() if _log_p.is_file() else None
        AG = ("window: until the reset\nchange-if: the owner reprioritises\n## today\n"
              "- PR #20 · land the merged one\n- backlog #11 · the row an open PR works on\n- restart the server\n"
              "## after\n- backlog #12 · not started\n")
        ag = parse_agenda(AG)
        case("an agenda parses its window, change-if, groups, steps and refs",
             (ag["window"], ag["change_if"], [st["when"] for st in ag["steps"]], ag["steps"][1]["refs"],
              ag["steps"][2]["refs"]),
             ("until the reset", "the owner reprioritises", ["today"] * 3 + ["after"], [["backlog", 11]], []))

        def ag_bad(text):
            try:
                parse_agenda(text)
            except Malformed as exc:
                return str(exc)
            return None
        _bad = ag_bad("- a step before a group\n## g\nstray\n")
        case("⛔ a malformed agenda names EVERY problem: a step before a group, a stray line, no window",
             ("line 1: a step before any" in _bad, "line 3: an agenda line is" in _bad, "no `window:` line" in _bad),
             (True, True, True))
        case("⛔ a second `window:` line is refused, not silently overwritten",
             "a second `window:` line" in (ag_bad("window: a\nwindow: b\n## g\n- x\n") or ""), True)
        case("⛔ an agenda with no steps is refused, not recorded as an empty plan",
             "no steps" in (ag_bad("window: w\n## g\n") or ""), True)

        # ── backlog #970: a step's status source is DECLARED; a row filed on an open branch is pending; no `#<path>` ──
        _mag = parse_agenda("window: w\n## g\n- watch the sweep on PR #20's re-price · status: backlog #12\n"
                            "- watch the sweep on PR #20's re-price\n- PR #20 · land it, then backlog #12\n"
                            "- backlog #12, PR #21 · the lead declares both\n- PR #20's sweep, then watch it · a lead of prose\n")
        _m970 = [[(st["state"], st["detail"]) for st in derive_agenda(dict(_mag, at="t", id=1, ticked=[]), _w)["steps"]]
                 for _w in (src(), src(closed_rows={12}))]
        case("⭐ backlog #970 (1): a step that MENTIONS a merged PR follows only the source it DECLARES — `status:` or a "
             "lead of keys alone — never ✅ by the mention; one declaring none is FREE and says what it mentions",
             ([step_refs(st["text"])[0] for st in _mag["steps"]], [[s_ for s_, _ in w] for w in _m970],
              _m970[0][1][1]),
             ([[["backlog", 12]], [], [["PR", 20]], [["backlog", 12], ["PR", 21]], []],
              [["next", FREE, "merged", "open", FREE], ["merged", FREE, "merged", "open", FREE]],
              "mentions PR #20 but declares no status source — ticked by hand"))
        case("⛔ backlog #970 r1 (Claude M1): a step's stored `refs` stay EVERY key it mentions — the goal tag, the "
             "digest's `named` and the waits lookup read them; only the STATUS is the declared source",
             [st["refs"] for st in _mag["steps"]],
             [[["PR", 20], ["backlog", 12]], [["PR", 20]], [["PR", 20], ["backlog", 12]], [["backlog", 12], ["PR", 21]],
              [["PR", 20]]])
        # r1 Codex High: an agenda recorded BEFORE the fix (refs = every mention, stored) is read by the same rule,
        # because the source is re-read from the stored TEXT — in two worlds, so a reading of `refs` cannot pass both
        _old970 = {"at": "t", "id": 1, "ticked": [], "window": "w", "steps": [
            {"when": "g", "text": "watch the sweep on PR #20's re-price", "refs": [["PR", 20]]},
            {"when": "g", "text": "watch PR #20 · status: backlog #12", "refs": [["PR", 20], ["backlog", 12]]},
            {"when": "g", "text": "watch PR #20 · status: the sweep", "refs": [["PR", 20]]}]}
        case("⭐ backlog #970 r1 (Codex High): an OLD agenda record — refs holding its mentions — never reads ✅ by a "
             "merged PR it mentions; its declared `status:` still drives it; a malformed one is FREE",
             [[st["state"] for st in derive_agenda(_old970, _w)["steps"]] for _w in (src(), src(closed_rows={12}))],
             [[FREE, "next", FREE], [FREE, "merged", FREE]])
        # r1 Claude M1 (b): `<goal slug> · backlog #N …` declares nothing (FREE) yet still tags its goal and is still
        # NAMED by the agenda, so its row's merge is never listed as late work. The control (a step not mentioning
        # the row) lists it, so the case can fail
        _g970 = {"slug": "alpha", "requests": [], "threads": [
            {"key": "fix · backlog #47", "state": "merged", "refs": [["backlog", 47]], "merged_at": "2026-11-04 11:00"}]}
        _ga970 = [derive_agenda(dict(parse_agenda(f"window: w\n## g\n- {t}\n"), at="2026-11-04 09:00", id=1,
                                     ticked=[]), src())
                  for t in ("alpha · backlog #47 slice S1 · build, review, merge", "alpha · something else")]
        _gs970 = {"goals": [_g970], "at": "2026-11-05 08:15"}
        case("⭐ backlog #970 r1 (Claude M1): a FREE step whose second segment names a row still tags that row's goal "
             "and is not listed as merged-but-not-on-the-agenda; a step not naming it is",
             [(a["steps"][0]["state"], goal_agenda_steps(_g970, a), step_goals(_gs970, a),
               agenda_digest(_gs970, a)["late"]) for a in _ga970],
             [(FREE, [1], {1: ["GOAL 1 · alpha"]}, []),
              (FREE, [], {}, ["backlog #47 (merged 11-04 11:00)"])])
        # r2 Codex High: the waits lookup keys on the DECLARED source (`step_refs` reads backlog #12 alone from this
        # text; PR #20 is context). A thread waiting on the source lends the step its ❌; one naming only the context
        # key, or the source AND the context key, does not; with none it is ⬜ next
        _wt970 = parse_agenda("window: w\n## g\n- backlog #12 · watch PR #20\n")
        case("⭐ backlog #970 r2 (Codex High): a step takes the waits of its DECLARED source, never of a key it only "
             "mentions",
             (step_refs(_wt970["steps"][0]["text"])[0],
              [derive_agenda(dict(_wt970, at="t", id=1, ticked=[]), src(), ths)["steps"][0]["state"]
               for ths in ([{"key": "k", "refs": _r, "waits": "the owner"}] for _r in
                           ([["backlog", 12]], [["PR", 20]], [["PR", 20], ["backlog", 12]], None)) if ths[0]["refs"]]
              + [derive_agenda(dict(_wt970, at="t", id=1, ticked=[]), src(), [])["steps"][0]["state"]]),
             ([["backlog", 12]], ["blocked", "next", "next", "next"]))
        case("backlog #970 (1): a hand tick of a mention-only step says it declared no source",
             derive_agenda(dict(_mag, at="t", id=1, ticked=[2]), src())["steps"][1]["detail"],
             "ticked by hand (mentions PR #20 but declares no status source)")
        case("⛔ backlog #970 (1): a `status:` of prose, or a second `status:`, is refused by line",
             ((ag_bad("window: w\n## g\n- a · status: the sweep\n") or "").split("; ")[0],
              (ag_bad("window: w\n## g\n- a · status: PR #1 · status: PR #2\n") or "").split("; ")[0]),
             ("line 3: `status:` takes keys alone (`status: backlog #N, PR #N`): '- a · status: the sweep'",
              "line 3: a step declares `status:` once: '- a · status: PR #1 · status: PR #2'"))
        _bag = parse_agenda("window: w\n## g\n- backlog #500 · filed in an open PR\n- backlog #500, backlog #777 · one "
                            "filed, one nowhere\n- backlog #776, backlog #777 · nowhere\n")
        _b970 = [[(st["state"], st["detail"]) for st in derive_agenda(dict(_bag, at="t", id=1, ticked=[]), _w)["steps"]]
                 for _w in (src(branch_rows={500: 31}), src(branch_rows={500: 32}, branch_rows_error="the backlog of "
                                                            "open PR #33 was not read from its branch"))]
        case("⭐ backlog #970 (2): a row only an open PR's branch has reads ⏳ filed in that PR, never CANNOT RUN; a row "
             "on no branch is still CANNOT RUN, its grammar plural, the unread branch named",
             _b970,
             [[("open", "backlog #500 filed in PR #31, not merged"),
               ("cannot", "CANNOT RUN — backlog #777 is not a row of the Items table in docs/backlog.md · backlog #500 "
                          "filed in PR #31, not merged"),
               ("cannot", "CANNOT RUN — backlog #776, backlog #777 are not rows of the Items table in docs/backlog.md")],
              [("open", "backlog #500 filed in PR #32, not merged"),
               ("cannot", "CANNOT RUN — backlog #777 is not a row of the Items table in docs/backlog.md (the backlog "
                          "of open PR #33 was not read from its branch) · backlog #500 filed in PR #32, not merged"),
               ("cannot", "CANNOT RUN — backlog #776, backlog #777 are not rows of the Items table in docs/backlog.md "
                          "(the backlog of open PR #33 was not read from its branch)")]])
        _fag = parse_agenda("window: w\n## g\n- backlog #500, backlog #73 · one filed, one superseded\n"
                            "- backlog #500, backlog #11 · one filed, one in an open PR\n")
        _ff = src(branch_rows={500: 31}, fates={**{n: None for n in range(1, 100)},
                                                 73: ("superseded", "superseded → backlog #41")})
        case("⭐ backlog #970 r1 (Codex Medium, Claude L3): a branch-filed row never hides another row's fate, and a "
             "detail that is not 'no PR names it yet' is kept beside the filed clause",
             [(st["state"], st["detail"]) for st in derive_agenda(dict(_fag, at="t", id=1, ticked=[]), _ff)["steps"]],
             [("open", "backlog #500 filed in PR #31, not merged · superseded → backlog #41"),
              ("open", "backlog #500 filed in PR #31, not merged · PR #30 open · NO CHECKS")])
        _gag = parse_agenda("window: w\n## g\n- backlog #73, backlog #500, backlog #777 · fated, filed, nowhere\n")
        case("backlog #970 r2 (Codex Low): a row missing everywhere keeps CANNOT RUN, and still names the step's filed "
             "rows and fates after its reason",
             [(st["state"], st["detail"]) for st in derive_agenda(dict(_gag, at="t", id=1, ticked=[]), _ff)["steps"]],
             [("cannot", "CANNOT RUN — backlog #777 is not a row of the Items table in docs/backlog.md · backlog #500 "
                         "filed in PR #31, not merged · superseded → backlog #41")])
        case("backlog #970 (2): a prerequisite filed on an open branch is open, not unread",
             [_blocker("backlog", 500, src(branch_rows=b))["state"] for b in ({500: 31}, {})], ["open", "unread"])
        _itx = ("# B\n\n## Items\n\n| # | h |\n|---|---|\n| 5 | x |\n| 900 | y |\n## Bundles\n| 7 | z |\n")
        case("backlog #970 (2): the Items rows of a branch's backlog are its `| n |` lines under `## Items` alone",
             (items_row_numbers(_itx), items_row_numbers(_itx.replace("| 900 |", "| 901 |")), items_row_numbers("| 1 |")),
             ({5, 900}, {5, 901}, set()))
        _bcalls = []
        _oid = {n: f"a{n}" * 10 for n in (31, 32, 35)}

        def _brun(cmd, cwd, timeout):
            _bcalls.append((cmd, timeout))
            if cmd[1] == "cat-file":                  # `-e`: exit 1 for an object not in the clone, as git does
                return (1, "") if cmd[3].startswith("dead") else (0, "")
            return {f"{_oid[31]}:docs/backlog.md": (0, _itx),
                    f"{_oid[32]}:docs/backlog.md": (0, _itx.replace("| 5 |", "| 901 |")),
                    f"{_oid[35]}:docs/backlog.md": (0, _itx.replace("| 5 |", "| 902 |"))
                    }.get(cmd[2], (128, "fatal: invalid object name"))
        _bopen = {32: {"headRefOid": _oid[32], "headRefName": "b31"}, 31: {"headRefOid": _oid[31]},
                  33: {"headRefOid": "dead" * 10}, 34: {"headRefName": "b34"},
                  35: {"headRefOid": _oid[35], "isCrossRepository": True}}
        case("⭐ backlog #970 (2): branch_rows reads each open PR's HEAD COMMIT, never its branch name (no GitHub call): "
             "rows master lacks, the LOWER PR owning a row two heads file, a fork never attributed, every unread PR named "
             "with its reason; none when unread (r1 Codex High, Claude L2)",
             (branch_rows(r, _brun, _bopen, {5: None, 7: None}), [c for c, _ in _bcalls],
              _t20(lambda: branch_rows(r, _brun, _bopen, None)), branch_rows(r, _brun, {}, {}),
              [branch_rows(root, lambda cmd, cwd, timeout: (0, _itx) if cwd == "R2" else
                           ((1, "") if cmd[1] == "cat-file" else (128, "fatal")),
                           {31: {"headRefOid": _oid[31]}}, {}) for root in ("R2", r)]),
             (({900: 31, 901: 32}, "the backlog of open PR #33 (its head deaddead is not fetched), PR #34 (no head "
                                   "commit listed), PR #35 (a fork's branch) was not read from its branch"),
              [["git", "show", f"{_oid[n]}:docs/backlog.md"] for n in (31, 32)] + [["git", "show", f"{'dead' * 10}:"
                                                                                    "docs/backlog.md"],
                                                                                   ["git", "cat-file", "-e", "dead" * 10]],
              ({}, None), ({}, None),
              [({5: 31, 900: 31}, None), ({}, f"the backlog of open PR #31 (its head {_oid[31][:8]} is not fetched) "
                                              "was not read from its branch")]))
        case("backlog #970 r1 (Claude L1): a head not in this clone after a FAILED fetch names the fetch's failure",
             branch_rows(r, _brun, {33: {"headRefOid": "dead" * 10}}, {}, fetch_why="git fetch origin exited 1: x"),
             ({}, "the backlog of open PR #33 (its head deaddead is not fetched: origin's branches not refreshed, git "
                  "fetch origin exited 1: x) was not read from its branch"))
        _bcalls.clear()
        _ticks = iter([0.0, 0.0, 6.5, 11.0])          # the deadline's start, then one reading per PR
        case("⭐ backlog #970 r1 (Codex Medium, Claude L4): every branch read shares ONE deadline — each read gets only "
             "what is left, and the PRs past it are named unread, never read",
             (branch_rows(r, _brun, {31: {"headRefOid": _oid[31]}, 32: {"headRefOid": _oid[32]},
                                     36: {"headRefOid": _oid[31]}}, {5: None, 7: None}, clock=lambda: next(_ticks)),
              [t for _, t in _bcalls]),
             (({900: 31, 901: 32}, f"the backlog of open PR #36 (the shared {BRANCH_ROWS_BUDGET_S} s budget ran out) "
                                   "was not read from its branch"), [10, 3.5]))
        # r2 Codex Medium: a failed read is named for what it is. The runner answers `git show` with `show`, and
        # `git cat-file -e` of the object / of the object's backlog path with `obj` / `path` (None: never asked)
        def _hwhy(show, obj=None, path=None, clock=lambda: 6.5):
            asked = []

            def run(cmd, cwd, timeout):
                asked.append((cmd[1], timeout))
                if cmd[1] == "show":
                    return show
                return (path if ":" in cmd[3] else obj), ""
            return branch_rows(r, run, {31: {"headRefOid": _oid[31]}}, {}, deadline=10.0, clock=clock)[1], asked
        _h31 = _oid[31][:8]
        case("⭐ backlog #970 r2 (Codex Medium): a failed head read names its reason — a timeout (after the FRACTIONAL "
             "time left), a head not fetched, a head with no backlog file, or git's own error; a probe that cannot "
             "answer never guesses 'not fetched'",
             [_hwhy((124, "timed out after 3.5s")), _hwhy((128, "fatal: x"), obj=1),
              _hwhy((128, "fatal: path"), obj=0, path=128), _hwhy((128, "fatal: bad tree"), obj=0, path=0),
              _hwhy((128, "fatal: y"), obj=128), _hwhy((128, "fatal: z"), clock=iter([6.5, 10.0]).__next__)],
             [(f"the backlog of open PR #31 (reading its head {_h31} timed out after 3.5 s) was not read from its "
               "branch", [("show", 3.5)]),
              (f"the backlog of open PR #31 (its head {_h31} is not fetched) was not read from its branch",
               [("show", 3.5), ("cat-file", 3.5)]),
              (f"the backlog of open PR #31 (its head {_h31} has no docs/backlog.md) was not read from its branch",
               [("show", 3.5), ("cat-file", 3.5), ("cat-file", 3.5)]),
              (f"the backlog of open PR #31 (git show of its head {_h31} exited 128: fatal: bad tree) was not read "
               "from its branch", [("show", 3.5), ("cat-file", 3.5), ("cat-file", 3.5)]),
              (f"the backlog of open PR #31 (git show of its head {_h31} exited 128: fatal: y) was not read from its "
               "branch", [("show", 3.5), ("cat-file", 3.5)]),
              (f"the backlog of open PR #31 (git show of its head {_h31} exited 128: fatal: z) was not read from its "
               "branch", [("show", 3.5)])])
        _pag = parse_agenda("window: w\n## g\n- backlog #967, backlog #968, backlog #966 · three rows\n"
                            "- PR #756 · file backlog #966, #967, #968\n- watch PR #20 · status: backlog #966\n")
        _pw = src(branch_rows={966: 756})
        _psnap = {"agenda": derive_agenda(dict(_pag, at="t", id=1, ticked=[]), _pw), "repo": "o/r"}
        _ptext = [html.unescape(re.sub(r"<[^>]+>", "", page_markup.link_html(agenda_html(_psnap), "o/r"))),
                  "\n".join(agenda_lines(_psnap))]
        case("⛔ backlog #970 (3): no rendered agenda key reads `#<non-digit>` (the garbled `backlog #docs/backlog.md`) — "
             "on the page and in the text, over rows missing, filed and declared",
             ([re.findall(r"\b(?:backlog|PR) #(?!\d)\S*", t) for t in _ptext],
              ["CANNOT RUN — backlog #967, backlog #968 are not rows" in t for t in _ptext],
              ["backlog #966 filed in PR #756, not merged" in t for t in _ptext]),
             ([[], []], [True, True], [True, True]))

        # the step's state IS the tree leaf's state for the same refs — two distinct worlds, one case
        _s1, _s2 = src(), src(merged_by_pr={}, merged_rows=[], all={})
        _same = []
        for _w in (_s1, _s2):
            _d = derive_agenda(dict(ag, at="t", ticked=[]), _w)["steps"]
            _same.append([st["state"] for st in _d[:2]]
                         == [derive_thread({"key": "k", "refs": st["refs"], "waits": None}, _w)["state"]
                             for st in ag["steps"][:2]])
        _d1 = derive_agenda(dict(ag, at="t", ticked=[]), _s1)["steps"]
        _d2 = derive_agenda(dict(ag, at="t", ticked=[]), _s2)["steps"]
        case("⭐ a step naming a row or PR is derived by the TREE's own derivation, in two distinct worlds",
             (_same, [st["state"] for st in _d1], _d2[0]["state"]),
             ([True, True], ["merged", "open", FREE, "next"], "notfound"))
        case("a free step is FREE until ticked by hand, then done — and says which",
             ([st["state"] for st in derive_agenda(dict(ag, at="t", ticked=[3]), _s1)["steps"]][2],
              "ticked by hand" in derive_agenda(dict(ag, at="t", ticked=[3]), _s1)["steps"][2]["detail"]),
             ("merged", True))
        # r1 Codex H1 — a declared `waits on` lends the step its ❌, in two distinct worlds
        _leaf = {"key": "k", "refs": [["backlog", 12]], "waits": "PR #20"}
        _wag = parse_agenda("window: w\n## g\n- backlog #12 · the waiting row\n- backlog #13 · undeclared\n")
        _par = []
        for _w in (src(), src(merged_by_pr={}, merged_rows=[], all={})):
            _st = derive_agenda(dict(_wag, at="t", id=1, ticked=[]), _w, [_leaf])["steps"]
            _par.append((_st[0]["state"], derive_thread(_leaf, _w)["state"], _st[1]["state"]))
        case("⭐ a step whose row the tree declares `waits on` reads ❌ blocked, as the leaf does (r1 Codex H1)",
             _par, [("blocked", "blocked", "next"), ("blocked", "blocked", "next")])
        # r2 Codex H1/H2 — the ref SET, and ANY declared wait, in either declaration order
        _t_go = {"key": "a", "refs": [["backlog", 1], ["backlog", 2]], "waits": None}
        _t_wait = {"key": "b", "refs": [["backlog", 2], ["backlog", 1]], "waits": "the owner"}
        _oag = parse_agenda("window: w\n## g\n- backlog #2, backlog #1 · reversed\n- backlog #1, backlog #2 · same order\n")
        _ord = [[st["state"] for st in derive_agenda(dict(_oag, at="t", id=1, ticked=[]), src(), ths)["steps"]]
                for ths in ([_t_go, _t_wait], [_t_wait, _t_go])]
        case("⭐ a step waits if ANY declared thread naming the same ref SET waits, in any ref or declaration order "
             "(r2 Codex H1, H2)", _ord, [["blocked", "blocked"], ["blocked", "blocked"]])
        _t_wait2 = {"key": "c", "refs": [["backlog", 1], ["backlog", 2]], "waits": "PR #20"}
        _both = derive_agenda(dict(_oag, at="t", id=1, ticked=[]), src(), [_t_wait, _t_go, _t_wait2])["steps"][0]["detail"]
        _rev = derive_agenda(dict(_oag, at="t", id=1, ticked=[]), src(), [_t_wait2, _t_go, _t_wait])["steps"][0]["detail"]
        case("the joined waits read the same in either declaration order (r3 Codex L4)", _rev == _both, True)
        # backlog #515 / #611 — a step naming a backlog row is done by the ROW's Status cell (✅), never by a merged
        # PR that merely names it (a filing PR names the row it files; a PR can land part of a row)
        _rag = parse_agenda("window: w\n## g\n- backlog #10 · a row a merged PR named\n- backlog #12 · a row no PR names\n"
                            "- backlog #10, PR #20 · the row and its PR\n- backlog #11 · a row an open PR works on\n")

        def _rs515(**kw):
            return [(st["state"], st["detail"]) for st in derive_agenda(dict(_rag, at="t", id=1, ticked=[]), src(**kw))["steps"]]
        _open, _shut = _rs515(closed_rows=set()), _rs515(closed_rows={10, 12})
        case("⭐ backlog #515: a step naming a row a merged PR names stays ⬜ while the row's Status cell is not ✅ — "
             "the PR shown as context — and is ✅ once it is",
             ((_open[0][0], "backlog #10 is not ✅ in its Status cell" in _open[0][1], "PR #20" in _open[0][1]),
              _shut[0][0], "via PR #20" in _shut[0][1]), (("next", True, True), "merged", True))
        case("⭐ backlog #611: a step naming a row is ✅ by the row's Status cell even when NO merged PR names it, "
             "and ⬜ while it is not",
             (_shut[1], _open[1][0]), (("merged", "backlog #12 ✅ in its Status cell"), "next"))
        case("backlog #611 BOUND: a step naming a row AND its PR follows the PR it names — ✅ merged whatever the "
             "row's Status cell says (the step is that PR; a row it mentions may be one the PR filed)",
             (_open[2][0], _shut[2][0], "Status cell" in _open[2][1]), ("merged", "merged", False))
        _r11 = _rs515(closed_rows=set(), merged_rows=[("aaaa111", 20, "x (backlog #11) (#20)")])
        case("backlog #515: a row a merged PR named, still open, with an OPEN PR naming it reads ⏳ open — never ✅",
             (_r11[3][0], "PR #30 open" in _r11[3][1], "PR #20" in _r11[3][1]), ("open", True, True))
        # agenda-row-state r1 — the fold's cases (Codex X1, Claude C1, C4, C5, C7, C8)
        def _st(refs, **kw):
            d = derive_thread({"key": "k", "refs": refs, "waits": None}, src(**kw), "2026-11-20 10:00", by_row=True)
            return d["state"], d["detail"]
        _b10, _b12 = ["backlog", 10], ["backlog", 12]
        case("⭐ r1 Codex X1: a step naming two rows is ✅ only when BOTH are ✅ — one closed and one open is ⬜, "
             "in either order and whichever is closed",
             [_st(r, closed_rows=c)[0] for r, c in (([_b10, _b12], {10}), ([_b10, _b12], {12}), ([_b12, _b10], {10}),
                                                    ([_b10, _b12], {10, 12}))],
             ["next", "next", "next", "merged"])
        _c1 = [_st([_b10, _b12], closed_rows={10})[1],
               _st([_b10, _b12], closed_rows={10}, merged_rows=[("cccc333", 25, "y (backlog #12) (#25)"),
                                                             ("aaaa111", 20, "x (backlog #10) (#20)")])[1],
               _st([_b10, _b12], closed_rows=set())[1]]
        case("⭐ r1 C1: the merged PR shown beside an OPEN row is one that named THAT row, and says which — a PR that "
             "named only a closed row is never attributed to the open one",
             [("PR #20" in _c1[0], "no merged PR names it" in _c1[0]),
              ("PR #25 (cccc333) merged naming backlog #12" in _c1[1], "PR #20" in _c1[1]),
              "backlog #10, backlog #12 is not ✅ in its Status cell · PR #20 (aaaa111) merged naming backlog #10" in _c1[2]],
             [(False, True), (True, False), True])
        _c7 = [_st([_b12], closed_rows={12}, errors={"gh": "gh down"}),
               _st([_b12], closed_rows={12}, errors={"merged": "git log failed"}),
               _st([_b12], closed_rows=set(), errors={"gh": "gh down"})]
        case("r1 C7: a step whose rows are ALL ✅ reads ✅ by its Status cells when git or gh failed, and says the merge "
             "was not read; one with an open row still reads CANNOT RUN",
             [(st, "the merge was not read" in dt or dt[:10]) for st, dt in _c7],
             [("merged", True), ("merged", True), ("cannot", "CANNOT RUN")])
        _m1open = {41: {"number": 41, "title": "fix (backlog #10)", "isDraft": False, "statusCheckRollup": []}}
        _m1 = [_st([_b10], closed_rows={10}, open=_m1open, errors={"merged": "git log failed"}),
               _st([_b10], closed_rows={10}, open=_m1open),
               _st([_b10], closed_rows={10}, errors={"merged": "git log failed"})[0]]
        case("⭐ r2 Codex M1: an OPEN PR naming a row outranks the row's ✅ — with the merge log unread and with it read, "
             "the step reads ⏳ open naming the PR, never ✅; with no open PR the closed row is still ✅",
             [(_m1[0][0], "PR #41 open" in _m1[0][1]), (_m1[1][0], "PR #41 open" in _m1[1][1]), _m1[2]],
             [("open", True), ("open", True), "merged"])
        case("r1 C8: a row a step names twice is said once",
             [_st([_b10, _b10], closed_rows={10})[1].count("backlog #10"),
              _st([_b12, _b12], closed_rows=set(), merged_rows=[("aaaa111", 20, "x (backlog #12) (#20)")])[1]
              .count("backlog #12")],
             [1, 2])
        case("r1 C4: a date token needs the text's start or a boundary before it — `3.11-06`, `v1.11-06`, `a11-06b` "
             "and `3a11-06` are not dates; `(11-06` and `Fri 11-06` are",
             [wait_expired(w, "2026-11-20 10:00") for w in
              ("Python 3.11-06", "v1.11-06", "sha a11-06b", "commit 3a11-06", "reset (11-06)", "11-06 reset")],
             [None, None, None, None, "2026-11-06", "2026-11-06"])
        case("⭐ r1 C5: a yearless date is read at most WAIT_AHEAD_DAYS ahead — 05-20 read on 11-20 is THIS May's "
             "(expired), 02-10 next February's, 03-25 last March's; a written year is never moved (2027-05-20 is latest)",
             [wait_expired(w, "2026-11-20 10:00") for w in
              ("05-20 thing", "02-10 thing", "03-25 thing", "back 2027-05-20, parked 05-20")],
             ["2026-05-20", None, "2026-03-25", None])
        case("⭐ r2 Codex m2: the ahead-window is about four months — 04-04 read on 01-01 is THIS April's (93 days ahead, "
             "not expired), 04-30 too (119); 05-02 (121) is last year's; and 05-20 read on 11-20 is still THIS May's",
             [wait_expired(w, at) for w, at in (("back 04-04", "2026-01-01 09:00"), ("back 04-30", "2026-01-01 09:00"),
                                                ("back 05-02", "2026-01-01 09:00"), ("back 05-20", "2026-11-20 10:00"))],
             [None, None, "2025-05-02", "2026-05-20"])
        case("r3 F3: the window's edges read on 11-20 — 03-21 is 244 days back (THIS year's, expired); 03-20 is exactly "
             "120 days ahead next year (not expired)",
             [wait_expired(w, "2026-11-20 12:00") for w in ("re-check 03-21", "re-check 03-20")],
             ["2026-03-21", None])
        _s515 = src()
        _s515.pop("closed_rows", None)
        case("⛔ backlog #515: a step naming a row reads CANNOT RUN when the Status cells were not read — never ✅",
             [st["state"] for st in derive_agenda(dict(_rag, at="t", id=1, ticked=[]), _s515)["steps"]],
             ["cannot", "cannot", "merged", "cannot"])
        case("backlog #515 BOUND: a tree LEAF naming the same row keeps its merge state (the Status rule is the step's)",
             [derive_thread({"key": "k", "refs": [["backlog", 10]], "waits": None}, src(closed_rows=set()))["state"],
              derive_thread({"key": "k", "refs": [["backlog", 10]], "waits": None}, src(closed_rows=set()),
                            "2026-11-20 10:00", by_row=False)["state"],
              derive_thread({"key": "k", "refs": [["backlog", 10]], "waits": None}, src(closed_rows=set()),
                            None, by_row=True)["state"],
              derive_thread({"key": "k", "refs": [["backlog", 10]], "waits": None}, src(closed_rows={10}),
                            "2026-11-20 10:00", by_row=True)["state"]],
             ["merged", "merged", "next", "merged"])
        _lf = lambda refs, **kw: derive_thread({"key": "k", "refs": refs, "waits": None}, src(**kw))
        _l689 = [_lf([["backlog", 12]], closed_rows={12}), _lf([["backlog", 12]], closed_rows=set()),
                 _lf([["backlog", 12], ["backlog", 13]], closed_rows={12}),
                 _lf([["backlog", 12], ["backlog", 13]], closed_rows={12, 13}),
                 _lf([["backlog", 11]], closed_rows={11}), _lf([["backlog", 12]], closed_rows=None)]
        case("⭐ backlog #689: a tree LEAF no PR names is ✅ by its rows' Status cells when EVERY row is ✅ there, and ⬜ "
             "when any is not; an open PR naming a ✅ row still reads ⏳; unread cells never read ✅",
             [x["state"] for x in _l689], ["merged", "next", "next", "merged", "open", "next"])
        case("backlog #689: the ✅-by-cell leaf says it is the Status cell, names every row, and names no PR",
             (_l689[0]["detail"], "backlog #12" in _l689[3]["detail"] and "backlog #13" in _l689[3]["detail"],
              _l689[1]["detail"]),
             ("backlog #12 ✅ in its Status cell · no merge subject names it as a row", True, "no PR names it yet"))
        # backlog #689 r1 m5: a merge subject names a row as `(backlog #N)` or in a list tail — a number WHOLE
        case("⭐ backlog #689 r1: _subject_names_row reads `(backlog #N)` and a list tail (first, middle, last, and the "
             "`backlog #` repeated form); never a number that is a PREFIX of another, a PR number, or a mention outside "
             "the parenthesised list",
             [_subject_names_row(sj, n) for sj, n in (
                 ("x (backlog #12) (#20)", 12), ("y (backlog #515, #611, #612) (#611)", 515),
                 ("y (backlog #515, #611, #612) (#611)", 611), ("y (backlog #515, #611, #612) (#611)", 612),
                 ("z (backlog #12, backlog #13) (#5)", 12), ("z (backlog #12, backlog #13) (#5)", 13),
                 ("y (backlog #515, #611, #612) (#611)", 61), ("y (backlog #611) (#7)", 61),
                 ("y (backlog #61) (#7)", 611), ("w (backlog #5) (#611)", 611),
                 ("Fix backlog #12 parsing (backlog #13) (#9)", 12))],
             [True] * 6 + [False] * 5)
        _tail = dict(merged_rows=[("cccc333", 40, "w (backlog #12, #13) (#40)")], all_merged_at={40: "2026-11-20 09:00"},
                     closed_rows={12, 13})
        _t12, _t13 = _lf([["backlog", 12]], **_tail), _lf([["backlog", 13]], **_tail)
        case("backlog #689 r1: a leaf whose row a merge subject names in a LIST TAIL resolves to that merge — two rows, "
             "one subject, each with its time and PR, neither read by the cell",
             [(x["state"], x["detail"], x["merged_at"], x.get("by_cell")) for x in (_t12, _t13)],
             [("merged", "merged 11-20 09:00 · cccc333 via PR #40", "2026-11-20 09:00", None)] * 2)
        # backlog #689 r2 X3: a LIST tail is a row's merge only when that row is ✅ in its Status cell — the backlog
        # #406 shape, as rows 46/23 (`(backlog #231, backlog #406) (#537)` did one of #406's parts); the exact
        # `(backlog #N)` form keeps its meaning
        _x3m = dict(merged_rows=[("311d363", 537, "Part (backlog #23, backlog #46) (#537)")],
                    all_merged_at={537: "2026-11-08 10:00"})
        _x3e = dict(merged_rows=[("aaaa46", 50, "x (backlog #46) (#50)")], all_merged_at={50: "2026-11-09 10:00"})
        _x3 = [_lf([["backlog", 46]], closed_rows={23}, **_x3m), _lf([["backlog", 46]], closed_rows={23, 46}, **_x3m),
               _lf([["backlog", 46]], closed_rows=set(), **_x3e), _lf([["backlog", 46]], closed_rows=None, **_x3m)]
        case("⭐ backlog #689 r2 X3: a list-tail subject is a leaf's merge only when its row is ✅ in its Status cell — the "
             "backlog #406 shape (row open) reads as before, the same subject with the row ✅ is merged with that PR's "
             "time, the exact form with the row open is merged as before, and unread cells never let a list tail count",
             [(x["state"], x["detail"], x.get("merged_at")) for x in _x3],
             [("next", "no PR names it yet", None),
              ("merged", "merged 11-08 10:00 · 311d363 via PR #537", "2026-11-08 10:00"),
              ("merged", "merged 11-09 10:00 · aaaa46 via PR #50", "2026-11-09 10:00"),
              ("next", "no PR names it yet", None)])
        # backlog #689 r3 M1: a leaf naming TWO rows, one ✅, the subject's list tail naming both — not merged; both ✅,
        # merged with the PR's time. One subject, two cell sets, in one case
        _m1 = [_lf([["backlog", 23], ["backlog", 46]], closed_rows=c, **_x3m) for c in ({23}, {23, 46}, None)]
        case("⭐ backlog #689 r3 M1: a leaf naming SEVERAL rows takes a list-tail subject as its merge only when EVERY "
             "live row is ✅ in its Status cell — one ✅ of two reads queued, both ✅ read merged with the PR's time",
             [(x["state"], x.get("merged_at")) for x in _m1],
             [("next", None), ("merged", "2026-11-08 10:00"), ("next", None)])
        case("backlog #689 r2 X3: a ✅ prerequisite row named only in a list tail is done WITH that merge's time; an agenda "
             "step whose row is open still says, as CONTEXT, the PR whose list tail named it",
             (_blocker("backlog", 46, src(closed_rows={23, 46}, fates={23: None, 46: None}, **_x3m)),
              derive_thread({"key": "k", "refs": [["backlog", 46]], "waits": None}, src(closed_rows={23}, **_x3m),
                            "2026-11-20 10:00", by_row=True)["detail"]),
             ({"ref": "backlog #46", "state": "done", "when": "2026-11-08 10:00"},
              "backlog #46 is not ✅ in its Status cell · PR #537 (311d363) merged naming backlog #46 · no open PR "
              "names it"))
        # backlog #689 r2 X4: a fold holding ✅-by-cell leaves never claims a merge age for them
        _x4old = _lf([["backlog", 12]], merged_rows=[("eeee555", 41, "o (backlog #12) (#41)")],
                     all_merged_at={41: "2026-10-01 09:00"}, closed_rows=set())
        _x4 = lambda ths: [b[2:4] for b in _goal_blocks(
            {"slug": "g", "requests": [{"when": "2026-11-01 00:00", "quote": "q"}],
             "threads": [dict(th, key=f"fix · backlog #{i} · w", relation="fix", what="w") for i, th in enumerate(ths)]},
            "2026-11-20 10:00", 1)[0][-1] if b[0] == "fold"]
        case("⭐ backlog #689 r2 X4: a fold of ✅-by-cell leaves only says the Status cell with no merge age; a fold of real "
             "merges keeps its wording; a MIXED fold claims the age for the merges only",
             [_x4([_l689[0]]), _x4([_x4old]), _x4([_x4old, _l689[0], _l689[3]])],
             [[("└─ older (1) — ✅ in its Status cell, no merge age (1)",
                "└─ … 1 older ✅ by its Status cell (collapsed on the page)")],
              [("└─ older (1) — merged more than 48 h before 2026-11-20 10:00",
                "└─ … 1 older merged (collapsed on the page)")],
              [("└─ older (3) — merged more than 48 h before 2026-11-20 10:00 (1); ✅ in its Status cell, no merge age (2)",
                "└─ … 3 older merged (1), ✅ by its Status cell (2) (collapsed on the page)")]])
        # backlog #689 r1 X1: a live ledger entry naming the leaf beats the cell-only ✅; a PARKED one does not
        _x1 = [derive_thread({"key": "k", "refs": [["backlog", 12]], "waits": "the owner's reply"},
                             src(closed_rows={12}, ledger=[e]))
               for e in ({"id": "work-12", "what": "building backlog #12"},
                         {"id": "park-12", "what": "backlog #12", "kind": _SS.KIND_WAIT})]
        case("⭐ backlog #689 r1 X1: a live (unparked) ledger entry naming a ✅-by-cell leaf keeps it IN FLIGHT, its declared "
             "wait said; a PARKED entry leaves it ✅ by the cell",
             [(x["state"], x.get("by_cell"), " · waits on the owner's reply (declared · NOT VERIFIED)" in x["detail"])
              for x in _x1],
             [("inflight", None, True), ("merged", True, False)])
        # backlog #689 r1 M1: a cell-only ✅ has no merge time to age, so it is OLDER; a merged leaf with a time ages
        case("⭐ backlog #689 r1 M1: a ✅-by-cell leaf buckets OLDER at any clock; a leaf merged WITH a time is recent "
             "within the window and older past it",
             [bucket(x, at) for x in (_l689[0], _t12) for at in ("2026-11-20 10:00", "2027-06-01 10:00")],
             ["older", "older", "recent", "older"])
        # backlog #689 r1 X2/m6: the timeline tells a cell-only ✅ as moved/added, never as landed
        _base = derive([], src(), "2026-11-20 10:00")
        _snap = lambda th: dict(_base, goals=[{"slug": "g", "threads": [dict(th, key="fix · backlog #12 · w",
                                                                             relation="fix")]}])
        _q = _snap(_lf([["backlog", 12]], closed_rows=set()))
        case("⭐ backlog #689 r1 X2: the timeline tells ⬜ → ✅-by-cell as MOVED and an added ✅-by-cell leaf as ADDED, "
             "never landed; a real merge (list tail) is still told as landed",
             [story(changes(_q, _snap(_l689[0]))), story(changes(_q, _snap(_t12))),
              story(changes(dict(_base, goals=[{"slug": "g", "threads": []}]), _snap(_l689[0])))],
             ["Moved backlog #12 → ticked.", "Landed backlog #12.", "Added backlog #12."])
        # backlog #612 — a declared wait whose date has passed is FLAGGED, never shown as a live reason
        case("backlog #612: wait_expired reads the LATEST date a wait names (YYYY-MM-DD or MM-DD), against today",
             [wait_expired(w, at) for w, at in (
                 ("the weekly reset (Fri 11-06 02:00)", "2026-11-20 10:00"),
                 ("the weekly reset (Fri 11-06 02:00)", "2026-11-06 23:59"),
                 ("parked 2026-11-14, back 11-25", "2026-11-20 10:00"),
                 ("parked 2026-11-14 06:45", "2026-11-20 10:00"),
                 ("the owner's walkthrough", "2026-11-20 10:00"),
                 ("the 12-30 freeze", "2027-01-03 09:00"),
                 ("the 01-05 thaw", "2026-12-30 09:00"),
                 ("PR #10-30 and 2026-02-30", "2026-11-20 10:00"),
                 ("the weekly reset (Fri 11-06 02:00)", "t"),
                 (None, "2026-11-20 10:00"))],
             ["2026-11-06", None, None, "2026-11-14", None, "2026-12-30", None, None, None, None])
        case("backlog #612: a wait's expiry moves with BOTH its text and the clock",
             [wait_expired("back 11-25", "2026-11-26 00:00"), wait_expired("back 11-25", "2026-11-25 23:00"),
              wait_expired("back 2026-11-25", "2026-11-26 00:00"), wait_expired("back soon", "2026-11-26 00:00")],
             ["2026-11-25", None, "2026-11-25", None])
        _w612 = "the weekly reset (Fri 11-06 02:00)"
        _snap612 = [derive(parse_threads('## GOAL g\n> 2026-01-01 00:00 "q"\n- fix · backlog #12 · x · waits on '
                                         + _w612 + "\n"), src(), at)["goals"][0]["threads"][0] for at in
                    ("2026-11-20 10:00", "2026-11-05 10:00")]
        case("⭐ backlog #612: a passed declared wait leaves the leaf ⬜ and FLAGGED expired; before its date it is ❌",
             [(t["state"], "⚠ wait expired 2026-11-06" in t["detail"], (t.get("waits") or "").startswith("⚠ wait expired"))
              for t in _snap612], [("next", True, True), ("blocked", False, False)])
        _st612 = [derive_agenda(dict(_wag, at="t", id=1, ticked=[]), src(),
                                [{"key": "k", "refs": [["backlog", 12]], "waits": _w612}], now=at)["steps"][0]
                  for at in ("2026-11-20 10:00", "2026-11-05 10:00")]
        case("backlog #612: an agenda step whose declared wait has passed reads ⬜ and says expired; before, ❌",
             [(st["state"], "⚠ wait expired 2026-11-06" in st["detail"]) for st in _st612],
             [("next", True), ("blocked", False)])
        _mix612 = derive_agenda(dict(_wag, at="t", id=1, ticked=[]), src(),
                                [{"key": "k", "refs": [["backlog", 12]], "waits": _w612},
                                 {"key": "j", "refs": [["backlog", 12]], "waits": "the owner"}], now="2026-11-20 10:00")
        case("backlog #612: a step with one live and one expired declared wait still waits on the LIVE one",
             (_mix612["steps"][0]["state"], "waits on the owner (declared · NOT VERIFIED)" in _mix612["steps"][0]["detail"]),
             ("blocked", True))
        case("...and EVERY distinct declared wait is said, not only the first (r2 Codex H1)",
             ("waits on PR #20; the owner (declared · NOT VERIFIED)" in _both, _both.count("the owner")), (True, 1))
        _txt = agenda_lines({"agenda": derive_agenda(dict(ag, at="2026-11-04 09:00", id=1, ticked=[3]), _s1)})
        # ⟳ backlog #509: a NOW line and a focus line now sit between `changes if` and the steps (+2 lines)
        case("agenda_lines groups by when, numbers the steps, and marks a free step ◇ until ticked",
             (_txt[0], _txt[1], _txt[4], _txt[7].strip()[:4], _txt[-1].strip()[:4], len(_txt)),
             ("AGENDA — the current plan, set 2026-11-04 09:00 · until the reset",
              "  changes if: the owner reprioritises", "  today", "3. ✅", "4. ⬜", 10))

        # ── backlog #509: each step's goal, a NOW line, the focus by goal, a stale flag (owner 2026-11-05) ──────
        def _th(key, state, refs, merged_at=None, parked=False):
            return {"key": key, "state": state, "refs": refs, "merged_at": merged_at, "parked": parked}
        # r1 Codex M1: alpha is declared FIRST but asked LATER, so the tree numbers it 2 — file order would say 1
        _g509 = [{"slug": "alpha", "requests": [{"when": "2026-11-04 08:00"}], "threads": [
                      _th("fix · backlog #11", "open", [["backlog", 11]]),
                      _th("fix · backlog #40", "merged", [["backlog", 40]], "2026-11-04 10:00"),
                      _th("fix · backlog #41", "merged", [["backlog", 41]], "2026-11-04 08:00")]},
                 {"slug": "beta", "requests": [{"when": "2026-11-03 08:00"}], "threads": [
                      _th("fix · backlog #12", "next", [["backlog", 12]]),
                      _th("fix · backlog #13", "merged", [["backlog", 13]], "2026-11-04 11:00"),
                      _th("fix · backlog #14", "inflight", [["backlog", 14]], parked=True),
                      _th("side · PR #42", "inflight", [["PR", 42]]),
                      _th("fix · backlog #11", "open", [["backlog", 11]]),
                      dict(_th("fix · backlog #15", "cannot", [["backlog", 15]]), inflight=True),
                      dict(_th("fix · backlog #17", "merged", [["backlog", 17]], "2026-11-04 08:30"), inflight=True),
                      # r2 Codex L1: EVERY finished state, not only merged
                      *[dict(_th(f"fix · backlog #{n}", st, [["backlog", n]]), inflight=True)
                        for n, st in ((18, "closed"), (19, "superseded"), (20, "withdrawn"))],
                      _th("fix · backlog #16", "cannot", [["backlog", 16]])]}]
        _a509 = {"id": 1, "at": "2026-11-04 09:00", "window": "w", "change_if": None, "steps": [
            {"n": 1, "when": "today", "text": "backlog #11 · a", "detail": "d", "state": "open", "refs": [["backlog", 11]]},
            {"n": 2, "when": "today", "text": "backlog #12 · b", "detail": "d", "state": "next", "refs": [["backlog", 12]]},
            {"n": 3, "when": "today", "text": "restart", "detail": "d", "state": FREE, "refs": []},
            {"n": 4, "when": "after", "text": "backlog #13 · c", "detail": "d", "state": "merged", "refs": [["backlog", 13]]},
            {"n": 5, "when": "after", "text": "backlog #99 · d", "detail": "d", "state": "next", "refs": [["backlog", 99]]}]}
        _sn509 = {"agenda": _a509, "goals": _g509, "undeclared": [{"pr": 77}], "at": "2026-11-05 08:15",
                  "inflight_loose": [{"id": "build-777", "what": "working on backlog #777"}]}
        case("⭐ #509: a step's goals are goal_agenda_steps read backwards — two goals on one step, one goal on two, none on a free or unclaimed step",
             step_goals(_sn509, _a509),
             {1: ["GOAL 1 · beta", "GOAL 2 · alpha"], 2: ["GOAL 1 · beta"], 4: ["GOAL 1 · beta"]})
        case("#509: step_goals over another snapshot — one goal, two steps — numbers that goal 1",
             step_goals({"goals": _g509[1:]}, dict(_a509, steps=_a509["steps"][:2])), {1: ["GOAL 1 · beta"], 2: ["GOAL 1 · beta"]})
        _ctx = dict(agenda_context(_sn509, _a509))
        case("⭐ #509: NOW names each thread in flight with its goal — open, inflight, or a ledger entry whose row reads CANNOT RUN; "
             "not parked, not next, not a CANNOT RUN thread nothing works on, not a MERGED one a stale ledger entry still flags — and the ledger work no goal claims (r1 Codex M2), and counts the undeclared PRs",
             _ctx["now"], "now: ⏳ PR #42 → GOAL 1 · beta · ⏳ backlog #11 → GOAL 1 · beta · ⏳ backlog #15 → GOAL 1 · beta"
                          " · ⏳ backlog #11 → GOAL 2 · alpha · build-777 → no goal"
                          " [build-777: NOT VERIFIED — hand-written, age NOT READ, nothing checks it]"
                          " · + 1 open PR(s) no goal declares (UNDECLARED, below)")
        case("#509: with nothing in flight NOW says so, and adds no undeclared count when there is none",
             dict(agenda_context({"agenda": _a509, "goals": [{"slug": "q", "requests": [{"when": "2026-11-01 08:00"}], "threads": []}]}, _a509))["now"],
             "now: nothing in flight")
        case("⭐ #509: focus groups the steps NOT done by goal, a step under each goal it serves; an unclaimed step is `no goal`; a free or done step is not listed",
             _ctx["focus"], "focus: GOAL 1 · beta (steps 1, 2) · GOAL 2 · alpha (step 1) · no goal (step 5) · "
             + hand_mark(_a509["at"], _sn509["at"]))
        case("⭐ #509 r1 Codex L1: the age line says how old the plan is beside the snapshot's own time; none when the "
             "snapshot is older, or either stamp is not a minute stamp",
             (_ctx.get("age"), "age" in dict(agenda_context(dict(_sn509, at="2026-11-04 08:00"), _a509)),
              "age" in dict(agenda_context(dict(_sn509, at="t"), _a509))),
             ("age: set 23 h 15 m before this snapshot (2026-11-05 08:15)", False, False))
        case("#509 r2 Codex L2: the age counts whole days — Jan 31 23:55 to Mar 1 00:05 is 672 h 10 m (28 days)",
             dict(agenda_context(dict(_sn509, at="2026-03-01 00:05"), dict(_a509, at="2026-01-31 23:55"))).get("age"),
             "age: set 672 h 10 m before this snapshot (2026-03-01 00:05)")
        case("⭐ #509: STALE names a thread merged AFTER the plan was set that no step names — not one merged before, not one a step names",
             _ctx.get("stale", "").split(" merged after this plan was set")[0], "⚠ STALE — backlog #40 (merged 11-04 10:00)")
        case("⭐ owner 11-17 09:47/09:49: the STALE line says WHO acts and that the page's Refresh does NOT clear it — one line",
             _ctx.get("stale"), "⚠ STALE — backlog #40 (merged 11-04 10:00) merged after this plan was set, and no step "
                                "names it; the coordinator re-records the agenda (Refresh does not clear this).")
        case("owner 11-17: two late threads are `them`, both named, on ONE line",
             dict(agenda_context(_sn509, dict(_a509, at="2026-11-04 07:00"))).get("stale", "").count("no step names them;"),
             1)
        case("#509: the same plan read at an earlier `at` is stale for BOTH merges; at a later one, for none",
             ("backlog #41" in dict(agenda_context(_sn509, dict(_a509, at="2026-11-04 07:00"))).get("stale", ""),
              "stale" in dict(agenda_context(_sn509, dict(_a509, at="2026-11-04 12:00")))), (True, False))
        def _no_crash(bad):
            try:
                return ("age" in dict(agenda_context(dict(_sn509, at="2026-12-31 23:59"), dict(_a509, at=bad))),
                        "<section" in agenda_html(dict(_sn509, at="2026-12-31 23:59", agenda=dict(_a509, at=bad))))
            except Exception as e:  # noqa: BLE001 — the case must FAIL by name, not take the suite down
                return f"CRASH {type(e).__name__}"
        case("#509 r3 Codex L1: an impossible date (Feb 30, 24:00) renders the page with no age line rather than crash",
             [_no_crash(_bad) for _bad in ("2026-02-30 09:00", "2026-01-31 24:00")], [(False, True), (False, True)])
        case("#509 r3 Codex L2: a merge in the SAME minute the plan was set is not stale; one a minute later is",
             ["stale" in dict(agenda_context(_sn509, dict(_a509, at=_eq))) for _eq in ("2026-11-04 10:00", "2026-11-04 09:59")],
             [False, True])
        case("#509: an agenda stamp that is not `YYYY-MM-DD HH:MM` flags nothing stale rather than compare text",
             "stale" in dict(agenda_context(_sn509, dict(_a509, at="(unknown)"))), False)
        _done = dict(_a509, at="2026-11-04 12:00", steps=[dict(st, state="merged") for st in _a509["steps"]])
        case("⭐ #509: a plan whose every step is done says so, and its focus line is gone",
             [k for k, _ in agenda_context(_sn509, _done)], ["now", "age", "stale"])
        _lines509 = agenda_lines(_sn509)
        case("⭐ #509: each step line ends with its goals; an unclaimed step says `no goal`; a free step names no goal — "
             "only its hand mark (backlog #1000 r1 CX-2: built at render for a step stored without a stamp)",
             [ln.rsplit(" — d", 1)[-1] for ln in _lines509 if ln.startswith("    ")],
             [" → GOAL 1 · beta, GOAL 2 · alpha", " → GOAL 1 · beta",
              " · NOT VERIFIED — hand-written under a day ago, nothing checks it", " → GOAL 1 · beta", " → no goal"])
        _h509 = agenda_html(dict(_sn509, repo="o/r"))
        case("⭐ #509: the page lays out what is in flight and the focus as lists above the steps, and STALE once in the warning colour",
             (_h509.count('<p class="warn">⚠ STALE'), _h509.count("<h3>Running now</h3>"), _h509.count("<h3>Focus"),
              _h509.index("Running now") < _h509.index('<pre class="tree">')), (1, 1, 1, True))
        _pre509 = _h509.split('<pre class="tree">', 1)[1].split("</pre>", 1)[0]
        case("⭐ owner 11-11 14:52: each `## <when>` group in All steps is a TITLE (its own span, in the accent), and "
             "no step line is one",
             (re.findall(r'<span class="ag-when">([^<]*)</span>', _pre509), _pre509.count('class="ag-when"')),
             (["today", "after"], 2))
        # PR #559 r1: a title by KIND, never by indentation; with a change-if too; escaped; and the style rule exists
        _ti = [agenda_html({"goals": [], "repo": "o/r", "agenda": dict(_a509, change_if=_ci, steps=[
            dict(_a509["steps"][0], when=_w), dict(_a509["steps"][3], when="after")])})
            for _ci, _w in ((None, " today"), ("x", "<b>t</b>"))]
        case("⭐ PR #559 r1: an indented or HTML-bearing group is still a title, escaped, with or without a change-if; the "
             "accent style rule for the title exists",
             ([re.findall(r'<span class="ag-when">(.*?)</span>', _h.split('<pre class="tree">', 1)[1].split("</pre>")[0])
               for _h in _ti],
              "section.agenda .ag-when{" in CSS and "color:var(--accent)}" in CSS.split("section.agenda .ag-when{", 1)[1]
              .split("\n", 2)[1]),
             ([[" today", "after"], ["&lt;b&gt;t&lt;/b&gt;", "after"]], True))
        case("⭐ owner 11-05 14:37: the agenda heading is a short title in the goals' accent style; the plan's time, its AGE "
             "and its window sit on a meta line beneath (r4 X1: the page's age line)",
             ('<h2 class="agenda-h">Agenda</h2>' in _h509,
              '<p class="meta">the current plan · set 2026-11-04 09:00 (23 h 15 m before this snapshot) · w</p>' in _h509,
              "AGENDA —" in _h509), (True, True, False))
        _d509 = agenda_digest(_sn509, _a509)
        case("⭐ owner 11-05 14:37: the recap counts each piece of work ONCE, its goals, and where the next steps lean — a "
             "step under two goals counted once",
             agenda_recap(_d509),
             "2 running and 3 owed across 2 goals; the plan's next steps lean on GOAL 1 · beta (2 of 4 left).")
        case("#509 recap: nothing in flight and no step left says both, in words",
             agenda_recap({"now": [], "focus": {}, "left": 0}), "Nothing is running or owed; no step of the plan is left.")
        case("⭐ r1 Codex M1: an open FREE step is still left — the recap never says none is left while one shows open",
             (agenda_recap(agenda_digest({"goals": []}, dict(_a509, steps=[_a509["steps"][2]]))),
              agenda_digest({"goals": []}, dict(_a509, steps=[dict(_a509["steps"][2], state="merged")]))["left"]),
             ("Nothing is running or owed; 1 step left, none on a goal's work.", 0))
        case("r1 Codex L1: a TIE keeps the first goal in step order, never the alphabetically larger one",
             agenda_recap({"now": [], "left": 2, "focus": {"GOAL 1 · a": [{"n": 1}], "GOAL 2 · b": [{"n": 2}]}}),
             "Nothing is running or owed; the plan's next steps lean on GOAL 1 · a (1 of 2 left).")
        case("⭐ r1 Codex M2: work under no goal keeps its purpose, cut to one line",
             [x["what"] for x in agenda_digest(dict(_sn509, inflight_loose=[{"id": "j", "what": "a\nb"},
                                                                          {"id": "k", "what": "x" * 200}]), _a509)["now"]
              if x["goal"] == "no goal"],
             ["a b", "x" * 139 + "…"])
        case("⭐ r2 Codex M2/M3: the page SHOWS the recap sentence and the undeclared-PR count",
             (f'<p class="recap">{html.escape(agenda_recap(_d509))} · {html.escape(hand_mark(_a509["at"], _sn509["at"]))}'
              '</p>' in _h509,
              '<li class="warn">1 of these PRs no goal declares (UNDECLARED, below)</li>' in _h509), (True, True))
        _hf = agenda_html({"goals": [], "repo": "o/r", "agenda": dict(_a509, steps=[_a509["steps"][2]])})
        case("⭐ r2 Codex M1: with only a FREE step open, Focus says no remaining step names a goal — never 'no step left'",
             ('no remaining step names a goal' in _hf, 'no step left' in _hf), (True, False))
        case("r2 Codex L2: the recap's words agree in number — one piece, one goal, one step; two free steps",
             (agenda_recap({"now": [{"label": "x", "goal": "GOAL 1 · a", "what": ""}], "left": 1,
                            "focus": {"GOAL 1 · a": [{"n": 1}]}}),
              agenda_recap({"now": [], "left": 2, "focus": {}})),
             ("0 running and 1 owed across 1 goal; the plan's next steps lean on GOAL 1 · a (1 of 1 left).",
              "Nothing is running or owed; 2 steps left, none on a goal's work."))
        case("r2 Codex L2: one item under two goals keeps the purpose a LATER entry gives when the first has none",
             agenda_now_items({"now": [{"label": "x", "goal": "GOAL 1 · a", "what": ""},
                                       {"label": "x", "goal": "GOAL 2 · b", "what": "why"}]}),
             [{"label": "x", "goals": ["GOAL 1 · a", "GOAL 2 · b"], "what": "why", "running": False, "waits": None}])
        case("r3 Codex L1: an item's purpose is never ERASED by a later entry for it that has none",
             agenda_now_items({"now": [{"label": "x", "goal": "GOAL 1 · a", "what": "why"},
                                       {"label": "x", "goal": "GOAL 2 · b", "what": ""}]})[0]["what"], "why")
        case("⭐ r3 Codex L2 (owner 11-05 14:37): the agenda heading is drawn in the goals' ACCENT colour, as they are",
             (re.search(r"h2\.agenda-h\{[^}]*color:var\(--accent\)", CSS) is not None,
              re.search(r"h3\.goal-h\{[^}]*color:var\(--accent\)", CSS) is not None), (True, True))
        case("r2 Codex L1: a reference in an in-flight purpose is a LINK, like everywhere else on the page",
             '— builds <a href="https://github.com/o/r/pull/9">PR #9</a></span>' in agenda_html(
                 dict(_sn509, repo="o/r", inflight_loose=[{"id": "j", "what": "builds PR #9"}])), True)
        _evil = "<b>&amp;</b>"
        _he = agenda_html({"repo": "o/r", "at": "2026-11-05 08:15",
                           "goals": [{"slug": _evil, "requests": [{"when": "2026-11-03 08:00"}], "threads": [
                               dict(_th("fix · PR #42", "inflight", [["PR", 42]]), what=_evil)]}],
                           "agenda": dict(_a509, window=_evil, change_if=_evil)})
        case("⭐ r1 Codex M3: every value the agenda block interpolates is ESCAPED — goal chip, purpose, window, change-if",
             (_he.count("&lt;b&gt;&amp;amp;&lt;/b&gt;"), "<b>&amp;</b>" in _he), (4, False))
        case("⭐ owner 11-05 14:37: each piece of work in flight is ONE line, with a chip for every goal it serves",
             ([(x["label"], x["goals"]) for x in agenda_now_items(_d509)],
              _h509.count('<span class="chip">GOAL 1 · beta</span><span class="chip">GOAL 2 · alpha</span> '
                          '<a href="/backlog-table#i11">backlog #11</a>')),
             ([("PR #42", ["GOAL 1 · beta"]), ("backlog #11", ["GOAL 1 · beta", "GOAL 2 · alpha"]),
               ("backlog #15", ["GOAL 1 · beta"]), ("build-777", ["no goal"])], 1))
        _gw = [dict(g, threads=[dict(t, what="why it exists") if t["key"] == "side · PR #42" else t for t in g["threads"]])
               for g in _g509]
        case("owner 11-05 14:37: an in-flight line says the work's PURPOSE, the thread's `what`",
             'PR #42</a> <span class="what">— why it exists</span>' in agenda_html(dict(_sn509, goals=_gw, repo="o/r")),
             True)
        # owner 11-05 15:45 (card A): RUNNING is an open PR with no declared wait; everything else is OWED, with its wait
        _rg = [{"slug": "ro", "requests": [{"when": "2026-11-04 08:00"}], "threads": [
                   _th("fix · PR #61", "open", [["PR", 61]]),
                   dict(_th("fix · PR #62", "open", [["PR", 62]]), waits="the owner"),
                   _th("fix · backlog #63", "inflight", [["backlog", 63]]),
                   dict(_th("fix · backlog #64", "inflight", [["backlog", 64]]), open_pr=65),
                   dict(_th("fix · backlog #66", "inflight", [["backlog", 66]]), waits="the weekly reset")]}]
        _rs = {"goals": _rg, "repo": "o/r", "at": "2026-11-05 16:00", "agenda": dict(_a509, steps=[]),
               "undeclared": [{"pr": 88, "title": "stray work"}]}
        _rd = agenda_digest(_rs, _rs["agenda"])
        case("⭐ owner 15:45: an open PR (or a row resolved to one) with no wait RUNS; a declared wait, or no PR, is OWED",
             [(x["label"], x["running"], x["waits"]) for x in _rd["now"]],
             [("PR #61", True, None), ("PR #62", False, "the owner"), ("backlog #63", False, None),
              ("backlog #64", True, None), ("backlog #66", False, "the weekly reset")])
        _rh = agenda_html(_rs)
        _run, _owe = (_rh.split("<h3>Running now</h3>", 1)[1].split("<h3>Owed", 1)[0],
                      _rh.split("<h3>Owed — not being worked</h3>", 1)[1].split("</div>", 1)[0])
        case("⭐ owner 15:45: the page lists running work and OWED work apart — each item in exactly one list",
             ([n for n in ("PR #61", "PR #62", "backlog #63", "backlog #64", "backlog #66", "PR #88")
               if n in _run],
              [n for n in ("PR #61", "PR #62", "backlog #63", "backlog #64", "backlog #66", "PR #88") if n in _owe]),
             (["PR #61", "backlog #64", "PR #88"], ["PR #62", "backlog #63", "backlog #66"]))
        case("⭐ owner 15:45: each owed item says what it WAITS for, and one with no declared wait says so, never a guess",
             ('<span class="waits">waits for: the owner (declared · NOT VERIFIED)</span>' in _owe,
              '<span class="waits">waits for: the weekly reset (declared · NOT VERIFIED)</span>' in _owe,
              _owe.count('<span class="waits warn">no reason recorded — idle ? days</span>'), "waits for" in _run), (True, True, 1, False))
        case("owner 15:45: an open PR no goal declares is listed under Running now BY ITS TITLE — never only counted",
             ("— stray work</span>" in _run, "1 of these PRs no goal declares" in _run), (True, True))
        case("owner 15:45: the page says a background job or agent is NOT visible to it, under Running now",
             "any other background job or agent is not visible to this page" in _run, True)
        case("owner 15:45: the recap counts running (an undeclared PR too) and owed, apart",
             agenda_recap(_rd).split(";")[0], "3 running and 3 owed across 1 goal")
        case("owner 15:45: with nothing at all, both lists say so",
             tuple(t in agenda_html(dict(_rs, goals=[], undeclared=[])) for t in ("<li>nothing running</li>", "<li>nothing owed</li>")),
             (True, True))
        case("owner 15:45: the text lines are unchanged — an undeclared PR is still only COUNTED in `now:`",
             [t for k, t in agenda_context(_rs, _rs["agenda"]) if k == "now"][0].endswith(
                 "+ 1 open PR(s) no goal declares (UNDECLARED, below)") and "PR #88" not in agenda_context(_rs, _rs["agenda"])[0][1],
             True)
        case("⭐ owner 15:45: one item under two goals with a wait declared under EITHER is owed, whichever comes first",
             [(x["running"], x["waits"]) for x in (
                 agenda_now_items({"now": [{"label": "x", "goal": "a", "what": "", "running": True, "waits": None},
                                           {"label": "x", "goal": "b", "what": "", "running": False, "waits": "y"}]})
                 + agenda_now_items({"now": [{"label": "x", "goal": "b", "what": "", "running": False, "waits": "y"},
                                             {"label": "x", "goal": "a", "what": "", "running": True, "waits": None}]}))],
             [(False, "y"), (False, "y")])
        case("owner 15:45: a declared wait's reference LINKS and is escaped",
             '<span class="waits">waits for: <a href="https://github.com/o/r/pull/9">PR #9</a> &lt;b&gt; (declared · NOT VERIFIED)'
             '</span>' in agenda_html(
                 dict(_rs, goals=[dict(_rg[0], threads=[dict(_th("fix · PR #62", "open", [["PR", 62]]), waits="PR #9 <b>")])],
                      undeclared=[])), True)
        # r1 Codex H1/M1: the two derived-state scenarios, through the REAL `derive` over parsed thread lines
        _rt = lambda body: parse_threads('## GOAL ga\n> 2026-11-01 08:00 "a"\n' + body)
        _rv = lambda goals, **kw: [(x["label"], x["running"], x["waits"]) for x in agenda_now_items(
            agenda_digest(dict(derive(goals, src(**kw), "t"), at="2026-11-05 16:00"), dict(_a509, steps=[])))]
        case("⭐ r1 Codex H1: a thread naming an OPEN PR runs even when its backlog row cannot be read",
             _rv(_rt("- fix · PR #30, backlog #11 · w\n"), fates=None,
                 ledger=[{"id": "j", "what": "building backlog #11", "on_done": "d", "at": "t"}]),
             [("PR #30, backlog #11", True, None)])
        # backlog #518 moved `resolved` before the precedence, so the case above now also reaches PR #30 through backlog #11's
        # TITLE: a named PR NO row resolves to is what still tests that the named ones are recorded (sweep shard 18, PR #516)
        case("⭐ r1 Codex H1 / backlog #518: a NAMED open PR that no row's title resolves to still runs, its row unread",
             _rv(_rt("- fix · PR #21, backlog #12 · w\n"), fates=None,
                 ledger=[{"id": "j", "what": "building backlog #12", "on_done": "d", "at": "t"}]),
             [("PR #21, backlog #12", True, None)])
        _two = ('## GOAL gb\n> 2026-11-01 09:00 "b"\n- fix · backlog #11 · via its row\n')
        case("⭐ r1 Codex M1: one open PR reached by two declarations (its number; a row whose title resolves to it) is ONE running item",
             _rv(_rt("- fix · PR #30 · named\n" + _two)), [("PR #30", True, None)])
        _twow = _two.replace("via its row", "via its row · waits on the owner")
        case("⭐ r1 Codex M1: …and a wait declared on ONE declaration is kept on that one item, which runs (backlog #816, "
             "owner 12-10); declared on BOTH, it holds the item as owed",
             (_rv(_rt("- fix · PR #30 · named\n" + _twow)), _rv(_rt("- fix · PR #30 · named · waits on the reset\n" + _twow))),
             ([("PR #30", True, "the owner")], [("PR #30", False, "the reset; the owner")]))
        case("⭐ r2 Codex H1: a thread naming an open PR, its row unread and NO ledger entry, is still listed as running",
             _rv(_rt("- fix · PR #30, backlog #11 · w\n"), fates=None), [("PR #30, backlog #11", True, None)])
        case("⭐ r2 Codex M1: a thread naming TWO open PRs is one item with a row resolved to its SECOND, and that row's wait is kept on it",
             _rv(_rt("- fix · PR #21, PR #30 · both\n" + _twow)), [("PR #21, PR #30", True, "the owner")])
        # backlog #816 (owner 12-10, option A): one PR, several threads — read off every reader of the folded item
        def _w816(body, ledger=()):
            snap = dict(derive(_rt(body), src(ledger=list(ledger)), "2026-11-05 16:00"), agenda=dict(_a509, steps=[]),
                        repo="o/r", undeclared=[])
            lis = [[html.unescape(re.sub(r"<[^>]+>", "", li)).strip() for li in re.findall(r"<li>(.*?)</li>", part)]
                   for part in _DW_SPAN.sub("", agenda_html(snap)).split("<h3>Running now</h3>", 1)[1].split("<h3>Focus", 1)[0].split("<h3>Owed", 1)]
            idle = [ln.strip() for ln in owed_idle_lines(snap, "2026-11-05 16:00") if not ln.startswith("===")]
            return lis[0], lis[1], agenda_recap(agenda_digest(snap, snap["agenda"])).split(" across")[0], idle
        _n816 = "- fix · PR #30 · named · waits on the <reset>\n"
        case("⭐ backlog #816 FALSIFIER: an open PR two threads share stays under Running now when ONE waits, led by the "
             "thread that runs and naming the thread that waits; when BOTH wait it is Owed — page and recap agree, the PR "
             "is in exactly one list — three inputs, ONE case",
             # the third input is the one the owner met (PR #696, 12-04): ONE row under two goals, so both threads have one label
             [_w816(a + t)[:3] for a, t in ((_n816, _two), (_n816, _twow), (_n816.replace("PR #30", "backlog #11"), _two))],
             [(["GOAL 1 · gaGOAL 2 · gb backlog #11 — via its row · PR #30 CI: NO CHECKS "
                "thread PR #30 (GOAL 1 · ga — named) waits for: the <reset> (declared · NOT VERIFIED)"],
               ["nothing owed"], "1 running and 0 owed"),
              (["nothing running"], ["GOAL 1 · gaGOAL 2 · gb PR #30 — named waits for: the <reset>; the owner (declared · NOT VERIFIED)"],
               "0 running and 1 owed"),
              (["GOAL 1 · gaGOAL 2 · gb backlog #11 — via its row · PR #30 CI: NO CHECKS "
                "thread backlog #11 (GOAL 1 · ga — named) waits for: the <reset> (declared · NOT VERIFIED)"],
               ["nothing owed"], "1 running and 0 owed")])
        # r2 X2-M1: the PR numbers under each heading, beside the text — a PR is under its own heading only
        def _h816(body):
            run, owed, count = _w816(body)[:3]
            return run, owed, count, *(sorted(set(re.findall(r"PR #\d+", " ".join(part)))) for part in (run, owed))
        _b816 = "- fix · PR #21, PR #30 · both · waits on the owner\n"
        case("⭐ backlog #816: a waiting thread of TWO open PRs, one shared with a thread that runs: the shared PR is Running, "
             "the PR whose every thread waits is Owed, and each half names only its own PR (a backlog row in the label stays); "
             "with no thread that runs both are ONE Owed item — four inputs, ONE case",
             [_h816(t) for t in (_b816 + "- fix · PR #21 · solo\n", _b816 + "- fix · PR #30 · solo\n",
                                 "- fix · PR #21, backlog #11 · both · waits on the owner\n- fix · PR #30 · solo\n",
                                 _b816 + "- fix · PR #21 · solo · waits on the reset\n")],
             [(["GOAL 1 · ga PR #21 — solo · PR #21 CI: 1 pass thread PR #21 (GOAL 1 · ga — both) waits for: the owner (declared · NOT VERIFIED)"],
               ["GOAL 1 · ga PR #30 — both waits for: the owner (declared · NOT VERIFIED)"], "1 running and 1 owed", ["PR #21"], ["PR #30"]),
              (["GOAL 1 · ga PR #30 — solo · PR #30 CI: NO CHECKS thread PR #30 (GOAL 1 · ga — both) waits for: the owner (declared · NOT VERIFIED)"],
               ["GOAL 1 · ga PR #21 — both waits for: the owner (declared · NOT VERIFIED)"], "1 running and 1 owed", ["PR #30"], ["PR #21"]),
              (["GOAL 1 · ga PR #30 — solo · PR #30 CI: NO CHECKS thread backlog #11 (GOAL 1 · ga — both) waits for: the owner (declared · NOT VERIFIED)"],
               ["GOAL 1 · ga PR #21 — both waits for: the owner (declared · NOT VERIFIED)"], "1 running and 1 owed", ["PR #30"], ["PR #21"]),
              (["nothing running"], ["GOAL 1 · ga PR #21, PR #30 — both waits for: the owner; the reset (declared · NOT VERIFIED)"],
               "0 running and 1 owed", [], ["PR #21", "PR #30"])])
        _l816 = [{"id": "w", "what": "held PR #30", "on_done": "d", "at": "11-01 09:00", "waits": "the cut",
                  "until": "2026-11-04"}]
        case("⭐ backlog #816: a waiting thread whose declared date PASSED says so on the running PR's line, and the session "
             "block does not call that PR owed and idle; with every thread's date passed it does — two inputs, ONE case",
             [(r, i) for r, _o, _c, i in (_w816("- fix · PR #30 · named\n" + t, _l816) for t in (_two, ""))],
             [(["GOAL 1 · gaGOAL 2 · gb backlog #11 — via its row · PR #30 CI: NO CHECKS "
                "thread PR #30 (GOAL 1 · ga — named) wait date passed 11-04 (declared · NOT VERIFIED)"],
               []),
              (["nothing running"], ["PR #30 — wait date passed 11-04 (declared · NOT VERIFIED), not started · named"])])
        case("⭐ r3 Codex M1: a thread whose TWO rows resolve to two open PRs owns both — the second is not stray running work",
             _rv(_rt("- fix · backlog #11, backlog #12 · two rows · waits on the owner\n"),
                 open={30: {"number": 30, "title": "a (backlog #11)"}, 31: {"number": 31, "title": "b (backlog #12)"}}),
             [("backlog #11, backlog #12", False, "the owner")])
        case("⭐ backlog #518: a MIXED thread — one row merged, another resolving to an open PR — owns that PR, and its wait holds it",
             _rv(_rt("- fix · backlog #10, backlog #11 · mixed · waits on the owner\n")), [("backlog #10, backlog #11", False, "the owner")])
        case("⭐ backlog #518: …and a named MERGED PR beside a row resolving to an open PR owns it too",
             _rv(_rt("- fix · PR #20, backlog #11 · mixed · waits on the owner\n")), [("PR #20, backlog #11", False, "the owner")])
        case("backlog #518: …so the mixed thread's open PR is not reported UNDECLARED",
             [u["pr"] for u in derive(_rt("- fix · PR #20, backlog #11 · mixed\n"), src(), "t")["undeclared"]], [21, 99])
        case("r3 Codex M1: …so neither resolved PR is reported UNDECLARED",
             [u["pr"] for u in derive(_rt("- fix · backlog #11, backlog #12 · two rows\n"), src(
                 open={30: {"number": 30, "title": "a (backlog #11)"}, 31: {"number": 31, "title": "b (backlog #12)"},
                       32: {"number": 32, "title": "other"}}), "t")["undeclared"]], [32])
        case("⭐ r3 Codex L1: joining two items keeps a wait from EITHER, and running from either when none waits",
             [(x["running"], x["waits"], [h["label"] for h in x.get("held") or []]) for x in agenda_now_items({"now": [
                 {"label": "a", "goal": "g1", "what": "", "running": True, "waits": None, "prs": [21]},
                 {"label": "b", "goal": "g2", "what": "", "running": False, "waits": "w", "prs": [30]},
                 {"label": "c", "goal": "g3", "what": "", "running": True, "waits": None, "prs": [21, 30]}]})
              + agenda_now_items({"now": [
                 {"label": "a", "goal": "g1", "what": "", "running": False, "waits": None, "prs": [21]},
                 {"label": "b", "goal": "g2", "what": "", "running": True, "waits": None, "prs": [30]},
                 {"label": "c", "goal": "g3", "what": "", "running": False, "waits": None, "prs": [21, 30]}]})],
             [(True, "w", ["b"]), (True, None, [])])   # backlog #816: each PR has a thread that runs; b is the one that waits
        case("r2 Codex M1: an entry sharing a PR with TWO items joins them into one, in first-seen order",
             [(x["label"], x["goals"]) for x in agenda_now_items({"now": [
                 {"label": "a", "goal": "g1", "what": "", "running": True, "waits": None, "prs": [21]},
                 {"label": "b", "goal": "g2", "what": "", "running": True, "waits": None, "prs": [30]},
                 {"label": "c", "goal": "g3", "what": "", "running": True, "waits": None, "prs": [21, 30]}]})],
             [("a", ["g1", "g2", "g3"])])
        case("r2 Codex L1: an undeclared PR whose number is not an integer is not listed, and nothing crashes",
             [x["label"] for x in agenda_digest(dict(_rs, undeclared=[{"pr": "7", "title": "t"}, {"pr": 88, "title": "u"}]),
                                                _rs["agenda"])["stray"]], ["PR #88"])
        _fx = _h509.split("<h3>Focus", 1)[1].split("</div>", 1)[0]
        case("⭐ owner 11-05 14:37: the focus is the next steps under a chip per goal, in step order, one step per line",
             re.findall(r'<span class="chip">([^<]*)</span>|<b>(\d+)\.</b>', _fx),
             [("GOAL 1 · beta", ""), ("", "1"), ("", "2"), ("GOAL 2 · alpha", ""), ("", "1"), ("no goal", ""), ("", "5")])
        # r1 Codex L2: every heading and step reaches the page, with one context line or four, with or without change-if
        _kept = []
        for _snp in (dict(_sn509, repo="o/r"), {"agenda": dict(_a509, change_if="x"), "goals": [], "repo": "o/r"}):
            _hp = agenda_html(_snp)
            _pre = _hp.split('<pre class="tree">', 1)[1].split("</pre>", 1)[0]
            _kept.append([re.sub(r"<[^>]+>", "", ln).strip()[:2] for ln in _pre.split("\n")] == ["to", "1.", "2.", "3.", "af", "4.", "5."])
        case("⭐ #509 r1 Codex L2: the page keeps every when heading and every step, whatever lines sit above them",
             _kept, [True, True])
        case("no agenda derives to None, and the text output then shows no block",
             (derive_agenda(None, _s1), agenda_lines({"agenda": None}), "AGENDA" in render_text(derive([], _s1, "t"))),
             (None, [], False))

        # ── slice 2: the history, the goal tag, the page section, the timeline ──────────────────────────────
        _h_cur = [dict(ag, at="t1", id=1, ticked=[],
                       replaced={"at": "t2", "states": [{"n": 1, "state": "merged"}, {"n": 3, "state": FREE}]}),
                  dict(parse_agenda("window: w2\n## g\n- backlog #12 · x\n"), at="t2", id=2, ticked=[],
                       replaced={"at": "t3", "states": [{"n": 1, "state": "next"}]}),
                  dict(ag, at="t3", id=3, ticked=[], replaced=None)]
        _hist = agenda_history(_h_cur)
        case("agenda_history keeps every REPLACED agenda, newest first, the open one left out",
             ([h["id"] for h in _hist], agenda_history([dict(ag, at="t", id=1, ticked=[], replaced=None)])), ([2, 1], []))
        case("⛔ a history step keeps its FROZEN state; one the frozen list omits is `cannot`, never re-derived",
             [st["state"] for st in _hist[1]["steps"]] if len(_hist) > 1 else _hist,
             ["merged", "cannot", FREE, "cannot"])
        case("history_line says when each was set and replaced, and how much was done by then",
             [history_line(h) for h in _hist],
             ["agenda #2 · set t2 · replaced t3 · 0/1 done by then · w2",
              "agenda #1 · set t1 · replaced t2 · 1/4 done by then · until the reset"])
        _cur_ag = derive_agenda(dict(ag, at="t3", id=3, ticked=[]), _s1)
        _lh = agenda_lines({"agenda": _cur_ag, "agenda_history": _hist})
        case("--print lists the earlier agendas under the current one, newest first, one line each",
             _lh[-3:], ["  earlier agendas (2), newest first — collapsed on the page",
                        "    " + history_line(_hist[0]), "    " + history_line(_hist[-1])])
        def _gas(g, a):
            try:
                return goal_agenda_steps(g, a)
            except (KeyError, TypeError) as exc:     # a value, so a mutant reaches this case rather than crashing
                return type(exc).__name__
        case("a goal is tagged with the steps naming a ref its threads name — never a free step, never a bad agenda",
             (goal_agenda_steps({"threads": [{"refs": [["backlog", 11]]}, {"refs": [["PR", 30]]}]}, _cur_ag),
              goal_agenda_steps({"threads": [{"refs": [["PR", 20]]}, {"refs": [["backlog", 12]]}]}, _cur_ag),
              goal_agenda_steps({"threads": [{"refs": [["backlog", 11]]}]}, None),
              _gas({"threads": [{"refs": [["backlog", 11]]}]}, {"malformed": "x"})),
             ([2], [1, 4], [], []))
        case("tag_text is one spelling, and empty for no steps", (tag_text([2, 4]), tag_text([])),
             (" · agenda step 2, 4", ""))
        _gs = derive(parse_threads('## GOAL g\n> 2026-01-01 00:00 "q"\n- fix · backlog #11 · f\n'
                                   '## GOAL h\n> 2026-01-02 00:00 "q2"\n- fix · backlog #40 · f\n'), _s1, "t")
        _gs["agenda"] = _cur_ag
        case("--print tags the goal its step names, and only that goal",
             [ln for ln in tree_lines(_gs) if ln.startswith("GOAL")],
             ['GOAL 1 · g (2026-01-01 00:00) "q" · agenda step 2', 'GOAL 2 · h (2026-01-02 00:00) "q2"'])
        case("the page draws the same tag beside that goal's heading, once",
             render_tree_html(_gs).count('<span class="goal-agenda">agenda step 2</span>'), 1)
        _ah = agenda_html({"agenda": _cur_ag, "agenda_history": _hist})

        def _hist_nested(s: str) -> bool:
            # walk the <details> tags as a stack: every row opens INSIDE the wrapper, and every tag closes
            # (PR #669 r1: a substring test passed with the wrapper closed after the first row)
            stack: list[str] = []
            inside: list[bool] = []
            for m in re.finditer(r'<details(?: class="([^"]*)")?[^>]*>|</details>', s):
                if m.group(0) == "</details>":
                    if not stack:
                        return False
                    stack.pop()
                    continue
                if m.group(1) == "fold agenda-hist":
                    inside.append("fold agenda-hist-all" in stack)
                stack.append(m.group(1) or "")
            return not stack and bool(inside) and all(inside)
        case("the page's AGENDA section: the current steps, then each earlier agenda as ONE collapsed line, newest "
             "first, all inside ONE collapsed 'Earlier agendas' title that encloses every line",
             (_ah.count('<details class="fold agenda-hist">'), -1 < _ah.find("agenda #2") < _ah.find("agenda #1"),
              _ah.count('<details class="fold agenda-hist-all"><summary>Earlier agendas (2), newest first</summary>'),
              -1 < _ah.find('class="fold agenda-hist-all"') < _ah.find('class="fold agenda-hist"')
              < _ah.rfind('class="fold agenda-hist"') < _ah.rfind("</details></details>"),
              "<details open" in _ah, "changes if: the owner reprioritises" in _ah, "4. ⬜ backlog #12" in _ah,
              "1. ✅ backlog #12" in _ah or "1. ⬜ backlog #12" in _ah, _hist_nested(_ah)),
             (2, True, 1, True, False, True, True, True, True))
        try:  # a forced change-if line must FAIL this case by name, not take the suite down
            _ah0 = agenda_html({"agenda": derive_agenda(dict(parse_agenda("window: w\n## g\n- x\n"), at="t", id=1,
                                                             ticked=[]), _s1)})
        except Exception as _e:  # noqa: BLE001
            _ah0 = f"CRASH {type(_e).__name__}"
        case("an agenda with no change-if draws every step, none mistaken for the change-if line",
             ("changes if" in _ah0, '<pre class="tree"><span class="ag-when">g</span>\n' in _ah0, "1. ◇ x" in _ah0, "earlier agendas" in _ah0.lower()),
             (False, True, True, False))
        case("no agenda: the page SAYS none is recorded; a malformed one is said as a warning",
             ("AGENDA — none recorded" in agenda_html({"agenda": None}),
              'class="warn">AGENDA — NOT READ: MALFORMED — bad' in agenda_html({"agenda": {"malformed": "bad"}})),
             (True, True))
        case("⛔ a snapshot with NO agenda key says it was not captured — never that there was none (r1 Codex M3)",
             ("not captured in this snapshot" in agenda_html({}), "none recorded" in agenda_html({}),
              "not captured" in agenda_html({"agenda": None})), (True, False, False))
        def _agn(i, at, steps):
            """A snapshot whose agenda has the FULL shape snap_agenda checks; `steps` is [(state, text)]."""
            return {"goals": [], "undeclared": [], "inflight_loose": [],
                    "agenda": {"id": i, "at": at, "window": "w", "change_if": None,
                               "steps": [{"n": n, "state": st, "text": tx, "when": "g", "detail": "d", "refs": []}
                                         for n, (st, tx) in enumerate(steps, 1)]}}
        _p0 = _agn(1, "t1", [("next", "a"), ("open", "b")])
        _p1 = _agn(1, "t1", [("merged", "a"), ("open", "b")])
        _p2 = _agn(2, "t2", [("next", "a")])
        case("the timeline says when an agenda is recorded, and each step whose state moved",
             (changes(_p0, _p1), changes(_p1, _p2)),
             (["agenda step 1: next → ✅ merged — a"], ["agenda recorded: set t2, 1 step(s)"]))
        _p4 = _agn(2, "t1", [("next", "B")])
        case("⛔ a second agenda in the SAME minute is a new agenda, never a false step move (r1 Codex M2)",
             changes(_p1, _p4), ["agenda recorded: set t1, 1 step(s)"])
        # r2 Codex H1/M2 — the class: a malformed value or a missing identity on EITHER side, never a crash, never a move
        _noid = dict(_p0, agenda={k: v for k, v in _p0["agenda"].items() if k != "id"})
        _noat = dict(_p1, agenda={k: v for k, v in _p1["agenda"].items() if k != "at"})
        _worlds = []
        for _a, _b in ((dict(_p0, agenda=True), _p1), (_p0, dict(_p1, agenda=["bad"])), (_noid, _p1), (_p0, _noat),
                       (_noid, dict(_p1, agenda=dict(_noid["agenda"], steps=_p1["agenda"]["steps"]))),
                       (dict(_p0, agenda={"malformed": "x"}), _p1)):
            try:
                _worlds.append([c for c in changes(_a, _b) if c.startswith("agenda")])
            except Exception as exc:     # a value, so the case names the crash (r2 Codex H1)
                _worlds.append(type(exc).__name__)
        case("⛔ a malformed or identity-less agenda on either side never crashes the timeline and never yields a step "
             "move — only a valid new agenda is said to be recorded (r2 Codex H1, M2)", _worlds,
             [["agenda recorded: set t1, 2 step(s)"], [], ["agenda recorded: set t1, 2 step(s)"], [], [],
              ["agenda recorded: set t1, 2 step(s)"]])
        _bad_kinds = [snap_agenda({"agenda": v})[0] for v in
                      (dict(_p0["agenda"], steps=[dict(_p0["agenda"]["steps"][0], refs=[1])]),
                       dict(_p0["agenda"], steps=[dict(_p0["agenda"]["steps"][0], refs=[["backlog", "1"]])]),
                       True, ["bad"], {"malformed": "m"}, dict(_p0["agenda"], id=True), dict(_p0["agenda"], at=None),
                       dict(_p0["agenda"], window=3), dict(_p0["agenda"], change_if=[]),
                       dict(_p0["agenda"], steps=[{"n": 1}]), dict(_p0["agenda"], steps="x"))]
        case("snap_agenda: absent, none, ok, and every malformed shape a reader would index is MALFORMED",
             (snap_agenda({})[0], snap_agenda({"agenda": None})[0], snap_agenda(_p0)[0], _bad_kinds),
             ("absent", "none", "ok", ["malformed"] * 11))
        _bad_render = []
        for _v in (True, ["bad"], dict(_p0["agenda"], steps=[{"n": 1}])):
            try:
                _bad_render.append((agenda_lines({"agenda": _v})[0][:28], 'class="warn"' in agenda_html({"agenda": _v}),
                                    goal_agenda_steps({"threads": [{"refs": [["backlog", 1]]}]}, _v)))
            except Exception as exc:
                _bad_render.append(type(exc).__name__)
        case("⛔ a malformed agenda value is SAID by --print and the page, and tags no goal — never a crash (r2 Codex H1)",
             _bad_render, [("AGENDA — NOT READ: MALFORMED", True, [])] * 3)
        _hb = {"agenda": _p0["agenda"], "agenda_history": [{"id": 1, "at": "a"}]}
        try:
            _hv = (snap_history(_hb)[1] is not None, snap_history({"agenda_history": _hist})[1],
                   [snap_history({"agenda_history": v})[1] is not None for v in (False, "", 0, None)],
                   any("earlier agendas NOT READ" in ln for ln in agenda_lines(_hb)),
                   "earlier agendas NOT READ" in agenda_html(_hb))
        except Exception as exc:       # a value, so a mutant reaches this case rather than crashing
            _hv = type(exc).__name__
        case("⛔ earlier agendas not in an agenda's shape are SAID, never rendered or crashed on — a FALSY one too "
             "(r3 Codex L2)", _hv, (True, None, [True, True, True, True], True, True))
        _h1 = {"id": 1, "at": "a", "replaced_at": "b", "window": "w",
               "steps": [{"n": 1, "state": "merged", "text": "x", "refs": []}]}
        _hrefs = dict(_h1, steps=[dict(_h1["steps"][0], refs=1)])
        _hdup = dict(_h1, steps=[_h1["steps"][0], dict(_h1["steps"][0], text="y")])

        def _hist_said(h):
            """backlog #504: (snap_history refuses it, the page REPLAY says so) — or the crash's name, as a value."""
            try:
                return (snap_history({"agenda_history": [h]})[1] is not None,
                        "earlier agendas NOT READ" in render_page([dict(_ns, agenda=_p0["agenda"], agenda_history=[h])], "t"))
            except Exception as exc:
                return type(exc).__name__
        case("⛔ an earlier agenda's step whose refs is not a list is SAID by snap_history and the page replay, never "
             "a TypeError (backlog #504)", (_hist_said(_hrefs), _hist_said(_h1)), ((True, True), (False, False)))
        case("⛔ an earlier agenda with two steps of one n is SAID by snap_history and the page replay (backlog #504)",
             _hist_said(_hdup), (True, True))
        _pdup = _agn(1, "t1", [("next", "a"), ("merged", "a")])
        _pdup["agenda"]["steps"][1]["n"] = 1
        case("⛔ a current agenda with two steps of one n is MALFORMED, so two identical snapshots report no step "
             "move (backlog #504)",
             (snap_agenda(_pdup)[0], [c for c in changes(_pdup, json.loads(json.dumps(_pdup))) if c.startswith("agenda")]),
             ("malformed", []))
        def _rec_err(states):
            try:
                _agenda_records(json.dumps({"kind": "replaced", "at": "t", "of": 1, "states": states}), "x")
                return None
            except Malformed as exc:
                return str(exc)
        case("⛔ a frozen state that is not {n: int, state: str} is MALFORMED where it is read, never a crash later "
             "(r1 Codex H1)",
             ["a frozen state needs" in (_rec_err(x) or "") for x in
              ([{"n": [], "state": "merged"}], [{"n": 1, "state": {"bad": 1}}], [{"n": True, "state": "next"}], ["x"])]
             + [_rec_err([{"n": 1, "state": "merged"}])], [True, True, True, True, None])

        def _refs_err(refs):
            """backlog #504: an agenda step with these `refs` -> True if refused as MALFORMED for its refs, None if it
            passes, or the crash's name — a value, so a mutant reaches the case rather than crashing it."""
            try:
                _agenda_records(json.dumps({"kind": "agenda", "at": "t", "id": 1, "window": "w",
                                            "steps": [{"when": "g", "text": "x", "refs": refs}]}), "x")
                return None
            except Malformed as exc:
                return "[kind, number] pairs" in str(exc)
            except Exception as exc:
                return type(exc).__name__
        case("⛔ an agenda step's ref that is not a list is MALFORMED where it is read (backlog #504)",
             _refs_err([1]), True)
        case("⛔ an agenda step's ref with no number is MALFORMED where it is read (backlog #504)",
             _refs_err([["backlog"]]), True)
        case("⛔ an agenda step's ref with three parts is MALFORMED where it is read (backlog #504)",
             _refs_err([["backlog", 1, 2]]), True)
        case("⛔ an agenda step's ref of an unknown kind is MALFORMED where it is read (backlog #504)",
             _refs_err([["issue", 1]]), True)
        case("⛔ an agenda step's ref whose number is not an int (a bool, a string) is MALFORMED (backlog #504)",
             [_refs_err([["backlog", True]]), _refs_err([["PR", "1"]]), _refs_err([["backlog", 1.0]])],
             [True, True, True])
        case("...and an agenda step with well-formed refs of every known kind passes (backlog #504, the control)",
             (_refs_err([["backlog", 1], ["PR", 2]]), _refs_err([])), (None, None))
        case("the known ref kinds are exactly the alternatives of the step grammar, each one parsed by it (backlog #504)",
             (sorted(REF_KINDS), [REF_RE.findall(f"{k} #7") for k in sorted(REF_KINDS)]),
             (["PR", "backlog"], [[("PR", "7")], [("backlog", "7")]]))
        # r2 Codex F2: the derivation splits the regex TEXT, so a grammar the split misreads (a group, an escaped `|`,
        # a flag) drifts. Assert from the other side: every `<word> #7` the grammar ACCEPTS, over a probe of each
        # kind's case variants and every word in the pattern text, names a known kind.
        _probe = sorted({v for k in REF_KINDS for v in (k, k.lower(), k.upper(), k.swapcase(), k.title())}
                        | set(re.findall(r"\w+", REF_RE.pattern)) | {"issue", "pr", "Backlog", "Pr"})
        case("⛔ no `<word> #7` the step grammar accepts names a kind outside the known ref kinds — a case-insensitive or "
             "regrouped grammar is caught (backlog #504, r2 Codex F2)",
             sorted({k for w in _probe for k, _n in REF_RE.findall(f"{w} #7")} - set(REF_KINDS)), [])

        _ap = r / "main" / AGENDA_REL

        def replayed(path):
            """The agendas, or the MALFORMED message as a one-item list — a value a case can name, not a crash."""
            try:
                return agendas(read_agenda_log(path))
            except Malformed as exc:
                return [str(exc)]
        _ag2 = parse_agenda("window: tomorrow\n## g\n- backlog #12 · next one\n")
        record_agenda(_ap, ag, "2026-11-04 10:00", _s1)
        record_agenda(_ap, _ag2, "2026-11-04 11:00", _s1)
        _all = replayed(_ap)
        case("⭐ a new agenda REPLACES the current one whole, and the old one keeps its states AT replacement",
             (len(_all), _all[0]["replaced"], _all[1]["replaced"], _all[1]["window"]) if len(_all) == 2 else _all,
             (2, {"at": "2026-11-04 11:00", "states": [{"n": 1, "state": "merged"}, {"n": 2, "state": "open"},
                                                       {"n": 3, "state": FREE}, {"n": 4, "state": "next"}]},
              None, "tomorrow"))
        _ap.unlink()
        record_agenda(_ap, ag, "2026-11-04 10:00", _s1)
        record_agenda(_ap, _ag2, "2026-11-04 11:00", None)
        _ap2 = r / "main" / ".claude" / "agenda-other.jsonl"
        _wa = parse_agenda("window: w\n## g\n- backlog #12 · waits\n")
        record_agenda(_ap2, _wa, "t1", _s1, [{"key": "k", "refs": [["backlog", 12]], "waits": "the owner"}])
        record_agenda(_ap2, _wa, "t2", _s1, [{"key": "k", "refs": [["backlog", 12]], "waits": "the owner"}])
        _other = replayed(_ap2)
        case("a replacement freezes the state the declared threads give a step (❌ waiting), in its own log",
             (_other[0]["replaced"]["states"] if isinstance(_other[0], dict) else _other, _ap.is_file()),
             ([{"n": 1, "state": "blocked"}], True))
        _ap2.unlink()
        case("⛔ replaced while a source was unread: the states say CANNOT, never a guessed state",
             (lambda xs: {x["state"] for x in (xs[0]["replaced"] or {"states": []})["states"]}
              if isinstance(xs[0], dict) else xs)(replayed(_ap)),
             {"cannot"})
        _ap.unlink()

        def tick_err(n):
            try:
                tick_agenda(_ap, n, "t")
            except Malformed as exc:
                return str(exc)
            return None
        _none_yet = tick_err(1)
        record_agenda(_ap, ag, "2026-11-04 10:00", _s1)
        _refused, _range, _ok = tick_err(1), tick_err(9), tick_err(3)
        case("⛔ a tick: refused with no agenda, refused on a DERIVED step, refused out of range; a free one ticks",
             ("no agenda to tick" in (_none_yet or ""), "never ticked by hand" in (_refused or ""),
              "does not exist" in (_range or ""),
              _ok, agendas(read_agenda_log(_ap))[-1]["ticked"]),
             (True, True, True, None, [3]))
        _twice = tick_err(3)
        case("⛔ a step already ticked is refused, not ticked twice (r1 Codex M4)",
             ("already ticked" in (_twice or ""), agendas(read_agenda_log(_ap))[-1]["ticked"]), (True, [3]))

        _bad_fields = [{"kind": "agenda", "at": "t", "id": 1, "window": "w"},
                       {"kind": "agenda", "at": "t", "id": "1", "window": "w", "steps": []},
                       {"kind": "agenda", "at": "t", "id": 1, "window": "w", "steps": [{"text": "x"}]},
                       {"kind": "tick", "at": "t", "of": 1},
                       {"kind": "replaced", "at": "t", "of": 1}]
        _fe = []
        for _rec in _bad_fields:
            try:
                _agenda_records(json.dumps(_rec), "x.jsonl")
                _fe.append(None)
            except Malformed as exc:
                _fe.append("needs" in str(exc))
            except (KeyError, TypeError) as exc:     # a crash where MALFORMED belongs, as a value
                _fe.append(type(exc).__name__)
        case("⛔ a record missing a field a reader indexes is MALFORMED, never a KeyError later (r3 Codex M3)",
             _fe, [True] * 5)
        _nl = r / "nl.jsonl"
        _nl.write_text(json.dumps({"kind": "agenda", "at": "t", "id": 1, "window": "w",
                                   "steps": [{"when": "g", "text": "free", "refs": []}]}))
        tick_agenda(_nl, 1, "t2")
        case("⛔ a log whose last line has no newline is still appended to as SEPARATE records (r3 Codex M2)",
             [x["ticked"] for x in replayed(_nl)] if isinstance(replayed(_nl)[0], dict) else replayed(_nl), [[1]])
        _nl.unlink()
        _ws = r / "ws.jsonl"
        _ws.write_text("  \t ")
        record_agenda(_ws, ag, "t", None)
        case("⛔ a log that is only whitespace, with no final newline, is emptied before the newline repair — no blank "
             "line left ahead of the first record (backlog #504)",
             (_ws.read_text().count("\n"), _ws.read_text()[:1], [x["id"] for x in replayed(_ws)]), (1, "{", [1]))
        _ws.unlink()
        _tw = r / "tw.jsonl"
        _tw.write_text(json.dumps({"kind": "agenda", "at": "t", "id": 1, "window": "w",
                                   "steps": [{"when": "g", "text": "free", "refs": []}]}) + "\n   ")
        record_agenda(_tw, ag, "t2", None)
        case("⛔ a log whose last line is blanks after a record leaves no blank line before the next write (backlog #504)",
             (_tw.read_text().count("\n"), [x["id"] for x in replayed(_tw)], "" in _tw.read_text().split("\n")[:-1]),
             (3, [1, 2], False))
        _tw.unlink()
        _nn = r / "nn.jsonl"
        _nn.write_text("\n")
        record_agenda(_nn, ag, "t", None)
        case("⛔ a log that is a lone newline is emptied too, so the first record is not preceded by a blank line (backlog #504)",
             (_nn.read_text().count("\n"), _nn.read_text()[:1]), (1, "{"))
        _nn.unlink()
        # r2 Codex F1, the input verbatim: a CRLF log whose last record is followed by spaces. The repair cut at a
        # length counted after newline translation, so it removed the tick's closing `}`.
        _crlf_agenda = '{"kind":"agenda","at":"t","id":1,"window":"w","steps":[{"when":"g","text":"free","refs":[]}]}'
        _crlf_tick = '{"kind":"tick","at":"t","of":1,"step":1}'
        _crlf_data = (_crlf_agenda + "\r\n" + _crlf_tick + "   ").encode()
        _cr = r / "crlf.jsonl"
        _cr.write_bytes(_crlf_data)
        record_agenda(_cr, ag, "t2", None)
        case("⛔ a CRLF log is kept byte for byte ahead of the appended record — the blank repair never cuts into a "
             "record or its line ending (backlog #504, r2 Codex F1)",
             (_cr.read_bytes().startswith(_crlf_data),
              [(x["id"], x["ticked"]) for x in replayed(_cr)] if isinstance(replayed(_cr)[0], dict) else replayed(_cr)),
             (True, [(1, [1]), (2, [])]))
        _cr.write_bytes(_crlf_agenda.encode() + b"\r\n\r\n \t")
        record_agenda(_cr, ag, "t2", None)
        case("...and blank lines after a CRLF record are cut after its own CRLF, which is kept (backlog #504, r2 Codex F1)",
             _cr.read_bytes().startswith(_crlf_agenda.encode() + b"\r\n{"), True)
        _cr.unlink()
        # r3 Claude N1 and N2, the reviewer's inputs verbatim (`A` an agenda record, `T` a tick). The line model is
        # written out HERE, independently of the code under test: `\r\n`, a lone `\r` and `\n` each end a line, and a
        # line is blank when `str.strip()` empties it.
        _A, _T = _crlf_agenda.encode(), _crlf_tick.encode()
        _lr = r / "lone-cr.jsonl"

        def _ids(path):
            """Each agenda as (id, ticked steps), or the MALFORMED message as a one-item list."""
            got = replayed(path)
            return [(x["id"], x["ticked"]) for x in got] if all(isinstance(x, dict) for x in got) else got

        def after_record(data):
            """(the log replayed before, `record_agenda`'s outcome, the log replayed after, a blank line left ahead of the
            appended record) for a log holding `data` — every outcome a value a case can name."""
            _lr.write_bytes(data)
            before = _ids(_lr)
            try:
                record_agenda(_lr, ag, "t2", None)
                wrote = "ok"
            except Malformed as exc:
                wrote = f"Malformed: {exc}"
            lines = re.split(r"\r\n|\r|\n", _lr.read_bytes().decode("utf-8"))
            after = _ids(_lr)
            return before, wrote, after, any(not ln.strip() for ln in lines[:-1])
        case("⛔ a log whose lines end in a lone CR is read AND written: the writers' line model is the reader's "
             "(backlog #504, r3 Claude N1)",
             after_record(_A + b"\r" + _T + b"\r"), ([(1, [1])], "ok", [(1, [1]), (2, [])], False))
        case("⛔ a blank tail the reader skips is cut, whatever its whitespace or line ending — one meaning of blank for the "
             "reader and the cut (backlog #504, r3 Claude N2)",
             ([after_record(_A + t)[1:] for t in (b"\n\x0c", b"\n\x0b\n", b"\n\xc2\xa0", b"\r\r\n", b"\r   ")],
              after_record(b"\x0c\n")[1:], _lr.read_bytes()[:1]),
             ([("ok", [(1, []), (2, [])], False)] * 5, ("ok", [(1, [])], False), b"{"))
        _lr.unlink()
        # r2 Codex F3, the input verbatim: an unfinished record whose string ends in spaces. Recording is refused,
        # and the refused log is left exactly as it was — nothing is cut before the log is validated.
        _uf = r / "unfinished.jsonl"

        def refused_unchanged(data):
            """(refused as malformed, the log left exactly as it was) for a log holding `data`."""
            _uf.write_text(data)
            try:
                record_agenda(_uf, ag, "t", None)
                refused = False
            except Malformed:
                refused = True
            return refused, _uf.read_text() == data
        # the second input has a blank tail the repair WOULD cut — so the order (validate, then cut) is what is tested
        case("⛔ a log recording refuses as malformed is left unchanged — nothing is cut before it is validated "
             "(backlog #504, r2 Codex F3)",
             [refused_unchanged('{"kind":"agenda","text":"unfinished   '),
              refused_unchanged('{"kind":"agenda","text":"unfinished\n  \t')],
             [(True, True), (True, True)])
        _uf.unlink()

        def replay_err(recs):
            try:
                agendas(recs)
            except Malformed as exc:
                return str(exc)
            return None
        _A = {"kind": "agenda", "at": "t1", "id": 1, "window": "w", "steps": []}
        _B = {"kind": "agenda", "at": "t2", "id": 2, "window": "w", "steps": []}
        _rA = {"kind": "replaced", "at": "t2", "of": 1, "states": []}
        _bad_replays = [
            [{"kind": "tick", "at": "t0", "of": 1, "step": 1}, _A],              # a tick before any agenda
            [_rA, _A],                                                          # a replacement before any
            [_A, _B, _rA],                                                      # B never closed A; rA arrives late
            [_A, _rA, _B, {"kind": "tick", "at": "t3", "of": 1, "step": 1}],     # a late tick for replaced A
            [_A, _rA, dict(_B, id=3)],                                          # an id out of sequence
            [_A, _rA],                                                          # then a tick on closed A ↓
        ]
        _errs = [replay_err(r) for r in _bad_replays[:5]]
        case("⛔ a replay record naming a closed or absent agenda is MALFORMED, never dropped or misattributed "
             "(r1 Codex H2)", [bool(e) for e in _errs], [True] * 5)
        case("...and a well-formed replace-then-tick replays to the right agenda",
             [(x["id"], x["ticked"], bool(x["replaced"]))
              for x in agendas([_A, _rA, _B, {"kind": "tick", "at": "t3", "of": 2, "step": 1}])],
             [(1, [], True), (2, [1], False)])
        _ap.write_text(_ap.read_text() + json.dumps({"kind": "replaced", "at": "t9", "of": 1, "states": []}) + "\n")
        _int_tick, _int_rec = tick_err(3), None
        try:
            record_agenda(_ap, ag, "t9", _s1)
        except Malformed as exc:
            _int_rec = str(exc)
        case("⛔ after an interrupted write (closed, no successor) both writers refuse and append nothing (r2 Codex M3)",
             ("an interrupted write" in (_int_tick or ""), "an interrupted write" in (_int_rec or ""),
              len(read_agenda_log(_ap))), (True, True, 3))
        _ap.write_text(_ap.read_text() + "not json\n")
        try:
            read_agenda_log(_ap)
            _mal = None
        except Malformed as exc:
            _mal = str(exc)
        case("⛔ an unreadable agenda-log line is MALFORMED, never skipped", "line 4 is not an agenda record" in (_mal or ""), True)
        _ap.unlink()

        # main, end to end: record, print, replace, tick — through the real argument parsing and paths
        _af = r / "agenda.txt"
        _af.write_text(AG)
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            _rc_rec = main(["--record-agenda", str(_af)], root=r, run=fake(ok)[0], now="2026-11-04 12:00")
            _rc_tick = main(["--tick-agenda", "3"], root=r, run=fake(ok)[0], now="2026-11-04 12:01")
            _rc_pr = main(["--snapshot", "--print", "--out", str(out)], root=r, run=fake(ok)[0], now="2026-11-04 12:02")
        _said = buf.getvalue()
        case("⭐ main records an agenda, ticks it, and --print shows it under NEEDS YOU, before the tree",
             ((_rc_rec, _rc_tick, _rc_pr), "agenda recorded at 2026-11-04 12:00 (4 step(s))" in _said,
              "AGENDA — the current plan, set 2026-11-04 12:00 · until the reset" in _said,
              "3. ✅ restart the server — ticked by hand" in _said,
              _said.find("AGENDA —") != -1 and _said.find("AGENDA —") < _said.find("GOAL 1 ·"),
              (r / "main" / AGENDA_REL).is_file(), (r / AGENDA_REL).exists()),
             ((0, 0, 0), True, True, True, True, True, False))
        _step2 = next((ln for ln in _said.splitlines() if ln.strip().startswith("2. ")), "")
        case("⭐ main lends a step the `waits on` its row's declared thread carries (r1 Codex H1, the call site)",
             "waits on the owner (declared · NOT VERIFIED)" in _step2, True)
        case("the logged snapshot carries the agenda, so --page replays it",
             ((read_log(r / "main" / LOG_REL)[-1:] or [{}])[0].get("agenda") or {}).get("at"), "2026-11-04 12:00")
        _af2 = r / "agenda2.txt"
        _af2.write_text("window: later\n## g\n- backlog #12 · next one\n")
        with contextlib.redirect_stdout(io.StringIO()):
            _rc_h = main(["--record-agenda", str(_af2), "--snapshot", "--page", "--out", str(out)], root=r,
                         run=fake(ok)[0], now="2026-11-04 12:05")
        _last = (read_log(r / "main" / LOG_REL)[-1:] or [{}])[0]
        _pg = out.read_text() if out.is_file() else ""
        case("⭐ main logs the history IN the snapshot (so --page replays it), and the page draws the agenda under "
             "NEEDS YOU, above the tree",
             (_rc_h, [h["id"] for h in _last.get("agenda_history") or []], (_last.get("agenda") or {}).get("window"),
              _pg.count('class="fold agenda-hist"'),
              0 < _pg.find('<section class="needs') < _pg.find('<section class="agenda"') < _pg.find("<h2>Now</h2>")),
             (0, [1], "later", 1, True))
        with contextlib.redirect_stdout(io.StringIO()):
            _rc_badtick = main(["--tick-agenda", "1"], root=r, run=fake(ok)[0], now="2026-11-04 12:03")
        case("⛔ main exits 1 on a refused tick (a derived step)", _rc_badtick, 1)
        _b2 = io.StringIO()
        with contextlib.redirect_stdout(_b2):
            try:
                _rc_missing = main(["--record-agenda", str(r / "no-such-agenda.txt")], root=r, run=fake(ok)[0], now="t")
            except OSError as exc:        # a traceback in the CLI — a value here, so the case below names it
                _rc_missing = type(exc).__name__
            _rc_zero = main(["--tick-agenda", "0"], root=r, run=fake(ok)[0], now="t")
        case("⛔ a missing agenda file is CANNOT RUN (2), and `--tick-agenda 0` is a refused tick (1), "
             "never the default run (r1 Codex M3, M5)",
             (_rc_missing, "CANNOT RUN — the agenda file" in _b2.getvalue(), _rc_zero,
              "step 0 does not exist" in _b2.getvalue(), "snapshot logged" in _b2.getvalue()),
             (2, True, 1, True, False))
        (r / "main" / AGENDA_REL).write_text(json.dumps({"kind": "agenda", "at": "old", "id": 1, "window": "w"}) + "\n")
        _b3 = io.StringIO()
        _n_before = len(read_log(r / "main" / LOG_REL))
        with contextlib.redirect_stdout(_b3):
            try:
                _rc_old = main(["--snapshot", "--print", "--out", str(out)], root=r, run=fake(ok)[0],
                               now="2026-11-04 12:09")
            except (KeyError, TypeError) as exc:     # the r3 crash, as a value the case below names
                _rc_old = type(exc).__name__
        case("⛔ a malformed agenda log is SAID (exit 1, the block reads NOT READ) and the snapshot is STILL logged "
             "(r2 Codex M4) — a record MISSING a field included (r3 Codex M3)",
             (_rc_old, "AGENDA — NOT READ: MALFORMED" in _b3.getvalue(), len(read_log(r / "main" / LOG_REL)) - _n_before,
              "GOAL 1 ·" in _b3.getvalue()), (1, True, 1, True))
        (r / "main" / AGENDA_REL).unlink()
        if _log_before is not None:
            _log_p.write_text(_log_before)
        run, _ = fake([(["git", "fetch"], (128, "offline"))] + ok[1:])
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            rc_down = main(["--snapshot", "--page", "--out", str(out)], root=r, run=run, now="2026-10-28 09:10")
        case("⛔ main exits 2 when a source cannot run, logs nothing, and the page says why",
             (rc_down, len(read_log(r / "main" / LOG_REL)),
              out.is_file() and "could NOT run" in out.read_text()), (2, 1, True))
        case("⛔ the log is written to the MAIN checkout's git-ignored .claude/, never the root's",
             ((r / "main" / LOG_REL).is_file(), (r / LOG_REL).exists()), (True, False))
        _write_world(r, good + "stray\n")
        with contextlib.redirect_stdout(io.StringIO()):
            rc_bad = main(["--snapshot"], root=r, run=fake(ok)[0])
        case("⛔ a malformed threads file exits 1, loudly", rc_bad, 1)
        # goal node tree Task 14: the tree is read by the ONE parser; one that cannot be read, or declares no node, is
        # CANNOT RUN (2) and logs nothing — never a page drawn over no tree.
        _write_world(r, good)
        _n_tree = len(read_log(r / "main" / LOG_REL))
        _tree_rcs = []
        for _ft in (None, "# Feature map\n\nno node here\n"):
            if _ft is None:
                (r / FEATURES_REL).unlink()
            else:
                (r / FEATURES_REL).write_text(_ft)
            _bt = io.StringIO()
            with contextlib.redirect_stdout(_bt):
                _tree_rcs.append((main(["--snapshot", "--print"], root=r, run=fake(ok)[0], now="2026-10-28 09:40"),
                                  "CANNOT RUN" in _bt.getvalue() and FEATURES_REL in _bt.getvalue()))
        case("⛔ a tree that cannot be read is CANNOT RUN, and logs nothing",
             (_tree_rcs, len(read_log(r / "main" / LOG_REL)) - _n_tree), ([(2, True), (2, True)], 0))
        # ...and the page reads the LOG through `was:`: after a rename, every snapshot logged under the old heading is
        # drawn under the node's current slug (spec §2.4) — the call site of `resolve_snapshot`, not only the helper.
        (r / THREADS_REL).write_text(good.replace("## GOAL alpha-one", "## GOAL alpha-renamed"))
        (r / FEATURES_REL).write_text("# Feature map\n## PRODUCT\n### alpha-renamed\nfor: A.\nwas: alpha-one\n"
                                      "### beta\nfor: B.\n")
        with contextlib.redirect_stdout(io.StringIO()):
            _rc_ren = main(["--page", "--out", str(out)], root=r, run=run_ok, now="2026-10-28 09:45")
        _ren_ids = re.findall(r'<section class="goal" id="goal-([\w-]+)"', out.read_text() if out.is_file() else "")
        case("⛔ history: the page draws a pre-rename log under the node's current slug",
             (_rc_ren, "alpha-renamed" in _ren_ids, "alpha-one" in _ren_ids), (0, True, False))
        # r1 Codex 2 / Claude F2: the APPEND path reads both snapshots through `was:` before comparing — a rename
        # alone logs nothing. A snapshot is logged under the old heading, the heading renamed, --snapshot run again.
        _write_world(r, good)
        _ren_said = []
        for _thr_text, _ft in ((good, None), (good.replace("## GOAL alpha-one", "## GOAL alpha-renamed"),
                               "# Feature map\n## PRODUCT\n### alpha-renamed\nfor: A.\nwas: alpha-one\n"
                               "### beta\nfor: B.\n")):
            (r / THREADS_REL).write_text(_thr_text)
            if _ft is not None:
                (r / FEATURES_REL).write_text(_ft)
            _br = io.StringIO()
            with contextlib.redirect_stdout(_br):
                _rc_r = main(["--snapshot"], root=r, run=fake(ok)[0], now="2026-10-28 09:50")
            _ren_said.append((_rc_r, len(read_log(r / "main" / LOG_REL)),
                              "unchanged since the newest snapshot" in _br.getvalue()))
        case("⛔ history: a rename alone appends no snapshot (the --snapshot append path)",
             (_ren_said[1][0], _ren_said[1][1] - _ren_said[0][1], _ren_said[1][2]), (0, 0, True))
        _write_world(r, good)
        (r / "main" / LOG_REL).unlink(missing_ok=True)
        with contextlib.redirect_stdout(io.StringIO()):
            rc_empty = main(["--page", "--out", str(out)], root=r, run=run_ok)
        case("⛔ --page over an empty log is CANNOT RUN, and renders nothing", rc_empty, 2)
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            rc_none = main(["--snapshot"], root=r / "main", run=run_ok)
        buf_nomain = io.StringIO()
        with contextlib.redirect_stdout(buf_nomain):
            rc_nomain = main(["--page"], root=r, run=run_nogit)
        case("⛔ no main checkout to hold the log is CANNOT RUN", (rc_nomain, "MAIN checkout" in
             buf_nomain.getvalue()), (2, True))
        case("⛔ a checkout with no threads file is CANNOT RUN, saying which file",
             (rc_none, f"{THREADS_REL} does not exist" in buf.getvalue()), (2, True))
        # ── backlog #610: only regen-pages.py's fresh clone writes the SERVED page ─────────────────────────
        _write_world(r, good)
        _g610, _served = globals(), r / "served.html"
        _saved_out, _saved_env = _g610["DEFAULT_OUT"], os.environ.pop(_SS.MAIN_CHECKOUT_ENV, None)
        _g610["DEFAULT_OUT"] = _served
        try:
            for _argv610 in ([], ["--page"], ["--snapshot", "--page"]):
                _b610 = io.StringIO()
                with contextlib.redirect_stdout(_b610):
                    _rc610 = main(_argv610, root=r, run=run_ok, now="2026-11-11 19:40")
                case(f"⛔ backlog #610: a direct run ({' '.join(_argv610) or 'bare'}) never writes the SERVED page, "
                     f"and logs nothing", (_rc610, "regen-pages.py --page goal-tree" in _b610.getvalue(),
                                           _served.exists(), (r / "main" / LOG_REL).exists()), (2, True, False, False))
            with contextlib.redirect_stdout(io.StringIO()):
                _rc610p = main(["--snapshot", "--page", "--out", str(r / "preview.html")], root=r, run=run_ok,
                               now="2026-11-11 19:41")
            case("backlog #610: ...while an explicit --out (a preview) is still written",
                 (_rc610p, (r / "preview.html").is_file(), _served.exists()), (0, True, False))
            (r / "alias").mkdir(exist_ok=True)
            (r / "link.html").symlink_to(_served)
            for _alias in (r / "alias" / ".." / "served.html", r / "link.html"):
                _ba = io.StringIO()
                with contextlib.redirect_stdout(_ba):
                    _rca = main(["--page", "--out", str(_alias)], root=r, run=run_ok, now="2026-11-11 19:43")
                case(f"⛔ backlog #610 r1 (X1/F2): the served page spelled another way ({_alias.name}) is refused too",
                     (_rca, "regen-pages.py --page goal-tree" in _ba.getvalue(), _served.exists()), (2, True, False))
            os.environ[_SS.MAIN_CHECKOUT_ENV] = str(r / "main")
            with contextlib.redirect_stdout(io.StringIO()):
                _rc610c = main(["--page"], root=r, run=run_ok, now="2026-11-11 19:42")
            case("⛔ backlog #610: ...and inside regen-pages' clone (REGEN_MAIN_CHECKOUT set) the served page IS written",
                 (_rc610c, _served.is_file()), (0, True))
        finally:
            _g610["DEFAULT_OUT"] = _saved_out
            os.environ.pop(_SS.MAIN_CHECKOUT_ENV, None)
            if _saved_env is not None:
                os.environ[_SS.MAIN_CHECKOUT_ENV] = _saved_env

    globals()["_git_batch"] = _saved_batch

    # ── r1 X3 (Codex's arrangement): a REAL git worktree whose plans exist while the MAIN checkout has
    # no `.claude/plans/` at all. Real git, because `plan_dirs` reads `git worktree list`; the suite runs
    # inside `fixture_git.isolated()`, so no caller GIT_* reaches it.
    import subprocess as _sp
    with tempfile.TemporaryDirectory() as dx:
        _m = pathlib.Path(dx).resolve() / "main"
        _m.mkdir()

        def _git(*args, cwd=_m):
            return _sp.run(["git", "-c", "user.name=t", "-c", "user.email=t@t", "-c", "commit.gpgsign=false",
                            "-C", str(cwd), *args], capture_output=True, text=True, timeout=60)
        _git("init", "-q")
        _git("commit", "-q", "--allow-empty", "-m", "root")
        _side = pathlib.Path(dx).resolve() / "side"
        _git("worktree", "add", "-q", str(_side), "-b", "side")
        (_side / ".claude" / "plans").mkdir(parents=True)
        (_side / ".claude" / "plans" / "side-only.md").write_text("<!-- parent: - -->\n- [ ] a")
        (_m / "docs").mkdir()
        (_m / ASKS_REL).mkdir()   # dashboard-retire S1: the ask store, empty and READ
        (_m / BACKLOG_REL).write_text(BACKLOG_FIXTURE)

        def _run_x3(cmd, cwd, timeout):
            if cmd[:2] == ["git", "rev-parse"]:
                return 0, str(_m / ".git") + "\n"
            if cmd[:2] == ["git", "fetch"]:
                return 0, ""
            if cmd[:2] == ["git", "log"]:
                return 0, "abc1234\t2026-11-03 19:09\tone (#20)\n"
            if cmd[:3] == ["gh", "pr", "list"]:
                return 0, "[]"
            if cmd[:2] == ["gh", "repo"]:
                return 0, '{"nameWithOwner": "o/r"}'
            return 1, "unexpected"
        _sx = collect(_m, _run_x3)
        case("⭐ #389 r1 X3: a worktree's plans are read when the MAIN checkout has no .claude/plans/, "
             "and the missing directory is still a note",
             ([p["plan"] for p in _sx["plans"]], "plans" in _sx["errors"],
              any("no .claude/plans/ in the main checkout" in n for n in _sx["plan_notes"])),
             (["side-only"], False, True))

    _cases_650(case)
    _cases_672(case)
    _cases_815(case)
    _self_test_cases_768(case)
    _cases_862(case)
    _cases_862_r1(case)
    _cases_862_r2(case)
    _cases_862_p6(case)
    _cases_392(case)      # backlog #392: changed since T
    _cases_392_r1(case)   # backlog #392 r1 fold: the review's findings
    _cases_996_t2(case)   # backlog #996 Task 2: the done-when evaluator
    _cases_996_t3(case)   # backlog #996 Task 3: the verdict in place, and done_note
    _cases_996_t3_main(case)   # backlog #996 Task 3 row 13: end to end through main
    _cases_996_replay(case)   # backlog #996 Task 5: the replay, S1's acceptance
    _cases_1000_t6(case)   # backlog #1000 Task 6: the provenance table and the mark on hand-written claims
    _cases_1000_t7(case)   # backlog #1000 Task 7: an unread source is said, in every section it feeds


if __name__ == "__main__":
    sys.exit(main())
