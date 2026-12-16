#!/usr/bin/env python3
"""Does a backlog row still say OPEN about work that already merged? (backlog #98)

WHY THIS EXISTS
---------------
Row 88's status cell was 1422 characters reading "OPEN — filed 2026-09-03, not started" while
`gh pr view 224` said MERGED and `git log` carried the squash titled with the row's own subject,
verbatim. A session trusting the row would have rebuilt shipped work; the one that caught it was
saved by cross-checking `gh` on a hunch, not by any rule.

⭐ WHY NOTHING ALREADY CATCHES IT — this is the part worth understanding, not the symptom.
`check-docs.py` DOES enforce a consistency rule here, and it fires: "item #97 is CLOSED (its
Status cell has ✅) but still leads with 🟠". But that rule compares the SEVERITY MARKER to the
STATUS CELL, and both fields live INSIDE THE ROW. When a row is stale, the marker and the status
agree with each other perfectly and disagree only with GIT — so every internal check passes.

The existing gate is ONE-DIRECTIONAL: it sees closed-but-marked-open and is structurally blind
to shipped-but-recorded-open. Same shape as backlog #95 (the banner detector saw
banner-without-plan, was blind to plan-without-banner) and the same shape as "a green check over
the wrong subject": the check is real, runs, and passes, over a subject that cannot express the
failure. This script supplies the missing direction by comparing the row against something
OUTSIDE it.

FIVE MEASURED INSTANCES, none caught by a machine:
    #88, #97   2026-09-06, found while choosing the next item in a bundle
    #81, #99   2026-09-09, found while answering "what is the status of this bundle?"
    #82        2026-09-09, found by THIS RULE before this script existed — see below

⛔ IT WARNS. IT DOES NOT BLOCK, and that was settled by measurement rather than taste.
Backlog #56 already carries the verdict for this whole class of check — comparing the written
record against git: "Do NOT rebuild the reconciliation as a gate: it fires on every docs-only
commit and gets disabled." A blocking gate on a docs-only mismatch is the thing that gets
switched off, at which point the guard is worse than none because its presence implies coverage.

⚠ WARN-ONLY IS A REAL RISK HERE and the mitigation is stated rather than assumed: this runs in
CI, where the output IS the durable record. It needs no separate log (unlike the warn-only banner
detector, which observes a session nobody re-reads). If this ever moves to a context with no
retained output, it needs a log before it can be trusted.

THE DISCRIMINATOR, AND THE MEASUREMENT THAT CHOSE IT
----------------------------------------------------
⛔ THE OBVIOUS RULE IS WRONG, AND MEASURING IS THE ONLY WAY THAT SHOWS. Backlog #98 proposes
"extract the item ids their messages name". Measured over 1,497 commits on the default branch:

    ANY occurrence of `(backlog #N)`     18 ids matched, would fire on 10   ← 56% false
    `(backlog #N)` at the SUBJECT TAIL    7 ids matched, would fire on  1   ← the real one

The token means "this commit TOUCHED item N", not "this commit CLOSED item N". `(backlog #17)`
appears twice and #17 is a large open design item; `docs(backlog #53): …` is a FILING commit.
Firing on those is exactly what row #98 warns against in its own text — "a false positive here is
worse than the gap, because it would train the reader to skip the gate".

What separates them is WHERE the token sits. A closing squash puts it at the END of the subject,
optionally followed by GitHub's ` (#PR)`:

    "One renderer for four pages: the inline markup seam (backlog #71) (#180)"   CLOSES
    "docs(backlog #53): the commit-drift residue, filed with a trigger"          FILES

⚠ THIS IS A HEURISTIC OVER A CONVENTION, not a proof, and it fails in one known direction: a
close whose subject does NOT end with the token is invisible here. That is the honest residue —
the check is a floor on detection, never a ceiling. It is stated so nobody reads a clean run as
"every row is current".

⛔ EXTENDING THIS TO A HEAD-FORM SUBJECT WAS PROPOSED AND REJECTED — the user's decision, 2026-09-09.
It is recorded HERE because this docstring is where the next person will propose it again, and the
measurement that refuses it is two lines long.

The gap above was first hit in practice by row #91: PR #269's subject LEADS with "Backlog #91 —",
so this check returned rc=0 over a row that had been stale for two days (three ways over, in fact).
The obvious repair is to ALSO match an id at the START of a subject. Measured against master, that
fires on FILING commits, which is the same 56%-false direction the table above already priced:

    "File backlog #85 (three fence scanners) — and repair a landmine PR #206 shipped …"   FILES
    "File backlog #99 — a paused plan kept ticking, with the Stop guard disarmed"         FILES

Both lead with an id and close nothing. So the residue stays a residue ON PURPOSE: an honest floor
is worth more than a gate the reader learns to skip. Row #91 was corrected by hand in PR #278.

FIRST LIVE RUN FOUND A REAL ONE. Applied to master 2026-09-09 the rule fired on exactly one id,
#82, and it is a TRUE positive verified by hand: commit `3ec912f6` "The gate reads the store, not
a patch — so it can finally judge a reference (backlog #82) (#232)", PR #232 MERGED 2026-09-06
with +412 lines into `check-dashboard-entry.py`, whose `:1278` reads "the referential half needs
the STORE, not the patch (backlog #82)" — while row 82 still said "OPEN … this row is the
referential half only".

EXIT SEMANTICS, in all three directions
    0  ran, and either found nothing or WARNED (warn-only: findings do not fail the build)
    2  CANNOT RUN — and this is a FAILURE, never a quiet pass. Raised when the backlog is
       missing or unparseable, when git is absent or the clone is SHALLOW (a shallow clone sees
       fewer commits and would report a confident, smaller answer), or when the scan matched
       ZERO closing tokens, because a zero over an empty corpus is not a finding.

Usage:
    python3 scripts/check-backlog-closure.py
    python3 scripts/check-backlog-closure.py --self-test  # 22 cases
"""
from __future__ import annotations

