#!/usr/bin/env python3
"""Build a stranger's world — fresh HOME, allow-listed PATH, an audit-hook capture — and run one command in it
(marketplace-inventory plan, Task 2; spec §6 and §7 item 0b).

    python3 scripts/mkt_isolate.py --self-test  # 112 cases
    python3 scripts/mkt_isolate.py --root DIR --allow CMD,... [--cwd DIR] [--timeout S] [--port N] -- ARGV...

build_world(root, allow) makes the world under an EMPTY root: home/, tmp/, bin/ (one symlink per allow-listed
command, nothing else), hook/ (the audit hook, its log, nothing else). Its env is built from nothing (ENV_KEYS). preflight(world, port)
returns every reason the author's environment would leak in (root or a HOME entry inside the repository, an env key
or PATH beyond the world's, a bindir entry off the allow-list or resolving into the repo, the explainer port already
listening; what `measured` reads from the world's own Python and git); empty means clear. "Inside the repository"
is the filesystem's answer (`_reaches`: object identity up the ancestors), never a compare of spellings. run_isolated(world, argv, cwd, timeout) runs one command and returns a RunRecord:
rc, stdout, stderr, the files Python processes OPENED and the directories they LISTED (both in `opened`: audit
hook), the programs EXECUTED, and what is UNOBSERVABLE —
every non-Python program, every Python process that never loaded the hook, and the ALWAYS entries. It refuses a
world that fails `boundary` or `measured`, whoever called `preflight`.
Anything this cannot do is CANNOT RUN (rc 2), never an empty record.
"""
from __future__ import annotations

import argparse
import contextlib
import dataclasses
import errno
import functools
import importlib.util
import io
import json
import os
import re
import secrets
import shlex
import shutil
import socket
import stat
import subprocess
import sys
import tempfile
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
# The world's whole environment: built from nothing, so a key outside this set is a leak (preflight refuses it).
ENV_KEYS = frozenset({"HOME", "TMPDIR", "PATH", "LANG", "PYTHONPATH", "GIT_CONFIG_NOSYSTEM"})
# The world's directories, by field and name under the root. `boundary` refuses a World whose fields differ, or whose
# root does not hold a real directory at each name.
LAYOUT = (("home", "home"), ("bindir", "bin"), ("tmpdir", "tmp"), ("hookdir", "hook"))
# r1 Codex 2: a `pyvenv.cfg` at the world root makes a Python started as `<root>/bin/python3` a virtual environment
# with NO system site-packages — the caller's installed packages and their `.pth` files are not on `sys.path`. It
# acts only on an interpreter that finds it (one that re-execs another, like macOS's `/usr/bin/python3` shim, does
# not), so `preflight` VERIFIES the effect in each allowed Python rather than trusting the file.
VENV_CFG = "pyvenv.cfg"
VENV_TEXT = "include-system-site-packages = false\n"
# r1 Codex 3: git config keys that carry the author's credentials or rewrite where git fetches. A world's git that
# reports any of them is refused by `preflight`; the system file is switched off by GIT_CONFIG_NOSYSTEM in the env.
GIT_LEAK_KEYS = r"^(credential\..*|url\..*\.(insteadof|pushinsteadof))$"
# A program name the capture counts as a Python interpreter — the only kind the audit hook runs inside.
PYTHON_NAME = re.compile(r"^python[\d.]*$")
# What the capture cannot see, in EVERY record (spec §6: "state what it cannot see"). Prefixed so a case can tell
# these apart from the per-program entries, which name the program.
ALWAYS = (
    "ALWAYS: file access by non-Python processes (git, node, gh, cat, ...) — the hook runs only inside Python",
    "ALWAYS: network access — nothing here captures sockets",
    "ALWAYS: anything before a Python interpreter imports sitecustomize (startup, the stdlib imported before it)",
    "ALWAYS: the OS user's keychain — the world runs as the author's OS user, so a program that asks the keychain "
    "directly is answered as the author (isolation-baseline.md, bound (e))",
)
AUDIT_LOG = "audit.jsonl"
# r1 Claude M1: the one key a run adds to the world's env — a fresh token per `run_isolated` call, inherited by every
# process the run starts and stamped on each event, so a record holds its own processes' events and no survivor's.
RUN_KEY = "MKT_ISOLATE_RUN"

# The audit hook, written into the world's PYTHONPATH as `sitecustomize.py`. It SHADOWS any sitecustomize the
# interpreter ships (isolation-baseline.md names the one shadowed). One JSON line per event, appended to the log
# beside it through ONE descriptor opened before the hook is installed (so the log's own open is not an event).
# A failed write RAISES inside the audited operation: a lost event is never a silent gap.
SITECUSTOMIZE = r"""# mkt_isolate.py's audit hook (marketplace-inventory plan Task 2). Generated; do not edit.
import fcntl as _fcntl
import json as _json
import os as _os
import sys as _sys

_FD = _os.open(_os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "audit.jsonl"),
               _os.O_WRONLY | _os.O_APPEND | _os.O_CREAT, 0o600)


def _s(x):
    return _os.fsdecode(x) if isinstance(x, (str, bytes, _os.PathLike)) else str(x)


def _argv(a):
    return [_s(a)] if isinstance(a, (str, bytes, _os.PathLike)) else [_s(x) for x in (a or [])]


# The directory a listing reached, resolved as it happens. Only a value whose type is exactly str, bytes, int
# or None is resolved: the hook calls no method of a listed value or of its class (`==` between types would, so `is`).
# Anything else is recorded as not readable.
def _reached(x):
    try:
        if x is None or type(x) is str or type(x) is bytes:
            return _os.fsdecode(_os.path.realpath("." if x is None else x))
        if type(x) is int and hasattr(_fcntl, "F_GETPATH"):
            path = _os.fsdecode(_fcntl.fcntl(x, _fcntl.F_GETPATH, bytes(1024)).split(b"\0")[0])
        elif type(x) is int:
            path = _os.readlink(f"/proc/self/fd/{x}")
        else:
            path = ""
        if _os.path.isabs(path):
            return path
    except (OSError, ValueError, OverflowError):
        pass
    return "/mkt_isolate: a directory was listed and its path could not be read"


def _hook(event, args):
    if event == "open":
        if isinstance(args[0], (str, bytes, _os.PathLike)):
            _put({"ev": "open", "path": _os.path.abspath(_os.fsdecode(args[0]))})
    elif event in ("os.listdir", "os.scandir"):
        _put({"ev": "list", "path": _reached(args[0])})
    elif event == "subprocess.Popen":
        argv = _argv(args[1])
        _put({"ev": "exec", "via": event, "prog": _s(args[0]) if args[0] is not None else argv[0], "argv": argv})
    elif event in ("os.exec", "os.posix_spawn"):
        _put({"ev": "exec", "via": event, "prog": _s(args[0]), "argv": _argv(args[1])})
    elif event == "os.spawn":
        _put({"ev": "exec", "via": event, "prog": _s(args[1]), "argv": _argv(args[2])})
    elif event == "os.system":
        _put({"ev": "exec", "via": event, "prog": "/bin/sh", "argv": ["/bin/sh", "-c", _s(args[0])]})


_RUN = _os.environ.get("MKT_ISOLATE_RUN")


def _put(rec):
    rec["pid"] = _os.getpid()
    rec["run"] = _RUN
    _os.write(_FD, (_json.dumps(rec, default=str) + "\n").encode())


_put({"ev": "start", "exe": _sys.executable})
_sys.addaudithook(_hook)
"""
# The files `build_world` writes that a run relies on, by name under the root. A hook with other text can report no
# open; a pyvenv.cfg with a `home` of its own gives a Linux Python another stdlib (both measured, backlog #789 r3).
# The empty FILE named `__pycache__` leaves Python nowhere to read or write bytecode for the hook: bytecode there with
# the source's own header runs in the hook's place (measured, same round). The empty FILES named `lib` and `lib64` do
# the same for the venv's own site-packages: a `.pth` there runs before the hook and can blind it (measured).
PLACED = (("hook/sitecustomize.py", SITECUSTOMIZE), ("hook/__pycache__", ""), (VENV_CFG, VENV_TEXT),
          ("lib", ""), ("lib64", ""))
# Every name the hook directory may hold. Python imports from it first, so anything else there can run before the hook.
HOOK_NAMES = frozenset({AUDIT_LOG} | {name[len("hook/"):] for name, _ in PLACED if name.startswith("hook/")})


class CannotRun(Exception):
    """The run cannot reach its subject. Said loudly as `CANNOT RUN: <why>`, rc 2 — never an empty record."""


class WorldFault(CannotRun):
    """The run cannot reach its subject because of what the WORLD holds: its boundary, a command in it, its audit log
    or a line in that log. Whatever ran in the world can write all of these, so a caller that has already had an
    answer from this world reads a WorldFault as that subject's doing (backlog #789 r2 CL2-M3). A timeout or the
    machine's own failure (no process, no descriptor, no memory) is a plain CannotRun."""


# The OSErrors a world's own files give; any other errno is the machine's. EBADARCH and EBADMACHO are macOS's only.
WORLD_ERRNOS = frozenset({errno.ENOENT, errno.EACCES, errno.EPERM, errno.ENOEXEC, errno.ENOTDIR, errno.EISDIR,
                          errno.ELOOP, errno.ETXTBSY, errno.ENXIO, errno.EOPNOTSUPP,
                          getattr(errno, "EBADARCH", errno.ENOEXEC), getattr(errno, "EBADMACHO", errno.ENOEXEC)})


def _machines(e: Exception) -> bool:
    """`e`, raised by starting a program or opening a file of the world's, is the machine's failure, not the world's."""
    return isinstance(e, subprocess.TimeoutExpired) or (isinstance(e, OSError) and e.errno not in WORLD_ERRNOS)


@dataclasses.dataclass(frozen=True)
class World:
    root: Path
    home: Path
    bindir: Path
    tmpdir: Path
    hookdir: Path
    allow: tuple[str, ...]
    env: dict[str, str]
    links: tuple[tuple[str, str], ...]      # (name, target) of each link `build_world` made in bin/


@dataclasses.dataclass
class RunRecord:
    rc: int
    stdout: str
    stderr: str
    opened: list[str]
    executed: list[str]
    unobservable: list[str]


def _reaches(path: Path, top: Path) -> bool:
    """`path`, every link followed, is `top` or below it — the FILESYSTEM's answer (Phase 6): the nearest existing
    ancestor of `os.path.realpath(path)`, and each ancestor above it, is compared with `top` by `os.path.samestat`,
    never by spelling. So a case alias of the checkout is inside it where the volume holds the two as one directory
    and outside where it does not, and a distinct directory spelled alike (`Repo\uff12`) is never inside. A path
    below the checkout that does not exist yet is inside. For exclusions."""
    want = os.stat(top)
    here = os.path.realpath(path)
    while not os.path.lexists(here):
        here = os.path.dirname(here)
    while True:
        try:
            if os.path.samestat(os.stat(here), want):
                return True
        except OSError:
            pass
        up = os.path.dirname(here)
        if up == here:
            return False
        here = up


def _inside(path: Path, top: Path) -> bool:
    """`path`, every link followed, is `top` or below it (also resolved)."""
    try:        # `os.path.realpath`, not `Path.resolve`: the latter raises RuntimeError on a loop of links before 3.13
        return Path(os.path.realpath(path)).is_relative_to(os.path.realpath(top))
    except ValueError:              # a NUL or a lone surrogate: no file has that name
        return False


def build_world(root: Path, allow: list[str]) -> World:
    """A fresh world under `root` (absent or empty): `home/`, `tmp/`, `bin/` (one symlink per allow-listed command,
    to its absolute path on the CALLER's PATH), `hook/` and the PLACED files. The env is built from nothing."""
    root = Path(root).absolute()
    for c in allow:
        if not c or "/" in c or c in (".", ".."):
            raise CannotRun(f"allow-list entry {c!r} is not a command name (a name is looked up; a path is not)")
    if root.exists() and (not root.is_dir() or any(root.iterdir())):
        raise CannotRun(f"world root {root} is not an empty directory: a world is built fresh, never reused")
    found = {}
    for c in allow:
        p = shutil.which(c)
        if p is None:
            raise CannotRun(f"allow-listed command {c!r} is not on the caller's PATH")
        found[c] = os.path.abspath(p)
    home, bindir, tmpdir, hookdir = (root / n for n in ("home", "bin", "tmp", "hook"))
    for d in (home, bindir, tmpdir, hookdir):
        d.mkdir(parents=True, exist_ok=True)
    for c, p in found.items():
        (bindir / c).symlink_to(p)
    for name, text in PLACED:
        (root / name).write_text(text)
    return World(root, home, bindir, tmpdir, hookdir, tuple(allow), world_env(root), tuple(found.items()))


def world_env(root: Path) -> dict[str, str]:
    """The whole environment of the world under `root`: built from nothing, every value the world's own."""
    root = Path(root)
    return {"HOME": str(root / "home"), "TMPDIR": str(root / "tmp"), "PATH": str(root / "bin"), "LANG": "C.UTF-8",
            "PYTHONPATH": str(root / "hook"), "GIT_CONFIG_NOSYSTEM": "1"}


