#!/usr/bin/env python3
"""Every living spec and plan says whether it is alive — and the goals page renders it.

    python3 scripts/check-goal-status.py              # enforce for the armed nodes
    python3 scripts/check-goal-status.py --self-test  # 74 cases

WHY THIS EXISTS, AND IT IS A DEFECT THE OWNER FOUND BY READING THE PAGE
----------------------------------------------------------------------
2026-10-21, on `/goals.html`: *"I cannot know status of each items (current|finished|obsolete
etc)"*. Seven threads under `review-decides-itself`, several with a design and no implementation,
and nothing on any card said which were finished, which were abandoned, and which were waiting on
a human. The page rendered spec/plan PRESENCE and PR counts, and presence is not status.

⛔⛔ STATUS CANNOT BE DERIVED, AND THAT IS MEASURED, NOT ASSUMED. The obvious implementation is to
count a plan's ticked tasks. Measured over those same seven threads, a derived status is wrong on
SEVEN OF SEVEN:

    thread                               ticks   derived        truth
    review-decision-procedure            0/36    NOT STARTED    SHIPPED — live in CI, PR #303
    development-velocity-RECONSTRUCTED   0/12    NOT STARTED    ABANDONED — tombstoned deliverable
    decision-log-model-redesign          0/9     NOT STARTED    DEFERRED, and partly shipped
    rounds-to-convergence-is-rising      no plan  UNPLANNED     awaiting the human gate
    memory-recall-survey                 no plan  UNPLANNED     unjudged survey
    memory-recall-S1-worksheet           no plan  UNPLANNED     companion instrument, unjudged
    decision-card-soundness              no plan  UNPLANNED     PARKED behind backlog #117

Two independent reasons, and the second is the one that settles it. (1) Plans here are executed
without ticking boxes — `review-decision-procedure` shipped a 1,225-line guard with 0 of 36 ticked.
(2) ⭐ NO MECHANICAL SIGNAL CAN SEPARATE *ABANDONED* FROM *NOT YET STARTED*, or *PARKED* from
*AWAITING A DECISION*: those differ by human intent, which is not observable in the tree. So the
status is DECLARED, and this guard is what stops a declaration from being optional.

⚠ A `**Status:**` LINE ALREADY EXISTED ON 92 OF 198 DOCUMENTS AND COULD NOT BE READ. Measured the
same day: 46% coverage, and of those 92 the leading token was unparseable on 64. The values in use
were `CONVERGED`, `HIGH`, `APPROVED`, `DRAFT`, `BOTH`, `GATED` — six vocabularies, no taxonomy. So
this grammar is additive and narrow: it reads a MARKER, and prose may follow it freely.

THE VOCABULARY IS REUSED, NOT INVENTED (the owner's choice, 2026-10-21)
----------------------------------------------------------------------
Every marker below already carries this meaning somewhere in the repository, which is the point:
`check-vocabulary-collisions.py` exists because duplicate coordination vocabulary is the shadow of
a duplicate mechanism, and a seventh taxonomy for "is this alive" would have been exactly that.

    ✅ shipped    the work is done and in the tree         (backlog.md's closed rows)
    🟠 current    alive, and the next move is the agent's  (backlog.md's open rows)
    🟠 needs-you  alive, and a DECISION waits on the human (dashboard-entries.md's [needs-you])
    ⏸️ parked     stopped on purpose, named blocker        (backlog.md's deferred rows)
    ⛔ obsolete   this THREAD is dead; its question may not be

⭐ `needs-you` EARNS ITS PLACE AND IS NOT A SYNONYM FOR `current`. Measured at the moment the
vocabulary was chosen: 3 of the 7 threads were waiting on the human, and under a four-word
vocabulary all three render as `current` — indistinguishable from work in progress. That is the
most actionable fact on the page, so a vocabulary that cannot express it fails the question that
prompted the feature.

⚠ WHAT THIS GUARD DOES NOT DO, STATED RATHER THAN HIDDEN. It cannot tell whether a declaration is
TRUE. A document may say `✅ shipped` over work that never shipped, and nothing here would object —
the same structural limit `check-decision-scheme.py` records about its own authored rows. What it
buys is that the claim EXISTS and is in one vocabulary, so a reader is told something rather than
left to infer from presence. The falsifier for truthfulness is a human reading the card against the
tree, which is what found the defect in the first place.

ITS SCOPE IS ARMED PER ANCHOR, DELIBERATELY
-------------------------------------------
The ARMED set holds the nodes where a missing status FAILS. Everywhere else it WARNS and the
run still exits 0. ⟳ goal node tree Task 9 (G4), backlog #731: the set is DERIVED — every node of
`docs/features.md` that ANY `Anchor:` claim in a spec or plan's head names, minus `UNARMED` — so a new node is
armed the day its first document names it. Widening stays the default; NARROWING is now the
deliberate act with a visible diff: an exemption is a line in `UNARMED`, and an exemption naming no
current node fails, so a rename cannot leave one behind silently. Reason: 106 of 198 documents carry no status line at all, and a gate that is red
from birth across half its corpus gets switched off — that is backlog #56, measured. So an anchor
joins the armed set when its threads have been audited and declared, which makes widening a
deliberate act with a visible diff rather than a 106-file backfill nobody reviews.
"""
from __future__ import annotations

import argparse
import datetime
import re
import string
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
SUBDIRS = ("superpowers/specs", "superpowers/plans")

# The nodes a document names whose missing declaration only WARNS. ⟳ goal node tree Task 9: this
# REPLACES the hand-kept armed tuple (13 slugs, every one armed 2026-10-22 once its
# threads were audited). The two below were the anchors that tuple left out, under their current
# names (spec §6 Q6): their threads were never audited, so arming them would turn the guard red over
# documents nobody has read. An entry naming no current node FAILS (`stale_exemptions`).
UNARMED = ("dev-speed", "harness-ships-elsewhere")

_CHECK_ANCHORS = None


def _check_anchors():
    """`check-anchors`, the ONE tokenizer of the `Anchor:` header (`anchor_claims`) and the reader of
    the node tree (`read_tree`). Loaded lazily and once; RAISES rather than fall back to a local copy."""
    global _CHECK_ANCHORS
    if _CHECK_ANCHORS is None:
        import importlib.util
        path = Path(__file__).resolve().parent / "check-anchors.py"
        spec = importlib.util.spec_from_file_location("_cgs_check_anchors", path)
        if spec is None or spec.loader is None:
            raise RuntimeError(f"CANNOT RUN — cannot load the anchor reader from {path}")
        _CHECK_ANCHORS = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(_CHECK_ANCHORS)
    return _CHECK_ANCHORS


def armed(anchored: dict[str, list[str]], unarmed: tuple[str, ...] = UNARMED) -> tuple[str, ...]:
    """PURE. Every slug a document names, minus the exemptions, sorted."""
    return tuple(sorted(slug for slug in anchored if slug not in unarmed))


def misnamed_anchors(anchored: dict[str, list[str]], nodes: list) -> list[str]:
    """One line per document whose `Anchor:` names no current, settled node, worded by
    `check-anchors.name_problem` (its owner). Without this a mistyped slug was ARMED and the
    document was told to declare a Status, when the defect is the name (r1 MINOR-2)."""
    ca = _check_anchors()
    out = []
    for slug in sorted(anchored):
        problem = ca.name_problem(nodes, slug)
        if problem is not None:
            out.extend(f"  ✗ {rel}: {problem} — fix the `Anchor:` slug" for rel in anchored[slug])
    return out


def stale_exemptions(unarmed: tuple[str, ...], slugs: set[str]) -> list[str]:
    """PURE. One line per `UNARMED` entry that names no current node slug."""
    return [f"  ✗ `{u}` is in UNARMED but is no current node slug of docs/features.md — a stale "
            f"exemption: rename it to the node's current slug, or drop it"
            for u in unarmed if u not in slugs]


# marker -> state. ORDER IS THE READING ORDER on the page's legend, cheapest claim first.
# ⚠ `⏸️` is the EMOJI PRESENTATION SEQUENCE (U+23F8 U+FE0F). A document written with the bare
# U+23F8 must parse too — they are indistinguishable to a reader and the variation selector is
# invisible in an editor, so refusing one would be a trap rather than a rule.
STATES = {
    "✅": "shipped",
    "🟠": "current",
    "⏸": "parked",
    "⛔": "obsolete",
}
# `needs-you` shares 🟠 with `current` because both are ALIVE; the word is what distinguishes them,
# and the word is required when the marker is 🟠.
ALIVE_WORDS = ("current", "needs-you")

# ⟳ 2026-12-09 S3 r4 (Claude CL4-L4): the value is what follows `**Status:**` ON THAT LINE. `[ \t]*`, never `\s*`:
# `\s*` crossed the newline, so a bare `**Status:**` took its value from the next non-blank line. Both readers
# (`parse_status`, `approval`) and goal-tree's NEEDS YOU read share THIS object, so they cannot disagree about which
# text is the value; a bare `**Status:**` is now an EMPTY value to all three (`(.*)`, so the line still matches).
STATUS_LINE = re.compile(r"^\*\*Status:\*\*[ \t]*(.*)$", re.M)
# comprehensibility-suite Task 4 (R1-CL-M5): what NEGATES a recording word written right before it — `not`/`never`,
# optionally `yet`. MOVED here verbatim from goal-tree (backlog #496 clause 1, `settled_in_prose`), which now reads
# THIS object. ⟳ 2026-12-09 S3 Phase 6: the walkthrough banner's `approval` no longer reads a negation at all (it
# reads one token at one position), so `negated` is goal-tree's rule alone.
NEGATED = re.compile(r"\b(?:not|never)(?:\s+yet)?\s*$", re.I)
# ⟳ 2026-12-09 S3 r2 (Claude CL2-L3): what else ends a negation, read by `negated` only — a contraction (`isn't`,
# `wasn't`) and a glued `un-`; and the punctuation a writer puts between the negation and the word, which becomes
# a space first (`not (yet) `, `NOT — `, `not: `). A hyphen INSIDE a word (`un-`, `well-known`) is kept.
NEGATED_MORE = re.compile(r"\b\w+n['’]t\s*$|\bun-$", re.I)
NEG_PUNCT = re.compile(r"[()\[\]—–:]|(?<!\w)-+(?!\w)")