import functools
import importlib.util
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BACKLOG = ROOT / "docs" / "backlog.md"

# ⚠ ANCHORED AT THE SUBJECT TAIL. `\(#\d+\)` is GitHub's squash suffix and is OPTIONAL because a
# direct commit has none. Chosen by measurement, not by taste — see the docstring's table.
CLOSING = re.compile(r"\(backlog #(\d+)\)(?:\s*\(#\d+\))?\s*$")

# ⚠ A ROW'S CLOSEDNESS IS READ BY `gen-backlog-page.parse`, the one row parser every page reads (backlog #471
# Task 4). This file used to carry its own reader — a `^\| (\d+) ` regex and the Item cell's first character —
# which read OPEN rows that `parse` reads closed (backlog #14's shape: ✅ in the Status cell under a bare-severity
# Item cell) and never matched a number cell without exactly one space. A second reader of one state drifts.
GEN = ROOT / "scripts" / "gen-backlog-page.py"


@functools.lru_cache(maxsize=1)
def _gen():
    """`gen-backlog-page`, imported by path as `goal-tree._sibling` does (a hyphenated name cannot be imported)."""
    spec = importlib.util.spec_from_file_location("_gbp_closure", GEN)
    if spec is None or spec.loader is None:                      # pragma: no cover - unreachable
        raise RuntimeError(f"cannot import {GEN}")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def closing_ids(subjects: list[str]) -> dict[str, str]:
    """Item ids whose CLOSING token sits at the tail of a commit subject -> that subject.

    Pure: takes subjects, touches no git. Keeping the RULE callable without the FETCH is why the
    self-test can run in CI without a repository — the recorded shape where three ratchets went
    eight days untestable because their entry point needed a live service.
    """
    found: dict[str, str] = {}
    for s in subjects:
        m = CLOSING.search(s.strip())
        if m:
            found.setdefault(m.group(1), s.strip())
    return found


def row_markers(text: str) -> dict[str, bool]:
    """Item id -> whether `gen-backlog-page.parse` reads its row closed.

    ⚠ It RAISES the parser's `ShapeError` on a table the parser refuses, rather than skipping rows: a row
    nobody can read is not an open row, and `main` reports it as CANNOT RUN."""
    return {str(r["num"]): r["closed"] for r in _gen().parse(text.split("\n"))}


def findings(closes: dict[str, str], markers: dict[str, bool]) -> tuple[list[str], list[str]]:
    """(stale, orphaned) — rows recorded open despite a close, and ids naming no row.

    An ORPHANED id is reported separately and never as staleness: a commit naming an id that no
    longer has a row is a different problem, and folding the two together would let one hide in
    the other's count.
    """
    stale, orphan = [], []
    for item in sorted(closes, key=int):
        if item not in markers:
            orphan.append(item)
        elif not markers[item]:
            stale.append(item)
    return stale, orphan


def _git(*args: str) -> tuple[int, str]:
    try:
        p = subprocess.run(["git", *args], cwd=ROOT, capture_output=True, text=True, timeout=60)
    except (OSError, subprocess.SubprocessError) as exc:
        # ⚠ NOT a fail-open handler: it converts an unavailable instrument into CANNOT RUN,
        # which the caller turns into exit 2. It never returns a success verdict.
        return 127, str(exc)
    return p.returncode, p.stdout


