#!/usr/bin/env python3
"""What does the review loop do next? — answered from recorded evidence, not recall.

    python3 scripts/check-review-decision.py              # decide for the current branch
    python3 scripts/check-review-decision.py --self-test  # 274 cases

WHY THIS EXISTS
---------------
Measured 2026-09-14 on PR #302: a contained single-file change ran FOUR adversarial review
rounds. Two were owed. Rounds 3 and 4 each returned a single Low in the coordinator's own
test code — exactly the case `review-method.md` names when it says *"one round is fine, do
not over-apply this"*.

Every rule was already written down. The failure was a CONFLATION of two questions:

    convergence    has defect discovery dried up?
    tree identity  did a round see the code that MERGES?

Rounds 3 and 4 were spent on tree identity while being narrated as unmet convergence — and
tree identity has four answers, of which "run another round" is the most expensive and the
last. This script keeps them apart so they cannot be merged again.

⚠ IT CONSUMES JUDGEMENTS, IT DOES NOT MAKE THEM. `aim` and `fix_induced` are recorded by
the agent in each round document's header (docs/round-header-template.md). A header
filled in dishonestly produces a confident wrong answer and nothing here detects it.

NO-CALLER: an instrument the coordinator consults at a decision point; CI has no decision to
make about whether to run a review round. Its protection is that `review-method.md`'s
decision card names running it as the step — which is precisely the protection that FAILED
on PR #302 when the step was prose. If it is skipped again, the remedy is not better prose;
it is making this a step nobody can skip.
"""
from __future__ import annotations

import argparse
import contextlib
import itertools
import json
import re
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent

# ---------------------------------------------------------------- Q1: scope
# review-method.md's own trigger list, expressed as PATH PREFIXES so the answer is
# observable rather than argued. Anything not named here is a contained change.
# ⛔⛔ REDESIGN (round 3 — ARCHITECTURE REVIEW, armed by the branch's own rule).
#
# THREE ROUNDS, ONE CLASS, EACH FIX CREATING THE NEXT INSTANCE:
#   r1 B2  a RISKY allowlist missed `app/api/`, where money is charged
#   r2 H1  the INVERTED default still listed `scripts/`, where money guards live
#   r3 B1  ...and still listed `docs/`, where two mode-755 schema gates live
# Inverting the default MOVED the list; it did not remove it. Both the coordinator and
# Codex reached REDESIGN independently, on the same test: can a redesign remove it? Yes.
#
# ⭐ AND THE CLASSIFIER ALREADY EXISTED, HARDENED, IN THIS REPOSITORY.
# `check-review-recorded.py:187`'s `is_prose()` answers exactly this question, carries
# `CODE_UNDER_PROSE` for the executable gates under `docs/`, was hardened over four rounds
# of PR #299, is mutation-covered, and ships `prose_exceptions_cover()` as an anti-drift
# falsifier against the CI workflow globs. Its own comment states the rule my three lists
# kept getting wrong: "a gate script does not stop being code by living in a documentation
# directory."
#
# So this file no longer owns a path taxonomy. It asks the one that exists.
# `contained <=> is_prose` — both are the same axis, blast radius.
#
# ⚠ The classifier is INJECTED, so the rule stays PURE and cheap to case; `main()` passes
# the real one. A default-None that silently imports would make every case depend on the
# repository, which is how a rule stops being testable.
def _review_recorded():
    """The `check-review-recorded` module, loaded once. RAISES if it cannot be loaded —
    guessing at blast radius is worse than refusing to answer."""
    import importlib.util
    src = REPO / "scripts" / "check-review-recorded.py"
    if getattr(sys.modules.get("_crr"), "__file__", None) == str(src):
        return sys.modules["_crr"]
    spec = importlib.util.spec_from_file_location("_crr", src)
    if spec is None or spec.loader is None:
        raise ImportError(f"cannot load {src}")
    mod = importlib.util.module_from_spec(spec)
    sys.modules["_crr"] = mod
    try:
        spec.loader.exec_module(mod)
    except BaseException:
        del sys.modules["_crr"]              # a half-loaded module must not be the next call's answer
        raise
    return mod


def _repo_is_prose():
    """`check-review-recorded.is_prose`: the one path taxonomy."""
    return _review_recorded().is_prose


def scope_for(paths: list[str], is_prose) -> str:
    """PURE given its classifier. `one-round` only when EVERY path is prose.

    Anything that is not prose is code, and code changes get the full loop. There is no
    second list here to drift out of step with the first.
    """
    for p in paths:
        if not is_prose(p):
            return "full-loop"
    return "one-round"


# ------------------------------------------- bug hunt or re-check (backlog #924)
# The rule is stated ONCE for people, in `docs/review-method.md` §0 Q4 (c); this is its one implementation.
# `check-merge-ready.py` and `check-decision-scheme.py` call `subject_kinds`/`hidden_rounds`; neither re-derives it.
# ⛔ Nothing here reads a field in which the author CLAIMS a re-check. Where the evidence is missing or unreadable the
# round is UNDECIDABLE, which takes the stricter side of every question: it uses up the cap like a hunt, and never
# counts towards the hunts that let `filed` answer. So a clone that lacks the commits cannot decide more loosely.
HUNT, RECHECK, UNKNOWN = "hunt", "recheck", "undecidable"
# The most guarded lines (added + deleted) a re-check may contain beyond what master explains. Measured 2026-12-10
# over 1296 recorded rounds: the largest round excused has 28; the smallest refused for passing the 60 itself, 62.
RECHECK_LINES = 60
VERDICT_FILE = re.compile(r"^docs/reviews/verdicts/(?P<subject>.+)-r(?P<n>\d+)-(?:claude|codex)\.verdict\.json$")
COORDINATOR_DIR = "docs/reviews/coordinator/"


class Undecidable(Exception):
    """Why a round can be shown to be neither a bug hunt nor a re-check."""


def clean_read(text: str) -> dict:
    """`parse_header`, refusing a `findings:` whose items this reader would miss. RAISES ValueError.

    `parse_header` reads `findings: [X1]` as NO findings. That is tolerable where a round is then judged again, and
    not where "no findings" EXCUSES the next round: measured, it excused `ci-ghcr-schema-image` round 2, a bug hunt."""
    head, shape = parse_header(text), parse_round(text)
    empty = re.match(r"\[\][ \t]*(?:#.*)?$", shape["findings_inline"]) and shape["findings_rest"] == 0
    listed = shape["findings_inline"] == "" and shape["findings_dashes"] == len(head["findings"]) > 0
    if shape["findings_keys"] != 1 or shape["findings_dup_fields"] or not (empty or listed):
        raise ValueError("its `findings:` is neither `[]` nor a list whose every item was read")
    return head


def folded(head: dict) -> bool:
    """PURE. Did this round fold a fix? The next one then reviews new code: a bug hunt, whatever git says."""
    return head.get("fixes_nontrivial") is not False or any(f.get("disposition") == "fixed" for f in head["findings"])


def round_kind(since: list[dict], facts) -> "tuple[str, str]":
    """PURE given `facts`. `(HUNT | RECHECK, why)` for the round after `since`: the `clean_read` headers from the last
    bug hunt to the round before this one. ⛔ ONE allowance covers all of them, so re-checks cannot be chained.

    `facts()` is asked only when the round before folded nothing: `{"moved", "answers", "found", "lines"}`, or it
    RAISES Undecidable."""
    if folded(since[-1]):
        return HUNT, f"r{since[-1]['round']} folded a fix"
    got, hunt = facts(), f"r{since[0]['round']}"
    if not (got["moved"] or got["answers"]):
        return HUNT, "no file of the branch moved, and no new flagged line was answered"
    if got["found"] and not got["moved"]:
        return HUNT, "it recorded a finding on a tree that had not moved"
    # ⛔ A finding left UNFIXED allows no line at all: git cannot tell a repair of CI from a fix of that finding.
    # Measured: `serve-signed-stop` r3 filed its findings, fixed them anyway (53 lines), and r4 hunted in the fix.
    left = [r["round"] for r in since if any(f.get("disposition") != "refuted" for f in r["findings"])]
    limit = 0 if left else RECHECK_LINES
    if got["lines"] > limit:
        return HUNT, f"{got['lines']} changed line(s) since {hunt} that master does not explain; {limit} allowed" + (
            f", because r{left[0]} left a finding unfixed" if left else "")
    return RECHECK, f"nothing was folded since the bug hunt {hunt}, and {got['lines']} changed line(s) are not master's"


def _reviewed_heads(crr, records: list) -> list[str]:
    """The commits one round's halves reviewed. RAISES Undecidable when they do not name exactly what was seen."""
    heads = []
    for rec in records:
        head, state = crr.classify_verdict(rec)
        if state == crr.SKIP:
            continue
        if state != crr.USABLE:
            raise Undecidable("a verdict file does not say which commit was reviewed")
        if crr.guarded_changes(list(crr.reviewed_map(rec))):
            raise Undecidable("a half reviewed uncommitted code, so what it saw is not a commit")
        heads.append(head)
    if not heads:
        raise Undecidable("no verdict file says which commit was reviewed")
    return sorted(set(heads))


def _moved_and_lines(crr, git, base: str, a: str, b: str) -> "tuple[bool, int]":
    """From reviewed commit `a` to `b`: did a guarded file of the branch move, and how many guarded lines are not
    what merging master into `a` gives. "What master explains" is `check-review-recorded`'s. RAISES Undecidable."""
    def ask(run, *argv):
        r = run(*argv)
        if r.returncode != 0:
            raise Undecidable(f"git {argv[0]} could not answer for {a[:9]}..{b[:9]}")
        return r.stdout
    ask(git, "cat-file", "-e", a + "^{commit}")      # two equal names of a commit that is gone prove nothing
    if a == b:
        return False, 0
    ask(git, "merge-base", "--is-ancestor", a, b)
    fork = ask(git, "merge-base", base, b).strip()
    names = lambda x: crr.guarded_changes(crr.split_nul(ask(git, "diff", "--name-only", "-z", "--no-renames", x, b)))
    changed, branch = names(a), names(fork)
    # ⛔ r3 CL3-M1: lines are counted over the branch's own files too. A merge that keeps the branch's copy of a file
    # master changed leaves that file as it was at `a`, so `changed` misses it, yet the tree drops master's lines.
    counted = sorted(set(changed) | set(branch))
    if not counted:
        return False, 0
    lines = 0
    with crr._isolated_git(git) as iso:
        side = iso and crr._master_side(a, fork, counted, git, isolate=lambda _g: contextlib.nullcontext(iso))
        if not side:
            raise Undecidable(f"the merge of master into {a[:9]} could not be built")
        now = crr.select_entries(crr.parse_ls_tree(ask(iso, *crr.ls_tree_argv(b))), counted)
        empty = ask(iso, "hash-object", "-w", "-t", "blob", "/dev/null").strip()
        for p in counted:
            pair = [side[0].get(p, crr.ABSENT_ENTRY), now.get(p, crr.ABSENT_ENTRY)]
            if crr.master_explains(p, side, pair[1]):
                continue
            # Absent from both is no line, not an unknown: both lookups list the WHOLE tree (`ls_tree_argv`), so
            # neither can miss a name. A file the branch removed before the round is then in `counted` (r3 fold).
            if all(map(crr.is_absent, pair)) and p not in side[1]:
                continue
            stat = ask(iso, "diff", "--numstat", *(empty if crr.is_absent(e) else e.split()[1] for e in pair)).split()
            if not stat[:1] or not stat[0].isdigit():      # a mode change, an empty file, or a binary one
                raise Undecidable(f"{p} changed in a way that has no line count")
            lines += int(stat[0]) + int(stat[1])
    return bool(set(changed) & set(branch)), lines


def _subject_records(subject: str, paths: list[str], read) -> "tuple[dict, dict, str | None]":
    """`({round: [document text]}, {round: [verdict path]}, why the record cannot be trusted | None)`.

    Whose round a document is, is `round_owner`'s answer. One it refuses for this subject, or one that does not say
    which round it is, leaves every round of the subject undecidable."""
    docs, verdicts, broken = {}, {}, None
    for p in paths:
        v = VERDICT_FILE.match(p)
        if v and v["subject"] == subject:
            verdicts.setdefault(int(v["n"]), []).append(p)
        name = p[len(COORDINATOR_DIR):] if p.startswith(COORDINATOR_DIR) else ""
        if subject in (name_claims(name) or ()):
            try:
                text = read(p)
                owner, n = round_owner(name, text)
            except (RoundRefusal, OSError, UnicodeDecodeError) as exc:
                broken = f"{name} cannot be placed ({type(exc).__name__})"
                continue
            strict = ROUND_FILE.match(name)
            if owner == subject and n is None and not (strict and strict["subject"] == subject):
                broken = f"{name} does not say which round it is"
            elif owner == subject:
                docs.setdefault(n if n is not None else int(strict["n"]), []).append(text)
    return docs, verdicts, broken


def subject_kinds(subject: str, paths: list[str], read, git=None, base: str = "origin/master") -> dict:
    """`{round: (HUNT | RECHECK | UNKNOWN, why)}` for every recorded round of `subject` — THE ONE SHARED FUNCTION (#924).

    `paths` are repository paths and `read(path)` gives a file's text, so a caller can read the working tree or a
    commit. ⚠ BOUND: the reviewed commits leave every branch at a squash merge, so a fresh clone (CI) lacks old ones
    and calls those rounds undecidable. The branch under review still has its own.
    ⚠ BOUND: an answered flagged line is known by its id alone; one that no earlier VERDICT FILE answered is new."""
    docs, verdicts, broken = _subject_records(subject, paths, read)
    out: dict = {}

    def doc(n, reader=clean_read):
        texts = docs.get(n, [])
        if len(texts) != 1:
            raise Undecidable(f"r{n} has {len(texts)} documents")
        try:
            return reader(texts[0])
        except ValueError as exc:
            raise Undecidable(f"r{n}'s document is unreadable: {exc}") from exc

    def evidence(hunt, n):
        try:
            crr = _review_recorded()
            run = git or crr._git
            if run("rev-parse", "--is-shallow-repository").stdout.strip() != "false":
                raise Undecidable("this clone's history is cut short, so what moved cannot be measured")
            recs = {m: [json.loads(read(p)) for p in verdicts.get(m, [])] for m in range(1, n + 1)}
            now = _reviewed_heads(crr, recs[n])
            # From the last hunt, and from the round before: a tree either of them saw has nothing to re-check.
            got = {m: [_moved_and_lines(crr, run, base, a, b) for a in _reviewed_heads(crr, recs[m]) for b in now]
                   for m in (hunt, n - 1)}
            ids = [{i for r in recs[m] for i in r.get("loosening_answers") or {}} for m in range(1, n + 1)]
            moved = all(any(m for m, _l in pairs) for pairs in got.values())
            return {"moved": moved, "lines": max(l for _m, l in got[hunt]),
                    "answers": bool(ids[-1].difference(*ids[:-1])), "found": not moved and bool(doc(n)["findings"])}
        except (OSError, ValueError, ImportError, RuntimeError, AttributeError, TypeError) as exc:
            raise Undecidable(f"its evidence cannot be read ({type(exc).__name__})") from exc

    def kind(n):
        if n == 1:
            return HUNT, "round 1"
        since = [doc(n - 1, parse_header)]      # a fold it states is a fold, whatever else cannot be read
        if not folded(since[0]):
            if broken:
                raise Undecidable(broken)
            hunt = max(m for m in out if out[m][0] != RECHECK)
            if out[hunt][0] == UNKNOWN:
                raise Undecidable(f"r{hunt} is undecidable, so the last bug hunt before this round is not known")
            since = [doc(m) for m in range(hunt, n)]
        return round_kind(since, lambda: evidence(since[0]["round"], n))

    for n in sorted(set(docs) | set(verdicts)):
        try:
            out[n] = kind(n)
        except Undecidable as exc:
            out[n] = UNKNOWN, str(exc)
    return out


def mark_kinds(rounds: list[dict], kinds: dict) -> list[dict]:
    """PURE. `rounds`, each carrying `recheck: True` or `undecidable: True` as `kinds` says, or neither: a bug hunt.
    Only this function writes the marks, so a header that claims one is ignored. A round `kinds` lacks is undecidable."""
    marks = {HUNT: {}, RECHECK: {"recheck": True}, UNKNOWN: {"undecidable": True}}
    return [{**{k: v for k, v in r.items() if k not in ("recheck", "undecidable")},
             **marks[kinds.get(r["round"], (UNKNOWN,))[0]]} for r in rounds]


def is_hunt(r: dict) -> bool:
    """PURE. Is this marked round KNOWN to be a bug hunt?"""
    return not (r.get("recheck") or r.get("undecidable"))


def induced(r: dict) -> set:
    """PURE. The components of a round's fix-induced findings."""
    return {f.get("component") for f in r.get("findings", []) if f.get("fix_induced")}


def thrash_window(rounds: list[dict]) -> list[dict]:
    """PURE. The rounds thrashing is judged over. A bug hunt's silence ends a run of fix-induced findings; a re-check
    looked for no new bugs, so its silence does not (#924), nor does that of a round that may be one."""
    return [r for r in rounds if is_hunt(r) or induced(r)]


def hidden_rounds(subject: str, paths: list[str], read, git=None) -> list[int]:
    """The round numbers `thrash_window` leaves out, for `check-merge-ready`, which parses rounds its own way. An
    unreadable round is never left out: what it found is unknown."""
    docs, out = _subject_records(subject, paths, read)[0], []
    for n, (kind, _why) in subject_kinds(subject, paths, read, git).items():
        try:
            if kind != HUNT and docs.get(n) and not any(induced(clean_read(t)) for t in docs[n]):
                out.append(n)
        except ValueError:
            continue
    return out


# ----------------------------------------------------------- Q5: thrashing
def review_scope(rounds: list[dict]) -> list[str]:
    """PURE. -> the component(s) a convened review should EXAMINE, most-recurrent first.

    ⛔ THIS IS NOT `thrashing_component`, AND KEEPING THEM APART IS THE WHOLE POINT. That function
    answers WHETHER to convene — the arming condition, phrased on two CONSECUTIVE rounds. This
    answers WHICH component to examine. **They can disagree, and when they disagreed the arming
    statistic was wrong.**

    MEASURED 2026-10-20 over the 11 subjects whose coordinator documents carry a parseable header,
    against the 3 whose architecture review names the component it convened on (`src-caller`,
    `number-populations`, `parse-header`):

        total appearances        3 of 3   <- this function
        longest CONSECUTIVE run  2 of 3   <- what the arming condition encodes
        returns-after-a-gap      1 of 3
        total + 2x returns       3 of 3   rejected: a free parameter buying nothing

    ⭐ THE CASE THAT DECIDES IT is `review-decision-procedure`, whose own review convened on
    `parse-header` (backlog #117). Consecutive-run ranks `scope-for` first (rounds 1,2,3,4 — run 4);
    `parse-header` appeared in rounds **1,2,3 then 6,7** — total 5, longest run 3. It was fixed,
    went quiet for two rounds, and CAME BACK. **Consecutiveness is exactly what blinds a ranker to
    that shape**, and a component that returns after being apparently fixed is the stronger signal
    of a design problem.

    ⚠ BOUNDS, STATED RATHER THAN HIDDEN. **n = 3**, and it is a FIT not a validation. It is also a
    cap in the data rather than a shortfall in effort: of 19 architecture reviews, the three that
    would have extended the set land on subjects whose coordinator documents carry no header, so
    there is nothing to rank (backlog #314). ⛔ **And this is a RANKER, never a TRIGGER** — no
    threshold on this quantity separated labelled from unlabelled subjects, raw or normalised by
    round count, so it must not be read as "convene". `thrashing_component` keeps that job.
    """
    return [c for c, _ in sorted(scope_tally(rounds).items(), key=lambda kv: (-kv[1], kv[0]))]


def scope_tally(rounds: list[dict]) -> dict[str, int]:
    """PURE. component -> the NUMBER OF ROUNDS it appeared in.

    One rule, one place: `review_scope` ORDERS this and `scope_lead` MEASURES ITS MARGIN. The
    two were a single expression until 2026-10-20, which is why nothing could ask how big the
    lead was. A component counts ONCE per round however many findings it carried — the signal
    is "this component came back", not "this round was noisy".
    """
    tally: dict[str, int] = {}
    for r in rounds:
        for c in {f.get("component") for f in r.get("findings", []) if f.get("component")}:
            tally[c] = tally.get(c, 0) + 1
    return tally


def scope_lead(rounds: list[dict]) -> dict:
    """PURE. Is first place a LEAD, or an artifact of the tie-break?

    ⛔ MEASURED 2026-10-20 over the 10 subjects whose coordinator documents are readable:
    **5 of them have no lead at all** — every top component tied on appearance count — and
    `review_scope` resolves those by NAME (`key=(-kv[1], kv[0])`). `arm-prod-drift-cron` has
    five components tied at one appearance each, and the ranking's first element is
    `cron-comment` because `c` sorts first.

    ⭐ Determinism was never the missing property. The ranker is deterministic by construction;
    what it lacked was any way for a reader to see that first place was won by the alphabet. A
    deterministic answer that is evidence-free is worse than an abstention, because only one of
    the two gets re-examined.

    ⚠ `review_scope`'s ORDER is deliberately UNCHANGED — the case "ties break by name, so the
    order is deterministic" still holds and should. What changes is that nothing has to read
    that order as a finding.
    """
    tally = scope_tally(rounds)
    if not tally:
        return {"top": [], "order": [], "n1": 0, "n2": 0, "margin": 0, "tied": 0,
                "abstain": True, "why": "no component appeared in any round"}
    counts = sorted(tally.values(), reverse=True)
    n1 = counts[0]
    n2 = counts[1] if len(counts) > 1 else 0
    tied = [c for c, v in sorted(tally.items()) if v == n1]
    abstain = len(tied) > 1
    return {
        # ⛔ r1 Claude M4: `review_scope` had NO non-test caller, and it is the symbol BOTH
        # `dev-process.md` and `review-method.md` name as what computes the ranking. Carrying
        # its order here gives it the reader the docs already promised it has.
        "order": review_scope(rounds),
        "top": tied, "n1": n1, "n2": n2, "margin": n1 - n2, "tied": len(tied),
        "abstain": abstain,
        "why": (f"{len(tied)} components tied at {n1} appearance(s) — first place is the "
                f"tie-break, not evidence" if abstain
                else f"{tied[0]} leads by {n1 - n2}"),
    }


