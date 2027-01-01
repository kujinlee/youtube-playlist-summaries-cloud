#!/usr/bin/env python3
"""Dispatch a Codex adversarial review that FAILS LOUDLY instead of silently no-opping.

WHY THIS EXISTS
---------------
The adversarial review is a quality gate (docs/dev-process.md). A gate that can pass without
running is worse than no gate, because it manufactures false confidence. Two ways that happened:

1. `scripts/codex-frontier-model.py` ranks by the cache's `priority`, but the cache carries no
   minimum-client-version field, so it can return a model the pinned Codex CLI rejects. On
   2026-07-18 — still reproducible 2026-07-19 — it returns `gpt-5.6-sol`, and the run dies with
   HTTP 400 "requires a newer version of Codex", producing a review FILE containing only an error.
2. `docs/plugins.md` records those runs as exiting 0, so callers checking only the exit code
   treated them as clean reviews. (Measured 2026-07-19: a direct `codex exec` exits **1**. The
   exit-0 report comes from the plugin's background-task path, not the CLI. Since the two sources
   disagree, this wrapper treats the exit code as advisory and never as proof of success.)

HOW SUCCESS IS DETERMINED — read this before changing anything
--------------------------------------------------------------
Via `codex exec -o/--output-last-message <FILE>`, which writes ONLY the agent's final message.
Success is "that file exists and holds substantive content". Nothing else counts.

This replaced an earlier version that parsed stdout, and the replacement was not a refactor — it
was a retreat from an unwinnable problem. Adversarial review of that version
(docs/reviews/codex-dispatch-wrapper-codex{,-v2}.md) found hole after hole, all ONE shape:
`codex exec` multiplexes CLI banner, the echoed prompt, the tool-call transcript, and the final
reply onto a single stdout stream with unanchored text markers. So:
  - a prompt quoting a bare `codex` line was misparsed as the reply marker;
  - a prompt containing `tokens used` spoofed the completion check;
  - a review that QUOTED an error was indistinguishable from a run that HIT one;
  - the extracted "review" grew to 308 KB because it swallowed the whole tool transcript.
Every regex fix created a mirror bug on another channel. `-o` removes the ambiguity structurally:
the final message arrives on its own channel and nothing else can be mistaken for it.

Verified 2026-07-19 on both paths: success → file written with exactly the reply; unsupported model
→ file NOT created at all.

stdout is still captured, but ONLY to EXPLAIN a failure in the log. It cannot change what the
wrapper does — every failure path falls through to the next candidate, and any run where no
candidate yields a message ends in a loud non-zero exit.

WHO NAMES THE REVIEW — read this before touching `--review-id`, `--out` or the promotion
-----------------------------------------------------------------------------------------
`--out` is a SCRATCH path and is deliberately OUTSIDE the repository: `watched_dirs`/`quarantine`
exist to catch the reviewing agent (which runs under `-s danger-full-access`) writing where it
should not, and the documented call shape is `--out "$(mktemp -d)/r.md"`. So a review's DURABLE
identity — the `<subject>-r<N>-<writer>.md` that `check-review-rounds.py` joins its testimony to,
in CI — did not exist at dispatch. It was assigned AFTERWARDS, by whoever promoted the captured
file, and no code implemented that step: `docs/plugins.md` said `# then promote` and that comment
was the entire mechanism.

Deriving the testimony's filename AND the record's own `review` field from that scratch basename was
therefore guessing at an identity someone else assigns later, which no derivation can get right.
MEASURED (backlog #176): under the documented shape every review reduced to the basename `r`, and
the identical failed gate produced **0** problems through the shipped
`check-review-rounds.verdict_problems` under that name against **1** under the review's real name —
the consumer's whole purpose defeated by the naming. Four locally-correct fixes to the derived
namespace could not terminate, which is why a Phase 6 architecture review was convened on thrashing.

So: the CALLER supplies the identity (`--review-id`, REQUIRED), and this wrapper performs the
PROMOTION itself. One module then owns both artifacts of a run — the testimony and the filed review
— and the join between them is correct by construction rather than by convention. `--verdict` is
RETIRED: it could never reach the join key (it overrode the verdict FILENAME and never the `review`
field), so it was not a cheaper version of this fix.

Usage:
  scripts/codex-review.py --review-id <subject>-r<N>-codex --out "$(mktemp -d)/r.md" "<prompt>"
  scripts/codex-review.py --review-id <stem> --out <scratch> --prompt-file <file> [--timeout 900] [--effort high]
  scripts/codex-review.py --self-test  # 256 cases

Exit codes — what each MEANS. What to DO on each (fall back or not) is stated ONCE, in
`docs/plugins.md`'s rc line; this block does not restate it (#793 r1 M1: a copy here said the
fallback applied to rc 2 after the rule had changed).
             0 = a real review was written and FILED (promoted)
             1 = no candidate produced an acceptable review (the gate did NOT run) — Codex was
                 unavailable, or it ran and every capture was rejected
             2 = REFUSED / CANNOT RUN — a fault on THIS side: the invocation, an artifact that
                 already exists, or a path the wrapper must write. Almost always before dispatch;
                 the exception is an unwritable verdict, which can follow a paid run, and its
                 message then says where the review is (`unwritable_verdict_message`)
             3 = THE GATE RAN AND THE REVIEW IS NOT FILED — a real review exists at `--out` and
                 the promotion was refused or failed. (r1 M4: this used to exit 2, so the contract
                 could not tell it from "nothing happened".)

⚠ EVERY exit from the moment the id is known writes testimony. A REFUSAL writes its own to
`<review-id>.refused.verdict.json` and NEVER to `<review-id>.verdict.json` — see
`refusal_verdict_path`; the refusal that protects an artifact must not destroy the record beside
it, which is what it did before r1 B1.
"""
from __future__ import annotations

import argparse
import errno
import hashlib
import inspect
import json
import os
import re
import secrets
import shlex
import shutil
import subprocess
import importlib.util
import sys
import tempfile
import unicodedata
from datetime import datetime, timezone
from importlib import import_module

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
_frontier = import_module("codex-frontier-model")
resolve_candidates = _frontier.resolve_candidates

# ⛔ THE FILING GRAMMAR IS IMPORTED, NEVER RE-DERIVED. `check-review-rounds.py` OWNS the rule for
# what a review half is called — two naming shapes (`-r<N>-<who>` and `-<who>-r<N>`, measured 108
# vs 60 across 718 files), and which writers count as HALVES rather than as the coordinator's
# adjudication. This wrapper must agree with that rule exactly, because the file it promotes is
# paired by it and the testimony it writes is joined to that filename.
#
# ⚠ A private regex here would be this repo's most-repeated defect — a second implementation of one
# rule, measured 17 times, newest 2026-09-22 — and the two copies would be the producer and the
# consumer of the same join, which is the worst possible pair to let drift. Importing is the point.
_rounds = import_module("check-review-rounds")
parse_review_name = _rounds.parse
HALVES = _rounds.HALVES

# backlog #614: a PROMPT saved under a review half's name (`<subject>-r<N>-<claude|codex>.md`) is reported by
# `check-stalled-work.py --scratch` as an UNPROCESSED half on every prompt. Its content cannot tell a prompt from a
# truncated half (PR #678 r1 and r2, both High), so the fix is at the SOURCE: such a prompt name is refused. The
# shape is OWNED by `check-review-rounds.py` (backlog #793) and taken through the import above; the reporter loads
# the same object, so the refused shape and the reported shape cannot drift. The ⭐ identity case (refused here ⇔
# reported there, over an independent list) is in check-stalled-work.py's --self-test, which can see both files.
HALF_NAME_RE = _rounds.HALF_NAME_RE
PROMPT_NAME_RULE = "name prompts prompt-*.txt"


def prompt_name_refusal(path: "str | None") -> "str | None":
    """PURE. Why a prompt file at `path` must not be used, or None. Only the BASENAME is read."""
    base = os.path.basename(path or "")
    if not (m := HALF_NAME_RE.match(base)):
        return None
    # The REASON only (PR #678 r3 L1): each caller adds its own prefix and tail, so no caller edits this text.
    # backlog #793: the suggestion is BUILT FROM THE MATCH, never by slicing the basename — `base[:-3]` told
    # `x-r1-codex.md` + a newline (`$` matches before a final newline) to use `prompt-x-r1-codex..txt`
    # (#614 r4 L1; r1 L-a: `"x-r1-codex.md\n"[:-3]` is `x-r1-codex.`, then `.txt`).
    subject = m["subject"].removeprefix("prompt-")  # r3 L3: never `prompt-prompt-…`
    fixed = f"prompt-{subject}-r{m['n']}-{m['who']}"
    return (f"the prompt file {base!r} is named like a review HALF "
            f"(`<subject>-r<N>-<claude|codex>.md`), so `check-stalled-work.py --scratch` reports it as an "
            f"UNPROCESSED review on every prompt (backlog #614). Rule: {PROMPT_NAME_RULE} — e.g. "
            f"{fixed}.txt.")

# Minimum characters in the final message below which we refuse to call it a review. Even a terse
# "no findings" verdict clears this comfortably; an empty or stub message does not.
MIN_REVIEW_CHARS = 200

# ⛔ THE GATE RAN AND THE REVIEW IS NOT FILED — r1 M4. Its own code, because `2` already means
# *CANNOT RUN / REFUSED — nothing was measured*, and `docs/plugins.md` (imported by `CLAUDE.md`)
# turns that into *"fall back: run a Claude adversarial review in its place and record a REVIEW
# GAP"*. Applied to this outcome that instruction discards a Codex review that was paid for and
# EXISTS at `--out`. One exit code cannot mean two opposite things — the contract the rest of the
# process reads is the number, and this file's whole history is of callers losing stderr.
# ⚠ A CONSTANT SO IT CAN BE FALSIFIED. The literal at the call site could be reverted with every
# case still green; a named value can be pinned against a literal, and against `2`, by cases whose
# subject is the PARTITION rather than the digit.
RC_NOT_FILED = 3
# backlog #1052: how hard the reviewer thinks is asked for HERE, on every run. Left out, `codex exec` takes it from
# ~/.codex/config.toml or the model's own default, so two reviews could differ in it and nothing would say so.
REASONING_EFFORT = "high"
EFFORTS = ("low", "medium", "high", "xhigh", "max")

# Structured HTTP status from the CLI's own `ERROR: {...}` diagnostic. Advisory only (see above).
ERROR_LINE = re.compile(r'^ERROR:\s*\{.*"status"\s*:\s*(\d+)', re.MULTILINE)

# Statuses that usually mean an account-wide fault rather than a model-specific one. Used ONLY to
# annotate the log line so the operator knows a Claude fallback is likely needed; it does not stop
# the loop (see classify()).
ACCOUNT_FAULT_STATUSES = {401, 403, 429}

# Auth failures the CLI prints as prose rather than a JSON ERROR line. Narrow on purpose: matched
# against stdout, which includes the echoed prompt, and a review prompt legitimately discusses rate
# limits and 401s. Diagnostic only — it cannot pass a bad review and no longer ends the loop early.
AUTH_PROSE = re.compile(r"usage limit|not logged in|please (?:re-?)?login|authentication failed",
                        re.IGNORECASE)


class Outcome:
    OK = "ok"                    # a real review — accept
    TRY_NEXT = "try_next"        # anything else — fall through to the next candidate
    # NOTE: there is deliberately no ABORT. See the comment in classify() — an early-abort branch
    # gave text in the echoed prompt a way to steer control flow, which round 3 and round 4 each
    # exploited through a different matcher.



def _names_own_output(body: str, out_path: str) -> bool:
    """Does the final message refer to the file it is about to be written to? PURE.

    Matched on the BASENAME, because the agent may print an absolute path, a repo-relative path or a
    markdown link. A genuine review has no reason to name its own destination — it does not know it.
    """
    base = os.path.basename(out_path)
    return bool(base) and base in body


# ── backlog #68: a failed gate must not be able to leave an artifact ────────────────────────────
# MEASURED 2026-08-28/29, round 3 of the project-dashboard plan review. The wrapper passes codex
# only `-o <tempfile>`; the real `--out` is never given to the agent. The brief said "write to the
# review path you were given" — which named nothing — so the agent INFERRED
# `docs/reviews/plan-project-dashboard-r3-codex.md` from the prior-round filenames listed in the
# brief, and under `-s danger-full-access` wrote there. Over a COMMITTED artifact. Four models were
# tried, each overwriting the last, and the file's verdict flipped from NO to YES between one read
# and the next. THE WRAPPER WROTE NOTHING AT ANY POINT — every version on disk came from the
# agents' own writes, which is precisely why "we only write on success" was not protection.
#
# The wrapper cannot stop an agent writing where it likes. It CAN refuse to be the thing that
# silently loses a filed review, and it can SEE the writes and say so.

def prompt_demands_a_file(text: str) -> "str | None":
    """The phrase telling the agent to WRITE a file, or None. PURE.

    This is the one input that guarantees a rejected capture: the wrapper decides success solely by
    whether the final message IS the review, so a brief that tells the agent to write a file makes
    the final message a *report of having written one* — which `_names_own_output` then correctly
    rejects. Round 3 used one shared brief for both halves; correct for the Claude subagent, which
    writes files, fatal for Codex. Round 2's brief, same wrapper and same model ladder, never
    mentions writing anything and captured cleanly. ONE SENTENCE was the entire difference.

    Deliberately narrow. It matches an instruction aimed at the agent about *the review*, not any
    mention of writing — a review prompt discussing a script that writes files must not trip it.

    ⟳ WIDENED 2026-09-04 (task #222), because it MISSED a live breach. Round 4 used one brief for
    both halves again and this guard stayed silent: it only knew the IMPERATIVE word order.
    Measured against the round-4 text, before the fix:

        write the review to docs/reviews/x.md                     -> FIRED
        Write your findings to the file below                     -> FIRED
        except for the one review file you are asked to write     -> MISSED  <- the actual breach
        save the review at this path                              -> MISSED
        your review should be written to disk                     -> MISSED

    The three added forms are a RELATIVE CLAUSE, `at` as the preposition, and the PASSIVE. The
    passive one is deliberately anchored on `your` — an unanchored `report will be written` fires
    on a brief describing the code under review, which is the false positive the docstring above
    forbids, and a warning people learn to ignore protects nothing.
    """
    patterns = (
        r"write\s+(?:the|your|it|this)\s+(?:review|findings|report|output)\s+to\b",
        r"write\s+to\s+the\s+(?:review|output)\s+path\b",
        # `at` added: "save the review at this path" reads as a location, not a destination.
        r"save\s+(?:the|your)\s+(?:review|findings|report)\s+(?:to|as|in|at)\b",
        r"(?:create|produce)\s+(?:a|the)\s+file\s+at\b",
        r"output\s+file\s*[:=]",
        # Relative clause. THE ROUND-4 BREACH: a prohibition that carves out one permitted write
        # ("you must not write any files, except for the one review file you are asked to write")
        # still instructs a write, and the capture is rejected exactly the same way.
        r"file\s+you\s+(?:are\s+)?(?:asked|told|expected|supposed)\s+to\s+write\b",
        # Passive, anchored on `your` so it cannot reach the code being reviewed.
        r"your\s+(?:review|findings|report|output)\s+(?:should|must|needs?\s+to|is\s+to)\s+be\s+"
        r"(?:written|saved|placed|put)\b",
    )
    for pat in patterns:
        for m in re.finditer(pat, text, re.I):
            if not _is_negated(text, m.start()):
                return m.group(0)
    return None


# ⚠ NEGATION, found 2026-09-04 while WRITING a corrected brief with this very guard.
# "do not write your review to a file" matched `write your review to` and the guard refused the
# run — a FALSE POSITIVE on the one wording that gets the contract right. It predates the #222
# widening (pattern 1 is original); the existing prohibition case used "write no file", which has
# no `write ... to`, so nothing covered the negated form.
#
# Fail-closed, so it was never unsafe — but it made the CORRECT brief unusable, which is worse
# than useless for a guard whose whole job is to let a correct brief through.
#
# The window is deliberately short. A negator sentences away is not negating this clause, and a
# long window would let "never" in an unrelated sentence silently disarm a real demand.
_NEGATORS = re.compile(r"\b(?:do\s+not|don't|never|must\s+not|should\s+not|cannot|can't|no\s+need\s+to|"
                       r"without|refrain\s+from|avoid)\b[^.!?\n]{0,40}$", re.I)


def _is_negated(text: str, start: int) -> bool:
    """True when a negator governs the match starting at `start`. PURE.

    Looks back at most 60 characters AND never across a sentence boundary — `[^.!?\\n]` in the
    pattern is what stops a previous sentence's "do not" from reaching forward.
    """
    return bool(_NEGATORS.search(text[max(0, start - 60):start]))