def negated(prefix: str) -> bool:
    """PURE. Does `prefix` END in a negation (`NEGATED`), read through the Markdown emphasis wrapped around it?

    ⟳ 2026-12-09 S3 r1 (Claude CL-M2): `NEGATED` must end the text it searches, so `**not** APPROVED` and
    `not *APPROVED` — this repository bolds its negations routinely — were read as assertions. Every `*` / `_`
    run at a word's EDGE (`EMPHASIS`: an emphasis marker, never the `_` inside `snake_case`) becomes a space
    first. Read by goal-tree's `settled_in_prose`, which calls this rather than `NEGATED` directly (`approval`
    read it too until the S3 Phase 6 redesign made approval a positioned token).
    ⟳ 2026-12-09 S3 r2 (Claude CL2-L3): also a contraction or a glued `un-` (`NEGATED_MORE`), and a negation with
    brackets, a dash or a colon between it and the word (`NEG_PUNCT` becomes a space): `isn't `, `un-`,
    `not (yet) `, `NOT — `."""
    if NEGATED_MORE.search(EMPHASIS.sub(" ", prefix)):
        return True
    prefix = NEG_PUNCT.sub(" ", prefix)
    return NEGATED.search(EMPHASIS.sub(" ", prefix)) is not None


# A Markdown emphasis marker: a `*` / `_` run not BETWEEN two word characters.
EMPHASIS = re.compile(r"(?<![A-Za-z0-9])[*_]+|[*_]+(?![A-Za-z0-9])")
# The `Anchor:` slugs are NOT read here: `check-anchors.anchor_claims` is their one tokenizer (r1
# MINOR-4; backlog #731). This bounds STATUS only.
HEAD_LINES = 18


def _norm(marker: str) -> str:
    """PURE. A marker with its variation selector stripped, so ⏸️ and ⏸ are one marker."""
    return marker.replace("️", "")



def head_lines(text: str, n: int) -> list[str]:
    """The first `n` lines of a Markdown document, split where CommonMark ends a line: LF, CRLF or a lone CR.
    `str.splitlines()` also breaks at \\x0b \\x0c \\x1c-\\x1e \\x85 U+2028 U+2029, which a Markdown renderer
    does not, so a separator could end a Status value or begin a Status line no reader sees (S3 r6 CL6-L2).
    Shared by `parse_status`, `approval` and goal-tree's needs-you re-read."""
    return re.split(r"\r\n|\r|\n", text, maxsplit=n)[:n]


def parse_status(text: str) -> tuple[str | None, str | None]:
    """PURE. (state, None) for a well-formed declaration, else (None, why-not).

    ⛔ THIS FUNCTION IS THE GRAMMAR AND IS IMPORTED BY `gen-goals-page.py` RATHER THAN RESTATED
    THERE. A second copy of a parser is this repository's most-measured defect (17 recorded
    instances, `check-vocabulary-collisions.py`), and the page and the guard disagreeing about what
    a status IS would mean the gate passes documents the page cannot render — which is the exact
    shape of the `NO-REVIEW:` heading defect from earlier the same day, where a declaration was
    valid to a human and invisible to its parser.

    ⚠ ONLY THE FIRST `HEAD_LINES` ARE SEARCHED, for the same reason `check-anchors.py` bounds its
    own window: a status that can hide anywhere in a 900-line design document is one a reader does
    not find, and the point of this feature is a reader finding it.

    A missing line is (None, None) — ABSENT, not malformed. The caller decides whether absence is a
    failure, because that depends on whether the anchor is armed; a parser that also judged would
    be a parser whose refusal nobody can read.
    """
    head = "\n".join(head_lines(text, HEAD_LINES))
    m = STATUS_LINE.search(head)
    if not m:
        return None, None
    rest = m.group(1).strip()
    if not rest:
        return None, "`**Status:**` is empty — declare one of " + ", ".join(
            f"{k} {v}" for k, v in STATES.items())
    marker = _norm(rest[0])
    if marker not in STATES:
        return None, (f"`**Status:**` starts with {rest[0]!r}, which is not a status marker. "
                      f"Use one of: " + ", ".join(f"{k} {v}" for k, v in STATES.items()))
    state = STATES[marker]
    if marker == "🟠":
        # ⭐ THE WORD IS LOAD-BEARING HERE AND NOWHERE ELSE. `current` and `needs-you` share a
        # marker because both are alive; collapsing them loses the one state the page exists to
        # surface, so when the marker is ambiguous the word is required.
        words = _norm(rest[1:]).strip().lower()
        # ⛔ A WHOLE token (R1-CX-M1): no word character or hyphen may follow, or `needs-youish` reads as needs-you.
        hit = next((w for w in ALIVE_WORDS if re.match(re.escape(w) + r"(?![\w-])", words)), None)
        if hit is None:
            return None, (f"🟠 is ambiguous on its own — follow it with {' or '.join(ALIVE_WORDS)}"
                          f" ('needs-you' when a DECISION waits on the human)")
        state = hit
    return state, None


def living_documents(repo: Path | None = None) -> list[dict]:
    """Every spec and plan, with its anchor claims and parsed status. RAISES on an unreadable tree.

    A document that cannot be read is CANNOT RUN, never an absent status — silence there is
    indistinguishable from a clean result, which this repository treats as a failure.
    """
    root = (repo or REPO) / "docs"
    anchor_claims = _check_anchors().anchor_claims
    out = []
    for sub in SUBDIRS:
        d = root / sub
        if not d.is_dir():
            continue
        for f in sorted(d.glob("*.md")):
            try:
                text = f.read_text(errors="replace")
            except OSError as exc:
                raise ValueError(f"{f} could not be read: {exc}") from exc
            state, why = parse_status(text)
            claims = anchor_claims(text)
            well_formed = [c.slug for c in claims if c.well_formed]
            out.append({"rel": f"docs/{sub}/{f.name}", "name": f.name,
                        # the slug NAMED (messages, `misnamed_anchors`): the strict header's when
                        # there is one, else the first claim. Arming reads `claims`, all of them.
                        "anchor": well_formed[-1] if well_formed else (claims[0].slug if claims else None),
                        "claims": tuple(dict.fromkeys(c.slug for c in claims)),
                        "state": state, "why": why})
    return out


def adr_anchors(docs_root: Path) -> dict[str, list[str]]:
    """Node slug → the ADRs whose header names it, read by `check-anchors.parse_header` over the
    ADR's own header (`adr_head`), as master's `anchored_slugs` read them (r1 L). RAISES on an
    unreadable ADR. A missing ADR directory holds no ADR."""
    ca = _check_anchors()
    out: dict[str, list[str]] = {}
    for f in sorted((docs_root / ca.ADR_SUB).glob("*.md")):
        try:
            text = f.read_text(errors="replace")
        except OSError as exc:
            raise ValueError(f"{f} could not be read: {exc}") from exc
        anchor = ca._header(text, True)[0]
        if anchor is not None:
            out.setdefault(anchor, []).append(f"docs/{ca.ADR_SUB}/{f.name}")
    return out


def verdict(docs: list[dict], armed: tuple[str, ...]) -> tuple[int, list[str]]:
    """PURE. (rc, lines). rc=1 only for an ARMED anchor's document that is missing or malformed.

    ⛔⛔ CORRECTED ON THIS GUARD'S FIRST LIVE RUN, AND THE FIRST VERSION WAS HOSTILE. It read
    *"a malformed declaration fails even outside an armed anchor"*, on the reasoning that arming
    bounds who must DECLARE but does not license an unparseable declaration. Measured immediately:
    **78 documents failed**, and not one was broken. They carry a DIFFERENT FIELD under the same
    name — the design's review state, in months of legitimate prose:

        **Status:** Approved
        **Status:** Draft v3 — hardened after two Codex passes
        **Status:** v7 — CONVERGED across seven dual adversarial rounds

    Those are not malformed versions of this vocabulary; they are a different question answered in
    the same slot. Refusing them would have made this guard red from birth across 40% of its
    corpus — ⚠ which is BACKLOG #56, the exact failure the per-anchor arming exists to avoid, and
    the docstring above claimed to avoid while this function undid it one screen below.

    So: outside an armed anchor a non-marker `**Status:**` is NOT DECLARED IN THIS VOCABULARY, and
    that is fine, because the anchor is not armed. Inside one, it is a defect — there the document
    IS claiming to speak this vocabulary, and a reader will be shown whatever it says.
    """
    missing, broken, counts = [], [], {}
    for d in docs:
        # ⛔ backlog #731: ANY claim in the head naming an armed slug enforces. No precedence
        # between lines, so no order of two Anchor lines can unarm a document.
        armed_by = next((c for c in d["claims"] if c in armed), None)
        armed_here = armed_by is not None
        if d["why"] and armed_here:
            broken.append(f"  ✗ {d['rel']}: {d['why']}")
        elif d["state"] is None:
            if armed_here:
                missing.append(f"  ✗ {d['rel']}: no `**Status:**` line in the first {HEAD_LINES}"
                               f" lines, or one that is not in this vocabulary, and "
                               f"`{armed_by}` is armed")
        else:
            counts[d["state"]] = counts.get(d["state"], 0) + 1
    lines = []
    declared = sum(counts.values())
    if broken or missing:
        lines.append(f"FAILED — {len(broken) + len(missing)} document(s) cannot tell a reader "
                     f"whether they are alive:")
        lines += broken + missing
        lines.append("")
        lines.append("Add ONE line under the Anchor/Goal block, e.g.:")
        lines.append("    **Status:** 🟠 needs-you — four options, awaiting the human gate")
        return 1, lines
    unarmed_blank = sum(1 for d in docs
                        if d["state"] is None and d["claims"]
                        and not any(c in armed for c in d["claims"]))
    lines.append(f"goal status OK — {declared} of {len(docs)} document(s) declare a state "
                 f"({', '.join(f'{v} {k}' for k, v in sorted(counts.items()))})")
    lines.append(f"  armed anchors: {', '.join(armed)}")
    if unarmed_blank:
        lines.append(f"  ⚠ {unarmed_blank} document(s) under UNARMED anchors declare nothing — "
                     f"their goal pages cannot show a status. Arm an anchor once its threads are "
                     f"audited (see the docstring).")
    return 0, lines