def scope_lead_lines(lead: dict) -> list[str]:
    """PURE. How `scope_lead` is REPORTED to a reader.

    Extracted so the reader is testable. The first version of this printed inline inside
    `main()`, which meant the repair for "the ranker had no reader" shipped a reader with no
    case — the same shape one level down. `main()` must not re-implement any of this.
    """
    if lead["abstain"]:
        out = [f"  scope-rank: NO LEAD — {lead['why']}"]
        if lead["top"]:
            out.append(f"              tied: {', '.join(lead['top'])}")
        if lead.get("order"):
            out.append(f"              ranking: {' > '.join(lead['order'][:4])}")
        return out
    out = [f"  scope-rank: {lead['top'][0]} — {lead['why']} "
           f"(n1={lead['n1']} n2={lead['n2']})"]
    if lead.get("order"):
        out.append(f"              ranking: {' > '.join(lead['order'][:4])}")
    return out


def thrashing_component(rounds: list[dict]) -> str | None:
    """PURE. The component carrying fix-induced findings in BOTH of the last two rounds.

    ⚠ Deliberately the LAST TWO, not any two. "Two consecutive rounds" is the arming
    condition; a component that thrashed early and was then fixed must not arm it forever.
    ⟳ #924: the last two of `thrash_window`, which leaves out an empty round not known to be a hunt.
    """
    rounds = thrash_window(rounds)
    if len(rounds) < 2:
        return None
    shared = induced(rounds[-2]) & induced(rounds[-1])
    return sorted(c for c in shared if c)[0] if any(shared) else None


# --------------------------------------------------------- Q4a: convergence
def converged(rounds: list[dict], scope: str) -> tuple[bool, str]:
    """PURE. Judged by AIM, not severity.

    `review-method.md` already says a clean severity column is a statement about the
    REVIEWERS, not the design. PR #302 measured the same thing from the other side:
    severity read "converged" from round 1 and was useless, while aim separated the rounds.
    """
    if not rounds:
        return False, "no round recorded"
    need = 1 if scope == "one-round" else 2
    if len(rounds) < need:
        return False, f"{len(rounds)} round(s) recorded; a {scope} change needs {need}"
    # ⟳ #924: back to the last BUG HUNT at least, so a run of re-checks cannot outwait a finding it left open; and a
    # Blocking that was FILED is never outwaited, whichever round filed it: only a later answer closes it.
    hunt = max((i for i, r in enumerate(rounds) if is_hunt(r)), default=0)
    filed = [{"round": r.get("round"), "findings": [f for f in r.get("findings", []) if _filed_blocking(f)]}
             for r in close_filed(rounds)]
    for why in round_blockers(filed) + round_blockers(rounds)[min(hunt, len(rounds) - need):]:
        if why:
            return False, why
    return True, (f"{need} round(s) with every Blocking/High and every deliverable finding "
                  f"dispositioned, and trivial fixes")


def _filed_blocking(f: dict) -> bool:
    return f.get("severity") == "Blocking" and f.get("disposition") == "filed"


def close_filed(rounds: list[dict]) -> list[dict]:
    """PURE. `rounds`, where a `filed` Blocking carries the answer a LATER round recorded for the same finding: same
    id, component and severity (ids alone are re-used: 78 of 160 readable subjects, 2026-12-10)."""
    out, answers = [], {}
    for r in reversed(rounds):
        fs = r.get("findings", [])
        key = lambda f: (f.get("id"), f.get("component"), f.get("severity"))
        out.append({**r, "findings": [{**f, "disposition": answers.get(key(f), "filed")} if _filed_blocking(f) else f
                                      for f in fs]})
        answers.update({key(f): f["disposition"] for f in fs if f.get("id") and f.get("disposition") in ANSWERED})
    return out[::-1]


def round_blockers(rounds: list[dict]) -> "list[str | None]":
    """PURE. `round_blocker` of every round, each given the KNOWN bug hunts up to and including it, and in all. Every
    caller asks through here, because one round cannot know the others (#924)."""
    hunts = list(itertools.accumulate((is_hunt(r) for r in rounds), initial=0))
    return [round_blocker(r, n, hunts[-1]) for r, n in zip(close_filed(rounds), hunts[1:])]


def round_blocker(r: dict, hunts: int, total: int) -> str | None:
    """PURE. Why this ONE round is not clean, else None. **The only owner of that rule.** `hunts`, `total`: see
    `round_blockers`.

    ⛔ EXTRACTED 2026-10-21, r4 — found by BOTH halves (CLAUDE H3, CODEX finding 5), and it is
    the 18th instance of `a-second-implementation-of-one-rule-drifts` in this repository. The
    rule lived in `converged`'s loop AND, separately, in `convergence_unreachable`'s `clean`
    filter. backlog #329 then added the `disposition` clause to one of them, in the same commit
    that created the other — so the copies disagreed from birth:

        converged([one round, a Blocking with disposition 'fixed'])  -> (True, '...')
        convergence_unreachable(same)                                -> 'UNREACHABLE ...'

    and the contradiction ESCAPED TO A READER through `decide`, which printed a demand for
    "rounds with no Blocking/High" — precisely the demand backlog #329 measured as unsatisfiable
    and removed. A diagnostic telling the reader to produce an artifact the workflow does not
    make is worse than silence, because they try.

    ⚠ The de-duplication is why this returns the REASON rather than a bool: `converged` needs the
    sentence for its refusal and `convergence_unreachable` needs only `is None`. A bool here would
    have forced one caller to re-derive the message, which is how the rule split the first time.

    ⭐ `filed` counts as OPEN before bug hunt FILED_ANSWERS_FROM: a finding moved to the backlog is deferred,
    not answered, and convergence is a claim about THIS branch. ⟳ #924: from that hunt the cap says FILE,
    so filing IS the answer there, and once the cap is reached it answers a Medium or Low of ANY round; a High
    filed earlier stays open. ⛔ Never for a Blocking one: the cap folds a BLOCKER or holds the PR.
    ⛔ Hunts, never the round's NUMBER: re-checks take numbers too, and would reach the cap's answer early.
    """
    for f in r.get("findings", []):
        # ⟳ 2026-10-20, owner decision, backlog #329. This used to refuse on the mere PRESENCE of
        # a Blocking/High or a deliverable-aimed finding, which asked for a round that found
        # nothing — an artifact the workflow does not produce, because a round document is only
        # written when a round FINDS something. MEASURED over every readable round: 48 rounds, ONE
        # clean, and 0 of 12 subjects converging. A predicate that cannot be satisfied reports the
        # same thing about good work and bad. What it asks now is whether the finding is still
        # OPEN, reading `disposition` — evidence that EXISTS — instead of evidence nobody writes.
        if f.get("disposition") in ANSWERED:
            continue
        reached = {"Blocking": 0, "High": hunts}.get(f.get("severity"), total)
        if f.get("disposition") == "filed" and reached >= FILED_ANSWERS_FROM:
            continue
        if f.get("severity") in ("Blocking", "High"):
            return (f"r{r.get('round')}'s {f.get('severity')} is still open "
                    f"(disposition {f.get('disposition')!r})")
        if f.get("aim") == "deliverable":
            return (f"r{r.get('round')} left a defect open in the deliverable "
                    f"(disposition {f.get('disposition')!r})")
    if r.get("fixes_nontrivial"):
        return (f"r{r.get('round')}'s fixes were non-trivial — the card makes "
                f"that a CONTINUE, and a fix is unreviewed code")
    return None


# ── The UNREACHABLE diagnostic's PROPERTIES, as DATA (r5 CLAUDE H1+H2) ────────────────────────
# ⛔⛔ THIRD ATTEMPT AT ONE PROPERTY, AND THE FIRST TWO FAILED THE SAME WAY — recorded because the
# shape is the lesson, not the fix. The property: *this refusal is about the RECORD, not the work,
# and the remedy is DISPOSITIONING findings.*
#
#   r4  asserted the literal token `RECORDED` appeared.          -> r5 CODEX: a message asserting
#       the OPPOSITE contains it too; suite passed 99/99.
#   r5a asserted a remedy phrase present + a FORBIDDEN phrase    -> r5 CLAUDE: (H2) a ONE-TOKEN
#       list absent.                                                 negation passes, because
#       "NOT DISPOSITIONING those findings" CONTAINS the phrase; 4 of 4 adjacent wrong messages
#       accepted. (H1) and the list itself had NO falsifier — emptying the tuple left the suite at
#       102/102, because the case LOOPED OVER THE SET UNDER TEST, so both sides shrank together.
#
# ⚠ H1 IS THE RULE I HAD WRITTEN OUT LONGHAND IN `check-plan-code.py` THE SAME HOUR
# ("AN INDEPENDENT COPY, NOT A LOOP OVER THE SET UNDER TEST") AND THEN BROKE HERE.
#
# ⭐ SO THE PROSE IS NOT PATCHED A THIRD TIME. `dual-review-what-it-catches` records the reason:
# *use review for CLAIMS and design; use a corpus for SURFACES* — a message is an UNBOUNDED surface,
# so each round finds another evasion and none of them is the last. The property is now carried by
# TOKENS, and the prose is RENDERED from them. A negation cannot pass, because there is no sentence
# to negate: `remedy` either equals `disposition` or it does not.
UNREACHABLE_ABOUT = "record"        # not "work" — what the refusal is a statement about
UNREACHABLE_REMEDY = "disposition"  # not a finding-free round — what reaches convergence

_UNREACHABLE_PROSE = {
    "about": {"record": "UNREACHABLE from this record rather than merely unmet",
              "work": "UNREACHABLE because the work is defective"},
    "remedy": {"disposition": ("What reaches convergence is recording a disposition — `fixed`, "
                               "`declined` or `refuted` — on each of them, which is evidence this workflow "
                               "already produces. `filed` counts from the 4th bug hunt, and never for a "
                               "Blocking: before that a backlog deferral is not an answer about THIS branch"),
               "clean-round": "What reaches convergence is a round that finds nothing"},
}


def unreachable_reason(rounds: list[dict]) -> dict | None:
    """PURE. STRUCTURED: `{"about": ..., "remedy": ..., "blockers": [...]}`, else None.

    This is the function the suite asserts against, by VALUE EQUALITY on `about` and `remedy`.
    Those two tokens are the whole property, and a token cannot be negated the way a sentence can.
    """
    if not rounds:
        return None
    blockers = round_blockers(rounds)
    if any(why is None for why in blockers):
        return None
    return {"about": UNREACHABLE_ABOUT,
            "remedy": UNREACHABLE_REMEDY,
            "blockers": blockers}


def render_unreachable(reason: dict) -> str:
    """PURE. The ONE place this diagnostic's prose exists, built from `unreachable_reason`.

    ⛔⛔ WHAT IS GUARDED HERE IS **CHANGE DETECTION, NOT SOUNDNESS**, and the distinction is the whole
    conclusion of `docs/reviews/architecture-review-2026-10-21-message-soundness.md`. Four designs
    tried to assert that this diagnostic MEANS the right thing and all four were defeated, because
    *"the sentence a reader acts on says X"* is not a testable property — every design reduced it to
    a testable proxy (a token's presence, a phrase's absence, a dictionary key) and each proxy
    admitted a sentence that satisfied it while asserting the opposite. r6 defeated even the
    structured version by editing a rendering below: tokens and tests untouched, suite 107/107, and
    the reader told *"UNREACHABLE because this implementation is faulty"*.

    ⭐ SO THE CLAIM IS NARROWED TO ONE THAT HOLDS: **an edit to any rendering below cannot pass
    unnoticed**, because each string is pinned by an identity case. A reword must come to the suite
    and be decided. ⚠ THAT IS NOT A CLAIM THAT THE RENDERINGS ARE CORRECT — a human changing a
    pinned string and updating its case can still ship nonsense. The guard makes the change VISIBLE;
    judging it remains human judgment, which is the bound `check-gate-falsifiability.py` states
    about itself for the same reason.

    ⚠ The identity cases are DELIBERATELY BRITTLE. I rejected them at r5 as "brittle to rewording";
    that was the wrong reason — the brittleness IS the mechanism.

    ⚠ A KeyError here is DELIBERATE: a token with no rendering must fail loudly rather than silently
    emit a sentence that does not match the structure. r6 confirmed no ordinary record input can
    select an unknown token (the tokens are module constants), so this is a programming-error guard,
    not a reachable input path.
    """
    return ("no round recorded for this subject is clean, so convergence is "
            + _UNREACHABLE_PROSE["about"][reason["about"]]
            + ": every recorded round still carries an OPEN Blocking/High finding, an open "
              "deliverable-aimed finding, or fixes it declared non-trivial. ⚠ "
            + _UNREACHABLE_PROSE["remedy"][reason["remedy"]]
            + ". See backlog #329 for why the record, not the work, is what this is about")


def convergence_unreachable(rounds: list[dict]) -> str | None:
    """PURE. Why this subject can NEVER converge on the rounds recorded, else None.

    ⛔ BACKLOG #329, AND THE PREDICATE IS NOT THE DEFECT — the EVIDENCE IS MISSING.
    `converged` needs consecutive rounds carrying no Blocking/High, nothing aimed at the
    deliverable, and `fixes_nontrivial` false. Measured 2026-10-20 over every readable round
    in the corpus: **48 rounds, 1 of them clean, 39 flagged `fixes_nontrivial`, and 0 of 12
    subjects converging.** The cause is structural rather than a quality problem: a round
    document is only written when a round FINDS something, so "a clean round" is an artifact
    the workflow does not produce — and `converged` asks for two in a row.

    So the refusal must name the missing evidence instead of only the round that failed.
    A gate that cannot be reached, and does not say what would reach it, reads as a verdict
    about the work when it is a verdict about the record.
    """
    reason = unreachable_reason(rounds)
    return None if reason is None else render_unreachable(reason)


# ------------------------------------------------------- Q4b: tree identity
TREE_ANSWERS = (
    "land the editorial fixes AHEAD of the final round",
    "keep the last fixes uncommitted so the reviewer sees what ships",
    "declare NO-REVIEW: <reason> in the PR body",
    "run another round — LAST resort, never first",
)


def sequence_error(rounds: list[dict]) -> "str | None":
    """PURE. Why the recorded rounds are not a gapless 1..N sequence, else None.

    ⛔ r5 High (Codex): adjacency was inferred from LIST POSITION. `converged` slices
    `rounds[-need:]` and `thrashing_component` compares `rounds[-2]`/`rounds[-1]`, so a lost
    r2 made r1 and r3 "consecutive" — a false STOP — and two documents claiming the same
    round counted as two consecutive rounds. Measured in-process by the reviewer.
    A missing input is a failure, never a pass; that is this tool's own posture and it did
    not hold it about its own inputs.
    """
    nums = [r.get("round") for r in rounds]
    if any(not isinstance(n, int) for n in nums):
        return "a round document has no usable round number"
    if len(set(nums)) != len(nums):
        dupes = sorted({n for n in nums if nums.count(n) > 1})
        return f"duplicate round number(s) {dupes} — two documents claim one round"
    want = list(range(1, len(nums) + 1))
    if sorted(nums) != want:
        return f"rounds are not gapless: found {sorted(nums)}, expected {want}"
    return None


# ------------------------------------------------------------ Q4c: the round cap
CAP_HUNTS, LAST_HUNT = 4, 5


def capped(rounds: list[dict], ok: bool, why: str) -> "tuple[str, str] | None":
    """PURE. What the round cap answers, else None: the cap says nothing, and the caller's rules decide.

    ⟳ #924: it counts BUG HUNTS; only a round marked `recheck` uses up none. From CAP_HUNTS another hunt is owed only
    for a BLOCKER in the last round; from LAST_HUNT never, and such a BLOCKER HOLDS for the human. ⛔ An open
    finding never becomes a pass here, nor does a last fix that no round will see, nor a cap reached only by counting
    undecidable rounds. What does ("CAPPED"): an EARLIER round's non-trivial fix, which a later round has seen."""
    used = sum(1 for r in rounds if not r.get("recheck"))
    if used < CAP_HUNTS:
        return None
    last = rounds[-1]
    rn, after = f"r{last.get('round')}", f"after {used} bug hunts"
    if any(f.get("severity") == "Blocking" and f.get("disposition") in ("fixed", "filed")
           for f in last.get("findings", [])):
        if used >= LAST_HUNT:
            return "HOLD", f"{rn} has a BLOCKER {after}; no further round is owed — notify the human, who decides"
        return "ROUND_OWED", f"{rn} has a BLOCKER — fold it, and one more bug hunt, scoped to that fix, reviews it"
    if ok:
        return None
    still = next(filter(None, round_blockers([{**r, "fixes_nontrivial": False} for r in rounds])), None)
    if still:
        return "HOLD", (f"{still}, and {after} the cap owes no further one — answer it on this "
                        f"branch, or take it to the human")
    if last.get("fixes_nontrivial"):
        return "HOLD", (f"{rn}'s fix is non-trivial and no further round will review it: {after} the cap owes one only "
                        f"for a BLOCKER — take the fix out and file its finding, or take it to the human")
    known = sum(map(is_hunt, rounds))
    if known < CAP_HUNTS:
        return "HOLD", (f"{why}; the cap owes no further round, but only {known} of the {used} rounds it counts are "
                        f"known to be bug hunts — judge this where the reviewed commits exist, or take it to the human")
    return "CAPPED", f"{used} bug hunts, every finding answered, and the cap owes no further one ({why})"


def decide(rounds: list[dict], scope: str, tree_reviewed: bool) -> tuple[str, str]:
    """PURE. One decision and the reason for it.

    ⚠ ORDER IS LOAD-BEARING. Thrashing outranks convergence, because a design fighting
    itself converges on nothing worth having. And tree identity is checked LAST and
    answered as TREE — never as ROUND_OWED — so the two questions PR #302 merged stay apart.
    """
    if not rounds:
        return "ROUND_OWED", f"no round recorded; a {scope} change needs at least one"
    seq = sequence_error(rounds)
    if seq:
        return "CANNOT_RUN", f"{seq} — refusing to infer adjacency from list position"
    th = thrashing_component(rounds)
    if th:
        was, now = thrash_window(rounds)[-2:]
        return ("ARCHITECTURE_REVIEW",
                f"thrashing: '{th}' carried fix-induced findings in "
                f"r{was.get('round')} and r{now.get('round')}")
    ok, why = converged(rounds, scope)
    cap = capped(rounds, ok, why)
    if cap and cap[0] != "CAPPED":
        return cap
    if cap:
        ok, why = True, cap[1]
    if not ok:
        # ⛔ #329: say WHAT EVIDENCE IS MISSING, not only which round failed. Measured over
        # the corpus, 0 of 12 subjects converge and only 1 round in 48 is clean, because a
        # round that finds nothing is never written up. Without this line the refusal reads
        # as a verdict about the work when it is a verdict about the record.
        unreachable = convergence_unreachable(rounds)
        return "ROUND_OWED", (f"{why} — ⚠ {unreachable}" if unreachable else why)
    if not tree_reviewed:
        return "TREE", ("the cap is reached" if cap else "converged") + \
                       ", but no round saw the merging tree; cheapest first: " + \
                       "; ".join(f"({i}) {a}" for i, a in enumerate(TREE_ANSWERS, 1))
    return "STOP", f"{'capped' if cap else 'converged'} — {why} — and a round saw the merging tree"


# --------------------------------------------------------- reading the record
FINDING_RE = re.compile(r"\{([^}]*)\}")


def header_body(text: str) -> str:
    """The body of the ```yaml block after a round document's title. RAISES when there is none."""
    m = re.search(r"```yaml\n(.*?)```", text, re.S)
    if not m:
        raise ValueError("no ```yaml header block")
    return m.group(1)


