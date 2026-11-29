#!/usr/bin/env python3
"""Is CI running on this branch with nobody watching it?

WHY THIS EXISTS (measured 2026-09-04, user-reported)
------------------------------------------------------
A background watcher that polls `gh pr checks` until a terminal state ALREADY EXISTS as a pattern,
and it works: armed once this session, it fired `CI resolved: verify:FAILURE` and caught a red that
would otherwise have been merged.

It was armed for ONE of three pushes.

    push 26698462  -> watcher armed   -> fired, caught the failure       ✅
    push cb4bfc7b  -> nothing watching                                   ❌
    push a62de138  -> nothing watching  -> the user had to ask           ❌

So the mechanism was never the problem. **Arming it was.** That is the same defect as
`check-plan-progress.py`, which sat dormant for weeks because nothing wrote its sentinel, and the
same defect as the banner/plan coupling that `check-banner-armed.py` warns about. Third instance of
one shape: a guard that works, unarmed.

THE SENTINEL IS SHA-SCOPED, AND THAT IS THE WHOLE DESIGN
---------------------------------------------------------
`.claude/ci-watching` records the commit being watched. A new push moves HEAD, so the sentinel no
longer matches and this warns again. An arming that silently covered every future push would
reproduce the exact bug — "armed once, believed covered forever" is what happened above.

WARN-ONLY, BY DECISION (user, 2026-09-04, option A). It never blocks. ⟳ backlog #756: the hook shows its WARN (3) to the human
as an exit-0 `systemMessage` warning, and any other non-zero as exit 1, Claude Code's non-blocking error; the stop
proceeds either way.

⚠ WHAT IT CANNOT DO, STATED RATHER THAN IMPLIED. A hook cannot create a harness background task, so
this cannot arm the watcher for you. It converts a silent gap into a visible one. That is strictly
less than closing it, and this docstring says so rather than letting a reader assume otherwise.

⚠ AND IT COSTS A NETWORK CALL, so it is bounded to the case that can actually be wrong: it exits
immediately, with no `gh` invocation at all, when the branch is the default branch or has no
upstream. Most turns end on such a branch and pay nothing.

Usage (the hook calls form 1):
    python3 scripts/check-ci-watched.py --decide
    python3 scripts/check-ci-watched.py --watching   # record that a watcher is armed for HEAD
    python3 scripts/check-ci-watched.py --clear
    python3 scripts/check-ci-watched.py --self-test  # 101 cases
Exit codes for --decide:  0 = nothing to say   3 = WARN   2 = CANNOT RUN   (1 = a crash)
"""
from __future__ import annotations

import argparse
import contextlib
import datetime as _dt
import io
import json
import os
import pathlib
import subprocess
import sys
import tempfile
import types              # self-test only: a stub arm directory for `_decide_with`
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(Path(__file__).resolve().parent))
import observer_log  # noqa: E402  — the ONE owner of the record grammar (backlog #166, #170)
import bounded_read  # noqa: E402  — the ONE reader of untrusted input (PR #440 r2)

def sentinel_for(common_dir: str | None, root: Path) -> Path:
    """-> where the armed-watcher record belongs, given `git rev-parse --git-common-dir`. PURE.

    ⛔ SPLIT OUT OF THE FETCH BECAUSE THE FETCH'S ANSWER IS NOT AVAILABLE WHERE THIS IS TESTED.
    The first version did the subprocess and the decision in one function, and asserted the
    property directly — which went RED inside the mutation harness, because the harness stages a
    COPY that is not a git repo, so `git rev-parse` fails there and the fallback is taken. A red
    control makes the whole file unmeasurable: `NOT MEASURED`, which is worse than having no case
    at all. This is the repo's own `separate-the-rule-from-the-fetch` — three ratchets once went
    eight days untestable for exactly this reason.

    `None` means git could not be reached; the per-worktree path is then the honest fallback,
    because a sentinel somewhere beats no sentinel.
    """
    if not common_dir:
        return root / ".claude/ci-watching.d"
    d = Path(common_dir)
    return (d if d.is_absolute() else (root / d).resolve()) / "ci-watching.d"


def _repo_sentinel() -> Path:
    """Where the armed-watcher record lives. ONE PER REPOSITORY, shared by every worktree.

    ⛔ IT USED TO BE `ROOT / ".claude/ci-watching"`, WHICH IS PER-WORKTREE, AND THAT MADE THE
    WARNING LIE. Measured 2026-10-07: a watcher was armed from a linked worktree (`--watching`
    recorded that worktree's HEAD), the Stop hook ran in the MAIN tree, read a DIFFERENT file,
    found it absent, and reported "NOTHING IS WATCHING" while a watcher was in fact streaming all
    eight CI jobs. The human had to point it out. A guard that cries wolf gets switched off
    (`docs/backlog.md` #56), so a false "nothing is watching" is expensive, not merely untidy.

    `git rev-parse --git-common-dir` resolves to the same place from the main tree and from every
    linked worktree, so one file there is shared by construction. It also sits outside any
    working tree, so it is not a tracked file and needs no `.gitignore` entry.

    ⚠ ITS OUTPUT IS NOT ALWAYS ABSOLUTE, and an earlier draft of this said it was — round 1
    Codex Low 5, which probed the cases: the main tree answers `.git` (relative), a linked
    worktree an absolute path, a bare repo `.`, and `GIT_COMMON_DIR` can make it `../a/.git`.
    `sentinel_for` resolves a relative answer against `root`, which is why the relative forms
    land in the right place; the claim that needed fixing was the DESCRIPTION, not the code.
    A moved, unrepaired worktree makes git exit 128 and takes the documented per-worktree
    fallback; `git worktree repair` restores sharing.

    ⛔ AND IT IS A DIRECTORY WITH ONE RECORD PER SHA, NOT A SINGLE SLOT — round 1 Claude HIGH.
    The first version of this fix put ONE file in the shared location, which turned "every
    worktree can see the record" into "every worktree overwrites the record". MEASURED on this
    repository, which has SEVEN live worktrees: arming in one tree destroyed another's record,
    and that tree's hook then printed *"CI is running on d5ff5192 and nothing is watching it ...
    a new push un-arms it BY DESIGN"* while its watcher was armed and streaming, with no push
    having happened. **That is the same false "nothing is watching" the whole change exists to
    remove, re-manufactured by the fix for it.** One file per sha makes the shared location a
    benefit instead: any tree can see any arm, and none can clobber another.

    ⚠ Not via `_run`: that is defined below this, and module import order is not a thing to be
    clever about. Falls back to the old per-worktree path if `git` cannot be reached at all — a
    sentinel somewhere beats no sentinel.
    """
    try:
        pr = subprocess.run(["git", "rev-parse", "--git-common-dir"],
                            cwd=ROOT, capture_output=True, text=True, timeout=10)
        common = pr.stdout.strip() if pr.returncode == 0 else None
    except (OSError, subprocess.SubprocessError):
        common = None
    return sentinel_for(common, ROOT)


# ⟳ backlog #382: computed on FIRST USE, never at import. Importing this module used to run
# `git rev-parse` (`_repo_sentinel`), and `check-fixture-git-isolation.py` now imports every script
# under an audit hook that refuses a process launch at import. A case may still rebind it.
SENTINEL: "Path | None" = None


def _sentinel() -> Path:
    """The sentinel directory, resolved once, on first use."""
    global SENTINEL
    if SENTINEL is None:
        SENTINEL = _repo_sentinel()
    return SENTINEL


# ⛔ THE EVIDENCE BASE, and the reason it is a FILE and not stderr. This guard warns on a
# Stop hook, where the wrapper shows stderr once and keeps nothing. MEASURED 2026-09-22: a
# PR was opened with CI unwatched, the failure this guard exists to catch, and the question
# "did it warn me?" could not be answered AT ALL — there was nowhere to look. Its sibling
# `check-banner-armed.py` was given a log for exactly this argument and now has a 76-entry
# history; this one had none, so its false-alarm rate is unmeasurable and the
# promote-to-blocking question is unanswerable.
WARN_LOG = ROOT / ".claude/ci-unwatched.log"
# How long `payload_from` will wait for a Stop payload that may never arrive. The hook writes and
# closes immediately, so this is slack for a slow pipe, not a poll interval — and the cost of it
# expiring is one log column, never a verdict.
PAYLOAD_WAIT = 2.0

# ⛔ backlog #756 r1 (X1/F1): THE WARNING CODE IS 3, NOT 1. Python exits 1 on ANY crash — a SyntaxError, a
# conflict marker, an ImportError, `sys.exit(1)` — so a warning on 1 could not be told from a broken observer.
# `block-idle-stop.sh` counts ONLY 3 (with output) as a warning; every 1 is a FAILURE there.
QUIET, WARN, CANNOT_RUN = 0, 3, 2

# States GitHub reports for a check that has not reached a verdict. Enumerated from the API's
# documented values rather than from the two this repo happened to emit — a state we do not
# recognise must not be silently read as "finished".
UNRESOLVED = {"PENDING", "QUEUED", "IN_PROGRESS", "WAITING", "REQUESTED", "ACTION_REQUIRED", "EXPECTED"}


# ── Pure core ─────────────────────────────────────────────────────────────────────────────────

RESOLVED_STATES = {"SUCCESS", "FAILURE", "CANCELLED", "SKIPPED", "NEUTRAL", "TIMED_OUT",
                   "STALE", "ERROR"}


# The values `row_is_readable` accepts. GitHub's GraphQL enums: CheckRun.status is CheckStatusState (REQUESTED,
# QUEUED, IN_PROGRESS, COMPLETED, WAITING, PENDING); StatusContext.state is StatusState (EXPECTED, ERROR, FAILURE,
# PENDING, SUCCESS). The state set is the WIDER union this file already resolves, so no value it reads today is
# refused.
KNOWN_STATUSES = {"COMPLETED"} | UNRESOLVED
KNOWN_STATES = UNRESOLVED | RESOLVED_STATES