def main(argv: list[str], *, repo: Path | None = None,
         armed_override: tuple[str, ...] | None = None) -> int:
    ap = argparse.ArgumentParser(
        description="Every living spec and plan says whether it is alive.")
    ap.add_argument("--self-test", action="store_true")
    a = ap.parse_args(argv)
    if a.self_test:
        return _self_test()
    try:
        docs = living_documents(repo)
    except ValueError as exc:
        print(f"CANNOT RUN — {exc}")
        return 2
    if not docs:
        print("CANNOT RUN — no spec or plan documents were found, so nothing was checked.")
        return 2
    if armed_override is None:
        ca = _check_anchors()
        root = (repo or REPO) / "docs"
        try:
            nodes = ca.read_tree(root / "features.md")
        except ca.TreeUnreadable as exc:
            print(f"CANNOT RUN — {exc}, so the armed set cannot be derived. Treat this as NOT RUN.")
            return 2
        stale = stale_exemptions(UNARMED, ca.check_features.current_slugs(nodes))
        if stale:
            print("FAILED — an exemption outlived its node:")
            print("\n".join(stale))
            return 1
        # ONE reading (backlog #731): the documents' own claims. The slug each document NAMES must be
        # a current, settled node; the armed set is every SETTLED node ANY claim names, minus
        # `UNARMED`. ⛔ r1 L: an ADR's header is a document naming a node too, as on master.
        try:
            adrs = adr_anchors(root)
        except ValueError as exc:
            print(f"CANNOT RUN — {exc}")
            return 2
        named: dict[str, list[str]] = {}
        claimed: dict[str, list[str]] = {}
        for slug, rels in adrs.items():
            named.setdefault(slug, []).extend(rels)
            claimed.setdefault(slug, []).extend(rels)
        for d in docs:
            if d["anchor"] is not None:
                named.setdefault(d["anchor"], []).append(d["rel"])
            for slug in d["claims"]:
                claimed.setdefault(slug, []).append(d["rel"])
        misnamed = misnamed_anchors(named, nodes)
        if misnamed:
            print("FAILED — a document names no current node:")
            print("\n".join(misnamed))
            return 1
        # ⛔ r1 S: SETTLED, not `current_slugs` — a loose claim must not arm a `proposed:` node.
        settled = ca.check_features.settled_slugs(nodes)
        armed_set = armed({slug: rels for slug, rels in claimed.items() if slug in settled})
    else:
        armed_set = armed_override
    rc, lines = verdict(docs, armed_set)
    print("\n".join(lines))
    return rc


# comprehensibility-suite Task 9: the owner's approval. ⟳ 2026-12-09 S3 Phase 6 redesign: ONE strictly shaped token
# at the START of the Status value, never a sentence found in prose. Three review rounds patched a reader that had
# to decide whether free prose ASSERTS approval (negations, quotes, code spans, struck text, retraction words,
# paragraph bounds) and each patch opened the next hole; a position has no such question. ⟳ S3 r4 (Claude
# CL4-L1..L4): the token's own edges are exact too — ASCII digits, a real date and time, a stated end, a state
# word in any ASCII case (r5 X5-L1: `(?ai:` — Unicode case folding let `needſ-you` and a Kelvin-sign `parKed` in)
# (`docs/reviews/architecture-review-2026-12-09-s3-approval-reader.md`). The grammar is stated in
# full in `approval`'s docstring; `docs/process-checklists.md` (*Spec content requirements*) is the writer's rule.
_APPROVAL_HEAD = "|".join(
    re.escape(mark) + "\ufe0f?" + (f" (?ai:{'|'.join(map(re.escape, ALIVE_WORDS))}) —" if mark == "🟠"
                                    else f"(?: (?ai:{re.escape(word)}) —)?")
    for mark, word in STATES.items())
# What may follow the token: the end of the value, a space or a tab, one of `,` `;` `(` `—`, or a `.` that ends a
# sentence (the value's end, a space or a tab after it). `2026-12-03.5`, `/04`, `:00`, `-rc` and a further digit
# are therefore not a token.
_TOKEN_END = r"(?=\Z|[ \t,;(—]|\.(?:[ \t]|\Z))"
APPROVAL = re.compile(
    rf"(?:{_APPROVAL_HEAD}) "
    r"APPROVED by the owner "
    r"([0-9]{4})-([0-9]{2})-([0-9]{2})(?: ([0-9]{2}):([0-9]{2}))?"
    r"(?! \d)"   # a space and a digit (ANY script) after the date must BE the time: `… 12:345` is not a bare date
    + _TOKEN_END)


def approval(text: str) -> str | None:
    """PURE. The owner's approval date (plus ` HH:MM` when one is written), else None.

    Approval is ONE token in ONE place: the Status value BEGINS with it. The Status value is what follows
    `**Status:**`, and any spaces or tabs, ON the first line that starts with `**Status:**` in the first
    `HEAD_LINES` (`STATUS_LINE`, the same value `parse_status` reads). THE GRAMMAR, in full:

        <state> APPROVED by the owner YYYY-MM-DD[ HH:MM]<end>

        <state>  one of  ✅ | ✅ shipped — | 🟠 current — | 🟠 needs-you — | ⏸ | ⏸ parked — | ⛔ | ⛔ obsolete —
                 the marker may carry its variation selector (⏸️); the word is the marker's own in `STATES`, in
                 ANY letter case (as `parse_status` reads it), and is REQUIRED after 🟠
        date     four, two and two ASCII digits (0-9 only) that name a REAL calendar day
        time     optional; two and two ASCII digits, 00:00 to 23:59. A space and a digit (of any script) after the date
                 must be this time, complete and valid: nothing else may start with a digit there
        <end>    the end of the value; or a space or a tab; or one of , ; ( —; or a `.` followed by the end of
                 the value, a space or a tab
        every separator written as a space above is exactly ONE space (U+0020); `APPROVED by the owner` is in
        exactly that letter case

    (`✅ APPROVED by the owner 2026-11-09`, `🟠 current — APPROVED by the owner 2026-12-03 20:44 (walkthrough)`.)
    Whatever follows <end> is commentary and is NEVER read. Anything else is not approval BECAUSE IT IS NOT THE
    SHAPE — no rule here knows about negation, quotation, code spans, strikethrough or retraction words: a `not`, a
    `"`, a backtick, `~~`, emphasis, `was`, or any other text between the state and the token moves the token off
    its position; a date or time that does not exist (`2026-13-45`, `25:99`), a non-ASCII digit, and a token run
    into more text (`2026-12-03.5`, `/04`, `:00`, `12:345`) are not the token.
    RETRACTING an approval is therefore an edit of that position: the writer replaces the token
    (`🟠 current — approval WITHDRAWN by the owner 2026-12-10 (was APPROVED by the owner 2026-12-03)`).
    ⚠ BOUNDS: a retraction written AFTER an intact token (`… APPROVED by the owner 2026-12-03, since withdrawn`)
    is commentary, so the document still reads approved; the Status line is whichever line `STATUS_LINE` finds, so
    one inside a code fence or an HTML comment is read here exactly as `parse_status` reads it; and `parse_status`
    is LOOSER about the state than this grammar (it accepts `🟠current` with no space and any text after a
    non-🟠 marker), so a Status it accepts can still read not-approved here, never the reverse for 🟠."""
    m = STATUS_LINE.search("\n".join(head_lines(text, HEAD_LINES)))
    a = APPROVAL.match(m.group(1)) if m else None
    if not a:
        return None
    year, month, day, hour, minute = a.groups()
    try:
        datetime.date(int(year), int(month), int(day))
    except ValueError:
        return None   # `2026-13-45`, `2026-02-30`, year 0000: the shape of a date, and not one
    if hour is not None and not (int(hour) <= 23 and int(minute) <= 59):
        return None   # `25:99`: a written time that is not a time is not dropped, it voids the token
    return f"{year}-{month}-{day}" + (f" {hour}:{minute}" if hour is not None else "")


def _self_test() -> int:
    """The suite, inside `fixture_git.isolated()`: every `--self-test` runs isolated (backlog #382)."""
    import fixture_git
    with fixture_git.isolated():
        return _self_test_body()