def _checkouts(repo: Path = REPO) -> list[Path]:
    """The checkouts a world must not reach: `repo` and, when `repo` is a linked worktree, its MAIN checkout (r1
    Claude M2). Read from the `.git` file and `commondir`, never by running git (whose env a caller may redirect)."""
    repo = Path(repo).resolve()
    tops, dotgit = [repo], repo / ".git"
    if dotgit.is_file():
        m = re.match(r"gitdir:\s*(.+)", dotgit.read_text().strip())
        if m:
            gitdir = (repo / m.group(1).strip()).resolve()
            common = gitdir
            if (gitdir / "commondir").is_file():
                common = (gitdir / (gitdir / "commondir").read_text().strip()).resolve()
            if common.parent not in tops:
                tops.append(common.parent)
    return tops


def _misplaced(root: Path, links: tuple[tuple[str, str], ...]) -> list[str]:
    """What is AT the world's own names, one reason per fault: the root and each LAYOUT directory must be a real
    directory, each PLACED file a regular file with the text it was built with, `hook` must hold no name outside
    HOOK_NAMES, and `bin` must hold exactly `links`, each with its target (backlog #789 r4 CL4-H1: a `bin/python3`
    swapped for a wrapper hid every later run's reads). No link is followed at any of these names (r3 X3-H1: a linked
    `hook` had its log written outside the world); a link ABOVE the root is the machine's (macOS's /var) and is fine."""
    def is_real(path, kind):
        try:
            return kind(os.lstat(path).st_mode)
        except OSError:
            return False

    def ask(path, read):
        """`read(path)`, or None where the world's own files forbid it."""
        try:
            return read(path)
        except OSError as e:
            if _machines(e):
                raise CannotRun(f"{path}: {type(e).__name__}: {e}") from None
            return None

    def holds(path, text):
        def same(path):
            with path.open("rb") as fh:
                return fh.read(len(text) + 1) == text
        return ask(path, same)
    no_dir = "is not a real directory in its place (a link, a file, or missing)"
    if not is_real(root, stat.S_ISDIR):
        return [f"world root {root} {no_dir}"]
    gone = [name for _, name in LAYOUT if not is_real(root / name, stat.S_ISDIR)]
    added = []
    for where, known in (("hook", HOOK_NAMES), ("bin", {name for name, _ in links})):
        names = [] if where in gone else ask(root / where, os.listdir)
        if names is None:
            added.append(f"world directory {root / where} cannot be listed")
        elif set(names) - known:
            added.append(f"world directory {root / where} holds what this world was not built with: "
                         f"{sorted(set(names) - known)}")
    relinked = [f"{root / 'bin' / name} is not the link this world was built with" for name, target in links
                if "bin" not in gone
                and not (is_real(root / "bin" / name, stat.S_ISLNK) and ask(root / "bin" / name, os.readlink) == target)]
    return [f"world directory {root / name} {no_dir}" for name in gone] + added + relinked + [
        f"{root / name} is not the file this world was built with" for name, text in PLACED
        if name.split("/")[0] not in gone
        and not (is_real(root / name, stat.S_ISREG) and holds(root / name, text.encode()))]


def boundary(world: World) -> list[str]:
    """PURE of subprocesses: every way the World's own fields and env, and what is at its own names (`_misplaced`),
    differ from the world under its root. Run by `preflight` AND by `run_isolated`, before either starts anything (r1
    Codex 4: a check only a caller runs is a check a caller can skip). Bound: a swap made after this check, during the
    run, is not covered; the process making it runs as the same OS user and could write outside the world directly.
    Nor is a file added elsewhere under the root, where a subject keeps its own: a subject's own venv Python, started
    by its path, can hide its reads with no line in the record saying so (r4 CL4-L1)."""
    reasons = []
    for top in _checkouts():
        if _reaches(world.root, top):
            reasons.append(f"world root {world.root} lies inside the repository {top}")
    for field, name in LAYOUT:
        if Path(getattr(world, field)) != Path(world.root) / name:
            reasons.append(f"world {field} {getattr(world, field)} is outside its place {Path(world.root) / name}")
    want = world_env(world.root)
    extra = sorted(set(world.env) - ENV_KEYS)
    if extra:
        reasons.append(f"world env holds key(s) outside the declared set: {', '.join(extra)}")
    for key in sorted(ENV_KEYS):
        if world.env.get(key) != want[key]:
            reasons.append(f"world env {key}={world.env.get(key)!r} is not the world's own ({want[key]!r})")
    return reasons + _misplaced(Path(world.root), world.links)


@functools.lru_cache(maxsize=1)
def _explainer_serve():
    path = REPO / "scripts" / "explainer-serve.py"
    try:
        spec = importlib.util.spec_from_file_location("mkt_isolate_explainer_serve", path)
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
    except (OSError, ImportError, AttributeError) as e:
        raise CannotRun(f"cannot read the explainer port from {path}: {type(e).__name__}: {e}") from e
    return mod


def explainer_port(env: dict[str, str]) -> int:
    """The port `explainer-serve.py` would serve on in an environment `env` — its OWN `port_from`, never a typed
    number. A value it calls an error is CANNOT RUN (the server would refuse it too)."""
    port, err = _explainer_serve().port_from(env.get("EXPLAINER_SERVE_PORT", ""))
    if err:
        raise CannotRun(f"EXPLAINER_SERVE_PORT in the world: {err}")
    return port


def preflight(world: World, port: int | None = None) -> list[str]:
    """Every reason the world leaks the author's, empty = clear (Review Focus 3); in a world that fails `boundary`, only
    that and the port. `port` defaults to the explainer server's port in the world's env; the self-test passes an
    ephemeral one."""
    reasons = boundary(world)       # the env, key by key and value by value, PATH included
    if not reasons:                 # as in `run_isolated`: its entries are read and started only in a world that holds
        for entry in sorted(world.home.iterdir()):
            if any(_reaches(entry, top) for top in _checkouts()):
                reasons.append(f"HOME/{entry.name} resolves inside the repository ({entry.resolve()})")
        for entry in sorted(world.bindir.iterdir()):
            if entry.name not in world.allow:
                reasons.append(f"bindir entry {entry.name} is not on the allow-list {list(world.allow)}")
            if any(_reaches(entry, top) for top in _checkouts()):
                reasons.append(f"allow-listed command {entry.name} resolves inside the repository "
                               f"({entry.resolve()})")
        try:
            with _audit_log(world, os.O_CREAT):
                reasons += measured(world)
        except WorldFault as e:
            reasons.append(str(e))
    port = explainer_port(world.env) if port is None else port
    why = port_reason(port)
    if why:
        # backlog #789 (architecture review 2026-12-02 §4 S4): the socket raises on this one; a reason, never a raise.
        reasons.append(why)
        return reasons
    with socket.socket() as s:
        s.settimeout(1.0)
        if s.connect_ex(("127.0.0.1", port)) == 0:
            reasons.append(f"port {port} is already listening: a server the stranger did not start would answer")
    return reasons


def port_reason(port) -> str | None:
    """PURE. Why `port` is no TCP port (an int, not a bool, in 1-65535), or None. The one bound: `preflight` asks it,
    and so does a caller that must refuse a port BEFORE it builds a world (backlog #789 r1 CL1-L1)."""
    if isinstance(port, bool) or not isinstance(port, int) or not 0 < port < 65536:
        return f"port {port} is outside 1-65535"
    return None


def measured(world: World, timeout: float = 60, machine: list[str] | None = None) -> list[str]:
    """What only the world's OWN commands can tell (r1 Codex 2 and 3): each allow-listed Python's `sys.path` and
    installed distributions, and git's credential and URL-rewrite config. Run by `preflight` AND by `run_isolated`
    (r2 Codex 4), so the package set is verified at every run, whoever calls. Costs one process per such command,
    each bounded by `timeout` (r3 F5: `run_isolated` passes its own, so a hung probe never outlasts the caller's).
    `machine`, when given, collects the names whose probe the MACHINE failed or timed out (`_machines`)."""
    machine = [] if machine is None else machine
    reasons = []
    for name in world.allow:
        if not (world.bindir / name).exists():
            continue
        if _is_python(name):
            reasons += _python_leaks(world, name, timeout, machine)
        elif name == "git":
            reasons += _git_leaks(world, timeout, machine)
    return reasons


def _is_python(prog: str) -> bool:
    return bool(PYTHON_NAME.match(Path(prog).name))


_PY_PROBE = ("import sys, json, importlib.metadata as md; "
             "print(json.dumps([sys.path, sys.base_prefix, "
             "sorted(d.metadata['Name'] for d in md.distributions(path=sys.path + sys.argv[1:]))]))")


def _python_leaks(world: World, name: str, timeout: float, machine: list[str]) -> list[str]:
    """r1 Codex 2, MEASURED in the world's own interpreter: a `sys.path` entry that is not the cwd, inside the world,
    or the interpreter's stdlib (inside `sys.base_prefix` with no `site-packages`/`dist-packages` component), and
    every installed distribution. A probe that cannot run, or answers anything but the probe's three values, is a
    refusal, never a pass (backlog #789 r2 CL2-M3). It runs in `hook`, whose names `boundary` holds exact: Python
    imports from the cwd first, and in the root a subject's own `email.py` ran here, after `boundary` (r4).
    A program run in the root can import a distribution lying there, so the probe is also given the root to LIST, never
    to import from (land-1210c r2 X2-M1)."""
    try:
        p = subprocess.run([name, "-c", _PY_PROBE, str(world.root)], executable=str(world.bindir / name), env=world.env,
                           cwd=world.hookdir, stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=timeout)
        said = json.loads(p.stdout)
    except (OSError, subprocess.TimeoutExpired, ValueError, RecursionError) as e:
        if _machines(e):
            machine.append(name)
        return [f"{name}: cannot verify the world's sys.path ({type(e).__name__}: {e})"]
    if not (isinstance(said, list) and len(said) == 3 and _strings(said[0]) and isinstance(said[1], str)
            and _strings(said[2])):
        return [f"{name}: cannot verify the world's sys.path (its answer is not the probe's: {p.stdout[:80]!r})"]
    paths, base, dists = said
    leaks = foreign_paths(paths, base, world.root)
    reasons = []
    if leaks:
        reasons.append(f"{name}: sys.path reaches outside the world and the stdlib (site-packages or a .pth "
                       f"entry): {', '.join(leaks)}")
    if dists:
        reasons.append(f"{name}: installed distributions are importable in the world: {', '.join(dists)}")
    return reasons


def foreign_paths(paths: list[str], base: str, root: Path) -> list[str]:
    """PURE but for resolving links. The `sys.path` entries a world's Python must not have: all but the cwd (""),
    entries inside the world, and the stdlib — inside `base` (sys.base_prefix) with no `site-packages` or
    `dist-packages` component, since a Linux python keeps those INSIDE its prefix (/usr/lib/python3/dist-packages)."""
    return [x for x in paths if x and not _inside(Path(x), root)
            and not (_inside(Path(x), Path(base)) and not {"site-packages", "dist-packages"} & set(Path(x).parts))]


def _git_leaks(world: World, timeout: float, machine: list[str]) -> list[str]:
    """r1 Codex 3, MEASURED with the world's own git and env: any credential or URL-rewrite key it would use."""
    try:
        p = subprocess.run(["git", "config", "--show-origin", "--get-regexp", GIT_LEAK_KEYS],
                           executable=str(world.bindir / "git"), env=world.env, cwd=world.root,
                           stdin=subprocess.DEVNULL, capture_output=True, text=True, encoding="utf-8",
                           errors="replace", timeout=timeout)
    except (OSError, subprocess.TimeoutExpired) as e:
        if _machines(e):
            machine.append("git")
        return [f"git: cannot read the world's git config ({type(e).__name__}: {e})"]
    if p.returncode == 1 and not p.stdout.strip():
        return []
    if p.returncode != 0:
        return [f"git: cannot read the world's git config (rc {p.returncode}: {p.stderr.strip()})"]
    return [f"git: the world's git has author-supplied config: {line}" for line in p.stdout.strip().splitlines()]


def _strings(v) -> bool:
    return isinstance(v, list) and all(isinstance(x, str) for x in v)


PID_MAX = 2 ** 31 - 1               # the widest pid_t: a larger int is OverflowError in os.kill
# Every field `read_audit` uses, by event, with its test. `run` is absent in a log no `run_isolated` token marked.
EVENT_FIELDS = {"start": {}, "open": {"path": lambda v: isinstance(v, str)},
                "list": {"path": lambda v: isinstance(v, str)},
                "exec": {"via": lambda v: isinstance(v, str), "prog": lambda v: isinstance(v, str), "argv": _strings}}
COMMON_FIELDS = {"pid": lambda v: type(v) is int and 0 < v <= PID_MAX, "run": lambda v: v is None or isinstance(v, str)}


def _event(n: int, raw: str) -> dict:
    """Line `n` of an audit log, checked WHOLE: the one place (backlog #789 r2 CL2-M3). Whatever runs in the world can
    append to its log, under any token, so a line that is no event the hook writes is a WorldFault naming it, and
    nothing after this reads a field that is missing or of another type."""
    try:
        ev = json.loads(raw)
    except (ValueError, RecursionError):    # backlog #789 r1 CL1-M4: a deep nesting is RecursionError, no ValueError
        raise WorldFault(f"audit log line {n} does not parse: {raw[:80]!r}") from None
    if not isinstance(ev, dict) or ev.get("ev") not in ("start", "open", "list", "exec"):
        raise WorldFault(f"audit log line {n} is not an event: {raw[:80]!r}")
    for field, fits in {**COMMON_FIELDS, **EVENT_FIELDS[ev["ev"]]}.items():
        v = ev.get(field)
        if not fits(v):
            said = f"{type(v).__name__}" + (f" {v}, no pid" if field == "pid" and type(v) is int else "")
            raise WorldFault(f"audit log line {n} is no {ev['ev']} event: its {field} is {said}")
    return ev


