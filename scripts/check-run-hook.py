#!/usr/bin/env python3
"""The hook launcher `.claude/hooks/run-hook.sh` runs each hook from the checkout the session is IN.

Backlog #364, candidate (a) of `docs/reviews/architecture-review-2026-10-26-hook-launch.md`. Every hook
is registered as `bash "${CLAUDE_PROJECT_DIR:-.}"/.claude/hooks/run-hook.sh <name>.sh` (the one shape
`check-hook-commands.py` allows), and the launcher picks the nearest ancestor of the PHYSICAL cwd that
contains `.git`. Three designs lost a review round each (PR #409 r1–r3) by FALLING BACK to another
checkout when the cwd's "did not qualify"; this one has no qualification.

WHAT IT CHECKS — the launcher RUN over worlds built with real `git init`, `git worktree add` and
`git submodule add` (the review's W1–W14), each world asserting BOTH the exit code AND which hook file
ran: a probe hook writes its own `BASH_SOURCE`, its argument count and its stdin to a marker. A NOT RUN
world asserts that NO probe ran, so main's copy running in a worktree's place is a failure, not a pass.

WHY THE LAUNCHER'S MUTANTS ARE KILLED HERE. `check-plan-code.py --mutate .` mutates `scripts/<stem>.py`
only, so it can never mutate a shell file. `--self-test` therefore applies each mutant — every lost
design (m1–m10, m3b) and the review's three extra classes (one per refused name shape, extra arguments
forwarded, stdin not forwarded) — as a text edit to a copy of the launcher, runs the worlds it NAMES, and
fails if any of them stays green. A surviving mutant prints its own `[FAIL]` line. The
Python rules of this file have their own manifest, `scripts/mutations/check-run-hook.json`.

⛔ FIXTURE git NEVER INHERITS GIT_*: every fixture process gets an environment CONSTRUCTED from
ENV_ALLOW plus `GIT_CONFIG_GLOBAL=/dev/null` and `GIT_CONFIG_NOSYSTEM=1` (backlog #373: a fixture that
inherited `GIT_DIR` once wrote into the live repository).

⟳ r1: the probe also prints known bytes on stdout and stderr and two cases assert them, with the exit
code, EXACTLY (the push gate denies through stdout); and W10 proves its own precondition — its cwd has
no `.git` ancestor — or is NOT RUN, a failure, instead of blaming the launcher for the host's TMPDIR.

⟳ backlog #388: THE WORLDS ARE BUILT UNDER AN UNCROWDED BASE. W12's cwd is over 1024 characters, so
`getcwd(3)` fails and bash resolves the cwd ITSELF — reading each ancestor directory until it finds the
child's name — at every shell start and at the launcher's `pwd -P`. MEASURED 2026-10-30 on the host
whose suite timed out: its TMPDIR held 349,445 entries (leaked `tmpXXXXXXXX` directories), and one
`bash -c 'pwd -P'` in a long cwd under it took 47 s, against 0.025 s under its 456-entry sibling `C/`
and 0.022 s under `/private/tmp`. One W12 launch took 80–93 s of the 60 s budget; the other 199 took
30 ms at the median. Not the launcher and not the budget: the host's directory. So the scratch root is
the first of `outside_candidates()` with no directory on its path holding `CROWDED` entries or more,
and none qualifying is CANNOT RUN. Linux `getcwd` handles long paths in the kernel, so CI never paid it.

⟳ backlog #513: a `usage-pace-*` hook found in a LINKED WORKTREE runs from its MAIN checkout (U1–U6); a worktree
whose main cannot be named is NOT RUN, never its own copy. Its mutants are u1 and u8.

⟳ backlog #513 r1: FAIL CLOSED. A usage hook's NOT RUN is exit 0 with usage-pace-run.sh's fixed-JSON shape on stdout
(C3), asserted byte for byte, and each NOT RUN case asserts ITS OWN stderr reason, so a mutant that reaches a
different refusal still goes red (C4). Every REAL `usage-pace-*.sh` name (REAL_USAGE, an independent literal checked
against the hooks directory) is run too, so special-casing one real name is caught (X3; mutants r-<name>).

⟳ backlog #513 r3 (Phase 6, `docs/reviews/architecture-review-2026-11-20-usage-hook-launcher.md`): GIT NAMES THE MAIN
CHECKOUT. The r1/r2 hand-parsing of `.git` files and `commondir` (and its mutants u2–u7, c1a–c1g, r2a–r2g) is
deleted; the launcher asks `git rev-parse` with every GIT_* unset and a 5 s alarm (clean_alarm_s; backlog #829's registry
lookup has its own 1 s, registry_alarm_s, land-1208 r1 R1-CX-H1, mutants n4f–n4j). Every r1–r3 input is still a case
with git's answer: the r1/r2 broken layouts are NOT RUN with "git cannot read", NOCDOBJ, OTHER and r3's B2 now RUN
the copy git names, and r3's C1 (wB), M1 (separate git dir, submodule at worktrees/x) and M3 (bare, submodule and
separate-git-dir worktrees) are cases over real git layouts, with precondition rows read from git itself. Four
steering cases (GIT_DIR, GIT_COMMON_DIR, GIT_CONFIG_COUNT, GIT_CEILING_DIRECTORIES) kill the sanitization mutant g0,
and two fake gits on PATH (one line; never answers) kill the answer-shape and alarm mutants. Mutants g0–g12.

⟳ backlog #688 X2: the launcher's two exits BEFORE a root exists (an unreadable cwd; no checkout and CLAUDE_PROJECT_DIR
unset) speak a usage hook's NOT RUN on its own channel too. Reached through the registered command: a deleted cwd, and
an exported tree (the launcher and hooks, no `.git`) entered at its root. Cases PREROOT, mutants pr688a–pr688d; a non-usage hook stays exit 1.

⟳ backlog #829: the walked checkout runs its own copy only when it IS CLAUDE_PROJECT_DIR or git proves it one of the
project's worktrees; any other repository runs the PROJECT's copy (foreign_cases: a scratch repository holding its own
hooks — the row's FAILS-IF, red on the pre-#829 launcher — a non-checkout project dir, a stray `.git` inside the
project, an unreadable worktree, an unset or relative project; W8/W9/W14 changed with it). The #513 layout cases name
THEIR OWN checkout as the project, so they still reach git's main-checkout answer. Mutants m10 (re-anchored), n1–n7.
⟳ r1 fold: the proof is the PROJECT's worktree registry (`git worktree list`): six impostor `.git` shapes, an empty
`.git` file in the project and a prefix of a registered path run the project's copy (R1-CL-M1/L1), a registered but
unreadable worktree its own; a git that cannot list keeps master's behaviour with one warning, never a skipped gate
(R1-CX-H1/H2: three fake gits). Mutants n2–n4e replaced the string-compare ones.
⟳ backlog #1106 r1: the four compaction hooks run from CLAUDE_PROJECT_DIR when it is absolute (compaction_cases, and one
end-to-end run of the real hooks from a worktree older than them). Mutants cw1–cw3 and one for each name.
⟳ r2 fold: a registered path holding `\001worktree <rogue>\001` no longer forges a field (R2-CX-H1: fields read
NUL-delimited and compared whole); an unset or relative project runs the walked checkout's own copy with a warning,
as master did, never NOT RUN (R2-CX-H2: a registered worktree whose gate exits 2); an exported project's usage hook
runs its copy without git ever being called (R2-CX-M1: a PATH shim that records every call). Mutants n8–n10; n5/n6
replaced (an unset project now keeps master's behaviour by design).

⟳ land-1208 Phase 6 (`docs/reviews/architecture-review-2026-12-08-land-1208-launcher-checks.md`): WHAT THE LAUNCHER
DOES, never what its text says. A fake git first on PATH (TIMER_FAKE: perl's own alarm(0), re-armed at once; an
ignored or blocked SIGALRM reads 0) logs the seconds each call was started with, then execs the real git. Every world
that names no PATH of its own runs with it, and every call it logs must READ its bound EXACTLY, corpus-wide:
`worktree list` 1, every other call 5 (call_faults; ⟳ land-1208 r4 fold R4-CL-L2: the 1–5 range and CLEAN_FLOOR are
gone, so a git_clean armed at 2–4 s is red). Worlds that owe calls count them (want_calls): ALARM829 (usage route from
a project worktree: registry, clean, clean), ALARM829REG (a gate there: registry), CI3 (a --separate-git-dir project:
3), CI3OWN (a submodule, the owner-success layout: 3; r4 fold R4-CL-L1) and CI2 (an ordinary checkout: 2). T11 row
19 in ci-capacity.py takes its launcher term from the same observation (ci_route_calls over the --separate-git-dir
and owner layouts, call_charge: the seconds each call READ). The PERL5OPT recorder,
and the text reads it replaced, are deleted; the r1–r3 fixtures that fooled them are launcher mutants p6a–p6h.
  ⚠ BOUNDS of the observation, stated: (1) a path no world drives is not observed; (2) the fake STANDS IN for git, so
  what is read is the timer git would inherit, not how long git runs; (3) time the launcher spends outside git is not
  measured; (4) a kill that is not a timer (a watchdog, a wrapper's own sleep-and-kill) reads as 0, an unarmed call;
  (5) an ignored SIGALRM reads 0, so it is red, though perl's alarm then kills nothing; (6) FLAKES: a call owed and not
  logged re-runs, up to OBSERVE_TRIES (3); still short, the timer fake is checked again (short_log): it still logs, so
  the CODE made fewer calls and the world is RED (PR #724 shards 13/14: a mutant that dropped a call stopped the suite
  as CANNOT RUN); it no longer logs, so the HARNESS lost them and it is CANNOT RUN (exit 2), never a pass; a reading BELOW its bound re-runs
  too (load only LOWERS a reading), in EVERY timed world, and below it in all 3 runs is red; a reading ABOVE its bound is
  red at once, never re-run — a bound is never widened to fix a flake; no perl is CANNOT RUN. (7) a git that does not
  go through PATH (`command -p git`, `/usr/bin/git`) never runs the fake, so it is not read: only a call that REPLACES an
  armed one is seen (the count drops); one ADDED beside the armed calls leaves the count at its owed value and is
  invisible (r4 R4-CL-M1, filed); so is ANY call only the registry-FAILURE branch makes (r4 `failpath`, filed): that
  branch runs only in worlds that name their own PATH, which are untimed, and it is not on the ci route. Master's
  row 19 site count was blind to `failpath` too (3 `git_clean -C` sites with it and without). (8) Linux's alarm() rounds the remainder to the NEAREST second (macOS rounds up), so
  an over-arm under 0.5 s per call (Time::HiRes, 5.4 s reads 5) passes there; it is killed only on macOS (R4-CL-L3, filed).

WHAT WOULD MAKE THIS FAIL (its falsifier): a world whose exit code, hook file or output streams differ
from the review's table, or a mutant whose named world stays green.

⚠ BOUNDS. It runs the launcher as `/bin/sh -c '<the registered command>'` with `CLAUDE_PROJECT_DIR` set,
which is how Claude Code 2.1.309 spawns a hook (the review's §0, read from the binary) — not inside the
harness itself. The live falsifier (a `git push` to master refused from `scripts/` in a real session)
is NOT run here. W15 (a session launched in a subdirectory loads no project hooks) is out of reach of
any launcher and has no case.

    python3 scripts/check-run-hook.py               # the worlds, over the repo's launcher
    python3 scripts/check-run-hook.py --self-test  # 282 cases

EXIT CODES (repo convention): 0 = every world as required · 1 = a world differs · 2 = CANNOT RUN
(no git, no launcher, a world that could not be built — never a pass).
"""

from __future__ import annotations

import argparse
import json
import os
import shlex
import shutil
import subprocess
import sys
import tempfile
from dataclasses import dataclass, field
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
LAUNCHER_REL = ".claude/hooks/run-hook.sh"
# The registration shape, as `check-hook-commands.py` pins it; run here through `/bin/sh -c`.
COMMAND = 'bash "${CLAUDE_PROJECT_DIR:-.}"/.claude/hooks/run-hook.sh'
# What a fixture process may inherit. Everything else — every GIT_* above all — is left behind.
ENV_ALLOW = ("PATH", "HOME", "TMPDIR", "LANG", "LC_ALL", "USER")
PROBE_RC = 7  # distinct from the launcher's own 1 (NOT RUN) and 2 (refused), and from bash's 127
PAYLOAD = "hook-payload-364\n"
PROBE_STDOUT = "probe-stdout-364\n"
PROBE_STDERR = "probe-stderr-364\n"
# ⟳ r1 (Claude M1): the probe also writes KNOWN bytes to stdout and stderr. The push gate DENIES by
# printing JSON on stdout and exiting 0, so a launcher that lost stdout would let every push through
# while each world above still passed on its exit code and file. PROBE_EXIT sets its exit code.
PROBE = """#!/usr/bin/env bash
printf '%s' "${BASH_SOURCE[0]}" > "$PROBE_OUT.src"
printf '%s' "$#" > "$PROBE_OUT.argc"
printf '%s' "${1-}" > "$PROBE_OUT.arg"
cat > "$PROBE_OUT.stdin"
printf 'probe-stdout-364\\n'
printf 'probe-stderr-364\\n' >&2
exit "${PROBE_EXIT:-7}"
"""
# Backlog #513: a `usage-pace-*` hook runs from a linked worktree's MAIN checkout. Every world that carries
# `probe.sh` carries this one too, so a usage world differs from its `probe.sh` twin in the name alone.
USAGE = "usage-pace-probe.sh"
# Backlog #513 r1 X3: every REAL usage-pace hook name, written here INDEPENDENTLY of the hooks directory, so a launcher
# that special-cases one real name is caught; an identity case checks this literal against `.claude/hooks/` itself.
REAL_USAGE = ("usage-pace-prompt.sh", "usage-pace-run.sh", "usage-pace-spawn.sh", "usage-pace-wake.sh")
# Backlog #513 r1 C3: a usage hook's NOT RUN on stdout, as usage-pace-run.sh's `cannot` speaks — an independent copy
# of the launcher's two fixed literals (the prompt hook adds context; every other usage hook a systemMessage).
_NOT_RUN_TEXT = ("⚠ usage pace NOT RUN — run-hook.sh could not locate this hook in the main checkout (backlog #513: "
                 "the copy in a worktree is not trusted; the reason is on stderr). Treat the usage verdict as NOT RUN; "
                 "unknown is not a stop.")
PROMPT_JSON = ('{"hookSpecificOutput": {"hookEventName": "UserPromptSubmit", "additionalContext": "'
               + _NOT_RUN_TEXT + '"}}\n')
SYSTEM_JSON = '{"systemMessage": "' + _NOT_RUN_TEXT + '"}\n'


def not_run_json(name: str) -> str:
    """The stdout a usage hook's NOT RUN must carry: context for the prompt hook, a systemMessage for the rest."""
    return PROMPT_JSON if name == "usage-pace-prompt.sh" else SYSTEM_JSON
SEG = "d" * 100  # one path segment of the long-path world
TIMED_OUT = -999  # a launch past its budget: no real exit code, and distinct from every one above


class CannotRun(Exception):
    """A world could not be built: CANNOT RUN, never a pass."""


def base_env() -> dict[str, str]:
    """The environment every fixture process starts from: the allow-list, never an inherited GIT_*."""
    env = {k: os.environ[k] for k in ENV_ALLOW if k in os.environ}
    env["GIT_CONFIG_GLOBAL"] = "/dev/null"
    env["GIT_CONFIG_NOSYSTEM"] = "1"
    return env


def git(cwd: Path, *args: str) -> None:
    r = subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@t", "-c", "init.defaultBranch=main",
                        "-c", "protocol.file.allow=always", *args],
                       cwd=cwd, env=base_env(), capture_output=True, text=True)
    if r.returncode != 0:
        raise CannotRun(f"git {' '.join(args)} in {cwd!r} exited {r.returncode}: {r.stderr.strip()}")


def chdir_parts(path: Path) -> None:
    """chdir one component at a time: a path over PATH_MAX cannot be handed to chdir(2) whole."""
    os.chdir("/")
    for part in path.parts[1:]:
        os.chdir(part)


def mkdir_parts(base: Path, segs: list[str]) -> None:
    saved = os.getcwd()
    try:
        chdir_parts(base)
        for s in segs:
            os.mkdir(s)
            os.chdir(s)
    finally:
        os.chdir(saved)


def put(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text)
    path.chmod(0o755)


@dataclass
class Result:
    rc: int
    ran: str | None  # the probe's BASH_SOURCE, or None when no probe ran
    argc: str | None
    stdin: str | None
    err: str
    out: str = ""
    arg: str | None = None  # the probe's first argument (backlog #811 Task 11 Phase 6: a ci-capacity hook's only one)


def launch(cwd: Path, project: str | None, args: list[str], extra: dict[str, str], out: Path,
           timeout: float = 60, vanish: bool = False, stdin: str = PAYLOAD) -> Result:
    """Run the registered command from `cwd` as the harness does: `/bin/sh -c`, CLAUDE_PROJECT_DIR set.

    `PWD` is the cwd as GIVEN (logical, as a shell that had `cd`'d there would export it), so a
    launcher that reads the logical path sees the symlink. `extra` may override it, or anything.
    `vanish` (backlog #688): `cwd` is made, entered and REMOVED before the launch, so the child's cwd is deleted.
    `stdin` (backlog #811 Task 5, row 25): the hook input, PAYLOAD unless a case names a PreToolUse JSON."""
    env = base_env()
    env["PWD"] = str(cwd)
    env["PROBE_OUT"] = str(out)
    if project is not None:
        env["CLAUDE_PROJECT_DIR"] = project
    env.update(extra)
    for suffix in (".src", ".argc", ".stdin", ".arg"):
        Path(str(out) + suffix).unlink(missing_ok=True)
    cmd = " ".join([COMMAND, *(shlex.quote(a) for a in args)])
    saved = os.getcwd()
    try:
        if vanish:
            cwd.mkdir(parents=True, exist_ok=True)
        chdir_parts(cwd)
        if vanish:
            os.rmdir(cwd)
        r = subprocess.run(["/bin/sh", "-c", cmd], env=env, input=stdin, capture_output=True, text=True,
                           timeout=timeout)
    except subprocess.TimeoutExpired:
        # ⟳ backlog #388: a launch past its budget is a RED WORLD, named by its case — never an uncaught
        # exception that ends the suite with a traceback and no `[FAIL]` line, which is how it read.
        return Result(TIMED_OUT, None, None, None, f"TIMED OUT after {timeout} s")
    finally:
        os.chdir(saved)

    def read(suffix: str) -> str | None:
        p = Path(str(out) + suffix)
        return p.read_text() if p.exists() else None
    return Result(r.returncode, read(".src"), read(".argc"), read(".stdin"), r.stderr, r.stdout, read(".arg"))


@dataclass
class World:
    x: Path      # the scratch root every world lives under
    main: Path   # the project dir: CLAUDE_PROJECT_DIR, and where the launcher under test lives
    paths: dict[str, Path | None] = field(default_factory=dict)
    cleanup: list[Path] = field(default_factory=list)  # built OUTSIDE `x`, so removed by discard()
    locked: list[Path] = field(default_factory=list)   # chmod 000 by a world; discard() unlocks them first

    def hook(self, root: Path, name: str = "probe.sh") -> str:
        return str(root / ".claude/hooks" / name)


def has_git_ancestor(path: Path) -> bool:
    """True when `path` or any ancestor of it holds a `.git` — then it is INSIDE some checkout."""
    p = path.resolve()
    return any((d / ".git").exists() for d in (p, *p.parents))


def no_git_base(candidates: list[Path]) -> Path | None:
    """The first existing candidate with no `.git` in itself or any ancestor, or None.

    ⟳ r1 (Codex P2, Claude m5): W10 ("outside any checkout") was built under the suite's own
    TemporaryDirectory, which honours TMPDIR — with TMPDIR inside a repository the launcher correctly
    picked THAT checkout and the suite blamed the launcher. The world now establishes its own
    precondition, and with no qualifying base the case is NOT RUN, which is a failure."""
    for c in candidates:
        if c.is_dir() and not has_git_ancestor(c):
            return c.resolve()
    return None


