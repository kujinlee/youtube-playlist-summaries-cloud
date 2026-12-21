#!/usr/bin/env python3
"""Every grouping on the backlog page is a CLAIM, and a claim has to be able to be wrong.

    python3 scripts/check-group-claims.py            # check the groups in docs/backlog-page.json
    python3 scripts/check-group-claims.py --self-test  # 47 cases

WHY THIS EXISTS, and it is a policy guard rather than a defect guard. Adopted from
`docs/backlog.md` row #90 on 2026-09-11. A backlog page carries three things that all look like
ways of sorting items and are not:

  * a TAG   — read out of the Bundle column. Answers *what is this about?* It is a LABEL: it
              cannot be wrong, only useless.
  * a GROUP — hand-written. Answers *what do these items have in common worth asserting?* It is a
              CLAIM: it CAN be wrong, and somebody has to be able to say how.
  * a SLICE — not a container at all. Work that must land first, joined to items by dependency
              edges. Answers *in what order, and does this survive?*

Only the middle one needs policing, because it is the only one with a truth value.

⛔ WHAT THIS CANNOT DO, SAID PLAINLY SO PASSING IT IS NOT MISTAKEN FOR SAFETY. It cannot read a
framing sentence and tell you whether it is TRUE, and it cannot tell you whether a falsifier is a
good one. A group whose falsifier reads `"the sky is green"` passes every rule here. What it can
do is refuse the shapes that let a bin masquerade as a claim — an absent falsifier, a group too
small to be a group, and a member that does not exist. Judging the claim stays human, which is
where every other gate in this repo also stops.

⚠ ONE POLICY CLAUSE IS DELIBERATELY NOT IMPLEMENTED, and saying so is the point. Row #90 proposes
that a falsifier naming a COLUMN (Size, Bundle) should be EVALUATED — "every member's Size is XS"
is checkable. Measured 2026-09-11: **zero** of the six shipped falsifiers name a column; they are
all prose about root causes and subject matter. Building the evaluator today would add a clause
that cannot fire over the real population, which is the unfalsifiable-guard shape this project has
paid for repeatedly. ⭐ ITS TRIGGER IS EXPLICIT: the first falsifier written in the form
`<column> <op> <value>`. Add the evaluator then, with that group as its first case.

THE INDEX, AND AN OVERCLAIM THIS PARAGRAPH USED TO MAKE. `build()` appends a section — "The
rest, one line each" — for items no group names. It carries an EMPTY falsifier and is not among
the data file's `groups` (`docs/backlog-page.json`), so rule 1 never reaches it.

⛔ THAT IS NOT, BY ITSELF, A BARRIER AGAINST THE RETIRED BIN COMING BACK AS FRAMED PROSE, and the
first version of this docstring said it was. The r1 reviewer refuted it by measurement: rewriting
the index's dek into a catch-all framing claim, while leaving it outside `GROUPS`, left the page
suite at 164/164 and this guard at exit 0. What stopped it was review discipline wearing the word
"mechanical".

RULE 4 does ONE thing: this file holds its own copy of the index's title and dek and REFUSES when
they DIVERGE from the generator's.

⚠ SAY WHAT THAT IS, PRECISELY, BECAUSE THE LOOSE VERSION HAS NOW BEEN WRONG THREE TIMES. It makes
rewording the index a TWO-FILE EDIT. It does not prevent rewording: change both copies together and
this guard exits 0 — measured, and by design. The property is that the change shows up in a diff as
two files rather than one line, and that an asymmetric change (one copy only) fails CI. That is the
whole of it.

⛔ THAT IS THE WHOLE OF THE CLAIM, AND IT IS NARROWER THAN "THE BIN CANNOT RETURN". Two review
rounds each caught a broader version of this sentence being false, so here is the scope written
exactly once, with the residue named rather than buried:

  * GUARDED — the index's FRAMING FIELD, which is the slot that structurally played the role the
    retired bin's framing played. Changing it silently is what rule 4 makes impossible.
  * NOT GUARDED — prose ANYWHERE ELSE on the page. r2's observation, and it is correct: someone
    could emit "Instruments and habits, cheap individually" in the preface above the groups, or in
    conditional markup around the index section, and rule 4 would not see it. The page dek at
    `gen-backlog-page.py`'s "What these actually are" block already names the index by title.

⚠ AND NO FOURTH MECHANISM IS BEING ADDED FOR IT, deliberately. Pinning the preface would close that
one vector and leave the vocabulary paragraph, the callout, and every paragraph written next year;
the next reviewer would be equally right. NOTHING CAN STOP PROSE FROM CHARACTERISING SOMETHING —
that is a review question, and pretending otherwise is the exact error the previous two versions of
this paragraph made. What is defensible is that the FIELD the policy governs is pinned, and that
the limit is stated where someone reading this guard will meet it.
"""
from __future__ import annotations

