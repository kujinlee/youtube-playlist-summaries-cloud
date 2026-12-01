#!/usr/bin/env python3
"""The /features regen hook's cases, shipped with the hook (explain wave 1, plan Task 5; backlog #762).

    python3 scripts/check-regen-features-hook.py --self-test  # 4 cases

`--self-test` is this script's whole interface; CI's step is its caller. rc 0 only when all four cases pass,
rc 1 otherwise. Every failing case prints `[FAIL] <case name>: got ... want ...` and the last line is the tally.

WHY THIS EXISTS — cut D of the explain-plugin wave-1 spec (section 5, table row 4)
-------------------------------------------------------------------------------
`.claude/hooks/regen-features-page.sh` is the ONLY thing that keeps /features from going stale, and it is
shell: no `--self-test` of its own, and no mutation either (`check-plan-code.load_manifests` requires every
entry's `file` to be `scripts/<manifest stem>.py`, and `run_suite` runs the mutated file AS a Python suite).
Its four cases used to live in `gen-features-page.py`'s suite, by the placement precedent of
`gen-backlog-page.py` ("coverage for a hook lives in the suite of the generator it calls"). That placement
made the GENERATOR name the hook, so the generator could not ship without it. They live here now, in the
hook's own component (`hook-regen-features-page` in `docs/marketplace/components.json`), and the generator's
suite no longer mentions the hook.

WHAT THE CASES RUN
------------------
Three cases RUN the shell script itself, with `bash`, and compare its exit code and output. ⛔ Every payload
below stops short of the generator — an unwatched path and two unreadable payloads — because a case that
reached it would rewrite the reader's live /features page.

FAILS IF
--------
  * the hook is absent: every case fails, each line naming the hook's path (a missing hook is CANNOT RUN,
    never a pass);
  * an unreadable payload exits 0 in silence (the defect the hook was fixed for: indistinguishable from a
    write to an unwatched file);
  * a well-formed payload naming an unwatched file, or empty stdin, prints anything or exits non-zero.
"""
from __future__ import annotations

import contextlib
import io
import pathlib
import subprocess
import sys
import tempfile

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

HOOK_REL = ".claude/hooks/regen-features-page.sh"
_HOOK = ROOT / ".claude" / "hooks" / "regen-features-page.sh"

# The four case names, defined ONCE: each `check` below names its case from here, and case 1's control requires the
# nested run's red names to be exactly these (r2 C1), so the control reads the suite's own definition, not a copy.
CASES = (
    "the hook this suite runs is present — a missing one is CANNOT RUN, not a pass",
    "an unreadable payload is WARNED about, and still exits 0",
    "a well-formed payload naming an unwatched file stays silent",
    "empty stdin stays silent — there is nothing to have failed to parse",
)


def _rel(hook: pathlib.Path) -> str:
    try:
        return hook.relative_to(ROOT).as_posix()
    except ValueError:
        return str(hook)


def _present(hook: pathlib.Path) -> bool:
    return hook.is_file()


def _run_hook(payload: str, hook: pathlib.Path = _HOOK) -> str:
    if not _present(hook):
        return (f"CANNOT RUN: {_rel(hook)} is absent from this tree. "
                "Three cases RUN it, so a tree staged without .claude/hooks is a RED CONTROL "
                "— stage scripts, docs AND .claude/hooks.")
    r = subprocess.run(["bash", str(hook)], input=payload, capture_output=True, text=True)
    # rc is part of the assertion, not a detail: every path through the hook must exit 0.
    return f"rc={r.returncode} {r.stdout}{r.stderr}".strip()


def _warned(said: str) -> str:
    """`warned, rc=0` when the hook exited 0 AND printed its warning; otherwise what it did say (or the CANNOT RUN
    sentence naming its path), so a red line shows the evidence rather than a bare `False`."""
    return "warned, rc=0" if said.startswith("rc=0 ⚠") else said


def _fail_names(out: str) -> list[tuple[str, str]]:
    """`(case name, line)` for each red line, the name read as `check-plan-code.parse_fail_names` reads it: after the
    `[FAIL] ` prefix, truncated at the LAST `": got "`. A local parse, not an import: importing that 8,700-line script
    would make this file — and the hook component that ships it — depend on the mutation harness. One clause is
    STRICTER on purpose: only a line at column 0 counts (this suite prints there), so an indented one is not a case."""
    return [(ln[7:].rsplit(": got ", 1)[0].strip(), ln) for ln in out.splitlines() if ln.startswith("[FAIL] ")]