def row_is_resolved(r: dict) -> bool:
    """-> has this one check reached a verdict? PURE.

    ⛔ TWO ROW SHAPES, AND READING ONLY ONE OF THEM COST A FALSE ALARM ON EVERY STOP.
    `statusCheckRollup` mixes two GraphQL types and they do not share a field:

        CheckRun      -> `status` ("QUEUED"|"IN_PROGRESS"|"COMPLETED") + `conclusion`,
                         and NO `state` KEY AT ALL
        StatusContext -> `state` ("PENDING"|"SUCCESS"|...), and no `status`

    The previous version keyed on `state` alone. MEASURED 2026-10-07 on PR #366 (merged, every
    check `COMPLETED`): 12 of 12 rows reported pending, on a commit whose CI had been green for
    hours, and the Stop hook said "CI IS RUNNING AND NOTHING IS WATCHING" on every single stop.

    ⚠ THE INTERMEDIATE VALUE IS `""`, NOT `"NONE"`, AND THREE DRAFTS OF THIS COMMENT GOT IT
    WRONG BEFORE A REVIEWER MEASURED IT (round 1, Codex Medium 1 then Claude Medium). The old
    expression was `str(r.get("state", "")).upper()`, and the live rows DO NOT CARRY THE KEY —
    measured across PRs 364, 366 and 367: `has_state: false` for 12 of 12 rows each time. So the
    default supplies `""`, which is in neither set, and the fail-closed fallback fires. A
    present-and-null `state` WOULD yield the string `"NONE"`, and that is the path the earlier
    drafts described — but no observed `gh` payload produces it.

    ⛔ AND THE WAY I GOT IT WRONG IS THE LESSON. My probe printed `{'state': None, ...}` because
    it did `r.get("state")` on a dict WITHOUT the key, and `.get` returns None for a missing key.
    The instrument manufactured the value whose mechanism I then wrote up in four places. Reading
    `has("state")` instead of `.get("state")` is the whole difference — `measure-the-population-
    the-code-actually-sees`, applied to a key's existence rather than a value.

    ⚠ AND THIS DISPATCHES ON WHICH FIELD CARRIES A VALUE, NOT ON KEY PRESENCE — Codex Medium 1.
    `r.get("status") is not None` cannot tell an absent key from a null one, so a row with
    `status: null` falls through to the `state` branch, and a (never-observed) row carrying BOTH
    a `COMPLETED` status and a `PENDING` state resolves on the status. Those are synthetic
    shapes, not payloads GitHub has been seen to emit; the precedence is status-then-state and
    it is written down here rather than left to be inferred.

    ⚠ THE FAIL-CLOSED INTENT IS KEPT AND IS WHY THE BUG LOOKED LIKE CAUTION. An unknown
    value, and a row carrying NEITHER field, still count as UNRESOLVED — a checker that reads
    a shape it was not designed for as "done" reports silence over exactly that case. What was
    wrong was not the caution; it was that `None` is not an unknown STATE, it is the absence of
    the field, and the row says so in `status` instead.
    """
    status = r.get("status")
    if status is not None:
        # A CheckRun. Only COMPLETED is a verdict; `conclusion` then says WHICH verdict, which
        # is not this function's question. An unrecognised status is NOT completed -> unresolved.
        return str(status).upper() == "COMPLETED"
    state = r.get("state")
    if state is not None:
        # A StatusContext. `state in UNRESOLVED` is DEFENSIVE, not decisive — the two sets are
        # disjoint so it always implies the second clause, and it earns its place by catching a
        # future edit that wrongly moves a pending state into RESOLVED_STATES.
        s = str(state).upper()
        return s not in UNRESOLVED and s in RESOLVED_STATES
    return False


def row_is_readable(r: object) -> bool:
    """-> does this row carry a status this guard can judge? PURE.

    ⛔ PR #440 round 1 X2: checking only that each row is an OBJECT let `[{}]` and `[{"state": []}]` through, and
    `row_is_resolved`'s fail-closed fallback then read them as UNRESOLVED — "CI is running" — over a shape that
    says nothing. Fail-closed is right for an unknown STATUS VALUE; it is wrong for a row with no status at all,
    which is blindness. Same precedence as `row_is_resolved`: a non-null `status` decides, else `state`. MEASURED
    2026-10-30 on PR #440: 16 of 16 rows were CheckRuns with a string `status` and a null `state`.

    ⛔ r2 X3: a STRING is not enough — `[{"status": ""}]` passed the type check, and the empty status then read as
    "CI is running" through the real CLI. The status must be NON-EMPTY and KNOWN (`KNOWN_STATUSES` for a CheckRun's
    `status`, `KNOWN_STATES` for a StatusContext's `state`, case-folded as `row_is_resolved` folds). ⚠ THIS MOVES
    ONE DOCUMENTED BEHAVIOUR: an unknown non-empty value used to reach `row_is_resolved`'s fail-closed fallback and
    WARN; it is CANNOT RUN now. That function's fallback is unchanged and still covered; `run_decide` simply no
    longer hands it a value nobody enumerated — a guard reading a vocabulary it does not know has not read the row.
    """
    if not isinstance(r, dict):
        return False
    status = r.get("status")
    if status is not None:
        return isinstance(status, str) and status.upper() in KNOWN_STATUSES
    state = r.get("state")
    return isinstance(state, str) and state.upper() in KNOWN_STATES


def unresolved_checks(rows: list[dict]) -> list[str]:
    """Names of checks that have not reached a verdict. PURE."""
    return [str(r.get("name", "?")) for r in rows if not row_is_resolved(r)]


def decide(head_sha: str | None, watching_sha: str | None,
           rows: list[dict] | None) -> tuple[int, str]:
    """-> (exit_code, message). PURE: every input is passed in."""
    if head_sha is None:
        return CANNOT_RUN, ("CANNOT RUN: could not read HEAD, so this check could not tell whether "
                            "CI is being watched. TREAT THIS AS NOT RUN.")
    if rows is None:
        return CANNOT_RUN, ("CANNOT RUN: could not read the PR's checks from GitHub. TREAT THIS AS "
                            "NOT RUN — do not read the absence of a warning as 'CI is green'.")

    pending = unresolved_checks(rows)
    if not pending:
        return QUIET, ""

    if watching_sha == head_sha:
        return QUIET, ""

    stale = (f"  (a watcher is armed for {watching_sha[:8]}, but HEAD is now {head_sha[:8]} — a new "
             f"push un-arms it BY DESIGN, so that one no longer covers this commit)\n"
             if watching_sha else "")

    # ⚠ THREE LINES — FOUR WHEN A STALE WATCHER IS EXPLAINED (round 1 Codex Low 5) —
    # AND THE INSTRUCTION IS MARKED AS THE ASSISTANT'S. This used to print an
    # eleven-line briefing — "arm a watcher", "run `--watching`" — onto a channel the HUMAN reads.
    # Asked 2026-10-07: *"these lines are not adding value to human. Are these for yourself?"*
    # They were. A hook's audience is whoever sees its output, and this one's output lands in the
    # transcript, so guidance addressed to the agent is clutter charged to the reader's attention.
    # The fact belongs there; the procedure does not. Cf. `a-gates-channel-can-be-weaker-than-the-gate`.
    return WARN, (
        f"⚠ CI is running on {head_sha[:8]} and nothing is watching it — "
        f"{len(pending)} pending: {', '.join(pending)}\n"
        f"{stale}"
        "   Nothing is blocked, but the result arrives with no notification — so the next\n"
        "   step is the agent's: arm a `gh pr checks` poll, then `--watching`.")


def warn_reason(watching_sha: str | None, head_sha: str) -> str:
    """Which of the TWO unwatched classes this is. PURE.

    ⛔ THE COLUMN EXISTS BECAUSE THERE ARE TWO, and a log that cannot express one of them reports
    it as never having fired. `check-banner-armed.py` bought that lesson: its log keyed on
    `(step, total)`, written only when a banner existed, so the banner-LESS class was unrecordable
    and its 76-entry history shows 0 of it. Same shape here — `stale` and `unwatched` are different
    events with different causes, and the promote-to-blocking question is answered per class or not
    at all.

      unwatched — nothing is armed for anything. The plain case.
      stale     — a watcher IS armed, for a DIFFERENT commit. A new push un-arms it by design, so
                  this is the "I armed one, then pushed again" shape, not neglect.
    """
    return "stale" if watching_sha and watching_sha != head_sha else "unwatched"


def log_line(reason: str, detail: str, when: str, session: str) -> str:
    """This guard's payload, over the SHARED record grammar. -> `v1⇥when⇥session⇥reason⇥detail`

    ⟳ **2026-09-23, backlog #166 + #170 — THE GRAMMAR MOVED OUT AND THIS IS NOW A THIN ADAPTER.**
    It used to build the record itself, alongside a private `_col` sanitiser. Both are gone;
    `observer_log` owns the separator rule, the `VERSION⇥when⇥session` prefix and the write.

    What this function still owns, and should: **which payload columns this guard emits, and in
    what order.** That is a per-guard decision and it does not belong in a shared module.

    ⛔ THE PREVIOUS DOCSTRING ARGUED FOR THE DUPLICATION AND WAS RIGHT AT THE TIME — *"matching the
    closest sibling is the cheapest thing that does not make the problem worse; CONSOLIDATING the
    three is a design question"*. The architecture review of 2026-09-22 answered that question, and
    measured what the duplication had already cost: the banner log's columns 3 and 4 **swapped
    meaning between generations of the same file** and nothing could observe it, because the family
    has four writers and zero readers (backlog #170).

    ⚠ **THE NAME `log_line` STILL COLLIDES ACROSS THREE FILES, AND THAT IS NOW SHARED IDENTITY
    RATHER THAN A DUPLICATE MECHANISM** — the same category as `decide`, which five guards define
    and nobody considers a defect. The implementations no longer diverge because there is only one.
    When backlog #167's adapter flags this stem, that is the `ALLOWED` entry to write.
    """
    return observer_log.record(session, reason, detail, when=when)


def render_sentinel(sha: str, when: str) -> str:
    return f"sha: {sha}\narmed: {when}\nby: scripts/check-ci-watched.py --watching\n"


def relevant_arm(names: "list[str]", head: str | None) -> str | None:
    """-> which armed sha `decide` should be told about. PURE. `names` is newest-first.

    HEAD if HEAD is armed — that is the quiet case. Otherwise the NEWEST OTHER arm, so the
    "a watcher is armed for X, but HEAD is now Y" explanation still has an X to name; `decide`
    and every mutation entry that anchors on `watching_sha` are untouched by the move to
    per-sha records because of this. None when nothing is armed.
    """
    if head and head in names:
        return head
    return names[0] if names else None


def parse_sentinel(text: str) -> str | None:
    """The watched sha, or None. Tolerates the human-readable extra keys."""
    for line in text.splitlines():
        if ":" in line:
            k, v = line.split(":", 1)
            if k.strip() == "sha" and v.strip():
                return v.strip()
    return None


# ── I/O shell ─────────────────────────────────────────────────────────────────────────────────

def _run(args: list[str], timeout: int = 20) -> str | None:
    try:
        p = subprocess.run(args, cwd=ROOT, capture_output=True, text=True, timeout=timeout)
    except (OSError, subprocess.SubprocessError):
        return None
    return p.stdout.strip() if p.returncode == 0 else None