def cannot_run(reason: str) -> int:
    print(f"CANNOT RUN — {reason} Treat this as NOT CHECKED.", file=sys.stderr)
    return 2


def main() -> int:
    if not BACKLOG.exists():
        return cannot_run(f"{BACKLOG.relative_to(ROOT)} does not exist.")
    try:
        markers = row_markers(BACKLOG.read_text(encoding="utf-8"))
    except Exception as exc:  # noqa: BLE001 - NOT fail-open: an unreadable backlog is CANNOT RUN (exit 2)
        return cannot_run(f"{BACKLOG.relative_to(ROOT)} could not be parsed: {exc}")
    if not markers:
        return cannot_run("the backlog parsed to ZERO rows, so nothing could be compared.")

    rc, shallow = _git("rev-parse", "--is-shallow-repository")
    if rc != 0:
        return cannot_run("git could not be run, so no commit could be read.")
    if shallow.strip() == "true":
        return cannot_run(
            "this is a SHALLOW clone. It would see fewer commits and report a smaller, "
            "confident answer. Re-run with full history (CI uses fetch-depth: 0)."
        )

    rc, out = _git("log", "--format=%s", "HEAD")
    if rc != 0:
        return cannot_run("`git log` failed, so no commit subject could be read.")
    subjects = [s for s in out.split("\n") if s.strip()]
    closes = closing_ids(subjects)
    if not closes:
        return cannot_run(
            f"scanned {len(subjects)} commit subject(s) and matched ZERO `(backlog #N)` closing "
            "tokens. Either the history is not this repo's, or the convention has lapsed — "
            "a zero over an empty corpus is not a clean result."
        )

    stale, orphan = findings(closes, markers)
    print(f"backlog closure: {len(subjects)} subject(s) scanned, "
          f"{len(closes)} closing token(s), {len(markers)} row(s) read")
    for item in orphan:
        print(f"  ? #{item}: a commit closes it, but no row with that id exists")
        print(f"      {closes[item]}")
    for item in stale:
        print(f"  ⚠ #{item}: MERGED but its row's status is not `done`")
        print(f"      {closes[item]}")
    if stale or orphan:
        # ⛔ WARN-ONLY BY DESIGN (backlog #56's measured verdict). Exit 0 with findings printed.
        print(f"\nWARN — {len(stale)} row(s) may be stale, {len(orphan)} orphaned id(s). "
              "Not a failure: this is hygiene, and a blocking gate on a docs-only mismatch is "
              "the thing backlog #56 measured getting switched off.")
    else:
        print("ok — every id closed by a commit has a row that reads closed")
    return 0


# ─── self-test ────────────────────────────────────────────────────────────────────────────────
def _self_test() -> int:
    """The suite, inside `fixture_git.isolated()`: every `--self-test` runs isolated (backlog #382)."""
    import fixture_git
    with fixture_git.isolated():
        return _self_test_body()


