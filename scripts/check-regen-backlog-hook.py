#!/usr/bin/env python3
"""The /backlog regen hook's cases, shipped with the hook (explain wave 2, plan Task 14; spec §8 Q6-B).

    python3 scripts/check-regen-backlog-hook.py --self-test  # 9 cases

`--self-test` is this script's whole interface; CI's step is its caller. rc 0 only when all nine cases pass, rc 1
when any fails, rc 2 (CANNOT RUN, never a pass) when the hook is present but yields no awk program for the cases to
run: it cannot be read, is not UTF-8, holds no awk line, or holds one with no program after `awk`.
Every failing case prints `[FAIL] <case name>: got ... want ...` and the last line is the tally.

WHY THIS EXISTS — cut I of the explain-plugin wave-2 spec (§8 Q6-B)
------------------------------------------------------------------
`.claude/hooks/regen-backlog-page.sh` surfaces the generator's ⚠ warnings to the human at the moment they edit the
backlog. It is shell: no `--self-test` of its own, and no mutation either (`check-plan-code.load_manifests` requires
every entry's `file` to be `scripts/<manifest stem>.py`, and `run_suite` runs the mutated file AS a Python suite).
Its five cases used to live in `gen-backlog-page.py`'s suite ("coverage for a hook lives in the suite of the
generator it calls"). That placement made the GENERATOR name the hook, so the generator could not ship without it,
and in a tree without the hook two of the five PASSED: the CANNOT RUN sentence holds neither string they look for
being absent. They live here now, in the hook's own component (`hook-regen-backlog-page` in
`docs/marketplace/components.json`), the shape `check-regen-features-hook.py` gave wave 1's hook.

WHAT THE CASES RUN
------------------
The cases read the awk program out of the hook's `echo "$OUT" | awk` line and RUN it with `awk` over `SAMPLE_OUT`, a
generator output written for these cases. They do not run the hook itself: the hook runs the generator, which
would rewrite the reader's live /backlog page. ⚠ Each of the four awk cases carries its own control in the same
case: the same predicate over a stand-in hook whose program is the plausible wrong one (`CONTROLS`), which must
FAIL it — so a case whose predicate stopped biting is red here, not silently green over the real hook.

FAILS IF
--------
  * the hook is absent: every case fails, each line naming the hook's path (a missing hook is CANNOT RUN,
    never a pass) — the two negative cases included, and the run exits 1;
  * the hook is present and holds no `echo "$OUT" | awk` line: rc 2, CANNOT RUN naming that line, no case judged;
    likewise, each refusal saying which, when it cannot be read, is not UTF-8, or its awk line carries no program
    (r1 fold: none of these is a traceback, and an unreadable hook is never reported as missing its line);
  * awk exits non-zero or writes to stderr: every awk case fails naming awk's complaint — empty output from an awk
    that never ran is not output a negative case may pass over (r1 fold);
  * the awk program drops a ⚠ line, drops the indented detail of either warning, keeps an ordinary output line,
    or keeps an indented line that follows ordinary prose rather than a warning.
"""
from __future__ import annotations

import contextlib
import io
import os
import pathlib
import subprocess
import sys
import tempfile

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

HOOK_REL = ".claude/hooks/regen-backlog-page.sh"
_HOOK = ROOT / ".claude" / "hooks" / "regen-backlog-page.sh"
# The line the cases read their program from. Behaviour 4: a present hook without it is CANNOT RUN, not a red case.
AWK_LINE = 'echo "$OUT" | awk'

# The case names, defined ONCE (the first five are the names they had in gen-backlog-page.py's suite): `hook_cases` and
# case 1 name their cases from here, and case 1's control requires the cases over an absent hook to be `AWK_CASES`.
CASES = (
    "the hook this suite reads is present — a missing one is CANNOT RUN, not a pass",
    "the hook keeps every ⚠ line",
    "the hook keeps the indented detail of BOTH warnings, not just UNREAD's",
    "the hook drops the ordinary output lines",
    "an indented line after ordinary prose belongs to nothing and is dropped",
    # r1 fold: the states of a PRESENT hook the suite cannot read a program from, and one whose program will not run.
    # Each builds its own world, so these four pass or fail the same with or without the real hook.
    "a present hook that is not valid UTF-8 is CANNOT RUN (rc 2) saying so, never a traceback",
    "a present hook that cannot be read is CANNOT RUN (rc 2) saying so, not that its awk line is missing",
    "an awk line with no program after it is CANNOT RUN (rc 2) saying so, never an IndexError; a tab before the "
    "program still reads it",
    "a hook whose awk program does not compile fails all four awk cases naming awk's error, the negative two included",
)
# The four cases that RUN the hook's awk program — the ones `CONTROLS` and `PREDICATES` key, and the ones case 1 requires
# to fail, each naming the path, over an absent hook.
AWK_CASES = CASES[1:5]
# The program the real hook carries, written out for the worlds the r1-fold cases build (never read from the hook).
GOOD_PROGRAM = r"/^⚠/ {p=1; print; next} p && /^   [^ ]/ {print; next} {p=0}"

