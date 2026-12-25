#!/usr/bin/env python3
"""Did the turn just completed show the reader a bare `#N`?

    python3 scripts/check-transcript-references.py --decide   # reads a Stop-hook payload on stdin
    python3 scripts/check-transcript-references.py --self-test # 29 cases

WHY THIS EXISTS (owner's decision, 2026-10-20)
----------------------------------------------
`check-reference-namespace.py` enforces "qualify the namespace" across 14 reader-facing FILES.
The owner asked whether the transcript was covered too, and it was not — not by a decision like
the other exclusions, each of which is named in that file with a reason, but by OMISSION: its
`SCOPE` is a tuple of repo-relative paths and the transcript lives in `~/.claude/projects/`, so
it was never in the frame.

⭐ MEASURED on the session that prompted this, using that guard's OWN predicates over the
transcript's assistant text: **64 bare references against 10 qualified** — a worse ratio than the
files, on the surface the human reads LIVE. The owner's words were *"when I see bare #N, it is
confusing to me"*, and they had already had to ask twice in one session which namespace a number
belonged to.

⛔ AND IT INVERTS THE 2026-08-27 VERDICT ONLY ON THIS SURFACE, WHICH IS WHY IT IS NOT A
RE-LITIGATION. That verdict — *"do not script it; the property is semantic"* — was measured over
DOCUMENTS, where ~90% of bare `#N` are titles and ordinals (`Phase 6 #1`, `#54(a)`). Prose written
to a human contains almost none of those: the first five firings in the measured sample were
`#321 #323 #324 #325`, every one a real cross-namespace reference. The false-positive population
that killed the idea for documents is largely absent here. ⚠ That is an ARGUMENT FROM ONE SESSION,
not a corpus, which is exactly why this ships WARN-ONLY and logs every firing: the log is how the
false-positive rate becomes knowable instead of asserted.

ONE RULE, ONE PLACE — THIS FILE PARSES NOTHING AND DEFINES NOTHING
------------------------------------------------------------------
Both halves are IMPORTED from the modules that own them, because a second implementation of a rule
is this repository's most-measured defect (17 instances):

  * the REFERENCE rule — `BARE`, `QUALIFIER`, and the inline-code quotation exemption — from
    `check-reference-namespace.py`. If that file's vocabulary grows a word, this guard grows it too,
    in the same commit, with no action.
  * the TRANSCRIPT reader — `transcript_records`, `windows`, `judged_window`, `texts_of` — from
    `check-banner-armed.py` (whose READ is `bounded_read.py`'s since PR #440 r2), which already reads
    this exact file from this exact hook and has paid for the subtleties: one turn of latency (the live
    turn's final assistant message is not flushed when a Stop hook fires), and judging the last
    NON-LIVE window rather than stepping back N.

WARN-ONLY, AND THE CHANNEL QUESTION ANSWERED RATHER THAN ASSUMED
-----------------------------------------------------------------
It reports; it never blocks. `a-gates-channel-can-be-weaker-than-the-gate` says to ask of every
gate *"WHERE does the failure land, and does a human read that place?"* — its measured case being a
refusal printed to hook stdout, which `CLAUDE.md` states is "shown to the assistant and not reliably
to the user", so eight defects accumulated while a HARD gate fired into silence.

⛔⛔ WHAT THIS SECTION CLAIMED WAS FALSE OF BOTH THE CODE AND THE CALLER, AND IT MADE THE WHOLE
GUARD INERT FOR A DAY — r4 CLAUDE H1, 2026-10-21. It read: *"HERE THE ANSWER INVERTS, AND THAT IS
WHY STDOUT IS THE RIGHT CHANNEL. […] The actor who must change is the ASSISTANT, and hook stdout
reaches exactly the assistant."* Two measured refutations:

  * THIS MODULE NEVER WRITES TO STDOUT. Both prints in `run_decide` carry `file=sys.stderr`, and
    there is no stdout print anywhere outside `--self-test`. The section argued for a channel the
    code does not use — so it was a claim about intent, read as a claim about behaviour.
  * THE CALLER THEN MUTED THE CHANNEL THAT DOES EXIST. `block-idle-stop.sh` invoked this with
    `|| true` and never captured the rc, so quiet, FIRED, CANNOT RUN and an uncaught crash all
    produced `exit 0` — the code that wrapper's own contract header defines as *"allows the stop
    SILENTLY"*. Executed with the sibling observers stubbed to 0: `exit 0`, stdout 0 bytes, the
    warning stranded on stderr where nothing surfaced it.

⛔ THE HONEST STATEMENT, WHICH IS ALL THAT IS CLAIMED NOW: the channel is **stderr**, surfaced by
the wrapper as a warning — ⟳ backlog #756: exit 0 with a JSON `systemMessage`, or stderr under `exit 1` when
anything beside it failed — and the reader there is
the HUMAN — the same auditor the sibling observers reach, by the same mechanism. ⚠ NO CLAIM IS MADE
THAT HOOK STDOUT REACHES THE ASSISTANT. It may; it is not measured here, and an unverified channel
claim is precisely what failed above. The actor-vs-channel question this section was named for is
therefore OPEN, not answered: the human still relays the correction. Warn-only is unchanged.

Two consequences are still real and are not hidden:
  * ONE TURN OF LATENCY, inherited from the reader: the nudge arrives after the human has already
    read the message. This guard cannot prevent the first occurrence, only the next one.
  * A warning nobody must act on has failed in this repository before. So every firing is APPENDED
    to `.claude/transcript-reference-warnings.log`, which is the durable channel and the only way
    the false-positive rate becomes measurable instead of argued.

FAILS CLOSED ON ITS OWN BLINDNESS
----------------------------------
No transcript, an unreadable one, or a payload without `transcript_path` is CANNOT RUN (rc=2),
never a quiet pass. NO SUBJECT — the first turn of a session — is quiet and distinct from both.
"""
from __future__ import annotations