import argparse
import functools
import importlib.util
import json
import pathlib
import sys

REPO = pathlib.Path(__file__).resolve().parent.parent
GEN = REPO / "scripts" / "gen-backlog-page.py"
BACKLOG = REPO / "docs" / "backlog.md"
DATA = REPO / "docs" / "backlog-page.json"

MIN_OPEN = 2


# ── the rules. PURE — they take data, never read the disk. ────────────────────────────────────
def claim_errors(groups: list, open_nums: set[int], all_nums: set[int]) -> list[str]:
    """Every rule, over data supplied by the caller.

    ⚠ `groups` is the four-field shape `(title, framing, falsifier, members)`. A three-field
    entry is the OLD shape and is reported rather than crashing — a guard that dies on the input
    it exists to judge attributes nothing.
    """
    out: list[str] = []
    for g in groups:
        if len(g) != 4:
            out.append(f"{_name(g)}: has {len(g)} field(s), not 4 — the shape is "
                       f"(title, framing, falsifier, members)")
            continue
        title, _framing, falsifier, members = g
        # RULE 1 — a claim states how it could be wrong.
        # ⚠ TWO LINES ON PURPOSE. Normalising and testing on one line gave the two mutations that
        # guard this rule — "the clause is gone" and "the clause stops stripping" — the SAME edit
        # anchor, and `check-plan-code --mutate .` refuses a manifest whose entries share anchors:
        # NOT MEASURED, no verdict for the whole file. Found by the r1 reviewer running the real
        # harness after my stand-in, which did not implement that rule, reported 8/8.
        stated = str(falsifier).strip()
        if not stated:
            out.append(f"{title!r}: no falsifier. A group is a claim; state the observation that "
                       f"would make it FAIL, or make this a tag instead")
        # RULE 2 — a group of one is an item with extra words.
        live = [n for n in members if n in open_nums]
        if len(live) < MIN_OPEN:
            out.append(f"{title!r}: {len(live)} open member(s), needs {MIN_OPEN}. Retire it and "
                       f"let the item render in the index")
        # RULE 3 — a member that does not exist cannot be judged against the claim.
        for n in members:
            if n not in all_nums:
                out.append(f"{title!r}: names #{n}, which is not a row in the backlog")
    return out


INDEX_TITLE = "The rest, one line each"
INDEX_DEK = ("No claim here — these open items simply belong to no group, which is the normal "
             "case. Anything with a summary shows it; anything without shows just the row. Both "
             "are fine.")


def index_errors(words: tuple[str, str]) -> list[str]:
    """RULE 4 — the index's words must be the ones pinned here. PURE.

    ⚠ This does NOT judge the prose. It cannot. It asserts that the generator and this guard say
    the same thing, so rewording the index costs a second edit and a reviewer rather than being a
    one-line change nobody sees.
    """
    title, dek = words
    out = []
    if title != INDEX_TITLE:
        out.append(f"the index title is {title!r}, pinned here as {INDEX_TITLE!r} — if the change "
                   f"is intended, update this guard in the same commit")
    # ⚠ TWO LINES, for the same reason RULE 1 is two lines: the "clause is gone" mutation and the
    # "clause stops normalising" mutation must not share an edit anchor, or the harness refuses the
    # whole manifest and measures NOTHING. I made that exact mistake twice in one hour.
    same_words = " ".join(dek.split()) == " ".join(INDEX_DEK.split())
    if not same_words:
        out.append("the index dek has been reworded. It is pinned because an index that starts "
                   "CHARACTERISING its members has become the leftovers bin again, which is what "
                   "backlog #90 retired. Update this guard in the same commit, deliberately")
    return out