# ⚠ ORDINARY PROSE SITS BETWEEN A WARNING AND A LATER INDENTED LINE (backlog #110 r4 finding M-4). Without it the
# program is byte-identical to a two-pattern grep, so dropping `{p=0}` or the `p &&` guard (which together are the
# whole state machine) would survive.
SAMPLE_OUT = ("wrote /x  (110 rows)\n"
              "⚠  UNREAD: summary\n   UNREAD: detail\n   UNREAD: remedy\n"
              "an ordinary line that resets the run\n"
              "   an indented line that belongs to NOTHING\n"
              "⚠  WITHOUT the Ask tray:\n   missing token: --paper\n"
              "     http://127.0.0.1:7391/backlog-table\n")

# Each awk case's predicate over the program's output, and the plausible wrong program that must FAIL it.
PREDICATES = {
    CASES[1]: lambda out: out.count("⚠") == 2,
    CASES[2]: lambda out: "UNREAD: remedy" in out and "missing token: --paper" in out,
    CASES[3]: lambda out: "110 rows" not in out and "7391" not in out,
    CASES[4]: lambda out: "belongs to NOTHING" not in out,
}
CONTROLS = {
    CASES[1]: r"/^   [^ ]/",                                                    # the details, no warning line
    CASES[2]: r"/^⚠/ {p=1; print; next} p && /^   [^ ]/ {print; p=0; next} {p=0}",  # one detail per warning
    CASES[3]: r"{print}",                                                       # everything
    CASES[4]: r"/^⚠/ || /^   [^ ]/",                                            # the two-pattern grep
}


def _rel(hook: pathlib.Path) -> str:
    try:
        return hook.relative_to(ROOT).as_posix()
    except ValueError:
        return str(hook)


def _present(hook: pathlib.Path) -> bool:
    return hook.is_file()


def awk_program(hook: pathlib.Path) -> tuple[str | None, str]:
    """`(program, "")` from the hook's `echo "$OUT" | awk` line, or `(None, why)` — the words that finish the sentence
    "<hook> ..." — when no program can be read: the hook cannot be read, is not UTF-8, holds no such line, or holds
    it with nothing after `awk`. A presence test that lies (the manifest's first mutation) lands in the first, so it
    reaches the presence case as a mismatch instead of ending the suite with a raise outside any case."""
    try:
        text = hook.read_bytes().decode("utf-8")
    except OSError as e:
        return None, f"cannot be read ({type(e).__name__}: {e.strerror or e})"
    except UnicodeDecodeError as e:
        return None, f"is not valid UTF-8 (byte {e.start}: {e.reason})"
    for ln in text.splitlines():
        if ln.lstrip().startswith(AWK_LINE):
            # Whatever follows `awk`, spaces or tabs, is the program; nothing at all is no program.
            prog = ln.lstrip()[len(AWK_LINE):].strip().strip("'")
            if not prog:
                return None, f"holds the line `{AWK_LINE}` with no program after it"
            return prog, ""
    return None, f"holds no line starting `{AWK_LINE}`"


# A got that is one of these sentences is the reason a case could not judge the hook, and is never a predicate's value.
UNJUDGED = ("CANNOT RUN", "AWK FAILED")


def _run_awk(hook: pathlib.Path) -> str:
    """The hook's awk program run over `SAMPLE_OUT`; or the CANNOT RUN sentence naming the hook's path; or, when awk
    exits non-zero or writes to stderr, the AWK FAILED sentence carrying awk's complaint — empty output from an awk
    that never ran is not output for a negative case to pass over (r1 Claude L1)."""
    if not _present(hook):
        return (f"CANNOT RUN: {_rel(hook)} is absent from this tree. "
                "Four cases read the awk program out of it and RUN it, so a tree staged without .claude/hooks "
                "is a RED CONTROL — stage scripts, docs AND .claude/hooks.")
    prog, why = awk_program(hook)
    if prog is None:
        # `_self_test_body` refuses this hook before any case runs (behaviour 4); this keeps a case that reaches it
        # anyway a named mismatch rather than a crash of the whole suite.
        return f"CANNOT RUN: {_rel(hook)} {why}."
    r = subprocess.run(["awk", prog], input=SAMPLE_OUT, capture_output=True, text=True)
    if r.returncode != 0 or r.stderr:
        return f"AWK FAILED: awk exited {r.returncode} on {_rel(hook)}'s program: {r.stderr.strip()}"
    return r.stdout


