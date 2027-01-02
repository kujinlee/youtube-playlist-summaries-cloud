#!/usr/bin/env python3
"""One always-visible page: every GOAL this project is pursuing, and where each one stands.

    python3 scripts/gen-goals-page.py              # -> goals.html in the page root, served at /goals
    python3 scripts/gen-goals-page.py --print-out  # print the path that run would write, and build nothing
    python3 scripts/gen-goals-page.py --fragment-only <path>
    python3 scripts/gen-goals-page.py --self-test  # 150 cases: pure functions, and `collect` over a built world

WHY THIS EXISTS
---------------
Asked for "the plan for stable blob addressing" on 2026-08-24, I could not find it and spent an hour
re-deriving a roadmap that already existed. ADR-0010 fixed the *membership* half: every living spec
and plan now declares the goal it belongs to. This is the other half — the view over those
declarations, so a goal is one click rather than one search.

It closes three filed items that were circling the same page: backlog #56 (the roadmap as a page),
#59 (the decision index) and #64's page half. One page, one script, keyed by ANCHOR.

NOTHING ON THIS PAGE IS HAND-MAINTAINED, AND THAT IS THE WHOLE DESIGN
--------------------------------------------------------------------
ADR-0010's rule is *point at the roadmap for state, never copy it* — a page holding its own copy of
"where things stand" becomes the fourth document that drifts, which is the failure the anchor system
exists to prevent. So every field is DERIVED, exactly as `gen-backlog-page.py` renders
`docs/backlog.md` rather than holding a second copy of it:

  membership       <- the `Anchor:` headers on specs/plans          (ADR-0010)
  decision status  <- docs/adr/*.md front matter AND in-body ⟳ amendments
  milestone state  <- the spine's own `### M<n>` headings and their ✅ / ◀ / ⛔ markers
  backlog rows     <- `roots`/`depends` in docs/backlog-page.json, keyed by anchor slug (plan Task 9)
  last activity    <- git log, per document

READ THE IN-BODY AMENDMENTS, NOT JUST THE FRONT MATTER. ADR-0006 read `status: proposed` for three
weeks while its body carried `⟳ SUPERSEDED 2026-08-06` and `⟳ CORRECTED 2026-08-06`. A page showing
only the front matter would be confidently wrong, which is worse than showing nothing.

WHAT IT DELIBERATELY DOES NOT SHOW
----------------------------------
A review count per goal. Reviews are not anchored — 716 files, named by round and subject, across
three vocabularies. Counting them means keyword matching, which is the method that failed and caused
all of this. A number that is a lower bound of unknowable size is worse than an empty cell.

And where a goal has no milestone plan, the page says so in a fixed slot rather than leaving a gap.
Measured on the first run: 1 of 9 anchors has a spine. That absence is the finding, and a page that
hid it would be a report about its best subject rather than a dashboard over all of them.
"""
from __future__ import annotations

import argparse
import contextlib
import datetime as _dt
import fcntl
import json
import os
import pathlib
import re
import shutil
import subprocess
import sys
import tempfile

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import page_chrome  # noqa: E402
import page_markup  # noqa: E402
import ask_answerer  # noqa: E402  (backlog #886: the regenerated mark)

ROOT = pathlib.Path(__file__).resolve().parent.parent


def _load_status_parser():
    """`parse_status` from check-goal-status, so the page and the gate share ONE grammar.

    ⛔ RAISES rather than falling back to a local copy. A second implementation of this parser is
    the defect `check-vocabulary-collisions.py` exists for (17 recorded instances), and the failure
    it would produce is specific: the gate would pass a declaration the page cannot render, so a
    card would silently show nothing while the guard reported green. The precedent is
    `check-review-recorded._load_declaration_parser`, which loads the dashboard entry grammar for
    the same reason and refuses the same way.
    """
    import importlib.util
    path = ROOT / "scripts" / "check-goal-status.py"
    spec = importlib.util.spec_from_file_location("_cgs", path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"CANNOT RUN — cannot load the status grammar from {path}")
    mod = importlib.util.module_from_spec(spec)
    sys.modules["_cgs"] = mod
    spec.loader.exec_module(mod)
    return mod.parse_status
_CHECK_ANCHORS = None


def _check_anchors():
    """`check-anchors`, which OWNS the `Anchor:` header reader (`anchored_slugs`) and loads the node
    tree's own parser (`check_features`). Loaded lazily and once; RAISES like `_load_status_parser`
    rather than fall back to a local grammar (plan choice C10: one reader of one header)."""
    global _CHECK_ANCHORS
    if _CHECK_ANCHORS is None:
        import importlib.util
        path = ROOT / "scripts" / "check-anchors.py"
        spec = importlib.util.spec_from_file_location("_gg_check_anchors", path)
        if spec is None or spec.loader is None:
            raise RuntimeError(f"CANNOT RUN — cannot load the anchor reader from {path}")
        _CHECK_ANCHORS = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(_CHECK_ANCHORS)
    return _CHECK_ANCHORS


def _check_features():
    """`check-features`, the node tree's parser, as `check-anchors` loaded it — one module object."""
    return _check_anchors().check_features


DOCS = ROOT / "docs"
DATA = DOCS / "backlog-page.json"   # the backlog page's data file: `roots` and `depends` (plan Task 9)
EXPLAINERS = DOCS / "explainers"   # the topic pages whose `subject` names a node (backlog #475)
SUBDIRS = ("superpowers/specs", "superpowers/plans")
NEEDED = ("docs/features.md", "docs/goal-threads.md", "scripts/gen-backlog-page.py")   # no page without each of these

ANCHOR = re.compile(r"^>\s*\*\*Anchor:\*\*\s*`([a-z0-9-]+)`\s*—\s*\*\*ADR:\*\*\s*(none|[\d,\s]+?)\s*$")
GOAL = re.compile(r"^>\s*\*\*Goal:\*\*\s*(\S.*)$")
DATED = re.compile(r"^(\d{4}-\d{2}-\d{2})-")
FRONT_STATUS = re.compile(r"^status:\s*(.+?)\s*$", re.M)
AMENDMENT = re.compile(r"⟳[^\n]*?\b(SUPERSEDED|CORRECTED|WITHDRAWN|REVERSED|RESCOPED|RE-SCOPED)\b")
MILESTONE = re.compile(r"^#{2,4}\s+(M\d+)\s*[—-]?\s*(.*)$", re.M)

# state -> marker, for rendering only. ⛔ DERIVED FROM THE GRAMMAR AT IMPORT, never retyped: a
# second copy of this table is what `check-goal-status`'s own case forbids, and it would drift the
# moment a state is added. `needs-you` shares 🟠 with `current` by design (both are alive).
def _state_marks() -> dict[str, str]:
    import importlib.util
    path = ROOT / "scripts" / "check-goal-status.py"
    spec = importlib.util.spec_from_file_location("_cgs_marks", path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"CANNOT RUN — cannot load the status grammar from {path}")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    marks = {state: marker for marker, state in mod.STATES.items()}
    for w in mod.ALIVE_WORDS:
        marks.setdefault(w, marks["current"])
    return marks


STATE_MARK = _state_marks()

# Milestone state read off the document's OWN markers. Order matters: a heading can carry more than
# one, and "deferred" is the strongest claim a heading makes about itself.
MILESTONE_STATES = (("⛔", "deferred"), ("◀", "next"), ("✅", "done"))


# ---------------------------------------------------------------- pure parsing
def parse_header(text: str, head_lines: int = 10) -> dict:
    """{anchor, adrs, goal} from a document's opening; anchor is None when absent. PURE."""
    got: dict = {"anchor": None, "adrs": [], "goal": ""}
    for line in text.split("\n")[:head_lines]:
        if m := ANCHOR.match(line):
            got["anchor"] = m.group(1)
            raw = m.group(2)
            got["adrs"] = [] if raw == "none" else [n.strip() for n in raw.split(",") if n.strip()]
        elif m := GOAL.match(line):
            got["goal"] = m.group(1)
    return got


def parse_adr(text: str) -> dict:
    """{status, amendments} — front matter AND the in-body ⟳ trail. PURE.

    The amendment count is the point: ADR-0006 sat at `status: proposed` while its body recorded two
    corrections. Front matter alone is a claim about the day it was written.
    """
    m = FRONT_STATUS.search(text)
    status = m.group(1) if m else ""
    body = text.split("---", 2)[-1] if text.startswith("---") else text
    return {"status": status, "amendments": AMENDMENT.findall(body)}


def parse_milestones(text: str) -> list[dict]:
    """[{id, title, state}] from `### M<n>` headings. PURE.

    State comes from the heading's own marker, never from a table maintained here — that is the
    difference between rendering the plan and keeping a second copy of it.
    """
    out = []
    for mid, rest in MILESTONE.findall(text):
        state = "todo"
        for marker, name in MILESTONE_STATES:
            if marker in rest:
                state = name
                break
        # The title is everything BEFORE the first state marker. Stripping the markers in place
        # instead leaves their sentence behind — "B — ✅ **SHIPPED**" became "B — SHIPPED", which
        # reads as part of the name. The marker is where the title ends, not a character to delete.
        cut = min((rest.index(mk) for mk, _ in MILESTONE_STATES if mk in rest), default=len(rest))
        title = re.sub(r"\*\*|`|~~", "", rest[:cut]).strip(" —-·")
        out.append({"id": mid, "title": title, "state": state})
    return out


# A `depends` key is a row number by the data file's row-key rule (gen-backlog-page.py `ROW_KEY`, plan Task 8),
# restated here because this reader may not load the generator for content; `[0-9]` in `re` is ASCII only.
ROW_KEY = re.compile(r"[1-9][0-9]{0,5}")


class RootsDataUnreadable(Exception):
    """The data file is there and is not JSON, or lacks `roots` or `depends`: no backlog band can be drawn."""


def load_roots_data(path: pathlib.Path) -> dict:
    """`roots` (slug -> object) and `depends` (row -> [relation, root, note]) of the data file at `path`, read with
    `json.load`, and nothing else of it (plan Task 9, cut F′). No file is a project with no roots: both are empty.
    Raises `RootsDataUnreadable` naming the file, and the key when a key is what is missing or malformed."""
    if not os.path.lexists(path):
        return {"roots": {}, "depends": {}}
    try:
        with path.open(encoding="utf-8") as f:
            data = json.load(f)
    except (OSError, ValueError) as e:
        raise RootsDataUnreadable(f"{path} is not readable JSON: {e}") from e
    if not isinstance(data, dict):
        raise RootsDataUnreadable(f"{path} is not a JSON object")
    for key in ("roots", "depends"):
        if key not in data:
            raise RootsDataUnreadable(f"{path} lacks {key}")
        if not isinstance(data[key], dict):
            raise RootsDataUnreadable(f"{path}: {key} is not an object")
    for n in data["depends"]:
        # ASCII decimal, written canonically — never `isdigit`, which passes "²" (then `int` raises) and "٣" (r1 CX-M2).
        if ROW_KEY.fullmatch(n) is None:
            raise RootsDataUnreadable(f"{path}: depends key {n!r} is no row number written canonically (1-999999, "
                                      f"ASCII digits, no leading zero)")
    if not all(isinstance(v, list) and len(v) == 3 and all(isinstance(s, str) for s in v)
               for v in data["depends"].values()):
        raise RootsDataUnreadable(f"{path}: a depends entry is not a row number onto three strings")
    return {"roots": data["roots"], "depends": data["depends"]}


def parse_roots(data: dict) -> tuple[set[str], list[tuple[int, str, str]]]:
    """(root slugs, [(item, relation, root)]) out of the data file's `roots` and `depends`. PURE."""
    return set(data["roots"]), [(int(n), v[0], v[1]) for n, v in data["depends"].items()]


# ── inline markup is NOT implemented here. Backlog #71.
#
# What used to sit here: an `esc` that escaped `& < >` and `"` but NOT the apostrophe,
# and an `inline_md` that ran a code-span regex and then a bold regex over its output —
# so a `**` inside backticks was emphasised, and `*` was not supported at all.
#
# MEASURED 2026-08-30 over this page's own corpus then (the anchor registry + docs/adr/*.md):
# 145 emphasis spans across 132 lines and 17 markdown links were being printed as
# literal asterisks and brackets, because the author wrote markup this renderer did not
# know. The apostrophe gap was real too — `esc` fed attribute values at :296 onward.
#
# The docstring here used to justify the narrowness: "goal lines are one sentence, not a
# document." The corpus disagrees, and one behaviour across all four pages was the
# decision (2026-08-30). Both names are kept because the call sites read well with them.
esc = page_markup.escape
inline_md = page_markup.render_inline


def key_html(kind: str, n) -> str:
    """`PR #N` / `backlog #N`, QUALIFIED, as `page_markup.key_html` renders it: a link to its home
    page, marked text for a backlog row that does not exist, plain text for a PR with no repo."""
    return page_markup.key_html(kind, n, esc(f"{kind} #{n}"), page_markup.REPO)


STEM_SUFFIX = re.compile(r"-(design|plan)$")


def doc_stem(name: str) -> str:
    """Filename -> the stem a spec and its plan share. PURE.

    `2026-08-29-x-design.md` and `2026-08-29-x.md` both give `2026-08-29-x`.

    ⚠ BOTH suffixes are stripped, measured rather than assumed. 2026-09-11: 91 specs end
    `-design` and 3 are bare; 91 plans are bare and 1 ends `-plan`.

    ⚠ GLOBAL vs ANCHOR-SCOPED, and the difference is large. Over ALL 187 documents this
    rule pairs 61 (stripping `-design` alone pairs 60). But `collect` calls
    `pair_documents` with ONE ANCHOR'S documents, and only 47 documents declare an anchor:
    anchor-scoped the corpus yields 41 threads of which just 6 have both halves. 35
    threads render one side absent — 21 with no plan, 14 with no spec — and that is
    correct, because an anchor-less document is invisible to this page by design. Do not
    read 61 as what the page shows.
    """
    base = name[:-3] if name.endswith(".md") else name
    return STEM_SUFFIX.sub("", base)


def pair_documents(docs: list[dict]) -> list[dict]:
    """Documents -> threads, newest stem first. PURE.

    A thread is {stem, spec, plan, docs}. EITHER SIDE MAY BE None and neither is an error:
    a spec with no plan is work not yet planned; a plan with no spec was written without
    one. The card draws them absent rather than omitting them.

    ⛔ A stem claimed by two specs would FUSE two threads invisibly. Measured 2026-09-11:
    0 stems are claimed by more than two files. The extra is kept in `docs` anyway, and
    `render_threads` renders it — the plan's review found the record keeping it while the
    page dropped it, which put the protection somewhere no reader could see.

    ⚠ The SAME dict object goes into `docs` and into the slot, which is what lets
    `render_threads` identify the extras by `is` rather than by a field that may be absent.
    """
    by_stem: dict[str, dict] = {}
    for d in docs:
        stem = doc_stem(d["name"])
        t = by_stem.setdefault(stem, {"stem": stem, "spec": None, "plan": None, "docs": []})
        t["docs"].append(d)
        slot = "plan" if d.get("kind") == "plan" else "spec"
        if t[slot] is None:
            t[slot] = d
    return sorted(by_stem.values(), key=lambda t: t["stem"], reverse=True)


NO_COMMIT = "no commit yet"     # where the page names a commit or its day and the project has none: `commit_words`
PR_TAIL = re.compile(r"\(#(\d+)\)\s*$")
# ⚠ THREE ROUNDS OF PLAN REVIEW ON THIS ONE REGEX, each fix narrower than the class:
#   r1: `^docs/` alone missed CONTEXT.md and .agents/   -> 10 real mis-taggings
#   r2: adding a bare `README` matched README-generator.ts -> 4 the other way
#   r3: anchoring with `$` missed worker/CONTEXT.md      -> nested instruction docs
# `(.*/)?` is the class: an instruction document at ANY depth, whole basename only.
# Measured 0 wrong over 19 adversarial paths.
DOC_PATH = re.compile(
    r"^(docs/|\.remember/|\.agents/"
    r"|(.*/)?(README(\.md)?|CONTEXT\.md|AGENTS\.md|CLAUDE\.md)$)")


def prs_from_log(lines) -> list[dict]:
    """`%H\\x01%as\\x01%ct\\x01%s` lines -> PR records, newest first, deduped by number. PURE.

    ⚠ ANCHORED AT THE SUBJECT TAIL. `check-backlog-closure.py:107` already paid for this:
    an any-occurrence match fired on 10 of 18 ids, the tail rule on 1, a true positive.
    A commit with no tail was pushed direct to master and is not a PR.
    """
    out, seen = [], set()
    for line in lines:
        parts = line.split("\x01")
        if len(parts) != 4:
            continue
        sha, date, seconds, subject = parts
        m = PR_TAIL.search(subject)
        if not m or m.group(1) in seen:
            continue
        seen.add(m.group(1))
        out.append({"sha": sha, "num": m.group(1), "date": date, "at": int(seconds), "subject": subject})
    return out


def files_are_code(files) -> bool:
    """True if any path lies outside this repo's documentation. PURE.

    ⛔ THIS IS A CLAIM ABOUT ONE COMMIT, NOT ABOUT A THREAD, and the spec retracted the
    stronger reading. Measured 2026-09-11: PR #147 (the ADR-0010 header backfill) touches
    ~26 documents plus three scripts, so this returns True on 22 of 47 documents and
    implemented none of them. The renderer therefore says `touched code` and shows each
    PR's document fan-out; it makes no implementation claim.
    """
    return any(f and not DOC_PATH.match(f) for f in files)


def commit_words(*ask: str, run=subprocess.run) -> str:
    """What `git <ask>` prints of the newest commit; else `NO_COMMIT` where git says that the branch has none, and "unknown"
    where git gives no answer. Git says it with exit 1 of `rev-parse -q --verify HEAD`: in a folder it does not trust, one
    it cannot read and one that is no repository it exits 128. BOUND: a branch file that holds junk exits 1 too, so there
    the page says `NO_COMMIT` of a branch that may have commits."""
    def git(*args):
        try:
            r = run(["git", *args], cwd=ROOT, capture_output=True, text=True, timeout=20)
        except (OSError, subprocess.SubprocessError):
            return None, ""
        return r.returncode, r.stdout.strip()
    code, said = git(*ask)
    if code == 0 and said:
        return said
    return NO_COMMIT if git("rev-parse", "-q", "--verify", "HEAD")[0] == 1 else "unknown"


def is_ancestor(old: str, new: str, run=subprocess.run) -> bool:
    """True when git says that commit `new` comes after commit `old`. A git that gives no answer is not a yes."""
    try:
        return run(["git", "merge-base", "--is-ancestor", old, new], cwd=ROOT, capture_output=True, timeout=20).returncode == 0
    except (OSError, subprocess.SubprocessError):
        return False


def thread_prs(thread: dict, history, is_after=lambda old, new: False) -> dict:
    """Thread + a rel->PRs lookup -> the thread with `prs` and `pr_error`. PURE.

    The union over the thread's documents, newest first, with one record for each PR number: that of its newest
    commit over ALL the documents. Commit times are whole seconds, so on two commits of one second `is_after(old, new)`
    is asked which is the newer (backlog #1158); with no answer the first one read stays. `history`
    returns None when that document could not be read; ONE such document sets `pr_error`,
    because a shorter list that looks complete is worse than a stated gap.
    """
    merged: dict[str, dict] = {}
    error = False
    # ⚠ EVERY document on the thread, not just the two named slots. `pair_documents`
    # appends all of them to `docs` — spec and plan are members — so `docs` is a superset.
    # Iterating the slots meant a collision's third document never got a history, so a PR
    # reachable only through it vanished from the thread AND from the fan-out.
    for d in thread.get("docs") or [x for x in (thread.get("spec"), thread.get("plan")) if x]:
        if not d or not d.get("rel"):
            # A document the page cannot ADDRESS is not a document git failed to read, so
            # this does not set `pr_error`. Unreachable in production: every record built
            # in `collect` carries a `rel`.
            continue
        got = history(d["rel"])
        if got is None:
            error = True
            continue
        for p in got:
            kept = merged.get(p["num"])
            if (kept is None or p["at"] > kept["at"]
                    or p["at"] == kept["at"] and p["sha"] != kept["sha"] and is_after(kept["sha"], p["sha"])):
                merged[p["num"]] = p
    prs = sorted(merged.values(), key=lambda p: (p["date"], p["num"]), reverse=True)
    return {**thread, "prs": prs, "pr_error": error}