def _index_words() -> tuple[str, str]:
    spec = importlib.util.spec_from_file_location("_gbp_idx", GEN)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"cannot import {GEN}")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod.INDEX_TITLE, mod.INDEX_DEK


def _name(g) -> str:
    try:
        return repr(g[0])
    except Exception:
        return "<unnamed group>"


def duplicate_errors(groups: list) -> list[str]:
    """A member claimed by two groups is claimed by two CLAIMS, which cannot both be the reason.

    ⚠ The page's `sanitise_groups` silently keeps the first and drops the second, which is right
    for RENDERING — a page that refuses tells the reader nothing. It is wrong for a gate: the
    render-time repair means nobody ever sees the contradiction. So it is reported HERE, where
    failing costs a commit rather than a page.
    """
    seen, dupes = {}, []
    for g in groups:
        if len(g) != 4:
            continue
        title, _f, _x, members = g
        for n in members:
            if n in seen:
                dupes.append(f"#{n} is claimed by both {seen[n]!r} and {title!r}")
            else:
                seen[n] = title
    return dupes


# ── the fetch. Separated from the rules so the rules are testable without the repo. ───────────
GROUP_FIELDS = ("title", "framing", "falsifier", "members")


class DataUnreadable(Exception):
    """The data file is missing, is not JSON, or holds no readable `groups`: no claim can be judged."""


def load_groups(path: pathlib.Path) -> list:
    """The `groups` of the data file at `path` (plan Task 9, cut F′), read with `json.load` and nothing else of it,
    each as the tuple `(title, framing, falsifier, members)` the rules take. A group object missing a field reads as
    a shorter tuple, which `claim_errors` reports as a shape error rather than this loader guessing a value. A field
    that IS present must have its type — title, framing and falsifier strings, members a list of ints — or the rules
    would raise on it (r1 CX-M1). Raises `DataUnreadable` naming the file, and the key when `groups` is what is
    missing, or the group and the field when a field's type is wrong."""
    if not path.is_file():
        raise DataUnreadable(f"{path} not found, so there are no groups to judge")
    try:
        with path.open(encoding="utf-8") as f:
            data = json.load(f)
    except (OSError, ValueError) as e:
        raise DataUnreadable(f"{path} is not readable JSON: {e}") from e
    if not isinstance(data, dict) or "groups" not in data:
        raise DataUnreadable(f"{path} lacks groups")
    groups = data["groups"]
    if not isinstance(groups, list) or not all(isinstance(g, dict) for g in groups):
        raise DataUnreadable(f"{path}: groups is not a list of objects")
    for i, g in enumerate(groups):
        name = repr(g["title"]) if isinstance(g.get("title"), str) else f"#{i + 1}"
        for k in GROUP_FIELDS[:3]:
            if k in g and not isinstance(g[k], str):
                raise DataUnreadable(f"{path}: group {name}'s {k} is {_shown(g[k])}, not a string")
        if "members" in g and not _row_numbers(g["members"]):
            raise DataUnreadable(f"{path}: group {name}'s members is {_shown(g['members'])}, not a list of row "
                                 f"numbers (ints)")
    return [tuple(g[k] for k in GROUP_FIELDS if k in g) for g in groups]


def _row_numbers(members) -> bool:
    """A group's `members` as the rules iterate it: a list of ints, never a bool (r1 CX-M1, CL-L1)."""
    return isinstance(members, list) and all(type(n) is int for n in members)


def _shown(value) -> str:
    """`value` as JSON on one line, cut to 60 characters: a refusal names what it found without spanning lines."""
    text = json.dumps(value, ensure_ascii=False)
    return text if len(text) <= 60 else text[:57] + "..."