def _digest(path: str) -> str:
    with open(path, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


# ── backlog #68 (d): THE VERDICT IS WRITTEN DOWN, BECAUSE THE EXIT CODE CAN BE THROWN AWAY ──
#
# The exit code is a channel with exactly one consumer and no memory. Measured 2026-08-28: the call
# was wrapped as `python3 scripts/codex-review.py … ; echo "WRAPPER_RC=$?"`, so the reported status
# was the ECHO's. `WRAPPER_RC=1` sat unread in a log while the run was treated as successful and the
# round's Codex half never ran. That is the `$?`-after-the-wrong-command trap, measured a FOURTH
# time in this repo.
#
# ⚠ THE OBVIOUS FIX IS NOT ENOUGH, AND SAYING SO IS THE POINT. "Write a file the caller must read"
# only moves the problem if the CALLER is still the reader — a file ignored is an exit code ignored
# with extra steps. So the verdict lands INSIDE the repository, where `check-review-rounds.py`
# reads it in CI. The consumer is deliberately NOT the caller.
#
# It is a subdirectory of `docs/reviews/` on purpose: `dir_snapshot` is non-recursive, so the
# wrapper's own verdict writes cannot register as agent intrusions into the artifact root.
VERDICT_DIR = os.path.join("docs", "reviews", "verdicts")
# Where a PROMOTED review half is filed: `docs/reviews/<writer>/`. The per-writer subdirectory is
# backlog #92's layout and not taste — the intrusion snapshot of `docs/reviews` is NON-RECURSIVE,
# so this wrapper writing one level down cannot register as an agent guessing its way into the
# artifact root, and a concurrent Claude half writing beside it cannot be quarantined.
# ⚠ Deliberately NOT written in terms of `VERDICT_DIR`, nor `VERDICT_DIR` in terms of this: a case
# pins `VERDICT_DIR` against an outside literal, and expressing either through the other would move
# the expectation together with the mutation — the r5 M1 hole, restored by tidiness.
REVIEW_ROOT = os.path.join("docs", "reviews")
# ⟳ 2 (2026-09-13): `head` and `dirty`. The verdict could say the gate RAN and not what it ran
# AGAINST, so nothing downstream could tell a review of the tree that will merge from a review of
# the tree as it stood before three fixes landed. `check-review-recorded.py` reads both.
# ⟳ 3 (2026-09-23, backlog #176, r1 M2): THE MEANING OF `review` CHANGED, WHICH IS WHAT A SCHEMA
# VERSION IS FOR. Before the cutover it was the basename of the wrapper's SCRATCH `--out`; from
# here it is the review's durable filename, the key `check-review-rounds.verdict_problems` joins
# on. Left at 2 the two eras were indistinguishable to any reader — measured over the corpus at
# this commit, 99 records already carried `schema: 2` — so the era boundary was prose with nothing
# in the data behind it, and deleting the prose went green everywhere. The consumer now reads this
# number instead of a date in a comment. `refused` (below) arrives in the same version.
VERDICT_SCHEMA = 3


# ⛔ **THE RESERVED-DEVICE-NAME RULE WAS RETIRED HERE — r2 Claude half, M2, A RATCHET FALL.** The
# r2 Low added `_RESERVED_NAMES` and `review_id.split("-")[0].upper() not in _RESERVED_NAMES`, and
# it was WRONG IN BOTH DIRECTIONS AND GUARDED A PLATFORM THIS REPO'S CI NEVER RUNS. The Windows
# reservation keys on the filename base — the portion before the FIRST PERIOD — so a hyphen token
# is not the rule it names. Measured on the delivered function before removal:
#
#     aux-tokens-r1-codex       accepted=False   ← a legitimate id, REFUSED before dispatch
#     com1-migration-r1-codex   accepted=False   ← a legitimate id, REFUSED
#     prn-cache-r1-claude       accepted=False   ← a legitimate id, REFUSED
#     CON.md-r1-codex           accepted=True    ← genuinely reserved on Windows, ADMITTED
#     NUL.json-r1-codex         accepted=True    ← genuinely reserved, ADMITTED
#
# And its stated justification — *"this repo's mutation harness already stages trees on more than
# one platform"* — is false: `grep -rn "runs-on" .github/workflows/` is `ubuntu-latest` three times
# and nothing else, and the second platform is a developer's macOS machine. Neither reserves these
# names. ⚠ The over-refusal side was the LIVE one: such an id was a `CANNOT RUN` before dispatch,
# fail-closed so no spend, but a paid review that would not start for a reason that is not real.
# Its one case asserted the incorrect behaviour and its mutation was killed THROUGH that case, so
# the guard was green about a property the code did not have — repairing the token would have kept
# a rule protecting nothing measured. `EXPECTED_MUTATIONS["scripts/codex-review.py"]` records the
# same reason at the other site. The whitespace, `%2f`/`%5c`, drive-letter and length rules stay.

# The cap on a single path component. ⚠ 255 is the common filesystem limit and the id gains
# `.verdict.json` (13) on one of its two destinations, so the cap is set below it. The SUITE pins
# 200 and 201 as literals — an expectation written through this constant would move with it, which
# is the self-agreeing-constant hole `TRUSTED_SCHEMA` was caught in.
MAX_ID_LEN = 200


def segment_problem(review_id: str) -> "str | None":
    """The RULE `review_id` breaks, in that rule's own words; None when it breaks none. PURE.

    ⚠ **r2 Claude half, M3 — A REFUSAL MUST NAME THE RULE THAT WAS ACTUALLY BROKEN.** This was a
    bare predicate, and `review_identity` answered every rejection with one fixed sentence
    enumerating `/`, `\\` and the relative components. Measured: all five shapes the r2 Low added —
    leading whitespace, trailing whitespace, a reserved name, a drive letter, a percent-encoded
    separator, an over-length stem — were refused with a sentence naming three rules none of them
    broke, on the diagnostic path of a CANNOT RUN, which this repo's own rule says must say what
    was wrong. The reason is returned BY the check rather than restated beside it, so the
    enumeration cannot diverge from the rules a second time.

    ⛔ **ORDER IS PART OF THE ANSWER.** The separator rule is asked FIRST so that
    `docs/reviews/codex/x-r1-codex.md`, which is two mistakes at once, is answered about the path
    rather than about the extension — being told about `.md` while the wrapper silently files two
    levels down is the less useful half.

    True when `review_id` is ONE path component and cannot traverse out of it. PURE.

    ⛔ r1 H1. `check-review-rounds.PATTERNS` spells the subject `(?P<subject>.+)`, which matches
    `/` and `..` — correct for ITS job, which is recognising filenames that already exist, and
    wrong as the only constraint on a string this wrapper `os.path.join`s into two destinations it
    then WRITES. Measured at `4c29fe25`, all three accepted with a valid writer:

      `../foo-r1-codex`              -> docs/reviews/foo-r1-codex.md — THE ARTIFACT ROOT, the one
                                        place `promotion_path`'s docstring calls unreachable and
                                        `quarantine()` moves files out of, and a verdict outside
                                        `verdicts/` where `read_verdicts` globs, so CI sees nothing
      `docs/reviews/codex/foo-…`     -> two levels down, where `review_files` (ONE level) cannot
                                        see it: the round reads as having one reviewer
      `../../escape-r1-codex`        -> out of `docs/reviews/` entirely

    ⚠ THE CONSTRAINT BELONGS HERE, NOT IN THE GRAMMAR. Tightening `check-review-rounds.parse`
    would change what the consumer recognises on disk, which is a different question and is
    already right. This is the WRAPPER'S INPUT being validated at the one gate every derivation
    passes through: `main` refuses before `verdict_path` or `promotion_path` is ever called, so
    neither needs a second containment rule of its own — and a second one is how this repo's
    most-repeated defect starts.

    ⚠ Both separators, not `os.sep` alone: a `\\` is a separator on one platform and an ordinary
    character in a filename on the other, and an id is not the place to let that decide.
    """
    if not review_id:
        return "it is empty"
    if "/" in review_id or "\\" in review_id:
        return "it contains a path separator (`/` or `\\`)"
    if review_id in (".", ".."):
        return "it is a relative path component (`.` or `..`)"
    # ⟳ **r2 Codex half, Low — THREE MORE SHAPES THAT PASSED THE RULES ABOVE**, each measured
    # against the delivered function. None traverses out of the directory, so none is the r1 H1
    # defect; each makes the id a filename that is nonportable or expensive to discover later.
    #   ` x-r1-codex`      leading/trailing whitespace — survives `os.path.join`, is invisible in a
    #                      terminal listing, and a reader who retypes the id gets a DIFFERENT file
    #   `x%2Fy-r1-codex`   a percent-encoded separator — harmless here, but it is a separator the
    #                      moment the name reaches anything that decodes, and the join key is read
    #                      by CI and quoted in PR bodies
    #   `C:foo-r1-codex`   a drive-letter prefix: an ordinary filename on POSIX, a PATH on Windows
    # ⚠ A FOURTH, the reserved device name, was RETIRED by r2 M2 — see the note above `MAX_ID_LEN`.
    # ⚠ And a LENGTH cap, `MAX_ID_LEN`, whose two sides the suite pins as literals.
    if review_id != review_id.strip():
        return "it has leading or trailing whitespace"
    if "%2f" in review_id.lower() or "%5c" in review_id.lower():
        return "it contains a percent-encoded path separator (`%2f` or `%5c`)"
    if len(review_id) > MAX_ID_LEN:
        return f"it is {len(review_id)} characters, over the {MAX_ID_LEN}-character cap"
    if len(review_id) > 1 and review_id[1] == ":":
        return "it carries a drive-letter prefix, which is an ordinary filename here and a PATH "\
               "on Windows"
    return None


def review_identity(review_id: str) -> "tuple[str | None, str | None]":
    """`(writer, None)` for an id the FILING GRAMMAR can classify; `(None, refusal)` otherwise. PURE.

    ⛔ THE GRAMMAR IS `check-review-rounds.parse`, IMPORTED AT THE TOP OF THIS FILE. That module is
    the consumer: it pairs halves by `(subject, round)` and joins testimony to a review by filename.
    A private regex here would be a second implementation of exactly the rule the two ends of this
    join share — this repo's most-repeated defect, 17 measured instances — so the writer is READ OUT
    of the grammar's own answer rather than sliced off the end of the string.

    ⚠ AN ID IT CANNOT CLASSIFY IS A CANNOT-RUN, NEVER A DEFAULT. Defaulting to `codex` would file a
    review under a writer nobody named, and the whole point of this change is that an identity
    nobody supplied cannot be guessed correctly. The refusal names BOTH accepted shapes, because a
    caller who got the shape wrong needs to see the shape.

    ⚠ **AND THE SEGMENT REFUSAL NAMES THE RULE THAT WAS BROKEN, NOT A FIXED LIST OF THREE — r2
    Claude half, M3.** The sentence below used to enumerate `/`, `\\` and the relative components
    whatever the id had done, so five of the seven rules answered with three rules the caller had
    not broken. `segment_problem` returns the reason; nothing here restates it.

    ⚠ `coordinator` PARSES AND IS STILL REFUSED. `parse` accepts it — a coordinator document is a
    real thing filed in `docs/reviews/coordinator/` — but it ADJUDICATES the two halves and is not
    one, which is why `HALVES` excludes it. This wrapper dispatches a review half; promoting one
    under a coordinator name would make a round look complete with one reviewer and its own summary.

    ⚠ THE PATH CHECK COMES FIRST (r1 H1). `docs/reviews/codex/foo-r1-codex.md` is two mistakes at
    once, and being told about the extension while the wrapper silently files two levels down is
    the less useful half of the answer.
    """
    problem = segment_problem(review_id)
    if problem is not None:
        return None, (
            f"CANNOT RUN — --review-id {review_id!r} is a NAME, not a path, and it is not usable "
            f"as one: {problem}. The wrapper chooses the directory "
            f"itself — `docs/reviews/<writer>/` for the review and `docs/reviews/verdicts/` for "
            f"its testimony — from the WRITER in the id, so a path here does not point the "
            f"promotion somewhere, it relocates it: `../x-r1-codex` files the half at the artifact "
            f"ROOT, the no-legitimate-writes zone `quarantine()` moves files out of, and puts the "
            f"verdict where CI does not look; `docs/reviews/codex/x-r1-codex` files it two levels "
            f"down, where check-review-rounds.py cannot see it and the round reads as having one "
            f"reviewer. Pass the stem alone. TREAT THIS AS NOT RUN.")
    if review_id.endswith(".md"):
        return None, (
            f"CANNOT RUN — --review-id is a STEM and must be given without the .md extension: "
            f"pass `{review_id[:-3]}`, not `{review_id}`. The wrapper appends the extension "
            f"itself, so the promoted review and its testimony cannot disagree about the name.")
    got = parse_review_name(f"{review_id}.md")
    if got is None:
        return None, (
            f"CANNOT RUN — --review-id {review_id!r} is not a review name this repository can "
            f"file. check-review-rounds.py accepts exactly two shapes:\n"
            f"  <subject>-r<N>-<writer>    e.g. observer-log-owner-r5-codex\n"
            f"  <subject>-<writer>-r<N>    e.g. observer-log-owner-codex-r5\n"
            f"where <writer> is codex or claude. An id that cannot be classified is NOT filed "
            f"under a default writer — the identity has to be supplied, not guessed. "
            f"TREAT THIS AS NOT RUN.")
    _subject, _round, who = got
    if who not in HALVES:
        return None, (
            f"CANNOT RUN — --review-id {review_id!r} names `{who}`, which is not a review HALF. "
            f"A coordinator document adjudicates the two halves and is not one of them, so "
            f"check-review-rounds.py would not pair it: promoting a half under that name makes a "
            f"round read as complete with one reviewer and its own summary. "
            f"Accepted writers: {', '.join(HALVES)}. TREAT THIS AS NOT RUN.")
    return who, None


def review_filename(review_id: str) -> str:
    """The FILENAME a review id is filed under. PURE.

    ⭐ ONE SPELLING, AND THAT IS THE WHOLE POINT OF THE FUNCTION EXISTING. Two things must be the
    same string or the mechanism is decorative: the basename this wrapper PROMOTES the review to,
    and the `review` field its testimony carries — which `check-review-rounds.verdict_problems`
    joins against `{p.name for p in paths}`, the filenames actually on disk. Deriving them
    separately is how the old code came to write `"review": "r.md"` beside a real review filed
    under its real name, and a join key that names nothing reports nothing.
    """
    return f"{review_id}.md"


def verdict_path(review_id: str) -> str:
    """Where this run's testimony goes. PURE, and DERIVED FROM NOTHING BUT THE SUPPLIED ID.

    Inside the repo — not beside `--out`, which the documented safe call shape puts OUTSIDE it
    precisely so a stray write cannot reach an artifact. A verdict written there is invisible to
    CI, which is the whole failure the verdict mechanism exists to fix.

    ⛔ THERE IS NO `--out` HERE ANY MORE, AND NO OVERRIDE. The previous version took the scratch
    path and stripped its extension, so the documented `--out "$(mktemp -d)/r.md"` shape named every
    review in the repository `r`. Four rounds of fixes to that namespace — a tracked-file refusal,
    then a run token over the commit, then the tree, then its width — each corrected the instance in
    front of it and left the root alone: the name was being derived from something that is not the
    review's name. An id supplied by the caller needs no allocator, because two different reviews
    are two different ids and the SAME review re-run is the same run.
    """
    return os.path.join(REPO_ROOT, VERDICT_DIR, f"{review_id}.verdict.json")


def refusal_verdict_path(review_id: str) -> str:
    """Where a REFUSAL's own testimony goes — NEVER the path it is protecting. PURE.

    ⛔ **r4 M5, RESTORED AFTER BEING RETIRED WITH THE WRONG SUBJECT (r1 B1).** This function existed
    on master, was deleted by backlog #176 along with the `--out`-derived namespace, and the
    retirement argument covered the ALLOCATOR while the hazard it guarded was never about
    allocation. The retired manifest entry states it verbatim: *"the refusal testifies to the very
    path it is protecting, destroying it"*. That invariant is independent of how the name is
    derived, so deleting the derivation left it unguarded — and the same commit added a NEW refusal
    (the promotion target already exists) that violated it.

    MEASURED at `4c29fe25`, driven end to end: re-dispatching an id whose review is already filed
    took the refusal path, the refusal returned through `emit`, `write_verdict` opened `"w"`, and a
    committed `{"gate_ran": true, …}` became `{"gate_ran": false, "reason": "refused: …"}`. The
    refusal changed nothing about the review — and destroyed the only surviving proof that a real
    gate had ever run over it. `check-review-rounds.verdict_problems` then reported 1 problem
    telling the reader to DELETE a genuine adversarial review.

    ⚠ `check-review-recorded.py` CANNOT SEE THIS AND MUST NOT BE RELIED ON. It selects a branch's
    verdicts with `--diff-filter=A`; an overwritten file is **M**, not **A**, so the destruction is
    invisible to the one guard a reader would expect to notice it.

    ⚠ THE SEPARATE PATH IS ONLY HALF THE FIX, AND THE OTHER HALF IS THE `refused` FIELD, NOT THIS
    NAME. A refusal record still names the review it is about, so a consumer globbing `*.json`
    would read it as testimony that the gate did not run and accuse the filed review all over
    again. Two concerns, two mechanisms, deliberately: this path stops the WRITE destroying
    evidence; `verdict_record(refused=True)` stops the READ misinterpreting it. Keying the
    consumer on this filename instead would be a second implementation of the naming rule.
    """
    return os.path.join(REPO_ROOT, VERDICT_DIR, f"{review_id}.refused.verdict.json")


def testimony_path(review_id: str, *, refused: bool) -> str:
    """The path THIS RUN's testimony is written to. PURE, and the only place the choice is made.

    ⭐ ONE SELECTION, SO A NEW REFUSAL CANNOT FORGET IT. `emit` is already the single exit from
    `main`; making it ask this function rather than carry an `if` of its own means the rule lives
    where a case can drive both directions and a mutation can invert it. The alternative — the
    branch inline at the one call site — is exactly the shape r4 M5 was filed against the first
    time, and it survived retirement precisely because nothing held it in place.
    """
    return refusal_verdict_path(review_id) if refused else verdict_path(review_id)


def promotion_path(review_id: str, who: str) -> str:
    """Where the captured review is FILED, durably: `docs/reviews/<writer>/<review-id>.md`. PURE.

    ⚠ ONE LEVEL DOWN, NOT THE ARTIFACT ROOT, and the reason is mechanical rather than aesthetic:
    `watched_dirs` snapshots `docs/reviews` NON-RECURSIVELY, and on the failure path `quarantine()`
    MOVES anything that appeared at that top level out of the repository. A promotion written there
    would be indistinguishable from the agent's own guessed write. It is also the layout
    `check-review-rounds.review_files` already reads, so nothing downstream changes.
    """
    return os.path.join(REPO_ROOT, REVIEW_ROOT, who, review_filename(review_id))


def resolve_out(out_path: str, cwd: "str | None" = None) -> str:
    """Where `--out` really lands: `realpath` of the JOINED path, nothing normalised first.

    ⛔ backlog #121 r2 X3 (PR #439). `abspath` collapses `alias/..` LEXICALLY, before `realpath`
    can follow `alias`, so `scratch/alias/../victim.md` with `alias -> docs/reviews/claude/sub`
    read as `scratch/victim.md` while the file landed in `docs/reviews/claude/`. Measured end to
    end: a filed review overwritten, rc 0, no intrusion reported. `main` resolves `--out` ONCE
    with this, and the refusal, the watch and the overwrite check all read that one answer.
    """
    return os.path.realpath(os.path.join(cwd or os.getcwd(), out_path))


def same_dir_or_inside(path: str, tree: str, stat=os.stat) -> bool:
    """Is `path`, or any EXISTING ancestor of it, the directory `tree` — by identity? IMPURE.

    ⛔ backlog #121 r3 M3 (PR #439). `realpath` follows symlinks but does not fold case, so on
    macOS's case-insensitive volume `Docs/Reviews/claude/x.md` named `docs/reviews/claude/` without
    matching it as text. The filesystem's own answer to "is this the same directory" is
    `(st_dev, st_ino)`, so that is what is compared — every existing ancestor against the tree,
    which is true on any volume, whatever folds or aliases the spelling. A tree that does not exist
    yet has no identity and matches nothing here; the lexical rule beside it still covers it.
    `stat` is injectable so a case can model a case-folding volume on a case-sensitive one.
    """
    try:
        t = stat(tree)
    except OSError:
        return False
    p = path
    while True:
        try:
            st = stat(p)
            if (st.st_dev, st.st_ino) == (t.st_dev, t.st_ino):
                return True
        except OSError:
            pass
        parent = os.path.dirname(p)
        if parent == p:
            return False
        p = parent


def write_capture(path: str, text: str) -> None:
    """Write `text` to `path` by EXCLUSIVE creation and an atomic rename. RAISES on failure.

    ⛔ backlog #121 r4 X2/X3 (PR #439). `open(--out, "w")` follows whatever entry is at `--out`:
    measured, a HARD LINK from the scratch path to a filed review truncated that review, and a
    SYMLINK planted at `--out` while the run was in flight was followed into the artifact tree —
    both rc 0, no intrusion reported. So the capture never opens the entry: it is written to a new
    file in the same directory (`O_CREAT | O_EXCL`, plus `O_NOFOLLOW` where the platform has it),
    and `os.replace` puts that file in the entry's place. A link, hard or symbolic, is REPLACED,
    never written through. Whether a PRE-EXISTING `--out` may be replaced at all is still
    `overwrite_refusal`'s decision, taken before the run.
    """
    d = os.path.dirname(path) or "."
    os.makedirs(d, exist_ok=True)
    flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL | getattr(os, "O_NOFOLLOW", 0)
    for _ in range(100):
        tmp = os.path.join(d, f".{os.path.basename(path)}.{secrets.token_hex(8)}.tmp")
        try:
            fd = os.open(tmp, flags, 0o644)
            break
        except FileExistsError:
            continue
    else:
        raise FileExistsError(f"no free temporary name beside {path}")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            f.write(text)
        os.replace(tmp, path)
    except BaseException:
        try:
            os.unlink(tmp)
        except OSError:
            pass
        raise


def master_out_refusal(out_path: str, root: "str | None" = None) -> "str | None":
    """origin/master's `out_location_refusal`, VERBATIM, over `root` (default `REPO_ROOT`), or None.

    ⛔ backlog #121 r7 X1 (PR #439): KEPT, NOT RE-DERIVED. Two consecutive folds re-derived this
    rule from a different resolution, and each dropped a route master covered — a top-level
    symlinked `docs/reviews` (r6), then a symlink NESTED inside it (r7), both accepted here and
    refused by master. So master's lexical rule runs as it was, on the path AS TYPED, and
    `out_location_refusal` refuses whenever it does: this branch can refuse more than master,
    never less, whatever the path shape. The one change is `root`, so it covers the reviewed
    checkout too (r1 C2); with `root` omitted it is master's function exactly.

    PURE — no filesystem, no `realpath`. ⚠ LEXICAL, ON `abspath`: the path is judged by its
    ROUTE, which is what a resolved path loses. The identity rule beside it covers what a
    spelling cannot (`alias/..`, case and NFD variants, the checkout outside `docs/reviews`).
    """
    tree = os.path.join(REPO_ROOT if root is None else root, REVIEW_ROOT)
    here = os.path.dirname(os.path.abspath(out_path)) or "."
    if here != tree and not here.startswith(tree + os.sep):
        return None
    return (f"CANNOT RUN — --out is inside the artifact tree: {out_path}\n"
            f"  --out is a SCRATCH path and the documented shape puts it outside the repository "
            f"(`--out \"$(mktemp -d)/r.md\"`).\n"
            f"  Its directory becomes a WATCHED root, so on the failure path quarantine() would "
            f"move a concurrent\n"
            f"  review half out of the repository — measured, backlog #92 — and on the success "
            f"path the wrapper\n"
            f"  accuses itself of its own promotion. The durable copy is what --review-id names; "
            f"--out never needs\n"
            f"  to be in {REVIEW_ROOT}. TREAT THIS AS NOT RUN.")


def out_location_refusal(out_path: str, reviewed: "str | None" = None,
                         stat=os.stat) -> "str | None":
    """Refuse an `--out` that master refuses OR the identity rule refuses; the first refusal, or
    None. Takes `--out` AS TYPED — master's rule reads its route, the identity rule resolves it.

    ⛔ backlog #121 r7 X1 (PR #439): PARITY BY CONSTRUCTION. `master_out_refusal` is origin/master's
    rule kept verbatim and applied to both checkouts; `identity_out_refusal` is this branch's. A
    case runs a table of path shapes through both and asserts every refusal by master is one here.
    """
    refusals = [master_out_refusal(out_path, r) for r in (REPO_ROOT, reviewed) if r]
    refusals.append(identity_out_refusal(out_path, reviewed, stat))
    return next((r for r in refusals if r), None)


def identity_out_refusal(out_path: str, reviewed: "str | None" = None,
                         stat=os.stat) -> "str | None":
    """Refuse an `--out` inside either checkout by identity, or None. Reads the filesystem
    (`realpath`, and `stat` for identity — backlog #121 r3).

    ⛔ **r1 M5: THE SAFETY ARGUMENT WAS TRUE ONLY UNDER A CONDITION NOTHING ENFORCED.** Three texts
    assert that `quarantine()` cannot reach a promoted half because `dir_snapshot` is
    NON-RECURSIVE. Non-recursion is not what makes that true: `watched_dirs` starts with
    `os.path.dirname(--out)`, so an `--out` inside `docs/reviews/codex/` makes that writer
    directory a WATCHED ROOT and recursion never enters into it.

    MEASURED by the r1 reviewer against this branch: a failing run with `--out` in
    `docs/reviews/codex/`, beside a concurrently promoted half, reported that half as
    *"CREATED during the run (writer unattributed)"* and `quarantine()` MOVED IT OUT OF THE
    REPOSITORY — backlog #92's disaster reproduced against the new layout, on the FALLBACK path,
    i.e. against the very review being written to replace the failed one. A milder second drive
    showed the wrapper's own promotion accusing itself.

    So the condition is enforced rather than assumed, and the three claims now name it. ⚠ It
    refuses nothing legitimate: the documented shape is `--out "$(mktemp -d)/r.md"`, OUTSIDE the
    repository entirely, and the durable copy is what `--review-id` names.

    ⟳ backlog #121 r2–r4: RESOLVED, THEN COMPARED BY IDENTITY, OVER THE WHOLE CHECKOUT. A lexical
    check was the hole twice — an `alias/..` path is where the symlink says, and `DOCS/REVIEWS` on a
    case-folding volume is `docs/reviews` — so the answer is the filesystem's, not the string's.
    ⚠ Not covered, stated rather than hidden: a directory SWAPPED for a link between this check and
    the write, and bind-mount aliases (not exercised).
    """
    # ⟳ backlog #121 r1 C2: the REVIEWED checkout too. The agent runs at the reviewed root
    # (`run_codex(cwd=…)`), so that is where it guesses its way into `docs/reviews/`; the files this
    # wrapper FILES stay under `REPO_ROOT`, so both checkouts are refused. r2: `--out` is resolved
    # by `resolve_out`, through every symlink before `..` (r2 X3).
    # ⛔ backlog #121 r4 X1 (PR #439): ONE RULE, BY IDENTITY, OVER THE WHOLE CHECKOUT. Comparing
    # against `docs/reviews` needed that directory to exist to have an identity, and its text
    # spelling to match when it did not: `<B>/DOCS/REVIEWS/claude/x.md` in a checkout with no
    # `docs/reviews` yet was written into the artifact tree, rc 0 (and an NFD spelling likewise).
    # Scratch output belongs OUTSIDE the repository, so the rule needs no spelling at all: refuse
    # when any EXISTING ancestor of the resolved --out is, by (st_dev, st_ino), this file's
    # checkout or the reviewed one — both of which exist, so both have an identity.
    # `same_dir_or_inside` already skips the components that do not exist yet, so the nearest
    # existing ancestor is the first one it compares.
    # Grepped first: no caller or document passes an in-repo --out outside `docs/reviews`.
    # ⛔ backlog #121 r6 X1 (PR #439): AND EACH CHECKOUT'S RESOLVED `docs/reviews`. A checkout whose
    # `docs/reviews` is already a symlink OUT of it resolves an --out through that link to a path
    # inside neither checkout, so the identity rule alone passed it: rc 0, a filed review
    # overwritten, no intrusion. master refused it by comparing against the resolved tree, and r4
    # dropped that comparison. Where `docs/reviews` does not exist it has no identity and adds nothing.
    here = os.path.dirname(resolve_out(out_path))
    roots = [r for r in (REPO_ROOT, reviewed) if r]
    roots += [os.path.realpath(os.path.join(r, REVIEW_ROOT)) for r in roots]
    if not any(same_dir_or_inside(here, root, stat) for root in roots):
        return None
    return (f"CANNOT RUN — --out is inside the artifact tree or a checkout that holds one: "
            f"{out_path}\n"
            f"  --out is a SCRATCH path and the documented shape puts it outside the repository "
            f"(`--out \"$(mktemp -d)/r.md\"`).\n"
            f"  Its directory becomes a WATCHED root, so on the failure path quarantine() would "
            f"move a concurrent\n"
            f"  review half out of the repository — measured, backlog #92 — and on the success "
            f"path the wrapper\n"
            f"  accuses itself of its own promotion. The durable copy is what --review-id names; "
            f"--out never needs\n"
            f"  to be in {REVIEW_ROOT}. TREAT THIS AS NOT RUN.")


def overwrite_refusal(path: str, *, exists: bool, allow_overwrite: bool,
                      what: str) -> "str | None":
    """The refusal for replacing an existing artifact, or None. PURE — `exists` is passed IN.

    ⭐ ONE POLICY FOR BOTH ARTIFACTS A RUN WRITES: the scratch capture (`--out`) and the PROMOTED
    review. They used to be governed by an inline `if` in `main` that no case could reach; adding a
    second inline `if` for the promotion would have been two copies of one rule, in the file whose
    own header records what two copies of one rule cost it twice.

    ⚠ THE RULE IS SEPARATE FROM THE FETCH, the shape this repo has paid for fusing: a caller asks
    the filesystem and hands the answer here, so every direction is drivable from a case without
    the world the question needs.

    It refuses by DEFAULT and yields to `--allow-overwrite`, because replacing a filed review is a
    decision someone can be seen making on the command line, and the failure being prevented is an
    accident — four models overwrote one committed review in turn and its verdict flipped from NO
    to YES between two reads.

    ⚠ ONE CLAUSE PER LINE, AND THAT IS A HARNESS CONSTRAINT RATHER THAN A STYLE. Mutation anchors
    bind by TEXT and are refused when two entries share one, so three clauses on a single `if` can
    carry only one mutation between them — measured elsewhere in this repo as three entries sharing
    an anchor, the manifest refused, and `--mutate .` returning before staging a single case.
    """
    if not exists:
        return None
    if allow_overwrite:
        return None
    return (f"REFUSING — {what} already exists: {path}\n"
            f"  A filed review is an artifact; replacing it silently is what this check exists to\n"
            f"  stop (measured: four models overwrote one file in turn, and its verdict flipped\n"
            f"  from NO to YES between two reads).\n"
            f"  Choose a different --review-id (or --out), or pass --allow-overwrite deliberately.")


def promote(body: str, dest: str, *, allow_overwrite: bool) -> "str | None":
    """File the captured review at `dest`. Returns an error string, or None on success.

    ⚠ IT ASKS THE FILESYSTEM AGAIN RATHER THAN TRUSTING `main`'s PRE-FLIGHT. The pre-flight exists
    to refuse BEFORE a model is paid for, which is the useful moment; but a review run is minutes
    long and a concurrent half can file under the same name inside that window. Both call the SAME
    rule — `overwrite_refusal` — so this is one policy asked twice, not two policies.

    ⚠ A FAILURE HERE IS NOT A SILENT ONE. The capture still exists at `--out`; the caller is told
    where, and the run reports that the gate RAN and the artifact was not filed, which are two
    different facts and are recorded as two different fields.
    """
    refusal = overwrite_refusal(dest, exists=os.path.exists(dest),
                                allow_overwrite=allow_overwrite, what="the promoted review")
    if refusal:
        return refusal
    try:
        os.makedirs(os.path.dirname(dest) or ".", exist_ok=True)
        with open(dest, "w", encoding="utf-8") as f:
            f.write(body)
        return None
    except OSError as exc:
        return f"{exc}"


def verdict_record(*, gate_ran: bool, exit_code: int, review_id: str, reason: str,
                   model: "str | None" = None, attempts: "list[str] | None" = None,
                   intrusions_seen: "list[str] | None" = None,
                   head: "str | None" = None, dirty: "dict[str, str] | None" = None,
                   prompt: "str | None" = None, refused: bool = False,
                   tree: "str | None" = None,
                   loosening_answers: "dict[str, str] | None" = None,
                   started_at: "str | None" = None, ended_at: "str | None" = None,
                   effort: "str | None" = None) -> dict:
    """The testimony, as data. PURE — no clock, no filesystem, so a case can assert every field.

    `gate_ran` is the load-bearing field and is stated SEPARATELY from `exit_code`, not derived
    from it by the reader. A reader that re-derives the verdict from a number is a second
    implementation of the rule, and this project has measured what those do.

    ⭐ `review` IS THE CI JOIN KEY, AND IT COMES FROM THE SUPPLIED ID — backlog #176. It used to be
    `os.path.basename(out_path)`, i.e. the basename of a SCRATCH file, while
    `check-review-rounds.verdict_problems` joins it against the review filenames actually on disk.
    Under the documented `--out "$(mktemp -d)/r.md"` shape that key was the string `r.md` for every
    review in the repository, so a testimony saying the gate did not run could sit beside the review
    it is about and match nothing: measured, 0 problems reported where the real name reports 1.
    ⚠ THE CORPUS FIGURE THAT STOOD HERE IS DELETED RATHER THAN CORRECTED (r1 M3). It read
    *"183 verdicts, 58 not filed"*; the count was **184** at base and at head, so it was wrong when
    it was written and it was copied rather than re-derived into three further places. And the
    denominator moves on every run, so a frozen copy inside a shipped script is stale by
    construction — the *document inside the corpus it measures* shape. `check-review-rounds.py`
    PRINTS both counts live on every run; read them there. ⚠ `--verdict` could NOT
    fix that and is retired — it overrode the verdict's own FILENAME and was never passed here at
    all, so a caller naming their testimony deliberately still wrote a record keyed by scratch.
    The spelling is `review_filename`'s, shared with the promotion, so the two cannot drift.

    `head` and `dirty` describe WHAT was reviewed; `reviewed_state` below gathers them, from the
    checkout `tree` names (backlog #121 — a head with no tree beside it cannot be checked). `head` is
    always present, `None` when it could not be established — an absent field and a null one read
    the same to a downstream `.get()`, but only the null one distinguishes "no answer" from "old
    schema" when a human opens the file.

    ⛔ `dirty is None` AND `dirty == {}` ARE DIFFERENT ANSWERS, and `dict(dirty or {})` erased the
    difference — r11 Medium. `None` means the wrapper could not describe the tree; `{}` means it
    looked and the tree was clean. Collapsing them made a failed measurement read as a clean tree,
    which is how the gate came to accuse the author who held their fixes back.

    `prompt` is the r11 High that no mechanism can close, recorded rather than hidden: the entries
    in `dirty` are the whole working tree (`add -A`, no pathspec), so they say what was IN the tree
    at dispatch, not what the round's prompt covered. A guarded file merely dirty at dispatch is
    credited by every reviewer dispatched against that tree. The wrapper cannot know what a reviewer
    READ — no representation can — so the honest move is to record the prompt the run was dispatched
    with and let a human see the scope those entries were taken under.

    ⛔ `refused` IS WHAT SEPARATES "THIS RUN DID NOT RUN THE GATE" FROM "NO GATE RAN FOR THIS
    REVIEW" (r1 B1). A refusal — the artifact already exists, so nothing was attempted — carries
    `gate_ran: false` because that is true of the run, and names the review because that is what it
    is about. Read without this field the two sentences are one, and a consumer joining on `review`
    concludes that a filed review has no gate behind it, which is the opposite of what a refusal
    means: the artifact exists *because* an earlier run produced it. It is a FIELD rather than a
    filename rule so the evidence carries its own meaning; `refusal_verdict_path` is the separate
    concern of not destroying the record next door.
    """
    rec = {
        "schema": VERDICT_SCHEMA,
        "tool": "codex-review",
        "gate_ran": bool(gate_ran),
        "refused": bool(refused),
        "exit_code": int(exit_code),
        "review": review_filename(review_id),
        "model": model,
        "reason": reason,
        "attempts": list(attempts or []),
        "intrusions": list(intrusions_seen or []),
        "head": head,
        "tree": tree,
        "dirty": None if dirty is None else dict(dirty),
        "prompt": prompt,
    }
    # backlog #508: present only when the review was read for answers, so an older record is unchanged.
    if loosening_answers is not None:
        rec["loosening_answers"] = dict(loosening_answers)
    # wave 2 P-T (spec §7): WHEN the Codex run happened, taken by `main` around its loop over models.
    # Each key only when passed, as above: a refusal before the loop ran nothing and has no span, and
    # `record-review-verdict.py` (a Claude half) builds its record here and passes neither.
    if started_at is not None:
        rec["started_at"] = started_at
    if ended_at is not None:
        rec["ended_at"] = ended_at
    # backlog #1052: the reasoning effort Codex was ASKED for, only when the codex program was
    # started (r2 CX-3): one that failed or timed out was started, one that is not on the PATH was not.
    if effort is not None:
        rec["effort"] = effort
    return rec


def utc_stamp() -> str:
    """Now, UTC, ISO 8601 to the second with a `Z` — the P-T fields' one format."""
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


# ── backlog #508: THE REVIEWER'S ANSWERS TO THE MERGE GATE'S FLAGGED LINES — the ONE parser ──────────
# `check-merge-ready.py --flagged-block` lists the lines its syntactic detector flags; the reviewer
# answers them in ONE section at the end of the review: a line that is exactly `## Loosening answers`,
# then one line per id, `LOOSENING-CHECK <12-hex id>: not a loosening` or
# `LOOSENING-CHECK <id>: finding: <text>`, then the `VERDICT:` line. Both recorders (this wrapper for
# Codex, and `record-review-verdict.py` for a Claude half) copy them into the verdict through this
# function, and the merge gate reads them from there.
# ⟳ r2 REDESIGN (Codex 2, 4, 6, and r1's CLAUDE M1 / m4 — ONE class): r1 read answers out of FREE TEXT,
# skipping fences and comments and reading any mention as dissent, and each patch opened the next hole —
# a comment reopened on its closing line exposed a quoted assent, prose naming an id became a permanent
# finding, a wrapped dissent was lost. Now nothing outside the section is read at all, and inside it every
# non-blank line must be an exact answer. ⛔ FAILS CLOSED: if ANY line there is anything else, the whole
# section is MALFORMED — no assent, and every id it names, in any case, is a finding.
# ⟳ r3 CLAUDE m1: exactly ONE heading; a second, or an id named after the `VERDICT:` line, is malformed.
# ⚠ BOUND: a dissent written only OUTSIDE the section is not seen, so it does not hold the line by
# itself; the review gave no answer either, and only another review's exact assent can clear the line.
LOOSENING_SECTION = "## Loosening answers"
ANSWER_LINE = re.compile(r"LOOSENING-CHECK ([0-9a-f]{12}): (?:(not a loosening)|finding: \S.*)")
HEX_ID = re.compile(r"(?i)(?<![0-9a-f])[0-9a-f]{12}(?![0-9a-f])")


def loosening_answers(text: str) -> "dict[str, str]":
    """PURE. {id: "not a loosening" | "finding"} from the review's ONE `## Loosening answers` section."""
    lines = [l.rstrip() for l in text.split("\n")]
    starts = [n for n, l in enumerate(lines) if l == LOOSENING_SECTION]
    if not starts:
        return {}
    tail = lines[starts[0] + 1:]
    section, rest = [], []
    for n, line in enumerate(tail):
        if line.startswith("VERDICT:"):
            rest = tail[n:]
            break
        if line:
            section.append(line)
    # ⟳ r3 CLAUDE m1: the LAST heading was read, so a later one ERASED an earlier section's dissent, and a
    # stray `VERDICT:` cut the section short and dropped the findings after it. A second exact heading, or
    # any id named after the section ends, is MALFORMED: every id after the first heading is a finding.
    findings = {i.lower(): "finding" for l in tail for i in HEX_ID.findall(l)}
    if len(starts) > 1 or any(HEX_ID.search(l) for l in rest):
        return findings
    out: "dict[str, str]" = {}
    for line in section:
        m = ANSWER_LINE.fullmatch(line)
        if m is None:                       # malformed: no assent, every id named a finding
            return findings
        if m.group(2) is None or out.get(m.group(1)) != "finding":
            out[m.group(1)] = "not a loosening" if m.group(2) else "finding"
    return out


def with_flagged_block(prompt: str, block: "str | None") -> str:
    """PURE. The prompt with the merge gate's flagged-lines section appended, if there is one."""
    return f"{prompt}\n\n{block}" if block and block.strip() else prompt


def flagged_block_for(tree: str) -> "tuple[str | None, str]":
    """(the flagged-lines section for `tree`'s branch, a note). IMPURE: runs `tree`'s own
    `check-merge-ready.py --flagged-block`. NEVER blocks the review: on any failure the section is
    None and the note says so — the merge gate then finds no answers and HOLDS, which is fail-closed."""
    script = os.path.join(tree, "scripts", "check-merge-ready.py")
    if not os.path.isfile(script):
        return None, f"no {script}, so no flagged lines were asked about"
    try:
        p = subprocess.run([sys.executable, script, "--flagged-block"], cwd=tree, capture_output=True,
                           text=True, timeout=180, env=unredirected())
    except (OSError, subprocess.SubprocessError) as exc:
        return None, f"--flagged-block did not run ({exc}); the merge gate will HOLD any flagged line"
    if p.returncode != 0:
        return None, (f"--flagged-block exited {p.returncode} ({(p.stderr or '').strip()[:160]}); "
                      f"the merge gate will HOLD any flagged line")
    return p.stdout, (f"{p.stdout.count(chr(10) + '- id ')} flagged line(s) appended to the prompt"
                      if p.stdout.strip() else "no flagged lines")


REDIRECT_VARS = ("GIT_DIR", "GIT_WORK_TREE", "GIT_COMMON_DIR")


def unredirected(env: "dict[str, str] | None" = None) -> dict:
    """PURE given `env`. The environment with git's REPOSITORY-REDIRECTION variables removed.

    ⛔ `git -C <root>` DOES NOT MEAN "the repository at root" — r11 High, and this one was
    demonstrated rather than argued. With `GIT_DIR` exported, `reviewed_state` describes a
    DIFFERENT repository: measured, it returned the other repo's HEAD and fabricated a deletion of
    a file nobody deleted — and an all-zero entry is the one shape the consumer's `is_absent`
    credits without an equality check.

    ⚠ IT IS NOT HYPOTHETICAL AND THAT IS THE POINT. r10 closed the same class for config FILES
    (`GIT_CONFIG_GLOBAL`/`_SYSTEM`/`NOSYSTEM`) and left the env-var door open; during r11 a reviewer
    probing exactly that ran this file's own `--self-test` under an exported `GIT_DIR` aimed at the
    live worktree, and the FIXTURE's `git commit` moved a real branch ref off its pushed merge
    commit onto a scratch fixture commit. Recoverable, and recovered — but the hole was open in the
    fixture as well as in the subject, which is why both call sites use this.

    `GIT_INDEX_FILE` is deliberately NOT stripped: `reviewed_state` sets it on purpose, to a
    throwaway index, and stripping it here would fight its own caller. `GIT_CONFIG_*` is likewise
    left alone in the SUBJECT — r11 measured that `reviewed_state` records exactly what a real
    commit stores under a host clean filter, so neutralising config there would be the defect.
    """
    out = dict(os.environ if env is None else env)
    for var in REDIRECT_VARS:
        out.pop(var, None)
    return out


def reviewed_root(cwd: "str | None" = None) -> str:
    """The top level of the checkout the review is dispatched FROM. IMPURE. Backlog #121.

    ⛔ NOT `REPO_ROOT`. That is where this FILE lives, and the reviewer is handed the working
    directory — `codex exec` is spawned with no `cwd=`, so it reviews the tree the caller stands in.
    MEASURED on PR #295: invoked by its path in the main checkout from inside a linked worktree, the
    wrapper recorded `995d8b2f`, a commit on a different branch, for two rounds.

    ⚠ OUTSIDE A REPOSITORY IT RETURNS THE DIRECTORY ITSELF, never a fallback to `REPO_ROOT`:
    `reviewed_state` then finds no head and records null, which the consumer routes to CANNOT RUN.
    A fallback would put a confident head about the wrong tree back into the record.
    """
    try:
        here = os.path.realpath(cwd or os.getcwd())
    except OSError:
        return os.path.realpath(cwd or ".")
    try:
        p = subprocess.run(["git", "-C", here, "rev-parse", "--show-toplevel"],
                           capture_output=True, text=True, timeout=60, env=unredirected())
    except (OSError, subprocess.SubprocessError):
        return here
    top = p.stdout.strip()
    return os.path.realpath(top) if p.returncode == 0 and top else here


def reviewed_state(repo_root: str) -> "tuple[str | None, dict[str, str] | None]":
    """`(HEAD commit, {uncommitted path: "<mode> <object-id>" the reviewer was handed})`. IMPURE.

    WHY BOTH, and the second one is not decoration. `head` alone answers the question for a clean
    tree. But the documented practice is to hold a round's fixes UNCOMMITTED so the reviewer sees
    the state that will actually merge — measured on backlog #296, where exactly that was done on
    purpose. Under that practice `head` is the commit BEFORE the reviewed fixes, and a downstream
    check reading it alone would accuse the careful author of shipping unreviewed code.

    ⛔ THE TREE ENTRY, NOT THE PATH, AND NOT THE CONTENT ALONE. Two review rounds on this function:
    r1 found that a list of dirty PATHS let "review `lib/x.py` at v2, edit it to v3, commit" pass,
    because the name still matched — the ordinary fix-it-again loop, not an exotic evasion. r2 then
    found that content alone let a MODE-ONLY change through: same bytes, newly executable, credited
    as reviewed. What the reviewer saw is the tree ENTRY — mode and object id — so that is what is
    recorded, and `git` is asked for it rather than reconstructing it here.

    ⚠ NEVER RAISES, and never blocks the review. A wrapper that cannot describe the tree still has
    a gate to run and testimony to file.

    ⛔ THE COST OF FAILING IS STATED IN TWO PLACES, AND IT USED TO BE WRONG IN THREE — r11 Medium,
    found independently by two review lenses. The docstring said a failure costs a `None` head; only
    `rev-parse` honoured that. The other three exits returned a REAL head with an EMPTY map, which
    is byte-identical to a round dispatched against a genuinely clean tree — so a FAILED measurement
    read downstream as "nothing was uncommitted", and the gate then accused the author who had done
    the documented careful thing of shipping unreviewed code. A false accusation indistinguishable
    from a true one. `CLAUDE.md`: a check that cannot reach what it measures must say so.

    So the second element is now `None` — not `{}` — whenever the tree could not be described, and
    `check-review-recorded.classify_verdict` counts a null `dirty` as UNUSABLE, which routes to
    CANNOT RUN rather than to a pass. `{}` keeps its real meaning: the tree WAS clean.
    """
    # ⛔ REQUIRED, no `or REPO_ROOT` default — backlog #121. The default WAS the defect: the one
    # production call passed nothing, so every verdict described the checkout this file is in.
    root = repo_root

    def git(*args: str, env: "dict[str, str] | None" = None) -> "str | None":
        try:
            p = subprocess.run(["git", "-C", root, *args], capture_output=True, text=True,
                               timeout=60, env=unredirected(env))
        except (OSError, subprocess.SubprocessError):
            return None
        return p.stdout if p.returncode == 0 else None

    head = git("rev-parse", "HEAD")
    if head is None:
        return None, None
    # ⛔ ASK GIT WHAT IT WOULD STORE — do not compute it. r2 broke three attempts at doing this by
    # hand: `git diff --name-only` + `hash-object` recorded a symlink as the hash of its TARGET's
    # contents (git stores the link text), omitted untracked files entirely (a new file present at
    # review time then read as never-seen), and carried no MODE, so flipping the executable bit
    # after the round was credited as reviewed — the r1 Blocking in another costume.
    #
    # A throwaway index answers all three at once, in git's own words: `read-tree HEAD` then
    # `add -A` produces exactly the entries a commit would hold, and `diff-index` names the ones
    # that differ from HEAD. `GIT_INDEX_FILE` keeps it out of the real index, which a concurrent
    # agent's `git add` would otherwise collide with (docs/review-method.md, hazard 2).
    dirty: "dict[str, str]" = {}
    try:
        with tempfile.TemporaryDirectory() as td:
            env = dict(os.environ, GIT_INDEX_FILE=os.path.join(td, "index"))
            if git("read-tree", "HEAD", env=env) is None:
                return head.strip(), None
            # ⚠ BEST EFFORT, NOT ALL-OR-NOTHING — r3 Medium. `add -A` fails on an out-of-cone
            # untracked path under a sparse checkout, and returning {} there discarded the entries
            # it HAD staged: one unrelated file turned a full record into no record, and every
            # reviewed file then read as never-seen. A partial record fails CLOSED (unrecorded
            # paths count as unseen); an empty one throws away evidence that exists.
            git("add", "-A", env=env)
            raw = git("diff-index", "--cached", "-z", "--no-renames", "HEAD", env=env)
    except OSError:
        return head.strip(), None
    if raw is None:
        return head.strip(), None
    # Raw `-z` records are `:<srcmode> <dstmode> <srcsha> <dstsha> <status>\0<path>\0`.
    fields = raw.split("\0")
    for i in range(0, len(fields) - 1, 2):
        meta, path = fields[i], fields[i + 1]
        if not meta.startswith(":") or not path:
            continue
        parts = meta[1:].split()
        if len(parts) < 5:
            continue
        # ⚠ A DELETION IS RECORDED, NOT SKIPPED — r3 Medium. The first version dropped all-zero
        # destinations as "no content to credit", so a reviewer who saw a file DELETED left no
        # trace of it and the branch was accused of merging an unreviewed deletion. Absence is a
        # tree state. The zero entry git itself writes here says exactly that, so nothing is
        # invented: the check compares against the same zeros for a path absent from HEAD.
        dirty[path] = f"{parts[1]} {parts[3]}"
    return head.strip(), dirty


def write_verdict(path: str, record: dict) -> "str | None":
    """Write the testimony. Returns an error string, or None on success.

    ⚠ A FAILURE HERE IS A CANNOT-RUN, not a warning. If the verdict cannot be written then nothing
    outside this process can later establish whether the gate ran — which is the exact condition
    this mechanism exists to abolish. The caller turns this into exit 2.
    """
    try:
        os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
        with open(path, "w", encoding="utf-8") as f:
            json.dump(record, f, indent=2, sort_keys=True)
            f.write("\n")
        return None
    except OSError as exc:
        return f"{exc}"


def unwritable_verdict_message(where: str, err: str, rc: int, *, dest: str, out: str) -> str:
    """PURE. What `emit` prints when the verdict cannot be written (exit 2). #793 r1 L-b: this rc 2 can
    FOLLOW a paid run — rc 0 has already FILED the review at `dest`, rc 3 left it captured at `out` —
    and there "fix and re-run" is wrong (a re-run is refused as an overwrite; `--allow-overwrite` pays
    for a second review to replace one that exists). So the message says which case it is."""
    head = (f"[codex-review] CANNOT RUN — the verdict could not be written to {where}: {err}.\n"
            f"[codex-review]   Nothing outside this process can now establish whether the gate\n"
            f"[codex-review]   ran, which is the very condition the verdict exists to abolish.\n")
    exists = {0: f"FILED at {dest}", RC_NOT_FILED: f"captured (NOT filed) at {out}"}.get(rc)
    if exists is None:
        return head + "[codex-review]   Treat this run as NOT RUN: fix the path named above and re-run."
    return (head + f"[codex-review]   ⚠ A REAL REVIEW EXISTS, {exists}. Do NOT re-run Codex and do NOT\n"
            f"[codex-review]   fall back: keep the review, fix the path named above, and record its verdict.")


REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
# The directories an agent has actually been observed to guess its way into. `docs/reviews/` is
# NOT optional and is NOT derived from `--out`:
#
# ⚠ MEASURED ON THIS BRANCH, 2026-09-01, while verifying this very fix. A test run with
# `--out <tempdir>/exists.md` ended with a real adversarial review at
# `docs/reviews/codex-gate-artifact-safety-review.md` — a path never passed to anything. The agent
# inferred it from the BRANCH NAME and wrote it under `-s danger-full-access`. The first version of
# this code snapshotted only `--out`'s directory, so it watched the temp dir and reported nothing
# while the write landed in the repo. The round-3 failure reproduced live, on the branch fixing it,
# past the fix. Watching `--out` alone protects the unsafe call shape and misses the safe one, which
# is backwards: the documented mitigation puts `--out` OUTSIDE the repo precisely so a direct write
# cannot reach an artifact — and that is exactly when `--out`'s directory is the wrong thing to watch.
ARTIFACT_ROOTS = ("docs/reviews",)


def watched_dirs(out_path: str, reviewed: "str | None" = None) -> "list[str]":
    """Every directory whose contents must not change behind the wrapper's back. PURE-ish.

    ⟳ backlog #121 r1 C2: the artifact roots of BOTH trees — `REPO_ROOT`, where this wrapper files,
    and the reviewed root, where the agent runs and was measured guessing its way in.
    """
    # ⟳ r2 X4: NO EXISTENCE FILTER. A reviewed root whose `docs/reviews/` is created DURING the run
    # was never watched; `dir_snapshot` already answers a missing directory with `{}`.
    dirs = [os.path.dirname(resolve_out(out_path))]
    for root in (REPO_ROOT, reviewed):
        for rel in ARTIFACT_ROOTS if root else ():
            d = os.path.join(root, rel)
            if d not in dirs:
                dirs.append(d)
    return dirs


def snapshot_all(dirs: "list[str]") -> "dict[str, dict[str, str]]":
    return {d: dir_snapshot(d) for d in dirs}


def intrusions(before: "dict[str, dict[str, str]]", after: "dict[str, dict[str, str]]",
               ours: "set[str]") -> "list[tuple[str, str, str]]":
    """(directory, filename, what) for every change the wrapper did not make. PURE."""
    out = []
    for d, b in before.items():
        for line in unexpected_writes(b, after.get(d, {}), ours):
            name, _, what = line.partition(": ")
            out.append((d, name, what))
    return out


def quarantine(created: "list[tuple[str, str]]", dest: str) -> "list[str]":
    """Move agent-CREATED files out of the artifact tree. Returns what moved.

    ⚠ ONLY created files, and that limit is stated rather than papered over. An OVERWRITTEN file
    cannot be restored from a hash — the snapshot keeps digests, not bytes — so the honest remedy
    there is `git checkout --`, which the caller is told verbatim. Keeping a full byte copy of
    `docs/reviews/` (600+ files) on every run to cover a case git already covers would be the more
    expensive half of a worse trade.
    """
    moved = []
    os.makedirs(dest, exist_ok=True)
    for d, name in created:
        src = os.path.join(d, name)
        try:
            os.replace(src, os.path.join(dest, name))
            moved.append(src)
        except OSError:
            continue
    return moved


def dir_snapshot(directory: str) -> "dict[str, str]":
    """{filename: sha256} for the files directly in `directory`. Missing dir -> {}. PURE-ish."""
    try:
        names = os.listdir(directory)
    except OSError:
        return {}
    out = {}
    for n in sorted(names):
        p = os.path.join(directory, n)
        if os.path.isfile(p):
            try:
                out[n] = _digest(p)
            except OSError:
                continue
    return out


def unexpected_writes(before: "dict[str, str]", after: "dict[str, str]",
                      written_by_us: "set[str]") -> "list[str]":
    """Files the AGENT changed or created behind the wrapper's back. PURE.

    `written_by_us` is what this process deliberately wrote — in practice the `--out` capture.
    Everything else in the review directory changing during a review run means the agent reached
    past `-o <tempfile>` — the round-3 failure, which nothing detected at the time.

    ⚠ THE PROMOTION IS NOT EXCUSED BY THAT SET, AND DOES NOT NEED TO BE — **ON TWO CONDITIONS,
    BOTH NOW ENFORCED, WHERE THIS USED TO NAME ONLY ONE (r1 M5).** It lands in
    `docs/reviews/<writer>/`, one level below the watched root, and (a) `dir_snapshot` lists a
    single directory and keeps only regular files, AND (b) `out_location_refusal` refuses an
    `--out` inside `docs/reviews/`, so no writer subdirectory can become a watched root through
    `watched_dirs`. Stating (a) alone was the defect: `watched_dirs` begins with `--out`'s own
    directory, so an `--out` beside the promotion watched it regardless of recursion — measured,
    and it quarantined a concurrent half. If either condition is ever removed, the wrapper starts
    accusing itself, one step before it starts accusing a concurrent Claude half again (#92).

    ⛔ IT CANNOT NAME THE WRITER, AND MUST NOT PRETEND TO (backlog #92). The evidence is a
    before/after digest map for a directory. That supports exactly one claim — *this file changed
    while the run was in flight* — and never *the agent changed it*. The wording used to assert the
    second, and DUAL REVIEW GUARANTEES A CONCURRENT WRITER BY CONSTRUCTION: both halves are told to
    write into `docs/reviews/`, so the correct documented workflow trips this every time the halves
    overlap. Measured false accusations are on record in FOUR review docs (`209-r1-codex`,
    `spec-…-r1-codex`, `spec-…-r2-codex`, `code-…-r5-coordinator`) before anyone filed it.
    The detector is still worth having — a real intrusion looks like this too — so the fix is to
    report what is observed and let the reader adjudicate, not to soften the alarm.
    """
    problems = []
    for name, sha in sorted(after.items()):
        if name in written_by_us:
            continue
        if name not in before:
            problems.append(f"{name}: CREATED during the run (writer unattributed)")
        elif before[name] != sha:
            problems.append(f"{name}: OVERWRITTEN during the run (writer unattributed)")
    for name in sorted(set(before) - set(after)):
        problems.append(f"{name}: DELETED during the run")
    return problems


def classify(exit_code: int, stdout: str, message: "str | None",
             min_chars: int = MIN_REVIEW_CHARS, timed_out: bool = False,
             out_path: str = "") -> "tuple[str, str]":
    """Decide whether this run produced a real review. Returns (Outcome, human reason).

    `message` is the content of the --output-last-message file, or None if the CLI never wrote it.
    Subject to the timeout rule below, that single value decides pass/fail; stdout only explains a
    failure.
    """
    # A timed-out run is killed mid-flight, so anything already in the message file is by definition
    # a PARTIAL review — and a partial adversarial review is worse than none, because its silence on
    # a topic reads as "nothing found there". This check must precede the length check: the earlier
    # version tested length first and would certify a truncated file that happened to clear the
    # threshold, contradicting this module's own "a hung review must fail the gate". Caught by the
    # round-3 adversarial review (docs/reviews/codex-dispatch-wrapper-codex-v3.md).
    # Keyed off an explicit flag, not exit code 124 — a real process can legitimately return 124.
    if timed_out:
        return Outcome.TRY_NEXT, "timed out — any partial message is an incomplete review"

    body = (message or "").strip()
    if len(body) >= min_chars:
        # ⛔ A SUMMARY OF A REVIEW IS "SUBSTANTIVE" AND IS NOT A REVIEW — measured 2026-08-25, M4 r7.
        # The final message read "Wrote the Round 7 review to docs/reviews/plan-m4-v2-r7-codex.md"
        # followed by four one-line conclusions. It cleared min_chars comfortably, so this function
        # returned OK, and the caller then wrote that summary OVER the path the agent had just
        # written the real review to. The premises, the quoted code and every measurement were lost.
        #
        # The length rule was itself the fix for an earlier fail-open (exit codes certifying HTTP-400
        # runs). It answers "did the model say anything?" and cannot answer "is this the artifact?".
        # The tell is SELF-REFERENCE: a review does not name the file it is being written to, because
        # it does not know it. A report of having written one always does.
        #
        # Root cause was in the PROMPT — it told the agent it had a review file — but a wrapper whose
        # whole purpose is refusing to record a gate that did not run should not depend on every
        # future prompt being worded correctly.
        if out_path and _names_own_output(body, out_path):
            return Outcome.TRY_NEXT, (
                f"the final message NAMES ITS OWN OUTPUT FILE ({os.path.basename(out_path)}), so it "
                "is a report of having written a review, not the review. The review itself was not "
                "captured — see the prompt rule 'YOUR FINAL MESSAGE IS THE REVIEW ITSELF'")
        return Outcome.OK, f"{len(body)} chars"

    # No usable message. Diagnose WHY — for the operator's benefit only. Nothing below changes
    # control flow: every path returns TRY_NEXT, so the loop always walks the full candidate list.
    #
    # There is deliberately no early-abort. Rounds 3 and 4 each found the same defect in a different
    # matcher — first AUTH_PROSE, then ERROR_LINE — where text in the ECHOED PROMPT (stdout carries
    # the prompt as well as the CLI's own output) could trip an account-fault branch and stop the
    # wrapper trying models that would have worked. Patching the second matcher would have invited a
    # third. Removing the branch removes the class: stdout can no longer influence what we do, only
    # what we say. The cost is a few fast-failing attempts when the fault really is account-wide,
    # which is worth strictly more than the risk of skipping a model that would have produced the
    # review.
    err = ERROR_LINE.search(stdout)
    if err:
        status = int(err.group(1))
        note = " (account-level — later models will likely fail too)" if status in ACCOUNT_FAULT_STATUSES else ""
        return Outcome.TRY_NEXT, f"CLI reported HTTP {status}{note}"

    if AUTH_PROSE.search(stdout):
        return Outcome.TRY_NEXT, "possible auth/quota fault (advisory match on stdout)"

    if message is None:
        return Outcome.TRY_NEXT, f"CLI wrote no final message (exit {exit_code})"

    return Outcome.TRY_NEXT, (
        f"final message was only {len(body)} chars (< {min_chars}) — "
        f"this is the silent no-op, NOT a clean review"
    )


class PromptFault(Exception):
    """The prompt cannot be given to `codex` at all: a fault on this side, never Codex being unavailable."""


def run_codex(model: str, prompt: str, timeout: int, effort: str,
              cwd: "str | None" = None) -> "tuple[int, str, str | None, bool, bool]":
    """One `codex exec`. Returns (exit_code, stdout, final_message_or_None, timed_out, started).
    `started` is False only when the program could not be started at all; an exit code cannot say that, since a
    codex that ran can itself exit 127.

    stdin is closed: `codex exec` otherwise blocks on "Reading additional input from stdin..." and
    hangs forever under automation (observed 2026-07-19 — indistinguishable from a slow model).
    A timeout is mandatory for the same reason: a hung review must fail the gate, not stall it.

    Raises PromptFault for a prompt that no command line can hold.
    """
    if "\0" in prompt:
        raise PromptFault("holds a NUL character, which no command line can carry")
    fd, msg_path = tempfile.mkstemp(prefix="codex-review-", suffix=".md")
    os.close(fd)
    os.unlink(msg_path)  # the CLI creates it; absence is the signal we rely on
    timed_out = False
    try:
        try:
            p = subprocess.run(
                # ⟳ `-s danger-full-access` — ADDED 2026-08-07, and it fixes a gate that had been
                # running at HALF STRENGTH without saying so.
                #
                # THERE ARE TWO INDEPENDENT SANDBOXES and disabling the outer one does nothing to
                # the inner one. Claude Code's `dangerouslyDisableSandbox` governs launching THIS
                # process; `codex exec` then applies its OWN Seatbelt policy to itself, and with no
                # `-s` flag that default is `workspace-write`. MEASURED in round 7: the reviewer
                # could not reach Docker —
                #   dial unix /Users/…/docker.sock: connect: operation not permitted
                # — so it reported `0/35 mutations … SQL did not run` and reviewed by READING. Its
                # findings were right, but this artifact was moved out of prose into executable SQL
                # at round 4→5 precisely because reading is the most expensive way to find defects.
                # A reviewer that cannot execute is reviewing the round-4 way.
                #
                # `trust_level = "trusted"` in ~/.codex/config.toml does NOT help: it governs
                # approval prompts, not socket access. And there is no narrower setting that works —
                # the verifier needs a unix socket outside any workspace root, so `workspace-write`
                # cannot reach it no matter where the files are put.
                #
                # The trade is deliberate: every use of this wrapper is "run an adversarial review
                # that must execute the suite", against a local Postgres, on the author's own
                # machine. Full access is the requirement, not a convenience.
                ["codex", "exec", "-m", model, "-c", f'model_reasoning_effort="{effort}"',
                 "-s", "danger-full-access", "-o", msg_path, prompt],
                stdin=subprocess.DEVNULL,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                text=True,
                timeout=timeout,
                # ⛔ backlog #121 r1 X4/X6: the reviewer is handed the tree the RECORD describes —
                # run AT the reviewed root, under the same `unredirected` environment
                # `reviewed_state` reads it with. Inheriting `GIT_DIR` handed Codex a different
                # repository from the one the verdict named.
                cwd=cwd,
                env=unredirected(),
            )
            code, out = p.returncode, p.stdout
        except subprocess.TimeoutExpired as e:
            partial = e.output or ""
            if isinstance(partial, bytes):
                partial = partial.decode("utf-8", "replace")
            code, out, timed_out = 124, partial + f"\n[wrapper] timed out after {timeout}s", True
        except FileNotFoundError:
            return 127, "[wrapper] `codex` not found on PATH", None, False, False
        except OSError as exc:
            if exc.errno == errno.E2BIG:
                raise PromptFault(f"is too long for a command line ({len(prompt)} characters with the lines this "
                                  f"script adds)") from exc
            print(f"[codex-review] the `codex` on the PATH cannot be started: {exc}", file=sys.stderr)
            return 126, "[wrapper] `codex` cannot be started", None, False, False

        message = None
        if os.path.exists(msg_path):
            with open(msg_path, encoding="utf-8", errors="replace") as f:
                message = f.read()
        return code, out, message, timed_out, True
    finally:
        if os.path.exists(msg_path):
            os.unlink(msg_path)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("prompt", nargs="?", help="the review prompt")
    ap.add_argument("--prompt-file", help="read the prompt from this file instead")
    ap.add_argument("--review-id", dest="review_id",
                    help="REQUIRED. The review's durable identity, as a STEM with no .md — "
                         "`<subject>-r<N>-<writer>` or `<subject>-<writer>-r<N>`, writer being "
                         "codex or claude. It names the testimony, it is the `review` field CI "
                         "joins on, and it is the filename this wrapper PROMOTES the capture to "
                         "under docs/reviews/<writer>/. It is not derived from --out: --out is "
                         "scratch, and an identity assigned after dispatch cannot be guessed.")
    ap.add_argument("--out", help="capture the review here FIRST — a SCRATCH path, and the "
                                  "documented shape puts it outside the repository so a stray "
                                  "agent write cannot reach an artifact. Required unless "
                                  "--self-test. The durable copy comes from --review-id. "
                                  "⛔ REFUSED if it points inside docs/reviews/: its directory "
                                  "becomes a WATCHED root, and on the failure path that "
                                  "quarantined a concurrent review half out of the repository.")
    ap.add_argument("--model", help="force a single slug; disables fallback")
    ap.add_argument("--effort", choices=EFFORTS, default=REASONING_EFFORT,
                    help="the reasoning effort `codex exec` is asked for (default: %(default)s)")
    ap.add_argument("--timeout", type=int, default=900,
                    help="per-attempt timeout in seconds. The 900s default suits a SMALL "
                         "review; a full-file sweep that runs a mutation harness needs "
                         "2700-3600. Measured 2026-09-16: three reviews of a 2,100-line "
                         "file 'timed out' at 900s and were read as Codex being "
                         "unavailable; the same review completed first try at 3600s and "
                         "found two defects three other rounds had missed.")
    ap.add_argument("--min-chars", type=int, default=MIN_REVIEW_CHARS,
                    help="minimum final-message length that counts as a real review")
    ap.add_argument("--allow-overwrite", action="store_true",
                    help="permit an existing file to be replaced — BOTH the --out capture and the "
                         "promoted review (one policy, refused by default: backlog #68)")
    ap.add_argument("--verdict", help=argparse.SUPPRESS)
    ap.add_argument("--self-test", action="store_true", help="run classifier checks and exit")
    args = ap.parse_args()

    if args.self_test:
        return self_test()

    # ⛔ `--verdict` IS RETIRED (backlog #176), AND REFUSED RATHER THAN REMOVED. It let a caller
    # name the testimony FILE, which looked like the cheap version of this fix and provably was
    # not: the derivation happened TWICE, independently, and this flag reached only one of them —
    # `verdict_path`. The CI JOIN KEY, `verdict_record`'s `review` field, was built from
    # `os.path.basename(out_path)` and `args.verdict` was never passed to it at all, so a caller
    # doing everything right still wrote a record keyed by a scratch basename. `--review-id` owns
    # both, which is why there is nothing left for this flag to name.
    #
    # ⚠ Deleting it would make an old invocation die on argparse's "unrecognized arguments", which
    # reads like a typo. Someone who typed `--verdict` believed they were controlling where the
    # evidence went; they are owed a sentence saying who controls it now. rc=2, never 0 — the
    # precedent is the retired plan-mode flags in `check-plan-code.py main`.
    if args.verdict:
        print("CANNOT RUN — --verdict was RETIRED on 2026-09-23 (backlog #176). NOTHING WAS "
              "MEASURED. It named the verdict FILE and could never reach the field CI joins on "
              "(`review`), which was built from --out's basename regardless. The review's "
              "identity — testimony, join key and promoted filename alike — is now supplied by "
              "--review-id <subject>-r<N>-<writer>. Treat this as NOT RUN.", file=sys.stderr)
        return 2
    # backlog #614: refused BEFORE every other check, so nothing below — and no dispatch — can run on it.
    _prompt_refusal = prompt_name_refusal(args.prompt_file)
    if _prompt_refusal:
        # r3 M1: rc 2, but NOT a fallback — the fix is a rename (docs/plugins.md, the rc-2 line).
        print(f"[codex-review] CANNOT RUN — {_prompt_refusal} Nothing was dispatched. "
              "Rename it and re-run; do not fall back.", file=sys.stderr)
        return 2

    if not args.out:
        ap.error("--out is required")
    # ⛔ REQUIRED, not optional-with-a-fallback. An optional id keeps TWO mechanisms for one
    # concern, and the fallback would be the basename derivation every document steers callers
    # into — i.e. the defect, still reachable, now with a flag that looks like a fix.
    if not args.review_id:
        print("CANNOT RUN — --review-id is required. A review's durable name is not derivable "
              "from --out: --out is a scratch path (the documented shape is "
              "`--out \"$(mktemp -d)/r.md\"`, which names every review `r`), and the identity is "
              "assigned by whoever files the review. Pass it: "
              "--review-id <subject>-r<N>-codex. Treat this as NOT RUN.", file=sys.stderr)
        return 2
    # ⚠ THESE REFUSALS LEAVE NO TESTIMONY, AND THAT IS NOT THE r4 M5 HOLE REOPENED. A verdict is
    # filed UNDER the review id; when the id is missing, retired-flagged, unclassifiable or not a
    # single path segment there is no name to file it under, and inventing one would put a record
    # in the corpus naming a review that can never exist. Every exit that HAS a usable id
    # testifies — see `emit` below, and `refusal_verdict_path` for where a refusal's own testimony
    # goes once there IS a name, which is the r4 M5 invariant restored (r1 B1).
    who, id_refusal = review_identity(args.review_id)
    if id_refusal:
        print(f"[codex-review] {id_refusal}", file=sys.stderr)
        return 2
    # ⚠ r1 M5, and it is a FOURTH refusal with no testimony for the same reason as the three
    # above: an `--out` inside `docs/reviews/` would make the artifact tree a watched root, and
    # the run must not start at all. It refuses before the snapshot is taken, so the hazard it
    # names — a quarantine of whatever is in that directory — cannot be reached.
    # ⟳ backlog #121: the tree the CALLER stands in, resolved to its top level — taken HERE, before
    # the `--out` refusal, because that refusal and the watch must cover its artifacts too (r1 C2).
    tree_at_dispatch = reviewed_root()
    # ⛔ r7 X1: the refusal is asked BEFORE --out is resolved, because master's rule judges the
    # ROUTE as typed and a resolved path has lost it (a symlink nested in docs/reviews); the
    # identity rule resolves for itself.
    out_refusal = out_location_refusal(args.out, reviewed=tree_at_dispatch)
    if out_refusal:
        print("[codex-review] " + out_refusal.replace("\n", "\n[codex-review] "), file=sys.stderr)
        return 2
    # ⟳ r2 X3: resolved ONCE, here; every check below and every write reads this answer.
    args.out = resolve_out(args.out)
    prompt = args.prompt
    if args.prompt_file:
        with open(args.prompt_file, encoding="utf-8") as f:
            prompt = f.read()
    if not prompt:
        ap.error("provide a prompt argument or --prompt-file")
    # backlog #508: the merge gate's flagged lines, asked of the reviewer in every round it runs.
    _block, _note = flagged_block_for(tree_at_dispatch)
    print(f"[codex-review] flagged lines: {_note}", file=sys.stderr)
    prompt = with_flagged_block(prompt, _block)

    # ── backlog #68 (b): the one input that guarantees a rejected capture ──
    # Warn rather than refuse: a brief is free to *discuss* writing files, and a wrapper that
    # refused would eventually be worked around. But this is loud, and it is repeated in the
    # failure block below, because in round 3 the run "succeeded" in the caller's eyes while the
    # gate had not run at all.
    demand = prompt_demands_a_file(prompt)
    if demand:
        print(f"[codex-review] ⚠ THE PROMPT TELLS THE AGENT TO WRITE A FILE ({demand!r}).\n"
              f"[codex-review]   This wrapper decides success ONLY by whether the final message IS\n"
              f"[codex-review]   the review, so such a brief makes the final message a report of\n"
              f"[codex-review]   having written one — which is then correctly rejected. Round 3 lost\n"
              f"[codex-review]   a whole review half to exactly this one sentence.\n"
              f"[codex-review]   Say instead: 'your final message IS the review; write no file.'",
              file=sys.stderr)

    # ── backlog #68 (a): see the agent's own writes ──
    # The wrapper writes `--out` only on success, which was never the protection it looked like:
    # under `-s danger-full-access` the AGENT writes wherever it infers, and in round 3 it inferred
    # a committed review path from the filenames listed in the brief. Snapshot the destination
    # directory so an intrusion is detected and named instead of being discovered days later.
    out_dir = os.path.dirname(os.path.abspath(args.out)) or "."
    out_name = os.path.basename(args.out)
    watched = watched_dirs(args.out, reviewed=tree_at_dispatch)
    before = snapshot_all(watched)

    # ── backlog #68 (d): every exit from here on leaves testimony on disk ──
    # `emit` is the ONLY way out below, so a new branch cannot forget to record one. A verdict that
    # cannot be written downgrades the run to CANNOT RUN (2) rather than reporting the outcome it
    # was about to report — an unrecorded success is indistinguishable from the failure this fixes.
    # Taken ONCE, here, before any candidate runs — this is the tree the reviewer is handed. Taken
    # at `emit` instead it would describe the tree after the run, and a commit made while a 15-minute
    # review was in flight would be recorded as something the reviewer had seen.
    # backlog #121: named in the record, so a head that looks wrong can be traced to its tree.
    head_at_dispatch, dirty_at_dispatch = reviewed_state(tree_at_dispatch)
    # ⟳ **backlog #176: THE PATH IS THE SUPPLIED ID AND NOTHING ELSE.** It used to be derived from
    # `--out`'s basename and then, across four rounds of fixes, disambiguated by a run token over
    # the dispatch HEAD, the tree and the prompt — an allocator for a namespace whose names were
    # never the reviews' names. The token, its width constant, the tracked-file refusal and the
    # git query behind it are all deleted: an id the caller supplies needs no allocator, because
    # two different reviews are two different ids and the same review re-run is the same run.
    # ⚠ The testimony's path is chosen inside `emit`, by `testimony_path`, because a REFUSAL goes
    # somewhere else (r1 B1) and a name computed here would have to be overridden there.
    dest = promotion_path(args.review_id, who)

    # ⛔ `refused=True` ROUTES THE TESTIMONY AWAY FROM THE PATH IT IS PROTECTING — r4 M5, deleted
    # by this slice's first commit and restored by r1 B1. Without it the one path that exists to
    # touch NOTHING opened the committed verdict with `"w"` and replaced a `gate_ran: true` record
    # with `gate_ran: false`, then let the new join key accuse the review it had just destroyed the
    # evidence for. The choice is made by `testimony_path`, not by an `if` here, so a case can
    # drive both directions and a mutation can invert it.
    # wave 2 P-T: the span of the Codex runs. Both stay `None` until the loop over models starts, so
    # every `emit` reached before it (a refusal) records neither. `effort` stays `None` until a codex program started.
    span = {"started_at": None, "ended_at": None, "effort": None}

    def emit(rc: int, *, gate_ran: bool, reason: str, model=None, attempts=None, hits=None,
             refused: bool = False, answers=None) -> int:
        rec = verdict_record(gate_ran=gate_ran, exit_code=rc, review_id=args.review_id,
                             reason=reason, refused=refused, loosening_answers=answers,
                             started_at=span["started_at"], ended_at=span["ended_at"],
                             effort=span["effort"],
                             model=model, attempts=attempts,
                             head=head_at_dispatch, dirty=dirty_at_dispatch,
                             tree=tree_at_dispatch,
                             prompt=getattr(args, "prompt_file", None),
                             intrusions_seen=[f"{os.path.join(d, n)}: {w}" for d, n, w in (hits or [])])
        where = testimony_path(args.review_id, refused=refused)
        err = write_verdict(where, rec)
        if err:
            print(unwritable_verdict_message(where, err, rc, dest=dest, out=args.out), file=sys.stderr)
            return 2
        print(f"[codex-review] verdict: gate_ran={str(gate_ran).lower()} -> {where}", file=sys.stderr)
        return rc

    # ⭐ BOTH ARTIFACTS, ONE POLICY, AND BEFORE A MODEL IS PAID FOR. `overwrite_refusal` owns the
    # rule; these two call sites differ only in which path they ask about and how they learn whether
    # it exists — the scratch capture from the snapshot already taken, the promotion target from the
    # filesystem. Writing a second `if` for the promotion would have been two copies of one rule in
    # the file whose header records what two copies of one rule cost it twice.
    # ⚠ THE PROMOTION CHECK IS HERE *AND* INSIDE `promote`, deliberately: here it refuses before
    # spending a review, there it refuses a file that appeared during the minutes the run took.
    for _path, _exists, _what in (
            (args.out, out_name in before.get(out_dir, {}), "the --out capture"),
            (dest, os.path.exists(dest), "the promoted review")):
        _refusal = overwrite_refusal(_path, exists=_exists,
                                     allow_overwrite=args.allow_overwrite, what=_what)
        if _refusal:
            print("[codex-review] " + _refusal.replace("\n", "\n[codex-review] "), file=sys.stderr)
            # ⛔ `refused=True` — THE ONE FLAG THAT KEEPS THIS PATH FROM DESTROYING WHAT IT IS
            # DEFENDING (r1 B1). Dropping it sends the record back to `<id>.verdict.json`, which
            # for the `dest` branch is by construction the testimony of the run that FILED the
            # review being protected.
            return emit(2, gate_ran=False, refused=True,
                        reason=f"refused: {_what} already exists and --allow-overwrite "
                               f"was not given")

    models = [args.model] if args.model else resolve_candidates()
    print(f"[codex-review] candidates: {', '.join(models)}", file=sys.stderr)

    attempts = []
    span["started_at"] = utc_stamp()   # before the FIRST run_codex call
    for slug in models:
        print(f"[codex-review] trying {slug} ...", file=sys.stderr)
        try:
            code, stdout, message, timed_out, started = run_codex(slug, prompt, args.timeout, args.effort,
                                                                  cwd=tree_at_dispatch)
        except PromptFault as exc:
            what = f"the prompt file {args.prompt_file}" if args.prompt_file else "the prompt argument"
            print(f"[codex-review] CANNOT RUN: {what} {exc}. Codex was not started: do NOT fall back to another "
                  f"reviewer, correct the prompt and run again.", file=sys.stderr)
            span["started_at"] = None      # no review was begun
            return emit(2, gate_ran=False, refused=True, reason=f"cannot run: {what} {exc}")
        span["ended_at"] = utc_stamp()   # after each call, so after the LAST one when the loop leaves
        if started:
            span["effort"] = args.effort
        # ⚠ THE SELF-REFERENCE CHECK IS GIVEN THE *PROMOTION* PATH, NOT `--out`. The tell it looks
        # for is a final message naming the file it is about to become — and the name an agent can
        # infer, and was measured inferring, is the durable `<subject>-r<N>-<writer>.md`, never the
        # scratch tempfile it was never told about. Under the documented `--out "$(mktemp -d)/r.md"`
        # shape the old call matched on the basename `r.md`, which no review would ever contain, so
        # the r7 guard had quietly become unable to see the r7 message.
        outcome, reason = classify(code, stdout, message, args.min_chars, timed_out,
                                   out_path=dest)
        attempts.append(f"  {slug}: {outcome} — {reason}")

        if outcome == Outcome.OK:
            # OK is only returned when the stripped message cleared min_chars, so it is non-empty.
            # Recompute rather than re-deriving from the Optional, so the file we write is exactly
            # what was validated.
            body = (message or "").strip()
            artifact = f"<!-- codex-review: model={slug} effort={args.effort} -->\n\n{body}\n"
            # ⟳ backlog #121 r4 X2/X3: by exclusive creation and rename, never through the entry.
            write_capture(args.out, artifact)
            # ⭐ THE PROMOTION, WHICH USED TO BE A COMMENT IN `docs/plugins.md` (`# then promote`).
            # Nothing implemented it, so the review's durable name was assigned by hand, AFTER the
            # run that wrote the testimony about it — which is why no derivation of that name could
            # be correct. The wrapper now owns both artifacts, so the join between them holds by
            # construction. ⚠ IT GOES ONE LEVEL DOWN (`docs/reviews/<writer>/`): the intrusion
            # snapshot of the artifact root is non-recursive, so this write cannot be mistaken for
            # an agent guessing its way in — and `{out_name}` below still excuses the capture only.
            perr = promote(artifact, dest, allow_overwrite=args.allow_overwrite)
            hits = intrusions(before, snapshot_all(watched), {out_name})
            if hits:
                print("[codex-review] ⚠ WATCHED FILES CHANGED DURING THE RUN "
                      "(this does NOT identify the writer):", file=sys.stderr)
                for d, name, what in hits:
                    print(f"[codex-review]     {os.path.join(d, name)} — {what}", file=sys.stderr)
                print("[codex-review]   The review above was captured from the final message and is "
                      "valid, but those\n[codex-review]   files are not it. ADJUDICATE BEFORE "
                      "BLAMING THE AGENT — if a concurrent review\n[codex-review]   half or the "
                      "coordinator was writing into docs/reviews/, this is the expected,\n"
                      "[codex-review]   documented workflow and not an intrusion (backlog #92). "
                      "Otherwise inspect with\n[codex-review]   `git diff` / `git status`, restore "
                      "any overwrite with `git checkout --`, and fix\n[codex-review]   the brief so "
                      "it does not tell the agent to write.", file=sys.stderr)
            if perr:
                # ⛔ THE GATE RAN AND THE ARTIFACT IS NOT FILED — TWO FACTS, RECORDED AS TWO FIELDS.
                # `gate_ran` stays TRUE because it is true: a real review was captured and is at
                # `--out`. What failed is the filing.
                # ⛔ **AND IT EXITS 3, NOT 2 — r1 M4.** `2` is the code `docs/plugins.md` documents
                # as *REFUSED / CANNOT RUN*, and its fallback rule turns that into *"discard it and
                # run a Claude adversarial review in its place, recording a REVIEW GAP"*. Applied
                # here that instruction throws away a Codex review that was PAID FOR, EXISTS and is
                # intact, and files a gap that did not happen. Two opposite outcomes under one code
                # is not a partition, and the contract the rest of the process reads is the exit
                # code — this file's whole history is of callers losing stderr.
                print("[codex-review] " + perr.replace("\n", "\n[codex-review] "), file=sys.stderr)
                print(f"[codex-review] ⚠ THE GATE RAN AND THE REVIEW IS NOT FILED (exit 3, NOT 2 "
                      f"— do NOT fall back:\n[codex-review]   a real review exists). The capture "
                      f"is intact at\n[codex-review]   {args.out}\n"
                      f"[codex-review]   Move it to {dest} yourself, or re-run with "
                      f"--allow-overwrite if replacing is what you meant.", file=sys.stderr)
                return emit(RC_NOT_FILED, gate_ran=True,
                            reason=f"{reason}; NOT PROMOTED: {perr.splitlines()[0]}",
                            model=slug, attempts=attempts, hits=hits)
            print(f"[codex-review] OK via {slug} -> {dest} (captured at {args.out}; {reason})",
                  file=sys.stderr)
            return emit(0, gate_ran=True, reason=reason, model=slug, attempts=attempts,
                        hits=hits, answers=loosening_answers(body))

        print(f"[codex-review] {slug} unusable: {reason}", file=sys.stderr)

    print("\n[codex-review] FAILED — no candidate produced a usable review.", file=sys.stderr)
    print("\n".join(attempts), file=sys.stderr)
    # A FAILED GATE MUST NOT LEAVE AN ARTIFACT. The wrapper writes nothing on this path — but the
    # agent may have, which is the round-3 failure exactly. Say so, loudly, on the path where the
    # caller is about to conclude "the gate did not run".
    hits = intrusions(before, snapshot_all(watched), set())
    if hits:
        # ⛔ WHY QUARANTINING IS SAFE AGAIN — backlog #92, and it was NOT safe before 2026-09-04.
        # `quarantine()` below MOVES every file this run saw appear at the top level of
        # docs/reviews/, and a digest snapshot cannot tell a Codex intrusion from a CONCURRENT
        # CLAUDE HALF writing its own review. Reproduced on temp dirs: a legitimate
        # `slice-r6-claude.md` was moved out of the reviews directory. ⚠ AND THIS IS THE FALLBACK
        # PATH — docs/plugins.md says a failed or rate-limited Codex run must be replaced by a
        # Claude adversarial review, so the run most likely to quarantine was the very run whose
        # replacement was being written beside it.
        # THE FIX IS A LAYOUT, NOT A PREDICATE (the user chose it): review halves now land in
        # `docs/reviews/<writer>/`, which this NON-RECURSIVE snapshot cannot see. Nothing legitimate
        # is written to the top level during a run, so anything appearing there IS unexpected and
        # moving it is right. `check-review-rounds.py` reads both layouts and refuses a basename
        # filed in both.
        # ⚠ AND THE LAYOUT ONLY HOLDS WHILE `--out` IS OUTSIDE THE ARTIFACT TREE, which is a
        # SECOND condition and was stated nowhere until r1 M5 drove it: `watched_dirs` starts with
        # `--out`'s own directory, so an `--out` in `docs/reviews/<writer>/` makes that directory
        # watched and this block quarantined a concurrent half out of the repository — #92,
        # reproduced against the new layout, on the fallback path. `out_location_refusal` now
        # refuses such an `--out` before anything runs. ⚠ IF YOU EVER MAKE THE SNAPSHOT RECURSIVE,
        # OR REMOVE THAT REFUSAL, this reasoning dies and the concurrent-half hazard comes back.
        print("[codex-review] ⚠ AND WATCHED FILES CHANGED DESPITE THE FAILURE "
              "(writer NOT identified — see backlog #92):", file=sys.stderr)
        for d, name, what in hits:
            print(f"[codex-review]     {os.path.join(d, name)} — {what}", file=sys.stderr)
        # A FAILED GATE MUST NOT LEAVE AN ARTIFACT. Reporting alone was not enough: if the caller
        # misses the exit code — the measured fourth occurrence of that trap — an agent-written file
        # sits in docs/reviews/ looking exactly like a filed gate artifact. So created files are
        # MOVED OUT. Overwrites cannot be undone from a digest; git is the remedy and is named.
        created = [(d, n) for d, n, what in hits if what.startswith("CREATED")]
        if created:
            dest = tempfile.mkdtemp(prefix="codex-review-quarantine-")
            moved = quarantine(created, dest)
            if moved:
                print(f"[codex-review]   QUARANTINED {len(moved)} agent-created file(s) -> {dest}",
                      file=sys.stderr)
                print("[codex-review]   A failed gate leaves no artifact behind. Nothing was "
                      "deleted; inspect them there.", file=sys.stderr)
        if any(w.startswith("OVERWRITTEN") or w.startswith("DELETED") for _, _, w in hits):
            print("[codex-review]   ⚠ An existing file was overwritten or deleted and CANNOT be "
                  "restored from a digest.\n[codex-review]   Run `git checkout -- <path>` for each "
                  "one listed above.", file=sys.stderr)
    if demand:
        print(f"[codex-review] ⚠ LIKELY CAUSE: the prompt says {demand!r}. See the warning above.",
              file=sys.stderr)
    # ⛔ A TIMEOUT IS A STATEMENT ABOUT THE BUDGET, NOT ABOUT CODEX — and this message used to send
    # the caller straight to the fallback without saying so. MEASURED 2026-09-16: three reviews of a
    # 2,100-line file "timed out" at the 900s default, were read as Codex being unavailable, and the
    # branch merged on single-half review with `REVIEW GAP: codex` recorded three times. The SAME
    # review completed on the first attempt at `--timeout 3600` and found two defects the three
    # Claude rounds had missed — an encoded-dot bypass and an unescaped filename injected into HTML.
    # The user's note: this had happened before, and doubling the timeout resolved it then too.
    # ⚠ ADDITIVE, not instead-of — r1 Medium 3. The first version printed this in place of the
    # fallback line, so a genuinely unavailable Codex lost its instruction.
    advice = timeout_advice(attempts, args.timeout)
    if advice:
        print("[codex-review] " + advice.replace("\n", "\n[codex-review] "), file=sys.stderr)
    print("[codex-review] The Codex gate did NOT run. Fall back to a Claude adversarial review "
          "and note the gap in the review doc.", file=sys.stderr)
    return emit(1, gate_ran=False,
                reason="no candidate produced a usable review", attempts=attempts, hits=hits)


def timeout_advice(attempts: "list[str]", timeout: int) -> "str | None":
    """The 'raise your budget' message, or None when that is not the diagnosis. PURE.

    ⛔ EXTRACTED SO IT CAN BE FALSIFIED — r1 Medium 4. Inline in `main()`, the whole branch could be
    deleted and this file's suite stayed at **85/85**: a message nothing asserts is a message that
    will be quietly removed by the next refactor, which is exactly the class this project's mutation
    manifests exist to catch. A pure function of (attempts, timeout) is casable; a print inside a
    failure path is not.

    ⚠ `all`, NOT `any`, and the distinction is the finding: a run where one candidate timed out and
    another died of auth is NOT a budget problem, and telling the caller to double the timeout would
    send them round a loop that cannot succeed. Returns None for an empty list too — no attempts
    means no evidence either way.
    """
    if not attempts or not all("timed out" in a for a in attempts):
        return None
    return ("⚠ EVERY ATTEMPT TIMED OUT, AND THAT IS PROBABLY THIS CALLER'S BUDGET, NOT CODEX.\n"
            f"  --timeout was {timeout}s. RE-RUN ONCE AT {timeout * 2}s BEFORE FALLING BACK — a "
            "full-file sweep that runs a mutation harness needs 2700-3600s.\n"
            "  Fall back only if it times out again at the larger budget, or fails for a "
            "non-timeout reason (auth, HTTP 4xx/5xx, usage limit).")


def case_line(ok: bool, name: str, got, want, reason: str = "") -> str:
    """PURE. The ONE `[PASS]`/`[FAIL]` line shape this suite prints.

    ⛔ THIS FUNCTION EXISTS BECAUSE THE FIX FOR THE PREVIOUS BREAK COULD NOT FAIL — r13 High, and it
    was proved by execution rather than argued: reverting the classifier printer to its broken shape
    left the whole 618-mutation gate at `618 killed, 618 attributed, 0 survivor(s)`, rc=0,
    byte-identical to the repaired tree. All nine manifest entries for this file name `chk` cases, so
    nothing measured the printer at all.

    That matters because this file has broken the `[FAIL] <case>` contract TWICE. r11 found `chk`
    emitting `got={got!r}`; r12 found the classifier printer, twenty-one lines away, still emitting
    `got={got} ({reason})` — the same defect, in the same function, in the round convened to remove
    it. Both survived for as long as they did because nothing had tried to attribute a kill here.
    A third recurrence would have been equally silent.

    TWO printers were TWO copies of one contract, which is the duplicate-mechanism shape this repo
    refuses everywhere else. There is now one, it is pure, a case can call it, and a mutation can
    reach it — `scripts/mutations/codex-review.json` names the case it must go red through.

    ⚠ THE CONSUMER IS `check-plan-code.parse_fail_names`, which truncates at the LAST `": got "` —
    with the trailing space — and attributes by exact equality. `({reason})` after `want` is safe
    because the last `": got "` is still the one written here; the round-trip cases below assert
    that against the REAL parser rather than against a second copy of its rule.
    """
    tail = f" ({reason})" if reason else ""
    return f"  [{'PASS' if ok else 'FAIL'}] {name}: got {got!r} want {want!r}{tail}"


def _load_fail_parser():
    """`parse_fail_names` from check-plan-code, so the contract is asserted against its real reader.

    RAISES if it cannot be loaded. A case that quietly fell back to its own copy of the parse rule
    would be a second implementation of the very contract it is checking — and this file has already
    paid twice for the two halves of one rule drifting apart. Cannot-load is a failure, never a skip.
    """
    path = os.path.join(REPO_ROOT, "scripts", "check-plan-code.py")
    spec = importlib.util.spec_from_file_location("_cpc", path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"CANNOT RUN — cannot load parse_fail_names from {path}")
    mod = importlib.util.module_from_spec(spec)
    sys.modules["_cpc"] = mod
    spec.loader.exec_module(mod)
    return mod.parse_fail_names


def self_test() -> int:
    """The suite, inside `fixture_git.isolated()`: it builds git repositories (backlog #373)."""
    import fixture_git
    with fixture_git.isolated():
        return _self_test_body()


def _self_test_body() -> int:
    """Classifier checks. Fixtures mirror runs observed live on 2026-07-19."""
    real_400 = (
        "OpenAI Codex v0.142.5\n--------\nmodel: gpt-5.6-sol\n--------\n"
        'ERROR: {"type":"error","status":400,"error":{"type":"invalid_request_error","message":'
        '"The \'gpt-5.6-sol\' model requires a newer version of Codex."}}\n'
    )
    quota = 'ERROR: {"type":"error","status":429,"error":{"message":"You have hit your usage limit."}}\n'
    good = "HIGH: the guard at foo.ts:12 is unreachable because the caller already returned. " * 4
    # A review OF auth code, and a prompt that DISCUSSES failures, both used to break the old
    # stdout-parsing version. With `-o` the message is on its own channel, so neither can interfere.
    auth_review = ("HIGH: the 401 path returns before the usage limit check, so an unauthorized "
                   "caller never trips the 429 rate limit branch. auth.ts:88. " * 3)
    hostile_stdout = ("user\nCheck whether the code mishandles '429' / 'unauthorized' / "
                      "'usage limit' / a bare `codex` line / `tokens used`.\ncodex\n")

    # Prompt that name-drops every auth phrase, to prove stdout cannot force a premature ABORT.
    hostile_auth_prompt = ("user\nDoes it mishandle a usage limit, or when you are not logged in?\n"
                           "codex\n")

    cases = [
        # name, exit, stdout, message, timed_out, expected
        ("unsupported model — no message written", 1, real_400, None, False, Outcome.TRY_NEXT),
        ("same, but CLI exited 0 (plugins.md's report)", 0, real_400, None, False, Outcome.TRY_NEXT),
        ("successful review", 0, "banner\n", good, False, Outcome.OK),
        ("empty message file — the silent no-op", 0, "banner\n", "", False, Outcome.TRY_NEXT),
        ("stub message under threshold", 0, "banner\n", "ok", False, Outcome.TRY_NEXT),
        ("usage limit (structured 429) — diagnosed, but still walks the chain", 1, quota, None, False, Outcome.TRY_NEXT),
        ("timeout, no message", 124, "[wrapper] timed out", None, True, Outcome.TRY_NEXT),
        ("codex missing", 127, "[wrapper] `codex` not found on PATH", None, False, Outcome.TRY_NEXT),
        ("REGRESSION: review ABOUT auth code is accepted", 0, "banner\n", auth_review, False, Outcome.OK),
        ("REGRESSION: hostile prompt echoed in stdout cannot spoof success",
         1, hostile_stdout + real_400, None, False, Outcome.TRY_NEXT),
        ("REGRESSION: hostile prompt cannot invalidate a real review",
         0, hostile_stdout, good, False, Outcome.OK),
        ("run errored but CLI wrote a COMPLETE message — message wins",
         1, "banner\n", good, False, Outcome.OK),
        # v3-High: length was checked before the timeout, so a truncated-but-long partial passed.
        ("v3-High: TIMED OUT with a long partial message must NOT pass",
         124, "[wrapper] timed out", good, True, Outcome.TRY_NEXT),
        # v3-Medium: prose auth match must not end the fallback chain (was ABORT).
        ("v3-Medium: auth words in the echoed prompt do not abort the chain",
         1, hostile_auth_prompt, None, False, Outcome.TRY_NEXT),
        # v4-Medium: same shape via the STRUCTURED matcher — a prompt QUOTING a 429 ERROR line.
        ("v4-Medium: a quoted 429 ERROR line in the prompt does not abort the chain",
         1, "user\nfixture: " + quota + "codex\n", None, False, Outcome.TRY_NEXT),
        # ⛔ M4 r7, MEASURED: a SUMMARY of a review is substantive and is not a review. The real
        # final message named its own output path and was written OVER the review the agent had
        # just saved there. The tell is self-reference — a review cannot name its own destination.
        ("r7-Blocking: a final message that NAMES ITS OWN OUTPUT FILE is a report, not a review",
         0, "", ("Wrote the Round 7 review to docs/reviews/plan-m4-v2-r7-codex.md.\n\n"
                 "Result: NOT CONVERGED.\n\nFindings filed:\n"
                 "- Blocking: TRUNCATE is omitted from the live privilege digest.\n"
                 "- High: proargdefaults is excluded for a false reason.\n"
                 "Cleanup verified: remaining_dbs|<none>\n" + "padding. " * 30),
         False, Outcome.TRY_NEXT),
        ("r7: a REAL review that never names the output path still passes",
         0, "", ("**Blocking: the digest omits TRUNCATE.**\n\nPremise:\n"
                 "- scripts/m4_catalog.py:155 REL_PRIVS = (SELECT, INSERT, UPDATE, DELETE)\n\n"
                 "Executed:\n```\nanon TRUNCATE before: false\nafter: true\ngate exit=0\n```\n"
                 "NOT CONVERGED\n" + "padding. " * 30),
         False, Outcome.OK),
    ]
    failures = 0
    OUT = "docs/reviews/plan-m4-v2-r7-codex.md"
    for name, code, out, msg, t_out, want in cases:
        got, reason = classify(code, out, msg, MIN_REVIEW_CHARS, t_out, out_path=OUT)
        ok = got == want
        # ⛔ THE SECOND PRINTER, AND r12 IS WHY THIS COMMENT EXISTS. The r11 Blocking repair fixed
        # `chk`'s printer 21 lines below and left this one emitting `got={got} ({reason})` — the
        # exact broken shape the round was convened to remove — so all 17 `classify` cases, the half
        # that decides whether a review gate RAN, stayed invisible to `parse_fail_names`. The r11
        # coordinator document and the comment below both asserted "the printer is now canonical",
        # and both were false about this file. Fixing the instance and calling it the class, inside
        # the same function, in the round whose brief named that as the question to answer.
        # ⚠ `({reason})` AFTER `want` is deliberate and safe: the parser truncates at the LAST
        # `": got "`, which is still the one this line writes, and no `reason` contains that string.
        print(case_line(ok, name, got, want, reason))
        if not ok:
            failures += 1
    # ── backlog #68: the artifact-safety half ──────────────────────────────────────────────────
    extra = 0

    def chk(name: str, got, want) -> None:
        nonlocal failures
        nonlocal extra
        extra += 1
        ok = got == want
        # ⛔ THE CANONICAL LINE, AND IT USED TO BE `got={got!r}` — r11 Blocking (Codex half).
        # `check-plan-code.parse_fail_names` truncates a case name at the LAST `": got "`, WITH the
        # trailing space, and attributes a kill by `w == f` — exact equality, not a substring. So
        # `: got=` never matched, every parsed name kept its `: got=…` tail, and no manifest entry
        # for this file could EVER be attributed. It went unnoticed because nothing had tried:
        # `codex-review.py` sat in `WIDENED_MANIFEST_DEBT` with no mutations at all until r11, so
        # the contract had no consumer. Adding the manifest is what made the producer's silence
        # audible. This is the recorded *a guard's own output is a CONTRACT* shape, in the file that
        # decides whether a review gate ran.
        print(case_line(ok, name, got, want))
        if not ok:
            failures += 1

    # (b) The exact sentence from the round-3 brief must be caught.
    # ── timeout_advice — r1 Medium 4: this branch was deletable at 85/85 before these ──────
    # ⛔ THE COST OF NOT HAVING THEM IS ON THE RECORD: a 900s default was read as "Codex is
    # unavailable" three rounds running, a branch merged on single-half review, and the review that
    # finally ran found two defects the other half had missed. The advice is the fix; these are what
    # keep it.
    _to = ["  gpt-5.5: try_next — timed out — any partial message is an incomplete review"]
    chk("every attempt timed out -> advise raising the budget",
        timeout_advice(_to, 900) is not None, True)
    chk("…and it names the DOUBLED number, not a fixed one",
        "1800s" in (timeout_advice(_to, 900) or ""), True)
    chk("…which tracks the caller's actual --timeout",
        "7200s" in (timeout_advice(_to, 3600) or ""), True)
    # ⛔ `all`, NOT `any` — a mixed failure is not a budget problem, and doubling the timeout would
    # send the caller round a loop that cannot succeed.
    chk("a MIXED failure is not a budget diagnosis",
        timeout_advice(_to + ["  gpt-5.4: try_next — HTTP 401"], 900), None)
    chk("a non-timeout failure is not a budget diagnosis",
        timeout_advice(["  gpt-5.5: try_next — usage limit"], 900), None)
    # ⛔ NO ATTEMPTS IS NO EVIDENCE — not an implicit pass for either reading.
    chk("no attempts at all yields no advice", timeout_advice([], 900), None)

    chk("round 3's actual sentence is caught",
        bool(prompt_demands_a_file("Output\n\nWrite the review to the review path you were given.")),
        True)
    chk("`Output file:` header is caught",
        bool(prompt_demands_a_file("Output file: docs/reviews/x.md")), True)
    chk("`save your findings as` is caught",
        bool(prompt_demands_a_file("Then save your findings as a markdown file.")), True)
    # ⚠ FALSE POSITIVES ARE THE REAL RISK. A review prompt legitimately DISCUSSES code that writes
    # files; a matcher that trips on that would train people to ignore the warning.
    chk("a prompt reviewing file-writing code does NOT trip it",
        prompt_demands_a_file(
            "Review gen-dashboard.py. It will write the page to ~/explainers and must not "
            "overwrite a file it did not create. Does _write_sandbox hold?"), None)
    chk("round 2's brief (which captured cleanly) does NOT trip it",
        prompt_demands_a_file(
            "You are reviewing a plan. Report Blocking/High/Medium/Low findings with file:line."),
        None)

    # ── task #222: the three phrasings this guard MISSED in round 4 ────────────────────────────
    # Each is the literal text measured against the live guard, not a paraphrase. The guard was
    # built for backlog #68 round 3 — the identical failure — and stayed silent one round later,
    # so these are regression cases for a defect that has now occurred twice.
    chk("round 4's ACTUAL breach — a prohibition carving out one permitted write — is caught",
        bool(prompt_demands_a_file(
            "You must not write any files, except for the one review file you are asked to "
            "write.")), True)
    chk("`save the review at <path>` is caught (`at`, not `to`)",
        bool(prompt_demands_a_file("Please save the review at this path: /tmp/r.md")), True)
    chk("the PASSIVE form is caught",
        bool(prompt_demands_a_file("Your review should be written to disk when you finish.")),
        True)
    chk("`must be saved` is the same instruction in other clothes",
        bool(prompt_demands_a_file("Your findings must be saved under docs/reviews/.")), True)
    # ⚠ THE PASSIVE PATTERN IS THE ONE THAT COULD OVER-REACH, so it is anchored on `your`.
    # Without that anchor this next case fires, and the guard starts crying wolf about the code
    # under review — which is how a warning becomes noise and stops being read.
    chk("a brief DESCRIBING code that writes a report does NOT trip the passive pattern",
        prompt_demands_a_file(
            "The report will be written to disk by gen-goals-page.py; check the sandbox holds."),
        None)
    chk("the Codex brief's OWN prohibition does not trip it — it forbids writing, not demands it",
        prompt_demands_a_file(
            "Your final message IS the review; write no file."), None)

    # ── NEGATION: found 2026-09-04 by using this guard on a corrected brief ────────────────────
    # These are FALSE POSITIVES the guard produced against wording that gets the contract RIGHT.
    # Fail-closed, so never unsafe — but it refused the correct brief, and a guard that blocks the
    # right answer is worse than absent, because the fix people reach for is to weaken the guard.
    chk("`do not write your review to a file` is a PROHIBITION, not a demand",
        prompt_demands_a_file("Do not write your review to a file."), None)
    chk("`never save the review at` is a prohibition too",
        prompt_demands_a_file("You should never save the review at any path."), None)
    chk("`must not write the findings to` is a prohibition",
        prompt_demands_a_file("You must not write the findings to disk."), None)
    # ⚠ AND THE NEGATION MUST NOT BE A UNIVERSAL OFF-SWITCH. If a stray negator anywhere could
    # disarm the guard, the widening in #222 would be undone by one careless sentence.
    chk("a negator in a PREVIOUS sentence does not reach across the full stop",
        bool(prompt_demands_a_file(
            "Do not use the network. Write the review to docs/reviews/x.md.")), True)
    chk("a negator far away in the SAME sentence does not reach either",
        bool(prompt_demands_a_file(
            "Do not worry about formatting, style, tone, length, or ordering of the sections, "
            "and write the review to docs/reviews/x.md")), True)
    chk("a real demand LATER in the text is still caught when an earlier one is negated",
        bool(prompt_demands_a_file(
            "Do not write your review to a file.\nActually, save your findings as report.md.")),
        True)

    # (a) The intrusion detector.
    base = {"a.md": "sha-a", "b.md": "sha-b"}
    chk("nothing changed -> no report", unexpected_writes(base, dict(base), set()), [])
    chk("the file WE wrote is not an intrusion",
        unexpected_writes(base, {**base, "out.md": "new"}, {"out.md"}), [])
    # ⚠ THE REPORT NAMES THE OBSERVATION, NEVER THE WRITER (backlog #92). Asserting the exact
    # wording is the point: a digest diff cannot see who wrote, and the old text said "by the
    # agent", which the documented dual-review workflow falsified on four recorded runs.
    chk("a newly created file is reported WITHOUT naming a writer",
        unexpected_writes(base, {**base, "guessed.md": "x"}, set()),
        ["guessed.md: CREATED during the run (writer unattributed)"])
    # THE ROUND-3 FAILURE ITSELF: a committed review silently replaced.
    chk("an overwritten committed review is reported",
        unexpected_writes(base, {**base, "a.md": "different"}, set()),
        ["a.md: OVERWRITTEN during the run (writer unattributed)"])
    chk("a deleted file is reported",
        unexpected_writes(base, {"a.md": "sha-a"}, set()),
        ["b.md: DELETED during the run"])
    chk("a missing directory snapshots empty, never raises",
        dir_snapshot("/nonexistent/path/for/self/test"), {})

    # THE DEFECT THIS BRANCH REPRODUCED IN ITSELF. Watching only --out's directory means that when
    # --out is OUTSIDE the repo — the documented safe call shape — docs/reviews/ goes unwatched, and
    # that is exactly where the agent guessed its way to. Measured live on this branch.
    chk("docs/reviews is watched even when --out is outside the repo",
        os.path.join(REPO_ROOT, "docs/reviews") in watched_dirs("/tmp/elsewhere/out.md"), True)
    # ⟳ backlog #121 r2: watched where it RESOLVES — `/tmp` is a symlink on macOS.
    chk("--out's own directory is watched too",
        os.path.realpath("/tmp/elsewhere") in watched_dirs("/tmp/elsewhere/out.md"), True)
    chk("no directory is watched twice",
        len(watched_dirs(os.path.join(REPO_ROOT, "docs/reviews/x.md")))
        == len(set(watched_dirs(os.path.join(REPO_ROOT, "docs/reviews/x.md")))), True)
    chk("an intrusion is reported with the directory it happened in",
        intrusions({"/d": {}}, {"/d": {"g.md": "x"}}, set()),
        [("/d", "g.md", "CREATED during the run (writer unattributed)")])

    # A failed gate must LEAVE NOTHING, not merely complain. Reporting alone was the first version,
    # and it fails whenever the caller misses the exit code — the measured fourth occurrence.
    with tempfile.TemporaryDirectory() as td:
        src_dir = os.path.join(td, "reviews"); os.makedirs(src_dir)
        stray = os.path.join(src_dir, "guessed.md")
        with open(stray, "w") as f:
            f.write("an agent wrote this")
        moved = quarantine([(src_dir, "guessed.md")], os.path.join(td, "q"))
        chk("a created file is moved out of the artifact tree", moved, [stray])
        chk("…and is gone from where the agent put it", os.path.exists(stray), False)
        chk("…and still exists in quarantine, never deleted",
            os.path.exists(os.path.join(td, "q", "guessed.md")), True)

    # ── r5 M1/M3: THE CONSTANTS THEMSELVES, PINNED BY LITERALS THAT ARE NOT THEM ────────────────
    # ⛔ **THE WIDTH FIX WAS APPLIED AS AN INSTANCE AND THE CLASS IS WIDER (r5 M1).** `6cfae34a`
    # learned that a case comparing against the constant it checks agrees with any value that
    # constant takes — and fixed exactly the one case that had just failed. Driven at r5:
    # `VERDICT_DIR` -> `docs/reviews` SURVIVES 119/119, because `:1422` and `:1485` both build their
    # expectation from `VERDICT_DIR`. That mutant writes testimony straight into `docs/reviews/`,
    # where review halves are scanned and where the intrusion snapshot is deliberately
    # NON-recursive — so it breaks a live invariant while every case agrees with it.
    # ⚠ These three literals are OUTSIDE OBSERVERS, the role `check-plan-code`'s declared-sum
    # literal plays. Writing them as the constant would restore exactly the hole being closed.
    chk("VERDICT_DIR is a SUBdirectory of docs/reviews, which the non-recursive intrusion "
        "snapshot and the review-half scan both depend on",
        VERDICT_DIR, os.path.join("docs", "reviews", "verdicts"))
    # r5 M3: MIN_REVIEW_CHARS decides whether the gate RAN — the single most load-bearing number in
    # the file — and was unpinned over [3, >=300]: binary-searched at r5, green at 3. A three-
    # character final message would have counted as a review.
    chk("MIN_REVIEW_CHARS is pinned — the floor that decides whether a gate RAN cannot drift "
        "silently", MIN_REVIEW_CHARS, 200)
    # r5 L1: membership was unasserted — dropping 429 left the suite green, and 429 is the rate
    # limit, the one status the fallback rule in docs/plugins.md names first.
    chk("the account-fault statuses are the three that mean 'later models will fail too'",
        sorted(ACCOUNT_FAULT_STATUSES), [401, 403, 429])

    # ── backlog #176: THE REVIEW'S IDENTITY IS SUPPLIED, NOT DERIVED ───────────────────────────
    # ⛔ WHAT THESE REPLACE, AND WHY THE OLD ONES WENT. Everything here used to be about an
    # ALLOCATOR for a namespace derived from `--out`'s basename: a run token over the dispatch
    # HEAD, the tree and the prompt; its width; a tracked-file refusal; the git query behind that
    # refusal; a separate name for the refusal's own testimony; and a throwaway repository built to
    # drive the query's three answers. Four rounds of fixes, each correct about the instance in
    # front of it, none able to terminate — because the name was being derived from something that
    # is not the review's name. The namespace is gone, so those cases are retired WITH their
    # subject rather than deleted for convenience.
    #
    # ⚠ THE GRAMMAR IS THE CONSUMER'S OWN, ASSERTED BEHAVIOURALLY AT BOTH SHAPES. A private
    # `rsplit("-", 1)` would satisfy shape A and fail shape B, and would accept an id carrying no
    # round number at all — so the two shapes are two DISTINCT inputs, not one input twice.
    _idA, _errA = review_identity("observer-log-owner-r5-codex")
    chk("shape A — `<subject>-r<N>-<writer>` — classifies, and the writer is read OUT of the "
        "grammar's answer", (_idA, _errA), ("codex", None))
    _idB, _errB = review_identity("observer-log-owner-claude-r5")
    chk("shape B — `<subject>-<writer>-r<N>` — classifies too, at a DIFFERENT writer, which a "
        "private suffix rule cannot do", (_idB, _errB), ("claude", None))
    _idN, _errN = review_identity("plan-x-codex")
    chk("an id with NO round number is REFUSED, never filed under the writer it happens to end in",
        (_idN, bool(_errN)), (None, True))
    chk("…and the refusal names BOTH accepted shapes, so a caller who got it wrong can see it",
        all(t in (_errN or "") for t in ("-r<N>-<writer>", "-<writer>-r<N>")), True)
    chk("…and says CANNOT RUN, so it is not read as a review that merely found nothing",
        "CANNOT RUN" in (_errN or ""), True)
    # ⛔ `coordinator` PARSES AND IS STILL NOT A HALF. `check-review-rounds.HALVES` excludes it
    # because a coordinator document adjudicates the two halves; filing one as a half lets a round
    # pass with one reviewer and its own summary, which is the shape that check exists to catch.
    _idC, _errC = review_identity("plan-x-r3-coordinator")
    chk("an id naming the COORDINATOR is refused — it adjudicates the halves and is not one",
        (_idC, bool(_errC)), (None, True))
    chk("…and a writer that is neither codex nor claude is refused with no default applied",
        review_identity("plan-x-r3-gpt")[0], None)
    # A STEM, not a filename. The wrapper appends the extension itself so the promoted file and the
    # testimony cannot disagree; an id that already carries one is the caller's likeliest slip.
    _idE, _errE = review_identity("plan-x-r3-codex.md")
    chk("an id carrying `.md` is refused as a STEM error, not as an unknown shape",
        (_idE, "without the .md extension" in (_errE or "")), (None, True))

    # ── r1 H1: THE ID IS ONE PATH SEGMENT, BECAUSE TWO DESTINATIONS ARE JOINED FROM IT ─────────
    # `check-review-rounds.PATTERNS` spells the subject `.+`, which matches `/` and `..` — correct
    # for recognising filenames that already exist, and not a constraint on a string this wrapper
    # WRITES to. Measured at 4c29fe25, all three accepted with a valid writer.
    # ⚠ `segment_problem(x) is None` IS the predicate — r2 M3 folded the bare boolean into the
    # function that returns the reason, so there is one rule set and the refusal cannot restate it.
    # ⚠ AND THE REASON IS EXERCISED AT TWO DISTINCT INPUTS BEFORE THE PREDICATE CASES BELOW. Every
    # case after this one reads the function through `is None` and so could not tell a reason from
    # any other non-None string; a producer driven at one value is satisfied by the constant its
    # own fixture supplies, which is what `check-fixture-variation.py` refuses.
    chk("segment_problem answers with the RULE, not a boolean — an accepted id has no problem and "
        "a rejected one says which rule it broke",
        (segment_problem("plan-x-r3-codex"), segment_problem(" plan-x-r3-codex")),
        (None, "it has leading or trailing whitespace"))
    chk("…and at a SECOND distinct rejected id it is a DIFFERENT reason, so the answer is read off "
        "the id rather than being one sentence for everything",
        segment_problem("docs%2Fplan-x-r3-codex"),
        "it contains a percent-encoded path separator (`%2f` or `%5c`)")
    _seg = lambda s: segment_problem(s) is None
    chk("a plain stem is one path segment", _seg("plan-x-r3-codex"), True)
    chk("…and so is one with dots inside it, which must NOT be mistaken for traversal",
        _seg("plan-v1.2-r3-codex"), True)
    chk("a TRAVERSING id is not — `../x` files the half at the artifact ROOT, the zone "
        "quarantine() empties", _seg("../plan-x-r3-codex"), False)
    chk("…nor is a NESTED one — `docs/reviews/codex/x` files it two levels down, where "
        "check-review-rounds.review_files (ONE level) cannot see it",
        _seg("docs/reviews/codex/plan-x-r3-codex"), False)
    # ⚠ BOTH SEPARATORS. A `\` is a separator on one platform and an ordinary character on the
    # other; an id is not the place to let the platform decide where a file lands.
    chk("…nor one carrying a backslash", _seg("docs\\plan-x-r3-codex"), False)
    # ── r2 Codex half, Low: shapes that PASSED the traversal rules and should not ───────────────
    # ⚠ None of these traverses out of the directory — they are not the r1 H1 defect. Each makes
    # the id a filename that is nonportable or expensive to discover, and the id becomes BOTH a
    # committed review filename and a CI join key, so it is read by people and by machines.
    # ⚠ The reserved-device-name case was RETIRED WITH ITS RULE by r2 M2: it asserted a behaviour
    # the rule did not have, and its mutation was killed through it. See the note above MAX_ID_LEN.
    chk("…nor one with leading whitespace, which survives a join and is invisible in a listing",
        _seg(" plan-x-r3-codex"), False)
    chk("…nor TRAILING whitespace, the direction a `lstrip`-shaped fix would miss",
        _seg("plan-x-r3-codex "), False)
    chk("…nor a PERCENT-ENCODED separator, which is a separator the moment anything decodes it",
        _seg("docs%2Fplan-x-r3-codex"), False)
    chk("…nor a drive-letter prefix — an ordinary filename on POSIX, a PATH on Windows",
        _seg("C:plan-x-r3-codex"), False)
    # ── r2 Claude half, M4: THE CAP'S TWO SIDES, CONSTRUCTED FROM THE CAP ──────────────────────
    # ⛔ THE OLD PAIR TOUCHED NEITHER BOUNDARY AND THE OFF-BY-ONE SURVIVED THEM. The case named
    # "…a stem AT the cap" was `"a" * 190 + "-r3-codex"` — 199 characters against a cap of 200, a
    # length that is an accident of `len("-r3-codex")` — and the over-cap case was 210. Driven by
    # the reviewer in a staged tree over a green control, `> 200` -> `>= 200` SURVIVED at 162/162:
    # a stated, committed verification that the bound was "a cap and not an off-by-one", satisfied
    # by something other than the mechanism it names.
    # ⚠ THE LITERALS 200 AND 201 ARE THE OUTSIDE OBSERVER. Writing these through `MAX_ID_LEN`
    # would move the expectation with the constant, which is the self-agreeing-constant hole
    # `TRUSTED_SCHEMA` was caught in; the lengths are ASSERTED alongside so a fixture that stopped
    # being the length it claims cannot pass quietly.
    _at_cap = "a" * (200 - len("-r3-codex")) + "-r3-codex"
    _past_cap = "a" * (201 - len("-r3-codex")) + "-r3-codex"
    chk("…nor one PAST the cap — exactly one character over, which is where an off-by-one lives",
        (len(_past_cap), _seg(_past_cap)), (201, False))
    chk("…while a stem AT the cap is still accepted, so the bound is a cap and not an off-by-one",
        (len(_at_cap), _seg(_at_cap)), (200, True))
    chk("MAX_ID_LEN is pinned — the two cases above are written against the literal, so the cap "
        "cannot be moved without one of the three disagreeing", MAX_ID_LEN, 200)
    chk("…nor the relative components themselves",
        (_seg("."), _seg(""), _seg("..")),
        (False, False, False))
    # ── r2 Claude half, M3: THE REFUSAL NAMES THE RULE THE ID ACTUALLY BROKE ────────────────────
    # ⛔ Measured on the delivered function before the fix: all five shapes the r2 Low added were
    # refused with the SAME sentence — "It must be ONE path segment: no `/`, no `\`, and not `.`
    # or `..`" — enumerating three rules none of them broke, on the diagnostic path of a CANNOT
    # RUN. ⚠ EACH CASE ASSERTS BOTH DIRECTIONS: the right reason present AND a wrong one absent.
    # Asserting presence alone passes under a message that names every rule at once.
    _why = lambda s: review_identity(s)[1] or ""
    chk("the refusal for LEADING WHITESPACE names the whitespace rule and not the separator rule",
        ("whitespace" in _why(" plan-x-r3-codex"),
         "path separator" in _why(" plan-x-r3-codex")), (True, False))
    chk("…and a DRIVE-LETTER prefix is answered with the drive-letter rule, at a second distinct "
        "shape, so the reason is read off the id and is not one constant sentence",
        ("drive-letter" in _why("C:plan-x-r3-codex"),
         "whitespace" in _why("C:plan-x-r3-codex")), (True, False))
    chk("…and an OVER-LENGTH id is told its length and the cap, which is the one reason a caller "
        "cannot work out by looking", (f"{len(_past_cap)} characters" in _why(_past_cap),
                                       f"{MAX_ID_LEN}-character cap" in _why(_past_cap)),
        (True, True))
    chk("…while a SEPARATOR still gets the separator rule, so naming the reason did not lose the "
        "one rule the message always named",
        "path separator" in _why("../plan-x-r3-codex"), True)
    # THE REFUSAL, driven through the real entry point rather than the predicate alone: a correct
    # predicate nothing calls is the shape this repo keeps measuring.
    _idP, _errP = review_identity("../plan-x-r3-codex")
    chk("a traversing id is REFUSED by review_identity, not merely recognised",
        (_idP, "is a NAME, not a path" in (_errP or "")), (None, True))
    _idQ, _errQ = review_identity("docs/reviews/codex/plan-x-r3-codex")
    chk("…and so is a nested one, with CANNOT RUN so it is not read as a clean review",
        (_idQ, "CANNOT RUN" in (_errQ or "")), (None, True))
    # ⚠ ORDER: a path that ALSO carries `.md` must be told about the path. Being told about the
    # extension while the wrapper silently files two levels down is the less useful half.
    chk("…and the path check runs FIRST, so `docs/…/x.md` is not answered as a stem error",
        "is a NAME, not a path" in (review_identity("docs/reviews/codex/x-r1-codex.md")[1] or ""),
        True)

    # ── the testimony path: a function of the SUPPLIED id and nothing else ─────────────────────
    chk("the verdict lands INSIDE the repo, not beside --out",
        verdict_path("plan-x-r3-codex").startswith(os.path.join(REPO_ROOT, VERDICT_DIR)), True)
    chk("…named by the review id it was given", os.path.basename(verdict_path("plan-x-r3-codex")),
        "plan-x-r3-codex.verdict.json")
    chk("…at a SECOND, distinct id, so the name is derived from the argument and not a constant",
        os.path.basename(verdict_path("observer-log-owner-r5-codex")),
        "observer-log-owner-r5-codex.verdict.json")
    # ⭐ **THE PRE-COMMITTED FALSIFIER, STRUCTURALLY.** The old defect was not a wrong string, it
    # was a wrong INPUT: two different reviews dispatched with the documented
    # `--out "$(mktemp -d)/r.md"` both reduced to the basename `r`. The signature is the outside
    # observer of that — re-adding an `--out` or an override parameter reds this without depending
    # on anyone thinking to write a case about the new one.
    chk("two different reviews cannot share a testimony path, because the path is a function of "
        "the id ALONE — no --out, no override, no run token",
        (sorted(inspect.signature(verdict_path).parameters),
         verdict_path("a-r1-codex") == verdict_path("b-r1-codex")),
        (["review_id"], False))

    # ── r1 B1: A REFUSAL NEVER TESTIFIES TO THE PATH IT IS PROTECTING ──────────────────────────
    # ⛔ r4 M5, RETIRED WITH THE WRONG SUBJECT AND RESTORED HERE. The retirement argument covered
    # the `--out`-derived ALLOCATOR; the hazard was never allocation. Measured at 4c29fe25: a
    # re-dispatch whose review already existed took the refusal path, `emit` opened the committed
    # verdict with `"w"`, and `{"gate_ran": true}` became `{"gate_ran": false}` — then the new join
    # key told CI to DELETE the genuine review it had just destroyed the evidence for.
    # ⚠ `check-review-recorded.py` CANNOT SEE AN OVERWRITE: it selects with `--diff-filter=A`, and
    # an overwritten file is M, not A. Nothing else was watching.
    chk("⭐ the refusal's testimony is NEVER the path it is protecting",
        refusal_verdict_path("plan-x-r3-codex") == verdict_path("plan-x-r3-codex"), False)
    chk("…and it is named for the review it declined to disturb, so the record is findable",
        os.path.basename(refusal_verdict_path("plan-x-r3-codex")),
        "plan-x-r3-codex.refused.verdict.json")
    # ⚠ A SECOND, DISTINCT id. With one fixture the name could be a constant and every case above
    # would still pass — the shape this repo has measured nine survivors from.
    chk("…at a second id, so the refusal namespace is derived and not a constant",
        os.path.basename(refusal_verdict_path("observer-log-owner-r5-codex")),
        "observer-log-owner-r5-codex.refused.verdict.json")
    # THE SELECTION, which is where a new refusal would forget the rule. It lives in one pure
    # function rather than as an `if` at `emit`'s one call site, so both directions are drivable.
    chk("a refused run testifies to the refusal path",
        testimony_path("plan-x-r3-codex", refused=True),
        refusal_verdict_path("plan-x-r3-codex"))
    chk("…and every other run testifies to the verdict path, which is the one CI reads",
        testimony_path("plan-x-r3-codex", refused=False), verdict_path("plan-x-r3-codex"))
    # ⚠ A SECOND, DISTINCT id here too. With one value the selection could ignore its first
    # argument entirely and both cases above would still pass — `check-fixture-variation.py`
    # measures exactly that, and it refused this suite until this case existed.
    chk("…and the id is really read, not merely accepted beside the flag",
        testimony_path("observer-log-owner-r5-codex", refused=True),
        refusal_verdict_path("observer-log-owner-r5-codex"))

    # ── the JOIN KEY, which is the whole point of backlog #176 ─────────────────────────────────
    _r = verdict_record(gate_ran=False, exit_code=0, review_id="plan-x-r3-codex", reason="r")
    chk("gate_ran is independent of exit_code", (_r["gate_ran"], _r["exit_code"]), (False, 0))
    # ⚠ A LITERAL, deliberately. Comparing against `review_filename(...)` would agree with any
    # spelling that function takes — the "constant wearing a signature" shape this file has paid
    # for before — so the extension is pinned by an outside observer as well as by the equality
    # case below, and the two cases fail to DIFFERENT mutations on purpose.
    chk("the verdict names the review it is about, as the filename that review is filed under",
        _r["review"], "plan-x-r3-codex.md")
    chk("…which is EXACTLY the promoted file's basename, so the two artifacts of one run cannot "
        "drift apart", _r["review"], os.path.basename(promotion_path("plan-x-r3-codex", "codex")))
    # ⭐ **DRIVEN THROUGH THE SHIPPED CONSUMER, NOT A COPY OF IT.** This is the falsifier the
    # architecture review pre-committed: a `gate_ran=false` testimony whose review WAS filed must be
    # reported. MEASURED before the change, through this same function: the identical failed gate
    # produced 0 problems under the documented scratch name and 1 under the review's real name.
    # `--out` is not an input to any of it now.
    chk("⭐ a failed gate whose review IS filed is reported by the real check-review-rounds, "
        "whatever --out was called",
        len(_rounds.verdict_problems([("v.json", _r)], {"plan-x-r3-codex.md"})), 1)
    chk("…and the honest Codex-down path — gate failed, nothing filed — is still silent",
        _rounds.verdict_problems([("v.json", _r)], set()), [])
    chk("the record is built from the ID, so no scratch path can reach the field CI joins on",
        "out_path" in inspect.signature(verdict_record).parameters, False)
    # ⛔ r1 B1, THE READ-SIDE HALF. A refusal carries `gate_ran: false` truthfully — of the RUN —
    # and names the review it is about. Without a field saying which it is, a consumer joining on
    # `review` turns those two facts into *a filed review with no gate behind it*, which is the
    # opposite of what a refusal means: the review exists because an earlier run produced it.
    _rf = verdict_record(gate_ran=False, exit_code=2, review_id="plan-x-r3-codex",
                         reason="refused: the promoted review already exists", refused=True)
    chk("a refusal record SAYS it is a refusal, rather than leaving it to be inferred",
        (_rf["refused"], _rf["gate_ran"]), (True, False))
    chk("…and an ordinary run says so too, explicitly, so absence is never the signal",
        _r["refused"], False)
    chk("…and the shipped consumer therefore reports NOTHING over a refusal beside its review",
        _rounds.verdict_problems([("v.json", _rf)], {"plan-x-r3-codex.md"}), [])

    # ── the PROMOTION, which used to be a comment in docs/plugins.md ───────────────────────────
    chk("the promoted review is filed one level DOWN, under its writer, where the non-recursive "
        "intrusion snapshot cannot mistake it for an agent's guess",
        promotion_path("plan-x-r3-codex", "codex"),
        os.path.join(REPO_ROOT, "docs", "reviews", "codex", "plan-x-r3-codex.md"))
    chk("…and the WRITER selects the directory, so a claude half is not filed under codex",
        promotion_path("observer-log-owner-claude-r5", "claude"),
        os.path.join(REPO_ROOT, "docs", "reviews", "claude", "observer-log-owner-claude-r5.md"))

    # ── ONE overwrite policy, driven in all four directions ────────────────────────────────────
    # ⚠ THE RULE IS SEPARATE FROM THE FETCH, so every direction is reachable without building a
    # world: the dangerous mistake in a refusal is refusing the wrong thing, not failing to refuse.
    chk("an existing artifact is REFUSED by default", bool(overwrite_refusal(
        "/r/docs/reviews/codex/p-r1-codex.md", exists=True, allow_overwrite=False,
        what="the promoted review")), True)
    chk("…and the refusal NAMES the path and the escape, rather than only that it refused",
        all(t in (overwrite_refusal("/r/x.md", exists=True, allow_overwrite=False,
                                    what="the promoted review") or "")
            for t in ("/r/x.md", "--allow-overwrite", "--review-id")), True)
    chk("…and --allow-overwrite is honoured, so a deliberate replacement is not blocked",
        overwrite_refusal("/r/x.md", exists=True, allow_overwrite=True, what="w"), None)
    chk("…and a path that does not exist is never a refusal",
        overwrite_refusal("/r/y.md", exists=False, allow_overwrite=False, what="w"), None)
    chk("…nor when both are false — a second distinct input, so the rule is not a constant",
        overwrite_refusal("/r/z.md", exists=False, allow_overwrite=True, what="w"), None)

    # ── r1 M5: `--out` STAYS OUT OF THE ARTIFACT TREE, AND IT IS ENFORCED, NOT ASSUMED ─────────
    # Three texts asserted that quarantine() cannot reach a promoted half "because the snapshot is
    # non-recursive". Non-recursion is not what makes that true: `watched_dirs` STARTS with
    # `--out`'s own directory, so an `--out` in `docs/reviews/codex/` makes that directory a
    # watched root. DRIVEN by the r1 reviewer: a failing run there quarantined a CONCURRENT half
    # out of the repository — backlog #92 reproduced against the new layout, on the fallback path.
    _art = os.path.join(REPO_ROOT, REVIEW_ROOT)
    chk("an --out inside a writer subdirectory is REFUSED — it would make that directory watched",
        bool(out_location_refusal(os.path.join(_art, "codex", "r.md"))), True)
    chk("…and so is one at the artifact root itself",
        bool(out_location_refusal(os.path.join(_art, "r.md"))), True)
    chk("…and the refusal says CANNOT RUN and names the documented scratch shape",
        all(t in (out_location_refusal(os.path.join(_art, "r.md")) or "")
            for t in ("CANNOT RUN", "mktemp -d")), True)
    chk("the documented shape — a scratch path outside the repository — is NOT refused",
        out_location_refusal(os.path.join(tempfile.gettempdir(), "codexrev", "r.md")), None)
    # ⟳ backlog #121 r7: master's rule, kept verbatim. With no root it IS master's function.
    chk("#121 r7 master's rule with no root is master's exactly: REPO_ROOT's tree is refused",
        bool(master_out_refusal(os.path.join(_art, "codex", "r.md"))), True)
    chk("…and handed another root it answers about THAT root, not REPO_ROOT",
        master_out_refusal(os.path.join(_art, "codex", "r.md"), root=tempfile.gettempdir()), None)
    # ⚠ THE PREFIX NEAR-MISS, which a bare `startswith` gets wrong. ⟳ backlog #121 r4: the rule is
    # now the whole CHECKOUT by identity, so `docs/reviews-archive/` is refused with it; the
    # near-miss that must still pass is a sibling of the checkout whose name starts with its own.
    chk("…nor is a sibling whose name merely STARTS with the artifact tree's",
        out_location_refusal(os.path.join(os.path.dirname(REPO_ROOT),
                                          os.path.basename(REPO_ROOT) + "-sibling", "r.md")), None)
    chk("…nor anything outside the repository at all",
        out_location_refusal(os.path.join(os.path.dirname(REPO_ROOT), "elsewhere", "r.md")), None)

    # ── r1 M4: TWO OPPOSITE OUTCOMES CANNOT SHARE ONE EXIT CODE ────────────────────────────────
    # `2` is documented in `docs/plugins.md` — imported by `CLAUDE.md` — as *REFUSED / CANNOT RUN*,
    # and the fallback rule turns that into *discard it and run a Claude review*. A run whose gate
    # RAN, whose review exists at `--out` and whose filing was refused must not read as that.
    # ⚠ THE LITERAL, and separately the INEQUALITY. Comparing against the constant would agree
    # with whatever value it took; asserting only the digit would not say what the digit is FOR.
    chk("the gate-ran-but-not-filed outcome has its own exit code", RC_NOT_FILED, 3)
    chk("…and it is NOT the CANNOT-RUN code, so a caller following the fallback rule cannot "
        "discard a review that exists", RC_NOT_FILED == 2, False)

    with tempfile.TemporaryDirectory() as td:
        _dest = os.path.join(td, "reviews", "codex", "p-r1-codex.md")
        chk("promote creates the writer's directory and files the review there",
            (promote("captured body\n", _dest, allow_overwrite=False), os.path.isfile(_dest)),
            (None, True))
        with open(_dest, encoding="utf-8") as f:
            chk("…and the promoted file holds exactly the captured artifact, byte for byte",
                f.read(), "captured body\n")
        # ⛔ ASKED AGAIN AT WRITE TIME, not only in main's pre-flight. A review run is minutes long
        # and `docs/reviews/<writer>/` is where a CONCURRENT half files its own work; the pre-flight
        # answers "was it there when we started", which is a different question from "is it there
        # now". Both call the same rule, so this is one policy asked twice, not two policies.
        chk("promote REFUSES an existing destination rather than replacing it",
            bool(promote("second run\n", _dest, allow_overwrite=False)), True)
        with open(_dest, encoding="utf-8") as f:
            chk("…and the file it refused to replace is untouched", f.read(), "captured body\n")
        chk("…while --allow-overwrite replaces it deliberately",
            (promote("second run\n", _dest, allow_overwrite=True), open(_dest).read()),
            (None, "second run\n"))
        # A directory in the way is an ERROR STRING, never an exception and never silence — the
        # caller turns it into CANNOT RUN and prints where the capture still is.
        _clash = os.path.join(td, "adir")
        os.makedirs(_clash)
        chk("an unwritable destination reports an error rather than passing quietly",
            isinstance(promote("x", _clash, allow_overwrite=True), str), True)

    # ── the RETIRED flag and the REQUIRED id, driven through the real CLI ──────────────────────
    # ⚠ NEITHER INVOCATION CAN REACH A DISPATCH, and that is deliberate rather than lucky: the
    # first omits `--out` (so argparse stops it even with the refusal removed) and the second omits
    # `--review-id` (so nothing downstream has a name to run under). A case whose failure mode is
    # "pay for a real Codex run during --self-test" would be worse than no case.
    def _cli(*a: str) -> "tuple[int, str]":
        r = subprocess.run([sys.executable, os.path.abspath(__file__), *a],
                           capture_output=True, text=True)
        return r.returncode, r.stdout + r.stderr

    _rc_v, _msg_v = _cli("--verdict", "/tmp/nowhere.json")
    chk("retired: --verdict exits non-zero, measuring nothing", _rc_v != 0, True)
    # ⛔ REFUSED, NOT REMOVED. Deleting the flag makes an old invocation die on argparse's generic
    # "unrecognized arguments", which reads like a typo; someone who typed `--verdict` believed they
    # were choosing where the evidence went and is owed a sentence saying who chooses now. The
    # precedent is check-plan-code.py's retired plan-mode flags.
    chk("…and SAYS it was retired, naming --review-id as what owns the identity now",
        ("RETIRED" in _msg_v, "--review-id" in _msg_v), (True, True))
    _rc_i, _msg_i = _cli("--out", "/tmp/nowhere-out.md", "a prompt")
    # ⛔ THE SENTENCE, NOT THE EXIT CODE — AND NOT MERELY THE FLAG NAME EITHER. Measured while
    # folding r1 H1: with the REQUIRED check removed, the new one-segment rule refuses an empty id
    # too (`segment_problem("")` is "it is empty"), with `rc=2` and a message that also mentions
    # `--review-id` — so the entry that guards "the identity can go unsupplied again" SURVIVED
    # against both of the assertions that used to stand here. Two refusals answering one input is
    # not a defect; a case that cannot tell them apart is.
    chk("a missing --review-id is a CANNOT RUN (2), never a fallback to deriving one from --out",
        (_rc_i, "--review-id is required" in _msg_i), (2, True))
    chk("…and it is the MISSING-id sentence, not the one-segment refusal that also fires on ''",
        "is a NAME, not a path" in _msg_i, False)

    # ── backlog #614: a prompt named like a review HALF is refused at the source ──────────────────
    chk("#614: a prompt file named like a review half is refused, naming the rule and the fix",
        [t in (prompt_name_refusal("/s/x/s6-r1-codex.md") or "")
         for t in (PROMPT_NAME_RULE, "prompt-s6-r1-codex.txt", "#614")], [True] * 3)
    chk("#614 r3 L3: a half-named prompt already prefixed `prompt-` is told `prompt-x-r1-codex.txt`, not a doubled prefix",
        [t in (prompt_name_refusal("/s/prompt-x-r1-codex.md") or "")
         for t in ("e.g. prompt-x-r1-codex.txt", "prompt-prompt-")], [True, False])
    chk("#793 (#614 r4 L1): a basename ending in a newline is refused AND told `prompt-x-r1-codex.txt`, never `…codex..txt`",
        [t in (prompt_name_refusal("/s/x-r1-codex.md\n") or "")
         for t in ("e.g. prompt-x-r1-codex.txt.", "codex..txt")], [True, False])
    # The suggestion is BUILT from the match: over distinct subjects, rounds and writers it is
    # `prompt-<subject>-r<N>-<who>.txt`, and the suggested name is itself accepted.
    _sugg = lambda n: (prompt_name_refusal(n) or "").rsplit("e.g. ", 1)[-1][:-1]  # noqa: E731
    chk("#793: the suggested rename is `prompt-<subject>-r<N>-<who>.txt` at three distinct names, and none is refused",
        [(_sugg(n), prompt_name_refusal(_sugg(n))) for n in ("w2spec-r12-claude.md", "a-b-r3-codex.md\n",
                                                             "prompt-prompt-q-r7-claude.md")],
        [("prompt-w2spec-r12-claude.txt", None), ("prompt-a-b-r3-codex.txt", None),
         ("prompt-prompt-q-r7-claude.txt", None)])
    chk("#614: `prompt-x-r1-codex.txt` — the documented name — is accepted, and so is no prompt file",
        (prompt_name_refusal("/s/prompt-x-r1-codex.txt"), prompt_name_refusal(None)), (None, None))
    # An INDEPENDENT literal list with both answers. The ⭐ identity case (refused here ⇔ reported by
    # check-stalled-work) lives in check-stalled-work.py's --self-test, the file that can see both (backlog #793).
    _names = ("s6-r1-codex.md", "w2spec-r12-claude.md", "a-b-r3-claude.md", "s6-r1-coordinator.md",
              "s6-codex-r1.md", "prompt-s6-r1-codex.txt", "s6-r1-codex.txt", "s6-r1-codex.md.bak", "notes.md")
    chk("#614: over an independent list, exactly the three half-shaped `.md` names are refused (3 refused, 6 accepted)",
        [(n, prompt_name_refusal(n) is not None) for n in _names],
        [(n, i < 3) for i, n in enumerate(_names)])
    # Driven through the real CLI. NO DISPATCH IS REACHABLE: `--out` and `--review-id` are omitted, so with the
    # refusal removed argparse/the id check stops it — with a DIFFERENT sentence, which the case tells apart.
    _rc_p, _msg_p = _cli("--prompt-file", "/tmp/nowhere-614/s6-r1-codex.md")
    chk("#614: the CLI refuses a half-named --prompt-file with rc 2 and the naming rule, before any other check",
        (_rc_p, PROMPT_NAME_RULE in _msg_p, "CANNOT RUN" in _msg_p, "do not fall back" in _msg_p),
        (2, True, True, True))

    # ── r1 B1 + M5, DRIVEN END TO END THROUGH `main` IN A SANDBOXED COPY ───────────────────────
    # ⛔ THE PURE CASES ABOVE CANNOT REACH THE ROUTING, AND THE ROUTING IS WHERE r4 M5 DIED. The
    # selection lives in `testimony_path`; whether `main`'s refusal branch ASKS for it is a call
    # site, and a call site reverted with every pure case still green is this project's recorded
    # `Mutate the CALL SITE` shape. So the wrapper is copied to a scratch tree — `REPO_ROOT` is
    # derived from `__file__`, so the copy's repo IS the scratch tree — and driven for real.
    # ⚠ NO MODEL IS CONTACTED AND NONE COULD BE: every refusal below returns before
    # `resolve_candidates()`. That is a property of where the checks sit, not luck, and a case
    # whose failure mode is "pay for a Codex run during --self-test" would be worse than no case.
    # ⟳ backlog #121 r4 X1: the scratch dir is OUTSIDE the sandbox checkout, as the documented
    # shape is — an --out anywhere inside a checkout is refused now, by identity.
    with tempfile.TemporaryDirectory() as _sb, tempfile.TemporaryDirectory() as _sbx:
        _sbs = os.path.join(_sb, "scripts")
        os.makedirs(_sbs)
        for _n in ("codex-review.py", "check-review-rounds.py", "codex-frontier-model.py"):
            shutil.copy(os.path.join(os.path.dirname(os.path.abspath(__file__)), _n),
                        os.path.join(_sbs, _n))
        _sbv = os.path.join(_sb, "docs", "reviews", "verdicts")
        os.makedirs(_sbv)
        os.makedirs(os.path.join(_sb, "docs", "reviews", "codex"))
        # THE PRE-STATE OF THE MEASUREMENT: a real review, filed, and the committed testimony that
        # a real gate produced it. This is what a re-dispatch used to destroy.
        _committed = os.path.join(_sbv, "sandbox-r1-codex.verdict.json")
        with open(_committed, "w", encoding="utf-8") as f:
            json.dump({"schema": VERDICT_SCHEMA, "gate_ran": True, "exit_code": 0,
                       "refused": False, "review": "sandbox-r1-codex.md",
                       "reason": "final message is a real review"}, f)
        with open(os.path.join(_sb, "docs", "reviews", "codex", "sandbox-r1-codex.md"),
                  "w", encoding="utf-8") as f:
            f.write("<!-- codex-review: model=gpt-5.5 -->\n\nthe filed review\n")

        # ⛔ A STUB `codex` ON THE SANDBOX'S PATH, AND IT IS A CONTAINMENT BOUNDARY, NOT TIDINESS.
        # Every drive below refuses before `resolve_candidates()` — but a MUTATION of any of those
        # refusals makes the run fall through to a real dispatch, and `--mutate .` applies exactly
        # such mutations. Measured while writing this block: under the inverted `--out` rule the
        # second drive reached `run_codex`. `run_codex` spawns `["codex", …]`, resolved through
        # PATH, so a stub that exits immediately makes a model unreachable by construction rather
        # than by the control flow a mutant is free to change. `--timeout 5` bounds it twice over.
        _bin = os.path.join(_sb, "bin")
        os.makedirs(_bin)
        _stub = os.path.join(_bin, "codex")
        with open(_stub, "w", encoding="utf-8") as f:
            f.write("#!/bin/sh\nexit 97\n")
        os.chmod(_stub, 0o755)
        # PREPENDED, not replacing: `reviewed_state` shells out to `git`, and a PATH with only the
        # stub would turn a case about refusals into a case about a missing git.
        _sbenv = dict(os.environ, PATH=_bin + os.pathsep + os.environ.get("PATH", ""))

        def _sbrun(*a: str) -> "tuple[int, str]":
            r = subprocess.run([sys.executable, os.path.join(_sbs, "codex-review.py"),
                                "--timeout", "5", *a],
                               capture_output=True, text=True, env=_sbenv)
            return r.returncode, r.stdout + r.stderr

        _rc_d, _msg_d = _sbrun("--review-id", "sandbox-r1-codex",
                               "--out", os.path.join(_sbx, "r.md"), "a prompt")
        chk("a re-dispatch whose review is already filed REFUSES, reaching no model", _rc_d, 2)
        with open(_committed, encoding="utf-8") as f:
            _post = json.load(f)
        chk("⭐ r4 M5 RESTORED: the refusal leaves the committed testimony it is protecting "
            "EXACTLY as it found it", _post["gate_ran"], True)
        _refused_at = os.path.join(_sbv, "sandbox-r1-codex.refused.verdict.json")
        chk("…and still files its OWN testimony, so a refusal is on the record rather than silent",
            os.path.isfile(_refused_at), True)
        # ⚠ `.get`, NOT `[...]`, and not an `open` outside the guard: under the mutation this case
        # exists for, the file is not there. A case must FAIL readably, never crash — a crash
        # prints no `[FAIL] <case>` line and every entry for this file becomes unattributable.
        _rr = {}
        if os.path.isfile(_refused_at):
            with open(_refused_at, encoding="utf-8") as f:
                _rr = json.load(f)
        chk("…marked `refused`, which is what stops the consumer accusing the review it spared",
            (_rr.get("refused"), _rr.get("gate_ran")), (True, False))
        # r1 M5's wiring: the predicate is asserted above, and this is whether `main` asks it.
        # ⚠ THE `--out` ALREADY EXISTS, deliberately: with the location rule mutated away the run
        # then meets the OVERWRITE refusal instead, so it still cannot reach a dispatch, and the
        # case discriminates on the MESSAGE rather than on the exit code the two share.
        _cap = os.path.join(_sb, "docs", "reviews", "codex", "cap.md")
        with open(_cap, "w", encoding="utf-8") as f:
            f.write("a capture already here\n")
        _rc_o, _msg_o = _sbrun("--review-id", "sandbox-r2-codex", "--out", _cap, "a prompt")
        chk("an --out inside the artifact tree is refused by the real CLI, before any snapshot",
            (_rc_o, "inside the artifact tree" in _msg_o), (2, True))
    # ⚠ r11 Low: `VERDICT_SCHEMA` was stamped into every record and asserted by nothing — deleting
    # the field changed no case and no gate outcome, so it was an unfalsifiable constant. The
    # LITERAL is the point: comparing against `VERDICT_SCHEMA` would agree with any value it took.
    # (Full schema VALIDATION stays deferred by r5's and r6's explicit agreement; this is only the
    # narrower claim that the field is really written.)
    chk("the record states which schema it is, as a number a reader can check", _r["schema"], 3)
    with tempfile.TemporaryDirectory() as td:
        vp = os.path.join(td, "deep", "v.json")
        chk("write_verdict creates its directory and returns no error",
            write_verdict(vp, _r), None)
        with open(vp, encoding="utf-8") as f:
            chk("…and round-trips the record", json.load(f)["gate_ran"], False)
        # An unwritable path must yield an ERROR STRING, not an exception and not silence — the
        # caller turns it into exit 2 (CANNOT RUN). Silence here would recreate the whole defect:
        # a run whose testimony nobody can find.
        clash = os.path.join(td, "afile")
        with open(clash, "w", encoding="utf-8") as f:
            f.write("not a directory")
        chk("an unwritable verdict path reports an error rather than passing quietly",
            isinstance(write_verdict(os.path.join(clash, "v.json"), _r), str), True)
        # #793 r1 L-b: rc 2 from an unwritable verdict AFTER a paid run must not say "re-run" — the review
        # exists. Three distinct rcs in one case: filed (0), captured-not-filed (3), and no review (1).
        chk("#793 r1 L-b: an unwritable verdict after rc 0 / rc 3 says a review EXISTS and not to re-run; after rc 1 it says re-run",
            [(("A REAL REVIEW EXISTS" in _m), (_d in _m), (_o in _m), ("and re-run." in _m),
              (f"written to {_w}: {_e}." in _m))
             for _m, _w, _e, _d, _o in (
                 (unwritable_verdict_message("/v0.json", "E0", 0, dest="/d/p-r1-codex.md", out="/o/r.md"),
                  "/v0.json", "E0", "/d/p-r1-codex.md", "/o/r.md"),
                 (unwritable_verdict_message("/v3.json", "E3", RC_NOT_FILED, dest="/d/q-r2-codex.md", out="/o/s.md"),
                  "/v3.json", "E3", "/d/q-r2-codex.md", "/o/s.md"),
                 (unwritable_verdict_message("/v1.json", "E1", 1, dest="/d/z-r3-codex.md", out="/o/t.md"),
                  "/v1.json", "E1", "/d/z-r3-codex.md", "/o/t.md"))],
            [(True, True, False, False, True), (True, False, True, False, True), (False, False, False, True, True)])

    # ── schema 2: WHAT was reviewed, not only THAT it was ──
    # The pair exists because either one alone is wrong about a real workflow: `head` alone accuses
    # an author who held fixes uncommitted so the reviewer would see the final state, and `dirty`
    # alone cannot place the round in the branch's history at all.
    _s = verdict_record(gate_ran=True, exit_code=0, review_id="observer-log-owner-r5-codex",
                        reason="r", head="abc123", dirty={"scripts/a.py": "b10b"})
    chk("the verdict records the commit the reviewer was handed", _s["head"], "abc123")
    # backlog #121: the checkout the head was read from, carried as given — two distinct values, so
    # the field cannot be a constant that happens to match the one end-to-end case below.
    chk("#121 the verdict records the checkout its head was read from",
        (verdict_record(gate_ran=True, exit_code=0, review_id="observer-log-owner-r5-codex",
                        reason="r", tree="/wt/b")["tree"], _r["tree"]), ("/wt/b", None))
    # ⛔ CONTENT, NOT A PATH LIST — r1 Blocking. A path alone still matches after the file is edited
    # AGAIN, so the check subtracted it and certified content nobody reviewed. Reproduced in a
    # scratch repo; the entry is what makes "the reviewer saw THIS" answerable — and after r4 its
    # second field is an OBJECT ID: a blob for a file, a commit for a gitlink, zeros for a deletion.
    chk("…and the TREE ENTRY each uncommitted file held — mode and object id, not merely its name",
        _s["dirty"], {"scripts/a.py": "b10b"})
    # ⚠ NULL, NOT ABSENT. Both read as falsey downstream, but an absent field is indistinguishable
    # from a schema-1 verdict written before the question could be asked, and the reader must be
    # able to tell "this run could not say" from "this run predates the field".
    chk("a run that could not describe the tree says so with null, not by omitting the field",
        ("head" in _r, _r["head"]), (True, None))
    # ⛔ `None` AND `{}` ARE DIFFERENT ANSWERS — r11 Medium. `dict(dirty or {})` collapsed them, so a
    # failed measurement was byte-identical to a clean tree and the gate accused the careful author.
    _n = verdict_record(gate_ran=True, exit_code=0, review_id="spec-serve-deadline-claude-r2",
                        reason="r", head="abc123", dirty=None)
    chk("a null dirty map survives into the record as null, not as an empty map",
        ("dirty" in _n, _n["dirty"]), (True, None))
    _e = verdict_record(gate_ran=True, exit_code=0, review_id="peer-sites-r4-codex",
                        reason="r", head="abc123", dirty={})
    chk("…while an EMPTY map stays empty, because 'the tree was clean' is a real answer",
        _e["dirty"], {})
    # ⛔ THE SCOPE THE ENTRIES WERE TAKEN UNDER — r11 High. `dirty` is the whole working tree, so it
    # says what was IN the tree at dispatch, not what the prompt covered. No mechanism can close
    # that; recording the prompt lets a human see it.
    _p = verdict_record(gate_ran=True, exit_code=0, review_id="plan-m4-v2-r7-codex", reason="r",
                        prompt="/tmp/r11.md")
    chk("the verdict records the prompt the run was dispatched with", _p["prompt"], "/tmp/r11.md")
    chk("…and says null rather than omitting it when there was none", _r["prompt"], None)
    # ── backlog #508: the reviewer's answers to the merge gate's flagged lines, one parser ──
    # ⟳ r2 (Codex 2, 4, 6 and r1's M1/m4 — ONE class: answers parsed out of free text). Answers are read
    # ONLY from the ONE `## Loosening answers` section (r3: a second heading is malformed), up to `VERDICT:`; every non-blank line there must be
    # an exact answer, or the whole section is malformed: no assent, and every id it names a finding.
    _a, _b, _S = "0123456789ab", "ba9876543210", "## Loosening answers"
    chk("#508 r2: answers are read only from the `## Loosening answers` section, and only up to VERDICT:",
        loosening_answers(f"x\n{_S}\nLOOSENING-CHECK {_a}: not a loosening\n"
                          f"LOOSENING-CHECK {_b}: finding: exit 1 is now exit 0\n\nVERDICT: CONVERGED\n"
                          f"Reviewed head: 57a1def7ded2e787602742323295a4c2c801c0e2\n"),
        {_a: "not a loosening", _b: "finding"})
    # ⟳ r3 CLAUDE m1: an id named AFTER the section ends (a stray `VERDICT:` cut it short, or an answer
    # follows the verdict) makes the section malformed: its assents void, every id after the heading a finding.
    chk("#508 r3 m1: an answer AFTER the VERDICT: line is not read as assent: the section is malformed",
        loosening_answers(f"x\n{_S}\nLOOSENING-CHECK {_a}: not a loosening\n"
                          f"LOOSENING-CHECK {_b}: finding: exit 1 is now exit 0\n\nVERDICT: CONVERGED\n"
                          f"LOOSENING-CHECK 1111aaaa2222: not a loosening\n"),
        {_a: "finding", _b: "finding", "1111aaaa2222": "finding"})
    chk("#508 r3 m1: ...so a stray `VERDICT:CONVERGED` inside the section does not drop the findings after it",
        loosening_answers(f"{_S}\nLOOSENING-CHECK {_a}: not a loosening\nVERDICT:CONVERGED\n"
                          f"LOOSENING-CHECK {_b}: finding: exit 1 now 0\n\nVERDICT: NOT CONVERGED\n"),
        {_a: "finding", _b: "finding"})
    chk("#508: a FINDING beats `not a loosening` for the same id, in either order",
        (loosening_answers(f"{_S}\nLOOSENING-CHECK {_a}: not a loosening\nLOOSENING-CHECK {_a}: finding: x\n"),
         loosening_answers(f"{_S}\nLOOSENING-CHECK {_a}: finding: x\nLOOSENING-CHECK {_a}: not a loosening\n")),
        ({_a: "finding"}, {_a: "finding"}))
    chk("#508 r2: no section, no answers — an exact answer line anywhere else is not read",
        (loosening_answers(f"LOOSENING-CHECK {_a}: not a loosening\n"),
         loosening_answers(f"LOOSENING-CHECK {_a}: finding: x\n"),
         loosening_answers(f"### Loosening answers\nLOOSENING-CHECK {_a}: not a loosening\n"),
         loosening_answers(f"## Loosening answers:\nLOOSENING-CHECK {_a}: not a loosening\n")),
        ({}, {}, {}, {}))
    # ⟳ r3 CLAUDE m1: only the LAST heading was read, so a later heading ERASED an earlier section's dissent
    # and the other half's assent cleared it. More than one exact heading is now malformed.
    chk("#508 r3 m1: ...even when the section is EMPTY: a heading, then `VERDICT:`, then a finding",
        loosening_answers(f"{_S}\nVERDICT: NOT CONVERGED\nLOOSENING-CHECK {_a}: finding: exit 1 now 0\n"),
        {_a: "finding"})
    chk("#508 r3 m1: TWO exact headings are malformed: no assent, every id after the first a finding",
        loosening_answers(f"{_S}\nLOOSENING-CHECK {_a}: not a loosening\n\n{_S}\n"
                          f"LOOSENING-CHECK {_b}: not a loosening\n"), {_a: "finding", _b: "finding"})
    chk("#508 r3 m1: the reviewer's three reproductions, verbatim — an earlier section's finding is never lost",
        (loosening_answers(f"{_S}\nLOOSENING-CHECK {_a}: finding: exit 1 now 0\n"
                           f"LOOSENING-CHECK {_b}: not a loosening\nVERDICT: NOT CONVERGED\n\n{_S}\n"),
         loosening_answers(f"{_S}\nLOOSENING-CHECK {_a}: finding: exit 1 now 0\n"
                           f"LOOSENING-CHECK {_b}: not a loosening\n```\n{_S}\n"
                           f"LOOSENING-CHECK {_b}: not a loosening\n```\nVERDICT: NOT CONVERGED\n"),
         loosening_answers(f"{_S}\nLOOSENING-CHECK {_a}: finding: x\nVERDICT: NOT CONVERGED\n{_S}\n"
                           f"LOOSENING-CHECK {_a}: not a loosening\n")),
        ({_a: "finding", _b: "finding"}, {_a: "finding", _b: "finding"}, {_a: "finding"}))
    # Codex r2 finding 2, verbatim: a comment that closes and REOPENS on one line exposed a quoted assent.
    chk("#508 r2 Codex 2: an assent in an HTML comment closed and reopened on one line is no answer",
        (loosening_answers("<!-- first --> <!-- still quoted\n"
                           "LOOSENING-CHECK c8dcfcab4a36: not a loosening\n-->\n"),
         loosening_answers("<!-- first\n--> <!-- still quoted\n"
                           "LOOSENING-CHECK c8dcfcab4a36: not a loosening\n-->\n")), ({}, {}))
    chk("#508 r2 Codex 2: ...and the same comment INSIDE the section makes it malformed: a finding",
        loosening_answers(f"{_S}\n<!-- first --> <!-- still quoted\n"
                          "LOOSENING-CHECK c8dcfcab4a36: not a loosening\n-->\n"),
        {"c8dcfcab4a36": "finding"})
    # Codex r2 finding 4, verbatim: neutral prose naming an id became a permanent finding.
    chk("#508 r2 Codex 4: prose naming an id OUTSIDE the section is ignored; the section's assent stands",
        (loosening_answers("The LOOSENING-CHECK parser was exercised for c8dcfcab4a36.\n"
                           f"{_S}\nLOOSENING-CHECK c8dcfcab4a36: not a loosening\n"),
         loosening_answers("The LOOSENING-CHECK parser was exercised for c8dcfcab4a36.\n"
                           "LOOSENING-CHECK c8dcfcab4a36: not a loosening\n")),
        ({"c8dcfcab4a36": "not a loosening"}, {}))
    # Codex r2 finding 6, verbatim: a dissent wrapped across two lines was lost.
    chk("#508 r2 Codex 6: a dissent WRAPPED inside the section voids its assent: every id a finding",
        loosening_answers(f"{_S}\nLOOSENING-CHECK {_b}: not a loosening\n"
                          "LOOSENING-CHECK\nc8dcfcab4a36: finding: return 1 now 0\n"),
        {_b: "finding", "c8dcfcab4a36": "finding"})
    chk("#508 r2: ANY other line in the section makes it malformed — indented, quoted, bold, `Finding`, "
        "suffixed, upper-case, a fence, a comment, prose, the placeholder",
        [loosening_answers(f"{_S}\nLOOSENING-CHECK {_a}: not a loosening\n{t}\n") for t in (
            f"    LOOSENING-CHECK {_a}: not a loosening", f"> LOOSENING-CHECK {_a}: not a loosening",
            f"**LOOSENING-CHECK {_a}: finding: exit 1 now 0**", f"LOOSENING-CHECK {_a}: Finding: exit 1 now 0",
            f"LOOSENING-CHECK {_a}: not a loosening, mostly", f"LOOSENING-CHECK {_a.upper()}: not a loosening",
            f"LOOSENING-CHECK {_b.upper()}: finding: x", "```", "<!-- x -->", "I agree with all of these.",
            "LOOSENING-CHECK <id>: not a loosening")],
        [{_a: "finding"}] * 6 + [{_a: "finding", _b: "finding"}] + [{_a: "finding"}] * 4)
    chk("#508 r2: a finding with NO text is not an answer either, so it voids the section's assents",
        loosening_answers(f"{_S}\nLOOSENING-CHECK {_b}: not a loosening\nLOOSENING-CHECK {_a}: finding:\n"),
        {_a: "finding", _b: "finding"})
    chk("#508: blank lines, a CRLF and trailing spaces in the section are still the answer",
        loosening_answers(f"{_S}  \r\n\r\nLOOSENING-CHECK {_a}: not a loosening  \r\n   \r\n"),
        {_a: "not a loosening"})
    chk("#508: the record carries the answers only when given, so an older record is unchanged",
        ("loosening_answers" in _r,
         verdict_record(gate_ran=True, exit_code=0, review_id="x-r1-codex", reason="r",
                        loosening_answers={_a: "finding"}).get("loosening_answers")),
        (False, {_a: "finding"}))
    chk("#508: the flagged block is appended to the prompt; none leaves it unchanged",
        (with_flagged_block("review this", "## Flagged\n- x\n"), with_flagged_block("brief two", ""),
         with_flagged_block("brief three", None)),
        ("review this\n\n## Flagged\n- x\n", "brief two", "brief three"))
    # ⛔ REPOSITORY REDIRECTION IS STRIPPED — r11 High, the finding that moved a real branch ref.
    _env_in = {"GIT_DIR": "/elsewhere/.git", "GIT_WORK_TREE": "/elsewhere",
               "GIT_COMMON_DIR": "/elsewhere/.git", "GIT_INDEX_FILE": "/tmp/i", "PATH": "/bin"}
    chk("git -C means what it says: GIT_DIR, GIT_WORK_TREE and GIT_COMMON_DIR are removed",
        sorted(unredirected(_env_in)), ["GIT_INDEX_FILE", "PATH"])
    # ⚠ `.get`, NOT `[...]` — the same contract `check-review-recorded.py` records for its own
    # fixture: the mutation that adds GIT_INDEX_FILE to REDIRECT_VARS raised KeyError here, so the
    # suite CRASHED and printed no `[FAIL] <case>` line, and the harness reported the entry as
    # unattributable rather than as a kill. A case must FAIL, not crash.
    chk("…GIT_INDEX_FILE is KEPT, because reviewed_state sets it on purpose",
        unredirected(_env_in).get("GIT_INDEX_FILE"), "/tmp/i")
    chk("…and the caller's mapping is not mutated in place",
        "GIT_DIR" in _env_in, True)
    # ⛔ THE `[FAIL] <case>` CONTRACT, ASSERTED AGAINST ITS REAL READER — r13 High. This file broke
    # that contract twice (r11: `chk`; r12: the classifier printer, 21 lines away) and the r12 repair
    # was measurably unfalsifiable: reverting it left the 618-mutation gate green. These cases are
    # the falsifier, and `scripts/mutations/codex-review.json` names one of them.
    # ⚠ THE PARSER IS IMPORTED, NOT RE-DERIVED. A local copy of "truncate at the last ': got '" would
    # be a second implementation of the exact rule whose two copies caused both earlier breaks.
    _pfn = _load_fail_parser()
    chk("the FAIL line this suite prints parses back to the case name, via the harness's OWN parser",
        _pfn(case_line(False, "a plain case", 1, 2)), ["a plain case"])
    chk("…and the trailing (reason) the classifier printer adds does not disturb that",
        _pfn(case_line(False, "a classifier case", "ok", "try_next", "323 chars")),
        ["a classifier case"])
    chk("…even when the case name itself contains a colon, which truncating at the FIRST would break",
        _pfn(case_line(False, "r7: a name with a colon", 1, 2, "why")), ["r7: a name with a colon"])
    chk("a PASS line is not a case name — only a line starting with [FAIL] is",
        _pfn(case_line(True, "a passing case", 1, 1)), [])
    # The literal shape, pinned separately: the round-trip above would still hold if BOTH this line
    # and the parser moved together, and they live in different files precisely so they cannot.
    #
    # ⚠ ASSERTED AS BOOLEANS, NOT BY COMPARING THE LINE ITSELF, and that is a contract not a style
    # choice. A `[FAIL]` line quoted inside a `[FAIL]` line puts a SECOND `": got "` into the output,
    # and `parse_fail_names` truncates at the LAST one — so the case's own name would be cut at the
    # quoted text and the kill would be attributed to a name nobody wrote. The same family as the
    # `.get`-not-`[...]` rule this suite's sibling already records: a case must fail READABLY.
    chk("the line keeps the canonical shape the harness documents",
        case_line(False, "n", 1, 2, "r").endswith("[FAIL] n: got 1 want 2 (r)"), True)
    chk("…and omits the parenthesis entirely when there is no reason",
        case_line(False, "n", 1, 2).endswith("[FAIL] n: got 1 want 2"), True)
    with tempfile.TemporaryDirectory() as td:
        _head, _dirty = reviewed_state(td)
        chk("reviewed_state outside a git repository returns no head rather than raising",
            _head, None)
        # ⛔ `None`, NOT `{}` — r11 Medium. It could not look, and the empty map is reserved for
        # "it looked and the tree was clean". Downstream `classify_verdict` counts null as UNUSABLE.
        chk("…and says it could not describe the tree with null, not with an empty map",
            _dirty, None)

    # ⛔ THE SUCCESS PATH HAD NO CASE AT ALL, and `check-fixture-variation` is what said so: every
    # call passed the same `repo_root`, so no case could tell the parameter from a constant — and
    # the throwaway-index mechanism, the whole point of this function, was covered only by live
    # probes run by hand. A real repository is built here so the cases carry it instead.
    #
    # ⚠ IF GIT IS ABSENT THESE GO RED, deliberately. A case that quietly passes when it could not
    # reach its subject is the CANNOT-RUN-as-success shape this project keeps paying for.
    with tempfile.TemporaryDirectory() as td2:
        # ⛔ ISOLATED FROM THE HOST'S GIT CONFIG — r10 High, measured. Inheriting it made the suite
        # red for `commit.gpgsign=true` or a global `core.hooksPath` whose pre-commit hook fails,
        # which is a host policy and not a defect in `reviewed_state`. A guard that goes red for
        # the machine it runs on gets switched off.
        # ⛔ AND ISOLATED FROM REPOSITORY REDIRECTION — r11 High, DEMONSTRATED rather than argued.
        # r10 closed config FILES here and left `GIT_DIR`/`GIT_WORK_TREE`/`GIT_COMMON_DIR` inherited,
        # so running this suite under an exported `GIT_DIR` sent the `git commit` two lines below
        # into whatever repository that variable named. During r11 that happened to the live
        # worktree: the fixture's "base" commit moved a real branch ref off its pushed merge commit.
        # `unredirected` also strips `GIT_INDEX_FILE`'s neighbours without touching it, because
        # `reviewed_state` sets that one deliberately.
        _env = dict(unredirected(), GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_SYSTEM=os.devnull,
                    GIT_CONFIG_NOSYSTEM="1", GIT_TERMINAL_PROMPT="0")

        def _git(*a):
            return subprocess.run(["git", "-C", td2, *a], capture_output=True, text=True, env=_env)
        _git("init", "-q", ".")
        _git("config", "user.email", "t@example.com")
        _git("config", "user.name", "t")
        _git("config", "commit.gpgsign", "false")
        _git("config", "core.hooksPath", os.path.join(td2, "no-hooks"))
        # ⛔ `unchanged.txt` AND `gone.txt` EXIST BECAUSE TWO CASES BELOW WERE NAMED FOR SCENARIOS
        # THIS FIXTURE DID NOT CONTAIN — r11 High. "a file identical to HEAD is not recorded as
        # handed over" asserted `"unchanged" in _dirty2` over a repository holding no unchanged file
        # and no path of that name, so it was False for EVERY possible implementation: measured, a
        # mutation diffing against the empty tree (recording every tracked file whether it changed
        # or not) left the suite at 75/75. And the r3 Medium — A DELETION IS RECORDED, NOT SKIPPED —
        # had no case at all on the producer side, so restoring the skip also survived, even though
        # the CONSUMER has four cases pinning the all-zero spelling. Two halves of one wire format
        # with only one end held.
        for _n, _c in (("a.txt", "one\n"), ("unchanged.txt", "never touched\n"), ("gone.txt", "x\n")):
            with open(os.path.join(td2, _n), "w", encoding="utf-8") as f:
                f.write(_c)
        _git("add", "-A")
        _commit = _git("commit", "-q", "--no-verify", "--no-gpg-sign", "-m", "base")
        # ⚠ CHECKED, not assumed — r10 measured an IndexError three cases later when the commit had
        # silently failed. A fixture that cannot be built is CANNOT RUN and must say so here.
        chk("the case fixture's own commit succeeded (else everything below is meaningless)",
            (_commit.returncode, _commit.stderr.strip()[:60]), (0, ""))
        # modified-and-uncommitted, plus an UNTRACKED file: r2 found `git diff HEAD` missed the
        # second, and the throwaway index is what fixed it.
        with open(os.path.join(td2, "a.txt"), "w", encoding="utf-8") as f:
            f.write("two\n")
        with open(os.path.join(td2, "b.txt"), "w", encoding="utf-8") as f:
            f.write("new\n")
        os.unlink(os.path.join(td2, "gone.txt"))
        _head2, _dirty2 = reviewed_state(td2)
        _dirty2 = _dirty2 or {}
        chk("in a real repository reviewed_state reports the commit it was handed",
            bool(_head2) and len(_head2 or "") == 40, True)
        chk("…and records the MODIFIED file as a tree entry",
            bool(re.fullmatch(r"\d{6} [0-9a-f]{40}", _dirty2.get("a.txt", ""))), True)
        # ⛔ THE DESTINATION MODE, AND `\d{6}` WAS NOT ENOUGH TO SAY SO — r11 High. Raw `diff-index`
        # records are `:<srcmode> <dstmode> <srcsha> <dstsha> <status>`; for an UNTRACKED file the
        # SOURCE mode is `000000`, so reading `parts[0]` instead of `parts[1]` would record
        # `000000 <sha>` for every newly-added file — which can never equal the final tree's
        # `100644 <sha>`, so the gate would falsely fail any branch that adds a file. `000000`
        # matches `\d{6}`, which is why the old assertion survived that mutation.
        chk("…and the UNTRACKED one too, at its DESTINATION mode, not the 000000 source mode",
            _dirty2.get("b.txt", "").split()[:1], ["100644"])
        # ⛔ r3 Medium, on the producer side at last: absence is a tree state, and the zeros git
        # writes here are what the consumer's `is_absent` reads.
        chk("…and a DELETED file is recorded as the all-zero entry, not skipped",
            _dirty2.get("gone.txt", "").split()[:1], ["000000"])
        chk("…whose object id is zeros too, which is what absence compares equal to",
            set((_dirty2.get("gone.txt", "").split() or [""])[-1]), {"0"})
        # The entry must be what git ITSELF would store, or the comparison downstream is against a
        # number of our own invention.
        #
        # ⚠ `os.environ`, NOT `_env` — r11 Medium, and the fix is what caused the defect. r10 gave
        # the FIXTURE a config-neutralised environment and left the SUBJECT under the host's, so
        # this one comparison put the two configurations on opposite sides of a `==`: under a global
        # clean filter the suite went red for a HOST POLICY, which is precisely what r10 filed.
        # Measured which side is right — the subject is: `reviewed_state` records exactly what a
        # real commit stores under that filter, so the repair belongs here, in the case.
        _lstree = subprocess.run(["git", "-C", td2, "hash-object", "--", "a.txt"],
                                 capture_output=True, text=True,
                                 env=unredirected()).stdout.strip()
        chk("…and the recorded object id is the one git computes for that content",
            (_dirty2.get("a.txt", "") .split() or [""])[-1], _lstree)
        # An UNCHANGED file is not the reviewer's credit to claim — and there is now one in the
        # fixture for the assertion to be about.
        chk("a file identical to HEAD is not recorded as handed over",
            "unchanged.txt" in _dirty2, False)
        chk("…while the files that DID change are all there, so that is not vacuous emptiness",
            sorted(_dirty2), ["a.txt", "b.txt", "gone.txt"])
        # ⛔ THE INDEX IT STAGES INTO IS NOT THE REPOSITORY'S OWN — r11 High. Removing the
        # `GIT_INDEX_FILE` isolation left the suite at 75/75, and `review-method.md` hazard 2 is
        # exactly this: a concurrent agent's `git add` colliding in a shared index. Asked of the
        # FIXTURE's repository, because that is the one `reviewed_state` was pointed at — a first
        # draft asked it of the host repo, where the mutation cannot show up at all, and therefore
        # SURVIVED. A case must be about the thing the mutation moves.
        _staged = subprocess.run(["git", "-C", td2, "diff", "--cached", "--name-only"],
                                 capture_output=True, text=True, env=_env)
        chk("the repository's own index is untouched — the staging went to a throwaway one",
            _staged.stdout.strip(), "")
        # And the real repo's answer must DIFFER from the non-repo one — the parameter matters.
        chk("the repo_root argument is load-bearing: two roots, two different answers",
            _head2 == _head, False)

    # ── backlog #121: THE HEAD OF THE TREE UNDER REVIEW, NOT OF THE CHECKOUT THIS FILE IS IN ─────
    # ⛔ MEASURED on PR #295: two verdicts named `995d8b2f`, a commit on ANOTHER branch, because the
    # wrapper was invoked by its path in the main checkout while the reviewed tree was a linked
    # worktree, and `REPO_ROOT` comes from `__file__`. So the fixture is that exact shape: one
    # repository, two worktrees at two different commits, the wrapper living in the FIRST and run
    # FROM the second. Driven through `main` by a refusal (an `--out` that already exists), which
    # writes testimony carrying the head and reaches no model — the call site is the subject, and a
    # pure case on `reviewed_root` alone would stay green with `main` still asking the wrong tree.
    with tempfile.TemporaryDirectory() as td3:
        _env3 = dict(unredirected(), GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_SYSTEM=os.devnull,
                     GIT_CONFIG_NOSYSTEM="1", GIT_TERMINAL_PROMPT="0")
        _wa, _wb = os.path.join(td3, "a"), os.path.join(td3, "b")

        def _git3(cwd: str, *a: str) -> "subprocess.CompletedProcess":
            return subprocess.run(["git", "-C", cwd, "-c", "user.email=t@example.com",
                                   "-c", "user.name=t", "-c", "commit.gpgsign=false", *a],
                                  capture_output=True, text=True, env=_env3)
        os.makedirs(_wa)
        _git3(_wa, "init", "-q", ".")
        with open(os.path.join(_wa, "f.txt"), "w", encoding="utf-8") as f:
            f.write("one\n")
        _git3(_wa, "add", "-A")
        _git3(_wa, "commit", "-q", "--no-verify", "-m", "c1")
        _git3(_wa, "worktree", "add", "-q", "-b", "other", _wb)
        with open(os.path.join(_wb, "f.txt"), "w", encoding="utf-8") as f:
            f.write("two\n")
        _git3(_wb, "commit", "-q", "--no-verify", "-am", "c2")
        _ha = _git3(_wa, "rev-parse", "HEAD").stdout.strip()
        _hb = _git3(_wb, "rev-parse", "HEAD").stdout.strip()
        chk("#121 fixture: two worktrees of one repository, at two DIFFERENT commits",
            (len(_ha), len(_hb), _ha != _hb), (40, 40, True))
        os.makedirs(os.path.join(_wb, "sub"))
        chk("#121 reviewed_root resolves the TOP LEVEL of the checkout it is asked from, "
            "even from a subdirectory", reviewed_root(os.path.join(_wb, "sub")),
            os.path.realpath(_wb))
        chk("…and a different checkout gets a different answer, so the argument is really read",
            reviewed_root(_wa), os.path.realpath(_wa))
        chk("…and outside any repository it answers with the directory itself, never this file's "
            "checkout — whose head would be a confident answer about the wrong tree",
            reviewed_root(td3), os.path.realpath(td3))
        # The wrapper, filed inside worktree A exactly as it is filed inside the main checkout.
        _was = os.path.join(_wa, "scripts")
        os.makedirs(_was)
        for _n in ("codex-review.py", "check-review-rounds.py", "codex-frontier-model.py"):
            shutil.copy(os.path.join(os.path.dirname(os.path.abspath(__file__)), _n),
                        os.path.join(_was, _n))
        os.makedirs(os.path.join(_wa, "docs", "reviews", "verdicts"))
        _bin3 = os.path.join(td3, "bin")
        os.makedirs(_bin3)
        with open(os.path.join(_bin3, "codex"), "w", encoding="utf-8") as f:
            f.write("#!/bin/sh\nexit 97\n")  # containment, as in the sandbox above
        os.chmod(os.path.join(_bin3, "codex"), 0o755)
        _cap3 = os.path.join(td3, "r.md")
        with open(_cap3, "w", encoding="utf-8") as f:
            f.write("a capture already here\n")
        _r3 = subprocess.run([sys.executable, os.path.join(_was, "codex-review.py"),
                              "--timeout", "5", "--review-id", "wt-r1-codex", "--out", _cap3,
                              "a prompt"], capture_output=True, text=True, cwd=_wb,
                             env=dict(_env3, PATH=_bin3 + os.pathsep + os.environ.get("PATH", "")))
        _v3 = {}
        _vp3 = os.path.join(_wa, "docs", "reviews", "verdicts", "wt-r1-codex.refused.verdict.json")
        if os.path.isfile(_vp3):
            with open(_vp3, encoding="utf-8") as f:
                _v3 = json.load(f)
        chk("#121 the drive refused before any model, and left its testimony",
            (_r3.returncode, bool(_v3)), (2, True))
        chk("⭐ #121 a review run FROM worktree B records B's head, not the head of the checkout "
            "the wrapper lives in", _v3.get("head") == _hb, True)
        chk("…and the verdict NAMES the tree it measured, so a wrong head is diagnosable from "
            "the file", _v3.get("tree"), os.path.realpath(_wb))
        # ── r1 X4 + X6 (PR #439): WHERE CODEX RUNS, AND IN WHICH GIT CONTEXT ─────────────────────
        # The record above is half the claim; the other half is that the reviewer is HANDED that
        # tree. Codex measured the split: under an exported `GIT_DIR` the record stripped it and
        # described A while the Codex subprocess inherited it and saw B. And `cwd=REPO_ROOT` on the
        # subprocess survived the suite, because the refusal drive never reaches `run_codex`. So this
        # drive DISPATCHES — to a stub that writes down where it ran, then exits without a review —
        # from a SUBDIRECTORY of B (so "no cwd" and "the reviewed root" differ) with `GIT_DIR`
        # exported at A's repository. `--model` forces one slug, so no model cache is consulted.
        # ⚠ NOT beside `--out`: that directory is WATCHED, and a file the stub creates there is
        # quarantined as an intrusion — measured, it took the probe with it.
        os.makedirs(os.path.join(td3, "probe"))
        os.makedirs(os.path.join(_wb, "docs", "reviews"))
        _intruder = os.path.join(_wb, "docs", "reviews", "intruder.md")
        _probe = os.path.join(td3, "probe", "probe.txt")
        with open(os.path.join(_bin3, "codex"), "w", encoding="utf-8") as f:
            f.write('#!/bin/sh\n{ pwd -P; git rev-parse --show-toplevel; '
                    'echo "GIT_DIR=${GIT_DIR-unset}"; } > "$CR_PROBE" 2>&1\n'
                    '[ -n "$CR_INTRUDE" ] && echo x > "$CR_INTRUDE"\nexit 97\n')
        _r4 = subprocess.run([sys.executable, os.path.join(_was, "codex-review.py"),
                              "--timeout", "20", "--model", "stub-slug", "--review-id",
                              "wt-r2-codex", "--out", os.path.join(td3, "r2.md"), "a prompt"],
                             capture_output=True, text=True, cwd=os.path.join(_wb, "sub"),
                             env=dict(_env3, PATH=_bin3 + os.pathsep + os.environ.get("PATH", ""),
                                      CR_PROBE=_probe, CR_INTRUDE=_intruder,
                                      GIT_DIR=os.path.join(_wa, ".git")))
        _seen = []
        if os.path.isfile(_probe):
            with open(_probe, encoding="utf-8") as f:
                _seen = f.read().split("\n")
        chk("#121 r1 the dispatch drive reached the (stub) reviewer",
            (_r4.returncode, len(_seen) >= 3), (1, True))
        chk("⭐ #121 r1 X6 the reviewer runs AT the reviewed root, not in the wrapper's checkout",
            _seen[:1], [os.path.realpath(_wb)])
        chk("⭐ #121 r1 X4 the reviewer gets the SAME git context the record describes — GIT_DIR "
            "stripped, so git there answers about B", _seen[1:3],
            [os.path.realpath(_wb), "GIT_DIR=unset"])
        # ── r1 C2: the `--out` refusal and the intrusion watch cover the REVIEWED tree's artifacts.
        # The stub above also wrote into B's docs/reviews, as the agent was measured doing.
        chk("#121 r1 C2 an agent write into the REVIEWED tree's docs/reviews is caught and moved out",
            ("intruder.md" in _r4.stderr, os.path.exists(_intruder)), (True, False))
        _inb = os.path.join(_wb, "docs", "reviews", "r.md")
        chk("#121 r1 C2 an --out inside the REVIEWED tree's docs/reviews is refused",
            bool(out_location_refusal(_inb, reviewed=_wb)), True)
        chk("#121 r1 C2 …and the reviewed tree's docs/reviews is a watched root",
            os.path.join(_wb, "docs", "reviews") in watched_dirs(os.path.join(td3, "x.md"),
                                                                 reviewed=_wb), True)
        _r5 = subprocess.run([sys.executable, os.path.join(_was, "codex-review.py"),
                              "--timeout", "5", "--review-id", "wt-r3-codex", "--out", _inb,
                              "a prompt"], capture_output=True, text=True, cwd=_wb,
                             env=dict(_env3, PATH=_bin3 + os.pathsep + os.environ.get("PATH", ""),
                                      CR_PROBE=_probe))
        chk("#121 r1 C2 …and main asks it: the real CLI run from B refuses that --out",
            (_r5.returncode, "inside the artifact tree" in (_r5.stdout + _r5.stderr)), (2, True))
        # ── r2 X3 (Codex), verbatim layout: `alias/..` resolved LEXICALLY escapes every guard ────
        # `scratch/alias -> B/docs/reviews/claude/sub`, `--out scratch/alias/../victim-r1-claude.md`.
        # The real destination is `B/docs/reviews/claude/victim-r1-claude.md`; `abspath` collapsed
        # `alias/..` to `scratch/` BEFORE `realpath` could follow the link, so the refusal, the watch
        # and the overwrite check all looked at a scratch directory. Measured end to end: a filed
        # review was overwritten, rc 0, no intrusion reported.
        _sub = os.path.join(_wb, "docs", "reviews", "claude", "sub")
        os.makedirs(_sub)
        _victim = os.path.join(_wb, "docs", "reviews", "claude", "victim-r1-claude.md")
        with open(_victim, "w", encoding="utf-8") as f:
            f.write("a filed review\n")
        os.makedirs(os.path.join(_wb, "scratch"))
        os.symlink(_sub, os.path.join(_wb, "scratch", "alias"))
        _esc = os.path.join("scratch", "alias", "..", "victim-r1-claude.md")
        chk("#121 r2 X3 --out resolves THROUGH the symlink before `..`, to where it really lands",
            resolve_out(_esc, cwd=_wb), os.path.realpath(_victim))
        chk("#121 r2 X3 …so the refusal sees an `alias/..` path into the reviewed tree",
            bool(out_location_refusal(os.path.join(_wb, _esc), reviewed=_wb)), True)
        _r6 = subprocess.run([sys.executable, os.path.join(_was, "codex-review.py"),
                              "--timeout", "5", "--model", "stub-slug", "--review-id",
                              "wt-r4-codex", "--out", _esc, "a prompt"],
                             capture_output=True, text=True, cwd=_wb,
                             env=dict(_env3, PATH=_bin3 + os.pathsep + os.environ.get("PATH", ""),
                                      CR_PROBE=_probe))
        with open(_victim, encoding="utf-8") as f:
            _vtext = f.read()
        chk("⭐ #121 r2 X3 the real CLI refuses that --out, and the filed review is untouched",
            (_r6.returncode, "inside the artifact tree" in (_r6.stdout + _r6.stderr), _vtext),
            (2, True, "a filed review\n"))
        # The OVERWRITE check reads the same resolution — outside the artifact tree, so the location
        # refusal cannot answer for it: `alias2/../kept.md` lands on an existing capture.
        _s2 = os.path.join(td3, "s2")
        os.makedirs(os.path.join(_s2, "sub"))
        with open(os.path.join(_s2, "kept.md"), "w", encoding="utf-8") as f:
            f.write("an earlier capture\n")
        os.symlink(os.path.join(_s2, "sub"), os.path.join(td3, "alias2"))
        _r7 = subprocess.run([sys.executable, os.path.join(_was, "codex-review.py"),
                              "--timeout", "5", "--model", "stub-slug", "--review-id",
                              "wt-r5-codex", "--out", os.path.join("..", "alias2", "..", "kept.md"),
                              "a prompt"], capture_output=True, text=True, cwd=_wb,
                             env=dict(_env3, PATH=_bin3 + os.pathsep + os.environ.get("PATH", ""),
                                      CR_PROBE=_probe))
        chk("#121 r2 X3 an `alias/..` --out onto an existing capture meets the OVERWRITE refusal",
            (_r7.returncode, "--allow-overwrite" in (_r7.stdout + _r7.stderr)), (2, True))
        # ── r2 X4 (Codex): a reviewed root with NO docs/reviews yet is still watched ─────────────
        _c = os.path.join(td3, "c")
        os.makedirs(_c)
        _w4 = watched_dirs(os.path.join(td3, "x.md"), reviewed=_c)
        _b4 = snapshot_all(_w4)
        os.makedirs(os.path.join(_c, "docs", "reviews"))
        with open(os.path.join(_c, "docs", "reviews", "intruder.md"), "w", encoding="utf-8") as f:
            f.write("x\n")
        chk("#121 r2 X4 an artifact directory created DURING the run is still watched",
            [n for _d, n, _w in intrusions(_b4, snapshot_all(_w4), set())], ["intruder.md"])
        chk("…and a snapshot is keyed by exactly the directories it is given",
            sorted(snapshot_all([_c, _s2])), sorted([_c, _s2]))
        chk("#121 r2 a plain relative --out resolves against the cwd it is given",
            resolve_out("plain.md", cwd=_s2), os.path.join(os.path.realpath(_s2), "plain.md"))
        # ── r2 X5 (Codex): the realpath comparison, killed by an EXPLICIT symlink ────────────────
        # The r1 kill depended on macOS spelling `/var` and `/private/var` differently; with TMPDIR
        # already resolved the mutant survived. A reviewed root reached THROUGH a symlink is the
        # case the realpath exists for, on any platform.
        # ⟳ r3: and its docs/reviews does NOT exist yet. Where it exists, the identity rule
        # (`same_dir_or_inside`, r3 M3) already follows the link, so only a missing tree leaves the
        # realpath of the TREE as the one thing that can answer — measured, the mutant survived the
        # existing-tree form of this case once identity landed.
        _e = os.path.join(td3, "e")
        os.makedirs(_e)
        _blink = os.path.join(td3, "e-link")
        os.symlink(_e, _blink)
        chk("#121 r2 X5 a reviewed root named through a symlink still refuses an --out in its "
            "docs/reviews", bool(out_location_refusal(os.path.join(os.path.realpath(_e), "docs",
                                                                     "reviews", "r.md"),
                                                    reviewed=_blink)), True)
        # ── r3 M3 (Claude), the reviewer's input: a CASE VARIANT of docs/reviews ──────────────────
        # `realpath` follows links but does not fold case, so on macOS's case-insensitive volume
        # `--out <T>/Docs/Reviews/claude/p-r1-claude.md` was not refused and the write landed in
        # `<T>/docs/reviews/claude/`. The refusal now also compares by IDENTITY — the
        # (st_dev, st_ino) of every existing ancestor against each tree's — which is what the
        # filesystem itself means by "the same directory", on any volume.
        _t = os.path.join(td3, "t")
        os.makedirs(os.path.join(_t, "docs", "reviews", "claude"))
        _cv = os.path.join(_t, "Docs", "Reviews", "claude", "p-r1-claude.md")
        # ⟳ r4 X1: refused on EVERY volume now, because it is inside the checkout `_t`.
        chk("#121 r3 M3 a case variant of docs/reviews is refused, on any volume",
            bool(out_location_refusal(_cv, reviewed=_t)), True)
        # The identity rule on ANY platform: a `stat` that ALIASES a spelling no real volume folds
        # (`<td3>/Alias/Tree` -> the checkout `_t`), for a path that is lexically OUTSIDE `_t`, so
        # the case is about identity alone — it holds on CI's case-sensitive Linux, and it does not
        # lean on macOS folding case for it.
        def _fold(p, _s=os.stat):
            return _s(p.replace(os.sep + "Alias" + os.sep + "Tree", os.sep + "t"))
        chk("⭐ #121 r3 M3 a path that IS the artifact tree by identity is refused, however spelled",
            bool(out_location_refusal(os.path.join(td3, "Alias", "Tree", "docs", "reviews",
                                                   "claude", "p-r1-claude.md"),
                                      reviewed=_t, stat=_fold)), True)
        chk("#121 r3 M3 …and identity alone says nothing about a directory that is NOT the tree",
            out_location_refusal(os.path.join(td3, "Alias", "Other", "x.md"), reviewed=_t,
                                 stat=_fold), None)
        # ⟳ r4: a checkout whose docs/reviews does not exist yet is covered by the CHECKOUT's
        # identity, which exists — the case r3 needed a text prefix for.
        os.makedirs(os.path.join(td3, "d"))
        chk("#121 r3 an --out under a NOT-YET-EXISTING artifact tree's writer directory is refused",
            bool(out_location_refusal(os.path.join(td3, "d", "docs", "reviews", "claude", "x.md"),
                                      reviewed=os.path.join(td3, "d"))), True)
        chk("#121 r3 M3 same_dir_or_inside walks UP to the tree from a deeper directory",
            (same_dir_or_inside(os.path.join(_t, "docs", "reviews", "claude"),
                                os.path.join(_t, "docs", "reviews")),
             same_dir_or_inside(os.path.join(_t, "docs"),
                                os.path.join(_t, "docs", "reviews", "claude")),
             same_dir_or_inside(os.path.join(td3, "Alias", "Tree", "docs"), _t, stat=_fold)),
            (True, False, True))

        # ── r4 (PR #439), the DEFER fold: Codex's inputs, through the REAL CLI ───────────────────
        # A stub `codex` that PRODUCES a review (unlike the ones above, which exit without one), so
        # the capture is actually written: that write is where X2 and X3 live. Optionally it plants
        # a symlink at `--out` mid-run (X3), the way an agent with full access could.
        _bin4 = os.path.join(td3, "bin4")
        os.makedirs(_bin4)
        with open(os.path.join(_bin4, "codex"), "w", encoding="utf-8") as f:
            f.write('#!/bin/sh\no=""; prev=""\nfor a in "$@"; do [ "$prev" = "-o" ] && o="$a"; '
                    'prev="$a"; done\n[ -n "$CR_LATE" ] && ln -s "$CR_VICTIM" "$CR_LATE"\n'
                    'printf "%s\\n" "$CR_REVIEW" > "$o"\nexit 0\n')
        os.chmod(os.path.join(_bin4, "codex"), 0o755)
        _review = ("NOT CONVERGED\n\n" + "1. Major - a finding about the code under review. " * 8)

        def _drive4(review_id: str, out: str, cwd: str, *extra: str, **env):
            return subprocess.run([sys.executable, os.path.join(_was, "codex-review.py"),
                                   "--timeout", "20", "--model", "stub-slug", "--review-id",
                                   review_id, "--out", out, *extra, "a prompt"],
                                  capture_output=True, text=True, cwd=cwd,
                                  env={**_env3, "PATH": _bin4 + os.pathsep + os.environ.get("PATH", ""),
                                       "CR_REVIEW": _review, **env})
        _victim_text = "a filed review\n"
        # r4 X1: a checkout whose docs/reviews does NOT exist yet, and an --out spelled in other
        # capitals. Measured on this case-insensitive volume: rc 0, written into the artifact tree.
        _g = os.path.join(td3, "g")
        os.makedirs(os.path.join(_g, "docs"))
        _git3(_g, "init", "-q", ".")
        with open(os.path.join(_g, "docs", "README"), "w", encoding="utf-8") as f:
            f.write("x\n")
        _git3(_g, "add", "-A")
        _git3(_g, "commit", "-q", "--no-verify", "-m", "g")
        _rx1 = _drive4("wt-r6-codex", os.path.join(_g, "DOCS", "REVIEWS", "claude", "x.md"), _g)
        chk("⭐ #121 r4 X1 an --out into a NOT-YET-EXISTING review tree, in other capitals, is "
            "refused by the real CLI", (_rx1.returncode, "inside the artifact tree" in _rx1.stderr,
                                        os.path.exists(os.path.join(_g, "docs", "reviews"))),
            (2, True, False))
        chk("#121 r4 X1 …and so is ANY --out inside the reviewed checkout, however spelled",
            bool(out_location_refusal(os.path.join(_g, "Scratch", "x.md"), reviewed=_g)), True)
        # r4 X2: a HARD LINK from the scratch --out to a filed review. Opening `--out` for writing
        # truncated the review through the link: rc 0, victim changed, no intrusion.
        _scr = os.path.join(td3, "scr")
        os.makedirs(_scr)
        with open(_victim, "w", encoding="utf-8") as f:
            f.write(_victim_text)
        os.link(_victim, os.path.join(_scr, "hard.md"))
        _rx2 = _drive4("wt-r7-codex", os.path.join(_scr, "hard.md"), _wb, "--allow-overwrite")
        with open(_victim, encoding="utf-8") as f:
            _v2 = f.read()
        with open(os.path.join(_scr, "hard.md"), encoding="utf-8") as f:
            _h2 = f.read()
        chk("⭐ #121 r4 X2 a hard-linked --out is REPLACED, never written through: the filed review "
            "is untouched", (_rx2.returncode, _v2, "a finding about the code" in _h2),
            (0, _victim_text, True))
        # r4 X3: a SYMLINK planted at --out while the run is in flight.
        _late = os.path.join(_scr, "late.md")
        _rx3 = _drive4("wt-r8-codex", _late, _wb, CR_LATE=_late, CR_VICTIM=_victim)
        with open(_victim, encoding="utf-8") as f:
            _v3t = f.read()
        chk("⭐ #121 r4 X3 a symlink planted at --out mid-run is replaced, never followed",
            (_rx3.returncode, _v3t, os.path.islink(_late)), (0, _victim_text, False))
        # The capture is written by exclusive creation then rename, so nothing is left behind.
        chk("#121 r4 the exclusive temporary file does not outlive the rename",
            sorted(os.listdir(_scr)), ["hard.md", "late.md"])
        # --allow-overwrite still governs a PRE-EXISTING --out.
        with open(os.path.join(_scr, "kept.md"), "w", encoding="utf-8") as f:
            f.write("an earlier capture\n")
        _rx5 = _drive4("wt-r9-codex", os.path.join(_scr, "kept.md"), _wb)
        chk("#121 r4 …and without --allow-overwrite a pre-existing --out is still refused",
            _rx5.returncode, 2)
        # ── backlog #508, through the REAL CLI: the reviewed tree's `--flagged-block` is appended to
        # the prompt Codex is handed, and the review's answer lines land in the verdict file.
        _k = os.path.join(td3, "k508")
        os.makedirs(os.path.join(_k, "scripts"))
        with open(os.path.join(_k, "scripts", "check-merge-ready.py"), "w", encoding="utf-8") as f:
            f.write('import sys\nassert sys.argv[1:] == ["--flagged-block"]\n'
                    'print("## Flagged lines MARK-508\\n- id `0123456789ab` in `scripts/x.py`: `return 1`")\n')
        _git3(_k, "init", "-q", ".")
        _git3(_k, "add", "-A")
        _git3(_k, "commit", "-q", "--no-verify", "-m", "k")
        _bin5 = os.path.join(td3, "bin5")
        os.makedirs(_bin5)
        with open(os.path.join(_bin5, "codex"), "w", encoding="utf-8") as f:
            f.write('#!/bin/sh\no=""; prev=""; last=""\nfor a in "$@"; do [ "$prev" = "-o" ] && o="$a"; '
                    'prev="$a"; last="$a"; done\nprintf "%s" "$last" > "$CR_PROMPT"\n'
                    'printf "%s\\n" "$CR_REVIEW" > "$o"\nexit 0\n')
        os.chmod(os.path.join(_bin5, "codex"), 0o755)
        _pp = os.path.join(td3, "prompt508.txt")
        _rx508 = subprocess.run(
            [sys.executable, os.path.join(_was, "codex-review.py"), "--timeout", "20", "--model",
             "stub-slug", "--review-id", "k508-r1-codex", "--out", os.path.join(_scr, "k508.md"),
             "a prompt"], capture_output=True, text=True, cwd=_k,
            env=dict(_env3, PATH=_bin5 + os.pathsep + os.environ.get("PATH", ""), CR_PROMPT=_pp,
                     CR_REVIEW=_review + "\n## Loosening answers\nLOOSENING-CHECK 0123456789ab: not a loosening\n"))
        _pr508 = open(_pp, encoding="utf-8").read() if os.path.isfile(_pp) else ""
        _vp508 = os.path.join(_wa, "docs", "reviews", "verdicts", "k508-r1-codex.verdict.json")
        _v508 = json.load(open(_vp508, encoding="utf-8")) if os.path.isfile(_vp508) else {}
        chk("⭐ #508 the real CLI appends the reviewed tree's flagged block to the prompt Codex gets",
            (_rx508.returncode, _pr508.startswith("a prompt\n\n"), "MARK-508" in _pr508), (0, True, True))
        chk("⭐ #508 …and records the review's answer in the verdict file the merge gate reads",
            _v508.get("loosening_answers"), {"0123456789ab": "not a loosening"})
        # ── wave 2 P-T (spec §7): the verdict says WHEN the Codex run happened ───────────────────
        # `started_at` before the first `run_codex` call, `ended_at` after the last, both UTC to the
        # second with a `Z`. Driven through the REAL CLI: `main` has no runner argument, so the seam
        # is the stub `codex` on PATH, as everywhere above.
        _stamp_re = re.compile(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z")

        def _verdict_at(name: str) -> dict:
            _p = os.path.join(_wa, "docs", "reviews", "verdicts", name)
            return json.load(open(_p, encoding="utf-8")) if os.path.isfile(_p) else {}
        _rpt1 = _drive4("pt-r1-codex", os.path.join(_scr, "pt1.md"), _wb)
        _vpt1 = _verdict_at("pt-r1-codex.verdict.json")
        chk("⭐ P-T a wrapper run records both started_at and ended_at, the start not after the end",
            (_rpt1.returncode, "started_at" in _vpt1, "ended_at" in _vpt1,
             str(_vpt1.get("started_at")) <= str(_vpt1.get("ended_at"))),
            (0, True, True, True))
        # Two candidates, no --model: the first fails, the second succeeds. EACH call sleeps past the
        # next second boundary before it ends (r1 CL-M1: only the first did, so an `ended_at` taken
        # before the LAST call, or after only the first, still equalled the second's end, and both
        # mutants passed). So the second call starts in a later second than any stamp taken before the
        # first ends, and ends in a later second than any stamp taken before it starts. The boundary,
        # not a fixed second: the same separation for 0.05-1.05 s of sleep a call instead of 1 s. The
        # stub logs each call's own start and end, so the span can be compared with the calls it covers.
        _hpt = os.path.join(td3, "home-pt")
        os.makedirs(os.path.join(_hpt, ".codex"))
        with open(os.path.join(_hpt, ".codex", "models_cache.json"), "w", encoding="utf-8") as f:
            json.dump({"models": [
                {"slug": "pt-first", "priority": 1, "supported_in_api": True, "visibility": "list"},
                {"slug": "pt-second", "priority": 2, "supported_in_api": True, "visibility": "list"}]}, f)
        def _py_stub(path: str, body: str, python: str = sys.executable) -> None:
            """Write an executable at `path` that runs the Python `body` under `python`. A shebang line cannot name
            an interpreter whose path holds a space (backlog #908), so `sh` starts it, quoted, on `<path>.py`."""
            with open(path + ".py", "w", encoding="utf-8") as f:
                f.write(body)
            with open(path, "w", encoding="utf-8") as f:
                f.write(f'#!/bin/sh\nexec {shlex.quote(python)} "$0.py" "$@"\n')
            os.chmod(path, 0o755)

        def _stub_says(folder: str) -> str:
            """What a stub prints when its interpreter is reached through a link in a folder of this name."""
            _d = os.path.join(td3, "stub-py", folder)
            os.makedirs(_d)
            _py = os.path.join(_d, "python3")
            os.symlink(sys.executable, _py)
            _py_stub(os.path.join(_d, "codex"), "import sys\nprint(sys.argv[1:])\n", _py)
            try:
                r = subprocess.run([os.path.join(_d, "codex"), folder, "-o", "a b"], capture_output=True, text=True)
            except OSError as exc:
                return f"did not start: {type(exc).__name__}"
            return r.stdout.strip()

        chk("backlog #908: a python stub starts under an interpreter whose path holds a space or a quote",
            [_stub_says(_f) for _f in ("plain", "with space", "it's quoted")],
            [str([_f, "-o", "a b"]) for _f in ("plain", "with space", "it's quoted")])
        _binpt = os.path.join(td3, "bin-pt")
        os.makedirs(_binpt)
        _py_stub(os.path.join(_binpt, "codex"),
                    "import os, sys, time\n"
                    "a = sys.argv[1:]\n"
                    "o = a[a.index('-o') + 1] if '-o' in a else ''\n"
                    "m = a[a.index('-m') + 1] if '-m' in a else '-'\n"
                    "def log(what, t):\n"
                    "    with open(os.environ['CR_LOG'], 'a') as f:\n"
                    "        f.write(m + ' ' + what + ' ' + time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime(t)) + '\\n')\n"
                    "t = time.time()\n"
                    "log('start', t)\n"
                    "time.sleep(max(0.0, int(t) + 1.05 - time.time()))   # past the next second boundary\n"
                    "if m != 'pt-first':\n"
                    "    open(o, 'w').write(os.environ['CR_REVIEW'] + '\\n')\n"
                    "log('end', time.time())\n"
                    "sys.exit(1 if m == 'pt-first' else 0)\n")
        _logpt = os.path.join(td3, "pt-calls.log")
        _rpt2 = subprocess.run(
            [sys.executable, os.path.join(_was, "codex-review.py"), "--timeout", "20",
             "--review-id", "pt-r2-codex", "--out", os.path.join(_scr, "pt2.md"), "a prompt"],
            capture_output=True, text=True, cwd=_wb,
            env=dict(_env3, PATH=_binpt + os.pathsep + os.environ.get("PATH", ""), HOME=_hpt,
                     CR_LOG=_logpt, CR_REVIEW=_review))
        _calls = {}
        if os.path.isfile(_logpt):
            for _ln in open(_logpt, encoding="utf-8").read().splitlines():
                _m, _what, _when = _ln.split()
                _calls[(_m, _what)] = _when
        _vpt2 = _verdict_at("pt-r2-codex.verdict.json")
        # A missing field compares as failing both ways: "~" sorts after every digit, "" before.
        _s2, _e2 = _vpt2.get("started_at") or "~", _vpt2.get("ended_at") or ""
        # The stub's own separation is asserted too (the second call ended in a later second than it
        # started), so a stub that stopped sleeping reds here instead of letting the span pass vacuously.
        chk("⭐ P-T the span covers every candidate model: started before the first run_codex call, "
            "ended after the second",
            (_rpt2.returncode, _vpt2.get("model"), len(_vpt2.get("attempts") or []),
             _calls.get(("pt-second", "start"), "~") < _calls.get(("pt-second", "end"), ""),
             _s2 <= _calls.get(("pt-first", "start"), ""),
             _s2 < _calls.get(("pt-second", "start"), ""),
             _e2 > _calls.get(("pt-second", "start"), "~"),
             _e2 >= _calls.get(("pt-second", "end"), "~")),
            (0, "pt-second", 2, True, True, True, True, True))
        chk("P-T both fields are UTC ISO 8601 to the second with a Z, in every run",
            [bool(_stamp_re.fullmatch(str(_v.get(_k)))) for _v in (_vpt1, _vpt2)
             for _k in ("started_at", "ended_at")], [True] * 4)
        chk("P-T (regression) verdict_record without started_at/ended_at writes neither key",
            sorted(set(verdict_record(gate_ran=True, exit_code=0, review_id="x-r1-codex",
                                      reason="r")) & {"started_at", "ended_at"}), [])
        _rpt = verdict_record(gate_ran=True, exit_code=0, review_id="x-r1-codex", reason="r",
                              started_at="2026-12-09T01:02:03Z", ended_at="2026-12-09T01:02:04Z", effort="low")
        chk("P-T verdict_record writes each passed value under its own key, unchanged",
            (_rpt.get("started_at"), _rpt.get("ended_at"), _rpt.get("effort")),
            ("2026-12-09T01:02:03Z", "2026-12-09T01:02:04Z", "low"))
        # The Claude-half writer builds its record through the same function and passes neither.
        _rrv = import_module("record-review-verdict")
        _crec = _rrv.claude_record(review_id="x-r1-claude", head="0" * 40, dirty={}, tree="/t",
                                   prompt=None, chars=900, verdict="CONVERGED")
        chk("P-T (regression) a record-review-verdict record carries neither field",
            (_crec.get("tool"), sorted(set(_crec) & {"started_at", "ended_at"})),
            ("record-review-verdict", []))
        # A refusal before any Codex run: no run, so no span.
        with open(os.path.join(_scr, "pt6.md"), "w", encoding="utf-8") as f:
            f.write("an earlier capture\n")
        _rpt6 = _drive4("pt-r6-codex", os.path.join(_scr, "pt6.md"), _wb)
        _vpt6 = _verdict_at("pt-r6-codex.refused.verdict.json")
        chk("P-T (regression) a refusal before any Codex run carries neither field",
            (_rpt6.returncode, _vpt6.get("refused"), sorted(set(_vpt6) & {"started_at", "ended_at"})),
            (2, True, []))
        # ── backlog #1052: the reasoning effort is asked for by this wrapper, on every run ──────────
        # The stub logs the argument list it was really started with; nothing here reads this file's source.
        _binef = os.path.join(td3, "bin-ef")
        os.makedirs(_binef)
        _py_stub(os.path.join(_binef, "codex"),
                 "import json, os, sys\n"
                 "a = sys.argv[1:]\n"
                 "with open(os.environ['CR_LOG'], 'a') as f:\n"
                 "    f.write(json.dumps(a) + '\\n')\n"
                 "open(a[a.index('-o') + 1], 'w').write(os.environ['CR_REVIEW'] + '\\n')\n")

        def _effort_run(name: str, *extra: str) -> dict:
            """One run of the real CLI over the logging stub: its rc, the lists `codex` got, what was filed."""
            _log = os.path.join(td3, name + ".log")
            _r = _drive4(name, os.path.join(_scr, name + ".md"), _wb, *extra, CR_LOG=_log,
                         PATH=_binef + os.pathsep + os.environ.get("PATH", ""))
            _filed = os.path.join(_wa, "docs", "reviews", "codex", name + ".md")
            return {"rc": _r.returncode, "verdict": _verdict_at(name + ".verdict.json"),
                    "argv": [json.loads(ln) for ln in open(_log, encoding="utf-8")] if os.path.isfile(_log) else [],
                    "line": open(_filed, encoding="utf-8").readline() if os.path.isfile(_filed) else ""}
        _ef = [_effort_run("ef-r1-codex"), _effort_run("ef-r2-codex", "--effort", "low")]
        chk("backlog #1052: `codex exec` is started with the reasoning effort: high, or the one --effort names",
            [(v["rc"], [[a[n + 1] for n, x in enumerate(a) if x == "-c"] for a in v["argv"]],
              [(a[0], a[-1]) for a in v["argv"]]) for v in _ef],
            [(0, [['model_reasoning_effort="high"']], [("exec", "a prompt")]),
             (0, [['model_reasoning_effort="low"']], [("exec", "a prompt")])])
        chk("backlog #1052: the filed review's first line and the verdict name the effort of that run",
            [(v["line"], v["verdict"].get("effort")) for v in _ef],
            [("<!-- codex-review: model=stub-slug effort=high -->\n", "high"),
             ("<!-- codex-review: model=stub-slug effort=low -->\n", "low")])
        _ef3 = _effort_run("ef-r3-codex", "--effort", 'low" x="y')
        chk("backlog #1052: an effort that is not one of the known words is refused before codex is started",
            (_ef3["rc"], _ef3["argv"], _ef3["verdict"]), (2, [], {}))
        chk("backlog #1052: a refusal before any Codex run, and a Claude half's record, carry no effort",
            [(bool(rec), "effort" in rec) for rec in (_vpt6, _crec)], [(True, False)] * 2)
        # r2 CX-3: asked for is not started. The PATH holds `git` and at most a stub `codex`, never a real one.
        def _started(how: str) -> tuple:
            _d = os.path.join(td3, "bin-" + how)
            os.makedirs(_d)
            for _n, _do in (("git", f'exec {shlex.quote(shutil.which("git") or "git")} "$@"'),
                            ("codex", {"fails": "exit 127", "hangs": "exec /bin/sleep 30"}.get(how))):
                if _do:
                    with open(os.path.join(_d, _n), "w", encoding="utf-8") as f:
                        f.write(f"#!/bin/sh\n{_do}\n")
                    os.chmod(os.path.join(_d, _n), 0o755)
            _id = f"ef-{how}-r1-codex"
            _r = _drive4(_id, os.path.join(_scr, _id + ".md"), _wb, "--effort", "low", "--timeout",
                         "1" if how == "hangs" else "20", PATH=_d)
            _v = _verdict_at(_id + ".verdict.json")
            return _r.returncode, _v.get("gate_ran"), _v.get("effort")
        chk("r2 CX-3: the verdict names an effort only when the codex program was started: one that fails or hangs was",
            {how: _started(how) for how in ("missing", "fails", "hangs")},
            {"missing": (1, False, None), "fails": (1, False, "low"), "hangs": (1, False, "low")})
        def _unstartable(how: str) -> tuple:
            """A `codex` file on the PATH that the system will not start: rc, the verdict, a traceback, the words."""
            _d = os.path.join(td3, "bin-" + how)
            os.makedirs(_d)
            os.symlink(shutil.which("git") or "git", os.path.join(_d, "git"))
            if how == "link-to-itself":
                os.symlink("codex", os.path.join(_d, "codex"))
            else:
                with open(os.path.join(_d, "codex"), "w", encoding="utf-8") as f:
                    f.write("#!/bin/sh\nexit 0\n" if how == "no-execute-bit" else "no program\n")
                os.chmod(os.path.join(_d, "codex"), 0o644 if how == "no-execute-bit" else 0o755)
            _id = f"us-{how}-r1-codex"
            _r = _drive4(_id, os.path.join(_scr, _id + ".md"), _wb, "--effort", "low", "--timeout", "20", PATH=_d)
            _v = _verdict_at(_id + ".verdict.json")
            return (_r.returncode, _v.get("gate_ran"), _v.get("effort"), "Traceback" in _r.stderr,
                    "cannot be started" in _r.stderr)
        chk("backlog #1062: a `codex` the system will not start (no execute bit, no program, a link to itself) is Codex "
            "unavailable: rc 1 and a verdict, as when it is missing",
            {how: _unstartable(how) for how in ("no-execute-bit", "no-program", "link-to-itself")},
            {how: (1, False, None, False, True) for how in ("no-execute-bit", "no-program", "link-to-itself")})

        def _bad_prompt(how: str, text: str) -> tuple:
            """A prompt file that no command line can hold: rc, its verdicts, a traceback, the words."""
            _id, _pf = f"bp-{how}-r1-codex", os.path.join(_scr, f"prompt-{how}.txt")
            with open(_pf, "w", encoding="utf-8") as f:
                f.write(text)
            _r = _drive4(_id, os.path.join(_scr, _id + ".md"), _wb, "--prompt-file", _pf)
            _v = _verdict_at(_id + ".refused.verdict.json")
            return (_r.returncode, _v.get("gate_ran"), _v.get("exit_code"), _v.get("started_at"),
                    bool(_verdict_at(_id + ".verdict.json")), "Traceback" in _r.stderr,
                    f"CANNOT RUN: the prompt file {_pf} " in _r.stderr)
        chk("backlog #1062: a prompt file too long for a command line is CANNOT RUN: rc 2, the file named, and a verdict "
            "of its own beside the review's", _bad_prompt("long", "a line of a brief\n" * 200_000),
            (2, False, 2, None, False, False, True))
        chk("backlog #1062: ...and so is one that holds a NUL character", _bad_prompt("nul", "a brief\0with a NUL"),
            (2, False, 2, None, False, False, True))
        # ── r6 X1 (Codex), the reviewer's input: docs/reviews is ALREADY a symlink out of B ──────
        # `B/docs/reviews -> <tmp>/external/reviews`. The resolved --out is outside both checkouts,
        # so the identity rule alone passed it: rc 0, the filed review overwritten, no intrusion.
        # master and c9dcc13c refused it, so this was a regression of PR #439's own making.
        _h = os.path.join(td3, "h")
        os.makedirs(os.path.join(_h, "docs"))
        _git3(_h, "init", "-q", ".")
        with open(os.path.join(_h, "docs", "README"), "w", encoding="utf-8") as f:
            f.write("x\n")
        _git3(_h, "add", "-A")
        _git3(_h, "commit", "-q", "--no-verify", "-m", "h")
        _ext = os.path.join(td3, "external", "reviews")
        os.makedirs(os.path.join(_ext, "claude"))
        _v6 = os.path.join(_ext, "claude", "victim-r1-claude.md")
        with open(_v6, "w", encoding="utf-8") as f:
            f.write(_victim_text)
        os.symlink(_ext, os.path.join(_h, "docs", "reviews"))
        _rx6 = _drive4("wt-r10-codex", os.path.join(_h, "docs", "reviews", "claude",
                                                    "victim-r1-claude.md"), _h, "--allow-overwrite")
        with open(_v6, encoding="utf-8") as f:
            _v6t = f.read()
        chk("⭐ #121 r6 X1 an --out through a docs/reviews SYMLINKED out of the checkout is refused "
            "by the real CLI, and the filed review is untouched",
            (_rx6.returncode, "inside the artifact tree" in _rx6.stderr, _v6t),
            (2, True, _victim_text))
        _rx7 = _drive4("wt-r11-codex", os.path.join(_scr, "plain6.md"), _h)
        chk("#121 r6 X1 …and an ordinary scratch --out is still accepted beside that symlink",
            (_rx7.returncode, os.path.isfile(os.path.join(_scr, "plain6.md"))), (0, True))
        # The same layout reached through an ALIAS of the checkout (`<tmp>/alias6 -> B`). On Linux
        # the case above is ALSO refused by master's lexical rule, because the --out is spelled
        # through the checkout's real path — so dropping the r6 clause left it green there (CI,
        # shard 7), and only macOS's `/var` vs `/private/var` let it die. Here the route is lexically
        # outside both checkouts and resolves outside both, on ANY OS: only the r6 clause refuses.
        _al6 = os.path.join(os.path.realpath(td3), "alias6")
        os.symlink(os.path.realpath(_h), _al6)
        _out6a = os.path.join(_al6, "docs", "reviews", "claude", "victim-r1-claude.md")
        chk("#121 r6 X1 …and master's lexical rule ALONE accepts that --out through an alias, for "
            "both checkouts, so only the r6 clause can refuse it",
            (master_out_refusal(_out6a), master_out_refusal(_out6a, reviewed_root(_h))),
            (None, None))
        with open(_v6, "w", encoding="utf-8") as f:  # its own victim, whatever the case above did
            f.write(_victim_text)
        _rx6a = _drive4("wt-r13-codex", _out6a, _h, "--allow-overwrite")
        with open(_v6, encoding="utf-8") as f:
            _v6at = f.read()
        chk("⭐ #121 r6 X1 an --out through an ALIAS of the checkout, into a docs/reviews SYMLINKED "
            "out of it, is refused by the real CLI, and the filed review is untouched",
            (_rx6a.returncode, "inside the artifact tree" in _rx6a.stderr, _v6at),
            (2, True, _victim_text))
        # ── r7 X1 (Codex), the reviewer's input: a symlink NESTED inside docs/reviews ────────────
        # `N/docs/reviews/nested -> <tmp>/external7`. Resolving --out first erased its ROUTE through
        # docs/reviews, and r6's resolved review root protects only the top level: rc 0, the victim
        # overwritten. master refuses it, lexically, on the path as typed.
        # ⚠ Spelled as the reviewed root is (`realpath`): master's rule is lexical, so a checkout
        # named through an alias (`/var` for `/private/var`) is outside it — for `REPO_ROOT` on
        # master too, so that is a bound shared with master, not a regression against it.
        _n = os.path.join(os.path.realpath(td3), "n")
        os.makedirs(os.path.join(_n, "docs", "reviews"))
        _git3(_n, "init", "-q", ".")
        with open(os.path.join(_n, "docs", "README"), "w", encoding="utf-8") as f:
            f.write("x\n")
        _git3(_n, "add", "-A")
        _git3(_n, "commit", "-q", "--no-verify", "-m", "n")
        _ext7 = os.path.join(td3, "external7")
        os.makedirs(_ext7)
        _v7 = os.path.join(_ext7, "victim.md")
        with open(_v7, "w", encoding="utf-8") as f:
            f.write(_victim_text)
        os.symlink(_ext7, os.path.join(_n, "docs", "reviews", "nested"))
        _rx8 = _drive4("wt-r12-codex", os.path.join(_n, "docs", "reviews", "nested", "victim.md"),
                       _n, "--allow-overwrite")
        with open(_v7, encoding="utf-8") as f:
            _v7t = f.read()
        chk("⭐ #121 r7 X1 an --out through a symlink NESTED in docs/reviews is refused by the real "
            "CLI, and the victim is untouched",
            (_rx8.returncode, "inside the artifact tree" in _rx8.stderr, _v7t),
            (2, True, _victim_text))
        # ── r7: THE PARITY TABLE. Every --out shape r1–r7 drove, plus ordinary scratch paths, run
        # through master's rule and the combined one. Each row names its own checkout, since the
        # inputs need different ones. The claim is one-way: master refuses ⇒ this branch refuses.
        _q = os.path.realpath(td3)
        _pt = os.path.join(_q, "pt")
        os.makedirs(os.path.join(_pt, "docs", "reviews", "claude", "sub"))
        os.makedirs(os.path.join(_pt, "scratch"))
        os.symlink(os.path.join(_pt, "docs", "reviews", "claude", "sub"),
                   os.path.join(_pt, "scratch", "alias"))
        _pin = os.path.join(_q, "pin")  # docs/reviews symlinked to a store INSIDE the checkout
        os.makedirs(os.path.join(_pin, "store", "reviews", "claude"))
        os.makedirs(os.path.join(_pin, "docs"))
        os.symlink(os.path.join(_pin, "store", "reviews"), os.path.join(_pin, "docs", "reviews"))
        _nfc = os.path.join(_q, "café")
        os.makedirs(os.path.join(_nfc, "docs", "reviews", "claude"))
        _pd = os.path.join(_q, "pd")  # a checkout with no docs/reviews yet
        os.makedirs(_pd)
        _hard = os.path.join(_q, "scr7", "hard.md")
        os.makedirs(os.path.dirname(_hard))
        os.link(_v6, _hard)
        _rows = [
            ("plain writer dir", _pt, os.path.join(_pt, "docs", "reviews", "claude", "x.md")),
            ("artifact root", _pt, os.path.join(_pt, "docs", "reviews", "r.md")),
            ("case variant", _pt, os.path.join(_pt, "Docs", "Reviews", "claude", "x.md")),
            ("NFD checkout", _nfc, unicodedata.normalize("NFD", os.path.join(
                _nfc, "docs", "reviews", "claude", "x.md"))),
            ("hard link to a filed review", _pt, _hard),
            ("docs/reviews symlinked inside", _pin, os.path.join(_pin, "docs", "reviews",
                                                                 "claude", "x.md")),
            ("docs/reviews symlinked outside", _h, os.path.join(_h, "docs", "reviews", "claude",
                                                                 "victim-r1-claude.md")),
            ("its resolved target", _h, os.path.join(_ext, "claude", "victim-r1-claude.md")),
            ("nested symlink", _n, os.path.join(_n, "docs", "reviews", "nested", "victim.md")),
            ("alias/..", _pt, os.path.join(_pt, "scratch", "alias", "..", "victim.md")),
            ("not-yet-existing tree", _pd, os.path.join(_pd, "docs", "reviews", "claude", "x.md")),
            ("not-yet-existing, capitals", _pd, os.path.join(_pd, "DOCS", "REVIEWS", "x.md")),
            ("reviews-archive near-miss", _pt, os.path.join(_pt, "docs", "reviews-archive", "r.md")),
            ("checkout root", _pt, os.path.join(_pt, "r.md")),
            ("scratch beside the checkouts", _pt, os.path.join(_q, "scr7", "r.md")),
            ("scratch, a -sibling name", _pt, os.path.join(_q, "pt-sibling", "r.md")),
            ("scratch in the temp dir", _pt, os.path.join(tempfile.gettempdir(), "codexrev",
                                                          "r.md")),
        ]
        _table = [(lbl, bool(master_out_refusal(p, root)),
                   bool(out_location_refusal(p, reviewed=root))) for lbl, root, p in _rows]
        chk("#121 r7 parity table: master refuses exactly the rows it should, so the table is not "
            "vacuous", [lbl for lbl, m, _c in _table if m],
            ["plain writer dir", "artifact root", "docs/reviews symlinked inside",
             "docs/reviews symlinked outside", "nested symlink", "not-yet-existing tree"])
        chk("⭐ #121 r7 parity: every --out master refuses is refused by the combined rule",
            [lbl for lbl, m, c in _table if m and not c], [])
        chk("#121 r7 parity: ordinary scratch paths are accepted by both",
            [(m, c) for lbl, m, c in _table if lbl.startswith("scratch")], [(False, False)] * 3)
        # r4 X4 (Codex): DEVICE identity. Tree (dev=1, ino=42) and a scratch ancestor
        # (dev=2, ino=42) are different directories; an inode-only comparison called them one.
        from types import SimpleNamespace as _NS

        def _devs(p):
            if p == "/t":
                return _NS(st_dev=1, st_ino=42)
            if p in ("/s/x", "/s"):
                return _NS(st_dev=2, st_ino=42)
            raise OSError(p)
        chk("#121 r4 X4 the same inode on ANOTHER device is not the tree",
            same_dir_or_inside("/s/x", "/t", stat=_devs), False)

    # ⛔ THERE WAS AN `extra += 13` HERE AND IT WAS DOUBLE-COUNTING — r12 Medium, and it is worse
    # than filed. `chk` already does `extra += 1` on every call, so this literal added a second
    # count for the block above: 13 of the declared 92 cases had no assertion behind them, could
    # never fail, and printed nothing. The real total is `len(cases) + chk calls` = 79.
    #
    # ⚠ I GREW IT. The line read `extra += 8` before this branch and I changed it to 13 when I
    # added five fixture cases — reasoning about the literal instead of asking what incremented
    # `extra`. So the inflation is pre-existing and the round that was paying down this file's
    # measurement debt made it larger.
    #
    # ⚠ AND `check-selftest-counts.py` CANNOT SEE THIS, structurally: it compares the suite's own
    # printed denominator against the suite's own declared count, and both are authored here. A
    # literal added to `extra` moves them together, so the gate stays green over fiction. That is
    # the declared-count-drift class this project has paid for three times, one layer in.
    total = len(cases) + extra
    print(f"\n{total - failures}/{total} passed")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