def self_test(hook: pathlib.Path = _HOOK) -> int:
    """The suite, inside `fixture_git.isolated()`: every `--self-test` runs isolated (backlog #382). `hook` is the
    world the cases run; only a case passes anything but the real one."""
    import fixture_git
    with fixture_git.isolated():
        return _self_test_body(hook)


def _self_test_body(hook: pathlib.Path = _HOOK) -> int:
    cases = failures = 0

    def check(name, got, want) -> None:
        nonlocal cases, failures
        cases += 1
        if got != want:
            failures += 1
            # ⛔ THE CANONICAL FORM, at column 0: `check-plan-code.parse_fail_names` reads a red case from a line
            # STARTING `[FAIL] `, and `check-explain-wave1.hook_suite_rule` counts exactly those lines.
            print(f"[FAIL] {name}: got {got!r} want {want!r}")
        else:
            print(f"  ok     {name}")

    # ⚠ EACH OF THE FIRST TWO CASES CARRIES ITS OWN CONTROL, in the same case (plan Task 5 Step 4). In this repository
    # the hook is present and well, so a presence check that always says yes, or a warning check that accepts a
    # silent exit 0, would pass every case here and die in no mutation. The control is a world built for the case:
    # a hook path that does not exist, and a stand-in hook that exits 0 without running anything (behaviour 3's
    # broken hook). Neither control touches the real hook, so a tree WITHOUT it still fails exactly these four.
    _ctl = pathlib.Path(tempfile.mkdtemp(prefix="regen-hook-ctl-"))
    _absent = _ctl / "absent" / "regen-features-page.sh"
    _broken = _ctl / "regen-features-page.sh"
    _broken.write_text("#!/usr/bin/env bash\nexit 0\n")

    # The whole suite, driven through `main` over the absent path, its output captured so a nested red line never
    # reaches this run's stdout (`hook_suite_rule` counts this process's `[FAIL]` lines). Only the outermost run drives
    # it: a nested run over `_absent` takes the other branch and does not drive itself again, so it cannot recurse.
    # ⚠ r1 M1: rc 1 alone is guaranteed by the nested case 1 (an absolute temp path never equals HOOK_REL), so it
    # cannot see cases 2–4 PASS over a missing hook. ⚠ r2 C1: COUNTING the red lines was not enough either — a run
    # that printed a fake path-naming `[FAIL]` line and then passed its case still made four. The red lines are read
    # BY CASE NAME: the names must be exactly `CASES`, each once, and each line must name the absent path — the FAILS
    # IF's first clause, witnessed rather than claimed. `len(CASES)` is asserted too, so an emptied `CASES` cannot pass.
    _want_nested = (4, sorted(CASES), len(CASES))
    _nested_rc, _nested_named = 1, _want_nested
    if hook == _HOOK:
        _out = io.StringIO()
        with contextlib.redirect_stdout(_out):
            _nested_rc = main(["--self-test"], _absent)
        _reds = _fail_names(_out.getvalue())
        _nested_named = (len(CASES), sorted(n for n, _ in _reds), sum(_rel(_absent) in ln for _, ln in _reds))

    # The got value carries the path, so a tree without the hook names WHICH file is missing on this line too. The
    # fourth and fifth elements are that suite run over the absent path: it must be red, with exactly these four cases
    # red and each red line naming the path (ADR-0014: `main` is pointed at a world this case built).
    check(CASES[0],
          (_rel(hook), _present(hook), _present(_absent), _nested_rc, _nested_named),
          (HOOK_REL, True, False, 1, _want_nested))
    # The defect verbatim: this used to be indistinguishable from the line below it.
    check(CASES[1],
          (_warned(_run_hook("not json", hook)), _warned(_run_hook("not json", _broken))), ("warned, rc=0", "rc=0"))
    check(CASES[2],
          _run_hook('{"tool_input":{"file_path":"/tmp/not-a-features-source.txt"}}', hook), "rc=0")
    # ⚠ THE OTHER DIRECTION. A warning on empty stdin would fire on every hand-run of the hook,
    # and a warning nobody can avoid is one nobody reads.
    check(CASES[3],
          _run_hook("", hook), "rc=0")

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