def _self_test_body() -> int:
    ok = fail = 0

    def case(name: str, got, want) -> None:
        nonlocal ok, fail
        if got == want:
            ok += 1
        else:
            fail += 1
            print(f"[FAIL] {name}: got {got!r}, want {want!r}")

    # ── the discriminator: what counts as a CLOSING token ──────────────────────────────────
    case("subject tail matches", closing_ids(["Some seam (backlog #71)"]), {"71": "Some seam (backlog #71)"})
    case("squash suffix still matches",
         list(closing_ids(["A thing (backlog #97) (#230)"])), ["97"])
    case("trailing whitespace tolerated", list(closing_ids(["A thing (backlog #12)   "])), ["12"])
    # ⚠ THE FALSE-POSITIVE GUARD. Measured: firing on ANY occurrence gave 10 false fires of 18.
    case("a FILING prefix does NOT match", closing_ids(["docs(backlog #53): the residue, filed"]), {})
    case("mid-subject mention does NOT match",
         closing_ids(["fix (backlog #17) then more words"]), {})
    case("a body-only mention does NOT match (subjects only reach here)",
         closing_ids(["unrelated subject"]), {})
    case("no token at all", closing_ids(["chore: tidy"]), {})
    case("first subject wins for a repeated id",
         closing_ids(["newer (backlog #5)", "older (backlog #5)"])["5"], "newer (backlog #5)")
    case("two ids both collected", sorted(closing_ids(["a (backlog #1)", "b (backlog #2)"])), ["1", "2"])

    # ── reading closedness through the ONE row parser (backlog #471 Task 4) ───────────────
    # ⚠ A FIXTURE IS A TABLE, header and delimiter included: `gen-backlog-page.parse` reads rows only under a
    # declared `| # |` header, exactly as it reads `docs/backlog.md`, and refuses a block that opens with anything else.
    # ⟳ backlog #471 Task 5: each fixture row leads its Status cell with its status word, as a migrated row does;
    # the suite runs isolated, so the row is read by the word (closed = `done`), never by today's markers.
    HEAD = "| # | Item | Touches | Size | Bundle | Status |\n|---|---|---|---|---|---|\n"
    NORMAL = HEAD + "| 71 | ✅ (was 🟠) **Done thing** | files | M | (tag) | done ✅ CLOSED |"
    OPENR = HEAD + "| 82 | 🟡 **Open thing** | files | S | (tag) | open **OPEN — filed** |"
    WIDE = HEAD + "| 103 | 🟠 **Has a `a \\| b` pipe** | files | S–M | (tag) | open **OPEN** |"
    case("closed marker read", row_markers(NORMAL), {"71": True})
    case("open marker read", row_markers(OPENR), {"82": False})
    # ⚠ THE ROW-WIDTH CASE. A literal `|` inside backticks makes this row parse WIDER; the marker
    # must still be read, because a positional read silently reads another column.
    case("a WIDER row still yields its marker", row_markers(WIDE), {"103": False})
    case("non-row lines ignored", row_markers("# heading\ntext\n"), {})
    # ⚠ CATCHES rather than dies, so the case is the named observer of the refusal. A row too short for its
    # header is no longer skipped in silence: the parser REFUSES it (`ShapeError`), and `main` turns that into
    # CANNOT RUN — a row nobody can read is not a row that is open.
    def _short_row():
        try:
            return row_markers(HEAD + "| 9 |")
        except Exception as exc:  # noqa: BLE001 - the raise IS the observation, not a swallow
            return f"raised {type(exc).__name__}"

    case("a too-short row is refused, not read", _short_row(), "raised ShapeError")
    # backlog #14's shape: closed by ✅ in its STATUS cell under a bare-severity Item cell. The retired reader took
    # the Item cell's first character and read it OPEN, so a merged subject closing it was warned as stale.
    ROW14 = HEAD + "| 14 | 🟡 **Closed in its status** | files | S | (tag) | done ✅ FIXED — PR #40 |"
    case("closure is read from the one parser",
         (row_markers(ROW14), findings({"14": "Close it (backlog #14) (#40)"}, row_markers(ROW14))),
         ({"14": True}, ([], [])))
    # A pipe inside code in the Item cell, and a number cell the retired `^\| (\d+) ` regex (exactly one space)
    # never matched: both read, by the parser that reads the page.
    MISSED = (HEAD + "| 104 | 🟠 **Has a `a \\| b` pipe** | files | S | (tag) | done ✅ FIXED |\n"
              + "|105| 🟡 **Tight number cell** | files | S | (tag) | open **OPEN** |")
    case("closure reads rows the old regex missed", row_markers(MISSED), {"104": True, "105": False})

    # ── the verdict ────────────────────────────────────────────────────────────────────────
    case("closed row is quiet", findings({"71": "s"}, {"71": True}), ([], []))
    case("open row is flagged stale", findings({"82": "s"}, {"82": False}), (["82"], []))
    case("missing row is ORPHANED, not stale", findings({"99": "s"}, {"71": True}), ([], ["99"]))
    case("stale ids come back in numeric order",
         findings({"9": "s", "10": "s"}, {"9": False, "10": False})[0], ["9", "10"])

    # ⭐ BACKLOG #98's OWN FALSIFIER, quoted from the row: "restore row 88's stale wording and the
    # check must FAIL naming #88 specifically; against the corrected wording it must pass."
    STALE_88 = HEAD + "| 88 | 🟡 **A /brief page outlives its session** | f | S | (tag) | open **OPEN — not started** |"
    FIXED_88 = HEAD + "| 88 | ✅ (was 🟡) **A /brief page outlives its session** | f | S | (tag) | done ✅ FIXED — PR #224 |"
    CLOSE_88 = {"88": "A /brief page can be answered tomorrow (backlog #88) (#224)"}
    case("FALSIFIER: stale row 88 fires, naming #88",
         findings(CLOSE_88, row_markers(STALE_88)), (["88"], []))
    case("FALSIFIER: corrected row 88 is quiet",
         findings(CLOSE_88, row_markers(FIXED_88)), ([], []))

    print(f"\n{ok}/{ok + fail} passed")
    return 1 if fail else 0


if __name__ == "__main__":
    if "--self-test" in sys.argv:
        sys.exit(_self_test())
    sys.exit(main())