def outside_candidates() -> list[Path]:
    return [Path(tempfile.gettempdir()), Path("/tmp"), Path("/var/tmp")]


# Backlog #388. Measured 2026-10-30: a long-cwd `pwd -P` took 0.07 s under a fresh 10,000-entry base
# and 47 s under a 349,445-entry one, so this bound sits where the cost was still negligible.
CROWDED = 10_000


def crowded_dirs(path: Path, bound: int, top: Path) -> list[Path]:
    """`path` and each ancestor of it up to `top`, holding `bound` entries or more — what bash's own
    cwd resolution reads, entry by entry, when the cwd is over PATH_MAX (`top` is `/` there; a case
    passes its fixture root). Counting stops at `bound`, so a crowded directory costs one bounded
    read. An unreadable one is skipped: bash cannot read it either, so it fails loudly, not slowly."""
    out = []
    chain = (path, *path.parents)
    for d in chain[:chain.index(top) + 1] if top in chain else chain:
        try:
            with os.scandir(d) as it:
                for n, _ in enumerate(it, 1):
                    if n >= bound:
                        out.append(d)
                        break
        except OSError:
            continue
    return out


def world_base(candidates: list[Path], bound: int, top: Path = Path("/")) -> Path | None:
    """The first existing candidate with no crowded directory on its path, or None (CANNOT RUN)."""
    for c in candidates:
        if c.is_dir() and not crowded_dirs(c.resolve(), bound, top):
            return c.resolve()
    return None


def no_world_base() -> str:
    return (f"no base among {[str(c) for c in outside_candidates()]} is free of a directory holding "
            f"{CROWDED}+ entries, and W12's over-1024-character cwd makes bash read every entry of each "
            f"(backlog #388)")


def discard(w: World) -> None:
    import shutil
    for d in w.locked:
        d.chmod(0o755)
    for d in w.cleanup:
        shutil.rmtree(d, ignore_errors=True)


def build(x: Path, launcher: Path) -> World:
    """Every world of the review's §1, under `x`. Raises CannotRun if any of it cannot be built."""
    main = x / "main"
    put(main / ".claude/hooks/probe.sh", PROBE)
    put(main / ".claude/hooks" / USAGE, PROBE)
    for n in REAL_USAGE:
        put(main / ".claude/hooks" / n, PROBE)
    for d in ("scripts", "sub/deep"):
        (main / d).mkdir(parents=True)
        (main / d / ".keep").write_text("")
    git(x, "init", "-q", str(main))
    git(main, "add", "-A")
    git(main, "commit", "-q", "-m", "before the launcher")
    git(main, "branch", "old")   # a branch made BEFORE the launcher existed
    put(main / LAUNCHER_REL, launcher.read_text())
    git(main, "add", "-A")
    git(main, "commit", "-q", "-m", "the launcher")
    w = World(x, main)
    p = w.paths
    p["wt"] = x / "wt"                                      # W4: pre-launcher, outside main
    git(main, "worktree", "add", "-q", str(p["wt"]), "old")
    p["nested"] = main / ".claude/worktrees/nested"        # W5: pre-launcher, nested under main
    git(main, "worktree", "add", "-q", "-b", "nested", str(p["nested"]), "old")
    p["wtnew"] = x / "wtnew"                                # W2/W3: made after the launcher
    git(main, "worktree", "add", "-q", "-b", "wtnew", str(p["wtnew"]), "main")
    p["wtmiss"] = x / "wtmiss"                              # W6: its hook is missing
    git(main, "worktree", "add", "-q", "-b", "miss", str(p["wtmiss"]), "old")
    (p["wtmiss"] / ".claude/hooks/probe.sh").unlink()
    vsrc = x / "vendsrc"                                    # W8: a submodule with its own hooks
    put(vsrc / ".claude/hooks/probe.sh", PROBE)
    put(vsrc / ".claude/hooks" / USAGE, PROBE)
    put(vsrc / ".claude/hooks" / CI_PROBE, PROBE)       # land-1208 r4 fold R4-CL-L1: case CI3OWN (the owner layout)
    (vsrc / "scripts").mkdir()
    (vsrc / "scripts/.keep").write_text("")
    git(x, "init", "-q", str(vsrc))
    git(vsrc, "add", "-A")
    git(vsrc, "commit", "-q", "-m", "vendored")
    git(main, "submodule", "add", "-q", str(vsrc), "vend")
    p["vend"] = main / "vend"
    p["nohooks"] = main / "nohooks"                         # W9: a nested repo with NO hooks
    (p["nohooks"] / "sub").mkdir(parents=True)
    git(main, "init", "-q", str(p["nohooks"]))
    base = no_git_base(outside_candidates())                # W10: no checkout at all — verified
    p["outside"] = Path(tempfile.mkdtemp(prefix="run-hook-outside-", dir=base)).resolve() if base else None
    if p["outside"] is not None:
        w.cleanup.append(p["outside"])
    # Backlog #688 X2: a tree that carries the launcher and hooks but NO `.git` (an exported copy), outside every
    # checkout. With CLAUDE_PROJECT_DIR unset the registered command finds the launcher only through `./`, so the
    # cwd is its root; the walk then finds no checkout. Its own hooks are probes: a fix that fell back to the cwd
    # RUNS one, and the cases say NOT_RAN.
    p["export"] = Path(tempfile.mkdtemp(prefix="run-hook-export-", dir=base)).resolve() if base else None
    if p["export"] is not None:
        w.cleanup.append(p["export"])
        # A SYMLINK to main's launcher, so a mutant written there (mutant_target) is the one this world runs.
        (p["export"] / LAUNCHER_REL).parent.mkdir(parents=True, exist_ok=True)
        (p["export"] / LAUNCHER_REL).symlink_to(main / LAUNCHER_REL)
        for n in ("probe.sh", USAGE, *REAL_USAGE):
            put(p["export"] / ".claude/hooks" / n, PROBE)
    p["wtlink"] = x / "wtlink"                              # W11: a symlinked cwd
    p["wtlink"].symlink_to(p["wt"])
    p["mainlink"] = main / "link"                           # W11: a symlink INSIDE main, into a worktree
    p["mainlink"].symlink_to(p["wt"] / "scripts")
    segs = [SEG] * 12                                       # W12: > 1024 characters, built in parts
    mkdir_parts(p["wt"] / "scripts", segs)
    p["long"] = p["wt"].joinpath("scripts", *segs)
    # W13: `nl\n` beside a sibling `nl`. ⟳ Backlog #829: both are WORKTREES of main, so each is proven the project's
    # and runs its own copy; as separate repositories they would now run the project's, and test nothing of the path.
    for i, nm in enumerate(("nl", "nl\n")):
        git(main, "worktree", "add", "-q", "-b", f"nlb{i}", str(x / nm), "main")
    p["nl"], p["nlnl"] = x / "nl", x / "nl\n"
    # U1–U6 (backlog #513). A worktree whose `.git` names its git dir RELATIVELY (git's `worktree.useRelativePaths`).
    p["wtrel"] = x / "wtrel"
    git(main, "worktree", "add", "-q", "-b", "rel", str(p["wtrel"]), "main")
    gd = (p["wtrel"] / ".git").read_text().split("gitdir: ", 1)[1].strip()
    (p["wtrel"] / ".git").write_text(f"gitdir: {os.path.relpath(gd, p['wtrel'])}\n")
    # A worktree-shaped `.git` whose `commondir` names a directory NOT called `.git` — beside which sits a
    # `.git` directory and a usage hook, so a launcher that skipped the name check would run THAT copy.
    p["wtbare"] = x / "wtbare"
    put(p["wtbare"] / ".claude/hooks" / USAGE, PROBE)
    (p["wtbare"] / "sub").mkdir()
    (x / "baregd").mkdir()
    (x / "baregd/commondir").write_text(str(x / "baremain/notgit") + "\n")
    (x / "baremain/notgit").mkdir(parents=True)
    (x / "baremain/.git").mkdir()
    put(x / "baremain/.claude/hooks" / USAGE, PROBE)
    (p["wtbare"] / ".git").write_text(f"gitdir: {x / 'baregd'}\n")
    # ...and one whose `commondir` names a directory that does not exist.
    p["wtgone"] = x / "wtgone"
    put(p["wtgone"] / ".claude/hooks" / USAGE, PROBE)
    (x / "gonegd").mkdir()
    (x / "gonegd/commondir").write_text(str(x / "no-such-dir/.git") + "\n")
    (p["wtgone"] / ".git").write_text(f"gitdir: {x / 'gonegd'}\n")
    for n in REAL_USAGE:                                    # X3: a fall-through would run each real name here
        put(p["wtgone"] / ".claude/hooks" / n, PROBE)
    # A `.git` FILE that names no gitdir at all.
    p["wtjunk"] = x / "wtjunk"
    put(p["wtjunk"] / ".claude/hooks" / USAGE, PROBE)
    (p["wtjunk"] / ".git").write_text("not a gitdir line\n")
    build_fail_closed(x, main, w)
    # Files a refused name would reach if the refusal were gone — so a missing refusal RUNS something.
    put(main / ".claude/x.sh", PROBE)                       # `../x.sh`
    put(main / ".claude/hooks/a/b.sh", PROBE)               # `a/b.sh`
    put(main / ".claude/hooks/.x.sh", PROBE)                # `.x.sh`
    # Backlog #811 Task 5 (P17, row 24): a ci-capacity hook in the MAIN checkout only, never committed, so no linked
    # worktree holds it: the worktree's checkout lacks the gate, as an older branch's does.
    put(main / ".claude/hooks" / CI_PROBE, PROBE)
    for n in COMPACTION:                                    # backlog #1106: in main only, so an older worktree lacks them
        put(main / ".claude/hooks" / n, PROBE)
    # Backlog #811 Task 5 r1 fold (CX-B1): a scratch repository that holds its OWN ci-capacity hook. A session whose
    # cwd is in it must never run that file (it would be its own main checkout under the walk).
    # r1 fold CX-B1: CLAUDE_PROJECT_DIR may be a LINKED worktree (a session started in one), whose own launcher runs.
    # Its launcher is a symlink to main's, so a mutant written there (mutant_target) is the one this world runs, and
    # it lacks the ci-capacity hook, so only the main-checkout arm finds it.
    p["wtci"] = x / "wtci"
    git(main, "worktree", "add", "-q", "-b", "wtci", str(p["wtci"]), "main")
    (p["wtci"] / LAUNCHER_REL).unlink()
    (p["wtci"] / LAUNCHER_REL).symlink_to(main / LAUNCHER_REL)
    p["cirogue"] = x / "cirogue"
    put(p["cirogue"] / ".claude/hooks" / CI_PROBE, PROBE)
    # Backlog #829 (FAILS-IF): it holds a routed hook of every kind, each a probe that writes the marker.
    put(p["cirogue"] / ".claude/hooks/probe.sh", PROBE)
    put(p["cirogue"] / ".claude/hooks" / USAGE, PROBE)
    (p["cirogue"] / "sub").mkdir()
    # with CLAUDE_PROJECT_DIR unset the registered command finds the launcher through `./` (as p["export"] does)
    (p["cirogue"] / LAUNCHER_REL).symlink_to(main / LAUNCHER_REL)
    git(x, "init", "-q", str(p["cirogue"]))
    # Backlog #829: a CLAUDE_PROJECT_DIR that is NOT a checkout (an exported copy) still decides: its copy runs.
    p["plainproj"] = x / "plainproj"
    put(p["plainproj"] / ".claude/hooks/probe.sh", PROBE)
    (p["plainproj"] / LAUNCHER_REL).symlink_to(main / LAUNCHER_REL)
    # Backlog #829: the stray `.git` inside main (p["junk"]) carries its own probe; git proves junk is NOT a checkout.
    put(p["junk"] / ".claude/hooks/probe.sh", PROBE)
    build_829_fold(x, main, w)
    # Backlog #829: a #513 layout case names ITS OWN checkout as the project, and the registered command reaches the
    # launcher through the project dir. A symlink to main's (replacing any committed copy), so a mutant written there is
    # the one that case runs.
    for k in ("vend", "wtnl", "symwt", "mK", "supx", "vendwt", "mKwt", "wtbare", "wtB2", "wtnocdobj", "wtother",
              "w3d", "w3g", "wtgone", "wtdang", *(f"wtfake-{part}" for part in FAKE_PARTS),
              # r1 fold R1-CL-L1: a checkout git cannot read is now decided by the project's registry, so these
              # fail-closed layouts name THEMSELVES as the project to keep reaching the #513 main-checkout lookup.
              "wtbare", "wtjunk", "wtjunkgd", "wtunread", "wtlockgit", "wtnlcd",
              # ...and so do two impostor-shaped #513 cases (r1 fold R1-CL-M1 sends them to the project's copy).
              "wB", "junk"):
        t = p[k] / LAUNCHER_REL
        if t.exists() or t.is_symlink():
            t.unlink()
        t.parent.mkdir(parents=True, exist_ok=True)
        t.symlink_to(main / LAUNCHER_REL)
    return w


def build_fail_closed(x: Path, main: Path, w: World) -> None:
    """Backlog #513 r1: the worlds where locating the main checkout breaks, each a real `git worktree add` unless
    named synthetic. Every one carries its own usage hook, so a fall-through RUNS the worktree's copy."""
    p = w.paths
    for k in ("wtdang", "wtnocd", "wtunread"):
        p[k] = x / k
        git(main, "worktree", "add", "-q", "-b", k, str(p[k]), "main")
    # C1: the gitdir is gone (the main checkout renamed, the worktree pruned) — moved aside, not deleted.
    (main / ".git/worktrees/wtdang").rename(x / "wtdang-gitdir-moved")
    # C1 / X1: the gitdir is present and its commondir is not.
    (main / ".git/worktrees/wtnocd/commondir").unlink()
    # C1: the gitdir cannot be read.
    (main / ".git/worktrees/wtunread").chmod(0)
    w.locked.append(main / ".git/worktrees/wtunread")
    # C1: the `.git` FILE cannot be read — its content is valid, so a launcher that read it would run main's copy.
    p["wtlockgit"] = x / "wtlockgit"
    put(p["wtlockgit"] / ".claude/hooks" / USAGE, PROBE)
    (p["wtlockgit"] / ".git").write_text(f"gitdir: {main / '.git/worktrees/wtnew'}\n")
    (p["wtlockgit"] / ".git").chmod(0)
    w.locked.append(p["wtlockgit"] / ".git")
    # X2: a main checkout whose path holds a newline, and a real worktree of it.
    nlmain = x / "nlmain\nname"
    put(nlmain / ".claude/hooks" / USAGE, PROBE)
    git(x, "init", "-q", str(nlmain))
    git(nlmain, "add", "-A")
    git(nlmain, "commit", "-q", "-m", "a main checkout whose path holds a newline")
    p["wtnl"] = x / "wtnl"
    git(nlmain, "worktree", "add", "-q", str(p["wtnl"]))
    # X2, synthetic: a commondir whose first line alone names main's `.git` — read to its first line, main's runs.
    p["wtnlcd"] = x / "wtnlcd"
    put(p["wtnlcd"] / ".claude/hooks" / USAGE, PROBE)
    (x / "nlcdgd").mkdir()
    (x / "nlcdgd/commondir").write_text(f"{main / '.git'}\nname\n")
    (x / "nlcdgd/HEAD").write_text("ref: refs/heads/main\n")  # r3: without the newline, git reads a worktree of main
    (p["wtnlcd"] / ".git").write_text(f"gitdir: {x / 'nlcdgd'}\n")
    # C2: the main checkout's `.git` is a SYMLINK into another directory, which git names the main worktree.
    store, symmain = x / "store/proj", x / "symmain"
    store.mkdir(parents=True)
    git(x, "init", "-q", str(store))
    symmain.mkdir()
    (symmain / ".git").symlink_to(store / ".git")
    put(symmain / ".claude/hooks" / USAGE, PROBE)
    git(symmain, "add", "-A")
    git(symmain, "commit", "-q", "-m", "a main checkout whose .git is a symlink")
    p["symwt"], p["store"] = x / "symwt", store
    git(symmain, "worktree", "add", "-q", str(p["symwt"]))
    build_r2(x, main, w)


def build_r2(x: Path, main: Path, w: World) -> None:
    """Backlog #513 r2 (Codex): a worktree is decided by its gitdir's PATH, and its common dir must be a real repository
    that CONTAINS that gitdir. Each world carries a usage hook where a wrong answer would run it."""
    p = w.paths
    for k in ("wtnocdobj", "wtdecoy", "wtother"):
        p[k] = x / k
        git(main, "worktree", "add", "-q", "-b", k, str(p[k]), "main")
        put(p[k] / ".claude/hooks" / USAGE, PROBE)
    # r2 Codex 1, exactly: a real worktree's gitdir loses its commondir and gains `objects/` — a repository's shape.
    (main / ".git/worktrees/wtnocdobj/commondir").unlink()
    (main / ".git/worktrees/wtnocdobj/objects").mkdir()
    # r2 Codex 2, exactly: the commondir names an EMPTY directory called `decoy/.git`, beside a usage hook.
    (x / "decoy/.git").mkdir(parents=True)
    put(x / "decoy/.claude/hooks" / USAGE, PROBE)
    (main / ".git/worktrees/wtdecoy/commondir").write_text(str(x / "decoy/.git") + "\n")
    # The decoy made a REAL repository that does not contain the gitdir (r3: git then names THAT repository main).
    p["other"] = x / "other"
    put(p["other"] / ".claude/hooks" / USAGE, PROBE)
    git(x, "init", "-q", str(p["other"]))
    (main / ".git/worktrees/wtother/commondir").write_text(str(p["other"] / ".git") + "\n")
    # A decoy that DOES contain the gitdir but lacks one of a repository's three parts: git refuses it (r3).
    for part in FAKE_PARTS:
        fake, k = x / f"fake-{part}", f"wtfake-{part}"
        p[k] = x / k
        gd = fake / ".git/worktrees" / k
        gd.mkdir(parents=True)
        (gd / "commondir").write_text("../..\n")
        # r3: the gitdir has its own HEAD, as a real worktree's does, so only the common dir's missing part can
        # make git refuse it (without it git refused every fake for the GITDIR's missing HEAD, whatever the part).
        (gd / "HEAD").write_text("ref: refs/heads/main\n")
        for other in FAKE_PARTS:
            if other == part:
                continue
            if other == "HEAD":
                (fake / ".git/HEAD").write_text("ref: refs/heads/main\n")
            else:
                (fake / ".git" / other).mkdir()
        put(fake / ".claude/hooks" / USAGE, PROBE)
        put(p[k] / ".claude/hooks" / USAGE, PROBE)
        (p[k] / ".git").write_text(f"gitdir: {gd}\n")
    # No commondir at a NON-worktree path, and not a repository: neither a submodule nor a main checkout.
    p["wtjunkgd"] = x / "wtjunkgd"
    put(p["wtjunkgd"] / ".claude/hooks" / USAGE, PROBE)
    (x / "junkgd").mkdir()
    (p["wtjunkgd"] / ".git").write_text(f"gitdir: {x / 'junkgd'}\n")
    build_r3(x, main, w)