def read_audit(text: str, top: str, run: str | None = None, alive=None) -> tuple[list[str], list[str], list[str]]:
    """PURE. (opened, executed, unobservable) from one run's audit log and the program the run started (`top`).

    `opened` is every file opened and every directory LISTED, in first-seen order: a leak check reads the one list
    (backlog #893). A listing is the directory it reached, resolved when it happened (`_reached` in the hook). An OPEN is
    weaker: the path as given, made absolute as text (a link before `..`, or one changed later, misleads it), and one
    relative to a descriptor (`dir_fd`) is recorded as if relative to the cwd. Bound: a world built through another letter
    case of its own path has its listings by descriptor counted as foreign. Bound: the hook imports `fcntl` before the
    program starts, so the program can see it loaded.

    Bound: another thread that changes the cwd. The hook resolves a relative path before the call that uses it, so a
    relative open or listing can reach an outside directory and be recorded inside, and the leak check passes it. Measured
    for both on macOS, Python 3.12.9 and 3.14.4, with a thread calling `os.chdir` in a loop: about one call in four.

    More bounds on a listing (architecture review 2026-12-24). The record is about ordinary programs: one that means to
    deceive it can write the log itself. Only a value whose type is exactly `str`, `bytes`, `int` or None is resolved, so
    a listing through a subclass, even an honest one, or one whose path could not be read counts as foreign: a loud false
    alarm is the safe direction, and the program can pass the plain value: `str(x)` for a subclass of `str`, `bytes(x)` of
    `bytes`, `int(x)` of `int`, `operator.index(x)` for an object with only `__index__`; for a class that replaces that
    conversion (an `Enum` mixed with `str` does), the value it holds. The hook catches the three errors the resolve can
    raise (`OSError`, `ValueError`, `OverflowError`), so a signal handler's exception of one of those kinds
    (`TimeoutError` is an `OSError`) is lost if it lands there; any other reaches the program. A program that replaces a
    function the resolve calls gets what that raises from its listing: an `os.lstat` that itself lists a directory ends
    in a `RecursionError`.

    `executed` is `top` then every launch the hook saw; a `posix_spawn` repeating the `Popen` just before it in the
    same pid is the same launch (subprocess may spawn through it). Every non-Python program executed is named as
    unobservable, and so is every Python process that never wrote a `start` event (started `-I`/`-E`/`-S`, or
    its sitecustomize shadowed): its opens are NOT CAPTURED, never zero. A line that is no event of the
    hook's is a WorldFault (`_event`).

    r1 Claude M1: every event carries the run token its process inherited (`MKT_ISOLATE_RUN`), so an event whose
    token is not `run` belongs to a process ANOTHER record started and that outlived it: it is not attributed here,
    and an `earlier:` entry says so. `alive(pid)`, when given, is asked of every pid that started under `run`; a live
    one OUTLIVED the record and is named by pid."""
    events = [_event(n, raw) for n, raw in enumerate(text.splitlines(), 1) if raw.strip()]
    foreign = [ev for ev in events if ev.get("run") != run]
    events = [ev for ev in events if ev.get("run") == run]
    started = [ev["pid"] for ev in events if ev["ev"] == "start"]
    opened, seen, executed, last, starts = [], set(), [top], {}, 0
    for ev in events:
        if ev["ev"] == "start":
            starts += 1
        elif ev["ev"] in ("open", "list"):
            if ev["path"] not in seen:
                seen.add(ev["path"])
                opened.append(ev["path"])
        else:
            prev = last.get(ev["pid"])
            if (ev["via"] == "os.posix_spawn" and prev is not None and prev["via"] == "subprocess.Popen"
                    and prev["argv"] == ev["argv"]):
                last[ev["pid"]] = None
                continue
            executed.append(ev["prog"])
            last[ev["pid"]] = ev
    unobservable = list(ALWAYS)
    for prog in executed:
        if not _is_python(prog):
            unobservable.append(f"{Path(prog).name}: a non-Python process ({prog}); its file access is NOT CAPTURED")
    missing = sum(_is_python(p) for p in executed) - starts
    if missing > 0:
        unobservable.append(f"python: {missing} Python process(es) ran without the audit hook (-I, -E, -S or a "
                            f"shadowed sitecustomize), or had not loaded it when the record was read (a process "
                            f"that outlived the record); their file access is NOT CAPTURED here")
    if foreign:
        pids = ", ".join(str(p) for p in sorted({ev["pid"] for ev in foreign}))
        unobservable.append(f"earlier: {len(foreign)} event(s) from pid(s) {pids}, which another record started, "
                            f"are NOT attributed to this one (they stay in the world's audit log)")
    for pid in started:
        if alive is not None and alive(pid):
            unobservable.append(f"outlived the record: pid {pid} was still running when the record was read; what it "
                                f"does later is NOT in this record (it stays in the world's audit log)")
    return opened, executed, unobservable


def _alive(pid: int) -> bool:
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    except PermissionError:
        return True
    return True


@contextlib.contextmanager
def _audit_log(world: World, flags: int = 0):
    """The world's audit log, open to read, as (file, its stat). Whatever ran in the world can put anything in its
    place, so only a regular file at that name and no other, opened without following a link and without waiting on a
    FIFO, is the log; anything else is a WorldFault (backlog #789 r2 CL2-M3)."""
    log = world.hookdir / AUDIT_LOG
    try:
        fd = os.open(log, os.O_RDWR | os.O_NOFOLLOW | os.O_NONBLOCK | flags, 0o600)
    except OSError as e:
        raise (CannotRun if _machines(e) else WorldFault)(f"the audit log: {type(e).__name__}: {e}") from None
    with open(fd, "rb") as fh:
        st = os.fstat(fd)
        if not stat.S_ISREG(st.st_mode):
            raise WorldFault(f"the audit log {log} is not a regular file")
        if st.st_nlink > 1:
            raise WorldFault(f"the audit log {log} is a hard link: the file has another name, maybe outside the world")
        yield fh, st


def run_isolated(world: World, argv: list[str], cwd: Path, timeout: int) -> RunRecord:
    """Run `argv` in the world: its env only, `argv[0]` looked up on the world's PATH (or an executable path inside
    the world root), in `cwd`, which must lie inside the world root (r1 Claude M2). The world must pass `boundary`
    and `measured` here, whoever called `preflight` (r1 Codex 4, r2 Codex 4). NOT checked here: whether a
    HOME entry or a command resolves into the repository, and the explainer port, which are `preflight`'s alone.
    The audit log is APPENDED to and never emptied (r1 Claude M1): a record reads the bytes written from its start to its top process's exit, so events a surviving process writes
    later stay in the log, a later record does not claim them, and each record names a survivor by pid. A log replaced
    or cut shorter during the run is a WorldFault, and so are a boundary that does not hold, a command the world cannot
    reach and an OS error its files give (`_machines`); a timeout and the machine's own error are a plain CannotRun.
    Bound: a grandchild that outlives a
    timeout is not killed."""
    if not argv:
        raise CannotRun("nothing to run: argv is empty")
    bad, machine = boundary(world), []
    if not bad:                     # the measured checks start the world's commands: only in a world that holds
        with _audit_log(world, os.O_CREAT):     # first: every Python of the world's opens it, and would wait on a FIFO
            bad = measured(world, min(timeout, 60), machine)
    if bad:
        raise (CannotRun if machine else WorldFault)("the world's boundary does not hold: " + "; ".join(bad))
    if not _inside(Path(cwd), world.root):
        raise WorldFault(f"cwd {cwd} does not resolve inside the world root {world.root}: a stranger has no "
                        f"directory of the author's to run in")
    prog = argv[0]
    if "/" in prog:
        top = prog
        if not (Path(prog).is_absolute() and _inside(Path(prog), world.root) and os.access(prog, os.X_OK)):
            raise WorldFault(f"{prog}: a path must be an executable inside the world root {world.root}")
    else:
        top = shutil.which(prog, path=world.env["PATH"])
        if top is None:
            raise WorldFault(f"{prog}: not on the world's PATH (allow-list: {', '.join(world.allow)})")
    token = secrets.token_hex(8)
    with _audit_log(world, os.O_CREAT) as (_, before):      # held open for the run: its inode cannot be reused
        start = before.st_size
        try:
            p = subprocess.run(argv, executable=top, cwd=cwd, env={**world.env, RUN_KEY: token},
                               stdin=subprocess.DEVNULL, capture_output=True, text=True, encoding="utf-8",
                               errors="replace", timeout=timeout)
        except subprocess.TimeoutExpired:
            raise CannotRun(f"timed out after {timeout} s: {repr(argv)[:200]}") from None
        except OSError as e:
            raise (CannotRun if _machines(e) else WorldFault)(f"{prog}: {type(e).__name__}: {e}") from None
        with _audit_log(world) as (fh, after):
            if not os.path.samestat(before, after) or after.st_size < start:
                raise WorldFault("the audit log was replaced or cut shorter during the run: what ran is NOT CAPTURED")
            fh.seek(start)
            text = fh.read().decode("utf-8", errors="replace")
    # A survivor may be mid-write: only whole lines are this record's (a partial last line is the next one's).
    text = text[:text.rfind("\n") + 1]
    opened, executed, unobservable = read_audit(text, top, run=token, alive=_alive)
    return RunRecord(p.returncode, p.stdout, p.stderr, opened, executed, unobservable)


USAGE = ("usage: mkt_isolate.py --root DIR --allow CMD,... [--cwd DIR] [--timeout S] [--port N] -- ARGV...\n"
         "       mkt_isolate.py --self-test")