@functools.lru_cache(maxsize=1)
def _gen_rows():
    """`gen-backlog-page`, imported by path as `goal-tree._sibling` does, for its `parse`."""
    spec = importlib.util.spec_from_file_location("_gbp_rows", GEN)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"cannot import {GEN}")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def load_rows(text: str) -> tuple[set[int], set[int]]:
    """(all numbers, open numbers). Open iff `gen-backlog-page.parse` reads the row not `closed`.

    ⚠ THE ONE ROW PARSER, never a reader of its own (backlog #471 Task 4). This used to split the line itself and
    call a row open iff its Status cell held no ✅, which counted OPEN the rows closed only by the ✅ leading their
    Item cell (backlog #110's shape) — eight live rows that the page itself showed closed. `parse` also takes the
    two tables' different widths from their headers, and RAISES `ShapeError` on a table it refuses."""
    rows = _gen_rows().parse(text.split("\n"))
    all_nums = {r["num"] for r in rows}
    open_nums = {r["num"] for r in rows if not r["closed"]}
    return all_nums, open_nums


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--self-test", action="store_true")
    a = ap.parse_args(argv)
    if a.self_test:
        return self_test()
    return check(BACKLOG, DATA)


def check(backlog: pathlib.Path, data: pathlib.Path) -> int:
    """The audit of the groups in `data` against the rows of `backlog`: 0 clean, 1 a finding, 2 CANNOT RUN."""
    if not backlog.is_file():
        print(f"CANNOT RUN: {backlog} not found — treat this as NOT RUN, not as a pass")
        return 2
    try:
        groups = load_groups(data)
    except DataUnreadable as e:
        print(f"CANNOT RUN: {e} — treat this as NOT RUN, not as a pass")
        return 2
    if not groups:
        print(f"CANNOT RUN: {data} holds no group — a zero over an unread population is not a finding")
        return 2

    try:
        all_nums, open_nums = load_rows(backlog.read_text(encoding="utf-8"))
    except Exception as e:                                    # noqa: BLE001
        print(f"CANNOT RUN: {backlog} could not be parsed: {e} — treat this as NOT RUN, not as a pass")
        return 2
    if not all_nums:
        print(f"CANNOT RUN: parsed 0 rows from {backlog} — the format moved")
        return 2

    problems = (claim_errors(groups, open_nums, all_nums) + duplicate_errors(groups)
                + index_errors(_index_words()))
    if problems:
        print(f"FAILED — {len(problems)} grouping problem(s) (policy: docs/backlog.md row #90):")
        for p in problems:
            print(f"  ✗ {p}")
        print("  A group is a CLAIM. If it cannot be wrong it is a tag; if it has one open member "
              "it is an item.")
        return 1
    print(f"group claims OK — {len(groups)} group(s), every one with a falsifier and "
          f"{MIN_OPEN}+ open members")
    return 0