def build_r3(x: Path, main: Path, w: World) -> None:
    """Backlog #513 r3 (Phase 6: git names the main checkout). The r3 review's inputs, each a real git layout, every
    one carrying a usage hook where a wrong answer would run it, plus the worlds that steer git through GIT_*."""
    p = w.paths
    # r3 C1, exactly: a directory whose `.git` FILE names main's own `.git`. git: common dir main/.git, so main's copy.
    p["wB"] = x / "wB"
    put(p["wB"] / ".claude/hooks" / USAGE, PROBE)
    (p["wB"] / ".git").write_text(f"gitdir: {main / '.git'}\n")
    # r3 B2, exactly: a real worktree's gitdir moved OUT of worktrees/, its commondir removed and an objects/ made.
    p["wtB2"] = x / "wtB2"
    git(main, "worktree", "add", "-q", "-b", "wtB2", str(p["wtB2"]), "main")
    put(p["wtB2"] / ".claude/hooks" / USAGE, PROBE)
    (main / ".git/worktrees/wtB2").rename(main / ".git/wB2moved")
    (main / ".git/wB2moved/commondir").unlink()
    (main / ".git/wB2moved/objects").mkdir()
    (p["wtB2"] / ".git").write_text(f"gitdir: {main / '.git/wB2moved'}\n")
    # r3 M1: a main checkout whose SEPARATE git dir sits at a …/worktrees/<name> path, and a submodule at worktrees/x.
    p["mK"] = x / "mK"
    put(p["mK"] / ".claude/hooks" / USAGE, PROBE)
    put(p["mK"] / ".claude/hooks" / CI_PROBE, PROBE)   # land-1208 Phase 6: case CI3, the ci route's three-call layout
    (x / "gitdirs/worktrees").mkdir(parents=True)
    git(x, "init", "-q", f"--separate-git-dir={x / 'gitdirs/worktrees/proj'}", str(p["mK"]))
    git(p["mK"], "add", "-A")
    git(p["mK"], "commit", "-q", "-m", "a main checkout with a separate git dir")
    sup = x / "sup"
    put(sup / ".claude/hooks" / USAGE, PROBE)
    git(x, "init", "-q", str(sup))
    git(sup, "submodule", "add", "-q", str(x / "vendsrc"), "worktrees/x")
    p["supx"] = sup / "worktrees/x"
    # r3 M3: a worktree of a BARE repository, of a bare repository named `.git` (beside a usage hook), of a
    # submodule, and of a main checkout with a separate git dir.
    git(x, "clone", "-q", "--bare", str(main), str(x / "bare.git"))
    p["w3d"] = x / "w3d"
    git(x / "bare.git", "worktree", "add", "-q", "-b", "w3d", str(p["w3d"]), "main")
    git(x, "clone", "-q", "--bare", str(main), str(x / "bgit/.git"))
    put(x / "bgit/.claude/hooks" / USAGE, PROBE)
    p["w3g"] = x / "w3g"
    git(x / "bgit/.git", "worktree", "add", "-q", "-b", "w3g", str(p["w3g"]), "main")
    p["vendwt"] = x / "vendwt"
    git(main / "vend", "worktree", "add", "-q", "-b", "vendwt", str(p["vendwt"]))
    p["mKwt"] = x / "mKwt"
    git(p["mK"], "worktree", "add", "-q", "-b", "mKwt", str(p["mKwt"]))
    # Steering: another repository with a usage hook, which an unsanitized GIT_DIR or GIT_COMMON_DIR would name.
    p["steer"] = x / "steer"
    put(p["steer"] / ".claude/hooks" / USAGE, PROBE)
    git(x, "init", "-q", str(p["steer"]))
    # A stray EMPTY `.git` directory inside main: git ignores it and finds main, unless a ceiling stops it.
    p["junk"] = main / "junk"
    (p["junk"] / ".git").mkdir(parents=True)
    # Fake gits on PATH: one answers a single line, one never answers (the launcher's alarm must end it).
    put(x / "fakebin-one/git", "#!/bin/sh\necho /one-line\n")
    put(x / "fakebin-slow/git", "#!/bin/sh\n[ \"$1\" = warm ] && exit 0\nexec sleep 20\n")
    p["fakebin-one"], p["fakebin-slow"] = x / "fakebin-one", x / "fakebin-slow"
    # Backlog #811 T5 r1 fold (CL-L3): exec each fake git ONCE here, outside the launcher's 5 s alarm. Measured 12-05:
    # macOS scans an executable on its first exec, one at a time system-wide; with other suites writing fresh
    # executables (64 at once took 21 s), the one-line git's first exec outlived the alarm and its world read the
    # timeout's message instead (12 of 16 runs red, 4 concurrent copies). A warmed git answers at once.
    for fake in (x / "fakebin-one/git", x / "fakebin-slow/git"):
        subprocess.run([str(fake), "warm"], stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                       stderr=subprocess.DEVNULL, timeout=120)


# r1 fold R1-CL-M1: six directories whose `.git` merely POINTS at main's repository (the review's exp1.sh shapes).
IMPOSTORS = ("gitdir-abs", "gitdir-rel", "commondir-abs", "commondir-rel", "symlink", "gitdir-worktree")
GATE = "gate829.sh"  # r1 fold R1-CX-H1/H2: a gate that blocks (exit 2) in the worktree and allows (exit 0) in main


def build_829_fold(x: Path, main: Path, w: World) -> None:
    """Backlog #829 r1 fold: impostor `.git` shapes, broken `.git`s, a gate, and gits that fail on one lookup."""
    import shutil
    p = w.paths
    admin = main / ".git/worktrees/wtnew"
    if not (admin / "gitdir").is_file():
        raise CannotRun(f"git named wtnew's admin directory otherwise than {admin}")
    for shape in IMPOSTORS:
        d = p[f"imp-{shape}"] = x / f"imp-{shape}"
        put(d / ".claude/hooks/probe.sh", PROBE)
        (d / "sub").mkdir()
        if shape == "gitdir-abs":
            (d / ".git").write_text(f"gitdir: {main / '.git'}\n")
        elif shape == "gitdir-rel":
            (d / ".git").write_text(f"gitdir: ../{main.name}/.git\n")
        elif shape == "gitdir-worktree":
            (d / ".git").write_text(f"gitdir: {admin}\n")
        elif shape == "symlink":
            (d / ".git").symlink_to(main / ".git")
        else:
            (d / ".git").mkdir()
            (d / ".git/HEAD").write_text("ref: refs/heads/main\n")
            (d / ".git/commondir").write_text((f"{main / '.git'}" if shape == "commondir-abs"
                                               else f"../../{main.name}/.git") + "\n")
    # A repository whose path is a PREFIX of a registered worktree's (wtnew): a match must be the whole field.
    p["wtne"] = x / "wtne"
    put(p["wtne"] / ".claude/hooks/probe.sh", PROBE)
    git(x, "init", "-q", str(p["wtne"]))
    # R1-CL-L1: an EMPTY `.git` file inside main (unregistered: the project's copy) and a REGISTERED worktree whose
    # `.git` file is garbage (the project's own worktree: its copy, never NOT RUN — R1-CX-H1).
    p["junkf"] = main / "junkf"
    put(p["junkf"] / ".claude/hooks/probe.sh", PROBE)
    (p["junkf"] / ".git").write_text("")
    p["wtbroke"] = x / "wtbroke"
    git(main, "worktree", "add", "-q", "-b", "wtbroke", str(p["wtbroke"]), "main")
    (p["wtbroke"] / ".git").write_text("not a gitdir line\n")
    # The gate: the worktree's copy blocks, main's allows, so running the wrong copy (or none) changes the exit code.
    put(p["wtnew"] / ".claude/hooks" / GATE, PROBE.replace('exit "${PROBE_EXIT:-7}"', "exit 2"))
    put(main / ".claude/hooks" / GATE, PROBE.replace('exit "${PROBE_EXIT:-7}"', "exit 0"))
    real = shutil.which("git")
    if real is None:
        raise CannotRun("no git on PATH")
    q, mq = shlex.quote(real), shlex.quote(str(main))
    # every git call fails (R1-CX-H1, an error); only the project's lookups fail (R1-CX-H2: `-C <project>`, and any
    # `worktree` listing); the walk's lookups fail but #513's three-line question answers (the usage-pace variant).
    put(x / "fakebin-fail/git", "#!/bin/sh\nexit 128\n")
    put(x / "fakebin-projfail/git", f'#!/bin/sh\nfor a in "$@"; do case $a in worktree|{mq}) exit 128;; esac; done\n'
                                     f'exec {q} "$@"\n')
    put(x / "fakebin-walkfail/git", '#!/bin/sh\ncase " $* " in *" worktree "*) exit 128;; *" --git-dir "*) ;;\n'
                                     f'  *" --show-toplevel "*) exit 128;; esac\nexec {q} "$@"\n')
    for k in ("fail", "projfail", "walkfail"):
        p[f"fakebin-{k}"] = x / f"fakebin-{k}"
        subprocess.run([str(x / f"fakebin-{k}/git"), "--version"], stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                       stderr=subprocess.DEVNULL, timeout=120)
    # land-1208 Phase 6: the timer fake (TIMER_FAKE), first on PATH in every world that names no PATH of its own. It
    # logs each call's armed seconds to `gitlog`, so a case also asserts git was never asked (r2 fold R2-CX-M1: the log
    # stays absent). No perl, or a fake that cannot read the timer perl armed, is CANNOT RUN, never a pass.
    rperl = find_perl()
    p["gitlog"] = x / "git-calls.log"
    p["fakebin-timer"] = x / "fakebin-timer"
    timer_fake(p["fakebin-timer"] / "git", p["gitlog"], real, rperl)
    why = timer_fake_fault(rperl, p["fakebin-timer"] / "git", p["gitlog"])
    if why is not None:
        raise CannotRun(why)
    # r2 fold R2-CX-M1: the exported project (no .git) carries a usage hook, which must run without git.
    put(p["plainproj"] / ".claude/hooks" / USAGE, PROBE)
    # r2 fold R2-CX-H1: an UNREGISTERED repository, and a REGISTERED worktree whose path embeds
    # `\001worktree <that repository>\001`: translated to \001, the registry seemed to hold a whole `worktree <rogue>`.
    p["forgee"] = x / "forgee"
    put(p["forgee"] / ".claude/hooks/probe.sh", PROBE)
    git(x, "init", "-q", str(p["forgee"]))
    forged = Path(f"{x}/wf\001worktree {p['forgee']}\001suffix")
    forged.parent.mkdir(parents=True, exist_ok=True)
    git(main, "worktree", "add", "-q", "-b", "wforged", str(forged), "main")
    p["forged"] = forged
    # r2 fold R2-CX-H2: a REGISTERED worktree whose gate blocks (main's allows), reached by the registered command with
    # CLAUDE_PROJECT_DIR unset or `.` — so its launcher is main's (a mutant written there is the one that runs).
    p["wtgate"] = x / "wtgate"
    git(main, "worktree", "add", "-q", "-b", "wtgate", str(p["wtgate"]), "main")
    put(p["wtgate"] / ".claude/hooks" / GATE, PROBE.replace('exit "${PROBE_EXIT:-7}"', "exit 2"))
    t = p["wtgate"] / LAUNCHER_REL
    if t.exists() or t.is_symlink():
        t.unlink()
    t.parent.mkdir(parents=True, exist_ok=True)
    t.symlink_to(main / LAUNCHER_REL)


def git_main_worktree(cwd: Path) -> str | None:
    """The main worktree as git itself names it: the first `worktree` line of `git worktree list --porcelain`."""
    r = subprocess.run(["git", "worktree", "list", "--porcelain"], cwd=cwd, env=base_env(), capture_output=True,
                       text=True)
    lines = [ln for ln in r.stdout.splitlines() if ln.startswith("worktree ")]
    return lines[0].removeprefix("worktree ") if r.returncode == 0 and lines else None


NOT_RAN = None


# land-1208 Phase 6 (docs/reviews/architecture-review-2026-12-08-land-1208-launcher-checks.md): the launcher is judged by
# what it DOES. A fake `git`, first on PATH, reads the timer the launcher's perl left armed on it (a pending alarm
# survives exec) with perl's BUILTIN alarm(0), re-arms it, logs `<seconds>\t<argv>` and then answers as the real git.
# An ignored or blocked SIGALRM is logged as 0: such an alarm bounds nothing. Its settings are written INTO the file,
# because launch() keeps only ENV_ALLOW and the launcher unsets every GIT_* name. No Time::HiRes (not in perl-base).
TIMER_FAKE = """#!{perl}
use POSIX qw(sigprocmask SIG_BLOCK SIGALRM);
my $left = alarm(0); alarm($left) if $left;
my $old = POSIX::SigSet->new; sigprocmask(SIG_BLOCK, POSIX::SigSet->new, $old);
$left = 0 if ($SIG{{ALRM}} // '') eq 'IGNORE' or $old->ismember(SIGALRM);
open(my $fh, '>>', {log}) or exit 99; print $fh "$left\\t@ARGV\\n"; close $fh;
exec {{{real}}} {real}, @ARGV;
"""
# INDEPENDENT literals (never read from run-hook.sh): the seconds each kind of launcher git call may be armed with.
REGISTRY_S, CLEAN_S = 1, 5
# ⟳ land-1208 r4 fold R4-CL-L2: every call must READ its bound exactly (CLEAN_FLOOR, which let a 2–4 s arming pass, is
# gone). Load only LOWERS a reading, by the delay between perl's alarm and the fake's read (measured worst 0.95 s, a
# first exec at load 85), so a low reading RE-RUNS like a missing one; only a reading low in every run is red.
OBSERVE_TRIES = 3


def _perl_str(s: str) -> str:
    return "'" + s.replace("\\", "\\\\").replace("'", "\\'") + "'"


def find_perl(path: str | None = None) -> str:
    """perl on PATH, or CannotRun: without perl the timer a git call is armed with cannot be read."""
    perl = shutil.which("perl", path=path)
    if perl is None:
        raise CannotRun("no perl on PATH, so the timer each launcher git call is armed with cannot be read")
    return perl


def timer_fake(fake: Path, log: Path, real_git: str, perl: str) -> None:
    """Write the timer-reading fake git to `fake` (its log and the real git baked in), and run it once: macOS checks
    a new executable on its first exec (measured 0.4–0.9 s), longer than the registry lookup's 1 s alarm under load."""
    put(fake, TIMER_FAKE.format(perl=perl, log=_perl_str(str(log)), real=_perl_str(real_git)))
    subprocess.run([str(fake), "--version"], stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                   stderr=subprocess.DEVNULL, timeout=120)
    log.unlink(missing_ok=True)


def read_calls(log: Path) -> list[tuple[int, str]]:
    """[(seconds the call was armed with, its arguments)] from a timer fake's log; no log is no calls."""
    try:
        text = log.read_text()
    except OSError:
        return []
    out = []
    for ln in text.splitlines():
        secs, _, argv = ln.partition("\t")
        out.append((int(secs) if secs.isdigit() else -1, argv))
    return out


def call_kind(argv: str) -> str:
    return "registry" if " worktree list " in f" {argv} " else "clean"


def call_bound(argv: str) -> int:
    return REGISTRY_S if call_kind(argv) == "registry" else CLEAN_S


def call_faults(calls: list[tuple[int, str]]) -> list[str]:
    """Every call that did not read EXACTLY its bound: `worktree list` REGISTRY_S, every other CLEAN_S (r4 fold
    R4-CL-L2). 0 is an unarmed call (no alarm, a fork, a bare git, an ignored SIGALRM); above it was armed higher; below
    it was armed lower, or load ate a second in every one of OBSERVE_TRIES runs (observe_calls re-runs a low one)."""
    return [f"{secs} s: git {argv}" for secs, argv in calls if secs != call_bound(argv)]


def call_charge(calls: list[tuple[int, str]]) -> int:
    """The seconds these calls can spend before the hook starts: the sum of what each READ, the armed value (r4 fold
    R4-CL-L2: never the configured bound, so a call armed 2 s is charged 2 and the row's total says so). A reading is
    never above what perl armed; call_faults holds each to its bound exactly, so a passing route's charge is its
    bounds' sum, and load cannot lower it unseen."""
    return sum(secs for secs, _ in calls)


def low_reads(calls: list[tuple[int, str]]) -> list[str]:
    """Calls read BELOW their bound: load can cause one, so observe_calls re-runs it; never a pass on its own."""
    return [f"{secs} s: git {argv}" for secs, argv in calls if secs < call_bound(argv)]


def observe_calls(run, log: Path, owed: int, tries: int = OBSERVE_TRIES):
    """(calls, runs, the last run's result). A run that logs fewer than `owed` calls, or a call read BELOW its bound
    (low_reads), runs again, up to `tries` times. Still short: calls is None — CANNOT RUN, never a pass and never a
    count of zero. Still low: the calls, and the low reading is red. A reading ABOVE its bound is never re-run."""
    calls: list[tuple[int, str]] = []
    res = None
    for n in range(1, tries + 1):
        log.unlink(missing_ok=True)
        res = run()
        calls = read_calls(log)
        if len(calls) >= owed and not low_reads(calls):
            return calls, n, res
    return (calls if len(calls) >= owed else None), tries, res


def timer_fake_fault(perl: str, fake: Path, log: Path) -> str | None:
    """None when the fake, exec'd by perl as the launcher execs git, logs the 3 s perl ARMED and 0 under an ignored
    SIGALRM; else why (CANNOT RUN: a fake that cannot read the timer would make every world read 0)."""
    got = []
    for setup in ("", "$SIG{ALRM} = 'IGNORE'; "):
        log.unlink(missing_ok=True)
        subprocess.run([perl, "-e", setup + "alarm shift; exec @ARGV or exit 127", "3", str(fake), "--version"],
                       env=base_env(), stdin=subprocess.DEVNULL, capture_output=True, timeout=120)
        got.append(read_calls(log))
    log.unlink(missing_ok=True)
    if got != [[(3, "--version")], [(0, "--version")]]:
        return (f"the timer fake git did not log the alarm perl armed (3 s, then 0 with SIGALRM ignored): it logged "
                f"{got!r}, so the timer each launcher git call is armed with cannot be read")
    return None


def short_log(log: Path, fake: Path, perl: str) -> tuple[list[tuple[int, str]] | None, str | None]:
    """A world still short of the calls it owes after OBSERVE_TRIES runs: (the last run's calls, None) when the timer
    fake still logs (the CODE made fewer calls, so the world's want_calls comparison is red), else (None, why) — the
    HARNESS lost them, CANNOT RUN. Reads `log` before timer_fake_fault overwrites it."""
    seen = read_calls(log)
    fault = timer_fake_fault(perl, fake, log)
    return (None, fault) if fault is not None else (seen, None)


CI_ROUTE_HOOK = "ci-capacity-post.sh"


CI_ROUTE_OWED = {"separate": 3, "owner": 3, "plain": 2}


def ci_route_calls(scratch: Path, launcher: Path, layout: str = "separate"):
    """(calls, runs) the launcher's ci-capacity route makes for CI_ROUTE_HOOK, observed through the timer fake in a
    project built here, by `layout`: "separate", a `--separate-git-dir` project (its common dir is not named .git, so the
    route asks git for the owner, which fails: 3 calls); "owner", a SUBMODULE (its common dir is .git/modules/<name> and
    git NAMES the owner, the elif arm: 3 calls; r4 fold R4-CL-L1); "plain", an ordinary checkout (2). Each layout drives
    a different arm, so a call only one arm makes is seen only in its layout (bound (1)). calls None = CANNOT RUN."""
    real_git = shutil.which("git")
    if real_git is None:
        raise CannotRun("no git on PATH")
    perl = find_perl()
    hook = "#!/bin/bash\ncat >/dev/null\nexit 0\n"
    if layout == "owner":
        src = scratch / "ci-route-subsrc"
        put(src / ".claude/hooks" / CI_ROUTE_HOOK, hook)
        git(scratch, "init", "-q", str(src))
        git(src, "add", "-A")
        git(src, "commit", "-q", "-m", "the submodule's source")
        sup = scratch / "ci-route-super"
        git(scratch, "init", "-q", str(sup))
        git(sup, "submodule", "add", "-q", str(src), "sub")
        proj = sup / "sub"
    else:
        proj = scratch / "ci-route-proj"
        put(proj / ".claude/hooks" / CI_ROUTE_HOOK, hook)
        sep = [f"--separate-git-dir={scratch / 'ci-route-gitdir'}"] if layout == "separate" else []
        git(scratch, "init", "-q", *sep, str(proj))
    (proj / LAUNCHER_REL).parent.mkdir(parents=True, exist_ok=True)
    (proj / LAUNCHER_REL).write_text(launcher.read_text())
    log = scratch / "ci-route-calls.log"
    timer_fake(scratch / "ci-route-bin/git", log, real_git, perl)
    path = f"{scratch / 'ci-route-bin'}:{os.environ.get('PATH', '/usr/bin:/bin')}"
    calls, runs, _ = observe_calls(
        lambda: launch(proj, str(proj), [CI_ROUTE_HOOK], {"PATH": path}, scratch / "ci-route-out"), log,
        CI_ROUTE_OWED[layout])
    return calls, runs