import argparse
import importlib.util
import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
LOG = ROOT / ".claude" / "transcript-reference-warnings.log"
# ⛔ backlog #756 r1 (X1/F1): THE WARNING CODE IS 3, NOT 1. Python exits 1 on ANY crash — a SyntaxError, a
# conflict marker, an ImportError, `sys.exit(1)` — so a warning on 1 could not be told from a broken observer.
# `block-idle-stop.sh` counts ONLY 3 (with output) as a warning; every 1 is a FAILURE there.
WARN = 3


def _owner(stem: str):
    """Import a sibling guard by path. Hyphens make these un-importable by name."""
    spec = importlib.util.spec_from_file_location(
        stem.replace("-", "_"), ROOT / "scripts" / f"{stem}.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def bare_references(text: str) -> list[tuple[str, str]]:
    """PURE given the owners. -> [(token, the line it sits on)] for every UNQUALIFIED `#N`.

    ⛔ The three clauses are the reference guard's, not this file's: the `BARE` pattern with its
    lookbehind, the adjacent-`QUALIFIER` exemption, and inline-code quoting. Restating any of them
    here would create the second copy that drifts.
    """
    crn = _owner("check-reference-namespace")
    out: list[tuple[str, str]] = []
    for line in text.split("\n"):
        for m, head in crn.keys(line):  # backlog #943: every key of a slash list; its qualifier stands before its head
            before = line[max(0, head - 40):head]
            if crn.QUALIFIER.search(before.lower()):
                continue
            if line[:m.start()].count("`") % 2 == 1:      # a quotation, not a reference
                continue
            out.append((m.group(0), line.strip()))
    return out


def judge(payload: "str | bytes") -> tuple[int, str, list[tuple[str, str]]]:
    """-> (rc, message, findings). rc 0 quiet | WARN (3) fired (warn-only) | 2 CANNOT RUN."""
    cba = _owner("check-banner-armed")
    # ⛔ backlog #357(1)(2), #331(a), PR #440 r1 X1/m1, r2: the payload and transcript are read ONCE, by the turn
    # rule's owner, whose reader is `bounded_read`'s. A transcript with no record, or a corrupt record anywhere but
    # a torn last line, is CANNOT RUN there — never the quiet pass it was here (backlog #331(a), (e)).
    _data, records, why = cba.transcript_records(payload)
    if records is None:
        return 2, f"CANNOT RUN — {why}", []
    try:
        window = cba.judged_window(cba.windows(records))
    except Exception as exc:
        # ⛔ backlog #152 r1: unguarded, anything the borrowed turn rule raised left as exit 1 — then the warning code.
        return 2, f"CANNOT RUN — the turn rule raised {type(exc).__name__}: {exc}", []
    if window is None:
        return 0, "no completed turn to judge yet", []

    findings: list[tuple[str, str]] = []
    for text in cba.texts_of(window.body):
        findings.extend(bare_references(text))
    if not findings:
        return 0, "the last completed turn qualified every reference it showed", []
    return WARN, (f"{len(findings)} bare reference(s) shown to the reader in the last turn — "
               f"a number alone does not say WHICH namespace"), findings


def run_decide(payload: "str | bytes", log: pathlib.Path | None = None) -> int:
    """⛔ `log` IS A DEFAULTED PARAMETER so a case can drive this without appending to the real
    log. An instrument that edits the repository it measures is backlog #326, and a self-test that
    writes a firing into the evidence file would corrupt the very rate this guard exists to make
    measurable."""
    log = LOG if log is None else log
    rc, message, findings = judge(payload)
    if rc == 2:
        print(f"[transcript-references] {message}", file=sys.stderr)
        return 2
    if rc == 0:
        return 0
    seen: list[str] = []
    for token, line in findings:
        if token not in seen:
            seen.append(token)
    print(f"⚠ [transcript-references] {message}: {', '.join(seen[:10])}"
          f"{' …' if len(seen) > 10 else ''} — write `backlog #N`, `PR #N`, `round N`.",
          file=sys.stderr)
    try:                                   # the durable channel; stdout alone has reached nobody
        log.parent.mkdir(parents=True, exist_ok=True)
        with log.open("a") as fh:
            for token, line in findings:
                fh.write(json.dumps({"token": token, "line": line[:200]}) + "\n")
    except OSError:
        pass                               # a log that cannot be written must not break a turn
    return WARN


def transcript_for(td: str, first: str, second: str) -> str:
    """Build a two-turn transcript and return the hook payload naming it. Test-only."""
    import uuid
    p = pathlib.Path(td) / f"{uuid.uuid4().hex}.jsonl"
    def user(text):
        return {"type": "user", "message": {"role": "user", "content": text}}
    def assistant(text):
        return {"type": "assistant",
                "message": {"role": "assistant", "content": [{"type": "text", "text": text}]}}
    recs = [user("go"), assistant(first), user("again"), assistant(second)]
    p.write_text("".join(json.dumps(r) + "\n" for r in recs))
    return json.dumps({"transcript_path": str(p)})


def self_test() -> int:
    """The suite, inside `fixture_git.isolated()`: every `--self-test` runs isolated (backlog #382)."""
    import fixture_git
    with fixture_git.isolated():
        return _self_test_body()


def _self_test_body() -> int:
    import tempfile
    cases = failed = 0

    def case(name: str, got, want=True) -> None:
        nonlocal cases, failed
        cases += 1
        if got != want:
            failed += 1
            print(f"  [FAIL] {name}: got {got!r} want {want!r}")

    # ── the rule is the OWNER'S, so these cases pin the COMPOSITION, not a copy of it ──
    # backlog #152 r1 (Claude M1): the borrowed turn rule ran unguarded here too — exit 1, then the warning code.
    def _tr_rule_raises():
        class _B:
            @staticmethod
            def transcript_records(payload): return {}, [{"type": "user"}], ""
            @staticmethod
            def windows(recs): raise AttributeError("'str' object has no attribute 'get'")
            @staticmethod
            def judged_window(wins): return wins[-1]      # present, so the raise is the RULE's, not the fake's
        with tempfile.TemporaryDirectory() as d:
            tp = pathlib.Path(d) / "t.jsonl"; tp.write_text('{"type": "user"}\n')
            real = globals()["_owner"]; globals()["_owner"] = lambda name: _B
            try:
                return judge(json.dumps({"transcript_path": str(tp)}))[0]
            finally:
                globals()["_owner"] = real
    try:
        _tr_rc = _tr_rule_raises()
    except Exception as exc:                           # noqa: BLE001 — a crash is a NAMED red, not a dead suite
        _tr_rc = f"RAISED {type(exc).__name__}"
    case("⭐ a raising turn rule is CANNOT RUN (2), never the warning code (backlog #152 r1)", _tr_rc, 2)
    case("⭐ a bare #N in assistant prose is DETECTED",
         [t for t, _ in bare_references("see #291 for the redesign")], ["#291"])
    case("...and a QUALIFIED one is not",
         bare_references("see backlog #291 for the redesign"), [])
    case("the ordinal slack the owner grants is inherited, not re-implemented",
         bare_references("Phase 6 #1 is next"), [])
    case("the inline-code QUOTATION exemption is inherited too",
         bare_references("never write a bare `#39` in prose"), [])
    case("`deliverable #2` passes, which only holds if the OWNER's vocabulary is used",
         bare_references("this is deliverable #2 work"), [])
    case("several on one line are each reported",
         len(bare_references("answers #321, #323 and #325")), 3)
    case("backlog #943: every key of a slash-joined list is read, and a qualifier before the list covers each",
         ([t for t, _ in bare_references("answers #321/#323")], bare_references("answers backlog #321/#323/#325")),
         (["#321", "#323"], []))
    case("backlog #943 r1: a URL fragment list reads nothing; a four-digit head is a key and its qualifier covers the list",
         ([t for t, _ in bare_references("see https://example.com/#12/#13 and docs/#12/#13")],
          [t for t, _ in bare_references("see #1000/#1001")], bare_references("see backlog #1000/#1001"),
          bare_references("x#1234/#5 v1#1234/#5 ##1234/#5")),
         ([], ["#1000", "#1001"], [], []))
    case("backlog #945: a URL fragment after `=`, `?` or `&` reads nothing and heads no list; `x = #12` is still a key",
         (bare_references("see https://example.com/?q=#12/#13, https://example.com/?#14 and https://example.com/?a&#15"),
          [t for t, _ in bare_references("x = #12 and y=#16/#17")]),
         ([], ["#12", "#16", "#17"]))
    case("the finding carries the LINE, so the reader can see the context",
         bare_references("answers #321 now")[0][1], "answers #321 now")


    # ⛔ PR #440 r1 + r2: EVERY hostile input any round found, through the REAL `--decide` as the hook runs it.
    # The list is `bounded_read.hostile_payloads`'s, shared by the three transcript guards.
    def _hostile_cli():
        br = _owner("bounded_read")
        with tempfile.TemporaryDirectory() as d:
            me = [str(pathlib.Path(__file__).resolve())]
            return [br.run_cli(me + ["--decide"], b) for _, b in br.hostile_payloads(pathlib.Path(d))]
    try:
        _hostile = _hostile_cli()
    except Exception as exc:                       # noqa: BLE001 — a crash is a NAMED red, not a dead suite
        _hostile = f"RAISED {type(exc).__name__}"
    case("⭐ r1+r2: every hostile payload — NUL, number, bad bytes, non-objects, 200,000-deep, FIFO, directory, a "
         "corrupt mid-transcript record — is CANNOT RUN through --decide: rc 2, no traceback, no hang",
         isinstance(_hostile, list) and len(_hostile) >= 14 and set(_hostile) == {(2, False)})
    # ⛔ PR #440 r3 C4: rc 2 above is also what a DROPPED S_ISREG check gives (a writer-less FIFO reads as empty),
    # so the case above passes for an ambient reason on these three. This one asserts the refusal's REASON.
    def _non_regular_cli():
        br = _owner("bounded_read")
        with tempfile.TemporaryDirectory() as d:
            me = [str(pathlib.Path(__file__).resolve()), "--decide"]
            return [br.run_cli_naming(me, b, br.NOT_REGULAR) for _, b in br.non_regular_payloads(pathlib.Path(d))]
    try:
        _non_regular = _non_regular_cli()
    except Exception as exc:                       # noqa: BLE001 — a crash is a NAMED red, not a dead suite
        _non_regular = f"RAISED {type(exc).__name__}"
    case("⭐ r3 C4: a transcript_path that is not a regular file — a FIFO, a directory, /dev/zero — is refused through --decide BY NAME, never read as empty and refused for something else",
         isinstance(_non_regular, list) and len(_non_regular) == 3 and set(_non_regular) == {(2, False, True)})
    # ── payload handling: CANNOT RUN is distinct from QUIET ──
    case("no transcript_path is CANNOT RUN", judge("{}")[0], 2)
    case("a non-JSON payload is CANNOT RUN", judge("not json")[0], 2)
    case("an unreadable transcript is CANNOT RUN",
         judge(json.dumps({"transcript_path": "/nonexistent/x.jsonl"}))[0], 2)

    with tempfile.TemporaryDirectory() as td:
        def transcript(*turns: list[dict]) -> str:
            p = pathlib.Path(td) / f"t{len(list(pathlib.Path(td).iterdir()))}.jsonl"
            recs = []
            for turn in turns:
                recs.extend(turn)
            p.write_text("".join(json.dumps(r) + "\n" for r in recs))
            return json.dumps({"transcript_path": str(p)})

        def user(text):
            return {"type": "user", "message": {"role": "user", "content": text}}

        def assistant(text):
            return {"type": "assistant",
                    "message": {"role": "assistant", "content": [{"type": "text", "text": text}]}}

        # ⛔ ONE TURN OF LATENCY IS THE OWNER'S BEHAVIOUR AND THIS PINS IT: the LIVE turn is never
        # judged, because its final assistant message is not flushed when a Stop hook fires.
        payload = transcript([user("go"), assistant("see #291")],
                             [user("again"), assistant("all qualified: backlog #291")])
        rc, _, found = judge(payload)
        case("the COMPLETED turn is judged, not the live one",
             ([t for t, _ in found], rc), (["#291"], WARN))

        clean = transcript([user("go"), assistant("see backlog #291")],
                           [user("again"), assistant("x")])
        case("a turn that qualified everything is QUIET", judge(clean)[0], 0)

        corrupt = pathlib.Path(td) / "corrupt.jsonl"
        corrupt.write_text("not json\n")
        case("⭐ backlog #331(a): a transcript NO record of which parses is CANNOT RUN (2), never a quiet pass",
             judge(json.dumps({"transcript_path": str(corrupt)}))[0], 2)
        undecodable = pathlib.Path(td) / "undecodable.jsonl"
        undecodable.write_bytes(b'\xff{"type": "user"}\n\xfe\n')
        try:
            undecodable_rc = judge(json.dumps({"transcript_path": str(undecodable)}))[0]
        except Exception as exc:                   # noqa: BLE001 — a crash is a NAMED red, not a dead suite
            undecodable_rc = f"RAISED {type(exc).__name__}"
        case("⭐ backlog #357(1): a transcript NO line of which decodes is CANNOT RUN (2), never a traceback",
             undecodable_rc, 2)
        # ⛔ PR #440 r2 X1 (Codex measured warn 1 -> 0 under r1 m2): the JUDGED record truncated, with whole records
        # after it, is corruption, not a torn write — and backlog #331(e)'s second input, one good record then three
        # that are not JSON, was QUIET. Both CANNOT RUN now.
        firing_path = pathlib.Path(json.loads(transcript([user("go"), assistant("see #291")],
                                                         [user("again"), assistant("x")]))["transcript_path"])
        recs = firing_path.read_bytes().rstrip(b"\n").split(b"\n")
        cut = pathlib.Path(td) / "cut-judged.jsonl"
        cut.write_bytes(b"\n".join([recs[0], recs[1][:-3]] + recs[2:]) + b"\n")
        partial = pathlib.Path(td) / "partial.jsonl"
        partial.write_bytes(recs[0] + b"\nnot json\nnot json\nnot json\n")
        try:
            corrupt_rc = [judge(json.dumps({"transcript_path": str(firing_path)}))[0],
                          judge(json.dumps({"transcript_path": str(cut)}))[0],
                          judge(json.dumps({"transcript_path": str(partial)}))[0]]
        except Exception as exc:                   # noqa: BLE001
            corrupt_rc = f"RAISED {type(exc).__name__}"
        case("⭐ r2 X1 / backlog #331(e): the judged record truncated mid-transcript, and a good record followed by "
             "three non-JSON lines, are CANNOT RUN — the control without the cut WARNS",
             corrupt_rc, [WARN, 2, 2])
        # ⛔ PR #440 r1 m2: a torn last record cut MID-CHARACTER is skipped like one cut on ASCII, never a blinding.
        firing = transcript([user("go"), assistant("see #291")], [user("again"), assistant("x")])
        torn = pathlib.Path(td) / "torn.jsonl"
        torn.write_bytes(pathlib.Path(json.loads(firing)["transcript_path"]).read_bytes()
                         + b'{"type": "assistant", "message": {"content": "ab\xe2\x9b')
        try:
            torn_rc = [judge(firing)[0], judge(json.dumps({"transcript_path": str(torn)}))[0]]
        except Exception as exc:                   # noqa: BLE001
            torn_rc = f"RAISED {type(exc).__name__}"
        case("⭐ PR #440 r1 m2: a torn last record cut mid-character is SKIPPED — the verdict without it, never CANNOT RUN",
             torn_rc, [WARN, WARN])
        try:
            list_rc = judge("[]")[0]
        except Exception as exc:                   # noqa: BLE001
            list_rc = f"RAISED {type(exc).__name__}"
        case("⭐ backlog #357(2): a payload that is JSON but not an object is CANNOT RUN (2), never a traceback",
             list_rc, 2)
        single = transcript([user("go"), assistant("see #291")])
        case("a session with only a live turn has NO SUBJECT, which is quiet not CANNOT RUN",
             judge(single)[0], 0)

    # ── main() is DRIVEN, not just its predicates — ADR-0014 ──
    import io
    with tempfile.TemporaryDirectory() as mtd, tempfile.TemporaryDirectory() as mtd2:
        # ⛔ `td` and `second` are VARIED across these call sites deliberately. With one value each
        # no case can tell either parameter from a constant, so any clause reading them is
        # unguarded — `check-fixture-variation` caught exactly that here, and the fix is two real
        # inputs rather than an exemption.
        mlog = pathlib.Path(mtd) / "warn.log"
        case("main(--decide) on a payload with no transcript is CANNOT RUN",
             main(["--decide"], stdin=io.StringIO("{}"), log=mlog), 2)
        fire = transcript_for(mtd, "see #291", "x")
        case("main(--decide) on a firing turn returns WARN (3) — a WARNING, never a block, and never 1 (a crash's code)",
             main(["--decide"], stdin=io.StringIO(fire), log=mlog), WARN)
        case("...and the firing is APPENDED to the log, which is the durable channel",
             mlog.exists() and "#291" in mlog.read_text(), True)
        # ⛔ COUNT LINES, NOT TOKENS. The first version asserted `count("#291") == 1` and failed:
        # each logged record carries the token TWICE, once as `token` and once inside `line`. The
        # case was wrong, not the code — and a substring count over a JSON record is exactly the
        # weaker-than-the-contract probe this repository keeps paying for.
        # argv VARIED: the no-action branch is a real path (it prints help and refuses), and
        # driving it is what lets a case tell `argv` from a constant.
        import contextlib
        with contextlib.redirect_stdout(io.StringIO()):
            case("main() with no action refuses rather than doing something by default",
                 main([], stdin=io.StringIO(""), log=mlog), 2)
        before_lines = len(mlog.read_text().splitlines())
        quiet = transcript_for(mtd2, "see backlog #291", "nothing bare here")
        mlog2 = pathlib.Path(mtd2) / "other.log"
        rc_quiet = main(["--decide"], stdin=io.StringIO(quiet), log=mlog2)
        case("a quiet turn returns 0 and APPENDS NOTHING to EITHER log",
             (rc_quiet, len(mlog.read_text().splitlines()), mlog2.exists()),
             (0, before_lines, False))

    print(f"{cases - failed}/{cases} passed")
    return 1 if failed else 0


def main(argv: list[str], *, stdin=None, log: pathlib.Path | None = None) -> int:
    """⛔ ITS WORLD IS A SET OF DEFAULTED PARAMETERS, per ADR-0014, so a case can DRIVE it.
    The assembly — which rc reaches the hook, and whether a firing is logged — is exactly where a
    warning could silently become a block, and that is the part a predicate test cannot reach."""
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--self-test", action="store_true")
    ap.add_argument("--decide", action="store_true",
                    help="read a Stop-hook JSON payload on stdin and report (never blocks)")
    args = ap.parse_args(argv)
    if args.self_test:
        return self_test()
    if args.decide:
        # the hook's stdin is read RAW, bounded in bytes and time: decoding is the payload check's job (PR #440 r2)
        raw, why = _owner("bounded_read").read_stream(stdin or sys.stdin)
        if raw is None:
            print(f"[transcript-references] CANNOT RUN — the stop-hook payload: {why}", file=sys.stderr)
            return 2
        return run_decide(raw, log=log)
    ap.print_help()
    return 2


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