def pr_fanout(histories) -> dict[str, int]:
    """PR number -> how many ANCHORED documents reach it. PURE.

    ⚠ ANCHORED, and the qualifier is load-bearing. A document declaring no anchor never
    enters `collect`'s history cache, so it cannot be counted: `on 22 documents` means 22
    of the 47 documents this page can see, not 22 of 187. An unqualified denominator is
    the failure this project records most often.

    ⭐ WHY THIS EXISTS. A PR touching twenty-two documents did not implement any one of
    them. PR #147 backfilled `Anchor:` headers across the corpus and also touched three
    scripts, so it is `touched code` on 22 of 47 documents. The page renders this number
    beside each PR so a bulk edit is visible as one. A THRESHOLD WAS TESTED AND REJECTED:
    discounting PRs above 2 documents also discards #176, a genuine implementation, and
    the distribution (40/12/3/1/1 documents per PR) gives any cut one data point.

    Takes the per-document PR lists from the history cache, BEFORE any thread-level
    dedupe — counting threads under-reports every PR that touched both halves of one.
    """
    out: dict[str, int] = {}
    for prs in histories:
        if not prs:               # None (unreadable) and [] alike contribute nothing
            continue
        for num in {p["num"] for p in prs}:   # one vote per DOCUMENT, not per commit
            out[num] = out.get(num, 0) + 1
    return out


# ---------------------------------------------------------------- collection
def last_touched(path: pathlib.Path) -> str:
    """YYYY-MM-DD, or '' when git cannot answer. Rendered as '—' rather than omitted."""
    try:
        r = subprocess.run(["git", "log", "-1", "--format=%as", "--", str(path)],
                           cwd=ROOT, capture_output=True, text=True, timeout=10)
        return r.stdout.strip() if r.returncode == 0 else ""
    except (OSError, subprocess.SubprocessError):
        return ""


def git_pr_history(path: pathlib.Path, run=subprocess.run) -> list[dict] | None:
    """PRs that touched `path`, newest first — or None when git cannot answer.

    ⛔ None IS NOT []. None is CANNOT RUN. [] means git answered and named no PR — and for
    a path git has never tracked it also exits 0 with empty output, so [] is precisely
    "git names no PR for this path", which is a slightly weaker claim than "no PR touched
    this document". That is the right answer for an unmerged document.

    `--follow` keeps a renamed document's history. Measured 2026-09-11: it currently adds
    PRs for 0 of 47 documents, because nothing has been renamed — its justification is real
    but untested today. ⚠ Its known hazard is live regardless: rename detection is
    similarity-based, and this repo writes dated specs derived from predecessors, so
    --follow can jump into an ancestor's history and inherit its PRs.

    ⚠ `run` IS INJECTED so this layer is testable at all. Review found the CANNOT-RUN
    predicate here, the `--follow` flag and `git_show_files`' `.splitlines()` all UNMUTATED
    — not because they were forgotten, but because nothing could reach them: `annotate_code`
    took a `show=` parameter and these did not, so a mutation on them would have SURVIVED.
    An untestable rule is an unmutatable one, and this file's most load-bearing property —
    None IS NOT [] — lived on the wrong side of that line.
    """
    try:
        r = run(["git", "log", "--format=%H\x01%as\x01%ct\x01%s", "--follow", "--", str(path)],
                cwd=ROOT, capture_output=True, text=True, timeout=20)
    except (OSError, subprocess.SubprocessError):
        return None
    if r.returncode != 0:
        return None
    return prs_from_log(r.stdout.splitlines())


def git_show_files(sha: str, run=subprocess.run) -> list[str] | None:
    """The file list of one commit, or None when git cannot answer.

    ⚠ `.splitlines()`, NOT `.split()`. `git show --name-only` emits one path per line, and
    a path containing a space would split into two entries whose tail matches no DOC_PATH
    branch — turning a documentation PR into a `code` one. No such path exists in this
    repo today; the plan review caught the two halves of one insertion disagreeing, with
    the sibling above already correct.
    """
    try:
        r = run(["git", "show", "--name-only", "--format=", "-1", sha],
                cwd=ROOT, capture_output=True, text=True, timeout=20)
    except (OSError, subprocess.SubprocessError):
        return None
    return r.stdout.splitlines() if r.returncode == 0 else None


def annotate_code(prs: list[dict], show=git_show_files) -> list[dict]:
    """Add `code`: True / False / None to each PR. `show` is injected so this is testable.

    None means the commit could not be read — NOT that it was documentation.
    """
    cache: dict[str, bool | None] = {}
    out = []
    for p in prs:
        sha = p["sha"]
        if sha not in cache:
            files = show(sha)
            cache[sha] = None if files is None else files_are_code(files)
        out.append({**p, "code": cache[sha]})
    return out


def goal_nodes(nodes: list, anchored) -> list:
    """The nodes that get a card: EVERY node of the tree, in tree order (spec §3.1, goal node tree
    Task 19). PURE. `anchored` no longer selects; it is kept so the caller reads one signature, and
    whether a card is FULL or one line is `is_bare`'s question, not this one's."""
    return list(nodes)


def is_bare(node, anchored, requests) -> bool:
    """True when the node has no document (`anchored`: slug -> the documents whose `Anchor:` names
    it), no ADR (`adrs:`), no owner request (`requests`: current slug -> its requests), no `done:`
    and no `was:`. PURE.

    Such a node renders as ONE line — name and purpose — so the ~30 nodes that are names only do not
    bury the cards that carry decisions (spec §3.1). Each term is its own clause: a node with only
    one of the five is a full card. `done:` and `was:` count because only the full card draws the
    Done and Was lines (r1 review M1) — a bare line would drop the owner's recorded decision."""
    return (node.slug not in anchored and not node.adrs and not requests.get(node.slug)
            and not node.done and not node.was)


def requests_by_node(nodes: list, text: str) -> dict[str, list[tuple[str, str]]]:
    """Every node's owner requests, read from `docs/goal-threads.md`'s text: current slug -> its
    (when, words) pairs, in file order. A request under a FORMER heading (a `was:` slug) shows under
    the node it became, through the tree's own `resolve` — history is read under the current name
    (spec §2.4). A request copied under two headings shows on each (spec §2.2, accepted repetition).

    ⛔ A heading that resolves to NO node REFUSES the build, naming it: its requests would otherwise
    vanish from every card, which reads as "nobody asked for this". G2 (`check-features`) is the
    gate; this is the page refusing to render past it, as `collect` does for a stray `Anchor:`."""
    cf = _check_features()
    out: dict[str, list[tuple[str, str]]] = {n.slug: [] for n in nodes}
    lost: list[str] = []
    for heading, reqs in cf.requests_by_goal(text).items():
        slug = cf.resolve(nodes, heading)
        if slug is None:
            lost.append(heading)
            continue
        out[slug].extend(reqs)
    if lost:
        raise SystemExit("gen-goals-page: a request heading in docs/goal-threads.md names no node of "
                         "docs/features.md — " + ", ".join(f"`## GOAL {h}` (`{h}`)" for h in lost))
    return out


def unread_headers(docs: pathlib.Path) -> list[str]:
    """The specs, plans and ADRs whose opening holds an `Anchor:` claim while `check-anchors` reads no header in it, in
    file order. Both answers are that script's: `anchored_slugs` says what is read, `anchor_claims` what is claimed.

    BOUND, both of `anchor_claims`: a document that only quotes a header in its opening is listed; a header with neither
    backticks nor an `ADR:` part is not, and its document counts as one that declares no anchor."""
    ca = _check_anchors()
    read = {rel for rels in ca.anchored_slugs(docs).values() for rel in rels}
    return [rel for rel, text, _adr in ca._documents(docs, SUBDIRS)
            if text is not None and rel not in read and ca.anchor_claims(text)]


def unread_html(unread: list[str]) -> str:
    """The list of `unread_headers` under the cards, or nothing when every header was read."""
    if not unread:
        return ""
    rows = "\n".join(f'<div class="prline"><a href="/src/{esc(rel)}">{esc(rel)}</a></div>' for rel in unread)
    return f'<section class="band"><h2 class="blab">Header not read</h2>\n<div class="docs">\n{rows}\n</div></section>\n'


def collect(docs: pathlib.Path, data: dict, nodes: list, threads_text: str) -> list[dict]:
    """One record per node (`goal_nodes`), in tree order. Reads the documents; parsing itself is pure
    above. `threads_text` is `docs/goal-threads.md`, the home of the owner's requests (spec §2.2); `data` holds the
    data file's `roots` and `depends` (`load_roots_data`).

    ⛔ A document whose header names NO current node REFUSES the build, naming the document: it
    would otherwise vanish from every card, which reads as "this goal has no such document".
    `check-anchors` G1 is the gate; this is the page refusing to render past it."""
    ca = _check_anchors()
    anchored = ca.anchored_slugs(docs)
    current = ca.check_features.current_slugs(nodes)
    unknown = {slug: rels for slug, rels in anchored.items() if slug not in current}
    if unknown:
        raise SystemExit("gen-goals-page: a document's `Anchor:` header names no current node of "
                         "docs/features.md — " + "; ".join(
                             f"`{slug}` in {', '.join(rels)}" for slug, rels in sorted(unknown.items())))
    requests = requests_by_node(nodes, threads_text)
    goal_rows = [{"slug": n.slug, "adrs": n.adrs, "goal": n.purpose, "parent": n.parent,
                  "was": n.was, "done": n.done, "requests": requests[n.slug],
                  "bare": is_bare(n, anchored, requests)} for n in goal_nodes(nodes, anchored)]
    if not goal_rows:
        raise SystemExit("gen-goals-page: docs/features.md holds no node — nothing to render")

    adrs: dict[str, dict] = {}
    for p in sorted((docs / "adr").glob("[0-9][0-9][0-9][0-9]-*.md")):
        adrs[p.name[:4]] = {**parse_adr(p.read_text()), "file": p.name,
                            "title": p.name[5:-3].replace("-", " ")}

    roots, depends = parse_roots(data)
    # Not merely unused: a roots key outside the goal nodes means the backlog graph and the
    # tree have drifted apart, which `check-anchors.py` G3 also enforces. This page would
    # silently render an empty backlog band instead, so it says so.
    stray = sorted(roots - {r['slug'] for r in goal_rows})

    by_anchor: dict[str, list] = {r["slug"]: [] for r in goal_rows}
    # Loaded ONCE here rather than per document: it executes a module, and this generator runs
    # from a hook on every write to any spec, plan or ADR.
    _status_of = _load_status_parser()
    adr_dir = f"docs/{ca.ADR_SUB}/"
    for slug, rels in anchored.items():
        if slug not in by_anchor:
            continue
        for rel in rels:
            if rel.startswith(adr_dir):     # an ADR is a decision chip, not a document row
                continue
            f = docs.parent / rel
            sub = rel[len("docs/"):].rsplit("/", 1)[0]
            _text = f.read_text()
            h = parse_header(_text)
            # ⛔ THE GRAMMAR IS IMPORTED, NOT RESTATED — see `_load_status_parser`. A line it does
            # not read is shown as written; the GATE is what refuses it, because a generator that
            # also judged would be a second place the rule lives.
            _state, _why = _status_of(_text)
            dm = DATED.match(f.name)
            by_anchor[slug].append({
                "name": f.name, "rel": f"docs/{sub}/{f.name}", "goal": h["goal"],
                "dated": dm.group(1) if dm else "", "touched": last_touched(f),
                "kind": "plan" if "plans" in sub else "spec",
                "milestones": parse_milestones(_text),
                "state": _state, "state_why": _why, "status_line": page_markup.status_line(_text),
            })

    # ⚠ MEASURED COST. This is NOT "double last_touched". `last_touched` is `git log -1`;
    # this is `git log --follow` over full history plus one `git show` per unique sha.
    # Measured 2026-09-11: build 2.4s -> 9.7s, about 4.5x, on a hook that fires on every
    # write to any spec, plan or ADR.
    hist_cache: dict[str, list[dict] | None] = {}

    def history(rel: str):
        if rel not in hist_cache:
            got = git_pr_history(ROOT / rel)
            hist_cache[rel] = None if got is None else annotate_code(got)
        return hist_cache[rel]

    out = []
    for r in goal_rows:
        ds = sorted(by_anchor[r["slug"]], key=lambda d: d["dated"], reverse=True)
        spine = next((d for d in ds if d["milestones"]), None)
        out.append({
            **r,
            "docs": ds,
            "threads": [thread_prs(t, history, is_ancestor) for t in pair_documents(ds)],
            "spine": spine,
            "adrs": [{"num": n, **adrs.get(n, {"file": None})} for n in r["adrs"]],
            "backlog": [(i, rel) for i, rel, root in depends if root == r["slug"]],
        })
    # ⚠ NO SORT: the records stay in TREE order, which `render_cards` nests (spec §3.1). The old
    # most-recently-touched order was an activity ranking, and activity is `/goal-tree`'s (spec §3).

    # Global, so computed once across every anchor rather than per card. `hist_cache` is
    # fully populated by now — the comprehension above ran `history()` for every document.
    fan = pr_fanout(hist_cache.values())
    # The page's SIXTH source is the git log, and `regen-goals-page.sh` can only watch
    # files. Merging a PR changes what the Work band should say and fires no hook, because
    # a merge is not a Write. Rendering the sha it was derived from lets a reader see the
    # input rather than infer it.
    head = commit_words("rev-parse", "HEAD")
    for a in out:
        a["fanout"], a["head"] = fan, head

    if stray:
        # Loud, not silent: an empty backlog band would look like "this goal has no rows".
        print(f"⚠ roots keys outside the goal nodes, backlog bands will be empty for them: "
              f"{', '.join(stray)}", file=sys.stderr)
    return out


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
        gap:2.5rem}
  h1,h2,h3{margin:0;line-height:1.2;text-wrap:balance}
  p{margin:0;max-width:68ch}
  code{font-family:var(--mono);font-size:.88em}
  .mast{display:flex;flex-direction:column;gap:.85rem;border-bottom:2px solid var(--ink);
        padding-bottom:1.3rem}
  .eyebrow{font-family:var(--mono);font-size:.72rem;letter-spacing:.13em;text-transform:uppercase;
           color:var(--ink-faint)}
  h1{font-size:clamp(1.8rem,4.4vw,2.6rem);font-weight:620;letter-spacing:-.022em}
  .standfirst{font-size:1.05rem;color:var(--ink-soft);max-width:62ch}
  .goal{background:var(--card);border:1px solid var(--rule);border-left:3px solid var(--structure);
        border-radius:3px;padding:1.25rem 1.4rem;display:flex;flex-direction:column;gap:1rem}
  .goal.quiet{border-left-color:var(--rule)}
  .ghead{display:flex;flex-wrap:wrap;align-items:baseline;gap:.6rem 1rem}
  .slug{font-family:var(--mono);font-size:1.02rem;font-weight:600;color:var(--structure)}
  .goal.quiet .slug{color:var(--ink)}
  .meta{font-family:var(--mono);font-size:.74rem;color:var(--ink-faint);margin-left:auto;
        font-variant-numeric:tabular-nums}
  .sentence{font-size:.98rem;color:var(--ink-soft);max-width:64ch}
  .band{display:flex;flex-direction:column;gap:.45rem}
  .blab{font-family:var(--mono);font-size:.68rem;letter-spacing:.11em;text-transform:uppercase;
        color:var(--ink-faint)}
  .chips{display:flex;flex-wrap:wrap;gap:.4rem}
  .chip{font-family:var(--mono);font-size:.73rem;padding:.22rem .5rem;border-radius:2px;
        border:1px solid var(--rule);color:var(--ink-soft);background:transparent}
  .chip.acc{color:var(--good);background:var(--good-bg);
            border-color:color-mix(in srgb,var(--good) 35%,transparent)}
  .chip.pro{color:var(--pending);background:var(--pending-bg);
            border-color:color-mix(in srgb,var(--pending) 35%,transparent)}
  .chip.sup{color:var(--ink-faint);text-decoration:line-through}
  .chip .amend{color:var(--pending);font-weight:600}
  .rungs{display:flex;flex-wrap:wrap;gap:.35rem}
  .rung{font-family:var(--mono);font-size:.73rem;padding:.24rem .55rem;border-radius:2px;
         border:1px solid var(--rule);color:var(--ink-faint);white-space:nowrap}
  .rung.done{color:var(--good);background:var(--good-bg);
             border-color:color-mix(in srgb,var(--good) 35%,transparent)}
  .rung.next{color:var(--structure);background:var(--structure-bg);font-weight:600;
             border-color:color-mix(in srgb,var(--structure) 45%,transparent)}
  .rung.deferred{color:var(--pending);background:var(--pending-bg);
                 border-color:color-mix(in srgb,var(--pending) 35%,transparent)}
  .absent{font-size:.86rem;color:var(--pending);font-style:italic}
  /* ⭐ The status badge. Colours REUSE the page's existing tokens (--good/--pending/--defect),
     which are already defined for light, dark and the OS-dark shim — `check-theme-tokens.py`
     refuses a colour defined in only one of them, and a new palette here would have been a
     second vocabulary for the same thing. `needs-you` is deliberately the LOUDEST of the alive
     states, because it is the one that asks something of the reader. */
  .st{font-family:var(--mono);font-size:.7rem;letter-spacing:.02em;padding:.1rem .4rem;
      border-radius:.3rem;white-space:nowrap;border:1px solid transparent}
  .st-shipped{color:var(--good);background:var(--good-bg);border-color:var(--good)}
  .st-current{color:var(--ink-soft);background:var(--structure-bg);border-color:var(--rule)}
  .st-needs-you{color:var(--pending);background:var(--pending-bg);border-color:var(--pending);
                font-weight:600}
  .st-parked{color:var(--ink-faint);background:transparent;border-color:var(--rule)}
  .st-obsolete{color:var(--ink-faint);background:transparent;border-color:var(--rule);
               text-decoration:line-through}
  .docs{display:flex;flex-direction:column;gap:.3rem}
  .doc{display:grid;grid-template-columns:1fr auto;gap:.3rem 1rem;align-items:baseline;
       padding:.35rem 0;border-top:1px solid var(--rule)}
  .doc .n{font-family:var(--mono);font-size:.8rem;color:var(--ink)}
  .doc .t{font-family:var(--mono);font-size:.72rem;color:var(--ink-faint);
          font-variant-numeric:tabular-nums}
  .doc .g{grid-column:1/-1;font-size:.86rem;color:var(--ink-soft);max-width:66ch}
  .thread{border-top:1px solid var(--rule);padding:.4rem 0}
  .thread summary{cursor:pointer;font-family:var(--mono);font-size:.86rem;color:var(--ink)}
  .prline{display:flex;gap:.5rem;align-items:baseline;padding:.15rem 0 .15rem 1rem;
          flex-wrap:wrap}
  .prline .t{font-family:var(--mono);font-size:.72rem;color:var(--ink-faint);
             font-variant-numeric:tabular-nums}
  .prline .g{font-size:.84rem;color:var(--ink-soft);max-width:60ch}
  .tag{font-size:.72rem;padding:.05rem .35rem;border-radius:3px;font-family:var(--mono);
       background:var(--structure-bg);color:var(--structure)}
  .tag.docs{background:var(--pending-bg);color:var(--pending)}
  /* ⚠ --ink, NOT --ink-faint. Measured during review: --rule/--ink-faint is 2.45:1 in
     light and 3.47:1 in dark, both failing WCAG AA at this size — and this is the tag for
     CANNOT RUN, the one state the design argues hardest for. */
  .tag.unknown{background:var(--rule);color:var(--ink)}
  footer{border-top:1px solid var(--rule);padding-top:1.1rem;display:flex;flex-direction:column;
         gap:.6rem;font-size:.82rem;color:var(--ink-faint)}
  .legend{max-width:70ch}
  .kids{display:flex;flex-direction:column;gap:.8rem;margin-left:1.1rem}
  .goal.bare{display:block;padding:.45rem 1rem;border-left-color:var(--rule)}
  .goal.bare .slug{color:var(--ink);font-size:.9rem;margin-right:.6rem}
  .goal.bare .sentence{font-size:.88rem}
  .goal.bare .kids{margin-top:.6rem}
  .reqs{display:flex;flex-direction:column;gap:.3rem}
  .req time{font-family:var(--mono);font-size:.72rem;color:var(--ink-faint);
            font-variant-numeric:tabular-nums;margin-right:.4rem}
  .req q{font-size:.88rem;color:var(--ink-soft)}
  a{color:var(--structure)}\n  a.n{color:var(--structure);text-decoration:underline;text-underline-offset:3px;\n      text-decoration-color:color-mix(in srgb,var(--structure) 45%,transparent)}\n  a.n:hover{text-decoration-color:var(--structure)}\n  a.chip{text-decoration:none}\n  a.chip:hover{border-color:var(--structure)}
  :focus-visible{outline:2px solid var(--structure);outline-offset:2px}