@dataclass
class Case:
    name: str
    cwd: Path
    want_rc: int
    want_ran: str | None
    args: list[str] = field(default_factory=lambda: ["probe.sh"])
    extra: dict[str, str] = field(default_factory=dict)
    project: str | None = "main"  # "main" = CLAUDE_PROJECT_DIR is the main checkout; None = unset
    want_err: str | None = None   # r1 C4: a substring stderr must carry — WHICH refusal spoke, not only that one did
    want_out: str | None = None   # r1 C3: stdout, exactly
    vanish: bool = False          # backlog #688: the cwd is deleted before the launch (see launch())
    stdin: str = PAYLOAD          # backlog #811 Task 5: the hook input (row 25 gives a PreToolUse JSON)
    want_err_lines: int | None = None   # backlog #811 Task 5 r1 fold: how many lines stderr holds, exactly
    no_call_log: Path | None = None     # backlog #829 r2 fold R2-CX-M1: a file a PATH shim writes on ANY call; must stay absent
    # land-1208 Phase 6: the launcher git calls this route OWES, in order, each "registry" (`worktree list`) or "clean";
    # observed through the timer fake (observe_calls: a short log re-runs, then is RED while the fake still logs and
    # CANNOT RUN only when it does not — short_log). None: not counted, though
    # every call it makes is still held to its bound (call_faults), in every world that names no PATH of its own.
    want_calls: tuple[str, ...] | None = None


def cases(w: World) -> list[Case]:
    """The review's W1–W14, plus the refusals and the I/O contract, as (cwd, exit code, file that ran)."""
    m, p = w.main, w.paths
    ran = w.hook
    return [
        Case("W1 main checkout, a subdirectory: main's hook", m / "scripts", PROBE_RC, ran(m)),
        Case("W1 main checkout, two levels down: main's hook", m / "sub/deep", PROBE_RC, ran(m)),
        Case("W1 main checkout's own .git directory: main's hook", m / ".git", PROBE_RC, ran(m)),
        Case("W2 post-launcher worktree, at its root: the WORKTREE's hook", p["wtnew"], PROBE_RC, ran(p["wtnew"])),
        Case("W3 post-launcher worktree, a subdirectory: the WORKTREE's hook", p["wtnew"] / "scripts", PROBE_RC,
             ran(p["wtnew"])),
        Case("W4 pre-launcher worktree outside main, at its root: its OWN hook", p["wt"], PROBE_RC, ran(p["wt"])),
        Case("W4 pre-launcher worktree outside main, a subdirectory: its OWN hook", p["wt"] / "scripts", PROBE_RC,
             ran(p["wt"])),
        Case("W5 pre-launcher worktree nested under main, at its root: its OWN hook", p["nested"], PROBE_RC,
             ran(p["nested"])),
        Case("W5 pre-launcher worktree nested under main, a subdirectory: its OWN hook", p["nested"] / "scripts",
             PROBE_RC, ran(p["nested"])),
        Case("W6 hook missing in the cwd's worktree: NOT RUN, and main's copy is NOT run", p["wtmiss"] / "scripts",
             1, NOT_RAN),
        Case("W7 GIT_CEILING_DIRECTORIES at the worktree does not steer it", p["wt"] / "scripts", PROBE_RC,
             ran(p["wt"]), extra={"GIT_CEILING_DIRECTORIES": str(p["wt"])}),
        Case("W7 GIT_DIR and GIT_WORK_TREE naming main do not steer it", p["wt"] / "scripts", PROBE_RC,
             ran(p["wt"]), extra={"GIT_DIR": str(m / ".git"), "GIT_WORK_TREE": str(m)}),
        Case("W7 PWD naming main does not steer it", p["wt"] / "scripts", PROBE_RC, ran(p["wt"]),
             extra={"PWD": str(m)}),
        # ⟳ Backlog #829: a submodule or a nested repository is ANOTHER repository, never proven the project's, so the
        # project's copy runs (the 10-26 review's W8/W9 ran the cwd's repository: that is the defect).
        Case(W8ROOT, p["vend"], PROBE_RC, ran(m)),
        Case("W8 submodule, a subdirectory: the PROJECT's hook, never the submodule's (backlog #829)",
             p["vend"] / "scripts", PROBE_RC, ran(m)),
        Case("W9 nested repo with no hooks: the PROJECT's hook (backlog #829)", p["nohooks"] / "sub", PROBE_RC, ran(m)),
        Case(W10, p["outside"], PROBE_RC, ran(m)),
        # Backlog #688 X2: outside every checkout with CLAUDE_PROJECT_DIR unset there is no root at all. A usage hook's
        # NOT RUN still speaks on its own channel (exit 0, the fixed JSON line); every other hook stays exit 1.
        Case(OUT_PLAIN, p["export"], 1, NOT_RAN, project=None, want_err=NOROOT_ERR, want_out=""),
        Case(OUT_USAGE, p["export"], 0, NOT_RAN, args=[USAGE], project=None, want_err=NOROOT_ERR,
             want_out=SYSTEM_JSON),
        # ...and the same class one line earlier: a cwd that cannot be read (deleted under the session).
        Case(GONE_PLAIN, m / "vanished", 1, NOT_RAN, want_err=NOCWD_ERR, want_out="", vanish=True),
        Case(GONE_USAGE, m / "vanished", 0, NOT_RAN, args=[USAGE], want_err=NOCWD_ERR, want_out=SYSTEM_JSON,
             vanish=True),
        Case(OUT_PROMPT, p["export"], 0, NOT_RAN, args=["usage-pace-prompt.sh"], project=None, want_err=NOROOT_ERR,
             want_out=PROMPT_JSON),
        Case(GONE_PROMPT, m / "vanished-prompt", 0, NOT_RAN, args=["usage-pace-prompt.sh"], want_err=NOCWD_ERR,
             want_out=PROMPT_JSON, vanish=True),
        Case("W11 symlinked cwd into a worktree: the PHYSICAL checkout's hook", p["wtlink"] / "scripts", PROBE_RC,
             ran(p["wt"])),
        Case("W11 symlink inside main pointing into a worktree: the PHYSICAL checkout's hook", p["mainlink"],
             PROBE_RC, ran(p["wt"])),
        Case("W12 a physical path over 1024 characters: the containing worktree's hook", p["long"], PROBE_RC,
             ran(p["wt"])),
        Case("W13 a checkout whose path ends in a newline: ITS hook, not the sibling's", p["nlnl"] / "sub",
             PROBE_RC, ran(p["nlnl"])),
        Case("W13 ...and the sibling without the newline: its own hook", p["nl"] / "sub", PROBE_RC, ran(p["nl"])),
        # ⟳ Backlog #829 r2 fold (R2-CX-H2): with no CLAUDE_PROJECT_DIR nothing can be proven either way, so the walked
        # checkout keeps master's behaviour (its own copy), with one warning line (the probe adds its own: two in all).
        Case(W14UNSET, m, PROBE_RC, ran(m), project=None, want_err=WARN_NOPROJ, want_err_lines=2),
        Case("W14 CLAUDE_PROJECT_DIR empty, at main's root: main's own copy with one warning (r2 fold R2-CX-H2)", m,
             PROBE_RC, ran(m), project="", want_err=WARN_NOPROJ, want_err_lines=2),
        Case("W14 CLAUDE_PROJECT_DIR unset, below main's root: 127 and nothing runs (no worse than today)",
             m / "scripts", 127, NOT_RAN, project=None),
        # Backlog #513: a usage-pace hook never follows the branch being edited.
        Case(U1, p["wtnew"] / "scripts", PROBE_RC, ran(m, USAGE), args=[USAGE]),
        Case("U1 a usage hook in a pre-launcher worktree outside main: MAIN's copy", p["wt"] / "scripts", PROBE_RC,
             ran(m, USAGE), args=[USAGE]),
        Case("U1 a usage hook in a worktree nested under main: MAIN's copy", p["nested"] / "scripts", PROBE_RC,
             ran(m, USAGE), args=[USAGE]),
        Case("U1 a usage hook in the main checkout: main's copy (as before)", m / "scripts", PROBE_RC,
             ran(m, USAGE), args=[USAGE]),
        Case(U2, p["wtrel"] / "scripts", PROBE_RC, ran(m, USAGE), args=[USAGE]),
        # The #513 layout cases below name THEIR OWN checkout as the project, so they still reach git's main-checkout
        # answer (backlog #829 sends any other project's session to that project's copy: the cases after r3_cases).
        Case(U3, p["vend"] / "scripts", PROBE_RC, ran(p["vend"], USAGE), args=[USAGE], project=str(p["vend"])),
        Case(U4, p["wtbare"] / "sub", 0, NOT_RAN, args=[USAGE], want_err=GITFAIL_ERR, want_out=SYSTEM_JSON,
             project=str(p["wtbare"])),
        Case(GONE, p["wtgone"], 0, NOT_RAN, args=[USAGE], want_err=GITFAIL_ERR, want_out=SYSTEM_JSON,
             project=str(p["wtgone"])),
        Case(U5, p["wtjunk"], 0, NOT_RAN, args=[USAGE], want_err=GITFAIL_ERR, want_out=SYSTEM_JSON,
             project=str(p["wtjunk"])),
        Case(DANG, p["wtdang"] / "scripts", 0, NOT_RAN, args=[USAGE], want_err=GITFAIL_ERR, want_out=SYSTEM_JSON,
             project=str(p["wtdang"])),
        Case(NOCD, p["wtnocd"] / "scripts", 0, NOT_RAN, args=[USAGE], want_err=GITFAIL_ERR, want_out=SYSTEM_JSON),
        Case(NOCDOBJ, p["wtnocdobj"] / "scripts", PROBE_RC, ran(p["wtnocdobj"], USAGE), args=[USAGE],
             project=str(p["wtnocdobj"])),
        Case(DECOY, p["wtdecoy"] / "scripts", 0, NOT_RAN, args=[USAGE], want_err=GITFAIL_ERR, want_out=SYSTEM_JSON),
        Case(OTHER, p["wtother"] / "scripts", PROBE_RC, ran(p["other"], USAGE), args=[USAGE], project=str(p["wtother"])),
        *(Case(fake_case(part), p[f"wtfake-{part}"], PROBE_RC, ran(w.x / f"fake-{part}", USAGE), args=[USAGE],
               project=str(p[f"wtfake-{part}"]))
          if part == "HEAD" else
          Case(fake_case(part), p[f"wtfake-{part}"], 0, NOT_RAN, args=[USAGE], want_err=GITFAIL_ERR,
               want_out=SYSTEM_JSON, project=str(p[f"wtfake-{part}"])) for part in FAKE_PARTS),
        Case(JUNKGD, p["wtjunkgd"], 0, NOT_RAN, args=[USAGE], want_err=GITFAIL_ERR, want_out=SYSTEM_JSON,
             project=str(p["wtjunkgd"])),
        Case(UNREAD, p["wtunread"] / "scripts", 0, NOT_RAN, args=[USAGE], want_err=GITFAIL_ERR, want_out=SYSTEM_JSON,
             project=str(p["wtunread"])),
        Case(LOCKGIT, p["wtlockgit"], 0, NOT_RAN, args=[USAGE], want_err=GITFAIL_ERR, want_out=SYSTEM_JSON,
             project=str(p["wtlockgit"])),
        Case(NL, p["wtnl"], 0, NOT_RAN, args=[USAGE], want_err=NL_ERR, want_out=SYSTEM_JSON, project=str(p["wtnl"])),
        Case(NLCD, p["wtnlcd"], 0, NOT_RAN, args=[USAGE], want_err=GITFAIL_ERR, want_out=SYSTEM_JSON,
             project=str(p["wtnlcd"])),
        Case(SYM, p["symwt"], 0, NOT_RAN, args=[USAGE], want_err="has no .claude/hooks/", want_out=SYSTEM_JSON,
             project=str(p["symwt"])),
        *r3_cases(w),
        *foreign_cases(w),
        *real_name_cases(w),
        *ci_capacity_cases(w),
        *compaction_cases(w),
        Case("U6 a NON-usage hook in the same worktree still runs the WORKTREE's copy", p["wtrel"] / "scripts", PROBE_RC,
             ran(p["wtrel"])),
        Case("refused name `../x.sh` (exit 2, nothing runs)", m / "scripts", 2, NOT_RAN, args=["../x.sh"]),
        Case("refused name `a/b.sh` (exit 2, nothing runs)", m / "scripts", 2, NOT_RAN, args=["a/b.sh"]),
        Case("refused name `.x.sh` (exit 2, nothing runs)", m / "scripts", 2, NOT_RAN, args=[".x.sh"]),
        Case("refused name `` (empty; exit 2, nothing runs)", m / "scripts", 2, NOT_RAN, args=[""]),
        Case("an extra argument is refused (exit 2, nothing runs)", m / "scripts", 2, NOT_RAN,
             args=["probe.sh", "extra"]),
        Case("no argument at all is refused (exit 2, nothing runs)", m / "scripts", 2, NOT_RAN, args=[]),
    ]


CI_PROBE = "ci-capacity-probe.sh"
CI24 = ("P17 row 24 (backlog #811): a ci-capacity hook from a worktree whose checkout lacks it runs the MAIN "
        "checkout's copy, exit 0")   # r1 fold CX-B1: that worktree is CLAUDE_PROJECT_DIR, the launcher's only start
CI25 = "P17 row 25 (backlog #811): a ci-capacity hook no checkout holds: exit 1, NOT RUN on stderr, stdout EMPTY, stdin "
CI25_CMDS = ("gh pr create", "gh pr merge 7 --squash", "ls")
CI26 = ("P17 r1 fold CX-B1 (backlog #811): cwd in a scratch repository holding its own ci-capacity hook: the PROJECT's "
        "main checkout's copy runs, never the scratch one")
CI27 = ("P17 r1 fold CX-B1 (backlog #811): the same cwd with CLAUDE_PROJECT_DIR unset: exit 1, ONE stderr line, NOT RUN, "
        "stdout empty, the scratch copy not run")
CI28 = ("P17 r2 fold R2-CX-B1 (backlog #811): cwd at that scratch repository's root with CLAUDE_PROJECT_DIR=. (relative): "
        "exit 1, ONE stderr line, NOT RUN, stdout empty, the scratch copy not run")
CI3 = ("⭐ land-1208 Phase 6 (row 19's world): a ci-capacity hook in a --separate-git-dir project (its common dir is not "
       "named .git) makes THREE git calls, each read at exactly 5 s: the route's worst layout")
CI2 = ("land-1208 Phase 6: a ci-capacity hook in an ordinary checkout makes TWO git calls, each read at exactly 5 s, "
       "so the three-call layout is the larger one")
CI3OWN = ("⭐ land-1208 r4 fold R4-CL-L1 (row 19's second world): a ci-capacity hook in a SUBMODULE, where git names the "
          "owner of its common dir (the elif arm), makes THREE git calls, each read at exactly 5 s, and runs ITS copy")


def ci_hook_json(command: str) -> str:
    return json.dumps({"hook_event_name": "PreToolUse", "tool_name": "Bash", "tool_use_id": "t", "cwd": "/",
                       "tool_input": {"command": command}}) + "\n"


def ci_capacity_cases(w: World) -> list[Case]:
    """Backlog #811 Task 5 (P17): the CI capacity gate runs from the MAIN checkout, and where it cannot it is NOT RUN on
    stderr with exit 1 and nothing on stdout: never a deny, and never #513's fixed JSON (which a deny reader would
    not read, but which is not the gate's answer either)."""
    return [Case(CI24, w.paths["wtci"], 0, w.hook(w.main, CI_PROBE), args=[CI_PROBE],
                 extra={"PROBE_EXIT": "0"}, project=str(w.paths["wtci"])),
            *(Case(CI25 + cmd, w.paths["wtnew"] / "scripts", 1, NOT_RAN, args=["ci-capacity-missing.sh"],
                   want_err="ci-capacity: NOT RUN", want_out="", stdin=ci_hook_json(cmd), want_err_lines=1)
              for cmd in CI25_CMDS),
            Case(CI26, w.paths["cirogue"] / "sub", 0, w.hook(w.main, CI_PROBE), args=[CI_PROBE],
                 extra={"PROBE_EXIT": "0"}),
            Case(CI27, w.paths["cirogue"], 1, NOT_RAN, args=[CI_PROBE], project=None,
                 want_err="ci-capacity: NOT RUN — the hook could not be started (CLAUDE_PROJECT_DIR is unset",
                 want_out="", want_err_lines=1, stdin=ci_hook_json("gh pr create")),
            Case(CI28, w.paths["cirogue"], 1, NOT_RAN, args=[CI_PROBE], project=".",
                 want_err="ci-capacity: NOT RUN — the hook could not be started (CLAUDE_PROJECT_DIR (.) is not an absolute",
                 want_out="", want_err_lines=1, stdin=ci_hook_json("gh pr create")),
            Case(CI3, w.paths["mK"], 0, w.hook(w.paths["mK"], CI_PROBE), args=[CI_PROBE], extra={"PROBE_EXIT": "0"},
                 project=str(w.paths["mK"]), want_calls=("clean",) * 3),
            Case(CI2, w.main / "scripts", 0, w.hook(w.main, CI_PROBE), args=[CI_PROBE], extra={"PROBE_EXIT": "0"},
                 want_calls=("clean",) * 2),
            Case(CI3OWN, w.paths["vend"], 0, w.hook(w.paths["vend"], CI_PROBE), args=[CI_PROBE],
                 extra={"PROBE_EXIT": "0"}, project=str(w.paths["vend"]), want_calls=("clean",) * 3)]


# Backlog #1106, review round 1 (CL-1): the hooks that run from the PROJECT folder. An independent copy of the launcher's list.
COMPACTION = ("compaction-warn.sh", "precompact-snapshot.sh", "compaction-boundary.sh", "compaction-print.sh")


def cw_ran(name: str) -> str:
    return f"⭐ #1106: {name} from an old worktree that lacks it runs the PROJECT's copy, with no git call"


CWREL = "#1106: a compaction hook with a RELATIVE project keeps the walk, with its warning"
CWUNSET = "#1106: a compaction hook with the project UNSET keeps the walk, with its warning"
CWNONE = "#1106: a compaction hook the project lacks is NOT RUN"


def compaction_cases(w: World) -> list[Case]:
    """Backlog #1106: registration and file come from one tree, the project's. W4 is the control: any other hook in the same
    old worktree still runs the worktree's own copy."""
    return [*(Case(cw_ran(n), w.paths["wt"], PROBE_RC, w.hook(w.main, n), args=[n], want_calls=()) for n in COMPACTION),
            Case(CWREL, w.main, PROBE_RC, w.hook(w.main, COMPACTION[0]), args=[COMPACTION[0]], project=".",
                 want_err=WARN_NOPROJ, want_err_lines=2),
            Case(CWUNSET, w.main, PROBE_RC, w.hook(w.main, COMPACTION[1]), args=[COMPACTION[1]], project=None,
                 want_err=WARN_NOPROJ, want_err_lines=2),
            Case(CWNONE, w.main, 1, NOT_RAN, args=[COMPACTION[0]], project=str(w.paths["wtnew"]),
                 want_err="run-hook: NOT RUN")]


def compaction_end_to_end(x: Path, launcher: str) -> tuple:
    """The REAL hooks and scripts in a project folder, and a worktree made before any of them: an automatic compaction, the
    next tool call and the restore, each through the registered command from inside that worktree."""
    main, old, no_gh = x / "e2e", x / "e2e-old", x / "e2e-bin"
    main.mkdir(parents=True)
    git(main, "init", "-q")
    put(main / ".claude/hooks/probe.sh", PROBE)
    git(main, "add", ".claude/hooks/probe.sh")
    git(main, "commit", "-q", "-m", "before the compaction hooks")
    git(main, "worktree", "add", "-q", "-b", "older", str(old))
    for f in [*(REPO_ROOT / ".claude/hooks").glob("*.sh"), *(REPO_ROOT / "scripts").glob("*.py")]:
        put(main / f.relative_to(REPO_ROOT), f.read_text())
    put(main / LAUNCHER_REL, launcher)
    put(no_gh / "gh", "#!/bin/sh\nexit 1\n")   # the capture asks for the open PRs: nothing leaves this machine
    env = {"PATH": f"{no_gh}{os.pathsep}{base_env()['PATH']}"}

    def hook(name: str, **payload) -> Result:
        return launch(old, str(main), [name], env, x / "e2e-out", stdin=json.dumps(
            {"session_id": "S-e2e", "cwd": str(old), **payload}))
    began = hook("precompact-snapshot.sh", trigger="auto")
    told = hook("compaction-warn.sh", hook_event_name="PostToolUse")
    shown = hook("compaction-print.sh", source="compact")
    own = launch(old, str(main), ["probe.sh"], {}, x / "e2e-own")
    snap = main / ".remember/compaction/S-e2e/snapshot.md"
    return ((began.rc, told.rc, shown.rc), "COMPACTION HAS BEGUN" in (told.out or ""),
            snap.is_file() and f"the session works in the worktree {old.resolve()}" in snap.read_text(),
            (old / ".remember").exists(), "PRE-COMPACTION SNAPSHOT" in (shown.out or ""), own.ran)