def parse_round(text: str) -> dict:
    """`{"round", "findings"}` read from a round document's header, UNVALIDATED — THE ONE YAML READER.

    ⟳ 2026-11-21, backlog #680 (2): split out of `parse_header` so `check-merge-ready.py` can read a
    round's findings WITHOUT this script's field validation. That gate asks only whether the last two
    rounds thrashed, and validation refused 92 of 181 subjects (`disposition: narrowed`, `severity:
    Major`, no `findings:` key) — PR #600's own `hse-slice-d` among them. Both callers share THIS parse;
    a second YAML reader is the shape this repository has measured drifting most.

    RAISES on no block, no `round:` line, or findings items that did not all parse (parity: a lost
    item is a lost finding, which would read as "no thrashing"). A header with no `findings:` key
    parses to NO findings here, with `findings_key` False; `parse_header` refuses it, and so does
    `check-merge-ready` (PR #600's r4 had no key and recorded its fix-induced MAJOR only in prose).
    `findings_inline` is the text after the FIRST `findings:` key on its own line, stripped (None with
    no key). ⚠ Items are read only under a BARE `findings:` line, so an inline value — `[a, b]`,
    `[{...}]`, even a trailing `# comment` — parses to NO findings; this layer reports the text and
    does not judge it (r1 X1/C1, #680 (2)). `check-merge-ready` reads any value but `[]` as unreadable.
    ⟳ r2 X1 (Codex): `findings_keys` counts EVERY `findings:` key — only the first is read, so a second
    one's items are silently unread — and `findings_dup_fields` names each field set twice in one item
    (`_scalarise` keeps the LAST value, so `fix_induced: true, fix_induced: false` reads as false). Both
    reported, not judged; `check-merge-ready` reads a count other than 1, or any duplicate, as unreadable.
    ⟳ r3 C1/C2/C3 (Claude): the key is now found by its NORMALISED name (`KEY0`, `_norm_key`): `findings :`,
    `"findings":` and `'findings':` count in `findings_keys` and the first one's value is `findings_inline`.
    Under it, to the next COLUMN-0 key, `findings_rest` counts the non-blank, non-comment lines and
    `findings_dashes` those that begin `- ` at ANY indentation (an unindented sequence is valid YAML; the
    item readers stop at the first unindented line and miss it). `findings_fields` names every field
    spelling the parsed items carry, raw. All reported, never judged; `parse_header` strips them all, so
    its output is unchanged, and the ITEM readers are untouched — `check-merge-ready` makes clean a
    POSITIVE form from these fields instead of inferring it from zero parsed items.
    """
    body = header_body(text)
    rm = re.search(r"^round:\s*(\d+)\s*$", body, re.M)
    if not rm:
        raise ValueError("header has no `round:` line")
    # ⚠ r6 Medium (Codex): scanning the WHOLE body made
    # `halves.claude: "GAP: ... {disabled}"` count as a finding — a false CANNOT RUN from
    # ordinary human gap prose. Braces outside `findings:` are prose.
    _span = _findings_span(body)
    _flow = [fm.group(1).split(",") for fm in FINDING_RE.finditer(_span)]
    _items = _flow + _block_items(body)
    findings = [_scalarise(p) for p in _flow] + _block_findings(body)

    # ⛔ PARITY, NOT BEST EFFORT. r1 Blocking (Codex): the parser read only `{...}` flow
    # mappings, so an ordinary block-style item parsed to ZERO findings — and an empty
    # round is clean, and two clean rounds are CONVERGED. A recorded High could reach STOP.
    # That is "cannot parse reads as a pass" inside the tool built to refuse it.
    # So: count the list-item markers and REFUSE unless every one produced a finding.
    # ⚠ r2 Medium (Codex): count markers ONLY inside the `findings:` span. Counting the
    # whole body refused a legitimate header whose `halves.claude` was a block scalar
    # containing a bullet — a false CANNOT RUN, and a guard that refuses valid input is a
    # guard that gets switched off.
    declared = len(re.findall(r"^\s*-\s", _findings_span(body), re.M))
    if declared != len(findings):
        raise ValueError(f"header declares {declared} finding item(s) but "
                         f"{len(findings)} parsed — refusing to guess")
    names = [[p.split(":", 1)[0].strip() for p in item if ":" in p] for item in _items]
    # ⟳ r3 C1/C2 (#680 (2)): the key is found by its NORMALISED name — `findings :`, `"findings":` and
    # `'findings':` are the same YAML key — and the span under it runs to the next COLUMN-0 KEY, not to the
    # first unindented line (an unindented `- ` sequence is valid YAML and belongs to the key above it).
    lines = body.split("\n")
    keys = [(i, m) for i, m in enumerate(map(KEY0.match, lines)) if m]
    fk = [(i, m) for i, m in keys if _norm_key(m["k"]) == "findings"]
    under = []
    if fk:
        i0 = fk[0][0]
        under = lines[i0 + 1:next((i for i, _m in keys if i > i0), len(lines))]
    under = [l for l in under if l.strip() and not l.lstrip().startswith("#")]
    return {"round": int(rm.group(1)), "findings": findings, "findings_key": bool(fk),
            "findings_inline": fk[0][1]["v"].strip() if fk else None,
            "findings_keys": len(fk),
            "findings_rest": len(under),
            "findings_dashes": sum(1 for l in under if re.match(r"^[ \t]*-(?:[ \t]|$)", l)),
            "findings_fields": sorted({k for ks in names for k in ks}),
            "findings_dup_fields": sorted({k for ks in names for k in ks if ks.count(k) > 1})}


# A COLUMN-0 mapping key in a round header: quoted, or bare and not a comment, a sequence dash or a flow
# bracket. `v` is the text after the colon (#680 (2) r3).
KEY0 = re.compile(r"""^(?P<k>"[^"\n]*"|'[^'\n]*'|[^\s#\-\[\]{}'"][^:\n]*?)[ \t]*:(?P<v>(?:[ \t].*)?)$""")


def _norm_key(k: str) -> str:
    """A key with its quotes and surrounding whitespace removed — how YAML names it (#680 (2) r3 C2)."""
    return k.strip().strip("\"'").strip()


def parse_header(text: str) -> dict:
    """The ```yaml block after a round document's title: `parse_round`, then VALIDATED.

    ⛔ RAISES on a missing or malformed header. It must never return an empty round:
    an empty round reads as "no findings", which reads as convergence — a silent pass
    over a document nobody could read. "Cannot run" is a failure, never a pass.
    """
    head = parse_round(text)
    del head["findings_key"]                        # this layer answers it below, by refusing
    del head["findings_inline"]                     # check-merge-ready's question, not this layer's
    del head["findings_keys"]                       # ...as are these two (#680 (2) r2 X1): stripped, so
    del head["findings_dup_fields"]                 # this layer's output is unchanged
    for k in ("findings_rest", "findings_dashes", "findings_fields"):   # ...and r3's three (#680 (2) r3)
        del head[k]
    body = header_body(text)
    # ⛔ r3 Blocking (Codex): `_findings_span` returns "" when the key is ABSENT, so
    # declared == 0 == len(findings) and nothing validated — a header with no `findings:`
    # key at all passed as a CLEAN ROUND. r1's B1 for the third time, through a third
    # shape. An explicit empty list is a claim; a missing key is a silence.
    if not re.search(r"^findings:", body, re.M):
        raise ValueError("header has no `findings:` key — an absent list is not an "
                         "empty round; write `findings:` explicitly to claim zero")
    for f in head["findings"]:
        _validate(f)
    for key, allowed in ROUND_REQUIRED.items():
        mm = re.search(rf"^{key}:\s*(\S+)\s*$", body, re.M)
        if not mm:
            raise ValueError(f"header has no `{key}:` — the card makes it a CONTINUE "
                             f"condition, so it cannot be left to memory")
        val = {"true": True, "false": False}.get(mm.group(1).strip().strip('"').strip("'"))
        if val not in allowed:
            raise ValueError(f"`{key}` must be true or false, got {mm.group(1)!r}")
        head[key] = val
    return head


# ⛔ r2 Blocking (Codex): PARITY PROVED AN ITEM BECAME A DICT, NOT THAT IT SAYS ANYTHING.
# A missing colon — `severity High` — drops the field, `.get("severity")` returns None,
# the finding reads as neither Blocking nor High nor deliverable, and the round reads as
# CLEAN. Codex executed it and reached STOP. The template PROMISES the machine checks the
# fields are present and well-formed; until now it did not. Same fail-open as r1's B1, one
# layer deeper: validate the VALUES, not the shape that carried them.
# ⛔ r6 High (Codex): the card said "non-trivial fixes -> CONTINUE" and the tool could not
# see it. A rule stated where it cannot be enforced is the drift this branch exists to
# remove. It is a per-round JUDGEMENT like `aim`, so it belongs in the header.
ROUND_REQUIRED = {"fixes_nontrivial": {True, False}}

# What a `disposition` may say, and which of those ANSWER a finding. ONE owner: `round_blocker`
# reads ANSWERED and `_validate` reads ANSWERED + `filed`, so the two cannot drift apart.
#   fixed     the defect was real and is fixed on this branch
#   declined  the defect is real, and we are not fixing it — the reason goes in prose
#   refuted   this was NOT a defect — the finding was checked and is wrong (backlog #318)
#   filed     deferred to the backlog — OPEN, because convergence is a claim about THIS branch; an answer
#             from bug hunt FILED_ANSWERS_FROM, where the cap files findings (#924): `round_blocker` says for which
# ⭐ backlog #318: `refuted` was refused here and `ship-src-root-alone`'s header was unreadable for
# that one value. Folding it into `declined` would lose the distinction the author recorded.
ANSWERED = ("fixed", "declined", "refuted")
FILED_ANSWERS_FROM = 4

REQUIRED = {
    "severity": {"Blocking", "High", "Medium", "Low"},
    "aim": {"deliverable", "instrument"},
    "fix_induced": {True, False},
    "disposition": {*ANSWERED, "filed"},
}


# backlog #661: the review HALVES write BLOCKER/MAJOR/MINOR/INFO, and some headers carry this scale in
# another case. Each is read onto this scale, position for position; the mapping is stated ONCE for
# authors in `docs/round-header-template.md` (field table, `severity`). MAJOR lands on High so
# `round_blocker` still holds an open one, as it would a High; MINOR and INFO decide nothing either way.
# Anything else (`Nit`, `Urgent`) still REFUSES — a mapping is not a licence to guess.
SEVERITY_ALIASES = {
    "blocking": "Blocking", "blocker": "Blocking",
    "high": "High", "major": "High",
    "medium": "Medium", "minor": "Medium",
    "low": "Low", "info": "Low",
}


def _validate(f: dict) -> None:
    """RAISES unless every decision-bearing field is present and in its allowed set.

    ⚠ MUTATES `severity` onto the canonical scale (backlog #661), so every reader after this one —
    `round_blocker` above all — sees `High`, never `Major`."""
    if isinstance(f.get("severity"), str):
        f["severity"] = SEVERITY_ALIASES.get(f["severity"].lower(), f["severity"])
    for key, allowed in REQUIRED.items():
        if key not in f:
            raise ValueError(f"finding {f.get('id', '?')!r} has no `{key}` — refusing; a "
                             f"missing field reads as 'not Blocking, not deliverable'")
        if f[key] not in allowed:
            raise ValueError(f"finding {f.get('id', '?')!r} has {key}={f[key]!r}, "
                             f"not one of {sorted(map(str, allowed))}")
    if not str(f.get("component", "")).strip():
        raise ValueError(f"finding {f.get('id', '?')!r} has no `component` — thrashing is "
                         f"judged per component, so an unnamed one cannot arm it")


def _findings_span(body: str) -> str:
    """Just the `findings:` block. Bullets elsewhere are not findings."""
    lines = body.split("\n")
    try:
        start = next(i for i, l in enumerate(lines) if re.match(r"^findings:\s*$", l))
    except StopIteration:
        return ""
    out = []
    for line in lines[start + 1:]:
        if line.strip() and not line.startswith((" ", "\t")):
            break
        out.append(line)
    return "\n".join(out)


def _scalarise(pairs) -> dict:
    """`k: v` strings -> a dict with real booleans."""
    f: dict = {}
    for pair in pairs:
        if ":" not in pair:
            continue
        k, v = pair.split(":", 1)
        v = v.strip().strip('"').strip("'")
        f[k.strip()] = {"true": True, "false": False}.get(v, v)
    return f


def _block_findings(body: str) -> list[dict]:
    """Block-style items under `findings:` — the ordinary YAML shape.

        findings:
          - id: H1
            severity: High
    """
    return [f for f in map(_scalarise, _block_items(body)) if f]


def _block_items(body: str) -> list[list[str]]:
    """`_block_findings`' items as their raw `k: v` lines, before `_scalarise` keeps each field's LAST
    value — so `parse_round` can see a field set twice (#680 (2) r2 X1)."""
    lines = body.split("\n")
    try:
        start = next(i for i, l in enumerate(lines) if re.match(r"^findings:\s*$", l))
    except StopIteration:
        return []
    out: list[list[str]] = []
    cur: list[str] = []
    for line in lines[start + 1:]:
        if not line.strip():
            continue
        if not line.startswith((" ", "\t")):        # dedented out of the list
            break
        m = re.match(r"^\s*-\s*(.*)$", line)
        if m:
            if cur:
                out.append(cur)
            cur = [m.group(1)] if m.group(1).strip() else []
            if cur and cur[0].startswith("{"):        # a flow mapping; already handled
                cur = []
                continue
        elif cur is not None and ":" in line:
            cur.append(line.strip())
    if cur:
        out.append(cur)
    return out


# ── ROUND OWNERSHIP — which subject a coordinator round file belongs to. ONE OWNER: `round_owner`.
# Phase 6, 2026-12-03 (`docs/reviews/coordinator/architecture-review-2026-12-03-review-round-ownership.md`): three
# folds each moved the name-against-header decision to a new place and each left a path where a file was SKIPPED,
# so a round vanished (r1: the glob over-collected; r2: the greedy name parse; r3: a header naming another
# subject). Now a round file has exactly three answers — an owner, a refusal, or "not a round file" — and
# `rounds_for`, `recorded_subjects` and through it `resolve_subject` all take theirs from `round_index`.
#
# `ROUND_FILE` is the STRICT name: `<subject>-rN-coordinator.md` or `<subject>-rN-<suffix>-coordinator.md`
# (`dashboard-retire-spec-r4-phase6-coordinator.md` is that subject's round 5; the round NUMBER is the header's).
# ⚠ `check-merge-ready.py` keeps its own `COORD_DOC` WITHOUT the suffix (it orders rounds by the FILE NAME's
# number, which a suffix would tie); its self-test cross-checks that the two agree on every unsuffixed name.
ROUND_FILE = re.compile(r"^(?P<subject>.+)-r(?P<n>\d+)(?:-(?P<suffix>[a-z][a-z0-9]*))?-coordinator\.md$")
ROUND_FILE_END = "-coordinator.md"


class RoundRefusal(ValueError):
    """A round file whose owner cannot be decided. `candidates` are the subjects it COULD belong to: a read of
    any of them is CANNOT RUN naming the file, and a read of any other subject is untouched by it."""

    def __init__(self, name: str, candidates: list[str], why: str):
        super().__init__(f"{name}: {why}")
        self.name, self.candidates = name, tuple(candidates)


def name_claims(name: str) -> "list[str] | None":
    """PURE. Every subject a coordinator file NAME could mean — each non-empty prefix before a `-r<digit>` —
    or None when the name is not a round file at all (no `-coordinator.md` ending, or no `-r<digit>`).
    `a-r4-findings-r1-coordinator.md` -> ['a', 'a-r4-findings']: a name alone cannot say which."""
    if not name.endswith(ROUND_FILE_END):
        return None
    stem = name[:-len(ROUND_FILE_END)]
    return [stem[:m.start()] for m in re.finditer(r"-r\d", stem) if m.start() > 0] or None


def declared_subject(text: str) -> "str | None":
    """PURE. The `subject:` a round document's header declares — None when it has no header or no non-empty
    `subject:`. A quoted value is read inside its quotes; an unquoted one ends at a YAML ` # comment`."""
    try:
        body = header_body(text)
    except ValueError:
        return None
    m = re.search(r"^subject:[ \t]*(\S.*?)[ \t]*$", body, re.M)
    if not m:
        return None
    quoted = re.match(r"""(["'])(.*?)\1[ \t]*(?:#.*)?$""", m.group(1))
    value = quoted.group(2) if quoted else re.sub(r"(?:^|[ \t])#.*$", "", m.group(1))
    return value.strip() or None


def round_owner(name: str, text: "str | None") -> "tuple[str, int | None] | None":
    """PURE. THE ONE PLACE a round file's NAME and HEADER are reconciled.

    Returns `(subject, round)`, or None for a file that is not a round file. `round` is the header's `round:`
    (None when the header has none — `parse_header` refuses that file when its subject is read).
    RAISES `RoundRefusal`, never skips, when the two cannot be reconciled:
      1. the header declares a subject the name cannot mean (not in `name_claims`) — a copied header, or a
         quoted yaml block read as the header of a header-less file;
      2. no header subject, and the name is not the strict `ROUND_FILE` shape;
      3. no header subject, and the name could mean more than one subject (`a-r4-findings-r1`);
      4. the name is exactly `<subject>-rN-coordinator.md` and the header's `round:` is another number
         (a SUFFIXED name is exempt: `-r4-phase6` is legitimately round 5).
      5. the file could not be read as text (`text` is None; r4 BLOCKER) — refused for its NAME's candidates
         only, so one unreadable file never breaks an unrelated subject's read.
    Measured 2026-12-03 over the 987 round files in `docs/reviews/coordinator`: 0 refusals."""
    claims = name_claims(name)
    if claims is None:
        return None
    if text is None:
        raise RoundRefusal(name, claims, "it cannot be read as a UTF-8 text file (not UTF-8, unreadable, or not a regular file) — fix or remove it")
    declared = declared_subject(text)
    strict = ROUND_FILE.match(name)
    if declared is not None:
        if declared not in claims:
            raise RoundRefusal(name, claims + [declared],
                               f"its header declares `subject: {declared}`, which its name cannot mean (the name "
                               f"reads as {' or '.join(claims)}) — correct the header or rename the file")
        subject = declared
    elif strict is None:
        raise RoundRefusal(name, claims, "it is not `<subject>-rN[-suffix]-coordinator.md` and its header declares "
                                         "no `subject:` — rename it or add one")
    elif len(claims) > 1:
        raise RoundRefusal(name, claims, f"its name could be a round of {' or '.join(claims)} and its header "
                                         f"declares no `subject:` — add one")
    else:
        subject = strict["subject"]
    try:
        rm = re.search(r"^round:\s*(\d+)\s*$", header_body(text), re.M)
    except ValueError:
        rm = None
    number = int(rm.group(1)) if rm else None
    exact = strict is not None and strict["suffix"] is None and strict["subject"] == subject
    if exact and number is not None and number != int(strict["n"]):
        raise RoundRefusal(name, [subject], f"its name says round {int(strict['n'])} and its header says "
                                            f"`round: {number}` — correct one of them")
    return subject, number


def round_index(files: "list[tuple[str, str | None]]") -> "tuple[dict[str, list[str]], list[RoundRefusal]]":
    """PURE. `(owned, refused)` over `(name, text)` pairs: `owned` maps a subject to the names of its round
    files; `refused` holds one `RoundRefusal` per file with no decidable owner. Every round file is in exactly
    one of the two — none is dropped."""
    owned: dict[str, list[str]] = {}
    refused = []
    for name, text in sorted(files):
        try:
            own = round_owner(name, text)
        except RoundRefusal as exc:
            refused.append(exc)
            continue
        if own is not None:
            owned.setdefault(own[0], []).append(name)
    return owned, refused


def read_round_files(d: "Path | None" = None) -> "list[tuple[str, str | None]]":
    """`(name, text)` for every file in the coordinator directory whose NAME could be a round file. `text` is
    None for a file that cannot be read as UTF-8: `round_owner` refuses it for its own candidates only (r4
    BLOCKER — read eagerly, one bad file raised for EVERY subject, and the message did not name it)."""
    d = d or REPO / "docs" / "reviews" / "coordinator"
    out = []
    for f in sorted(d.iterdir()):
        if name_claims(f.name) is None:
            continue
        try:
            out.append((f.name, f.read_text(encoding="utf-8")))
        except (OSError, UnicodeDecodeError):
            out.append((f.name, None))
    return out


def review_paths(reviews: "Path | None" = None) -> list[str]:
    """The repository path of every coordinator document and verdict file under `reviews` (default: this checkout's
    `docs/reviews`), for `subject_kinds`. A directory that does not exist holds none."""
    reviews = reviews or REPO / "docs" / "reviews"
    return [f"docs/reviews/{d}/{f.name}" for d in ("coordinator", "verdicts")
            if (reviews / d).is_dir() for f in sorted((reviews / d).iterdir())]


def recorded_subjects(files: "list[tuple[str, str | None]]") -> list[str]:
    """PURE. Every subject a round file is recorded under, sorted (backlog #656) — by OWNER (backlog #805), plus
    each candidate of a refused file, so resolving a branch can never route around a file nobody could place:
    reading such a subject is `rounds_for`'s CANNOT RUN."""
    owned, refused = round_index(files)
    return sorted(set(owned) | {c for r in refused for c in r.candidates})


def resolve_subject(branch: str, subjects: list[str], explicit: "str | None") -> tuple[str, "str | None"]:
    """PURE. Which subject to read, and a note saying why when it is not simply the branch (backlog #656).

    A shared branch records its rounds per slice — `<branch>-<slice>-rN` — so the branch name alone
    read `rounds=0` over rounds that were on disk. Order: `--subject` as given; else the branch's own
    rounds, NAMING any slices beside them; else the ONE slice under `<branch>-`; else the branch (its
    `rounds=0` is then true). ⛔ SEVERAL slices REFUSE rather than merge: each slice numbers from r1,
    so a merged list would read as duplicate rounds, and picking one would be a guess."""
    if explicit is not None:
        if not explicit.strip():
            raise ValueError("--subject is empty — name the subject, or omit it to read the branch")
        return explicit, (None if explicit in subjects else
                          f"no rounds are recorded as '{explicit}' (the --subject given) — rounds=0")
    if "/" in branch:
        return _resolve_slashed(branch, subjects)
    slices = [s for s in subjects if s.startswith(branch + "-")]
    if branch in subjects:
        return branch, (f"also recorded under this branch: {', '.join(slices)} — pass --subject to read one"
                        if slices else None)
    if len(slices) == 1:
        return slices[0], f"no rounds recorded as '{branch}'; read '{slices[0]}', the one subject under it"
    if slices:
        raise ValueError(f"no rounds recorded as '{branch}', and {len(slices)} subjects under it "
                         f"({', '.join(slices)}) — pass --subject to name one")
    return branch, None