# What `gh pr view` says on stderr when the branch simply has no PR yet. MEASURED 2026-09-22 on a
# pushed branch with no PR open: returncode 1, stdout empty, stderr
# `no pull requests found for branch "banner-work-without-banner"`.
_NO_PR = "no pull requests found for branch"


def _pr_checks_raw() -> tuple[str | None, bool]:
    """-> (stdout or None, no_pr_exists).

    ⛔ THIS EXISTS BECAUSE `_run` COLLAPSES TWO DIFFERENT ANSWERS INTO `None`, and the difference
    is the entire verdict. "There is no PR for this branch" is *nothing to watch* — QUIET. "A PR
    exists and GitHub could not be read" is *cannot run* — loud, and never to be read as green.
    `gh` exits 1 for both, so `_run`'s `returncode == 0` test maps them to the same value and the
    loud one wins.

    ⭐ THE CODE ALREADY BELIEVED IT HANDLED THIS, WHICH IS WHY IT WENT UNNOTICED. `run_decide` has
    a branch for `raw in ("", "null")` commented *"an open PR with no checks, or no PR — nothing
    to watch either way"*. `gh pr view` does not return empty output when there is no PR; it FAILS.
    So that branch is unreachable for the no-PR case and the real signal lands in CANNOT RUN — the
    recorded *proving a negative by interception*: what `gh` would do was reasoned about, not run.

    **The measured cost**: the observer reported CANNOT RUN on EVERY stop of EVERY branch between
    its first push and its PR being opened — most of a slice's life — and the wrapper surfaces that
    as a hook error. `docs/backlog.md` #56's verdict is what happens next: a gate that cries wolf
    gets switched off, and this one is the only thing watching for unwatched CI.
    """
    try:
        p = subprocess.run(["gh", "pr", "view", "--json", "statusCheckRollup",
                            "--jq", ".statusCheckRollup"],
                           cwd=ROOT, capture_output=True, text=True, timeout=25)
    except (OSError, subprocess.SubprocessError):
        return None, False
    if p.returncode == 0:
        return p.stdout.strip(), False
    # ⚠ Keyed on gh's own sentence. If gh rewords it, this stops matching and the case falls back
    # to CANNOT RUN — noisy, not silent, which is the direction this guard must fail in.
    return None, _NO_PR in (p.stderr or "")


def _skip_reason() -> str | None:
    """Why this branch needs no network call at all. Keeps the common turn free."""
    branch = _run(["git", "branch", "--show-current"])
    if not branch:
        return "detached HEAD or no branch"
    default = _run(["git", "symbolic-ref", "--short", "refs/remotes/origin/HEAD"]) or "origin/master"
    if branch == default.split("/")[-1]:
        return f"on the default branch ({branch})"
    if _run(["git", "rev-parse", "--abbrev-ref", f"{branch}@{{upstream}}"]) is None:
        return f"branch {branch} has no upstream — nothing was pushed"
    return None


def payload_from(stream, wait: "float | None" = None) -> str:
    """The Stop payload on `stream`, or "" when there is nothing safely readable. PURE-ish.

    ⛔ THIS IS A FUNCTION BECAUSE THE LINE IT REPLACES COULD NOT BE TESTED, and the file says so
    eighty lines up: *"THE RULE ABOVE WAS COVERED AND THE CALL SITE WAS NOT"*. That comment was
    added by an earlier round about this very file, and the commit that added the payload read put
    a new untestable call site directly beneath it. MEASURED (r1 Medium 2): `run_decide("")` and
    the inverted `isatty()` guard BOTH survived at 42/42, and either one silently returns the
    behaviour the change exists to remove — a session column that is `-` forever.

    Three ways there is nothing to read, and all three used to be a crash or a hang:
      * `stream is None` — stdin CLOSED (`--decide 0<&-`). Before the payload read this file never
        touched stdin, so `0<&-` was harmless; it then raised AttributeError and exited 1, which is
        this file's own WARN, making a crash indistinguishable from a legitimate warning (r1 Low 5).
      * a TTY — an interactive run, where reading would block on a human.
      * a non-tty stream that never closes — a wrapper or harness holding the pipe open. `read()`
        blocks until EOF, so `--decide`, documented at the top as a bare command, hangs (r1 Low 6).
        The hook's `printf … | python3` closes, which is why this never fired in production.
    ⟳ PR #440 r2: each of the three is now a refusal of `bounded_read.read_stream`, which also bounds the BYTES.
    """
    # ⛔ PR #440 r2: THE READ ITSELF IS `bounded_read.read_stream`'s — bounded in BYTES as well as time, the same
    # reader the three transcript guards use for this payload. What stays here is this guard's rule for what an
    # unreadable payload costs: the session COLUMN, never the verdict.
    data, _why = bounded_read.read_stream(stream, wait=PAYLOAD_WAIT if wait is None else wait)
    return "" if data is None else data.decode("utf-8", "replace")


def arms_newest_first(sentinel: pathlib.Path) -> list[pathlib.Path]:
    """The arm records, newest first. ⛔ backlog #253: another worktree's `--clear` can remove a record
    BETWEEN the listing and its `stat()`, which raised FileNotFoundError out of the hook; a record that
    vanished mid-listing is simply not an arm any more, so it is skipped."""
    stamped = []
    try:
        listing = list(sentinel.iterdir())
    except (FileNotFoundError, NotADirectoryError):
        return []                        # the whole directory went (or is not one): no arms (r1 Codex)
    for q in listing:
        try:
            if q.is_file():
                stamped.append((q.stat().st_mtime, q))
        except FileNotFoundError:
            continue
    return [q for _, q in sorted(stamped, key=lambda s: s[0], reverse=True)]


def run_decide(payload: str = "") -> int:
    """`payload` is the Stop hook's JSON, piped in by `block-idle-stop.sh:149`.

    ⚠ IT WAS ALWAYS PIPED AND NEVER READ. The hook has always run
    `printf '%s' "$INPUT" | python3 …/check-ci-watched.py --decide`, so `session_id` has been
    available on stdin since this guard shipped and nothing consumed it. It matters now because a
    log with a session column that is always `-` is a column that cannot vary — the data-level
    form of a case that cannot fail — and the whole point of the log is to make its entries
    attributable to a session someone can go back and read.
    ⚠ DEFAULTS TO EMPTY so every existing caller, and the self-test, keep working without stdin.
    """
    # ⛔ PR #440 r2 X2: parsed by `bounded_read.parse_json`, whose every exception is a refusal. The hand-kept union
    # this replaces had already lost one member once — r1 Medium 3 measured `"[" * 200000 + "]" * 200000` exiting 1
    # with RecursionError — and a list of exceptions is a list someone must remember to extend.
    obj, why = bounded_read.parse_json(payload) if payload.strip() else ({}, "")
    # an unreadable payload costs the column, never the verdict
    session = str(obj.get("session_id", "")) if not why and isinstance(obj, dict) else ""
    reason = _skip_reason()
    if reason is not None:
        return QUIET

    head = _run(["git", "rev-parse", "HEAD"])
    raw, no_pr = _pr_checks_raw()
    if no_pr:
        # Nothing to watch, and nothing to say. The branch is pushed but has no PR, so there is no
        # CI to be unwatched — the state this observer exists for cannot arise yet.
        return QUIET
    rows: list[dict] | None
    if raw is None:
        rows = None
    elif raw in ("", "null"):
        rows = []          # an open PR with no checks, or no PR — nothing to watch either way
    else:
        # ⛔ PR #440 r2 X2: `bounded_read.parse_json` — a 200,000-deep answer raised RecursionError past the old
        # `except ValueError`. A failed parse is None, which is not a list, so it is CANNOT RUN below.
        parsed, _why = bounded_read.parse_json(raw)
        # ⛔ backlog #357(5): a row that is not an object (`[123]`) raised AttributeError in `decide`, and a
        # non-list answer read as "no checks". Neither is a shape this guard can judge: CANNOT RUN. ⛔ PR #440
        # r1 X2, r2 X3: nor is an object with no KNOWN status — `row_is_readable`.
        rows = parsed if isinstance(parsed, list) and all(row_is_readable(r) for r in parsed) else None

    watching = None
    sentinel = _sentinel()
    try:
        if sentinel.is_dir():
            # newest first, so `relevant_arm` can name the most recent OTHER arm when HEAD is not one
            watching = relevant_arm([q.name for q in arms_newest_first(sentinel)], head)
    except OSError as exc:
        # ⛔ backlog #357(4): an arm directory that cannot be listed (permission denied) raised out of the Stop hook
        # before any verdict. Whether something is watching is then UNKNOWN — CANNOT RUN, never "nothing watches".
        print(f"CANNOT RUN: the CI-watch arm directory could not be read ({exc}), so this check could not tell "
              "whether CI is being watched. TREAT THIS AS NOT RUN.", file=sys.stderr)
        return CANNOT_RUN

    code, message = decide(head, watching, rows)
    if code == WARN:
        # ⚠ RECORDED ONLY ON A REAL WARNING, never on QUIET. A log that also records the quiet
        # turns cannot answer "how often did this speak", which is the one question it is for.
        when = observer_log.now()
        watching_sha = watching if isinstance(watching, str) else None
        # ⚠ THE ARMED SHA IS IN THE ROW, not just HEAD (r1 Low 8). Without it a `stale` entry
        # cannot say WHICH commit was armed, so one-push-stale and ten-pushes-stale are the same
        # record — and the column exists to make the stale class measurable, not merely countable.
        # ⚠ `rows or []` AND `head or '?'` ARE UNREACHABLE HERE AND ARE KEPT ANYWAY, said out
        # loud rather than left for the next reader to work out (r1 Low 9 — this file's own
        # convention, borrowed from `check-banner-armed.py`, is that an unreachable expression
        # declares itself). `decide` returns CANNOT_RUN when `head_sha is None` or `rows is None`,
        # so WARN implies both are present and neither fallback can fire. They stay because the
        # alternative is a TypeError raised INSIDE a Stop hook, which surfaces as a broken guard
        # rather than as a missing detail. They are crash barriers, not branches; no case asserts
        # them. ⚠ `if watching_sha` one line down IS a real branch — it is the stale/unwatched
        # distinction — and is asserted at two distinct inputs.
        armed = f" (armed {watching_sha[:8]})" if watching_sha else ""
        detail = f"{len(unresolved_checks(rows or []))} unresolved on {(head or '?')[:8]}{armed}"
        try:
            # ⟳ r2 H3: THIS USED TO HAND-ROLL ITS OWN `mkdir` + `open("a", encoding="utf-8")`,
            # arguing — correctly, for the API it had — that `observer_log.append` returns a bool
            # and swallows the exception this caller puts `{e}` into below. The module now owns a
            # raising write, so the argument is gone and so is the duplication: the shared module
            # owns the GRAMMAR (`log_line` -> `record`) **and** the WRITE (`encoding=`, `mkdir`).
            observer_log.append_or_raise(
                WARN_LOG, log_line(warn_reason(watching_sha, head or ""), detail, when, session))
        except OSError as e:
            # ⛔ NOT SWALLOWED. The log IS the justification for warn-only mode, so losing it is
            # part of the warning rather than a detail — the same choice `check-banner-armed.py`
            # makes, and for the same reason. Still non-blocking, still exit WARN.
            message += (f"\n\n   ⚠ AND THE LOG COULD NOT BE WRITTEN ({e}) — the false-alarm "
                        f"rate is not being recorded.")
    if message:
        print(message, file=sys.stderr)
    return code