def r3_cases(w: World) -> list[Case]:
    """Backlog #513 r3: the r3 review's inputs and the GIT_* steering worlds, each with git's answer."""
    m, p, ran = w.main, w.paths, w.hook
    path = os.environ.get("PATH", "/usr/bin:/bin")
    return [
        Case(C1WB, p["wB"], PROBE_RC, ran(m, USAGE), args=[USAGE], project=str(p["wB"])),
        Case(B2, p["wtB2"], PROBE_RC, ran(p["wtB2"], USAGE), args=[USAGE],
             project=str(p["wtB2"])),
        Case(M1SEP, p["mK"], PROBE_RC, ran(p["mK"], USAGE), args=[USAGE],
             project=str(p["mK"])),
        Case(M1SUB, p["supx"] / "scripts", PROBE_RC, ran(p["supx"], USAGE), args=[USAGE],
             project=str(p["supx"])),
        Case(BARE, p["w3d"] / "scripts", 0, NOT_RAN, args=[USAGE], want_err=BARE_ERR, want_out=SYSTEM_JSON,
             project=str(p["w3d"])),
        Case(BAREGIT, p["w3g"] / "scripts", 0, NOT_RAN, args=[USAGE], want_err=BARE_ERR, want_out=SYSTEM_JSON,
             project=str(p["w3g"])),
        Case(SUBWT, p["vendwt"] / "scripts", PROBE_RC, ran(p["vend"], USAGE), args=[USAGE],
             project=str(p["vendwt"])),
        Case(SEPWT, p["mKwt"], 0, NOT_RAN, args=[USAGE], want_err=NOOWNER_ERR, want_out=SYSTEM_JSON,
             project=str(p["mKwt"])),
        Case(GITDIR_CWD, m / ".git", PROBE_RC, ran(m, USAGE), args=[USAGE]),
        Case(JUNK, p["junk"], PROBE_RC, ran(m, USAGE), args=[USAGE]),
        Case(STEER_DIR, p["wtnew"] / "scripts", PROBE_RC, ran(m, USAGE), args=[USAGE],
             extra={"GIT_DIR": str(p["steer"] / ".git"), "GIT_WORK_TREE": str(p["steer"])}),
        Case(STEER_COMMON, p["wtnew"] / "scripts", PROBE_RC, ran(m, USAGE), args=[USAGE],
             extra={"GIT_COMMON_DIR": str(p["steer"] / ".git")}),
        Case(STEER_CONFIG, m / "scripts", PROBE_RC, ran(m, USAGE), args=[USAGE],
             extra={"GIT_CONFIG_COUNT": "1", "GIT_CONFIG_KEY_0": "core.bare", "GIT_CONFIG_VALUE_0": "true"}),
        Case(STEER_CEIL, p["junk"], PROBE_RC, ran(m, USAGE), args=[USAGE], extra={"GIT_CEILING_DIRECTORIES": str(m)},
             project=str(p["junk"])),
        Case(FAKE_ONE, m / "scripts", 0, NOT_RAN, args=[USAGE], want_err=NL_ERR, want_out=SYSTEM_JSON,
             extra={"PATH": f"{p['fakebin-one']}:{path}"}),
        Case(SLOW, m / "scripts", 0, NOT_RAN, args=[USAGE], want_err=GITFAIL_ERR, want_out=SYSTEM_JSON,
             extra={"PATH": f"{p['fakebin-slow']}:{path}"}),
    ]


def real_name_cases(w: World) -> list[Case]:
    """r1 X3: each REAL usage hook name, from a worktree (main's copy) and unlocatable (NOT RUN, its own channel)."""
    out = []
    for n in REAL_USAGE:
        out.append(Case(real_ran(n), w.paths["wtnew"] / "scripts", PROBE_RC, w.hook(w.main, n), args=[n]))
        out.append(Case(real_not_run(n), w.paths["wtgone"], 0, NOT_RAN, args=[n], want_err=GITFAIL_ERR,
                        want_out=not_run_json(n), project=str(w.paths["wtgone"])))
    return out


W8ROOT = "W8 submodule, at its root: the PROJECT's hook, never the submodule's (backlog #829)"
W14UNSET = ("W14 CLAUDE_PROJECT_DIR unset, at main's root: main's own copy, as before backlog #829, with one warning "
            "(r2 fold R2-CX-H2)")
NOPROJ_ERR = "CLAUDE_PROJECT_DIR is unset"
WARN_NOPROJ = "is not an absolute path, so"
F829 = ("⭐ backlog #829 FAILS-IF: cwd in a scratch repository holding its own probe.sh, CLAUDE_PROJECT_DIR = the "
        "project: the PROJECT's copy runs, the scratch copy never")
F829U = "backlog #829: the same cwd, a usage hook: the PROJECT's main checkout's copy, never the scratch one"
F829REL = ("backlog #829 r2 fold (R2-CX-H2): cwd at the scratch repository's root, CLAUDE_PROJECT_DIR=. (relative): "
           "no usable project, so master's behaviour — the scratch copy — with one warning")
F829RELU = ("backlog #829 r2 fold (R2-CX-H2): the same, a usage hook: master's behaviour, the scratch repository's main "
            "checkout's copy, with the warning")
F829UNSET = ("backlog #829 r2 fold (R2-CX-H2): cwd in the scratch repository, CLAUDE_PROJECT_DIR unset: master's "
             "behaviour, the scratch copy, with one warning")
H2UNSET = ("⭐ backlog #829 r2 fold (R2-CX-H2): CLAUDE_PROJECT_DIR unset, cwd at a registered worktree whose gate exits "
           "2: the gate RUNS (2, as on master), one warning — never NOT RUN")
H2REL = ("backlog #829 r2 fold (R2-CX-H2): CLAUDE_PROJECT_DIR=. at a registered worktree whose gate exits 2: the gate "
         "RUNS (2, as on master), one warning — never NOT RUN")
H1FORGE = ("⭐ backlog #829 r2 fold (R2-CX-H1): a REGISTERED path holding \\001worktree <rogue>\\001 does not forge a "
           "field: cwd in the unregistered rogue runs the PROJECT's copy, never the rogue's")
M1PLAIN = ("backlog #829 r2 fold (R2-CX-M1): a usage hook, cwd in a scratch repository, CLAUDE_PROJECT_DIR an exported "
           "copy (no .git): the EXPORTED copy runs and git is never called")
M1PLAINOUT = ("backlog #829 r2 fold (R2-CX-M1): a usage hook, cwd outside any checkout, CLAUDE_PROJECT_DIR an exported "
              "copy (no .git): the EXPORTED copy runs and git is never called")
F829PLAIN = ("backlog #829: CLAUDE_PROJECT_DIR is a directory that is NOT a checkout: ITS copy runs, never the cwd "
             "repository's")
F829JUNK = ("backlog #829: a stray .git directory inside the project (git proves it is not a checkout): the PROJECT's "
            "copy, never the stray directory's")
F829GIT = ("backlog #829 r1 fold (R1-CL-L1): git cannot read the walked checkout and the project has not registered "
           "it (a pruned worktree): the PROJECT's copy")
F829JUNKF = ("backlog #829 r1 fold (R1-CL-L1): an EMPTY .git file inside the project (unregistered): the PROJECT's copy, "
             "never NOT RUN")
F829BROKE = ("backlog #829 r1 fold (R1-CL-L1/R1-CX-H1): a REGISTERED worktree whose .git git cannot read: ITS OWN copy, "
             "never NOT RUN and never the project's")
F829PREFIX = "backlog #829 r1 fold: a repository whose path is a PREFIX of a registered worktree's: the PROJECT's copy"
H1ERR = ("⭐ backlog #829 r1 fold (R1-CX-H1): every git call fails, cwd in a project worktree whose gate exits 2: the "
         "WORKTREE's gate runs (2, as on master), one warning")
H1SLOW = ("backlog #829 r1 fold (R1-CX-H1): git never answers (the registry lookup's 1 s alarm), cwd in a project "
          "worktree: the WORKTREE's gate runs (2, as on master)")
ALARM829 = ("⭐ land-1208 r1 fold (R1-CX-H1), Phase 6: a usage hook in a project worktree makes three git calls: the "
            "registry lookup read at 1 s, backlog #513's two at 2–5 s — the timer the fake git was started with, "
            "never the launcher's text")
ALARM829REG = ("⭐ land-1208 Phase 6: an ordinary gate in a project worktree makes ONE git call, the registry lookup, "
               "read at 1 s (the launcher adds at most 1 s before such a hook starts)")
H2PROJ = ("⭐ backlog #829 r1 fold (R1-CX-H2): only the PROJECT's lookups fail, cwd in a project worktree: the "
          "WORKTREE's gate (2), never the project's (0)")
H1USAGE = ("backlog #829 r1 fold (R1-CX-H1): the walk's lookups fail but git answers #513's question: a usage hook "
           "still resolves the main checkout's copy (as on master)")
H1USAGEALL = ("backlog #829 r1 fold: every git call fails, a usage hook in a project worktree: NOT RUN on its own "
              "channel at #513's lookup (as on master)")
WARN_ERR = "git could not list the project's worktrees"


def impostor_case(shape: str) -> str:
    return (f"backlog #829 r1 fold (R1-CL-M1): a directory whose .git only POINTS at the project's repository "
            f"({shape}): the PROJECT's copy, never its own")
NOTABS_ERR = "is not an absolute path"


def foreign_cases(w: World) -> list[Case]:
    """Backlog #829: the walk only PROPOSES a checkout; CLAUDE_PROJECT_DIR decides whether the cwd's copy is trusted."""
    m, p, ran = w.main, w.paths, w.hook
    rogue = p["cirogue"]
    path = os.environ.get("PATH", "/usr/bin:/bin")
    return [
        Case(F829, rogue / "sub", PROBE_RC, ran(m)),
        Case(F829U, rogue / "sub", PROBE_RC, ran(m, USAGE), args=[USAGE]),
        Case(F829REL, rogue, PROBE_RC, ran(rogue), project=".", want_err=WARN_NOPROJ, want_err_lines=2),
        Case(F829RELU, rogue, PROBE_RC, ran(rogue, USAGE), args=[USAGE], project=".", want_err=WARN_NOPROJ),
        Case(F829UNSET, rogue, PROBE_RC, ran(rogue), project=None, want_err=WARN_NOPROJ, want_err_lines=2),
        Case(H2UNSET, p["wtgate"], 2, ran(p["wtgate"], GATE), args=[GATE], project=None, want_err=WARN_NOPROJ,
             want_err_lines=2),
        Case(H2REL, p["wtgate"], 2, ran(p["wtgate"], GATE), args=[GATE], project=".", want_err=WARN_NOPROJ,
             want_err_lines=2),
        Case(H1FORGE, p["forgee"], PROBE_RC, ran(m)),
        Case(M1PLAIN, rogue / "sub", PROBE_RC, ran(p["plainproj"], USAGE), args=[USAGE], project=str(p["plainproj"]),
             no_call_log=p["gitlog"]),
        Case(M1PLAINOUT, p["export"], PROBE_RC, ran(p["plainproj"], USAGE), args=[USAGE],
             project=str(p["plainproj"]), no_call_log=p["gitlog"]),
        Case(F829PLAIN, rogue / "sub", PROBE_RC, ran(p["plainproj"]), project=str(p["plainproj"])),
        Case(F829JUNK, p["junk"], PROBE_RC, ran(m)),
        Case(F829GIT, p["wtgone"], PROBE_RC, ran(m)),
        Case(F829JUNKF, p["junkf"], PROBE_RC, ran(m)),
        Case(F829BROKE, p["wtbroke"] / "scripts", PROBE_RC, ran(p["wtbroke"])),
        Case(F829PREFIX, p["wtne"], PROBE_RC, ran(m)),
        *(Case(impostor_case(shape), p[f"imp-{shape}"] / "sub", PROBE_RC, ran(m)) for shape in IMPOSTORS),
        # R1-CX-H1/H2: when git cannot answer, the walked checkout behaves as on master (its own copy) with ONE warning
        # line (the probe adds its own stderr line: two in all).
        Case(H1ERR, p["wtnew"] / "scripts", 2, ran(p["wtnew"], GATE), args=[GATE], want_err=WARN_ERR,
             want_err_lines=2, extra={"PATH": f"{p['fakebin-fail']}:{path}"}),
        Case(H1SLOW, p["wtnew"] / "scripts", 2, ran(p["wtnew"], GATE), args=[GATE], want_err=WARN_ERR,
             want_err_lines=2, extra={"PATH": f"{p['fakebin-slow']}:{path}"}),
        Case(ALARM829, p["wtnew"] / "scripts", PROBE_RC, ran(m, USAGE), args=[USAGE],
             want_calls=("registry", "clean", "clean")),
        Case(ALARM829REG, p["wtnew"] / "scripts", 2, ran(p["wtnew"], GATE), args=[GATE], want_calls=("registry",)),
        Case(H2PROJ, p["wtnew"] / "scripts", 2, ran(p["wtnew"], GATE), args=[GATE], want_err=WARN_ERR,
             want_err_lines=2, extra={"PATH": f"{p['fakebin-projfail']}:{path}"}),
        Case(H1USAGE, p["wtnew"] / "scripts", 2, ran(m, USAGE), args=[USAGE], want_err=WARN_ERR,
             extra={"PATH": f"{p['fakebin-walkfail']}:{path}", "PROBE_EXIT": "2"}),
        Case(H1USAGEALL, p["wtnew"] / "scripts", 0, NOT_RAN, args=[USAGE], want_err=GITFAIL_ERR, want_out=SYSTEM_JSON,
             extra={"PATH": f"{p['fakebin-fail']}:{path}"}),
        # The 10-26 review's design stands for the project's OWN worktrees: proven, so the worktree's copy runs (W2–W5).
    ]


def real_ran(n: str) -> str:
    return f"X3 {n} in a post-launcher worktree: MAIN's copy"


def real_not_run(n: str) -> str:
    return f"X3 {n} with no locatable main: NOT RUN, exit 0, its own JSON channel on stdout"


def verdict(got: tuple, want: tuple) -> bool:
    """A world passes only when the exit code AND the file that ran BOTH match — never the code alone."""
    return got == want


W10 = "W10 cwd outside any checkout: the project dir's hook"
_OUT = "PREROOT #688 cwd at an exported tree's root (no .git anywhere), CLAUDE_PROJECT_DIR unset: "
OUT_PLAIN = _OUT + "a non-usage hook is NOT RUN, exit 1, nothing on stdout"
OUT_USAGE = _OUT + "a usage hook is NOT RUN, exit 0, its fixed systemMessage on stdout"
OUT_PROMPT = _OUT + "the prompt hook is NOT RUN, exit 0, its fixed additionalContext on stdout"
NOROOT_ERR = "no checkout contains"
_GONE = "PREROOT #688 a cwd deleted under the session: "
GONE_PLAIN = _GONE + "a non-usage hook is NOT RUN, exit 1, nothing on stdout"
GONE_USAGE = _GONE + "a usage hook is NOT RUN, exit 0, its fixed systemMessage on stdout"
GONE_PROMPT = _GONE + "the prompt hook is NOT RUN, exit 0, its fixed additionalContext on stdout"
NOCWD_ERR = "cannot read the cwd"
U1 = "U1 a usage hook in a post-launcher worktree: the MAIN checkout's copy, not the branch's (backlog #513)"
U2 = "U2 a usage hook in a worktree whose .git names its gitdir RELATIVELY: MAIN's copy"
U3 = "U3 a usage hook in a submodule (no commondir): the SUBMODULE's own copy"
U4 = "U4 a worktree whose commondir is not a .git directory: NOT RUN, its own and that dir's copies NOT run"
U5 = "U5 a usage hook under a .git file that names no gitdir: NOT RUN, its own copy NOT run"
GONE = "U4 a worktree whose commondir names a missing directory: NOT RUN, its own copy NOT run"
DANG = "C1 a worktree whose gitdir is gone (main renamed, worktree pruned): NOT RUN, its own copy NOT run"
NOCD = "C1 a worktree whose gitdir has no commondir: NOT RUN, its own copy NOT run (r1 X1)"
UNREAD = "C1 a worktree whose gitdir cannot be read: NOT RUN, its own copy NOT run"
LOCKGIT = "C1 a worktree whose .git file cannot be read: NOT RUN, neither copy run"
NL = "X2 a worktree of a main checkout whose path holds a newline: NOT RUN, its own copy NOT run"
NLCD = "X2 a commondir that holds a newline: NOT RUN, even though its first line names main's .git"
SYM = ("C2 a main checkout whose .git is a symlink: git's main (the common dir's parent) has no copy, so NOT RUN — "
       "neither the worktree's nor the symlink holder's copy")
NOCDOBJ = ("C1 r2 a worktree's gitdir with no commondir but an objects/ (a repository's shape): git reads a standalone "
           "repository, so ITS OWN copy runs (r3: git's answer)")
DECOY = "C1 r2 a commondir naming an EMPTY directory called decoy/.git: NOT RUN, the decoy's copy NOT run"
OTHER = ("C1 r2 a commondir naming ANOTHER real repository's .git: git names that repository's checkout main, so ITS "
         "copy runs (r3: git's answer)")
JUNKGD = "C1 r2 a gitdir with no commondir, not at a worktree path, that is not a repository: NOT RUN"
FAKE_PARTS = ("HEAD", "objects", "refs")  # a git repository's three parts (git's own repository test)


def fake_case(part: str) -> str:
    if part == "HEAD":  # r3, measured under git 2.49: a common dir's HEAD is not what git tests; objects/ and refs/ are
        return ("C1 r2 a common dir that contains the gitdir but has no HEAD: git still reads it, so ITS copy runs "
                "(r3: git's answer)")
    return f"C1 r2 a common dir that contains the gitdir but has no {part}: NOT RUN, its copy NOT run"


# Backlog #513 r3: the r3 review's inputs (C1, B2, M1, M3) and the GIT_* steering worlds.
C1WB = "C1 r3 a directory whose .git file names main's own .git: git's common dir is main's, so MAIN's copy"
B2 = ("B2 r3 a worktree gitdir moved out of worktrees/, commondir removed, objects/ made: git reads a standalone "
      "repository, so ITS OWN copy (git's answer)")
M1SEP = ("M1 r3 a main checkout whose separate git dir is at …/worktrees/<name>: ITS OWN copy (the r2 path rule "
         "refused it; git-dir == common-dir)")
M1SUB = "M1 r3 a submodule at worktrees/x: ITS OWN copy (the r2 path rule refused it; git names it from its git dir)"
BARE = "M3 r3 a worktree of a BARE repository: NOT RUN (no main checkout), its own copy NOT run"
BAREGIT = ("M3 r3 a worktree of a bare repository named .git beside a usage hook: NOT RUN, neither its own nor the "
           "parent's copy run")
SUBWT = "M3 r3 a worktree of a submodule: the SUBMODULE checkout's copy (git names it from the common dir)"
SEPWT = ("M3 r3 a worktree of a main checkout with a separate git dir: NOT RUN (git cannot name its main), its own "
         "copy NOT run")