def _resolve_slashed(branch: str, subjects: list[str]) -> tuple[str, "str | None"]:
    """r1 XM2: a file name cannot hold `/`. Measured 2026-12-03 over the remote branches with a `/`: their
    rounds were filed under TWO conventions — `/` -> `-` (`ci/ghcr-schema-image` -> `ci-ghcr-schema-image`)
    and the last segment (`feat/banner-thread-armed` -> `banner-thread-armed`).
    ⟳ r2 XH1: ONLY the `/` -> `-` form is read without being asked. The last segment is a name ANOTHER branch
    files under too (`feat/plan-586` would read the unrelated `plan-586`), and a name alone cannot show which
    branch a review belonged to — so rounds under it alone REFUSE, naming `--subject <segment>`. ⛔ No rounds
    under either form refuses too: `rounds=0` under a name nobody filed under would be a guess."""
    dashed, seg = branch.replace("/", "-"), branch.rsplit("/", 1)[1]
    has = lambda c: bool(c) and (c in subjects or any(s.startswith(c + "-") for s in subjects))
    if has(dashed):
        subject, note = resolve_subject(dashed, subjects, None)
        also = f"; '{seg}' also has rounds — pass --subject {seg} if they are this branch's" if has(seg) else ""
        return subject, f"branch '{branch}' read as '{dashed}'" + (f"; {note}" if note else "") + also
    if has(seg):
        raise ValueError(f"branch '{branch}' has a '/', no rounds are recorded as '{dashed}', and '{seg}' has "
                         f"rounds that may be another branch's — pass --subject {seg} if they are this one's")
    raise ValueError(f"branch '{branch}' has a '/', and neither '{dashed}' nor '{seg}' has rounds recorded — "
                     f"pass --subject to name one")


def rounds_for(subject: str, d: "Path | None" = None) -> list[dict]:
    """Every coordinator round document for `subject`, ordered by round number.

    A document without a header propagates its ValueError — the caller turns that into
    CANNOT RUN rather than a decision. So does a file `round_owner` REFUSES when this subject is one of
    its candidates: WHOSE a file is, is decided there and nowhere else.

    ⟳ 2026-10-20: A RELOCATION TO THE HALVES WAS BUILT HERE AND THEN REMOVED, ROUTE **SPLIT**.
    It read `("coordinator", "codex", "claude")` in precedence order so a half could supply a
    round no coordinator document carried, on the measurement that 97% of rounds carry a half
    against 35% a coordinator document. Round 1 refuted the inference by running it: readable
    subjects went **10 -> 10, zero gained**, because **0 of 435 half documents carry a parseable
    header**. 97% was the rate at which half documents EXIST, reported as the rate at which
    rounds become READABLE.

    ⛔ AND IT CANNOT REACH THAT CEILING WITHOUT A GRAMMAR CHANGE, which is why this is SPLIT
    rather than a corrected claim: `disposition` and `fixes_nontrivial` are POST-FOLD facts. A
    reviewer writing its half does not yet know whether its finding was fixed, filed or
    declined, so a half structurally cannot carry two of the seven fields. Deciding which
    fields a half CAN know is a design question, not a patch — filed as its own slice. The
    second cost of keeping it: reading one document per round silently discarded the other
    half's findings in 171 of 261 rounds, which turned a tree holding an unaddressed High into
    a recorded STOP.
    """
    # ⛔ backlog #656: the glob `<subject>-r*` ALSO matched `<subject>-redesign-r1` and `<subject>-refresh-662-r1`
    # — measured 2026-12-03: `hse-slice-c`, `plan-586` and `sweep-cost` each read another subject's rounds.
    # ⟳ Phase 6 (2026-12-03): ownership is `round_owner`'s, read through `round_index`; nothing is decided here.
    # A refused file that COULD be this subject's REFUSES this read (a skip is a round that silently vanishes);
    # one that could not be this subject's does not touch it (r2 XM1).
    files = dict(read_round_files(d))
    owned, refused = round_index(list(files.items()))
    mine = [r for r in refused if subject in r.candidates]
    if mine:
        raise ValueError("; ".join(str(r) for r in mine))
    out = []
    for name in owned.get(subject, []):
        h = parse_header(files[name])
        h["source"] = name
        out.append(h)
    return sorted(out, key=lambda r: r["round"])


def _git(*args: str) -> str:
    return subprocess.run(["git", *args], cwd=REPO, capture_output=True,
                          text=True, check=True).stdout.strip()


def _try(fn):
    """The value, or a NAMED marker if it raised.

    ⛔ A case that raises kills the suite and reports NOTHING — the runner counts `[FAIL]`
    lines and a traceback produces none. Found when a mutation that genuinely broke the
    parser scored "0 cases red": the case that should have failed crashed instead. Same
    shape as r4's classifier-coupling repair, one level in.
    """
    try:
        return fn()
    except Exception as exc:                       # noqa: BLE001 - reported, not swallowed
        return f"RAISED {type(exc).__name__}"


def _raises(fn) -> bool:
    try:
        fn()
    except Exception:
        return True
    return False


# ------------------------------------------------------------------ self-test
def exit_code_for(decision: str) -> int:
    """PURE. r6 Low (Codex): this mapping lived inline in `main()` and no case pinned it."""
    return {"STOP": 0, "CANNOT_RUN": 2}.get(decision, 1)


def _self_test() -> int:
    """The suite, inside `fixture_git.isolated()`: every `--self-test` runs isolated (backlog #382)."""
    import fixture_git
    with fixture_git.isolated():
        return _self_test_body()