def self_test() -> int:
    """The suite, inside `fixture_git.isolated()`: every `--self-test` runs isolated (backlog #382)."""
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
    ok = fail = 0

    # ⚠ `want: object`, not the inferred `bool`. With a bare `want=True` default a checker infers
    # `bool` and then rejects every case expecting a list or a count — which is most of them.
    def case(name: str, got, want: object = True) -> None:
        nonlocal ok, fail
        try:
            v = got() if callable(got) else got
        except Exception as e:                                # noqa: BLE001
            v = _raised(e)
        if v == want:
            ok += 1
            print(f"  ok     {name}")
        else:
            fail += 1
            print(f"  [FAIL] {name}: got {v!r}, want {want!r}")

    # backlog #798 r1 M2: the probe drives THIS runner with a case that raises, and reads the `[FAIL]` line the
    # runner printed back by `check-plan-code.parse_fail_names`'s rule (typed in `fixture_git`, so no import edge) —
    # so the old f-string back at the runner's `except` turns this case red. The probe's case is red by
    # construction, so the counters are restored around it. Compared to True; no case name holds the delimiter.
    _counts = (ok, fail)
    _attributes = __import__("fixture_git").runner_attributes_raise(lambda n, t: case(n, t, 1))
    ok, fail = _counts
    case("a raise whose message carries the got-delimiter still parses back to its case name (backlog #798)",
         lambda: _attributes, True)

    G = lambda t, f, x, m: (t, f, x, m)                       # noqa: E731
    ALL, OPEN = {1, 2, 3, 4}, {1, 2, 3}

    # ── rule 1: a falsifier must be present ────────────────────────────────────────────────
    case("a group with a falsifier and two open members passes",
         claim_errors([G("t", "f", "a member that is blue", [1, 2])], OPEN, ALL), [])
    case("an EMPTY falsifier is refused",
         len(claim_errors([G("t", "f", "", [1, 2])], OPEN, ALL)), 1)
    case("...and a whitespace-only falsifier is refused too — not just the empty string",
         len(claim_errors([G("t", "f", "   ", [1, 2])], OPEN, ALL)), 1)
    case("...and the message says what to do instead of just refusing",
         lambda: "make this a tag instead"
         in claim_errors([G("t", "f", "", [1, 2])], OPEN, ALL)[0])
    case("...and it names the group, so it can be found",
         lambda: "'t'" in claim_errors([G("t", "f", "", [1, 2])], OPEN, ALL)[0])

    # ── rule 2: fewer than two OPEN members ────────────────────────────────────────────────
    case("a group with one open member is refused",
         len(claim_errors([G("t", "f", "x", [1])], OPEN, ALL)), 1)
    case("...and the count in the message is the OPEN count, not the member count",
         lambda: "1 open member(s)"
         in claim_errors([G("t", "f", "x", [1, 4])], OPEN, ALL)[0])
    case("...so a group of two whose members are both CLOSED is refused",
         len(claim_errors([G("t", "f", "x", [4])], OPEN, ALL)), 1)
    case("a group with exactly two open members is accepted — the boundary is >=, not >",
         claim_errors([G("t", "f", "x", [1, 2])], OPEN, ALL), [])
    case("an EMPTY group is refused rather than ignored",
         len(claim_errors([G("t", "f", "x", [])], OPEN, ALL)), 1)

    # ── rule 3: a member must exist ────────────────────────────────────────────────────────
    case("a member that is not a row at all is refused",
         len(claim_errors([G("t", "f", "x", [1, 2, 99])], OPEN, ALL)), 1)
    case("...and the message names the missing number",
         lambda: "#99" in claim_errors([G("t", "f", "x", [1, 2, 99])], OPEN, ALL)[0])
    case("a CLOSED member is NOT a missing member — it exists, it is just done",
         claim_errors([G("t", "f", "x", [1, 2, 4])], OPEN, ALL), [])

    # ── the POPULATION is read, not assumed ────────────────────────────────────────────────
    # ⚠ A SECOND POPULATION, and `check-fixture-variation` is what asked for it BY NAME: every
    # case above passed the same `OPEN` and `ALL`, so no case could tell those two parameters
    # from constants, and any clause reading them was unguarded. Exempting was the other option
    # and would have been wrong — one value is not right here, it was just convenient.
    ALT_ALL, ALT_OPEN = {7, 8, 9}, {7, 8}
    case("the open set is READ — the same shape of group passes under a different population",
         claim_errors([G("t", "f", "x", [7, 8])], ALT_OPEN, ALT_ALL), [])
    case("...and with only one of its members open, that same group is refused",
         len(claim_errors([G("t", "f", "x", [7, 9])], ALT_OPEN, ALT_ALL)), 1)
    case("the all set is READ too — #1 exists in the other population and is missing from this one",
         lambda: "#1" in claim_errors([G("t", "f", "x", [7, 8, 1])], ALT_OPEN, ALT_ALL)[0])

    # ── the old shape is reported, not crashed on ──────────────────────────────────────────
    # ⚠ LAMBDAS, and the mutation run is what proved they had to be. Passed eagerly, the call is
    # evaluated BEFORE `case` runs, so when the shape guard is removed the `ValueError` escapes and
    # the whole suite DIES — red, but attributable to nothing. A case that dies from its defect is
    # weaker than one that reports it; inside a lambda the exception lands in `case`'s handler and
    # the failure carries this line's name.
    case("a three-field group is reported as a shape error, not an exception",
         lambda: len(claim_errors([("t", "f", [1, 2])], OPEN, ALL)), 1)
    case("...and the message says what the four fields are",
         lambda: "(title, framing, falsifier, members)"
         in claim_errors([("t", "f", [1, 2])], OPEN, ALL)[0])

    # ── duplicates across groups ───────────────────────────────────────────────────────────
    case("one item claimed by two groups is reported",
         len(duplicate_errors([G("a", "f", "x", [1]), G("b", "g", "y", [1])])), 1)
    case("...and the message names BOTH groups, since either could be the wrong one",
         lambda: all(s in duplicate_errors([G("a", "f", "x", [1]), G("b", "g", "y", [1])])[0]
                     for s in ("'a'", "'b'")))
    case("distinct membership is silent",
         duplicate_errors([G("a", "f", "x", [1]), G("b", "g", "y", [2])]), [])

    # ── rule 4: the index's words are pinned in two files ──────────────────────────────────
    # ⚠ THIS RULE EXISTS BECAUSE r1 REFUTED THE CLAIM IT REPLACES. "The index is outside GROUPS,
    # therefore the bin cannot return" was measured false: rewriting the dek into a framing claim
    # left every check green. This cannot judge the prose either — it makes rewording cost a
    # second edit, which is the honest limit and is said out loud in the docstring.
    case("matching index words are silent",
         index_errors((INDEX_TITLE, INDEX_DEK)), [])
    case("a retitled index is refused",
         len(index_errors(("Everything else", INDEX_DEK))), 1)
    case("a REWORDED dek is refused — this is the bin-returns-as-prose case",
         len(index_errors((INDEX_TITLE, "Instruments and habits, cheap individually."))), 1)
    case("...and the message says WHY it is pinned, not merely that it changed",
         lambda: "leftovers bin"
         in index_errors((INDEX_TITLE, "Instruments and habits."))[0])
    # ⚠ WHITESPACE IS NORMALISED. The dek is a wrapped implicit-concatenation literal, so a
    # re-wrap changes the newlines and nothing else. Failing on that would train people to
    # ignore this rule, which is the cry-wolf failure backlog #92 is filed about.
    case("a re-WRAPPED dek with identical words is NOT refused",
         index_errors((INDEX_TITLE, "  ".join(INDEX_DEK.split()))), [])
    case("both halves can fail at once, and both are reported",
         len(index_errors(("Other stuff", "Instruments and habits."))), 2)

    # ── the row reader: the ONE parser, over two tables of different widths (backlog #471 Task 4) ──
    # ⚠ A FIXTURE IS A TABLE, header and delimiter included: `gen-backlog-page.parse` reads rows only under a
    # declared `| # |` header, as it reads `docs/backlog.md`.
    # ⟳ backlog #471 Task 5: a fixture row leads its Status cell with its status word, as a migrated row does.
    H6 = "| # | Item | Touches | Size | Bundle | Status |\n|---|---|---|---|---|---|\n"
    H3 = "| # | Item | Status |\n|---|---|---|\n"
    SIX = H6 + "| 5 | item | touches | S | (tag) | open **OPEN** |"
    SIX_DONE = H6 + "| 6 | item | touches | S | (tag) | done ✅ **DONE** |"
    THREE = H3 + "| 7 | item | done ✅ done |"
    case("a six-column open row is read as open",
         lambda: load_rows(SIX), ({5}, {5}))
    case("a six-column closed row is read as closed",
         lambda: load_rows(SIX_DONE), ({6}, set()))
    case("a THREE-column row is read from the same end, so the narrow table works too",
         lambda: load_rows(THREE), ({7}, set()))
    # backlog #354's shape, one of the eight rows the retired reader counted open: its Status cell names an open
    # mark BEFORE its ✅, so `parse` closes it on the ✅ leading its ITEM cell; and the cell holds an escaped pipe,
    # so the retired reader's raw `line.split("|")[-2]` saw only the text after that pipe, found no ✅, and read
    # the row open. (All eight hold an escaped pipe in their Status cell; measured at 35f00dcc0.)
    # ⟳ backlog #471 Task 5: the item-tick reading is today's rule, so this row is PENDING — bound by its own pin (the
    # suite runs isolated, and the real record's pin for 354 is another line's); every other fixture row is worded.
    _r354 = "| 354 | ✅ (was 🟡) **T** | f | S | (tag) | 🟠 **OPEN — filed.** ✅ **FIXED** — `a \\| b` |"

    def _ticked_354():
        with _gen_rows()._BS.bound_pending({354: _gen_rows()._BS.row_pin(_r354)}):
            return load_rows(H6 + _r354)
    case("a row closed by its item tick alone is closed", _ticked_354, ({354}, set()))

    # A pipe inside code in a six-column Item cell, and a row of the three-column table, in one file; read at
    # two group sizes, so a reader that lost either row fails the two-member group and the three-member one.
    PIPE = "| 21 | 🟠 **Has a `a \\| b` pipe** | files | S | (tag) | open **OPEN** |\n"
    TWO_TABLES = (H6 + PIPE + "| 23 | 🟡 **Plain** | files | S | (tag) | open **OPEN** |\n\n"
                  + H3 + "| 22 | 🟢 **Narrow** | open **OPEN** |")

    def _two_sizes():
        all_n, open_n = load_rows(TWO_TABLES)
        return (all_n, open_n,
                claim_errors([G("t", "f", "x", [21, 22])], open_n, all_n),
                claim_errors([G("t", "f", "x", [21, 22, 23])], open_n, all_n))

    case("group claims read rows through the one parser", _two_sizes,
         ({21, 22, 23}, {21, 22, 23}, [], []))

    # ── plan Task 9 (explain wave 2, cut F′): the groups are read from the data file ─────────────
    # `check(backlog, data)` over a temporary backlog (rows 21-23 open, `TWO_TABLES`) and a data file written here.
    import contextlib
    import io
    import re
    import tempfile

    def _audit(data_obj, *, write=True):
        with tempfile.TemporaryDirectory() as td:
            bl, data = pathlib.Path(td) / "backlog.md", pathlib.Path(td) / "backlog-page.json"
            bl.write_text(TWO_TABLES, encoding="utf-8")
            if write:
                data.write_text(json.dumps(data_obj), encoding="utf-8")
            out = io.StringIO()
            with contextlib.redirect_stdout(out):
                rc = check(bl, data)
            return rc, out.getvalue()

    def _data(groups):
        return {"version": 1, "summaries": {}, "groups": groups, "answers": {}, "roots": {}, "depends": {},
                "notes": {}}

    def _grp(title, members):
        return {"title": title, "framing": "invented framing", "falsifier": "fails if invented", "members": members}

    def _planted():
        (crc, _c), (prc, pout) = (_audit(_data([_grp("Kept", [21, 22])])),
                                  _audit(_data([_grp("Kept", [21, 22]), _grp("Planted", [23])])))
        return crc, prc, "'Planted': 1 open member(s)" in pout
    case("behaviour 7: a group with one open member planted in the data file is refused, its control passes",
         _planted, (0, 1, True))

    def _refused(data_obj, write=True):
        rc, out = _audit(data_obj, write=write)
        line = next((ln for ln in out.splitlines() if ln.startswith("CANNOT RUN")), "")
        return rc, "backlog-page.json" in line, ("groups" in line) if write else ("not found" in line)
    case("behaviour 8: a data file without `groups` is CANNOT RUN, rc 2, naming the file and the key",
         lambda: _refused({k: v for k, v in _data([]).items() if k != "groups"}), (2, True, True))
    case("behaviour 8: no data file is CANNOT RUN, rc 2, naming the file as not found",
         lambda: _refused(None, write=False), (2, True, True))

    def _no_backlog():
        with tempfile.TemporaryDirectory() as td:
            out = io.StringIO()
            with contextlib.redirect_stdout(out):
                rc = check(pathlib.Path(td) / "no-backlog.md", DATA)
        return rc, "no-backlog.md not found" in out.getvalue()
    case("no backlog file is CANNOT RUN, rc 2, before the data file is judged", _no_backlog, (2, True))

    def _shape():
        with tempfile.TemporaryDirectory() as td:
            data = pathlib.Path(td) / "d.json"
            data.write_text(json.dumps(_data([{"title": "t", "framing": "f", "members": [21, 22]}])),
                            encoding="utf-8")
            groups = load_groups(data)
        return groups, claim_errors(groups, {21, 22}, {21, 22})[0].split(":")[0]
    case("load_groups: a group object missing a field reads as a short tuple, which rule 1's shape check reports",
         _shape, ([("t", "f", [21, 22])], "'t'"))

    def _malformed(field, value):
        """`check` over a data file whose one group carries `value` in `field`: (rc, the CANNOT RUN line names the
        file, the group and the field, the output holds no traceback)."""
        g = _grp("Bad", [21, 22])
        g[field] = value
        rc, out = _audit(_data([g]))
        line = next((ln for ln in out.splitlines() if ln.startswith("CANNOT RUN")), "")
        return rc, all(w in line for w in ("backlog-page.json", "'Bad'", field)), "Traceback" not in out
    case("r1 CX-M1: a group whose members is null is CANNOT RUN, rc 2, naming the file, the group and members",
         lambda: _malformed("members", None), (2, True, True))
    case("r1 CX-M1: a group whose members is an int is CANNOT RUN, rc 2, naming the file, the group and members",
         lambda: _malformed("members", 21), (2, True, True))
    case("r1 CX-M1: a group whose members list holds a string or a bool is CANNOT RUN, rc 2, naming members",
         lambda: [_malformed("members", [21, "22"]), _malformed("members", [21, True]),
                  _malformed("members", "21 22")], [(2, True, True)] * 3)
    case("r1 CX-M1: a group whose falsifier or framing is not a string is CANNOT RUN, rc 2, naming the field",
         lambda: [_malformed("falsifier", 7), _malformed("framing", ["x"])], [(2, True, True)] * 2)

    def _reflects_file(members):
        """`check` over a data file whose ONE group differs from every group in this repository's file: (rc, the
        group's title is in the finding). The verdict must come from the file handed, never the repository's own
        (r1 CL-L3)."""
        rc, out = _audit(_data([_grp("W2 temp-only group", members)]))
        return rc, "'W2 temp-only group'" in out
    case("r1 CL-L3: the verdict takes its group from the data file it is handed: a planted group this repository's "
         "file lacks",
         lambda: [_reflects_file([21, 22]), _reflects_file([23])], [(0, False), (1, True)])
    case("load_groups reads the shipped data file at docs/backlog-page.json: four-field groups, at least one",
         lambda: (DATA.relative_to(REPO).as_posix(), {len(g) for g in load_groups(DATA)}, bool(load_groups(DATA))),
         ("docs/backlog-page.json", {4}, True))

    _src = pathlib.Path(__file__).read_text(encoding="utf-8")
    _body = _src[:_src.index("def _self_test_body")]

    def _reads_generator(body):
        """(an attribute read of GROUPS, the `_gbp` import name, an indirect read by quoted name) in `body`."""
        indirect = re.compile(r"""(?:getattr\s*\((?:[^,()]|\([^()]*\))*,\s*|vars\s*\((?:[^()]|\([^()]*\))*\)\s*"""
                              r"""(?:\[\s*|\.get\s*\(\s*)|__dict__\s*(?:\[\s*|\.get\s*\(\s*))["'](?:ROOTS|DEPENDS|GROUPS)["']""")
        return (re.search(r"\.\s*GROUPS\b", body) is not None, '"_gbp"' in body,
                indirect.search(body) is not None)
    case("behaviour 9: nothing outside the suite reads GROUPS out of gen-backlog-page.py (by import or by text)",
         lambda: _reads_generator(_body), (False, False, False))
    case("r1 CL-L2: a planted getattr(_gbp, \"GROUPS\") or vars(mod)[\"GROUPS\"] turns behaviour 9's scan red",
         lambda: [_reads_generator(_body + '\n    x = getattr(_gbp, "GROUPS")\n')[2],
                  _reads_generator(_body + "\n    x = vars(_gen_rows())['GROUPS']\n")[2]], [True, True])
    case("r2 CL2-L1: a planted attribute read, gbp.GROUPS or mod . GROUPS, turns behaviour 9's scan red",
         lambda: [_reads_generator(_body + "\n    x = gbp.GROUPS\n")[0],
                  _reads_generator(_body + "\n    x = mod . GROUPS\n")[0]], [True, True])

    print(f"\n{ok}/{ok + fail} passed")
    if ok + fail != 47:
        print(f"  [DRIFT] the docstring declares 47 cases; the suite ran {ok + fail}")
        return 1
    return 1 if fail else 0


if __name__ == "__main__":
    sys.exit(main())