def run_watching() -> int:
    head = _run(["git", "rev-parse", "HEAD"])
    if not head:
        print("CANNOT RUN: could not read HEAD.", file=sys.stderr)
        return CANNOT_RUN
    now = observer_log.now()
    sentinel = _sentinel()
    sentinel.mkdir(parents=True, exist_ok=True)
    # ⛔ PER-SHA, so arming here cannot un-arm another worktree — round 1 Claude HIGH.
    (sentinel / head).write_text(render_sentinel(head, now))
    print(f"recorded: a watcher is armed for {head[:8]}. A new push un-arms it by design.")
    return QUIET


# ── Self-test ─────────────────────────────────────────────────────────────────────────────────

def _self_test() -> int:
    """The suite, inside `fixture_git.isolated()`: every `--self-test` runs isolated (backlog #382)."""
    import fixture_git
    with fixture_git.isolated():
        return _self_test_body()


def _self_test_body() -> int:
    cases: list[tuple[str, bool]] = []

    def safe(predicate) -> bool:
        """Evaluate a predicate so a RAISE is a FAILED CASE, not an aborted run.

        ⚠ WITHOUT THIS A KILL AND A CRASH ARE INDISTINGUISHABLE, and the crash is worse because it
        also hides every case after it. MEASURED while folding r1: three manifest entries whose
        mutations make a case RAISE were reported as SURVIVORS — the suite died before printing a
        single `[FAIL]` line, so the harness saw no red case to attribute. The sibling
        `check-banner-armed.py` carries the same helper for the same reason.
        """
        try:
            return bool(predicate())
        except Exception:
            return False

    def case(name: str, ok: bool) -> None:
        cases.append((name, ok))
        print(f"  PASS  {name}" if ok else f"  [FAIL] {name}: got {ok!r} want {True!r}")

    # ⟳ backlog #382: importing this module must launch nothing, so the sentinel is resolved on FIRST USE.
    case("SENTINEL is not resolved at import (it is still None when the suite starts)", SENTINEL is None)
    _calls: list[int] = []
    _g = globals()
    _real_resolver = _g["_repo_sentinel"]
    _g["_repo_sentinel"] = lambda: (_calls.append(1), pathlib.Path("/nowhere/ci-watching.d"))[1]
    try:
        _first, _second = _sentinel(), _sentinel()
    finally:
        _g["_repo_sentinel"], _g["SENTINEL"] = _real_resolver, None
    case("...it is resolved once, on first use, and the second use reads the cached value",
         (_first == _second == pathlib.Path("/nowhere/ci-watching.d"), _calls) == (True, [1]))
    SHA = "a62de1380000000000000000000000000000000f"
    OLD = "266984620000000000000000000000000000000f"
    PEND = [{"name": "verify", "state": "PENDING"}]
    DONE = [{"name": "verify", "state": "SUCCESS"}]

    # ── the rule ───────────────────────────────────────────────────────────────────────────
    case("pending + nothing armed -> WARN", decide(SHA, None, PEND)[0] == WARN)
    case("pending + armed for THIS sha -> quiet", decide(SHA, SHA, PEND)[0] == QUIET)
    case("⭐ pending + armed for an OLDER sha -> WARN (the exact bug: a new push un-arms it)",
         decide(SHA, OLD, PEND)[0] == WARN)
    case("...and the message SAYS the old watcher no longer covers this commit",
         "un-arms it BY DESIGN" in decide(SHA, OLD, PEND)[1])
    case("resolved checks -> quiet even with nothing armed",
         decide(SHA, None, DONE)[0] == QUIET)
    case("no checks at all -> quiet", decide(SHA, None, [])[0] == QUIET)
    case("the warning names the unresolved check", "verify" in decide(SHA, None, PEND)[1])
    case("the warning says plainly that nothing is blocked",
         "Nothing is blocked" in decide(SHA, None, PEND)[1])

    # ── the TWO ROW SHAPES — the false alarm that fired on every stop ─────────────────
    # ⛔ THE REGRESSION CASE, with the EXACT payload `gh` returned. Reading `state` alone turned
    # `None` into the string "NONE", which is in neither set, so the fail-closed fallback counted
    # all 12 finished checks as pending. Measured on PR #366, merged and green for hours.
    # ⛔ THE LIVE SHAPE OMITS `state` ENTIRELY — measured across PRs 364/366/367, `has("state")`
    # false for 12 of 12 rows each. An earlier version of these fixtures set `"state": None` and a
    # comment called them "the EXACT payload `gh` returned"; they were not, and the suite then had
    # no case for the shape GitHub actually sends. Both are cased now: LIVE first, the
    # present-and-null variant kept as an explicitly SYNTHETIC defensive case.
    RUN_OK = {"name": "verify", "status": "COMPLETED",
              "conclusion": "SUCCESS", "__typename": "CheckRun"}
    RUN_OK_NULLSTATE = {"name": "verify", "state": None, "status": "COMPLETED",
                        "conclusion": "SUCCESS", "__typename": "CheckRun"}
    RUN_SKIP = {"name": "prod-drift", "status": "COMPLETED",
                "conclusion": "SKIPPED", "__typename": "CheckRun"}
    RUN_BUSY = {"name": "mutation-sweep (1)", "status": "IN_PROGRESS",
                "conclusion": None, "__typename": "CheckRun"}
    RUN_QUEUED = {"name": "mutation-sweep (2)", "status": "QUEUED",
                  "conclusion": None, "__typename": "CheckRun"}

    case("⭐ a COMPLETED CheckRun is RESOLVED — the LIVE shape, with no `state` key at all",
         safe(lambda: unresolved_checks([RUN_OK]) == []))
    case("...and so is the SYNTHETIC present-and-null variant, which `gh` has not been seen to send",
         safe(lambda: unresolved_checks([RUN_OK_NULLSTATE]) == []))
    case("...and a COMPLETED/SKIPPED one too — skipped is a verdict, not a wait",
         safe(lambda: unresolved_checks([RUN_SKIP]) == []))
    case("⭐ twelve finished CheckRuns and nothing armed -> QUIET, not a warning",
         safe(lambda: decide(SHA, None, [dict(RUN_OK, name=f"c{i}") for i in range(12)])[0]
              == QUIET))
    case("an IN_PROGRESS CheckRun is UNRESOLVED",
         safe(lambda: unresolved_checks([RUN_BUSY]) == ["mutation-sweep (1)"]))
    case("...and a QUEUED one is too",
         safe(lambda: unresolved_checks([RUN_QUEUED]) == ["mutation-sweep (2)"]))
    case("...and only the unfinished one is NAMED, beside finished siblings",
         safe(lambda: unresolved_checks([RUN_OK, RUN_BUSY, RUN_SKIP])
              == ["mutation-sweep (1)"]))
    case("an UNRECOGNISED status is UNRESOLVED — the fail-closed intent is kept",
         safe(lambda: unresolved_checks([dict(RUN_OK, status="TELEPORTING")])
              == ["verify"]))
    # ⚠ THE OLDER SHAPE MUST KEEP WORKING, and the two paths are chosen by which field is
    # PRESENT — so a StatusContext (no `status` key at all) still goes down the `state` branch.
    case("a StatusContext PENDING row is still UNRESOLVED",
         safe(lambda: unresolved_checks([{"name": "legacy", "state": "PENDING"}]) == ["legacy"]))
    case("...and a StatusContext SUCCESS row is still RESOLVED",
         safe(lambda: unresolved_checks([{"name": "legacy", "state": "SUCCESS"}]) == []))
    case("a row carrying NEITHER field is UNRESOLVED, because the shape is unknown",
         safe(lambda: unresolved_checks([{"name": "shapeless"}]) == ["shapeless"]))
    case("the warning explains the CONSEQUENCE of ending the turn",
         "no notification" in decide(SHA, None, PEND)[1])

    # ⚠ AGAINST THE PURE RULE, NOT THE LIVE REPO — the first draft of this case called
    # `_repo_sentinel()` and went red inside the mutation harness, whose staged copy is not a git
    # repo. Three inputs, because the ABSOLUTE and RELATIVE branches are different clauses and a
    # single fixture cannot tell a function that reads `common_dir` from one that ignores it.
    # ⛔ Deliberately NOT asserting ".claude" is absent from the path — this session's own
    # worktrees live under `~/.claude-tmp/`, so that test would pass for the wrong reason.
    # ⚠ TWO DISTINCT ROOTS, AND `check-fixture-variation` REFUSED THE FIRST DRAFT FOR PASSING
    # ONE. Four call sites all handed it `_R`, so no case could tell a clause that READS `root`
    # from one that hardcodes a path — the same defect shape as PR #364's round-5 High, which was
    # one argument witnessed and its sibling ignored. Both root-reading branches are now exercised
    # at both roots.
    # ── relevant_arm: per-sha records, so worktrees cannot clobber each other ────────
    # ⛔ THE REGRESSION THIS PINS WAS INTRODUCED BY THE FIX FOR THE BUG ABOVE. One shared file
    # meant arming in worktree B destroyed A's record, and A then warned "nothing is watching"
    # with its watcher armed — measured across this repo's SEVEN live worktrees. Per-sha records
    # make the shared location safe. ⚠ TWO DISTINCT name lists AND two distinct heads, so neither
    # parameter can be mistaken for a constant.
    _A, _B, _C = "a" * 40, "b" * 40, "c" * 40
    case("⭐ a tree whose HEAD is armed sees ITS OWN arm, not another tree's",
         safe(lambda: relevant_arm([_B, _A], _A) == _A))
    case("...and the OTHER tree sees its own, from the same record set",
         safe(lambda: relevant_arm([_B, _A], _B) == _B))
    case("...while a head that is NOT armed is told the NEWEST other arm, so `decide` can name it",
         safe(lambda: relevant_arm([_B, _A], _C) == _B))
    case("...and a DIFFERENT newest-first order yields a different answer, so the list is READ",
         safe(lambda: relevant_arm([_A, _B], _C) == _A))
    case("nothing armed is None, which is the unwatched case",
         safe(lambda: relevant_arm([], _A) is None))
    case("...and so is an empty record set with no head at all",
         safe(lambda: relevant_arm([], None) is None))

    _R = Path("/repo")
    _R2 = Path("/elsewhere/checkout")
    case("⭐ an ABSOLUTE common git dir puts the sentinel there, so every worktree shares one",
         safe(lambda: sentinel_for("/main/.git", _R) == Path("/main/.git/ci-watching.d")))
    case("...and the root is IGNORED when the answer is absolute, which is the whole point",
         safe(lambda: sentinel_for("/main/.git", _R2) == Path("/main/.git/ci-watching.d")))
    case("...a RELATIVE one resolves against the root, not the cwd",
         safe(lambda: sentinel_for(".git", _R) == (_R / ".git").resolve() / "ci-watching.d"))
    case("...and against a DIFFERENT root it lands somewhere else, so `root` is READ",
         safe(lambda: sentinel_for(".git", _R2) == (_R2 / ".git").resolve() / "ci-watching.d"))
    case("...while git being unreachable falls back to the per-worktree path, documented as such",
         safe(lambda: sentinel_for(None, _R) == _R / ".claude/ci-watching.d"))
    case("...and an EMPTY answer is treated as unreachable, not as the repo root",
         safe(lambda: sentinel_for("", _R2) == _R2 / ".claude/ci-watching.d"))

    # ── fails closed ───────────────────────────────────────────────────────────────────────
    code, msg = decide(SHA, None, None)
    case("unreadable checks -> CANNOT RUN, not a quiet pass", code == CANNOT_RUN)
    case("...and it refuses to be read as 'CI is green'", "do not read the absence" in msg)
    case("unreadable HEAD -> CANNOT RUN", decide(None, None, PEND)[0] == CANNOT_RUN)

    # ── no PR is NOT "cannot run" (2026-09-22) ─────────────────────────────────────────────
    # ⛔ THE POINT OF THESE CASES IS THE SEPARATION, so each asserts the OTHER side too. Before
    # this, `_run` mapped both gh failures to None and CANNOT RUN fired on every stop of every
    # branch between its first push and its PR opening. The risk in fixing it is the opposite
    # error — swallowing a real "GitHub unreachable" — so the pair is tested, never one alone.
    class _P:                      # a stand-in for subprocess.CompletedProcess
        def __init__(self, rc, out="", err=""):
            self.returncode, self.stdout, self.stderr = rc, out, err

    def _with(proc):
        """Run `_pr_checks_raw` against a fixed subprocess result."""
        real = globals()["subprocess"].run
        globals()["subprocess"].run = lambda *a, **k: proc
        try:
            return _pr_checks_raw()
        finally:
            globals()["subprocess"].run = real

    case("gh reporting NO PR is not-a-subject, not a failure — (None, True)",
         _with(_P(1, "", 'no pull requests found for branch "feat/x"')) == (None, True))
    case("...while ANY OTHER gh failure stays CANNOT RUN territory — (None, False)",
         _with(_P(1, "", "HTTP 502: Bad gateway")) == (None, False))
    case("...and an EMPTY stderr on failure is not read as 'no PR'",
         _with(_P(1, "", "")) == (None, False))
    case("a successful call returns its stdout and claims no-PR for nothing",
         _with(_P(0, '[{"name":"verify","state":"PENDING"}]')) ==
         ('[{"name":"verify","state":"PENDING"}]', False))
    case("⚠ the no-PR sentence is gh's OWN wording, so a reword falls back to CANNOT RUN "
         "(noisy) rather than to silence",
         _with(_P(1, "", "no pull request found for branch")) == (None, False))
    # ⛔ THE CRASH DIRECTION — `gh` MISSING, HUNG OR DYING MUST BE LOUD (code review r2, Medium 1).
    # `except (OSError, subprocess.SubprocessError): return None, False` had no case at all, so
    # flipping that `False` to `True` turned "gh is not installed", "gh timed out" and "gh crashed"
    # into SILENCE, and the suite stayed at 28/28. The docstring above promises the opposite in so
    # many words — *"noisy, not silent, which is the direction this guard must fail in"* — and a
    # promise in a docstring that no case reads is the shape this repo calls an undefended claim.
    def _raising(exc):
        """`_pr_checks_raw` when `subprocess.run` itself blows up, rather than exiting non-zero."""
        real = globals()["subprocess"].run
        def _boom(*_a, **_k):
            raise exc
        globals()["subprocess"].run = _boom
        try:
            return _pr_checks_raw()
        finally:
            globals()["subprocess"].run = real
    case("gh MISSING is CANNOT RUN territory, never 'no PR' — a crash must not read as silence",
         _raising(FileNotFoundError("gh")) == (None, False))
    # ⚠ TWO DISTINCT EXCEPTIONS, because the handler catches a UNION and one member is enough to
    # satisfy a single-input case while the other is silently dropped from the tuple.
    case("...and so is gh TIMING OUT, which is the other half of the caught union",
         _raising(subprocess.TimeoutExpired(cmd=["gh"], timeout=25)) == (None, False))

    # ── r2 Medium 1: run_decide's WIRING, which no case reached ───────────────────────────────
    # ⛔ THE RULE ABOVE WAS COVERED AND THE CALL SITE WAS NOT, which is this repo's recorded
    # *unit coverage does not compose — mutate the CALL SITE*. Measured on a staged copy, all three
    # of these survived at 28/28:
    #     `if no_pr:`              -> `if False:`   the every-stop CANNOT RUN returns, unnoticed
    #     `raw, no_pr = …`         -> `no_pr = True` the observer goes silent on EVERY branch
    #     the crash handler's fail direction        (covered by the two cases above)
    # The manifest reached none of them: both entries `5018606b` added target the return expression
    # INSIDE `_pr_checks_raw`. So round 1's 890/890-killed is true and says nothing about these —
    # a sweep measures the manifest, not the code.
    def _decide_with(raw, no_pr, skip=None):
        """Drive `run_decide` end to end with the network boundary and the skip check stubbed."""
        # ⛔ PR #440 r1 X3: HEAD and the arm directory are PINNED. Unpinned, a tree without git metadata gave an
        # unreadable HEAD, and that CANNOT RUN masked the checks refusal the second case names — measured, the
        # mutant `rows = []` for an unreadable answer survived 92/92.
        g = globals()
        keep = {k: g[k] for k in ("_pr_checks_raw", "_skip_reason", "_run", "_sentinel")}
        g["_pr_checks_raw"] = lambda: (raw, no_pr)
        g["_skip_reason"] = lambda: skip
        g["_run"] = lambda *a, **k: "cafef00dcafef00d"
        g["_sentinel"] = lambda: types.SimpleNamespace(is_dir=lambda: False)
        try:
            with contextlib.redirect_stderr(io.StringIO()):
                return run_decide()
        finally:
            g.update(keep)
    case("run_decide is QUIET when there is no PR — the branch is pushed, so there is no CI to be "
         "unwatched, and this is the every-stop CANNOT RUN the change exists to remove",
         _decide_with(None, True) == QUIET)
    # ⚠ THE CONTRASTING INPUT IS WHAT MAKES THE ONE ABOVE MEAN ANYTHING. `no_pr=True -> QUIET`
    # alone is satisfied by a `run_decide` that returns QUIET unconditionally, which is exactly
    # what the second surviving mutation produced.
    case("...and NOT quiet on the same shaped input with no_pr FALSE — an unreadable PR is "
         "CANNOT RUN, so the verdict tracks the flag rather than being QUIET either way",
         _decide_with(None, False) == CANNOT_RUN)

    # ── backlog #357(4)(5): a malformed check row, or an unreadable arm directory, is CANNOT RUN ─────────────
    def _decide_on(raw, sentinel=None):
        """Drive `run_decide` with HEAD, the checks and (optionally) the arm directory stubbed. A crash is a VALUE."""
        g = globals()
        keep = {k: g[k] for k in ("_pr_checks_raw", "_skip_reason", "_run", "_sentinel")}
        g["_pr_checks_raw"] = lambda: (raw, False)
        g["_skip_reason"] = lambda: None
        g["_run"] = lambda *a, **k: "cafef00dcafef00d"
        if sentinel is not None:
            g["_sentinel"] = lambda: sentinel
        try:
            with contextlib.redirect_stderr(io.StringIO()):
                return run_decide()
        except Exception as exc:                       # noqa: BLE001 — a crash is a NAMED red, not a dead suite
            return f"RAISED {type(exc).__name__}"
        finally:
            g.update(keep)

    class _DeniedDir:
        """An arm directory that exists and cannot be listed — `iterdir()` raises PermissionError."""
        def is_dir(self):
            return True

        def iterdir(self):
            raise PermissionError(13, "Permission denied", "ci-watching.d")
    class _NoDir:
        """No arm directory at all — nothing is watching."""
        def is_dir(self):
            return False
    case("⭐ backlog #357(5): a check row that is not an object ([123]) is CANNOT RUN, never an AttributeError",
         _decide_on("[123]") == CANNOT_RUN)
    case("...and a checks answer that is JSON but not a list ({}) is CANNOT RUN too, never read as 'no checks'",
         _decide_on("{}") == CANNOT_RUN)
    # ⛔ PR #440 r1 M1: a ONE-element list cannot tell `all` from `any` — a valid row BESIDE a non-object must refuse.
    case("⭐ r1 M1: a valid row beside a non-object ([row, 5]) is CANNOT RUN — every row must be an object, not one",
         _decide_on(json.dumps([{"name": "v", "state": "PENDING"}, 5]), _NoDir()) == CANNOT_RUN)
    # ⛔ PR #440 r1 M2-class: `{}` alone pinned only the dict member of "not a list".
    case("⭐ r1: true, 1 and \"s\" — every non-list checks answer, not only an object — are CANNOT RUN",
         [_decide_on(r, _NoDir()) for r in ("true", "1", '"s"')] == [CANNOT_RUN] * 3)
    # ⛔ PR #440 r1 X2: an OBJECT carrying no readable status (`{}`, `{"state": []}`) read as "CI is running".
    case("⭐ r1 X2: an object row with no string status or state ([{}], [{\"state\": []}], [{\"status\": 1}]) is "
         "CANNOT RUN, never 'CI is running'",
         [_decide_on(r, _NoDir()) for r in ("[{}]", '[{"state": []}]', '[{"status": 1}]')] == [CANNOT_RUN] * 3)
    # ⛔ PR #440 r2 X3: a STRING status is not a readable one. `""` passed the type check and read as "CI is running".
    case("⭐ r2 X3: an EMPTY status or state ([{\"status\": \"\"}], [{\"state\": \"\"}]) is CANNOT RUN, never 'CI is running'",
         [_decide_on(r, _NoDir()) for r in ('[{"name": "v", "status": ""}]', '[{"name": "v", "state": ""}]')]
         == [CANNOT_RUN] * 2)
    case("...and so is an UNKNOWN non-empty value, in either field — a vocabulary nobody enumerated is not read",
         [_decide_on(r, _NoDir()) for r in ('[{"name": "v", "status": "BOGUS"}]', '[{"name": "v", "state": "BOGUS"}]')]
         == [CANNOT_RUN] * 2)
    case("...while a KNOWN value in either field, in lower case, is still read — pending WARNS, done is QUIET",
         [_decide_on(r, _NoDir()) for r in ('[{"name": "v", "status": "in_progress"}]', '[{"name": "v", "state": "success"}]',
                                            '[{"name": "v", "state": "EXPECTED"}]')]
         == [WARN, QUIET, WARN])
    # ⛔ PR #440 r2 X2: the checks answer through `bounded_read.parse_json` — 200,000 deep raised RecursionError.
    case("⭐ r2 X2: a 200,000-deep checks answer is CANNOT RUN, never a RecursionError traceback",
         _decide_on("[" * 200000 + "]" * 200000, _NoDir()) == CANNOT_RUN)

    def _ci_cli(answer: bytes) -> tuple:
        """The REAL `--decide` through the CLI, git and gh SHIMMED on PATH, in a COPIED root — so a regression that
        WARNS appends to a scratch log, never this repository's (backlog #326). -> (rc, traceback?)."""
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            (root / "scripts").mkdir()
            for name in (Path(__file__).name, "observer_log.py", "bounded_read.py"):
                (root / "scripts" / name).write_bytes((Path(__file__).resolve().parent / name).read_bytes())
            shim = root / "shim"
            shim.mkdir()
            (shim / "git").write_text('#!/bin/sh\ncase "$*" in\n *"branch --show-current"*) echo feat;;\n'
                                      ' *"symbolic-ref"*) echo origin/master;;\n *"@{upstream}"*) echo origin/feat;;\n'
                                      ' *"rev-parse HEAD"*) echo cafef00dcafef00d;;\n *) exit 1;;\nesac\n')
            (shim / "gh").write_text(f'#!/bin/sh\ncat "{root / "answer.json"}"\n')
            for f in ("git", "gh"):
                (shim / f).chmod(0o755)
            (root / "answer.json").write_bytes(answer)
            p = subprocess.run([sys.executable, str(root / "scripts" / Path(__file__).name), "--decide"], input=b"{}",
                               capture_output=True, timeout=60, env={**os.environ, "PATH": f"{shim}{os.pathsep}{os.environ.get('PATH', '')}"})
            return p.returncode, b"Traceback" in p.stderr
    case("⭐ r2 X2/X3 through the REAL CLI, git and gh shimmed: an empty status and a 200,000-deep answer are CANNOT "
         "RUN (rc 2, no traceback); the control, a real IN_PROGRESS CheckRun, WARNS",
         safe(lambda: [_ci_cli(b'[{"name": "v", "status": ""}]'), _ci_cli(b"[" * 200000 + b"]" * 200000),
                       _ci_cli(b'[{"name": "verify", "status": "IN_PROGRESS", "state": null}]')]
              == [(2, False), (2, False), (WARN, False)]))
    case("...while a COMPLETED CheckRun with a null state, the shape gh returns, is still READ (QUIET, nothing pending)",
         _decide_on(json.dumps([{"name": "v", "status": "COMPLETED", "state": None, "conclusion": "SUCCESS"}]),
                    _NoDir()) == QUIET)
    case("...while a real pending row still WARNS, so the refusal is about the SHAPE, not every row",
         _decide_on(json.dumps([{"name": "verify", "state": "PENDING"}]), _NoDir()) == WARN)
    case("⭐ backlog #357(4): an arm directory that cannot be LISTED (permission denied) is CANNOT RUN, never a "
         "traceback before any verdict",
         _decide_on(json.dumps([{"name": "verify", "state": "PENDING"}]), _DeniedDir()) == CANNOT_RUN)

    # ── the WARN LOG (2026-09-22) ─────────────────────────────────────────────────────────
    # ⛔ WHY THIS EXISTS: this guard warned on a Stop hook and kept nothing, so when a PR was
    # opened with CI unwatched — the exact failure it is for — "did it warn me?" had no answer.
    # Its sibling won this argument long ago and has a 76-entry history to show for it.
    case("warn_reason tells the two classes apart — a watcher armed for ANOTHER commit is "
         "`stale`, nothing armed at all is `unwatched`",
         safe(lambda: warn_reason("deadbeef", "cafef00d") == "stale"
     and warn_reason(None, "cafef00d") == "unwatched"))
    # ⚠ AND AT A SECOND, DISTINCT INPUT FOR EACH. A case that calls a producer once is satisfied
    # by the constant its own fixture supplies; this one is two calls per class, at different
    # shas, so neither branch can be frozen to a literal.
    case("...at a second distinct input, so neither class can be a hardcoded string",
         safe(lambda: warn_reason("1111111", "2222222") == "stale"
     and warn_reason("", "3333333") == "unwatched"))
    case("log_line carries the version cell plus all FOUR columns it is given, at two distinct inputs each",
         safe(lambda: log_line("unwatched", "3 unresolved on aaaaaaaa", "T1", "s1").split("\t")
     == ["v1", "T1", "s1", "unwatched", "3 unresolved on aaaaaaaa\n"]
     and log_line("stale", "1 unresolved on bbbbbbbb", "T2", "s2").split("\t")
     == ["v1", "T2", "s2", "stale", "1 unresolved on bbbbbbbb\n"]))
    case("...and an EMPTY session renders as `-`, never as a blank column that shifts the rest",
         safe(lambda: log_line("unwatched", "d", "T", "").split("\t")[2] == "-"))
    # ⟳ **r3 addendum M2 — A PER-COLUMN CASE, IN THE SHAPE THE SIBLING ALREADY USES.** The case
    # above is ONE boolean conjunction over every column, so TWO different manifest entries named
    # it (the payload-column entry and the timestamp entry) and all three mutations of `log_line`
    # produced the BYTE-IDENTICAL failure line — `got False want True`. Attribution was still
    # correct, but a reader of the mutation log could not tell "the timestamp froze" from "a column
    # was dropped". `check-closing-table` asserts one column per case carrying the VALUE, and its
    # own comment records paying for that lesson; this is the twin applying it.
    # ⚠ TWO DISTINCT INPUTS, so a frozen `when` cannot satisfy it. (#164)
    case("log_line puts the TIMESTAMP in the SECOND cell, verbatim, at two distinct inputs",
         safe(lambda: (log_line("unwatched", "d", "T1", "s").split("\t")[1],
                       log_line("stale", "e", "T2", "s").split("\t")[1]) == ("T1", "T2")))

    def _drive_log(rows, watching_text, payload="", log=None):
        """Drive run_decide end to end with the network, git and the log file all redirected.

        ⛔ WARN_LOG IS REDIRECTED AND FORGETTING IT WOULD BE SILENT — every run of this suite
        would append to the reader's REAL `.claude/ci-unwatched.log`, manufacturing the very
        evidence the file exists to collect. The sibling's own suite records paying for this.
        -> (exit code, lines the drive appended)
        """
        g = globals()
        keep = {k: g[k] for k in ("_pr_checks_raw", "_skip_reason", "_run", "SENTINEL", "WARN_LOG")}
        with tempfile.TemporaryDirectory() as td:
            # ⚠ A DIRECTORY NOW, and the helper keeps its `watching_text` parameter so every
            # caller is unchanged: the sha is parsed out of the record and becomes the filename.
            sent = pathlib.Path(td) / "ci-watching.d"
            sent.mkdir()
            if watching_text is not None:
                _s = parse_sentinel(watching_text)
                (sent / (_s or "unparseable")).write_text(watching_text)
            g["WARN_LOG"] = pathlib.Path(log or (pathlib.Path(td) / "sub" / "ci-unwatched.log"))
            g["SENTINEL"] = sent
            g["_skip_reason"] = lambda: None
            g["_pr_checks_raw"] = lambda: (json.dumps(rows), False)
            g["_run"] = lambda *a, **k: "cafef00dcafef00d"
            try:
                with contextlib.redirect_stderr(io.StringIO()) as err:
                    rc = run_decide(payload)
                path = g["WARN_LOG"]
                lines = path.read_text().splitlines() if path.exists() else []
                return rc, lines, err.getvalue()
            finally:
                g.update(keep)

    _PENDING = [{"name": "verify", "state": "PENDING"}]
    _rc, _lines, _ = _drive_log(_PENDING, None)
    case("a WARN appends exactly ONE line, and it is the `unwatched` class",
         _rc == WARN and len(_lines) == 1 and _lines[0].split("\t")[3] == "unwatched")
    # ⚠ THE CONTRAST IS THE CASE. "a warning logs" alone is satisfied by a guard that logs on
    # EVERY stop, which would destroy the one number the log exists to produce.
    _rcq, _linesq, _ = _drive_log([{"name": "verify", "state": "SUCCESS"}], None)
    case("...and a QUIET turn appends NOTHING — a log that records the quiet turns cannot say "
         "how often this spoke, which is the only question it is for",
         _rcq == QUIET and _linesq == [])
    _rcs, _liness, _ = _drive_log(_PENDING, "sha: 0000111122223333\n")
    case("...and a STALE watcher is recorded as its own class, not folded into `unwatched`",
         _rcs == WARN and len(_liness) == 1 and _liness[0].split("\t")[3] == "stale")
    _rcp, _linesp, _ = _drive_log(_PENDING, None, payload='{"session_id": "sess-xyz"}')
    # ⚠ `len(...) == 1 and` IS LOAD-BEARING, NOT DEFENSIVE TIDYING (r3 M4). `and` short-circuits, so
    # its three sibling cases fail BY NAME when no line is written and this one RAISED `IndexError` —
    # a suite crash with no named case, which the mutation harness cannot attribute to anything. It
    # was measured by neutering the `append_or_raise` call this branch introduced: banner died
    # through 8 named cases, ci died through a traceback. A kill nobody can attribute is not a kill.
    case("the SESSION column comes from the Stop payload the hook has always piped in",
         _rcp == WARN and len(_linesp) == 1 and _linesp[0].split("\t")[2] == "sess-xyz")
    # ⛔ INSIDE `safe` (PR #440 r2): the drive was bare, so a mutant re-introducing a bare `json.loads` crashed
    # the suite HERE, before the case that names it, and the kill could not be attributed.
    def _unreadable_costs_only_the_column() -> bool:
        rc, lines, _ = _drive_log(_PENDING, None, payload="not json at all")
        return rc == WARN and len(lines) == 1 and lines[0].split("\t")[2] == "-"
    case("...and an UNREADABLE payload costs the column, never the verdict — still WARN, "
         "still logged, session renders as `-`",
         safe(_unreadable_costs_only_the_column))
    # ⛔ THE FAILURE PATH. The log IS the justification for warn-only mode, so losing it must ride
    # in the warning rather than vanish — the sibling makes the same choice.
    with tempfile.TemporaryDirectory() as _td:
        _blocker = pathlib.Path(_td) / "not-a-dir"
        _blocker.write_text("a FILE where the log's parent directory would have to be")
        _rcu, _, _erru = _drive_log(_PENDING, None, log=str(_blocker / "obs.log"))
    case("an UNWRITABLE log still WARNS and says the false-alarm rate is not being recorded — "
         "it is part of the warning, not a swallowed detail",
         _rcu == WARN and "LOG COULD NOT BE WRITTEN" in _erru)

    # ── r1 fold: the layers the first cut left uncovered ──────────────────────────────────
    # ⛔ THE DISPATCH LINE, which is the one the whole payload change exists for. Measured in r1:
    # `run_decide("")` and an INVERTED `isatty()` guard both survived at 42/42, and either returns
    # the behaviour this change removes — a session column that is `-` forever.
    class _S:
        def __init__(self, tty, data="", boom=None):
            self._tty, self._data, self._boom = tty, data, boom
        def isatty(self):
            return self._tty
        def read(self, n=-1):
            if self._boom:
                raise self._boom
            return self._data
    # ⛔ EVERY `payload_from` CASE IS INSIDE `safe`, and this is the CLASS not the instance. Three
    # entries earlier in this fold reported SURVIVOR because their mutation made a case RAISE and
    # the suite died before printing one `[FAIL]` line; I wrapped those three and did not sweep for
    # the rest, so the next mutation found another unwrapped call and did it again. A kill by crash
    # names no guard. Every call below can raise under some single edit — `fileno`, `isatty` and
    # `read` are all attribute lookups on a stub.
    case("payload_from reads a PIPED stream and returns what it carried, at two distinct inputs",
         safe(lambda: payload_from(_S(False, '{"session_id": "a"}')) == '{"session_id": "a"}'
              and payload_from(_S(False, '{"session_id": "b"}')) == '{"session_id": "b"}'))
    # ⚠ THE CONTRAST. "a pipe is read" alone is satisfied by a reader that reads unconditionally,
    # which is exactly what hangs on an interactive terminal.
    case("...and returns EMPTY for a TTY, so an interactive --decide cannot block on a human",
         safe(lambda: payload_from(_S(True, "ignored")) == ""))
    case("...and for CLOSED stdin, which used to raise AttributeError and exit 1 — this file's "
         "own WARN, making a crash indistinguishable from a legitimate warning",
         safe(lambda: payload_from(None) == ""))
    # ⛔ AND THE DISPATCH ITSELF, which is the layer that stayed uncovered after `payload_from` was
    # extracted. `main(argv, stream)` exists so this case can exist.
    def _main_decide(stream):
        """-> the session column `main --decide` writes, driving the real dispatch."""
        g = globals()
        keep = {k: g[k] for k in ("_pr_checks_raw", "_skip_reason", "_run", "SENTINEL", "WARN_LOG")}
        with tempfile.TemporaryDirectory() as td:
            g["WARN_LOG"] = pathlib.Path(td) / "log"
            g["SENTINEL"] = pathlib.Path(td) / "absent"
            g["_skip_reason"] = lambda: None
            g["_pr_checks_raw"] = lambda: (json.dumps(_PENDING), False)
            g["_run"] = lambda *a, **k: "cafef00dcafef00d"
            try:
                with contextlib.redirect_stderr(io.StringIO()):
                    main(["--decide"], stream)
                return g["WARN_LOG"].read_text().split("\t")[2]
            finally:
                g.update(keep)
    case("`main --decide` feeds the STREAM to the log, at two distinct sessions — the dispatch "
         "line, which survived every mutation while it lived under `if __name__`",
         safe(lambda: _main_decide(_S(False, '{"session_id": "from-main-1"}')) == "from-main-1"
              and _main_decide(_S(False, '{"session_id": "from-main-2"}')) == "from-main-2"))
    case("...and a TTY stream through the SAME dispatch yields `-`, so the guard is read, "
         "not merely present",
         safe(lambda: _main_decide(_S(True, '{"session_id": "ignored"}')) == "-"))
    # ⛔ A SECOND DISPATCH BRANCH, at a DISTINCT argv and a distinct stream. `check-fixture-variation`
    # refused the commit that added `main` with only `--decide` driven: both of its parameters were
    # passed one value each, so no case could tell either apart from a constant. Varying them is not
    # ⛔ THE WRITE PATH, ASSERTED BY FILENAME — nothing drove it before, so a collapse back to
    # one shared record (the regression round 1 found) would have gone unseen by every case.
    def _main_watching_per_sha() -> bool:
        g = globals(); keep = {k: g[k] for k in ("SENTINEL", "_run", "_skip_reason")}
        with tempfile.TemporaryDirectory() as td:
            g["SENTINEL"] = pathlib.Path(td) / "ci-watching.d"
            g["_run"] = lambda *a, **k: "feedfacefeedface"
            g["_skip_reason"] = lambda: None
            try:
                with contextlib.redirect_stdout(io.StringIO()):
                    rc = main(["--watching"], None)
                return (rc == QUIET
                        and (g["SENTINEL"] / "feedfacefeedface").is_file()
                        and [q.name for q in g["SENTINEL"].iterdir()] == ["feedfacefeedface"])
            finally:
                g.update(keep)

    case("⭐ `main --watching` writes a record NAMED AFTER HEAD, not one shared file",
         safe(_main_watching_per_sha))

    # a shape-satisfying tweak — `--clear` is a real branch that nothing reached before.
    def _main_clear() -> bool:
        # ⚠ `_run` IS PATCHED NOW TOO: `--clear` reads HEAD to decide WHICH record to remove
        # (per-sha layout), so without this the case would clear the real HEAD's record and
        # leave the fixture's — passing or failing for a reason unrelated to the branch.
        g = globals(); keep = {k: g[k] for k in ("SENTINEL", "_run")}
        with tempfile.TemporaryDirectory() as td:
            g["SENTINEL"] = pathlib.Path(td) / "ci-watching.d"
            g["SENTINEL"].mkdir()
            (g["SENTINEL"] / "cafef00dcafef00d").write_text("sha: cafef00dcafef00d\n")
            g["_run"] = lambda *a, **k: "cafef00dcafef00d"
            try:
                with contextlib.redirect_stdout(io.StringIO()):
                    rc = main(["--clear"], None)
                # ⚠ THE DIRECTORY SURVIVES and only THIS head's record goes — the point of
                # the per-sha layout. A case asserting the whole thing vanished would be
                # asserting the clobbering back in.
                return (rc == QUIET
                        and not (g["SENTINEL"] / "cafef00dcafef00d").exists()
                        and g["SENTINEL"].is_dir())
            finally:
                g.update(keep)
    case("`main --clear` removes the sentinel and is QUIET — a second dispatch branch, driven at "
         "a distinct argv and a distinct stream",
         safe(_main_clear))
    # backlog #255: `--clear` with an unreadable HEAD cleared NOTHING and returned QUIET — the code for success.
    def _main_clear_blind() -> tuple:
        g = globals(); keep = {k: g[k] for k in ("SENTINEL", "_run")}
        with tempfile.TemporaryDirectory() as td:
            g["SENTINEL"] = pathlib.Path(td) / "ci-watching.d"
            g["SENTINEL"].mkdir()
            (g["SENTINEL"] / "cafef00dcafef00d").write_text("sha: cafef00dcafef00d\n")
            (g["SENTINEL"].parent / "ci-watching").write_text("legacy\n")     # r1: still tidied
            g["_run"] = lambda *a, **k: None
            try:
                with contextlib.redirect_stdout(io.StringIO()) as out:
                    rc = main(["--clear"], None)
                return (rc, (g["SENTINEL"] / "cafef00dcafef00d").is_file(), "CANNOT RUN" in out.getvalue(),
                        (g["SENTINEL"].parent / "ci-watching").exists())
            finally:
                g.update(keep)
    case("⭐ `--clear` with an UNREADABLE HEAD is CANNOT RUN, keeps every record, and says so (backlog #255)",
         safe(lambda: _main_clear_blind()[:3] == (CANNOT_RUN, True, True)))
    case("...and the pre-directory legacy file is STILL tidied, which needs no HEAD (backlog #255 r1)",
         safe(lambda: _main_clear_blind()[3] is False))
    case("a sentinel directory removed after the `is_dir()` gate lists NO arms rather than raising (r1 Codex)",
         safe(lambda: arms_newest_first(pathlib.Path(tempfile.gettempdir()) / "no-such-ci-watching.d") == []))
    # backlog #253: a record removed by another worktree's `--clear` BETWEEN listing and `stat()` raised
    # FileNotFoundError out of the hook. Reproduced the way the row measured it: the listing yields a
    # record, and it is deleted before its mtime is read.
    def _arms_race() -> list:
        with tempfile.TemporaryDirectory() as td:
            d = pathlib.Path(td)
            for name, age in (("aaaaaaaa", 30), ("bbbbbbbb", 20), ("cccccccc", 10)):
                (d / name).write_text("x"); os.utime(d / name, (1000 - age, 1000 - age))
            real = pathlib.Path.is_file
            def racing(self):                          # True — then another worktree's --clear removes it,
                r = real(self)                         # so the window is between the check and `stat()`
                if r and self.name == "bbbbbbbb":
                    self.unlink()
                return r
            pathlib.Path.is_file = racing
            try:
                return [q.name for q in arms_newest_first(d)]
            finally:
                pathlib.Path.is_file = real
    case("⭐ a record removed between listing and `stat()` is SKIPPED, not a traceback (backlog #253)",
         safe(lambda: _arms_race() == ["cccccccc", "aaaaaaaa"]))
    case("...and for a stream that RAISES on read, at two distinct exception types",
         safe(lambda: payload_from(_S(False, boom=OSError("gone"))) == ""
              and payload_from(_S(False, boom=ValueError("closed"))) == ""))
    # ⛔ A LIVE PIPE THAT NEVER CLOSES — r1 Low 6, which the r1 fold CLAIMED to have folded and had
    # not. `read()` blocks until EOF; the hook's `printf … | python3` closes, so production never
    # hit it, but `--decide` is documented as a bare command and under any non-tty stdin that stays
    # open it hangs forever. It cost this session a two-minute timeout on its own tooling before a
    # case existed. ⚠ `wait` is a PARAMETER so this costs milliseconds rather than the real window,
    # 27 times over, every mutation run.
    def _never_closes() -> bool:
        r, w = os.pipe()
        try:
            with os.fdopen(r, "rb", buffering=0) as rf:
                got = payload_from(rf, wait=0.05)      # nothing written, writer still open
            return got == ""
        finally:
            os.close(w)
    case("payload_from RETURNS on a live pipe that never closes — a bounded wait, because a Stop "
         "hook that hangs is worse than a log column that is missing",
         safe(_never_closes))
    # ⚠ AND IT STILL COLLECTS WHAT DID ARRIVE, or the bound above would be satisfied by a reader
    # that gives up unconditionally — which is the same behaviour as not reading stdin at all.
    def _arrives_then_eof() -> bool:
        r, w = os.pipe()
        os.write(w, b'{"session_id": "through-a-real-pipe"}')
        os.close(w)                                     # EOF, so the read completes early
        with os.fdopen(r, "rb", buffering=0) as rf:
            return payload_from(rf, wait=5.0) == '{"session_id": "through-a-real-pipe"}'
    case("...and still returns the full payload when the writer closes, through a REAL fd rather "
         "than a stub",
         safe(_arrives_then_eof))
    # ⛔ TWO DISTINCT MEMBERS OF THE CAUGHT UNION. r1 Medium 3: the single case used
    # "not json at all" (ValueError), and RecursionError escaped — costing the VERDICT, which the
    # comment beside it promises it cannot.
    # ⛔ THE DEPTH IS ASSERTED, NOT ASSUMED. The first cut used 60_000 and PASSED WITHOUT EVER
    # RAISING — measured: 60_000 parses fine, 200_000 overflows. The case was satisfied by the
    # ambient fact that nothing went wrong, which is this repo's recorded *a case can pass for an
    # AMBIENT reason*, committed inside the fold for a finding about undefended claims. Asserting
    # the precondition means a future interpreter that raises the limit turns this RED rather than
    # leaving it quietly vacuous.
    _deep = "[" * 200000 + "]" * 200000
    def _really_overflows() -> bool:
        try:
            json.loads(_deep)
            return False
        except RecursionError:
            return True
        except ValueError:
            return False
    def _overflow_costs_only_the_column() -> bool:
        # ⛔ INSIDE `safe`, AND THE DRIVE IS TOO. Measured while folding: with RecursionError out of
        # the union this drive RAISES, and evaluating it OUTSIDE the case killed the whole run —
        # rc=1, no tally line, not one `[FAIL]`. The harness saw a dead suite and no red case to
        # attribute, so the manifest entry read SURVIVOR while the mutation was in fact fatal.
        # A kill by crash names no guard, and it hides every case after it.
        rc, lines, _ = _drive_log(_PENDING, None, payload=_deep)
        return rc == WARN and len(lines) == 1 and lines[0].split("\t")[2] == "-"
    case("a payload that overflows the JSON decoder costs the COLUMN, never the verdict — the "
         "second distinct member of the union the handler catches",
         safe(_really_overflows) and safe(_overflow_costs_only_the_column))
    # ⛔ FIELD INJECTION — found independently by BOTH review halves.
    case("a session carrying a TAB cannot add a column, at two distinct inputs",
         safe(lambda: len(log_line("unwatched", "d", "T", "a\tb").split("\t")) == 5
     and len(log_line("unwatched", "d", "T", "a\tb\tc").split("\t")) == 5))
    case("...and a session carrying a NEWLINE cannot become a second record",
         safe(lambda: log_line("unwatched", "d", "T", "a\nb").count("\n") == 1
     and log_line("unwatched", "d", "T", "a\r\nb\u2028c").count("\n") == 1))
    # ⚠ AND THE VALUE SURVIVES SANITISING — a `_col` that returned "" would satisfy both cases
    # above while destroying the evidence they protect.
    case("...and the sanitised session still CARRIES its content, at two distinct inputs",
         safe(lambda: log_line("unwatched", "d", "T", "a\tb").split("\t")[2] == "a b"
     and log_line("unwatched", "d", "T", "x\ty").split("\t")[2] == "x y"))
    # ⛔ THE STALE ROW NAMES THE ARMED COMMIT (r1 Low 8) — without it, one-push-stale and
    # ten-pushes-stale are the same record.
    _rca, _linesa, _ = _drive_log(_PENDING, "sha: 0000111122223333\n")
    # ⚠ `len(...) == 1` for the same reason as the session case below — this was the SECOND instance
    # of the class and it was found by looking for it rather than by the first fix (r3 M4: *after
    # fixing, search for the class*). A grep for an unguarded `[0]` on a `_drive_log` result now
    # returns nothing in this file.
    case("a STALE row records WHICH commit was armed, not only HEAD",
         _rca == WARN and len(_linesa) == 1 and "armed 00001111" in _linesa[0])
    # ⚠ AND warn_reason NOW READS BOTH OPERANDS: a watcher armed for the CURRENT head is not stale.
    case("warn_reason reads both operands — a watcher armed for the SAME sha is not `stale`",
         safe(lambda: warn_reason("abc123", "abc123") == "unwatched"
     and warn_reason("abc123", "def456") == "stale"))

    # ── state vocabulary ───────────────────────────────────────────────────────────────────
    for st in ("PENDING", "QUEUED", "IN_PROGRESS"):
        case(f"{st} counts as unresolved",
             unresolved_checks([{"name": "v", "state": st}]) == ["v"])
    case("SUCCESS does not", unresolved_checks([{"name": "v", "state": "SUCCESS"}]) == [])
    case("FAILURE does not — it is resolved, just red",
         unresolved_checks([{"name": "v", "state": "FAILURE"}]) == [])
    case("⭐ an UNKNOWN state counts as unresolved, never as done",
         unresolved_checks([{"name": "v", "state": "SOMETHING_NEW"}]) == ["v"])
    case("state matching is case-insensitive",
         unresolved_checks([{"name": "v", "state": "pending"}]) == ["v"])
    # ⟳ 2026-09-08 — MEASURED: the case above passes with `.upper()` DELETED. Lowercase "pending"
    # then matches neither list and the unknown-state fallback calls it unresolved — the right
    # answer for the wrong reason. Only the RESOLVED direction can see the folding actually happen.
    case("...and in the direction the unknown-state fallback cannot mask: lowercase SUCCESS "
         "is still resolved",
         unresolved_checks([{"name": "v", "state": "success"}]) == [])
    case("only the unresolved ones are named",
         unresolved_checks([{"name": "a", "state": "SUCCESS"},
                            {"name": "b", "state": "PENDING"}]) == ["b"])

    # ── sentinel ───────────────────────────────────────────────────────────────────────────
    case("the sentinel round-trips the sha",
         parse_sentinel(render_sentinel(SHA, "now")) == SHA)
    case("a sentinel with no sha line reads as unarmed",
         parse_sentinel("armed: now\n") is None)

    passed = sum(1 for _, ok in cases if ok)
    print(f"\n{passed}/{len(cases)} self-test cases passed")
    return 0 if passed == len(cases) else 1