def _self_test_body() -> int:
    cases = failures = 0

    def case(name, got, want):
        nonlocal cases, failures
        cases += 1
        if got != want:
            failures += 1
            print(f"  [FAIL] {name}\n    got:  {got!r}\n    want: {want!r}")

    # --- Q1 scope ---------------------------------------------------------
    # ⚠ The REAL classifier, deliberately. After the r3 redesign the value of these cases
    # is that check-review-recorded's taxonomy answers THIS question correctly — a fake
    # would assert only that the loop calls it.
    #
    # ⛔ LOADED INSIDE A CASE. r4 Low (Codex) said the coupling was caught only as a runtime
    # failure; the first repair added cases but left the load at the top, so a rename still
    # crashed the suite BEFORE any case ran — a traceback, naming nothing. Measured, and it
    # is why this is a try/except and not an added assertion: the control renamed
    # check-review-recorded.py and got a bare FileNotFoundError, not a named failure.
    # The stand-in keeps the remaining cases RUNNING so the report is complete; they will
    # go red too, which is correct — the rule cannot answer without its classifier.
    _prose_err = None
    try:
        _prose = _repo_is_prose()
    except Exception as exc:                       # noqa: BLE001 - reported, not swallowed
        _prose_err, _prose = exc, (lambda _p: True)
    case("the borrowed classifier LOADS — a rename fails by name, not as a traceback",
         _prose_err, None)
    case("a migration needs the full loop",
         scope_for(["supabase/migrations/0028_x.sql"], _prose), "full-loop")
    case("a money path needs the full loop",
         scope_for(["lib/spend-ledger.ts"], _prose), "full-loop")
    # ⟳ r2 High: `scripts/` left CONTAINED_PREFIXES, so a harness script is full-loop now.
    case("a harness script is no longer assumed contained",
         scope_for(["scripts/gen-backlog-page.py"], _prose), "full-loop")
    case("a guard that protects paid attempts needs the full loop",
         scope_for(["scripts/check-paid-caller-arrival.py"], _prose), "full-loop")
    case("docs alone are one round",
         scope_for(["docs/review-method.md"], _prose), "one-round")
    case("one risky path in a mixed set still forces the full loop",
         scope_for(["docs/x.md", "lib/auth/session.ts"], _prose), "full-loop")
    case("an empty diff is one round, not a crash",
         scope_for([], _prose), "one-round")
    # ⭐ r3 REDESIGN: the case that three hand-kept lists kept getting wrong. These files
    # are mode 755 and are gates 1 and 2 of check-schema-gates.sh.
    case("an executable schema gate UNDER docs/ needs the full loop",
         scope_for(["docs/superpowers/specs/2026-08-03-stable-blob-addressing/"
                    "mutate-schema.py"], _prose), "full-loop")
    case("...while ordinary prose beside it is still one round",
         scope_for(["docs/review-method.md"], _prose), "one-round")
    case("the classifier is INJECTED, so the rule stays pure",
         scope_for(["anything.ts"], lambda p: True), "one-round")
    # r4 Low (Codex): the cross-script coupling was caught only as a runtime traceback,
    # with no case naming it — so a rename of check-review-recorded.py would crash the
    # suite BEFORE it printed a count, and the failure would not say what broke.
    case("...and it still answers the question this rule delegates to it",
         (_prose("docs/review-method.md"),
          _prose("docs/superpowers/specs/2026-08-03-stable-blob-addressing/"
                 "mutate-schema.py")), (True, False))
    # r1 Blocking (Codex): an allowlist of risky prefixes silently downgraded a money path.
    case("a serve route that charges money needs the full loop",
         scope_for(["app/api/pdf/[id]/route.ts"], _prose), "full-loop")
    case("the paid worker pipeline needs the full loop",
         scope_for(["worker/run.ts"], _prose), "full-loop")
    case("what CI enforces needs the full loop",
         scope_for([".github/workflows/ci.yml"], _prose), "full-loop")
    case("an UNLISTED path is risky, never assumed contained",
         scope_for(["lib/some-new-module.ts"], _prose), "full-loop")
    case("a top-level config file is risky, never assumed contained",
         scope_for(["package.json"], _prose), "full-loop")

    # --- Q5 thrashing -----------------------------------------------------
    fix_a1 = {"round": 1, "findings": [{"fix_induced": True, "component": "a"}]}
    fix_a2 = {"round": 2, "findings": [{"fix_induced": True, "component": "a"}]}
    fix_b2 = {"round": 2, "findings": [{"fix_induced": True, "component": "b"}]}
    clean3 = {"round": 3, "findings": [{"fix_induced": False, "component": "a"}]}
    case("two consecutive fix-induced rounds in ONE component is thrashing",
         thrashing_component([fix_a1, fix_a2]), "a")
    case("two fix-induced rounds in DIFFERENT components is not thrashing",
         thrashing_component([fix_a1, fix_b2]), None)
    case("one fix-induced round is not thrashing",
         thrashing_component([fix_a1, clean3]), None)
    case("thrashing reads the LAST two rounds, not any two",
         thrashing_component([fix_a1, fix_a2, clean3]), None)
    case("a single round can never be thrashing",
         thrashing_component([fix_a1]), None)

    # ── review_scope: WHICH component a convened review examines ─────────────────────────────
    def _r(n, *comps):
        return {"round": n, "findings": [{"component": c, "fix_induced": True} for c in comps]}

    case("review_scope ranks by TOTAL appearances",
         review_scope([_r(1, "a", "b"), _r(2, "a"), _r(3, "a")]), ["a", "b"])
    # ⭐ THE IDENTITY CASE — the real measured disagreement, from `review-decision-procedure`,
    # whose own architecture review convened on `parse-header` (backlog #117). Consecutive-run
    # ranks `scope-for` first; total appearances ranks `parse-header` first, and it is right.
    _real = [_r(n, *( (["parse-header"] if n in (1,2,3,6,7) else [])
                    + (["scope-for"]    if n in (1,2,3,4)   else []) )) for n in range(1, 8)]
    case("a component that RETURNS AFTER A GAP outranks a longer consecutive run "
         "(parse-header 1,2,3,6,7 over scope-for 1,2,3,4)",
         review_scope(_real)[0], "parse-header")
    case("and the arming function still names the OTHER one, which is why they are separate "
         "functions rather than one",
         thrashing_component(_real[-2:]), "parse-header")
    case("a component counts ONCE per round however many findings it carried",
         review_scope([{"round": 1, "findings": [{"component": "a", "fix_induced": True}] * 5},
                       _r(2, "b"), _r(3, "b")]), ["b", "a"])
    case("ties break by name, so the order is deterministic",
         review_scope([_r(1, "zeta", "alpha")]), ["alpha", "zeta"])
    case("no rounds -> no scope, rather than a guess", review_scope([]), [])
    case("findings with no component are ignored rather than counted as one",
         review_scope([{"round": 1, "findings": [{"fix_induced": True}, {"component": "a"}]}]), ["a"])

    # ── scope_lead: is first place a LEAD, or the tie-break speaking? ─────────────────────────
    # ⭐ THE IDENTITY CASE, and it is the MEASURED shape, not a constructed one. Five of the ten
    # readable subjects have no lead; `arm-prod-drift-cron` is five components at one appearance
    # each. Both halves are asserted TOGETHER on purpose: the order still resolves
    # alphabetically (which is wanted, and was pinned deliberately) AND the lead reports that
    # the order is all it is. A case asserting only one half passes while the defect is live.
    _five = [{"round": 1, "findings": [{"component": c, "fix_induced": True} for c in
              ("merge-readiness", "schedule-durability", "cron-comment",
               "drift-window", "doc-row")]}]
    case("a 5-way tie ABSTAINS, and names every tied component rather than one of them",
         (scope_lead(_five)["abstain"], scope_lead(_five)["tied"], scope_lead(_five)["margin"]),
         (True, 5, 0))
    # ⚠ THE LIST, not its length. Asserting `tied == 5` leaves `sorted()` free to be dropped,
    # and the reader PRINTS these names — so an unstable order is a reader defect, caught here.
    case("...and the tied names are reported in a stable order, because the reader prints them",
         scope_lead(_five)["top"],
         ["cron-comment", "doc-row", "drift-window", "merge-readiness", "schedule-durability"])
    # backlog #506 (2): `_five`'s tally is filled by iterating a SET, so under some hash seeds (266, 312, 342, 449 in 0-599)
    # its unsorted order is already alphabetical and dropping `sorted()` passes. One component per round, in REVERSE
    # order, fills the tally in a fixed, unsorted order — so the mutant fails under every seed.
    case("backlog #506: tied names given in REVERSE order still come back sorted, under every hash seed",
         scope_lead([_r(1, "c"), _r(2, "b"), _r(3, "a")])["top"], ["a", "b", "c"])
    case("the reader says NO LEAD and lists the tied names on a second line",
         scope_lead_lines(scope_lead(_five))[:2],
         ["  scope-rank: NO LEAD — 5 components tied at 1 appearance(s) — first place is the "
          "tie-break, not evidence",
          "              tied: cron-comment, doc-row, drift-window, merge-readiness, "
          "schedule-durability"])
    case("the reader names the winner and its margin when there IS a lead",
         scope_lead_lines(scope_lead(_real))[0],
         "  scope-rank: parse-header — parse-header leads by 1 (n1=5 n2=4)")
    # ⛔ r1 Claude M4: `review_scope` is the symbol both process docs name and it had NO
    # non-test caller. It is now reached through `scope_lead`, and the reader PRINTS its order,
    # so the claim in those docs is true of a run rather than only of the self-test.
    case("the reader prints review_scope's ORDER, giving the named symbol a reader",
         _try(lambda: scope_lead_lines(scope_lead(_real))[1]),
         "              ranking: parse-header > scope-for")
    # ⛔ THE FIXTURE MUST MAKE RANK AND ALPHABET DISAGREE. The first version used `_real`,
    # where parse-header(5) and scope-for(4) happen to be in alphabetical order too, so
    # `sorted(tally)` returned the same list and the mutation survived with rc=0. A fixture
    # that cannot distinguish the right answer from a wrong one is not a case.
    _rank_vs_alpha = [_r(1, "zeta", "alpha"), _r(2, "zeta"), _r(3, "zeta")]
    case("...and the order it prints IS review_scope's RANKING, not an alphabetical re-sort",
         (scope_lead(_rank_vs_alpha)["order"], sorted(scope_tally(_rank_vs_alpha))),
         (["zeta", "alpha"], ["alpha", "zeta"]))
    case("the reader shows that ranking, so rank order reaches a human",
         _try(lambda: scope_lead_lines(scope_lead(_rank_vs_alpha))[1]),
         "              ranking: zeta > alpha")
    case("an abstention still shows the ranking, so the tie is visible beside the order",
         _try(lambda: scope_lead_lines(scope_lead(_five))[2].startswith(
             "              ranking: ")), True)
    case("the reader does not emit a tied line when there is nothing to tie",
         scope_lead_lines(scope_lead([])), ["  scope-rank: NO LEAD — no component appeared in "
                                           "any round"])
    case("...while review_scope's ORDER is unchanged and still alphabetical — the two coexist, "
         "which is the whole repair",
         review_scope(_five)[0], "cron-comment")
    # ⚠ ADJACENT NEGATIVE, not an absurd one: the boundary is margin 0 vs margin 1, so the case
    # that matters sits one appearance away from the tie it must not be confused with.
    _narrow = [_r(1, "a", "b"), _r(2, "a")]
    case("a margin of ONE is a lead, not a tie — the adjacent case to abstention",
         (scope_lead(_narrow)["abstain"], scope_lead(_narrow)["margin"],
          scope_lead(_narrow)["top"]), (False, 1, ["a"]))
    # TWO DISTINCT INPUTS for the margin arithmetic: a fixture that supplies one constant
    # cannot show the producer computes anything.
    _wide = [_r(n, "number-populations") for n in range(1, 6)] + [_r(6, "number-populations",
                                                                    "invariant-scope")]
    case("a WIDE margin is reported as its own value, not as a boolean",
         (scope_lead(_wide)["margin"], scope_lead(_wide)["n1"], scope_lead(_wide)["n2"]),
         (5, 6, 1))
    case("the real measured fixture leads by one, so it does NOT abstain",
         (scope_lead(_real)["abstain"], scope_lead(_real)["top"][0],
          scope_lead(_real)["margin"]), (False, "parse-header", 1))
    case("an empty round set ABSTAINS rather than naming a component",
         (scope_lead([])["abstain"], scope_lead([])["top"]), (True, []))
    case("a lone component leads trivially — n2 is 0, not undefined",
         (scope_lead([_r(1, "only")])["margin"], scope_lead([_r(1, "only")])["abstain"]),
         (1, False))
    # INDEPENDENT COPY: asserted on the tally itself, so the per-round rule is pinned without
    # going through the orderer that was the only reader of it before.
    case("scope_tally counts a component ONCE per round, asserted on the tally directly",
         scope_tally([{"round": 1, "findings": [{"component": "a"}] * 4}, _r(2, "a")]), {"a": 2})
    # A SECOND, DISTINCT input to the same producer: one fixture supplying one constant cannot
    # show that the tally computes anything.
    case("...and a different shape gives a different tally, not the same one",
         scope_tally([_r(1, "x", "y"), _r(2, "y")]), {"x": 1, "y": 2})

    # --- Q4a convergence --------------------------------------------------
    inst = {"severity": "Low", "aim": "instrument", "fix_induced": False, "component": "t"}
    deliv = {"severity": "Low", "aim": "deliverable", "fix_induced": False, "component": "d"}
    high = {"severity": "High", "aim": "instrument", "fix_induced": False, "component": "t"}
    _R = lambda n, fs, nt=False: {"round": n, "findings": fs, "fixes_nontrivial": nt}
    two_inst = [_R(1, [inst]), _R(2, [inst])]
    case("two consecutive instrument-only rounds converge",
         converged(two_inst, "full-loop")[0], True)

    # --- #329: an unreachable gate must say what evidence is missing ------
    case("a subject with a clean round is NOT reported unreachable",
         convergence_unreachable(two_inst), None)
    case("a subject whose every round is dirty IS reported unreachable",
         "UNREACHABLE" in (convergence_unreachable([_R(1, [deliv]), _R(2, [high])]) or ""), True)
    # ⟳ 2026-10-21, r4: THIS PAIR USED TO ASSERT THE LITERAL TOKEN `RECORDED`, and that token was
    # carrying superseded ADVICE rather than the property. The old message told the reader a
    # finding-free round "still has to be RECORDED (`findings: []`) to count" — but backlog #329
    # measured that demand as unsatisfiable (48 rounds, 1 clean, 0 of 12 subjects converging) and
    # REMOVED it; what reaches convergence is DISPOSITIONING. So a case pinning that word was
    # pinning the wrong instruction, and `convergence_unreachable` could not be corrected without
    # reddening it. ⛔ RE-POINTED AT THE PROPERTY AND MADE STRICTER, NOT WEAKER: the refusal must
    # still be about the RECORD rather than the work, AND must now also name the remedy that
    # actually exists. Asserting a message's own tokens defends only its deletion.
    # ── r5 CLAUDE H1+H2: the property as VALUE EQUALITY, not prose matching ──────────────────
    # ⛔ THE THIRD ATTEMPT, and the first two are in `unreachable_reason`'s comment. A token
    # cannot be negated the way a sentence can, so these cases cannot be passed by a message
    # asserting the opposite — which is exactly how both previous versions were defeated.
    # ⛔ `or {}` IS LOAD-BEARING, NOT DEFENSIVE NOISE. Written as `unreachable_reason(...)["about"]`
    # these two CRASHED the suite under the `aim`-arm mutation — that round becomes clean, the
    # function correctly returns None, and the subscript raises. A suite that DIES does not redden:
    # it truncates the run, so every later case goes unevaluated and other mutations lose their
    # attribution (measured — the aim mutation reported ONE red and no "passed" line at all, and
    # `check-plan-code` then refused its `expect`). `.get` turns that into a clean MISMATCH, which
    # is a named red the harness can attribute. See `test-harness-can-launder-failures`.
    case("the refusal is about the RECORD — asserted as a VALUE, not found in prose",
         (unreachable_reason([_R(1, [deliv])]) or {}).get("about"), "record")
    case("...and the remedy is DISPOSITIONING — likewise a value",
         (unreachable_reason([_R(1, [deliv])]) or {}).get("remedy"), "disposition")
    # ⛔ INDEPENDENT COPIES. H1's defect was a case that LOOPED OVER THE SET UNDER TEST, so
    # emptying `UNREACHABLE_FORBIDDEN` left the suite at 102/102 — both sides shrank together.
    # These name the tokens literally, so changing either must come HERE and be decided.
    case("UNREACHABLE_ABOUT is the token the renderer has prose for", UNREACHABLE_ABOUT, "record")
    case("UNREACHABLE_REMEDY is the token the renderer has prose for",
         UNREACHABLE_REMEDY, "disposition")
    case("every token the module can emit HAS a rendering — a missing one must raise, not emit",
         sorted(_UNREACHABLE_PROSE["about"]) == ["record", "work"]
         and sorted(_UNREACHABLE_PROSE["remedy"]) == ["clean-round", "disposition"], True)
    # ⭐ THE NEGATION CASES THAT DEFEATED BOTH PREVIOUS VERSIONS, kept as the falsifier. Under the
    # structured design they are not even expressible: the WRONG remedy renders the WRONG prose,
    # so the two cannot disagree. This asserts that pairing, which is the whole property.
    case("the `work` token renders prose that blames the WORK — so the tokens really do decide",
         "work is defective" in render_unreachable(
             {"about": "work", "remedy": "disposition", "blockers": []}), True)
    case("...and the `clean-round` token renders the demand backlog #329 abolished, provably",
         "finds nothing" in render_unreachable(
             {"about": "record", "remedy": "clean-round", "blockers": []}), True)
    case("so the SHIPPED reason renders neither of those",
         ("work is defective" not in (convergence_unreachable([_R(1, [deliv])]) or "")
          and "finds nothing" not in (convergence_unreachable([_R(1, [deliv])]) or "")), True)
    # ── ARCHITECTURE REVIEW 2026-10-21 F1: IDENTITY CASES ON EVERY RENDERING ─────────────────
    # ⛔ r6 edited a rendering and the suite stayed 107/107 while the reader was told the opposite of
    # the property. These pin each string EXACTLY, so an edit reddens and must be decided. They do
    # NOT establish that the strings are correct — see `render_unreachable`'s docstring for the bound
    # that is actually claimed. An INDEPENDENT COPY, not a loop over `_UNREACHABLE_PROSE`: looping
    # would let the table be emptied silently, which is r5 CLAUDE H1's defect exactly.
    # ⛔⛔ r6 CLAUDE H1 — THE FIFTH EVASION, AND THE IDENTITY CASES BELOW DID NOT CATCH IT.
    # They pin `_UNREACHABLE_PROSE`, which is the renderer's INPUT. `render_unreachable` also
    # concatenates THREE BODY LITERALS that no case touched, so editing only those left the suite
    # at 111/111 while `decide()` told the reader *"the implementation on this branch is defective
    # … the code it delivers is broken and must be rewritten"*. Verified. A `.replace()` on the
    # returned string passes the same way.
    # ⭐ SO THE PIN MOVES TO THE OUTPUT — the artifact a reader actually sees — and that is what
    # "change detection" had to mean all along. This is NOT a sixth proxy: a proxy stands in for
    # the thing, and this IS the thing. The table pins below are kept as the LOCALISERS: they say
    # WHICH part moved when this case reddens, which a single 551-char diff does not.
    # ⚠ AND THE ARCHITECTURE REVIEW'S FRAMING WAS PART OF THE CAUSE (r6 CLAUDE M2): concluding
    # "the property is untestable, so narrow the claim" excused stopping at the inputs. Change
    # detection on the OUTPUT is entirely testable; the previous round simply did not do it.
    case("⭐ THE SHIPPED DIAGNOSTIC IS PINNED IN FULL — body literals included, not just the table",
         render_unreachable({"about": "record", "remedy": "disposition", "blockers": []}),
         "no round recorded for this subject is clean, so convergence is UNREACHABLE from this "
         "record rather than merely unmet: every recorded round still carries an OPEN Blocking/High "
         "finding, an open deliverable-aimed finding, or fixes it declared non-trivial. ⚠ What "
         "reaches convergence is recording a disposition — `fixed`, `declined` or `refuted` — on "
         "each of them, "
         "which is evidence this workflow already produces. `filed` counts from the 4th bug hunt, and "
         "never for a Blocking: before that a backlog deferral is not an answer about THIS branch. See backlog #329 for why the record, not the "
         "work, is what this is about")
    case("...and what `decide` hands a reader is that same rendered string, not a paraphrase",
         render_unreachable({"about": "record", "remedy": "disposition", "blockers": []})
         in decide([_R(1, [deliv]), _R(2, [deliv])], "full-loop", True)[1], True)
    case("the `record` rendering is pinned — an edit must come HERE",
         _UNREACHABLE_PROSE["about"]["record"],
         "UNREACHABLE from this record rather than merely unmet")
    case("the `work` rendering is pinned too — it is the one that must never be SHIPPED",
         _UNREACHABLE_PROSE["about"]["work"],
         "UNREACHABLE because the work is defective")
    case("the `disposition` rendering is pinned",
         _UNREACHABLE_PROSE["remedy"]["disposition"],
         "What reaches convergence is recording a disposition — `fixed`, `declined` or `refuted` — "
         "on each of "
         "them, which is evidence this workflow already produces. `filed` counts from the 4th bug hunt, and "
         "never for a Blocking: before that a backlog deferral is not an answer about THIS branch")
    case("the `clean-round` rendering is pinned — the demand backlog #329 abolished",
         _UNREACHABLE_PROSE["remedy"]["clean-round"],
         "What reaches convergence is a round that finds nothing")
    case("a clean round yields NO reason at all", unreachable_reason([_R(1, [])]), None)
    case("no rounds yields no reason either", unreachable_reason([]), None)
    # rounds carry it, so a case that varied only `findings` would miss the dominant cause.
    case("a findings-clean round flagged fixes_nontrivial does not count as clean",
         "UNREACHABLE" in (convergence_unreachable([_R(1, [], nt=True)]) or ""), True)
    case("no rounds at all is not 'unreachable' — it is simply unstarted",
         convergence_unreachable([]), None)
    # ⛔ The ESCAPE PATH is what matters here: r4's drift mattered because the contradiction
    # reached a reader THROUGH `decide`. So this asserts `decide` carries the rendered remedy —
    # and it is checked against the RENDERER's own output rather than a quoted phrase, so a
    # reworded remedy cannot make this case silently stop testing anything.
    case("the ROUND_OWED reason reaches the reader carrying the rendered remedy",
         _UNREACHABLE_PROSE["remedy"]["disposition"]
         in decide([_R(1, [deliv]), _R(2, [deliv])], "full-loop", True)[1], True)
    # ── r4 CLAUDE H3 / CODEX finding 5: the two convergence readers must not disagree ──────────
    # ⛔ THE REGRESSION CASE FOR THE DRIFT ITSELF, at the input that exhibited it: one round whose
    # Blocking+deliverable finding is DISPOSITIONED `fixed`, with trivial fixes. `converged` said
    # True while `convergence_unreachable` called the same record UNREACHABLE, and the
    # contradiction escaped to a reader through `decide`. Now both read `round_blocker`.
    _fixed = {"id": "B1", "severity": "Blocking", "aim": "deliverable", "disposition": "fixed"}
    case("⭐ a dispositioned round is NOT unreachable — the two readers agree",
         convergence_unreachable([{"round": 1, "fixes_nontrivial": False,
                                   "findings": [_fixed]}]), None)
    case("...and converged() accepts that same record, which is what made them contradict",
         converged([{"round": 1, "fixes_nontrivial": False, "findings": [_fixed]}],
                   "one-round")[0], True)
    # ⛔ AND THE PROPERTY, OVER INPUTS THE PAIR ABOVE DOES NOT COVER: a record that converges can
    # never be unreachable, whatever the findings look like. This is the invariant the duplicate
    # rule broke; a case naming one input would be satisfied by re-breaking it differently.
    case("INVARIANT: if converged() is True then convergence_unreachable() is None",
         all(convergence_unreachable(rs) is None
             for rs in ([{"round": 1, "fixes_nontrivial": False, "findings": [_fixed]}],
                        [{"round": 1, "fixes_nontrivial": False, "findings": []}],
                        [{"round": 1, "fixes_nontrivial": False,
                          "findings": [{"severity": "High", "aim": "instrument",
                                        "disposition": "declined"}]}])
             if converged(rs, "one-round")[0]), True)
    # ⛔ TWO DISTINCT INPUTS, AND THAT IS THE POINT — `check-fixture-variation.py` caught this
    # calling `round_blocker` at ONE value, so *"any clause that reads that parameter is
    # unguarded"*: the case was satisfiable by a function ignoring its argument. ⚠ Found 2026-10-21
    # only by running the FULL `ci.yml` guard list; my own subset reported green. The two inputs
    # block for DIFFERENT reasons — non-trivial fixes, and an open Blocking — so the asserted
    # property (converged's refusal IS round_blocker's sentence) is tested across both arms rather
    # than once. See `exercise-the-producer-at-two-distinct-inputs`.
    _nt = {"round": 7, "fixes_nontrivial": True, "findings": []}
    _open = {"round": 2, "fixes_nontrivial": False,
             "findings": [{"severity": "Blocking", "aim": "instrument", "disposition": "filed"}]}
    case("round_blocker is the owner — converged's refusal IS its sentence (non-trivial fixes)",
         converged([_nt], "one-round")[1] == round_blocker(_nt, 1, 1), True)
    case("...and at a SECOND, differently-blocking input (an open Blocking)",
         converged([_open], "one-round")[1] == round_blocker(_open, 2, 2), True)
    case("...and those two inputs really do produce DIFFERENT sentences",
         round_blocker(_nt, 1, 1) != round_blocker(_open, 2, 2), True)
    case("a High blocks convergence even when aimed at the instrument",
         converged([_R(1, [inst]), _R(2, [high])], "full-loop")[0], False)
    case("a deliverable finding blocks convergence",
         converged([_R(1, [inst]), _R(2, [deliv])], "full-loop")[0], False)
    case("one clean round is NOT convergence on the full loop",
         converged([_R(1, [])], "full-loop")[0], False)
    case("one clean round IS convergence when the scope is one-round",
         converged([_R(1, [])], "one-round")[0], True)
    # r6 High (Codex): the card said non-trivial fixes CONTINUE; the tool could not see it.
    case("non-trivial fixes block convergence, as the card always said",
         converged([_R(1, [inst]), _R(2, [inst], nt=True)], "full-loop")[0], False)
    case("...and trivial ones do not",
         converged([_R(1, [inst]), _R(2, [inst], nt=False)], "full-loop")[0], True)
    case("no rounds never converges",
         converged([], "one-round")[0], False)

    # --- decide -----------------------------------------------------------
    case("no round recorded owes a round",
         decide([], "one-round", False)[0], "ROUND_OWED")
    case("thrashing outranks convergence",
         decide([fix_a1, fix_a2], "full-loop", True)[0], "ARCHITECTURE_REVIEW")
    case("converged but an unreviewed merging tree asks for TREE, never a round",
         decide(two_inst, "full-loop", False)[0], "TREE")
    case("converged and the tree was reviewed is STOP",
         decide(two_inst, "full-loop", True)[0], "STOP")
    case("not converged owes a round",
         decide([{"round": 1, "findings": [high]}], "full-loop", True)[0], "ROUND_OWED")
    # r5 High (Codex): adjacency was inferred from list position.
    _r1 = {"round": 1, "findings": [inst]}
    _r3 = {"round": 3, "findings": [inst]}
    case("a gapless sequence has no error", sequence_error(two_inst), None)
    case("a MISSING round is an error, not two consecutive rounds",
         sequence_error([_r1, _r3]) is not None, True)
    case("a DUPLICATE round number is an error",
         sequence_error([_r1, {"round": 1, "findings": []}]) is not None, True)
    case("a round with no number is an error",
         sequence_error([{"findings": []}]) is not None, True)
    case("r1 + r3 does NOT read as converged — it CANNOT RUN",
         decide([_r1, _r3], "full-loop", True)[0], "CANNOT_RUN")
    case("r1 + r3 with one fix-induced component does NOT arm an architecture review",
         decide([{"round": 1, "findings": [{"fix_induced": True, "component": "a"}]},
                 {"round": 3, "findings": [{"fix_induced": True, "component": "a"}]}],
                "full-loop", True)[0], "CANNOT_RUN")
    # r6 Low (Codex): the exit-code mapping was inline in main() and pinned by nothing.
    case("STOP exits 0", exit_code_for("STOP"), 0)
    case("CANNOT_RUN exits 2 — a refusal is not an ordinary failure",
         exit_code_for("CANNOT_RUN"), 2)
    case("a round owed exits 1", exit_code_for("ROUND_OWED"), 1)
    case("every decision carries a non-empty reason",
         all(decide(*a)[1] for a in [([], "one-round", False),
                                     ([fix_a1, fix_a2], "full-loop", True),
                                     (two_inst, "full-loop", False),
                                     (two_inst, "full-loop", True)]), True)


    # --- reading the record -----------------------------------------------
    good = ("# r3\n\n```yaml\nround: 3\nfixes_nontrivial: false\nsubject: s\nfindings:\n"
            "  - {id: L1, severity: Low, aim: instrument, fix_induced: true, "
            "component: c, disposition: filed}\n```\n")
    h = parse_header(good)
    case("a header parses its round number", h["round"], 3)
    case("a header parses its findings", len(h["findings"]), 1)
    case("a finding's booleans are real booleans", h["findings"][0]["fix_induced"], True)
    case("a finding's aim survives parsing", h["findings"][0]["aim"], "instrument")
    case("a document with NO header raises, never returns an empty round",
         _raises(lambda: parse_header("# r3\n\nprose only\n")), True)
    case("a header missing `round` raises rather than defaulting",
         _raises(lambda: parse_header("```yaml\nsubject: s\nfindings: []\n```")), True)
    case("an EXPLICIT empty list is a real round, not an error",
         parse_header("```yaml\nround: 9\nfixes_nontrivial: false\nfindings:\n```")["findings"], [])
    # r3 Blocking (Codex): an ABSENT key returned zero findings and validated nothing —
    # r1's B1 a third time, through a third shape. A missing key is a silence, not a claim.
    case("a header with NO findings key REFUSES rather than reading as clean",
         _raises(lambda: parse_header("```yaml\nround: 1\nfixes_nontrivial: false\nsubject: s\n```")), True)
    # r1 Blocking (Codex): block-style YAML parsed to ZERO findings, so a recorded High
    # reached STOP. Executed by the reviewer, not reasoned about.
    # ⟳ 2026-10-20, backlog #329: the fixture's disposition moved `fixed` -> `filed`. The CASE'S
    # PURPOSE IS UNCHANGED and so is its falsifying power — it exists because block-style YAML once
    # parsed to ZERO findings, making a recorded High invisible, and a parser that drops findings
    # still makes this reach STOP. What changed is `converged`, which now asks whether a finding is
    # still OPEN rather than whether it exists; `filed` is open (deferred to the backlog is not
    # answered), so an open High still blocks and this case still measures the parser.
    _block = ("```yaml\nround: 1\nfixes_nontrivial: false\nfindings:\n  - id: H1\n    severity: High\n"
              "    aim: deliverable\n    fix_induced: false\n    component: c\n"
              "    disposition: filed\n```")
    case("an ordinary BLOCK-style finding is parsed, not silently dropped",
         parse_header(_block)["findings"][0]["severity"], "High")
    case("a block-style High that is still OPEN does NOT reach STOP",
         decide([parse_header(_block)], "one-round", True)[0], "ROUND_OWED")
    # ⭐ THE DELIBERATE CHANGE, PINNED SO IT CANNOT HAPPEN BY ACCIDENT. The same High, FIXED and
    # with trivial fixes, now converges. That is the whole of backlog #329: the old rule refused on
    # a finding's PRESENCE and so demanded a round that found nothing — 1 clean round in 48, and
    # 0 of 12 subjects converging. ⚠ `fixes_nontrivial: false` is still required and still blocks,
    # so a SUBSTANTIVE fix cannot converge unreviewed; only a reworded-line fix can.
    _fixed = _block.replace("disposition: filed", "disposition: fixed")
    case("⭐ the same High, FIXED with trivial fixes, DOES converge — backlog #329",
         decide([parse_header(_fixed)], "one-round", True)[0], "STOP")
    _fixed_big = _fixed.replace("fixes_nontrivial: false", "fixes_nontrivial: true")
    case("...but a NON-TRIVIAL fix still blocks, because a fix is unreviewed code",
         decide([parse_header(_fixed_big)], "one-round", True)[0], "ROUND_OWED")
    _declined = _block.replace("disposition: filed", "disposition: declined")
    case("a DECLINED finding converges too — declining is an answer, filing is not",
         decide([parse_header(_declined)], "one-round", True)[0], "STOP")
    # ⭐ backlog #318: `refuted` is NOT `declined`. Declined is *real, and we are not fixing it*;
    # refuted is *this was not a defect*. `ship-src-root-alone` wrote it and was refused for that
    # one value, which made a third of the ranker's labelled evidence unreadable.
    _refuted = _block.replace("disposition: filed", "disposition: refuted")
    case("a REFUTED finding parses — the vocabulary admits 'this was not a defect' (backlog #318)",
         _try(lambda: parse_header(_refuted)["findings"][0]["disposition"]), "refuted")
    case("…and a refuted High is ANSWERED, so it converges like fixed and declined",
         _try(lambda: decide([parse_header(_refuted)], "one-round", True)[0]), "STOP")
    case("…while a disposition outside the vocabulary still REFUSES",
         _raises(lambda: parse_header(_block.replace("disposition: filed", "disposition: wontfix"))),
         True)
    case("a list item that parses to nothing REFUSES rather than shrinking the round",
         _raises(lambda: parse_header("```yaml\nround: 1\nfixes_nontrivial: false\nfindings:\n  - \n```")), True)
    # r2 Blocking (Codex): parity proved a dict appeared, not that it SAYS anything. A
    # missing colon drops the field, and a missing field reads as "not Blocking".
    case("a finding whose severity lost its colon REFUSES, it does not read as clean",
         _raises(lambda: parse_header(
             "```yaml\nround: 1\nfixes_nontrivial: false\nfindings:\n  - id: H1\n    severity High\n"
             "    aim: instrument\n    fix_induced: false\n```")), True)
    case("a finding with an out-of-set severity REFUSES",
         _raises(lambda: parse_header(
             "```yaml\nround: 1\nfixes_nontrivial: false\nfindings:\n  - {id: X, severity: Urgent, aim: instrument,"
             " fix_induced: false, component: c, disposition: fixed}\n```")), True)
    # ── backlog #661: the review-half vocabulary (BLOCKER/MAJOR/MINOR/INFO, any case) is READ, mapped onto
    # this scale, not refused. 39 of 239 subjects answered CANNOT RUN on that one value (measured 2026-12-03).
    _sev = lambda v: _try(lambda: parse_header(
        "```yaml\nround: 1\nfixes_nontrivial: false\nfindings:\n  - {id: X, severity: " + v + ", aim: instrument,"
        " fix_induced: false, component: c, disposition: filed}\n```")["findings"][0]["severity"])
    # an INDEPENDENT literal, not the code's own table — plus the identity rows, any case.
    for _raw, _want in (("Major", "High"), ("MAJOR", "High"), ("major", "High"), ("Minor", "Medium"),
                        ("MINOR", "Medium"), ("Info", "Low"), ("INFO", "Low"), ("Blocker", "Blocking"),
                        ("BLOCKER", "Blocking"), ("medium", "Medium"), ("low", "Low"), ("HIGH", "High"),
                        ("blocking", "Blocking"), ("High", "High"), ("Low", "Low")):
        case(f"#661 severity {_raw} is read as {_want}", _sev(_raw), _want)
    case("#661 a severity outside BOTH vocabularies still REFUSES (Nit)", _sev("Nit").startswith("RAISED"), True)
    case("#661 a Major left filed blocks convergence, as a High does",
         _try(lambda: round_blocker(parse_header(
             "```yaml\nround: 1\nfixes_nontrivial: false\nfindings:\n  - {id: X, severity: Major, aim: instrument,"
             " fix_induced: false, component: c, disposition: filed}\n```"), 1, 1) is not None), True)
    case("#661 ...and a Minor left filed does not",
         _try(lambda: round_blocker(parse_header(
             "```yaml\nround: 1\nfixes_nontrivial: false\nfindings:\n  - {id: X, severity: Minor, aim: instrument,"
             " fix_induced: false, component: c, disposition: filed}\n```"), 1, 1)), None)
    case("a finding with no component REFUSES — thrashing is judged per component",
         _raises(lambda: parse_header(
             "```yaml\nround: 1\nfixes_nontrivial: false\nfindings:\n  - {id: X, severity: Low, aim: instrument,"
             " fix_induced: false, disposition: fixed}\n```")), True)
    # r6 Medium (Codex): braces in ordinary gap prose are not a flow mapping.
    # ⚠ Wrapped in _try: under the mutation this RAISES, and an unwrapped raise kills the
    # suite and reports nothing — which is how that mutation first scored "0 cases red".
    case("braces in a halves GAP string are prose, not a finding",
         _try(lambda: len(parse_header(
             "```yaml\nround: 1\nfixes_nontrivial: false\nhalves:\n"
             '  claude: "GAP: connector returned {disabled}"\nfindings:\n```'
         )["findings"])), 0)
    # r2 Medium (Codex): a bullet inside a GAP block scalar is not a finding.
    case("a bullet inside a halves block scalar is not counted as a finding",
         len(parse_header(
             "```yaml\nround: 1\nfixes_nontrivial: false\nhalves:\n  claude: |\n    GAP: unavailable\n"
             "    - connector disabled\nfindings:\n  - {id: L1, severity: Low,"
             " aim: instrument, fix_induced: false, component: c, disposition: filed}\n```"
         )["findings"]), 1)

    # ── backlog #680 (2), r2 X1 (Codex): a SECOND `findings:` key, or a field named twice in one item, was
    # silently dropped — only the first key is read, and an item keeps its LAST value. `parse_round` reports
    # both, unjudged; check-merge-ready refuses them. `parse_header` strips both, so its output is unchanged.
    _dup = ("```yaml\nround: 4\nfixes_nontrivial: false\nfindings:\nfindings:\n  - {id: X, severity: Low, aim:"
            " instrument, fix_induced: true, component: c, disposition: fixed}\n```")
    case("#680 r2 X1: parse_round COUNTS every `findings:` key — a second one is reported, never dropped",
         _try(lambda: parse_round(_dup)["findings_keys"]), 2)
    case("#680 r2 X1: ...and one key counts one",
         _try(lambda: parse_round(_dup.replace("findings:\nfindings:", "findings:"))["findings_keys"]), 1)
    _df = ("```yaml\nround: 4\nfixes_nontrivial: false\nfindings:\n  - {id: X, severity: Low, aim: instrument,"
           " fix_induced: true, component: c, fix_induced: false, disposition: fixed}\n  - id: Y\n"
           "    component: d\n    component: e\n    severity: Low\n```")
    case("#680 r2 X1: parse_round names a field set twice in one item, flow and block alike",
         _try(lambda: parse_round(_df)["findings_dup_fields"]), ["component", "fix_induced"])
    case("#680 r2 X1: ...and parse_header's output carries neither new field",
         _try(lambda: sorted(parse_header(_dup.replace("findings:\nfindings:", "findings:")))),
         ["findings", "fixes_nontrivial", "round"])

    # ── backlog #680 (2), r3 C1/C2/C3: the SHAPE under the findings key, so check-merge-ready can require a
    # POSITIVE clean form instead of inferring "clean" from zero parsed items. Reported, never judged here.
    _hd = "```yaml\nround: 4\nfixes_nontrivial: false\n"
    _fi = "{id: X, severity: Low, aim: instrument, fix_induced: true, component: c, disposition: fixed}"
    case("#680 r3 C2: parse_round counts a key that NORMALISES to `findings` — spaced, double- and single-quoted",
         _try(lambda: parse_round(_hd + f"findings: []\nfindings :\n  - {_fi}\n\"findings\":\n'findings': []\n```")
              ["findings_keys"]), 4)
    case("#680 r3 C2: ...and the inline value is read after the ONE key, whatever its spelling",
         _try(lambda: parse_round(_hd + "\"findings\" : []  # none\n```")["findings_inline"]), "[]  # none")
    _sh = lambda b: _try(lambda: (lambda r: (r["findings_rest"], r["findings_dashes"], len(r["findings"])))(
        parse_round(_hd + b + "verdict: x\n```")))
    case("#680 r3 C1: an UNINDENTED `- ` item under a bare key is counted as a dash line, though not parsed",
         _sh(f"findings:\n- {_fi}\n"), (1, 1, 0))
    case("#680 r3 C1: `findings: []` with an indented item under it reports the line under it",
         _sh(f"findings: []\n  - {_fi}\n"), (1, 1, 0))
    case("#680 r3 C1: ...and `findings: []` then blank and comment lines reports nothing under it",
         _sh("findings: []\n\n# nothing\n  # still nothing\n"), (0, 0, 0))
    case("#680 r3 C1: an indented block item: two lines under the key, one dash, one parsed item",
         _sh("findings:\n  - id: X\n    fix_induced: true\n"), (2, 1, 1))
    case("#680 r3 C3: parse_round names every field spelling the items carry, raw",
         _try(lambda: parse_round(_hd + "findings:\n  - {id: X, \"fix_induced\": true, fix-induced: x}\n"
                                  "  - {<<: *b}\n```")["findings_fields"]),
         ['"fix_induced"', "<<", "fix-induced", "id"])

    # ── backlog #656: the subject was the BRANCH, so a slice-qualified subject read rounds=0.
    _names = ["hse-b-r1-coordinator.md", "hse-b-r2-coordinator.md", "other-r1-coordinator.md",
              "hse-rename-r1-coordinator.md", "notes.md"]
    _nt = lambda names: [(n, "") for n in names]       # header-less files: the NAME is all there is
    case("#656 recorded_subjects strips -rN-coordinator.md and skips other files",
         _try(lambda: recorded_subjects(_nt(_names))), ["hse-b", "hse-rename", "other"])
    case("#656 ...and names one subject once, however many rounds it has",
         _try(lambda: recorded_subjects(_nt(["a-r1-coordinator.md", "a-r12-coordinator.md", "a-r1-claude.md"]))),
         ["a"])
    case("#656 an explicit --subject is read as given",
         _try(lambda: resolve_subject("hse", ["hse-b", "other"], "other")[0]), "other")
    case("#656 a branch with rounds under its own name reads them",
         _try(lambda: resolve_subject("other", ["hse-b", "other"], None)), ("other", None))
    case("#656 a branch whose ONE subject is slice-qualified reads that slice, and says so",
         _try(lambda: (lambda r: (r[0], "hse-b" in (r[1] or "")))(resolve_subject("hse", ["hse-b", "other"], None))),
         ("hse-b", True))
    case("#656 ...with SEVERAL slices it refuses and names them, rather than merging their r1s",
         _try(lambda: resolve_subject("hse", ["hse-b", "hse-c", "other"], None)), "RAISED ValueError")
    case("#656 a branch's own rounds are read, and its slices are NAMED, not merged",
         _try(lambda: (lambda r: (r[0], "hse-b" in (r[1] or "")))(resolve_subject("hse", ["hse", "hse-b"], None))),
         ("hse", True))
    case("#656 a branch with nothing recorded reads its own name (rounds=0 is then TRUE)",
         _try(lambda: resolve_subject("new", ["hse-b"], None)), ("new", None))
    import tempfile
    with tempfile.TemporaryDirectory() as _td:
        _hdr = "```yaml\nround: {}\nfixes_nontrivial: false\nfindings: []\n```\n"
        for _fn, _n in (("hse-r1-coordinator.md", 1), ("hse-redesign-r1-coordinator.md", 1),
                        ("hse-redesign-r2-coordinator.md", 2)):
            (Path(_td) / _fn).write_text("# t\n" + _hdr.format(_n))
        case("#656 rounds_for reads ITS subject only — `hse` does not read `hse-redesign-rN`",
             _try(lambda: [r["source"] for r in rounds_for("hse", Path(_td))]), ["hse-r1-coordinator.md"])
        case("#656 ...and the longer subject still reads its own",
             _try(lambda: len(rounds_for("hse-redesign", Path(_td)))), 2)
    with tempfile.TemporaryDirectory() as _td2:
        for _n in (1, 2):
            (Path(_td2) / f"hse-r{_n}-coordinator.md").write_text("# t\n" + _hdr.format(_n))
        case("#656 ...and a directory holding only that subject's rounds reads all of them, in order",
             _try(lambda: [r["round"] for r in rounds_for("hse", Path(_td2))]), [1, 2])
    case("#656 a prefix that is not a dash boundary is not a slice (hse vs hsex-b)",
         _try(lambda: resolve_subject("hse", ["hsex-b"], None)), ("hse", None))

    # ── review-decision-661 r1 XH1: a round filed with a suffix (`<s>-rN-<suffix>-coordinator.md`) is its
    # subject's; the subject is greedy, so `u-r4-findings-r1` is `u-r4-findings`', never `u`'s.
    case("#661 r1 XH1 recorded_subjects reads a suffixed round as its subject's; P6: a header-less name that "
         "could be two subjects' is listed under BOTH (reading either refuses)",
         _try(lambda: recorded_subjects(_nt(["d-r4-coordinator.md", "d-r4-phase6-coordinator.md",
                                             "u-r4-findings-r1-coordinator.md"]))), ["d", "u", "u-r4-findings"])
    with tempfile.TemporaryDirectory() as _td3:
        for _fn, _n in (("d-r1-coordinator.md", 1), ("d-r1-phase6-coordinator.md", 2),
                        ("d-redesign-r1-coordinator.md", 1), ("u-r4-findings-r1-coordinator.md", 1),
                        ("x[1]-r1-coordinator.md", 1)):
            (Path(_td3) / _fn).write_text("# t\n" + _hdr.format(_n))
        case("#661 r1 XH1 rounds_for reads a phase-suffixed round as its subject's, ordered by the header",
             _try(lambda: [r["source"] for r in rounds_for("d", Path(_td3))]),
             ["d-r1-coordinator.md", "d-r1-phase6-coordinator.md"])
        case("#661 P6 a header-less `u-r4-findings-r1` could be u's round 4 or u-r4-findings' round 1: BOTH refuse",
             (_try(lambda: rounds_for("u", Path(_td3))), _try(lambda: rounds_for("u-r4-findings", Path(_td3)))),
             ("RAISED ValueError", "RAISED ValueError"))
        case("#661 P6 ...and that refused file does not make an unrelated subject refuse",
             _try(lambda: len(rounds_for("d-redesign", Path(_td3)))), 1)
        case("#661 r1 XM1 a subject holding glob metacharacters finds its rounds (x[1])",
             _try(lambda: len(rounds_for("x[1]", Path(_td3)))), 1)
        (Path(_td3) / "d-r2-phase6-coordinator.md").write_text("# no header\n")
        case("#661 r1 XH1 a suffixed round with no usable header REFUSES, not skipped",
             _try(lambda: rounds_for("d", Path(_td3))), "RAISED ValueError")
    with tempfile.TemporaryDirectory() as _td4:
        (Path(_td4) / "d-r1-coordinator.md").write_text("# t\n" + _hdr.format(1))
        (Path(_td4) / "d-r2-Phase6-coordinator.md").write_text("# t\n" + _hdr.format(2))
        case("#661 r1 XH1 a name claiming a round of `d` that does not parse REFUSES, not skipped",
             _try(lambda: rounds_for("d", Path(_td4))), "RAISED ValueError")
    # ── r1 XM2: a `/` branch reads the ONE file-name form with rounds; neither or both refuses.
    case("#661 r2 XH1 feat/x with rounds only under the last segment REFUSES, naming --subject x",
         _try(lambda: resolve_subject("feat/x", ["x", "other"], None)), "RAISED ValueError")
    def _msg(fn):
        try:
            fn()
        except ValueError as exc:
            return str(exc)
        return None
    case("#661 r2 XH1 ...feat/plan-586 does not read the unrelated plan-586; the refusal names --subject plan-586",
         _try(lambda: "--subject plan-586" in (_msg(lambda: resolve_subject(
             "feat/plan-586", ["plan-586", "plan-586-redesign"], None)) or "")), True)
    case("#661 r1 XM2 ci/x-y reads the dashed form when only it has rounds",
         _try(lambda: resolve_subject("ci/x-y", ["ci-x-y", "other"], None)[0]), "ci-x-y")
    case("#661 r1 XM2 a / branch with no rounds under either form REFUSES rather than answer rounds=0",
         _try(lambda: resolve_subject("feat/x", ["other"], None)), "RAISED ValueError")
    case("#661 r2 XH1 with rounds under BOTH forms the dashed one is read, and the segment is NAMED",
         _try(lambda: (lambda r: (r[0], "--subject x" in (r[1] or "")))(
             resolve_subject("feat/x", ["x", "feat-x"], None))), ("feat-x", True))
    # ── r2 XH2/XM1: the HEADER's `subject:` decides whose round a file is; the name only when it declares none.
    _hs = "```yaml\nsubject: {}\nround: {}\nfixes_nontrivial: false\nfindings: []\n```\n"
    with tempfile.TemporaryDirectory() as _td6:
        (Path(_td6) / "a-r1-coordinator.md").write_text("# t\n" + _hs.format("a", 1))
        (Path(_td6) / "a-r4-findings-r1-coordinator.md").write_text("# t\n" + _hs.format("a", 4))
        case("#661 r2 XH2 (a) `a-r4-findings-r1` whose header says `subject: a, round: 4` is a's round 4",
             _try(lambda: [r["round"] for r in rounds_for("a", Path(_td6))]), [1, 4])
        case("#661 r2 XH2 (a) ...and is NOT the longer subject's round 1",
             _try(lambda: rounds_for("a-r4-findings", Path(_td6))), [])
    with tempfile.TemporaryDirectory() as _td7:
        (Path(_td7) / "a-r1-coordinator.md").write_text("# t\n" + _hs.format("a", 1))
        (Path(_td7) / "a-r4-findings-r1-coordinator.md").write_text("# t\n" + _hs.format("a-r4-findings", 1))
        case("#661 r2 XH2 (b) the same name whose header says `subject: a-r4-findings` is that subject's only",
             (_try(lambda: [r["source"] for r in rounds_for("a", Path(_td7))]),
              _try(lambda: len(rounds_for("a-r4-findings", Path(_td7))))),
             (["a-r1-coordinator.md"], 1))
    with tempfile.TemporaryDirectory() as _td8:
        (Path(_td8) / "a-r1-coordinator.md").write_text("# t\n" + _hs.format("a", 1))
        (Path(_td8) / "a-r1-other-r2-Phase6-coordinator.md").write_text("# t\n" + _hs.format("a-r1-other", 2))
        case("#661 r2 XM1 (c) an unparseable name whose header names ANOTHER subject does not make `a` refuse",
             _try(lambda: [r["source"] for r in rounds_for("a", Path(_td8))]), ["a-r1-coordinator.md"])
        (Path(_td8) / "a-r2-Phase6-coordinator.md").write_text("# no header\n")
        case("#661 r2 XM1 (d) ...but an unparseable name with no header still REFUSES",
             _try(lambda: rounds_for("a", Path(_td8))), "RAISED ValueError")
    case("#661 r2 XH2 declared_subject reads a quoted subject, and None without a header or a subject",
         (_try(lambda: declared_subject("# t\n```yaml\nsubject: 'q-1'\nround: 1\n```")),
          _try(lambda: declared_subject("# no header\n")),
          _try(lambda: declared_subject("```yaml\nround: 1\n```"))), ("q-1", None, None))
    # ── Phase 6 (2026-12-03): ONE owner for "whose round is this file" — `round_owner`. A file is owned,
    # refused, or not a round file; it is never skipped. r3 H1 and its two variants, #804, #805.
    _open = ("```yaml\nsubject: {}\nround: 3\nfixes_nontrivial: false\nfindings:\n  - {{id: B1, severity: Blocking, "
             "aim: deliverable, fix_induced: false, component: c, disposition: filed}}\n```\n")
    def _h1(third):
        """rounds_for('a') and the decision over a-r1, a-r2 (clean) and `third` as a-r3; b-r1 beside them."""
        with tempfile.TemporaryDirectory() as _t:
            for _n in (1, 2):
                (Path(_t) / f"a-r{_n}-coordinator.md").write_text("# t\n" + _hs.format("a", _n))
            (Path(_t) / "b-r1-coordinator.md").write_text("# t\n" + _hs.format("b", 1))
            (Path(_t) / "a-r3-coordinator.md").write_text(third)
            def _dec():
                _rs = rounds_for("a", Path(_t))
                return [r["round"] for r in _rs], decide(_rs, "code", True)[0]
            return (_try(_dec), _msg(lambda: rounds_for("a", Path(_t))),
                    _try(lambda: rounds_for("a-prev", Path(_t))), _try(lambda: len(rounds_for("b", Path(_t)))))
    _h1a = _h1("# t\n" + _open.format("a-prev"))
    case("#661 r3 H1 `a-r3` whose header says `subject: a-prev` REFUSES for a — never [1, 2] and STOP",
         (_h1a[0], "a-r3-coordinator.md" in (_h1a[1] or "")), ("RAISED ValueError", True))
    case("#661 r3 H1 ...and refuses for the subject its header names too, so the round is nobody's silently",
         _h1a[2], "RAISED ValueError")
    case("#661 r3 H1 ...while a subject the file could not belong to still reads its own rounds",
         _h1a[3], 1)
    case("#661 r3 H1 (comment) `subject: a   # slice a` is a's round 3: the open Blocking is seen",
         _h1("# t\n" + _open.format("a   # slice a"))[0], ([1, 2, 3], "ROUND_OWED"))
    case("#661 r3 H1 (quoted block) a header-less `a-r3` whose later yaml block names `zz` REFUSES for a",
         _h1("# no header\n\nprose\n\n```yaml\nsubject: zz\nround: 9\n```\n")[0], "RAISED ValueError")
    def _unreadable():
        """r4 BLOCKER: a-r1 (clean) beside an invalid-UTF-8 `zz-r1`: a reads [1]; zz refuses NAMING the file."""
        with tempfile.TemporaryDirectory() as _t:
            (Path(_t) / "a-r1-coordinator.md").write_text("# t\n" + _hs.format("a", 1))
            (Path(_t) / "zz-r1-coordinator.md").write_bytes(b"# t\n\xff\xfe not utf-8\n")
            return (_try(lambda: [r["round"] for r in rounds_for("a", Path(_t))]),
                    "zz-r1-coordinator.md" in (_msg(lambda: rounds_for("zz", Path(_t))) or ""))
    _unr = _unreadable()
    case("#661 r4 BLOCKER an unreadable unrelated round file leaves a's read untouched",
         _unr[0], [1])
    case("#661 r4 BLOCKER ...and the read of the subject its name claims REFUSES naming the file",
         _unr[1], True)
    def _own(name, text=""):
        try:
            return round_owner(name, text)
        except RoundRefusal as exc:
            return ("REFUSED",) + tuple(sorted(exc.candidates))
    _hn = "```yaml\nround: {}\n```\n"
    # An INDEPENDENT literal of file shapes taken from docs/reviews/coordinator and the three rounds — the
    # expected owner is written out, never computed by the code under test.
    _shapes = [
        ("hse-slice-d-r4-coordinator.md", _hs.format("hse-slice-d", 4), ("hse-slice-d", 4)),
        ("dashboard-retire-spec-r4-phase6-coordinator.md", _hs.format("dashboard-retire-spec", 5),
         ("dashboard-retire-spec", 5)),
        ("plan-586-redesign-r2-coordinator.md", "# prose only, no header\n", ("plan-586-redesign", None)),
        ("plan-586-r3-coordinator.md", _hn.format(3), ("plan-586", 3)),
        ("x[1]-r1-coordinator.md", _hs.format("x[1]", 1), ("x[1]", 1)),
        ("a-r4-findings-r1-coordinator.md", _hs.format("a", 4), ("a", 4)),
        ("a-r4-findings-r1-coordinator.md", _hs.format("a-r4-findings", 1), ("a-r4-findings", 1)),
        ("a-r1-other-r2-Phase6-coordinator.md", _hs.format("a-r1-other", 2), ("a-r1-other", 2)),
        ("q-r2-coordinator.md", _hs.format("'q'", 2), ("q", 2)),
        ("586-slice1-phase6-coordinator.md", _hs.format("586-slice1", 1), None),
        ("142-wake-on-visit-r1-codex.md", "", None),
        ("architecture-review-2026-11-15-goal-wait-derive.md", "", None),
        ("a-r3-coordinator.md", _hs.format("a-prev", 3), ("REFUSED", "a", "a-prev")),
        ("a-r4-findings-r1-coordinator.md", _hn.format(1), ("REFUSED", "a", "a-r4-findings")),
        ("a-r1-r2-coordinator.md", "", ("REFUSED", "a", "a-r1")),
        ("a-r2-Phase6-coordinator.md", "# no header\n", ("REFUSED", "a")),
        ("a-r3-coordinator.md", _hs.format("a", 4), ("REFUSED", "a")),
    ]
    case("#661 P6 round_owner over a literal list of real file shapes: owner, refusal or not-a-round-file",
         [_try(lambda: _own(n, x)) for n, x, _w in _shapes], [w for _n, _x, w in _shapes])
    case("#661 P6 IDENTITY: where the name has one reading, a header that agrees changes nothing",
         [_try(lambda: round_owner(n, _hs.format(s, r))[0] == round_owner(n, "")[0] == s) for n, s, r in
          (("hse-slice-d-r4-coordinator.md", "hse-slice-d", 4), ("d-r4-phase6-coordinator.md", "d", 5),
           ("plan-586-redesign-r2-coordinator.md", "plan-586-redesign", 2))], [True, True, True])
    case("#661 P6 a name's round number and its header's must agree on an UNSUFFIXED name; a suffixed one is exempt",
         (_try(lambda: _own("a-r3-coordinator.md", _hs.format("a", 4))),
          _try(lambda: round_owner("a-r3-phase6-coordinator.md", _hs.format("a", 4)))),
         (("REFUSED", "a"), ("a", 4)))
    case("#661 P6 name_claims lists every subject a name could mean, and None for a file that is no round file",
         [_try(lambda: name_claims("a-r1-coordinator.md")),
          _try(lambda: name_claims("a-r4-findings-r1-coordinator.md"))] +
         [_try(lambda: name_claims(n)) for n in ("a-coordinator.md", "a-r1-claude.md", "-r1-coordinator.md")],
         [["a"], ["a", "a-r4-findings"], None, None, None])
    _mix = [("a-r1-coordinator.md", _hs.format("a", 1)), ("a-r3-coordinator.md", _hs.format("a-prev", 3)),
            ("b-r1-phase6-coordinator.md", ""), ("c-r1-r2-coordinator.md", ""), ("notes.md", "")]
    case("#661 P6 round_index places every round file in exactly one of owned / refused — none is dropped",
         _try(lambda: (lambda o, r: (o, sorted(x.name for x in r)))(*round_index(_mix))),
         ({"a": ["a-r1-coordinator.md"], "b": ["b-r1-phase6-coordinator.md"]},
          ["a-r3-coordinator.md", "c-r1-r2-coordinator.md"]))
    case("#661 r3 L2 (#805) a file whose header names the SHORTER subject is recorded under it, not as a slice",
         _try(lambda: (lambda s: (s, resolve_subject("a", s, None)))(
             recorded_subjects([("a-r4-findings-r1-coordinator.md", _hs.format("a", 4))]))),
         (["a"], ("a", None)))
    with tempfile.TemporaryDirectory() as _td9:
        (Path(_td9) / "x-y-r1-coordinator.md").write_text("# t\n" + _hs.format("q", 1))
        def _slice():
            _s = resolve_subject("x", recorded_subjects(read_round_files(Path(_td9))), None)[0]
            return _s, _try(lambda: rounds_for(_s, Path(_td9)))
        case("#661 r3 L1 (#804) branch x beside `x-y-r1` whose header says `subject: q`: the slice read REFUSES — "
             "the file is neither counted for x nor dropped",
             _try(_slice), ("x-y", "RAISED ValueError"))
    case("#661 P6 declared_subject ends an unquoted value at a ` # comment`, and keeps a `#` inside quotes",
         [_try(lambda: declared_subject("```yaml\nsubject: " + v + "\n```")) for v in
          ("a # c", "a\t# c", "'a #b'  # c", "a#b", "# only a comment", "\"\"")],
         ["a", "a", "a #b", "a#b", None, None])
    _real = REPO / "docs" / "reviews" / "coordinator"
    case("#661 P6 every real coordinator round file has an owner: 0 refusals (an absent directory reads as none)",
         _try(lambda: sorted(r.name for r in round_index(read_round_files(_real))[1]) if _real.is_dir() else []), [])
    # ── r1 CL3
    case("#661 r1 CL3 an empty --subject REFUSES", _try(lambda: resolve_subject("b", ["a"], "")),
         "RAISED ValueError")
    case("#661 r1 CL3 a --subject with no rounds recorded SAYS so",
         _try(lambda: "no rounds" in (resolve_subject("b", ["a"], "zz")[1] or "")), True)
    # ── r1 CL2: `main()` itself reads the RESOLVED subject — driven, with git and the tree gate stubbed.
    import contextlib, io, types
    with tempfile.TemporaryDirectory() as _td5:
        _cd = Path(_td5) / "docs" / "reviews" / "coordinator"
        _cd.mkdir(parents=True)
        (_cd / "hse-b-r1-coordinator.md").write_text("# t\n" + _hdr.format(1))
        _g = globals()
        _saved = {k: _g[k] for k in ("REPO", "_git", "subprocess", "_repo_is_prose", "_review_recorded")}
        _crr924 = _review_recorded()                   # the real one, before REPO moves
        _g.update(REPO=Path(_td5), _git=lambda *a: "hse" if a[0] == "rev-parse" else "",
                  _repo_is_prose=lambda: (lambda p: False), _review_recorded=lambda: _crr924,
                  subprocess=types.SimpleNamespace(
                      CalledProcessError=_saved["subprocess"].CalledProcessError,
                      run=lambda *a, **k: types.SimpleNamespace(returncode=0, stdout="", stderr="")))
        _buf, _buf2, _buf3 = io.StringIO(), io.StringIO(), io.StringIO()
        # backlog #924: subject `rc` thrashed in r1 and r2; r3 answers a flagged line at r2's own commit, so it is an
        # empty re-check. The git is a stand-in in which every commit exists; it records which base it is asked about.
        _asked924 = []
        _real_git924, _crr924._git = _crr924._git, lambda *a: (_asked924.append(a), types.SimpleNamespace(
            returncode=0, stdout="false\n" if a[0] == "rev-parse" else "", stderr=""))[1]
        (_cd.parent / "verdicts").mkdir()
        for _n, _disp in ((1, "refuted"), (2, "refuted"), (3, None)):
            (_cd / f"rc-r{_n}-coordinator.md").write_text(
                f"# t\n```yaml\nsubject: rc\nround: {_n}\nfixes_nontrivial: false\nfindings:" + (
                    f"\n  - {{id: A, severity: Low, aim: instrument, fix_induced: true, component: c, "
                    f"disposition: {_disp}}}" if _disp else " []") + "\n```\n")
            (_cd.parent / "verdicts" / f"rc-r{_n}-codex.verdict.json").write_text(json.dumps(
                {"gate_ran": True, "head": "a" * 40, "dirty": {}, "loosening_answers": {"0f": "x"} if _n == 3 else {}}))
            (_cd / f"mv-r{_n}-coordinator.md").write_text(
                f"# t\n```yaml\nsubject: mv\nround: {_n}\nfixes_nontrivial: false\nfindings: []\n```\n")
            (_cd.parent / "verdicts" / f"mv-r{_n}-codex.verdict.json").write_text(json.dumps(
                {"gate_ran": True, "head": f"{_n}" * 40, "dirty": {}}))
        try:
            with contextlib.redirect_stdout(_buf):
                _rc = _try(lambda: main([]))
            with contextlib.redirect_stdout(_buf2):
                _try(lambda: main(["--subject", "zz"]))
            with contextlib.redirect_stdout(_buf3):
                _rc3 = _try(lambda: main(["--subject", "rc"]))
            _asked924.clear()
            with contextlib.redirect_stdout(io.StringIO()):
                for _b924 in ("one", "two"):
                    _try(lambda: main(["--subject", "mv", "--base", _b924]))
        finally:
            _g.update(_saved)
            _crr924._git = _real_git924
        _out, _out2 = _buf.getvalue(), _buf2.getvalue()
        case("#661 r1 CL2 main() reads the slice the branch resolves to, not the branch",
             ("subject=hse-b" in _out, "rounds=1" in _out, isinstance(_rc, int)), (True, True, True))
        case("#661 r1 CL3 main() given a --subject with no rounds reads it, and prints the zero-rounds note",
             ("subject=zz" in _out2, "rounds=0" in _out2, "no rounds are recorded as 'zz'" in _out2),
             (True, True, True))

        case("⭐ #924 main() decides on the MARKED rounds: the empty re-check r3 is counted as none, and hides nothing",
             (_buf3.getvalue().split(" ")[0], "rounds=3  bug_hunts=2" in _buf3.getvalue(),
              "r3: 0 finding(s) [none]  re-check: " in _buf3.getvalue(), _rc3), ("ARCHITECTURE_REVIEW", True, True, 1))
        case("#924 r1 CL1-L2 main() asks for the kinds against the --base it was given",
             sorted({a[1] for a in _asked924 if a[0] == "merge-base" and "--is-ancestor" not in a}), ["one", "two"])

    # ── backlog #924: a re-check of changed code is not a bug hunt, and `round_kind` decides which is which.
    # Driven over a REAL repository: a branch, its rounds' headers and verdicts, and what moved between them.
    def _f924(disp="fixed", sev="Medium", aim="instrument", induced=False, comp="c"):
        return {"id": "X", "severity": sev, "aim": aim, "fix_induced": induced, "component": comp,
                "disposition": disp}
    def _h924(n, *findings, nontrivial=False, inline=None):
        items = "".join("  - {" + ", ".join(f"{k}: {str(v).lower() if isinstance(v, bool) else v}"
                                            for k, v in f.items()) + "}\n" for f in findings)
        return (f"# t\n```yaml\nsubject: s\nround: {n}\nfixes_nontrivial: {str(nontrivial).lower()}\n"
                f"findings:{' ' + inline if inline else '' if findings else ' []'}\n{items}```\n")
    # ONE repository, written by one `git fast-import`: every world is a branch of it, named for what changed after
    # round 1. The suite runs once per mutation, so it may not start a process it does not need.
    _tpl924 = tempfile.TemporaryDirectory()
    _troot = Path(_tpl924.name)
    _raw924 = lambda *a, **k: subprocess.run(["git", "-C", str(_troot), *a], capture_output=True, **k)
    _num = lambda c, n: "".join(f"{c}{i}\n" for i in range(n)).encode()
    _a0, _master_m, _master_a = _num("a", 40), b"m\n" + _num("n", 80), _num("a", 40) + _num("z", 120)
    _a1 = b"branch\n" + _a0
    _edited = b"new\n" * 3 + _a1[:-len(b"a38\na39\n")]           # 3 lines added, 2 removed
    # (name, parents, {path: bytes, or (mode, bytes), or None for a removal}). Master moves twice: m.py, then a.py.
    _worlds = [("base", [], {"a.py": _a0, "m.py": b"m\n", "k.py": b"k\n"}),
               ("s", ["base"], {"a.py": _a1, "b.py": _num("b", 70)}),
               ("mm", ["base"], {"m.py": _master_m}), ("ma", ["mm"], {"a.py": _master_a}),
               ("merged-m", ["s", "mm"], {"m.py": _master_m}),
               ("merged", ["s", "ma"], {"m.py": _master_m, "a.py": b"branch\n" + _master_a}),
               ("edited", ["s"], {"a.py": _edited}),
               ("rewritten", ["base"], {"a.py": _edited, "b.py": _num("b", 70)}),
               ("binary", ["s"], {"a.py": b"\0\1"}), ("mode", ["s"], {"a.py": ("100755", _a1)}),
               ("removed", ["s"], {"a.py": _edited, "b.py": None}),
               ("renamed", ["s"], {"b.py": None, "c.py": _num("b", 70)}),
               # a chain of 30-line commits, one that takes the first back, and one line after the merge of master
               ("p1", ["s"], {"p.py": _num("p", 30)}), ("p2", ["p1"], {"p.py": _num("p", 60)}),
               ("p3", ["p2"], {"p.py": _num("p", 90)}), ("back", ["p1"], {"p.py": None}),
               ("merged-e", ["merged"], {"e.py": b"e\n"}),
               # r3 CL3-M1: a merge of master that keeps the branch's own m.py, so master's 80 lines are dropped
               ("reverted", ["s", "ma"], {"m.py": b"m\n", "a.py": b"branch\n" + _master_a}),
               # a branch that removed a file of master's before the round, then added one line
               ("sk", ["s"], {"k.py": None}), ("sk-e", ["sk"], {"e.py": b"e\n"}),
               ("sk-merged", ["sk-e", "ma"], {"m.py": _master_m, "a.py": b"branch\n" + _master_a})]
    _mark, _stream = {w[0]: f":{i}" for i, w in enumerate(_worlds, 1)}, []
    for _wn, _ps, _fs in _worlds:
        _stream.append(f"commit refs/heads/{_wn}\nmark {_mark[_wn]}\ncommitter t <t@t> 0 +0000\ndata 0\n".encode())
        _stream += [f"{k} {_mark[q]}\n".encode() for k, q in zip(("from", "merge"), _ps)]
        for _fp, _fc in _fs.items():
            _fm, _fb = _fc if isinstance(_fc, tuple) else ("100644", _fc)
            _stream.append(f"D {_fp}\n".encode() if _fb is None else
                           f"M {_fm} inline {_fp}\ndata {len(_fb)}\n".encode() + _fb + b"\n")
    _raw924("init", "-q", "--bare", "--template=")
    _raw924("fast-import", "--quiet", input=b"".join(_stream) + b"reset refs/remotes/origin/master\nfrom "
            + _mark["ma"].encode() + b"\n\n")
    _sha = dict(l.split() for l in _raw924("for-each-ref", "--format=%(refname:short) %(objectname)", "refs/heads",
                                           text=True).stdout.splitlines())
    def _once924(run):
        """`run`, asking git each distinct question once. No commit here ever changes, so an answer cannot either.
        Only git is remembered: every line under test still runs, for every case, and a mutant that asks git
        something else is a different question."""
        seen = {}
        return lambda *a: seen[a] if a in seen else seen.setdefault(a, run(*a))
    _git924 = _once924(lambda *a: _raw924(*a, text=True))
    try:
        _crr924 = _review_recorded()
    except Exception:                                  # the cases below then go red by name, not by a traceback
        import types
        _crr924 = types.SimpleNamespace(_isolated_git=lambda git: contextlib.nullcontext(None))
    _real_iso = _crr924._isolated_git
    _iso_cm = _real_iso(_git924)                       # one isolated repository for the suite, not one per question
    _iso924 = _iso_cm.__enter__()
    _iso924 = _iso924 and _once924(_iso924)
    _crr924._isolated_git = lambda git: contextlib.nullcontext(_iso924)
    _facts924 = lambda w, base="origin/master": _try(
        lambda: _moved_and_lines(_crr924, _git924, base, _sha["s"], _sha[w]))
    def _w924(prev, world, *, answers=None, dirty=None, drop=(), extra=None, gate=True,
              query=lambda *a: subject_kinds(*a)[2]):
        """The kind of round 2, after round 1 recorded as `prev` and the branch moved from `s` to `world`.
        `query` is what is asked of the record, given (subject, paths, read, git)."""
        h1, h2 = _sha.get("s"), _sha.get(world)
        v = lambda h, **k: json.dumps({"gate_ran": True, "head": h, "dirty": {}, **k})
        files = {"docs/reviews/coordinator/s-r1-coordinator.md": prev,
                 "docs/reviews/coordinator/s-r2-coordinator.md": _h924(2),
                 "docs/reviews/verdicts/s-r1-codex.verdict.json": v(h1),
                 "docs/reviews/verdicts/s-r2-claude.verdict.json":
                     v(h2, loosening_answers=answers or {}, **({"dirty": dirty} if dirty else {}),
                       **({} if gate else {"gate_ran": False}))}
        files.update(extra(h1, h2, v) if extra else {})
        files = {p: t for p, t in files.items() if p not in drop}
        return _try(lambda: query("s", list(files), files.__getitem__, _git924))
    _k924 = lambda *a, **k: (lambda r: r[0] if isinstance(r, tuple) else r)(_w924(*a, **k))
    case("#924 a round after a FOLD is a bug hunt: the previous round has a `fixed` finding",
         (_k924(_h924(1, _f924("fixed")), "edited"), _k924(_h924(1, _f924("fixed")), "merged")), ("hunt", "hunt"))
    case("#924 ...and so is one after `fixes_nontrivial: true` with no `fixed` finding",
         _k924(_h924(1, nontrivial=True), "edited"), "hunt")
    case("#924 a round after a clean round and a CLEAN MERGE of 200 master lines is a re-check",
         _k924(_h924(1), "merged"), "recheck")
    case("#924 what master explains is asked of `base`: against a base without those 200 lines, the merge is a hunt",
         [_k924(_h924(1), "merged", query=lambda s, ps, rd, g: subject_kinds(s, ps, rd, g, base=b)[2])
          for b in ("origin/master", f"{_sha.get('s')}~1")], ["recheck", "hunt"])
    case("#924 the size limit: 60 changed lines master does not explain pass, 61 are new logic",
         [_try(lambda: round_kind([{"round": 1, "fixes_nontrivial": False, "findings": []}],
                                  lambda: {"moved": True, "answers": False, "found": False, "lines": n})[0])
          for n in (60, 61)],
         ["recheck", "hunt"])
    case("#924 ...and what git counts: 3 lines added and 2 removed are 5; a merge of master is 0, on a branch file or not",
         [_facts924(w) for w in ("edited", "merged", "merged-m", "removed")],
         [(True, 5), (True, 0), (False, 0), (True, 75)])
    case("#924 r1 CL1-L2 a RENAME is a removal and an addition: both names are counted",
         _facts924("renamed"), (True, 140))
    case("⭐ #924 r3 CL3-M1 a merge of master that KEEPS the branch's old m.py drops master's 80 lines: a hunt",
         (_facts924("reverted"), _k924(_h924(1), "reverted")), ((True, 80), "hunt"))
    case("#924 r3 CL3-M1 ...while a clean merge of master, then one line of the branch's own, counts that one line",
         (_facts924("merged-e"), _k924(_h924(1), "merged-e")), ((True, 1), "recheck"))
    case("#924 r3 CL3-M1 ...and a file the branch removed BEFORE the round is no line, merged with master or not",
         [_try(lambda: _moved_and_lines(_crr924, _git924, "origin/master", _sha["sk"], _sha[w]))
          for w in ("sk-e", "sk-merged")], [(True, 1), (True, 1)])
    case("#924 ...and after a finding left unfixed the limit is 0: one line is a hunt, none is a re-check",
         [_try(lambda: round_kind([{"round": 1, "fixes_nontrivial": False, "findings": [_f924("filed")]}],
                                  lambda: {"moved": True, "answers": True, "found": False, "lines": n})[0])
          for n in (0, 1)],
         ["recheck", "hunt"])
    case("#924 a finding FILED and then fixed anyway counts: any unexplained line after a filed finding is a hunt",
         _k924(_h924(1, _f924("filed")), "edited"), "hunt")
    case("#924 ...as does one after a `declined` finding, while a `refuted` one leaves nothing to fix",
         (_k924(_h924(1, _f924("declined")), "edited"), _k924(_h924(1, _f924("refuted")), "edited")),
         ("hunt", "recheck"))
    case("#924 ...but a clean merge after a filed finding is still a re-check",
         _k924(_h924(1, _f924("filed")), "merged"), "recheck")
    case("#924 an UNREADABLE previous record is undecidable: an unknown disposition, no header, no document",
         (_k924(_h924(1, _f924("deferred")), "edited"), _k924("# prose\n", "edited"),
          _k924(_h924(1), "edited", drop=("docs/reviews/coordinator/s-r1-coordinator.md",))),
         ("undecidable",) * 3)
    case("#924 an inline `findings: [X1]` is read by nobody, so it is never a clean round",
         _k924(_h924(1, inline="[X1]"), "edited"), "undecidable")
    case("#924 two documents for the previous round are undecidable",
         _k924(_h924(1), "edited",
               extra=lambda a, b, v: {"docs/reviews/coordinator/s-r1-b-coordinator.md": _h924(1)}), "undecidable")
    case("#924 no branch file moved: a hunt, unless this round answers flagged lines",
         (_k924(_h924(1), "merged-m"),
          _k924(_h924(1), "s"),
          _k924(_h924(1), "s", answers={"0f": "not a loosening"})), ("hunt", "hunt", "recheck"))
    case("#924 a missing verdict on either side, or one whose gate did not run, is undecidable",
         (_k924(_h924(1), "edited", drop=("docs/reviews/verdicts/s-r1-codex.verdict.json",)),
          _k924(_h924(1), "edited", drop=("docs/reviews/verdicts/s-r2-claude.verdict.json",)),
          _k924(_h924(1), "edited", gate=False)), ("undecidable",) * 3)
    case("#924 an uncommitted guarded file makes the reviewed state unknown: undecidable; uncommitted prose does not",
         (_k924(_h924(1), "edited", dirty={"lib/x.ts": "100644 " + "0" * 40}),
          _k924(_h924(1), "edited", dirty={"docs/x.md": "100644 " + "0" * 40})), ("undecidable", "recheck"))
    case("#924 a rewritten branch (the previous reviewed commit is not an ancestor) is undecidable",
         _k924(_h924(1), "rewritten"), "undecidable")
    case("#924 a binary change and a mode-only change have no line count: undecidable",
         (_k924(_h924(1), "binary"), _k924(_h924(1), "mode")), ("undecidable", "undecidable"))
    case("#924 a branch file REMOVED again is counted, though it has left the branch's diff",
         _k924(_h924(1), "removed"), "hunt")
    case("#924 EVERY pair of reviewed commits must pass: one half whose commit is gone makes it undecidable",
         _k924(_h924(1), "edited",
               extra=lambda a, b, v: {"docs/reviews/verdicts/s-r1-claude.verdict.json": v("0" * 40)}), "undecidable")
    case("#924 round 1 is always a hunt, and the reason is said",
         _try(lambda: subject_kinds("s", ["docs/reviews/coordinator/s-r1-coordinator.md"],
                                    lambda p: _h924(1), git=None)), {1: ("hunt", "round 1")})
    _sx = (["docs/reviews/verdicts/s-x-r2-codex.verdict.json", "docs/reviews/coordinator/s-x-r1-coordinator.md"],
           lambda p: _h924(1).replace("subject: s", "subject: s-x"))
    case("#924 another subject's files are not read: `s-x` is not `s`",
         (_try(lambda: subject_kinds("s", *_sx)), _try(lambda: sorted(subject_kinds("s-x", *_sx)))), ({}, [1, 2]))

    case("#924 a document whose round number is unknown makes every later round undecidable, and raises nothing",
         _k924(_h924(1), "edited", extra=lambda a, b, v: {
             "docs/reviews/coordinator/s-r1x-coordinator.md": _h924(1).replace("round: 1\n", "")}), "undecidable")
    case("#924 r1 CL1-L2 ...and so does one that cannot be placed (its name and its header disagree on the round)",
         _k924(_h924(1), "edited", extra=lambda a, b, v: {
             "docs/reviews/coordinator/s-r7-coordinator.md": _h924(5)}), "undecidable")

    # Round 1's review: everything is measured from the LAST BUG HUNT, so re-checks cannot be chained.
    def _q924(*rs, git=_git924):
        """The kinds of rounds 1..N, each `(header, the worlds its halves reviewed, the flagged lines each answered)`.
        A world that is not in the repository is a commit that does not exist."""
        files = {}
        for n, (head, worlds, *ans) in enumerate(rs, 1):
            files[f"docs/reviews/coordinator/s-r{n}-coordinator.md"] = head
            for half, w, a in zip(("codex", "claude"), worlds.split(), [*ans, "", ""]):
                files[f"docs/reviews/verdicts/s-r{n}-{half}.verdict.json"] = json.dumps(
                    {"gate_ran": True, "head": _sha.get(w, "0" * 40), "dirty": {},
                     "loosening_answers": {i: "x" for i in a.split()}})
        return _try(lambda: " ".join(k for k, _w in subject_kinds("s", list(files), files.__getitem__, git).values()))
    case("⭐ #924 r1 X1-H2 the 60 lines are ONE allowance since the last bug hunt: 30, 60, then 90 is a hunt",
         _q924((_h924(1), "s"), (_h924(2), "p1"), (_h924(3), "p2"), (_h924(4), "p3")), "hunt recheck recheck hunt")
    case("#924 r1 CL1-M2 an empty re-check does not restore it: a finding the last hunt left unfixed still allows 0",
         [_q924((_h924(1, *f), "s"), (_h924(2), "merged"), (_h924(3), "merged-e"))
          for f in ([_f924("filed")], [])], ["hunt recheck hunt", "hunt recheck recheck"])
    case("#924 r1 CL1-L2 one round's halves on different commits: the LARGER change decides, whichever half saw it",
         [_q924((_h924(1), "s"), (_h924(2), w)) for w in ("p1 p3", "p3 p1", "p1 p2")],
         ["hunt hunt", "hunt hunt", "hunt recheck"])
    case("#924 r1 CL1-L2 ...one half that saw the branch move is enough, and so is one that answered a flagged line",
         [_q924((_h924(1), "s"), (_h924(2), *w)) for w in (("s p1",), ("s s", "0f", ""), ("s s", "", "0f"), ("s s",))],
         ["hunt recheck"] * 3 + ["hunt hunt"])
    case("#924 a round on the tree the PREVIOUS round saw, or on the one the last hunt saw, has nothing to re-check",
         [_q924((_h924(1), "s"), (_h924(2), "p1"), (_h924(3), w)) for w in ("p1", "back", "p2")],
         ["hunt recheck hunt", "hunt recheck hunt", "hunt recheck recheck"])
    case("⭐ #924 r1 X1-H1 two equal commits that do not EXIST prove nothing, flagged lines answered or not",
         [_q924((_h924(1), w), (_h924(2), w, "0f")) for w in ("gone", "s")], ["hunt undecidable", "hunt recheck"])
    case("⭐ #924 r1 CL1-M3 a flagged line counts once: an id that ANY earlier round answered proves nothing",
         [_q924((_h924(1), "s", "0a"), (_h924(2), "s", "0b"), (_h924(3), "s", a)) for a in ("0a", "0b", "0a 0c")],
         ["hunt recheck hunt", "hunt recheck hunt", "hunt recheck recheck"])
    case("#924 r1 CL1-M3 a round that records a FINDING on a tree that did not move is a hunt",
         [_q924((_h924(1), "s"), (_h924(2, _f924("filed")), w, "0f")) for w in ("s", "p1")],
         ["hunt hunt", "hunt recheck"])
    case("⭐ #924 r1 CL1-M4 after an undecidable round nothing can be measured, until a fold makes the next a hunt",
         _q924((_h924(1), "s"), (_h924(2), "gone"), (_h924(3), "p1"), (_h924(4, _f924()), "p2"), (_h924(5), "p3")),
         "hunt undecidable undecidable undecidable hunt")
    case("#924 a fold that a document STATES is a fold, though its findings cannot all be read",
         [_q924((_h924(1, inline="[X1]", nontrivial=t), "s"), (_h924(2), "p1")) for t in (True, False)],
         ["hunt hunt", "hunt undecidable"])
    case("#924 r1 CL1-M4 a SHALLOW clone has no history to measure in: undecidable, but a fold is still a fold",
         [_q924((_h924(1, *f), "s"), (_h924(2), "p3"), git=lambda *a: subprocess.CompletedProcess(a, 0, "true\n", "")
                if a == ("rev-parse", "--is-shallow-repository") else _git924(*a)) for f in ([], [_f924()])],
         ["hunt undecidable", "hunt hunt"])

    def _r924(n, *findings, nontrivial=False, recheck=False, unknown=False):
        return {"round": n, "findings": list(findings), "fixes_nontrivial": nontrivial,
                **({"recheck": True} if recheck else {}), **({"undecidable": True} if unknown else {})}
    _d924 = lambda rs, tree=True: _try(lambda: decide(rs, "full-loop", tree)[0])
    _ind = _f924(induced=True)
    case("#924 an EMPTY re-check between two rounds does not hide thrashing",
         _d924([_r924(1), _r924(2, _ind), _r924(3, recheck=True), _r924(4, _ind)]), "ARCHITECTURE_REVIEW")
    case("#924 ...nor does one AFTER them", _d924([_r924(1, _ind), _r924(2, _ind), _r924(3, recheck=True)]),
         "ARCHITECTURE_REVIEW")
    case("#924 ...while an empty BUG HUNT still ends it",
         _d924([_r924(1, _ind), _r924(2, _ind), _r924(3)]), "STOP")
    case("#924 a re-check that itself carries a fix-induced finding takes part in thrashing",
         _d924([_r924(1), _r924(2, _ind), _r924(3, _ind, recheck=True)]), "ARCHITECTURE_REVIEW")
    case("#924 the thrashing reason names the two rounds that thrashed, not the last two recorded",
         _try(lambda: decide([_r924(1, _ind), _r924(2, _ind), _r924(3, recheck=True)], "full-loop", True)[1]),
         "thrashing: 'c' carried fix-induced findings in r1 and r2")
    _fh, _fb = _f924("filed", "High"), _f924("filed", "Blocking", "deliverable")
    case("#924 `filed` at the 3rd bug hunt is OPEN, at the 4th ANSWERED, whatever the round's number",
         [round_blocker(_r924(n, _fh), h, 4) is None for n, h in ((3, 3), (9, 3), (4, 4), (9, 4))],
         [False, False, True, True])
    case("#924 a deliverable-aimed Medium follows the same rule",
         [round_blocker(_r924(n, _f924("filed", aim="deliverable")), n, n) is None for n in (3, 4)], [False, True])
    case("#924 a BLOCKER that is only filed is never answered, at any bug hunt",
         [round_blocker(_r924(n, _fb), n, n) is None for n in (3, 4, 5, 9)], [False] * 4)
    _filed_after = lambda *rs: (lambda d: (d[0], "still open (disposition 'filed')" in d[1]))(
        _try(lambda: decide(list(rs), "full-loop", True)))
    case("⭐ #924 `filed` answers by BUG HUNTS, not by round number: filed at r4 after 3 hunts + 1 re-check is OPEN, "
         "after 4 hunts ANSWERED",
         (_filed_after(_r924(1), _r924(2), _r924(3, recheck=True), _r924(4, _fh)),
          _filed_after(_r924(1), _r924(2), _r924(3), _r924(4, _fh))), (("ROUND_OWED", True), ("STOP", False)))
    case("#924 ...a RE-CHECK that files counts the hunts before it: 3 leave the finding open, 4 answer it",
         (_filed_after(_r924(1), _r924(2), _r924(3), _r924(4, _fh, recheck=True)),
          _filed_after(_r924(1), _r924(2), _r924(3), _r924(4), _r924(5, _fh, recheck=True))),
         (("ROUND_OWED", True), ("STOP", False)))
    case("#924 ...and later hunts do not answer it after the fact: what counts is the hunts when it was filed",
         ([w is None for w in round_blockers([_r924(1), _r924(2), _r924(3, recheck=True), _r924(4, _fh), _r924(5, _fh)])],
          [w is None for w in round_blockers([_r924(1), _r924(2), _r924(3, _fh), _r924(4, _fh)])]),
         ([True, True, True, False, True], [True, True, False, True]))
    case("#924 re-checks cannot outwait an open finding: the last bug hunt is always in the window",
         _d924([_r924(1), _r924(2, _fh), _r924(3, recheck=True), _r924(4, recheck=True)]), "ROUND_OWED")
    case("#924 a clean re-check after a clean hunt still completes two clean rounds",
         _d924([_r924(1, nontrivial=True), _r924(2), _r924(3, recheck=True)]), "STOP")
    _nt = lambda n, *f: _r924(n, *f, nontrivial=True)
    case("#924 the cap: after 3 bug hunts a 4th is owed; after 4 none is, unless the 4th has a BLOCKER",
         (_d924([_nt(1), _nt(2), _nt(3)], False), _d924([_nt(1), _nt(2), _nt(3), _r924(4)], False),
          _d924([_nt(1), _nt(2), _nt(3), _r924(4)], True),
          _d924([_nt(1), _nt(2), _nt(3), _nt(4, _f924("fixed", "Blocking"))], False)),
         ("ROUND_OWED", "TREE", "STOP", "ROUND_OWED"))
    case("#924 the cap counts BUG HUNTS: three hunts and a re-check still owe the 4th hunt",
         (_d924([_nt(1), _nt(2), _nt(3), _r924(4, recheck=True)], False),
          _d924([_nt(1), _nt(2), _r924(3, recheck=True), _nt(4), _r924(5)], False)), ("ROUND_OWED", "TREE"))
    case("#924 a BLOCKER found in a RE-CHECK follows the BLOCKER rule: the round after its fold is owed",
         _d924([_nt(1), _nt(2), _nt(3), _r924(4), _r924(5, _f924("fixed", "Blocking"), recheck=True)], False),
         "ROUND_OWED")
    _five = [_nt(1), _nt(2), _nt(3), _nt(4, _f924("fixed", "Blocking"))]
    case("#924 after 5 bug hunts no round is ever owed, and a BLOCKER then HOLDS for the human",
         (_d924(_five + [_r924(5)], False), _d924(_five + [_r924(5, _fb)]),
          _d924(_five + [_r924(5, _f924("fixed", "Blocking"))]),
          _d924(_five + [_r924(5), _r924(6, _fb, recheck=True)]),
          _d924(_five + [_r924(5, _f924("refuted", "Blocking"))])), ("TREE", "HOLD", "HOLD", "HOLD", "STOP"))
    case("#924 an open finding at the cap HOLDS: never STOP, and never another bug hunt",
         _d924([_nt(1), _nt(2), _r924(3, _fh), _r924(4)]), "HOLD")
    case("#924 ...and an EARLIER round's open finding holds it too, outside the last two rounds",
         _d924([_nt(1), _nt(2, _fh), _nt(3), _nt(4)]), "HOLD")
    # Round 1's review: the undecidable kind, and what `filed` and a last fix mean at the cap.
    _u924 = lambda n, *f, **k: _r924(n, *f, unknown=True, **k)
    case("⭐ #924 r1 CL1-M4 an undecidable round never helps `filed` to answer: the same record, as a hunt and as unknown",
         [_d924([_r924(1, _f924("fixed", "High"), nontrivial=True), _r924(2), *r]) for r in (
             [_r924(3, recheck=True), _r924(4, _fh)], [_u924(3), _u924(4, _fh)], [_r924(3), _r924(4, _fh)])],
         ["ROUND_OWED", "HOLD", "STOP"])
    case("#924 r1 CL1-M4 ...it uses up the cap and never gives the cap's pass: r4 a re-check, undecidable, a hunt",
         [_d924([_nt(1), _nt(2), _nt(3), r]) for r in (_r924(4, recheck=True), _u924(4), _r924(4))],
         ["ROUND_OWED", "HOLD", "STOP"])
    case("#924 r1 CL1-M4 ...a BLOCKER in the 5th round that may be a hunt HOLDS",
         [_d924([_nt(1), _nt(2), r, _nt(4), _r924(5, _f924("fixed", "Blocking"))])
          for r in (_r924(3, recheck=True), _u924(3), _r924(3))], ["ROUND_OWED", "HOLD", "HOLD"])
    case("#924 r1 CL1-M4 ...it cannot outwait an open finding, and an empty one does not hide thrashing",
         (_d924([_r924(1), _r924(2, _fh), _u924(3), _u924(4)]),
          _d924([_r924(1, _ind), _r924(2, _ind), _u924(3)])), ("HOLD", "ARCHITECTURE_REVIEW"))
    _fm = _f924("filed", "Medium", "deliverable")
    case("⭐ #924 r1 CL1-M5 at the cap `filed` answers a Medium or Low of ANY round, never an earlier High",
         [_d924([_nt(1), _nt(2), _nt(3, f), _r924(4)]) for f in (_fm, {**_fm, "severity": "Low"}, _fh)],
         ["STOP", "STOP", "HOLD"])
    case("#924 r1 CL1-M5 ...only once 4 rounds are KNOWN hunts",
         [_d924([_nt(1), _nt(2), _r924(3, _fm), r]) for r in (_r924(4, recheck=True), _u924(4))], ["ROUND_OWED", "HOLD"])
    case("⭐ #924 r1 X1-H3 a Blocking FILED and never closed is never outwaited: r1 files it, then clean rounds",
         [_d924([_r924(1, _fb), *(_r924(n) for n in range(2, m))]) for m in (4, 5, 7)], ["ROUND_OWED", "HOLD", "HOLD"])
    _cl = lambda **k: _d924([_r924(1, _fb), _r924(2, {**_fb, "disposition": "fixed", **k}), _r924(3), _r924(4)])
    case("#924 r1 X1-H3 ...a later round closes it by recording the SAME finding as answered: id, component, severity",
         (_cl(), _cl(disposition="refuted"), _cl(disposition="filed"), _cl(id="Y"), _cl(component="d"), _cl(severity="Low")),
         ("STOP", "STOP", "HOLD", "HOLD", "HOLD", "HOLD"))
    case("#924 r1 X1-H3 ...and an EARLIER answer closes nothing",
         _d924([_r924(1, {**_fb, "disposition": "fixed"}), _r924(2, _fb), _r924(3), _r924(4)]), "HOLD")
    case("#924 r1 CL1-L2 a BLOCKER in the last round, filed as well as fixed, owes the 5th hunt",
         [_d924([_nt(1), _nt(2), _nt(3), _r924(4, _f924(d, "Blocking"))]) for d in ("filed", "fixed", "declined")],
         ["ROUND_OWED", "ROUND_OWED", "STOP"])
    case("⭐ #924 r1 CL1-L1 a non-trivial fix in the last allowed round HOLDS, with its own sentence: no round will see it",
         [(lambda d: (d[0], "r4's fix is non-trivial and no further round will review it" in d[1]))(
             _try(lambda: decide([_nt(1), _nt(2), _nt(3), r], "full-loop", True)))
          for r in (_nt(4, _f924("fixed", "High")), _r924(4, _f924("fixed", "High")))], [("HOLD", True), ("STOP", False)])
    case("#924 a HOLD exits 1", exit_code_for("HOLD"), 1)
    case("#924 mark_kinds marks what the rule named, and a round it did not name is undecidable",
         [_try(lambda: mark_kinds([_r924(n) for n in (1, 2, 3, 4)],
                                  {1: ("hunt", ""), 2: ("recheck", ""), 3: ("undecidable", "")})),
          _try(lambda: mark_kinds([_u924(1), _r924(2, recheck=True)], {1: ("recheck", ""), 2: ("hunt", "")}))],
         [[_r924(1), _r924(2, recheck=True), _u924(3), _u924(4)], [_r924(1, recheck=True), _r924(2)]])
    _hid = lambda prev, r2: _w924(prev, "edited", query=lambda *a: hidden_rounds(*a), extra=lambda a, b, v: {
        "docs/reviews/coordinator/s-r2-coordinator.md": r2})
    case("#924 hidden_rounds asks the git it is given: a clean hunt is seen, and one git cannot judge is left out",
         _w924(_h924(1), "p3", query=lambda s, ps, rd, g: [hidden_rounds(s, ps, rd, git=g), hidden_rounds(
             s, ps, rd, git=lambda *a: subprocess.CompletedProcess(a, 128, "", ""))]), [[], [2]])
    case("#924 hidden_rounds answers for the subject it is given: the same record filed as `z`, asked as `z` and as `s`",
         _w924(_h924(1), "edited", query=lambda s, ps, rd, g: (lambda zp, zr: [
             hidden_rounds("z", zp, zr, git=g), hidden_rounds("s", zp, zr, git=g)])(
             [p.replace("/s-r", "/z-r") for p in ps],
             lambda p: rd(p.replace("/z-r", "/s-r")).replace("subject: s", "subject: z"))), [[2], []])
    case("#924 hidden_rounds: a re-check with no fix-induced finding; never an unreadable one, never a hunt",
         (_hid(_h924(1), _h924(2)), _hid(_h924(1), _h924(2, _f924())), _hid(_h924(1), _h924(2, _ind)),
          _hid(_h924(1), "# prose\n"), _hid(_h924(1, _f924()), _h924(2))), ([2], [2], [], [], []))

    _crr924._isolated_git = _real_iso
    _iso_cm.__exit__(None, None, None)
    _tpl924.cleanup()
    print(f"\n{cases - failures}/{cases} self-test cases passed")
    return 1 if failures else 0