def _self_test_body() -> int:
    import tempfile as _tf
    cases = failures = 0

    def case(name, got, want):
        nonlocal cases, failures
        cases += 1
        if got != want:
            failures += 1
            print(f"  [FAIL] {name}\n    got:  {got!r}\n    want: {want!r}")

    # ── G4: the armed set is DERIVED (goal node tree, Task 9) ───────────────────────────────────
    case("armed: every anchored node",
         (armed({"alpha": ["docs/superpowers/specs/a.md"], "beta": ["docs/adr/0001-b.md"]}, ()),
          armed({"gamma": ["docs/superpowers/plans/g.md"]}, ())),
         (("alpha", "beta"), ("gamma",)))
    _exempt_doc = [{"rel": "docs/superpowers/specs/x.md", "name": "x.md", "anchor": "dev-speed",
                    "claims": ("dev-speed",), "state": None, "why": None}]
    _ex_rc, _ex_lines = verdict(_exempt_doc, armed({"dev-speed": ["x"], "alpha": ["y"]}))
    case("armed: an exemption is not armed",
         (armed({"dev-speed": ["x"], "alpha": ["y"], "harness-ships-elsewhere": ["z"]}),
          _ex_rc, any("UNARMED anchors declare nothing" in ln for ln in _ex_lines)),
         (("alpha",), 0, True))

    def _g4_world(td: str, nodes: tuple[str, ...], named: str) -> Path:
        """A repo whose tree holds `nodes` and whose one spec names `named`, declaring a state."""
        r = Path(td)
        (r / "docs" / "superpowers" / "specs").mkdir(parents=True)
        (r / "docs" / "superpowers" / "plans").mkdir(parents=True)
        (r / "docs" / "features.md").write_text("# Feature map\n## PRODUCT\n" + "".join(
            f"### {n}\nstate: built\nfor: Node {n}.\nareas: ({n})\n" for n in nodes))
        (r / "docs" / "superpowers" / "specs" / "2026-01-01-g4.md").write_text(
            f"# G4\n\n> **Anchor:** `{named}` — **ADR:** none\n\n**Status:** ✅ shipped\n")
        return r

    def _g4_main(r: Path) -> tuple:
        import contextlib as _cl
        import io as _io
        out = _io.StringIO()
        with _cl.redirect_stdout(out):
            rc = main([], repo=r)
        return rc, [ln.strip() for ln in out.getvalue().splitlines()
                    if "armed anchors:" in ln or "stale exemption" in ln]

    _live = ("alpha", "beta") + UNARMED
    with _tf.TemporaryDirectory() as _ga, _tf.TemporaryDirectory() as _gb, \
            _tf.TemporaryDirectory() as _gs:
        _two = (_g4_main(_g4_world(_ga, _live, "alpha")), _g4_main(_g4_world(_gb, _live, "beta")))
        _stale = _g4_main(_g4_world(_gs, ("alpha", "harness-ships-elsewhere"), "alpha"))
    # ⛔ r1 MINOR-2: a MISTYPED slug is a naming defect, not a missing status. Before the fold it
    # was armed, its document declared a state, and this exited 0 — only check-anchors caught it.
    with _tf.TemporaryDirectory() as _gm:
        import contextlib as _cl
        import io as _io
        _mout = _io.StringIO()
        with _cl.redirect_stdout(_mout):
            _mrc = main([], repo=_g4_world(_gm, _live, "no-such-node"))
    case("armed: a slug that is no node FAILS with the naming advice, not a status request",
         (_mrc, "docs/superpowers/specs/2026-01-01-g4.md: `no-such-node` is not a node"
                in _mout.getvalue(), "armed anchors:" in _mout.getvalue()),
         (1, True, False))
    # ⛔ r1 MINOR-4 made check-anchors' STRICT reader the only one, and r3 F1 (backlog #728) measured
    # what that cost: a pre-cutoff document with a bare `**Anchor:**` line, or one on lines 11-18,
    # was armed on master and silently unarmed here. ⟳ backlog #731: ONE tokenizer,
    # `check-anchors.anchor_claims` — every `**Anchor:** `x`` in 18 lines is a claim.
    with _tf.TemporaryDirectory() as _gr, _tf.TemporaryDirectory() as _gr2:
        _rr, _rr2 = Path(_gr), Path(_gr2)
        _sp = _rr / "docs" / "superpowers" / "specs"
        _sp.mkdir(parents=True)
        (_sp / "2026-01-01-a.md").write_text("# A\n\n> **Anchor:** `alpha` — **ADR:** none\n")
        (_sp / "2026-01-01-b.md").write_text("# B\n\n**Anchor:** `alpha`\n")
        (_sp / "2026-01-01-c.md").write_text(
            "# C\n" + "\n" * 11 + "> **Anchor:** `alpha` — **ADR:** none\n")
        (_sp / "2026-01-01-e.md").write_text(
            "# E\n" + "\n" * 18 + "> **Anchor:** `alpha` — **ADR:** none\n")
        (_rr2 / "docs" / "superpowers" / "plans").mkdir(parents=True)
        (_rr2 / "docs" / "superpowers" / "plans" / "2026-01-01-d.md").write_text(
            "# D\n\n> **Anchor:** `beta` — **ADR:** 0001\n")
        (_sp / "2026-01-01-f.md").write_text(
            "# F\n**Anchor:** `beta` in prose\n> **Anchor:** `alpha` — **ADR:** none\n")
        case("living_documents reads every claim: bare, short and lines 11-18 count, 19+ does not",
             ([(d["anchor"], d["claims"]) for d in living_documents(_rr)],
              [(d["anchor"], d["claims"]) for d in living_documents(_rr2)]),
             ([("alpha", ("alpha",)), ("alpha", ("alpha",)), ("alpha", ("alpha",)), (None, ()),
               ("alpha", ("beta", "alpha"))], [("beta", ("beta",))]))
    # ⛔ r3 F1 (backlog #728), the reviewer's input: the ONLY document naming `cloud-sync` is
    # pre-cutoff, its header bare and short, its Status missing. Master: rc 1, armed. Before this
    # fold: rc 0 and "armed anchors: " empty — the missing Status passed in silence.
    with _tf.TemporaryDirectory() as _gf:
        import contextlib as _cl
        import io as _io
        _fr = Path(_gf)
        (_fr / "docs" / "superpowers" / "specs").mkdir(parents=True)
        (_fr / "docs" / "superpowers" / "plans").mkdir(parents=True)
        (_fr / "docs" / "features.md").write_text(
            "# Feature map\n## PRODUCT\n" + "".join(
                f"### {n}\nstate: built\nfor: Node {n}.\nareas: ({n})\n" for n in ("cloud-sync",) + UNARMED))
        (_fr / "docs" / "superpowers" / "specs" / "2026-01-01-old.md").write_text(
            "# Old\n\n**Anchor:** `cloud-sync`\n\nno status\n")
        _fout = _io.StringIO()
        with _cl.redirect_stdout(_fout):
            _frc = main([], repo=_fr)
    case("⛔ F1: a pre-cutoff spec with a bare, short Anchor header and no Status is ARMED and FAILS",
         (_frc, "`cloud-sync` is armed" in _fout.getvalue()), (1, True))
    # ⛔ backlog #731, the two red cases of the Phase 6 review (architecture-review-2026-11-25 §3):
    # TWO Anchor claims in the head, one naming an armed slug and one a WELL-FORMED exempt node, and
    # no Status. The guard's rule has no precedence between lines — ANY armed claim enforces — so
    # every order and every form of the armed line must FAIL.
    _wf = "> **Anchor:** `{}` — **ADR:** none"
    _two_claims = {
        "armed bare, then exempt": ("**Anchor:** `alpha`", _wf.format("dev-speed")),
        "armed well-formed, then exempt": (_wf.format("alpha"), _wf.format("dev-speed")),
        "exempt, then armed bare": (_wf.format("dev-speed"), "**Anchor:** `alpha`"),
        "exempt, then armed well-formed": (_wf.format("dev-speed"), _wf.format("alpha")),
    }
    _two_got = {}
    for _label, (_l1, _l2) in _two_claims.items():
        with _tf.TemporaryDirectory() as _gt:
            import contextlib as _cl
            import io as _io
            _tr = _g4_world(_gt, _live, "alpha")
            (_tr / "docs" / "superpowers" / "specs" / "2026-01-01-g4.md").write_text(
                f"# Two\n\n{_l1}\n\n{_l2}\n\nno status\n")
            with _cl.redirect_stdout(_io.StringIO()):
                _two_got[_label] = main([], repo=_tr)
    case("⛔ #731: armed claim FIRST, exempt well-formed claim second, no Status — FAILS, bare or well-formed",
         {k: v for k, v in _two_got.items() if k.startswith("armed")},
         {k: 1 for k in _two_claims if k.startswith("armed")})
    case("⛔ #731: exempt well-formed claim FIRST, armed claim second, no Status — FAILS, bare or well-formed",
         {k: v for k, v in _two_got.items() if k.startswith("exempt")},
         {k: 1 for k in _two_claims if k.startswith("exempt")})
    # ⛔ backlog #731, the PROPERTY case. `_MASTER_CLAIM` is an INDEPENDENT literal copy of master's
    # arming reader, copied by hand from `git show f5fa9011:scripts/check-goal-status.py` (lines
    # 120-121, `ANCHOR_LINE` and `HEAD_LINES`, and `living_documents`' first `.search` over
    # `splitlines()`). It is NOT imported: a reference derived from the code under test cannot
    # disagree with it. Over a generated grid of heads, whenever master's FIRST match names the
    # armed slug, `main` must refuse (rc 1). With ONE claim in the head the two must agree exactly.
    import re as _re
    _MASTER_CLAIM = _re.compile(r"\*\*Anchor:\*\*\s*`([^`]+)`")
    _MASTER_HEAD = 18

    def _master_slug(text: str):
        m = _MASTER_CLAIM.search("\n".join(text.splitlines()[:_MASTER_HEAD]))
        return m.group(1) if m else None

    _ca = _check_anchors()
    # The IDENTITY case: the literal copy and the tokenizer's pattern and window agree TODAY. Because
    # the copy is a literal in THIS file, an edit to `check-anchors.ANCHOR_CLAIM` or its window
    # reddens this case by name and leaves the grid below still judging against master. (Not `is`:
    # `re.compile` caches by pattern text, so two equal literals ARE one object.)
    case("#731 identity: the literal copy of master's reader matches the tokenizer's pattern and window",
         (_MASTER_CLAIM.pattern, _MASTER_HEAD), (_ca.ANCHOR_CLAIM.pattern, _ca.CLAIM_HEAD_LINES))
    # r1 P (declined): a PROSE example is a claim too, so its heads are in the grid — master refused
    # them as well.
    _forms = {"bare": "**Anchor:** `{}`", "quote": "> **Anchor:** `{}`",
              "well-formed": "> **Anchor:** `{}` — **ADR:** none",
              "prose": "Example: **Anchor:** `{}`"}
    _heads = []
    for _fa, _armed_line in _forms.items():
        for _at in (3, 12, 19):
            _heads.append((f"{_fa}@{_at}", {_at: _armed_line.format("alpha")}))
            for _fo, _other_line in _forms.items():
                for _side in (-1, 1):
                    _heads.append((f"{_fa}@{_at} + {_fo}@{_at + _side}",
                                   {_at: _armed_line.format("alpha"),
                                    _at + _side: _other_line.format("dev-speed")}))
    _disagree = []
    for _name, _placed in _heads:
        _text = "\n".join(_placed.get(i, "# Head" if i == 1 else "") for i in range(1, 26)) + "\nno status\n"
        with _tf.TemporaryDirectory() as _gp:
            import contextlib as _cl
            import io as _io
            _pr = _g4_world(_gp, _live, "alpha")
            (_pr / "docs" / "superpowers" / "specs" / "2026-01-01-g4.md").write_text(_text)
            with _cl.redirect_stdout(_io.StringIO()):
                _prc = main([], repo=_pr)
        _master_rc = 1 if _master_slug(_text) == "alpha" else 0
        if (_master_rc == 1 and _prc != 1) or (len(_placed) == 1 and _prc != _master_rc):
            _disagree.append((_name, _master_rc, _prc))
    case("#731 property: over 108 generated heads, master's refusal is always a refusal, and a single "
         "claim agrees exactly",
         (len(_heads), _disagree), (108, []))

    def _run(r: Path) -> tuple[int, str]:
        import contextlib as _cl
        import io as _io
        out = _io.StringIO()
        with _cl.redirect_stdout(out):
            rc = main([], repo=r)
        return rc, out.getvalue()

    # ⛔ r1 P, DECLINED and PINNED: a prose example naming an armed slug above a real header naming an
    # exempt one, no Status. The reader before slice S2 (`68529dd9`, the reference copied above)
    # refused this input (rc 1, measured), so refusing it is the long-standing rule, not a new
    # refusal; only PR #637 (`e96c4775`) passed it. The author's cost is one Status line.
    _p_text = ("# X\nExample: **Anchor:** `alpha`\n> **Anchor:** `dev-speed` — **ADR:** none\n")
    with _tf.TemporaryDirectory() as _gpp:
        _ppr = _g4_world(_gpp, _live, "alpha")
        (_ppr / "docs" / "superpowers" / "specs" / "2026-01-02-p.md").write_text(_p_text)
        _p_rc, _p_out = _run(_ppr)
    case("r1 P pinned: a prose example naming an armed slug is REFUSED, as the pre-S2 reader refused it",
         (_master_slug(_p_text), _p_rc, "`alpha` is armed" in _p_out), ("alpha", 1, True))
    # ⛔ The Codex note on the property case: master's reader split on `splitlines()`, the tokenizer
    # on "\n". `splitlines()` also breaks at \x0c, \x1c-\x1e, \x85,  ,   (and \r alone), so
    # its lines are FINER: master's 18-line window is a prefix of the tokenizer's, and every claim
    # master saw the tokenizer sees. The difference only ever adds a refusal. PINNED, both ways: a
    # claim past master's window but inside the tokenizer's is refused; one inside both is refused.
    _ff_far = "# T\n" + "x\x0cy\n" * 16 + "**Anchor:** `alpha`\n"
    _ff_near = "# T\n" + "x\x0cy\n" * 4 + "**Anchor:** `alpha`\n"
    _ff_got = []
    for _ff in (_ff_far, _ff_near):
        with _tf.TemporaryDirectory() as _gff:
            _ffr = _g4_world(_gff, _live, "alpha")
            (_ffr / "docs" / "superpowers" / "specs" / "2026-01-02-ff.md").write_text(_ff)
            _ff_got.append((_master_slug(_ff), _run(_ffr)[0]))
    case("splitlines vs split('\\n') pinned: the tokenizer's window CONTAINS master's — only stricter",
         _ff_got, [(None, 1), ("alpha", 1)])
    # ⛔ r1 L: an ADR's header feeds the misnamed-slug check (and the armed set), as on master. The
    # branch had dropped ADRs: an ADR naming `nonexistent` exited 0 here and 1 on master.
    with _tf.TemporaryDirectory() as _gl, _tf.TemporaryDirectory() as _gl2:
        _lr = _g4_world(_gl, _live, "alpha")
        (_lr / "docs" / "adr").mkdir()
        (_lr / "docs" / "adr" / "0001-x.md").write_text(
            "# 1. X\n\n> **Anchor:** `nonexistent` — **ADR:** none\n\n## Context\n")
        _l_rc, _l_out = _run(_lr)
        _lr2 = _g4_world(_gl2, _live, "alpha")
        (_lr2 / "docs" / "adr").mkdir()
        (_lr2 / "docs" / "adr" / "0001-x.md").write_text(
            "# 1. X\n\n> **Anchor:** `beta` — **ADR:** none\n\n## Context\n")
        _l2_rc, _l2_out = _run(_lr2)
    case("r1 L: an ADR whose header names no node FAILS the misnamed-slug check",
         (_l_rc, "docs/adr/0001-x.md: `nonexistent` is not a node" in _l_out), (1, True))
    case("r1 L: an ADR's header arms its node, as on master",
         (_l2_rc, "armed anchors: alpha, beta" in _l2_out), (0, True))
    # ⛔ r2 LOW 1: the ADR's header is read through check-anchors' own `_header`, never a restatement.
    # Read with the default window, an ADR anchored past line 10 (live: 0013, 0014, 0015) was not read.
    with _tf.TemporaryDirectory() as _glf:
        _lfr = _g4_world(_glf, _live, "alpha")
        (_lfr / "docs" / "adr").mkdir()
        (_lfr / "docs" / "adr" / "0001-far.md").write_text(
            "# 1. Far\n\n" + "".join(f"Preamble line {i}.\n\n" for i in range(8))
            + "> **Anchor:** `nonexistent` — **ADR:** none\n\n## Context\n")
        _lf_rc, _lf_out = _run(_lfr)
    case("r2 L: an ADR anchored PAST line 18 naming no node still FAILS the misnamed-slug check",
         (_lf_rc, "docs/adr/0001-far.md: `nonexistent` is not a node" in _lf_out), (1, True))
    # ⛔ r1 S: a loose claim naming a PROPOSED node does not arm it. The armed set is filtered with the
    # SETTLED slugs; `current_slugs` includes proposed nodes, so with it (or no filter) `fresh` was
    # armed and this document, whose real header names the exempt `dev-speed`, was refused.
    with _tf.TemporaryDirectory() as _gsp:
        _sr = _g4_world(_gsp, _live, "alpha")
        with (_sr / "docs" / "features.md").open("a") as _fh:
            _fh.write("### fresh\nfor: A fresh name.\nareas: (fresh)\nproposed: 2026-11-23 10:00\n")
        (_sr / "docs" / "superpowers" / "specs" / "2026-01-02-s.md").write_text(
            "# S\n\n> **Anchor:** `dev-speed` — **ADR:** none\n\nsee **Anchor:** `fresh`\n")
        _s_rc, _s_out = _run(_sr)
    case("r1 S: a loose claim naming a PROPOSED node does not arm it",
         (_s_rc, "armed anchors: alpha" in _s_out, "fresh" in _s_out), (0, True, False))
    case("armed: two trees give two sets", _two,
         ((0, ["armed anchors: alpha"]), (0, ["armed anchors: beta"])))
    case("armed: a stale exemption fails",
         (stale_exemptions(("dev-speed", "alpha"), {"alpha"}), stale_exemptions(("alpha",), {"alpha", "beta"}),
          _stale[0], len(_stale[1]) == 1 and "`dev-speed`" in _stale[1][0]),
         (["  ✗ `dev-speed` is in UNARMED but is no current node slug of docs/features.md — a stale "
           "exemption: rename it to the node's current slug, or drop it"], [], 1, True))

    # ── the grammar ──────────────────────────────────────────────────────────────────────────
    case("a shipped declaration parses", parse_status("**Status:** ✅ shipped"), ("shipped", None))
    case("an obsolete declaration parses",
         parse_status("**Status:** ⛔ obsolete — the thread, not the question"), ("obsolete", None))
    case("a parked declaration parses",
         parse_status("**Status:** ⏸️ parked behind backlog #117"), ("parked", None))
    # ⚠ THE VARIATION SELECTOR IS INVISIBLE IN AN EDITOR, so both spellings must parse or the rule
    # becomes a trap. U+23F8 bare and U+23F8+U+FE0F are the same character to a reader.
    case("...and the BARE pause marker parses identically, selector or not",
         (parse_status("**Status:** ⏸ parked")[0], parse_status("**Status:** ⏸️ parked")[0]),
         ("parked", "parked"))
    # ⛔⛔ THE CASE ABOVE PASSED FOR AN AMBIENT REASON AND A MUTATION PROVED IT. `rest[0]` is ONE
    # character, so a selector is never part of the marker — `_norm` is a no-op there and both
    # spellings parsed with it REMOVED. Where it is load-bearing is the WORD after an alive
    # marker: `🟠️ needs-you` leaves the selector glued to the front of `needs-you`, which then
    # matches nothing. This is the input that actually exercises it.
    case("⭐ a selector after the ALIVE marker is stripped, which is where _norm is load-bearing",
         parse_status("**Status:** 🟠️ needs-you — a decision waits"), ("needs-you", None))
    case("a current declaration parses", parse_status("**Status:** 🟠 current"), ("current", None))
    case("⭐ needs-you is its OWN state, not a synonym for current",
         parse_status("**Status:** 🟠 needs-you — one yes/no"), ("needs-you", None))
    # ⛔ THE DISCRIMINATING NEGATIVE. Without it this is indistinguishable from accepting any 🟠.
    case("⛔ ...so a bare 🟠 is REFUSED, because it cannot say which of the two it is",
         parse_status("**Status:** 🟠 alive and well")[1],
         "🟠 is ambiguous on its own — follow it with current or needs-you "
         "('needs-you' when a DECISION waits on the human)")
    # ⛔ comp-suite S2 R1-CX-M1: the alive word is a WHOLE token. `startswith` read `needs-youish` as needs-you (and
    # `currently` as current), so a different word landed in NEEDS YOU. The class is every ALIVE_WORDS entry.
    case("⛔ a word that only BEGINS with an alive word is refused, never read as it (R1-CX-M1)",
         [parse_status(f"**Status:** 🟠 {w}")[0]
          for w in ("needs-youish", "needs-yours", "needs-you_x", "currently", "current-ish", "current2")],
         [None] * 6)
    case("...while the whole word with punctuation or prose after it still parses (the identity half)",
         [parse_status(f"**Status:** 🟠 {w}")[0]
          for w in ("needs-you", "needs-you.", "needs-you: one", "needs-you—x", "current", "current,", "current — x")],
         ["needs-you"] * 4 + ["current"] * 3)
    case("an absent line is ABSENT, not malformed — the caller judges",
         parse_status("# T\n\nno status here"), (None, None))
    case("an empty declaration is malformed and names the vocabulary",
         "is empty" in (parse_status("**Status:**   ")[1] or ""), True)
    case("a non-marker first character is refused by its own repr",
         "starts with 'D'" in (parse_status("**Status:** DRAFT")[1] or ""), True)
    # ⚠ MEASURED: 6 vocabularies were already in use (CONVERGED/HIGH/APPROVED/DRAFT/BOTH/GATED).
    # Each must be REFUSED rather than guessed at, or the page renders a word it cannot map.
    case("...and every vocabulary already in the corpus is refused rather than guessed",
         [parse_status(f"**Status:** {w}")[0]
          for w in ("CONVERGED", "HIGH", "APPROVED", "DRAFT", "BOTH", "GATED")],
         [None] * 6)
    case("prose after the marker is free, and does not change the state",
         parse_status("**Status:** ✅ shipped — PR #303, live in CI since 2026-09-15"),
         ("shipped", None))
    # ⚠ The window is bounded for the same reason check-anchors bounds its own: a status a reader
    # cannot find is not a status.
    case("a declaration BELOW the window is not found, so it cannot hide in a long document",
         parse_status("\n" * HEAD_LINES + "**Status:** ✅ shipped"), (None, None))
    case("...and one ON the last line of the window IS found, so the bound is not off by one",
         parse_status("\n" * (HEAD_LINES - 1) + "**Status:** ✅ shipped"), ("shipped", None))
    case("the marker set is PINNED to a literal, so adding or reordering a state reddens by name",
         sorted(STATES.items()),
         sorted({"✅": "shipped", "🟠": "current", "⏸": "parked", "⛔": "obsolete"}.items()))
    case("the alive words are pinned too", ALIVE_WORDS, ("current", "needs-you"))

    # ── the verdict ──────────────────────────────────────────────────────────────────────────
    _armed = ("armed-anchor",)
    _ok = {"rel": "docs/a.md", "name": "a.md", "anchor": "armed-anchor", "claims": ("armed-anchor",),
           "state": "shipped", "why": None}
    case("a declared document under an armed anchor passes",
         verdict([_ok], _armed)[0], 0)
    case("⭐ a BLANK document under an ARMED anchor FAILS, and the message names the file",
         (verdict([{**_ok, "state": None}], _armed)[0],
          "docs/a.md" in "\n".join(verdict([{**_ok, "state": None}], _armed)[1])),
         (1, True))
    # ⚠ ADJACENT: the same blank document under an UNARMED anchor must pass — that is the whole
    # point of arming, and without this case the feature is indistinguishable from a 198-file gate.
    case("...while the SAME blank document under an UNARMED anchor passes, which is what arming IS",
         verdict([{**_ok, "state": None, "anchor": "other", "claims": ("other",)}], _armed)[0], 0)
    case("...and it is COUNTED and reported, so an unarmed blank is visible rather than silent",
         "1 document(s) under UNARMED anchors declare nothing" in
         "\n".join(verdict([{**_ok, "state": None, "anchor": "other", "claims": ("other",)}], _armed)[1]), True)
    # ⛔⛔ REVERSED ON THE FIRST LIVE RUN. This case used to assert that a malformed declaration
    # fails ANYWHERE — and that refused 78 documents whose `**Status:**` carries the design's
    # review state in legitimate prose ("Approved", "v7 — CONVERGED"). A different field under the
    # same name is not a broken version of this one, and failing them is backlog #56 (a gate red
    # from birth gets switched off).
    case("⛔ a non-marker status under an UNARMED anchor is NOT a failure — it is another field",
         verdict([{**_ok, "state": None, "why": "bad marker", "anchor": "other", "claims": ("other",)}], _armed)[0], 0)
    # ⚠ ADJACENT, and this is the pair that makes arming mean something: the SAME malformed line
    # inside an ARMED anchor IS a defect, because there the document claims this vocabulary.
    case("⛔ ...while the SAME malformed line inside an ARMED anchor fails, naming the file",
         (verdict([{**_ok, "state": None, "why": "bad marker"}], _armed)[0],
          "docs/a.md" in "\n".join(verdict([{**_ok, "state": None, "why": "bad marker"}],
                                            _armed)[1])),
         (1, True))
    case("the passing line reports the per-state counts a reader can act on",
         "1 shipped" in "\n".join(verdict([_ok], _armed)[1]), True)
    case("two states are both counted, so the tally is not a constant",
         "1 current, 1 shipped" in "\n".join(verdict(
             [_ok, {**_ok, "rel": "docs/b.md", "state": "current"}], _armed)[1]), True)
    case("a document with NO anchor and no status is not demanded of",
         verdict([{**_ok, "anchor": None, "claims": (), "state": None}], _armed)[0], 0)
    # ⛔ `armed` VARIED, not exempted — `check-fixture-variation` found every call site passing
    # the same tuple, which leaves every clause that reads it unguarded. An EMPTY armed set is the
    # distinct input that matters: it proves ARMING is what produces the failure, rather than
    # anything about the document. Same blank document, two armed sets, two verdicts.
    case("⭐ arming is what fails a blank document: the SAME input passes with nothing armed",
         (verdict([{**_ok, "state": None}], _armed)[0],
          verdict([{**_ok, "state": None}], ())[0]),
         (1, 0))

    # ── main() over a constructed world ──────────────────────────────────────────────────────
    with _tf.TemporaryDirectory() as _d:
        _r = Path(_d)
        (_r / "docs" / "superpowers" / "specs").mkdir(parents=True)
        (_r / "docs" / "superpowers" / "plans").mkdir(parents=True)
        (_r / "docs" / "superpowers" / "specs" / "2026-01-01-x-design.md").write_text(
            "# X\n\n> **Anchor:** `armed-anchor` — **ADR:** none\n\n**Status:** ✅ shipped\n")
        case("main() exits 0 over a world whose armed document declares a state",
             main([], repo=_r, armed_override=("armed-anchor",)), 0)
        (_r / "docs" / "superpowers" / "plans" / "2026-01-01-x.md").write_text(
            "# X plan\n\n> **Anchor:** `armed-anchor` — **ADR:** none\n\nno status\n")
        case("...and exits 1 once an armed document declares nothing",
             main([], repo=_r, armed_override=("armed-anchor",)), 1)
        case("...and 0 again when that anchor is not armed, over the SAME tree",
             main([], repo=_r, armed_override=("other",)), 0)
    with _tf.TemporaryDirectory() as _d2:
        case("an empty tree is CANNOT RUN (2), never a pass — nothing was checked",
             main([], repo=Path(_d2), armed_override=("armed-anchor",)), 2)
    # ⛔ AN UNREADABLE DOCUMENT IS CANNOT RUN, NOT AN ABSENT STATUS. Silence there would be
    # indistinguishable from a clean result, which is this repository's loudest rule.
    with _tf.TemporaryDirectory() as _d3:
        _r3 = Path(_d3)
        (_r3 / "docs" / "superpowers" / "specs").mkdir(parents=True)
        # ⛔ A READABLE SIBLING IS REQUIRED, and a mutation proved why: with only the unreadable
        # document present, skipping it emptied the corpus and `main()` returned 2 through the
        # "no documents" branch — the right code for the wrong reason, so the case passed with
        # the read-failure path deleted.
        (_r3 / "docs" / "superpowers" / "specs" / "2026-01-01-ok-design.md").write_text(
            "# OK\n\n> **Anchor:** `armed-anchor` — **ADR:** none\n\n**Status:** ✅ shipped\n")
        _bad = _r3 / "docs" / "superpowers" / "specs" / "2026-01-01-y-design.md"
        _bad.write_text("# Y\n\n> **Anchor:** `armed-anchor` — **ADR:** none\n\n**Status:** ✅ shipped\n")
        _bad.chmod(0o000)
        try:
            case("an UNREADABLE document is CANNOT RUN (2), never an absent status",
                 main([], repo=_r3, armed_override=("armed-anchor",)), 2)
        finally:
            _bad.chmod(0o644)

    # ⛔ THE PAGE MUST IMPORT THIS GRAMMAR, NOT RESTATE IT. If the generator grows its own copy the
    # two drift and the gate starts passing documents the page cannot render.
    _gen = (REPO / "scripts" / "gen-goals-page.py")
    if _gen.is_file():
        _src = _gen.read_text()
        case("the goals page IMPORTS this grammar rather than re-implementing it",
             ("check-goal-status" in _src and "parse_status" in _src), True)
        case("...and does not carry its own copy of the marker table",
             '"✅": "shipped"' in _src, False)

    # comprehensibility-suite Task 4 (R1-CL-M5): `NEGATED` lives HERE now, beside `STATUS_LINE`; goal-tree's clause 1 of
    # backlog #496 reads this object, and the walkthrough banner will too, so the two cannot disagree.
    _neg = globals().get("NEGATED")
    case('NEGATED reads "not yet" and "never" before the word, and never a `not` far before it',
         None if _neg is None else (bool(_neg.search("it is not yet ")), bool(_neg.search("it is never ")),
                                    _neg.search("it is "), _neg.search("not the case; it is ")),
         (True, True, None, None))

    # comprehensibility-suite Task 9, ⟳ 2026-12-09 S3 Phase 6 redesign: `approval` reads ONE token at ONE position —
    # the Status value BEGINS with `<state> APPROVED by the owner YYYY-MM-DD[ HH:MM]<end>` (`approval`'s docstring). Reached through
    # globals() so a missing function is a FAIL, not a crash.
    _ap = globals().get("approval") or (lambda _t: "MISSING approval()")
    case("9.1: the token WITH a time gives the date and the time, after every state the grammar names",
         [_ap(f"# X\n\n**Status:** {h} APPROVED by the owner 2026-12-03 20:44 on the walkthrough page.\n") for h in (
             "🟠 current —", "🟠 needs-you —", "✅", "✅ shipped —", "⏸ parked —", "⏸️", "⛔ obsolete —")],
         ["2026-12-03 20:44"] * 7)
    case("9.2: the token WITHOUT a time gives the date alone — a parenthesised time is commentary, "
         "not the field",
         [_ap("# X\n\n**Status:** ✅ APPROVED by the owner 2026-11-09 (10:33, on the page).\n"),
          _ap("# X\n\n**Status:** ✅ shipped — APPROVED by the owner 2026-11-09, 10:33.\n")],
         ["2026-11-09"] * 2)
    _para = "# X\n\n**Status:** 🟠 current — drafted 12-01,\nwalked through 12-02,\n🟠 current — APPROVED by the owner 2026-12-03.\n"
    _below = ("# X\n\n**Status:** 🟠 current — drafted 12-01.\n\nA second paragraph.\n\n"
              "✅ APPROVED by the owner 2026-12-03.\n")
    case("9.3: only the Status value's START is read — the token on the paragraph's third line, or two paragraphs "
         "down, is not approval",
         (_ap(_para), _ap(_below)), (None, None))
    _tok = "**Status:** ✅ APPROVED by the owner 2026-12-03\n"
    case("9.3b: a Status line below the first HEAD_LINES is not read; the same line on the last of them is",
         (_ap("\n" * HEAD_LINES + _tok), _ap("\n" * (HEAD_LINES - 1) + _tok)), (None, "2026-12-03"))
    case("9.4: the positive control is read; the same token with NO state before it, with a bare 🟠, a word that "
         "is not the marker's, no dash, or two spaces is not the shape",
         [_ap(f"**Status:** {v} per the walkthrough.\n") for v in (
             "🟠 current — APPROVED by the owner 2026-12-03",
             "APPROVED by the owner 2026-12-03",
             "🟠 APPROVED by the owner 2026-12-03",
             "✅ current — APPROVED by the owner 2026-12-03",
             "🟠 current APPROVED by the owner 2026-12-03",
             "🟠 current —  APPROVED by the owner 2026-12-03",
             "✅  APPROVED by the owner 2026-12-03")],
         ["2026-12-03", None, None, None, None, None, None])
    case("9.4a: the token's own words are fixed — the date-first order, a lower-case `approved`, `spec approved`, "
         "a date run into a digit or a hyphenated tail are not it; the plain date beside them is",
         [_ap(f"**Status:** 🟠 current — {v}.\n") for v in (
             "APPROVED by the owner 2026-12-03",
             "APPROVED 2026-11-29 by the owner",
             "approved by the owner 2026-12-03",
             "spec approved 2026-12-03",
             "APPROVED by the owner 2026-12-031",
             "APPROVED by the owner 2026-12-03-rc")],
         ["2026-12-03", None, None, None, None, None])
    # EVERY counterexample of review rounds 1–3 (`docs/reviews/coordinator/comp-suite-s3-types-r{1,2,3}-coordinator.md`),
    # and beside them the prose forms the old reader ACCEPTED: all read not-approved for ONE reason — something other
    # than the state stands between `**Status:**` and the token. The control in the same case is the same sentence
    # at the position, so a reader that refuses everything fails it.
    _not_shape = (
        'do not write "APPROVED by the owner 2026-12-03" until review',          # r1 X-H1: a quoted example
        "do not write “APPROVED by the owner 2026-12-03” until review",
        'example: "✅ APPROVED by the owner 2026-12-03"',                         # …quoted WITH its state
        # ⟳ S3 r4 fold: a WHOLE token, state and valid end included, that is not at the start. The quoted one above
        # ends in `"`, which the exact end now refuses anyway, so it no longer told `match` from `search`.
        "formerly ✅ APPROVED by the owner 2026-12-03, since reopened.",
        "not APPROVED by the owner 2026-12-03.",                                 # r1 X-H1: negated
        "never APPROVED by the owner 2026-12-03.",
        "not yet APPROVED by the owner 2026-12-03.",
        "**not** APPROVED by the owner 2026-12-03.",                             # r1 CL-M2: emphasised negations
        "**NOT** APPROVED by the owner 2026-12-03.",
        "not *APPROVED by the owner 2026-12-03*.",
        "_not_ APPROVED by the owner 2026-12-03.",
        "will be `APPROVED by the owner 2026-12-10` once walked.",               # r1 CL-M2: a code span
        "approval WITHDRAWN (was APPROVED by the owner 2026-12-03).",            # r1 CL-M2: retracted
        "it was **APPROVED by the owner 2026-12-03**, then reopened.",
        "previously APPROVED by the owner 2026-12-03; open again.",
        "This spec was APPROVED by the owner 2026-12-03 on the walkthrough page.",   # r2 CL2-M2: `was APPROVED`
        "isn't APPROVED by the owner 2026-12-03.",                               # r2 CL2-L3
        "not (yet) APPROVED by the owner 2026-12-03.",
        "NOT — APPROVED by the owner 2026-12-03.",
        "un-APPROVED by the owner 2026-12-03.",
        "not ~~APPROVED by the owner 2026-12-03~~.",                             # r2 CL2-L3: struck text
        "~~APPROVED by the owner 2026-12-03~~ REOPENED.",
        'the 12" screen; APPROVED by the owner 2026-12-03.',                     # r2 CL2-L3: stray delimiters
        "uses ``a`b`` spans; APPROVED by the owner 2026-12-03 (see `w.html`).",
        "**APPROVED by the owner 2026-12-03** on the page.",                     # emphasis is not the shape either
        "SPEC, APPROVED by the owner 2026-12-03.",
        'approved "with your answers" (APPROVED by the owner 2026-12-03 21:22).')
    _x3h1 = '**Status:** Example: "APPROVED by the owner 2026-12-03\n\n"\n'       # r3 X3-H1: closed a paragraph later
    _x3h1b = '**Status:** 🟠 current — Example: "APPROVED by the owner 2026-12-03\n\n"\n'
    case("9.5: every r1–r3 counterexample — quoted, negated, emphasised, in a code span, struck, retracted, `was "
         "APPROVED`, and X3-H1's quote closed in the next paragraph — is not approval, because text stands between "
         "the state and the token; the token at its position is",
         ([_ap(f"**Status:** 🟠 current — {s}\n") for s in _not_shape], _ap(_x3h1), _ap(_x3h1b),
          _ap("**Status:** 🟠 current — APPROVED by the owner 2026-12-03 21:22.\n")),
         ([None] * len(_not_shape), None, None, "2026-12-03 21:22"))
    case("9.6: an approval is RETRACTED by replacing the token at its position; ⚠ a retraction written after an "
         "intact token is commentary and the document still reads approved (the stated bound)",
         [_ap("**Status:** 🟠 current — approval WITHDRAWN by the owner 2026-12-10 (was APPROVED by the owner "
              "2026-12-03).\n"),
          _ap("**Status:** 🟠 current — APPROVED by the owner 2026-12-03, since withdrawn.\n")],
         [None, "2026-12-03"])
    # ── S3 r4 (Claude CL4-L1..L4): the token's own edges. Each case carries its control (the plain token reads). ──
    _own = "**Status:** 🟠 current — APPROVED by the owner "
    case("9.7: CL4-L1 the date and the time are ASCII digits — Arabic-Indic or fullwidth digits, in the date or "
         "in the time, are not the token",
         [_ap(_own + v + "\n") for v in (
             "2026-12-03 20:44", "٢٠٢٦-١٢-٠٣", "２０２６-１２-０３", "2026-12-0٣", "2026-12-03 ٢٠:٤٤", "2026-12-03 20:4４")],
         ["2026-12-03 20:44", None, None, None, None, None])
    case("9.8: CL4-L2 the token ENDS — at the value's end, a space, a tab, `,` `;` `(` `—` or a sentence's `.`; "
         "`.5`, `/04`, `:00`, `)`, `*`, a quote or a letter run into the date or the time is not an end",
         ([_ap(_own + v + "\n") for v in (
             "2026-12-03", "2026-12-03 on the page", "2026-12-03\ton the page", "2026-12-03, by chat",
             "2026-12-03; see below", "2026-12-03(page)", "2026-12-03— page", "2026-12-03. Then built",
             "2026-12-03.", "2026-12-03 20:44.", "2026-12-03 20:44, by chat")],
          [_ap(_own + v + "\n") for v in (
              "2026-12-03.5", "2026-12-03/04", "2026-12-03:00", "2026-12-03)", "2026-12-03*", '2026-12-03"',
              "2026-12-03T20:44", "2026-12-03.x", "2026-12-03 20:44:10", "2026-12-03 20:44.5", "2026-12-03 20:44h",
              "2026-12-03\u00a0page")]),
         (["2026-12-03"] * 9 + ["2026-12-03 20:44"] * 2, [None] * 12))
    case("9.8b: CL4-L2 a space and a digit after the date must be the whole time — `12:345`, `1:30`, `12` and "
         "`3 reviewers` void the token instead of being dropped as commentary; a word there is commentary",
         [_ap(_own + v + "\n") for v in (
             "2026-12-03 12:34", "2026-12-03 walked", "2026-12-03 12:345", "2026-12-03 1:30", "2026-12-03 12",
             "2026-12-03 3 reviewers")],
         ["2026-12-03 12:34", "2026-12-03", None, None, None, None])
    case("9.9: CL4-L2 the date is a real calendar day — month 13, day 45, 30 February, a 29 February outside a "
         "leap year and year 0000 are not; 29 February 2028 is",
         [_ap(_own + v + "\n") for v in (
             "2028-02-29", "2026-13-45", "2026-12-45", "2026-00-10", "2026-02-30", "2026-02-29", "0000-01-01")],
         ["2028-02-29", None, None, None, None, None, None])
    case("9.9b: CL4-L2 the time is a real time, 00:00 to 23:59 — `25:99`, `24:00` and `12:60` void the token "
         "(the date is not read alone)",
         [_ap(_own + v + "\n") for v in (
             "2026-12-03 00:00", "2026-12-03 23:59", "2026-12-03 25:99", "2026-12-03 24:00", "2026-12-03 12:60")],
         ["2026-12-03 00:00", "2026-12-03 23:59", None, None, None])
    _cased = ("🟠 CURRENT —", "🟠 Needs-You —", "✅ SHIPPED —", "⏸ Parked —", "⛔ OBSOLETE —")
    case("9.10: CL4-L3 the state word is read in any letter case, as `parse_status` reads it — every such Status "
         "is a state to `parse_status` AND approval here; the token's own words stay case-sensitive",
         ([(parse_status(f"**Status:** {h} APPROVED by the owner 2026-12-03\n")[0],
            _ap(f"**Status:** {h} APPROVED by the owner 2026-12-03\n")) for h in _cased],
          _ap("**Status:** 🟠 CURRENT — Approved By The Owner 2026-12-03\n")),
         ([("current", "2026-12-03"), ("needs-you", "2026-12-03"), ("shipped", "2026-12-03"),
           ("parked", "2026-12-03"), ("obsolete", "2026-12-03")], None))
    # ⛔ The lookalikes are ENUMERATED independently of the code: every non-ASCII code point that Python's
    # Unicode case-insensitive match equates to an ASCII letter (today ſ, K, İ, ı), substituted for each letter it
    # stands for in every state word. A word re-spelled with ANY of them must void the token.
    _look = [(c, l) for c in re.findall("(?i)[a-z]", "".join(map(chr, range(128, 0x110000))))
             for l in string.ascii_lowercase if re.fullmatch(f"(?i:{l})", c)]   # ONE pass over every code point
    # (mark, spoofed word) — the mark travels WITH the word it spoofs, so no fold table is re-derived (r6 CL6-L1:
    # a hand-written `translate` map silently dropped `shİpped`, since `'İ'.lower()` is two code points).
    _spoof = sorted({(m, w[:k] + c + w[k + 1:]) for c, l in _look
                     for m, w in (*(("🟠", a) for a in ALIVE_WORDS), *STATES.items())
                     for k in range(len(w)) if w[k].lower() == l})
    case("9.10b: X5-L1 the state word's case is ASCII case only — a Unicode lookalike that case-folds to it (`ſ`, "
         "long s; `K`, the Kelvin sign) is not the word, so it voids the token",
         ([_ap(f"**Status:** {h} APPROVED by the owner 2026-12-03\n") for h in
           ("🟠 needs-you —", "🟠 needſ-you —", "✅ ſhipped —", "⏸ par\u212aed —")],
          len(_look) >= 4 and len({w for _, w in _spoof}) >= 6,
          [w for m, w in _spoof if _ap(f"**Status:** {m} {w} — APPROVED by the owner 2026-12-03\n") is not None]),
         (["2026-12-03", None, None, None], True, []))
    _sep = ("\x0b", "\x0c", "\x1c", "\x1d", "\x1e", "\x85", "\u2028", "\u2029")
    case("9.12: CL6-L2 a line ends where CommonMark ends one (LF, CRLF, a lone CR) — a Unicode line separator inside the "
         "Status value neither ends it nor starts a new Status line, for `approval` AND `parse_status`",
         ([_ap(f"**Status:** ✅ APPROVED by the owner 2026-12-03{x}00\n") for x in _sep],
          [_ap(f"# X\n\nIntro text{x}**Status:** ✅ APPROVED by the owner 2026-12-03\n") for x in _sep],
          [parse_status(f"# X\n\nIntro text{x}**Status:** ✅ shipped\n")[0] for x in _sep],
          _ap("**Status:** ✅ APPROVED by the owner 2026-12-03\r\n"), head_lines("a\r\nb\u2028c\rd\n", 5)),
         ([None] * 8, [None] * 8, [None] * 8, "2026-12-03", ["a", "b\u2028c", "d", ""]))
    case("9.12f: `head_lines` keeps exactly the first `n` lines — one text at two bounds, and a Status line one past "
         "the bound is outside it",
         (head_lines("one\ntwo\r\nthree\rfour", 1), head_lines("one\ntwo\r\nthree\rfour", 3),
          head_lines("# X\n\n**Status:** ✅ shipped\n", 2)),
         (["one"], ["one", "two", "three"], ["# X", ""]))
    _next = "# X\n\n**Status:**\n✅ APPROVED by the owner 2026-12-03\n"
    _next2 = "# X\n\n**Status:**  \n\n🟠 current — APPROVED by the owner 2026-12-03\n"
    case("9.11: CL4-L4 the Status value is on the Status LINE — a token on the line after a bare `**Status:**` is "
         "not approval, and `parse_status` reads that Status as EMPTY (the two readers agree); spaces or a tab "
         "before the value on the line itself are read by both",
         ([(_ap(t), parse_status(t)[0], "is empty" in (parse_status(t)[1] or "")) for t in (_next, _next2)],
          [(_ap(t), parse_status(t)[0]) for t in ("**Status:**   ✅ APPROVED by the owner 2026-12-03\n",
                                                  "**Status:**\t✅ APPROVED by the owner 2026-12-03\n",
                                                  "**Status:**✅ APPROVED by the owner 2026-12-03\n")]),
         ([(None, None, True)] * 2, [("2026-12-03", "shipped")] * 3))
    # `negated` is no longer read by `approval`; it is goal-tree's `settled_in_prose` rule (backlog #496 clause 1).
    _ng = globals().get("negated") or (lambda _p: "MISSING negated()")
    case("9.4c: `negated` sees a negation through Markdown emphasis (`**not** `, `not *`, `_never_ `), and not a "
         "`not` far before",
         [_ng(p) for p in ("it is **not** ", "it is not *", "_never_ ", "it is not yet ", "not the case; it is ",
                           "it is ")],
         [True, True, True, True, False, False])
    case("9.4f: `negated` also sees a contraction, a glued `un-`, and a negation with brackets, a dash or a colon "
         "after it; a hyphen inside a word is not one",
         [_ng(p) for p in ("it isn't ", "un-", "not (yet) ", "NOT — ", "not: ", "a well-known ", "sun-")],
         [True, True, True, True, True, False, False])

    print(f"\n{cases - failures}/{cases} self-test cases passed")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