def main(argv=None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    if argv == ["--self-test"]:
        return _self_test()
    if "--" not in argv:
        print(USAGE, file=sys.stderr)
        return 2
    cut = argv.index("--")
    ap = argparse.ArgumentParser(prog="mkt_isolate.py", usage=USAGE)
    ap.add_argument("--root", required=True)
    ap.add_argument("--allow", required=True)
    ap.add_argument("--cwd")
    ap.add_argument("--timeout", type=int, default=120)
    ap.add_argument("--port", type=int)
    opts = ap.parse_args(argv[:cut])
    try:
        world = build_world(Path(opts.root), [c for c in opts.allow.split(",") if c])
        reasons = preflight(world, opts.port)
        if reasons:
            print("CANNOT RUN: preflight refused: " + "; ".join(reasons), file=sys.stderr)
            return 2
        cwd = Path(opts.cwd) if opts.cwd else world.root / "work"
        cwd.mkdir(parents=True, exist_ok=True)
        rec = run_isolated(world, argv[cut + 1:], cwd, opts.timeout)
    except CannotRun as e:
        print(f"CANNOT RUN: {e}", file=sys.stderr)
        return 2
    print(json.dumps(dataclasses.asdict(rec), indent=2))
    return 0


def _self_test() -> int:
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
    ok = fail = fs_fail = 0

    def case(name, got_fn, want):
        nonlocal ok, fail
        try:
            got = got_fn()
        except Exception as e:      # a crash is a red case, named, never a pass
            got = _raised(e)
        if got == want:
            ok += 1
        else:
            fail += 1
            print(f"[FAIL] {name}: got {got!r} want {want!r}")

    # backlog #798 r1 M2: the probe drives THIS runner with a case that raises, and reads the `[FAIL]` line the
    # runner printed back by `check-plan-code.parse_fail_names`'s rule (typed in `fixture_git`, so no import edge) —
    # so the old f-string back at the runner's `except` turns this case red. The probe's case is red by
    # construction, so the counters are restored around it. Compared to True; no case name holds the delimiter.
    _counts = (ok, fail)
    _attributes = __import__("fixture_git").runner_attributes_raise(lambda n, t: case(n, t, 1))
    ok, fail = _counts
    case("a raise whose message carries the got-delimiter still parses back to its case name (backlog #798)",
         lambda: _attributes, True)

    def raises(fn):
        """The CannotRun message `fn` raised, or what it returned instead (a red case either way)."""
        try:
            got = fn()
        except CannotRun as e:
            return f"CANNOT RUN: {e}"
        return f"RETURNED {got!r}"

    # A case whose answer is the FILESYSTEM's (a case alias) is tallied apart, so the declared count is the same on a
    # case-insensitive volume (macOS) and a case-sensitive one (Linux CI): `FS ok` or `[FAIL]` where it runs, `NOT
    # RUN: <why>` where it cannot. A failure still exits 1.
    def caseless():
        d = Path(tempfile.mkdtemp(prefix="mkt-ci-"))
        (d / "ci-probe").mkdir()
        return (d / "CI-PROBE").is_dir()
    CASELESS = caseless()

    def fs_case(name, got_fn, want):
        nonlocal fs_fail
        if not CASELESS:
            print(f"NOT RUN: the volume is case-sensitive — `{name}` was not run and is not counted")
            return
        try:
            got = got_fn()
        except Exception as e:
            got = _raised(e)
        if got == want:
            print(f"FS ok: `{name}`; not in the count below")
        else:
            fs_fail += 1
            print(f"[FAIL] {name}: got {got!r} want {want!r}")

    def fresh(allow=("python3",)):
        return build_world(Path(tempfile.mkdtemp(prefix="mkt-world-")), list(allow))

    def on_path(d, allow):
        """`fresh(allow)` with `d` first on the caller's PATH, so a command found there is the one the world links."""
        old = os.environ["PATH"]
        os.environ["PATH"] = f"{d}{os.pathsep}{old}"
        try:
            return fresh(allow)
        finally:
            os.environ["PATH"] = old

    def given(text):
        """A world built with the program `text` for its python3: its link is the one `build_world` made, so the
        checks after `boundary` are reached."""
        d = Path(tempfile.mkdtemp(prefix="mkt-given-"))
        (d / "python3").write_text(text)
        (d / "python3").chmod(0o755)
        return on_path(d, ("python3",))

    def free_port():
        s = socket.socket()
        s.bind(("127.0.0.1", 0))
        p = s.getsockname()[1]
        s.close()
        return p

    def fixture(text="fixture\n"):
        d = Path(tempfile.mkdtemp(prefix="mkt-fx-"))
        f = d / "fixture.txt"
        f.write_text(text)
        return str(f)

    def run(w, argv, timeout=60):
        return run_isolated(w, argv, w.home, timeout)

    def specific(rec, word):
        """The unobservable entries naming one program — the static four never name one."""
        return [u for u in rec.unobservable if u.startswith(word + ":")]

    STATIC = 4

    # --- build_world -------------------------------------------------------------------------------
    case("world env has no key outside the declared set",
         lambda: sorted(set(fresh().env) - ENV_KEYS), [])
    case("world env holds every declared key (an identity: the declared set is what is built)",
         lambda: sorted(fresh().env), sorted(ENV_KEYS))
    case("world HOME and TMPDIR lie inside the root, for two different roots",
         lambda: [(Path(w.env["HOME"]).parent == w.root, Path(w.env["TMPDIR"]).parent == w.root)
                  for w in (fresh(), fresh(("git",)))], [(True, True), (True, True)])
    case("world PATH is exactly its bindir",
         lambda: (lambda w: w.env["PATH"] == str(w.bindir))(fresh()), True)
    case("bindir holds exactly the allow-list, for two allow-lists",
         lambda: [sorted(os.listdir(fresh(a).bindir)) for a in (("python3", "git"), ("cat",))],
         [["git", "python3"], ["cat"]])
    case("PATH holds only allow-listed commands (command -v ls fails, git is found)",
         lambda: (lambda w: [subprocess.run(["/bin/sh", "-c", f"command -v {c}"], env=w.env,
                                            capture_output=True).returncode == 0 for c in ("ls", "git")])(
             fresh(("git",))), [False, True])
    case("an allow-listed command that cannot be found is CANNOT RUN",
         lambda: raises(lambda: fresh(("no-such-cmd-mkt",))).startswith("CANNOT RUN: allow-listed command"), True)
    case("an allow entry that is a path, not a name, is CANNOT RUN",
         lambda: raises(lambda: fresh(("/bin/cat",))).startswith("CANNOT RUN: allow-list entry"), True)
    case("a non-empty root is CANNOT RUN (a world is never reused)",
         lambda: (lambda d: (Path(d, "x").write_text("x"),
                             raises(lambda: build_world(Path(d), ["cat"])).startswith("CANNOT RUN: world root"))[1])(
             tempfile.mkdtemp(prefix="mkt-world-")), True)

    # --- explainer_port ----------------------------------------------------------------------------
    def es_default():
        import importlib.util
        spec = importlib.util.spec_from_file_location("mkt_es_probe", REPO / "scripts" / "explainer-serve.py")
        m = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(m)
        return m.port_from("")[0]
    case("explainer_port is explainer-serve's own default when the world sets no port",
         lambda: explainer_port({}) == es_default(), True)
    case("explainer_port follows EXPLAINER_SERVE_PORT in the world's env, as the server does",
         lambda: explainer_port({"EXPLAINER_SERVE_PORT": "7419"}), 7419)

    # Phase 6 red case 11: "inside the repository" is the filesystem's answer (`samestat` up the ancestors), never
    # a compare of spellings.
    def reach_world():
        base = Path(tempfile.mkdtemp(prefix="mkt-reach-")).resolve()
        top = base / "Repo2"
        (top / "sub").mkdir(parents=True)
        (base / "Repo\uff12").mkdir()          # a FULLWIDTH 2: a distinct directory beside the checkout
        (base / "link").symlink_to(top / "sub")
        return base, top
    case("_reaches: a fullwidth sibling Repo\uff12/w is NOT inside Repo2, nor is Repo3/w; a link into the checkout "
         "and a not-yet-existing path below it ARE",
         lambda: (lambda b, t: [_reaches(b / "Repo\uff12" / "w", t), _reaches(b / "Repo3" / "w", t),
                                _reaches(b / "link" / "w", t), _reaches(t / "new" / "deeper", t)])(*reach_world()),
         [False, False, True, True])
    fs_case("_reaches: a case alias of the checkout (REPO2/w) IS inside it",
            lambda: (lambda b, t: _reaches(b / "REPO2" / "w", t))(*reach_world()), True)

    # r3 F5: a probe's bound is the caller's, never a fixed 60 s ahead of it.
    def slow_probe():
        import time
        w = given("#!/bin/sh\nexec /bin/sleep 30\n")      # the world's PATH has no sleep
        t = time.monotonic()
        got = raises(lambda: run_isolated(w, ["python3", "-c", "pass"], w.home, 2))
        return "cannot verify the world's sys.path" in got, time.monotonic() - t < 15
    case("run_isolated bounds the measured probes by its own timeout (a probe that sleeps 30 s, timeout 2)",
         slow_probe, (True, True))

    # --- preflight ---------------------------------------------------------------------------------
    case("a fresh world on a free port is clear",
         lambda: preflight(fresh(), port=free_port()), [])
    case("a fresh world with two allowed commands on a free port is clear",
         lambda: preflight(fresh(("git", "cat")), port=free_port()), [])

    def explainers_into(target):
        w = fresh()
        (w.home / "explainers").symlink_to(target)
        return [r for r in preflight(w, port=free_port())]
    case("preflight refuses a HOME whose explainers dir resolves into the repo",
         lambda: [("explainers" in r and "inside the repository" in r) for r in
                  explainers_into(REPO / "docs" / "explainers")], [True])
    case("adjacent: an explainers dir that resolves outside the repo is clear",
         lambda: explainers_into(tempfile.mkdtemp(prefix="mkt-ex-")), [])
    case("preflight refuses a HOME whose .claude resolves into the repo",
         lambda: (lambda w: ((w.home / ".claude").symlink_to(REPO / ".claude"),
                             [(".claude" in r) for r in preflight(w, port=free_port())])[1])(fresh()), [True])

    def listening():
        s = socket.socket()
        s.bind(("127.0.0.1", 0))
        s.listen(1)
        p = s.getsockname()[1]
        try:
            return [str(p) in r and "listening" in r for r in preflight(fresh(), port=p)]
        finally:
            s.close()
    case("preflight refuses when the explainer port is already listening",
         listening, [True])
    case("backlog #789: preflight returns a reason for a port outside 1-65535 (65536, 0, -1) — never a raise",
         lambda: (lambda w: [[r for r in preflight(w, port=p) if "outside 1-65535" in r]
                             for p in (65536, 0, -1)])(fresh()),
         [[f"port {p} is outside 1-65535"] for p in (65536, 0, -1)])
    case("backlog #789 r1 CL1-L1: port_reason is the one bound, pure (no world) — 65536, 0, -1, True, '80' and None "
         "each a reason; 1 and 65535 none",
         lambda: [port_reason(65536), port_reason(0), port_reason(-1), port_reason(True), port_reason("80"),
                  port_reason(None), port_reason(1), port_reason(65535)],
         [f"port {p} is outside 1-65535" for p in (65536, 0, -1, True, "80", None)] + [None, None])

    def repo_command(repo):
        exe = next(p.name for p in sorted((REPO / "scripts").iterdir())
                   if p.is_file() and os.access(p, os.X_OK) and p.suffix in (".sh", ".py"))
        w = on_path(repo / "scripts", ("cat", exe))
        return [(exe in r and "inside the repository" in r) for r in preflight(w, port=free_port())]
    case("preflight refuses an allow-listed command that resolves inside the repository",
         lambda: repo_command(REPO), [True])

    def tampered(**change):
        w = fresh(("cat",))
        return preflight(dataclasses.replace(w, **change), port=free_port())
    def env_key():
        w = fresh(("cat",))
        return [("GH_TOKEN" in r) for r in preflight(dataclasses.replace(w, env={**w.env, "GH_TOKEN": "x"}),
                                                     port=free_port())]
    case("preflight refuses an env key outside the declared set", env_key, [True])
    case("preflight refuses a world root inside the repository",
         lambda: any("world root" in r and "inside the repository" in r
                     for r in tampered(root=REPO / "mkt-never-created")), True)

    # r2 Codex 1, now by identity: a CASE ALIAS of the checkout is inside it wherever the volume holds them as one.
    # The WHOLE path's case is swapped: a linked worktree's alias would otherwise still sit, exactly spelled, inside
    # its main checkout. Nothing is created there (on a case-sensitive filesystem the path does not exist).
    ALIAS = Path(str(REPO).swapcase())
    fs_case("preflight refuses a world root inside a CASE ALIAS of the repository",
         lambda: any("world root" in r and "inside the repository" in r
                     for r in tampered(root=ALIAS / "mkt-never-created")), True)
    fs_case("preflight refuses a HOME entry that resolves into a case alias of the repo",
         lambda: [("explainers" in r and "inside the repository" in r) for r in
                  explainers_into(ALIAS / "docs" / "explainers")], [True])

    fs_case("preflight refuses an allow-listed command that resolves into a case alias of the repository",
         lambda: repo_command(ALIAS), [True])

    case("preflight refuses a world whose PATH is not exactly its bindir",
         lambda: (lambda w: [("PATH" in r) for r in preflight(
             dataclasses.replace(w, env={**w.env, "PATH": f"{w.bindir}{os.pathsep}/usr/bin"}), port=free_port())])(
             fresh(("cat",))), [True])

    def extra_bin():        # a World whose allow-list is shorter than what it was built with
        w = dataclasses.replace(fresh(("cat", "git")), allow=("cat",))
        return [("git" in r and "allow-list" in r) for r in preflight(w, port=free_port())]
    case("preflight refuses a bindir entry that is not on the allow-list", extra_bin, [True])

    # r1 Codex 4: env VALUES, not only key names. Each isolation-critical key set to a foreign value is refused.
    def foreign_value(key):
        w = fresh(("cat",))
        bad = str(Path(tempfile.mkdtemp(prefix="mkt-foreign-")))
        return any(key in r for r in preflight(dataclasses.replace(w, env={**w.env, key: bad}), port=free_port()))
    case("preflight refuses a foreign VALUE for each isolation key (HOME, TMPDIR, PYTHONPATH, LANG, "
         "GIT_CONFIG_NOSYSTEM)",
         lambda: [foreign_value(k) for k in ("HOME", "TMPDIR", "PYTHONPATH", "LANG", "GIT_CONFIG_NOSYSTEM")],
         [True] * 5)
    case("preflight refuses a world whose home, tmpdir or hookdir lies outside its root",
         lambda: [any(k in r and "outside" in r for r in
                      tampered(**{k: Path(tempfile.mkdtemp(prefix="mkt-elsewhere-"))}))
                  for k in ("home", "tmpdir", "hookdir")], [True, True, True])

    # r1 Codex 2: the world's interpreter must not see the caller's installed packages.
    def py_paths(w):
        out = subprocess.run([str(w.bindir / "python3"), "-c",
                              "import sys, json, importlib.metadata as md; "
                              "print(json.dumps([sys.path, [d.metadata['Name'] for d in md.distributions()]]))"],
                             env=w.env, cwd=w.root, capture_output=True, text=True, timeout=60).stdout
        paths, dists = json.loads(out)
        return ([p for p in paths if {"site-packages", "dist-packages"} & set(Path(p).parts)], dists)
    case("the world's Python has no site-packages on sys.path and no installed distribution",
         lambda: py_paths(fresh()), ([], []))

    def no_venv():
        """A world whose files are all its own and whose python3 starts the caller's, so `pyvenv.cfg` never acts."""
        return given(f'#!/bin/sh\nexec {shlex.quote(os.path.abspath(shutil.which("python3")))} "$@"\n')
    case("preflight refuses a world whose Python sees site-packages (its python3 starts the caller's)",
         lambda: any("sys.path" in r and "site-packages" in r for r in preflight(no_venv(), port=free_port())), True)
    case("foreign_paths: site-packages and dist-packages INSIDE the prefix are foreign; the stdlib, the world and "
         "the cwd are not", lambda: foreign_paths(
             ["", "/pfx/lib/python3.12", "/pfx/lib/python3.12/site-packages", "/pfx/lib/python3/dist-packages",
              "/w/hook", "/elsewhere"], "/pfx", Path("/w")),
         ["/pfx/lib/python3.12/site-packages", "/pfx/lib/python3/dist-packages", "/elsewhere"])
    case("adjacent: the same entries judged against ANOTHER world and prefix — what is foreign follows root and base",
         lambda: foreign_paths(["", "/pfx/lib/python3.12", "/w/hook", "/q/lib/python3.13", "/q/lib/site-packages"],
                               "/q", Path("/pfx")),
         ["/w/hook", "/q/lib/site-packages"])

    # r1 Codex 3: git config the author's machine supplies (system file, credential helpers, URL rewrites).
    def git_system():
        w, d = fresh(("git",)), Path(tempfile.mkdtemp(prefix="mkt-sysgit-"))
        (d / "gitconfig").write_text("[credential]\n\thelper = planted-system-helper\n")
        p = subprocess.run(["git", "config", "--get", "credential.helper"], executable=str(w.bindir / "git"),
                           env={**w.env, "GIT_CONFIG_SYSTEM": str(d / "gitconfig")}, cwd=w.root,
                           capture_output=True, text=True, timeout=60)
        return (p.returncode, p.stdout)
    case("a git in the world reads no system config (a planted GIT_CONFIG_SYSTEM is ignored)", git_system, (1, ""))

    def git_planted(text):
        w = fresh(("git",))
        (w.home / ".gitconfig").write_text(text)
        return [r for r in preflight(w, port=free_port()) if "git" in r]
    case("preflight refuses a world whose git has a credential helper or a URL rewrite, naming the key",
         lambda: [any(k in r for r in git_planted(t)) for k, t in
                  (("credential.helper", "[credential]\n\thelper = store\n"),
                   ("insteadof", '[url "https://x@example.com/"]\n\tinsteadOf = https://example.com/\n'))],
         [True, True])
    case("adjacent: a world git with only an identity configured is clear",
         lambda: git_planted("[user]\n\tname = stranger\n"), [])

    # r1 Claude M2: a linked worktree's main checkout counts as the repository too.
    def worktree_checkouts():
        d = Path(tempfile.mkdtemp(prefix="mkt-wt-")).resolve()
        main_co, wt = d / "main", d / "wt"
        g = dict(capture_output=True, check=True, timeout=60)
        subprocess.run(["git", "init", "-q", str(main_co)], **g)
        subprocess.run(["git", "-C", str(main_co), "-c", "user.name=t", "-c", "user.email=t@t", "commit", "-q",
                        "--allow-empty", "-m", "x"], **g)
        subprocess.run(["git", "-C", str(main_co), "worktree", "add", "-q", str(wt)], **g)
        return [_checkouts(main_co), _checkouts(wt)]
    case("_checkouts: a main checkout is itself; a linked worktree is itself AND its main checkout",
         lambda: [[p.name for p in ps] for ps in worktree_checkouts()],
         [["main"], ["wt", "main"]])

    # --- run_isolated ------------------------------------------------------------------------------
    # r2 Codex 4: what preflight MEASURES in the world, run_isolated measures too — a caller cannot skip it.
    def run_unmeasured(kind):
        if kind == "python":
            w = no_venv()
            return raises(lambda: run(w, ["python3", "-c", "print(1)"]))
        w = fresh(("git", "cat"))
        (w.home / ".gitconfig").write_text("[credential]\n\thelper = store\n")
        return raises(lambda: run(w, ["cat", fixture()]))
    case("run_isolated refuses a world whose Python sees site-packages, with no preflight call before it",
         lambda: (lambda got: got.startswith("CANNOT RUN: the world's boundary does not hold: ")
                  and "site-packages" in got or got)(run_unmeasured("python")), True)
    case("run_isolated refuses a world whose git has a credential helper, whatever command is run",
         lambda: (lambda got: got.startswith("CANNOT RUN: the world's boundary does not hold: ")
                  and "credential.helper" in got or got)(run_unmeasured("git")), True)
    def opens(text):
        w, f = fresh(), fixture(text)
        rec = run(w, ["python3", "-c", "import sys; open(sys.argv[1]).read()", f])
        return f in rec.opened
    case("audit hook records an open of a fixture file", lambda: opens("a\n"), True)

    # Backlog #893: a listing opens no file, so a component that only LISTS a host directory was invisible to the leak
    # check, which reads `opened`. One directory per way to list, so each way is seen by its own path.
    LISTS = ("os.listdir(d)", "os.listdir(os.fsencode(d))", "os.scandir(d)", "os.chdir(d); os.listdir()",
             "os.chdir(d); os.scandir('.')", "os.scandir(os.open(d, os.O_RDONLY))")

    def lists():
        w = fresh()
        dirs = [os.path.realpath(tempfile.mkdtemp(prefix="mkt-listed-")) for _ in LISTS]
        # The stdlib is the WORLD's Python's, which need not be this suite's own interpreter.
        code = "import os, sys\nprint(os.path.realpath(sys.base_prefix))\n" + "".join(f"d = sys.argv[{i}]; {how}\n" for i, how in enumerate(LISTS, 1))
        rec = run(w, ["python3", "-c", code, *dirs])
        found = foreign_paths(rec.opened, rec.stdout.strip(), w.root)
        return rec.rc, [how for how, d in zip(LISTS, dirs) if d not in found], sorted(set(found) - set(dirs))
    case("backlog #893: a host directory LISTED from inside a world, by path, bytes, cwd or descriptor, is a foreign path "
         "to the leak check, and nothing else is", lists, (0, [], []))

    # Backlog #893 review r1: the directory a listing REACHED is recorded, resolved when it happens. In each of these the
    # path given, or the path of the open before it, leads into the world as text, or no Python opened the directory.
    def reached():
        outer, a, b, c = (os.path.realpath(tempfile.mkdtemp(prefix="mkt-reached-")) for _ in range(4))
        os.mkdir(f"{a}/sub")
        os.mkdir(f"{b}/sub")
        w = build_world(Path(outer) / "world", ["python3", "sh"])
        code = ("import os, sys\nb, c = sys.argv[1:]\nprint(os.path.realpath(sys.base_prefix))\n"
                "os.listdir(os.open('..', os.O_RDONLY, dir_fd=os.open('..', os.O_RDONLY)))\n"
                "os.listdir(3)\n"
                "os.scandir(os.open('sub', os.O_RDONLY, dir_fd=3))\n"
                "os.symlink(b + '/sub', 'l1'); os.listdir('l1/..')\n"
                "os.symlink(c, 'l2'); os.listdir('l2'); os.unlink('l2')\n")
        rec = run(w, ["sh", "-c", 'exec 3<"$1"; shift; python3 -c "$@"', "sh", a, code, b, c])
        found = foreign_paths(rec.opened, rec.stdout.strip(), w.root)
        want = {"a descriptor opened relative to another": outer, "a descriptor python was given": a,
                "a descriptor opened relative to that one": f"{a}/sub", "a link followed by ..": b,
                "a link deleted afterwards": c}
        return rec.rc, [how for how, d in want.items() if d not in found], sorted(set(found) - set(want.values()))
    case("backlog #893 review r1: a listing is recorded by the directory it REACHED, when it happens: by descriptor however "
         "that was opened, through a link and dot dot, through a link deleted afterwards", reached, (0, [], []))

    def in_world(code, *flags):
        """`code` run in a new world: (rc, the lines it printed, what the leak check finds), the base prefix taken out."""
        w = fresh()
        rec = run(w, ["python3", *flags, "-c", "import os, sys\nprint(os.path.realpath(sys.base_prefix), flush=True)\n" + code])
        base, *said = rec.stdout.splitlines()
        return rec.rc, said, foreign_paths(rec.opened, base, w.root)

    UNKNOWN = ["/mkt_isolate: a directory was listed and its path could not be read"]
    case("backlog #893 review r1: a listing through a descriptor whose path cannot be read is a foreign path, never dropped, "
         "though the directory lies in the world",
         lambda: in_world("import fcntl\ndef no(*a, **k): raise OSError('stand-in: refused')\n"
                          "fd = os.open('.', os.O_RDONLY)\nfcntl.fcntl = os.readlink = no\n"
                          "open('f', 'w').close()\nprint(os.listdir(fd))\n"), (0, ["['f']"], UNKNOWN))
    # Review r2 and r3: one row per kind of value a listing accepts, each for a directory in the world and one outside: what
    # the leak check finds. Every kind is accepted by listdir and scandir on Python 3.12 and 3.14; a refusal would show as
    # its error in place of "in" or "out", the one file in each directory. A kind with a method of its own leads to the
    # OTHER directory if asked, and counts how often it is asked: as often with the hook as without it (`-I`).
    KINDS = (("no argument", "None", "", "out"), ("a str", "d", "", "out"), ("bytes", "os.fsencode(d)", "", "out"),
             ("a pathlib.Path", "pathlib.Path(d)", "", "out"), ("an int descriptor", "fd", "", "out"),
             ("an int subclass whose __index__ is replaced", "Sub(fd)", "unknown", "unknown"),
             ("an object whose __index__ answers differently each time", "Fickle()", "unknown", "unknown"),
             ("an honest str subclass", "Plain(d)", "unknown", "unknown"),
             ("a str subclass whose methods lie", "lie(str)(d)", "unknown", "unknown"),
             ("a bytes subclass whose methods lie", "lie(bytes)(os.fsencode(d))", "unknown", "unknown"),
             ("a path object whose __fspath__ returns that str", "Road()", "unknown", "unknown"))

    def kinds():
        """(both exit codes, the rows read, those that are not (kind, where, how, the names listed, what the leak check
        finds) as KINDS says, the questions asked in all without the hook, the rows asked otherwise with it)."""
        w = fresh()
        dirs = {"in": os.path.realpath(tempfile.mkdtemp(dir=w.tmpdir)), "out": os.path.realpath(tempfile.mkdtemp(prefix="mkt-kinds-"))}
        for name, d in dirs.items():
            (Path(d) / name).touch()
        code = ("import os, pathlib, sys\nprint(os.path.realpath(sys.base_prefix))\n"
                "asked = []\n"
                "class Sub(int):\n    def __index__(self):\n        asked.append(1)\n        return other\n"
                "class Fickle:\n    def __index__(self):\n        asked.append(1)\n"
                "        return fd if len(asked) == 1 else other\n"
                "class Plain(str): pass\n"
                "def lie(base):\n    def method(name):\n        def answer(self, *a):\n            asked.append(1)\n"
                "            return getattr(o if base is str else os.fsencode(o), name)(*a)\n        return answer\n"
                "    return type('Lie', (base,), {n: method(n) for n in ('startswith', 'split', 'partition', '__getitem__')})\n"
                "class Road:\n    def __fspath__(self):\n        asked.append(1)\n        return lie(str)(d)\n"
                "for d, o in (sys.argv[1:], sys.argv[:0:-1]):\n    os.chdir(d)\n"
                "    fd, other = os.open(d, os.O_RDONLY), os.open(o, os.O_RDONLY)\n"
                f"    for make in ({' '.join(f'lambda: {expr},' for _, expr, _, _ in KINDS)}):\n"
                "        for how in (os.listdir, lambda x: [e.name for e in os.scandir(x)]):\n"
                "            asked.clear()\n            try: said = ' '.join(map(os.fsdecode, how(make())))\n"
                "            except Exception as e: said = repr(e)\n            print(said, len(asked))\n")
        bare, rec = (run(w, ["python3", *flags, "-c", code, dirs["in"], dirs["out"]]) for flags in (["-I"], []))
        base, *said = rec.stdout.splitlines()
        said = [line.rsplit(" ", 1) for line in said]
        alone = [line.rsplit(" ", 1)[1] for line in bare.stdout.splitlines()[1:]]
        rows = [(kind[0], where, how, where, kind[at]) for where, at in (("in", 2), ("out", 3)) for kind in KINDS
                for how in ("listdir", "scandir")]
        listed = [json.loads(x) for x in (w.hookdir / AUDIT_LOG).read_text().splitlines()]
        listed = [e["path"] for e in listed if e["ev"] == "list"][-len(rows):]
        words = {dirs["in"]: "in", dirs["out"]: "out", UNKNOWN[0]: "unknown"}
        got = [(*row[:3], names, "".join(words.get(p, p) for p in foreign_paths([path], base, w.root)))
               for row, (names, _), path in zip(rows, said, listed)]
        return (rec.rc, bare.rc, len(got), [g for g, row in zip(got, rows) if g != row], sum(map(int, alone)),
                [(*row[:3], n, m) for row, (_, n), m in zip(rows, said, alone) if n != m])
    case("backlog #893 review r3: a listed value that is not exactly a str, bytes, an int or None is foreign, inside the "
         "world and outside, and the hook asks it nothing", kinds, (0, 0, 44, [], 8, []))

    case("backlog #1061: a listed value whose class raises when it is compared with `==` is foreign, and its listing succeeds",
         lambda: in_world("class Meta(type):\n    __hash__ = type.__hash__\n"
                          "    def __eq__(self, other): raise RuntimeError('the class was compared')\n"
                          "class S(str, metaclass=Meta): pass\nclass B(bytes, metaclass=Meta): pass\nclass N(int, metaclass=Meta): pass\n"
                          "open('f', 'w').close()\nfor x in (S('.'), B(b'.'), N(os.open('.', os.O_RDONLY))):\n"
                          "    try: print(*map(os.fsdecode, os.listdir(x)), *(os.fsdecode(e.name) for e in os.scandir(x)))\n"
                          "    except RuntimeError as e: print(e)\n"), (0, ["f f"] * 3, UNKNOWN))

    # The program's own `lstat`, which the resolve calls, is where the alarm goes off: always inside the hook.
    case("backlog #893 review r3: an exception raised by the program's own signal handler while the hook resolves a listing "
         "reaches the program",
         lambda: in_world("import signal\nclass Late(Exception): pass\ndef late(*a): raise Late('deadline')\n"
                          "signal.signal(signal.SIGALRM, late)\nreal, here = os.lstat, os.getcwd()\n"
                          "def lstat(*a, **k):\n    os.kill(os.getpid(), signal.SIGALRM)\n    return real(*a, **k)\n"
                          "os.lstat = lstat\ntry: print(os.listdir(here))\nexcept Late as e: print('the program got', e)\n"),
         (0, ["the program got deadline"], []))

    ODD = ("class N:\n    def __index__(self): return fd\n"
           "fd = os.open('.', os.O_RDONLY)\nos.mkdir('gone')\n"
           "def said(x):\n    for how in (os.listdir, lambda x: [e.name for e in os.scandir(x)]):\n"
           "        try: print(how(x))\n        except Exception as e: print(type(e).__name__, e)\n"
           "for x in (N(), 999, 'missing', b'missing/..', 'x\\0y', 2 ** 70, 1.5): said(x)\n"
           "os.chdir('gone'); os.rmdir('../gone'); said('.'); said(None)\n")

    def unchanged():
        """The same listings with the hook and without it (`-I` loads no sitecustomize): both ended, 18 answers, equal."""
        hooked, bare = in_world(ODD), in_world(ODD, "-I")
        return hooked[0], bare[0], len(bare[1]), [p for p in zip(hooked[1], bare[1]) if p[0] != p[1]]
    case("backlog #893 review r1: the hook changes neither the answer nor the error of a listing: an object with only "
         "__index__, a bad descriptor, no such directory, a cwd that was deleted", unchanged, (0, 0, 18, []))

    def plain_start():
        """(what an ordinary start-up and imports leave for the leak check, that they did list directories)."""
        w = fresh()
        rec = run(w, ["python3", "-c", "import json, http.server, importlib.metadata, os, sys, tempfile\n"
                      "print(os.path.realpath(sys.base_prefix))"])
        events = [json.loads(x) for x in (w.hookdir / AUDIT_LOG).read_text().splitlines()]
        return (foreign_paths(rec.opened, rec.stdout.strip(), w.root),
                sum(e["ev"] == "list" for e in events) >= 3)
    case("backlog #893: the listings an ordinary Python start-up and its imports make (the cwd, the hook directory, the "
         "stdlib) are recorded and are no leak", plain_start, ([], True))

    def second_run():
        w, f1, f2 = fresh(), fixture("one\n"), fixture("two\n")
        code = "import sys; open(sys.argv[1]).read()"
        run(w, ["python3", "-c", code, f1])
        rec = run(w, ["python3", "-c", code, f2])
        # ...and reads from its own start: a record that re-read the first run's events would name them "earlier:",
        # a false claim that a process of the first run outlived it.
        return (f1 in rec.opened, f2 in rec.opened, [u for u in rec.unobservable if u.startswith("earlier:")])
    case("a second run does not inherit the first run's opens, nor name them as a survivor's", second_run,
         (False, True, []))

    def non_python():
        w, f = fresh(("cat",)), fixture()
        rec = run(w, ["cat", f])
        return (rec.stdout, len(specific(rec, "cat")), f in rec.opened)
    case("a non-Python child is listed as unobservable, never as zero opens",
         non_python, ("fixture\n", 1, False))

    def grandchild():
        w, f = fresh(("python3", "cat")), fixture()
        rec = run(w, ["python3", "-c", "import subprocess,sys; subprocess.run(['cat', sys.argv[1]])", f])
        return ([Path(e).name for e in rec.executed], len(specific(rec, "cat")))
    case("a non-Python grandchild launched from Python is executed and unobservable",
         grandchild, (["python3", "cat"], 1))

    def no_hook(flag):
        w, f = fresh(), fixture()
        rec = run(w, ["python3", *flag, "-c", "import sys; open(sys.argv[1]).read()", f])
        return (f in rec.opened, any("without the audit hook" in u for u in rec.unobservable))
    case("a Python child started with -I is unobservable (the hook never loaded)", lambda: no_hook(["-I"]),
         (False, True))
    case("adjacent: a plain Python child loads the hook and has no missing-hook entry", lambda: no_hook([]),
         (True, False))

    case("every record carries the four static unobservables, for two commands",
         lambda: [len([u for u in run(fresh(a), argv).unobservable if u.startswith("ALWAYS:")])
                  for a, argv in ((("python3",), ["python3", "-c", "pass"]), (("cat",), ["cat", "/dev/null"]))],
         [STATIC, STATIC])
    case("rc, stdout and stderr are the child's",
         lambda: (lambda r: (r.rc, r.stdout, r.stderr))(
             run(fresh(), ["python3", "-c", "import sys; print('x'); print('e', file=sys.stderr); sys.exit(3)"])),
         (3, "x\n", "e\n"))
    # macOS CoreFoundation sets `__CF_USER_TEXT_ENCODING` INSIDE the child (measured 2026-11-15: absent from the
    # env passed, present in the child's os.environ). Nothing here passes it, so it is dropped before comparing.
    # The one key a run adds is its run token (r1 Claude M1): a 16-hex value, fresh per run, carrying nothing.
    def child_env():
        w = fresh()
        got = [{k: v for k, v in json.loads(run(w, ["python3", "-c",
                "import os,json; print(json.dumps(dict(os.environ)))"]).stdout).items()
                if not k.startswith("__CF_")} for _ in range(2)]
        tokens = [g.pop(RUN_KEY, "") for g in got]
        return (got[0] == w.env, got[1] == w.env, all(re.fullmatch(r"[0-9a-f]{16}", t) for t in tokens),
                tokens[0] != tokens[1])
    case("the child's environment is the world's, key for key, plus a fresh run token (bar macOS's __CF_ keys)",
         child_env, (True, True, True, True))
    def in_cwd():
        w2 = fresh()
        work = w2.root / "elsewhere"
        work.mkdir()
        got = run_isolated(w2, ["python3", "-c", "import os; print(os.getcwd())"], work, 30).stdout.strip()
        return Path(got).resolve() == work.resolve()
    case("the child runs in the cwd it is given, not HOME", in_cwd, True)
    case("an argv[0] not on the world's PATH is CANNOT RUN",
         lambda: raises(lambda: run(fresh(), ["ls"])).startswith("CANNOT RUN: ls"), True)
    case("an explicit path outside the world root is CANNOT RUN (the allow-list is not bypassed by a path)",
         lambda: raises(lambda: run(fresh(), ["/bin/cat", "/dev/null"])).startswith("CANNOT RUN: /bin/cat"), True)

    def inside_world():
        w = fresh()
        tool = w.root / "installed" / "hello.sh"
        tool.parent.mkdir()
        tool.write_text("#!/bin/sh\necho hello from the world\n")
        tool.chmod(0o755)
        rec = run(w, [str(tool)])
        return (rec.rc, rec.stdout, len(specific(rec, "hello.sh")))
    case("adjacent: an executable path inside the world root runs, and is named unobservable",
         inside_world, (0, "hello from the world\n", 1))
    case("a run past its timeout is CANNOT RUN",
         lambda: raises(lambda: run(fresh(), ["python3", "-c", "import time; time.sleep(30)"], timeout=1)
                        ).startswith("CANNOT RUN: timed out"), True)

    # r1 Codex 4: the boundary is enforced where the command runs, not only by a preflight a caller may skip.
    case("run_isolated refuses a world whose HOME value is not its own, and starts nothing",
         lambda: (lambda w: raises(lambda: run(dataclasses.replace(
             w, env={**w.env, "HOME": tempfile.mkdtemp(prefix="mkt-foreign-")}), ["python3", "-c", "pass"])
                                   ).startswith("CANNOT RUN: the world's boundary"))(fresh()), True)

    # r1 Claude M2: a cwd is part of what the stranger has. One outside the world (the repository here) leaks.
    case("run_isolated refuses a cwd outside the world root, for the repository and a foreign directory",
         lambda: [raises(lambda: run_isolated(fresh(), ["python3", "-c", "pass"], c, 30)).startswith(
             "CANNOT RUN: cwd ") for c in (REPO / "scripts", Path(tempfile.mkdtemp(prefix="mkt-cwd-")))],
         [True, True])

    def cwd_link():
        w = fresh()
        (w.root / "into-repo").symlink_to(REPO / "scripts")
        return raises(lambda: run_isolated(w, ["python3", "-c", "pass"], w.root / "into-repo", 30)).startswith(
            "CANNOT RUN: cwd ")
    case("...and a cwd inside the world that LINKS outside it", cwd_link, True)

    # r1 Claude M1: a process that outlives the record (a detached server) — named, and its events never lost.
    DETACH = ("import subprocess, sys; subprocess.Popen([sys.executable, '-c', "
              "'import os, sys, time\\nfor _ in range(200):\\n    time.sleep(0.05)\\n    "
              "if os.path.exists(sys.argv[1]): break\\nopen(sys.argv[2]).read()\\nopen(sys.argv[3], \"w\").close()', "
              "sys.argv[1], sys.argv[2], sys.argv[3]], start_new_session=True, stdin=subprocess.DEVNULL, "
              "stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)")

    def outlived():
        import time
        w, f = fresh(), fixture("late\n")
        go, done = w.tmpdir / "go", w.tmpdir / "done"
        first = run(w, ["python3", "-c", DETACH, str(go), f, str(done)])
        # The survivor is named whether or not it had loaded the hook when the record was read: by pid if it had
        # ("outlived the record"), as an executed Python with no hook if not ("python:"). Exactly one, either way.
        named = [u for u in first.unobservable if "outlived the record" in u or u.startswith("python:")]
        second = run(w, ["python3", "-c", "import sys; open(sys.argv[1], 'w').close()", str(go)])
        for _ in range(200):
            if done.exists():
                break
            time.sleep(0.05)
        third = run(w, ["python3", "-c", "pass"])
        log = (w.hookdir / AUDIT_LOG).read_text()
        return (len(named), done.exists(), f in second.opened or f in third.opened, f in log)
    case("a detached process that outlives its record is named, its late open is in the world's log, and no "
         "later record claims it", outlived, (1, True, False, True))

    case("adjacent: a run whose processes all exit names nothing as outliving the record",
         lambda: [u for u in run(fresh(), ["python3", "-c", "pass"]).unobservable if "outlived" in u], [])

    # --- read_audit (pure) ---------------------------------------------------------------------------
    def line(**kv):
        return json.dumps(kv)
    PY = "/usr/bin/python3"
    case("read_audit: a posix_spawn echoing the Popen before it is ONE execution",
         lambda: read_audit("\n".join([
             line(ev="start", pid=1),
             line(ev="exec", pid=1, via="subprocess.Popen", prog="/bin/cat", argv=["/bin/cat", "f"]),
             line(ev="exec", pid=1, via="os.posix_spawn", prog="/bin/cat", argv=["/bin/cat", "f"])]), PY)[1],
         [PY, "/bin/cat"])
    case("adjacent: a posix_spawn of a DIFFERENT argv is a second execution",
         lambda: read_audit("\n".join([
             line(ev="start", pid=1),
             line(ev="exec", pid=1, via="subprocess.Popen", prog="/bin/cat", argv=["/bin/cat", "f"]),
             line(ev="exec", pid=1, via="os.posix_spawn", prog="/bin/cat", argv=["/bin/cat", "g"])]), PY)[1],
         [PY, "/bin/cat", "/bin/cat"])
    case("read_audit: opens are deduplicated in first-seen order",
         lambda: read_audit("\n".join([line(ev="start", pid=1), line(ev="open", pid=1, path="/b"),
                                       line(ev="open", pid=1, path="/a"), line(ev="open", pid=1, path="/b")]),
                            PY)[0], ["/b", "/a"])
    case("read_audit: a listed directory is in `opened`, in order and once, and is no execution (backlog #893)",
         lambda: read_audit("\n".join([line(ev="start", pid=1), line(ev="open", pid=1, path="/b"),
                                       line(ev="list", pid=1, path="/d"), line(ev="open", pid=1, path="/a"),
                                       line(ev="list", pid=1, path="/b")]), PY)[:2], (["/b", "/d", "/a"], [PY]))
    case("read_audit: a non-Python top with no start event is unobservable by name, not missing a hook",
         lambda: [u.split(":")[0] for u in read_audit("", "/bin/cat")[2] if not u.startswith("ALWAYS:")],
         ["cat"])
    case("read_audit: a Python top with no start event is a missing hook",
         lambda: [("without the audit hook" in u) for u in read_audit("", PY)[2] if not u.startswith("ALWAYS:")],
         [True])
    case("read_audit: a line that does not parse is CANNOT RUN, never skipped",
         lambda: raises(lambda: read_audit("{not json", PY)).startswith("CANNOT RUN: audit log"), True)

    case("backlog #789 r1 CL1-M4: a line nested past the recursion limit is CANNOT RUN, never a RecursionError",
         lambda: raises(lambda: read_audit("[" * 200000, PY)).startswith("CANNOT RUN: audit log line 1 does not parse"),
         True)
    case("read_audit: a JSON line that is not an event is CANNOT RUN, never skipped",
         lambda: raises(lambda: read_audit(line(ev="close", pid=1), "/bin/cat")).startswith("CANNOT RUN: audit log"),
         True)

    # --- backlog #789 r2 CL2-M3: what the run itself wrote is checked whole, and a bad one has its own type ---------
    def kind(fn):
        """(the exception's class name, its message), or what `fn` returned."""
        try:
            return "RETURNED", repr(fn())
        except CannotRun as e:
            return type(e).__name__, str(e)

    def bad_events():
        ok_ev = {"start": {"ev": "start", "pid": 5, "run": "r"}, "open": {"ev": "open", "pid": 5, "run": "r", "path": "/x"},
                 "list": {"ev": "list", "pid": 5, "run": "r", "path": "/x"},
                 "exec": {"ev": "exec", "pid": 5, "run": "r", "via": "os.exec", "prog": "/x", "argv": ["x"]}}
        bad = [(ev, "pid", v) for ev in ok_ev for v in (None, "5", True, 5.0, 0, 2 ** 70, [1])]
        bad += [(ev, "run", v) for ev in ok_ev for v in (5, ["r"])]
        bad += [(ev, "path", v) for ev in ("open", "list") for v in (None, 5, [1])]
        bad += [("exec", k, v) for k in ("via", "prog") for v in (None, 5, [1])]
        bad += [("exec", "argv", v) for v in (None, "x", [1], {})]
        got = []
        for run_token in ("r", "another run's"):        # an event of a foreign token is checked all the same
            for ev, field, v in bad:
                e = {**ok_ev[ev], field: v}
                said = kind(lambda: read_audit(json.dumps(ok_ev["start"]) + "\n" + json.dumps(e), PY, run=run_token,
                                               alive=_alive))
                if said != ("WorldFault", f"audit log line 2 is no {ev} event: its {field} is {type(v).__name__}"
                            + (f" {v}, no pid" if field == "pid" and type(v) is int else "")):
                    got.append((run_token, ev, field, v, said))
        return got, [kind(lambda: read_audit(json.dumps(e), PY, run=t))[0] for e in ok_ev.values() for t in ("r", "s")]
    case("backlog #789 r2 CL2-M3: an audit event with a field missing or of the wrong type, or a pid no process has, is "
         "refused as a WorldFault naming the line and the field, under this run's token and another's — never a "
         "KeyError, TypeError or OverflowError; each event whole is read", bad_events, ([], ["RETURNED"] * 8))

    def spoils(code):
        """A run that does `code` to its world (`H` the hook directory, `R` the root), then a plain run after it."""
        w = fresh(("python3", "git"))
        first = kind(lambda: run(w, ["python3", "-c", "import os, sys\nR = os.path.dirname(os.environ['HOME'])\n"
                                     "H = os.path.join(R, 'hook')\nL = os.path.join(H, 'audit.jsonl')\n" + code]))
        return first[0], kind(lambda: run(w, ["python3", "-c", "pass"], timeout=5))[0]
    case("backlog #789 r2 CL2-M3: a run that deletes its audit log, or leaves a directory, a FIFO, a loop of links, an "
         "unreadable file or another file in its place, or cuts it shorter than the run found it, is a WorldFault — "
         "never an OSError, a hang or an empty record",
         lambda: [spoils(c)[0] for c in (
             "os.unlink(L)", "os.unlink(L); os.mkdir(L)", "os.unlink(L); os.mkfifo(L)",
             "os.unlink(L); os.symlink(L, L)", "os.chmod(L, 0)",
             "os.rename(L, L + '.old'); open(L, 'w').write(' ' * 99999 + '\\n')")]
         + [(lambda w: (run(w, ["python3", "-c", "pass"]), kind(lambda: run(w, [
             "python3", "-c", f"import os; os.truncate({str(w.hookdir / AUDIT_LOG)!r}, 0)"]))[0])[1])(fresh())],
         ["WorldFault"] * 7)
    case("backlog #789 r2 CL2-M3: the run AFTER one that put a directory or a FIFO in the log's place is a WorldFault "
         "too, and returns; so is the run after one that left a link to another file there, which is not followed",
         lambda: [spoils(c)[1] for c in (
             "os.unlink(L); os.mkdir(L)", "os.unlink(L); os.mkfifo(L)",
             "os.unlink(L); open(os.path.join(R, 'x'), 'w').close(); os.symlink(os.path.join(R, 'x'), L)")],
         ["WorldFault"] * 3)

    def answers(text):
        return kind(lambda: run(given(text), ["python3", "-c", "pass"], timeout=5))[0]
    case("backlog #789 r2 CL2-M3: a world whose python3 answers the probe with no list of three, with entries of another "
         "type, or nested past the recursion limit, and the run after one that left a git config holding a byte that is "
         "not UTF-8, is a WorldFault — never a TypeError, RecursionError or UnicodeDecodeError",
         lambda: [answers(t) for t in (
             "#!/bin/sh\necho 5\n", "#!/bin/sh\necho '[[1], \"/\", []]'\n", "#!/bin/sh\necho '[[], 5, []]'\n",
             "#!/bin/sh\necho '[[], \"/\", 7]'\n", "#!/bin/sh\nexec /bin/cat " + fixture("[" * 200000) + "\n")]
         + [spoils("open(os.path.join(os.environ['HOME'], '.gitconfig'), 'wb').write("
                   "b'[credential]\\n\\thelper = \\xff\\n')")[1]], ["WorldFault"] * 6)

    def no_program():
        w = fresh()
        (w.root / "junk").write_text("\x7fELF no program")
        (w.root / "junk").chmod(0o755)
        return kind(lambda: run(w, [str(w.root / "junk")]))[0]

    def dangling():
        w = given("#!/bin/sh\n")
        os.unlink(os.readlink(w.bindir / "python3"))
        return (lambda got: (got[0], "not on the world's PATH" in got[1]))(
            kind(lambda: run(w, ["python3", "-c", "pass"])))
    case("backlog #789 r2 CL2-M3: a world whose python3 links to nothing, or to a file that is no program, is a WorldFault; "
         "so is a run of a file that is no program",
         lambda: [dangling(), answers("\x7fELF no program"), no_program()],
         [("WorldFault", True), "WorldFault", "WorldFault"])

    def instruments():
        w = fresh()
        slow = given("#!/bin/sh\nexec /bin/sleep 30\n")
        real = subprocess.run

        def no_process(*a, **kw):
            raise BlockingIOError(errno.EAGAIN, "Resource temporarily unavailable")
        got = [kind(lambda: run(w, ["python3", "-c", "import time; time.sleep(30)"], timeout=1))[0],
               kind(lambda: run(slow, ["python3", "-c", "pass"], timeout=1))[0]]
        subprocess.run = no_process
        try:
            got.append(kind(lambda: run(w, ["python3", "-c", "pass"]))[0])
        finally:
            subprocess.run = real
        return got
    case("backlog #789 r2: adjacent: a run or a probe past its timeout, and a machine with no process to give, are plain "
         "CannotRun — the instrument's, never a WorldFault", instruments, ["CannotRun"] * 3)

    # --- backlog #789 r3 X3-H1: what is AT the world's own names, asked before anything is launched ----------------
    def swapped(name, how):
        """(a world whose `name` was swapped `how`, the swapped-out original's new place outside the world)."""
        w = fresh()
        (w.hookdir / AUDIT_LOG).write_text("")
        at, out = w.root / name, Path(tempfile.mkdtemp(prefix="mkt-outside-")) / "moved"
        if how != "intact":
            shutil.move(str(at), str(out))
        if how == "link":
            at.symlink_to(out)
        elif how == "file":
            at.write_text("x")
        elif how == "directory":
            at.mkdir()
        return w, out

    def both(w):
        """What `preflight` and `run_isolated` each say of `w`: the reasons, and (exception class, message)."""
        return preflight(w, port=free_port()), kind(lambda: run(w, ["python3", "-c", "pass"]))

    def refused(name, how, why):
        w, _ = swapped(name, how)
        want = why.format(w.root / name)
        got = both(w)
        return got == ([want], ("WorldFault", f"the world's boundary does not hold: {want}")) or got

    def clear(w):
        return (lambda pre, ran: (pre, ran[0]))(*both(w))
    NO_DIR = "{} is not a real directory in its place (a link, a file, or missing)"
    NO_FILE = "{} is not the file this world was built with"
    case("backlog #789 r3 X3-H1: each of the world's directories (home, bin, tmp, hook) swapped for a link to itself, "
         "for a file, or missing is refused by preflight and, as a WorldFault, by run_isolated, with ONE message; "
         "the intact world is clear",
         lambda: [refused(n, how, "world directory " + NO_DIR) for n in ("home", "bin", "tmp", "hook")
                  for how in ("link", "file", "gone")] + [clear(swapped("hook", "intact")[0])],
         [True] * 12 + [([], "RETURNED")])
    case("backlog #789 r3 X3-H1: the world's root itself swapped for a link, for a file, or missing is refused, with "
         "ONE message", lambda: [refused("", how, "world root " + NO_DIR) for how in ("link", "file", "gone")],
         [True] * 3)

    def outside_bytes(name, log):
        got = []
        for call in (lambda w: preflight(w, port=free_port()), lambda w: kind(lambda: run(w, ["python3", "-c", "pass"]))):
            w, out = swapped(name, "link")
            (out / log).write_text("BEFORE\n")
            call(w)
            got.append((out / log).read_text())
        return got
    case("backlog #789 r3 X3-H1: a hook directory, or a root, swapped for a link to one outside the world: the audit "
         "log outside is byte for byte what it was, after preflight and after run_isolated",
         lambda: [outside_bytes("hook", AUDIT_LOG), outside_bytes("", f"hook/{AUDIT_LOG}")], [["BEFORE\n"] * 2] * 2)

    def above():
        d = Path(tempfile.mkdtemp(prefix="mkt-above-"))
        (d / "real").mkdir()
        (d / "link").symlink_to(d / "real")
        return clear(build_world(d / "link" / "world", ["python3"]))
    case("backlog #789 r3: adjacent: a world whose root is reached through a link ABOVE it is clear and runs (macOS's "
         "/var is one)", above, ([], "RETURNED"))

    def other_text(name, edit):
        w = fresh()
        f = w.root / name
        f.write_text(edit(f.read_text()))
        return both(w) == ([NO_FILE.format(f)],
                           ("WorldFault", f"the world's boundary does not hold: {NO_FILE.format(f)}")) or both(w)
    case("backlog #789 r3: the audit hook or pyvenv.cfg with other text (a hook that reports no open, a venv with "
         "another home), swapped for a link or a directory, or missing is refused before anything runs, with ONE message",
         lambda: [other_text("hook/sitecustomize.py", lambda t: t.replace("_sys.addaudithook(_hook)", "")),
                  other_text("pyvenv.cfg", lambda t: "home = /elsewhere/bin\n" + t)]
         + [refused(n, how, NO_FILE) for n in ("hook/sitecustomize.py", "pyvenv.cfg")
            for how in ("link", "directory", "gone")], [True] * 8)

    def linked_log(link):
        got = []
        for call in (lambda w: len(preflight(w, port=free_port())),
                     lambda w: kind(lambda: run(w, ["python3", "-c", "pass"]))[0]):
            w, out = fresh(), Path(fixture("BEFORE\n"))
            link(out, w.hookdir / AUDIT_LOG)
            got += [call(w), out.read_text()]
        return got
    case("backlog #789 r3: an audit log that is a link to a file outside the world, symbolic or hard, is one reason of "
         "preflight's and a WorldFault of run_isolated's, and the file outside is unchanged",
         lambda: [linked_log(os.symlink), linked_log(os.link)], [[1, "BEFORE\n", "WorldFault", "BEFORE\n"]] * 2)

    def no_descriptor():
        w, real = fresh(), Path.open

        def full(self, *a, **kw):
            if self.name == "sitecustomize.py":
                raise OSError(errno.EMFILE, "Too many open files")
            return real(self, *a, **kw)
        Path.open = full
        try:
            return kind(lambda: run(w, ["python3", "-c", "pass"]))[0]
        finally:
            Path.open = real
    case("backlog #789 r3: adjacent: a machine with no descriptor left to read the world's files is a plain CannotRun",
         no_descriptor, "CannotRun")

    # --- backlog #789 r3: the hook directory holds what the world was built with, its log, and nothing else --------
    def hook_says(w, why):
        """True when both callers refuse `w` with the ONE message `why`, or what they said."""
        got = both(w)
        return got == ([why], ("WorldFault", f"the world's boundary does not hold: {why}")) or got

    def used():
        w = fresh()
        run(w, ["python3", "-c", "import json"])
        return clear(w), sorted(os.listdir(w.hookdir)), (w.hookdir / "__pycache__").read_bytes()
    case("backlog #789 r3: a world that has already run a Python is clear and runs again, and its hook directory holds "
         "the hook, the log and an empty file where Python would keep bytecode",
         used, (([], "RETURNED"), ["__pycache__", "audit.jsonl", "sitecustomize.py"], b""))

    def add(w, name, text):
        at = w.hookdir / name
        at.parent.mkdir(exist_ok=True)
        at.write_text(text)

    def added(name):
        w = fresh()
        add(w, name, "")
        return hook_says(w, f"world directory {w.hookdir} holds what this world was not built with: "
                            f"{[name.split('/')[0]]}")
    case("backlog #789 r3: a package, a module or a file that is no Python ADDED to the hook directory is refused by "
         "preflight and, as a WorldFault, by run_isolated, with ONE message naming it",
         lambda: [added(n) for n in ("sitecustomize/__init__.py", "json.py", "notes.txt")], [True] * 3)

    def bytecode(w, text):
        """`hook/__pycache__` as a directory holding the world's Python's own bytecode of `text` for the hook."""
        (w.hookdir / "__pycache__").unlink(missing_ok=True)
        src = fixture(text)
        subprocess.run([w.bindir / "python3", "-S", "-c", "import sys, py_compile as c, importlib.util as u; c.compile("
                        "sys.argv[1], u.cache_from_source(sys.argv[2]), doraise=True, "
                        "invalidation_mode=c.PycInvalidationMode.UNCHECKED_HASH)", src, w.hookdir / "sitecustomize.py"],
                       check=True, capture_output=True)

    def cached():
        w = fresh()
        bytecode(w, SITECUSTOMIZE.replace("_sys.addaudithook(_hook)", ""))
        return hook_says(w, NO_FILE.format(w.hookdir / "__pycache__"))
    case("backlog #789 r3: a __pycache__ directory holding other bytecode for the hook is refused, with ONE message",
         cached, True)

    def planted(plant):
        """(the planted code ran under preflight or run_isolated, it runs in a Python started with the world's env)"""
        w, mark = fresh(), Path(tempfile.mkdtemp(prefix="mkt-mark-")) / "ran"
        plant(w, f"open({str(mark)!r}, 'w').close()\n")
        both(w)
        ran = mark.exists()
        subprocess.run([w.bindir / "python3", "-c", "pass"], env=w.env, capture_output=True)
        return ran, mark.exists()
    case("backlog #789 r3: code added to the hook directory as a package, as a stdlib module's name or as bytecode never "
         "runs under preflight or run_isolated; the same world's Python, started without them, does run it",
         lambda: [planted(lambda w, code: add(w, "sitecustomize/__init__.py", code)),
                  planted(lambda w, code: add(w, "json.py", code)), planted(bytecode)], [(False, True)] * 3)

    def pth(w, code):
        """`code` in a `.pth` of the world's own site-packages, at the place the world's Python names."""
        at = Path(subprocess.run([w.bindir / "python3", "-c", "import sysconfig; print(sysconfig.get_path('purelib'))"],
                                 env=w.env, check=True, capture_output=True, text=True).stdout.strip())
        root = Path(os.path.realpath(w.root))
        (root / Path(os.path.realpath(at)).relative_to(root).parts[0]).unlink(missing_ok=True)
        at.mkdir(parents=True)
        (at / "a.pth").write_text(f"import sys; exec({code!r})\n")

    def sited():
        w = fresh()
        pth(w, "pass")
        return hook_says(w, NO_FILE.format(w.root / "lib"))
    case("backlog #789 r3: a site-packages of the world's own, whose .pth files run before the hook, is refused with ONE "
         "message, and its code never runs; the same world's Python, started directly, does run it",
         lambda: [sited(), planted(pth)], [True, (False, True)])
    case("backlog #789 r3: a lib or lib64 swapped for a directory, or missing, is refused with ONE message",
         lambda: [refused(n, how, NO_FILE) for n in ("lib", "lib64") for how in ("directory", "gone")], [True] * 4)

    def unlisted(give, name="hook"):
        """What run_isolated raises when the world's directory `name` cannot be listed, for the OSError `give`."""
        w, real = fresh(), os.listdir

        def no_list(path="."):
            if Path(path) == w.root / name:
                raise OSError(give, os.strerror(give))
            return real(path)
        os.listdir = no_list
        try:
            return kind(lambda: run(w, ["python3", "-c", "pass"]))[0]
        finally:
            os.listdir = real
    case("backlog #789 r3: a hook directory that cannot be listed is a WorldFault where the world forbids it and a plain "
         "CannotRun where the machine has no descriptor left",
         lambda: [unlisted(errno.EACCES), unlisted(errno.EMFILE)], ["WorldFault", "CannotRun"])

    # --- backlog #789 r4 CL4-H1: bin holds the links the world was built with, and nothing else --------------------
    NO_LINK = "{} is not the link this world was built with"

    def blinded():
        """A run leaves a `bin/python3` that starts a venv of its own, whose .pth takes `addaudithook` away before the
        hook asks for it. (what both callers say next, what that python3 reads of a file outside, its events of it)"""
        w, f = fresh(), fixture("outside\n")
        run(w, ["python3", "-c", "import os, sys\nR = os.path.dirname(os.environ['HOME'])\n"
                "V, P = os.path.join(R, 'home', 'v'), os.path.join(R, 'bin', 'python3')\n"
                "S = os.path.join(V, 'lib', 'python%d.%d' % sys.version_info[:2], 'site-packages')\n"
                "os.makedirs(S); os.mkdir(os.path.join(V, 'bin'))\n"
                "os.rename(P, os.path.join(V, 'bin', 'python3'))\n"
                "open(os.path.join(V, 'pyvenv.cfg'), 'w').write('include-system-site-packages = false\\n')\n"
                "open(os.path.join(S, 'a.pth'), 'w').write('import sys; sys.addaudithook = lambda h: None\\n')\n"
                "open(P, 'w').write('#!/bin/sh\\nexec ' + V + '/bin/python3 \"$@\"\\n'); os.chmod(P, 0o755)\n"])
        says = hook_says(w, NO_LINK.format(w.bindir / "python3"))
        log = w.hookdir / AUDIT_LOG
        at = log.stat().st_size
        out = subprocess.run([w.bindir / "python3", "-c", "import sys; print(open(sys.argv[1]).read())", f], env=w.env,
                             capture_output=True, text=True).stdout.strip()
        return says, out, sorted({e["ev"] for e in map(json.loads, log.read_bytes()[at:].splitlines())})
    case("backlog #789 r4 CL4-H1: a run that replaces bin/python3 with a wrapper around a venv whose .pth blinds the hook "
         "is the next run's WorldFault and preflight's reason, with ONE message; started directly, that python3 reads a "
         "file outside and logs a start and no open", blinded, (True, "outside", ["start"]))
    case("backlog #789 r4 CL4-H1: a bin/python3 swapped for a link to the same program by another path, for a file or a "
         "directory, or missing, and a bin swapped for an empty directory, is refused with ONE message",
         lambda: [refused("bin/python3", how, NO_LINK) for how in ("link", "file", "directory", "gone")]
         + [refused("bin", "directory", NO_LINK.replace("{}", "{}/python3"))], [True] * 5)

    def relinked(name):
        """A world of two commands, with `name`'s link re-pointed at the other's program."""
        w = fresh(("python3", "cat"))
        target = os.readlink(w.bindir / {"python3": "cat", "cat": "python3"}[name])
        (w.bindir / name).unlink()
        (w.bindir / name).symlink_to(target)
        return hook_says(w, NO_LINK.format(w.bindir / name))
    case("backlog #789 r4: a link re-pointed at another allow-listed program is refused with ONE message naming it, a "
         "Python or not", lambda: [relinked("python3"), relinked("cat")], [True, True])

    def added_bin(name, make):
        w = fresh()
        make(w.bindir / name)
        return hook_says(w, f"world directory {w.bindir} holds what this world was not built with: {[name]}")
    case("backlog #789 r4: a command, a pyvenv.cfg or a directory ADDED to bin is refused by preflight and, as a "
         "WorldFault, by run_isolated, with ONE message naming it",
         lambda: [added_bin("ls", lambda p: p.symlink_to("/bin/ls")), added_bin("pyvenv.cfg", lambda p: p.write_text("")),
                  added_bin("lib", lambda p: p.mkdir())], [True] * 3)
    case("backlog #789 r4: a bin that cannot be listed is a WorldFault where the world forbids it and a plain CannotRun "
         "where the machine has no descriptor left",
         lambda: [unlisted(errno.EACCES, "bin"), unlisted(errno.EMFILE, "bin")], ["WorldFault", "CannotRun"])

    def probed(name):
        """(a module `name` at the world's root ran under preflight or run_isolated, the probe started there runs it)"""
        w, mark = fresh(), Path(tempfile.mkdtemp(prefix="mkt-mark-")) / "ran"
        (w.root / f"{name}.py").write_text(f"open({str(mark)!r}, 'w').close()\n")
        both(w)
        ran = mark.exists()
        subprocess.run([w.bindir / "python3", "-c", _PY_PROBE], env=w.env, cwd=w.root, capture_output=True)
        return ran, mark.exists()
    case("backlog #789 r4: a file at the world's root named as a module the sys.path probe imports never runs under "
         "preflight or run_isolated (it could swap bin/python3 after boundary looked); the same probe started in the "
         "root does run it", lambda: [probed("email"), probed("textwrap")], [(False, True)] * 2)

    def root_dist(kind, name):
        """Whether preflight and run_isolated each refuse a world whose ROOT holds distribution `name`, naming it."""
        w = fresh()
        (w.root / f"{name}-1.0.{kind}").mkdir()
        (w.root / f"{name}-1.0.{kind}" / {"dist-info": "METADATA", "egg-info": "PKG-INFO"}[kind]).write_text(
            f"Metadata-Version: 2.1\nName: {name}\nVersion: 1.0\n")
        return hook_says(w, f"python3: installed distributions are importable in the world: {name}")
    case("land-1210c r2 X2-M1: a distribution lying in the world's ROOT, which a program run there can import, is refused "
         "by preflight and, as a WorldFault, by run_isolated, with ONE message naming it",
         lambda: [root_dist("dist-info", "example"), root_dist("egg-info", "other")], [True, True])

    def odd_paths():
        w = fresh()
        (w.root / "loop").symlink_to(w.root / "loop")
        out = Path(fixture()).parent / "loop"
        out.symlink_to(out)
        odd = [str(w.root / "loop"), str(out), "/x/" + "a" * 5000, "/x/a\0b", "/x/\ud800", str(w.root / "a\0b")]
        return [odd.index(p) for p in foreign_paths(odd, sys.base_prefix, w.root)]
    case("backlog #789 r2 CL2-M2: foreign_paths on a loop of links, a 5000-character name, a NUL and a lone surrogate: "
         "each judged outside unless it is the world's own loop — never a RuntimeError, on Python 3.12 too",
         odd_paths, [1, 2, 3, 4, 5])
    case("read_audit: an event with no run token is read when the run has none (a caller's own log)",
         lambda: read_audit(line(ev="open", pid=1, path="/a"), PY)[0], ["/a"])

    case("read_audit: events from a process ANOTHER record started are not attributed to this one, and are named",
         lambda: (lambda r: (r[0], r[1], [u for u in r[2] if u.startswith("earlier:")] != []))(read_audit("\n".join([
             line(ev="start", pid=1, run="r2"), line(ev="open", pid=1, run="r2", path="/mine"),
             line(ev="open", pid=9, run="r1", path="/theirs"),
             line(ev="exec", pid=9, run="r1", via="subprocess.Popen", prog="/bin/cat", argv=["/bin/cat"])]), PY,
             run="r2")),
         (["/mine"], [PY], True))
    case("read_audit: a started pid still alive at the end is named as outliving the record, by pid",
         lambda: [u for u in read_audit("\n".join([line(ev="start", pid=1), line(ev="start", pid=7)]), PY,
                                        alive={7}.__contains__)[2] if "outlived the record" in u and "pid 7" in u]
         != [], True)

    # --- the CLI -----------------------------------------------------------------------------------
    def cli(args):
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            rc = main(args)
        return rc, out.getvalue(), err.getvalue()

    def cli_ok():
        root = Path(tempfile.mkdtemp(prefix="mkt-cli-")) / "w"
        rc, out, _ = cli(["--root", str(root), "--allow", "python3", "--port", str(free_port()),
                          "--", "python3", "-c", "print(41 + 1)"])
        rec = json.loads(out)
        return (rc, rec["rc"], rec["stdout"], sorted(rec))
    case("CLI writes the RunRecord as JSON", cli_ok,
         (0, 0, "42\n", ["executed", "opened", "rc", "stderr", "stdout", "unobservable"]))

    def cli_cannot(allow, argv):
        root = Path(tempfile.mkdtemp(prefix="mkt-cli-")) / "w"
        rc, out, err = cli(["--root", str(root), "--allow", allow, "--port", str(free_port()), "--", *argv])
        return (rc, out, err.startswith("CANNOT RUN:"))
    case("CLI: an unreachable command is CANNOT RUN (rc 2)",
         lambda: cli_cannot("no-such-cmd-mkt", ["no-such-cmd-mkt"]), (2, "", True))
    case("CLI: an argv[0] outside the allow-list is CANNOT RUN (rc 2)",
         lambda: cli_cannot("cat", ["python3", "-c", "pass"]), (2, "", True))

    def cli_refused():
        s = socket.socket()
        s.bind(("127.0.0.1", 0))
        s.listen(1)
        try:
            root = Path(tempfile.mkdtemp(prefix="mkt-cli-")) / "w"
            rc, out, err = cli(["--root", str(root), "--allow", "cat", "--port", str(s.getsockname()[1]),
                                "--", "cat", "/dev/null"])
        finally:
            s.close()
        return (rc, out, "preflight refused" in err)
    case("CLI: a preflight refusal starts nothing (rc 2, no record)", cli_refused, (2, "", True))

    def cli_repo_cwd():
        root = Path(tempfile.mkdtemp(prefix="mkt-cli-")) / "w"
        rc, out, err = cli(["--root", str(root), "--allow", "python3", "--port", str(free_port()),
                            "--cwd", str(REPO / "scripts"), "--", "python3", "-c", "import mkt_stage"])
        return (rc, out, err.startswith("CANNOT RUN: cwd "))
    case("CLI: --cwd inside the repository is CANNOT RUN (rc 2), never a run that imports the author's scripts",
         cli_repo_cwd, (2, "", True))

    def no_separator():
        err = io.StringIO()
        with contextlib.redirect_stderr(err):
            rc = main(["--root", "/nonexistent-mkt", "--allow", "cat"])
        return (rc, err.getvalue().startswith("usage:"))
    case("CLI: no `--` before the command is a usage error (rc 2), and builds nothing", no_separator, (2, True))

    print(f"{ok}/{ok + fail} self-test cases passed")
    return 1 if fail or fs_fail else 0


if __name__ == "__main__":
    sys.exit(main())