def main(argv: list[str]) -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--self-test", action="store_true")
    ap.add_argument("--base", default="origin/master")
    ap.add_argument("--subject", help="the round documents' subject, when it is not the branch name "
                                      "(a slice on a shared branch: <branch>-<slice>) — backlog #656")
    args = ap.parse_args(argv)
    if args.self_test:
        return _self_test()

    try:
        branch = _git("rev-parse", "--abbrev-ref", "HEAD")
        paths = [p for p in _git("diff", "--name-only",
                                 f"{args.base}...HEAD").split("\n") if p]
    except subprocess.CalledProcessError as exc:
        print(f"CANNOT RUN — git: {exc.stderr.strip() or exc}")
        return 2
    try:
        subject, note = resolve_subject(branch, recorded_subjects(read_round_files()), args.subject)
    except ValueError as exc:
        print(f"CANNOT RUN — {exc}")
        return 2
    try:
        rounds = rounds_for(subject)
    except ValueError as exc:
        print(f"CANNOT RUN — a round document for '{subject}' cannot be read: {exc}")
        return 2

    try:
        kinds = subject_kinds(subject, review_paths(), lambda p: (REPO / p).read_text(encoding="utf-8"),
                              base=args.base)
    except OSError as exc:
        print(f"CANNOT RUN — the review records cannot be listed: {exc}")
        return 2
    rounds = mark_kinds(rounds, kinds)
    scope = scope_for(paths, _repo_is_prose())
    # `check-review-recorded.py` owns the tree question; read ITS exit code rather than
    # re-deriving the rule, which is how a weaker second implementation gets written.
    tree = subprocess.run([sys.executable, str(REPO / "scripts" / "check-review-recorded.py"),
                           "--base", args.base], cwd=REPO, capture_output=True, text=True)
    if tree.returncode not in (0, 1):
        # ⚠ Surface ITS reason, not just its number. A cannot-run that does not say what
        # is missing leaves the reader to re-derive it, which is how the remedy gets
        # guessed at instead of applied.
        # ⚠ BOTH streams. `stdout or stderr` discards the refusal: measured — this
        # gate prints its `ok` for question one on STDOUT and its CANNOT RUN on
        # STDERR, so the falsy-or picks the reassuring half and drops the reason.
        out = (tree.stdout + "\n" + tree.stderr).strip().split("\n")
        # Prefer the lines that SAY the problem. Printing the first three prints its `ok`
        # line for question one and buries the refusal underneath it.
        why = [l for l in out if "CANNOT RUN" in l or l.startswith("FAILED")] or out[:2]
        print(f"CANNOT RUN — check-review-recorded exited {tree.returncode}:")
        for line in why[:3]:
            print(f"    {line.strip()}")
        return 2
    tree_reviewed = tree.returncode == 0

    decision, why = decide(rounds, scope, tree_reviewed)
    print(f"{decision} — {why}")
    print(f"  branch={branch}  subject={subject}  scope={scope}  rounds={len(rounds)}  "
          f"bug_hunts={sum(map(is_hunt, rounds))}  undecidable={sum('undecidable' in r for r in rounds)}  "
          f"tree_reviewed={tree_reviewed}")
    if note:
        print(f"  {note}")
    # ⛔ THE RANKER HAD NO READER. Until 2026-10-20 `review_scope` was called only by this
    # file's own self-test, while `dev-process.md` said running this script computes it.
    for line in scope_lead_lines(scope_lead(rounds)):
        print(line)
    for r in rounds:
        aims = ",".join(f.get("aim", "?") for f in r["findings"]) or "none"
        kind, reason = kinds.get(r["round"], (UNKNOWN, "not judged"))
        print(f"    r{r['round']}: {len(r['findings'])} finding(s) [{aims}]  "
              f"{ {HUNT: 'bug hunt', RECHECK: 're-check'}.get(kind, kind)}: {reason}")
    return exit_code_for(decision)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