GITDIR_CWD = "r3 a usage hook with the cwd inside main's .git directory: main's copy (git runs at the checkout root)"
JUNK = "r3 a stray empty .git directory inside main: git finds main, so MAIN's copy"
STEER_DIR = "r3 GIT_DIR and GIT_WORK_TREE naming another repository do not steer a usage hook: MAIN's copy"
STEER_COMMON = "r3 GIT_COMMON_DIR naming another repository does not steer a usage hook: MAIN's copy"
STEER_CONFIG = "r3 GIT_CONFIG_COUNT setting core.bare=true does not steer a usage hook: MAIN's copy"
STEER_CEIL = "r3 GIT_CEILING_DIRECTORIES at main does not steer a usage hook under a stray .git: MAIN's copy"
FAKE_ONE = "r3 a git that answers one line: NOT RUN, nothing runs"
SLOW = "r3 a git that never answers: NOT RUN after the launcher's 5 s alarm, nothing runs"
GITFAIL_ERR = "git cannot read the repository"
NL_ERR = "is not three lines"
BARE_ERR = "is bare"
NOOWNER_ERR = "names no main checkout"
IO_CASES = ("stdin reaches the hook, byte for byte",
            "an ordinary hook is passed NO argument (its name is not forwarded)")
# Backlog #811 Task 11 Phase 6 (docs/reviews/architecture-review-2026-12-06-ci-capacity-post-hook.md, item 2): a
# ci-capacity* hook is passed EXACTLY ONE argument, the common directory the launcher's own git named, so the hook
# never asks git where it is. Each world: (name, project, extra environment).
CI_ARG_CASES = (
    "P6 a ci-capacity hook from the main checkout is passed ONE argument: main's common directory",
    "P6 a ci-capacity hook whose project is a linked worktree is passed ONE argument: main's common directory",
    "P6 a ci-capacity hook under an ambient GIT_DIR/GIT_WORK_TREE naming another repository: main's common directory",
    "P6 a ci-capacity hook under an ambient GIT_COMMON_DIR naming another repository: main's common directory")
STREAM_CASES = ("exit 0 with stdout (the shape of the push gate's DENY): stdout, stderr and code arrive exactly",
                "exit 2 (a blocking hook): stdout, stderr and code arrive exactly")
MSG_CASE = "NOT RUN names the hook and says no other checkout's copy is used"
USAGE_MSG_CASE = "a usage hook's NOT RUN names the hook and backlog #513"


def run_worlds(w: World, markers: Path, only: frozenset[str] | None = None) -> list[tuple[str, tuple, tuple]]:
    """(name, got, want) for every world — or only the ones named — plus the I/O contract and the
    NOT RUN message, each read off one ordinary run."""
    out = []
    timer_path = f"{w.paths['fakebin-timer']}:{os.environ.get('PATH', '/usr/bin:/bin')}"
    for i, c in enumerate(cases(w)):
        if only is not None and c.name not in only:
            continue
        project = str(w.main) if c.project == "main" else c.project
        if c.cwd is None:
            out.append((c.name, (f"NOT RUN — no base without a .git ancestor among "
                                 f"{[str(b) for b in outside_candidates()]}",), (c.want_rc, c.want_ran)))
            continue
        # land-1208 Phase 6: the timer fake is first on PATH unless the world names its own git, so EVERY launcher
        # git call the corpus makes is held to its bound (call_faults), and a world that owes calls counts them.
        timed = "PATH" not in c.extra
        extra = c.extra if not timed else {**c.extra, "PATH": timer_path}
        log = w.paths["gitlog"]
        if c.no_call_log is not None:
            c.no_call_log.unlink(missing_ok=True)

        def run(c=c, i=i, extra=extra, project=project) -> Result:
            return launch(c.cwd, project, c.args, extra, markers / f"m{i}", vanish=c.vanish, stdin=c.stdin)
        # r4 fold R4-CL-L2: EVERY timed world is observed (owing 0 calls when it counts none), so a reading below its
        # bound re-runs wherever it is read, and the exact bound (call_faults) never turns one slow exec into a red.
        if timed:
            calls, runs, r = observe_calls(run, log, len(c.want_calls or ()))
            if calls is None:
                calls, fault = short_log(log, w.paths["fakebin-timer"] / "git", find_perl())
                if calls is None:
                    out.append((c.name, (f"{CANNOT_RUN_MARK} the route owes {len(c.want_calls)} git call(s), "
                                         f"{OBSERVE_TRIES} runs logged fewer and the timer fake no longer logs: {fault}",),
                                (c.want_rc, c.want_ran)))
                    continue
        else:
            r, calls = run(), []
        got, want = (r.rc, r.ran), (c.want_rc, c.want_ran)
        if c.no_call_log is not None:
            got, want = got + (c.no_call_log.exists(),), want + (False,)
        if timed:
            got, want = got + (call_faults(calls),), want + ([],)
        if timed and c.want_calls is not None:
            got = got + (tuple(call_kind(a) for _, a in calls),)
            want = want + (c.want_calls,)
        if c.want_err is not None:
            got, want = got + (c.want_err in r.err,), want + (True,)
        if c.want_out is not None:
            got, want = got + (r.out,), want + (c.want_out,)
        if c.want_err_lines is not None:
            got, want = got + (len(r.err.splitlines()),), want + (c.want_err_lines,)
        out.append((c.name, got, want))
    if only is None or not only.isdisjoint(IO_CASES):
        r = launch(w.main / "scripts", str(w.main), ["probe.sh"], {}, markers / "io", stdin="io-payload-811\n")
        out.append((IO_CASES[0], (r.rc, r.stdin), (PROBE_RC, "io-payload-811\n")))
        out.append((IO_CASES[1], (r.rc, r.argc), (PROBE_RC, "0")))
    if only is None or not only.isdisjoint(CI_ARG_CASES):
        # An INDEPENDENT expectation: the real path of main's `.git`, never the launcher's own git question.
        want_common = os.path.realpath(w.main / ".git")
        steer = w.paths["steer"]
        for name, project, extra in zip(CI_ARG_CASES, (str(w.main), str(w.paths["wtci"]), str(w.main), str(w.main)),
                                        ({}, {}, {"GIT_DIR": str(steer / ".git"), "GIT_WORK_TREE": str(steer)},
                                         {"GIT_COMMON_DIR": str(steer / ".git")})):
            if only is not None and name not in only:
                continue
            r = launch(w.main / "scripts", project, [CI_PROBE], extra, markers / "ciarg")
            out.append((name, (r.rc, r.ran, r.argc, r.arg),
                        (PROBE_RC, w.hook(w.main, CI_PROBE), "1", want_common)))
    for name, code in zip(STREAM_CASES, ("0", "2")):
        if only is None or name in only:
            r = launch(w.main / "scripts", str(w.main), ["probe.sh"], {"PROBE_EXIT": code}, markers / "streams")
            out.append((name, (r.rc, r.out, r.err), (int(code), PROBE_STDOUT, PROBE_STDERR)))
    if only is None or MSG_CASE in only:
        r = launch(w.paths["wtmiss"] / "scripts", str(w.main), ["probe.sh"], {}, markers / "msg")
        out.append((MSG_CASE, ("NOT RUN probe.sh" in r.err, "no other checkout's copy is used" in r.err),
                    (True, True)))
    if only is None or USAGE_MSG_CASE in only:
        r = launch(w.paths["wtbare"], str(w.paths["wtbare"]), [USAGE], {}, markers / "umsg")
        out.append((USAGE_MSG_CASE, (r.rc, f"NOT RUN {USAGE}" in r.err, "backlog #513" in r.err), (0, True, True)))
    return out


# ─── the launcher's mutants: every lost design, applied as a text edit ─────────────────────────────
@dataclass
class Mutant:
    name: str
    old: str
    new: str
    killers: tuple[str, ...]  # world names that MUST go red under this mutant


MUTANTS = [
    Mutant("m1 always the project dir (r1)",
           'hook="$root/.claude/hooks/$name"', 'hook="$CLAUDE_PROJECT_DIR/.claude/hooks/$name"',
           ("W4 pre-launcher worktree outside main, a subdirectory: its OWN hook",)),
    Mutant("m2 a launcher marker is required (r3)",
           'if [ -e "$dir/.git" ]; then', 'if [ -e "$dir/.git" ] && [ -f "$dir/.claude/hooks/run-hook.sh" ]; then',
           ("W4 pre-launcher worktree outside main, a subdirectory: its OWN hook",
            "W5 pre-launcher worktree nested under main, a subdirectory: its OWN hook")),
    Mutant("m3 a missing hook runs the project dir's copy (r2 XM3)",
           'if [ ! -f "$hook" ]; then',
           'if [ ! -f "$hook" ]; then hook="$CLAUDE_PROJECT_DIR/.claude/hooks/$name"; fi; if false; then',
           ("W6 hook missing in the cwd's worktree: NOT RUN, and main's copy is NOT run",)),
    Mutant("m3b the hook file is the walk's marker (r2)",
           'if [ -e "$dir/.git" ]; then', 'if [ -e "$dir/.git" ] && [ -f "$dir/.claude/hooks/$name" ]; then',
           ("W6 hook missing in the cwd's worktree: NOT RUN, and main's copy is NOT run",)),
    Mutant("m4 the OUTERMOST .git, not the nearest",
           "then root=$dir; break; fi", "then root=$dir; fi",
           ("W5 pre-launcher worktree nested under main, at its root: its OWN hook",)),
    Mutant("m5 .git must be a directory",
           '[ -e "$dir/.git" ]', '[ -d "$dir/.git" ]',
           ("W2 post-launcher worktree, at its root: the WORKTREE's hook",)),
    Mutant("m6 the logical pwd, not pwd -P",
           "dir=$(pwd -P && echo .)", "dir=$(pwd && echo .)",
           ("W11 symlink inside main pointing into a worktree: the PHYSICAL checkout's hook",)),
    Mutant("m7 dirname, not ${dir%/*} (r3 F2)",
           "  dir=${dir%/*}", '  dir=$(dirname "$dir")',
           ("W13 a checkout whose path ends in a newline: ITS hook, not the sibling's",)),
    Mutant("m8 NOT RUN exits 0",
           "(no other checkout's copy is used)\" >&2\n  exit 1", "(no other checkout's copy is used)\" >&2\n  exit 0",
           ("W6 hook missing in the cwd's worktree: NOT RUN, and main's copy is NOT run",)),
    Mutant("m9 ask git first (r2)",
           "  root=\n  while :; do", '  root=$(git rev-parse --show-toplevel 2>/dev/null)\n  while [ -z "$root" ]; do',
           ("W7 GIT_DIR and GIT_WORK_TREE naming main do not steer it",)),
    Mutant("m10 the no-.git fallback is removed",
           '    root=$proj\n    [ -z "$projabs" ]', '    not_run "m10"\n    [ -z "$projabs" ]',
           (W10,)),
    # Backlog #829: the walk only PROPOSES a checkout; CLAUDE_PROJECT_DIR decides.
    Mutant("n1 the walk is trusted unqualified (backlog #829's defect)",
           '    if [ "$root" != "$projp" ]; then\n', "    if false; then\n", (F829, F829U, F829JUNK, W8ROOT)),
    # r1 fold: the proof is the project's worktree REGISTRY; a git that cannot answer keeps master's behaviour.
    Mutant("n2 any listing proves the walked checkout (the registry is not consulted: R1-CL-M1)",
           '[ "$f" = "worktree $root" ] && listed=1', "listed=1",
           (impostor_case("symlink"), impostor_case("gitdir-rel"), impostor_case("gitdir-worktree"), F829JUNKF,
            F829GIT, F829)),
    Mutant("n3 a registered path's PREFIX proves the walked checkout (the field is not matched whole)",
           '[ "$f" = "worktree $root" ]', '[ "${f#"worktree $root"}" != "$f" ]', (F829PREFIX,)),
    Mutant("n4 a git that cannot list runs the PROJECT's copy (R1-CX-H2: the 10-26 review's r1 fallback)",
           '          echo "run-hook: WARNING $name — git could not list',
           '          root=$proj; echo "run-hook: WARNING $name — git could not list', (H1ERR, H1SLOW, H2PROJ)),
    Mutant("n4b a git that cannot list is NOT RUN (R1-CX-H1: skips the worktree's gate)",
           '          echo "run-hook: WARNING $name — git could not list',
           '          not_run "n4b"; echo "run-hook: WARNING $name — git could not list', (H1ERR, H1SLOW, H2PROJ, H1USAGE)),
    Mutant("n4c a failed listing reads as an EMPTY one (git's exit status is not carried to the reader)",
           "printf 'rc=%s\\0' \"$?\")", "printf 'rc=0\\0')", (H1ERR, H1SLOW, H2PROJ)),
    Mutant("n4d the fallback is silent (no warning line)",
           '          echo "run-hook: WARNING $name — git could not list',
           '          : "run-hook: WARNING $name — git could not list', (H1ERR, H1SLOW, H2PROJ)),
    # land-1208 r1 fold R1-CX-H1: the registry lookup has its own 1 s alarm, so it cannot spend a hook's timeout.
    Mutant("n4f the registry lookup is armed at 5 s (spends 5 s of check-idle-stop's 10 s before it starts)",
           "registry_alarm_s=1\n", "registry_alarm_s=5\n", (ALARM829,)),
    Mutant("n4g the registry lookup goes through git_clean (the 5 s alarm)",
           'git_alarmed "$registry_alarm_s" -C "$proj" worktree', 'git_clean -C "$proj" worktree', (ALARM829,)),
    Mutant("n4h git_clean is armed at the registry's 1 s (backlog #513's lookups lose their 5 s)",
           'git_clean() { git_alarmed "$clean_alarm_s" "$@"; }', 'git_clean() { git_alarmed "$registry_alarm_s" "$@"; }',
           (ALARM829,)),
    # land-1208 r2 fold R2-CL-M1: perl ignores the seconds it is handed, so the ARMED alarm differs from the argument.
    Mutant("n4i perl arms 5 s whatever it is handed (R1-CX-H1 back: the registry lookup spends 5 s)",
           "exec perl -e 'alarm shift; exec @ARGV or exit 127'",
           "exec perl -e 'shift; alarm 5; exec @ARGV or exit 127'", (ALARM829,)),
    Mutant("n4j perl arms 30 s whatever it is handed",
           "exec perl -e 'alarm shift; exec @ARGV or exit 127'",
           "exec perl -e 'shift; alarm 30; exec @ARGV or exit 127'", (ALARM829,)),
    # land-1208 Phase 6: the r1–r3 review fixtures that fooled a TEXT reading, now judged by the timer each git call
    # reads (ALARM829*, call_faults) and by the calls the ci route makes (CI3, CI2). Each was red-checked against the
    # old ALARM829 recorder and row 19's text scan: core30, fork, heredoc, alarmed30, baregit and trap survived both.
    Mutant("p6a perl overrides its own alarm with CORE::alarm(30) (R3-CX-M1: the recorder saw 1 s and 5 s)",
           "exec perl -e 'alarm shift; exec @ARGV or exit 127'",
           "exec perl -e 'alarm shift; CORE::alarm(30); exec @ARGV or exit 127'", (ALARM829, ALARM829REG, CI3)),
    Mutant("p6b perl arms nothing (every git call can hang the hook's whole budget)",
           "exec perl -e 'alarm shift; exec @ARGV or exit 127'",
           "exec perl -e 'shift; exec @ARGV or exit 127'", (ALARM829, ALARM829REG, CI3)),
    Mutant("p6c perl runs git as a CHILD (system), so the alarm kills perl and git lives on",
           "exec perl -e 'alarm shift; exec @ARGV or exit 127'",
           "exec perl -e 'alarm shift; exit(system(@ARGV) >> 8)'", (ALARM829, ALARM829REG, CI3)),
    Mutant("p6d a here-document holding `else` and `fi` before a git_clean in the ci arm (R3-CX-L1: row 19 cut early)",
           "else\n  dir=$(pwd -P && echo .)",
           "  cat <<'END' >/dev/null\nelse\nfi\nEND\n  : \"$(git_clean -C \"$root\" status)\"\n"
           "else\n  dir=$(pwd -P && echo .)", (CI3, CI2)),
    Mutant("p6e a nested if whose UNINDENTED else holds a git_clean in the ci arm (R2-CL-L1: the first-else cut)",
           "else\n  dir=$(pwd -P && echo .)",
           '  if [ -n "$x" ]; then :\nelse\n  : "$(git_clean -C "$root" status)"\nfi\n'
           "else\n  dir=$(pwd -P && echo .)", (CI3, CI2)),
    Mutant("p6f a ci-route call armed 30 s through git_alarmed with a literal (R2-CL-L2: calls counted, not their cost)",
           '    bare=$(git_clean -C "$root" config --bool core.bare 2>/dev/null)\n',
           '    : "$(git_clean -C "$root" status)"\n'
           '    bare=$(git_alarmed 30 -C "$root" config --bool core.bare 2>/dev/null)\n', (CI3, ALARM829)),
    Mutant("p6g a bare git call, no alarm at all, in the ci route",
           "    root=$main;;\n", '    : "$(git -C "$root" status)"\n    root=$main;;\n', (CI3, ALARM829)),
    Mutant("p6h SIGALRM ignored for the whole launcher (perl's alarm then kills nothing)",
           "clean_alarm_s=5\n", "trap '' ALRM\nclean_alarm_s=5\n", (ALARM829, ALARM829REG, CI3)),
    # land-1208 r4 fold: the two launchers the Phase 6 rebuild let through where master's row 19 refused them.
    Mutant("p6i git_clean armed at 2 s (R4-CL-L2: a slow rev-parse ends the ci route in a non-blocking NOT RUN)",
           "clean_alarm_s=5\n", "clean_alarm_s=2\n", (ALARM829, CI3, CI2, CI3OWN)),
    Mutant("p6j a fourth git_clean call only on the owner-success (submodule) arm (R4-CL-L1: master counted 4 sites)",
           "      main=$owner\n", '      main=$owner; : "$(git_clean -C "$owner" status)"\n', (CI3OWN,)),
    Mutant("n4e a project dir that is not a checkout is asked git anyway (its failure keeps the cwd's copy)",
           '      if [ ! -e "$proj/.git" ]; then', "      if false; then", (F829PLAIN,)),
    # r2 fold R2-CX-H2: no usable project keeps master's behaviour (n5 and n6 tested the r1 NOT RUN, now the defect).
    Mutant("n5 an unset or relative CLAUDE_PROJECT_DIR is NOT RUN (R2-CX-H2: skips a gate master ran)",
           '    echo "run-hook: WARNING $name — CLAUDE_PROJECT_DIR',
           '    not_run "n5"; echo "run-hook: WARNING $name — CLAUDE_PROJECT_DIR',
           (H2UNSET, H2REL, W14UNSET, F829UNSET, F829REL, F829RELU)),
    Mutant("n6 a relative CLAUDE_PROJECT_DIR is taken as the project (read against the cwd, no warning)",
           "  case $proj in /*) projabs=1;;", "  case $proj in ?*) projabs=1;;", (F829REL, H2REL)),
    Mutant("n7 an unproven checkout is NOT RUN instead of the project's copy (blocks every foreign cwd)",
           'elif [ -z "$listed" ]; then root=$proj', 'elif [ -z "$listed" ]; then not_run "n7"',
           (F829, W8ROOT, impostor_case("symlink"))),
    # r2 fold R2-CX-H1: fields are read NUL-delimited and compared whole.
    Mutant("n8 a \\001 inside a path is read as a field boundary (46bb1ba6's NUL-to-\\001 translation: a forged field)",
           "-z 2>/dev/null; printf", "-z 2>/dev/null | tr '\\001' '\\0'; printf", (H1FORGE,)),
    Mutant("n9 the no-project warning is silent (R2-CX-H2)",
           '    echo "run-hook: WARNING $name — CLAUDE_PROJECT_DIR',
           '    : "run-hook: WARNING $name — CLAUDE_PROJECT_DIR', (H2UNSET, H2REL, W14UNSET)),
    # r2 fold R2-CX-M1: an exported project's usage hook never asks git.
    Mutant("n10 an exported project's usage hook still asks git (R2-CX-M1)",
           "case ${exported:+exported-}$name in", "case $name in", (M1PLAIN, M1PLAINOUT)),
    Mutant("m11 the empty-name refusal is removed",
           "  '') echo \"run-hook: refused an empty hook name\" >&2; exit 2;;\n", "",
           ("refused name `` (empty; exit 2, nothing runs)",)),
    Mutant("m12 the `*/*` refusal is removed (masked for `../x.sh` by `.*`)",
           "  */*) echo \"run-hook: refused hook name '$name' — a name, not a path\" >&2; exit 2;;\n", "",
           ("refused name `a/b.sh` (exit 2, nothing runs)",)),
    Mutant("m13 the `.*` refusal is removed",
           "  .*) echo \"run-hook: refused hook name '$name' — it starts with '.'\" >&2; exit 2;;\n", "",
           ("refused name `.x.sh` (exit 2, nothing runs)",)),
    Mutant("m14 extra arguments are forwarded",
           '[ $# -eq 1 ] || {', '[ $# -ge 1 ] || {',
           ("an extra argument is refused (exit 2, nothing runs)",)),
    Mutant("m15 stdin is not forwarded",
           'exec bash "$hook" "$@"', 'exec bash "$hook" "$@" </dev/null',
           ("stdin reaches the hook, byte for byte",)),
    Mutant("m16 the hook's stdout is dropped (r1 M1: every push gate DENY is lost)",
           'exec bash "$hook" "$@"', 'exec bash "$hook" "$@" >/dev/null', (STREAM_CASES[0],)),
    Mutant("m17 the hook's stderr is dropped", 'exec bash "$hook" "$@"', 'exec bash "$hook" "$@" 2>/dev/null',
           (STREAM_CASES[1],)),
    Mutant("m18 the hook's stderr is merged into stdout", 'exec bash "$hook" "$@"', 'exec bash "$hook" "$@" 2>&1',
           (STREAM_CASES[0],)),
    # Backlog #811 Task 11 Phase 6 (item 2): the common directory reaches a ci-capacity* hook ONLY, and it is the one
    # the launcher's scrubbed git named, never one an ambient GIT_* variable steers.
    Mutant("m18b the argument is passed to EVERY hook",
           'set --; case $name in ci-capacity*) set -- "$common";; esac', 'set -- "${common-}"',
           (IO_CASES[1],)),
    Mutant("m18c the argument is a GIT_DIR-steered git answer",
           'set -- "$common";;', 'set -- "$(git rev-parse --path-format=absolute --git-common-dir)";;',
           (CI_ARG_CASES[2], CI_ARG_CASES[3])),
    # Backlog #513: the usage-pace exception.
    Mutant("u1 the usage-pace exception is gone (the branch's copy runs)", "  usage-pace-*|ci-capacity*)",
           "  usage-pace-none-*|ci-capacity*)", (U1, U2)),
    Mutant("u8 the exception covers EVERY hook", "  usage-pace-*|ci-capacity*)", "  *)",
           ("U6 a NON-usage hook in the same worktree still runs the WORKTREE's copy",)),
    # Backlog #513 r3 (Phase 6): git names the main checkout. The r1/r2 hand-parsing mutants (u2–u7, c1a–c1g, r2a–r2g)
    # are retired with the code they mutated; every input they were killed by is still a case above.
    Mutant("g0 the session's GIT_* environment reaches git (PR #409 r2's loss)",
           '  for v in $(compgen -e); do case $v in GIT_*) unset "$v";; esac; done\n', "",
           (STEER_DIR, STEER_COMMON, STEER_CONFIG, STEER_CEIL)),
    Mutant("g0b only GIT_DIR is unset (a hand-kept list)", 'case $v in GIT_*) unset', 'case $v in GIT_DIR) unset',
           (STEER_COMMON, STEER_CONFIG, STEER_CEIL)),
    Mutant("g1 git runs with no alarm", "exec perl -e 'alarm shift; exec @ARGV or exit 127' \"$secs\" git", "exec git",
           (SLOW,)),
    Mutant("g2 a git failure is not refused",
           '|| usage_not_run "git cannot read', '|| : "git cannot read', (GONE, DANG)),
    Mutant("g3 a newline in git's answer is not refused",
           """case $top in *$'\\n'*) usage_not_run""", """case $top in *$'\\n'*) : usage_not_run""", (NL,)),
    Mutant("g4 an answer of fewer than three lines is not refused",
           'if [ "$gd" = "$out" ] || [ "$common" = "$rest" ] || [ -z "$top" ]; then', "if false; then", (FAKE_ONE,)),
    Mutant("g5 a bare common dir is not refused", 'if [ "$bare" = true ]; then', "if false; then", (BARE, BAREGIT)),
    Mutant("g6 a common dir named .git does not name its parent main",
           'if [ "${common##*/}" = .git ]; then', "if false; then", (U1, C1WB)),
    Mutant("g7 the common dir's own work tree (a submodule's core.worktree) is not asked",
           'elif owner=$(git_clean -C "$common" rev-parse --show-toplevel 2>/dev/null) && [ -n "$owner" ]; then',
           "elif false; then", (SUBWT,)),
    Mutant("g8 a checkout with a separate git dir is refused (r2's M1 regression)",
           'elif [ "$gd" = "$common" ]; then', "elif false; then", (M1SEP, B2, NOCDOBJ)),
    Mutant("g9 a linked worktree whose main git cannot name runs its own copy",
           'elif [ "$gd" = "$common" ]; then', "elif :; then", (SEPWT,)),
    Mutant("g10 git-dir == common-dir runs the session's own toplevel FIRST (r3 C1's input runs its own copy)",
           '    if [ "${common##*/}" = .git ]; then\n      main=${common%/*}',
           '    if [ "$gd" = "$common" ]; then\n      main=$top\n    elif [ "${common##*/}" = .git ]; then\n'
           '      main=${common%/*}', (C1WB,)),
    Mutant("g11 git runs in the physical cwd, not at the checkout root", 'out=$(git_clean -C "$root" rev-parse',
           "out=$(git_clean rev-parse", (GITDIR_CWD,)),
    Mutant("g12 the session's toplevel is run, not the main checkout", "    root=$main;;", "    root=$top;;", (U1,)),
    Mutant("c2 a usage hook missing in git's main checkout runs the worktree's copy",
           'case $name in usage-pace-*|ci-capacity*) usage_not_run "$root has no',
           'case $name in usage-pace-*|ci-capacity*) exec bash "$dir/.claude/hooks/$name"; usage_not_run "$root has no',
           (SYM,)),
    # Backlog #811 Task 5 (P17): the ci-capacity gate's routing and its NOT RUN answer.
    Mutant("M24 the ci-capacity* arm is removed (the cwd's checkout is used)", "  usage-pace-*|ci-capacity*)",
           "  usage-pace-*)", (CI24,)),
    Mutant("M25 a missing ci-capacity* hook takes the usage-pace fixed-JSON answer",
           '  case $name in ci-capacity*) echo "ci-capacity: NOT RUN', '  case $name in none-*) echo "ci-capacity: NOT RUN',
           tuple(CI25 + c for c in CI25_CMDS)),
    # Backlog #811 Task 5 r1 fold (CX-B1): a ci-capacity* hook starts from CLAUDE_PROJECT_DIR, and its NOT RUN is one line.
    Mutant("M26 a ci-capacity* hook starts from the cwd's checkout (the walk), not CLAUDE_PROJECT_DIR",
           'if [ "${name#ci-capacity}" != "$name" ]; then', "if false; then",
           # ⟳ backlog #829: CI26 no longer kills it — the walk's checkout must now be proven the project's, so the
           # scratch repository's copy is refused by that rule too; the unset project (CI27) still tells them apart.
           (CI27,)),
    Mutant("M28 a relative CLAUDE_PROJECT_DIR is accepted (resolved against the cwd; r2 fold R2-CX-B1)",
           '  case $root in /*) ;; *) usage_not_run', '  case $root in *) ;; /*) usage_not_run', (CI28,)),
    Mutant("M27 a ci-capacity* NOT RUN also prints run-hook's own line (two stderr lines)",
           'usage_not_run() {\n  case $name in ci-capacity*)',
           'usage_not_run() {\n  echo "run-hook: NOT RUN $name — $1" >&2\n  case $name in ci-capacity*)',
           (*(CI25 + c for c in CI25_CMDS), CI27)),
    Mutant("c3a a usage hook's NOT RUN is stderr only and exits 1 (r1 C3)",
           "  fi\n  exit 0\n}", "  fi >/dev/null\n  exit 1\n}", (U4, U5)),
    Mutant("c3b the prompt hook's NOT RUN is a systemMessage, which UserPromptSubmit does not add to context",
           'if [ "$name" = usage-pace-prompt.sh ]; then', "if false; then",
           (real_not_run("usage-pace-prompt.sh"),)),
    # Backlog #688 X2: the walk's two exits before a root exists, each routed through usage_not_run for a usage hook.
    Mutant("pr688a a usage hook outside every checkout exits 1 with stdout empty (#688)",
           'case $name in usage-pace-*) usage_not_run "no checkout contains', 'case $name in none-*) usage_not_run "no',
           (OUT_USAGE, OUT_PROMPT)),
    Mutant("pr688b a usage hook in an unreadable cwd exits 1 with stdout empty (#688)",
           'case $name in usage-pace-*) usage_not_run "cannot read the cwd', 'case $name in none-*) usage_not_run "c',
           (GONE_USAGE, GONE_PROMPT)),
    Mutant("pr688c the no-checkout exit speaks usage JSON for EVERY hook (#688)",
           'case $name in usage-pace-*) usage_not_run "no checkout contains', 'case $name in *) usage_not_run "no',
           (OUT_PLAIN,)),
    Mutant("pr688d the unreadable-cwd exit speaks usage JSON for EVERY hook (#688)",
           'case $name in usage-pace-*) usage_not_run "cannot read the cwd', 'case $name in *) usage_not_run "c',
           (GONE_PLAIN,)),
    # r1 X3 (Codex): special-casing ONE real name, as Codex's disposable copy did for usage-pace-wake.sh.
    # Backlog #1106: the compaction hooks' own arm.
    Mutant("cw1 the compaction arm is gone (NOT RUN in an older worktree)", 'if [ -n "$proj_only" ]; then', "if false; then",
           tuple(map(cw_ran, COMPACTION))),
    Mutant("cw2 a relative or unset project takes the compaction arm", "in /*) proj_only=1;; esac;;",
           "in *) proj_only=1;; esac;;", (CWREL, CWUNSET)),
    Mutant("cw3 the compaction arm covers EVERY hook", "case $name in compaction-warn.sh|", "case $name in *|compaction-warn.sh|",
           ("W4 pre-launcher worktree outside main, at its root: its OWN hook",)),
    *(Mutant(f"cw-{n} is not on the list", n, f"none-{n}", (cw_ran(n),)) for n in COMPACTION),
    *(Mutant(f"r-{n} the {n} hook alone runs the worktree's copy", 'hook="$root/.claude/hooks/$name"\n',
             f'case $name in {n}) root=$dir;; esac\nhook="$root/.claude/hooks/$name"\n', (real_ran(n),))
      for n in REAL_USAGE),
]


