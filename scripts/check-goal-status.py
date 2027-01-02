#!/usr/bin/env python3
"""Every living spec and plan says whether it is alive — and the goals page renders it.

    python3 scripts/check-goal-status.py              # enforce for the armed nodes
    python3 scripts/check-goal-status.py --self-test  # 35 cases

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
⟳ 2026-12-09: the grammar itself (`parse_status`, `approval` and their constants) is defined in
`scripts/page_markup.py` and imported here; this guard owns which documents MUST declare a status.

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
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
# ⟳ 2026-12-09: THE STATUS GRAMMAR LIVES IN `page_markup`, and these are its objects, not copies. `explainer-serve.py`
# reads a walked document's Status, and it ships in the explain-wave-1 package, where this guard does not; the
# renderer both import is shipped. Every name stays readable here: goal-tree and gen-goals-page read them through
# this module. The self-test refuses a second definition of any of them in this file.
from page_markup import (  # noqa: E402,F401
    ALIVE_WORDS, APPROVAL, EMPHASIS, HEAD_LINES, NEG_PUNCT, NEGATED, NEGATED_MORE, STATES, STATUS_LINE,
    approval, head_lines, negated, parse_status)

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
    # disagree with it. One part is newer than master's reader: a slug without backticks that
    # `— **ADR:**` follows (backlog #1147). Over a generated grid of heads, whenever master's FIRST match names the
    # armed slug, `main` must refuse (rc 1). With ONE claim in the head the two must agree exactly.
    import re as _re
    _MASTER_CLAIM = _re.compile(r"\*\*Anchor:\*\*(?:\s*`([^`]+)`|[ \t]*([a-z0-9-]+)(?=[ \t]*—[ \t]*\*\*ADR:\*\*))")
    _MASTER_HEAD = 18

    def _master_slug(text: str):
        m = _MASTER_CLAIM.search("\n".join(text.splitlines()[:_MASTER_HEAD]))
        return m.group(1) or m.group(2) if m else None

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

    # ⟳ 2026-12-09: the grammar moved to `page_markup`; its cases moved with it. What is left to test HERE is that this
    # module exposes THOSE objects. ⛔ The names are an independent literal, and both halves are needed: `is` alone
    # passes a re-typed `HEAD_LINES = 18` or a re-compiled pattern (small ints and `re.compile` are cached).
    import ast as _ast
    import page_markup as _pm
    _names = ("ALIVE_WORDS", "APPROVAL", "EMPHASIS", "HEAD_LINES", "NEGATED", "NEGATED_MORE", "NEG_PUNCT", "STATES",
              "STATUS_LINE", "approval", "head_lines", "negated", "parse_status")
    _here = {n.name if isinstance(n, _ast.FunctionDef) else t.id
             for n in _ast.parse(Path(__file__).read_text()).body
             for t in (n.targets if isinstance(n, _ast.Assign) else [n])
             if isinstance(n, _ast.FunctionDef) or isinstance(t, _ast.Name)}
    case("ONE grammar: every Status name read through this module IS page_markup's object, and none is defined here",
         ([n for n in _names if globals().get(n) is not getattr(_pm, n)], [n for n in _names if n in _here],
          "living_documents" in _here and "UNARMED" in _here),
         ([], [], True))

    print(f"\n{cases - failures}/{cases} self-test cases passed")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