"""


# ⛔ backlog #475: the ONE rule for a card's "Explained by" line, added to `<style>` by `build` ONLY when some card
# carries one — so a page with no subject page is byte-for-byte the page this generator built before.
EXPLAINED_RULE = "  .explained{font-size:.85rem;color:var(--ink-soft);margin:.35rem 0 .1rem}\n"


def attach_explainers(records: list[dict], found: dict) -> list[str]:
    """PURE. Sets `a["explained"]` (a list of page names, possibly empty) on every record from `found`'s `("node", slug)`
    entries — `found` is `page_markup.subject_pages`' first value — and returns one sentence per such entry whose
    slug has no record. An entry of any other kind (`backlog`, `PR`, `concept`) is neither attached nor said: its
    home is another page (`page_markup.SUBJECT_HOME`). A `was:` former slug is NOT matched — the declaration names
    the node as it is called now — and its sentence names the current slug."""
    by_slug = {a["slug"]: a for a in records}
    for a in records:
        a["explained"] = []
    said: list[str] = []
    for (kind, slug), pages in sorted(found.items()):
        if kind != "node":
            continue
        if slug in by_slug:
            by_slug[slug]["explained"] = list(pages)
            continue
        now = next((a["slug"] for a in records if slug in (a.get("was") or ())), None)
        hint = f"; `{slug}` is a former name of `{now}`, so declare `node:{now}`" if now else ""
        said.append(f"{', '.join(pages)}: its subject `node:{slug}` names no node of "
                    f"docs/features.md, so no card links it{hint}")
    return said


def excluded_count(total: int, shown: int) -> int:
    """Documents present but not rendered, because they declare no anchor. PURE.

    ⛔ REFUSES on shown > total. That can only mean the two numbers were counted over
    different populations, which is the most-recorded measurement defect in this repo, and
    a negative rendered as "-36 excluded" would be believed. The branch is unreachable in
    production — both counts come from SUBDIRS — so the case exercises it directly and the
    guard is there for a future caller, not for today's.
    """
    if shown > total:
        raise ValueError(f"shown ({shown}) exceeds total ({total}) — populations disagree")
    return total - shown


def render_threads(threads: list[dict], fanout: dict[str, int]) -> str:
    """The Work band's body: one collapsible block per spec/plan thread.

    ⚠ `<details>/<summary>` is this project's existing collapsible — 21 uses in
    `gen-dashboard.py`, 6 in `gen-backlog-page.py`, and none here before this. Reused.

    ⛔ MAKES NO IMPLEMENTATION CLAIM. The tag says what the commit TOUCHED; the fan-out
    says how many anchored documents it touched. An earlier draft said `code` and
    summarised `N code PR(s)`, which presented PR #147 — a 22-document header backfill —
    as the implementation of 22 different goals, and for 5 documents it was the only such
    PR, so those cards would also have suppressed the flag that was their real finding.
    """
    if not threads:
        return '<span class="absent">No spec or plan declares this goal.</span>'
    parts = []
    for t in threads:
        # TWO thread-level states, and they are not the same claim. CANNOT RUN beats
        # "git named no PR", because rendering a broken deriver as an honest absence is
        # the failure this project records most often.
        if t["pr_error"]:
            flag = '<span class="absent">history could not be read — treat as NOT MEASURED</span>'
        elif not t["prs"]:
            flag = '<span class="absent">git shows no commit of these documents whose subject ends in (#N)</span>'
        else:
            flag = ""       # no count: activity counts are `/goal-tree`'s (spec §3, Task 19)
        # ⭐ THE STATE GOES IN THE SUMMARY, BEFORE THE STEM, because the summary is the only line
        # visible while the card is COLLAPSED — and the owner's complaint was that they could not
        # tell a finished thread from an abandoned one at a glance. A status inside the fold is a
        # status nobody reads. The thread's state is its PLAN's when it has one, else its SPEC's:
        # a plan is the later document, so it is the better witness of where the work got to.
        _sd = t.get("plan") or t.get("spec") or {}
        _st = _sd.get("state")
        if _st:
            badge = f'<span class="st st-{esc(_st)}">{esc(STATE_MARK.get(_st, ""))} {esc(_st)}</span>'
        elif _sd.get("status_line"):
            badge = f'<span class="absent">status line not understood: {esc(_sd["status_line"])}</span>'
        else:
            badge = '<span class="absent">no status declared</span>'
        parts.append(f'<details class="thread"><summary>{badge} {esc(t["stem"])} '
                     f'{flag}</summary>')
        for side, missing in (("spec", "no spec"), ("plan", "no plan")):
            d = t.get(side)
            if d:
                parts.append(f'<div class="prline"><span class="t">{side}</span>'
                             f'<a href="/src/{esc(d.get("rel", ""))}">'
                             f'{esc(d.get("name", "?"))}</a></div>')
            else:
                parts.append(f'<div class="prline"><span class="t">{side}</span>'
                             f'<span class="absent">{missing}</span></div>')
        # ⛔ IDENTITY, NOT A KEY. `pair_documents` appends the SAME dict object it assigns
        # to the slot, so `is` is exact and needs no field. Keying on `d["rel"]` crashed on
        # a record without one; keying on `d.get("rel")` made every rel-less document
        # collapse to a single `None`, so the extra matched the spec and was dropped — the
        # case written to prove extras render proved the opposite.
        named = [x for x in (t.get("spec"), t.get("plan")) if x]
        for d in t.get("docs", []):
            if not any(d is x for x in named):
                parts.append(f'<div class="prline"><span class="absent">⚠ extra document '
                             f'on this stem</span>'
                             f'<a href="/src/{esc(d.get("rel", ""))}">'
                             f'{esc(d.get("name", "?"))}</a></div>')
        for p in t["prs"]:
            tag = ("unknown" if p.get("code") is None
                   else "touched code" if p["code"] else "docs only")
            cls = "unknown" if p.get("code") is None else ("code" if p["code"] else "docs")
            n = fanout.get(p["num"], 1)
            fan = f'<span class="t">on {n} documents</span>' if n > 1 else ""
            parts.append(f'<div class="prline"><span class="tag {cls}">{tag}</span>'
                         f'<span class="t">{key_html("PR", p["num"])} · {esc(p["date"])}</span>{fan}'
                         f'<span class="g">{inline_md(p["subject"])}</span></div>')
        parts.append("</details>")
    return "\n".join(parts)


def second_id_html(a: dict) -> str:
    """The card's OLD ids, each an EMPTY element inside it (spec §3.5): `g-<slug>`, the id this page
    emitted before the node tree, and `goal-<w>` per former slug — so an old link or bookmark lands."""
    return "".join(f'<span class="sid" id="{esc(i)}"></span>'
                   for i in page_markup.second_ids("goals", a["slug"], tuple(a.get("was") or ())))


def xview_html(slug: str) -> str:
    """The card heading's two links to the SAME node on the other two views (spec §3.5, G8) — each built by
    `page_markup.key_link("node", …)`, the one place a node href is built; a slug it will not link is no link."""
    links = [("features", page_markup.key_link("node", slug, view="features")),
             ("goal-tree", page_markup.key_link("node", slug, view="goal-tree"))]
    return ('<span class="xviews">'
            + " ".join(f'<a class="xview" href="{esc(h)}">{esc(v)}</a>' for v, h in links if h) + "</span>")


def render_goal(a: dict, kids: str = "") -> str:
    """One card. `kids` is the already-rendered cards of the node's children, nested INSIDE it so the
    page is laid out as the tree (spec §3.1). A bare node (`is_bare`) is ONE line: name and purpose.

    ⛔ NO COUNTS (spec §3: `/goals` does not show activity or open-gap counts) — no document count,
    no last-touched date, no thread or PR tally. The links that replace them are `xview_html`'s."""
    # `id` = `node_id(slug)`, ONE id on all three views (spec §3); the old ids are `second_id_html`'s.
    cid = esc(page_markup.node_id(a["slug"]))
    if a.get("bare"):
        return (f'<div class="goal bare" id="{cid}">{second_id_html(a)}'
                f'<span class="slug">{esc(a["slug"])}</span> {xview_html(a["slug"])} '
                f'<span class="sentence">{inline_md(a["goal"])}</span>'
                + page_markup.explained_html(a.get("explained") or [])
                + (f'<div class="kids">{kids}</div>' if kids else "") + "</div>")
    quiet = "" if a["spine"] else " quiet"
    parts = [f'<article class="goal{quiet}" id="{cid}">{second_id_html(a)}',
             '<div class="ghead">',
             f'<span class="slug">{esc(a["slug"])}</span>',
             xview_html(a["slug"]),
             "</div>",
             f'<p class="sentence">{inline_md(a["goal"])}</p>']
    explained = page_markup.explained_html(a.get("explained") or [])
    if explained:                       # never an empty line: a card with no explain page is unchanged
        parts.append(explained)
    if a.get("was"):
        parts.append('<div class="band"><span class="blab">Was</span><div class="chips">'
                     + "".join(f'<span class="chip">{esc(w)}</span>' for w in a["was"])
                     + "</div></div>")
    if a.get("done"):
        when, words = a["done"]
        parts.append(f'<div class="band"><span class="blab">Done</span><div class="reqs">'
                     f'<div class="req"><time>{esc(when)}</time> <q class="req">{esc(words)}</q></div>'
                     f'</div></div>')
    if a.get("requests"):
        # ⛔ A QUOTE IS NEVER REWRITTEN (spec §2.4): the owner's words are escaped, never rendered as
        # markup — `inline_md` would turn their backticks into code and their asterisks into emphasis.
        parts.append('<div class="band"><span class="blab">Requests</span><div class="reqs">'
                     + "".join(f'<div class="req"><time>{esc(when)}</time> <q class="req">{esc(words)}</q></div>'
                               for when, words in a["requests"])
                     + "</div></div>")

    parts.append('<div class="band"><span class="blab">Decisions</span><div class="chips">')
    if a["adrs"]:
        for adr in a["adrs"]:
            if adr["file"] is None:         # the node names a record that is not there: marked text, like a missing row
                parts.append(f'<span class="chip {page_markup.MISSING_CLASS}">ADR-{adr["num"]} · no such record in docs/adr</span>')
                continue
            s = adr["status"].lower()
            cls = "acc" if s.startswith("accepted") else "pro" if s.startswith("proposed") else ""
            # PASSIVE ("superseded by") vs ACTIVE ("supersedes X") — the chip must not drop the
            # first. MEASURED on the first served run: ADR-0002 reads "accepted — PARTLY SUPERSEDED
            # by ADR-0006", and taking the text before the em-dash rendered it as a plain
            # "accepted", identical to ADR-0001. That is the renderer being narrower than the status
            # it renders, which is the same failure shape M3 spent its care avoiding.
            passive = re.search(r"\bsuperseded\b", s) is not None
            if passive:
                cls = "sup" if not s.startswith("accepted") else cls
            n = len(adr["amendments"])
            bits = []
            if passive:
                bits.append('<span class="amend">superseded</span>')
            if n:
                bits.append(f'<span class="amend">+{n} amended</span>')
            head = adr["status"].split("—")[0].split("(")[0].strip() or "no status"
            tail = (" " + " ".join(bits)) if bits else ""
            parts.append(f'<a class="chip {cls}" href="/src/docs/adr/{esc(adr["file"])}" '
                         f'title="{esc(adr["status"])}">'
                         f'ADR-{adr["num"]} · {esc(head)}{tail}</a>')
    else:
        parts.append('<span class="chip">no ADR recorded</span>')
    parts.append("</div></div>")

    parts.append('<div class="band"><span class="blab">Milestones</span>')
    if a["spine"]:
        parts.append('<div class="rungs">')
        for m in a["spine"]["milestones"]:
            parts.append(f'<span class="rung {m["state"]}" title="{esc(m["title"])}">'
                         f'{esc(m["id"])}</span>')
        parts.append("</div>")
        parts.append(f'<span class="doc t">spine: '
                     f'<a href="/src/{esc(a["spine"]["rel"])}">{esc(a["spine"]["name"])}</a></span>')
    else:
        parts.append('<span class="absent">No milestone plan — this goal has no spine to '
                     "read state from.</span>")
    parts.append("</div>")

    if a["backlog"]:
        parts.append('<div class="band"><span class="blab">Backlog hanging off it</span>'
                     '<div class="chips">')
        for num, rel in sorted(a["backlog"]):
            href = page_markup.key_link("backlog", num)
            if href is None:                # a row that does not exist: marked text, not a link to nothing
                parts.append(f'<span class="chip {page_markup.MISSING_CLASS}" title="no such backlog row">'
                             f'backlog #{esc(str(num))} · {esc(rel)}</span>')
                continue
            parts.append(f'<a class="chip" href="{esc(href)}">'
                         f'backlog #{esc(str(num))} · {esc(rel)}</a>')
        parts.append("</div></div>")

    # The Documents band is GONE. Every document now sits inside the thread it belongs to,
    # which is what the reader asked for and also removes the band's guaranteed redundancy:
    # it reprinted the goal sentence under every document, identical each time, because a
    # document's `Goal:` line is by construction the same for every document under an
    # anchor. On the status-visibility card that was 20 copies of one sentence.
    head = a.get("head", "?")
    parts.append(f'<div class="band"><span class="blab">Work</span>'
                 f'<span class="t">derived from git at {esc(head if head == NO_COMMIT else head[:8])}</span>'
                 f'<div class="docs">')
    parts.append(render_threads(a["threads"], a.get("fanout", {})))
    parts.append("</div></div>")
    if kids:
        parts.append(f'<div class="kids">{kids}</div>')
    parts.append("</article>")
    return "\n".join(parts)


def render_cards(records: list[dict]) -> str:
    """Every card, NESTED as the tree: a child's card sits inside its parent's (spec §3.1). `records`
    are `collect`'s, in tree order; a record whose parent is not among them is a root."""
    present = {r["slug"] for r in records}
    kids: dict = {}
    for r in records:
        kids.setdefault(r.get("parent") if r.get("parent") in present else None, []).append(r)

    def card(r: dict) -> str:
        return render_goal(r, "\n".join(card(k) for k in kids.get(r["slug"], [])))
    return "\n".join(card(r) for r in kids.get(None, []))


def build(anchors: list[dict], sha: str, stamp: str, generated_at: str = "", unread: tuple | list = ()) -> str:
    spined = sum(1 for a in anchors if a["spine"])
    docs = sum(len(a["docs"]) for a in anchors)
    # ⚠ `total_docs` counts SUBDIRS — superpowers/specs and superpowers/plans — not all of
    # `docs/superpowers/`. Those are the only two subdirectories today, so a sentence
    # saying "under docs/superpowers/" would be true by coincidence of the tree's shape.
    # The rendered text names both directories instead.
    total_docs = sum(1 for sub in SUBDIRS for _ in (DOCS / sub).glob("*.md"))
    # A spec or plan whose header was not read is listed by name, so it is not one that declares no anchor.
    listed = sum(1 for rel in unread if not rel.startswith(f"docs/{_check_anchors().ADR_SUB}/"))
    hidden = excluded_count(total_docs, docs + listed)
    body = render_cards(anchors)
    bare = sum(1 for a in anchors if a.get("bare"))
    explained_rule = EXPLAINED_RULE if any(a.get("explained") for a in anchors) else ""
    # ⛔ backlog #886: the head carries the mark that tells the Ask answerer this page is REBUILT on every Refresh.
    return f"""{ask_answerer.regenerated_head("Goals — what this project is pursuing, and where each stands", "gen-goals-page.py")}
<style>{CSS}{explained_rule}
{page_chrome.chrome_css()}</style>
<div class="ex-column wrap">
<header class="mast">
  <div class="eyebrow">Generated from the node tree · {esc(stamp)} · {esc(sha)}</div>
  <h1>Goals</h1>
  {page_chrome.chrome_bar("goals", generated_at)}
  <p class="standfirst">One card per node of <code>docs/features.md</code>, laid out as the tree —
    <strong>{len(anchors)}</strong> nodes, <strong>{bare}</strong> of them a name only (one line: no
    document, ADR or request), <strong>{docs}</strong> documents, <strong>{spined}</strong> with a
    milestone spine.
    <span class="absent">{hidden} more under docs/superpowers/specs and /plans declare no
    anchor and are not shown.</span></p>
  <p class="standfirst">Nothing here is maintained by hand. Membership comes from the
    <code>Anchor:</code> headers, decision status from <code>docs/adr/</code> including its in-body
    amendment trail, milestone state from each spine's own headings, and dates from
    <code>git log</code>. Regenerate to update it; there is nothing else to edit.</p>
</header>
{body}
{unread_html(unread)}<footer>
  <p class="legend"><strong>What this page will not show:</strong> a review count per goal. Reviews
    declare no anchor, so counting them means keyword matching, and a number that is a lower bound of
    unknowable size is worse than an empty cell.</p>
  <p class="legend"><strong>“No milestone plan” is information, not a gap.</strong> It marks a goal
    being worked without a spine to read state from, and it is deliberately given a fixed slot rather
    than left blank.</p>
  <p class="legend">Names: <code>docs/features.md</code> · Requests: <code>docs/goal-threads.md</code> ·
    Decisions: <code>docs/adr/</code>.</p>
</footer>
</div>
<script>{page_chrome.chrome_script()}</script>
"""