def apply_mutant(text: str, m: Mutant) -> str | None:
    """The mutated launcher, or None when the anchor does not occur EXACTLY once (an unbound mutant)."""
    if text.count(m.old) != 1:
        return None
    return text.replace(m.old, m.new)


CANNOT_RUN_MARK = "CANNOT RUN —"


def cannot_run_names(results: list[tuple[str, tuple, tuple]]) -> set[str]:
    """Worlds whose observation was lost (observe_calls ran out of runs): NOT RUN, so never red and never green."""
    return {n for n, got, _ in results if got and isinstance(got[0], str) and got[0].startswith(CANNOT_RUN_MARK)}


def red_names(results: list[tuple[str, tuple, tuple]]) -> set[str]:
    return {n for n, got, want in results if not verdict(got, want)} - cannot_run_names(results)


def kill_report(w: World, markers: Path, real: str, mutants: list[Mutant]) -> list[tuple[str, object, object]]:
    """One case per mutant: it must be bound AND its named worlds must go red. Restores the launcher."""
    target = w.main / LAUNCHER_REL
    known = ({c.name for c in cases(w)} | set(IO_CASES) | set(STREAM_CASES) | set(CI_ARG_CASES)
             | {MSG_CASE, USAGE_MSG_CASE})
    out = []
    try:
        for m in mutants:
            mutated = apply_mutant(real, m)
            unknown = [k for k in m.killers if k not in known]
            if mutated is None or unknown or not m.killers:
                why = "UNBOUND (anchor not found exactly once)" if mutated is None else f"names no world {unknown}"
                out.append((f"mutant {m.name} is killed", why, "killed"))
                continue
            target.write_text(mutated)
            # Only the NAMED worlds run: the no-op case below runs them all, so the kill check
            # stays falsifiable, and seventeen full rounds would cost about a minute.
            results = run_worlds(w, markers, frozenset(m.killers))
            red, lost = red_names(results), cannot_run_names(results)
            missing = [k for k in m.killers if k not in red]
            verdict_ = ("killed" if not missing else
                        f"CANNOT RUN in {sorted(lost)} (not killed)" if lost else f"SURVIVED in {missing}")
            out.append((f"mutant {m.name} is killed", verdict_, "killed"))
    finally:
        target.write_text(real)
    return out


def check(launcher: Path, scratch: Path) -> tuple[int, list[tuple[str, tuple, tuple]]]:
    """(exit code, world results) for `launcher` over freshly built worlds under `scratch`."""
    if not launcher.is_file():
        return 2, [("CANNOT RUN", (f"no launcher at {launcher}",), ("a launcher",))]
    try:
        w = build(scratch, launcher)
    except (CannotRun, OSError) as exc:
        return 2, [("CANNOT RUN", (str(exc),), ("worlds built",))]
    markers = scratch / "markers"
    markers.mkdir()
    try:
        results = run_worlds(w, markers)
    finally:
        discard(w)
    lost = cannot_run_names(results)
    if lost:
        return 2, [("CANNOT RUN", (f"a git call was not observed in {sorted(lost)}",), ("observed",))]
    return (1 if red_names(results) else 0), results


def self_test(*args, **kwargs) -> int:
    """The suite, inside `fixture_git.isolated()`: it builds git repositories (backlog #373)."""
    import fixture_git
    with fixture_git.isolated():
        return _self_test_body(*args, **kwargs)


def _self_test_body(launcher: Path = REPO_ROOT / LAUNCHER_REL) -> int:
    rows: list[tuple[str, object, object]] = []
    # The fixture environment: constructed, never inherited (backlog #373).
    planted = {"GIT_DIR": "/nonexistent-364", "GIT_WORK_TREE": "/nonexistent-364", "SECRET_364": "x"}
    saved = {k: os.environ.get(k) for k in planted}
    os.environ.update(planted)
    try:
        env = base_env()
    finally:
        for k, v in saved.items():
            if v is None:
                os.environ.pop(k, None)
            else:
                os.environ[k] = v
    rows.append(("the fixture env inherits no GIT_* and nothing off the allow-list",
                 sorted(k for k in env if k.startswith("GIT_") or k not in ENV_ALLOW),
                 ["GIT_CONFIG_GLOBAL", "GIT_CONFIG_NOSYSTEM"]))
    rows.append(("the fixture env disables global and system git config",
                 (env.get("GIT_CONFIG_GLOBAL"), env.get("GIT_CONFIG_NOSYSTEM")), ("/dev/null", "1")))
    rows.append(("an exit-code-only comparison is NOT a pass when a different file ran",
                 verdict((PROBE_RC, "/a/.claude/hooks/probe.sh"), (PROBE_RC, "/b/.claude/hooks/probe.sh")), False))
    rows.append(("...and the same code and file is a pass",
                 verdict((1, None), (1, None)), True))
    probe = Mutant("probe", "needle", "pin", ())
    rows.append(("a mutant whose anchor is absent is UNBOUND, not applied", apply_mutant("hay", probe), None))
    rows.append(("a mutant whose anchor occurs twice is UNBOUND, not applied",
                 apply_mutant("needle needle", probe), None))
    rows.append(("a mutant whose anchor occurs once is applied", apply_mutant("a needle b", probe), "a pin b"))

    # Backlog #388: the base the worlds are built under. Bounds of 3 and 4 on fixtures built here.
    with tempfile.TemporaryDirectory() as cd:
        c = Path(cd).resolve()
        crowded, sparse = c / "crowded", c / "sparse"
        for i in range(4):
            (crowded / f"e{i}").mkdir(parents=True)
        (crowded / "e0" / "child").mkdir()
        sparse.mkdir()
        rows.append(("a directory at the bound is crowded; one under it is not",
                     (crowded_dirs(crowded, 4, c), crowded_dirs(crowded, 5, c)), ([crowded], [])))
        rows.append(("a crowded ANCESTOR makes its child crowded too (bash reads every ancestor)",
                     crowded_dirs(crowded / "e0" / "child", 3, c), [crowded]))
        rows.append(("world_base skips a crowded candidate and a missing one, and takes the next",
                     world_base([crowded, c / "missing", sparse], 4, c), sparse))
        rows.append(("world_base with every candidate crowded is None (CANNOT RUN), never the first",
                     world_base([crowded / "e1", crowded], 3, c), None))

    base = world_base(outside_candidates(), CROWDED)
    if base is None:
        print(f"CANNOT RUN — {no_world_base()}. Treat this as NOT RUN.", file=sys.stderr)
        return 2
    with tempfile.TemporaryDirectory(dir=base) as td:
        x = Path(td).resolve()
        rows.append(("⭐ the worlds' scratch root has no crowded directory on its path (backlog #388)",
                     crowded_dirs(x, CROWDED, Path("/")), []))
        try:
            w = build(x / "w", launcher)
        except (CannotRun, OSError) as exc:
            print(f"CANNOT RUN — the worlds could not be built: {exc}. Treat this as NOT RUN.", file=sys.stderr)
            return 2
        try:
            _suite_over_world(rows, w, x, launcher)
        except CannotRun as exc:
            print(f"CANNOT RUN — {exc}. Treat this as NOT RUN.", file=sys.stderr)
            return 2
        finally:
            discard(w)

    failures = 0
    print("check-run-hook --self-test")
    for name, got, want in rows:
        ok = got == want
        failures += not ok
        print(f"  [{'ok' if ok else 'FAIL'}] {name}: got {got!r} want {want!r}")
    print(f"\n{len(rows) - failures}/{len(rows)} self-test cases passed")
    return 1 if failures else 0