def _judge(name: str, hook: pathlib.Path) -> object:
    """The case's predicate over the hook's output — or, when the hook could not be run, the sentence saying so, so a
    red line shows WHY rather than a bare `False` (and a negative case cannot pass over a missing hook or a dead awk)."""
    out = _run_awk(hook)
    return out if out.startswith(UNJUDGED) else PREDICATES[name](out)


# The worlds an r1-fold case is driving the suite over right now (at most one): `refused` drives no second level.
_DRIVING: list[pathlib.Path] = []


def self_test(hook: pathlib.Path = _HOOK) -> int:
    """The suite, inside `fixture_git.isolated()`: every `--self-test` runs isolated (backlog #382). `hook` is the
    world the cases run; only a case passes anything but the real one."""
    import fixture_git
    with fixture_git.isolated():
        return _self_test_body(hook)


def _self_test_body(hook: pathlib.Path = _HOOK) -> int:
    # Behaviour 4, BEFORE any case: a present hook with no awk line gives the cases nothing to run. That is this
    # suite unable to answer, never a case's verdict — an absent hook is behaviour 2, and is judged below.
    if _present(hook):
        prog, why = awk_program(hook)
        if prog is None:
            print(f"CANNOT RUN: {_rel(hook)} is present but {why} — so there is no program for the four awk cases "
                  "to run. No case judged.")
            return 2

    cases = failures = 0

    def check(name, got, want) -> None:
        nonlocal cases, failures
        cases += 1
        if got != want:
            failures += 1
            # ⛔ THE CANONICAL FORM, at column 0: `check-plan-code.parse_fail_names` reads a red case from a line
            # STARTING `[FAIL] `. No line of THIS suite reads them back: case 1's control compares `hook_cases` values.
            print(f"[FAIL] {name}: got {got!r} want {want!r}")
        else:
            print(f"  ok     {name}")

    # The worlds the controls run in: a hook path that does not exist, a stand-in hook per awk case holding that
    # case's wrong program, and a copy of the hook with its awk line removed. None touches the real hook, so a tree
    # WITHOUT it still fails exactly these five.
    _ctl = pathlib.Path(tempfile.mkdtemp(prefix="regen-backlog-hook-ctl-"))
    _absent = _ctl / "absent" / "regen-backlog-page.sh"
    _wrong = {}
    for i, name in enumerate(AWK_CASES, 1):
        _wrong[name] = _ctl / f"wrong-{i}.sh"
        _wrong[name].write_text(f"#!/usr/bin/env bash\nOUT=$(true)\n{AWK_LINE} '{CONTROLS[name]}'\n")
    _no_awk = _ctl / "no-awk" / "regen-backlog-page.sh"
    _no_awk.parent.mkdir()
    _no_awk.write_text("".join(ln for ln in (_HOOK.read_text() if _present(_HOOK) else "#!/usr/bin/env bash\n")
                               .splitlines(keepends=True) if not ln.lstrip().startswith(AWK_LINE)))

    def hook_cases(h: pathlib.Path) -> list[tuple[str, object, object]]:
        """The four cases that RUN the hook's awk, as `(name, got, want)` VALUES: the predicate over `h`, then over
        the case's stand-in, which must fail it. The suite checks them over the hook it was given; case 1 reads them
        over a path that does not exist. One definition, so the control and the suite cannot run different cases."""
        return [(name, (_judge(name, h), _judge(name, _wrong[name])), (True, False)) for name in AWK_CASES]

    # THE ABSENT-HOOK CONTROL COMPARES VALUES, NEVER OUTPUT. The awk cases over a path that does not exist: none may
    # pass, and each got must name that path — the FAILS IF's first clause. Requiring the names to be exactly
    # `AWK_CASES` is what stops an emptied `hook_cases` passing "none pass".
    _over_absent = hook_cases(_absent)
    # `main` driven over the absent path and over the copy without its awk line (ADR-0014), for the EXIT CODES ALONE:
    # the output is discarded unread. Only a run over the real hook drives them; a nested run keeps `None`, which is
    # NOT the want, so skipping this branch is red.
    _nested_rc = None
    if hook == _HOOK:
        with contextlib.redirect_stdout(io.StringIO()):
            _nested_rc = (main(["--self-test"], _absent), main(["--self-test"], _no_awk))

    # The got value carries the path, so a tree without the hook names WHICH file is missing on this line too.
    check(CASES[0],
          (_rel(hook), _present(hook), _present(_absent),
           [n for n, got, want in _over_absent if got == want],
           [n for n, got, _ in _over_absent if _rel(_absent) in repr(got)], _nested_rc),
          (HOOK_REL, True, False, [], list(AWK_CASES), (1, 2)))
    for name, got, want in hook_cases(hook):
        check(name, got, want)

    def _safe_hook_cases(cases_of, h: pathlib.Path) -> list:
        """`hook_cases` over `h`, or — when building them raises — one entry carrying the raise, which matches no case
        name and no want, so it is red wherever it is read."""
        try:
            return cases_of(h)
        except Exception as e:  # noqa: BLE001 — the raise IS the observation
            return [("raised", f"raised {type(e).__name__}: {e}", None)]

    # THE R1-FOLD CASES. Each drives `main` over a world built here and reads (rc, the refusal's own words, "No case
    # judged."); a raise out of the drive is caught and becomes the got, so a crash is a named red line, not the end
    # of the suite.
    def refused(h: pathlib.Path, says: str) -> object:
        # ⚠ ONE LEVEL ONLY. A world these cases build that the suite wrongly JUDGES (a mutation removing a refusal)
        # would run these cases again inside it, and so on without end; a drive from inside a drive is not made, and
        # its got is this sentence, which is never the want — so the inner run is red and the outer one sees rc 1.
        if _DRIVING:
            return "not driven: already inside a drive of the suite by an r1-fold case"
        buf = io.StringIO()
        _DRIVING.append(h)
        try:
            with contextlib.redirect_stdout(buf):
                rc = main(["--self-test"], h)
        except Exception as e:  # noqa: BLE001 — the raise IS the observation
            return f"raised {type(e).__name__}: {e}"
        finally:
            _DRIVING.pop()
        out = buf.getvalue()
        return (rc, says in out, "No case judged." in out)

    def world(name: str, body: bytes) -> pathlib.Path:
        p = _ctl / name / "regen-backlog-page.sh"
        p.parent.mkdir()
        p.write_bytes(body)
        return p

    head = b"#!/usr/bin/env bash\nOUT=$(true)\n"
    good_line = f"{AWK_LINE} '{GOOD_PROGRAM}'\n".encode()
    # Not UTF-8: a lone 0xff byte in a comment, beside a well-formed awk line (so a decode that replaces the byte
    # would find a program and judge the cases, rc 1 — not this refusal).
    _bad_utf8 = world("bad-utf8", head + b"# \xff\n" + good_line)
    check(CASES[5], refused(_bad_utf8, "is not valid UTF-8"), (2, True, True))
    # Unreadable: a well-formed hook whose mode is 000 (the awk line IS there, so "holds no line" would be false).
    _unreadable = world("unreadable", head + good_line)
    _unreadable.chmod(0)
    try:
        # ⚠ A process that can still read a mode-000 file (root) cannot build this world: the case says so and FAILS,
        # never passes over a hook that was in fact readable.
        check(CASES[6], refused(_unreadable, "cannot be read") if not os.access(_unreadable, os.R_OK) else
              "WORLD NOT BUILT: this process reads a mode-000 file (root?), so no unreadable hook exists to drive",
              (2, True, True))
    finally:
        _unreadable.chmod(0o644)
    # No program: the line exactly `echo "$OUT" | awk`, and the same line ending in a tab. Then a tab BEFORE a
    # program, which is a program: all four awk cases pass over it.
    _bare = world("bare-awk", head + AWK_LINE.encode() + b"\n")
    _bare_tab = world("bare-awk-tab", head + AWK_LINE.encode() + b"\t\n")
    _tab_prog = world("tab-prog", head + f"{AWK_LINE}\t'{GOOD_PROGRAM}'\n".encode())
    check(CASES[7],
          (refused(_bare, "no program after it"), refused(_bare_tab, "no program after it"),
           [n for n, got, want in _safe_hook_cases(hook_cases, _tab_prog) if got == want]),
          ((2, True, True), (2, True, True), list(AWK_CASES)))
    # A program awk rejects: the closing brace is missing. Every awk case must be red over it, and each got must carry
    # awk's own complaint — before the fold the two negative cases passed over the empty output a dead awk leaves.
    _broken = world("broken-awk", head + f"{AWK_LINE} '/^⚠/ {{p=1; print; next'\n".encode())
    _over_broken = _safe_hook_cases(hook_cases, _broken)
    check(CASES[8],
          ([n for n, got, want in _over_broken if got == want],
           [n for n, got, _ in _over_broken if "awk exited" in repr(got)]),
          ([], list(AWK_CASES)))

    print(f"\n{cases - failures}/{cases} self-test cases passed")
    return 1 if failures else 0


def main(argv: list[str], hook: pathlib.Path = _HOOK) -> int:
    # The dispatch is the `if` that CALLS the suite (check-main-drivable reads the suite entry from it).
    if argv == ["--self-test"]:
        return self_test(hook)
    print(__doc__.split("\n\n")[1], file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