# ---------------------------------------------------------------- writing the page
def _composer():
    """`brief-compose`, which owns the page root, the Ask tray's marks and the first-page retry."""
    import importlib.util
    spec = importlib.util.spec_from_file_location("_gg_composer", ROOT / "scripts" / "brief-compose.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def default_out() -> pathlib.Path:
    """Where a run with no `--out` writes: `goals.html` under the page root, asked of `served_root` when a run needs it
    and never at import. It raises `SystemExit` with its message for a root it refuses. The one root it returns
    missing, this project's own `docs/explainers`, is made by `write_page`."""
    return _composer().served_root() / "goals.html"


@contextlib.contextmanager
def _folder_locked(folder: pathlib.Path):
    """Hold the lock under which pages are put in `folder`. It is on the folder itself, so it leaves no file."""
    fd = os.open(folder, os.O_RDONLY)
    try:
        fcntl.flock(fd, fcntl.LOCK_EX)
        yield
    finally:
        os.close(fd)


def _compose(content: pathlib.Path, private: pathlib.Path, page: pathlib.Path, *source: str) -> subprocess.CompletedProcess:
    """One run of brief-compose.py: the fragment `content` with the Ask tray, written to `private` and not to `page`,
    the page it is meant for, which is no source of its own tray. It runs from the caller's folder, so both programs
    mean one place by the page root."""
    return subprocess.run(
        [sys.executable, str(ROOT / "scripts" / "brief-compose.py"),
         "--content", str(content), "--slug", "goals", "--out", str(private), "--exclude", str(page),
         # Without a title the composer names the browser tab "Brief".
         "--title", "Goals — what this project is pursuing, and where each stands", *source],
        capture_output=True, text=True)


def _seed_retry(rc: int, output: str) -> tuple[list[str], str]:
    """`brief-compose.seed_retry` for a compose that ended `rc` and printed `output`: (one retry's arguments, a note).
    A note alone when the composer will not load in this process or lacks the function: a file that will not load
    cannot guard its own load."""
    try:
        return _composer().seed_retry(rc, output, ROOT)
    except (Exception, SystemExit) as exc:      # noqa: BLE001 - reported with the page's own outcome
        return [], (f"(no first-page retry: scripts/brief-compose.py would not load, or lacks seed_retry "
                    f"({exc.__class__.__name__}: {' '.join(str(exc).split())}))")


def write_page(fragment: str, out: pathlib.Path) -> str:
    """Write the page at `out`, `fragment` with the Ask tray, and its fragment beside it. Returns why it failed, "" when
    it did not. A build that fails before the first rename leaves the page and its fragment as they were.

    The composer writes into a private folder beside the page, and only a page seen to have its tray is renamed into
    place, whatever the composer's exit code says. The folder's name starts with a dot, so nothing takes a half-made
    page for a page. The fragment goes first: if the second rename fails, no page was put in place, whatever stands at
    its path, and the fragment beside it is of this build. The reason says so in the same words in every state, with no
    look at the disk, and the next build repairs the pair. A page that is a symlink is replaced by a file; what the link
    named is left as it was. A run that is killed leaves its dot folder behind."""
    page = pathlib.Path(os.path.abspath(out))
    private = None
    try:
        page.parent.mkdir(parents=True, exist_ok=True)
        private = pathlib.Path(tempfile.mkdtemp(prefix=".goals-", dir=page.parent))
        content, built = private / ".content", private / page.name
        content.write_text(fragment, encoding="utf-8")
        ran, note = _compose(content, built, page), ""
        if ran.returncode != 0:
            source, note = _seed_retry(ran.returncode, ran.stderr + ran.stdout)
            if source:
                ran = _compose(content, built, page, *source)
                note = f"(re-run once with {' '.join(source)}; that failed too)"
        if ran.returncode != 0:
            why = ran.stderr.strip() or ran.stdout.strip() or "no output"
            return f"brief-compose.py exited {ran.returncode}: {' '.join(why.split())} {note.strip()}".rstrip()
        if not built.is_file():
            return "brief-compose.py exited 0 and wrote no page"
        if not _composer().has_tray(built.read_text(encoding="utf-8", errors="replace")):
            return "brief-compose.py exited 0 and wrote a page without the Ask tray"
        beside = page.with_name(f"{page.stem}.fragment.html")
        with _folder_locked(page.parent):
            os.replace(private / beside.name, beside)
            try:
                os.replace(built, page)
            except OSError as exc:
                return f"{' '.join(str(exc).split())}; the fragment {beside} is of this build, and the page is not"
        return ""
    except OSError as exc:
        return " ".join(str(exc).split())
    finally:
        if private is not None:
            shutil.rmtree(private, ignore_errors=True)


# ---------------------------------------------------------------- self-test
def self_test() -> int:
    """The suite, inside `fixture_git.isolated()`: every `--self-test` runs isolated (backlog #382)."""
    import fixture_git
    with fixture_git.isolated():
        return _self_test_body()


def _self_test_body() -> int:
    cases = failures = 0

    def eq(label: str, got, want) -> None:
        nonlocal cases, failures
        cases += 1
        ok = got == want
        # ⛔ THE FAILURE LINE IS A CONTRACT WITH THE MUTATION HARNESS, not a display choice.
        # `check-plan-code.parse_fail_names` reads a red case with `startswith("[FAIL] ")`
        # then `[7:]`, so a suite reporting failures any other way is one whose kills NOBODY
        # CAN SEE: every mutation reports "matched 0 red case(s)" while each one IS killed
        # by the case it names. This file printed `  ✗ <label>  got … want …` and paid all
        # 14 of its manifest entries for it on 2026-09-12.
        #
        # ⛔ THE COUNT THAT BELONGS HERE IS NOT WRITTEN DOWN, ON PURPOSE, AND THAT IS THE
        # MOST EXPENSIVE THING THIS FILE HAS TO SAY. Three hand-written versions shipped in
        # one day and every one was wrong in a NEW way:
        #   v1 "the THIRD file"                  — wrong; it is not third by any measure
        #   v2 "the NINTH, third with this shape" — wrong again, in the same direction:
        #      `check-gate-falsifiability.py` never had this printer (it printed `FAIL`),
        #      and the enumeration dropped `check-handoff-path.py`, which is named in the
        #      subject line of a commit that same enumeration already cites
        #   v3 would be the same bet, placed a third time, by the same method
        # Each correction was written from a reviewer's table rather than from git, which is
        # how "written from memory" survives being noticed. So the number is DERIVED, never
        # stored — the corpus moves, and a stored count is stale at the commit that adds it:
        #
        #     git log -S'[FAIL] ' --reverse --format='%h %as %s' -- scripts/<file>
        #
        # ⚠ ONE HISTORICAL CLAIM IS KEPT, because it was verified TWICE independently and it
        # is the one a reader needs: `portable-practices` §22 was introduced BY the commit
        # that fixed `gen-backlog-page.py` (`050913f6`) — so that file cannot have "paid
        # after the convention was written", which an earlier version of this comment said.
        # §22 was written FROM it. The convention has failed repeatedly since; how often is
        # a question for the command above, not for this comment.
        # ⚠ THE NAME STAYS ALONE ON THE `[FAIL]` LINE, AND THE SPLIT IS DELIBERATE — this
        # is a THIRD producer shape and a reader is owed the reason. The canonical form
        # named in `check-plan-code.parse_fail_names` is the single line `[FAIL] {name}: got
        # {got!r} want {want!r}` — ⚠ CITED BY SYMBOL, NOT LINE: this said `:1395`, which was
        # true when written and went stale TWO COMMITS LATER inside this same branch, because
        # edits above it moved the function. A line number is an anchor that binds by
        # position; the symbol survives the edit. It parses because it truncates at the LAST
        # `": got "`. So an earlier draft of this comment was wrong to say that appending
        # the detail "matches no case name": with the canonical `": got "` separator it
        # matches fine. What does NOT parse is appending it with any OTHER separator —
        # which is what this file did (`  ✗ <label>  got …`, two spaces, no colon).
        # Keeping the detail on its own line is immune to both: the continuation does not
        # start with `[FAIL] `, so it is never read as a case, and the name cannot be
        # truncated by a case that happens to contain `": got "` — the hazard
        # `parse_fail_names` documents against itself.
        if ok:
            print(f"  ok     {label}")
        else:
            print(f"  [FAIL] {label}")
            print(f"    got {got!r} want {want!r}")
        failures += 0 if ok else 1

    hdr = "# T\n\n> **Anchor:** `alpha` — **ADR:** 0001\n> **Goal:** A goal.\n"
    eq("header parsed", parse_header(hdr), {"anchor": "alpha", "adrs": ["0001"], "goal": "A goal."})
    eq("ADR none is empty, not ['none']",
       parse_header(hdr.replace("0001", "none"))["adrs"], [])
    eq("header below the fold is not read",
       parse_header("# T\n" + "\n" * 12 + hdr)["anchor"], None)

    adr = "---\nstatus: accepted 2026-08-24 (M3) — supersedes X\n---\n\n# T\n\n⟳ CORRECTED 2026-08-06 blah\n⟳ SUPERSEDED later\n"
    eq("adr status read", parse_adr(adr)["status"].startswith("accepted"), True)
    eq("in-body amendments counted", len(parse_adr(adr)["amendments"]), 2)
    # ⛔ THE FRONT MATTER MUST CARRY A ⟳ OR THIS CASE CANNOT FAIL FOR THE RULE IT NAMES.
    # It read `supersedes ADR-0002` with NO ⟳, and `AMENDMENT` requires one — so deleting
    # the front-matter/in-body split left the real and the gutted `parse_adr` both
    # returning []. The rule the docstring calls "the point" had a case blind to it, and
    # round 1 measured the deletion as green. ADR-0006 is the shape that matters: a ⟳ line
    # INSIDE front matter is a claim about the day it was written, not a recorded correction.
    eq("front matter is NOT counted as an amendment",
       parse_adr("---\nstatus: accepted\n⟳ SUPERSEDED 2026-08-06 by ADR-0009\n---\n\nbody\n"
                 )["amendments"], [])

    spine = ("### M1 — A ⛔ RE-SCOPED AND DEFERRED\n"
             "### M2 — B — ✅ **SHIPPED**\n"
             "### M3 — C ◀ **THE WORK RESUMES HERE**\n"
             "### M4 — D\n")
    ms = parse_milestones(spine)
    eq("milestones found", [m["id"] for m in ms], ["M1", "M2", "M3", "M4"])
    eq("states read off the headings' own markers",
       [m["state"] for m in ms], ["deferred", "done", "next", "todo"])
    eq("markers stripped from the title", ms[1]["title"], "B")
    eq("a doc with no milestones yields none", parse_milestones("# T\n\nprose\n"), [])

    roots, dep = parse_roots({"roots": {"alpha": {"label": "x", "detail": ""}},
                              "depends": {"19": ["survives", "alpha", "note"], "20": ["dissolved-by", "alpha", ""]}})
    eq("ROOTS key parsed", roots, {"alpha"})
    eq("DEPENDS rows parsed", dep, [(19, "survives", "alpha"), (20, "dissolved-by", "alpha")])

    # ⚠ The inline-markup case that stood here is DELETED, deliberately (backlog #71).
    # Inline rendering is `page_markup`'s behaviour now and is asserted by its own 73
    # cases; re-asserting it here would be a second copy of one rule, which is the defect
    # this slice exists to remove. What is NOT covered by deleting it — that this file is
    # still BOUND to page_markup rather than to a re-grown local copy — is a structural
    # property of all four generators at once, and belongs in one check, not four cases.

    eq("stem strips -design", doc_stem("2026-08-29-retarget-design.md"), "2026-08-29-retarget")
    eq("stem strips -plan", doc_stem("2026-08-28-dashboard-plan.md"), "2026-08-28-dashboard")
    eq("a bare name is already a stem", doc_stem("2026-08-29-retarget.md"), "2026-08-29-retarget")
    eq("only a TRAILING suffix is stripped",
       doc_stem("2026-09-01-design-review-notes.md"), "2026-09-01-design-review-notes")

    _s = {"name": "2026-08-29-x-design.md", "kind": "spec"}
    _p = {"name": "2026-08-29-x.md", "kind": "plan"}
    # LOAD-BEARING PAIR. The `None`-slot cases below are satisfied by a pair_documents
    # that never fills a slot at all; this case is what kills that. Do not delete one
    # without the other.
    eq("the thread names both halves",
       [pair_documents([_s, _p])[0][k]["name"] for k in ("spec", "plan")],
       ["2026-08-29-x-design.md", "2026-08-29-x.md"])
    eq("a spec and its plan share one thread", len(pair_documents([_s, _p])), 1)
    eq("a spec with no plan is a thread with an empty plan slot",   # pairs with the above
       pair_documents([_s])[0]["plan"], None)
    eq("a plan with no spec is a thread with an empty spec slot",   # pairs with the above
       pair_documents([_p])[0]["spec"], None)
    eq("threads sort newest stem first",
       [t["stem"] for t in pair_documents([{"name": "2026-01-01-a.md", "kind": "plan"}, _p])],
       ["2026-08-29-x", "2026-01-01-a"])
    _s2 = {"name": "2026-08-29-x-plan.md", "kind": "spec"}
    eq("a second document in a slot is kept, not dropped",
       len(pair_documents([_s, _p, _s2])[0]["docs"]), 3)

    _lg = ["aaa\x012026-08-29\x0140\x01Retire the plan dependency (#176)",
           "bbb\x012026-08-31\x0130\x01Asks state their choices (#186)",
           "ccc\x012026-08-31\x0120\x01Asks state their choices (#186)",
           "ddd\x012026-07-01\x0110\x01a direct commit with no PR"]
    eq("a squash subject yields its PR number",
       [p["num"] for p in prs_from_log(_lg)], ["176", "186"])
    eq("the date travels with the PR", prs_from_log(_lg)[0]["date"], "2026-08-29")
    eq("backlog #1147: the commit's time travels with the PR, in whole seconds", [p.get("at") for p in prs_from_log(_lg)], [40, 30])
    eq("a commit with no PR tail is dropped", len(prs_from_log(_lg)), 2)
    eq("a malformed line is skipped, not crashed on", prs_from_log(["garbage"]), [])
    eq("a PR-looking number mid-subject is not the PR",
       prs_from_log(["e\x012026-01-01\x015\x01mentions (#99) in passing, no tail"]), [])

    eq("a script path is code", files_are_code(["scripts/gen-goals-page.py"]), True)
    eq("one code file among docs makes it a code PR",
       files_are_code(["docs/backlog.md", "lib/storage.ts"]), True)
    eq("this repo's documentation outside docs/ is not code",
       files_are_code(["docs/x.md", ".remember/remember.md", "README.md",
                       "CONTEXT.md", "AGENTS.md", "CLAUDE.md",
                       ".agents/skills/brief/SKILL.md"]), False)
    # ⚠ Reported as a LIST, not chained with `and`: a regression names WHICH path class
    # broke rather than only that one did.
    eq("a code file whose name starts with a doc name is still code",
       [files_are_code([f]) for f in
        ("README-generator.ts", "CONTEXT.md.bak", "CLAUDE.md.old", "READMEs.tsx",
         "src/READMEs.tsx", "a/b/CONTEXT.md.ts")], [True] * 6)
    eq("an instruction document at any depth is not code",
       [files_are_code([f]) for f in
        ("worker/CONTEXT.md", "packages/api/AGENTS.md", "sub/dir/README.md")], [False] * 3)

    _prs = [{"sha": "aaa", "num": "186", "date": "2026-08-31", "subject": "s"},
            {"sha": "bbb", "num": "187", "date": "2026-08-31", "subject": "t"}]
    _shown = {"aaa": ["scripts/gen-backlog-page.py", "docs/x.md"], "bbb": ["docs/x.md"]}
    _out = annotate_code(_prs, lambda sha: _shown.get(sha))
    eq("a PR touching a script is tagged code", _out[0]["code"], True)
    eq("a doc-only PR is not", _out[1]["code"], False)
    eq("an unreadable commit is unknown, not False",
       annotate_code(_prs[:1], lambda sha: None)[0]["code"], None)
    eq("annotate does not lose or reorder records", [p["num"] for p in _out], ["186", "187"])

    # ── THE CANNOT-RUN PRODUCER, REACHABLE AT LAST (round 1, both halves) ────────────────
    # ⛔ `git_pr_history` returning None is the ONLY thing in this file that can ever set
    # `pr_error` — the assignment that sets it appears once in CODE, at the `got is None`
    # branch (⚠ grep counts TWO, because this comment quotes the token it counts: the
    # same unfalsifiable shape `check-plan-code.py` records for `"[FAIL] " in source`),
    # and TWO
    # manifest entries defend what happens downstream of it — `thread_prs stops recording
    # that a document could not be read` and `render_threads lets CANNOT RUN read as an
    # honest absence`. ⚠ THIS SAID THREE, counting `annotate_code collapses CANNOT RUN into
    # documentation`. That entry defends the same None-IS-NOT-False DISCIPLINE but not this
    # sentinel: its `None` comes from `git_show_files`, and when `git_pr_history` returns
    # None `thread_prs` continues, so `annotate_code` is not on that path at all. The
    # producer itself had no seam, no case and no mutation — so every weakening of it
    # SURVIVED, measured in review, because nothing could stand in for `subprocess`.
    # `annotate_code` has taken a `show=` parameter since it was written and these two did
    # not; their absence from the manifest was UNTESTABILITY, not completeness. An
    # untestable rule is an unmutatable one, and the property this file argues hardest for
    # — None IS NOT [] — was the one living on the wrong side of that line.
    class _R:
        def __init__(self, returncode, stdout=""):
            self.returncode, self.stdout = returncode, stdout

    _argv: list[list[str]] = []

    def _run_ok(cmd, **kw):
        _argv.append(cmd)
        return _R(0, "abc\x012026-09-01\x0177\x01a subject (#42)\n")

    def _run_rc1(cmd, **kw):
        return _R(1, "")

    def _run_boom(cmd, **kw):
        raise OSError("git is not on PATH")

    # ⚠ THE WHOLE RECORD, not just the numbers. `[p["num"] for p in …]` needs an `or []`
    # to type-check against `list | None`, and that default is the exact collapse the two
    # cases below exist to forbid — a guard written in the shape of the bug.
    #
    # ⚠ THE PATH VARIES BECAUSE A GUARD ASKED, BUT THE VARIATION IS NOT WHAT GUARDS THIS.
    # The first draft passed `Path("x")` to all three and `check-fixture-variation.py`
    # refused it. ⛔ DO NOT READ THAT AS "varying fixtures closes the gap" — round 2 probed
    # both arms and the guard's verdict is ANTI-CORRELATED with the coverage here:
    #   * collapse the variation, KEEP these assertions -> guard FAILS, mutation still killed
    #   * keep the variation, DELETE these assertions   -> guard PASSES, mutation SURVIVES
    # Only `_run_ok`/`_show_ok` observe their argv at all; `_run_rc1` and `_run_boom` discard
    # it, so varying THEIR inputs cannot decide anything. The guard is a floor — its own
    # docstring says it proves a parameter was thought about, never that the values are good.
    # What actually guards this clause is the ASSERTION below that the argv tracks the input.
    # The clause matters: it decides WHICH document's history is fetched, and pinning it to a
    # constant makes every document on the page inherit one document's history.
    eq("a readable git log becomes PRs",
       git_pr_history(pathlib.Path("docs/superpowers/specs/a-design.md"), run=_run_ok),
       [{"sha": "abc", "num": "42", "date": "2026-09-01", "at": 77, "subject": "a subject (#42)"}])
    # ⛔ TWO PATHS, EACH COMPARED TO ITS OWN INPUT. This asserted ONE recorded argv against
    # ONE literal, which proves only that the code does not hardcode some OTHER value —
    # hardcoding THIS fixture's own path passed 75/75, measured in round 2 as a Blocking via
    # a probe mutation that SURVIVED. Varying the inputs is what `check-fixture-variation.py`
    # asked for and it is NOT sufficient: the property is that the argv TRACKS the input, and
    # one observation cannot exhibit tracking.
    for _p in ("docs/superpowers/specs/a-design.md", "docs/superpowers/plans/z-plan.md"):
        git_pr_history(pathlib.Path(_p), run=_run_ok)
    eq("the history is asked for the document it was given, not a fixed one",
       [c[-1] for c in _argv[-2:]],
       ["docs/superpowers/specs/a-design.md", "docs/superpowers/plans/z-plan.md"])
    # ⛔ THE TWO SENTINELS ARE NOT INTERCHANGEABLE. [] means git answered and named no PR;
    # None means git could not answer. `render_threads` draws those differently on purpose,
    # and collapsing them renders a failed deriver as a confident, honest-looking absence.
    eq("a nonzero git exit is CANNOT RUN, not an empty history",
       git_pr_history(pathlib.Path("docs/superpowers/plans/b.md"), run=_run_rc1), None)
    eq("a git that cannot be launched at all is CANNOT RUN",
       git_pr_history(pathlib.Path("README.md"), run=_run_boom), None)
    # ⚠ THIS ASSERTS THE FLAG, NOT THE BEHAVIOUR — and the reason is the SUITE'S CONTRACT,
    # not impossibility. An earlier version of this comment said the behaviour could not be
    # observed because the stand-in gets a hard-coded `cwd=ROOT` it cannot redirect. That is
    # FALSE and one run refutes it: `cwd` arrives as a keyword, every stand-in here is
    # `(cmd, **kw)`, so `kw["cwd"] = <repo>` reaches real git. Round 2 did exactly that
    # against a repository containing a rename and got `['101', '100']` with `--follow` and
    # `['101']` without. The real constraint is line 6: this suite is "pure functions only",
    # and a case that launches git breaks that promise for every reader of it. So the flag's
    # DELETION is what this case catches, by choice — not because nothing stronger exists.
    eq("the history query follows renames", "--follow" in _argv[0], True)

    # ⚠ `.splitlines()`, NOT `.split()` — the rule the docstring calls load-bearing and
    # which nothing asserted. A path with a space is the whole point: under `.split()`
    # `docs/a b.md` becomes `docs/a` and `b.md`, whose tails match no DOC_PATH branch, and
    # a documentation-only commit is then tagged as touching code.
    _show_argv: list[list[str]] = []

    def _show_ok(cmd, **kw):
        _show_argv.append(cmd)
        return _R(0, "docs/a b.md\nscripts/x.py\n")

    eq("a git show is split on LINES, so a path with a space stays one path",
       git_show_files("abc1234", run=_show_ok), ["docs/a b.md", "scripts/x.py"])
    # ⚠ Same rule as the path above: the sha varies across these three cases because a
    # constant would leave the clause that USES it unguarded, and that clause decides which
    # commit's file list is read — pin it and every PR inherits one verdict.
    # ⛔ Same rule, and it failed the same way: one observation cannot distinguish "uses the
    # parameter" from "hardcodes the first fixture".
    for _s in ("abc1234", "0ff9911"):
        git_show_files(_s, run=_show_ok)
    eq("the file list is asked for the commit it was given, not a fixed one",
       [c[-1] for c in _show_argv[-2:]], ["abc1234", "0ff9911"])
    eq("a nonzero git show is CANNOT RUN, not an empty file list",
       git_show_files("def5678", run=_run_rc1), None)
    eq("a git show that cannot be launched is CANNOT RUN",
       git_show_files("beef999", run=_run_boom), None)

    # ⛔ `docs` IS POPULATED, and an empty one here was a case running through DEAD CODE.
    # `thread_prs` iterates `thread.get("docs") or [spec, plan]`, and `pair_documents`
    # appends EVERY document to `docs` — so for any thread `collect` builds, the right-hand
    # side of that `or` is unreachable in production. With `"docs": []` the two headline
    # cases below (the union/NEWEST-FIRST one, and the `pr_error` one) asserted the whole
    # rule against the fallback and never entered the loop production uses. Measured in
    # Round 1, measured: deleting ONLY the dead fallback reddened both of them.
    _sp = {"name": "s-design.md", "rel": "a"}
    _pl = {"name": "s.md", "rel": "b"}
    _t = {"stem": "s", "spec": _sp, "plan": _pl, "docs": [_sp, _pl]}
    # ⚠ REAL DATES. The plan's first draft used "d" and "e"; the sort is (date, num)
    # reverse=True, so "e" > "d" put PR 2 first while the case asserted ["1","2"]. With
    # real dates the ordering is observable and the case also dies if `sorted` is deleted.
    _hist = {"a": [{"sha": "x", "num": "1", "date": "2026-08-29", "at": 1, "subject": "u"}],
             "b": [{"sha": "x", "num": "1", "date": "2026-08-29", "at": 1, "subject": "u"},
                   {"sha": "y", "num": "2", "date": "2026-08-31", "at": 2, "subject": "v"}]}
    eq("a thread's PRs are the union over its documents, deduped, NEWEST FIRST",
       [p["num"] for p in thread_prs(_t, _hist.get)["prs"]], ["2", "1"])
    eq("one unreadable document poisons the thread's verdict",
       thread_prs(_t, lambda rel: None if rel == "b" else _hist["a"])["pr_error"], True)
    eq("a fully readable thread reports no error", thread_prs(_t, _hist.get)["pr_error"], False)
    eq("a thread with no documents has no PRs and no error",
       thread_prs({"stem": "s", "spec": None, "plan": None, "docs": []}, _hist.get),
       {"stem": "s", "spec": None, "plan": None, "docs": [], "prs": [], "pr_error": False})

    eq("fan-out counts the documents a PR touched",
       pr_fanout([[{"num": "147"}, {"num": "9"}], [{"num": "147"}]]), {"147": 2, "9": 1})
    # ⭐ DOCUMENTS, NOT THREADS. thread_prs dedupes a PR touching both halves of one
    # thread, so counting threads under-reports by one for every such PR while the
    # rendered label says "documents".
    eq("a PR touching both halves of one thread counts as two documents",
       pr_fanout([[{"num": "5"}], [{"num": "5"}]]), {"5": 2})
    eq("an unreadable document contributes nothing, and does not crash",
       pr_fanout([None, [{"num": "5"}]]), {"5": 1})
    # ⭐ A collision's third document must get a history too. Iterating only the two
    # named slots meant a PR reachable ONLY through the extra vanished from the thread
    # and from the fan-out.
    _t3 = {"stem": "s", "spec": {"name": "a-design.md", "rel": "a"},
           "plan": {"name": "a.md", "rel": "b"},
           "docs": [{"name": "a-design.md", "rel": "a"}, {"name": "a.md", "rel": "b"},
                    {"name": "a-plan.md", "rel": "c"}]}
    _h3 = {"a": [], "b": [],
           "c": [{"sha": "z", "num": "7", "date": "2026-09-01", "at": 3, "subject": "w"}]}
    eq("a PR reachable only through a collision's extra document is still found",
       [p["num"] for p in thread_prs(_t3, _h3.get)["prs"]], ["7"])

    _fan = {"186": 1, "187": 1, "188": 1, "147": 22, "189": 2}
    # ⚠ THREE PRs, one per tag. With only two, the case named "only the three measured
    # tags can be rendered" was satisfied by a renderer emitting a fourth label for the
    # third state — mutation-verified during review: renaming the `unknown` branch stayed
    # GREEN. It constrained two of the three it claimed.
    _th = [{"stem": "2026-08-31-asks", "spec": {"name": "a-design.md", "rel": "ra"},
            "plan": {"name": "a.md", "rel": "rb"}, "docs": [], "pr_error": False,
            "prs": [{"num": "186", "date": "2026-08-31", "subject": "impl", "code": True},
                    {"num": "187", "date": "2026-08-31", "subject": "docs", "code": False},
                    {"num": "188", "date": "2026-08-30", "subject": "unread", "code": None}]}]
    _h = render_threads(_th, _fan)
    eq("the thread renders inside a details element", "<details" in _h, True)
    # ⭐ THE CASE THE USER ASKED FOR: two PRs on one thread must LOOK different.
    eq("the PRs are distinguishable in the markup",
       (_h.count(">touched code<"), _h.count(">docs only<")), (1, 1))
    # ⚠ THE CLASS IS CAPTURED, NOT JUST MATCHED. This read `class="tag [a-z]+"` with the
    # capture group on the TEXT alone, so the class was unconstrained: the `cls` branch
    # could drop `unknown` and paint an unreadable PR in the `docs` colour while this case
    # stayed green — round 1 measured this as a SURVIVING weakening. The comment
    # above records the same defect being found and fixed on the TAG half; the CLASS half
    # was left in exactly the state it describes. Pairs, so the two cannot drift apart.
    eq("only the three measured tags can be rendered, each in its OWN class",
       sorted(set(re.findall(r'<span class="tag ([a-z]+)">([^<]+)</span>', _h))),
       [("code", "touched code"), ("docs", "docs only"), ("unknown", "unknown")])
    eq("a PR whose files could not be read is tagged unknown", ">unknown<" in _h, True)
    eq("a single-document thread renders no fan-out", _h.count(" documents</span>"), 0)
    # ⭐ THE RETRACTION, ASSERTED: a 22-document PR is shown as a bulk edit.
    _bulk = [{"stem": "s", "spec": {"name": "s-design.md", "rel": "r"}, "plan": None,
              "docs": [], "pr_error": False,
              "prs": [{"num": "147", "date": "2026-08-01", "subject": "backfill",
                       "code": True}]}]
    eq("a PR touching many documents renders its fan-out",
       "on 22 documents" in render_threads(_bulk, _fan), True)
    # ⭐ THE BOUNDARY THE RULE ACTUALLY TURNS ON. `_fan` held only 1 and 22, so `n > 1`
    # could become `n > 2` and every TWO-document PR would silently lose its fan-out with
    # this suite green — round 1 measured this as a SURVIVING weakening. Two is
    # not a corner case here: the distribution recorded at `pr_fanout` is 40/12/3/1/1
    # documents per PR, so the 2-bucket is the largest non-singleton class on the page.
    _pair = [{"stem": "p", "spec": {"name": "p-design.md", "rel": "rp"}, "plan": None,
              "docs": [], "pr_error": False,
              "prs": [{"num": "189", "date": "2026-09-02", "subject": "two",
                       "code": True}]}]
    eq("a two-document PR is over the fan-out threshold, not on the wrong side of it",
       "on 2 documents" in render_threads(_pair, _fan), True)
    eq("the page makes no implementation claim about any tag",
       "implementation" in render_threads(_bulk, _fan).lower(), False)

    _empty = [{"stem": "s", "spec": {"name": "s-design.md", "rel": "r"}, "plan": None,
               "docs": [], "prs": [], "pr_error": False}]
    eq("a missing plan is drawn as absent, not omitted",
       "no plan" in render_threads(_empty, {}), True)
    eq("a thread git named no PR for says so",
       "git shows no commit of these documents whose subject ends in (#N)" in render_threads(_empty, {}), True)
    # LOAD-BEARING PAIR. The negative below is an absence assertion and passes on an empty
    # string; the positive above it is what kills that. Neither may be deleted alone.
    _broken = [{"stem": "s", "spec": {"name": "s-design.md", "rel": "r"}, "plan": None,
                "docs": [], "prs": [], "pr_error": True}]
    eq("an unreadable history says so instead of showing nothing",
       "could not be read" in render_threads(_broken, {}), True)
    eq("and it does NOT also claim that no commit has a number",
       "git shows no commit" in render_threads(_broken, {}), False)

    # ⭐ A collision's extra document must be RENDERED, not merely kept in the record.
    _sp = {"name": "s-design.md", "rel": "r"}
    _ex = {"name": "s-plan.md", "rel": "rx"}
    _coll = [{"stem": "s", "spec": _sp, "plan": None, "docs": [_sp, _ex],
              "prs": [], "pr_error": False}]
    eq("an extra document on a stem is rendered, not silently dropped",
       ("extra document" in render_threads(_coll, {})
        and "s-plan.md" in render_threads(_coll, {})), True)
    # ⚠ Identity, not a key: keying on `d.get("rel")` made every rel-less document
    # collapse to one `None`, so the extra matched the spec and vanished. This fixture
    # has no `rel` at all and is what caught it.
    _sp2 = {"name": "s.md"}
    _ex2 = {"name": "other.md"}
    _norel = [{"stem": "s", "spec": _sp2, "plan": None, "docs": [_sp2, _ex2],
               "prs": [], "pr_error": False}]
    # ⚠ NAMED FOR WHAT IT ASSERTS. This case said "does not crash the renderer", which
    # describes the FIRST bug in the comment above (`d["rel"]`, a KeyError) while its
    # assertion is a PRESENCE check that catches the SECOND (`d.get("rel")`, the silent
    # collapse). Both reviewers landed on it independently in r1, because the manifest
    # entry pointing here told a reader it tested crash-safety when it tests presence.
    eq("a rel-less extra is identified by identity, not collapsed into the spec",
       "extra document" in render_threads(_norel, {}), True)
    eq("and the rel-less extra is still named once",
       render_threads(_norel, {}).count("other.md"), 1)

    eq("no threads renders the absence, not an empty box",
       "No spec or plan" in render_threads([], {}), True)

    def _raises(fn, exc) -> bool:
        try:
            fn()
        except exc:
            return True
        return False

    # ⚠ Deliberately SYNTHETIC numbers. Using the live 187/47 here would read as a corpus
    # claim and invite someone to "correct" it when the corpus moves. This is arithmetic.
    eq("the excluded count is total minus shown", excluded_count(10, 4), 6)
    eq("nothing excluded reads as zero", excluded_count(4, 4), 0)
    eq("showing more than exist is a refusal, not a negative",
       _raises(lambda: excluded_count(4, 10), ValueError), True)

    # ── backlog #470: a goal card is its own link target, and its keys are qualified links.
    _g470 = render_goal({"spine": None, "slug": "alpha-goal", "docs": [], "touched": None, "goal": "G.",
                         "adrs": [], "backlog": [(7, "part of")], "threads": [], "head": "abc"})
    eq("a goal card carries its slug as its id, the target of /goals#<slug>",
       ('<article class="goal quiet" id="goal-alpha-goal">' in _g470, 'id="g-alpha-goal"' in _g470), (True, True))
    eq("a backlog chip is a QUALIFIED link to its row, never a bare #N",
       '<a class="chip" href="/backlog-table#i7">backlog #7 · part of</a>' in _g470, True)
    _g470b = render_goal({"spine": None, "slug": "beta", "docs": [], "touched": None, "goal": "H.",
                          "adrs": [], "backlog": [], "threads": [], "head": "abc"})
    eq("...and a second card carries ITS slug, with no backlog band when it has no rows",
       ('id="goal-beta"' in _g470b, "Backlog hanging off it" in _g470b), (True, False))
    _saved_rows = page_markup.ROWS
    try:
        page_markup.use_rows([8])
        eq("a backlog chip naming a row that does not exist is marked text, never a link",
           '<span class="chip key-missing" title="no such backlog row">backlog #7 · part of</span>'
           in render_goal({"spine": None, "slug": "alpha-goal", "docs": [], "touched": None, "goal": "G.",
                           "adrs": [], "backlog": [(7, "part of")], "threads": [], "head": "abc"}), True)
        eq("a backlog key naming a row that does not exist is marked text", key_html("backlog", 7),
           '<span class="key-missing" title="no such backlog row">backlog #7</span>')
    finally:
        page_markup.use_rows(_saved_rows)
    eq("a backlog key renders qualified, as a link to its row",
       key_html("backlog", 9), '<a href="/backlog-table#i9">backlog #9</a>')
    _saved_repo = page_markup.REPO
    try:
        page_markup.use_repo("o/r")
        eq("a PR in a thread links to GitHub when the repo is known",
           key_html("PR", 12), '<a href="https://github.com/o/r/pull/12">PR #12</a>')
        page_markup.use_repo(None)
        eq("...and is qualified plain text when it is not", key_html("PR", 12), "PR #12")
    finally:
        page_markup.use_repo(_saved_repo)

    # ⛔ goal node tree Task 8: `collect` over a WORLD built beside the real one — no registry file,
    # one fixture ADR (no `Anchor:` header, so it names no node), and specs/plans whose headers name
    # the probe nodes. The roots/depends are the REAL data file (docs/backlog-page.json, plan Task 9), so the band
    # reads the relation as it stands today.
    # Its own path, not `DATA`: the case that pins `DATA` is the one a mutation of it must redden, never this world.
    import json as _json
    with (ROOT / "docs" / "backlog-page.json").open(encoding="utf-8") as _f:
        _data_real = _json.load(_f)
    _NO_ROOTS = {"roots": {}, "depends": {}}
    _tree = ("# Feature map\n## PRODUCT\n"
             "### probe-doc\nstate: built\nfor: The probe a spec names.\n"
             "### stable-blob-addressing\nstate: built\nfor: Blob keys that never move.\n"
             "### probe-adr\nstate: built\nfor: Decided, never written up.\nadrs: 0010\n"
             "### probe-bare\nstate: built\nfor: Neither.\nareas: (probe)\n")

    def _world(td: str, headers: dict[str, str]) -> pathlib.Path:
        d = pathlib.Path(td) / "docs"
        for sub_ in SUBDIRS:
            (d / sub_).mkdir(parents=True)
        (d / "adr").mkdir()
        (d / "adr" / "0010-probe-decision.md").write_text("---\nstatus: accepted\n---\n# Probe\n")
        for rel, slug in headers.items():
            (d / rel).write_text(f"# {slug}\n\n> **Anchor:** `{slug}` — **ADR:** none\n"
                                 f"> **Goal:** a document's own goal line.\n")
        return d

    _nodes = _check_features().parse_features(_tree)[0]
    with tempfile.TemporaryDirectory() as _td:
        _d = _world(_td, {"superpowers/specs/2026-01-01-probe-doc-design.md": "probe-doc",
                          "superpowers/plans/2026-01-02-blobs.md": "stable-blob-addressing"})
        try:
            _cards = {a["slug"]: a for a in collect(_d, _data_real, _nodes, "")}
        except (Exception, SystemExit) as e:
            _cards = {"error": {"goal": f"{type(e).__name__}: {e}", "adrs": [], "docs": [],
                                "backlog": []}}
    check_ = eq
    check_("cards: a node with a document",
           [(s in _cards, _cards.get(s, {}).get("goal"), [x["name"] for x in _cards.get(s, {}).get("docs", [])])
            for s in ("probe-doc", "stable-blob-addressing")],
           [(True, "The probe a spec names.", ["2026-01-01-probe-doc-design.md"]),
            (True, "Blob keys that never move.", ["2026-01-02-blobs.md"])])
    check_("cards: a node with only adrs",
           (_cards.get("probe-adr", {}).get("goal"), [a["num"] for a in _cards.get("probe-adr", {}).get("adrs", [])],
            _cards.get("probe-adr", {}).get("docs")),
           ("Decided, never written up.", ["0010"], []))
    _want_band = [(i, rel) for i, rel, root in parse_roots(_data_real)[1] if root == "stable-blob-addressing"]
    _card = _cards.get("stable-blob-addressing")
    check_("band: the ROOTS relation still renders",
           (bool(_want_band), _card and _card["backlog"],
            bool(_card) and all(f"backlog #{i}" in render_goal({**_card, "fanout": {}, "head": "x"})
                                for i, _ in _want_band),
            _cards.get("probe-doc", {}).get("backlog")),
           (True, _want_band, True, []))
    _refused = {}
    for _slug in ("no-such-node", "probe-doc"):
        with tempfile.TemporaryDirectory() as _td:
            _stray = _world(_td, {"superpowers/specs/2026-01-03-stray.md": _slug})
            try:
                # A one-node tree and no roots: the refusal reads neither the band nor the rest.
                collect(_stray, _NO_ROOTS, _nodes[:1], "")
                _refused[_slug] = None
            except SystemExit as e:
                _refused[_slug] = str(e)
    # ── plan Task 9 (explain wave 2, cut F′): the roots and depends come from the data file.
    def _planted_band():
        plant = {**_data_real, "roots": {**_data_real["roots"], "probe-doc": {"label": "w2", "detail": "w2"}},
                 "depends": {**_data_real["depends"], "987654": ["survives", "probe-doc", "w2"]}}
        with tempfile.TemporaryDirectory() as td_:
            d_ = _world(td_, {"superpowers/specs/2026-01-01-probe-doc-design.md": "probe-doc"})
            c = {a["slug"]: a for a in collect(d_, plant, _nodes, "")}
        return c["probe-doc"]["backlog"], "backlog #987654" in render_goal({**c["probe-doc"], "fanout": {}, "head": "x"})
    check_("behaviour 4: a root planted in a copy of the data file reaches its card's backlog band",
           _planted_band(), ([(987654, "survives")], True))

    def _main_over(data_body):
        """`main` with `DATA` pointed at a file written here (`None`: no file), building only a fragment: the exit code
        and the refusal's line."""
        import contextlib
        import io
        g = globals()
        with tempfile.TemporaryDirectory() as td_:
            data_p, frag = pathlib.Path(td_) / "backlog-page.json", pathlib.Path(td_) / "f.html"
            if data_body is not None:
                data_p.write_text(data_body, encoding="utf-8")
            saved, out = (g["DATA"], sys.argv), io.StringIO()
            g["DATA"], sys.argv = data_p, ["gen-goals-page.py", "--fragment-only", str(frag)]
            try:
                with contextlib.redirect_stdout(out), contextlib.redirect_stderr(out):
                    rc = main()
            finally:
                g["DATA"], sys.argv = saved
        line = next((ln for ln in out.getvalue().splitlines() if ln.startswith("CANNOT RUN")), "")
        return rc, line

    def _refusal(key):
        rc, line = _main_over(_json.dumps({k: v for k, v in _data_real.items() if k != key}))
        return rc, "backlog-page.json" in line and f"lacks {key}" in line
    check_("behaviour 5: a data file without roots, or without depends, is a printed refusal, rc 2, naming the key",
           [_refusal("roots"), _refusal("depends")], [(2, True), (2, True)])
    check_("behaviour 6: no data file is no refusal", _main_over(None), (0, ""))

    _bad = {}
    for _name, _body in (("not JSON", "{"), ("roots a list", '{"roots": [], "depends": {}}'),
                         ("a depends value of length 2", '{"roots": {}, "depends": {"1": ["a", "b"]}}')):
        with tempfile.TemporaryDirectory() as td_:
            _p = pathlib.Path(td_) / "d.json"
            _p.write_text(_body, encoding="utf-8")
            try:
                _bad[_name] = load_roots_data(_p)
            except RootsDataUnreadable as e:
                _bad[_name] = "d.json" in str(e)
    check_("load_roots_data: each malformed file is refused naming the file",
           _bad, {"not JSON": True, "roots a list": True, "a depends value of length 2": True})
    def _key_refusal(key):
        """`main` over the real data file with one `depends` entry keyed `key`: (rc, ONE line names the data file,
        `depends`, the key and a negation, no traceback). A raise is this case's `got`, never the suite's end."""
        body = _json.dumps({**_data_real, "depends": {**_data_real["depends"], key: ["survives", "probe-doc", ""]}})
        try:
            rc, line = _main_over(body)
        except Exception as e:  # noqa: BLE001
            return f"RAISED {type(e).__name__}: {e}"
        named = all(w in line for w in ("backlog-page.json", "depends", repr(key)))
        return rc, named and any(w in line for w in ("missing", "lacks", "no ", "absent", "not found", "neither"))
    check_("r1 CX-M2: a depends key that is not an ASCII decimal row number is a printed refusal, rc 2, naming the "
           "data file and the key", [_key_refusal(k) for k in ("\u00b2", "\u0663", " 3", "+3", "03")],
           [(2, True)] * 5)

    def _loads(body):
        """`parse_roots(load_roots_data(p))` over a file holding `body`, or the refusal's class name; any other raise
        is this case's `got` too, never the suite's end (r2 CL2-M1)."""
        with tempfile.TemporaryDirectory() as td_:
            p_ = pathlib.Path(td_) / "backlog-page.json"
            p_.write_text(body, encoding="utf-8")
            try:
                return parse_roots(load_roots_data(p_))
            except (RootsDataUnreadable, ValueError) as e:
                return type(e).__name__
            except Exception as e:  # noqa: BLE001
                return f"RAISED {type(e).__name__}: {e}"
    check_("r1 CX-M2: a canonical depends key, \"3\", is still read as row 3",
           _loads('{"roots": {}, "depends": {"3": ["survives", "r", ""]}}'), (set(), [(3, "survives", "r")]))
    check_("r1 CL-L3: the roots and depends come from the data file the reader is handed: a planted root and row "
           "this repository's file lacks", _loads('{"roots": {"w2-temp-root": {"label": "t", "detail": ""}}, '
                                   '"depends": {"987654": ["survives", "w2-temp-root", "t"]}}'),
           ({"w2-temp-root"}, [(987654, "survives", "w2-temp-root")]))
    def _raise_in_loader():
        """`_loads` while `load_roots_data` raises AttributeError (the "old location" mutant once plan Task 10 deletes
        the generator's literals); an escaped raise is named."""
        def _gone(_path):
            raise AttributeError("module '_m' has no attribute 'ROOTS'")
        g_, saved_load = globals(), globals()["load_roots_data"]
        g_["load_roots_data"] = _gone
        try:
            return _loads("{}")
        except Exception as e:  # noqa: BLE001
            return f"ESCAPED {type(e).__name__}"
        finally:
            g_["load_roots_data"] = saved_load
    check_("r2 CL2-M1: a raise inside the loader is recorded as _loads' result, never the suite's end",
           _raise_in_loader(), "RAISED AttributeError: module '_m' has no attribute 'ROOTS'")

    def _shipped():
        try:
            return DATA.relative_to(ROOT).as_posix(), bool(parse_roots(load_roots_data(DATA))[0])
        except Exception as e:  # noqa: BLE001 — a raise is this case's `got`, never the suite's end (r2 CL2-M1: any raise)
            return f"RAISED {type(e).__name__}: {e}"
    check_("parse_roots reads the shipped data file at docs/backlog-page.json, and it names at least one root",
           _shipped(), ("docs/backlog-page.json", True))
    _src = pathlib.Path(__file__).read_text(encoding="utf-8")
    _body = _src[:_src.index("\ndef self_test(")] + _src[_src.index("\ndef main("):]
    def _reads_generator(body):
        """(the old ROOTS parser, the old DEPENDS parser, a read of the generator's text — `gen.read_text(` with any
        arguments —, an indirect read by quoted name — getattr, vars or __dict__ with "ROOTS", "DEPENDS" or "GROUPS" —,
        an attribute read `.ROOTS` / `.DEPENDS` through any module object, r2 CL2-L1) in `body`."""
        indirect = re.compile(r"""(?:getattr\s*\((?:[^,()]|\([^()]*\))*,\s*|vars\s*\((?:[^()]|\([^()]*\))*\)\s*"""
                              r"""(?:\[\s*|\.get\s*\(\s*)|__dict__\s*(?:\[\s*|\.get\s*\(\s*))["'](?:ROOTS|DEPENDS|GROUPS)["']""")
        return ("ROOTS_KEY" in body, "DEPENDS_ROW" in body, re.search(r"\bgen\s*\.\s*read_text\s*\(", body) is not None,
                indirect.search(body) is not None, re.search(r"\.\s*(?:ROOTS|DEPENDS)\b", body) is not None)
    check_("behaviour 9: outside the suite nothing reads ROOTS/DEPENDS out of gen-backlog-page.py — no literal parser, "
           "no read of its text, no attribute read", _reads_generator(_body), (False, False, False, False, False))
    check_("r1 CL-L2: a planted getattr(mod, \"ROOTS\") or vars(mod).get(\"DEPENDS\") turns behaviour 9's scan red",
           [_reads_generator(_body + '\n    x = getattr(mod, "ROOTS")\n')[3],
            _reads_generator(_body + "\n    x = vars(mod).get('DEPENDS')\n")[3]], [True, True])
    check_("r2 CL2-L1: a planted gbp.ROOTS, gbp . DEPENDS or gen.read_text(encoding=...) turns behaviour 9's scan red",
           [any(_reads_generator(_body + plant)) for plant in
            ("\n    x = gbp.ROOTS\n", "\n    x = gbp . DEPENDS\n", "\n    x = gen.read_text(encoding='utf-8')\n")],
           [True, True, True])

    check_("cards: a document anchored to no node refuses the build",
           (_refused["probe-doc"],
            bool(_refused["no-such-node"]) and "docs/superpowers/specs/2026-01-03-stray.md" in _refused["no-such-node"]
            and "`no-such-node`" in _refused["no-such-node"]),
           (None, True))

    # ── goal node tree Task 19: a card per node, nested as the tree, with the owner's requests. A
    # world of its own: a slugged trunk, a child two levels down, a node renamed (`was:`) whose request
    # sits under its OLD heading, a request copied under two nodes, and a `done:` line.
    import html as _html
    from html.parser import HTMLParser as _HP
    _tree19 = ("# Feature map\n## PRODUCT\nslug: product\nfor: The trunk.\n\n"
               "### probe-doc\nstate: built\nfor: The probe a spec names.\n"
               "done: 2026-01-01 10:00 \"Make the <probe> & `ship` it\"\n"
               "#### probe-child\nfor: Renamed once, asked for under its old name.\nwas: old-child, older-child\n"
               "##### probe-grand\nfor: Two levels down, nothing at all.\n"
               "### probe-adr\nstate: built\nfor: Decided, never written up.\nadrs: 0010\n"
               "### probe-bare\nstate: built\nfor: Neither.\nareas: (probe)\n")
    _threads19 = ("# Goal threads\n\n> 2025-12-31 09:00 \"above every heading, under no goal\"\n"
                  "## GOAL probe-doc\n> 2026-01-01 10:00 \"Make the <probe> & `ship` it\"\n"
                  "- fix · PR #1 · something\n> 2026-01-03 12:30 \"a second  request, two spaces kept\"\n"
                  "## GOAL old-child\n> 2026-01-02 11:00 \"filed under the old name\"\n"
                  "## GOAL probe-adr\n> 2026-01-01 10:00 \"Make the <probe> & `ship` it\"\n")
    _nodes19 = _check_features().parse_features(_tree19)[0]

    def _collect19(threads: str):
        with tempfile.TemporaryDirectory() as td_:
            d_ = _world(td_, {"superpowers/specs/2026-01-01-probe-doc-design.md": "probe-doc"})
            try:
                return collect(d_, _NO_ROOTS, _nodes19, threads)
            except (Exception, SystemExit) as e:
                return f"{type(e).__name__}: {e}"

    _c19 = _collect19(_threads19)
    _by19 = {a["slug"]: a for a in _c19} if isinstance(_c19, list) else {}

    class _Nest(_HP):
        """(card id, the id of the card it sits inside) for every element of class `goal`."""
        def __init__(self):
            super().__init__(); self.stack: list = []; self.pairs: list = []
        def handle_starttag(self, tag, attrs):
            a_ = dict(attrs)
            is_card = "goal" in (a_.get("class") or "").split()
            if is_card:
                outer = next((s for s in reversed(self.stack) if s), None)
                self.pairs.append((a_.get("id"), outer))
            self.stack.append(a_.get("id") if is_card else None)
        def handle_endtag(self, tag):
            if self.stack:
                self.stack.pop()

    def _nesting(records) -> list:
        try:
            p_ = _Nest(); p_.feed(render_cards([{**r, "fanout": {}, "head": "x"} for r in records])); return p_.pairs
        except Exception as e:
            return [f"{type(e).__name__}: {e}"]

    # Two trees in ONE case, so a renderer that nests by a fixed rule cannot pass both.
    _flat = _check_features().parse_features("# F\n## P\n### a1\nfor: A.\n### a2\nfor: B.\n")[0]
    with tempfile.TemporaryDirectory() as td_:
        try:
            _c19flat = collect(_world(td_, {}), _NO_ROOTS, _flat, "")
        except (Exception, SystemExit):
            _c19flat = []
    _one = {"slug": "solo", "goal": "S.", "bare": True}
    check_("cards: every node, nested",
           ([a["slug"] for a in _c19] if isinstance(_c19, list) else _c19,
            _nesting(_c19) if isinstance(_c19, list) else None,
            [a["slug"] for a in _c19flat], _nesting(_c19flat),
            render_cards([]), render_goal(_one, '<i id="k"></i>').endswith('<div class="kids"><i id="k"></i></div></div>')),
           (["product", "probe-doc", "probe-child", "probe-grand", "probe-adr", "probe-bare"],
            [("goal-product", None), ("goal-probe-doc", "goal-product"),
             ("goal-probe-child", "goal-probe-doc"), ("goal-probe-grand", "goal-probe-child"),
             ("goal-probe-adr", "goal-product"), ("goal-probe-bare", "goal-product")],
            ["a1", "a2"], [("goal-a1", None), ("goal-a2", None)], "", True))

    _nb = {n.slug: n for n in _nodes19}
    _bare_html = render_goal({**_by19.get("probe-bare", {"slug": "?"}), "fanout": {}, "head": "x"}) if _by19 else ""
    _full_html = render_goal({**_by19.get("probe-adr", {"slug": "?"}), "fanout": {}, "head": "x"}) if _by19 else ""
    try:
        # a document only — on probe-bare, which carries no `done:` (probe-doc does, and that alone keeps it full)
        _bare_terms = [is_bare(_nb["probe-bare"], {"probe-bare": ["docs/x.md"]}, {}),
                       is_bare(_nb["probe-adr"], {}, {}),                               # an ADR only
                       is_bare(_nb["probe-bare"], {}, {"probe-bare": [("t", "w")]}),    # a request only
                       is_bare(_nb["probe-bare"], {"probe-doc": ["docs/x.md"]}, {"probe-doc": [("t", "w")]})]
    except Exception as e:
        _bare_terms = f"{type(e).__name__}: {e}"
    check_("cards: a bare node is one line",
           (_bare_terms,
            [_by19.get(s, {}).get("bare") for s in ("probe-doc", "probe-child", "probe-grand", "probe-adr", "probe-bare")],
            "\n" not in _bare_html, "probe-bare" in _bare_html, "Neither." in _bare_html, "Decisions" in _bare_html,
            "\n" in _full_html, "Decisions" in _full_html),
           ([False, False, False, True], [False, False, True, False, True],
            True, True, True, False, True, True))

    _doc_html = render_goal({**_by19.get("probe-doc", {"slug": "?"}), "fanout": {}, "head": "x"}) if _by19 else ""
    _want_reqs = [("2026-01-01 10:00", "Make the <probe> & `ship` it"),
                  ("2026-01-03 12:30", "a second  request, two spaces kept")]
    _shown = [(_html.unescape(t), _html.unescape(w)) for t, w in
              re.findall(r'<time>([^<]*)</time> <q class="req">([^<]*)</q>',
                         _doc_html.split('<span class="blab">Requests</span>', 1)[-1] if "Requests" in _doc_html else "")]
    check_("requests: shown verbatim under their node",
           (_by19.get("probe-doc", {}).get("requests"), _shown,
            _by19.get("probe-bare", {}).get("requests"), "under no goal" in _doc_html),
           (_want_reqs, _want_reqs, [], False))

    _unknown = _collect19(_threads19 + "## GOAL no-such-node\n> 2026-01-04 09:00 \"lost\"\n")
    check_("requests: a former heading resolves",
           (_by19.get("probe-child", {}).get("requests"),
            isinstance(_unknown, str) and "`no-such-node`" in _unknown and "docs/goal-threads.md" in _unknown),
           ([("2026-01-02 11:00", "filed under the old name")], True))

    _copied = ("2026-01-01 10:00", "Make the <probe> & `ship` it")
    check_("requests: a copied request shows on each node",
           [(_copied in (_by19.get(s, {}).get("requests") or []),
             esc(_copied[1]) in render_goal({**_by19.get(s, {"slug": "?"}), "fanout": {}, "head": "x"})
             if _by19 else None)
            for s in ("probe-doc", "probe-adr")],
           [(True, True), (True, True)])

    _child_html = render_goal({**_by19.get("probe-child", {"slug": "?"}), "fanout": {}, "head": "x"}) if _by19 else ""
    # r1 review M1: a node whose ONLY content is `done:` or `was:` is a full card, so its Done and Was
    # lines are drawn. Two nodes, one per clause, each with no document, ADR or request.
    _dw = _check_features().parse_features(
        "# F\n## P\n### dw-done\nfor: D.\ndone: 2026-02-01 09:00 \"closed & <kept>\"\n"
        "### dw-was\nfor: W.\nwas: dw-old\n### dw-none\nfor: N.\n")[0]
    with tempfile.TemporaryDirectory() as td_:
        try:
            _dwc = {a["slug"]: a for a in collect(_world(td_, {}), _NO_ROOTS, _dw, "")}
        except (Exception, SystemExit) as e:
            _dwc = {"err": f"{type(e).__name__}: {e}"}
    _dwh = {s: render_goal({**_dwc.get(s, {"slug": "?", "goal": "?"}), "fanout": {}, "head": "x"})
            for s in ("dw-done", "dw-was", "dw-none")}
    check_("cards: a node with done or was is a full card",
           ([_dwc.get(s, {}).get("bare") for s in ("dw-done", "dw-was", "dw-none")],
            'blab">Done' in _dwh["dw-done"] and esc("closed & <kept>") in _dwh["dw-done"],
            'blab">Was' in _dwh["dw-was"] and '<span class="chip">dw-old</span>' in _dwh["dw-was"],
            'blab">Done' in _dwh["dw-was"], 'blab">Was' in _dwh["dw-done"], 'class="goal bare"' in _dwh["dw-none"]),
           ([False, False, True], True, True, False, False, True))

    check_("done and was are shown",
           ("Done" in _doc_html and "2026-01-01 10:00" in _doc_html.split("Done", 1)[-1]
            and esc("Make the <probe> & `ship` it") in _doc_html.split("Done", 1)[-1],
            "Was" in _child_html and "old-child" in _child_html.split("Was", 1)[-1]
            and "older-child" in _child_html.split("Was", 1)[-1],
            "Done" in _child_html, "Was" in _doc_html),
           (True, True, False, False))

    _busy = {"spine": None, "slug": "busy", "goal": "B.", "adrs": [], "backlog": [], "head": "abc",
             "touched": "2026-01-09", "fanout": {"5": 3},
             "docs": [{"name": "d.md", "rel": "docs/superpowers/specs/d.md"}],
             "threads": [{"stem": "d", "spec": {"name": "d.md", "rel": "docs/superpowers/specs/d.md"},
                          "plan": None, "docs": [], "pr_error": False,
                          "prs": [{"num": "5", "date": "2026-01-09", "subject": "s", "code": True}]}]}
    _busy_html = render_goal(_busy)
    check_("cards carry no counts",
           [bool(re.search(p, h_)) for h_ in (_busy_html, _doc_html)
            for p in (r"\bdoc\(s\)", r"\bthread\(s\)", r"\bPR\(s\)", r"last touched")],
           [False] * 8)

    def _ids(h_: str) -> list:
        return re.findall(r'\bid="([^"]*)"', h_)

    check_("ids: goal-<slug> with g-<slug> kept",
           (_ids(_child_html), _ids(_bare_html)),
           (["goal-probe-child", "g-probe-child", "goal-old-child", "goal-older-child"],
            ["goal-probe-bare", "g-probe-bare"]))

    # Task 21 (spec §3.5, G8): every card's heading — a bare node's one line too — links the node's card
    # on the other two views, by `key_link("node", …)`; at two slugs, and each card must parse.
    _xv = lambda h_: [x for x in re.findall(r'<a [^>]*href="([^"]*)"', h_) if "#goal-" in x]
    check_("links: each heading links the other two views",
           [(_xv(h_), page_markup.subset_problems(h_), "\n" in h_) for h_ in (_bare_html, _doc_html)],
           [(["/features#goal-probe-bare", "/goal-tree#goal-probe-bare"], [], False),
            (["/features#goal-probe-doc", "/goal-tree#goal-probe-doc"], [], True)])

    # ⛔ backlog #886: the fragment `main` writes beside the page (build, then link_html) tells the Ask answerer this
    # script rebuilds the page, so an ask never reaches the composer (backlog-table measured 23.6 s) and never writes
    # an answer the next Refresh erases. From the other side: the SAME fragment unmarked still reaches it.
    # r1 fold (check-fixture-variation): built at TWO distinct inputs — no cards and a busy card, two shas, two stamps,
    # with and without a provenance line — since the head must not depend on what the page holds.
    _gf = page_markup.link_html(build([], "sha", "2026-01-01"), page_markup.REPO)
    _gf2 = page_markup.link_html(build([_busy], "abc1234", "2026-02-02", "generated 2026-02-02 10:00"),
                                 page_markup.REPO)
    eq("⛔ backlog #886: an ask on the goals page never reaches the composer — its fragment names gen-goals-page.py "
       "as its generator — while the same fragment without the mark is recomposed as before",
       [(ask_answerer.regenerated_by(f_), ask_answerer.composer_calls(f_)[0],
         ask_answerer.composer_calls(f_.replace(ask_answerer.regenerated_mark("gen-goals-page.py"), ""))[0])
        for f_ in (_gf, _gf2)],
       [("gen-goals-page.py", 0, 1)] * 2)

    # ── backlog #475 Task 4: a node links to the pages that explain it. `attach_explainers` is PURE and fed a
    # `found` dict directly (the reader, `page_markup.subject_pages`, has its own cases); 4.4 reads a real fixture
    # directory through it. ⛔ backlog #949: every case that calls `build` points `DOCS` at its OWN temporary
    # fixture while it builds (`_docs_at`) and restores it afterwards, so `build`'s spec/plan count reads no live
    # file; the count the page then prints is asserted, which is what shows the fixture was the one read.
    import copy
    import contextlib

    @contextlib.contextmanager
    def _docs_at(n_docs: int):
        """`DOCS` -> a temporary fixture holding `n_docs` specs, restored afterwards whatever happens."""
        saved = globals()["DOCS"]
        with tempfile.TemporaryDirectory() as td_:
            d_ = pathlib.Path(td_) / "docs"
            for sub_ in SUBDIRS:
                (d_ / sub_).mkdir(parents=True)
            for i_ in range(n_docs):
                (d_ / SUBDIRS[0] / f"2026-01-0{i_ + 1}-fixture.md").write_text("# fixture\n")
            globals()["DOCS"] = d_
            try:
                yield d_
            finally:
                globals()["DOCS"] = saved

    def _rec(slug: str, parent=None, bare: bool = False, was=()) -> dict:
        return {"slug": slug, "goal": f"The {slug} purpose.", "parent": parent, "spine": None, "adrs": [],
                "backlog": [], "docs": [], "threads": [], "was": list(was), "done": None, "requests": [],
                "bare": bare, "head": "abc", "fanout": {}}

    def _explained(page: str) -> list:
        """(the id of the nearest enclosing `goal` element, its hrefs, its text) per element of class
        `explained`, read with `page_markup.page_tokens` — the element and its links, never the bare word."""
        toks = page_markup.page_tokens(page)[0]
        stack: list = []           # (tag, id when it is a goal card, index into `out` when it is .explained)
        out: list = []
        for t in toks:
            if t.kind in ("start", "startend"):
                a_ = dict(t.attrs or [])
                cls = (a_.get("class") or "").split()
                if "explained" in cls:
                    gid = next((s[1] for s in reversed(stack) if s[1]), None)
                    out.append([gid, [], ""])
                for s in stack:
                    if s[2] is not None and t.tag == "a" and a_.get("href"):
                        out[s[2]][1].append(a_["href"])
                if t.kind == "start" and t.tag not in page_markup.VOID:
                    stack.append((t.tag, a_.get("id") if "goal" in cls else None,
                                  len(out) - 1 if "explained" in cls else None))
            elif t.kind == "end":
                tags = [s[0] for s in stack]
                if t.tag in tags:
                    del stack[len(tags) - 1 - tags[::-1].index(t.tag):]
            elif t.kind == "data":
                for s in stack:
                    if s[2] is not None:
                        out[s[2]][2] += t.text
        return [tuple(e) for e in out]

    def _try_(fn):
        try:
            return fn()
        except Exception as e:  # a missing name is a red case, never a crashed suite
            return f"{type(e).__name__}: {e}"

    _nid = page_markup.node_id

    # 4.1 — no subject page: no element, no rule (a property of the code, read from no live file)
    def _c41():
        records = [copy.deepcopy(_busy)]
        attach_explainers(records, {})
        with _docs_at(3):
            page = build(records, "abc1234", "2026-02-02", "generated 2026-02-02 10:00")
        return (_explained(page), EXPLAINED_RULE in page, ".explained" in page, records[0]["explained"],
                "2 more under docs/superpowers/specs" in page)
    eq("4.1: no subject page — the built goals page holds no element of class explained and no .explained rule "
       "(DOCS is the case's own fixture)", _try_(_c41), ([], False, False, [], True))

    # 4.2 — a node's card links its page, at two inputs
    def _c42():
        recs = [_rec("alpha"), _rec("beta")]
        attach_explainers(recs, {("node", "alpha"): ["c.html"],
                                 ("node", "beta"): ["k.html", "l.html"]})
        return sorted((g, h) for g, h, _ in _explained(render_cards(recs)))
    eq("4.2: a node's card links the pages that explain it, at two nodes",
       _try_(_c42), [(_nid("alpha"), ["/c.html"]), (_nid("beta"), ["/k.html", "/l.html"])])

    # 4.3 — a bare node links too, and stays bare (Decision 8)
    def _c43():
        node = _check_features().parse_features("# F\n## P\n### alpha\nfor: A.\n")[0]
        node = next(n for n in node if n.slug == "alpha")
        recs = [_rec("alpha", bare=True)]
        bare_before = sum(1 for a in recs if a.get("bare"))
        attach_explainers(recs, {("node", "alpha"): ["c.html"]})
        h_ = render_goal(recs[0])
        return ([(g, hs) for g, hs, _ in _explained(h_)], h_.startswith(f'<div class="goal bare" id="{_nid("alpha")}"'),
                "\n" in h_, is_bare(node, {}, {}), sum(1 for a in recs if a.get("bare")) == bare_before)
    eq("4.3: a bare node's one-line card links its page and stays bare",
       _try_(_c43), ([(_nid("alpha"), ["/c.html"])], True, False, True, True))

    # 4.4 — PR and concept pages draw nothing; a backlog page draws nothing here (a real four-file directory)
    def _c44():
        topic = '<meta name="page-type" content="topic">'
        with tempfile.TemporaryDirectory() as td_:
            d_ = pathlib.Path(td_)
            for name, subj in (("a.html", "backlog #7"), ("d.html", "PR #7"), ("e.html", "concept"),
                               ("c.html", "node:alpha")):
                (d_ / name).write_text(f'<!doctype html><html><head><title>Page {name[0].upper()}</title>{topic}'
                                       f'<meta name="subject" content="{subj}"></head><body><p>x</p></body></html>')
            found, notes = page_markup.subject_pages(d_)
        recs = [_rec("alpha"), _rec("beta")]
        unplaced = attach_explainers(recs, found)
        page = render_cards(recs)
        hrefs = [dict(t.attrs or []).get("href") for t in page_markup.page_tokens(page)[0]
                 if t.kind == "start" and t.tag == "a"]
        return ([(g, hs) for g, hs, _ in _explained(page)], hrefs.count("/c.html"),
                [h for h in ("/a.html", "/d.html", "/e.html") if h in page], notes, unplaced)
    eq("4.4: a PR, concept or backlog subject page draws nothing on the goals page; the node page draws once",
       _try_(_c44), ([(_nid("alpha"), ["/c.html"])], 1, [], [], []))

    # 4.5 — a subject naming no card is said; a former (`was:`) slug names the current one
    def _c45():
        recs = [_rec("alpha"), _rec("beta", was=("old-name",))]
        said = attach_explainers(recs, {("node", "nope"): ["n.html"],
                                        ("node", "old-name"): ["o.html"]})
        return ([r["explained"] for r in recs], len(said),
                len(said) == 2 and "n.html" in said[0] and "node:nope" in said[0],
                len(said) == 2 and "o.html" in said[1] and "node:old-name" in said[1] and "node:beta" in said[1])
    eq("4.5: a subject naming no node changes no card and is said, a former slug naming the current one",
       _try_(_c45), ([[], []], 2, True, True))

    # 4.6 — a child's link is in the child's card, not counted to the parent
    def _c46():
        recs = [_rec("alpha"), _rec("beta", parent="alpha")]
        attach_explainers(recs, {("node", "beta"): ["k.html"]})
        return [(g, hs) for g, hs, _ in _explained(render_cards(recs))]
    eq("4.6: a child's explain link sits in the child's card, and the parent's own card holds none",
       _try_(_c46), [(_nid("beta"), ["/k.html"])])

    # 4.7 — no count is drawn
    def _c47():
        recs = [_rec("alpha"), _rec("beta")]
        attach_explainers(recs, {("node", "alpha"): ["c.html"],
                                 ("node", "beta"): ["k.html", "l.html"]})
        texts = [x for _, _, x in _explained(render_cards(recs))]
        return (len(texts), [x for x in texts if re.search(r"\d", x)])
    # ⟳ backlog #475 S2 r4 (the retreat): a page is drawn by its file name, and these names hold no digit, so any
    # digit in the element would be a count.
    eq("4.7: the explained element draws no count — no digit in it", _try_(_c47), (2, []))

    # 4.8 — the attachment boundary is kind-aware (the direct input: the reader would drop a PR key)
    def _c48():
        recs = [_rec("alpha"), _rec("beta")]
        said = attach_explainers(recs, {("node", "alpha"): ["c.html"], ("PR", "beta"): ["d.html"],
                                        ("backlog", "alpha"): ["a.html"]})
        return (recs[0]["explained"], recs[1]["explained"], said)
    eq("4.8: attach_explainers attaches node subjects only — a PR or backlog entry is neither attached nor said",
       _try_(_c48), (["c.html"], [], []))

    # 4.9 — one subject page: exactly that card, and the rule once
    def _c49():
        recs = [_rec("alpha"), _rec("beta")]
        attach_explainers(recs, {("node", "alpha"): ["c.html"]})
        with _docs_at(2):
            page = build(recs, "abc1234", "2026-02-02", "generated 2026-02-02 10:00")
        style = page.split("<style>", 1)[-1].split("</style>", 1)[0] if "<style>" in page else ""
        return ([(g, hs) for g, hs, _ in _explained(page)], page.count(EXPLAINED_RULE), style.count(EXPLAINED_RULE),
                "2 more under docs/superpowers/specs" in page)
    eq("4.9: one subject page — exactly one explained element, in that node's card, and the rule once in the style",
       _try_(_c49), ([(_nid("alpha"), ["/c.html"])], 1, 1, True))

    # 4.10 — ⟳ backlog #475 S2 r4, the pre-committed retreat (architecture-review-2026-12-12-page-title.md, *Stop
    # condition* (4)): no title is read. A page whose <title> says "Title X", in the composer's own frame, is linked
    # from its node's card by its FILE NAME; the title's text appears nowhere in the element. Through the real reader.
    def _c410():
        with tempfile.TemporaryDirectory() as td_:
            d_ = pathlib.Path(td_)
            (d_ / "c.html").write_text('<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><title>Title X'
                                       '</title><meta name="page-type" content="topic"><meta name="subject" '
                                       'content="node:alpha"></head><body><p>x</p></body></html>')
            found, notes = page_markup.subject_pages(d_)
        recs = [_rec("alpha"), _rec("beta")]
        attach_explainers(recs, found)
        els = _explained(render_cards(recs))
        return ([(g, hs) for g, hs, _ in els], [x.split("Explained by", 1)[-1].strip() for _, _, x in els],
                ["Title X" in x for _, _, x in els], notes)
    eq("4.10: a page whose <title> says X is linked from its node's card by its file name, never X",
       _try_(_c410), ([(_nid("alpha"), ["/c.html"])], ["c.html"], [False], []))

    # A composer's stand-in: loaded, it answers what the real one answers; run, it does `end`, where `write` puts the
    # page and its fragment where the real one puts them.
    _STAND_IN = """import importlib.util, pathlib, sys
spec = importlib.util.spec_from_file_location("real_composer", {real!r})
real = importlib.util.module_from_spec(spec)
spec.loader.exec_module(real)
served_root, has_tray = real.served_root, real.has_tray
if {retry}:
    seed_retry = real.seed_retry
if __name__ == "__main__":
    told = lambda flag: sys.argv[sys.argv.index(flag) + 1] if flag in sys.argv else ""
    out, fragment = pathlib.Path(told("--out")), pathlib.Path(told("--content")).read_text()
    def write(page):
        out.write_text(page)
        out.with_name(out.stem + ".fragment.html").write_text(fragment)
    {end}
"""
    _TRAY = '<i id="tray"></i><i id="qbox"></i>/questions'
    _WRITES = f"write(fragment + {_TRAY!r})"

    def _run_in(argv, *, serve=None, data=_NO_ROOTS, missing=(), before=None, end=_WRITES, retry=True, composer=None,
                around=contextlib.nullcontext):
        """`main` once over a small project in a folder of its own, run from the project, its home folder `home` beside
        it: the exit code, what it said with that folder written `<w>`, every path it made, every file there before it
        that it changed or removed, and the text of each file it left. `serve`: EXPLAINER_SERVE_ROOT below the folder;
        `before`: files to make first; `data`: the data file, or None for none; `composer`: the whole text of
        brief-compose.py in place of the stand-in."""
        import io
        import os
        g, here = globals(), pathlib.Path(__file__).resolve().parent
        saved = {k: g[k] for k in ("ROOT", "DOCS", "DATA", "EXPLAINERS")}
        kept, cwd, said = (sys.argv, dict(os.environ), page_markup.REPO, page_markup.ROWS), os.getcwd(), io.StringIO()
        with tempfile.TemporaryDirectory(prefix="a box ") as td_:
            box = pathlib.Path(td_).resolve()
            top = box / "tree"
            docs = _world(str(top), {})
            (box / "hm").mkdir()
            (top / "scripts").mkdir()
            (docs / "features.md").write_text(_tree)
            (docs / "goal-threads.md").write_text("")
            (docs / "backlog.md").write_text("")
            if data is not None:
                (docs / "backlog-page.json").write_text(_json.dumps(data))
            for script in ("gen-backlog-page.py", "check-goal-status.py", "check-anchors.py"):   # those `main` loads
                (top / "scripts" / script).symlink_to(here / script)
            (top / "scripts/brief-compose.py").write_text(
                _STAND_IN.format(real=str(here / "brief-compose.py"), end=end, retry=retry) if composer is None else composer)
            for rel, text in (before or {}).items():
                (box / rel).parent.mkdir(parents=True, exist_ok=True)
                (box / rel).write_text(text)
            for rel in missing:
                (top / rel).unlink()
            there = {p: p.read_bytes() if p.is_file() else None for p in box.rglob("*")}
            g.update(ROOT=top, DOCS=docs, DATA=docs / "backlog-page.json", EXPLAINERS=docs / "explainers")
            os.environ.pop("EXPLAINER_SERVE_ROOT", None)
            os.environ.update(HOME=str(box / "hm"), PYTHONDONTWRITEBYTECODE="1",
                              **({} if serve is None else {"EXPLAINER_SERVE_ROOT": str(box / serve)}))
            try:
                os.chdir(top)                       # a path whose `~` is not expanded stays in this fixture
                sys.argv = ["gen-goals-page.py", *argv]
                with contextlib.redirect_stdout(said), contextlib.redirect_stderr(said), around():
                    try:
                        rc = main()
                    except (Exception, SystemExit) as e:  # noqa: BLE001 - this run's result, never the suite's end
                        rc = type(e).__name__
            finally:
                g.update(saved)
                sys.argv, page_markup.REPO, page_markup.ROWS = kept[0], kept[2], kept[3]
                os.environ.clear()
                os.environ.update(kept[1])
                os.chdir(cwd)                       # last: it can fail, and the rest is given back by then
            rel = lambda p: p.relative_to(box).as_posix()
            now = {p for p in box.rglob("*") if not {"__pycache__", ".git"} & set(p.parts)}
            return {"rc": rc, "said": said.getvalue().replace(str(box), "<w>"), "made": sorted(map(rel, now - set(there))),
                    "changed": sorted(rel(p) for p, was in there.items()
                                      if was is not None and (not p.is_file() or p.read_bytes() != was)),
                    "text": {rel(p): p.read_text() for p in now if p.is_file() and p not in there
                             or p.is_file() and p.read_bytes() != there.get(p)}}

    def _at_home(option, name, before=None):
        r = _run_in([f"{option}=~/{name}"], before=before)
        return r["rc"], [ln.split("  (")[0] for ln in r["said"].splitlines() if name in ln], r["made"], r["changed"]
    eq("backlog #1092: a ~ that no shell expanded is the home folder in --fragment-only and in --out: each file is "
       "written there, the run names it there, and a file that was there is as it was",
       [_try_(lambda: _at_home("--fragment-only", "f.html")),
        _try_(lambda: _at_home("--out", "g.html", {"hm/f.html": "an earlier fragment"}))],
       [(0, ["wrote fragment <w>/hm/f.html"], ["hm/f.html"], []),
        (0, ["wrote <w>/hm/g.html"], ["hm/g.fragment.html", "hm/g.html"], [])])

    # ── the page root: backlog #1147, explain wave 5 Task 2 ──
    def _wrote(r):
        return r["rc"], [ln.split("  (")[0] for ln in r["said"].splitlines() if ln.startswith("wrote ")], r["made"]
    eq("backlog #1147: the plain command writes goals.html and its fragment in the page root, two roots, and in the home "
       "folder's explainers when no root is set",
       [_wrote(_run_in([], serve=s, before={f"{f}/x.txt": ""})) for s, f in
        (("pages-a", "pages-a"), ("pages-b", "pages-b"), (None, "hm/explainers"))],
       [(0, [f"wrote <w>/{f}/goals.html"], [f"{f}/goals.fragment.html", f"{f}/goals.html"])
        for f in ("pages-a", "pages-b", "hm/explainers")])
    eq("backlog #1147: the project's own docs/explainers, absent, is made for the page",
       _wrote(_run_in([], serve="tree/docs/explainers")),
       (0, ["wrote <w>/tree/docs/explainers/goals.html"],
        ["tree/docs/explainers", "tree/docs/explainers/goals.fragment.html", "tree/docs/explainers/goals.html"]))
    eq("backlog #1147: --print-out prints the path the plain command writes, two roots and none, and makes nothing",
       [(r["rc"], r["said"], r["made"]) for r in
        (_run_in(["--print-out"], serve=s, before={"pages-a/x": "", "pages-b/x": ""}) for s in ("pages-a", "pages-b", None))],
       [(0, f"<w>/{f}/goals.html\n", []) for f in ("pages-a", "pages-b", "hm/explainers")])
    eq("backlog #1147: a page root that names no folder, or a file, is refused in served_root's words, exit 1, and nothing "
       "is made",
       [(r["rc"], r["said"].startswith(f"brief-compose: EXPLAINER_SERVE_ROOT names {why}: <w>/{s}"), r["made"])
        for s, why in (("nope", "no directory"), ("afile", "a file, not a directory"))
        for argv in ([], ["--print-out"]) for r in [_run_in(argv, serve=s, before={"afile": "x"})]], [(1, True, [])] * 4)
    eq("backlog #1147: --fragment-only asks for no page root, so one that is refused does not stop it",
       (lambda r: (r["rc"], r["made"]))(_run_in(["--fragment-only=~/f.html"], serve="nope")), (0, ["hm/f.html"]))
    eq("backlog #1147: no page root is read at import: the file holds no DEFAULT_OUT", "DEFAULT_OUT" in globals(), False)

    def _body_of(data):
        r = _run_in([], data=data)
        return r["rc"], re.sub(r"\d{4}-\d\d-\d\d \d\d:\d\d", "<when>", r["text"].get("hm/explainers/goals.html", ""))
    _absent, _empty = _body_of(None), _body_of(_NO_ROOTS)
    _rooted = _body_of({"roots": {"probe-adr": {"label": "p", "detail": ""}}, "depends": {"987654": ["survives", "probe-adr", ""]}})
    eq("backlog #1147: with no data file the page is the one an empty data file builds, and not the one with a root",
       (_absent[0], "probe-adr" in _absent[1], _absent == _empty, _absent == _rooted), (0, True, True, False))
    eq("backlog #1147: a data file that is there and cannot be read is still refused",
       _try_(lambda: [(lambda r: (r["rc"], "is not readable JSON" in r["said"], r["made"]))(_run_in([], data=None, before=b))
                      for b in ({"tree/docs/backlog-page.json": "{"}, {"tree/docs/backlog-page.json/x": ""})]),
       [(2, True, [])] * 2)

    _old = {"hm/explainers/goals.html": "<p>earlier</p>", "hm/explainers/goals.fragment.html": "earlier"}
    _need = ("docs/features.md", "docs/goal-threads.md", "scripts/gen-backlog-page.py")
    eq("backlog #1147: each missing input is refused by its own name, exit 2, the data file never named, and no file is "
       "written or changed",
       [(r["rc"], r["said"], r["made"], r["changed"]) for gone in (_need[:1], _need[1:2], _need[2:], _need[:2], _need)
        for b in ({}, _old) for r in [_run_in([], data=None, missing=gone, before=b)]],
       [(2, f"CANNOT RUN — {', '.join(gone)} is missing. Treat this as NOT RUN.\n", [], [])
        for gone in (_need[:1], _need[1:2], _need[2:], _need[:2], _need) for _ in range(2)])

    def _failed(end, before, said):
        r = _run_in([], end=end, before={"hm/explainers/x": "", **before})
        return r["rc"], r["made"], r["changed"], said in r["said"]
    for _what, _end, _said in (
            ("writes both files and exits 3", f"{_WRITES}; sys.exit(3)", "exited 3"),
            ("exits 0 and writes no page", "pass", "exited 0 and wrote no page"),
            ("exits 0 and writes a page without the question box", "write('<p>half a page</p>')", "without the Ask tray")):
        eq(f"backlog #1147: a composer that {_what} leaves no page and no fragment, and an earlier pair byte for byte",
           [_failed(_end, b, _said) for b in ({}, _old)], [(1, [], [], True)] * 2)
    _r = _run_in([], end="print('no room, no tray'); sys.exit(3)")
    eq("backlog #1147: a failed build names the page it did not write and holds the composer's words",
       (_r["said"].startswith("FAILED — this build put no page at <w>/hm/explainers/goals.html: "), "no room, no tray" in _r["said"],
        "wrote " in _r["said"]), (True, True, False))

    # The composer's first-page refusal names its remedy; with the seed page this project holds, the build runs it again.
    _first = ("s = told('--source')\n    if not s: sys.exit(f'no page; pass {real.SEED_REMEDY}')\n"
              f"    write(fragment + {_TRAY!r} + pathlib.Path(s).read_text())")
    _seed = {"tree/.agents/skills/explain-topic/seed-page.html": "<p>the seed</p>"}
    _r = [_run_in([], end=_first, before=b) for b in (_seed, {})]
    eq("backlog #1147: a first page takes its question box from the seed page of the project; with no seed page it is not "
       "written, and the run says so",
       [(r["rc"], "<p>the seed</p>" in r["text"].get("hm/explainers/goals.html", ""), "so no first-page retry was made" in r["said"])
        for r in _r], [(0, True, False), (1, False, True)])
    eq("backlog #1147: a retry that fails too is a failed build",
       _failed(_first + "; sys.exit(4)", _seed, "; that failed too)"), (1, [], [], True))
    _broken, _lost = {"composer": "raise RuntimeError('broken')\n"}, {"missing": ("scripts/brief-compose.py",)}
    eq("backlog #1147: a composer that will not load, or has no seed_retry, is a failed build and no traceback",
       [(r["rc"], "no first-page retry" in r["said"], r["made"]) for r in
        (_run_in(["--out=~/g.html"], **_broken), _run_in(["--out=~/g.html"], **_lost),
         _run_in(["--out=~/g.html"], retry=False, end="sys.exit(3)"))], [(1, True, [])] * 3)
    eq("backlog #1147: a composer that is absent or will not load, asked for the page root, is one FAILED line that gives the "
       "reason, exit 1 and no traceback, for the plain command and for --print-out",
       [(r["rc"], [(ln.startswith("FAILED — the page root is not known: "), why in ln) for ln in r["said"].splitlines()], r["made"])
        for how, why in ((_lost, "FileNotFoundError"), (_broken, "RuntimeError: broken"))
        for argv in ([], ["--print-out"]) for r in [_run_in(argv, **how)]], [(1, [(True, True)], [])] * 4)
    eq("backlog #1147: the page being written is no source of its own question box: the composer is told to leave it out",
       _run_in([], end="print(told('--exclude')); sys.exit(3)")["said"].count("<w>/hm/explainers/goals.html"), 2)

    @contextlib.contextmanager
    def _replaces(seen, fail=0):
        """Note, at each rename, the name it makes and whether the folder is locked; rename number `fail` raises."""
        import fcntl
        import os
        real = os.replace

        def spy(a, b):
            fd = os.open(pathlib.Path(b).parent, os.O_RDONLY)
            try:
                fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
                held = False
            except BlockingIOError:
                held = True
            finally:
                os.close(fd)
            seen.append((pathlib.Path(b).name, held))
            if len(seen) == fail:
                raise OSError("no room for it")
            return real(a, b)
        os.replace = spy
        try:
            yield
        finally:
            os.replace = real
    _seen, _bad_seen = [], []
    _ok = _run_in([], around=lambda: _replaces(_seen))
    _r = _run_in([], before=_old, around=lambda: _replaces(_bad_seen, 1))
    eq("backlog #1147: the page and its fragment are put in place together, under the folder's lock; when the "
       "first rename fails, the build fails, changes nothing and leaves no folder",
       (_ok["rc"], _seen, _r["rc"], "no room for it" in _r["said"], _r["made"], _r["changed"]),
       (0, [("goals.fragment.html", True), ("goals.html", True)], 1, True, [], []))

    _SAID_2 = ("FAILED — this build put no page at <w>/hm/explainers/goals.html: no room for it; the fragment "
               "<w>/hm/explainers/goals.fragment.html is of this build, and the page is not")

    def _second_fails(before):
        r = _run_in([], before={"hm/explainers/x": "", **before}, around=lambda: _replaces([], 2))
        new = r["text"].get("hm/explainers/goals.fragment.html", "")
        return r["rc"], r["made"], r["changed"], 'id="goal-' in new, [
            words for words in (_SAID_2, "kept", "newer", "alone") if words in r["said"]]
    eq("backlog #1147: when the second rename fails, the build fails, an earlier page is as it was, and the run says the same "
       "words whatever is at the page's path: no page was put there, and the fragment is of this build",
       [_second_fails(b) for b in (_old, {}, {"hm/explainers/goals.html/x": ""})],
       [(1, [], ["hm/explainers/goals.fragment.html"], True, [_SAID_2]),
        *[(1, ["hm/explainers/goals.fragment.html"], [], True, [_SAID_2])] * 2])

    # ── the words on the page: backlog #1147, explain wave 5 Task 3 ──
    import fixture_git

    def _seen(page: str) -> str:
        """The text a reader sees: no tag, no style sheet, no script, and white space as one blank."""
        said, hidden = [], False
        for t in page_markup.page_tokens(page)[0]:
            if t.tag in ("style", "script"):
                hidden = t.kind == "start"
            elif t.kind == "data" and not hidden:
                said.append(t.text)
        return " ".join("".join(said).split())

    def _page_of(files=None, around=contextlib.nullcontext):
        """(what one run of `main` said, the page's HTML) over `_run_in`'s project with `files` in its docs folder."""
        r = _run_in(["--fragment-only", "f.html"], around=around,
                    before={f"tree/docs/{rel}": text for rel, text in (files or {}).items()})
        return r["said"], r["text"].get("tree/f.html", r["said"])

    def _doc(header="> **Anchor:** `probe-doc` — **ADR:** none", more=""):
        return f"# A document\n\n{header}\n> **Goal:** a goal line.\n{more}\n"

    @contextlib.contextmanager
    def _history(*commits):
        """A repository in the folder the run starts in, one commit for each (time in seconds, subject, {path: text})."""
        def git(*args, at=0):
            who = {f"GIT_{role}_{key}": value for role in ("AUTHOR", "COMMITTER") for key, value in
                   (("NAME", "t"), ("EMAIL", "t@example.com"), ("DATE", f"@{1790000000 + at} +0000"))}
            subprocess.run(["git", *args], check=True, capture_output=True, env=fixture_git.env(**who))
        git("init", "-q")
        for at, subject, files in commits:
            for rel, text in files.items():
                pathlib.Path("docs", rel).write_text(text)
                git("add", f"docs/{rel}")
            git("commit", "-q", "-m", subject, at=at)
        yield

    def _decisions(slug, listed):
        """The Decisions chips, (tag, words) each, of the card of node `slug` whose `adrs:` is `listed`."""
        nodes = _check_features().parse_features(
            f"# Feature map\n## PRODUCT\n### {slug}\nstate: built\nfor: A purpose.\nadrs: {listed}\n")[0]
        with tempfile.TemporaryDirectory() as td_:
            card = render_goal(collect(_world(td_, {}), _NO_ROOTS, nodes, "")[0])
        return re.findall(r'<(a|span) class="chip[^>]*>([^<]*ADR[^<]*)</', card)
    eq("backlog #1147: a node's record with no file in docs/adr is named on its card, without a link, beside the record that "
       "has one",
       [_try_(lambda: _decisions("probe-two", "0010, 0099")), _try_(lambda: _decisions("probe-one", "0042"))],
       [[("a", "ADR-0010 · accepted"), ("span", f"ADR-{'0099'} · no such record in docs/adr")],
        [("span", f"ADR-{'0042'} · no such record in docs/adr")]])

    def _badges(lines):
        """What each pair's line says before its name, one spec for each of `lines` below its header."""
        page = _page_of({f"superpowers/specs/2026-01-0{i}-x{i}-design.md": _doc(more=f"\n{ln}\n")
                         for i, ln in enumerate(lines, 1)})[1]
        said = [_seen(s) for s in re.findall(r"<summary>(.*?)</summary>", page, re.S)]
        return [s.split(" 2026-01-0")[0] for s in reversed(said)]
    eq("backlog #1147: a status line the page cannot read is shown whole, as text; a document with none says that none is "
       "declared; one it can read shows its state",
       _try_(lambda: _badges(["**Status:** Draft", "no such line", "**Status:** ✅ shipped", "**Status:** <b>half</b> & done"])),
       ["status line not understood: **Status:** Draft", "no status declared", "✅ shipped",
        "status line not understood: **Status:** <b>half</b> & done"])

    def _not_read(files):
        """(the paths the run names, the paths the page lists, the page's count of documents with no anchor)."""
        said, page = _page_of(files)
        text = _seen(page)
        listed = re.search(r"Header not read (.*?) What this page will not show", text)
        none = re.search(r"(\d+) more under", text)
        return ([ln.split(": ", 1)[1] for ln in said.splitlines() if ln.startswith("header not read: ")],
                listed.group(1).split() if listed else [], none and none.group(1))
    _near = {"superpowers/specs/2026-01-01-a.md": _doc("> **Anchor:** probe-doc — **ADR:** none"),
             "superpowers/plans/2026-01-01-b.md": _doc("> **Anchor:** `probe-doc`"),
             "adr/0011-c.md": _doc("> **Anchor:** probe-doc — **ADR:** none")}
    _fine = {"superpowers/specs/2026-01-02-d.md": _doc(),
             "superpowers/specs/2026-01-03-e.md": _doc(more="\nA line on **Anchor:** `another-name` in its text.\n"),
             "superpowers/plans/2026-01-04-f.md": "# No header\n"}
    _paths = ["docs/superpowers/specs/2026-01-01-a.md", "docs/superpowers/plans/2026-01-01-b.md", "docs/adr/0011-c.md"]
    eq("backlog #1147: a header that is nearly right is named in the build output and in the page's list, and its document is "
       "not counted with those that declare no anchor; a header that is read and a document with none are in neither",
       [_try_(lambda: _not_read({**_near, **_fine})), _try_(lambda: _not_read(_fine))],
       [(_paths, _paths, "1"), ([], [], "1")])

    _spec, _plan = "superpowers/specs/2026-01-01-pair-design.md", "superpowers/plans/2026-01-01-pair.md"

    def _numbered(newer_on, gap):
        """Which of two commits with one number the card shows: the older on both documents, the newer on `newer_on`."""
        text = _seen(_page_of({_spec: _doc(), _plan: _doc()}, lambda: _history(
            (0, "Older words (#7)", {_spec: _doc(), _plan: _doc()}),
            (gap, "Newer words (#7)", {newer_on: _doc(more="\nmore\n")})))[1])
        return [w for w in ("Older words", "Newer words") if w in text], text.count("PR #7 ")
    eq("backlog #1158: two commits with one number are one line with the newer commit's words, whichever document holds the "
       "newer, one second apart and in the same second",
       [_try_(lambda: _numbered(on, gap)) for on in (_plan, _spec) for gap in (1, 0)], [(["Newer words"], 1)] * 4)
    _first, _second = ({"sha": sha, "num": "7", "date": "2026-09-01", "at": 5, "subject": sha} for sha in ("first", "second"))

    def _kept(one, two, is_after):
        """The commit shown of one number with `one` on the first document read and `two` on the next."""
        return [p["sha"] for p in thread_prs(_t, {"a": [one], "b": [two]}.get, is_after=is_after)["prs"]]
    eq("backlog #1158: of two commits of one second the one that git says comes after the other is shown, whichever is read first; "
       "with no such answer the first one read stays",
       [_kept(_first, _second, lambda old, new: (old, new) == ("first", "second")),
        _kept(_second, _first, lambda old, new: (old, new) == ("first", "second")),
        _kept(_first, _second, lambda old, new: False)], [["second"], ["second"], ["first"]])
    _asked: list = []

    def _answers(rc):
        def run(cmd, **kw):
            _asked.append((cmd, kw.get("cwd") == ROOT))
            return _R(rc)
        return run
    eq("backlog #1158: git is asked whether the one commit comes after the other, both as given; an answer of no, and a git "
       "that gives none, are not yes",
       _try_(lambda: ([is_ancestor("aaa", "bbb", run=_answers(0)), is_ancestor("ccc", "ddd", run=_answers(1)),
                       is_ancestor("eee", "fff", run=_answers(128)), is_ancestor("ggg", "hhh", run=_run_boom)], _asked)),
       ([True, False, False, False],
        [(["git", "merge-base", "--is-ancestor", a, b], True) for a, b in (("aaa", "bbb"), ("ccc", "ddd"), ("eee", "fff"))]))
    eq("backlog #1147: a pair with no numbered commit says what was looked for, and never that there is no pull request",
       [(text.count("git shows no commit of these documents whose subject ends in (#N)"), "no pull requests" in text) for text in
        (_seen(_page_of({_spec: _doc()}, lambda: _history(*done))[1])
         for done in (((0, "No number", {_spec: _doc()}),), ((0, "Numbered (#8)", {_spec: _doc()}),)))],
       [(1, False), (0, False)])

    def _commit_words(*done, broken=None):
        """The top line, then the commit on each card, and whether a reader sees the word "unknown". `broken`: a file of
        the repository that holds a line git cannot read, written after the commits."""
        @contextlib.contextmanager
        def around():
            with _history(*done):
                if broken:
                    pathlib.Path(".git", broken).write_text("[junk\n")
                yield
        text = _seen(_page_of({_spec: _doc()}, around)[1])
        return (re.findall(r"Generated from the node tree · (.*?) Goals", text),
                sorted(set(re.findall(r"derived from git at (no commit yet|\S+)", text))), "unknown" in text)
    _none = _try_(lambda: _commit_words())
    _one = _try_(lambda: _commit_words((0, "First", {_spec: _doc()})))
    eq("backlog #1147: with no commit the top line and each card say so in whole words, and never \"unknown\"; with one they "
       "name it",
       (_none, [bool(re.fullmatch(p, s)) for p, s in zip((r"2026-09-21 · [0-9a-f]{7,}", r"[0-9a-f]{8}"), _one[0] + _one[1])],
        _one[2]),
       ((["no commit yet · no commit yet"], ["no commit yet"], False), [True, True], False))
    eq("backlog #1147: of a repository that has a commit and that git cannot read (it exits 128), the top line and each card say "
       "\"unknown\", and never that there is no commit",
       [_try_(lambda: _commit_words((0, "First", {_spec: _doc()}), broken="HEAD")),
        _try_(lambda: _commit_words((0, "One", {_spec: _doc()}), (5, "Two", {_spec: _doc(more="\nmore\n")}), broken="config"))],
       [(["unknown · unknown"], ["unknown"], True)] * 2)

    _ran, _late = [], subprocess.TimeoutExpired("git", 20)

    def _git_gives(*answers):
        """A `run` that gives `answers` in turn, a result or an error in place of one, and notes each command in `_ran`."""
        left = list(answers)

        def run(cmd, **kw):
            _ran.append((" ".join(cmd), kw.get("cwd") == ROOT))
            got = left.pop(0)
            if isinstance(got, Exception):
                raise got
            return got
        return run
    eq("backlog #1147: what git prints is taken from a git that exits 0; else there is no commit yet only where git exits 1 when it "
       "is asked for HEAD; any other exit, a git that cannot be started and one that gives no answer in time are \"unknown\"",
       _try_(lambda: [commit_words("log", "-1", run=_git_gives(_R(0, "2026-09-21\n"))),
                      commit_words("rev-parse", "HEAD", run=_git_gives(_R(128, "HEAD\n"), _R(1))),
                      *(commit_words("rev-parse", "--short", "HEAD", run=_git_gives(_R(128), then))
                        for then in (_R(128), _R(0, "abc\n"), OSError(), _late)),
                      commit_words("log", "-2", run=_git_gives(OSError(), OSError())),
                      commit_words("log", "-3", run=_git_gives(_late, _late)), _ran]),
       ["2026-09-21", NO_COMMIT, *["unknown"] * 6,
        [(f"git {ask}", True) for ask in ("log -1", *(a for first in ("rev-parse HEAD", *["rev-parse --short HEAD"] * 4, "log -2", "log -3")
                                                      for a in (first, "rev-parse -q --verify HEAD")))]])

    def _ours(docs, records, sha, unread):
        with _docs_at(docs):
            text = _seen(build(records, sha, "2026-01-01", unread=unread))
        return re.findall(r"716|ADR-\d+|docs/adr/\d\S*|Enforced by", text), "What this page will not show" in text
    eq("backlog #1147: the page's own text holds no count of this repository, no decision record and no promise of a check",
       [_ours(0, [], "abc1234", []), _ours(2, [_rec("probe-doc")], "def5678", ["docs/superpowers/specs/2026-01-01-a.md"])], [([], True)] * 2)

    print(f"\n{cases - failures}/{cases} self-test cases passed")
    return 1 if failures else 0


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", type=page_chrome.home_path, help="the page to write (default: goals.html in the page root)")
    ap.add_argument("--print-out", action="store_true", help="print the page's path and build nothing")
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
        except SystemExit as e:     # a page root that is refused, in `served_root`'s words
            print(e, file=sys.stderr)
            return 1
        except Exception as e:      # noqa: BLE001 - a composer that is absent, will not load, or lacks served_root
            print(f"FAILED — the page root is not known: scripts/brief-compose.py did not give it ({e.__class__.__name__}: "
                  f"{' '.join(str(e).split())})", file=sys.stderr)
            return 1
    if args.print_out:
        print(out)
        return 0
    # Every `PR #N` this page renders links to GitHub (backlog #470); no GitHub remote -> plain text.
    page_markup.use_repo(page_markup.origin_repo(ROOT))

    # The generator stays an input for `publish_rows` only; the roots and depends come from the data file.
    gen = ROOT / "scripts" / "gen-backlog-page.py"
    threads = DOCS / "goal-threads.md"
    gone = [rel for rel in NEEDED if not (ROOT / rel).is_file()]
    if gone:
        print(f"CANNOT RUN — {', '.join(gone)} is missing. Treat this as NOT RUN.", file=sys.stderr)
        return 2
    try:
        data = load_roots_data(DATA)
    except RootsDataUnreadable as e:
        print(f"CANNOT RUN — {e}. Treat this as NOT RUN.", file=sys.stderr)
        return 2
    try:
        nodes = _check_anchors().read_tree(DOCS / "features.md")
    except _check_anchors().TreeUnreadable as e:
        print(f"CANNOT RUN — {e}. Treat this as NOT RUN.", file=sys.stderr)
        return 2

    sha = commit_words("rev-parse", "--short", "HEAD")
    stamp = commit_words("log", "-1", "--format=%as")

    # A `backlog #N` naming no row is marked text, not a link to nothing (backlog #470).
    import importlib.util
    spec = importlib.util.spec_from_file_location("_gbp_rows", gen)
    gbp = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(gbp)
    warn = gbp.publish_rows(ROOT)
    if warn:
        print(warn, file=sys.stderr)

    anchors = collect(DOCS, data, nodes, threads.read_text())
    # backlog #475: a node's card links the topic pages that declare it their subject. The reader's notes and the
    # unplaced sentences are `⚠` lines on stdout, the channel `explainer-serve._regenerate` collects.
    found, notes = page_markup.subject_pages(EXPLAINERS)
    for line in notes + attach_explainers(anchors, found):
        print(f"⚠ {line}")
    unread = unread_headers(DOCS)
    for rel in unread:
        print(f"header not read: {rel}")
    fragment = build(anchors, sha, stamp,
                     page_chrome.provenance(
                         _dt.datetime.now().strftime('%Y-%m-%d %H:%M'), ROOT), unread)
    # Every key left as TEXT by whichever path rendered it becomes a link (backlog #470).
    fragment = page_markup.link_html(fragment, page_markup.REPO)

    if args.fragment_only:
        page_chrome.assert_wired(fragment, "gen-goals-page.py")
        args.fragment_only.write_text(fragment)
        print(f"wrote fragment {args.fragment_only}")
        return 0

    # The Ask tray is lifted by brief-compose.py, never re-implemented here.
    page_chrome.assert_wired(fragment, "gen-goals-page.py")
    failed = write_page(fragment, out)
    if failed:
        print(f"FAILED — this build put no page at {out}: {failed}", file=sys.stderr)
        return 1

    spined = sum(1 for a in anchors if a["spine"])
    print(f"wrote {out}  ({len(anchors)} node cards, "
          f"{sum(len(a['docs']) for a in anchors)} docs, {spined} with a spine)")
    print("     http://127.0.0.1:7391/goals   (start: python3 scripts/explainer-serve.py)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