def _suite_over_world(rows: list, w: World, x: Path, launcher: Path) -> None:
    """Every world, the stream and precondition cases, the mutants and main(), appended to `rows`."""
    markers = x / "markers"
    markers.mkdir()
    results = run_worlds(w, markers)
    lost = cannot_run_names(results)
    if lost:
        raise CannotRun(f"the timer fake logged fewer git calls than the route owes, {OBSERVE_TRIES} runs each, and "
                        f"then no longer logged at all (a harness fault), in {sorted(lost)}")
    rows.extend(results)
    # land-1208 fixture variation: cannot_run_names at a second input — only a world whose FIRST observation is the
    # CANNOT RUN mark is lost; a red world, a world with no observation and a mark later in the tuple are not.
    rows.append(("land-1208: cannot_run_names names only the world whose observation opens with the CANNOT RUN mark",
                 sorted(cannot_run_names([("lost", (f"{CANNOT_RUN_MARK} owed 2",), (0, None)),
                                          ("red", (1, None), (0, None)), ("empty", (), (0, None)),
                                          ("late", (0, f"{CANNOT_RUN_MARK} x"), (0, None))])),
                 ["lost"]))
    # Backlog #388: a hook that outlives the budget. `sleep 2` against 0.5 s; the orphaned sleep keeps
    # the pipes open, so this case costs about 2 s. The second launch is its control: inside the budget
    # the same machinery returns the probe's own code.
    (w.main / ".claude/hooks/slow.sh").write_text("sleep 2\n")
    try:
        slow = launch(w.main / "scripts", str(w.main), ["slow.sh"], {}, markers / "slow", 0.5).rc
        fast = launch(w.main, str(w.main), ["probe.sh"], {"PROBE_EXIT": "0"}, markers / "fast", 60).rc
    except subprocess.TimeoutExpired:
        slow = fast = "raised"
    # land-1208 Phase 6: the timer fake's own check at two inputs. The real fake logs the 3 s perl armed and 0 under
    # an ignored SIGALRM (None); a fake that execs git without logging is a named fault, so the build is CANNOT RUN.
    rperl = find_perl()
    silent = x / "silent-bin/git"
    put(silent, f"#!/bin/sh\nexec {shutil.which('git')} \"$@\"\n")
    rows.append(("Phase 6: the timer fake logs the alarm perl ARMED (3 s, 0 when ignored); a fake that never logs is a "
                 "named fault",
                 (timer_fake_fault(rperl, w.paths["fakebin-timer"] / "git", w.paths["gitlog"]),
                  "did not log the alarm perl armed" in (timer_fake_fault(rperl, silent, x / "tf-silent.log") or "")),
                 (None, True)))
    # land-1208 fixture variation: the `perl` argument is what execs the fake. `true` in its place never execs it, so
    # the REAL fake logs nothing and is a named fault — a check that ignored `perl` would read the real fake as None.
    rows.append(("land-1208: timer_fake_fault execs the fake through the perl it is GIVEN (`true` there logs nothing)",
                 "did not log the alarm perl armed" in (timer_fake_fault(shutil.which("true") or "/usr/bin/true",
                                                                         w.paths["fakebin-timer"] / "git",
                                                                         w.paths["gitlog"]) or ""),
                 True))
    # PR #724 shards 13/14: a short log after every re-run is the CODE's (red) while the fake still logs, and the
    # HARNESS's (CANNOT RUN) only when it does not — at two inputs, the real fake and the silent one, each given a log
    # holding one call (the real fake's own log, which its check overwrites), so the calls returned are the ones read
    # BEFORE that check.
    w.paths["gitlog"].write_text("5\tstatus\n")
    healthy = short_log(w.paths["gitlog"], w.paths["fakebin-timer"] / "git", rperl)
    shlog = x / "short-log.log"
    shlog.write_text("5\tstatus\n")
    silent_short = short_log(shlog, silent, rperl)
    # ...and the perl it is GIVEN is the one that drives the check (fixture variation): the healthy fake, driven by a
    # "perl" that runs nothing, logs no alarm, so the same short log is CANNOT RUN.
    nolog = x / "short-log-noperl.log"
    nolog.write_text("5\tstatus\n")
    false_bin = shutil.which("false") or "/usr/bin/false"
    noperl_short = short_log(nolog, w.paths["fakebin-timer"] / "git", false_bin)
    rows.append(("PR #724: a short log with a fake that still logs returns its calls (red, not CANNOT RUN); with a fake "
                 "that never logs, or a perl that runs nothing, it is None and a named fault (CANNOT RUN)",
                 (healthy, silent_short[0], "did not log the alarm perl armed" in (silent_short[1] or ""),
                  noperl_short[0], "did not log the alarm perl armed" in (noperl_short[1] or "")),
                 (([(5, "status")], None), None, True, None, True)))
    # A missing perl is CANNOT RUN (find_perl at an empty PATH), and its control: perl on the real PATH is found.
    (x / "no-perl").mkdir(exist_ok=True)
    try:
        find_perl(str(x / "no-perl"))
        noperl = "found"
    except CannotRun as exc:
        noperl = "no perl on PATH" in str(exc)
    rows.append(("Phase 6: no perl on PATH is CANNOT RUN (the timer cannot be read), and perl on PATH is found",
                 (noperl, find_perl() == rperl), (True, True)))
    # A missing call re-runs up to OBSERVE_TRIES, then is CANNOT RUN (None), never a count of zero; its control: a
    # route that logs every call it owes is returned after ONE run. A reading ABOVE its bound is never re-run.
    counter = x / "observe-runs"
    counter.write_text("")

    def no_log() -> None:
        counter.write_text(counter.read_text() + "x")
    olog = x / "observe.log"
    short = observe_calls(no_log, olog, 1)
    full = observe_calls(lambda: olog.write_text("5\tstatus\n"), olog, 1)
    high = observe_calls(lambda: olog.write_text("30\tstatus\n"), olog, 1)
    rows.append(("Phase 6: a git call owed and never logged re-runs 3 times, then is CANNOT RUN (None); logged, it is "
                 "read once; a 30 s reading is not re-run and is a fault",
                 (short[:2], len(counter.read_text()), full[:2], high[1], call_faults(high[0])),
                 ((None, 3), 3, ([(5, "status")], 1), 1, ["30 s: git status"])))
    # r4 fold R4-CL-L2: a reading BELOW its bound re-runs (load only lowers one) and, low in all 3 runs, is returned
    # and is a fault; its controls are `full` above (5 s, read once, no fault) and a 1 s `worktree list` (no fault).
    lows = x / "observe-low-runs"
    lows.write_text("")

    def low_log() -> None:
        lows.write_text(lows.read_text() + "x")
        olog.write_text("4\tstatus\n1\t-C p worktree list --porcelain -z\n")
    low = observe_calls(low_log, olog, 1)
    rows.append(("r4 fold R4-CL-L2: a 5 s call read at 4 re-runs 3 times, then is returned and is a fault (the bound is "
                 "exact); a 1 s `worktree list` read at 1 is none",
                 (low[1], len(lows.read_text()), call_faults(low[0])), (3, 3, ["4 s: git status"])))
    # land-1208 fixture variation: observe_calls at a second log, owed 2 and tries 2. One call logged against 2 owed
    # re-runs exactly `tries` times, then is None; two logged are read once — each reads the log it is GIVEN.
    olog2 = x / "observe-two.log"
    twos = x / "observe-two-runs"
    twos.write_text("")

    def one_of_two() -> None:
        twos.write_text(twos.read_text() + "x")
        olog2.write_text("5\tstatus\n")
    two_short = observe_calls(one_of_two, olog2, 2, tries=2)
    two_full = observe_calls(lambda: olog2.write_text("5\tstatus\n5\tconfig\n"), olog2, owed=2, tries=5)
    rows.append(("land-1208: owed 2 with 1 logged re-runs `tries`=2 times, then is CANNOT RUN (None); owed 2 with 2 "
                 "logged is read once, from the log it was given",
                 (two_short[:2], len(twos.read_text()), two_full[:2]),
                 ((None, 2), 2, ([(5, "status"), (5, "config")], 1))))
    # r4 fold R4-CL-L2: the charge is what each call READ (2 + 1 = 3), never its kind's bound (5 + 1 = 6), at two inputs.
    rows.append(("r4 fold R4-CL-L2: a route is charged the seconds its calls READ (a 2 s clean call and a 1 s registry "
                 "call: 3 s; three 5 s calls: 15 s), never the configured bounds",
                 (call_charge([(2, "status"), (1, "-C p worktree list")]),
                  call_charge([(5, "rev-parse"), (5, "config"), (5, "rev-parse")])), (3, 15)))
    # Row 19's worlds (ci-capacity imports ci_route_calls): a --separate-git-dir project and a submodule (the
    # owner-success arm, r4 fold R4-CL-L1) each owe 3 calls at 5 s (15 s), an ordinary checkout 2 (10 s) — distinct
    # inputs, so a constant count cannot pass all three.
    routes = [ci_route_calls(x / "ci-separate", launcher, "separate")[0],
              ci_route_calls(x / "ci-plain", launcher, layout="plain")[0],
              ci_route_calls(x / "ci-owner", launcher, "owner")[0]]
    rows.append(("Phase 6: the ci route in a --separate-git-dir project logs 3 calls armed 15 s in all; in an ordinary "
                 "checkout 2 calls, 10 s; in a submodule (r4 fold R4-CL-L1) 3 calls, 15 s",
                 [None if c is None else (len(c), call_charge(c), call_faults(c)) for c in routes],
                 [(3, 15, []), (2, 10, []), (3, 15, [])]))
    # land-1208 fixture variation: the route is the launcher it is GIVEN. A copy armed at 6 s makes the ordinary
    # checkout's 2 calls read 6 each (12 s, two faults); a check that ran the real launcher would read 10 s, none.
    armed6 = x / "armed6/run-hook.sh"
    put(armed6, launcher.read_text().replace("\nclean_alarm_s=5\n", "\nclean_alarm_s=6\n"))
    six = ci_route_calls(x / "ci-armed6", armed6, "plain")[0]
    rows.append(("land-1208: the ci route runs the launcher it is given — a copy armed at 6 s reads 2 calls, 12 s, both "
                 "faults",
                 None if six is None else (len(six), call_charge(six), len(call_faults(six))), (2, 12, 2)))
    rows.append(("a launch past its budget is a named red world (TIMED_OUT), not a crash", slow, TIMED_OUT))
    rows.append(("...and inside its budget the same launch returns the hook's own code", fast, 0))
    # Backlog #688 r1 fold: the `vanish` flag itself, at both values. True makes, enters and deletes the cwd before
    # the launch (the launcher refuses it); False, the control, launches from an existing cwd and main's probe runs.
    gone = launch(w.main / "vanish-flag", str(w.main), ["probe.sh"], {}, markers / "vt", vanish=True)
    kept = launch(w.main / "scripts", str(w.main), ["probe.sh"], {}, markers / "vf", vanish=False,
                  stdin="vf-payload-811\n")
    rows.append(("launch(vanish=True) deletes the cwd first: NOT RUN, 'cannot read the cwd' on stderr",
                 (gone.rc, gone.ran, NOCWD_ERR in gone.err), (1, None, True)))
    rows.append(("...and launch(vanish=False) over a kept cwd runs main's probe, given launch's own stdin",
                 (kept.rc, kept.ran is not None, kept.stdin), (PROBE_RC, True, "vf-payload-811\n")))
    # Backlog #829 (12-08 landing): launch's `project` at a second value, here in the suite body. None leaves
    # CLAUDE_PROJECT_DIR UNSET (never the cwd), so the launcher warns once and the walked checkout's own copy runs;
    # `kept` above, with the project set, is its control (no warning). The cwd is main's ROOT: the registered command
    # finds the launcher through `./` when the project is unset (from `scripts/` it finds none, rc 127).
    unset = launch(w.main, None, ["probe.sh"], {}, markers / "np")
    rows.append(("launch(project=None) leaves CLAUDE_PROJECT_DIR unset: the walked checkout's probe runs, with the "
                 "not-an-absolute-path warning that the set project above does not print",
                 (unset.rc, unset.ran, WARN_NOPROJ in unset.err, WARN_NOPROJ in kept.err),
                 (PROBE_RC, w.hook(w.main), True, False)))
    rows.append(("⭐ #1106: from a real worktree older than the compaction hooks: the snapshot, the warning and the restore all "
                 "run, the capture lands in the PROJECT folder and describes that worktree, and another hook runs the "
                 "worktree's own copy", compaction_end_to_end(x / "ends", launcher.read_text()),
                 ((0, 0, 0), True, True, False, True, str((x / "ends/e2e-old/.claude/hooks/probe.sh").resolve()))))
    rows.append(("#1106: the control: the same world with the launcher's compaction arm taken out runs none of the three",
                 compaction_end_to_end(x / "ends0", launcher.read_text().replace('if [ -n "$proj_only" ]; then', "if false; then")),
                 ((1, 1, 1), False, False, False, False, str((x / "ends0/e2e-old/.claude/hooks/probe.sh").resolve()))))
    real = (w.main / LAUNCHER_REL).read_text()
    if red_names(results):
        rows.append(("the control is green, so the mutants mean something", "RED", "green"))
    else:
        only = frozenset({cases(w)[0].name})
        rows.append(("run_worlds(only=…) runs the named world and no other",
                     [n for n, _, _ in run_worlds(w, markers, only)], sorted(only)))
        # A no-op edit must SURVIVE: the kill check can tell a mutant that changes nothing.
        target = w.main / LAUNCHER_REL
        target.write_text(real + "# a no-op edit\n")
        try:
            noop_red = red_names(run_worlds(w, markers))
        finally:
            target.write_text(real)
        rows.append(("a no-op edit turns no world red (the kill check is not vacuous)", sorted(noop_red), []))
        named = Mutant("no-op (a comment)", 'exec bash "$hook" "$@"', 'exec bash "$hook" "$@"  # same', tuple(only))
        rows.append(("a mutant that changes nothing is reported SURVIVED, not killed",
                     kill_report(w, markers, real, [named])[0][1].startswith("SURVIVED"), True))
        rows.extend(kill_report(w, markers, real, MUTANTS))
    # r1 X3: the independent literal names exactly the usage hooks the repository carries.
    rows.append(("X3 REAL_USAGE names exactly the repository's usage-pace-*.sh hooks",
                 sorted(h.name for h in (REPO_ROOT / ".claude/hooks").glob("usage-pace-*.sh")), list(REAL_USAGE)))
    # r1 C3: each expected stdout PARSES, and carries the key its event reads.
    # A parse error is a RED ROW, never a traceback: a traceback prints no `[FAIL]` line, so a kill is unattributable.
    import json

    def keys_of(text: str) -> object:
        try:
            d = json.loads(text)
        except ValueError as e:
            return f"does not parse: {e}"
        return [list(d), list(d.get("hookSpecificOutput", {}).values())[:1]]
    rows.append(("C3 both NOT RUN JSON lines parse, under the keys their events read",
                 (keys_of(SYSTEM_JSON), keys_of(PROMPT_JSON)),
                 ([["systemMessage"], []], [["hookSpecificOutput"], ["UserPromptSubmit"]])))
    # r1 C2's precondition: git itself names the symlink's TARGET directory as the main worktree, which is the
    # directory the launcher chose — so the case tests agreement with git, not an invention of the launcher's.
    rows.append(("C2's world: git names the common dir's parent (the symlink target) as the main worktree",
                 git_main_worktree(w.paths["symwt"]), str(w.paths["store"])))
    # The control for the row above: for an ordinary worktree git names the ordinary main checkout.
    rows.append(("C2's control: for an ordinary worktree git names the main checkout as the main worktree",
                 git_main_worktree(w.paths["wt"]), str(w.main)))
    # r2's preconditions: Codex 1's gitdir really HAS a repository's shape, so only its PATH can refuse it; and each
    # fake common dir lacks exactly the one part its case names.
    nocdobj = w.main / ".git/worktrees/wtnocdobj"
    rows.append(("C1 r2's world: Codex 1's gitdir has HEAD, objects/ and refs/ and no commondir",
                 ((nocdobj / "HEAD").is_file(), (nocdobj / "objects").is_dir(), (nocdobj / "refs").is_dir(),
                  (nocdobj / "commondir").exists()), (True, True, True, False)))
    rows.append(("C1 r2's world: each fake common dir lacks exactly its named part",
                 [sorted(c.name for c in (w.x / f"fake-{pt}/.git").iterdir() if c.name != "worktrees")
                  for pt in FAKE_PARTS],
                 [sorted(set(FAKE_PARTS) - {pt}) for pt in FAKE_PARTS]))
    # r3's preconditions, read from git ITSELF (not the launcher): each world is the layout its case names.
    def rp(cwd: Path, *a: str) -> list[str] | None:
        r = subprocess.run(["git", "-C", str(cwd), *a], env=base_env(), capture_output=True, text=True)
        return r.stdout.splitlines() if r.returncode == 0 else None
    pp = w.paths
    rows.append(("M1 r3's world: mK's git dir is ITS OWN common dir, at a …/worktrees/<name> path",
                 rp(pp["mK"], "rev-parse", "--path-format=absolute", "--git-dir", "--git-common-dir"),
                 [str(w.x / "gitdirs/worktrees/proj")] * 2))
    rows.append(("M3 r3's worlds: both bare repositories really are bare (core.bare)",
                 [rp(pp[k], "config", "--bool", "core.bare") for k in ("w3d", "w3g")], [["true"], ["true"]]))
    rows.append(("M3 r3's world: the submodule worktree's common dir is a modules dir, which names the submodule",
                 rp(Path(rp(pp["vendwt"], "rev-parse", "--path-format=absolute", "--git-common-dir")[0]),
                    "rev-parse", "--show-toplevel"), [str(pp["vend"])]))
    rows.append(("C1 r3's world: git names main's .git as wB's common dir AND its git dir",
                 rp(pp["wB"], "rev-parse", "--path-format=absolute", "--git-dir", "--git-common-dir"),
                 [str(w.main / ".git")] * 2))
    rows.append(("C1's world: the unreadable gitdir really cannot be entered",
                 os.access(w.main / ".git/worktrees/wtunread", os.X_OK), False))
    # U2's precondition: its world's `.git` really names the gitdir relatively, or U2 tests nothing new.
    rows.append(("U2's world: the worktree's .git names its gitdir RELATIVELY",
                 (w.paths["wtrel"] / ".git").read_text().startswith("gitdir: /"), False))
    # W10's precondition (r1 Codex P2 / Claude m5): the world proves its cwd is outside every checkout.
    inside = w.main / "scripts"
    rows.append(("W10's base: a directory inside a checkout does not qualify", no_git_base([inside]), None))
    rows.append(("W10's base: the first candidate with no .git ancestor is chosen",
                 no_git_base([inside, Path("/nonexistent-364"), w.cleanup[0].parent] if w.cleanup else [inside]),
                 w.cleanup[0].parent if w.cleanup else "a qualifying base"))
    unmeasured = World(w.x, w.main, {**w.paths, "outside": None})
    got = run_worlds(unmeasured, markers, frozenset({W10}))[0]
    rows.append(("W10 with no qualifying base is NOT RUN, and that is a FAILURE, not a pass",
                 (str(got[1][0]).startswith("NOT RUN"), verdict(got[1], got[2])), (True, False)))
    # A directory built HERE, not a parameter: check-main-drivable credits a main() call over a world
    # only when it can see the world being constructed in the calling scope.
    m1 = Path(tempfile.mkdtemp(dir=x)) / "m1.sh"
    m1.write_text(apply_mutant(launcher.read_text(), MUTANTS[0]) or "")
    rows.extend(_main_cases(launcher, m1, x / "no-such-launcher.sh", inside))


def _main_cases(real: Path, mutant: Path, missing: Path, checkout: Path) -> list[tuple[str, object, object]]:
    """`main()` over three launchers, stdout captured. A small function on purpose: check-plan-code's
    `_budget_wiring` records why a `main()` call inside a long suite is expensive to analyse."""
    import io
    from contextlib import redirect_stdout

    def captured(go) -> tuple[int, str]:
        buf = io.StringIO()
        with redirect_stdout(buf):
            rc = go()
        return rc, buf.getvalue()
    rc_real, out_real = captured(lambda: main([], launcher=real))
    rc_m1, out_m1 = captured(lambda: main([], launcher=mutant))
    rc_none, out_none = captured(lambda: main([], launcher=missing))
    saved, cached = os.environ.get("TMPDIR"), tempfile.tempdir
    os.environ["TMPDIR"], tempfile.tempdir = str(checkout), None   # every world now sits INSIDE a checkout
    try:
        rc_in, out_in = captured(lambda: main([], launcher=real))
    finally:
        if saved is None:
            os.environ.pop("TMPDIR", None)
        else:
            os.environ["TMPDIR"] = saved
        tempfile.tempdir = cached
    return [
        ("main() over the real launcher exits 0 and says so", (rc_real, "every world" in out_real), (0, True)),
        ("main() over the m1 mutant exits 1 and NAMES a red world",
         (rc_m1, "[FAIL] W4 pre-launcher worktree outside main" in out_m1), (1, True)),
        ("main() over a missing launcher exits 2 (CANNOT RUN)", (rc_none, "CANNOT RUN" in out_none), (2, True)),
        ("⭐ with TMPDIR INSIDE a checkout, main() still measures W10 and exits 0 (r1 Codex P2)",
         (rc_in, "every world" in out_in), (0, True)),
    ]


def main(argv: list[str] | None = None, launcher: Path = REPO_ROOT / LAUNCHER_REL) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--self-test", action="store_true", help="run the case suite and exit")
    args = ap.parse_args(argv)
    if args.self_test:
        return self_test()
    base = world_base(outside_candidates(), CROWDED)
    if base is None:
        print(f"CANNOT RUN — {no_world_base()}. Treat this as NOT RUN, not as a pass.")
        return 2
    with tempfile.TemporaryDirectory(dir=base) as td:
        code, results = check(launcher, Path(td).resolve())
    if code == 2:
        print(f"CANNOT RUN — {results[0][1][0]}. Treat this as NOT RUN, not as a pass.")
        return 2
    for name, got, want in results:
        if not verdict(got, want):
            print(f"  [FAIL] {name}: got {got!r} want {want!r}")
    print(f"{'ok — every world as required' if code == 0 else 'LAUNCHER'} — {len(results)} world(s) over {launcher}")
    return code


if __name__ == "__main__":
    sys.exit(main())