def main(argv: "list[str] | None" = None, stream=None) -> int:
    """The CLI, as a FUNCTION that returns an exit code rather than calling `sys.exit`.

    ⛔ IT IS A FUNCTION BECAUSE THE DISPATCH COULD NOT OTHERWISE BE TESTED (r1 Medium 2, and its
    fold). While this lived under `if __name__`, mutating the `--decide` line to `run_decide("")`
    or inverting the `isatty()` guard both survived at 42/42 — and either silently returns the
    behaviour the payload read exists to remove: a session column that is `-` forever. Extracting
    `payload_from` was only half the repair; the line that CALLS it was still unreachable, which is
    the same "unit coverage does not compose — mutate the CALL SITE" lesson this file already
    records, at the next layer out again.

    ⚠ `stream` IS PASSED, NOT READ FROM THE MODULE, so a case can hand it a stub. `__main__` binds
    the real `sys.stdin`; everything else can bind a fake without touching module globals.
    """
    ap = argparse.ArgumentParser(description="Warn when CI is running with nothing watching it.")
    ap.add_argument("--decide", action="store_true")
    ap.add_argument("--watching", action="store_true")
    ap.add_argument("--clear", action="store_true")
    ap.add_argument("--self-test", action="store_true")
    a = ap.parse_args(argv)
    if a.self_test:
        return _self_test()
    if a.watching:
        return run_watching()
    if a.clear:
        # ⛔ ONLY THIS HEAD'S RECORD — round 1 Claude HIGH. Clearing the whole directory would
        # un-arm every other worktree, which is the clobbering this layout exists to prevent.
        head = _run(["git", "rev-parse", "HEAD"])
        # ⚠ AND THE PRE-DIRECTORY FILE IS TIDIED HERE, because the location moved from a FILE
        # `ci-watching` to a DIRECTORY `ci-watching.d`. An old file is already ignored by the
        # read path, so it is inert rather than dangerous; removing it on `--clear` stops it
        # sitting in `.git` forever looking like state. It needs no HEAD, so it runs first (r1).
        sentinel = _sentinel()
        legacy = sentinel.parent / "ci-watching"
        gone = False
        if legacy.is_file():
            legacy.unlink()
            gone = True
        if not head:
            # ⛔ backlog #255: without HEAD this cannot know WHICH record is this worktree's, so it clears
            # nothing — and must not return the code for success, or a caller believes it is un-armed.
            print("CANNOT RUN: could not read HEAD, so --clear removed no arm record (this worktree's is unknown)"
                  + (" — only the legacy pre-directory file was tidied" if gone else "")
                  + ". TREAT THIS AS NOT CLEARED.")
            return CANNOT_RUN
        if (sentinel / head).is_file():
            (sentinel / head).unlink()
            gone = True
        print(f"cleared {sentinel.name}/{head[:8]}" if gone else f"nothing to clear for {head[:8]}")
        return QUIET
    if a.decide:
        return run_decide(payload_from(stream))
    ap.print_help()
    return CANNOT_RUN


if __name__ == "__main__":
    sys.exit(main(None, sys.stdin))
